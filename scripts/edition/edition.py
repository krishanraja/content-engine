#!/usr/bin/env python3
"""edition: the weekly edition's tools, from the week's records to the package Krish approves for send.

Krish, 2026-11-25 (growth-makeyourmindup docs/plans/2026-11-25-weekly-edition/DESIGN.md, approved with every
recommendation): one email a week, "makeyourmindup weekly", every Saturday at 08:00 New York. It carries the week's live
Monday, Wednesday and Friday pieces, then the week's AI news for business leaders broadly, each checked against its
primary source, then a Pass it on line and one closing line. content-engine produces and drafts it; growth's Substack
step builds the Substack draft from the package and schedules it only on his press. Every setting is a row in
config/weekly-edition.json; the topic heads are the hub's subsectors, read from config/hub-sources.json by key.

    python3 scripts/edition/edition.py gather  --monday YYYY-MM-DD [--fixture DIR] --out FILE
        What the week offers the edition, read and never written: the week's live series pieces from their records
        (GET /api/board/<Monday>/view and GET /api/content-ideas?id=<piece>), the Saturday good-news stories (the view's
        weekly good-news option), and the news candidates from the week's daily hub editions (GET
        /api/board/<Monday>/edition/news, the hub pipeline's hub_snapshots rows), each under its subsector's head,
        inside the news window, the same story once, each tagged with its curation bucket and sectors, and the news
        filled by the curation mix's shares (curation.fill; an item in a bucket at 0 is left out, never a topic ban).
        The edition runs no gathering of its own. --fixture reads the same answers from files (view.json, hub-week.json, pieces/<id>.json), no network.
    python3 scripts/edition/edition.py link    URL --date YYYY-MM-DD --place PLACE
        One link with the edition's four tags (utm_content edition-<date>-<place>), the only way a link is written.
        The one exception is the Save link under each piece and news item (save_link, config save_links), which lands
        on makeyourmindup.ai with the story already saved and carries the site counter's from and src. It is off until
        Krish approves the format change; while on, gather gives each piece and candidate its save_url to copy.
    python3 scripts/edition/edition.py check   DRAFT [--json]
        The draft against the contract (content-engine-edition/2) and the copy rules: section order, word budgets, every
        news item with its primary source address and the quote that supports it, every link with its four tags and
        the right place, no em dash or en dash used as a dash, no exclamation mark, British spelling, never naming
        Krish, mind/make or CTRL, the copy lint and the publication's kill list (vendor/makeyourmindup/kill-list/).
        Exit 0 clean, 1 with problems, 2 unreadable.
    python3 scripts/edition/edition.py hold    --date YYYY-MM-DD [--gathered FILE] [--filed] --out FILE [--summary FILE]
        The one ask for Krish when a Saturday's edition is held, under one key a Saturday (config hold_ask), or the same
        ask closed once the edition is filed. It writes the record only: this repository has no route to his actions list.
    python3 scripts/edition/edition.py render  DRAFT --out preview.html
        A plain, accessible preview: real text throughout, structure only. The v5 Library's newsletter template is
        not wired into render yet (that is part of the v5 Substack branding, before anything sends), so nothing of it
        is drawn here; render() takes a template name and refuses one that is not approved in
        config/weekly-edition.json and registered in TEMPLATES (the hook it plugs into).
    python3 scripts/edition/edition.py package DRAFT --out DIR
        The package as the contract says: canonical bytes (UTF-8, keys sorted, two-space indent, a trailing newline)
        with its checks filled in, its sha256 over those exact bytes, the preview beside it, and the library path
        (3 Posts/<edition_date> Sat edition - makeyourmindup weekly/0 Publish/edition.draft.json), laid out in DIR so
        scripts/post-pack/send.py DIR files it. Refused while check finds a problem.

A week with no live piece follows config no_piece_week: hold (the default) drafts nothing; news_only drafts from approved
stories only, and the package then carries no_piece {"piece_ran": false, "drawn_from": [...]}. check and package need
--gathered for such a draft.

Nothing here sends, schedules, publishes or spends: only Krish's Approve for send on the Saturday card lets growth's
Substack step schedule the edition, and only for the draft whose sha256 his press binds.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import html
import json
import re
import subprocess
import sys
import urllib.parse
from pathlib import Path
from zoneinfo import ZoneInfo

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
CONFIG_PATH = ROOT / 'config' / 'weekly-edition.json'
HUB_SOURCES_PATH = ROOT / 'config' / 'hub-sources.json'
KILL_LIST = ROOT / 'vendor' / 'makeyourmindup' / 'kill-list' / 'kill-list.mjs'
for _path in (ROOT / 'scripts', ROOT / 'scripts' / 'post-pack', ROOT / 'scripts' / 'quick-edit'):
    if str(_path) not in sys.path:
        sys.path.insert(0, str(_path))

import copy_lint  # noqa: E402  config/copy-lint.json, the deterministic copy lint
import spelling  # noqa: E402  the British and US spellings of the same word (house rule BRITISH_SPELLING)
import curation  # noqa: E402  the curation mix: buckets, sectors and the one fill rule (config/curation-mix.json)

DAYS = ('mon', 'tue', 'wed', 'thu', 'fri', 'sat', 'sun')
DAYS_LONG = ('Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday')
ISO = re.compile(r'^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}(?::\d{2}(?:\.\d+)?)?(?:Z|[+-]\d{2}:\d{2})$')
EM_DASH = '\u2014'
EN_DASH = '\u2013'
# An en dash used as a dash: with a space on either side, or at either end of the text. A range ("9\u201313 Nov") is
# not a dash and passes.
EN_DASH_AS_DASH = re.compile(r'(?:^|\s)\u2013|\u2013(?:\s|$)')
DOUBLE_HYPHEN = re.compile(r'(?<!-)--(?!-)')
EXCLAMATION = re.compile(r'[!！ǃ]')
TOP_KEYS = ('schema', 'edition_date', 'week_of', 'name', 'subject', 'preview_text', 'sections', 'checks')
# Only in a week when no piece went live and no_piece_week is news_only: the package's own plain statement of that.
NO_PIECE_KEY = 'no_piece'
# Then, and only then, each item also names the approved story it comes from.
APPROVED_KEY = 'approved_id'
# What the board's view says it could read (its `sources`): with one of these false, no piece is not a fact.
WEEK_READS = {'approvals': 'the approvals', 'pieces': "the week's pieces", 'presses': "Krish's presses", 'posted': 'what was posted'}
ITEM_KEYS = ('text', 'source_name', 'source_url', 'quote', 'checked_at')
NUMBER_KEYS = ('figure',) + ITEM_KEYS
# Format 2 (Ruling, Krish, 2026-12-02: "Go but switch over now"): one question a week runs through his pieces with the
# week's news as its evidence, then the pieces with their figures, the week in numbers, and the rest of the news in
# clusters under questions.
SECTION_KEYS = {
    'opener': ('kind', 'text', 'signed'),
    'contents': ('kind', 'lines'),
    'thread': ('kind', 'question', 'paragraphs', 'pieces', 'evidence', 'figure'),
    'piece': ('kind', 'day', 'label', 'title', 'summary', 'url', 'video_url', 'cover', 'figure'),
    'numbers': ('kind', 'items', 'counts', 'card'),
    'news': ('kind', 'groups'),
    'pass_it_on': ('kind', 'text', 'url'),
    'close': ('kind', 'text'),
}
CHECK_KEYS = ('voice', 'kill_list', 'sources', 'words')
# The v5 Library's templates, by name, once one is wired in. None is: the approved page is the News Bill's
# (scripts/edition/template.py), which render() draws by look, and the v5 preview is structure only.
TEMPLATES: dict = {}


class EditionError(ValueError):
    """A reason to stop, in words a person can act on."""


# ---------------------------------------------------------------- settings

def config(path: Path = CONFIG_PATH) -> dict:
    return json.loads(path.read_text(encoding='utf-8'))


def hub_sources(path: Path | None = None) -> dict:
    """The hub pipeline's sources and subsectors (config/hub-sources.json), the six rooms of makeyourmindup.ai."""
    path = path or HUB_SOURCES_PATH
    if not path.is_file():
        raise EditionError(f'{path.name} is not here: the hub pipeline (content-engine, hub/daily-pipeline) merges before '
                           'the edition reads its subsectors and its rows')
    return json.loads(path.read_text(encoding='utf-8'))


def topic_heads(cfg: dict | None = None, heads_cfg: dict | None = None) -> list[dict]:
    """The news topic heads in the hub's own order: each subsector's label, read by its key from
    config/hub-sources.json, less any the edition leaves out, then the good-news group's head."""
    cfg = cfg or config()
    heads_cfg = heads_cfg or hub_sources()
    th = cfg['topic_heads']
    out = set(th.get('leave_out') or [])
    also = th.get('also') or []
    rows = list(heads_cfg[th['list']])
    for key in ([also] if isinstance(also, str) else list(also)):
        more = heads_cfg.get(key)
        # A list of lanes (trends) or one lane (radar_lane, Big tech moves; Ruling, Krish, 2026-12-17).
        rows += [more] if isinstance(more, dict) else list(more or [])
    heads = [{'key': row[th['key']], 'label': row[th['label']]} for row in rows if row[th['key']] not in out]
    return heads + [{'key': 'good_news', 'label': cfg['good_news']['topic']}]


def head_labels(cfg: dict | None = None, heads_cfg: dict | None = None) -> list[str]:
    return [h['label'] for h in topic_heads(cfg, heads_cfg)]


# ---------------------------------------------------------------- the week's dates

def as_date(text: str) -> dt.date:
    try:
        return dt.date.fromisoformat(str(text))
    except ValueError as error:
        raise EditionError(f'{text!r} is not a date (YYYY-MM-DD)') from error


def monday_arg(text: str) -> dt.date:
    day = as_date(text)
    if day.weekday() != 0:
        raise EditionError(f'{text} is a {day.strftime("%A")}, not a Monday')
    return day


def edition_date(monday: dt.date) -> dt.date:
    """The Saturday the week's edition sends on."""
    return monday + dt.timedelta(days=DAYS.index(config()['send']['day']))


def news_window(monday: dt.date, cfg: dict | None = None) -> tuple[dt.datetime, dt.datetime]:
    """The seven days to Friday 12:00 New York (DESIGN.md section 3, rule 1), as aware datetimes."""
    cfg = cfg or config()
    w = cfg['news_window']
    zone = ZoneInfo(w['ends']['timezone'])
    hour, minute = (int(x) for x in w['ends']['time'].split(':'))
    end_day = monday + dt.timedelta(days=DAYS.index(w['ends']['day']))
    end = dt.datetime(end_day.year, end_day.month, end_day.day, hour, minute, tzinfo=zone)
    return end - dt.timedelta(days=int(w['days'])), end


def folder_name(date: dt.date | str, cfg: dict | None = None) -> str:
    cfg = cfg or config()
    return cfg['library']['folder'].format(edition_date=str(date), name=cfg['name'])


