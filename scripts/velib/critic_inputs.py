"""What the Critic sees of a cut in motion, besides the reference sheets (F16, F38).

Until 5 Nov 2026 the Critic read four frames a row against each board card (velib.refgate) and nothing else: no frame
around a cut, no entrance as it settles, no number from QC. Krish caught what that missed himself (F16) and rejected
a verdict made on stills (F38). So the Critic reads the cut at speed: every frame around each cut, each move until it
has landed, the hardest beat as it plays, and each beat once it is fully built, at a size its words can be read.

`write` makes, beside the cut's QC record:

  beats.<cut>.jpg    one row per beat: a frame every 0.5 s from the beat's first frame, at most 8, each labelled with its
                     frame number;
  events.<cut>.jpg   one row per moment a device moves (events sharing a frame share a row), labelled with the word he
                     says there: frames at -2, +2, +5, +8, +10 and +12 from it, so an entrance that has not landed by
                     +10 (the signed 4-to-10-frame floor, docs/ve/MOTION_STANDARD.md) is seen, not assumed;
  cuts.<cut>.jpg     one row per cut (a beat boundary, and a join between takes): every frame from -8 to +8, so a hand-off
                     that brings the next beat in before the last one leaves, a grey or empty frame, a jump, a flash or
                     a frozen frame is in view (widened 15 Nov 2026 from -3 to +4, which showed only part of a calm
                     handover: it runs 16 frames, apps/renderer/src/engine/kit/ingredients.ts);
  hardest.<cut>.jpg  every third frame of the hardest beat (velib.proof's rule), ten a row, so the beat that is hardest to
                     make move is read as it plays: the camera, the cursor, a box that re-wraps;
  read.<cut>.jpg     each beat once fully built (every move in it landed, before it hands over), 960 px wide, so its words
                     are read at the size a viewer reads them;
  numbers.<cut>.json the measures QC already took, copied, never measured again, per beat where QC gives times, and
                     labelled "measured; not heard": the Critic cites them and never claims to have heard the cut.

Every frame number is the finished file's. On a cut that carries the intro sting, every props frame from where it
plays is moved by its frames (velib.qc.to_file): after the hook from 16 Nov (config/brand-palette.json), in front of the
cut before. The sting gets its own row in beats.<cut>.jpg, and the cuts into and out of it are rows of cuts.<cut>.jpg.

It makes no judgement and blocks nothing.
"""
from __future__ import annotations

import subprocess
from pathlib import Path

from .common import ffmpeg, load_json, sha256_file, write_json
from .qc import lead_frames, sting_at, to_file

STRIP_EVERY_S = 0.5
PER_BEAT = 8
EVENT_OFFSETS = (-2, 2, 5, 8, 10, 12)
CUT_OFFSETS = tuple(range(-8, 9))
MAX_ROWS = 30
TILE_W = 160
HARDEST_EVERY = 3        # every third frame of the hardest beat
HARDEST_PER_ROW = 10
READ_W = 960             # a fully built beat, wide enough to read its words
READ_PER_ROW = 2
LANDED = 10              # frames an entrance has to land (the signed floor's longest settle)
BEFORE_HANDOVER = 2      # a built frame stays this far before the beat hands over
LABEL_H = 18
HEARD = 'measured; not heard'
QC_ROWS = ('motion.change_density', 'motion.longest_still', 'motion.periodicity', 'loudness.integrated', 'loudness.true_peak',
           'loudness.long_silence', 'audio.bed', 'audio.bed_continuity', 'sync.av_xcorr', 'joins.in_gaps', 'joins.decoder',
           'captions.clock', 'captions.render', 'captions.ocr', 'words.lost', 'channel.safe_zones', 'audio.voice', 'opening',
           'beats.handover_in_gaps', 'ground.not_bare', 'music.beats',
           # The page and craft checks (config/ve/page-checks.json): warnings until each is enforced.
           'page.layout', 'page.contrast', 'page.reading_hold', 'page.text_size', 'motion.dead_stretch', 'opening.first_frame')


