"""Two review strips for the Critic, made from the finished file (ve critic inputs; ve strips).

  across.<cut>.jpg   five frames spread evenly across the whole cut, in one row: the cut at a glance, start to end;
  phone.<cut>.jpg    each beat's key frame at 360 px wide, the width of a phone screen held upright, so the Critic
                     reads every beat at the size most viewers see it and can tell which words are too small.

They add to the sheets velib.critic_inputs already writes (frames around each cut, each move as it lands, the hardest
beat, each beat fully built at 960 px). They are for reading quickly and judge nothing. They never replace the
full-size frames the motion floor asks for before a cut reaches Krish (docs/ve/cards/library/MOTION-FLOOR.md,
section 4, step 11: "Contact strips do not count").
"""
from __future__ import annotations

from pathlib import Path

ACROSS = 5               # frames across the whole cut
ACROSS_W = 216           # px wide each (five fit a 1080 px row)
PHONE_W = 360            # px wide: a phone screen held upright
PHONE_PER_ROW = 3


def across_frames(last_frame: int, count: int = ACROSS) -> list[int]:
    """`count` frame numbers at the middle of each equal part of the file (10%, 30%, 50%, 70% and 90% for five)."""
    total = int(last_frame) + 1
    if total < 1:
        return []
    return [min(total - 1, int((i + 0.5) * total / count)) for i in range(count)]


def key_frames(props: dict) -> list[tuple[str, int]]:
    """Each beat's key frame on the finished file's clock: the beat's own keyFrame when the props name one, else the
    frame it is fully built (velib.critic_inputs.built_frame)."""
    from .critic_inputs import built_frame  # noqa: PLC0415
    from .qc import to_file  # noqa: PLC0415
    out = []
    for beat in props.get('beats') or []:
        key = beat.get('keyFrame')
        inside = key is not None and int(beat['fromFrame']) <= int(key) < int(beat['toFrame'])
        out.append((beat['id'], to_file(int(key), props) if inside else built_frame(props, beat)))
    return out


def write(cut: str, directory: Path | str, video: Path | str, props: dict) -> list[Path]:
    """Write across.<cut>.jpg and phone.<cut>.jpg into `directory`; return the files written."""
    from .critic_inputs import frames_at, last_frame, sheet  # noqa: PLC0415
    directory, video = Path(directory), Path(video)
    last = last_frame(props)
    out = []
    numbers = across_frames(last)
    frames = frames_at(video, numbers, ACROSS_W)
    if numbers and frames:
        out.append(sheet([(f'across the cut: {len(numbers)} frames, start to end', numbers)], frames,
                         directory / f'across.{cut}.jpg', last))
    keys = [(beat_id, at) for beat_id, at in key_frames(props) if 0 <= at <= last]
    large = frames_at(video, [at for _, at in keys], PHONE_W)
    if keys and large:
        rows = [keys[i:i + PHONE_PER_ROW] for i in range(0, len(keys), PHONE_PER_ROW)]
        out.append(sheet([(f'key frames at {PHONE_W} px: ' + ' | '.join(f'{b} f{at}' for b, at in row), [at for _, at in row])
                          for row in rows], large, directory / f'phone.{cut}.jpg', last))
    return out
