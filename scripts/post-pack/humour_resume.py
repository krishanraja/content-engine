#!/usr/bin/env python3
"""Finish the humour reads a week is held for, then score and order it again, so the ideas gate can answer once more.

Control Center reads at most 200 lines a day for this engine (its own cap, never worked around here). When a run meets
it, the memes and shorts left unread fail their floor and the whole week stays off the live board: the weeks of 14, 21
and 28 Dec 2026 were each held that way, and nothing scheduled read the rest once the cap reset at midnight UTC. The
Sunday ideas workflow runs this after its last gate, in the same job, because the gate needs files the run never commits
(lookalike-input.json).

It acts only when the gate's every refusal is a read that was not made, and only beside the posts the week was written
from (lookalike-input.json): without them the gate refuses every option for the post it names, gate.txt then says more
than unread lines, and the next firing builds the week again from nothing. It reads what is unread now; when the cap refuses
and midnight UTC is near enough, it waits for it and reads once more. A read also fails when the humour engine's validator
refuses the reply, or for a fault on the way. Midnight changes nothing for those, so it says which it was and waits for
nothing. The gate then says whether what was read is enough. It changes no floor, no cap and no budget: the
reads go on the week's own ledger (story_score.py, --budget-usd 3, the workflow's figure for the week).

Most runs end hours before midnight, past what one job can wait (one of the nine full runs from 5 to 20 Dec 2026 ended
near enough). So every later firing for that week (Saturday's second, Control Center's on Sunday, or one by hand) asks
--find first: when the last run's week is held for unread lines alone, that week is brought into the checkout and
finished, and no week is built again from nothing.

    python3 scripts/post-pack/humour_resume.py <Monday> [--days tue,thu] [--status FILE ...] [--before FILE] [--max-wait-min 150]
        # --status without --days: a week finished from a head start, which he may have answered on the live board
    python3 scripts/post-pack/humour_resume.py <Monday> --find     # held=true once the held week is in the checkout

Exit 0: the board was scored and ordered again; run the gate. Exit 3: nothing here for it to do, and why is printed
(counts only, the log is public). --find always exits 0 and prints held=true or held=false.
"""
from __future__ import annotations

import argparse
import contextlib
import io
import json
import re
import subprocess
import sys
import time
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
ROOT = Path(__file__).resolve().parents[2]
NOTHING = 3
BUDGET_USD = '3'
SLOTS = 'fact,line'
FLOOR = re.compile(r'^\s*story_floor: (?P<name>.*?) fails its floor \((?P<why>.*)\); ')
NO_TOTAL = re.compile(r'^\s*story: (?P<name>.*?) has a story score with no total \(too few axes read\); ')


def held_for_reads(gate_text: str) -> int | None:
    """How many options the gate refused only because a read was not made, or None when it refused anything else (then
    finishing the reads would not pass the week).

    A meme whose lines are unread has too few axes for a total, so the gate names it twice: its floor, and "a story score
    with no total (too few axes read)". That second line is the same missing read. The week of 4 Jan 2027 (run
    51984252943) was held for four unread options and this took the second line for another refusal, so nothing read
    them. It counts as unread only beside that option's own unread floor line."""
    rows = [ln for ln in (gate_text or '').splitlines() if re.match(r'^\s{2}\w+: ', ln)]
    if not rows:
        return None
    unread, no_total = set(), set()
    for row in rows:
        m = FLOOR.match(row)
        if m and all(part.rstrip().endswith('(not read)') for part in m.group('why').split('; ')):
            unread.add(m.group('name'))
            continue
        t = NO_TOTAL.match(row)
        if not t:
            return None
        no_total.add(t.group('name'))
    if not unread or not no_total <= unread:
        return None
    return len(unread)


def find_held(week, root=ROOT, remote='origin') -> bool:
    """Whether the week's last run is held only for unread lines; when it is, its folder is put in the checkout.

    A refused run is kept on sunday-ideas/<Monday>-<run> and a session may merge it, so the newest of those branches and
    of HEAD answers. A week already on offday-revise/<Monday>, the branch the live board reads, is never taken: what is
    there is newer than any refused run, and he may have answered it. Nor is a head start no run has finished (ideas.json
    head_start): its lines are unread because it was made before its run, and more than its humour is left to do."""
    def git(*args):
        return subprocess.run(['git', *args], cwd=root, capture_output=True, text=True, encoding='utf-8')
    folder = f'docs/plans/{week}-week'
    if git('rev-parse', '-q', '--verify', f'refs/remotes/{remote}/offday-revise/{week}').returncode == 0:
        return False
    runs = git('for-each-ref', '--format=%(refname)', f'refs/remotes/{remote}/sunday-ideas/{week}-*').stdout.split()
    dated = []
    for ref in ['HEAD', *runs]:
        at = git('log', '-1', '--format=%ct', ref, '--', folder).stdout.strip()
        if at and git('cat-file', '-e', f'{ref}:{folder}/ideas.json').returncode == 0:
            dated.append((int(at), ref))
    if not dated:
        return False
    ref = max(dated, key=lambda x: x[0])[1]
    gate = git('show', f'{ref}:{folder}/gate.txt')
    if gate.returncode != 0 or not held_for_reads(gate.stdout):
        return False
    import board_feed
    try:
        if board_feed.head_start_open(json.loads(git('show', f'{ref}:{folder}/ideas.json').stdout)):
            return False
    except ValueError:
        return False
    return ref == 'HEAD' or git('checkout', ref, '--', folder).returncode == 0


