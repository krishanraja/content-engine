"""The one classifier and the curation mix, for the Python pipeline.

Ruling (Krish, 2026-12-04): sliders replace the bans; the reader is business leaders broadly, and one curation mix of
bucket shares, set by him and versioned, steers every stage.

This is the twin of apps/control-plane/api/_curationMix.ts: classify, allocate, fill and mix_gap answer exactly as it does,
and tests/fixtures/curation/classify.json holds both to the same answers (tests/curation_test.py and
tests/control-plane/curation.test.ts). The taxonomy, the cues and the defaults are rows of config/curation-mix.json,
never code here. The mix in force is read from the engine (GET /api/board/mix) or, with no engine to ask, the defaults.

The blind judges never read this module: the mix decides how many of each kind of idea reach the board, the judges
decide which are good.
"""

import json
import os
import re
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CONFIG = json.loads((ROOT / 'config' / 'curation-mix.json').read_text(encoding='utf-8'))
REV = CONFIG['rev']
BUCKET_IDS = [b['id'] for b in CONFIG['buckets']]
SECTOR_IDS = [s['id'] for s in CONFIG['sectors']]
LABELS = {b['id']: b['label'] for b in CONFIG['buckets']}


def _source(keyword):
    stem = str(keyword).strip().lower()
    star = stem.endswith('*')
    words = [re.escape(w) for w in re.split(r'[\s-]+', stem[:-1] if star else stem) if w]
    return r'[\s-]+'.join(words) + (r'\w*' if star else '') if words else ''


def _regexes(words):
    # re.ASCII so \w means what it means in JavaScript, and the two classifiers agree on every text.
    return [re.compile(r'(?<!\w)(?:' + s + r')(?!\w)', re.IGNORECASE | re.ASCII) for s in map(_source, words or []) if s]


BUCKET_CUES = [(b['id'], _regexes(b['cues'])) for b in CONFIG['buckets']]
DECISIVE = [(b['id'], _regexes(b.get('decisive') or [])) for b in CONFIG['buckets']]
SECTOR_CUES = [(s['id'], _regexes(s['keywords'])) for s in CONFIG['sectors']]


def _hits(res, text):
    return sum(1 for r in res if r.search(text)) if text else 0


def classify(title='', body=''):
    """{bucket, sectors, rev, by, scores}: a bucket whose decisive cue is in the title settles it (most decisive hits,
    ties to the earlier bucket); else the bucket whose cues the idea carries most (a title hit counts title_weight
    times, ties to the earlier bucket). And every sector it names. No cue at all is bucket None, by 'none'."""
    title, body = str(title or ''), str(body or '')
    weight = CONFIG['title_weight']
    scores, best, top = {}, None, 0
    for bid, res in BUCKET_CUES:
        s = _hits(res, title) * weight + _hits(res, body)
        scores[bid] = s
        if s > top:
            top, best = s, bid
    settled, most = None, 0
    for bid, res in DECISIVE:
        d = _hits(res, title)
        if d > most:
            most, settled = d, bid
    if settled:
        best = settled
    both = title + '\n' + body
    sectors = [sid for sid, res in SECTOR_CUES if _hits(res, both) > 0]
    return {'bucket': best, 'sectors': sectors, 'rev': REV, 'by': 'rules' if best else 'none', 'scores': scores}


def move_tag(kind=None, title='', body=''):
    """A big tech move's tag (the AI observatory's radar): read from what it says like any story, and only when its words
    carry no cue at all, the bucket its radar kind names (config/curation-mix.json radar_kinds), so the sliders steer
    moves as they steer every story (Ruling, Krish, 2026-12-17). The twin of _curationMix.ts moveTag."""
    tag = classify(title, body)
    if tag['bucket']:
        return tag
    kinds = CONFIG.get('radar_kinds') or {}
    bucket = kinds.get(kind) if isinstance(kind, str) and not kind.startswith('_') else None
    if bucket in BUCKET_IDS:
        return dict(tag, bucket=bucket, by='rules')
    return tag


def option_tag(o):
    """An option's tag: the one it carries when current (meta.curation or curation), else read from its topic, hook and
    title, with its story and fact as the body."""
    o = o or {}
    kept = o.get('curation') or ((o.get('meta') or {}).get('curation') if isinstance(o.get('meta'), dict) else None)
    if isinstance(kept, dict) and kept.get('rev') == REV and (kept.get('bucket') is None or kept.get('bucket') in BUCKET_IDS):
        return {'bucket': kept.get('bucket'), 'sectors': list(kept.get('sectors') or []), 'rev': REV,
                'by': 'none' if kept.get('bucket') is None else 'rules', 'scores': {}}
    title = ' '.join(str(o.get(f) or '') for f in ('topic', 'hook', 'title') if o.get(f))
    body = ' '.join(str(o.get(f) or '') for f in ('story', 'fact', 'summary', 'why') if isinstance(o.get(f), str))
    return classify(title, body)


