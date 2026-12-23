#!/usr/bin/env python3
"""The Sunday ideas run's week and its guard (.github/workflows/sunday-ideas.yml).

Ruling (Krish, 2026-10-29): "FYI, I want zero Claude routines. No Claude schedules of any kind in this
architecture", then "Could you not get Github to trigger Claude subscription to do something and then update the
content.krishraja.com board?". So GitHub Actions fires the Sunday ideas run on Saturday, and Claude Code runs inside
the job on his subscription. GitHub's cron fires hours late, so the workflow has more than one Saturday firing and
this guard makes every firing after the first one that built the Ideas tab do nothing.

    python3 scripts/sunday_ideas.py week [--today YYYY-MM-DD]   # the Monday the run plans
    python3 scripts/sunday_ideas.py week --date YYYY-MM-DD      # a typed Monday, checked and printed as YYYY-MM-DD
    python3 scripts/sunday_ideas.py built MONDAY                 # built=true once the Ideas tab is live
    python3 scripts/sunday_ideas.py built MONDAY --days tue,thu  # a re-run of some days: only those days answer
    python3 scripts/sunday_ideas.py head-start MONDAY            # head_start=true while the week has one no run has finished

A head start (ideas.json `head_start`; plan-week references/head-start.md) is a week researched before its own run,
with the readings only that run makes still to come. Until the run writes its finished_on the week is not built,
whatever the live board shows, so the run finishes it; after that `built` answers as for any week. A run by hand
before that week's good news may be found (two days before its Saturday) could not finish it: head_start=early.

One refresh a week, everything in it (Ruling, Krish, 2026-11-11: the ideas board fills once a week in full, Saturday's
good news included; the Thursday good-news schedule is retired). So this run finds Saturday's good-news stories
too, and `built` says built only once the view carries each publishing day's options and, when the week has the
weekly good news, its stories (stories_fresh): a firing that left them out is retried by the next one.

The week: Krish records the whole week on the Sunday and it goes live eight days later (plan-week, "The Sunday
loop"), so the run on Saturday 31 October (or a run by hand on Sunday 1 November) plans the week of 9 November.
`built` reads the week the live board draws (Ruling, Krish, 2026-11-11: one live board, in Control Centre; the old
board is a read-only archive; Ruling, Krish, 2026-11-13: the old boards are retired for good and redirect to it): GET /api/board/<Monday>/view through the engine API (GET only, the
ENGINE_OPERATOR_TOKEN secret), and says built once each publishing day there carries its options. The view reads the
week's ideas.json from offday-revise/<Monday> before main, which is where the workflow puts the run's ideas
(scripts/week_branch_keep.sh). Since 10 November /board/<Monday> serves the desk, so the old check of the baked
Ideas tab could no longer see any ideas. It prints one line, `built=true` or `built=false`, for $GITHUB_OUTPUT, and
exits 1 when it cannot tell, so a run never goes ahead or skips on a guess.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import subprocess
import sys
import urllib.request
from pathlib import Path
from zoneinfo import ZoneInfo

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE / 'post-pack'))

NEW_YORK = ZoneInfo('America/New_York')


def target_monday(today: dt.date) -> dt.date:
    """The Monday eight days after the recording Sunday this run serves: tomorrow on a Saturday, today on a Sunday,
    otherwise the coming Sunday."""
    sunday = today + dt.timedelta(days=(6 - today.weekday()) % 7)
    return sunday + dt.timedelta(days=8)


def monday_arg(text: str) -> dt.date:
    """A typed Monday, exactly YYYY-MM-DD. fromisoformat alone also takes '20261109' and '2026-W46-1' on Python 3.11
    and later, and the typed text names a folder and a branch, so anything but the plain form is refused."""
    if not re.fullmatch(r'\d{4}-\d{2}-\d{2}', text or ''):
        raise ValueError(f'{text!r} is not a date written YYYY-MM-DD')
    day = dt.date.fromisoformat(text)
    if day.weekday() != 0:
        raise ValueError(f'{text} is not a Monday')
    return day


PUBLISHING = ('mon', 'wed', 'fri')


def _ideas(d: dict) -> list:
    # The board's own lines (a subject not offered again, a return held back) are not ideas (_viewExtras.ts ideaLines).
    return [o for o in d.get('options') or [] if isinstance(o, dict) and not str(o.get('doc_id') or '').startswith(('veto-', 'held-'))]


def _named(days: list[str] | None) -> list[str]:
    return [d for d in (days or []) if d]


def missing(view: dict, days: list[str] | None = None) -> list[str]:
    """What keeps the week's view from carrying the whole ideas board, in words that name no idea and no source (the
    repository is public, so a run's log may show only this): each publishing day with no option, and a weekly good-news
    option whose stories are not this week's. With days (a re-run of some days, sunday-ideas.yml `days`), only those
    days answer: each of them carries an option, and the good news counts only when Saturday is one of them, so a re-run
    of Tuesday and Thursday is never failed for stories that are Saturday's to find (16 Nov, run 43866949707)."""
    by_day = {d.get('day'): d for d in view.get('days') or [] if isinstance(d, dict)}
    named = _named(days)
    wanted = named or list(PUBLISHING)
    out = [f'{k}: no options' for k in wanted if not (isinstance(by_day.get(k), dict) and _ideas(by_day[k]))]
    if named and 'sat' not in named:
        return out
    weekly = [o for d in by_day.values() for o in d.get('options') or [] if isinstance(o, dict) and 'stories_fresh' in o]
    if weekly and not any(o.get('stories_fresh') is True for o in weekly):
        due = sorted({str(o.get('stories_due') or 'none') for o in weekly})
        out.append(f"good news: this week's stories are not in (stories_due {', '.join(due)}); saturday-goodnews.yml finds them")
    return out


