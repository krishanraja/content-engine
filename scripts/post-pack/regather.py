#!/usr/bin/env python3
"""Which hero days the Sunday ideas run must gather again, read from the gate's own refusal.

Ruling (Krish, 2026-12-02): the run re-gathers by itself. The week of 14 Dec (run 46858139084) reached the gate with one
passing option on each of Monday, Wednesday and Friday, and its session never gathered again, which the thin-week rule
(config/story-score.json hero_floors.thin_week) needs before a day may carry two. The workflow now reads the gate's
"story: <day> carries N option(s)" lines with this script and, when any hero day is short, runs one more Claude turn on
those days only, then runs the gate again.

    python3 scripts/post-pack/regather.py days <gate.txt> [--days mon,wed]   prints the short days, comma-joined, or nothing
    python3 scripts/post-pack/regather.py buckets <gate.txt>                 prints the short buckets as bucket=n, or nothing

The re-gather is bucket-aware too. Ruling (Krish, 2026-12-04): sliders replace the bans; the reader is business leaders
broadly, and one curation mix of bucket shares, set by him and versioned, steers every stage. The gate's 'mix' lines
(scripts/post-pack/mix_gate.py) name every bucket the week's hero options hold too few of and by how many; `buckets`
reads them back so the one more Claude turn asks for options in those buckets, by their labels in config/curation-mix.json.
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
HERO_DAYS = ('mon', 'wed', 'fri')
SHORT = re.compile(r'^\s*story:\s*(mon|wed|fri)\s+carries\s+(\d+)\s+option\(s\)\s+that pass every floor', re.M)


def short_days(gate_text: str, only: set[str] | None = None) -> list[str]:
    """The hero days the gate says carry too few passing options, in week order; limited to `only` when given."""
    found = {m.group(1) for m in SHORT.finditer(gate_text or '')}
    return [d for d in HERO_DAYS if d in found and (not only or d in only)]


def short_buckets(gate_text: str) -> dict[str, int]:
    """{bucket: how many more hero options it needs} from the gate's 'mix' lines, in the mix's bucket order. Each gate line
    is indented and prefixed by the gate's own name for the code ('  mix: ...'), so this strips both before reading."""
    import curation
    import mix_gate
    lines = [ln.strip() for ln in (gate_text or '').splitlines()]
    got = mix_gate.short_buckets(ln for ln in lines if ln.startswith('mix:'))
    return {b: got[b] for b in curation.BUCKET_IDS if got.get(b)}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest='cmd', required=True)
    d = sub.add_parser('days', help='print the hero days to gather again')
    d.add_argument('gate', type=Path)
    d.add_argument('--days', default='', help='a re-run of some days: only these may be gathered again')
    b = sub.add_parser('buckets', help="print the curation mix's buckets the hero options are short of, as bucket=n")
    b.add_argument('gate', type=Path)
    a = ap.parse_args(argv)
    try:
        text = a.gate.read_text(encoding='utf-8')
    except OSError:
        text = ''
    if a.cmd == 'buckets':
        print(','.join(f'{k}={v}' for k, v in short_buckets(text).items()))
        return 0
    only = {x.strip() for x in a.days.split(',') if x.strip()} or None
    print(','.join(short_days(text, only)))
    return 0


if __name__ == '__main__':
    sys.exit(main())
