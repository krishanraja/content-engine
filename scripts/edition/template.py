"""The weekly edition's preview in the News Bill look (Ruling, Krish, 2026-12-25: "The rest you can upgrade", approved
from the rendered picture email-weekly-edition). edition.py render() draws it for an edition dated from
28 December 2026, when the look became the default (config/look.json, docs/ve/cards/library/NEWS-BILL.md). The day colours
are the picture's: Monday butter, Wednesday lilac, Friday coral. config/brand-palette.json's order for a climb is a video's.

This is the page he approves from, never the email. Substack takes no pasted HTML and sets the email in its own type, so
readers get these words, links and pictures plainer than they look here, and the page says so above the edition.

What it keeps, the same as the plain preview:
- Every word is the package's own, or one render() already prints (the section heads, the link words, the counts line).
- Real text throughout: a headline is a heading in Anton, never a picture of one. Capitals are the stylesheet's.
- Tables with inline styles and a bgcolor on every cell, as an email is built; no script, no background picture.
Standard library only: the Friday run draws it.
"""
from __future__ import annotations

import base64
import datetime as dt
import html
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'scripts' / 'covers'))
import bill_letters  # noqa: E402
FONTS = ROOT / 'assets' / 'fonts' / 'makeyourmindup'
MARK = ROOT / 'assets' / 'brand' / 'makeyourmindup' / 'v5' / 'oneline.svg'
PALETTE = ROOT / 'config' / 'brand-palette.json'
WEEKDAYS = {'mon': 'Monday', 'tue': 'Tuesday', 'wed': 'Wednesday', 'thu': 'Thursday', 'fri': 'Friday', 'sat': 'Saturday', 'sun': 'Sunday'}
SLAB = "'Epunda Slab',Rockwell,'Courier New',serif"
BILL = "Anton,Impact,'Arial Narrow Bold',sans-serif"
WIDTH, PAD, LABEL = 600, 32, 118
PHONE_LABEL = 104   # the left column on a phone, its 16 px gap included
COVER = (WIDTH - 2 * PAD) / 944 * 1200 / WIDTH   # a cover's width over the column's: its words then span the page's measure
MEASURE = WIDTH - 2 * PAD
# Anton's advance widths for the capitals, figures and points a title uses, in thousandths of its size, read from
# assets/fonts/makeyourmindup/Anton-Regular.ttf: the renderer's own table (apps/renderer/src/house/metrics.ts anton), which
# tests/edition_look_test.py compares it with.
ADVANCE = dict(zip(' !"#$%&\'()*+,-./0123456789:;<=>?@ABCDEFGHIJKLMNOPQRSTUVWXYZ', (
    234, 229, 429, 546, 462, 1057, 520, 214, 291, 291, 452, 355, 236, 311, 229, 405, 494, 331, 494, 494, 494, 494, 494, 494,
    494, 494, 242, 245, 321, 311, 321, 492, 864, 485, 479, 474, 493, 412, 399, 485, 499, 227, 466, 472, 397, 746, 498, 486,
    472, 494, 477, 461, 396, 474, 469, 712, 484, 446, 410)))
# Words a line should not end on: the next line needs them.
HANGING = {'a', 'an', 'the', 'of', 'to', 'and', 'or', 'in', 'on', 'by', 'for', 'with', 'at', 'is', 'are', 'were', 'was', 'no.'}


def palette() -> dict:
    v5 = json.loads(PALETTE.read_text(encoding='utf-8'))['colour']['v5']
    coral, butter, lilac = v5['climb'][:3]
    return {'ink': v5['ink'], 'cream': v5['cream'], 'mint': v5['mint'], 'mon': butter, 'wed': lilac, 'fri': coral}


def _data(path: Path, kind: str) -> str:
    return f'data:{kind};base64,' + base64.b64encode(path.read_bytes()).decode('ascii')


