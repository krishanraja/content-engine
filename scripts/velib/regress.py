"""A worst-region regression score between two renders of the same cut (ve regress; ve lab diff).

A whole-frame average hides one wrong element: a caption that moved or a missing logo changes a small part of the
picture and barely moves the mean. So each compared frame is also cut into a grid, four by four by default, and every
cell is scored on its own. The frame's worst cell is what a single wrong element drags down.

`compare` reads the same frame numbers from both files, in grey, and reports
  mean        the average whole-frame similarity (SSIM, 1.0 is identical);
  p05         the 5th percentile of the whole-frame similarity: the worst few frames;
  cell_p05    the 5th percentile of each frame's worst cell: the worst region of the worst few frames;
  worst       the single worst cell, with its frame, its row and column, and its box in the picture.
The render passes when all three numbers are at or above the thresholds in config/ve/lab.json (`regression`).

The measure follows the approach of HyperFrames' `diff` command (mean, 5th percentile and worst cell of a 4x4 grid,
with its default pass marks 0.92, 0.85 and 0.75; https://github.com/heygen-com/hyperframes at commit 199c12c,
packages/cli/src/measure/diff.ts, Apache License 2.0, Copyright 2026 HeyGen, Inc.). The code here is written for this
repository on its own SSIM (velib.qc_keyframes.ssim) and copies none of that file.

It is a regression check, never a judgement of taste: it says whether an engine change altered a picture that was
approved, and where. It starts as a warning (`enforce: false`).
"""
from __future__ import annotations

import re
import subprocess
from pathlib import Path

import numpy as np

from .common import CONFIG, ffmpeg, load_json, sha256_file

LAB = CONFIG / 'lab.json'
DEFAULTS = {'grid': 4, 'frames': 24, 'width': 480, 'min_mean': 0.92, 'min_p05': 0.85, 'min_cell': 0.75, 'enforce': False}


def settings(path: Path = LAB) -> dict:
    return {**DEFAULTS, **{k: v for k, v in (load_json(path).get('regression') or {}).items() if k in DEFAULTS}}


def frame_count(video: Path | str) -> int:
    """How many picture frames the file holds, counted by reading it (no container field is trusted)."""
    done = subprocess.run([ffmpeg(), '-hide_banner', '-nostdin', '-v', 'error', '-nostats', '-progress', 'pipe:1', '-i', str(video),
                           '-map', '0:v:0', '-f', 'null', '-'], capture_output=True, text=True, errors='replace')
    found = re.findall(r'^frame=\s*(\d+)', done.stdout, re.M)
    if done.returncode != 0 or not found:
        raise ValueError(f'{video}: no picture frames could be counted')
    return int(found[-1])


def grey_frames(video: Path | str, numbers: list[int], width: int) -> dict[int, np.ndarray]:
    from .critic_inputs import frames_at  # noqa: PLC0415
    weights = np.array([0.299, 0.587, 0.114])
    return {n: frame.astype(np.float64) @ weights for n, frame in frames_at(Path(video), numbers, width).items()}


def cells(a: np.ndarray, b: np.ndarray, grid: int) -> list[list[float]]:
    """SSIM of each cell of a grid x grid split of two equal grey frames, row by row."""
    from .qc_keyframes import ssim  # noqa: PLC0415
    height, width = a.shape
    ch, cw = height // grid, width // grid
    if min(ch, cw) < 7:
        raise ValueError('the frames are too small for this grid')
    return [[round(ssim(a[r * ch:(r + 1) * ch, c * cw:(c + 1) * cw], b[r * ch:(r + 1) * ch, c * cw:(c + 1) * cw]), 4)
             for c in range(grid)] for r in range(grid)]


def score(pairs: list[tuple[int, np.ndarray, np.ndarray]], grid: int = 4) -> dict:
    """The three numbers and the worst cell from pairs of (frame number, new frame, approved frame)."""
    from .qc_keyframes import ssim  # noqa: PLC0415
    if not pairs:
        raise ValueError('no frames to compare')
    whole, worst_cells, worst = [], [], None
    for number, new, old in pairs:
        if new.shape != old.shape:
            raise ValueError(f'frame {number}: the two renders are different sizes ({new.shape[1]}x{new.shape[0]} and '
                             f'{old.shape[1]}x{old.shape[0]})')
        whole.append(ssim(new, old))
        grid_scores = cells(new, old, grid)
        low = min((value, r, c) for r, row in enumerate(grid_scores) for c, value in enumerate(row))
        worst_cells.append(low[0])
        if worst is None or low[0] < worst['ssim']:
            worst = {'frame': number, 'row': low[1], 'column': low[2], 'ssim': low[0],
                     'box_fraction': [round(low[2] / grid, 4), round(low[1] / grid, 4), round(1 / grid, 4), round(1 / grid, 4)]}
    return {'frames': len(pairs), 'grid': grid, 'mean': round(float(np.mean(whole)), 4),
            'p05': round(float(np.percentile(whole, 5)), 4), 'cell_p05': round(float(np.percentile(worst_cells, 5)), 4),
            'worst': worst}


def verdict(scores: dict, rules: dict) -> dict:
    """The scores with the thresholds and which of them were missed."""
    missed = [name for name, key in (('mean', 'min_mean'), ('p05', 'min_p05'), ('cell_p05', 'min_cell'))
              if scores[name] < float(rules[key])]
    return {**scores, 'thresholds': {k: rules[k] for k in ('min_mean', 'min_p05', 'min_cell')}, 'missed': missed,
            'pass': not missed, 'enforced': bool(rules.get('enforce'))}


def compare(new: Path | str, approved: Path | str, rules: dict | None = None, read=grey_frames, count=frame_count) -> dict:
    """Score a new render against the approved render of the same cut, frame for frame."""
    rules = rules or settings()
    n_new, n_old = count(new), count(approved)
    total = min(n_new, n_old)
    if total < 1:
        raise ValueError('one of the two renders has no frames')
    wanted = max(1, min(int(rules['frames']), total))
    numbers = sorted({min(total - 1, int((i + 0.5) * total / wanted)) for i in range(wanted)})
    a, b = read(new, numbers, int(rules['width'])), read(approved, numbers, int(rules['width']))
    pairs = [(n, a[n], b[n]) for n in numbers if n in a and n in b]
    report = verdict(score(pairs, int(rules['grid'])), rules)
    report['frame_counts'] = {'new': n_new, 'approved': n_old}
    if n_new != n_old:
        report['missed'].append('length')
        report['pass'] = False
    return report


def report(new: Path | str, approved: Path | str, rules: dict | None = None) -> dict:
    """compare, bound to both files' hashes (what ve regress writes)."""
    return {'schema': 've-regress/1', 'new': {'file': str(new), 'sha256': sha256_file(new)},
            'approved': {'file': str(approved), 'sha256': sha256_file(approved)}, **compare(new, approved, rules)}
