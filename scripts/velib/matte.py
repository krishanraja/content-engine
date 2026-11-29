"""The subject matte of a take: offline, no generation, no spend (ve matte; shot grammar step 5, depth).

Run: python scripts/ve.py matte <piece|spec> [--cut CUT] [--engine rvm|mediapipe] [--echo], or
python -m velib.matte TAKE OUT_DIR (PYTHONPATH=scripts).

Two engines (config/ve/matte.json; Ruling, Krish, 2026-11-29: the cut-out engine is RVM): `mediapipe` (the default
until Krish says yes on the mocks) and `rvm` (velib/matte_rvm.py, Robust Video Matting's ONNX weights, pinned by
sha256, run as a separate tool). Each engine has its own cache folder, .ve-work/mattes/<sha256>/<engine>/, and its own
subject recipe: MediaPipe's probability is clipped and eroded (below); RVM's alpha passes through unchanged and its
`fgr` gives the subject's colour.

The Athletic's numbers sit behind the presenter (study shot 5); Krish's anchor cuts need the same: a hero number or the
title at head height, behind him, while he talks. That needs a per-frame matte of his take. This makes one with
MediaPipe's bundled selfie model (a candidate: its edges on fast hands are soft, so they are clipped, below), and writes,
cached by the take's sha256 under .ve-work/mattes/<sha256>/<engine>/:

- matte.mp4: the model's probability, lossless 8-bit gray, one frame for every frame of the take;
- subject.mov: his take with the matte as its alpha (ProRes 4444), which the renderer lays over the type plates, so the
  type is behind him and in front of the wall (`props.matte`, FormatMaster's depth layer);
- matte.json: the model and its sha256, the take's sha256, the subject's sha256, the clip thresholds, the mean edge
  confidence (diagnostic only), and his silhouette on every frame (`profile`: for each band of PROFILE_STEP rows, the
  first and last column he fills, or null), which compile reads to keep cards off his torso and hands (anchor's body
  keep-out) and lint reads to know a take has a matte; and `head_solid` on every frame, the share of filled pixels
  between his edges in the head rows (0 to 1), so a caption set behind his head is refused where type would show
  through holes in him (config/ve/depth-captions.json `head_solid_min`);
- echo/ (ensure(echo=True), echo_tiles): 12 halftone duotone tiles of his own frames, ink dots on cream, and
  tiles.json, for the canvas echo-grid ground.

The halo. Fast hand motion blurs the model's edge into a soft fringe. The subject's alpha is the probability clipped
to [ALPHA_LO, ALPHA_HI] and stretched (the matte's confidence: a pixel the model is unsure of is not him), then eroded
one pixel, so a fringe never carries the wall over the type; and the type is set behind his head and torso, where the
matte is surest, not where his hands move (kit/depth.ts). Edge quality on hair and hands stays an operator gate.
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
from functools import lru_cache
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
CACHE = ROOT / '.ve-work' / 'mattes'
CONFIG = ROOT / 'config' / 've' / 'matte.json'
BRAND = ROOT / 'config' / 've' / 'brand-tokens.json'
ALPHA_LO, ALPHA_HI = 0.45, 0.80      # the confidence clip: a probability under 0.45 is not him, over 0.80 is
ERODE_PX = 1
PROFILE_STEP = 40                    # rows per silhouette band
HEAD_ROWS = 0.13                     # the head rows, as depth.HEAD_ROWS: the silhouette's top 13% of the take's height
VERSION = 2                          # bump when the subject or profile recipe changes: the cache is rebuilt


@lru_cache(maxsize=1)
def settings() -> dict:
    return json.loads(CONFIG.read_text(encoding='utf-8'))


def engine_names() -> list[str]:
    """The engines, the default first."""
    first = default_engine()
    return [first] + [name for name in settings()['engines'] if name != first]


def default_engine() -> str:
    name = os.environ.get('VE_MATTE_ENGINE') or settings()['default_engine']
    if name not in settings()['engines']:
        raise ValueError(f'unknown matte engine {name!r} (config/ve/matte.json has {", ".join(settings()["engines"])})')
    return name


def resolve(engine: str | None) -> str:
    name = engine or default_engine()
    if name not in settings()['engines']:
        raise ValueError(f'unknown matte engine {name!r} (config/ve/matte.json has {", ".join(settings()["engines"])})')
    return name


def passthrough(engine: str) -> bool:
    """True when the engine's alpha is used as it is (RVM), False when it is clipped and eroded (MediaPipe)."""
    return settings()['engines'][engine].get('alpha') == 'passthrough'


