#!/usr/bin/env python3
"""cover_in_cut: build a piece's designed cover into a delivered cut as its closing second.

Every posted video carries its designed cover (Ruling, Krish, 2026-11-15; docs/production/COVER-STANDARD.md, "Every
posted video carries its designed cover"). A posting route that can only take a frame time may post the video only
when the cover is built into the cut as its final frames and the piece manifest's cover_offset_ms says where. This
command does that one job:

    python scripts/covers/cover_in_cut.py CUT.mp4 --covers <folder make_covers.py wrote> --out NEW.mp4

It reads covers.json, the receipt scripts/covers/make_covers.py wrote, and takes the cover of the cut's own shape: the
vertical cover for a tall cut, the wide thumbnail for a wide cut. It refuses a receipt that did not pass, a cover whose
bytes differ from the receipt, a cover of another shape (a cover is never stretched or cropped) and an output that
already exists (a cut is never overwritten). It then appends the cover as the closing second, checks that the frame at
cover_offset_ms really is the cover, and writes the receipt beside the new file under the new file's own name:
NEW.cover-in-cut.json. A piece with a tall cut and a wide cut therefore keeps one receipt for each, and a receipt
that already exists is never overwritten either.

Colour. A cover is an RGB picture and a cut stores its picture as luma and chroma, so the cover has to be converted
with the same matrix a player will use to turn the cut back into colours. That matrix is the one the cut is tagged
with (BT.709 for nearly every HD cut, BT.601 for standard definition). A cut with no tag is read the way players read
it: BT.709 when it is 720 lines or taller or 1280 wide or wider, BT.601 otherwise. The new cut carries exactly the
tags the old one carried. A cut tagged for high dynamic range or a wide gamut is refused, because an sRGB cover cannot
be dropped into one without a conversion this command does not do. The check that reads the cover frame back does its
own arithmetic from the stored luma and chroma with the tagged matrix, so it does not share FFmpeg's colour
conversion with the step it is checking.

The new file is a new encode of the whole cut, so its bytes differ from the cut that was reviewed. It goes back
through that cut's own review before it is filed. Nothing here posts, sends, publishes or spends.

Exit 0 done; 1 refused, with the reason in plain words.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bill_cards  # noqa: E402

RECEIPT_SUFFIX = '.cover-in-cut.json'
# The mean difference, out of 255, allowed between the cover and the frame read back at cover_offset_ms. The cut is
# stored as YUV 4:2:0 video, so the frame is never bit for bit the picture; a wrong or missing cover differs by far more.
COVER_MATCH = 6.0
# The colour shift, out of 255, allowed between the cover and the frame read back. Both are cut into a grid of cells,
# COLOUR_CELLS across, and each cell is averaged, so compression and resizing, which move single pixels both ways,
# cancel out; what is left is how far whole areas of colour moved. Measured on synthetic covers (flat colour, fine
# detail, a soft photograph with words) on BT.709, BT.601, untagged and full range cuts: 0.7 or less when the cover is
# converted with the cut's matrix, 2.5 or more with the other matrix, even where the mean difference stays under
# COVER_MATCH.
COLOUR_SHIFT = 1.5
COLOUR_CELLS = 16
# The colour matrices this command converts a cover with, by the name FFprobe gives the cut's tag, each with the two
# luma weights (red, blue) the readback check uses and the name FFmpeg's scale filter takes.
MATRICES = {'bt709': ('bt709', 0.2126, 0.0722), 'smpte170m': ('smpte170m', 0.299, 0.114), 'bt470bg': ('bt470bg', 0.299, 0.114)}
UNTAGGED = ('', 'unknown', 'unspecified', 'reserved', None)
# Transfer curves and primaries of ordinary (standard dynamic range) video, which an sRGB cover sits in as it is.
ORDINARY_TRANSFER = ('bt709', 'smpte170m', 'bt470bg', 'bt470m', 'iec61966-2-1', 'gamma22', 'gamma28')
ORDINARY_PRIMARIES = ('bt709', 'smpte170m', 'bt470bg', 'bt470m', 'smpte240m')
# covers.json formats, by the shape of the cut: the designed vertical cover for a tall cut, the wide thumbnail for a
# wide one (COVER-STANDARD.md).
FORMAT_FOR = {'tall': 'vertical', 'wide': 'youtube'}


class Refused(Exception):
    """A plain-words reason the cover cannot be built into the cut."""


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def run(args, what):
    done = subprocess.run(args, capture_output=True)
    if done.returncode:
        raise Refused(f'{what} failed: ' + (done.stderr.decode('utf-8', 'replace').strip().splitlines() or ['no message'])[-1])
    return done.stdout


def probe(cut):
    """What the cut is: its picture size, frame rate, frame count and whether it has sound."""
    try:
        said = json.loads(run(['ffprobe', '-v', 'error', '-count_frames', '-show_entries',
                               'stream=codec_type,codec_name,width,height,r_frame_rate,nb_read_frames,pix_fmt,'
                               'color_space,color_range,color_primaries,color_transfer,'
                               'sample_rate,channels,channel_layout,bit_rate', '-of', 'json', str(cut)],
                              'reading the cut'))
    except ValueError as error:
        raise Refused(f'the cut could not be read: {error}') from error
    streams = said.get('streams') or []
    video = [s for s in streams if s.get('codec_type') == 'video']
    audio = [s for s in streams if s.get('codec_type') == 'audio']
    if len(video) != 1 or len(audio) > 1:
        raise Refused('the cut holds one picture stream and at most one sound stream')
    v = video[0]
    num, _, den = str(v.get('r_frame_rate') or '').partition('/')
    try:
        rate = (int(num), int(den or 1))
        frames = int(v['nb_read_frames'])
    except (KeyError, ValueError) as error:
        raise Refused('the cut does not say its frame rate or its frame count') from error
    if rate[0] <= 0 or rate[1] <= 0 or frames <= 0:
        raise Refused('the cut has no frames')
    return {'width': int(v['width']), 'height': int(v['height']), 'rate': rate, 'frames': frames,
            'pix_fmt': v.get('pix_fmt') or 'yuv420p', 'audio': audio[0] if audio else None,
            'tags': {key: v.get(key) for key in ('color_space', 'color_range', 'color_primaries', 'color_transfer')
                     if v.get(key) not in UNTAGGED}}


def colour_of(shape):
    """How the cut stores colour: the matrix and range a cover is converted with and read back with, and the tags the
    new cut carries. An untagged cut is read as players read it, by its size; the new cut then stays untagged too."""
    tags = shape.get('tags') or {}
    space = tags.get('color_space')
    transfer, primaries = tags.get('color_transfer'), tags.get('color_primaries')
    if transfer and transfer not in ORDINARY_TRANSFER:
        raise Refused(f'the cut is tagged with the transfer curve {transfer}, which is high dynamic range video: an sRGB '
                      'cover cannot be appended to it without a conversion this command does not do')
    if primaries and primaries not in ORDINARY_PRIMARIES:
        raise Refused(f'the cut is tagged with the primaries {primaries}, a wider gamut than a cover is drawn in: an sRGB '
                      'cover cannot be appended to it without a conversion this command does not do')
    if space and space not in MATRICES:
        raise Refused(f'the cut is tagged with the colour matrix {space}, which this command cannot convert a cover to '
                      f'(it converts to {", ".join(sorted(MATRICES))})')
    assumed = not space
    if assumed:
        space = 'bt709' if shape['height'] >= 720 or shape['width'] >= 1280 else 'smpte170m'
    full = tags.get('color_range') == 'pc' or (not tags.get('color_range') and str(shape.get('pix_fmt') or '').startswith('yuvj'))
    name, kr, kb = MATRICES[space]
    return {'matrix': name, 'kr': kr, 'kb': kb, 'range': 'pc' if full else 'tv', 'assumed': assumed, 'tags': dict(tags)}


def pick_cover(covers, width, height):
    """The cover of the cut's own shape from a passed covers.json, with its bytes checked against the receipt."""
    receipt_path = Path(covers) / 'covers.json'
    if not receipt_path.is_file():
        raise Refused(f'no covers.json in {covers}: make the covers first (python scripts/covers/make_covers.py <piece> --out <folder>)')
    try:
        receipt = json.loads(receipt_path.read_text(encoding='utf-8'))
    except ValueError as error:
        raise Refused(f'covers.json could not be read: {error}') from error
    if not isinstance(receipt, dict) or receipt.get('status') != 'passed':
        raise Refused('covers.json did not pass, so its covers are held: fix what it lists and make the covers again')
    wanted = FORMAT_FOR['tall' if height > width else 'wide']
    rows = [r for r in receipt.get('files') or [] if isinstance(r, dict) and r.get('format') == wanted]
    if len(rows) != 1:
        raise Refused(f'covers.json names no {wanted} cover, which is the cover a {"tall" if height > width else "wide"} cut carries')
    row = rows[0]
    name = Path(str(row.get('file') or ''))
    path = Path(covers) / name
    if name.is_absolute() or '..' in name.parts or not path.is_file():
        raise Refused(f'the {wanted} cover covers.json names is not in {covers}')
    if digest(path) != row.get('sha256'):
        raise Refused(f'{path.name} is not the file covers.json recorded: make the covers again')
    size = row.get('dimensions')
    if not isinstance(size, list) or len(size) != 2 or not all(isinstance(n, int) and n > 0 for n in size):
        raise Refused(f'covers.json does not say how large {path.name} is: make the covers again')
    refused = bill_cards.refusal([(path.name, path)])
    if refused:
        raise Refused(refused)
    if size[0] * height != size[1] * width:
        raise Refused(f'the {wanted} cover is {size[0]} x {size[1]} and the cut is {width} x {height}: a cover of another '
                      'shape is never stretched or cropped onto a cut')
    return {'format': wanted, 'path': path, 'file': name.as_posix(), 'sha256': row['sha256'], 'dimensions': size}


