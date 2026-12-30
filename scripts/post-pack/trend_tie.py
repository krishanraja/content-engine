"""What is actually happening in the world: the trend gate on the Sunday ideas board.

Ruling (Krish, 2026-11-28): "Ultimately that week's ideas, memes, and carousels should be aligned to what is actually
happening in the world."

From the rule's `from` board every open Monday, Wednesday and Friday option, and every open off-day option but the
Saturday good news, carries trend {lane, line, source_url, date}: a lane of the hub's (config/hub-sources.json trends),
one plain line of the trend it follows that is not its so-what, and an https source dated within max_age_days before the
week starts. An option from his own words (source_kind his) or his Inspiration tick (from_inspiration) is his and is
never checked.

Every word reads config/trend-tie.json. It lives apart from idea_checks.py, as lens.py does, so the story engine v5 blind
proof's frozen engine files (config/story-proof.json engine_files) are unchanged.
"""
import json
import re
from datetime import date, timedelta
from pathlib import Path

import idea_checks as ic

ROOT = Path(__file__).resolve().parents[2]
TIE = json.loads((ROOT / 'config' / 'trend-tie.json').read_text(encoding='utf-8'))
LANES = [t['key'] for t in json.loads((ROOT / 'config' / 'hub-sources.json').read_text(encoding='utf-8'))['trends']]
CODE = 'trend'
RULE = '(Ruling, Krish, 2026-11-28: every idea follows what is actually happening in the world; config/trend-tie.json)'


def his(o):
    """An option that is his: placed from his Inspiration tick, or from his own words."""
    return bool(o.get('from_inspiration')) or o.get('source_kind') == 'his'


def problems(o, week, cfg=None):
    """What is wrong with one option's trend, as short phrases; empty when it holds."""
    cfg = cfg or TIE
    t = o.get('trend')
    if not isinstance(t, dict):
        return [f'has no trend: write trend {{lane: one of {", ".join(LANES)}, line, source_url, date}}']
    out = []
    if t.get('lane') not in LANES:
        out.append(f'names trend.lane "{t.get("lane")}", which is not one of {", ".join(LANES)}')
    line = str(t.get('line') or '').strip()
    if len(line.split()) < int(cfg.get('line_min_words', 8)):
        out.append(f'has no trend.line of {cfg.get("line_min_words", 8)} words or more: the trend it follows, in one plain line')
    elif '\n' in line or len(line) > int(cfg.get('line_max_chars', 240)):
        out.append(f'has a trend.line longer than one line ({cfg.get("line_max_chars", 240)} characters at most)')
    elif ic.norm(line) == ic.norm(o.get('so_what') or ''):
        out.append('repeats its so_what as trend.line: say the trend it follows, not what the story means')
    if not str(t.get('source_url') or '').startswith('https://'):
        out.append('has no trend.source_url: an https page that shows the trend')
    try:
        when = date.fromisoformat(str(t.get('date') or '')[:10])
    except ValueError:
        out.append('has no trend.date: the day its source shows the trend (YYYY-MM-DD)')
    else:
        start = date.fromisoformat(str(week))
        oldest = start - timedelta(days=int(cfg.get('max_age_days', 21)))
        if not (oldest <= when <= start):
            out.append(f'has a trend dated {when.isoformat()}, outside {oldest.isoformat()} to {start.isoformat()}: find what is happening now')
    return out


def trend_findings(ideas, week, status=None, before=None, cfg=None):
    """The trend gate lines (code trend), each {code, ref, line}. A day with an answered option is his and is never
    checked, as lens_findings does."""
    cfg = cfg or TIE
    if not cfg or str(week) < str(cfg.get('from') or '9999'):
        return []
    had = ic.keys_on(before) if before is not None else None
    ideas = ideas or {}
    out = []

    def say(ref, line):
        out.append({'code': CODE, 'ref': ref, 'line': f'{CODE}: {ref} {line} {RULE}'})

    days = ideas.get('days') if isinstance(ideas.get('days'), dict) else {}
    for day in ('mon', 'wed', 'fri'):
        opts = [(n, o) for n, o in enumerate(days.get(day) or [], 1) if isinstance(o, dict)]
        if not opts or any(not ic.option_open(ic.status_key(day, True, o), status, had) for _n, o in opts):
            continue
        for n, o in opts:
            if not his(o):
                for p in problems(o, week, cfg):
                    say(f'{day}-{n} ({str(o.get("id") or "")[:8]})', p)
    skip = set(cfg.get('skip_offday_kinds') or [])
    off = ideas.get('offdays') if isinstance(ideas.get('offdays'), dict) else {}
    for day, opts in off.items():
        for o in opts or []:
            if not isinstance(o, dict) or his(o) or o.get('kind') in skip:
                continue
            if not ic.option_open(ic.status_key(day, False, o), status, had):
                continue
            for p in problems(o, week, cfg):
                say(f'off-{day}-{o.get("id")}', p)
    return out


# ---------------------------------------------------------------------------------------------------------------------
# The AI observatory's weekly reading, as plan-week's gather reads it (control-center src/lib/aiTrends.ts, protocol
# 1.56.0, a directive's ai_trends). Momentum and counts only: calls are internal only and never reach content (Ruling,
# Krish, 2026-12-03), so no call, claim, probability, Brier score, summary or note is kept, even from a full reading.
# Context for finding the trend an option follows, never a trend's source: the gate above still wants a dated https page.
#
# Read from Control Center's read-only route on content-engine's own operator key (GET /api/trends/content-engine,
# control-center api/trends/[caller].ts): one select, no directive ensured or marked, Cache-Control: no-store. A growth
# engine's directive is never fetched and its bearer never borrowed. No key, a refusal or a network failure answers
# not_read with the reason, so the gather goes on and a thin context is said, never silent.