def _sha(path) -> str:
    digest = hashlib.sha256()
    with open(path, 'rb') as handle:
        for block in iter(lambda: handle.read(1 << 20), b''):
            digest.update(block)
    return digest.hexdigest()


def validate_mask(mask, shape):
    mask = np.asarray(mask)
    if mask.shape != shape or not np.isfinite(mask).all() or np.any((mask < 0) | (mask > 1)):
        raise ValueError('invalid segmentation probabilities or dimensions')
    if not np.any(mask >= 0.5):
        raise ValueError('frame has no subject; no output written')
    # Diagnostic only: uncertainty near the threshold is not a hair/hand accuracy score.
    edge = mask[(mask > 0.05) & (mask < 0.95)]
    return float(np.mean(np.abs(edge - 0.5) * 2)) if edge.size else 0.0


def clip_alpha(prob: np.ndarray, lo: float = ALPHA_LO, hi: float = ALPHA_HI, erode: int = ERODE_PX) -> np.ndarray:
    """The subject's alpha (0 to 255) from the model's probability (0 to 1 or 0 to 255): the halo clipped by confidence,
    then eroded `erode` pixels so a soft fringe never carries the wall over the type behind him."""
    p = np.asarray(prob, dtype=np.float32)
    if p.max(initial=0) > 1.0:
        p = p / 255.0
    a = np.clip((p - lo) / max(hi - lo, 1e-6), 0.0, 1.0)
    for _ in range(max(0, erode)):
        padded = np.pad(a, 1, mode='edge')
        a = np.minimum.reduce([padded[1:-1, 1:-1], padded[:-2, 1:-1], padded[2:, 1:-1], padded[1:-1, :-2], padded[1:-1, 2:]])
    return np.rint(a * 255).astype(np.uint8)


def silhouette(alpha: np.ndarray, step: int = PROFILE_STEP) -> list:
    """For each band of `step` rows: [first column, last column] where he is (alpha at least half), or None."""
    on = np.asarray(alpha) >= 128
    out = []
    for y in range(0, on.shape[0], step):
        cols = np.flatnonzero(on[y:y + step].any(axis=0))
        out.append([int(cols[0]), int(cols[-1])] if cols.size else None)
    return out


def head_solid(alpha: np.ndarray, step: int = PROFILE_STEP, head_rows: float = HEAD_ROWS) -> float:
    """The share of filled pixels (alpha at least half) between his first and last column on each row of his head rows:
    the bands from his first band down HEAD_ROWS of the frame's height, as depth.head_of reads them. 1.0 is a solid
    head; holes in the matte (or between strands of hair) lower it. 0.0 when he is not in the frame."""
    on = np.asarray(alpha) >= 128
    rows = np.flatnonzero(on.any(axis=1))
    if not rows.size:
        return 0.0
    first = (int(rows[0]) // step) * step
    block = on[first:first + max(1, round(head_rows * on.shape[0] / step)) * step]
    filled_rows = block.any(axis=1)
    block = block[filled_rows]
    if not block.size:
        return 0.0
    width = block.shape[1]
    left = block.argmax(axis=1)
    right = width - 1 - block[:, ::-1].argmax(axis=1)
    span = int((right - left + 1).sum())
    return round(float(block.sum()) / span, 4) if span else 0.0


def _probe(take: Path) -> tuple[int, int, str]:
    info = json.loads(subprocess.check_output(['ffprobe', '-v', 'error', '-select_streams', 'v:0',
        '-show_streams', '-of', 'json', str(take)]))['streams'][0]
    if info['avg_frame_rate'] != info['r_frame_rate']:
        raise ValueError('variable-rate take must be conformed before matting')
    return info['width'], info['height'], info['r_frame_rate']


def _frames(path: Path, width: int, height: int, channels: int):
    fmt = {1: 'gray', 3: 'rgb24'}[channels]
    decoder = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', str(path), '-map', '0:v:0', '-fps_mode', 'passthrough',
                                '-f', 'rawvideo', '-pix_fmt', fmt, '-'], stdout=subprocess.PIPE)
    size = width * height * channels
    try:
        while True:
            data = decoder.stdout.read(size)
            if not data:
                break
            if len(data) != size:
                raise ValueError('truncated decoded frame')
            yield np.frombuffer(data, dtype=np.uint8).reshape((height, width) if channels == 1 else (height, width, 3))
        if decoder.wait():
            raise ValueError(f'decode failed: {path}')
    finally:
        decoder.stdout.close()
        if decoder.poll() is None:
            decoder.terminate()
        decoder.wait()


