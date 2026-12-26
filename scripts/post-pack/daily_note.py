#!/usr/bin/env python3
"""daily_note: one written Substack Note on a weekday, drawn only from something Krish has already approved.

Until now a Note was only a by-product: of the Monday, Wednesday and Friday pieces, and on Saturday of the weekly email
(scripts/post-pack/saturday_note.py, which this reuses and does not change). Settings: config/daily-note.json.

This script writes no words and calls no model. It picks the source, prepares the brief, records the voice check and
files the finished words. A Claude session writes the words, after reading the krish-voice skill live.

    python3 scripts/post-pack/daily_note.py pick  --date YYYY-MM-DD --used FOLDER|none [--view VIEW.json ...] --out DIR
    python3 scripts/post-pack/daily_note.py brief --source DIR/note-source.json --out DIR
    python3 scripts/post-pack/daily_note.py voice --words WORDS.txt --out DIR
    python3 scripts/post-pack/daily_note.py make  --source DIR/note-source.json --words WORDS.txt --voice DIR/note-voice.json
                                                  --repeat-receipt DIR/repeat-gate.json --second-read passed|held
                                                  --used FOLDER|none [--view VIEW.json ...] --out DIR

pick   reads the week's board (this week's and last week's; read only) and names one approved source: a published piece,
       an approved weekly email or an approved idea. A day with none has no Note, and pick says so (exit 3).
voice  asks the voice check about the exact words and, only when they pass, writes a record holding their sha256.
make   refuses words with no voice record for exactly those words, words that carry a web address, and a source the
       board no longer shows as approved. It writes the Note's record (words, source and the link in its own field) and
       the draft piece manifest Growth reads, with the words under substack-notes. Krish then gives it one press; only
       that press lets `piece_manifest.py seal` make the file Growth can post from.

While config/daily-note.json `enabled` is false, make writes a rehearsal record only, and no manifest.

Exit 0 done, 1 refused, 2 not checked (the board or the voice check could not be asked: it holds, never a pass),
3 no Note that day. Nothing here posts, sends, files to the library or writes to the board.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
from pathlib import Path
import re
import sys
import unicodedata

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))
import channel_captions  # noqa: E402
import piece_manifest  # noqa: E402
import repeat_gate  # noqa: E402
import saturday_note  # noqa: E402
import subscribe_links  # noqa: E402
import voice_gate  # noqa: E402

CONFIG = ROOT / 'config' / 'daily-note.json'
DAYS = ('mon', 'tue', 'wed', 'thu', 'fri', 'sat', 'sun')
UUID = re.compile(r'[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}')
DAY_WORDS = ('Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday')
# A web address in any form a reader or a platform would turn into a link, looked for in the words as address_text reads
# them. No list of endings: any new one would slip through. apps/control-plane/api/board/_note.ts holds the same rule, and
# tests/fixtures/note-words-cases.json is the one list of cases both are tested on.
LINK = re.compile(r'[a-z][a-z0-9+.-]*://\S*|\S*@\S*|\d{1,3}(?:\.\d{1,3}){3}\S*|</?[a-z!][^>]*>?', re.I)
JOINED = re.compile(r'[\w.-]*[\w-]\.[^\W\d_]{2,}\S*')
Refused = saturday_note.Refused


class NoNote(Exception):
    """There is no Note that day, with the reason in a plain sentence."""


def config():
    return json.loads(CONFIG.read_text(encoding='utf-8'))


def sha256(data):
    return hashlib.sha256(data if isinstance(data, bytes) else data.encode('utf-8')).hexdigest()


def day_of(date):
    return DAYS[date.weekday()]


def note_date(text, cfg):
    """The Note's day, or NoNote for a day the route does not make one."""
    date = dt.date.fromisoformat(str(text))
    day = day_of(date)
    if day == 'sat':
        raise NoNote('Saturday\'s Note points at the weekly email, and scripts/post-pack/saturday_note.py makes it.')
    if day not in cfg['days']:
        raise NoNote(f'{DAY_WORDS[date.weekday()]} has no Note: nothing is published that day.')
    return date


def weeks_of(date):
    """This week's Monday and last week's: the two boards a source may come from."""
    monday = date - dt.timedelta(days=date.weekday())
    return [monday, monday - dt.timedelta(days=7)]


def https_links(rows):
    return [{'label': str(r.get('label') or 'Link'), 'href': r['href']} for r in rows or []
            if isinstance(r, dict) and str(r.get('href', '')).startswith('https://')]


