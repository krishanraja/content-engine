#!/usr/bin/env python3
"""Which hero days the Sunday ideas run must gather again, read from the gate's own refusal.

Ruling (Krish, 2026-12-02): the run re-gathers by itself. The week of 14 Dec (run 46858139084) reached the gate with one
passing option on each of Monday, Wednesday and Friday, and its session never gathered again, which the thin-week rule
(config/story-score.json hero_floors.thin_week) needs before a day may carry two. The workflow now reads the gate's
"story: <day> carries N option(s)" lines with this script and, when any hero day is short, runs one more Claude turn on
those days only, then runs the gate again.

    python3 scripts/post-pack/regather.py days <gate.txt> [--days mon,wed]   prints the short days, comma-joined, or nothing
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

HERO_DAYS = ('mon', 'wed', 'fri')
SHORT = re.compile(r'^\s*story:\s*(mon|wed|fri)\s+carries\s+(\d+)\s+option\(s\)\s+that pass every floor', re.M)


def short_days(gate_text: str, only: set[str] | None = None) -> list[str]:
    """The hero days the gate says carry too few passing options, in week order; limited to `only` when given."""
    found = {m.group(1) for m in SHORT.finditer(gate_text or '')}
    return [d for d in HERO_DAYS if d in found and (not only or d in only)]


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest='cmd', required=True)
    d = sub.add_parser('days', help='print the hero days to gather again')
    d.add_argument('gate', type=Path)
    d.add_argument('--days', default='', help='a re-run of some days: only these may be gathered again')
    a = ap.parse_args(argv)
    try:
        text = a.gate.read_text(encoding='utf-8')
    except OSError:
        text = ''
    only = {x.strip() for x in a.days.split(',') if x.strip()} or None
    print(','.join(short_days(text, only)))
    return 0


if __name__ == '__main__':
    sys.exit(main())