def mark() -> str:
    """The locked one-line mark exactly as it is, cream and mint. It stands on ink, as on the look's covers."""
    return _data(MARK, 'image/svg+xml')


class Unset(ValueError):
    """Words this page cannot set in its own two faces, or at a size a reader can take in."""


def typeset(text, face='Epunda Slab') -> str:
    """Escaped words with printer's quotes and apostrophes. No other character changes, and one the page's own face lacks is
    refused: a mail program would borrow it from any face it has."""
    lacks = bill_letters.refusal(text or '', 'the edition', face, email=True)
    if lacks:
        raise Unset(lacks)
    out, before = [], ' '
    for i, c in enumerate(str(text or '')):
        if c in '"\'':
            opens = before in ' ([\n\u201c\u2018' and not (c == "'" and str(text)[i + 1:i + 3].isdigit())
            c = {'"': '\u201c' if opens else '\u201d', "'": '\u2018' if opens else '\u2019'}[c]
        out.append(c)
        before = c
    return html.escape(''.join(out))


def width(words: str) -> float:
    return sum(ADVANCE.get(c, 494) for c in words.upper()) / 1000


LEAST = 32   # px of a headline's type on the 600 page, 21 on a 390 phone: smaller, it no longer leads the words under it


def bill(title: str, most: int = 74, measure: int = MEASURE, lines: int = 3) -> tuple[int, list[str]]:
    """(size, lines): the largest size, `most` at the top, at which the title sets in `lines` lines or fewer, broken so
    the lines are even and none ends on a word the next one needs. A very long title takes a fourth line."""
    words = str(title).split()
    best = None
    for count in range(1, min(lines, len(words)) + 1):
        for cut in _cuts(len(words), count):
            rows = [' '.join(words[a:b]) for a, b in zip(cut, cut[1:])]
            widest = max(width(r) for r in rows)
            size = min(most, int(measure / widest))
            even = min(width(r) for r in rows) / widest
            hang = sum(r.split()[-1].casefold() in HANGING for r in rows[:-1])
            stray = count > 1 and len(rows[-1].split()) == 1
            score = size / most + .35 * even - .12 * hang - .3 * stray - .03 * count
            if best is None or score > best[0]:
                best = (score, size, rows)
    if best and best[1] < 40 and lines < 5:
        return bill(title, most, measure, lines + 1)
    return (best[1], best[2]) if best else (most, [])


# Words that turn a headline into a question or join it up: two headlines that differ only in these say the same thing.
JOINING = {'a', 'an', 'the', 'is', 'are', 'was', 'were', 'do', 'does', 'did', 'has', 'have', 'why', 'how', 'and', 'of', 'to', 'in', 'on', 'it', 'its'}


def carried(title, picture) -> bool:
    """Whether a cover already says the piece's title: its alt text states the headline drawn on it, in the title's own
    words or in the same telling words asked the other way round ("Why is X eating Y?" and "X is eating Y")."""
    def plain(text):
        return ' '.join(re.findall(r"[a-z0-9]+(?:[.'][a-z0-9]+)*", str(text or '').casefold().replace('\u2019', "'")))
    said = plain(title)
    if not said or not isinstance(picture, dict):
        return False
    alt = plain(picture.get('alt'))
    telling = [word for word in said.split() if word not in JOINING]
    return f' {said} ' in f' {alt} ' or len(telling) >= 4 and set(telling) <= set(alt.split())


def _cuts(n: int, count: int, start: int = 0):
    if count == 1:
        yield [start, n]
        return
    for at in range(start + 1, n - count + 2):
        for rest in _cuts(n, count - 1, at):
            yield [start, *rest]