def library_paths(date: dt.date | str, cfg: dict | None = None) -> dict:
    """Where the package lives in the library (the contract, section 3)."""
    cfg = cfg or config()
    folder = folder_name(date, cfg)
    return {'folder': folder, 'prefix': f'3 Posts/{folder}',
            'draft': f'3 Posts/{folder}/{cfg["library"]["draft"]}', 'preview': f'3 Posts/{folder}/{cfg["library"]["preview"]}'}


# ---------------------------------------------------------------- links

def place_of(role: str, day: str | None = None, cfg: dict | None = None) -> str:
    cfg = cfg or config()
    return cfg['links']['place_of'][role].format(day=day or '')


def tag(url: str, date: dt.date | str, place: str, cfg: dict | None = None) -> str:
    """The link with the edition's four tags, any older ones of the same names replaced."""
    cfg = cfg or config()
    links = cfg['links']
    if place not in links['places']:
        raise EditionError(f'{place!r} is not one of the edition\'s link places: {", ".join(links["places"])}')
    parts = urllib.parse.urlsplit(url)
    if parts.scheme != 'https' or not parts.netloc:
        raise EditionError(f'{url!r} is not an https address')
    names = ('utm_source', 'utm_medium', 'utm_campaign', 'utm_content')
    query = [(k, v) for k, v in urllib.parse.parse_qsl(parts.query, keep_blank_values=True) if k not in names]
    query += [('utm_source', links['utm_source']), ('utm_medium', links['utm_medium']), ('utm_campaign', links['utm_campaign']),
              ('utm_content', f'edition-{date}-{place}')]
    return urllib.parse.urlunsplit((parts.scheme, parts.netloc, parts.path, urllib.parse.urlencode(query), ''))


def link_problems(url, date: str, place: str, where: str, cfg: dict) -> list[str]:
    """Why a link of the edition's own does not carry its four tags for this place, or []."""
    links = cfg['links']
    if not isinstance(url, str):
        return [f'{where}: the link is missing']
    parts = urllib.parse.urlsplit(url)
    if parts.scheme != 'https' or not parts.netloc:
        return [f'{where}: {url!r} is not an https address']
    if parts.fragment:
        return [f'{where}: the link carries a #fragment; the four tags must end it']
    pairs = urllib.parse.parse_qsl(parts.query, keep_blank_values=True)
    out = []
    want = {'utm_source': links['utm_source'], 'utm_medium': links['utm_medium'], 'utm_campaign': links['utm_campaign'],
            'utm_content': f'edition-{date}-{place}'}
    for name, value in want.items():
        got = [v for k, v in pairs if k == name]
        if len(got) != 1:
            out.append(f'{where}: carries {name} {len(got)} times; it carries it once ({name}={value})')
        elif got[0] != value:
            out.append(f'{where}: {name} is {got[0]!r}, not {value!r}')
    content = want['utm_content']
    if not re.fullmatch(links['utm_content_pattern'], content):
        out.append(f'{where}: utm_content {content!r} does not match the route\'s pattern')
    return out


# ---------------------------------------------------------------- save links

def save_on(cfg: dict) -> bool:
    """Whether the edition carries Save links: off until Krish approves the format change (config save_links)."""
    return bool((cfg.get('save_links') or {}).get('on'))


def save_link(save_id: str, date: dt.date | str, cfg: dict | None = None) -> str:
    """The one Save link: makeyourmindup.ai with the save id and the site counter's from and src. A piece's id is
    piece:<its catalogue piece_id>; a story's is story:<the daily edition that ran it>/<its hub id>."""
    cfg = cfg or config()
    s = cfg['save_links']
    if not isinstance(save_id, str) or not re.fullmatch(s['id_pattern'], save_id):
        raise EditionError(f'{save_id!r} is not a save id (piece:<piece_id> or story:<YYYY-MM-DD>/<hub id>)')
    query = urllib.parse.urlencode([('save', save_id), ('from', s['from']), ('src', s['src'].format(date=date))])
    return f'{s["site"]}?{query}'


def save_problems(url, date: str, where: str, cfg: dict) -> list[str]:
    """Why a save_url is not the one Save link for this edition, or []."""
    s = cfg['save_links']
    if not isinstance(url, str):
        return [f'{where}: save_url missing (copy the save_url gather gives it; edition.py save_link builds it)']
    parts = urllib.parse.urlsplit(url)
    pairs = urllib.parse.parse_qsl(parts.query, keep_blank_values=True)
    site = urllib.parse.urlsplit(s['site'])
    if (parts.scheme, parts.netloc, parts.path or '/') != (site.scheme, site.netloc, site.path or '/') or parts.fragment:
        return [f'{where}: save_url goes to {s["site"]} and nowhere else']
    got = dict(pairs)
    if [k for k, _ in pairs] != ['save', 'from', 'src'] or not re.fullmatch(s['id_pattern'], got.get('save', '')):
        return [f'{where}: save_url is {s["site"]}?save=<id>&from={s["from"]}&src=<this edition>, built by edition.py save_link']
    out = []
    if got['from'] != s['from']:
        out.append(f'{where}: save_url from is {got["from"]!r}, not {s["from"]!r}')
    if got['src'] != s['src'].format(date=date):
        out.append(f'{where}: save_url src is {got["src"]!r}, not {s["src"].format(date=date)!r}')
    return out


def _save_check(x, where: str, date: str, cfg: dict) -> list[str]:
    """A piece or a news item's Save link: required and exact while save_links is on, refused while it is off."""
    if not isinstance(x, dict):
        return []
    if save_on(cfg):
        return save_problems(x.get('save_url'), date, where, cfg)
    if 'save_url' in x:
        return [f'{where}: save_url is not in the edition\'s format until Krish approves the Save link (config/weekly-edition.json save_links.on)']
    return []


# ---------------------------------------------------------------- words

def words_in(text) -> int:
    return len(str(text or '').split())


SENTENCE_END = re.compile(r'(?<=[.?])["”’)]?\s+(?=["“‘(]?[A-Z0-9])')


def sentences(text) -> list[str]:
    """Sentences, split at a full stop or question mark followed by a capital or a number: 'U.S. labels' stays one."""
    t = ' '.join(str(text or '').split())
    return [s for s in SENTENCE_END.split(t) if s.strip()] if t else []


def prose_fields(pkg: dict) -> list[tuple[str, str]]:
    """Every line a reader of the edition reads, by where it sits. A news item's quote, its source address and its
    checked_at are the evidence, never the edition's words, so they are not here."""
    out = [('subject', pkg.get('subject')), ('preview_text', pkg.get('preview_text'))]
    for n, s in enumerate(pkg.get('sections') or []):
        if not isinstance(s, dict):
            continue
        kind = s.get('kind')
        at = f'sections[{n}] {kind}'
        if kind in ('opener', 'pass_it_on', 'close'):
            out.append((f'{at} text', s.get('text')))
        elif kind == 'contents':
            out += [(f'{at} line {k + 1}', line) for k, line in enumerate(s.get('lines') or [])]
        elif kind == 'thread':
            out.append((f'{at} question', s.get('question')))
            out += [(f'{at} paragraph {k + 1}', para) for k, para in enumerate(s.get('paragraphs') or [])]
            out.append((f'{at} figure alt', _alt(s.get('figure'))))
        elif kind == 'piece':
            out += [(f'{at} {s.get("day")} label', s.get('label')), (f'{at} {s.get("day")} title', s.get('title')),
                    (f'{at} {s.get("day")} summary', s.get('summary')), (f'{at} {s.get("day")} cover alt', _alt(s.get('cover'))),
                    (f'{at} {s.get("day")} figure alt', _alt(s.get('figure')))]
        elif kind == 'numbers':
            for i, item in enumerate(s.get('items') or []):
                if isinstance(item, dict):
                    out += [(f'{at} item {i + 1} figure', item.get('figure')), (f'{at} item {i + 1}', item.get('text'))]
            out.append((f'{at} card alt', _alt(s.get('card'))))
        elif kind == 'news':
            for g, group in enumerate(s.get('groups') or []):
                if not isinstance(group, dict):
                    continue
                out.append((f'{at} group {g + 1} topic', group.get('topic')))
                out += [(f'{at} {group.get("topic")} item {i + 1}', item.get('text'))
                        for i, item in enumerate(group.get('items') or []) if isinstance(item, dict)]
    return [(where, text) for where, text in out if isinstance(text, str)]


def _alt(picture):
    return picture.get('alt') if isinstance(picture, dict) else None


def total_words(pkg: dict) -> int:
    """The words a reader reads: every prose line but the subject, the preview text, a number's figure (it is in its
    sentence) and the pictures' alt text."""
    return sum(words_in(text) for where, text in prose_fields(pkg)
               if where not in ('subject', 'preview_text') and not where.endswith(' alt') and not where.endswith(' figure'))


def picture_problems(picture, where: str, required: bool) -> list[str]:
    """A picture is an https address with alt text that states its point (config/weekly-edition.json figures), or
    null where it may be left out."""
    if picture is None and not required:
        return []
    if not isinstance(picture, dict) or not str(picture.get('url') or '').startswith('https://') or not str(picture.get('alt') or '').strip():
        return [f'{where}: needs an https url and plain alt text that states its point' + ('' if required else ', or null')]
    extra = [k for k in picture if k not in ('url', 'alt')]
    return [f'{where}: unknown keys {", ".join(extra)}'] if extra else []


def source_problems(item, where: str, cfg: dict, keys=ITEM_KEYS) -> list[str]:
    """An item against its primary source: who published it, its address exactly as published (never one of the
    edition's own tagged links), the words on it that support the item, and when it was read."""
    if not isinstance(item, dict):
        return [f'{where}: not an object']
    out = []
    extra = [k for k in item if k not in keys]
    if extra:
        out.append(f'{where}: unknown keys {", ".join(extra)}')
    if not str(item.get('text') or '').strip():
        out.append(f'{where}: text missing')
    if not str(item.get('source_name') or '').strip():
        out.append(f'{where}: source_name missing (who published the primary source)')
    url = item.get('source_url')
    parts = urllib.parse.urlsplit(url) if isinstance(url, str) else None
    if not parts or parts.scheme != 'https' or not parts.netloc:
        out.append(f'{where}: source_url is not an https address of the primary source')
    elif any(k == 'utm_source' and v == cfg['links']['utm_source'] for k, v in urllib.parse.parse_qsl(parts.query)):
        out.append(f'{where}: source_url carries the edition\'s tags; it is the primary source exactly as published')
    if not str(item.get('quote') or '').strip():
        out.append(f'{where}: quote missing (the words in the source that support the item)')
    if not ISO.match(str(item.get('checked_at') or '')):
        out.append(f'{where}: checked_at is not an ISO 8601 time')
    return out


def _digits(text) -> str:
    return re.sub(r'[^0-9]', '', str(text or ''))