def unread(views):
    """What the boards say they could not read. An unread approval is unknown, never "not approved"."""
    names = {'approvals': 'Krish\'s approvals', 'pieces': 'the week\'s pieces', 'presses': 'Krish\'s presses', 'posted': 'what was posted'}
    return [words for key, words in names.items() if any((v.get('sources') or {}).get(key) is False for v in views)]


def held_day(day):
    """Whether Krish's latest answer for the day takes it back (the board's own rule: _yes.ts yesByDay, yes.py by_day)."""
    return isinstance((day or {}).get('yes'), dict) and day['yes'].get('approved') is False


def candidates(views, date, cfg):
    """Every approved source on the given boards that is not after the Note's day and is inside the look-back. One idea is
    one source, whichever names the board shows it under (an option, and the piece made from it): `refs` holds them all.
    An approval on a day he has since taken back is no approval; what is already published stays published."""
    out = []
    order = cfg['sources']['order']
    first = date - dt.timedelta(days=cfg['sources']['look_back_days'])

    def add(kind, refs, on, title, facts, links):
        if not (first <= on <= date and str(title or '').strip()):
            return
        new = {'kind': kind, 'ref': refs[0], 'refs': list(refs), 'date': on.isoformat(), 'title': str(title).strip(),
               'facts': [str(f).strip() for f in facts if str(f or '').strip()], 'links': links}
        for old in [c for c in out if set(c['refs']) & set(new['refs'])]:
            out.remove(old)
            best, other = (new, old) if order.index(new['kind']) < order.index(old['kind']) else (old, new)
            new = {**best, 'refs': [*best['refs'], *(x for x in other['refs'] if x not in best['refs'])],
                   'facts': [*best['facts'], *(x for x in other['facts'] if x not in best['facts'])],
                   'links': [*best['links'], *(x for x in other['links'] if x not in best['links'])]}
        out.append(new)

    for view in views:
        for d in view.get('days') or []:
            try:
                on = dt.date.fromisoformat(str(d.get('date')))
            except (AttributeError, ValueError):
                continue
            held = held_day(d)
            for p in d.get('pieces') or []:
                stage = p.get('stage') or {}
                refs = ['piece:' + str(p.get('id') or '').lower()]
                links = https_links(stage.get('links'))
                if stage.get('state') == 'live':
                    add('published_piece', refs, on, p.get('title'), [], links)
                elif not held and isinstance(p.get('approval'), dict) and p['approval'].get('at'):
                    add('approved_idea', refs, on, p.get('title'), [], links)
            for o in d.get('options') or []:
                # Both have to say it: the option's status and the outcome Krish gave it.
                live = (o.get('stage') or {}).get('state') == 'live'
                if o.get('status') == 'approved' and (o.get('outcome') or {}).get('id') == 'approved' and (live or not held):
                    facts = [o.get('text')] + [f'{s.get("headline")}: {s.get("what")} (source: {s.get("source")}, {s.get("href")})'
                                              for s in o.get('stories') or [] if isinstance(s, dict) and s.get('href')]
                    refs = ['option:' + str(o.get('doc_id') or o.get('id'))]
                    refs += ['piece:' + i for i in dict.fromkeys(str(o.get(k) or '').lower() for k in ('piece_id', 'id')) if UUID.fullmatch(i)]
                    add('published_piece' if live else 'approved_idea', refs, on,
                        o.get('title'), facts, https_links((o.get('stage') or {}).get('links')))
            e = d.get('edition')
            if isinstance(e, dict) and e.get('state') == 'approved' and e.get('sha256') and e.get('sha256') == e.get('approved_sha256'):
                add('approved_edition', ['edition:' + str(e.get('edition_date'))], on, e.get('subject'),
                    [e.get('preview_text'), *(e.get('contents') or [])], [])
    # By kind, then the most recent day first, then the reference, so the same boards always give the same source.
    out.sort(key=lambda c: c['ref'])
    out.sort(key=lambda c: c['date'], reverse=True)
    out.sort(key=lambda c: order.index(c['kind']))
    return out


def used_refs(folder, but=None):
    """The sources earlier Notes were drawn from, under every name each had: every daily-note.json under the folder. `but`
    leaves out one day's own Note, so a day's Note can be made again."""
    refs = set()
    if not Path(folder).is_dir():
        raise Refused([f'{folder}: there is no such folder of earlier Notes, so which sources are used is unknown'], code=2)
    for path in sorted(Path(folder).rglob('daily-note.json')):
        try:
            note = json.loads(path.read_text(encoding='utf-8'))
            if but is None or note['date'] != but.isoformat():
                refs.update([note['source']['ref'], *(note['source'].get('refs') or [])])
        except (OSError, ValueError, KeyError, TypeError):
            raise Refused([f'{path}: an earlier Note that cannot be read, so its source is unknown'])
    return refs


