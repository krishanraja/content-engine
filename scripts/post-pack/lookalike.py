#!/usr/bin/env python3
"""The lookalike step of the Sunday ideas run: what travels in his Instagram inspo sheet, as patterns the run then
searches the web for.

Krish, 2026-11-16: "we also need to build a lookalike model of stories that pull from the latest in [the Instagram
inspo sheet] and then go and find similar if not better stories on the web. The the suggestions, as a result, should be
either one clear theme containing lots of different news stories or one clear story that we can dive into. The goal
should always be immediate utility for the user, or interest, or humor."

    python3 scripts/post-pack/lookalike.py prepare 2026-11-23
    python3 scripts/post-pack/lookalike.py check 2026-11-23
    python3 scripts/post-pack/lookalike.py weekly 2026-12-21 [--write]

weekly is the Saturday inspo job (.github/workflows/inspo-weekly.yml, no model call, records only): pointer records of
the sheet's rows retrieved after GO_LIVE, each with an exact Published time, for Control Center's trend store
(collector content-engine/instagram-inspo; a title, a link, two dates, the story key and enum codes, never a caption),
and the week's "Signals reading", built from fixed templates and filed as research on the Monday. A dry run that
prints both payloads unless --write is passed.

prepare reads the sheet ("Instagram inspo.xlsx", Drive 1N3qftTy5aHiFjMkK_2c_O4rOvTAirw3N, tabs Themes, Posts, Sources
and Insights) through the engine (GET /api/inspiration/instagram-sheet, the operator key, read-only, no spend), and
writes docs/plans/<Monday>-week/lookalike-input.json with how fresh the sheet is. When the sheet cannot be read, it says
why and uses the feed the gather already holds (sources.json inspiration.lookalike_feed, the same sheet's rows over 45
days), marked source "feed_fallback". A stale sheet (its newest Published row older than three days) or a fallback is a
warning in `warnings`, never a quiet skip: check refuses a lookalike.json whose _about does not carry each one, and the
gate refuses an ideas.json whose _about does not (board_feed.py lookalike_of, idea_checks.aim_findings).

The sheet is read by his evidence rules (Ruling, Krish, 2026-12-17: the AI Circle chat may steer content angles but is
never quoted, named or cited; every public claim needs its own named public producer):

- Capture status gates what can be relied on. Each row gets a `reliance` (full_media, caption_and_time, caption_only
  or partial, by `reliance_of`). A partial row is never a pattern's example, a card flow, a good-news pick or a meme:
  it is listed apart, with a count, under `held`.
- Published dates events; Retrieved dates captures. Ranking, `freshness` and `stale_warning` read Published only, and
  Retrieved is reported apart as capture history (`freshness.capture`). A row with no Published gets
  `published_estimated`, decoded from its Instagram shortcode and marked as an estimate; it is never written into
  `published` and never ranks a row.
- A carousel is a post whose type says so (Carousel, Mixed-media carousel, Instagram's own Sidecar) or that has more
  than one page; "Post (image/carousel unverified)" is not one. A card flow is read only from a real carousel whose
  slides were captured (`has_slides`), with its media in full.
- The caption and slides stay verbatim; the workbook's own reading of a post (its summary, claims, horizon, evidence,
  and the Insights tab's claim kind, topic tags, evidence cue and review state) sits apart under `analysis`.
- Posts about one event are one story (`story_id`, `story_key`, `accounts_in_story`): repeated coverage is never
  corroboration, so check refuses a pattern drawn from one story and a why_it_travels that counts accounts.

The session then writes docs/plans/<Monday>-week/lookalike.json: 5 to 8 patterns, each
{"id", "pattern", "why_it_travels", "aim": "utility"|"interest"|"humour", "examples": [post URLs from the input],
"search_briefs": ["<what to search the web for this week>"]}, and check verifies it: every example is a post in the
input, nothing invented.
"""
import argparse
import hashlib
import json
import re
import sys
from collections import Counter
from datetime import date, datetime, timedelta, timezone
from io import BytesIO
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / 'scripts'))
import idea_checks  # noqa: E402

SHEET_ROUTE = '/api/inspiration/instagram-sheet'
XLSX_TYPE = 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
NEWEST = 100
NEWEST_CAROUSELS = 30  # the sheet's newest card-flow carousels added past the newest NEWEST posts (with_carousels)
STALE_DAYS = 3
PATTERNS_MIN, PATTERNS_MAX = 5, 8
AIMS = idea_checks.AIMS
# The Posts tab's columns, by the words of each header (case and spacing aside).
COLUMNS = {
    'post_id': 'post id', 'published': 'published', 'retrieved': 'retrieved', 'type': 'type', 'pages': 'pages',
    'capture_status': 'capture status', 'headline': 'headline', 'summary': 'faithful summary', 'claims': 'future-of-ai claims',
    'entities': 'named entities', 'horizon': 'time horizon', 'evidence': 'evidence or source named', 'caption': 'full caption',
    'slides': 'carousel slide text', 'url': 'post url', 'account': 'account',
}
# The workbook's own reading of a post, kept apart from its verbatim caption and slides (under `analysis`).
ANALYSIS = ('summary', 'claims', 'horizon', 'evidence')
# The Insights tab's columns.
INSIGHT_COLUMNS = {
    'url': 'post url', 'account': 'account', 'published': 'published', 'headline': 'headline', 'topic_tags': 'topic tags',
    'claim_kind': 'claim kind', 'entities': 'named entities', 'horizon': 'time horizon', 'evidence_cue': 'evidence cue',
    'media_type': 'media type', 'review_state': 'review state', 'posts_row': 'posts row',
}
INSIGHT_ANALYSIS = ('claim_kind', 'topic_tags', 'evidence_cue', 'review_state')
# The Sources tab's columns.
SOURCE_COLUMNS = {
    'account': 'account', 'profile_url': 'profile url', 'coverage': 'coverage', 'cadence': 'review cadence',
    'backfill_start': 'backfill start', 'backfill_state': 'backfill state', 'last_verified': 'last profile verification',
}
# The slides whole enough to read how a carousel's story moves from card to card (Krish, 2026-11-16). The input is
# never committed (.gitignore), so their words stay in the job that reads them.
CLIP = {'caption': 1200, 'slides': 4000, 'summary': 600, 'claims': 400, 'entities': 300, 'evidence': 300, 'headline': 300}
CARD_FLOW_MIN, CARD_FLOW_MAX = 3, 10

# What a row's capture lets it be relied on for (reliance_of). Partial rows are held, listed apart with a count.
RELIANCE = ('full_media', 'caption_and_time', 'caption_only', 'partial')
RELIED = ('full_media', 'caption_and_time', 'caption_only')  # a pattern's example
DATED = ('full_media', 'caption_and_time')                    # a good-news pick or a meme: an exact Published time
CARD_FLOW_RELIANCE = ('full_media',)                          # a card flow: the slides captured in full

# Who each account is (the Sources tab's Coverage, read 2026-12-17). A producer posts its own work; an aggregator
# retells others' news; commentary is a creator's view; constructive news is good news retold.
ACCOUNT_ROLES = {
    'openai': 'producer', 'googledeepmind': 'producer', 'sunomusic': 'producer', 'higgsfield.ai': 'producer', 'runwayapp': 'producer',
    'evolving.ai': 'aggregator', 'therundownai': 'aggregator', 'getintoai': 'aggregator', 'power.ai': 'aggregator',
    'uncover.ai': 'aggregator', 'sebastianhardy_': 'commentary', 'syntaix.ai': 'commentary', 'goodgoodgoodco': 'constructive_news',
}

# Instagram's shortcode is its media id in base 64; the id's top bits are milliseconds since Instagram's epoch.
SHORTCODE_ALPHABET = 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_'
INSTAGRAM_EPOCH_MS = 1314220021721
SHORTCODE = re.compile(r'instagram\.com/(?:([A-Za-z0-9._]+)/)?(?:p|reel|reels|tv)/([A-Za-z0-9_-]+)', re.I)

STORY_SAGA_DAYS = 21  # the longest one saga may run, first post to last
STORY_SAGA_GAP_DAYS = 7  # a saga's next chunk must start within this many days of the last one ending
STORY_SPAN_DAYS = 4  # the longest a story may run from its first post to its last
STORY_DAYS = 2


class LookalikeError(Exception):
    pass


def monday(text):
    try:
        d = date.fromisoformat(str(text))
    except ValueError:
        raise LookalikeError(f'{text!r} is not a date, YYYY-MM-DD')
    if d.weekday() != 0:
        raise LookalikeError(f'{text} is not a Monday: give the Monday the week starts on')
    return d.isoformat()


def when(value):
    """A cell as a UTC time, 'YYYY-MM-DDTHH:MM:SSZ', or None when it is blank or not a time."""
    if value is None or value == '':
        return None
    if isinstance(value, datetime):
        dt = value if value.tzinfo else value.replace(tzinfo=timezone.utc)
    elif isinstance(value, date):
        dt = datetime(value.year, value.month, value.day, tzinfo=timezone.utc)
    else:
        text = str(value).strip().replace('Z', '+00:00')
        try:
            dt = datetime.fromisoformat(text)
        except ValueError:
            try:
                dt = datetime.strptime(text[:16], '%Y-%m-%d %H:%M')
            except ValueError:
                return None
        if not dt.tzinfo:
            dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


def text(value, cap=None):
    t = '' if value is None else str(value).strip()
    return t[:cap] if cap else t


HEAD_SCAN = 25  # how far down a tab its heading row is looked for


def header_map(row, columns=COLUMNS):
    """{field: column index} from a tab's header row."""
    out = {}
    for i, h in enumerate(row or ()):
        h = ' '.join(str(h or '').lower().split())
        for field, words in columns.items():
            if field not in out and h.startswith(words):
                out[field] = i
    return out


def norm_account(value):
    """An account as one spelling: no '@', lower case (13 rows spell it with an '@', 17 Dec)."""
    return str(value or '').strip().lstrip('@').strip().lower()


def shortcode(url):
    """The post's Instagram shortcode from its URL, or None."""
    m = SHORTCODE.search(str(url or ''))
    return m.group(2) if m else None


def url_account(url):
    """The account a post URL sits under (instagram.com/<account>/p/...), or None for a bare /p/ URL."""
    m = SHORTCODE.search(str(url or ''))
    return norm_account(m.group(1)) if m and m.group(1) else None