def voice_problems(pkg: dict, cfg: dict) -> list[str]:
    """The copy rules on every line a reader reads: no em dash, no en dash or double hyphen used as a dash, no
    exclamation mark, British spelling, never naming Krish, mind/make or CTRL, and the copy lint's channel_copy rules."""
    out = []
    never = [(name, re.compile(r'(?<![A-Za-z0-9])' + re.escape(name) + r'(?![A-Za-z0-9])', 0 if name.isupper() else re.I))
             for name in cfg['copy']['never_name']]
    surface = cfg['copy']['copy_lint_surface']
    for where, text in prose_fields(pkg):
        if EM_DASH in text:
            out.append(f'{where}: has an em dash')
        if EN_DASH_AS_DASH.search(text) or DOUBLE_HYPHEN.search(text):
            out.append(f'{where}: has a dash used as a dash (an en dash with a space beside it, or "--")')
        if EXCLAMATION.search(text):
            out.append(f'{where}: has an exclamation mark')
        for name, pattern in never:
            if pattern.search(text):
                out.append(f'{where}: names {name}; makeyourmindup never does')
        us = sorted({w for w in re.findall(r"\b[a-z][a-z'’]+\b", text) if spelling.looks_us(w)})
        if us:
            out.append(f'{where}: US spelling ({", ".join(us)}); the edition is written in British spelling')
        for hit in copy_lint.copy_lint(text, surface):
            out.append(f'{where}: the copy lint refuses it ({hit["id"]}: {hit.get("match", "")!r})')
    return out


def kill_list_vetoes(text: str) -> list[str]:
    """The publication's kill list on the edition's words ([] when clean): node vendor/makeyourmindup/kill-list/
    kill-list.mjs --stdin. A kill list that cannot run is a veto, never a pass."""
    try:
        run = subprocess.run(['node', str(KILL_LIST), '--stdin'], input=text, capture_output=True, text=True,
                             encoding='utf-8', timeout=60)
    except (OSError, subprocess.SubprocessError) as error:
        return [f'the kill list could not run ({error})']
    if run.returncode == 0:
        return []
    vetoes = [' '.join(line.split()[2:5]) for line in run.stdout.splitlines() if line.startswith('VETO')]
    return vetoes or ['the kill list refused it']


# ---------------------------------------------------------------- the repeat gate

def repeat_gate_check(draft_path, draft, gate=None) -> tuple[list[str], list[str]]:
    """(problems, flags): the repeat gate on the edition's words, for the copy corrections only (tone.*, config/
    repeat-checks.json formats.edition), from the gate's start date by edition_date. Its receipt is written beside the
    draft as repeat-gate.json. Ruling (Krish, 2026-12-07): the repeat gate stops an asset only when a deterministic check
    fails for a correction traced to his own words; everything else is flagged, never stopped."""
    scripts = str(ROOT / 'scripts')
    if scripts not in sys.path:
        sys.path.append(scripts)
    import repeat_gate
    date = str((draft or {}).get('edition_date') or '')
    if not date or not repeat_gate.binds(date):
        return [], []
    receipt = Path(draft_path).with_name('repeat-gate.json')
    run = gate or (lambda argv: repeat_gate.main(argv, out=lambda line: print(line, file=sys.stderr)))
    run(['--format', 'edition', '--piece', f'edition-{date}', '--files', str(draft_path), '--receipt', str(receipt)])
    digest = hashlib.sha256(Path(draft_path).read_bytes()).hexdigest()
    problems, flags = repeat_gate.handoff_problems(receipt, [digest], need=True)
    return [f'repeat gate: {p}' for p in problems], [f'repeat gate flag: {f}' for f in flags]


# ---------------------------------------------------------------- check

def no_piece_setting(cfg: dict) -> str:
    """What a week with no live piece does: hold (the default) or news_only (config no_piece_week)."""
    value = cfg.get('no_piece_week', 'hold')
    if value not in cfg['no_piece_week_rules']['values']:
        raise EditionError(f'no_piece_week is {value!r}; it is one of {", ".join(cfg["no_piece_week_rules"]["values"])}')
    return value


def cited_items(pkg: dict) -> list[tuple[str, dict]]:
    """(where, item) for everything the edition cites: its evidence, its numbers and its news."""
    out = []
    for s in pkg.get('sections') if isinstance(pkg.get('sections'), list) else []:
        if not isinstance(s, dict):
            continue
        rows = {'thread': [('thread evidence', s.get('evidence'))], 'numbers': [('numbers item', s.get('items'))],
                'news': [(f'news {g.get("topic")} item', g.get('items')) for g in s.get('groups') or [] if isinstance(g, dict)]
                if isinstance(s.get('groups'), list) else []}.get(s.get('kind'), [])
        out += [(f'{where} {n + 1}', x) for where, items in rows if isinstance(items, list) for n, x in enumerate(items) if isinstance(x, dict)]
    return out


def no_piece_problems(pkg: dict, cfg: dict, gathered: dict | None) -> list[str]:
    """An edition that says no piece ran: allowed only while the setting is news_only, in a week the gather itself found
    without a live piece, every item naming the approved story it comes from and citing that story's own address, and with
    no line that implies a piece."""
    if no_piece_setting(cfg) != 'news_only':
        return [f'{NO_PIECE_KEY}: no piece ran, and no_piece_week is hold, so this week sends no edition']
    said = pkg[NO_PIECE_KEY]
    if not isinstance(said, dict) or set(said) != {'piece_ran', 'drawn_from'} or said['piece_ran'] is not False \
            or not isinstance(said['drawn_from'], list) or not said['drawn_from'] or not all(isinstance(x, str) and x for x in said['drawn_from']):
        return [f'{NO_PIECE_KEY}: it reads {{"piece_ran": false, "drawn_from": [the ids of the approved stories it uses]}}']
    out = []
    if not isinstance(gathered, dict) or gathered.get('week_of') != pkg.get('week_of'):
        out.append(f'{NO_PIECE_KEY}: give this week\'s gathered.json (--gathered), which shows that no piece went live and what is approved')
    else:
        if gathered.get('unread'):
            out.append(f'{NO_PIECE_KEY}: the week could not be read in full ({", ".join(gathered["unread"])}), so nobody knows that no piece ran')
        if gathered.get('pieces') != []:
            out.append(f'{NO_PIECE_KEY}: a piece did go live this week, so the edition carries it')
        import idea_checks
        # The page as compared: its query counts, because some sites name the page there; tracking tags do not.
        page = idea_checks.canon_url
        approved = {a.get('id'): a for a in gathered.get('approved') or [] if isinstance(a, dict)}
        out += [f'{NO_PIECE_KEY}: {x} is not on this week\'s approved list' for x in said['drawn_from'] if x not in approved]
        used = set()
        for where, item in cited_items(pkg):
            of = item.get(APPROVED_KEY)
            if not isinstance(of, str) or not of:
                out.append(f'{where}: {APPROVED_KEY} missing; with no piece, each item names the approved story it comes from')
                continue
            used.add(of)
            if of not in approved:
                out.append(f'{where}: {of} is not on this week\'s approved list')
            elif not page(approved[of].get('href')):
                out.append(f'{where}: the approved story {of} carries no address, so nothing can be cited from it')
            elif page(item.get('source_url')) != page(approved[of]['href']):
                out.append(f'{where}: its source is not the address the approved story {of} carries ({approved[of]["href"]})')
        if used != set(said['drawn_from']):
            out.append(f'{NO_PIECE_KEY}: drawn_from lists exactly the approved stories the items name: {", ".join(sorted(used)) or "none"}')
    patterns = [re.compile(x, re.I) for x in cfg['no_piece_week_rules']['never_implies']]
    for where, text in [('subject', str(pkg.get('subject') or '')), ('preview_text', str(pkg.get('preview_text') or '')), *prose_fields(pkg)]:
        hit = next((m.group(0) for m in (x.search(text) for x in patterns) if m), None)
        if hit:
            out.append(f'{where}: "{hit}" implies a piece ran this week, and none did')
    return list(dict.fromkeys(out))