def make_matte(take_media, out_dir, name: str | None = None):
    """Write <name>.matte.mp4 (lossless 8-bit gray) and <name>.matte.json after every frame succeeds.

    Requires MediaPipe's legacy bundled SelfieSegmentation API. New Tasks-only installs fail explicitly rather than
    downloading an unpinned replacement model (set VE_MATTE_PYTHON to an interpreter that has it; ve matte runs it).
    """
    import mediapipe as mp
    take = Path(take_media)
    model = Path(mp.__file__).parent / 'modules/selfie_segmentation/selfie_segmentation.tflite'
    if not model.is_file() or not hasattr(mp, 'solutions'):
        raise RuntimeError('bundled MediaPipe SelfieSegmentation unavailable; no network fallback')
    width, height, fps = _probe(take)
    out = Path(out_dir)
    if not out.is_dir():
        raise ValueError('output directory must already exist')
    stem = name or take.stem
    with tempfile.TemporaryDirectory(dir=out) as scratch:
        raw_path = Path(scratch) / 'alpha.gray'
        count, confidence = 0, 0.0
        with mp.solutions.selfie_segmentation.SelfieSegmentation(model_selection=0) as segmenter, raw_path.open('wb') as raw:
            for rgb in _frames(take, width, height, 3):
                mask = segmenter.process(rgb).segmentation_mask
                confidence += validate_mask(mask, (height, width))
                raw.write(np.rint(mask * 255).astype(np.uint8).tobytes())
                count += 1
        if not count:
            raise ValueError('take decode failed or empty')
        video = Path(scratch) / 'matte.mp4'
        subprocess.run(['ffmpeg', '-v', 'error', '-f', 'rawvideo', '-pixel_format', 'gray',
            '-video_size', f'{width}x{height}', '-framerate', fps, '-i', str(raw_path),
            '-c:v', 'libx264', '-qp', '0', '-pix_fmt', 'gray', str(video)], check=True)
        report = {'engine': 'mediapipe', 'model': 'MediaPipe SelfieSegmentation general (candidate)', 'model_sha256': _sha(model),
            'frames': count, 'fps': fps, 'width': width, 'height': height, 'sha256': _sha(video),
            'take_sha256': _sha(take), 'mean_edge_confidence': confidence / count,
            'status': 'unverified', 'edge_quality': 'hair and hands require measured review; confidence is diagnostic only',
            'smear_receipt': None, 'proposed_model_if_edges_fail': 'SAM 2.1 Tiny (requires Krish approval)'}
        metadata = Path(scratch) / 'matte.json'
        metadata.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
        video.replace(out / f'{stem}.matte.mp4')
        metadata.replace(out / f'{stem}.matte.json')
        return report


