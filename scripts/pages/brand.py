"""brand: the makeyourmindup look, shared by scripts/pages and scripts/channel-kit.

Everything here is read from a source that already exists, so nothing is
copied into this folder that could drift:

  * Colours, each subchannel's day, its sticker and the ladder's kickers come from
    the house style in `config/studio.json` (the same values the Studio renders
    with). When the schedule changes, that file changes, and every page,
    banner and pill follows.
  * The four faces (Anton, Archivo, Fraunces italic, DM Mono) come from
    the repository's own pinned font packages in `node_modules/@fontsource*`,
    installed by `npm ci`. They are the same files, byte for byte, that the
    first hand-built pages used (fetched then from Google Fonts).
  * The logo images come from the live cover site, makeyourmindup.ai/brand/,
    and are cached in `.cache/makeyourmindup/` (git-ignored). Image files are
    never committed (scripts/check-no-secrets.ts).

It also starts the browser the tools use for screenshots and the clipboard
check (Playwright for Python).
"""
import base64
import io
import json
import mimetypes
import os
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CACHE = ROOT / '.cache' / 'makeyourmindup'
SITE_URL = 'https://www.makeyourmindup.ai'
SUBSTACK = 'https://mindmakerlive.substack.com'
# No page reads this (house rule NO_NAME; Krish, 2026-10-28: "no content refers
# to Krish, ever"). Only the retiring tall-cut name strap still does
# (scripts/quick-edit/kit.py page_strap); delete this with the strap.
AUTHOR = 'Krish Raja'

# The v5 marks, from this repository (Krish locked v5 on 2026-11-25). The cover site stopped serving the old
# /brand/*.png files with v5, so they are never fetched again.
V5 = ROOT / 'assets' / 'brand' / 'makeyourmindup' / 'v5'
LOCAL = {
    'masthead': V5 / 'oneline.svg',
    'mark': V5 / 'd-face-off.svg',
    'wordmark': V5 / 'v4.svg',
}

# The live cover site serves these. `max_width` is the size inlined into a page.
REMOTE = {
    'masthead': (None, 1600),
    'mark': (None, 400),
    'wordmark': (None, 1400),
    'krish': ('/editor-closer-look.jpg', 160),
    'krish-pointing': ('/editor-pointing.jpg', 160),
    'krish-this-guy': ('/editor-this-guy.jpg', 160),
}

# Krish's photo on covers and thumbnails turns over by publishing day (Monday, Wednesday, Friday), so no two
# posts in a row share one. Krish, 2026-10-14: "We also need to rotate this picture, as I think it's going to be
# intensely annoying if my Substack page is just full of hundreds of these pictures", then "Here are two other
# photos you can use for the next two before you can use the current one again". Friday 16 October takes the
# first; add a photo to the cover site (makeyourmindup/apps/cover/public) and to REMOTE, then to this order.
PORTRAITS = ['krish-pointing', 'krish-this-guy', 'krish']
PORTRAITS_FROM = '2026-10-16'
PUBLISHING_DAYS = (0, 2, 4)


def portrait_for(date):
    """The photo for a post published on this date (YYYY-MM-DD): the next in PORTRAITS for each publishing day
    since PORTRAITS_FROM. A post with no date, or before it, keeps the original photo."""
    import datetime as dt
    try:
        day = dt.date.fromisoformat(str(date)[:10])
    except ValueError:
        return 'krish'
    start = dt.date.fromisoformat(PORTRAITS_FROM)
    if day < start:
        return 'krish'
    slots = sum(1 for n in range((day - start).days) if (start + dt.timedelta(days=n)).weekday() in PUBLISHING_DAYS)
    return PORTRAITS[slots % len(PORTRAITS)]
REFRESH_DAYS = 7

WEEK = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']

# A subchannel's colour belongs to its one weekly piece, never to a day (Ruling, Krish, 2026-11-04: "Post random
# memes on a Monday but that doesn't mean it's Monday's colour and brand ... There is only one "follow the money"
# piece, one "mind the gap" piece, and one "mind the gap" piece every week. Other stuff can be fluid, maybe
# changeable." and "I should be allowed to post random stuff on any day but it doesn't take on the brand colours of
# Follow the Money, Mind the Gap, or Under the Hood. Which are only once a week, omni-channel, and a completely
# different distribution format"). The weekly piece is the one published on its subchannel's own day
# (config/studio.json). An asset made from that piece on another day wears it too only when its facts say so
# ("carries": the series piece's id), as the Character.AI carousel carries Monday's piece (Krish, 2026-11-04: "the
# character.ai carousel is going to be under Monday's "Follow the Money" banner"). Anything else, on any day, wears no
# subchannel's colour or name.