def offset_ms(frames, rate, seconds):
    """The time of the middle of the closing second, in whole milliseconds from the start of the new cut."""
    return round((frames * rate[1] / rate[0] + seconds / 2) * 1000)


def frame_at(video, at_ms, width, height, colour=None):
    """One frame of a video as raw RGB bytes, turned from its stored luma and chroma into colours here, with the
    matrix in `colour` (colour_of; worked out from the video itself when it is not given). FFmpeg only hands over the
    stored planes at limited range, so the arithmetic that makes the colours is not FFmpeg's."""
    from PIL import Image
    if colour is None:
        colour = colour_of(probe(video))
    data = run(['ffmpeg', '-v', 'error', '-ss', f'{at_ms / 1000:.3f}', '-i', str(video), '-frames:v', '1',
                '-vf', f'scale={width}:{height}:flags=bicubic:out_range=tv,format=yuv444p', '-f', 'rawvideo', 'pipe:1'],
               'reading a frame back')
    plane = width * height
    if len(data) != plane * 3:
        raise Refused(f'no frame could be read back at {at_ms} ms')
    kr, kb = colour['kr'], colour['kb']
    kg = 1 - kr - kb
    y, c = 255 / 219, 255 / 224
    cr_r, cb_b = 2 * (1 - kr) * c, 2 * (1 - kb) * c
    cb_g, cr_g = -kb * cb_b / kg, -kr * cr_r / kg
    # The three planes ride in a picture's three channels (luma, blue chroma, red chroma), and one 3 x 4 matrix turns
    # them into red, green and blue: colour = luma scaled from 16..235, plus chroma scaled from 16..240 about 128.
    planes = Image.merge('RGB', [Image.frombytes('L', (width, height), data[i * plane:(i + 1) * plane]) for i in range(3)])
    return planes.convert('RGB', (y, 0, cr_r, -16 * y - 128 * cr_r,
                                  y, cb_g, cr_g, -16 * y - 128 * (cb_g + cr_g),
                                  y, cb_b, 0, -16 * y - 128 * cb_b)).tobytes()