def check(pkg, cfg: dict | None = None, heads_cfg: dict | None = None, kill=kill_list_vetoes, gathered: dict | None = None) -> dict:
    """The draft against the contract. {'problems': [...], 'warnings': [...], 'checks': {voice, kill_list, sources,
    words}}; a draft is ready when problems is empty. Pure but for the kill list, which tests can stand in for."""
    cfg = cfg or config()
    problems: list[str] = []
    warnings: list[str] = []
    if not isinstance(pkg, dict):
        return {'problems': ['the draft is not a JSON object'], 'warnings': [], 'checks': None}
    for k in pkg:
        if k not in TOP_KEYS and k != NO_PIECE_KEY:
            problems.append(f'{k}: not a key of {cfg["package_schema"]}')
    for k in TOP_KEYS[:-1]:
        if k not in pkg:
            problems.append(f'{k}: missing')
    no_piece = NO_PIECE_KEY in pkg
    named = (APPROVED_KEY,) if no_piece else ()
    if no_piece:
        problems += no_piece_problems(pkg, cfg, gathered)
    if pkg.get('schema') != cfg['package_schema']:
        problems.append(f'schema is {pkg.get("schema")!r}, not {cfg["package_schema"]!r}')
    if pkg.get('name') != cfg['name']:
        problems.append(f'name is {pkg.get("name")!r}, not {cfg["name"]!r}')
    date = str(pkg.get('edition_date') or '')
    try:
        sat = dt.date.fromisoformat(date)
        send_day = DAYS.index(cfg['send']['day'])
        if sat.weekday() != send_day:
            problems.append(f'edition_date {date} is a {sat.strftime("%A")}; the edition sends on a {DAYS_LONG[send_day]}')
        elif str(pkg.get('week_of')) != (sat - dt.timedelta(days=send_day)).isoformat():
            problems.append(f'week_of is {pkg.get("week_of")!r}; the Monday of {date} is {(sat - dt.timedelta(days=send_day)).isoformat()}')
    except ValueError:
        problems.append(f'edition_date {date!r} is not a date')
    subject = pkg.get('subject')
    s = cfg['subject']
    # The email is called Brain Food in its subject line (Ruling, Krish, 2026-12-01: "Agreed with Brain Food").
    # The length rule counts the words after the prefix, so the story still leads.
    prefix = s.get('prefix', '')
    if isinstance(subject, str) and prefix and not subject.startswith(prefix):
        problems.append(f'subject must start {prefix.strip()!r}: the Saturday email is called {prefix.rstrip(": ")}')
    rest = subject[len(prefix):] if isinstance(subject, str) and prefix and subject.startswith(prefix) else subject
    if not isinstance(rest, str) or not (s['min_chars'] <= len(rest.strip()) <= s['max_chars']):
        problems.append(f'subject is {len(rest.strip()) if isinstance(rest, str) else "not"} characters after the prefix; it is {s["min_chars"]} to {s["max_chars"]}')
    preview = pkg.get('preview_text')
    p = cfg['preview_text']
    if not isinstance(preview, str) or not (p['min_chars'] <= len(preview.strip()) <= p['max_chars']):
        problems.append(f'preview_text is {len(preview) if isinstance(preview, str) else "not"} characters; it is up to {p["max_chars"]}')

    sections = pkg.get('sections')
    if not isinstance(sections, list) or not sections:
        problems.append('sections: missing or empty')
        sections = []
    order = cfg['sections']
    kinds = [x.get('kind') if isinstance(x, dict) else None for x in sections]
    ranks = []
    for n, kind in enumerate(kinds):
        if kind not in order:
            problems.append(f'sections[{n}]: kind {kind!r} is not one of {", ".join(order)}')
        else:
            ranks.append(order.index(kind))
    if ranks != sorted(ranks):
        problems.append(f'sections are out of order: {", ".join(str(k) for k in kinds)}; the order is {", ".join(order)}')
    optional = set(cfg.get('optional_sections') or [])
    for kind in order:
        count = kinds.count(kind)
        if kind == 'piece':
            if no_piece and count:
                problems.append(f'{count} piece sections in an edition that says no piece ran')
            elif not no_piece and not (cfg['pieces']['min'] <= count <= cfg['pieces']['max']):
                problems.append(f'{count} piece sections; an edition carries {cfg["pieces"]["min"]} to {cfg["pieces"]["max"]} '
                                '(a week with no live piece sends no edition)')
        elif kind in optional:
            if count > 1:
                problems.append(f'{count} {kind} sections; there is at most one')
        elif count != 1:
            problems.append(f'{count} {kind} sections; there is exactly one')
    # save_url, on a piece and a news item, is held by _save_check: required while save_links is on (a good-news story may have none), refused while off.
    for n, x in enumerate(sections):
        if isinstance(x, dict) and x.get('kind') in SECTION_KEYS:
            extra = [k for k in x if k not in SECTION_KEYS[x['kind']] and not (x['kind'] == 'piece' and k == 'save_url')]
            if extra:
                problems.append(f'sections[{n}] {x["kind"]}: unknown keys {", ".join(extra)}')
    words = cfg['words']
    by_kind = {}
    for x in sections:
        if isinstance(x, dict):
            by_kind.setdefault(x.get('kind'), []).append(x)
    sources_ok = True

    opener = (by_kind.get('opener') or [{}])[0]
    o = words['opener']
    n_sent = len(sentences(opener.get('text')))
    if not (o['min_sentences'] <= n_sent <= o['max_sentences']):
        problems.append(f'opener: {n_sent} sentences; it is {o["min_sentences"]} to {o["max_sentences"]}')
    if words_in(opener.get('text')) > o['max_words']:
        problems.append(f'opener: {words_in(opener.get("text"))} words; at most {o["max_words"]}')
    if not isinstance(opener.get('signed'), bool):
        problems.append('opener: signed is true only when the opener is his own words, given by him, else false')

    pieces = by_kind.get('piece') or []
    days = [x.get('day') for x in pieces]
    allowed = cfg['pieces']['days']
    if any(d not in allowed for d in days):
        problems.append(f'piece days {days}: each is one of {", ".join(allowed)}')
    elif days != sorted(days, key=allowed.index) or len(set(days)) != len(days):
        problems.append(f'piece days {days}: in day order, each once')
    for x in pieces:
        day = str(x.get('day'))
        where = f'piece {day}'
        word = cfg['pieces']['day_words'].get(day, day)
        label = x.get('label')
        if not isinstance(label, str) or not label.startswith(f'{word}: ') or len(label) <= len(word) + 2:
            problems.append(f'{where}: label {label!r} reads "{word}: " then the day\'s question')
        if not isinstance(x.get('title'), str) or not x['title'].strip():
            problems.append(f'{where}: title missing (the piece\'s own approved title)')
        sw = words_in(x.get('summary'))
        b = words['piece_summary']
        if not (b['min_words'] <= sw <= b['max_words']):
            problems.append(f'{where}: summary is {sw} words; it is {b["min_words"]} to {b["max_words"]}')
        problems += link_problems(x.get('url'), date, place_of('piece', day, cfg), f'{where} url', cfg)
        if x.get('video_url') is not None:
            problems += link_problems(x.get('video_url'), date, place_of('video', day, cfg), f'{where} video_url', cfg)
        elif 'video_url' not in x:
            problems.append(f'{where}: video_url missing (a tagged link, or null)')
        problems += picture_problems(x.get('cover'), f'{where} cover', required=True)
        if 'figure' not in x:
            problems.append(f'{where}: figure missing (the piece\'s own figure from its live page, or null)')
        else:
            problems += picture_problems(x.get('figure'), f'{where} figure', required=False)
        problems += _save_check(x, where, date, cfg)

    contents = (by_kind.get('contents') or [{}])[0]
    lines = contents.get('lines')
    c = words['contents']
    if not isinstance(lines, list) or not all(isinstance(line, str) and line.strip() for line in lines):
        problems.append('contents: lines missing')
    elif not (c['min_lines'] <= len(lines) <= c['max_lines']):
        problems.append(f'contents: {len(lines)} lines; it is {c["min_lines"]} to {c["max_lines"]}, one a section')

    thread = (by_kind.get('thread') or [{}])[0]
    t = words['thread']
    question = thread.get('question')
    if not isinstance(question, str) or not question.strip().endswith('?') or len(question.strip()) > t['question_max_chars']:
        problems.append(f'thread: question is the week\'s one question, ending in a question mark, at most {t["question_max_chars"]} characters')
    paragraphs = thread.get('paragraphs')
    if not isinstance(paragraphs, list) or not paragraphs or not all(isinstance(x, str) and x.strip() for x in paragraphs):
        problems.append('thread: paragraphs missing')
    else:
        tw = sum(words_in(x) for x in paragraphs)
        least = cfg['no_piece_week_rules']['thread_min_words'] if no_piece else t['min_words']
        if not (least <= tw <= t['max_words']):
            problems.append(f'thread: {tw} words; it is {least} to {t["max_words"]}')
        if not paragraphs[-1].strip().endswith('?'):
            problems.append('thread: the last paragraph ends on an open question, never on advice or a lesson')
    through = thread.get('pieces')
    if no_piece:
        if through != []:
            problems.append('thread: pieces is an empty list, because no piece ran this week')
    elif not isinstance(through, list) or not through:
        problems.append('thread: pieces names the day of at least one of the week\'s pieces it runs through')
    elif any(d not in days for d in through):
        problems.append(f'thread: runs through {through}, but the edition\'s pieces are {days}')
    evidence = thread.get('evidence')
    if not isinstance(evidence, list):
        problems.append('thread: evidence is a list of the news items it uses (it may be empty in a thin week)')
        evidence = []
    elif len(evidence) > t['max_evidence']:
        problems.append(f'thread: {len(evidence)} pieces of evidence; at most {t["max_evidence"]}')
    if no_piece and not evidence:
        problems.append('thread: with no piece, the question needs at least one approved story as its evidence')
    for i, item in enumerate(evidence):
        found = source_problems(item, f'thread evidence {i + 1}', cfg, ITEM_KEYS + named)
        problems += found
        sources_ok = sources_ok and not found
    if 'figure' not in thread:
        problems.append('thread: figure missing (a picture that makes the question\'s one point, or null)')
    else:
        problems += picture_problems(thread.get('figure'), 'thread figure', required=False)

    numbers = (by_kind.get('numbers') or [{}])[0]
    nb = words['numbers']
    items = numbers.get('items')
    if not isinstance(items, list):
        problems.append('numbers: items is a list (it may be empty in a week with no checked number)')
        items = []
    elif not (nb['min_items'] <= len(items) <= nb['max_items']):
        problems.append(f'numbers: {len(items)} items; it is {nb["min_items"]} to {nb["max_items"]}')
    for i, item in enumerate(items):
        where = f'numbers item {i + 1}'
        found = source_problems(item, where, cfg, NUMBER_KEYS + named)
        if isinstance(item, dict):
            figure = str(item.get('figure') or '').strip()
            if not figure or not _digits(figure):
                found.append(f'{where}: figure is the number itself, as it reads ("$2.7 billion", "9 of 31")')
            elif _digits(figure) not in _digits(item.get('quote')):
                found.append(f'{where}: the figure {figure!r} is not in the quote from its source')
        problems += found
        sources_ok = sources_ok and not found
    nw = sum(words_in(x.get('text')) for x in items if isinstance(x, dict))
    if nw > nb['max_words']:
        problems.append(f'numbers: {nw} words; at most {nb["max_words"]}')
    counts = numbers.get('counts')
    if not isinstance(counts, dict) or not isinstance(counts.get('stories'), int) or not isinstance(counts.get('by_industry'), list):
        problems.append('numbers: counts are the week\'s stories counted by industry, copied from gather (stories, by_industry)')
    else:
        rows = [r for r in counts['by_industry'] if isinstance(r, dict)]
        heads = head_labels(cfg, heads_cfg)
        if any(r.get('industry') not in heads or not isinstance(r.get('stories'), int) or r['stories'] < 0 for r in rows) \
                or len(rows) != len(counts['by_industry']):
            problems.append('numbers: each count is {industry: a subsector head, stories: a whole number}')
        elif sum(r['stories'] for r in rows) != counts['stories']:
            problems.append(f'numbers: the counts by industry add up to {sum(r["stories"] for r in rows)}, not {counts["stories"]}')
    if 'card' not in numbers:
        problems.append('numbers: card missing (a v5 Library render of the numbers, or null)')
    else:
        problems += picture_problems(numbers.get('card'), 'numbers card', required=False)

    news = (by_kind.get('news') or [{}])[0]
    groups = news.get('groups') if by_kind.get('news') else []
    good = cfg['good_news']
    per_topic = cfg['news']['per_topic_max']
    topics_min, topics_max = cfg['news']['topics_min'], cfg['news']['topics_max']
    items_total = 0
    if by_kind.get('news'):
        if not isinstance(groups, list) or not groups:
            problems.append('news: groups missing (leave the section out in a week with no story for it)')
            groups = []
        elif not (topics_min <= len(groups) <= topics_max):
            problems.append(f'news: {len(groups)} groups; it is {topics_min} to {topics_max}, the good-news group among them')
    seen = set()
    topics = [g.get('topic') for g in groups if isinstance(g, dict)]
    if good['topic'] in topics and topics[-1] != good['topic']:
        problems.append(f'news: the {good["topic"]!r} group comes last')
    for g in groups:
        if not isinstance(g, dict):
            problems.append('news: a group is not an object')
            continue
        topic = g.get('topic')
        if topic != good['topic'] and (not isinstance(topic, str) or not topic.strip().endswith('?')):
            problems.append(f'news: the heading {topic!r} is a question its stories answer (ending in a question mark), or {good["topic"]!r}')
        if topic in seen:
            problems.append(f'news: heading {topic!r} twice; one group a heading')
        seen.add(topic)
        gi = g.get('items')
        if not isinstance(gi, list) or not gi:
            problems.append(f'news {topic}: no items')
            continue
        if topic == good['topic'] and len(gi) > good['max_items']:
            problems.append(f'news {topic}: {len(gi)} items; at most {good["max_items"]}')
        elif topic != good['topic'] and len(gi) > per_topic:
            problems.append(f'news {topic}: {len(gi)} items; at most {per_topic} a group')
        for i, item in enumerate(gi):
            where = f'news {topic} item {i + 1}'
            items_total += 1
            found = source_problems(item, where, cfg, ITEM_KEYS + ('save_url',) + named)
            problems += found
            sources_ok = sources_ok and not found
            # A good-news story comes from Krish's own choice and stands in no daily edition, so there is nothing on
            # makeyourmindup.ai to save: it carries no Save link, unless the hub ran it too.
            if not (save_on(cfg) and topic == good['topic'] and isinstance(item, dict) and 'save_url' not in item):
                problems += _save_check(item, where, date, cfg)
            if isinstance(item, dict):
                ns = len(sentences(item.get('text')))
                b = words['news_item']
                if not (b['min_sentences'] <= ns <= b['max_sentences']):
                    problems.append(f'{where}: {ns} sentences; an item is {b["min_sentences"]} to {b["max_sentences"]}')
    n = cfg['news']
    if items_total > n['max_items']:
        problems.append(f'news: {items_total} items; at most {n["max_items"]}')
    elif items_total < n['send_min_items']:
        problems.append(f'news: {items_total} items; the edition goes with at least {n["send_min_items"]}')

    pio = (by_kind.get('pass_it_on') or [{}])[0]
    if len(sentences(pio.get('text'))) != 1:
        problems.append('pass_it_on: one sentence')
    page = cfg['links']['subscribe_page']
    url = pio.get('url')
    if not isinstance(url, str) or urllib.parse.urlsplit(url)._replace(query='', fragment='').geturl() != page:
        problems.append(f'pass_it_on url: it goes to the one subscribe page, {page}')
    problems += link_problems(url, date, place_of('pass_it_on', None, cfg), 'pass_it_on url', cfg)
    close = (by_kind.get('close') or [{}])[0]
    if len(sentences(close.get('text'))) > words['close']['max_sentences'] or not str(close.get('text') or '').strip():
        problems.append('close: one line')

    voice = voice_problems(pkg, cfg)
    problems += voice
    vetoes = kill('\n'.join(text for _, text in prose_fields(pkg)))
    problems += [f'the kill list vetoes it: {v}' for v in vetoes]
    total = total_words(pkg)
    t = words['total']
    if total > t['max_words']:
        problems.append(f'{total} words; the edition reads in about five minutes, at most {t["max_words"]}')
    elif total < t['min_words']:
        warnings.append(f'{total} words, under the {t["min_words"]} a full week runs to')
    checks = {'voice': 'fail' if voice else 'pass', 'kill_list': 'fail' if vetoes else 'pass',
              'sources': 'pass' if sources_ok else 'fail', 'words': total}
    if 'checks' in pkg and pkg['checks'] != checks:
        problems.append(f'checks {pkg["checks"]} are not what the check finds ({checks}); package fills them')
    return {'problems': problems, 'warnings': warnings, 'checks': checks}


