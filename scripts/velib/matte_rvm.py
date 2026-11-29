"""The RVM subject matte: Robust Video Matting's MobileNetV3 weights run through onnxruntime (ve matte --engine rvm).

Ruling (Krish, 2026-11-29): the cut-out engine is RVM, local and free, run as a separate tool. RVM is GPL-3.0, so none
of its code is copied here: this file is our own loop around the published ONNX graph, and the weights and the tool's
venv live under .ve-work/tools/ (never committed). Its numbers are config/ve/matte.json `engines.rvm`.

The graph is recurrent. Each frame goes in as `src` (float32, NCHW, 0 to 1) with the four recurrent states r1i..r4i
(zeros of shape [1,1,1,1] on the first frame) and `downsample_ratio`; it answers `fgr` (his colour, cleaned of the
wall behind his hair), `pha` (his alpha) and r1o..r4o, which feed the next frame. This writes, for one take:

- <name>.matte.mp4: `pha`, lossless 8-bit gray, one frame for every frame of the take (matte.py passes it through
  unchanged as the subject's alpha: no confidence clip, no erode);
- <name>.fgr.mkv: `fgr`, lossless RGB (FFV1), which matte.py uses for the subject's colour so his old wall does not
  fringe his hair on a new ground;
- <name>.matte.json: the engine, the model and its pinned sha256, the ratio, the take's sha256, frames and speed.

Run: python scripts/velib/matte_rvm.py TAKE OUT_DIR, or --fetch to download the pinned weights once. matte.py runs it
through VE_RVM_PYTHON (default .ve-work/tools/rvm/bin/python) when this interpreter has no onnxruntime.
"""
from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
CONFIG = ROOT / 'config' / 've' / 'matte.json'
OUTPUTS = ('fgr', 'pha', 'r1o', 'r2o', 'r3o', 'r4o')


def config() -> dict:
    return json.loads(CONFIG.read_text(encoding='utf-8'))['engines']['rvm']


def _sha(path) -> str:
    digest = hashlib.sha256()
    with open(path, 'rb') as handle:
        for block in iter(lambda: handle.read(1 << 20), b''):
            digest.update(block)
    return digest.hexdigest()


def weights_path(cfg: dict | None = None) -> Path:
    cfg = cfg or config()
    env = os.environ.get(cfg.get('weights_env', 'VE_RVM_WEIGHTS'))
    return Path(env) if env else ROOT / cfg['weights_dir'] / cfg['file']


def verify_weights(path, sha256: str) -> str:
    """The weights' sha256 when it is the pinned one; refuses missing or other bytes."""
    path = Path(path)
    if not path.is_file():
        raise RuntimeError(f'RVM weights missing at {path}; fetch the pinned file once with '
                           'python scripts/velib/matte_rvm.py --fetch')
    got = _sha(path)
    if got != sha256:
        raise ValueError(f'RVM weights at {path} are sha256 {got[:16]}, not the pinned {sha256[:16]}; refused')
    return got


def fetch_weights(cfg: dict | None = None) -> Path:
    """Download the pinned weights to weights_path(), refusing any bytes whose sha256 is not the pinned one."""
    cfg = cfg or config()
    target = weights_path(cfg)
    if target.is_file():
        verify_weights(target, cfg['sha256'])
        return target
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=target.parent, delete=False) as handle:
        partial = Path(handle.name)
        with urllib.request.urlopen(cfg['url'], timeout=120) as response:
            for block in iter(lambda: response.read(1 << 20), b''):
                handle.write(block)
    try:
        verify_weights(partial, cfg['sha256'])
    except (ValueError, RuntimeError):
        partial.unlink(missing_ok=True)
        raise
    partial.replace(target)
    return target


def session(path):
    import onnxruntime as ort
    return ort.InferenceSession(str(path), providers=['CPUExecutionProvider'])