def make_subject(take_media, matte_media, out_path, *, engine: str = 'mediapipe', colour_media=None) -> dict:
    """His take with the matte as alpha (ProRes 4444, yuva444p10le), his silhouette and his head_solid on every frame.
    MediaPipe's probability is clipped and eroded; a passthrough engine's alpha (RVM) is used unchanged, and its colour
    comes from `colour_media` (RVM's fgr) when given, else from the take."""
    take, matte = Path(take_media), Path(matte_media)
    width, height, fps = _probe(take)
    mw, mh, _ = _probe(matte)
    if (mw, mh) != (width, height):
        raise ValueError('the matte is not the take\'s size')
    colour = Path(colour_media) if colour_media is not None else take
    if colour != take and _probe(colour)[:2] != (width, height):
        raise ValueError('the colour source is not the take\'s size')
    keep = passthrough(engine)
    out = Path(out_path)
    encoder = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgba', '-s', f'{width}x{height}',
                                '-framerate', fps, '-i', '-', '-c:v', 'prores_ks', '-profile:v', '4444', '-pix_fmt', 'yuva444p10le',
                                '-alpha_bits', '16', '-vendor', 'apl0', str(out)], stdin=subprocess.PIPE)
    profile, solid, count = [], [], 0
    try:
        for rgb, prob in zip(_frames(colour, width, height, 3), _frames(matte, width, height, 1)):
            alpha = np.asarray(prob, dtype=np.uint8) if keep else clip_alpha(prob)
            rgba = np.dstack([rgb * (alpha[..., None] > 0), alpha])
            encoder.stdin.write(rgba.astype(np.uint8).tobytes())
            profile.append(silhouette(alpha))
            solid.append(head_solid(alpha))
            count += 1
    finally:
        encoder.stdin.close()
        if encoder.wait():
            raise ValueError('subject encode failed')
    if not count:
        raise ValueError('no frames in the subject')
    return {'frames': count, 'profile': profile, 'profile_step': PROFILE_STEP, 'head_solid': solid}


def cache_dir(take_sha: str, root: Path = CACHE, engine: str | None = None) -> Path:
    """The engine's cache folder for these take bytes. With no engine: the folder of the first engine (the default
    first) that has a record there, else the default engine's."""
    base = Path(root) / take_sha
    if engine:
        return base / resolve(engine)
    for name in engine_names():
        if (base / name / 'matte.json').is_file():
            return base / name
    return base / default_engine()


