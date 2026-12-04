#!/usr/bin/env python3
"""The curation mix on the Sunday board: whether the week's hero options hold the shares Krish set, and the shortlist
that fills the hero slots by them.

Ruling (Krish, 2026-12-04): sliders replace the bans; the reader is business leaders broadly, and one curation mix of
bucket shares, set by him and versioned, steers every stage.

The mix is read once a run. The gather (board_feed.gather) stamps the mix in force into the week's sources.json as
`curation_mix`, because the Sunday gate holds no engine key; everything after it reads that stamp (week_mix). A mix the
engine did not answer for is stamped with source 'unread' and the gate says so: it is never passed as if it were his.

The shares bite at selection only (config/curation-mix.json, `from`): from the mix's first board, the gate counts the
week's hero options (Monday, Wednesday and Friday, the weekly series and his recorded options left out) by bucket and
compares them with the shares by curation.mix_gap. A bucket more than tolerance_slots over or under its share is a
'mix' line naming it and by how many, which board_feed.GATE_CODES fails; regather.py reads the short buckets back and
asks for options in them. Judgement stays with the existing scores: the shortlist ranks inside a bucket by the story
score's total and never moves a candidate across buckets for its score.

  mix_gate.py check WEEK [--ideas PATH] [--sources PATH] [--status STATUS.json]
  mix_gate.py shortlist WEEK --candidates PATH [--sources PATH] [--slots N]
"""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import curation  # noqa: E402

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
PLANS = ROOT / 'docs' / 'plans'
CODE = 'mix'
FROM = curation.CONFIG['from']
HERO_DAYS = ('mon', 'wed', 'fri')
RULING = ('Ruling (Krish, 2026-12-04): sliders replace the bans; the reader is business leaders broadly, and one curation '
          'mix of bucket shares, set by him and versioned, steers every stage.')


def usable(mix):
    return isinstance(mix, dict) and isinstance(mix.get('shares'), dict)


def week_mix(sources=None, reader=None):
    """The mix the week is made under: the one the gather stamped in sources.json (curation_mix), else the engine's
    (curation.read_mix, or reader() when given). Carries source: engine, default or unread."""
    kept = (sources or {}).get('curation_mix') if isinstance(sources, dict) else None
    if usable(kept):
        return dict(kept, source=kept.get('source') or 'engine')
    got = (reader or curation.read_mix)()
    return got if usable(got) else dict(curation.default_mix(), source='unread')


def read_via(get, venture='publication'):
    """The mix in force through a board_feed caller (get(path) -> parsed body, raising on a failed read), for the gather:
    {..mix, source: 'engine'} when the engine answered with one, else the defaults with source 'unread'."""
    try:
        body = get(f'/api/board/mix?venture={venture}')
        mix = body.get('mix') if isinstance(body, dict) else None
        if usable(mix):
            return dict(mix, source='engine')
    except Exception:  # noqa: BLE001 - any failure is said as unread, never as his mix
        pass
    return dict(curation.default_mix(venture), source='unread')


def stamp(mix):
    """What the gather writes to sources.json: the version, who decided it, the shares and sectors, and where it came from."""
    m = mix if usable(mix) else dict(curation.default_mix(), source='unread')
    return {k: m.get(k) for k in ('id', 'venture', 'version', 'shares', 'sectors', 'note', 'rev', 'decided_by', 'decided_at', 'source')}


def label(mix):
    v = mix.get('version', 0) if usable(mix) else 0
    who = ' (the defaults)' if (mix or {}).get('decided_by') == 'default' or not v else ''
    return f'curation mix version {v}{who}'


def his(o):
    """An option that is his (his own words, source_kind his, or his Inspiration tick): never counted against the shares,
    as the lens never counts it (lens.his). The mix steers what the engine proposes, never what he asked for."""
    return bool(o.get('from_inspiration')) or o.get('source_kind') == 'his'