def view_has_ideas(view: dict, days: list[str] | None = None) -> bool:
    """Whether the week's view (contract 1.2.0) carries the whole ideas board: options on each publishing day, Monday,
    Wednesday and Friday, and, when the week has the weekly good news, a good-news option holding its stories. With
    days, whether those days carry theirs (missing says what each asks)."""
    return not missing(view, days)


def head_start(monday: str, root: Path | None = None) -> dict | None:
    """The week's head start that no run has finished, or None: the mark in ideas.json on the checkout and on
    offday-revise/<Monday>, which the live board reads first. The newest made_on answers, and of two made on one day the
    finished one, so a week is finished from the moment its run's version is on its branch, before that reaches main."""
    import board_feed  # standard library only, so the guard can ask before anything is installed
    root = root or ROOT
    file = f'docs/plans/{monday}-week/ideas.json'
    texts = [(root / file).read_text(encoding='utf-8')] if (root / file).is_file() else []
    branch = subprocess.run(['git', 'show', f'refs/remotes/origin/offday-revise/{monday}:{file}'], cwd=root, capture_output=True, text=True, encoding='utf-8')
    texts += [branch.stdout] if branch.returncode == 0 else []
    marks = []
    for ideas in map(json.loads, texts):
        if isinstance(ideas, dict) and ideas.get('head_start'):
            mark = ideas['head_start'] if isinstance(ideas['head_start'], dict) else {}
            marks.append((str(mark.get('made_on') or ''), not board_feed.head_start_open(ideas), mark))
    newest = max(marks, key=lambda m: m[:2], default=None)
    return None if newest is None or newest[1] else newest[2]


def head_start_line(monday: str, mark: dict) -> str:
    """Why a week with an unfinished head start is not built, for the public log: a date and a count, never its words."""
    import board_feed
    made = f" made on {mark['made_on']}" if board_feed.is_day(mark.get('made_on')) else ''
    left = mark.get('left')
    return (f"the week of {monday} has a head start{made} that no run has finished yet"
            + (f' ({len(left)} thing(s) left to do)' if isinstance(left, list) and left else '') + ', so it is not built')


def read_view(monday: str) -> dict:
    import os
    key = os.environ.get('ENGINE_OPERATOR_TOKEN') or ''
    if not key:
        raise ValueError('ENGINE_OPERATOR_TOKEN is not set')
    base = os.environ.get('BOARD_BASE_URL', 'https://content.krishraja.com').rstrip('/')
    request = urllib.request.Request(base + f'/api/board/{monday}/view', headers={'Authorization': 'Bearer ' + key, 'Cache-Control': 'no-cache'})
    with urllib.request.urlopen(request, timeout=120) as response:
        return json.loads(response.read().decode('utf-8'))


def built(monday: str, days: list[str] | None = None) -> bool:
    return view_has_ideas(read_view(monday), days)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest='command', required=True)
    week = sub.add_parser('week')
    week.add_argument('--today', help='YYYY-MM-DD; default: today in New York')
    week.add_argument('--date', help='a typed Monday, YYYY-MM-DD: checked and printed in that form')
    done = sub.add_parser('built')
    done.add_argument('monday')
    done.add_argument('--days', default='', help='a re-run of some days: only these days answer, e.g. tue,thu')
    why = sub.add_parser('why', help="what keeps the week's view from carrying the whole ideas board; nothing when built")
    why.add_argument('monday')
    why.add_argument('--days', default='', help='a re-run of some days: only these days answer, e.g. tue,thu')
    head = sub.add_parser('head-start', help='head_start=true while the week has a head start no run has finished, early before its good news can be found')
    head.add_argument('monday')
    args = parser.parse_args()
    try:
        if args.command == 'week' and args.date:
            print(monday_arg(args.date).isoformat())
            return 0
        if args.command == 'week':
            today = dt.date.fromisoformat(args.today) if args.today else dt.datetime.now(NEW_YORK).date()
            print(target_monday(today).isoformat())
            return 0
        monday = monday_arg(args.monday)
    except ValueError as error:
        print(f'sunday ideas: {error}', file=sys.stderr)
        return 2
    try:
        # A re-run of some days answers for those days only, so a head start is never its to finish.
        days = _named(getattr(args, 'days', '').split(','))
        mark = None if days else head_start(monday.isoformat())
        if args.command == 'head-start':
            import board_feed
            early = mark is not None and dt.datetime.now(dt.timezone.utc).date().isoformat() < board_feed.goodnews_from(monday.isoformat())
            print(f'head_start={"false" if mark is None else "early" if early else "true"}')
            return 0
        if args.command == 'why':
            for line in ([] if mark is None else [head_start_line(monday.isoformat(), mark)]) + missing(read_view(monday.isoformat()), days):
                print(line)
            return 0
        if mark is not None:
            print(f'sunday ideas: {head_start_line(monday.isoformat(), mark)}', file=sys.stderr)
            print('built=false')
            return 0
        print(f'built={"true" if built(monday.isoformat(), days) else "false"}')
    except Exception as error:  # an unreadable board is never read as built or as not built
        print(f'sunday ideas: could not read the week board for {monday}: {error}', file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