def mean_difference(a, b):
    return sum(abs(x - y) for x, y in zip(a, b)) / len(a)


def colour_shift(a, b, width, height):
    """How far whole areas of colour moved between two RGB frames of one size, out of 255: the mean difference of
    their cell averages."""
    from PIL import Image
    grid = (COLOUR_CELLS, max(1, round(COLOUR_CELLS * height / width)))
    cells = [Image.frombytes('RGB', (width, height), frame).resize(grid, Image.Resampling.BOX).tobytes() for frame in (a, b)]
    return mean_difference(*cells)


def receipt_path(out):
    """The receipt of a new cut: beside it, under its own name."""
    out = Path(out)
    return out.with_name(out.stem + RECEIPT_SUFFIX)


def build(cut, covers, out, seconds=1.0):
    """Append the cover to the cut as its closing second. Returns the receipt, which is also written beside out."""
    cut, out = Path(cut), Path(out)
    if shutil.which('ffmpeg') is None or shutil.which('ffprobe') is None:
        raise Refused('FFmpeg and FFprobe are needed on this machine to build a cover into a cut')
    if not cut.is_file():
        raise Refused(f'no cut at {cut}')
    if out.exists() or out.resolve() == cut.resolve():
        raise Refused(f'{out} already exists: a cut is never overwritten, so name a new file')
    if out.suffix.lower() != '.mp4' or not out.parent.is_dir():
        raise Refused('name the new cut as an .mp4 file in a folder that exists')
    note = receipt_path(out)
    if note.exists():
        raise Refused(f'{note} already exists: a receipt is never overwritten, so name a new file')
    if not 0.5 <= seconds <= 3:
        raise Refused('the cover holds for between half a second and three seconds')
    refused = bill_cards.refusal([(cut.name, cut)])
    if refused:
        raise Refused(refused)
    shape = probe(cut)
    width, height, rate = shape['width'], shape['height'], shape['rate']
    cover = pick_cover(covers, width, height)
    # Together: a v5 cover goes into a News Bill cut only when it is recorded as a cover with his face (his_face.py).
    refused = bill_cards.refusal([(cut.name, cut), (cover['path'].name, cover['path'])])
    if refused:
        raise Refused(refused)
    colour = colour_of(shape)
    fps = f'{rate[0]}/{rate[1]}'
    with tempfile.TemporaryDirectory(dir=out.parent, prefix='.cover-in-cut-') as work:
        staged = Path(work) / 'staged.mp4'
        # The cover is converted to the cut's own matrix and range here, by name; FFmpeg's default is BT.601 whatever
        # the cut is tagged with.
        still = (f'[1:v]scale={width}:{height}:flags=lanczos+accurate_rnd+full_chroma_int:out_color_matrix={colour["matrix"]}:'
                 f'out_range={colour["range"]},format={shape["pix_fmt"]},setsar=1,fps={fps}[cover];'
                 f'[0:v]setsar=1,fps={fps},format={shape["pix_fmt"]}[film];')
        args = ['ffmpeg', '-v', 'error', '-y', '-i', str(cut), '-loop', '1', '-framerate', fps, '-t', f'{seconds}',
                '-i', str(cover['path'])]
        sound = shape['audio']
        if sound:
            layout = sound.get('channel_layout') or ('mono' if int(sound.get('channels') or 2) == 1 else 'stereo')
            args += ['-f', 'lavfi', '-t', f'{seconds}', '-i', f'anullsrc=channel_layout={layout}:sample_rate={sound.get("sample_rate") or 48000}']
            graph = still + '[film][0:a][cover][2:a]concat=n=2:v=1:a=1[v][a]'
            maps = ['-map', '[v]', '-map', '[a]', '-c:a', 'aac', '-b:a', '192k']
        else:
            graph = still + '[film][cover]concat=n=2:v=1:a=0[v]'
            maps = ['-map', '[v]']
        # The new cut carries the tags the old one carried, and no tag the old one did not carry.
        tags = [part for flag, key in (('-colorspace', 'color_space'), ('-color_range', 'color_range'),
                                       ('-color_primaries', 'color_primaries'), ('-color_trc', 'color_transfer'))
                if colour['tags'].get(key) for part in (flag, colour['tags'][key])]
        args += ['-filter_complex', graph, *maps, '-c:v', 'libx264', '-preset', 'slow', '-crf', '16',
                 '-pix_fmt', shape['pix_fmt'], *tags, '-r', fps, '-movflags', '+faststart', str(staged)]
        run(args, 'appending the cover')
        made = probe(staged)
        added = made['frames'] - shape['frames']
        expected = round(seconds * rate[0] / rate[1])
        if (made['width'], made['height'], made['rate']) != (width, height, rate) or abs(added - expected) > 1:
            raise Refused(f'the new cut is not the old one plus the cover: {made["frames"]} frames from {shape["frames"]}, '
                          f'expected about {expected} more')
        if made['tags'] != shape['tags']:
            raise Refused(f'the new cut is tagged {made["tags"] or "with no colour tags"} and the old one '
                          f'{shape["tags"] or "with no colour tags"}: a player would show the film in other colours')
        at = offset_ms(shape['frames'], rate, seconds)
        from PIL import Image
        with Image.open(cover['path']) as picture:
            wanted = picture.convert('RGB').resize((width, height), Image.Resampling.LANCZOS).tobytes()
        back = frame_at(staged, at, width, height, colour)
        difference = mean_difference(back, wanted)
        if difference > COVER_MATCH:
            raise Refused(f'the frame at {at} ms is not the cover (it differs by {difference:.1f} of 255 on average)')
        shift = colour_shift(back, wanted, width, height)
        if shift > COLOUR_SHIFT:
            raise Refused(f'the frame at {at} ms shows the cover in other colours (whole areas of colour moved by {shift:.1f} of 255 '
                          f'on average, read with the {colour["matrix"]} matrix)')
        receipt = {'schema': 'content-engine-cover-in-cut/2',
                   'cut': {'file': cut.name, 'sha256': digest(cut), 'frames': shape['frames'], 'frame_rate': fps,
                           'width': width, 'height': height},
                   'cover': {'format': cover['format'], 'file': cover['file'], 'sha256': cover['sha256']},
                   'out': {'file': out.name, 'sha256': '', 'frames': made['frames']},
                   'seconds': seconds, 'cover_offset_ms': at,
                   'colour': {'matrix': colour['matrix'], 'range': colour['range'], 'tags': colour['tags'],
                              'matrix_assumed_from_size': colour['assumed']},
                   'check': {'frame_matches_cover': True, 'mean_difference_of_255': round(difference, 2), 'limit': COVER_MATCH,
                             'colour_shift_of_255': round(shift, 2), 'colour_shift_limit': COLOUR_SHIFT},
                   'new_encode': True,
                   'next': 'The new file is a new encode of the whole cut. Review it as the cut was reviewed before it is filed, '
                           'then set cover_offset_ms in the piece manifest.'}
        os.replace(staged, out)
        # A cover or a cut in the News Bill look stays one inside the new file: its claims and the answers go with it.
        bill_cards.carry(out, [(home, sha) for sha in (cover['sha256'], receipt['cut']['sha256']) if (home := bill_cards.drawn_at(sha) or Path(covers))])
        receipt['out']['sha256'] = digest(out)
        note.write_text(json.dumps(receipt, indent=2) + '\n', encoding='utf-8')
    return receipt


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split('\n\n', 1)[0])
    parser.add_argument('cut', type=Path, help='the delivered cut (an .mp4 file)')
    parser.add_argument('--covers', type=Path, required=True, help='the folder scripts/covers/make_covers.py wrote, holding covers.json')
    parser.add_argument('--out', type=Path, required=True, help='the new cut to write; never an existing file')
    parser.add_argument('--seconds', type=float, default=1.0, help='how long the cover holds at the end (default 1)')
    args = parser.parse_args(argv)
    try:
        receipt = build(args.cut, args.covers, args.out, args.seconds)
    except Refused as refusal:
        print(f'cover_in_cut: {refusal}', file=sys.stderr)
        return 1
    print(f'Wrote {args.out}')
    print(f'cover_offset_ms: {receipt["cover_offset_ms"]}')
    print(f'Receipt: {receipt_path(args.out)}')
    print('Next: review the new file as the cut was reviewed, then set cover_offset_ms in the piece manifest.')
    return 0


if __name__ == '__main__':
    sys.exit(main())