def series_look(house_style, subchannel, date=None, carries=None):
    """What an asset wears: {'series', 'owner', 'colour', 'day', 'carries'}. The subchannel's weekly piece
    (published on its own day, or undated), or an asset that carries it, wears its colour and name; anything else
    is neutral: the house cream and no owner."""
    import datetime as dt
    ch = channel(house_style, subchannel)
    day = ch['day']
    if date:
        try:
            day = WEEK[dt.date.fromisoformat(str(date)[:10]).weekday()]
        except ValueError:
            fail(f'the publishing date {date!r} is not YYYY-MM-DD, so the asset cannot be told from its series piece')
    if carries is not None and not (isinstance(carries, str) and carries.strip()):
        fail('"carries" names the weekly series piece this asset is made from, by its piece id')
    if day == ch['day'] or carries:
        return {'series': True, 'owner': ch['name'], 'colour': ch['accent'], 'day': day, 'carries': carries or None}
    return {'series': False, 'owner': None, 'colour': house_style['tokens']['cream'], 'day': day, 'carries': None}


def series_colours(house_style):
    """Every subchannel's colour, upper case: what an asset outside a weekly series piece must never wear."""
    return {c['accent'].upper() for c in house_style['channels']}


def lean(base, colour, amount):
    """`base` (#RRGGBB) leaned toward `colour` by `amount` (0 to 1), as #RRGGBB."""
    a, b = base.lstrip('#'), colour.lstrip('#')
    mixed = (round(int(a[i:i + 2], 16) * (1 - amount) + int(b[i:i + 2], 16) * amount) for i in (0, 2, 4))
    return '#' + ''.join(f'{v:02X}' for v in mixed)
MIME = {'.png': 'image/png', '.jpg': 'image/jpeg', '.jpeg': 'image/jpeg', '.webp': 'image/webp',
        '.gif': 'image/gif', '.svg': 'image/svg+xml'}

# A Windows console reached through a pipe (Codex reads the output that way)
# may not take every character a sentence holds; print a stand-in rather than stop.
for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(errors='replace')
    except (AttributeError, ValueError):
        pass


def fail(msg):
    sys.exit(f'error: {msg}')


# ---------------------------------------------------------------- house style

def house():
    """The publication's house style from config/studio.json: tokens, the page
    copy (the ladder's kickers), and the three subchannels in the order of the week."""
    cfg = json.loads((ROOT / 'config' / 'studio.json').read_text(encoding='utf-8'))
    themes = [t for t in cfg.get('brand_themes', []) if t['theme_id'] == cfg['default_brand_theme']]
    if not themes:
        fail('config/studio.json has no brand theme with publication.house_style')
    style = themes[0]['publication']['house_style']
    channels = []
    for sid, ch in style['channels'].items():
        series = cfg['series'][sid]
        day = ch['day'].rstrip('s')  # "Mondays" -> "Monday"
        if day not in WEEK:
            fail(f'config/studio.json: {sid} has a day this tool cannot read: {ch["day"]!r}')
        channels.append({
            'id': sid,
            'name': series['public_name'],
            'accent': style['tokens']['cream'],
            'day': day,
            'days': ch['day'],
            'short': day[:3],
            'sticker': ch.get('sticker', ''),
            'question': ch.get('question', ''),
        })
    channels.sort(key=lambda c: WEEK.index(c['day']))
    return {'tokens': style['tokens'], 'copy': style.get('copy', {}), 'channels': channels}


def channel(house_style, slug):
    """A subchannel by id (follow_the_money) or by name (follow.the.money)."""
    key = slug.strip().lower().replace('.', '_')
    for c in house_style['channels']:
        if c['id'] == key:
            return c
    fail(f'unknown subchannel {slug!r}; one of: ' + ', '.join(c['name'] for c in house_style['channels']))


def day_list(house_style, short=False):
    """'Mon · Wed · Fri', or 'Monday, Wednesday and Friday'."""
    days = [c['short'] if short else c['day'] for c in house_style['channels']]
    if short:
        return ' · '.join(days)
    return ', '.join(days[:-1]) + ' and ' + days[-1] if len(days) > 1 else days[0]


# ---------------------------------------------------------------- fonts

FONT_FILES = [
    # (family, style, weight range, file under node_modules)
    ('Anton', 'normal', '400', '@fontsource/anton/files/anton-latin-400-normal.woff2'),
    ('Archivo', 'normal', '100 900', '@fontsource-variable/archivo/files/archivo-latin-wght-normal.woff2'),
    ('Fraunces', 'italic', '100 900', '@fontsource-variable/fraunces/files/fraunces-latin-opsz-italic.woff2'),
    ('DM Mono', 'normal', '400', 'assets/fonts/makeyourmindup/DMMono-Regular.ttf'),
    ('DM Mono', 'normal', '500', 'assets/fonts/makeyourmindup/DMMono-Medium.ttf'),
]
SERIF_FILE = ('Fraunces', 'normal', '100 900', 'assets/fonts/makeyourmindup/Fraunces-Upright-Variable.ttf')
LATIN = ('U+0000-00FF, U+0131, U+0152-0153, U+02BB-02BC, U+02C6, U+02DA, U+02DC, U+0304, U+0308, U+0329, '
         'U+2000-206F, U+20AC, U+2122, U+2191, U+2193, U+2212, U+2215, U+FEFF, U+FFFD')