def _read(folder: Path, sha: str, engine: str) -> dict | None:
    path = folder / 'matte.json'
    if not path.is_file():
        return None
    try:
        record = json.loads(path.read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return None
    if (record.get('take_sha256') != sha or record.get('version') != VERSION or not (folder / 'subject.mov').is_file()
            or not (folder / 'matte.mp4').is_file()):
        return None
    found = {**record, 'engine': record.get('engine') or engine, 'dir': str(folder),
             'subject': str(folder / 'subject.mov'), 'matte': str(folder / 'matte.mp4')}
    tiles = folder / 'echo' / 'tiles.json'
    if record.get('echo') and tiles.is_file():
        manifest = json.loads(tiles.read_text(encoding='utf-8'))
        found['echo_tiles'] = [str(tiles.parent / t['file']) for t in manifest['tiles']]
    return found


def cached(take_media, root: Path = CACHE, take_sha: str | None = None, engine: str | None = None) -> dict | None:
    """The cached matte record for these take bytes, or None when there is none or it is stale. With an engine, only
    that engine's; with none, the first engine's that has one (the default first). A version-1 record (the old layout,
    .ve-work/mattes/<sha256>/matte.json) is stale: it is made again."""
    sha = take_sha or _sha(take_media)
    for name in ([resolve(engine)] if engine else engine_names()):
        found = _read(Path(root) / sha / name, sha, name)
        if found:
            return found
    return None


def ensure(take_media, root: Path = CACHE, *, from_matte: Path | None = None, engine: str | None = None,
           echo: bool = False) -> dict:
    """Make (or reuse) the matte of a take with one engine, cached by its sha256 under <root>/<sha256>/<engine>/.
    `from_matte` reuses a gray matte already made for these exact bytes (its json beside it must name the take's sha256,
    and its engine, when it names one, must be this one). `echo` also writes the echo tiles (echo_tiles)."""
    take = Path(take_media)
    name = resolve(engine)
    sha = _sha(take)
    found = cached(take, root, sha, name)
    if found:
        if echo and not found.get('echo_tiles'):
            found = _add_echo(take, Path(found['dir']))
        return {**found, 'cached': True}
    folder = cache_dir(sha, root, name)
    folder.mkdir(parents=True, exist_ok=True)
    colour = None
    if from_matte is not None:
        meta = json.loads(Path(from_matte).with_suffix('.json').read_text(encoding='utf-8'))
        if meta.get('take_sha256') != sha:
            raise ValueError(f'{from_matte} is the matte of other bytes (take {meta.get("take_sha256", "?")[:12]}, not {sha[:12]})')
        if meta.get('engine', name) != name:
            raise ValueError(f'{from_matte} was made by {meta["engine"]}, not {name}')
        shutil.copyfile(from_matte, folder / 'matte.mp4')
        report = meta
    elif name == 'rvm':
        from . import matte_rvm  # noqa: PLC0415
        report = matte_rvm.make_matte(take, folder, name='take')
        (folder / 'take.matte.mp4').replace(folder / 'matte.mp4')
        colour = folder / 'fgr.mkv'
        (folder / 'take.fgr.mkv').replace(colour)
        (folder / 'take.matte.json').unlink()
    else:
        report = make_matte(take, folder, name='take')
        (folder / 'take.matte.mp4').replace(folder / 'matte.mp4')
        (folder / 'take.matte.json').unlink()
    subject = make_subject(take, folder / 'matte.mp4', folder / 'subject.mov', engine=name, colour_media=colour)
    if colour is not None:
        colour.unlink()
    if subject['frames'] != report['frames']:
        raise ValueError(f'the subject has {subject["frames"]} frames and the matte {report["frames"]}')
    keep = passthrough(name)
    record = {**report, 'engine': name, 'version': VERSION, 'take_sha256': sha, 'sha256': _sha(folder / 'matte.mp4'),
              'subject_sha256': _sha(folder / 'subject.mov'), 'alpha': 'passthrough' if keep else 'clip',
              'alpha_clip': None if keep else [ALPHA_LO, ALPHA_HI], 'erode_px': 0 if keep else ERODE_PX,
              'subject_colour': 'fgr' if colour is not None else 'take',
              'profile_step': subject['profile_step'], 'profile': subject['profile'],
              'head_rows': HEAD_ROWS, 'head_solid': subject['head_solid']}
    (folder / 'matte.json').write_text(json.dumps(record) + '\n', encoding='utf-8')
    found = _add_echo(take, folder) if echo else _read(folder, sha, name)
    return {**found, 'cached': False}


def _add_echo(take: Path, folder: Path) -> dict:
    """Write the echo tiles into <folder>/echo/ and mark the record; returns the record as cached() reads it."""
    echo_tiles(take, folder / 'echo', matte_media=folder / 'matte.mp4')
    path = folder / 'matte.json'
    record = json.loads(path.read_text(encoding='utf-8'))
    record['echo'] = 'echo/tiles.json'
    path.write_text(json.dumps(record) + '\n', encoding='utf-8')
    return _read(folder, record['take_sha256'], record.get('engine') or folder.name)


# ---------------------------------------------------------------------------------------------------------- echo tiles

def _colours() -> tuple[tuple[int, int, int], tuple[int, int, int]]:
    tokens = json.loads(BRAND.read_text(encoding='utf-8'))['colours']
    rgb = lambda hexa: tuple(int(hexa.lstrip('#')[i:i + 2], 16) for i in (0, 2, 4))  # noqa: E731
    return rgb(tokens['ink']), rgb(tokens['cream'])


def _duration(path: Path) -> float:
    out = subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0',
                                   str(path)], text=True)
    return float(out.strip())