# ---------------------------------------------------------------- render

def its_card(page: Path) -> None:
    """The card beside a News Bill page: its headings are our own words, and it is filed only when a named reader has answered for them."""
    sys.path.insert(0, str(ROOT / 'scripts' / 'covers'))
    import bill_cards  # noqa: PLC0415
    import bill_printed  # noqa: PLC0415
    ours = bill_printed.headings(page.read_text(encoding='utf-8'), config()['section_heads'].values())
    bill_cards.beside(str(page), [bill_printed.card(ours)] if ours else [])


def edition_look(pkg: dict, cfg: dict, look: str | None = None) -> str:
    """The look of an edition's preview: the one asked for by name, else the default (config/look.json) for an edition dated
    from the day it changed, once its page is approved (template.approved). An older edition stays v5, the plain preview."""
    sys.path.insert(0, str(ROOT / 'scripts'))
    import look as looks  # noqa: PLC0415
    if look:
        return looks.canonical(look)
    chosen, before = looks.config(), str(looks.config().get('before', {}).get('day'))
    approved = cfg['template']['approved'] is True and cfg['template']['name'] == chosen['default']
    return chosen['default'] if approved and str(pkg.get('edition_date') or '') >= before else 'v5'


def render(pkg: dict, template: str | None = None, cfg: dict | None = None, look: str | None = None) -> str:
    """The preview page, in the look asked for by name, else the edition's own (edition_look). The News Bill page is
    scripts/edition/template.py. The v5 one is plain HTML, real text throughout, structure only."""
    cfg = cfg or config()
    if template is None:
        if edition_look(pkg, cfg, look) == 'news-bill':
            sys.path.insert(0, str(ROOT / 'scripts' / 'edition'))
            import template as bill  # noqa: PLC0415
            try:
                return bill.weekly_edition(pkg, cfg)
            except bill.Unset as error:
                raise EditionError(f'the News Bill preview is not drawn: {error}. Mend that, or draw the plain preview with --look v5') from error
    if template is not None:
        if not cfg['template']['approved'] or template != cfg['template']['name'] or template not in TEMPLATES:
            raise EditionError(f'the template {template!r} is not wired in (config/weekly-edition.json template); the preview '
                               'draws structure only until the v5 Substack branding wires it into render')
        return TEMPLATES[template](pkg, cfg)
    e = html.escape
    heads = cfg['section_heads']
    by_kind: dict = {}
    for s in pkg.get('sections') or []:
        by_kind.setdefault(s.get('kind'), []).append(s)
    out = ['<!doctype html>', '<html lang="en-GB">', '<head>', '<meta charset="utf-8">',
           '<meta name="viewport" content="width=device-width, initial-scale=1">',
           f'<title>{e(pkg.get("subject", ""))}</title>',
           '<style>body{font:17px/1.6 Georgia,serif;max-width:40rem;margin:2rem auto;padding:0 1rem;color:#111;background:#fff}'
           'h1,h2,h3{font-family:Arial,Helvetica,sans-serif;line-height:1.25}img{max-width:100%;height:auto}'
           '.note{font:14px/1.5 Arial,Helvetica,sans-serif;color:#444;border:1px solid #999;padding:.5rem .75rem}'
           'figure{margin:1.25rem 0}.k{font:13px/1.4 Arial,Helvetica,sans-serif;letter-spacing:.06em;text-transform:uppercase;color:#555;margin:2rem 0 0}'
           '.nums b{font-family:Arial,Helvetica,sans-serif}'
           'a{color:#0645ad}</style>',
           '</head>', '<body>',
           '<!-- The v5 Library newsletter template is not wired in yet (config/weekly-edition.json template): this preview is the '
           'edition\'s structure only, in plain HTML. edition.py render(template=...) is where the template plugs in. -->',
           '<p class="note">Preview of the weekly edition, structure only. Nothing here is sent until Krish presses Approve for send.</p>',
           *(['<p class="note">No Monday, Wednesday or Friday piece ran this week. This edition carries news only, from stories Krish approved.</p>']
             if NO_PIECE_KEY in pkg else []),
           '<header>', f'<p>{e(pkg.get("name", ""))}, {e(_long_date(pkg.get("edition_date")))}</p>',
           f'<h1>{e(pkg.get("subject", ""))}</h1>', f'<p><em>{e(pkg.get("preview_text", ""))}</em></p>', '</header>', '<main>']
    def picture(p, cls='fig'):
        return f'<figure class="{cls}"><img src="{e(p["url"])}" alt="{e(p.get("alt", ""))}"></figure>' if isinstance(p, dict) and p.get('url') else ''
    for s in by_kind.get('opener', []):
        out.append(f'<section aria-label="Opener"><p>{e(s.get("text", ""))}</p>')
        if s.get('signed'):
            out.append('<p class="note">His signature block goes here: placed by the Substack step from his private files, '
                       'never part of the package.</p>')
        out.append('</section>')
    for s in by_kind.get('contents', []):
        out.append(f'<section aria-labelledby="contents"><h2 id="contents">{e(heads["contents"])}</h2><ul>')
        out += [f'<li>{e(line)}</li>' for line in s.get('lines') or []]
        out.append('</ul></section>')
    for s in by_kind.get('thread', []):
        out.append(f'<section aria-labelledby="thread"><h2 id="thread">{e(s.get("question", ""))}</h2>')
        paras = s.get('paragraphs') or []
        fig = picture(s.get('figure'))
        for k, para in enumerate(paras):
            out.append(f'<p>{e(para)}</p>')
            if k == 1 and fig:
                out.append(fig)
                fig = ''
        if fig:
            out.append(fig)
        out.append('</section>')
    pieces = by_kind.get('piece', [])
    if pieces:
        out.append(f'<section aria-labelledby="pieces"><h2 id="pieces">{e(heads.get("pieces", ""))}</h2>')
    for s in pieces:
        day = e(str(s.get('day')))
        out.append(f'<article aria-labelledby="piece-{day}"><p class="k">{e(s.get("label", ""))}</p>')
        out.append(f'<h3 id="piece-{day}">{e(s.get("title", ""))}</h3>')
        out.append(picture(s.get('figure')) or picture(s.get('cover')))
        out.append(f'<p>{e(s.get("summary", ""))}</p>')
        links = [f'<a href="{e(s["url"])}">Read the full piece</a>'] if s.get('url') else []
        if s.get('video_url'):
            links.append(f'<a href="{e(s["video_url"])}">Watch the 5-minute video</a>')
        if s.get('save_url'):
            links.append(f'<a href="{e(s["save_url"])}">{e((cfg.get("save_links") or {}).get("word", "Save"))}</a>')
        out.append(f'<p>{" | ".join(links)}</p></article>')
    if pieces:
        out.append('</section>')
    for s in by_kind.get('numbers', []):
        out.append(f'<section aria-labelledby="numbers"><h2 id="numbers">{e(heads["numbers"])}</h2>')
        out.append(picture(s.get('card'), 'card'))
        rows = [i for i in s.get('items') or [] if isinstance(i, dict)]
        if rows:
            out.append('<ul class="nums">')
            out += [f'<li><b>{e(i.get("figure", ""))}</b> {e(i.get("text", ""))} <a href="{e(i.get("source_url", ""))}">{e(i.get("source_name", ""))}</a></li>' for i in rows]
            out.append('</ul>')
        counts = s.get('counts') or {}
        by = [r for r in counts.get('by_industry') or [] if isinstance(r, dict) and r.get('stories')]
        if isinstance(counts.get('stories'), int):
            spread = ', '.join(f'{r["industry"]} {r["stories"]}' for r in by)
            out.append(f'<p>The daily editions carried {counts["stories"]} stories this week' + (f': {e(spread)}.' if spread else '.') + '</p>')
        out.append('</section>')
    for s in by_kind.get('news', []):
        out.append(f'<section aria-labelledby="news"><h2 id="news">{e(heads["news"])}</h2>')
        for g in s.get('groups') or []:
            out.append(f'<h3>{e(g.get("topic", ""))}</h3>')
            for item in g.get('items') or []:
                save = (f' | <a href="{e(item["save_url"])}">{e((cfg.get("save_links") or {}).get("word", "Save"))}</a>'
                        if item.get('save_url') else '')
                out.append(f'<p>{e(item.get("text", ""))} <a href="{e(item.get("source_url", ""))}">{e(item.get("source_name", ""))}</a>{save}</p>')
        out.append('</section>')
    for s in by_kind.get('pass_it_on', []):
        out.append(f'<section aria-labelledby="pass"><h2 id="pass">{e(heads["pass_it_on"])}</h2>'
                   f'<p>{e(s.get("text", ""))} <a href="{e(s.get("url", ""))}">Subscribe</a></p></section>')
    for s in by_kind.get('close', []):
        out.append(f'<footer><p>{e(s.get("text", ""))}</p></footer>')
    out.append('</main>')
    # For Krish, never the email: what each claim was checked against.
    evidence = [('The question', item) for s in by_kind.get('thread', []) for item in s.get('evidence') or []]
    evidence += [('The week in numbers', item) for s in by_kind.get('numbers', []) for item in s.get('items') or []]
    evidence += [(g.get('topic', ''), item) for s in by_kind.get('news', []) for g in s.get('groups') or [] for item in g.get('items') or []]
    evidence = [(where, item) for where, item in evidence if isinstance(item, dict)]
    if evidence:
        out.append('<aside class="note" aria-labelledby="checked"><h2 id="checked">Checked against the source (not in the email)</h2><ol>')
        for topic, item in evidence:
            out.append(f'<li>{e(topic)}: <a href="{e(item.get("source_url", ""))}">{e(item.get("source_name", ""))}</a>, '
                       f'checked {e(str(item.get("checked_at", "")))}: <q>{e(item.get("quote", ""))}</q></li>')
        out.append('</ol></aside>')
    out += ['</body>', '</html>', '']
    return '\n'.join(out)


