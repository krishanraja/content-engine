#!/usr/bin/env python3
"""Which judges and gates have given one answer to their last 20 or more verdicts. Free: it reads committed files only.

    python3 scripts/check_one_answer.py              the report, over docs/plans/<Monday>-week
    python3 scripts/check_one_answer.py --self-test

The humour check said "needs explaining" to every line it had read, 38 of 38 across the boards of 7, 14 and 28 December,
before anyone saw it (e06ce267, 23 Dec 2026). story_score.py now warns inside one board; this reads across the weeks. One answer is a question and not a
fault: a gate every option already meets says yes each time. So this only reports, and never fails a change: a file it
cannot read is named and left out. For each judge named, try it on something it should answer the other way.

Read, in week order: story/reads.json (the humour check, by what it read), story/judged.json (the blind judges' scores)
and scores.json (the story rules that say yes or no). The verdict panel's and the asset judges' records are in the
database and not here: docs/QUALITY_MANUAL.md, Open, has the read-only query.
"""
from __future__ import annotations

import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LEAST = 20
COPIED = {'needs_explaining', 'comic_reading'}  # scores.json repeats the humour check's answers; counted once, from reads.json


def _reads(data: dict):
    for read in data.values():
        read = read or {}
        for surface, row in [('fact', read.get('fact')), ('line', read.get('line'))] + [('angle', r) for r in (read.get('angles') or {}).values()]:
            for field in ('needs_explaining', 'comic_reading'):
                yield f'humour check, {surface}: {field}', (row or {}).get(field)


def _judged(data: dict):
    for judged in data.values():
        for axis, row in (judged or {}).items():
            yield f'blind judge: {axis}', row.get('score') if isinstance(row, dict) else None


def _scores(data: dict):
    for option in (data.get('options') or {}).values():
        yield 'story rule: floored', option.get('floored')
        for name, value in (option.get('checks') or {}).items():
            if isinstance(value, bool) and name not in COPIED:
                yield f'story rule: {name}', value


FILES = (('story/reads.json', _reads), ('story/judged.json', _judged), ('scores.json', _scores))


def series(plans: Path) -> tuple[dict[str, list], list[str]]:
    """({who: [answer, ...]} oldest week first, each file that could not be read and why)."""
    out: dict[str, list] = {}
    unread: list[str] = []
    for week in sorted(plans.glob('*-week')):
        for name, answers in FILES:
            path = week / name
            if not path.is_file():
                continue
            try:
                rows = list(answers(json.loads(path.read_text(encoding='utf-8'))))
            except Exception as error:  # whatever is wrong with the file, a report must not stop a merge
                unread.append(f'{week.name}/{name} ({type(error).__name__}: {error})')
                continue
            for who, answer in rows:
                if answer is not None:
                    out.setdefault(who, []).append(answer)
    return out, unread


def stuck(found: dict[str, list], least: int = LEAST) -> list[tuple[str, object, int, int]]:
    """(who, the answer, how many times in a row at the end, how many verdicts in all), longest run first."""
    out = []
    for who, answers in found.items():
        run = next((i for i, a in enumerate(reversed(answers)) if a != answers[-1]), len(answers))
        if run >= least:
            out.append((who, answers[-1], run, len(answers)))
    return sorted(out, key=lambda row: (-row[2], row[0]))


def self_test() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        plans = Path(tmp)
        for n, week in enumerate(('2026-01-05-week', '2026-01-12-week')):
            (plans / week / 'story').mkdir(parents=True)
            reads = {f'{i}': {'fact': {'needs_explaining': True}, 'line': {'needs_explaining': i % 2 == 0}, 'angles': {'a': None}} for i in range(12)}
            (plans / week / 'story' / 'reads.json').write_text(json.dumps(reads))
            (plans / week / 'story' / 'judged.json').write_text(json.dumps({f'{i}': {'scale': {'score': 6 + n}} for i in range(12)}))
            options = {f'{i}': {'floored': False, 'checks': {'needs_explaining': True, 'template_ok': i != 0, 'rungs': 3}} for i in range(12)}
            (plans / week / 'scores.json').write_text(json.dumps({'options': options}))
        found, unread = series(plans)
        assert unread == [], unread
        # 24 the same, planted: named. A judge that changed its answer 12 verdicts ago, or varies, is not.
        assert stuck(found) == [('humour check, fact: needs_explaining', True, 24, 24), ('story rule: floored', False, 24, 24)], stuck(found)
        assert [row[0] for row in stuck(found, 12)][2:] == ['blind judge: scale'], stuck(found, 12)
        assert stuck(found, 25) == []
        # A file that is not JSON, or not the shape expected, is named, and the rest still counts.
        bad = plans / '2026-01-19-week' / 'story'
        bad.mkdir(parents=True)
        for name, body in (('story/reads.json', '{'), ('story/reads.json', '[]'), ('story/judged.json', '{"a": [1]}'), ('scores.json', '{"options": [1]}')):
            (bad.parent / name).write_text(body)
            again, unread = series(plans)
            assert again == found and len(unread) == 1 and unread[0].startswith(f'2026-01-19-week/{name}'), (body, unread)
            (bad.parent / name).unlink()
    print('one answer self-test: ok')


def main(argv=None) -> int:
    if '--self-test' in (sys.argv[1:] if argv is None else argv):
        self_test()
        return 0
    found, unread = series(ROOT / 'docs' / 'plans')
    rows = stuck(found)
    print(f'one answer: {len(rows)} of {len(found)} judges and rules gave one answer to their last {LEAST} or more verdicts (a report, never a failure)')
    for who, answer, run, total in rows:
        print(f'  {who}: {json.dumps(answer)}, the last {run} of {total}')
    for line in unread:
        print(f'  not read: docs/plans/{line}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