def frames_at(video: Path, numbers: list[int], width: int = TILE_W):
    """The cut's frames at these indexes, as RGB arrays, scaled to width; the same index may be asked for twice."""
    import numpy as np  # noqa: PLC0415
    wanted = sorted(set(n for n in numbers if n >= 0))
    if not wanted:
        return {}
    expr = '+'.join(f'eq(n\\,{n})' for n in wanted)
    raw = subprocess.run([ffmpeg(), '-v', 'error', '-i', str(video), '-vf', f"select='{expr}',scale={width}:-2",
                          '-fps_mode', 'passthrough', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'],
                         capture_output=True, check=True).stdout
    height = _scaled_height(video, width)
    size = width * height * 3
    got = [np.frombuffer(raw[k * size:(k + 1) * size], np.uint8).reshape(height, width, 3) for k in range(len(raw) // size)]
    return dict(zip(wanted, got))


def _scaled_height(video: Path, width: int) -> int:
    out = subprocess.run([ffmpeg(), '-v', 'error', '-i', str(video), '-frames:v', '1', '-vf', f'scale={width}:-2',
                          '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True, check=True).stdout
    return len(out) // (width * 3)


def sheet(rows: list[tuple[str, list[int]]], frames: dict, target: Path, last_frame: int) -> Path:
    """A grid: one labelled row per (title, frame indexes); a frame past the cut's end is left blank."""
    from PIL import Image, ImageDraw  # noqa: PLC0415
    rows = rows[:MAX_ROWS]
    sample = next(iter(frames.values()))
    tile_h, tile_w = sample.shape[0], sample.shape[1]
    columns = max(len(numbers) for _, numbers in rows)
    image = Image.new('RGB', (tile_w * columns, (tile_h + 2 * LABEL_H) * len(rows)), (24, 24, 24))
    draw = ImageDraw.Draw(image)
    for r, (title, numbers) in enumerate(rows):
        top = r * (tile_h + 2 * LABEL_H)
        draw.text((4, top + 2), title[:90], fill=(235, 235, 235))
        for c, n in enumerate(numbers):
            left = c * tile_w
            if 0 <= n <= last_frame and n in frames:
                image.paste(Image.fromarray(frames[n]), (left, top + LABEL_H))
            draw.text((left + 4, top + LABEL_H + tile_h + 2), f'f{n}' if 0 <= n <= last_frame else '-', fill=(200, 200, 200))
    target.parent.mkdir(parents=True, exist_ok=True)
    image.save(target, quality=85)
    return target


def last_frame(props: dict) -> int:
    """The finished file's last frame: the sting's frames in front of the cut, then the cut."""
    return lead_frames(props) + int(props.get('durationFrames') or 0) - 1


def beat_rows(props: dict) -> list[tuple[str, list[int]]]:
    fps = props.get('fps', 30)
    step = max(1, round(STRIP_EVERY_S * fps))
    lead, at = lead_frames(props), sting_at(props)
    out = []
    for beat in props.get('beats') or []:
        first, last = to_file(beat['fromFrame'], props), to_file(beat['toFrame'], props, end=True) - 1
        picks = list(range(first, last + 1, step))[:PER_BEAT] or [first]
        out.append((f"beat {beat['id']} ({beat.get('layout', '')}) f{first}-f{last}", picks))
    if lead:
        # The sting's own row, where it plays: after the hook (atFrame), or in front of the cut on one made before 16 Nov.
        sting = props.get('sting') or {}
        picks = list(range(at, at + lead, step))[:PER_BEAT - 1] + [at + lead - 1]
        row = (f"intro sting ({sting.get('series', '?')}) f{at}-f{at + lead - 1}", sorted(set(picks)))
        out.insert(next((i for i, b in enumerate(props.get('beats') or []) if int(b['fromFrame']) >= at), len(out)), row)
    return out


def word_at(props: dict, frame: int) -> str | None:
    """The caption word he says at this frame of the cut's own clock: the last word that starts at or before it."""
    said = [(int(w['atFrame']), str(w.get('text') or '')) for page in props.get('captions') or []
            for w in page.get('words') or [] if 'atFrame' in w]
    before = [text for at, text in sorted(said) if at <= frame]
    return before[-1] if before else None


def event_rows(props: dict) -> list[tuple[str, list[int]]]:
    by_frame: dict[int, list[str]] = {}
    words: dict[int, str | None] = {}
    for event in props.get('events') or []:
        at = to_file(event['atFrame'], props)
        by_frame.setdefault(at, []).append(f"{event.get('obj', '?')} {event.get('verb', '?')}")
        words.setdefault(at, word_at(props, int(event['atFrame'])))
    return [(f'f{at}' + (f' "{words[at]}"' if words.get(at) else '') + ': ' + ', '.join(names),
             [at + k for k in EVENT_OFFSETS]) for at, names in sorted(by_frame.items())]


def cut_frames(props: dict, edl: dict | None) -> list[tuple[int, str]]:
    """Each cut on the file's clock: the sting to his face first on a cut that opens on it, then each beat boundary and
    each join between takes (the EDL's at_frame is on the cut's own clock, like the props)."""
    lead, sting = lead_frames(props), sting_at(props)
    cuts = {to_file(b['fromFrame'], props): f"beat {b['id']}" for b in (props.get('beats') or [])[1:]}
    if lead:
        if sting:
            cuts[sting] = 'hook > intro sting'
        cuts[sting + lead] = 'intro sting > his face' if not sting else (cuts.get(sting + lead, '') + ' (intro sting > his face)').strip()
    for join in (edl or {}).get('joins') or []:
        at = to_file(join['at_frame'], props)
        cuts[at] = (cuts[at] + ' + take join') if at in cuts else f"take join {join['from']['take']} > {join['to']['take']}"
    return sorted(cuts.items())


def cut_rows(props: dict, edl: dict | None) -> list[tuple[str, list[int]]]:
    return [(f'cut at f{at}: {what}', [at + k for k in CUT_OFFSETS]) for at, what in cut_frames(props, edl)]


def cut_offsets_words() -> str:
    """How the cut sheet samples each cut, in words for the packet: "every frame from -8 to +8"."""
    lo, hi = min(CUT_OFFSETS), max(CUT_OFFSETS)
    if list(CUT_OFFSETS) == list(range(lo, hi + 1)):
        return f'every frame from {lo:+d} to {hi:+d}'
    return 'frames ' + ', '.join(f'{k:+d}' if k else '0' for k in CUT_OFFSETS)


def _beat_frames(props: dict, beat: dict) -> tuple[int, int]:
    """A beat's first and last frame on the file's clock."""
    return to_file(beat['fromFrame'], props), to_file(beat['toFrame'], props, end=True) - 1


def hardest_beat(props: dict, spec: dict | None = None, cut: str | None = None) -> tuple[str, str] | None:
    """(beat id, why): the proof's own rule on the spec (velib.proof.hardest_beat) when the spec is given; without it,
    the beat whose events move the most different objects, then the longest, then the first."""
    beats = props.get('beats') or []
    if not beats:
        return None
    if spec and cut in (spec.get('cuts') or {}):
        from . import proof  # noqa: PLC0415
        try:
            beat_id, rule = proof.hardest_beat(spec, cut, props)
            if any(b['id'] == beat_id for b in beats):
                return beat_id, rule
        except (ValueError, KeyError, TypeError):
            pass
    scored = []
    for index, beat in enumerate(beats):
        moving = {e.get('obj') for e in props.get('events') or [] if beat['fromFrame'] <= e['atFrame'] < beat['toFrame']}
        scored.append((len(moving), beat['toFrame'] - beat['fromFrame'], -index, beat['id']))
    best = max(scored)
    return best[3], f'most objects moving ({best[0]}), then the longest'


def hardest_rows(props: dict, spec: dict | None = None, cut: str | None = None) -> list[tuple[str, list[int]]]:
    """Every third frame of the hardest beat, ten a row."""
    found = hardest_beat(props, spec, cut)
    if found is None:
        return []
    beat_id, rule = found
    beat = next(b for b in props['beats'] if b['id'] == beat_id)
    first, last = _beat_frames(props, beat)
    picks = list(range(first, last + 1, HARDEST_EVERY)) or [first]
    rows = [picks[i:i + HARDEST_PER_ROW] for i in range(0, len(picks), HARDEST_PER_ROW)]
    return [(f'hardest beat {beat_id} f{row[0]}-f{row[-1]}, one frame in {HARDEST_EVERY} ({rule})', row) for row in rows]


def built_frame(props: dict, beat: dict) -> int:
    """The frame a beat is fully built: every move in it has had LANDED frames to land, and it has not started to hand
    over (BEFORE_HANDOVER frames before its end). A beat too short for both shows its last such frame."""
    first, last = _beat_frames(props, beat)
    moves = [to_file(e['atFrame'], props) for e in props.get('events') or []
             if beat['fromFrame'] <= e['atFrame'] < beat['toFrame']]
    want = max([first + LANDED] + [at + LANDED for at in moves])
    return max(first, min(want, last - BEFORE_HANDOVER))


def read_rows(props: dict) -> list[tuple[str, list[int]]]:
    """Each beat once fully built, READ_PER_ROW to a row, each named with its frame in the row's title."""
    built = [(beat['id'], built_frame(props, beat)) for beat in props.get('beats') or []]
    rows = [built[i:i + READ_PER_ROW] for i in range(0, len(built), READ_PER_ROW)]
    return [('built: ' + ' | '.join(f'{beat_id} f{at}' for beat_id, at in row), [at for _, at in row]) for row in rows]


def reference_numbers(spec: dict) -> dict:
    """Each board reference's grammar card (ve study, velib.study) when one sits beside its video: what the reference
    does in numbers, for the Critic to compare with the cut. Never a target."""
    from . import refgate, study  # noqa: PLC0415
    out = {}
    for ref in (spec.get('brand') or {}).get('references') or []:
        try:
            card = refgate.resolve(ref, fetch=lambda *_: None).with_suffix('.grammar.json')
        except (ValueError, KeyError):
            continue
        if card.is_file():
            data = load_json(card)
            out[ref.get('card') or card.stem] = {'note': study.NOTE, **{k: data.get(k) for k in (
                'duration_s', 'cuts_per_minute', 'change_density', 'longest_still_s', 'pace', 'zooms', 'loudness_lufs', 'speech')}}
    return out


def numbers(props: dict, qc: dict) -> dict:
    """QC's measures for the Critic, copied, with motion's still runs placed in their beats."""
    checks = qc.get('checks') or {}
    rows = {name: checks[name] for name in QC_ROWS if name in checks}
    fps = props.get('fps', 30)
    beats = []
    runs = (checks.get('motion.longest_still') or {}).get('runs') or []
    # QC measured the still runs on the file, so each beat is placed on the file's clock, after the sting.
    for beat in props.get('beats') or []:
        start, end = to_file(beat['fromFrame'], props) / fps, to_file(beat['toFrame'], props, end=True) / fps
        still = [run for run in runs if start <= run[0] < end]
        beats.append({'beat': beat['id'], 'from_s': round(start, 2), 'to_s': round(end, 2),
                      'still_runs_s': still, 'longest_still_s': max([run[1] for run in still], default=0)})
    return {'label': HEARD, 'video_sha256': qc.get('sha256'), 'measured_pass': qc.get('measured_pass'),
            'complete': qc.get('complete'), 'checks': rows, 'beats': beats,
            'note': 'Numbers QC took on this file. They describe the cut; they are not the Critic hearing it.'}


def write(cut: str, directory: Path, video: Path, props: dict, qc: dict, edl: dict | None = None,
          spec: dict | None = None) -> list[Path]:
    """Write the five sheets and numbers.<cut>.json beside the cut's QC record; return their paths."""
    directory, video = Path(directory), Path(video)
    if qc.get('sha256') and qc['sha256'] != sha256_file(video):
        raise ValueError(f'the QC record for {cut} is for another file: run ve qc on this cut first')
    last = last_frame(props)
    kinds = (('beats', beat_rows(props)), ('events', event_rows(props)), ('cuts', cut_rows(props, edl)),
             ('hardest', hardest_rows(props, spec, cut)))
    wanted = [n for _, rows in kinds for _, numbers_ in rows[:MAX_ROWS] for n in numbers_ if 0 <= n <= last]
    frames = frames_at(video, wanted)
    out = []
    for kind, rows in kinds:
        if rows and frames:
            out.append(sheet(rows, frames, directory / f'{kind}.{cut}.jpg', last))
    # Each beat fully built, at a width its words can be read: a second, larger read of the file.
    reading = read_rows(props)
    large = frames_at(video, [n for _, numbers_ in reading[:MAX_ROWS] for n in numbers_ if 0 <= n <= last], width=READ_W)
    if reading and large:
        out.append(sheet(reading, large, directory / f'read.{cut}.jpg', last))
    figures = numbers(props, qc)
    if spec:
        figures['references'] = reference_numbers(spec)
    out.append(write_json(directory / f'numbers.{cut}.json', figures))
    return out


def load_for(directory: Path, cut: str) -> tuple[dict, dict | None]:
    props = load_json(Path(directory) / f'props.{cut}.json')
    edl_path = Path(directory) / f'edl.{cut}.json'
    return props, (load_json(edl_path) if edl_path.is_file() else None)