def _long_date(text) -> str:
    try:
        d = dt.date.fromisoformat(str(text))
    except ValueError:
        return str(text or '')
    return f'{d.strftime("%A")} {d.day} {d.strftime("%B %Y")}'


# ---------------------------------------------------------------- package

def canonical(pkg: dict) -> bytes:
    """The contract's exact bytes: UTF-8, keys sorted, two-space indent, a trailing newline."""
    return (json.dumps(pkg, ensure_ascii=False, sort_keys=True, indent=2) + '\n').encode('utf-8')


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def package(draft: dict, out: Path, cfg: dict | None = None, kill=kill_list_vetoes, gathered: dict | None = None, look: str | None = None) -> dict:
    """Writes the package and its preview into out, laid out as the library has them, with send.py's pack manifest,
    and returns what was written. Refused while the check finds a problem."""
    cfg = cfg or config()
    body = {k: v for k, v in draft.items() if k != 'checks'}
    result = check(body, cfg, kill=kill, gathered=gathered)
    if result['problems']:
        raise EditionError('the draft is not ready, so nothing was packaged:\n  ' + '\n  '.join(result['problems']))
    pkg = {**body, 'checks': result['checks']}
    data = canonical(pkg)
    if len(data) > cfg['library']['max_bytes']:
        raise EditionError(f'the package is {len(data)} bytes; the board reads at most {cfg["library"]["max_bytes"]}')
    paths = library_paths(pkg['edition_date'], cfg)
    draft_rel, preview_rel = cfg['library']['draft'], cfg['library']['preview']
    (out / draft_rel).parent.mkdir(parents=True, exist_ok=True)
    (out / draft_rel).write_bytes(data)
    drawn = edition_look(pkg, cfg, look)
    (out / preview_rel).write_bytes(render(pkg, cfg=cfg, look=drawn).encode('utf-8'))
    if drawn == 'news-bill':
        its_card(out / preview_rel)
    # send.py reads this (its MANIFEST): where in the library the files go and what each is for.
    pack = {'library_prefix': paths['prefix'], 'files': [
        {'path': draft_rel, 'purpose': f'The weekly edition draft ({cfg["package_schema"]}) for {pkg["edition_date"]}: what Krish approves for send, bound to its sha256.'},
        {'path': preview_rel, 'purpose': f'The weekly edition preview for {pkg["edition_date"]}, {"structure only" if drawn == "v5" else "in the News Bill"}: read it before Approve for send.'}]}
    (out / '.pack.json').write_text(json.dumps(pack, indent=2) + '\n', encoding='utf-8')
    return {'sha256': sha256(data), 'bytes': len(data), 'edition_date': pkg['edition_date'], 'folder': paths['folder'],
            'draft_path': paths['draft'], 'preview_path': paths['preview'], 'warnings': result['warnings'], 'out': str(out)}


# ---------------------------------------------------------------- gather

def _engine_reader():
    import engine  # scripts/engine.py: the engine's address and key, never printed
    token = engine.operator_key()

    def read(path: str):
        status, text = engine.call('GET', path, token=token, timeout=180)
        if status != 200:
            raise EditionError(f'GET {path.split("?")[0]} answered {status}')
        return json.loads(text)
    return read


def _fixture_reader(folder: Path):
    def read(path: str):
        if path.endswith('/edition/news'):
            name = 'hub-week.json'
        elif path.startswith('/api/board/mix'):
            name = 'mix.json'
        elif '/view' in path:
            name = 'view.json'
        elif path.startswith('/api/content-ideas?id='):
            name = f'pieces/{path.split("=", 1)[1]}.json'
        else:
            raise EditionError(f'the fixture has no answer for {path}')
        target = folder / name
        if not target.is_file():
            raise EditionError(f'the fixture has no {name}')
        return json.loads(target.read_text(encoding='utf-8'))
    return read


def tag_of(headline: str, dek: str, subsector: str | None = None, heads_cfg: dict | None = None) -> dict:
    """A hub story's curation tag: its bucket from what it says (the headline as the title, the dek as the body), the
    sectors it names, and the curation sector its subsector maps to (config/hub-sources.json subsectors[].sector).
    Ruling (Krish, 2026-12-04): sliders replace the bans; the reader is business leaders broadly, and one curation mix of bucket shares, set by him and versioned, steers every stage."""
    t = curation.classify(headline, dek)
    sectors = list(t['sectors'])
    row = next((r for r in (heads_cfg or {}).get('subsectors') or [] if r.get('key') == subsector), None)
    if row and row.get('sector') in curation.SECTOR_IDS and row['sector'] not in sectors:
        sectors.append(row['sector'])
    return {'bucket': t['bucket'], 'bucket_label': curation.LABELS.get(t['bucket']) if t['bucket'] else None, 'sectors': sectors,
            'rev': curation.REV}


def mix_of(read=None, mix: dict | None = None) -> dict:
    """The mix the edition is filled by, read once a run: the one given, else the engine's own (GET /api/board/mix
    through read), else the defaults with source 'unread', said in the gather and never passed as his mix."""
    if isinstance(mix, dict) and isinstance(mix.get('shares'), dict):
        return mix
    if read is not None:
        try:
            got = (read('/api/board/mix?venture=publication') or {}).get('mix')
            if isinstance(got, dict) and isinstance(got.get('shares'), dict):
                return dict(got, source='engine')
        except (EditionError, OSError, ValueError, AttributeError):
            pass
    return dict(curation.default_mix(), source='unread')


def _when(text) -> dt.datetime | None:
    try:
        t = dt.datetime.fromisoformat(str(text).replace('Z', '+00:00'))
    except ValueError:
        return None
    return t if t.tzinfo else t.replace(tzinfo=dt.timezone.utc)


HUB_FIELDS = ('id', 'subsector', 'date', 'source', 'url', 'headline', 'dek')


def _story_key(url: str) -> str:
    """The same story's address however a feed wrote it: no fragment, no query, no trailing slash, lower-case host."""
    parts = urllib.parse.urlsplit(url.strip())
    return urllib.parse.urlunsplit((parts.scheme.lower(), parts.netloc.lower(), parts.path.rstrip('/'), '', ''))


def hub_candidates(answer: dict, start: dt.datetime, end: dt.datetime, cfg: dict, heads_cfg: dict | None = None,
                   mix: dict | None = None) -> tuple[list[dict], dict, dict]:
    """The week's daily hub items as the edition's news candidates: each under its subsector's head, inside the news
    window, and the same story once however many days carried it (its coverage the most outlets any day counted, its
    days every daily edition that ran it), each tagged with its curation bucket and sectors (tag_of). No avoid list: a
    story in a bucket at 0 in the mix is left out (off_mix), which is what a ban used to be. Ordered by head, then
    coverage, days and date; the hub dict carries the fill by the mix's shares (fill_of)."""
    heads_cfg = heads_cfg or hub_sources()
    mix = mix if isinstance(mix, dict) and isinstance(mix.get('shares'), dict) else curation.default_mix()
    heads = {h['key']: h['label'] for h in topic_heads(cfg, heads_cfg) if h['key'] != 'good_news'}
    order = list(heads)
    left_out = {'outside_window': 0, 'off_mix': 0, 'no_subsector': 0, 'unreadable': 0, 'repeat': 0, 'krish': 0}
    keep, leave = steer_of(answer, cfg)
    radar_key = (heads_cfg.get('radar_lane') or {}).get('key')
    left_keys: set[str] = set()
    days = [d for d in answer.get('days') or [] if isinstance(d, dict) and isinstance(d.get('edition_date'), str)]
    by_key: dict[str, dict] = {}
    # The week's stories by industry, as the daily editions carried them: each story once, inside the window, before the
    # mix leaves any out (it is a count of what the site showed, not of what the edition may use). The numbers section
    # copies it; nobody counts by hand.
    counted: dict[str, int] = {}
    # The week's big tech moves (news.radar; Ruling, Krish, 2026-12-17) are read after the hub's days, each under its
    # own day, as the radar lane's head: the same story once, by its address, whoever carried it first.
    radar_days = {}
    for it in answer.get('radar') or []:
        if isinstance(it, dict) and isinstance(it.get('date'), str):
            radar_days.setdefault(it['date'][:10], []).append(dict(it, subsector=radar_key or it.get('subsector')))
    sources = [(d['edition_date'], d.get('items') or [], d.get('skipped')) for d in sorted(days, key=lambda d: d['edition_date'])]
    sources += [(day, items, 0) for day, items in sorted(radar_days.items())]
    for edition_day, day_items, skipped in sources:
        day = {'edition_date': edition_day}
        left_out['unreadable'] += _count(skipped, 0)
        for it in day_items:
            if not isinstance(it, dict) or any(not isinstance(it.get(k), str) or not it[k].strip() for k in HUB_FIELDS) \
                    or not it['url'].startswith('https://'):
                left_out['unreadable'] += 1
                continue
            key = _story_key(it['url'])
            if key in left_keys:  # a story he left out stays out under any id that carries it
                left_out['krish'] += 1
                continue
            seen = by_key.get(key) or next((c for c in by_key.values() if c['id'] == it['id']), None)
            if seen:
                left_out['repeat'] += 1
                seen['coverage'] = max(seen['coverage'], _coverage(it))
                if day['edition_date'] not in seen['days']:
                    seen['days'].append(day['edition_date'])
                continue
            if it['subsector'] not in heads:
                left_out['no_subsector'] += 1
                continue
            at = _when(it['date'])
            if not at or not (start <= at <= end):
                left_out['outside_window'] += 1
                continue
            if it['subsector'] != radar_key:  # the week in numbers counts the site's industries, never the moves
                counted[it['subsector']] = counted.get(it['subsector'], 0) + 1
            if it['id'] in leave:
                left_out['krish'] += 1
                left_keys.add(key)
                continue
            move = it['subsector'] == radar_key and it.get('tier') in (1, 2, 3)
            tagged = move_tag_of(it) if move else tag_of(it['headline'], it['dek'], it['subsector'], heads_cfg)
            kept = it['id'] in keep
            if tagged['bucket'] and not (mix['shares'].get(tagged['bucket']) or 0) > 0 and not kept:
                left_out['off_mix'] += 1
                continue
            row = {'id': it['id'], 'topic': heads[it['subsector']], 'subsector': it['subsector'],
                   'bucket': tagged['bucket'], 'bucket_label': tagged['bucket_label'], 'sectors': tagged['sectors'],
                   'headline': it['headline'], 'dek': it['dek'], 'why': it.get('why') or None,
                   'report_source': it['source'], 'report_url': it['url'], 'date': it['date'],
                   'coverage': _coverage(it), 'days': [day['edition_date']]}
            if move:
                row['move'] = {k: it.get(k) for k in ('company', 'kind', 'tier', 'primary')}
            if kept:
                row['kept_by_krish'] = True
            by_key[key] = row
    candidates = sorted(by_key.values(), key=lambda c: (order.index(c['subsector']), -c['coverage'], -len(c['days']), c['date']))
    hub = {'from': answer.get('from'), 'to': answer.get('to'),
           'days_read': [d['edition_date'] for d in sorted(days, key=lambda d: d['edition_date'])],
           'days_missing': list(answer.get('missing') or []),
           'counts': {'stories': sum(counted.values()),
                      'by_industry': [{'industry': heads[k], 'stories': counted.get(k, 0)} for k in order if k != radar_key]}}
    hub['moves'] = {'read': answer.get('radar_read') is not False if 'radar' in answer else False,
                    'candidates': sum(1 for c in candidates if c.get('move')),
                    'tier_1': [c['id'] for c in candidates if (c.get('move') or {}).get('tier') == 1]}
    hub['steer'] = {'keep': sorted(keep), 'leave_out': sorted(leave)}
    hub['mix_fill'] = fill_of(candidates, mix, cfg)
    return candidates, left_out, hub