def _grab(path: Path, seconds: float, width: int, height: int, channels: int) -> np.ndarray:
    fmt = {1: 'gray', 3: 'rgb24'}[channels]
    data = subprocess.check_output(['ffmpeg', '-v', 'error', '-ss', f'{seconds:.4f}', '-i', str(path), '-map', '0:v:0',
                                    '-frames:v', '1', '-f', 'rawvideo', '-pix_fmt', fmt, '-'])
    if len(data) != width * height * channels:
        raise ValueError(f'no frame at {seconds:.2f}s in {path}')
    return np.frombuffer(data, dtype=np.uint8).reshape((height, width) if channels == 1 else (height, width, 3))


def _square(height: int, width: int, alpha: np.ndarray | None) -> tuple[int, int, int]:
    """A square crop (top, left, side): centred on him when the matte finds him, else on the frame's upper middle."""
    side = min(height, width)
    cx, cy = width / 2, height * 0.42
    if alpha is not None:
        on = alpha >= 128
        rows, cols = np.flatnonzero(on.any(axis=1)), np.flatnonzero(on.any(axis=0))
        if rows.size and cols.size:
            cx = (cols[0] + cols[-1]) / 2
            cy = rows[0] + side * 0.45
    left = int(round(min(max(cx - side / 2, 0), width - side)))
    top = int(round(min(max(cy - side / 2, 0), height - side)))
    return top, left, side


def halftone(light: np.ndarray, cell: int, ink, cream):
    """A halftone of a square luminance image (0 to 1): an ink dot per cell, its area the cell's darkness, on cream.
    Drawn at twice the size and scaled down, so the dots are smooth; the same input always gives the same pixels."""
    from PIL import Image, ImageDraw  # noqa: PLC0415
    size = light.shape[0]
    scale = 2
    canvas = Image.new('RGB', (size * scale, size * scale), cream)
    draw = ImageDraw.Draw(canvas)
    half = cell / 2
    for y in range(0, size, cell):
        for x in range(0, size, cell):
            dark = 1.0 - float(light[y:y + cell, x:x + cell].mean())
            radius = half * 1.2 * np.sqrt(max(dark, 0.0))
            if radius < 0.5:
                continue
            cx, cy = (x + half) * scale, (y + half) * scale
            r = radius * scale
            draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=ink)
    return canvas.resize((size, size), Image.BOX)   # an average of ink and cream: no ringing, still duotone


def echo_tiles(take_media, out_dir, n: int | None = None, *, matte_media=None, size: int | None = None,
               cell: int | None = None) -> dict:
    """Write n halftone duotone tiles (PNG) of his take from evenly spaced frames, and tiles.json listing them with each
    tile's time and sha256. With a matte, the wall behind him goes to cream, so only he is drawn in dots."""
    from PIL import Image  # noqa: PLC0415
    echo = settings().get('echo', {})
    n = n or echo.get('tiles', 12)
    size = size or echo.get('size', 480)
    cell = cell or echo.get('cell_px', 12)
    take = Path(take_media)
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    width, height, fps = _probe(take)
    num, _, den = fps.partition('/')
    frame = float(den or 1) / float(num)
    duration = _duration(take)
    ink, cream = _colours()
    tiles = []
    for i in range(n):
        seconds = round(min(duration * (i + 0.5) / n, max(duration - 2 * frame, 0.0)), 4)
        rgb = _grab(take, seconds, width, height, 3).astype(np.float32) / 255.0
        light = rgb @ np.array([0.299, 0.587, 0.114], dtype=np.float32)
        alpha = _grab(Path(matte_media), seconds, width, height, 1) if matte_media is not None else None
        if alpha is not None:
            a = alpha.astype(np.float32) / 255.0
            light = light * a + (1.0 - a)
        top, left, side = _square(height, width, alpha)
        crop = Image.fromarray(np.rint(light[top:top + side, left:left + side] * 255).astype(np.uint8), 'L')
        small = np.asarray(crop.resize((size, size), Image.LANCZOS), dtype=np.float32) / 255.0
        name = f'tile-{i:02d}.png'
        halftone(small, cell, ink, cream).save(out / name, format='PNG')
        tiles.append({'file': name, 'time': seconds, 'sha256': _sha(out / name)})
    manifest = {'take_sha256': _sha(take), 'n': n, 'size': size, 'cell_px': cell,
                'ink': '#%02X%02X%02X' % ink, 'cream': '#%02X%02X%02X' % cream,
                'matte': bool(matte_media is not None), 'tiles': tiles}
    (out / 'tiles.json').write_text(json.dumps(manifest, indent=2) + '\n', encoding='utf-8')
    return {**manifest, 'dir': str(out), 'paths': [str(out / t['file']) for t in tiles]}