class Stepper:
    """One take's recurrent pass: step() takes an RGB frame (uint8, HxWx3) and answers (fgr uint8 HxWx3, pha uint8 HxW),
    carrying r1o..r4o into the next frame's r1i..r4i."""

    def __init__(self, sess, ratio: float):
        self.sess = sess
        self.ratio = np.array([ratio], dtype=np.float32)
        self.state = [np.zeros((1, 1, 1, 1), dtype=np.float32) for _ in range(4)]

    def step(self, rgb: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        src = (np.asarray(rgb, dtype=np.float32) / 255.0).transpose(2, 0, 1)[None]
        feed = {'src': np.ascontiguousarray(src), 'downsample_ratio': self.ratio}
        feed.update({f'r{i + 1}i': s for i, s in enumerate(self.state)})
        fgr, pha, *state = self.sess.run(list(OUTPUTS), feed)
        self.state = list(state)
        alpha = np.rint(np.clip(pha[0, 0], 0.0, 1.0) * 255).astype(np.uint8)
        colour = np.rint(np.clip(fgr[0].transpose(1, 2, 0), 0.0, 1.0) * 255).astype(np.uint8)
        return colour, alpha


def _encoder(fmt: str, width: int, height: int, fps: str, out: Path, codec: list[str]):
    return subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', fmt, '-s', f'{width}x{height}',
                             '-framerate', fps, '-i', '-', *codec, str(out)], stdin=subprocess.PIPE)


def make_matte(take_media, out_dir, name: str | None = None, *, sess=None, cfg: dict | None = None) -> dict:
    """Write <name>.matte.mp4 (pha), <name>.fgr.mkv (fgr) and <name>.matte.json after every frame succeeds."""
    sys.path.insert(0, str(ROOT / 'scripts'))
    from velib.matte import _frames, _probe, validate_mask  # noqa: PLC0415
    cfg = cfg or config()
    take = Path(take_media)
    out = Path(out_dir)
    if not out.is_dir():
        raise ValueError('output directory must already exist')
    model_sha = None
    if sess is None:
        path = weights_path(cfg)
        model_sha = verify_weights(path, cfg['sha256'])
        sess = session(path)
    width, height, fps = _probe(take)
    stem = name or take.stem
    with tempfile.TemporaryDirectory(dir=out) as scratch:
        matte_tmp, fgr_tmp = Path(scratch) / 'matte.mp4', Path(scratch) / 'fgr.mkv'
        gray = _encoder('gray', width, height, fps, matte_tmp, ['-c:v', 'libx264', '-qp', '0', '-pix_fmt', 'gray',
                                                              '-color_range', 'pc'])
        colour = _encoder('rgb24', width, height, fps, fgr_tmp, ['-c:v', 'ffv1', '-pix_fmt', 'gbrp'])
        stepper = Stepper(sess, float(cfg['downsample_ratio']))
        count, confidence, started = 0, 0.0, time.monotonic()
        try:
            for rgb in _frames(take, width, height, 3):
                fgr, pha = stepper.step(rgb)
                confidence += validate_mask(pha.astype(np.float32) / 255.0, (height, width))
                gray.stdin.write(pha.tobytes())
                colour.stdin.write(fgr.tobytes())
                count += 1
        finally:
            for encoder in (gray, colour):
                encoder.stdin.close()
            failed = [encoder.wait() for encoder in (gray, colour)]
        if any(failed):
            raise ValueError('matte encode failed')
        if not count:
            raise ValueError('take decode failed or empty')
        seconds = time.monotonic() - started
        report = {'engine': 'rvm', 'model': cfg['model'], 'model_sha256': model_sha or cfg['sha256'],
                  'model_url': cfg['url'], 'downsample_ratio': float(cfg['downsample_ratio']),
                  'frames': count, 'fps': fps, 'width': width, 'height': height, 'sha256': _sha(matte_tmp),
                  'fgr_sha256': _sha(fgr_tmp), 'take_sha256': _sha(take), 'mean_edge_confidence': confidence / count,
                  'frames_per_second': round(count / seconds, 2) if seconds > 0 else None,
                  'status': 'unverified', 'edge_quality': 'hair and hands require measured review; confidence is diagnostic only'}
        metadata = Path(scratch) / 'matte.json'
        metadata.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
        matte_tmp.replace(out / f'{stem}.matte.mp4')
        fgr_tmp.replace(out / f'{stem}.fgr.mkv')
        metadata.replace(out / f'{stem}.matte.json')
        return report


def main():
    import argparse
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('take', nargs='?')
    parser.add_argument('out_dir', nargs='?')
    parser.add_argument('--fetch', action='store_true', help='download the pinned weights once and check their sha256')
    args = parser.parse_args()
    try:
        if args.fetch:
            print(fetch_weights())
            return
        if not args.take or not args.out_dir:
            parser.error('give TAKE and OUT_DIR, or --fetch')
        report = make_matte(args.take, args.out_dir)
        print(json.dumps({k: report[k] for k in ('frames', 'frames_per_second', 'sha256', 'model_sha256')}))
    except (ImportError, RuntimeError, ValueError, OSError, subprocess.SubprocessError) as error:
        parser.exit(1, f'matte_rvm: {error}\n')


if __name__ == '__main__':
    main()