def weekly_edition(pkg: dict, cfg: dict) -> str:
    c, heads = palette(), cfg['section_heads']
    save_word = html.escape((cfg.get('save_links') or {}).get('word', 'Save'))
    by_kind: dict = {}
    for s in pkg.get('sections') or []:
        by_kind.setdefault(s.get('kind'), []).append(s)
    e, q = html.escape, '"'

    def link(url, words, weight=700, size=17, colour=c['ink']):
        address = str(url or '')
        if not address.startswith(('https://', 'http://')):
            return ''
        return (f'<a href="{e(address)}" style="color:{colour};font-weight:{weight};font-size:{size}px;text-decoration:underline;'
                f'text-decoration-thickness:2px;text-underline-offset:4px">{words}</a>')

    def cell(body, ground, pad, extra='', cls=''):
        return (f'<td{f" class={q}{cls}{q}" if cls else ""} bgcolor="{ground}" style="background-color:{ground};color:{c["ink"]};'
                f'padding:{pad};font-family:{SLAB};{extra}" valign="top">{body}</td>')

    def band(body, ground, pad=f'30px {PAD}px'):
        return f'<tr>{cell(body, ground, pad, cls="pad")}</tr>'

    def pair(left, right, top=14):
        return ('<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="border-collapse:collapse"><tr>'
                f'<td class="lab" width="{LABEL}" valign="top" style="width:{LABEL}px;padding:{top}px 14px 0 0;font-family:{SLAB};font-size:17px;line-height:1.35">{left}</td>'
                f'<td valign="top" style="padding-top:{top}px;font-family:{SLAB};font-size:19px;line-height:1.42">{right}</td></tr></table>')

    def title(words, tag, ident, most=74):
        size, rows = bill(words, most)
        if size < LEAST:
            longest = max(str(words).split(), key=width)
            raise Unset(f'the headline "{words}" would stand at {size} px, under {LEAST}: ' + (f'"{longest}" is too long for the column. Use a shorter word'
                        if MEASURE / width(longest) < LEAST else 'write it shorter'))
        # Sized for the 600 column, and in proportion on a phone, so the breaks chosen here hold at every width.
        spans = ''.join(f'<span style="display:block;white-space:nowrap">{typeset(r, "Anton")}</span>\n' for r in rows)
        return (f'<{tag}{f" id={q}{ident}{q}" if ident else ""} class="an" style="margin:0;font-family:{BILL};font-weight:400;'
                f'font-size:{size}px;font-size:min({size}px,calc((100vw - 40px) * {size / MEASURE:.4f}));line-height:1.08;text-transform:uppercase">{spans}</{tag}>')

    def picture(p, ground):
        if not (isinstance(p, dict) and str(p.get('url', '')).startswith(('https://', 'http://', 'data:image/'))):
            return ''
        return (f'<img src="{e(p["url"])}" alt="{e(p.get("alt", ""))}" width="{MEASURE}" style="display:block;width:100%;max-width:{MEASURE}px;'
                f'height:auto;margin:22px 0 0;border:0;background:{ground};font-size:15px;line-height:1.35">')

    # A cover holds its words inside the middle 944 px of its 1200 (Substack's 3:2 crop, x 128 to 1072). Drawn across the
    # whole column at COVER of its width, with the rest let run off both sides, those words start on the page's own edge.
    def cover(p):
        if not picture(p, ''):
            return ''
        # A rule over it, so a cover that opens on a quote reads as a picture and not as stray text. Under the picture lie
        # the words that describe it, on the page's own margins: they show only where the picture does not load, because
        # the browser's own copy of them would start off the page's left edge with the picture.
        said = e(p.get('alt', ''))
        return (f'<div style="overflow:hidden;position:relative;border-top:2px solid {c["ink"]}">'
                f'<div class="pad" aria-hidden="true" style="position:absolute;top:0;left:0;right:0;padding:22px {PAD}px 0;font-size:15px;line-height:1.35">{said}</div>'
                f'<img src="{e(p["url"])}" alt="{said}" width="{round(WIDTH * COVER)}" style="display:block;position:relative;width:{COVER * 100:.2f}%;max-width:none;'
                f'height:auto;aspect-ratio:40/21;margin:0 0 0 {(1 - COVER) * 50:.2f}%;border:0;color:transparent;font-size:15px;line-height:1.35"></div>')

    small = 'margin:0;font-size:24px;line-height:1.2;font-weight:700;letter-spacing:-.01em'
    para = 'margin:0 0 14px;font-size:18px;line-height:1.5'
    rows: list[str] = []
    fitted: set[int] = set()   # the sizes the week's figures take on a phone

    date = _long_date(pkg.get('edition_date'))
    subject = str(pkg.get('subject', ''))
    size = 43 if len(subject) <= 50 else 36
    top = ('<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="border-collapse:collapse"><tr>'
            f'<td class="mk" valign="middle"><img src="{mark()}" width="250" alt="Make Your Mind Up" style="display:block;width:250px;height:auto;margin-left:-1px;border:0"></td>'
            f'<td class="date" align="right" valign="middle" style="font-family:{SLAB};font-size:15px;line-height:1.3;color:{c["cream"]}">{e(date)}</td></tr></table>')
    head = (f'<h1 class="lead" style="margin:0;font-family:{SLAB};font-size:{size}px;line-height:1.06;letter-spacing:-.01em;font-weight:620">{typeset(subject)}</h1>')
    for s in by_kind.get('opener', []):
        head += f'<p style="margin:18px 0 0;font-size:18px;line-height:1.5">{typeset(s.get("text", ""))}</p>'
    contents = by_kind.get('contents', [])
    rows.append(band(top, c['ink'], f'22px {PAD}px'))
    rows.append(band(head, c['mint'], f'28px {PAD}px {30 if not contents else 28}px'))

    pieces = by_kind.get('piece', [])
    days = {str(s.get('day')) for s in pieces}
    for s in contents:
        lines = [str(line) for line in s.get('lines') or []]
        body = []
        named = []
        for line in lines:
            day, _, rest = line.partition(': ')
            key = next((k for k, name in WEEKDAYS.items() if name == day and k in days), None)
            named.append((key, day if rest and (key or len(day) < 9) else '', rest if rest and (key or len(day) < 9) else line))
        coloured = any(key for key, _, _ in named)
        if not coloured:   # no line opens on a day, so there is no left column: every line stays whole
            named = [(None, '', line) for line in lines]
        rows.append(f'<tr>{cell(f"<h2 id={q}contents{q} style={q}{small}{q}>{typeset(heads["contents"])}</h2>", c["cream"], f"22px {PAD}px 12px", cls="pad")}</tr>')
        for i, (key, label, said) in enumerate(named):
            ground = c.get(key, c['cream']) if key else c['cream']
            last = i == len(named) - 1
            pads = '9px 0 10px' if key else f'{12 if i and named[i - 1][0] else 7}px 0 {18 if last else 8}px'
            top, _, foot = pads.split()
            left = (f'<td class="lab first" width="{LABEL}" valign="top" bgcolor="{ground}" style="width:{LABEL}px;background-color:{ground};'
                    f'padding:{top} 10px {foot} {PAD}px;font-family:{SLAB};font-size:17px;line-height:1.41">{typeset(label)}</td>' if coloured else '')
            body.append(f'<tr>{left}<td class="{"end" if coloured else "pad"}" valign="top" bgcolor="{ground}" style="background-color:{ground};padding:{top} {PAD}px {foot} '
                        f'{0 if coloured else PAD}px;font-family:{SLAB};font-size:20px;line-height:1.2;letter-spacing:-.01em">{typeset(said[:1].upper() + said[1:] if label else said)}</td></tr>')
        rows.append('<tr><td><table role="list" width="100%" cellpadding="0" cellspacing="0" style="border-collapse:collapse">' + ''.join(body) + '</table></td></tr>')

    for s in by_kind.get('thread', []):
        paras = [str(p) for p in s.get('paragraphs') or []]
        fig = picture(s.get('figure'), c['cream'])
        body = title(s.get('question', ''), 'h2', 'thread', 63) + '<div style="height:16px;line-height:16px">&nbsp;</div>'
        for k, words in enumerate(paras):
            body += f'<p style="{para}">{typeset(words)}</p>'
            if k == 1 and fig:
                body += f'<div style="margin:-8px 0 20px">{fig}</div>'
                fig = ''
        rows.append(band(body + fig, c['cream'], f'30px {PAD}px 18px'))

    if pieces and heads.get('pieces'):
        rows.append(f'<tr>{cell(f"<h2 id={q}pieces{q} style={q}{small}{q}>{typeset(heads["pieces"])}</h2>", c["cream"], f"16px {PAD}px 18px", cls="pad")}</tr>')
    for s in pieces:
        day = str(s.get('day'))
        ground = c.get(day, c['cream']) if day in ('mon', 'wed', 'fri') else c['cream']
        name, _, note = str(s.get('label', '')).partition(': ')
        left = f'<span style="font-weight:700">{typeset(name)}</span>' + (f'<br><span style="font-size:15px;line-height:1.35">{typeset(note)}</span>' if note else '')
        links = [link(s.get('url'), 'Read the full piece'), link(s.get('video_url'), 'Watch the 5-minute video'), link(s.get('save_url'), save_word)]
        links = [x for x in links if x]
        right = typeset(s.get('summary', '')) + (
            '<div style="margin-top:12px;line-height:1.7">' + '<span class="gap" style="display:inline-block;width:22px">&nbsp;</span> '.join(f'<span class="go">{x}</span>' for x in links) + '</div>' if links else '')
        ident, words = f'piece-{day}', s.get('title', '')
        # A figure or a photograph stands alone under the headline. A piece with only its cover opens on the cover, whose
        # own headline is the loud one: the title is then heard and not seen where the cover says the same words, and set
        # small under it where the cover words it another way.
        fig = picture(s.get('figure'), ground)
        art = '' if fig else cover(s.get('cover'))
        heard = bool(art) and carried(words, s.get('cover'))
        head = (title(words, 'h3', ident) if not art
                else f'<h3 id="{e(ident)}" class="{"heard" if heard else "said"}" style="{small}">{typeset(words)}</h3>')
        rows.append(f'<tr>{cell(f"<article aria-labelledby={q}{e(ident)}{q}>{art}<div class={q}pad{q} style={q}padding:{22 if art else 28}px {PAD}px 32px{q}>" + head + pair(left, right, 0 if heard else 14) + fig + "</div></article>", ground, "0")}</tr>')

    rule, mint = f'border-top:2px solid {c["ink"]};', c['mint']

    def ruled(left, right, first=False):
        return ('<tr>' f'<td class="lab" width="{LABEL}" valign="top" style="width:{LABEL}px;padding:{15 if first else 4}px 16px 14px 0;'
                f'{rule if first else ""}font-family:{SLAB};font-size:15px;line-height:1.35">{left}</td>'
                f'<td valign="top" style="padding:{12 if first else 1}px 0 14px;{rule if first else ""}font-family:{SLAB};font-size:18px;line-height:1.4">{right}</td></tr>')

    def rules(body):
        return '<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="border-collapse:collapse;margin-top:14px">' + body + '</table>'

    for s in by_kind.get('numbers', []):
        body = title(heads['numbers'], 'h2', 'numbers', 63) + picture(s.get('card'), c['cream'])
        items = [i for i in s.get('items') or [] if isinstance(i, dict)]
        table = ''
        for i in items:
            # In capitals, unit included, as the look's other bills are, and at least 16 px clear of the text beside it.
            figure = str(i.get('figure', '')).upper()
            big, narrow = (min(54, int((room - 16) / max(.4, width(figure)))) for room in (LABEL, PHONE_LABEL))
            fitted.add(narrow)
            table += ruled(f'<b class="an f{narrow}" style="font-family:{BILL};font-weight:400;font-size:{big}px;line-height:1.1;white-space:nowrap">{typeset(figure, "Anton")}</b>',
                           f'{typeset(i.get("text", ""))} {link(i.get("source_url"), typeset(i.get("source_name", "")), 480, 18)}', True)
        body += rules(table) if table else ''
        counts = s.get('counts') or {}
        if isinstance(counts.get('stories'), int):
            by = [r for r in counts.get('by_industry') or [] if isinstance(r, dict) and r.get('stories')]
            spread = typeset(', '.join(f'{r["industry"]} {r["stories"]}' for r in by))
            body += (f'<p style="margin:14px 0 0;font-size:18px;line-height:1.4">The daily editions carried {counts["stories"]} stories this week'
                     + (f': {spread}.' if spread else '.') + '</p>')
        rows.append(band(body, c['cream'], f'30px {PAD}px 26px'))

    for s in by_kind.get('news', []):
        table = ''
        for g in s.get('groups') or []:
            # The topic has a row of its own over its first story, so on a phone it stands over that story's source too.
            if g.get('items'):
                table += ruled('', f'<h3 style="{small};margin:3px 0 0">{typeset(g.get("topic", ""))}</h3>', True).replace('class="lab"', 'class="lab bare"', 1)
            for item in g.get('items') or []:
                save = f' {link(item.get("save_url"), save_word, 480, 18)}' if item.get('save_url') else ''
                source = str(item.get('source_name', ''))
                table += ruled(link(item.get('source_url'), typeset(source[:1].upper() + source[1:]), 480, 15), typeset(item.get('text', '')) + save)
        rows.append(band(title(heads['news'], 'h2', 'news', 63) + rules(table), c['cream'], f'30px {PAD}px 24px'))

    foot = ''
    for s in by_kind.get('pass_it_on', []):
        foot += (f'<h2 id="pass" style="{small};color:{c["mint"]}">{typeset(heads["pass_it_on"])}</h2>'
                 f'<p style="margin:10px 0 0;font-size:28px;line-height:1.18;letter-spacing:-.01em;font-weight:620;color:{c["mint"]}">{typeset(s.get("text", ""))}</p>'
                 f'<p style="margin:18px 0 0">{link(s.get("url"), "Subscribe", 700, 18, c["mint"])}</p>')
    for s in by_kind.get('close', []):
        foot += f'<p style="margin:{26 if foot else 0}px 0 0;font-size:18px;line-height:1.4;color:{c["mint"]}">{typeset(s.get("text", ""))}</p>'
    if foot:
        rows.append(f'<tr>{cell(foot, c["ink"], f"32px {PAD}px 34px", f"color:{mint};", cls="pad")}</tr>')

    signed = any(s.get('signed') for s in by_kind.get('opener', []))
    note = f'max-width:{WIDTH}px;margin:0 auto;padding:16px {PAD}px;box-sizing:border-box;font-family:{SLAB};font-size:15px;line-height:1.5'
    evidence = [('The question', i) for s in by_kind.get('thread', []) for i in s.get('evidence') or []]
    evidence += [('The week in numbers', i) for s in by_kind.get('numbers', []) for i in s.get('items') or []]
    evidence += [(g.get('topic', ''), i) for s in by_kind.get('news', []) for g in s.get('groups') or [] for i in g.get('items') or []]
    checked = ''
    if evidence:
        checked = (f'<aside class="pad" style="{note}" aria-labelledby="checked"><h2 id="checked" style="margin:12px 0 8px;font-size:20px;line-height:1.25">Checked against the source (not in the email)</h2><ol style="margin:0;padding-left:22px">'
                   + ''.join(f'<li style="margin-bottom:8px">{typeset(topic)}: {link(i.get("source_url"), typeset(i.get("source_name", "")), 480, 15)}, checked {e(_read_on(i.get("checked_at", "")))}: '
                             f'<q>{html.escape(str(i.get("quote", "")))}</q></li>' for topic, i in evidence if isinstance(i, dict)) + '</ol></aside>')
    style = (f"@font-face{{font-family:'Epunda Slab';src:url({_data(FONTS / 'EpundaSlab-latin.woff2', 'font/woff2')}) format('woff2');font-weight:300 900}}"
             f"@font-face{{font-family:Anton;src:url({_data(FONTS / 'Anton-latin.woff2', 'font/woff2')}) format('woff2')}}"
             'body{font-variant-numeric:lining-nums;text-wrap:pretty;-webkit-text-size-adjust:100%}'
             'h1,h2,h3{text-wrap:balance}.heard{position:absolute;width:1px;height:1px;overflow:hidden;clip-path:inset(50%)}a:focus-visible{outline:3px solid currentColor;outline-offset:3px}'
             f'@media(max-width:480px){{.pad{{padding-left:20px!important;padding-right:20px!important}}.first{{padding-left:20px!important;width:{PHONE_LABEL + 20}px!important}}.end{{padding-right:20px!important}}'
             # A piece's label and a story's source stand over their words on a phone, so the words take the whole column.
             '.lab{padding-right:16px!important;box-sizing:border-box}.lab:not(.first),.lab:not(.first)+td{display:block;width:100%!important;box-sizing:border-box}'
             '.lab:not(.first){padding-right:0!important;padding-bottom:0!important}.lab:not(.first)+td{padding-top:4px!important;border-top:0!important}'
             f'.lab.bare{{display:none!important}}.lab.bare+td{{padding-top:12px!important;border-top:2px solid {c["ink"]}!important}}'
             # One link to a line on a phone, so none breaks in two.
             '.go{display:block;padding:3px 0}.gap{display:none!important}' + ''.join(f'.f{n}{{font-size:{n}px!important}}' for n in sorted(fitted)) + '.lead{font-size:33px!important}.mk,.date{display:block;text-align:left}.date{padding-top:12px}}')
    return '\n'.join([
        '<!doctype html>', '<html lang="en-GB">', '<head>', '<meta charset="utf-8">',
        '<meta name="viewport" content="width=device-width, initial-scale=1">', '<meta name="color-scheme" content="light only">',
        # The board reads this line to let the page use the two faces inside it (apps/control-plane/api/board/_edition.ts).
        '<meta name="look" content="news-bill">',
        f'<title>{e(subject)}</title>', f'<style>{style}</style>', '</head>',
        f'<body style="margin:0;background-color:{c["cream"]};color:{c["ink"]};font-family:{SLAB};font-weight:460">',
        f'<div style="display:none;max-height:0;overflow:hidden">{e(pkg.get("preview_text", ""))}</div>',
        f'<div class="pad" style="{note}">Preview. Nothing here is sent until Krish presses Approve for send. Substack sets the sent email in its own '
        'type on a plain page: the words, links and pictures are these, the colours and faces are not.'
        + (' His signature block goes under the opener: placed by the Substack step from his private files, never part of the package.' if signed else '') + '</div>',
        f'<main><table role="presentation" align="center" width="{WIDTH}" cellpadding="0" cellspacing="0" style="border-collapse:collapse;width:100%;max-width:{WIDTH}px;margin:0 auto">',
        *rows, '</table></main>', checked, '</body>', '</html>', ''])


def _read_on(text) -> str:
    """When a source was read, for a person: "25 November 2026, 19:40 UTC". A time this cannot read stays as it is."""
    from datetime import datetime, timezone
    try:
        at = datetime.fromisoformat(str(text).replace('Z', '+00:00')).astimezone(timezone.utc)
    except ValueError:
        return str(text)
    return f'{at.day} {at:%B %Y}, {at:%H:%M} UTC'


def _long_date(text) -> str:
    try:
        d = dt.date.fromisoformat(str(text))
    except ValueError:
        return str(text or '')
    return f'{d.strftime("%A")} {d.day} {d.strftime("%B %Y")}'
