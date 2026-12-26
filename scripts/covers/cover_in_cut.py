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
cover_offset_ms really is the cover, and writes cover-in-cut.json beside the new file.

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

RECEIPT = 'cover-in-cut.json'
# The mean difference, out of 255, allowed between the cover and the frame read back at cover_offset_ms. The cut is
# stored as YUV 4:2:0 video, so the frame is never bit for bit the picture; a wrong or missing cover differs by far more.
COVER_MATCH = 6.0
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
            'pix_fmt': v.get('pix_fmt') or 'yuv420p', 'audio': audio[0] if audio else None}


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
    if not isinstance(size, list) or len(size) != 2 or size[0] * height != size[1] * width:
        raise Refused(f'the {wanted} cover is {size[0]} x {size[1]} and the cut is {width} x {height}: a cover of another '
                      'shape is never stretched or cropped onto a cut')
    return {'format': wanted, 'path': path, 'file': name.as_posix(), 'sha256': row['sha256'], 'dimensions': size}


def offset_ms(frames, rate, seconds):
    """The time of the middle of the closing second, in whole milliseconds from the start of the new cut."""
    return round((frames * rate[1] / rate[0] + seconds / 2) * 1000)


def frame_at(video, at_ms, width, height):
    """One frame of a video as raw RGB bytes."""
    data = run(['ffmpeg', '-v', 'error', '-ss', f'{at_ms / 1000:.3f}', '-i', str(video), '-frames:v', '1',
                '-s', f'{width}x{height}', '-pix_fmt', 'rgb24', '-f', 'rawvideo', 'pipe:1'], 'reading a frame back')
    if len(data) != width * height * 3:
        raise Refused(f'no frame could be read back at {at_ms} ms')
    return data


def mean_difference(a, b):
    return sum(abs(x - y) for x, y in zip(a, b)) / len(a)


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
    if not 0.5 <= seconds <= 3:
        raise Refused('the cover holds for between half a second and three seconds')
    shape = probe(cut)
    width, height, rate = shape['width'], shape['height'], shape['rate']
    cover = pick_cover(covers, width, height)
    fps = f'{rate[0]}/{rate[1]}'
    with tempfile.TemporaryDirectory(dir=out.parent, prefix='.cover-in-cut-') as work:
        staged = Path(work) / 'staged.mp4'
        still = (f'[1:v]scale={width}:{height}:flags=lanczos,setsar=1,fps={fps},format={shape["pix_fmt"]}[cover];'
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
        args += ['-filter_complex', graph, *maps, '-c:v', 'libx264', '-preset', 'slow', '-crf', '16',
                 '-pix_fmt', shape['pix_fmt'], '-r', fps, '-movflags', '+faststart', str(staged)]
        run(args, 'appending the cover')
        made = probe(staged)
        added = made['frames'] - shape['frames']
        expected = round(seconds * rate[0] / rate[1])
        if (made['width'], made['height'], made['rate']) != (width, height, rate) or abs(added - expected) > 1:
            raise Refused(f'the new cut is not the old one plus the cover: {made["frames"]} frames from {shape["frames"]}, '
                          f'expected about {expected} more')
        at = offset_ms(shape['frames'], rate, seconds)
        from PIL import Image
        with Image.open(cover['path']) as picture:
            wanted = picture.convert('RGB').resize((width, height), Image.Resampling.LANCZOS).tobytes()
        difference = mean_difference(frame_at(staged, at, width, height), wanted)
        if difference > COVER_MATCH:
            raise Refused(f'the frame at {at} ms is not the cover (it differs by {difference:.1f} of 255 on average)')
        receipt = {'schema': 'content-engine-cover-in-cut/1',
                   'cut': {'file': cut.name, 'sha256': digest(cut), 'frames': shape['frames'], 'frame_rate': fps,
                           'width': width, 'height': height},
                   'cover': {'format': cover['format'], 'file': cover['file'], 'sha256': cover['sha256']},
                   'out': {'file': out.name, 'sha256': digest(staged), 'frames': made['frames']},
                   'seconds': seconds, 'cover_offset_ms': at,
                   'check': {'frame_matches_cover': True, 'mean_difference_of_255': round(difference, 2), 'limit': COVER_MATCH},
                   'new_encode': True,
                   'next': 'The new file is a new encode of the whole cut. Review it as the cut was reviewed before it is filed, '
                           'then set cover_offset_ms in the piece manifest.'}
        note = out.with_name(RECEIPT)
        os.replace(staged, out)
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
    print(f'Receipt: {args.out.with_name(RECEIPT)}')
    print('Next: review the new file as the cut was reviewed, then set cover_offset_ms in the piece manifest.')
    return 0


if __name__ == '__main__':
    sys.exit(main())