def font_css(extra=()):
    """@font-face rules with every face inlined, so a page needs no network."""
    out = []
    for family, style, weight, rel in [*FONT_FILES, *extra]:
        path = ROOT / rel if rel.startswith('assets/') else ROOT / 'node_modules' / rel
        fmt, mime = ('truetype', 'ttf') if path.suffix == '.ttf' else ('woff2', 'woff2')
        if not path.exists():
            fail(f'font file missing: node_modules/{rel}. Run `npm ci` in the repository first.')
        data = base64.b64encode(path.read_bytes()).decode()
        out.append(f"@font-face {{ font-family: '{family}'; font-style: {style}; font-weight: {weight}; font-display: block; "
                   f"src: url(data:font/{mime};base64,{data}) format('{fmt}'); unicode-range: {LATIN}; }}")
    return '\n'.join(out)


# ---------------------------------------------------------------- images

def fetch(name, refresh=False):
    """A brand image from the live cover site, through the local cache. Fresh
    copies are fetched once a week; if the site cannot be reached, the cached
    copy is used and the tool says so. The v5 marks are this repository's own files (LOCAL)."""
    if name in LOCAL:
        return LOCAL[name]
    rel, _ = REMOTE[name]
    CACHE.mkdir(parents=True, exist_ok=True)
    path = CACHE / Path(rel).name
    fresh = path.exists() and time.time() - path.stat().st_mtime < REFRESH_DAYS * 86400
    if fresh and not refresh:
        return path
    try:
        req = urllib.request.Request(SITE_URL + rel, headers={'User-Agent': 'makeyourmindup-pages/1'})
        with urllib.request.urlopen(req, timeout=30) as r:
            body = r.read()
        if not (body.startswith(b'\x89PNG') or body.startswith(b'\xff\xd8')):
            raise ValueError('the reply was not an image')
        path.write_bytes(body)
    except Exception as e:  # noqa: BLE001
        if path.exists():
            print(f'note: could not refresh {SITE_URL + rel} ({e}); using the cached copy', file=sys.stderr)
        else:
            fail(f'could not fetch {SITE_URL + rel} ({e}), and there is no cached copy in {CACHE}')
    return path


def data_uri(path, max_width=None):
    """A file as a data: URI. With Pillow installed, an image wider than
    `max_width` is scaled down first (photos as JPEG, the rest as PNG)."""
    path = Path(path)
    if not path.exists():
        fail(f'image not found: {path}')
    mime = MIME.get(path.suffix.lower()) or mimetypes.guess_type(path.name)[0] or 'application/octet-stream'
    body = path.read_bytes()
    if max_width and mime in ('image/png', 'image/jpeg', 'image/webp'):
        try:
            from PIL import Image
        except ImportError:
            Image = None
        if Image:
            im = Image.open(io.BytesIO(body))
            if im.width > max_width:
                im = im.resize((max_width, round(im.height * max_width / im.width)), Image.LANCZOS)
                buf = io.BytesIO()
                if mime == 'image/jpeg':
                    im.convert('RGB').save(buf, 'JPEG', quality=86, optimize=True)
                else:
                    im.save(buf, 'PNG', optimize=True)
                    mime = 'image/png'
                body = buf.getvalue()
    return f'data:{mime};base64,' + base64.b64encode(body).decode()


def brand_uri(name, refresh=False, full=False):
    """A brand image, inlined. `full` keeps the original size (for renders)."""
    return data_uri(fetch(name, refresh), None if full else REMOTE[name][1])


# ---------------------------------------------------------------- browser

def browser(playwright):
    """Start Chromium through Playwright for Python. MYMU_BROWSER may name a
    browser to use instead: a path to chrome or msedge, or the word `msedge`
    or `chrome` for the installed one (Edge is on every Windows machine)."""
    want = os.environ.get('MYMU_BROWSER', '').strip()
    if want in ('msedge', 'chrome'):
        return playwright.chromium.launch(channel=want)
    if want:
        return playwright.chromium.launch(executable_path=want)
    try:
        return playwright.chromium.launch()
    except Exception as first:  # noqa: BLE001
        for ch in ('msedge', 'chrome'):
            try:
                return playwright.chromium.launch(channel=ch)
            except Exception:  # noqa: BLE001
                pass
        fail(f'no browser to drive ({first}). Run `python -m playwright install chromium`, '
             'or set MYMU_BROWSER=msedge to use Microsoft Edge.')


def playwright():
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        fail('this step needs Playwright for Python: `pip install playwright`, then `python -m playwright install chromium`.')
    return sync_playwright()