def default_mix(venture='publication'):
    d = CONFIG['defaults'].get(venture) or CONFIG['defaults']['publication']
    return {'id': None, 'venture': venture, 'version': 0, 'shares': dict(d['shares']), 'sectors': list(d['sectors']),
            'note': d['note'], 'rev': REV, 'decided_by': 'default', 'decided_at': None}


def read_mix(venture='publication', base=None, key=None, timeout=15):
    """The mix in force: GET /api/board/mix on the engine (ENGINE_BASE_URL, else the production host when the operator
    key is set), else the defaults.
    A read that fails is said, never silently the defaults: the result carries 'source' as 'engine', 'default' (no
    engine configured) or 'unread' (the engine did not answer), and the gate reports an unread mix."""
    key = key if key is not None else os.environ.get('ENGINE_OPERATOR_TOKEN') or os.environ.get('CONTENT_ENGINE_OPERATOR_KEY')
    # With the operator key and no address named, the engine's production host (scripts/engine.py's default), so the
    # Sunday run, which carries ENGINE_OPERATOR_TOKEN and no address, reads his mix rather than the defaults.
    base = base if base is not None else (os.environ.get('ENGINE_BASE_URL') or os.environ.get('CONTENT_ENGINE_URL')
                                          or ('https://content-engine-flame-nu.vercel.app' if key else ''))
    if not base:
        return dict(default_mix(venture), source='default')
    try:
        req = urllib.request.Request(base.rstrip('/') + '/api/board/mix?venture=' + venture,
                                     headers={'Authorization': 'Bearer ' + key} if key else {})
        with urllib.request.urlopen(req, timeout=timeout) as r:
            body = json.loads(r.read().decode('utf-8'))
        mix = body.get('mix') if isinstance(body, dict) else None
        if isinstance(mix, dict) and isinstance(mix.get('shares'), dict):
            return dict(mix, source='engine')
    except Exception:  # noqa: BLE001 - any failure is reported as unread
        pass
    return dict(default_mix(venture), source='unread')


def allocate(shares, n):
    """Whole slots per bucket for n slots, by largest remainder: ties to the larger share, then the bucket's order."""
    out = {b: 0 for b in BUCKET_IDS}
    total = sum(max(0, shares.get(b, 0) or 0) for b in BUCKET_IDS)
    if n <= 0 or total <= 0:
        return out
    rows = []
    for i, b in enumerate(BUCKET_IDS):
        share = shares.get(b, 0) or 0
        exact = max(0, share) * n / total
        fl = int(exact // 1)
        rows.append({'id': b, 'i': i, 'share': share, 'floor': fl, 'rem': exact - fl})
        out[b] = fl
    left = n - sum(r['floor'] for r in rows)
    order = sorted([r for r in rows if r['share'] > 0], key=lambda r: (-r['rem'], -r['share'], r['i']))
    k = 0
    while left > 0 and order:
        out[order[k]['id']] += 1
        k = (k + 1) % len(order)
        left -= 1
    return out


def fill(candidates, shares, n, sectors=()):
    """Fill n slots from candidates [{id, bucket, sectors, score}] by the shares; the same rule as _curationMix.ts fill."""
    want = allocate(shares, n)
    bonus = CONFIG['selection']['sector_bonus']
    rank = lambda c: (c.get('score') or 0) + (bonus if any(s in sectors for s in c.get('sectors') or []) else 0)  # noqa: E731
    pools = {b: [] for b in BUCKET_IDS}
    for c in candidates:
        b = c.get('bucket')
        if b and (shares.get(b, 0) or 0) > 0 and b in pools:
            pools[b].append(c)
    for b in BUCKET_IDS:
        pools[b].sort(key=lambda c: (-rank(c), str(c.get('id'))))
    by_share = [b for _i, b, s in sorted(((i, b, shares.get(b, 0) or 0) for i, b in enumerate(BUCKET_IDS)),
                                         key=lambda t: (-t[2], t[0])) if s > 0]
    got = {b: 0 for b in BUCKET_IDS}
    chosen = {b: [] for b in BUCKET_IDS}
    spare = 0
    for b in by_share:
        take = min(want[b], len(pools[b]))
        chosen[b].extend(pools[b][:take])
        got[b] = take
        spare += want[b] - take
    while spare > 0:
        nxt = next((b for b in by_share if len(pools[b]) > got[b]), None)
        if not nxt:
            break
        chosen[nxt].append(pools[nxt][got[nxt]])
        got[nxt] += 1
        spare -= 1
    ids = [c['id'] for b in by_share for c in chosen[b]]
    return {'ids': ids, 'want': want, 'got': got, 'short': n - len(ids)}


def mix_gap(buckets, shares):
    """How far a set of tagged items sits from the shares; off lists the buckets more than tolerance_slots away."""
    n = len(buckets)
    want = allocate(shares, n)
    have = {b: 0 for b in BUCKET_IDS}
    untagged = 0
    for b in buckets:
        if b in have:
            have[b] += 1
        else:
            untagged += 1
    tol = CONFIG['selection']['tolerance_slots']
    off = [b for b in BUCKET_IDS if abs(have[b] - want[b]) > tol]
    return {'n': n, 'want': want, 'have': have, 'untagged': untagged, 'off': off}
