#!/usr/bin/env python3
"""A week of ideas its own quality gate refused never merges.

The weekly ideas run writes its gate's answer to docs/plans/<Monday>-week/gate.txt. When the gate refuses the week, the run
keeps the ideas on its own branch, off the live board. But the stray guard opens a pull request for every idle branch and
nothing in its checks read that file, so the refused week of 4 January 2027 merged itself (#1239) and the live board, which
reads main, showed it. Ruling (Krish, 2026-12-27): "yes, take them off and stop refused weeks merging".

This fails a pull request that adds or changes a gate.txt that says the week is refused. A refusal already on main is that
week's history: a later change to the week is not failed for it.

    python3 scripts/check_refused_weeks.py --base <sha or ref>
"""
from __future__ import annotations

import argparse
import re
import subprocess
import sys

GATE = re.compile(r'^docs/plans/\d{4}-\d{2}-\d{2}-week/gate\.txt$')


def git(*args: str) -> str:
    return subprocess.run(['git', *args], capture_output=True, text=True, encoding='utf-8', check=True).stdout


def refused(base: str) -> list[tuple[str, int]]:
    """Every gate.txt this branch adds or changes that refuses its week, with how many lines it was refused on."""
    out = []
    for path in git('diff', '--name-only', '--diff-filter=d', '--no-renames', f'{base}...HEAD').splitlines():
        if GATE.match(path):
            text = git('show', f'HEAD:{path}')
            if re.search(r'^gate: REFUSED', text, re.M):
                out.append((path, len(re.findall(r'^  \S', text, re.M))))
    return out


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument('--base', required=True)
    found = refused(ap.parse_args(argv).base)
    for path, n in found:
        print(f'{path}: the ideas gate refused this week on {n} thing(s), so it does not merge. Put them right, run '
              '`python3 scripts/post-pack/board_feed.py gate <Monday>` (or `head-start`, for a week begun before its run) '
              'and save its passing answer there.')
    if not found:
        print('No week of ideas that its gate refused is in this change.')
    return 1 if found else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