def published_estimate(url):
    """When the post was published, decoded from its shortcode: 'YYYY-MM-DDTHH:MM:SSZ', or None. An estimate (median
    error 1 second on the dated rows, 17 Dec), never a Published date."""
    code = shortcode(url)
    if not code:
        return None
    n = 0
    for ch in code[:11]:
        n = n * 64 + SHORTCODE_ALPHABET.index(ch)
    ms = (n >> 23) + INSTAGRAM_EPOCH_MS
    try:
        return datetime.fromtimestamp(ms / 1000, timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
    except (OverflowError, OSError, ValueError):
        return None


VIDEO = re.compile(r'reel|video|clip|igtv', re.I)
VISUAL_WORDS = ('ocr', 'slide', 'image text', 'visual', 'on-screen', 'media text', 'pages', 'frame', 'visible text', 'cover')
GAP_WORDS = ('unreviewed', 'not independently', 'not separately', 'incomplete', 'partial', 'missing frame', 'blank ocr',
             'not human-reviewed', 'not exposed', 'unavailable', 'not inferred', 'summarized from caption', 'not recoverable',
             'not accessible', 'not fully', 'could not', 'were not', 'was not', 'not transcribed')
CAPTION_GAPS = ('truncated', 'no caption', 'caption fragment', 'caption, slide text', 'caption and spoken',
                'caption and carousel pages were not', 'caption, publication timestamp')
MEDIA_CAPTURED = re.compile(r'ocr|slide text|slide capture|visible text|main visible', re.I)


def _clauses(status):
    s = ' '.join(str(status or '').lower().split())
    return s, [c.strip() for c in re.split(r'[;.]\s+|\.$', s) if c.strip()]


def reliance_of(status, published, kind=None):
    """What a row's capture lets it be relied on for, from its Capture status (and whether it has a Published time):
    full_media (the caption, an exact time and the media's text in full), caption_and_time, caption_only (no exact
    time), or partial (the capture says partial, or its caption is missing or cut). Partial is held."""
    s, clauses = _clauses(status)
    if not s:
        return 'partial'
    head = re.sub(r'^exact publication timestamp unavailable\.\s*', '', s)
    if head.startswith('partial') or 'caption' not in s or any(g in s for g in CAPTION_GAPS):
        return 'partial'
    video = bool(VIDEO.search(str(kind or '')))

    def visual_gap(c):
        if not any(g in c for g in GAP_WORDS):
            return False
        if any(v in c for v in VISUAL_WORDS):
            return True
        return video and any(w in c for w in ('audio', 'spoken', 'transcript'))

    if published and any(MEDIA_CAPTURED.search(c) for c in clauses) and not any(visual_gap(c) for c in clauses):
        return 'full_media'
    return 'caption_and_time' if published else 'caption_only'


def audio_reviewed(status, kind, review_state=None):
    """For a video, whether its spoken audio was reviewed: True only when its capture says the audio or transcript was
    captured with no gap and the Insights review is not pending. None for a post that is not a video."""
    if not VIDEO.search(str(kind or '')):
        return None
    if 'pending' in str(review_state or '').lower():
        return False
    _, clauses = _clauses(status)
    return any(re.search(r'audio|spoken|transcript', c) and re.search(r'captured|transcribed|reviewed', c)
               and not re.search(r"\bnot\b|\bno\b|unreview|unavailable|incomplete|partial|n't", c) for c in clauses)


def is_carousel(post):
    """A post of several cards: its type starts with Carousel or Mixed-media carousel (or Sidecar, Instagram's own word
    for one), or it has more than one page. "Post (image/carousel unverified)" is not a carousel: 105 of the 130 rows
    read on 16 Dec counted as carousels that way, and 7 were."""
    kind = ' '.join(str(post.get('type') or '').lower().split())
    try:
        pages = int(float(str(post.get('pages') or 0)))
    except ValueError:
        pages = 0
    return kind.startswith(('carousel', 'mixed-media carousel', 'sidecar')) or pages > 1


SLIDE_MARK = re.compile(r'(?i)\[?\b(?:slide|page)\s+\d+\b\]?\s*(?:\([^)]*\)|\[[^\]]*\])?\s*:?')


def has_slides(post):
    """Whether the post's slide text holds at least two slides with words of their own (a note in brackets, or "text
    unavailable", is not a slide's words)."""
    parts = SLIDE_MARK.split(str(post.get('slides') or ''))[1:]
    real = [t for t in (p.strip() for p in parts)
            if t and not t.startswith('[') and not re.match(r'(?i)(?:text|text/transcript|image text)\s+unavailable', t)
            and len(re.findall(r'[A-Za-z]', t)) >= 3]
    return len(real) >= 2


def card_flow_ready(post):
    """A carousel a card flow may be read from: a real carousel, its slides captured, its media in full."""
    return is_carousel(post) and has_slides(post) and post.get('reliance', 'full_media') in CARD_FLOW_RELIANCE


# Story groups: posts about one event, by their main named entities, a two-day window and headline words.
STOP = set('''a about above after again against all also am an and any are as at be because been before being below
between both but by can could did do does doing down during each even ever every few for from further get gets got had
has have having he her here hers him his how i if in into is it its itself just like made make makes may me might more
most much must my new news no nor not now of off on once one only or other our out over own per really said same say says
she should so some still such than that the their them then there these they this those through to too under until up
upon us very via was we were what when where which while who whom why will with would you your yours already another
because breaking report reports reported reportedly according official officially historic latest update updates big
biggest first last next week weeks year years day days time today yesterday people internet viral video post posts'''.split())
GENERIC_ENTITIES = {'ceo', 'cto', 'cfo', 'founder', 'company', 'companies', 'model', 'models', 'instagram', 'post', 'reel',
                    'tech', 'the', 'and', 'inc', 'ltd', 'corp', 'president', 'board', 'team', 'users', 'user', 'follow',
                    'comment', 'swipe', 'save', 'share', 'link', 'bio', 'tag', 'here', 'watch', 'read'}


def _words(s):
    return re.findall(r"[a-z0-9]+", str(s or '').lower().replace("'s", '').replace('\u2019s', ''))


def entity_tokens(post):
    """The words of a post's main named entities: the first four in its Named entities cell, and the named
    (capitalised) words of its headline."""
    ents = [e for e in re.split(r'[;,]', str(post.get('entities') or '')) if e.strip()][:4]
    toks = {w for e in ents for w in _words(e)}
    toks |= {w.lower() for w in re.findall(r"\b[A-Z][A-Za-z0-9]+\b", str(post.get('headline') or ''))}
    return {w for w in toks if len(w) >= 3 and w not in STOP and w not in GENERIC_ENTITIES and not w.isdigit()}


def content_tokens(post, ents=None):
    ents = entity_tokens(post) if ents is None else ents
    return {w[:5] for w in _words(post.get('headline')) if len(w) >= 3 and w not in STOP and w not in ents and not w.isdigit()}


def story_key(entities, day):
    """A story's key: its three most named entity words and the day it starts, 'huang+jensen+nvidia/2026-11-13'."""
    return f"{'+'.join(sorted(entities)[:3]) or 'untagged'}/{str(day or '')[:10] or 'undated'}"


def story_groups(posts):
    """Each post's story: posts within STORY_DAYS of each other (by Published, else the shortcode's estimate) that share
    a main entity and headline words are one story. Sets `story_id`, `story_key` and `accounts_in_story` on each post
    and returns {story_id: [post, ...]}. Pure: the same posts give the same stories."""
    posts = [p for p in posts if isinstance(p, dict)]
    at = [p.get('published') or p.get('published_estimated') or '' for p in posts]
    ents = [entity_tokens(p) for p in posts]
    words = [content_tokens(p, e) for p, e in zip(posts, ents)]
    # A word in more than 1 in 40 headlines says nothing about which event a post is about.
    df = Counter(w for ws in words for w in ws)
    common = {w for w, n in df.items() if n > max(3, len(posts) // 40)}
    words = [ws - common for ws in words]
    # Two named words that few posts carry (a person's two names, a product and its maker) mark one event when the posts
    # sit within a day of each other, whatever the headline's other words: "returns as CEO" and "back as CEO".
    edf = Counter(w for es in ents for w in es)
    rare = [{w for w in es if edf[w] <= max(5, len(posts) // 20)} for es in ents]
    parent = list(range(len(posts)))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    order = sorted(range(len(posts)), key=lambda i: at[i])
    stamps = [datetime.fromisoformat(at[i].replace('Z', '+00:00')) if at[i] else None for i in order]
    window = timedelta(days=STORY_DAYS)
    # A story may not chain past STORY_SPAN_DAYS from its first post to its last: without the cap one bridging post
    # (a visit, a quote) links two different events days apart into one story.
    span = timedelta(days=STORY_SPAN_DAYS)
    first = {order[a]: stamps[a] for a in range(len(order))}
    last = dict(first)
    names = {i: Counter(ents[i]) for i in range(len(posts))}

    def lead(counts):
        return {w for w, _ in sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))[:2]}
    for a, i in enumerate(order):
        if stamps[a] is None:
            continue
        for b in range(a + 1, len(order)):
            j = order[b]
            if stamps[b] is None or stamps[b] - stamps[a] > window:
                break
            if not ents[i] & ents[j]:
                continue
            shared = words[i] & words[j]
            small = min(len(words[i]), len(words[j])) or 1
            close = stamps[b] - stamps[a] <= timedelta(days=1) and len(rare[i] & rare[j]) >= 2
            if close or len(shared) >= 2 or (shared and len(shared) / small >= 0.5):
                ri, rj = find(i), find(j)
                if ri == rj:
                    continue
                lo, hi = min(first[ri], first[rj]), max(last[ri], last[rj])
                if hi - lo > span:
                    continue
                # Each side must name what the other is mostly about, so a post that mentions two events (a visit,
                # a quote) cannot bridge them into one story.
                if not (set(names[ri]) & lead(names[rj])) or not (set(names[rj]) & lead(names[ri])):
                    continue
                parent[ri] = rj
                first[rj], last[rj] = lo, hi
                names[rj] = names[rj] + names[ri]
    groups = {}
    for i in range(len(posts)):
        groups.setdefault(find(i), []).append(i)

    def top_of(members):
        counts = Counter(w for i in members for w in ents[i])
        return tuple(sorted(sorted(counts, key=lambda w: (-counts[w], w))[:3]))

    # A long saga outruns the span cap in chunks. Chunks with the same three most named words, each starting within
    # STORY_SAGA_GAP_DAYS of the previous chunk's last post, are one story again: one event told for a fortnight is
    # still one event, while a bridge to another event (other names) stays out.
    chunks = sorted((g for g in groups.values() if any(at[i] for i in g)), key=lambda g: min(at[i] for i in g if at[i]))
    gap = timedelta(days=STORY_SAGA_GAP_DAYS)
    saga_span = timedelta(days=STORY_SAGA_DAYS)
    open_saga = {}
    for g in chunks:
        dated = sorted(at[i] for i in g if at[i])
        start, end = (datetime.fromisoformat(d.replace('Z', '+00:00')) for d in (dated[0], dated[-1]))
        top = top_of(g)
        if len(top) < 2:  # one name alone ('claude') is a topic, never a saga
            continue
        prev = open_saga.get(top)
        if prev is not None and start - prev[1] <= gap and max(prev[1], end) - prev[2] <= saga_span:
            parent[find(g[0])] = find(prev[0])
            open_saga[top] = (prev[0], max(prev[1], end), prev[2])
        else:
            open_saga[top] = (g[0], end, start)
    groups = {}
    for i in range(len(posts)):
        groups.setdefault(find(i), []).append(i)
    out = {}
    for members in groups.values():
        members.sort(key=lambda i: (at[i] or '9999', str(posts[i].get('url') or '')))
        counts = Counter(w for i in members for w in ents[i])
        top = sorted(counts, key=lambda w: (-counts[w], w))[:3]
        key = story_key(top, at[members[0]])
        sid = 'st-' + hashlib.sha1(f'{key}|{shortcode(posts[members[0]].get("url")) or posts[members[0]].get("url")}'.encode()).hexdigest()[:10]
        accounts = len({norm_account(posts[i].get('account')) for i in members if posts[i].get('account')})
        for i in members:
            posts[i]['story_id'], posts[i]['story_key'], posts[i]['accounts_in_story'] = sid, key, accounts
        out[sid] = [posts[i] for i in members]
    return out


def _tab(book, names, want):
    return list(book[names[want]].iter_rows(values_only=True)) if want in names else []


def _heading(rows, columns, need):
    """(index of the heading row, its columns) within the first HEAD_SCAN rows, or (None, {})."""
    for i, r in enumerate(rows[:HEAD_SCAN]):
        cols = header_map(r, columns)
        if all(f in cols for f in need):
            return i, cols
    return None, {}


def _blank(v):
    t = text(v)
    return '' if t.lower().startswith('unavailable; not inferred') else t


def parse_insights(rows, by_row, by_code):
    """Join each Insights row to its post, by its Posts row (checked against the URL) or else by its shortcode, under
    the post's `analysis`. Returns the join's counts."""
    at, cols = _heading(rows, INSIGHT_COLUMNS, ('url', 'claim_kind'))
    stats = {'rows': 0, 'joined': 0, 'by_row': 0, 'by_url': 0, 'unmatched': 0}
    if at is None:
        return stats
    for row in rows[at + 1:]:
        if not any(v not in (None, '') for v in row):
            continue
        get = lambda f: row[cols[f]] if f in cols and cols[f] < len(row) else None  # noqa: E731
        stats['rows'] += 1
        code = shortcode(get('url'))
        try:
            post = by_row.get(int(float(str(get('posts_row')))))
        except (TypeError, ValueError):
            post = None
        how = 'by_row'
        if post is None or (code and shortcode(post.get('url')) != code):
            post, how = by_code.get(code), 'by_url'
        if post is None:
            stats['unmatched'] += 1
            continue
        stats['joined'] += 1
        stats[how] += 1
        a = post.setdefault('analysis', {})
        for f in INSIGHT_ANALYSIS:
            a[f] = _blank(get(f))
        if not a.get('horizon'):
            a['horizon'] = _blank(get('horizon'))
        a['insights_row'] = True
        if post.get('audio_reviewed') is not None:
            post['audio_reviewed'] = audio_reviewed(post.get('capture_status'), post.get('type'), a.get('review_state'))
    return stats


def cadence_hours(value):
    m = re.match(r'\s*(\d+(?:\.\d+)?)\s*(hour|hr|h|day|d|week|w)', str(value or '').lower())
    if not m:
        return None
    n, unit = float(m.group(1)), m.group(2)
    return n * (168 if unit.startswith('w') else 24 if unit.startswith('d') else 1)


def parse_sources(rows, today=None):
    """The Sources tab: each account with its role, review cadence and last profile verification, overdue when that
    verification is older than the cadence on `today` (midnight UTC)."""
    at, cols = _heading(rows, SOURCE_COLUMNS, ('account', 'cadence'))
    out = []
    if at is None:
        return out
    start = datetime.combine(today, datetime.min.time(), timezone.utc) if today else None
    for row in rows[at + 1:]:
        get = lambda f: row[cols[f]] if f in cols and cols[f] < len(row) else None  # noqa: E731
        account = norm_account(get('account'))
        if not account:
            continue
        hours = cadence_hours(get('cadence'))
        verified = when(get('last_verified'))
        overdue = None
        if start and hours:
            overdue = not verified or datetime.fromisoformat(verified.replace('Z', '+00:00')) + timedelta(hours=hours) < start
        out.append({'account': account, 'role': ACCOUNT_ROLES.get(account, 'unknown'), 'coverage': text(get('coverage'), 200),
                    'cadence_hours': hours, 'last_verified': verified, 'overdue': overdue})
    return out


def source_warnings(sources, posts):
    """A line for each account whose last profile verification is older than its review cadence, or that has posts and
    no Sources row."""
    out = [f'Source overdue: {s["account"]} was last verified {(s["last_verified"] or "never")[:10]}, '
           f'past its {int(s["cadence_hours"])}-hour review cadence.' for s in sources if s.get('overdue')]
    listed = {s['account'] for s in sources}
    for account in sorted({norm_account(p.get('account')) for p in posts if p.get('account')} - listed):
        if sources:
            out.append(f'Source missing: {account} has posts in the sheet and no row in its Sources tab.')
    return out


URL_IN_TEXT = re.compile(r'https?://[^\s,;<>"\')]+')


def parse_themes(rows):
    """The Themes tab's rows as {header: value}, uncut, with each supporting source URL in a list (`urls`) and the
    evidence caveat kept."""
    # Its headings start with "Theme", under a title and a summary block on the live sheet (row 9, 16 Nov).
    tat = next((i for i, r in enumerate(rows[:HEAD_SCAN]) if r and ' '.join(str(r[0] or '').lower().split()) == 'theme'), 0)
    heads = [text(h) for h in (rows[tat] if rows else [])]
    themes = []
    for row in rows[tat + 1:]:
        item = {}
        for i, v in enumerate(row):
            if i >= len(heads) or v in (None, ''):
                continue
            head = heads[i] or f'col{i + 1}'
            if head.lower().startswith('supporting source url'):
                item['urls'] = [u.rstrip('.') for u in URL_IN_TEXT.findall(str(v))]
            else:
                item[head] = text(v)
        if item:
            themes.append(item)
    return themes


def theme_url_check(themes, posts):
    """Every theme URL checked against the Posts tab, by shortcode."""
    codes = {shortcode(p.get('url')) for p in posts} - {None}
    listed = [u for t in themes for u in t.get('urls') or []]
    missing = sorted({u for u in listed if shortcode(u) not in codes})
    return {'listed': len(listed), 'distinct': len(set(listed)), 'in_posts': sum(1 for u in listed if shortcode(u) in codes),
            'not_in_posts': missing}


def parse_book(data, today=None):
    """The whole workbook from its bytes: {'posts', 'themes', 'sources', 'insights', 'theme_urls', 'rows_total'}.
    posts: every Posts row with its post URL, each a dict of the named columns with its reliance, story and `analysis`."""
    import openpyxl
    try:
        book = openpyxl.load_workbook(BytesIO(data), read_only=True, data_only=True)
    except Exception as error:  # a workbook it cannot open is said, never read as empty
        raise LookalikeError(f'the sheet is not a workbook openpyxl can read ({type(error).__name__})')
    names = {n.lower(): n for n in book.sheetnames}
    if 'posts' not in names:
        raise LookalikeError(f'the sheet has no Posts tab (tabs: {", ".join(book.sheetnames)})')
    rows = _tab(book, names, 'posts')
    if not rows:
        raise LookalikeError('the Posts tab is empty')
    # The headings are not always the first row: the live sheet opens with its title and a note, its headings on row 5
    # (16 Nov), and read as row 1 it was never read at all, every run falling back to the feed.
    need = ('published', 'retrieved', 'headline', 'url')
    at, cols = _heading(rows, COLUMNS, need)
    if at is None:
        cols = header_map(rows[0])
        missing = [f for f in need if f not in cols]
        raise LookalikeError(f'the Posts tab has no {", ".join(COLUMNS[f] for f in missing)} column in its first {HEAD_SCAN} rows')
    posts, by_row, by_code = [], {}, {}
    for n, row in enumerate(rows[at + 1:], start=at + 2):
        if not any(v not in (None, '') for v in row):
            continue
        get = lambda f: row[cols[f]] if f in cols and cols[f] < len(row) else None  # noqa: E731
        post = {f: text(get(f), CLIP.get(f)) for f in COLUMNS if f not in ('published', 'retrieved') + ANALYSIS}
        if not post['url'].startswith('http'):
            continue
        post['published'] = when(get('published'))
        post['retrieved'] = when(get('retrieved'))
        post['published_estimated'] = None if post['published'] else published_estimate(post['url'])
        post['sheet_row'] = n
        post['account'] = norm_account(post['account'])
        post['account_role'] = ACCOUNT_ROLES.get(post['account'], 'unknown')
        home = url_account(post['url'])
        post['collaboration'] = bool(home and post['account'] and home != post['account'])
        post['reliance'] = reliance_of(post['capture_status'], post['published'], post['type'])
        post['has_slides'] = has_slides(post)
        post['audio_reviewed'] = audio_reviewed(post['capture_status'], post['type'])
        post['analysis'] = {f: _blank(text(get(f), CLIP.get(f))) for f in ANALYSIS}
        posts.append(post)
        by_row[n] = post
        if shortcode(post['url']):
            by_code.setdefault(shortcode(post['url']), post)
    insights = parse_insights(_tab(book, names, 'insights'), by_row, by_code)
    themes = parse_themes(_tab(book, names, 'themes'))
    sources = parse_sources(_tab(book, names, 'sources'), today)
    story_groups(posts)
    return {'posts': posts, 'themes': themes, 'sources': sources, 'insights': insights,
            'theme_urls': theme_url_check(themes, posts), 'rows_total': len(posts)}


def parse_sheet(data):
    """(posts, themes, rows_total) from the workbook's bytes (parse_book has the Sources and Insights tabs too)."""
    book = parse_book(data)
    return book['posts'], book['themes'], book['rows_total']


def newest_first(posts):
    """Newest first by Published only: a row with no Published date is never ranked (its estimate is an estimate)."""
    return sorted((p for p in posts if p.get('published')), key=lambda p: p['published'], reverse=True)


def held_rows(posts, keep=30):
    """The partial rows, listed apart: how many, by account, and the newest few (by Published, else the shortcode's
    estimate) with why, never their words."""
    held = [p for p in posts if p.get('reliance') == 'partial']
    newest = sorted(held, key=lambda p: p.get('published') or p.get('published_estimated') or '', reverse=True)[:keep]
    return {'count': len(held), 'by_account': dict(sorted(Counter(p.get('account') or 'unknown' for p in held).items())),
            'newest': [{k: p.get(k) for k in ('url', 'account', 'published', 'published_estimated', 'retrieved', 'capture_status')}
                       for p in newest]}


def freshness(posts, today):
    """How fresh the sheet is, by Published only: its newest Published time, its rows, how many have a Published date
    and how many are from the last seven days. Retrieved is capture history, reported apart under `capture`."""
    posts = available_posts(posts, today)
    pub = max((p['published'] for p in posts if p.get('published')), default=None)
    ret = max((p['retrieved'] for p in posts if p.get('retrieved')), default=None)
    since = (today - timedelta(days=6)).isoformat()
    return {'clock': 'published', 'newest_published': pub, 'rows_total': len(posts),
            'rows_dated': sum(1 for p in posts if p.get('published')),
            'rows_last_7_days': sum(1 for p in posts if str(p.get('published') or '')[:10] >= since),
            'capture': {'newest_retrieved': ret, 'retrieved_last_7_days': sum(1 for p in posts if str(p.get('retrieved') or '')[:10] >= since)}}


def stale_warning(fresh, today, what='the Instagram inspo sheet'):
    """The warning when the newest Published row is older than STALE_DAYS (or there is none), else None. Retrieved
    never makes a sheet fresh: a capture of old posts is not news."""
    newest = fresh.get('newest_published')
    if newest and date.fromisoformat(newest[:10]) >= today - timedelta(days=STALE_DAYS):
        return None
    return (f'Stale sheet: {what}\'s newest Published row is {(newest or "none")[:10]}, more than {STALE_DAYS} days before '
            f'{today.isoformat()}; the patterns lean on older posts.')


def feed_posts(sources):
    """(posts, which list) for the fallback: the feed the gather read (sources.json inspiration.lookalike_feed, else
    inspiration.feed, from a route that predates it), as posts. The feed says no capture status, so a post with its
    time is relied on as caption_and_time and never gives a card flow."""
    inspo = (sources or {}).get('inspiration') if isinstance((sources or {}).get('inspiration'), dict) else {}
    which = 'inspiration.lookalike_feed' if isinstance(inspo.get('lookalike_feed'), list) else 'inspiration.feed'
    rows = inspo.get(which.split('.')[1])
    out = []
    for r in rows or []:
        if isinstance(r, dict) and str(r.get('url') or '').startswith('http'):
            published = when(r.get('at'))
            out.append({'post_id': None, 'published': published, 'retrieved': None, 'type': None, 'headline': text(r.get('title'), 300),
                        'url': r['url'], 'account': norm_account(r.get('account')), 'reliance': 'caption_and_time' if published else 'caption_only',
                        'has_slides': False, 'analysis': {'summary': text(r.get('excerpt'), 600)}})
    return out, which


def download(call_bytes=None):
    """The sheet's bytes through the engine, or LookalikeError with why."""
    if call_bytes is None:
        import engine
        try:
            token = engine.operator_key()
        except engine.NoKey as no_key:
            raise LookalikeError(str(no_key))
        call_bytes = lambda path: engine.call_bytes(path, token)  # noqa: E731
    try:
        status, data, kind = call_bytes(SHEET_ROUTE)
    except Exception as error:  # the engine unreachable is a reason, said
        raise LookalikeError(f'the engine could not be reached ({error})')
    if status != 200:
        raise LookalikeError(f'GET {SHEET_ROUTE}: HTTP {status}: {data[:200].decode("utf-8", "replace") if isinstance(data, bytes) else str(data)[:200]}')
    if XLSX_TYPE not in str(kind):
        raise LookalikeError(f'GET {SHEET_ROUTE} answered {kind or "no content type"}, not a workbook')
    return data


def relied(posts, levels=RELIED):
    """The posts whose capture may be relied on at these levels (a post with no reliance is an older input's)."""
    return [p for p in posts if p.get('reliance', levels[0]) in levels]


def with_carousels(posts):
    """The newest NEWEST posts that may be relied on, by Published, then the sheet's newest NEWEST_CAROUSELS card-flow
    carousels that fell outside them. Every Saturday option is modelled on a carousel in the sheet (Ruling, Krish,
    2026-11-17; idea_checks.saturday_findings), and the profile-grid backfill of 16 Nov filled the newest rows with
    posts whose type is Post or Reel, so the newest 100 alone held no carousel and no Saturday option could pass on the
    30 Nov and 7 Dec boards. Partial rows are never in it (held_rows)."""
    ranked = newest_first(relied(posts))
    newest = ranked[:NEWEST]
    seen = {p.get('url') for p in newest}
    extra = [p for p in ranked if card_flow_ready(p) and p.get('url') not in seen][:NEWEST_CAROUSELS]
    return newest + extra


def already_named(posts, chosen, ideas_path):
    """The relied-on sheet posts the week's options already name (lookalike.beats) that `chosen` no longer holds. The
    sheet moves on within days, so a week read again to be finished (humour_resume.py) or made again in part would
    otherwise be refused for posts that were in front of the run when it named them. A post that is not in the sheet,
    or is a partial capture, is never added."""
    from idea_checks import canon_url
    try:
        ideas = json.loads(Path(ideas_path).read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return []
    named = set()

    def walk(node):
        if isinstance(node, dict):
            look = node.get('lookalike')
            if isinstance(look, dict) and canon_url(look.get('beats')):
                named.add(canon_url(look['beats']))
            node = list(node.values())
        if isinstance(node, list):
            for item in node:
                walk(item)
    walk(ideas)
    named -= {canon_url(p.get('url')) for p in chosen}
    return [p for p in newest_first(relied(posts)) if canon_url(p.get('url')) in named]


def read_sheet(week, call_bytes=None, plans=None, today=None, sheet_file=None):
    data = Path(sheet_file).read_bytes() if sheet_file else download(call_bytes)
    book = parse_book(data, today)
    if not book['posts']:
        raise LookalikeError('the Posts tab has no row with a post URL')
    return book


# A shared business question is a reason to investigate two events together. It is never corroboration.
# Match the headline itself. A broad tag (especially "Frontier models and labs") cannot create a link.
LENSES = {
    'permission': (r'\b(?:copyright|licens\w*|licenc\w*|royalt\w*|consent|opt[- ]out|likeness|rights holders?)\b',
                   'Who can say no, and who gets paid when they say yes?',
                   'Compare the actual permissions and payment terms. Do the same rights change hands?'),
    'disclosure': (r'\b(?:disclos\w*|label(?:s|led|ling|ed|ing)?|watermark\w*|provenance|(?:filter|hide|hides|flag)\w* .{0,30}AI[- ]generated|AI[- ]generated (?:tracks|songs|games|content) (?:filter|label)\w*)\b',
                   'Does telling people how something was made change what gets seen or bought?',
                   'Check the platform rules and compare reach or sales before and after the change.'),
    'delegation': (r'\b(?:agents?|agentic|checkouts?|shopping assistant|autonomous\w*)\b',
                   'What can the software finish without asking again?',
                   'Find the last step a person must approve in each product and who pays for a mistake.'),
    'price': (r'\b(?:pric(?:e|es|ing)|subscription\w*|per (?:user|seat|token)|cheaper|free tier|paywall\w*|discount\w*)\b',
              'Is the same piece of work getting cheaper for the buyer?',
              'Reprice one real task under both sets of terms, including the usage limits.'),
    'work': (r'\b(?:job (?:cuts?|losses|openings?|ads?|vacancies)|hire[sd]?|hiring|layoffs?|redundan\w*|freelanc\w*|wages?|replac\w* (?:workers|employees))\b',
             'Which bit of the job has moved, and who does it now?',
             'Compare actual duties, headcount and pay. Check whether a hiring freeze predates the tool.'),
    'capacity': (r'\b(?:chip (?:orders?|sales|exports?|ban|supply)|GPU (?:capacity|prices?|shortage)|data cent(?:re|er)s?|power grid|electricity|megawatts?|gigawatts?|compute capacity)\b',
                 'What is in short supply, and who has first claim on it?',
                 'Compare contracted capacity with what is actually switched on and available.'),
    'distribution': (r'\b(?:search results?|default (?:provider|search|browser)|app store|rankings?|recommendation\w*|algorithm\w*|referrals?|traffic)\b',
                     'Who gets to put a product in front of a buyer now?',
                     'Check the placement rule and referral data. Look for a channel where it did not change.'),
}


def idea_leads(posts, sources, today):
    """Private search prompts for plan-week. Work on every dated story before trimming the style sample."""
    since = (today - timedelta(days=6)).isoformat()
    oldest = (today - timedelta(days=55)).isoformat()
    previous = (today - timedelta(days=13)).isoformat()
    stories = {}
    for p in dated_first(posts):
        if not oldest <= p['published'][:10] <= today.isoformat() or not p.get('headline') or not exact_published(p):
            continue
        stories.setdefault(p.get('story_id') or canonical_post_url(p['url']), []).append(p)
    # The first reliable post dates a story. A new account repeating last month's launch is not a new event.
    groups = [(min(p['published'][:10] for p in group), group) for group in stories.values()]
    pool = list(sources.get('unassigned') or [])
    for series in sources.get('series') or []:
        pool.extend(series.get('pool') or [])
    pool = [r for r in pool if r.get('source_kind') == 'inspo' and r.get('id') and not r.get('near_drop')
            and r.get('inspiration_origin') in ('mymu_weekly', 'newsletter') and not r.get('editorial_constraints')]
    # A resubmitted URL or title is one lead even when it arrived by two routes.
    unique, seen_links, seen_titles = [], set(), set()
    for r in sorted(pool, key=lambda r: (r.get('inspiration_origin') != 'mymu_weekly', str(r['id']))):
        link, title = canonical_post_url(r.get('source_url')), tuple(_words(r.get('idea')))
        if not title or title in seen_titles or (link and link in seen_links):
            continue
        unique.append(r)
        seen_links.add(link)
        seen_titles.add(title)
    pool = unique
    cards, coverage = [], {}
    for name, (pattern, question, check) in LENSES.items():
        match = re.compile(pattern, re.I).search
        examples = []
        for day, group in groups:
            hits = [p for p in group if match(p['headline'])]
            if not hits:
                continue
            best = max(hits, key=lambda p: (p.get('account_role') == 'producer', p['reliance'] == 'full_media',
                                            bool(p.get('analysis', {}).get('evidence')), p['published'], p['url']))
            examples.append((day, best))
        examples.sort(key=lambda x: (x[0], x[1]['url']), reverse=True)
        recent = [p for day, p in examples if day >= since]
        coverage[name] = {'this_week': len(recent), 'previous_week': sum(previous <= d < since for d, _ in examples)}
        linked = sorted((r for r in pool if match(str(r.get('idea') or ''))),
                        key=lambda r: (r.get('inspiration_origin') != 'mymu_weekly', str(r['id'])))
        if not recent:
            # Drive and newsletters can still suggest a question the sheet has missed.
            # The gather dates an arrival, so the researcher must verify both publication dates.
            if len(linked) > 1:
                cards.append({'lens': name, 'question': question, 'check': check, 'lead': None,
                              'compare': None, 'context_only': False, 'pool_ids': [r['id'] for r in linked[:3]]})
            continue
        lead = max(recent, key=lambda p: (p.get('account_role') == 'producer',
                                         not re.search(r'\b(apparently|reportedly|rumou?red)\b', p['headline'], re.I),
                                         bool(p.get('entities')), p['published']))
        words = set(_words(lead['headline'])) - STOP
        def different(title):
            other = set(_words(title)) - STOP
            return len(words & other) / max(1, len(words | other)) < 0.55
        # Prefer a comparison from another subject, then one from another account. Show both links for inspection.
        def subjects(p):
            return {s.strip().lower() for s in str((p.get('analysis') or {}).get('topic_tags') or '').split(';')
                    if s.strip() and not s.lower().strip().startswith(('unclassified', 'needs classification'))}
        alternatives = [(d, p) for d, p in examples if p['url'] != lead['url'] and different(p['headline'])]
        alternative = max(alternatives, key=lambda x: (x[0] >= since, bool(subjects(x[1]) - subjects(lead)),
                                                       x[1]['account'] != lead['account'], x[0]), default=None)
        # Old material is useful only where there is a specific comparison, not just a broad lens.
        if alternative and alternative[0] < since and not (subjects(lead) & subjects(alternative[1])
                or entity_tokens(lead) & entity_tokens(alternative[1])):
            alternative = None
        links = [r for r in linked if different(r['idea'])
                 and canonical_post_url(r.get('source_url')) != canonical_post_url(lead['url'])]
        if not links and (not alternative or alternative[0] < since):
            continue
        def ref(p):
            return {k: p.get(k) for k in ('url', 'headline', 'published', 'story_id')}
        cards.append({'lens': name, 'question': question, 'check': check, 'lead': ref(lead),
                      'compare': ref(alternative[1]) if alternative else None,
                      'context_only': bool(alternative and alternative[0] < since),
                      'pool_ids': [r['id'] for r in links[:3]]})
    # A headline triggering three lenses gets at most one slot.
    seen, selected = set(), []
    for c in sorted(cards, key=lambda c: (not c['pool_ids'], c['context_only'], c['lens'])):
        url = c['lead']['url'] if c['lead'] else tuple(c['pool_ids'])
        if url not in seen:
            seen.add(url)
            selected.append(c)
    return {'since': since, 'stories': sum(d >= since for d, _ in groups),
            'previous_stories': sum(previous <= d < since for d, _ in groups),
            'backfilled_context': sum(d < since and any(since <= str(p.get('retrieved') or '')[:10] <= today.isoformat()
                                                       for p in group) for d, group in groups),
            'coverage': coverage, 'comparisons': selected}


def available_posts(posts, today):
    """One usable capture per Instagram post. Future rows cannot refresh the sheet or take a slot."""
    def quality(row):
        return (row.get('reliance') in DATED and exact_published(row), row.get('reliance') == 'full_media',
                row.get('reliance') in RELIED, row.get('retrieved') or '', row.get('url') or '')

    best = {}
    for p in posts:
        if any(str(p.get(key) or '')[:10] > today.isoformat() for key in ('published', 'retrieved')):
            continue
        key = shortcode(p.get('url')) or canonical_post_url(p.get('url'))
        if key not in best or quality(p) > quality(best[key]):
            best[key] = p
    return list(best.values())


def prepare(week, call_bytes=None, plans=None, today=None, sheet_file=None):
    """(path written, summary lines): docs/plans/<Monday>-week/lookalike-input.json."""
    wk = monday(week)
    today = today or datetime.now(timezone.utc).date()
    folder = Path(plans or ROOT / 'docs' / 'plans') / f'{wk}-week'
    folder.mkdir(parents=True, exist_ok=True)
    warnings, reason, extras = [], None, {}
    try:
        book = read_sheet(wk, call_bytes, plans, today, sheet_file)
        posts, themes, total, source = book['posts'], book['themes'], book['rows_total'], 'sheet'
        posts = available_posts(posts, today)
        try:
            gathered = json.loads((folder / 'sources.json').read_text(encoding='utf-8'))
        except (OSError, ValueError):
            gathered = {}
        if not isinstance(gathered, dict) or gathered.get('week_start') != wk:
            gathered = {}
        leads = idea_leads(posts, gathered, today)
        leads['pool_read'] = bool(gathered)
        src_lines = source_warnings(book['sources'], posts)
        # The lookalike sample is not the whole thirty-day clip pool. Keep a compact, private
        # video list so a newer run of photo posts cannot push eligible reels out of the gather.
        from meme_templates import SHEET_DAYS, VIDEO_TYPE
        videos = [{**{k: p.get(k) for k in ('url', 'published', 'type', 'account', 'headline', 'caption',
                                            'audio_reviewed', 'reliance')}, 'summary': (p.get('analysis') or {}).get('summary')}
                  for p in dated_first(posts) if VIDEO_TYPE.search(str(p.get('type') or ''))
                  and (today - timedelta(days=SHEET_DAYS)).isoformat() <= p['published'][:10] <= today.isoformat()]
        extras = {'idea_leads': leads, 'meme_videos': videos, 'held': held_rows(posts), 'insights': book['insights'], 'theme_urls': book['theme_urls'],
                  'sources': book['sources'], 'source_warnings': src_lines}
    except (LookalikeError, OSError) as error:
        reason = ' '.join(str(error).split())[:300]
        try:
            sources = json.loads((folder / 'sources.json').read_text(encoding='utf-8'))
        except (OSError, ValueError):
            raise LookalikeError(f'the sheet could not be read ({reason}) and there is no sources.json to fall back on; gather first')
        (posts, which), themes, source = feed_posts(sources), [], 'feed_fallback'
        posts = available_posts(posts, today)
        story_groups(posts)
        total = len(posts)
        if posts:
            warnings.append(f'Feed fallback: the Instagram inspo sheet could not be read ({reason[:200]}); the patterns come from the feed the '
                            f'gather read ({which}).')
        else:
            # Nothing to draw patterns from is said, never a stop: the run makes the week without the lookalike step and
            # carries this line in ideas.json _about (idea_checks.aim_findings asks for it word for word).
            warnings.append(f'No lookalike this week: the Instagram inspo sheet could not be read ({reason[:200]}) and the gathered feed '
                            'holds no post with a link, so no option names a pattern.')
    fresh = freshness(posts, today)
    stale = stale_warning(fresh, today, 'the Instagram inspo sheet' if source == 'sheet' else 'the gathered feed')
    if stale:
        warnings.append(stale)
    chosen = with_carousels(posts)
    if source == 'sheet':
        chosen += already_named(posts, chosen, folder / 'ideas.json')
    out = {'_about': ('The newest posts of his Instagram inspo sheet (Drive "Instagram inspo.xlsx"), read for the lookalike step '
                      '(scripts/post-pack/lookalike.py prepare). Newest first, by Published only; partial captures are held apart. '
                      'caption and slides are their words, verbatim; analysis is the workbook\'s reading of them. Posts with one '
                      'story_id are one story, never corroboration of each other. Each post is where a story was found, never its source.'),
           'week_start': wk, 'read_on': today.isoformat(), 'source': source, **({'reason': reason} if reason else {}),
           'freshness': fresh, 'warnings': warnings, 'posts': chosen, 'themes': themes, **extras}
    path = folder / 'lookalike-input.json'
    path.write_text(json.dumps(out, indent=1, ensure_ascii=False) + '\n', encoding='utf-8')
    lines = [f'lookalike input for the week of {wk}: {source}, {len(chosen)} of {total} posts, {len(themes)} themes; '
             f'newest published {fresh["newest_published"] or "none"}, {fresh["rows_last_7_days"]} published in the last 7 days; '
             f'newest retrieved {fresh["capture"]["newest_retrieved"] or "none"} (capture history)']
    if extras:
        lines.append(f'  idea leads: {leads["stories"]} distinct new stories, {leads["backfilled_context"]} older stories captured, '
                     f'{len(leads["comparisons"])} questions to investigate, weekly pool read: {leads["pool_read"]}')
        lines.append(f'  held (partial captures): {extras["held"]["count"]}; insights joined {extras["insights"]["joined"]} of '
                     f'{extras["insights"]["rows"]}; theme URLs {extras["theme_urls"]["in_posts"]} of {extras["theme_urls"]["listed"]} in Posts')
        lines += [f'  SOURCE: {w}' for w in extras['source_warnings']]
    lines += [f'  WARNING: {w}' for w in warnings]
    return path, lines


GOODNEWS_ROWS = 600  # the sheet's newest posts the good-news run picks from (it has thousands: Krish, 2026-11-16)
GOODNEWS_FIELDS = ('post_id', 'published', 'retrieved', 'type', 'reliance', 'headline', 'entities', 'caption', 'url', 'account',
                   'account_role', 'collaboration', 'story_id', 'accounts_in_story')
GOODNEWS_ANALYSIS = ('summary', 'evidence', 'claim_kind', 'evidence_cue')


def dated_first(posts):
    """The posts a good-news story may come from: an exact Published time and a capture that may be relied on, newest
    first. A good-news story is from the last seven days, and the profile-grid backfill (16 Nov) has no Published date
    and is a partial capture."""
    return newest_first(relied(posts, DATED))


def slim(post):
    """A post with what the good-news run reads to pick it (not its slide text), so more of the sheet fits."""
    out = {k: post[k] for k in GOODNEWS_FIELDS if k in post}
    a = post.get('analysis') if isinstance(post.get('analysis'), dict) else {}
    out['analysis'] = {k: a[k] for k in GOODNEWS_ANALYSIS if a.get(k)}
    return out


def goodnews_input(week, call_bytes=None, plans=None, today=None, sheet_file=None):
    """(path written, summary lines): docs/plans/<Monday>-week/goodnews-input.json, the sheet's newest GOODNEWS_ROWS posts
    for the Saturday good news to pick from (Krish, 2026-11-16: "Good news stories can come from the Instagram inspo as
    well. There's absolutely tonnes in there. We would just need to pick the right ones if the good news was on a
    specific theme"). Never committed (.gitignore): the posts are other people's words. A sheet it cannot read is said in
    the file and the lines, never a stop: the run then finds its stories on the web alone. The lines are counts only, so
    a public run's log carries none of their words."""
    wk = monday(week)
    today = today or datetime.now(timezone.utc).date()
    folder = Path(plans or ROOT / 'docs' / 'plans') / f'{wk}-week'
    folder.mkdir(parents=True, exist_ok=True)
    try:
        book = read_sheet(wk, call_bytes, plans, today, sheet_file)
        posts, themes, total = book['posts'], book['themes'], book['rows_total']
        posts = available_posts(posts, today)
        reason, warnings = None, []
    except (LookalikeError, OSError) as error:
        posts, themes, total = [], [], 0
        reason = ' '.join(str(error).split())[:300]
        warnings = [f'The Instagram inspo sheet could not be read ({reason[:200]}): this week\'s good news is found on the web alone.']
    fresh = freshness(posts, today)
    stale = stale_warning(fresh, today) if posts else None
    if stale:
        warnings.append(stale)
    held = held_rows(posts)
    out = {'_about': ('His Instagram inspo sheet for the Saturday good news (scripts/post-pack/lookalike.py goodnews): newest first, '
                      'by Published only, partial captures held apart. Pick the posts on the week\'s good-news topic; each is where a '
                      'story was found, never its source: the story is checked on its own primary source, and told in our words, never '
                      'theirs. Posts with one story_id are one story.'),
           'week_start': wk, 'read_on': today.isoformat(), 'source': 'sheet' if posts else 'unread', **({'reason': reason} if reason else {}),
           'freshness': fresh, 'warnings': warnings, 'held': {'count': held['count'], 'by_account': held['by_account']},
           'posts': [slim(p) for p in dated_first(posts)[:GOODNEWS_ROWS]], 'themes': themes}
    path = folder / 'goodnews-input.json'
    path.write_text(json.dumps(out, indent=1, ensure_ascii=False) + '\n', encoding='utf-8')
    lines = [f'good-news input for the week of {wk}: {out["source"]}, {len(out["posts"])} of {total} posts, {len(themes)} themes; '
             f'{fresh["rows_last_7_days"]} published in the last 7 days; {held["count"]} held (partial captures)']
    lines += [f'  WARNING: {w}' for w in warnings]
    return path, lines


# The weekly inspo job (.github/workflows/inspo-weekly.yml, Saturdays, no model call): pointer records of the sheet's
# new rows for Control Center's trend store, and the week's "Signals reading" filed as research on the coming Monday.
# Records only: it touches no board, sends nothing and spends nothing.
#
# A pointer only points at a post kept in the workbook, so a reader can find it again. content-engine is a public
# caller (its runner logs are public), so a pointer carries a title, a link, two dates, its story key and enum codes,
# never a caption, a snippet or any free text; Control Center refuses one whose raw holds anything else
# (control-center api/_trends.ts POINTER_COLLECTORS, pointerRawOk). Pointers are kept out of weekly momentum there, and
# never callable: they are our own feed.
GO_LIVE = '2026-12-18T00:00:00Z'  # rows retrieved after this only: the 16 Nov profile-grid backfill never becomes news
POINTER_COLLECTOR = 'content-engine/instagram-inspo'
POINTER_ORIGIN = 'instagram'
POINTER_RAW_KEYS = ('reliance', 'claim_kind', 'account_role')  # the only keys Control Center accepts on a pointer
POINTER_CODE = re.compile(r'^[a-z][a-z0-9_]{0,39}$')
POINTER_BATCH = 500  # control-center MAX_OBSERVATIONS
WEEKLY_LOOKBACK_DAYS = 14  # a week the job missed is still picked up the week after; reposting writes nothing new
TRENDS_PATH = '/api/trends/content-engine'
STORE_PATH = '/api/content-ideas/store?op=text'
SHEET_CAP_BYTES = 8_000_000           # apps/control-plane/api/inspiration/instagram-sheet.ts SHEET_MAX_BYTES
VERCEL_RESPONSE_LIMIT_BYTES = 4_500_000  # the same file's VERCEL_RESPONSE_LIMIT_BYTES
READING_STORIES, READING_URLS = 25, 5
POST_URL = re.compile(r'instagram\.com/(?:[A-Za-z0-9._]+/)?(p|reels?|tv)/([A-Za-z0-9_-]+)', re.I)
# The Insights tab's claim kinds as short codes, in one fixed order: a post may carry several ("Future claim or
# prediction; Evidence or source cited" is prediction_cited).
CLAIM_KINDS = {'report or commentary': 'report', 'future claim or prediction': 'prediction', 'demonstration or example': 'demo',
               'evidence or source cited': 'cited', 'release or announcement': 'release',
               'reported story or commentary': 'report', 'reported roundup': 'report', 'demonstration': 'demo',
               'tutorial': 'tutorial', 'product announcement': 'release', 'prediction': 'prediction', 'satire': 'satire'}
CLAIM_ORDER = ('report', 'prediction', 'demo', 'cited', 'release', 'tutorial', 'satire', 'other')
CLAIM_LABELS = {'report': 'reported or commentary', 'prediction': 'prediction', 'demo': 'demonstration or example',
                'cited': 'names its evidence or source', 'release': 'release or announcement', 'tutorial': 'tutorial', 'satire': 'satire', 'other': 'another label'}


def claim_kind_code(label):
    """The Insights claim kind as one short code, or None when the row has none."""
    parts = [' '.join(p.lower().split()) for p in str(label or '').split(';')]
    codes = {CLAIM_KINDS.get(p, 'other') for p in parts if p}
    return '_'.join(c for c in CLAIM_ORDER if c in codes) or None


def canonical_post_url(url):
    """https://www.instagram.com/<p|reel|tv>/<shortcode>/, whichever account's path or query the sheet stored it under."""
    m = POST_URL.search(str(url or ''))
    if not m:
        return str(url or '').split('#')[0].split('?')[0]
    kind = m.group(1).lower()
    return f"https://www.instagram.com/{'reel' if kind.startswith('reel') else kind}/{m.group(2)}/"


def exact_published(post):
    """Whether the row has an exact Published time: a Published cell, and a capture that does not say it is missing."""
    return bool(post.get('published')) and 'exact publication timestamp unavailable' not in str(post.get('capture_status') or '').lower()


def held_reason(status):
    """Why a partial row is held, as one of a few fixed phrases (never the capture status's own words)."""
    s, _ = _clauses(status)
    if not s:
        return 'no capture status'
    head = re.sub(r'^exact publication timestamp unavailable\.\s*', '', s)
    if head.startswith('partial'):
        return 'capture marked partial'
    if 'caption' not in s:
        return 'no caption captured'
    return 'caption missing or cut'


def _utc(stamp):
    return datetime.fromisoformat(str(stamp).replace('Z', '+00:00'))


def weekly_window(week, since=None):
    """(from, to) as UTC times for the pointer records: retrieved after GO_LIVE and after `since` (default
    WEEKLY_LOOKBACK_DAYS before the Monday), and before the Monday's midnight."""
    wk = date.fromisoformat(monday(week))
    end = datetime.combine(wk, datetime.min.time(), timezone.utc)
    start = datetime.combine(date.fromisoformat(since) if since else wk - timedelta(days=WEEKLY_LOOKBACK_DAYS),
                             datetime.min.time(), timezone.utc)
    return max(start, _utc(GO_LIVE)), end


def pointer_observation(post):
    """One post as a pointer record for POST /api/trends/content-engine: no caption, no snippet, no free text."""
    title = ' '.join(str(post.get('headline') or '').split())[:300] or f"Instagram post {shortcode(post.get('url')) or 'without a shortcode'}"
    raw = {'reliance': post.get('reliance'), 'claim_kind': claim_kind_code((post.get('analysis') or {}).get('claim_kind')),
           'account_role': post.get('account_role')}
    raw = {k: (v if isinstance(v, str) and POINTER_CODE.fullmatch(v) else None) for k, v in raw.items()}
    return {'observed_on': post['retrieved'][:10], 'origin': POINTER_ORIGIN, 'collector': POINTER_COLLECTOR, 'title': title,
            'url': canonical_post_url(post.get('url')), 'source_host': 'instagram.com', 'published_at': post['published'],
            'story_key': str(post.get('story_key') or '')[:200] or None, 'surfaced': False, 'raw': raw}


def pointer_rows(posts, week, since=None):
    """The pointer records for the week: rows retrieved strictly after GO_LIVE (and in weekly_window), each with an exact
    Published time, one per post, in a fixed order."""
    start, end = weekly_window(week, since)
    eligible = []
    for p in posts:
        got = p.get('retrieved')
        if not got or not exact_published(p) or not (start <= _utc(got) < end and _utc(got) > _utc(GO_LIVE)):
            continue
        if _utc(p['published']) < end:
            eligible.append(p)
    keep = available_posts(eligible, end.date() - timedelta(days=1))
    keep.sort(key=lambda p: (p['retrieved'], canonical_post_url(p.get('url'))))
    return [pointer_observation(p) for p in keep]


def _in(stamp, start, end):
    return bool(stamp) and start <= _utc(stamp) < end


def weekly_reading(book, week, sheet_bytes=None, pointers=None):
    """(title, Markdown) of the week's Signals reading, from fixed templates over the parsed workbook: new stories with
    their links, claim kinds, the held list with its reasons, themes, overdue sources, the sheet's size against its cap,
    and dated posts with no Insights row. The window is the seven days before the Monday, by Published. Pure."""
    wk = monday(week)
    end = datetime.combine(date.fromisoformat(wk), datetime.min.time(), timezone.utc)
    start = end - timedelta(days=7)
    posts = book['posts']
    dated = [p for p in posts if _in(p.get('published'), start, end)]
    title = f'Signals reading, week of {wk}'
    out = [f'# {title}', '',
           'Built by `scripts/post-pack/lookalike.py weekly` from the Instagram inspo workbook by fixed rules, with no model '
           'call. A post is where a story was found, never its source: every public claim needs its own named public '
           'producer. Posts in one story are one story, never corroboration of each other.', '',
           f'Window: posts Published from {start:%Y-%m-%d} to {(end - timedelta(days=1)):%Y-%m-%d} (UTC): {len(dated)} of '
           f'{len(posts)} rows in the sheet.', '']
    # New stories: those whose first post (by Published) falls in the window.
    stories = {}
    for p in posts:
        if p.get('story_id'):
            stories.setdefault(p['story_id'], []).append(p)
    fresh = []
    for sid, members in stories.items():
        stamps = sorted(m['published'] for m in members if m.get('published'))
        if stamps and _in(stamps[0], start, end):
            fresh.append((sid, members, stamps))
    fresh.sort(key=lambda x: (-len(x[1]), x[2][0], x[1][0].get('story_key') or ''))
    out += ['## New stories', '',
            f'{len(fresh)} stories began in the window' + (f'; the {READING_STORIES} with the most posts:' if len(fresh) > READING_STORIES else ':')
            if fresh else 'No story began in the window.', '']
    for sid, members, stamps in fresh[:READING_STORIES]:
        urls = sorted({canonical_post_url(m.get('url')) for m in members})
        accounts = len({m.get('account') for m in members if m.get('account')})
        out.append(f"- `{members[0].get('story_key') or 'untagged'}` ({sid}): {_n(len(members), 'post')} from {_n(accounts, 'account')}, "
                   f"first {stamps[0][:10]}, last {stamps[-1][:10]}.")
        out += [f'  - {u}' for u in urls[:READING_URLS]]
        if len(urls) > READING_URLS:
            out.append(f'  - and {len(urls) - READING_URLS} more')
    # Claim kinds of the window's posts, from the Insights tab.
    kinds = Counter(claim_kind_code((p.get('analysis') or {}).get('claim_kind')) or 'none' for p in dated)
    out += ['', '## Claim kinds', '', 'How the Insights tab labels the window\'s posts (the workbook checks none of them '
            'independently):', '']
    for code, n in sorted(kinds.items(), key=lambda kv: (-kv[1], kv[0])):
        label = 'no Insights label' if code == 'none' else ' and '.join(CLAIM_LABELS.get(c, c) for c in code.split('_'))
        out.append(f'- {label} (`{code}`): {n}')
    if not dated:
        out.append('- none: no post in the window')
    # Held: partial captures in the window, never relied on.
    held = [p for p in dated if p.get('reliance') == 'partial']
    out += ['', '## Held', '', f'{len(held)} of the window\'s {len(dated)} posts are partial captures, never a pattern, a card '
            'flow, a good-news pick or a meme.' if dated else 'No post in the window.']
    if held:
        out += ['', 'By reason:'] + [f'- {r}: {n}' for r, n in sorted(Counter(held_reason(p.get('capture_status')) for p in held).items(), key=lambda kv: (-kv[1], kv[0]))]
        out += ['', 'By account:'] + [f'- {a}: {n}' for a, n in sorted(Counter(p.get('account') or 'unknown' for p in held).items(), key=lambda kv: (-kv[1], kv[0]))]
    # Themes: one read cannot see a theme's words change, so the reading says which themes draw on the window's posts.
    codes = {shortcode(p.get('url')) for p in dated} - {None}
    touched = sorted(((t.get('Theme') or t.get('theme') or 'untitled'), sum(1 for u in t.get('urls') or [] if shortcode(u) in codes))
                     for t in book.get('themes') or [])
    touched = [(name, n) for name, n in touched if n]
    out += ['', '## Themes', '', 'A change to a theme\'s wording cannot be seen from one read of the sheet. Themes whose '
            'supporting posts include the window\'s:' if touched else 'No theme cites a post from the window.', '']
    out += [f'- {name}: {n} of its posts' for name, n in sorted(touched, key=lambda x: (-x[1], x[0]))]
    tu = book.get('theme_urls') or {}
    if tu:
        out.append(f"\nTheme links: {tu.get('in_posts', 0)} of {tu.get('listed', 0)} are posts in the Posts tab; "
                   f"{len(tu.get('not_in_posts') or [])} are not.")
    # Sources overdue.
    lines = source_warnings(book.get('sources') or [], posts)
    out += ['', '## Sources', '', f'Review cadence checked as of {wk}.', ''] + ([f'- {line}' for line in lines] if lines else ['No account is past its review cadence.'])
    # The sheet's size against the route's cap.
    out += ['', '## Sheet size', '']
    if sheet_bytes is None:
        out.append('Not measured: the reading was built without the workbook\'s bytes.')
    else:
        out.append(f'{sheet_bytes:,} bytes, {sheet_bytes * 100 // SHEET_CAP_BYTES}% of the engine route\'s cap of '
                   f'{SHEET_CAP_BYTES:,}; ' + ('over' if sheet_bytes > VERCEL_RESPONSE_LIMIT_BYTES else 'under')
                   + f' Vercel\'s response limit of {VERCEL_RESPONSE_LIMIT_BYTES:,}.')
    # Dated posts in the window with no Insights row.
    missing = sorted(canonical_post_url(p.get('url')) for p in dated if not (p.get('analysis') or {}).get('insights_row'))
    out += ['', '## Insights rows missing', '',
            f'{len(missing)} of the window\'s {len(dated)} dated posts have no Insights row' + (':' if missing else '.')]
    out += ([''] if missing else []) + [f'- {u}' for u in missing[:30]]
    if len(missing) > 30:
        out.append(f'- and {len(missing) - 30} more')
    if pointers is not None:
        out += ['', '## Pointer records', '', f'{len(pointers)} new rows (retrieved after {GO_LIVE[:10]}, with an exact Published '
                f'time) go to Control Center\'s trend store as pointers under `{POINTER_COLLECTOR}`: a title, a link, two '
                'dates, the story key and enum codes, never a caption.']
    return title, '\n'.join(out).rstrip() + '\n'


def _n(n, word):
    return f'{n} {word}' + ('' if n == 1 else 's')


def reading_material(week, title, content):
    """The store body that files the reading on the coming Monday as research (POST /api/content-ideas/store?op=text).
    Its key carries the text's hash, so the same reading filed twice is one material."""
    wk = monday(week)
    digest = hashlib.sha256(content.encode('utf-8')).hexdigest()[:12]
    return {'week': wk, 'day': 'mon', 'content': content, 'title': title, 'kind': 'research', 'role': 'research',
            'by': 'content-engine inspo-weekly', 'material_key': f'inspo-weekly:{wk}:{digest}',
            'note': 'Built by scripts/post-pack/lookalike.py weekly from fixed templates, with no model call.'}


def _post_json(url, body, token, timeout=60):
    """(status, json) from a POST. Never raises for HTTP or network errors; never prints the token."""
    import urllib.error
    import urllib.request
    req = urllib.request.Request(url, data=json.dumps(body).encode('utf-8'), method='POST',
                                 headers={'Authorization': 'Bearer ' + token, 'Content-Type': 'application/json', 'Accept': 'application/json'})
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


def post_pointers(rows, token, origin=None, post=None):
    """Post the pointers to Control Center in batches. (lines, ok): counts and each refusal's reason, never a row."""
    import os
    base = (origin or os.environ.get('CONTROL_CENTER_URL') or 'https://controlcenter.krishraja.com').rstrip('/')
    send = post or _post_json
    lines, ok = [], True
    for i in range(0, len(rows), POINTER_BATCH):
        status, body = send(base + TRENDS_PATH, {'observations': rows[i:i + POINTER_BATCH]}, token)
        tally = (body or {}).get('observations') if isinstance(body, dict) else None
        if status != 200 or not isinstance(tally, dict):
            ok = False
            lines.append(f'pointers {i + 1} to {i + len(rows[i:i + POINTER_BATCH])}: Control Center answered '
                         f'{status or "nothing (unreachable)"} {str((body or {}).get("error") or "")[:80]}'.rstrip())
            continue
        refused = tally.get('refusals') or []
        counts = [tally.get(k, 0) for k in ('inserted', 'duplicate')]
        if (refused or tally.get('refused') or not all(type(n) is int and n >= 0 for n in counts)
                or sum(counts) != len(rows[i:i + POINTER_BATCH])):
            ok = False
            lines.append('Control Center did not acknowledge every pointer as inserted or already present.')
        lines.append(f"pointers {i + 1} to {i + len(rows[i:i + POINTER_BATCH])}: {tally.get('inserted', 0)} inserted, "
                     f"{tally.get('duplicate', 0)} already there, {tally.get('refused', 0)} refused")
        lines += [f"  refused row {i + int(r.get('index', 0)) + 1}: {r.get('reason')}" for r in refused[:20] if isinstance(r, dict)]
    return lines, ok


def weekly(week, sheet_file=None, since=None, write=False, call_bytes=None, post=None, store=None, token=None, summary=False, pointers_only=False, now=None):
    """(exit code, lines): builds the week's pointer records and Signals reading; prints both payloads on a dry run
    (the default), or with write posts the pointers to Control Center and files the reading. `summary` prints counts
    only (the workflow's public log)."""
    wk = monday(week)
    data = Path(sheet_file).read_bytes() if sheet_file else download(call_bytes)
    book = parse_book(data, date.fromisoformat(wk))
    rows = pointer_rows(book['posts'], wk, since)
    if pointers_only:
        now = now or datetime.now(timezone.utc)
        rows = [r for r in rows if r['raw']['reliance'] in DATED and _utc(r['published_at']) <= now
                and r['observed_on'] <= now.date().isoformat()]
        lines = [f'{len(rows)} reliable pointers eligible. The weekly reading is unchanged.']
        unmapped = sum('other' in (r['raw']['claim_kind'] or 'other').split('_') for r in rows)
        if unmapped:
            lines.append(f'::warning title=Instagram labels::{unmapped} of {len(rows)} pointers have missing or unrecognised claim labels.')
        if not write or not rows:
            return 0, lines + ['No records posted.']
        import engine
        posted, ok = post_pointers(rows, token or engine.operator_key(), post=post)
        return (0 if ok else 1), lines + posted
    title, content = weekly_reading(book, wk, len(data), rows)
    material = reading_material(wk, title, content)
    start, end = weekly_window(wk, since)
    lines = [f'inspo weekly for the week of {wk}: {len(rows)} pointer records (retrieved after {start:%Y-%m-%dT%H:%M:%SZ}, '
             f'before {end:%Y-%m-%dT%H:%M:%SZ}, each with an exact Published time); reading "{title}", {len(content)} characters']
    if not write:
        if not summary:
            lines += ['', 'POST ' + TRENDS_PATH, json.dumps({'observations': rows}, indent=1, ensure_ascii=False),
                      '', 'POST ' + STORE_PATH, json.dumps(material, indent=1, ensure_ascii=False)]
        lines.append('dry run: nothing posted or filed (pass --write to do both)')
        return 0, lines
    import engine
    key = token or engine.operator_key()
    ok = True
    if rows:
        posted, ok = post_pointers(rows, key, post=post)
        lines += posted
    else:
        lines.append('no new rows: no pointer posted')
    status, answer = (store or (lambda body: engine.call('POST', STORE_PATH, body, token=key)))(material)
    if isinstance(answer, str):
        try:
            answer = json.loads(answer or '{}')
        except ValueError:
            answer = {'error': answer[:200]}
    filed = status in (200, 201) and isinstance(answer, dict) and isinstance(answer.get('material'), dict)
    lines.append(f"reading: {'filed' if filed else 'NOT filed'} on {wk} (mon) as research"
                 + ('' if filed else f" ({status} {str((answer or {}).get('error') or '')[:80]})")
                 + (' (already on file)' if filed and answer.get('duplicate') else ''))
    return (0 if ok and filed else 1), lines


# A why_it_travels that counts accounts, pages or outlets as if they confirmed each other: one story retold is one story.
COUNTS_ACCOUNTS = re.compile(
    r'(?i)\b(?:\d+|two|three|four|five|six|seven|eight|nine|ten|several|many|multiple|lots of|dozens of|all|every|most)\s+'
    r'(?:of\s+(?:the|his)\s+)?(?:different\s+|separate\s+|independent\s+)?(?:accounts?|pages|profiles|outlets|creators|sources)\b'
    r'|\b(?:across|by)\s+(?:\d+|several|many|multiple|all)\s+(?:accounts?|pages|profiles|outlets)\b'
    r'|\bevery\s+account\b')


def check_lookalike(look, given):
    """Problems with a lookalike.json against its lookalike-input.json; [] when it is ready."""
    out = []
    urls = {idea_checks.canon_url(p.get('url')) for p in (given or {}).get('posts') or [] if isinstance(p, dict)}
    urls.discard(None)
    by_url = {idea_checks.canon_url(p.get('url')): p for p in (given or {}).get('posts') or [] if isinstance(p, dict)}
    pats = (look or {}).get('patterns')
    if not isinstance(pats, list) or not PATTERNS_MIN <= len(pats) <= PATTERNS_MAX:
        out.append(f'patterns: {PATTERNS_MIN} to {PATTERNS_MAX} of them ({len(pats) if isinstance(pats, list) else "none"} given)')
        pats = pats if isinstance(pats, list) else []
    seen = set()
    for n, p in enumerate(pats, 1):
        if not isinstance(p, dict):
            out.append(f'pattern {n}: an object')
            continue
        pid = str(p.get('id') or '').strip()
        label = pid or f'pattern {n}'
        if not pid or pid in seen:
            out.append(f'{label}: a short id of its own')
        seen.add(pid)
        for field in ('pattern', 'why_it_travels'):
            if len(str(p.get(field) or '').strip()) < 10:
                out.append(f'{label}: {field}, in a plain sentence')
        if COUNTS_ACCOUNTS.search(str(p.get('why_it_travels') or '')):
            out.append(f'{label}: why_it_travels counts accounts as corroboration; many accounts retelling one story are one story, '
                       'not confirmations of it: say why it travels from what the posts do')
        if p.get('aim') not in AIMS:
            out.append(f'{label}: aim is one of {", ".join(AIMS)}')
        ex = p.get('examples') if isinstance(p.get('examples'), list) else []
        if not ex:
            out.append(f'{label}: examples, the post URLs from the input it is drawn from')
        for u in ex:
            if idea_checks.canon_url(u) not in urls:
                out.append(f'{label}: example {u} is not a post in lookalike-input.json; use only the posts it holds')
        posts = [by_url[idea_checks.canon_url(u)] for u in ex if idea_checks.canon_url(u) in by_url]
        stories = {q.get('story_id') for q in posts}
        if posts and None not in stories and len(stories) == 1:
            out.append(f'{label}: its examples are all one story ({next(iter(stories))}); a pattern is drawn from at least two '
                       'stories, and posts retelling one event are one story')
        briefs = p.get('search_briefs') if isinstance(p.get('search_briefs'), list) else []
        if not [b for b in briefs if isinstance(b, str) and len(b.strip()) >= 10]:
            out.append(f'{label}: search_briefs, what to search the web for this week')
        # A pattern drawn from carousels says how their story moves from card to card (Krish, 2026-11-16: "Look at it
        # for the way the narrative goes from card to card"): the job each card does, in order, read from their slides.
        # Only a real carousel whose slides were captured in full can give one.
        readable = any(card_flow_ready(q) for q in posts)
        flow = p.get('card_flow') if isinstance(p.get('card_flow'), list) else []
        steps = [s for s in flow if isinstance(s, str) and len(s.strip()) >= 4]
        if readable and not CARD_FLOW_MIN <= len(steps) <= CARD_FLOW_MAX:
            out.append(f'{label}: card_flow, the job each card does in order ({CARD_FLOW_MIN} to {CARD_FLOW_MAX} short steps, '
                       'read from the example carousels\' slides), since its examples are carousels')
        elif steps and not readable and posts and all('reliance' in q for q in posts):
            out.append(f'{label}: card_flow has no carousel among its examples whose slides were captured in full to read it from; '
                       'draw it from one, or leave card_flow out')
    about = str((look or {}).get('_about') or '')
    for w in (given or {}).get('warnings') or []:
        if w not in about:
            out.append(f'_about does not carry the warning, word for word: {w}')
    return out


def check(week, plans=None):
    wk = monday(week)
    folder = Path(plans or ROOT / 'docs' / 'plans') / f'{wk}-week'
    try:
        given = json.loads((folder / 'lookalike-input.json').read_text(encoding='utf-8'))
    except (OSError, ValueError) as error:
        return [f'no lookalike-input.json ({error}); run lookalike.py prepare first']
    try:
        look = json.loads((folder / 'lookalike.json').read_text(encoding='utf-8'))
    except (OSError, ValueError) as error:
        return [f'no lookalike.json ({error}); write the patterns first']
    return check_lookalike(look, given)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    sub = ap.add_subparsers(dest='cmd', required=True)
    p = sub.add_parser('prepare', help='read the sheet (through the engine) into docs/plans/<Monday>-week/lookalike-input.json')
    p.add_argument('week', help='the Monday the week starts on, YYYY-MM-DD')
    p.add_argument('--file', help='read this workbook instead of downloading it (offline)')
    p.add_argument('--today', help='YYYY-MM-DD, for how fresh the sheet is (default: today, UTC)')
    c = sub.add_parser('check', help='check docs/plans/<Monday>-week/lookalike.json against its input')
    c.add_argument('week', help='the Monday the week starts on, YYYY-MM-DD')
    g = sub.add_parser('goodnews', help="read the sheet's newest posts into docs/plans/<Monday>-week/goodnews-input.json for the Saturday good news")
    g.add_argument('week', help='the Monday the week starts on, YYYY-MM-DD')
    g.add_argument('--file', help='read this workbook instead of downloading it (offline)')
    g.add_argument('--today', help='YYYY-MM-DD, for how fresh the sheet is (default: today, UTC)')
    w = sub.add_parser('weekly', help="the weekly inspo job: pointer records of the sheet's new rows for Control Center, and "
                       "the week's Signals reading filed as research on the Monday (a dry run unless --write)")
    w.add_argument('week', nargs='?', help='the Monday the reading is filed on, YYYY-MM-DD (default: the coming Monday, UTC)')
    w.add_argument('--file', help='read this workbook instead of downloading it (offline)')
    w.add_argument('--since', help=f'YYYY-MM-DD: pointers for rows retrieved from this day (default: {WEEKLY_LOOKBACK_DAYS} days '
                   f'before the Monday; never before {GO_LIVE})')
    w.add_argument('--write', action='store_true', help='post the pointers and file the reading (default: a dry run that prints both)')
    w.add_argument('--dry-run', action='store_true', help='print both payloads and write nothing (the default)')
    w.add_argument('--pointers-only', action='store_true', help='sync reliable pointers only, without filing a weekly reading')
    w.add_argument('--summary', action='store_true', help='print counts only, never a payload (for a public log)')
    args = ap.parse_args(argv)
    try:
        if args.cmd == 'weekly':
            if args.write and args.dry_run:
                raise LookalikeError('--write and --dry-run together: choose one')
            today = datetime.now(timezone.utc).date()
            week = args.week or (today + timedelta(days=(7 - today.weekday()) % 7 or 7)).isoformat()
            code, lines = weekly(week, sheet_file=args.file, since=args.since, write=args.write, summary=args.summary, pointers_only=args.pointers_only)
            print('\n'.join(lines))
            return code
        if args.cmd == 'goodnews':
            today = date.fromisoformat(args.today) if args.today else None
            path, lines = goodnews_input(args.week, today=today, sheet_file=args.file)
            print('\n'.join(lines))
            print(f'wrote {path.relative_to(ROOT) if path.is_relative_to(ROOT) else path}')
            return 0
        if args.cmd == 'prepare':
            today = date.fromisoformat(args.today) if args.today else None
            path, lines = prepare(args.week, today=today, sheet_file=args.file)
            print('\n'.join(lines))
            print(f'wrote {path.relative_to(ROOT) if path.is_relative_to(ROOT) else path}')
            return 0
        problems = check(args.week)
    except (LookalikeError, ValueError) as error:
        print(f'lookalike {args.cmd}: {error}', file=sys.stderr)
        return 1
    except Exception as error:  # the weekly write's engine errors (no key, unreachable) are one line, never a traceback
        if args.cmd != 'weekly':
            raise
        print(f'lookalike weekly: {type(error).__name__}: {error}', file=sys.stderr)
        return 1
    print('lookalike check: ' + ('NOT READY:\n  ' + '\n  '.join(problems) if problems else 'every pattern is drawn from posts in the input, with its aim and what to search for'))
    return 1 if problems else 0


if __name__ == '__main__':
    raise SystemExit(main())