def hero_options(ideas, status=None, before=None):
    """[(ref, day, option)] for the week's hero options: Monday, Wednesday and Friday, not the weekly series, not an
    option he recorded and not one that is his. With a board_feed status, only the options still open
    (idea_checks.option_open)."""
    import idea_checks as ic
    days = (ideas or {}).get('days') if isinstance((ideas or {}).get('days'), dict) else {}
    keys = ic.keys_on(before) if before is not None else None
    out = []
    for day in HERO_DAYS:
        for n, o in enumerate(days.get(day) or [], 1):
            if not isinstance(o, dict) or o.get('weekly') or o.get('kind') == 'recorded' or his(o):
                continue
            if status is not None and not ic.option_open(ic.status_key(day, True, o), status, keys):
                continue
            out.append((f'{day}-{n}', day, o))
    return out


def gap(ideas, mix, status=None, before=None):
    """curation.mix_gap over the hero options' buckets, with each option's bucket by ref."""
    import idea_checks as ic
    opts = hero_options(ideas, status, before)
    tags = {ref: ic.option_tag(o, True) for ref, _day, o in opts}
    g = curation.mix_gap([t.get('bucket') for t in tags.values()], mix['shares'])
    g['by_ref'] = {ref: t.get('bucket') for ref, t in tags.items()}
    return g


def findings(ideas, week, mix=None, status=None, before=None):
    """The 'mix' lines, each {code, ref, line}: from the mix's `from` board, a mix that could not be read, and every
    bucket more than tolerance_slots over or under its share of the week's hero options, by how many. Weeks before
    `from` are not re-judged."""
    if not week or str(week) < FROM:
        return []
    mix = mix if usable(mix) else dict(curation.default_mix(), source='unread')
    out = []
    if mix.get('source') == 'unread':
        out.append({'code': CODE, 'ref': 'mix', 'line': 'mix: the curation mix could not be read (the engine did not answer), '
                    'so the board was checked against the defaults, not the mix Krish set; gather again so sources.json '
                    'carries the mix in force'})
    g = gap(ideas, mix, status, before)
    if not g['n']:
        return out
    tol = curation.CONFIG['selection']['tolerance_slots']
    for b in g['off']:
        have, want = g['have'][b], g['want'][b]
        name = curation.LABELS.get(b, b)
        if have > want:
            what = f'over by {have - want}'
            todo = 'swap one for a bucket that is short'
        else:
            what = f'short by {want - have}'
            todo = f'add options in {name}'
        refs = ', '.join(r for r, bb in g['by_ref'].items() if bb == b)
        out.append({'code': CODE, 'ref': f'bucket:{b}',
                    'line': f'mix: {name} ({b}) has {have} of the week\'s {g["n"]} hero options and the {label(mix)} wants '
                            f'{want}, {what} (more than {tol} away); {todo}' + (f' [{refs}]' if refs else '')})
    if g['untagged'] > tol:
        refs = ', '.join(r for r, bb in g['by_ref'].items() if not bb)
        out.append({'code': CODE, 'ref': 'bucket:none',
                    'line': f'mix: {g["untagged"]} of the week\'s {g["n"]} hero options carry no bucket, so they fill no '
                            f'share; give each a story one of the mix\'s buckets reads [{refs}]'})
    return out


def short_buckets(lines):
    """{bucket: how many more options it needs} from the gate's 'mix' lines (regather.py reads this)."""
    import re
    out = {}
    pat = re.compile(r'^mix: .*?\((?P<b>[a-z_]+)\) has \d+ of .*?, short by (?P<n>\d+)')
    for line in lines or []:
        m = pat.match(str(line).strip())
        if m:
            out[m.group('b')] = out.get(m.group('b'), 0) + int(m.group('n'))
    return out