def steer_of(answer: dict, cfg: dict) -> tuple[set, set]:
    """His steer for the week's news (news.steer): the ids he keeps and the ids he leaves out, as the news route serves
    picks/edition-steer. An id on both lists is left out. Anything malformed is no steer."""
    st = answer.get('steer') if isinstance(answer.get('steer'), dict) else {}
    cap = int((cfg.get('news', {}).get('steer') or {}).get('max_ids', 40))
    ids = lambda v: {x for x in (v if isinstance(v, list) else [])[:cap] if isinstance(x, str) and x.strip()}  # noqa: E731
    leave = ids(st.get('leave_out'))
    return ids(st.get('keep')) - leave, leave


def move_tag_of(it: dict) -> dict:
    """A big tech move's tag: curation.move_tag (its words first, its radar kind only with no cue), as the hub's own
    stories are tagged by tag_of."""
    t = curation.move_tag(it.get('kind'), it.get('headline'), it.get('dek'))
    return {'bucket': t['bucket'], 'bucket_label': curation.LABELS.get(t['bucket']) if t['bucket'] else None,
            'sectors': list(t['sectors']), 'rev': curation.REV}


def fill_of(candidates: list[dict], mix: dict, cfg: dict) -> dict:
    """The edition's news filled by the mix's shares: curation.fill over news.max_items slots, ranked inside a bucket by
    the hub's own reading of a story (its coverage, then the days that ran it) and an emphasised sector only inside its
    bucket. {ids, want, got, short, version}: the order the session drafts from; each item is still checked against its
    own primary source, and one that fails is dropped and the next in its bucket taken."""
    n = int(cfg['news']['max_items'])
    boost = {int(k): v for k, v in ((cfg['news'].get('radar') or {}).get('tier_boost') or {}).items()}
    # What he keeps fills a slot first, in the candidates' order; the shares fill the rest (news.steer).
    kept = [c['id'] for c in candidates if c.get('kept_by_krish')][:n]
    rows = [{'id': c['id'], 'bucket': c.get('bucket'), 'sectors': c.get('sectors') or [],
             'score': c.get('coverage', 1) + len(c.get('days') or []) / 10 + boost.get((c.get('move') or {}).get('tier'), 0)}
            for c in candidates if c['id'] not in kept]
    got = curation.fill(rows, mix['shares'], n - len(kept), mix.get('sectors') or [])
    return dict(got, ids=kept + got['ids'], kept=kept, version=mix.get('version', 0), source=mix.get('source'))


def _count(n, floor: int) -> int:
    return n if isinstance(n, int) and not isinstance(n, bool) and n >= floor else floor


def _coverage(item: dict) -> int:
    return _count(item.get('coverage'), 1)


def gather(monday: dt.date, read, cfg: dict | None = None, heads_cfg: dict | None = None, mix: dict | None = None) -> dict:
    """What the week offers the edition, from the engine's own read routes (or a fixture of them). Reads only. mix: the
    curation mix in force (default: mix_of(), read once for the run)."""
    cfg = cfg or config()
    heads_cfg = heads_cfg or hub_sources()
    mix = mix_of(read, mix)
    sat = edition_date(monday)
    start, end = news_window(monday, cfg)
    view = read(f'/api/board/{monday.isoformat()}/view')
    days = {d.get('day'): d for d in view.get('days') or [] if isinstance(d, dict)}
    pieces, not_live = [], []
    for day in cfg['pieces']['days']:
        d = days.get(day) or {}
        pid = str(d.get('piece_id') or '').lower()
        entry = next((p for p in d.get('pieces') or [] if str(p.get('id', '')).lower() == pid), None) if pid else None
        stage = (entry or {}).get('stage') or {}
        if not pid or stage.get('state') != 'live':
            not_live.append({'day': day, 'piece_id': pid or None, 'title': d.get('title'),
                             'why': f'its stage is {stage.get("state")}' if pid else 'no piece on the day'})
            continue
        record = read(f'/api/content-ideas?id={pid}').get('piece') or {}
        links = [x for x in stage.get('links') or [] if isinstance(x, dict) and str(x.get('href', '')).startswith('https://')]
        links += [{'label': p.get('label'), 'href': p['href']} for p in d.get('posted') or []
                  if isinstance(p, dict) and str(p.get('href', '')).startswith('https://') and p['href'] not in {x.get('href') for x in links}]
        pieces.append({'day': day, 'day_word': cfg['pieces']['day_words'][day], 'piece_id': pid, 'title': entry.get('title') or d.get('title'),
                       'series': d.get('series'), 'live_at': stage.get('at'), 'links': links,
                       'idea': record.get('idea'), 'thesis': record.get('thesis'), 'body': str(record.get('body') or '')[:6000],
                       'place_piece': place_of('piece', day, cfg), 'place_video': place_of('video', day, cfg)})
    good = []
    for o in (days.get('sat') or {}).get('options') or []:
        if isinstance(o, dict) and isinstance(o.get('stories'), list) and o.get('stories'):
            # Both must say it: the option's status, and the outcome Krish's own press gave it.
            yes = o.get('status') == 'approved' and (o.get('outcome') or {}).get('id') == 'approved'
            good += [{'id': f'good:{o.get("id")}/{n + 1}', 'approved': yes, 'headline': st.get('headline'), 'what': st.get('what'), 'date': st.get('date'), 'source': st.get('source'),
                      'href': st.get('href'), 'option': o.get('id'), 'stories_fresh': o.get('stories_fresh')}
                     for n, st in enumerate(o['stories']) if isinstance(st, dict)]
    answer = read(f'/api/board/{monday.isoformat()}/edition/news')
    candidates, left_out, hub = hub_candidates(answer, start, end, cfg, heads_cfg, mix)
    if save_on(cfg):
        # The Save link for each piece and each news candidate, ready to copy into the draft (config save_links).
        for p in pieces:
            p['save_id'] = f'piece:{p["piece_id"]}'
        for c in candidates:
            c['save_id'] = f'story:{c["days"][0]}/{c["id"]}' if c.get('days') else None
        for row in pieces + candidates:
            ok = isinstance(row.get('save_id'), str) and re.fullmatch(cfg['save_links']['id_pattern'], row['save_id'])
            row['save_url'] = save_link(row['save_id'], sat, cfg) if ok else None
    # A week with no live piece (no_piece_week). hold: as ever. news_only: only what he approved is offered, and a week
    # with nothing approved still holds.
    setting = no_piece_setting(cfg)
    approved = [{'id': g['id'], 'kind': 'good_news', 'title': g['headline'], 'href': g['href']} for g in good if g['approved']]
    approved += [{'id': c['id'], 'kind': 'news_he_kept', 'title': c.get('headline'), 'href': c.get('report_url')} for c in candidates
                 if c['id'] in set(hub['steer']['keep'])]
    # Every item has to cite the address its approved story carries, so a story with none cannot be used.
    import idea_checks
    approved = [a for a in approved if str(a['href'] or '').startswith('https://') and idea_checks.canon_url(a['href'])]
    # A view that could not read what decides it says so, and an empty list there is never taken for "no piece ran".
    sources = view.get('sources') if isinstance(view.get('sources'), dict) else {}
    unread = [said for key, said in WEEK_READS.items() if sources.get(key) is False]
    news_only = not pieces and not unread and setting == 'news_only' and bool(approved)
    if news_only:
        ids = {a['id'] for a in approved}
        good = [g for g in good if g['id'] in ids]
        candidates = [c for c in candidates if c['id'] in ids]
    return {'week_of': monday.isoformat(), 'edition_date': sat.isoformat(), 'name': cfg['name'],
            'no_piece_week': setting, 'news_only': news_only, 'unread': unread, 'approved': approved,
            'news_window': {'from': start.isoformat(), 'to': end.isoformat()},
            'pieces': pieces, 'not_live': not_live, 'good_news': good, 'candidates': candidates, 'left_out': left_out,
            'hub': hub, 'week_counts': hub['counts'], 'heads': head_labels(cfg, heads_cfg), 'per_topic_max': cfg['news']['per_topic_max'],
            'library': library_paths(sat, cfg), 'send_holds': not pieces and not news_only,
            'rule': cfg['news']['from_hub']['rule'],
            'curation_mix': {k: mix.get(k) for k in ('version', 'decided_by', 'decided_at', 'shares', 'sectors', 'source')},
            'news_fill': hub['mix_fill'], 'moves': hub['moves'], 'steer': hub['steer'],
            'radar_rule': (cfg['news'].get('radar') or {}).get('rule'), 'steer_rule': (cfg['news'].get('steer') or {}).get('rule')}


# ---------------------------------------------------------------- the ask when the week holds