def day_check(date, views, cfg):
    """The day's place on the boards, or why it can have no Note of its own. A board that could not read his approvals is
    not checked (code 2): it never says that nothing is approved."""
    missing = unread(views)
    if missing:
        raise Refused([f'the board could not read {" or ".join(missing)}, so what he approved is not known'], code=2)
    day = next((d for v in views for d in v.get('days') or [] if d.get('date') == date.isoformat()), None)
    if day is None:
        raise Refused([f'the boards given do not hold {date.isoformat()}'], code=2)
    if cfg['channel'] in ((day.get('manifest') or {}).get('channels') or []):
        raise NoNote(f'{date.isoformat()} already has its Note: the day\'s own piece carries one for Substack Notes.')
    return day


def pick(date, views, used=(), cfg=None):
    """The one source for the day's Note, or NoNote."""
    cfg = cfg or config()
    if held_day(day_check(date, views, cfg)):
        raise NoNote(f'No Note on {date.isoformat()}: Krish took back his yes for that day.')
    found = candidates(views, date, cfg)
    fresh = [c for c in found if not set(c['refs']) & set(used)]
    if not fresh:
        raise NoNote(f'No Note on {date.isoformat()}: ' + (
            'every approved source of the last week already has its Note.' if found else
            'there is no published piece, approved weekly email or approved idea to draw it from.') + ' Nothing is invented to fill the day.')
    return {'schema': cfg['schema'], 'date': date.isoformat(), 'day': day_of(date), **{'source': fresh[0]}}


def brief(picked, cfg=None):
    cfg = cfg or config()
    w, s = cfg['writer'], picked['source']
    lines = [w['head'], w['before'], '', 'Its reader: ' + channel_captions.reader_line() + '.',
             f'It is for {DAY_WORDS[DAYS.index(picked["day"])]} {picked["date"]}.', '']
    lines += [r.format(**cfg['words']) for r in w['rules']]
    lines += ['', f'The source is {cfg["sources"]["rows"][s["kind"]]["label"]}, dated {s["date"]} ({s["ref"]}).', 'Its title: ' + s['title']]
    lines += ['From the source: ' + f for f in s['facts']]
    lines += [f'Read it in full before you write: {x["label"]}, {x["href"]}' for x in s['links']]
    if s['ref'].startswith('piece:'):
        lines.append('Read the piece\'s own record in full before you write: GET /api/content-ideas?id=' + s['ref'].split(':', 1)[1])
    return '\n'.join(lines) + '\n'


def clean(words):
    return (words or '').strip()


def address_text(words):
    """The words as a link finder may read them: full-width letters and signs made plain, invisible characters gone, and
    every kind of full stop the same."""
    plain = ''.join(c for c in unicodedata.normalize('NFKC', words) if unicodedata.category(c) != 'Cf' and not '\ufe00' <= c <= '\ufe0f')
    return re.sub('[\u3002\uff0e\uff61\u2024]', '.', plain)


def address_finding(words):
    """Why the words count as carrying a web address, or None."""
    text = address_text(words)
    found = LINK.search(text)
    if found:
        return f'the words carry a web address, an @ or a page tag ("{found.group(0)[:60]}"); the link goes in its own field'
    found = JOINED.search(text)
    return f'the words carry a web address, or a full stop with no space after it ("{found.group(0)[:60]}"); take the address out, or add the space' if found else None


def words_findings(words, cfg):
    """Every reason the words are refused before the voice check: the Saturday Note's own rules, and no web address."""
    found = address_finding(words)
    out = [found] if found else []
    return out + saturday_note.words_findings(words, cfg)


def voice_record(words, cfg=None, call=None, key=None, now=None):
    """The record of a passed voice check on exactly these words, or Refused (code 2 when it could not be asked)."""
    cfg = cfg or config()
    words = clean(words)
    bad = words_findings(words, cfg)
    if bad:
        raise Refused(bad)
    channel = voice_gate.MANIFEST_CHANNEL[cfg['channel']]
    checked, found = voice_gate.check(words, channel, call, key)
    if found:
        raise Refused([f'voice {m}' for m in found])
    if not checked:
        raise Refused(['the voice check could not be asked (Control Center); the Note holds'], code=2)
    return {'schema': cfg['voice']['schema'], 'channel': channel, 'words_sha256': sha256(words), 'passed': True, 'checked_at': stamp(now)}