def _here(engine: str) -> bool:
    """True when this interpreter can run the engine itself."""
    try:
        if engine == 'rvm':
            import onnxruntime  # noqa: F401, PLC0415
            return True
        import mediapipe as mp  # noqa: PLC0415
        return hasattr(mp, 'solutions')
    except ImportError:
        return False


def tool_python(engine: str) -> str | None:
    """The separate interpreter that runs the engine: its env variable (VE_MATTE_PYTHON, VE_RVM_PYTHON), else the tool
    venv under .ve-work/tools/ when it exists."""
    cfg = settings()['engines'][engine]
    python = os.environ.get(cfg.get('python_env', ''))
    if python:
        return python
    default = ROOT / cfg['python_default'] if cfg.get('python_default') else None
    return str(default) if default and default.is_file() else None


def run_ensure(take_media, root: Path = CACHE, *, from_matte: Path | None = None, engine: str | None = None,
               echo: bool = False) -> dict:
    """ensure() here when this interpreter can run the engine (MediaPipe's bundled model, or onnxruntime for RVM), else
    in the engine's tool interpreter (tool_python). Nothing is downloaded."""
    name = resolve(engine)
    found = cached(take_media, root, engine=name)
    if found and (not echo or found.get('echo_tiles')):
        return {**found, 'cached': True}
    if found or from_matte is not None or _here(name):
        return ensure(take_media, root, from_matte=from_matte, engine=name, echo=echo)
    python = tool_python(name)
    if not python:
        env = settings()['engines'][name].get('python_env')
        need = ('onnxruntime and numpy' if name == 'rvm' else "MediaPipe's bundled SelfieSegmentation "
                '(pip install mediapipe==0.10.14)')
        raise RuntimeError(f'{need} is not in this Python; set {env} to one that has it; nothing is downloaded')
    code = ('import json,sys; sys.path.insert(0, sys.argv[1]); from velib import matte; '
            'r = matte.ensure(sys.argv[2], matte.Path(sys.argv[3]), engine=sys.argv[4], echo=sys.argv[5] == "1"); '
            'r.pop("profile", None); r.pop("head_solid", None); print(json.dumps(r))')
    subprocess.run([python, '-c', code, str(ROOT / 'scripts'), str(take_media), str(root), name, '1' if echo else '0'],
                   check=True, stdout=subprocess.DEVNULL)
    found = cached(take_media, root, engine=name)
    if not found:
        raise RuntimeError('the matte interpreter wrote no record')
    return {**found, 'cached': False}


def main():
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('take')
    parser.add_argument('out_dir', nargs='?')
    parser.add_argument('--cache', action='store_true', help='make the cached matte and subject (ensure)')
    parser.add_argument('--engine', help='mediapipe or rvm (default: config/ve/matte.json)')
    parser.add_argument('--echo', action='store_true', help='with --cache, also write the echo tiles')
    args = parser.parse_args()
    try:
        if args.cache:
            record = ensure(args.take, engine=args.engine, echo=args.echo)
            print(record['dir'])
        elif resolve(args.engine) == 'rvm':
            from velib import matte_rvm  # noqa: PLC0415
            matte_rvm.make_matte(args.take, args.out_dir)
        else:
            make_matte(args.take, args.out_dir)
    except (ImportError, RuntimeError, ValueError, OSError, subprocess.SubprocessError) as error:
        parser.exit(1, f'matte: {error}\n')


if __name__ == '__main__':
    main()