def hold_record(date: dt.date, gathered: dict | None, filed: bool, before: dict | None = None, cfg: dict | None = None,
                now: dt.datetime | None = None) -> dict:
    """The one ask for a held Saturday, under one stable key (config hold_ask). Run again it updates the same ask; once the
    edition is filed it closes it. It writes to no list: `store` says where the ask is kept, and `missing` what is not there."""
    cfg = cfg or config()
    ask, day = cfg['hold_ask'], date.isoformat()
    if date.weekday() != DAYS.index(cfg['send']['day']):
        raise EditionError(f'{day} is not a Saturday, so it has no edition')
    key = ask['key'].format(edition_date=day)
    if before is not None and before.get('key') != key:
        raise EditionError(f'the record there is for {before.get("key")!r}, not {key!r}')
    # A gathered file for another week, or not whole, is the same as none: the ask is still written.
    unread = gathered.get('unread', []) if isinstance(gathered, dict) else None
    if not isinstance(unread, list) or not all(isinstance(x, str) for x in unread) or gathered.get('edition_date') != day:
        gathered = None
    at = (now or dt.datetime.now(dt.timezone.utc)).astimezone(dt.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
    monday = date - dt.timedelta(days=date.weekday())
    if gathered is not None and gathered.get('send_holds') is True and gathered.get('unread'):
        reason = 'week_not_read'
        why = (f'The records of the week of {_long_date(monday)} could not be read in full ({", ".join(gathered["unread"])}), so it is not known '
               'whether a Monday, Wednesday or Friday piece went live, and no email was drafted.')
        instead = 'To have one, start the Weekly edition workflow again by hand, which reads the week again.'
    elif gathered is not None and gathered.get('send_holds') is True:
        reason = 'no_piece_ran'
        why = f'No Monday, Wednesday or Friday piece went live in the week of {_long_date(monday)}'
        if gathered.get('no_piece_week') == 'news_only':
            why += ', and no story was approved for a news-only email.'
            instead = 'To have one, approve the stories it should carry, then start the Weekly edition workflow again by hand.'
        else:
            why += '.'
            instead = ('To have an email made only from stories you have approved, open a Claude session for the content-engine repository '
                       'and type "news only" there, because this page cannot take a reply. The session sets no_piece_week to news_only in '
                       'config/weekly-edition.json, and that lasts for every later week with no piece until you change it back. The Weekly '
                       'edition workflow must then be started again by hand, because it does not start itself again this week. The '
                       'repository that sends the email, growth-makeyourmindup, refuses one with no piece today, so its own runbook has '
                       'to change first.')
    else:
        reason, why = 'not_drafted', 'The run that drafts the email ended without filing one for you to approve.'
        instead = 'To have one, start the Weekly edition workflow again by hand.'
    text = (f'{why} The Brain Food email for {_long_date(date)} is therefore held, and nothing will be sent. Please decide before '
            f'{cfg["send"]["time"]} New York time that day whether to let this week go without an email. {instead}')
    # A closed ask keeps the reason it was opened with; one that was never opened closes with none.
    return {'schema': 'content-engine-edition-hold/1', 'key': key, 'edition_date': day, 'state': 'closed' if filed else 'open',
            'reason': (before or {}).get('reason') if filed else reason, 'why': (before or {}).get('why') if filed else why,
            'ask': None if filed else {'text': text, 'due': f'{day}T{cfg["send"]["time"]}', 'due_timezone': cfg['send']['timezone'],
                                       'track': ask['track'], 'asked_by': ask['asked_by'], 'done_when': 'tick',
                                       'links': [{'label': 'Open Saturday on the content board',
                                                  'href': f'https://controlcenter.krishraja.com/#/content?week={monday.isoformat()}&day=sat'},
                                                 {'label': 'Open the Weekly edition workflow',
                                                  'href': 'https://github.com/krishanraja/content-engine/actions/workflows/weekly-edition.yml'}]},
            'opened_at': (before or {}).get('opened_at') or (None if filed else at), 'updated_at': at, 'closed_at': at if filed else None,
            'on_his_list': False, 'store': ask['store'], 'missing': ask['missing']}


def hold_words(record: dict) -> str:
    """The record as a person reads it, then its data. It never carries a word of the edition."""
    if record['state'] == 'closed':
        said = f'The Brain Food email for {_long_date(record["edition_date"])} is drafted and filed. Any ask under the key {record["key"]} is closed.'
    else:
        said = f'**One thing for Krish to decide.** {record["ask"]["text"]}\n\nThis ask is not on his actions list. {record["missing"]}'
    return f'### Brain Food for {record["edition_date"]}\n\n{said}\n\n```json\n{json.dumps(record, ensure_ascii=False, indent=2)}\n```\n'


# ---------------------------------------------------------------- the command line

def _load(path: str) -> dict:
    try:
        return json.loads(Path(path).read_text(encoding='utf-8'))
    except (OSError, ValueError) as error:
        raise EditionError(f'{path}: cannot read it as JSON ({error})') from error


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest='command', required=True)
    g = sub.add_parser('gather')
    g.add_argument('--monday', required=True)
    g.add_argument('--fixture', help='a folder holding view.json, hub-week.json and pieces/<id>.json: no network')
    g.add_argument('--out', required=True)
    lk = sub.add_parser('link')
    lk.add_argument('url')
    lk.add_argument('--date', required=True, help='the edition date, the Saturday, YYYY-MM-DD')
    lk.add_argument('--place', required=True)
    c = sub.add_parser('check')
    c.add_argument('draft')
    c.add_argument('--date', help='the Saturday the draft must be for, YYYY-MM-DD')
    c.add_argument('--json', action='store_true')
    c.add_argument('--gathered', help="this week's gathered.json, needed only by an edition that says no piece ran")
    r = sub.add_parser('render')
    r.add_argument('draft')
    r.add_argument('--out', required=True)
    r.add_argument('--template', help='a v5 Library template wired into render (none is yet)')
    r.add_argument('--look', help='draw the preview in a look by name: news-bill (scripts/edition/template.py); left off, the News Bill for an edition dated from 28 December 2026 and the plain preview for an older one')
    p = sub.add_parser('package')
    p.add_argument('draft')
    p.add_argument('--out', required=True)
    p.add_argument('--gathered', help="this week's gathered.json, needed only by an edition that says no piece ran")
    p.add_argument('--look', help='the look its preview is drawn in, as render takes it')
    h = sub.add_parser('hold')
    h.add_argument('--date', required=True, help='the edition date, the Saturday, YYYY-MM-DD')
    h.add_argument('--gathered', help="this week's gathered.json; left out or missing, the reason is that no draft was made")
    h.add_argument('--filed', action='store_true', help='the edition is drafted and filed, so the ask is closed')
    h.add_argument('--out', required=True, help='the ask\'s record; one already there is updated, never added to')
    h.add_argument('--summary', help='also append the ask in words to this file (a GitHub run\'s summary)')
    args = parser.parse_args(argv)
    try:
        if args.command == 'gather':
            monday = monday_arg(args.monday)
            read = _fixture_reader(Path(args.fixture)) if args.fixture else _engine_reader()
            found = gather(monday, read)
            Path(args.out).parent.mkdir(parents=True, exist_ok=True)
            Path(args.out).write_text(json.dumps(found, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
            print(f'edition gather, week of {monday}: {len(found["pieces"])} live piece(s), {len(found["good_news"])} good-news '
                  f'stories, {len(found["candidates"])} news candidates from {len(found["hub"]["days_read"])} daily hub '
                  f'edition(s) ({found["left_out"]}); written to {args.out}')
            if found['unread']:
                print(f'The week could not be read in full ({", ".join(found["unread"])}): this gather proves nothing about what went live.')
            elif found['send_holds']:
                print('No piece went live this week: the edition holds and asks Krish (DESIGN.md section 1).')
            if found['news_only']:
                print(f'No piece went live this week, and no_piece_week is news_only: the edition is drafted from the {len(found["approved"])} '
                      'approved stories only, and says in its data that no piece ran.')
            return 0
        if args.command == 'link':
            as_date(args.date)
            print(tag(args.url, args.date, args.place))
            return 0
        if args.command == 'hold':
            out = Path(args.out)
            # A filed email closes the ask whatever the gathered week says, so it is not read then. One that cannot be read
            # is the same as none: this step reports a held week and must not fail on the file it reports from.
            found = None
            if not args.filed and args.gathered and Path(args.gathered).is_file():
                try:
                    found = _load(args.gathered)
                except EditionError as error:
                    print(f'edition: {error}; the ask is written without it', file=sys.stderr)
            record = hold_record(as_date(args.date), found, args.filed, _load(args.out) if out.is_file() else None)
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(json.dumps(record, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
            words = hold_words(record)
            if args.summary:
                with open(args.summary, 'a', encoding='utf-8') as f:
                    f.write(words)
            print(words)
            return 0
        try:
            draft = _load(args.draft)
        except EditionError as error:
            print(f'edition: {error}', file=sys.stderr)
            return 2
        if args.command == 'check':
            result = check(draft, gathered=_load(args.gathered) if args.gathered else None)
            if args.date and str(draft.get('edition_date')) != as_date(args.date).isoformat():
                result['problems'].append(f'edition_date is {draft.get("edition_date")!r}; this run drafts the edition of {args.date}')
            # A package (it carries its checks) is filed as the contract's exact bytes, which its sha256 is over.
            if 'checks' in draft and Path(args.draft).read_bytes() != canonical(draft):
                result['problems'].append('the file is not the contract\'s canonical bytes (UTF-8, keys sorted, two-space indent, '
                                          'a trailing newline): make it with package')
            if args.draft != '-':
                stopped, flags = repeat_gate_check(args.draft, draft)
                result['problems'] += stopped
                result['warnings'] += flags
            if args.json:
                print(json.dumps(result, indent=2))
            else:
                for line in result['problems']:
                    print(f'PROBLEM  {line}')
                for line in result['warnings']:
                    print(f'warning  {line}')
                print(f'{len(result["problems"])} problem(s), {len(result["warnings"])} warning(s); checks {result["checks"]}')
            return 1 if result['problems'] else 0
        if args.command in ('render', 'package') and args.look:
            sys.path.insert(0, str(ROOT / 'scripts'))
            import look as looks  # noqa: PLC0415
            try:
                looks.canonical(args.look)
            except looks.LookError as error:
                print(f'edition: {error}', file=sys.stderr)
                return 2
        if args.command == 'render':
            page = render(draft, args.template, look=args.look)
            Path(args.out).write_text(page, encoding='utf-8')
            print(f'preview written to {args.out}')
            if '<meta name="look" content="news-bill">' in page[:1024]:
                its_card(Path(args.out))
                print(f'its headings are on one card, and it is sent only when a named reader has answered it: python3 scripts/covers/bill_cards.py {Path(args.out).parent}')
            return 0
        if args.command == 'package':
            done = package(draft, Path(args.out), gathered=_load(args.gathered) if args.gathered else None, look=args.look)
            print(json.dumps(done, indent=2))
            return 0
    except EditionError as error:
        print(f'edition: {error}', file=sys.stderr)
        return 1 if args.command in ('check', 'package', 'render') else 2
    return 2


if __name__ == '__main__':
    sys.exit(main())