def shortlist(candidates, mix, slots_by_day=None, sectors=None):
    """Fill the week's hero slots by the shares: candidates [{id, day?, bucket?, sectors?, score, ...}] (a candidate with
    no bucket is tagged from its words), slots_by_day {day: n} (default 4 on each hero day). Each day is filled by
    curation.fill over that day's own candidates with the day's share of what the week still owes each bucket, so the
    week holds the shares. A candidate with no day may fill any day. Returns {days: {day: [ids]}, want, got, short}."""
    import idea_checks as ic
    slots_by_day = slots_by_day or {d: 4 for d in HERO_DAYS}
    sectors = list(sectors if sectors is not None else (mix.get('sectors') or []))
    shares = mix['shares']
    total = sum(slots_by_day.values())
    want = curation.allocate(shares, total)
    tagged = []
    for c in candidates or []:
        if not isinstance(c, dict) or c.get('id') is None:
            continue
        t = c if c.get('bucket') is not None else dict(c, **{k: v for k, v in ic.option_tag(c, True).items() if k in ('bucket', 'sectors')})
        tagged.append(t)
    owed = dict(want)
    used = set()
    days, got = {}, {b: 0 for b in curation.BUCKET_IDS}
    for day, n in slots_by_day.items():
        pool = [c for c in tagged if c['id'] not in used and c.get('day') in (day, None)]
        # The day's share of what is still owed: owed buckets only, weighted by how much each is owed.
        day_shares = {b: owed.get(b, 0) for b in curation.BUCKET_IDS}
        if not any(day_shares.values()):
            day_shares = {b: shares.get(b, 0) for b in curation.BUCKET_IDS}
        res = curation.fill(pool, day_shares, n, sectors)
        if res['short'] and any(shares.get(c.get('bucket'), 0) > 0 for c in pool if c['id'] not in res['ids']):
            # The owed buckets ran dry for this day: top up from any live bucket by the full shares.
            rest = [c for c in pool if c['id'] not in res['ids']]
            more = curation.fill(rest, shares, res['short'], sectors)
            res['ids'] += more['ids']
        days[day] = res['ids']
        for cid in res['ids']:
            used.add(cid)
            b = next(c.get('bucket') for c in tagged if c['id'] == cid)
            got[b] = got.get(b, 0) + 1
            owed[b] = max(0, owed.get(b, 0) - 1)
    short = total - sum(len(v) for v in days.values())
    return {'days': days, 'want': want, 'got': got, 'short': short}


def _load(path, default=None):
    p = Path(path)
    return json.loads(p.read_text(encoding='utf-8')) if p.exists() else default


def main(argv=None):
    ap = argparse.ArgumentParser(description='The curation mix on the Sunday board (config/curation-mix.json).')
    sub = ap.add_subparsers(dest='cmd', required=True)
    c = sub.add_parser('check', help="the gate's 'mix' lines for a week's board")
    c.add_argument('week')
    c.add_argument('--ideas')
    c.add_argument('--sources')
    c.add_argument('--status')
    s = sub.add_parser('shortlist', help='fill the hero slots by the shares from a ranked candidate list')
    s.add_argument('week')
    s.add_argument('--candidates', required=True, help='JSON list [{id, day?, bucket?, score, title?, story?}]')
    s.add_argument('--sources')
    s.add_argument('--slots', type=int, default=4, help='options a hero day holds (default 4)')
    a = ap.parse_args(argv)
    wd = PLANS / a.week
    sources = _load(a.sources or wd / 'sources.json', {}) or {}
    mix = week_mix(sources)
    if a.cmd == 'check':
        ideas = _load(a.ideas or wd / 'ideas.json', {}) or {}
        status = _load(a.status) if a.status else None
        lines = [f['line'] for f in findings(ideas, a.week, mix, status)]
        print(json.dumps({'mix': stamp(mix), 'lines': lines}, indent=1, ensure_ascii=False))
        return 1 if lines else 0
    cands = _load(a.candidates, []) or []
    out = shortlist(cands, mix, {d: a.slots for d in HERO_DAYS})
    out['mix'] = stamp(mix)
    print(json.dumps(out, indent=1, ensure_ascii=False))
    return 2 if out['short'] else 0


if __name__ == '__main__':
    sys.exit(main())
