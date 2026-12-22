#!/usr/bin/env python3
"""Finish the humour reads a week is held for, then score and order it again, so the ideas gate can answer once more.

Control Center reads at most 200 lines a day for this engine (its own cap, never worked around here). When a run meets
it, the memes and shorts left unread fail their floor and the whole week stays off the live board: the weeks of 14, 21
and 28 Dec 2026 were each held that way, and nothing scheduled read the rest once the cap reset at midnight UTC. The
Sunday ideas workflow runs this after its last gate, in the same job, because the gate needs files the run never commits
(lookalike-input.json).

It acts only when the gate's every refusal is a read that was not made. It reads what is unread now; when the cap refuses
and midnight UTC is near enough, it waits for it and reads once more. The gate then says
whether what was read is enough. It changes no floor, no cap and no budget: the
reads go on the week's own ledger (story_score.py, --budget-usd 3, the workflow's figure for the week).

    python3 scripts/post-pack/humour_resume.py <Monday> [--days tue,thu] [--status FILE ...] [--before FILE] [--max-wait-min 150]

Exit 0: the board was scored and ordered again; run the gate. Exit 3: nothing here for it to do, and why is printed
(counts only, the log is public).
"""
from __future__ import annotations

import argparse
import re
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
ROOT = Path(__file__).resolve().parents[2]
NOTHING = 3
BUDGET_USD = '3'
SLOTS = 'fact,line'
FLOOR = re.compile(r'^\s*story_floor:.*?\bfails its floor \((?P<why>.*)\); ')


def held_for_reads(gate_text: str) -> int | None:
    """How many options the gate refused only because a read was not made, or None when it refused anything else (then
    finishing the reads would not pass the week)."""
    rows = [ln for ln in (gate_text or '').splitlines() if re.match(r'^\s{2}\w+: ', ln)]
    if not rows:
        return None
    for row in rows:
        m = FLOOR.match(row)
        if not m or not all(part.rstrip().endswith('(not read)') for part in m.group('why').split('; ')):
            return None
    return len(rows)


def minutes_to_reset(now: datetime) -> float:
    """Minutes until two minutes past the next midnight UTC, when Control Center counts a new day."""
    day = (now + timedelta(days=1)).replace(hour=0, minute=2, second=0, microsecond=0)
    return (day - now).total_seconds() / 60


def resume(week, *, days='', status=None, before=None, max_wait_min=150, plans=None, run=None, now=None, sleep=time.sleep) -> int:
    folder = Path(plans or ROOT / 'docs' / 'plans') / f'{week}-week'
    if run is None:
        import story_score
        run = story_score.main
    now = now or (lambda: datetime.now(timezone.utc))
    at = ['--plans', str(plans)] if plans else []
    try:
        held = held_for_reads((folder / 'gate.txt').read_text(encoding='utf-8'))
    except OSError:
        held = None
    if not held:
        print('Humour reads: the gate refused something other than an unread line, so finishing the reads would not pass the week.')
        return NOTHING
    reads = ['humour', week, *at, '--slots', SLOTS, '--budget-usd', BUDGET_USD, '--retries', '2']
    print(f'Humour reads: {held} option(s) are held only because a line was not read. Reading what is left.')
    if run(reads) != 0:
        wait = minutes_to_reset(now())
        if wait > max_wait_min:
            print(f'Humour reads: still short, and the daily cap resets in {wait:.0f} minutes, past this run\'s wait of {max_wait_min}.')
        else:
            print(f'Humour reads: still short. Waiting {wait:.0f} minutes for the daily cap to reset.')
            sleep(wait * 60)
            if run(reads) != 0:
                print('Humour reads: still short after the cap reset.')
    # Whatever was read counts, and the gate alone says whether it is enough: a line still unread still fails its floor.
    if run(['score', week, *at]) != 0:
        print('Humour reads: the board did not score.')
        return NOTHING
    # A re-run of some days orders against what he has answered; a board that was never shown is ordered fresh.
    order = ['--status', *status, *(['--before', before] if before else [])] if days else ['--fresh']
    if run(['order', week, *at, *order, '--write']) != 0:
        print('Humour reads: the board did not order.')
        return NOTHING
    print('Humour reads: done. The board is scored and ordered again.')
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument('week', help='the Monday, YYYY-MM-DD')
    ap.add_argument('--days', default='', help='a re-run of some days (then --status is needed)')
    ap.add_argument('--status', nargs='+', help='board_feed status JSON read(s) of the week')
    ap.add_argument('--before', help='the ideas.json copied before a days re-run')
    ap.add_argument('--max-wait-min', type=float, default=150)
    a = ap.parse_args(argv)
    if a.days and not a.status:
        ap.error('--days needs --status: nothing he may have answered is ordered blind')
    return resume(a.week, days=a.days, status=a.status, before=a.before, max_wait_min=a.max_wait_min)


if __name__ == '__main__':
    sys.exit(main())
