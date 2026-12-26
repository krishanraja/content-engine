"""Two craft rows `ve qc` measures on the finished file itself, with no browser: the longest stretch in which nothing
changes (motion.dead_stretch) and whether the first frame is empty (opening.first_frame).

Both thresholds are in config/ve/page-checks.json beside the page checks, with the same rule: the signed motion
standard's number wins over HyperFrames' (velib.qc_page.threshold), and each row is a warning until its `enforce`
is set. The first-frame row copies no number: it calls scripts/quick-edit/opening_gate.py, which reads
config/opening-gate.json.
"""
from __future__ import annotations

import subprocess
import sys

import numpy as np

from .common import ROOT
from .qc_page import config, finish, threshold


def still_stretches(diffs: np.ndarray, sample_fps: int, change_threshold: float, first_s: float = 0.0,
                    last_s: float | None = None) -> list[dict]:
    """Every run of consecutive samples in which the picture did not change, longest first. diffs[i] is the change
    between sample i and i + 1, so a run of n quiet diffs is n / sample_fps seconds with nothing changing."""
    out = []
    start = None
    limit = len(diffs) if last_s is None else min(len(diffs), int(last_s * sample_fps))
    begin = max(0, int(round(first_s * sample_fps)))
    for index in range(begin, limit + 1):
        quiet = index < limit and float(diffs[index]) <= change_threshold
        if quiet and start is None:
            start = index
        elif not quiet and start is not None:
            out.append({'from_s': round(start / sample_fps, 2), 'to_s': round(index / sample_fps, 2),
                        'seconds': round((index - start) / sample_fps, 2)})
            start = None
    return sorted(out, key=lambda run: -run['seconds'])


def dead_stretch_row(diffs: np.ndarray, sample_fps: int, change_threshold: float, cfg: dict | None = None,
                     ending_from_s: float | None = None) -> dict:
    """The longest stretch with nothing changing, the end card left out (it holds still by design, floor F18)."""
    check = (cfg or config())['checks']['motion.dead_stretch']
    most = float(threshold(check['max_s'])['value'])
    runs = still_stretches(diffs, sample_fps, change_threshold, last_s=ending_from_s)
    longest = runs[0]['seconds'] if runs else 0.0
    row = {'value': longest, 'target': f'no stretch over {most:g} s with nothing changing (the end card excepted)',
           'pass': longest <= most, 'runs': [r for r in runs if r['seconds'] > most][:10] or runs[:3]}
    if ending_from_s is None:
        row['reading'] = 'no props given: an end card, if the file has one, is inside this measure'
    return finish(row, check)


def first_frame_row(path: str, cfg: dict | None = None, lead: int = 0, measure=None) -> dict:
    """Whether the cut's first frame (the frame after an opening sting) is empty, by the opening gate's own measure."""
    check = (cfg or config())['checks']['opening.first_frame']
    threshold(check['thresholds'])     # refuses a config that points away from the house numbers
    try:
        if measure is None:
            sys.path.insert(0, str(ROOT / 'scripts' / 'quick-edit'))
            import opening_gate  # noqa: PLC0415
            got = opening_gate.check_first_frame(path, opening_gate.load_config(), lead=lead)
        else:
            got = measure(path, lead)
        row = {'value': {'edge_density': got['edge_density'], 'luminance_spread': got['luminance_spread']},
               'target': f"frame 0 edge density at least {got['min_edge']} and luminance spread at least {got['min_spread']}",
               'pass': got['status'] == 'pass'}
    except (OSError, ValueError, KeyError, subprocess.CalledProcessError) as exc:
        row = {'value': None, 'target': 'the first frame is not empty', 'pass': None, 'status': 'not_run', 'reason': str(exc)[:300]}
        if not check.get('enforce'):
            row.pop('status')
    return finish(row, check)


def rows(path: str, diffs: np.ndarray, sample_fps: int, change_threshold: float, *, cfg: dict | None = None,
         ending_from_s: float | None = None, lead: int = 0) -> dict:
    cfg = cfg or config()
    return {'motion.dead_stretch': dead_stretch_row(diffs, sample_fps, change_threshold, cfg, ending_from_s),
            'opening.first_frame': first_frame_row(path, cfg, lead)}