def stamp(now=None):
    return (now or dt.datetime.now(dt.timezone.utc)).astimezone(dt.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


def voice_problems(record, words, cfg):
    if not isinstance(record, dict) or record.get('schema') != cfg['voice']['schema']:
        return ['there is no recorded voice check for these words: run the voice command first']
    if record.get('passed') is not True or record.get('channel') != voice_gate.MANIFEST_CHANNEL[cfg['channel']] \
            or not piece_manifest.checked_time(record.get('checked_at')):
        return ['the voice record does not say these words passed on the Substack Notes channel']
    if record.get('words_sha256') != sha256(words):
        return ['the voice record is for other words: they changed after the check, so run the voice command again']
    return []


def link_of(date, cfg):
    """The one link, in its own field, never in the words: the channel's own subscribe link for this Note,
    named by the documented rule for a post on one channel, so it is the very link Growth builds for the same slot."""
    field = subscribe_links.config()['counted_route']['link_field'][cfg['channel']]
    if field != cfg['link']['field']:
        raise Refused([f'the link field is {field} in config/subscribe-links.json and {cfg["link"]["field"]} in config/daily-note.json'])
    slot = cfg['slot'].format(date=date.isoformat())
    return {'field': field, 'url': subscribe_links.subscribe_url(cfg['channel'], subscribe_links.item_content(slot, cfg['channel']))}


def paths(date, cfg):
    folder = cfg['library']['folder'].format(date=date.isoformat(), day_short=DAY_WORDS[date.weekday()][:3])
    return {k: f'3 Posts/{folder}/{cfg["library"][k]}' for k in ('note', 'manifest')}


def source_now(source, date, views, cfg):
    """The source as the boards show it now, by any of its names, or None when it no longer stands."""
    refs = {source.get('ref'), *(source.get('refs') or [])}
    return next((c for c in candidates(views, date, cfg) if refs & set(c['refs'])), None)


def seal_problems(note, press_at, views, cfg=None):
    """Why his press on this filed Note may not be sealed now, for piece_manifest.py seal: he has since taken back the
    Note's day, or the source it was drawn from."""
    cfg = cfg or config()
    date = dt.date.fromisoformat(str(note.get('date')))
    day = day_check(date, views, cfg)
    at = lambda text: dt.datetime.fromisoformat(str(text).replace('Z', '+00:00'))
    out = []
    # His press on the Note is an answer too: only a take-back at or after it stands above it.
    if held_day(day) and (not piece_manifest.checked_time(day['yes'].get('at')) or at(day['yes']['at']) >= at(press_at)):
        out.append(f'he took back his yes for {date.isoformat()} after he approved this Note')
    if source_now(note.get('source') or {}, date, views, cfg) is None:
        out.append(f'the board does not show {(note.get("source") or {}).get("ref")} as approved or published now')
    return out


def make(picked, words, voice, repeat_receipt, second_read, views, words_bytes=None, cfg=None, now=None, used=()):
    """(record, manifest bytes or None): the Note as Growth will read it, or Refused. A rehearsal has no manifest."""
    cfg = cfg or config()
    words = clean(words)
    date = note_date(picked.get('date'), cfg)
    if picked.get('schema') != cfg['schema'] or picked.get('day') != day_of(date) or not isinstance(picked.get('source'), dict):
        raise Refused(['the source file is not one the pick command wrote'])
    # The day is checked again too: a piece's own Note may have arrived, or he may have taken the day back.
    if held_day(day_check(date, views, cfg)):
        raise NoNote(f'No Note on {date.isoformat()}: Krish took back his yes for that day.')
    bad = words_findings(words, cfg) + voice_problems(voice, words, cfg)
    # The approval is read again from the board, never from the source file.
    held = source_now(picked['source'], date, views, cfg)
    if held is None:
        bad.append(f'the board does not show {picked["source"].get("ref")} as approved or published now, so it cannot be a source')
    elif set(held['refs']) & set(used):
        bad.append(f'{held["ref"]} already has its Note, and a source is used once')
    if second_read not in ('passed', 'held'):
        bad.append('say whether a separate reader has read the words against the source: passed or held')
    stopped, flags = repeat_gate.handoff_problems(repeat_receipt, [sha256(words_bytes if words_bytes is not None else words)])
    bad += stopped
    if bad:
        raise Refused(bad)
    live = cfg['enabled'] is True
    record = {'schema': cfg['schema'], 'date': date.isoformat(), 'day': day_of(date), 'piece_id': cfg['piece_id'].format(date=date.isoformat()),
              'channel': cfg['channel'], 'account': cfg['account'], 'slot': cfg['slot'].format(date=date.isoformat()),
              'words': words, 'words_sha256': sha256(words), 'link': link_of(date, cfg), 'source': held, 'voice': voice,
              'second_read': second_read, 'flags': list(flags), 'rehearsal': not live, 'manifest_sha256': None, 'library': paths(date, cfg),
              'made_by': 'content-engine', 'posted_by': 'growth-makeyourmindup, only after Krish approves this Note'}
    if not live:
        return record, None
    spec = {'piece_id': record['piece_id'], 'qa': {'state': second_read, 'checked_at': stamp(now)}, 'assets': [],
            'channels': {cfg['channel']: {'words': words, 'alt_text': None, 'assets': []}}, 'repeat_gate': repeat_receipt}
    data = piece_manifest.encode(piece_manifest.draft(spec))
    record['manifest_sha256'] = sha256(data)
    return record, data


def encode(record):
    return (json.dumps(record, indent=1, ensure_ascii=False) + '\n').encode('utf-8')


def read_views(files, date, read=None):
    """The boards given as files, or this week's and last week's read from the engine (GET only)."""
    if files:
        return [json.loads(Path(f).read_text(encoding='utf-8')) for f in files]
    try:
        if read is None:
            sys.path.insert(0, str(HERE.parent / 'edition'))
            import edition
            read = edition._engine_reader()
        return [read(f'/api/board/{monday.isoformat()}/view') for monday in weeks_of(date)]
    except Exception as error:  # no key, no network or an answer that is not the board: unknown is never "none approved"
        raise Refused([f'the board could not be read ({type(error).__name__}), so no source is known'], code=2) from error


def main(argv=None, voice_call=None, voice_key=None, read=None, cfg=None):
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    sub = ap.add_subparsers(dest='cmd', required=True)
    p = sub.add_parser('pick')
    p.add_argument('--date', required=True)
    p.add_argument('--used', required=True, help='the folder holding earlier Notes, or none when there are none yet')
    b = sub.add_parser('brief')
    v = sub.add_parser('voice')
    m = sub.add_parser('make')
    for x in (b, m):
        x.add_argument('--source', required=True, type=Path)
    for x in (v, m):
        x.add_argument('--words', required=True, type=Path)
    m.add_argument('--voice', required=True, type=Path)
    m.add_argument('--repeat-receipt', required=True, type=Path)
    m.add_argument('--second-read', required=True, choices=('passed', 'held'))
    m.add_argument('--used', required=True, help='the folder holding earlier Notes, or none when there are none yet')
    for x in (p, m):
        x.add_argument('--view', action='append', type=Path, help='a saved board view; left out, the boards are read from the engine')
    for x in (p, b, v, m):
        x.add_argument('--out', required=True, type=Path)
    a = ap.parse_args(argv)
    cfg = cfg or config()
    names = cfg['files']
    load = lambda path: json.loads(path.read_text(encoding='utf-8'))
    try:
        a.out.mkdir(parents=True, exist_ok=True)
        if a.cmd == 'pick':
            date = note_date(a.date, cfg)
            used = () if a.used == 'none' else used_refs(a.used)
            picked = pick(date, read_views(a.view, date, read), used, cfg)
            write = {names['source']: encode(picked)}
        elif a.cmd == 'brief':
            write = {names['brief']: brief(load(a.source), cfg).encode('utf-8')}
        elif a.cmd == 'voice':
            write = {names['voice']: encode(voice_record(a.words.read_text(encoding='utf-8'), cfg, voice_call, voice_key))}
        else:
            picked = load(a.source)
            date = note_date(picked.get('date'), cfg)
            raw = a.words.read_bytes()
            record, manifest = make(picked, raw.decode('utf-8'), load(a.voice) if a.voice.is_file() else None, load(a.repeat_receipt),
                                    a.second_read, read_views(a.view, date, read), raw, cfg,
                                    used=() if a.used == 'none' else used_refs(a.used, but=date))
            write = {names['note'] if manifest else names['rehearsal']: encode(record)}
            if manifest:
                write[names['manifest']] = manifest
    except NoNote as none:
        print('NO NOTE  ' + str(none))
        return 3
    except (Refused, piece_manifest.ManifestError, ValueError, OSError) as e:
        reasons, code = (e.reasons, e.code) if isinstance(e, Refused) else ([str(e)], 1)
        for r in reasons:
            print(('NOT CHECKED  ' if code == 2 else 'REFUSED  ') + r)
        return code
    for name, data in write.items():
        (a.out / name).write_bytes(data)
        print(f'{a.out / name}  sha256 {sha256(data)}')
    if a.cmd == 'make' and names['rehearsal'] in write:
        print('This is a rehearsal: the daily Note is switched off in config/daily-note.json, so there is no manifest and nothing Growth could post.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