def minutes_to_reset(now: datetime) -> float:
    """Minutes until two minutes past the next midnight UTC, when Control Center counts a new day."""
    day = (now + timedelta(days=1)).replace(hour=0, minute=2, second=0, microsecond=0)
    return (day - now).total_seconds() / 60


def stopped_by(said: str) -> tuple[bool, str]:
    """(whether the daily cap refused a read, what stopped each unread line, counted), from what `story_score.py humour`
    printed. Counts and the refusals' own codes only: the log is public, and each row names its option before the reason."""
    import humour_check
    try:
        left = json.loads(said[said.index('{'):said.rindex('}') + 1])
        rows = [str(row).split(': ', 1)[-1] for row in left['unread']]
    except (ValueError, KeyError, TypeError):
        return False, 'The reads ended without saying why'
    why = Counter("refused by Control Center's daily cap" if humour_check.capped(r) else
                  "answered, and the reply refused by the humour engine's validator" if humour_check.rejected(r) else
                  'not asked for, the spend limit being reached' if 'no call made' in r else r[:120] for r in rows)
    return bool(left.get('capped')), 'Unread: ' + '; '.join(f'{n} {r}' for r, n in why.items())


def read_left(run, reads) -> tuple[bool, str]:
    """Read what is unread. (whether the daily cap refused a read, what is still unread and why, '' when nothing is.)"""
    said = io.StringIO()
    try:
        with contextlib.redirect_stdout(said):
            code = run(reads)
    finally:
        print(said.getvalue(), end='')  # kept with this script's own lines, as before
    return (False, '') if code == 0 else stopped_by(said.getvalue())


def carry_warnings(folder) -> None:
    """Say in ideas.json _about, word for word, any warning lookalike-input.json carries that it does not say yet: the gate
    asks for that, and a sheet read again a day later can have gone stale since the week was written."""
    path = folder / 'ideas.json'
    try:
        given = json.loads((folder / 'lookalike-input.json').read_text(encoding='utf-8'))
        ideas = json.loads(path.read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return
    about = str(ideas.get('_about') or '')
    new = [w for w in map(str, given.get('warnings') or []) if w and w not in about]
    if new:
        ideas['_about'] = ' '.join([about, *new]).strip()
        path.write_text(json.dumps(ideas, indent=1, ensure_ascii=False) + '\n', encoding='utf-8')


def posts_missing(folder) -> str | None:
    """Why the gate could not check the posts this week's options name, or None when it can. A sheet that cannot be read
    leaves the gathered feed in its place (lookalike.py prepare): right for a week written from that feed, which says so in
    its _about word for word, and wrong for one written from the sheet."""
    try:
        given = json.loads((folder / 'lookalike-input.json').read_text(encoding='utf-8'))
        about = str(json.loads((folder / 'ideas.json').read_text(encoding='utf-8')).get('_about') or '')
    except (OSError, ValueError, AttributeError):
        return 'the posts its options name are not in the checkout'
    if given.get('source') == 'sheet':
        return None
    said = [str(w) for w in given.get('warnings') or [] if str(w).startswith(('Feed fallback', 'No lookalike this week'))]
    return None if said and all(w in about for w in said) else 'his inspo sheet could not be read'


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
    missing = posts_missing(folder)
    if missing:
        print(f'Humour reads: {missing}, so nothing was read and gate.txt is as it was. The week stays held, and its next firing tries again.')
        return NOTHING
    reads = ['humour', week, *at, '--slots', SLOTS, '--budget-usd', BUDGET_USD, '--retries', '2']
    print(f'Humour reads: {held} option(s) are held only because a line was not read. Reading what is left.')
    capped, left = read_left(run, reads)
    if capped:
        wait = minutes_to_reset(now())
        if wait > max_wait_min:
            print(f"Humour reads: still short. {left}. The cap resets in {wait:.0f} minutes, past this run's wait of {max_wait_min:.0f}.")
        else:
            print(f'Humour reads: still short. {left}. Waiting {wait:.0f} minutes for the cap to reset.')
            sleep(wait * 60)
            _, left = read_left(run, reads)
            if left:
                print(f'Humour reads: still short after the cap reset. {left}.')
    elif left:
        print(f'Humour reads: still short, and not for the daily cap, so there is no reset to wait for. {left}.')
    carry_warnings(folder)
    # Whatever was read counts, and the gate alone says whether it is enough: a line still unread still fails its floor.
    if run(['score', week, *at]) != 0:
        print('Humour reads: the board did not score.')
        return NOTHING
    # A re-run of some days, and a week finished from a head start (its status is given, no days), order against what he
    # has answered; a board that was never shown is ordered fresh.
    order = ['--status', *status, *(['--before', before] if before else []), *([] if days else ['--head-start'])] if status else ['--fresh']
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
    ap.add_argument('--before', help='the ideas.json copied before a days re-run, or before a head start was finished')
    ap.add_argument('--max-wait-min', type=float, default=150)
    ap.add_argument('--find', action='store_true', help="bring in the week's last run when it is held for unread lines alone")
    a = ap.parse_args(argv)
    if a.find:
        print(f'held={"true" if find_held(a.week) else "false"}')
        return 0
    if a.days and not a.status:
        ap.error('--days needs --status: nothing he may have answered is ordered blind')
    if any(not Path(p).is_file() for p in [*(a.status or []), *([a.before] if a.before else [])]):
        print('Humour reads: the week or its answers as they stood before this run were not kept, so nothing was read.')
        return NOTHING
    return resume(a.week, days=a.days, status=a.status, before=a.before, max_wait_min=a.max_wait_min)


if __name__ == '__main__':
    sys.exit(main())