ORIGIN = 'https://controlcenter.krishraja.com'
TOKEN_ENV = 'ENGINE_OPERATOR_TOKEN'
CALLER = 'content-engine'

CALL_COUNTS = ('open', 'due', 'resolved', 'not_checkable')
SLUG = re.compile(r'^[a-z0-9][a-z0-9_.-]{0,80}$')
DIRECTIONS = ('up', 'down')
STAMP = re.compile(r'^\d{4}-\d{2}-\d{2}(?:T\d{2}:\d{2}(?::\d{2}(?:\.\d+)?)?(?:Z|[+-]\d{2}:?\d{2})?)?$')


def _num(v):
    return v if isinstance(v, (int, float)) and not isinstance(v, bool) else None


def _whole(v):
    return v if isinstance(v, int) and not isinstance(v, bool) and v >= 0 else None


def _slug(v):
    return v if isinstance(v, str) and SLUG.fullmatch(v) else None


def ai_trends_counts(block):
    """The ai_trends block reduced to momentum and counts: {status: ok, as_of, run_id, reported_at, domains, movers,
    series, calls_count} or {status: none|not_read, reason}. Unknown is said, never an empty reading. Every kept value
    is a number, a slug, a date or one of up/down, so no text from the reading can pass through."""
    if not isinstance(block, dict):
        return {'status': 'not_read', 'reason': 'no ai_trends block in the answer'}
    if block.get('status') != 'ok':
        return {'status': block.get('status') if block.get('status') in ('none', 'not_read') else 'not_read',
                'reason': str(block.get('reason') or 'no reason given')[:160]}
    r = block.get('reading')
    if not isinstance(r, dict) or not _day(r.get('as_of')):
        return {'status': 'not_read', 'reason': 'ai_trends said ok with no reading'}
    domains = [{'domain': _slug(d.get('domain')), 'observations': _whole(d.get('observations')), 'momentum': _num(d.get('momentum'))}
               for d in r.get('domains') or [] if isinstance(d, dict) and _slug(d.get('domain'))]
    movers = [{'key': _slug(m.get('key')), 'domain': _slug(m.get('domain')),
               'direction': m.get('direction') if m.get('direction') in DIRECTIONS else None, 'momentum': _num(m.get('momentum'))}
              for m in r.get('movers') or [] if isinstance(m, dict) and _slug(m.get('key'))]
    series = [{'series_key': _slug(s.get('series_key')), 'points': _whole(s.get('points')),
               'last_observed_on': _day(s.get('last_observed_on')), 'momentum': _num(s.get('momentum'))}
              for s in r.get('series') or [] if isinstance(s, dict) and _slug(s.get('series_key'))]
    cs = r.get('calls_summary') if isinstance(r.get('calls_summary'), dict) else {}
    import news_questions
    news = news_questions.counts(r.get('news'))
    metrics = ('active', 'open', 'revised', 'held', 'reports')
    d = r.get('discovery')
    discovery = {k: d[k] for k in metrics} if isinstance(d, dict) and all(_whole(d.get(k)) is not None for k in metrics) else None
    at = block.get('reported_at')
    return {'status': 'ok', 'as_of': _day(r['as_of']), 'run_id': _slug(block.get('run_id')),
            'reported_at': at if isinstance(at, str) and STAMP.fullmatch(at) else None,
            **({'discovery': discovery} if discovery else {}),
            **({'news': news} if news else {}), 'domains': domains, 'movers': movers, 'series': series,
            'calls_count': {k: cs[k] for k in CALL_COUNTS if _whole(cs.get(k)) is not None}}


def _day(v):
    try:
        return date.fromisoformat(str(v)[:10]).isoformat() if v else None
    except ValueError:
        return None


def _get(url, token, timeout=30):
    """(status, json) from a GET. Never raises for HTTP or network errors (status None when unreachable); never prints
    the token."""
    import urllib.error
    import urllib.request
    req = urllib.request.Request(url, method='GET', headers={'Authorization': 'Bearer ' + token, 'Accept': 'application/json'})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, json.loads(r.read() or b'{}')
    except urllib.error.HTTPError as e:
        try:
            return e.code, json.loads(e.read() or b'{}')
        except ValueError:
            return e.code, {}
    except (urllib.error.URLError, OSError, ValueError) as e:
        return None, {'error': type(e).__name__}


def read_ai_trends(fetch=None, environ=None):
    """The reading for the gather, from GET /api/trends/content-engine on the engine's own operator key, reduced to
    momentum and counts by ai_trends_counts. fetch(url, token) -> (status, json) and environ are for tests."""
    import os
    env = os.environ if environ is None else environ
    token = env.get(TOKEN_ENV) or ''
    if not token:
        return {'status': 'not_read', 'reason': f'no {TOKEN_ENV} in this run, so the trends route was not called'}
    url = (env.get('CONTROL_CENTER_URL') or ORIGIN).rstrip('/') + '/api/trends/' + CALLER
    status, body = (fetch or _get)(url, token)
    if fetch is None and environ is None and status is None and url == ORIGIN + '/api/trends/' + CALLER:
        import engine
        if engine.BASE == engine.PROXY_KEYED_BASE:
            status, body = _get(engine.BASE + '/api/trends/planning', token)
    if status != 200 or not isinstance(body, dict):
        return {'status': 'not_read', 'reason': f'the trends route answered {status if status else "nothing (unreachable)"}'}
    return ai_trends_counts(body.get('ai_trends'))