#!/usr/bin/env python3
"""The News Bill carousels: the inside slides and the close, drawn beside the locked v5 Library.

Ruling (Krish, 2026-12-25): "The rest you can upgrade". The look is opt-in (config/look.json, scripts/look.py) and
every template here is `proposed`: he approved pictures, and these are those pictures recomposed until the carousel
layout check passes (docs/ve/cards/library/NEWS-BILL.md says what moved and why).

The templates and their registry live in docs/ve/cards/library/news-bill/, a folder the v5 renderer never reads, so
library.json, library.html and the two locked endings are untouched. scripts/library/make_piece.py calls this
module for a News Bill set; scripts/carousel_make.py is still the one route that gives a carousel its receipt.

What it holds, the same as v5:
- Every word comes from the piece's cover-facts.json (`library.<template id>.<slot>`). A template used twice in a set
  takes a list, one object for each use, in order. Nothing is invented and no template carries sample words.
- Evidence is the source's own words set in type: the piece's checked proof (cover_facts.source_quote), or a slide's
  own `quote` {"words", "source", "mark"} whose source is one of the piece's sources.
- Data is solid blocks, one block for one real unit. `data` {"rows": [{"n", "label"}], "of", "source"} names one of
  the piece's sources, and each number must be one the slide's own words state. A number with no source is refused.
- The meter on a why slide says which why this is and of how many: `why` {"n", "of"} from the piece's ladder, or
  the slide's place among this carousel's why slides when the piece gives none.
- The first slide is never drawn here: it comes from scripts/covers/make_covers.py --look news-bill.
"""
from __future__ import annotations

import base64
import hashlib
import json
import re
import sys
from html import escape
from pathlib import Path
from string import Template

ROOT = Path(__file__).resolve().parents[2]
HOME = ROOT / 'docs' / 've' / 'cards' / 'library' / 'news-bill'
REGISTRY = HOME / 'registry.json'
LOOK = 'news-bill'
CANVAS = (1080, 1350)
SAFE = (80, 80, 1000, 1270)
INK, CREAM, MINT = '#0C1512', '#F4EFE4', '#7EF0C0'
GROUNDS = {'ink': 'ink', 'cream': 'cream', 'series': ''}
NUMBER = re.compile(r'\d[\d,]*(?:\.\d+)?')


class BillError(Exception):
    """A plain-words reason a News Bill carousel cannot be drawn."""


def registry() -> dict:
    return json.loads(REGISTRY.read_text(encoding='utf-8'))


def merged(library: dict | None) -> dict | None:
    """The v5 registry and this look's as one: every reader that asks which sets and templates exist sees both.
    An id or a set name present in both is refused: the two looks never share a name."""
    if library is None or not REGISTRY.is_file():
        return library
    extra = registry()
    ids = {item.get('id') for item in library.get('items') or [] if isinstance(item, dict)}
    clash = sorted(ids & {item['id'] for item in extra['items']}) + sorted(set(library.get('carousel_sets') or {}) & set(extra['carousel_sets']))
    if clash:
        raise BillError('the News Bill registry repeats a v5 name: ' + ', '.join(clash))
    out = dict(library)
    out['items'] = [*(library.get('items') or []), *extra['items']]
    out['carousel_sets'] = {**(library.get('carousel_sets') or {}), **extra['carousel_sets']}
    return out


def is_set(name) -> bool:
    return REGISTRY.is_file() and name in registry()['carousel_sets']


def twin(set_name: str, look: str) -> str:
    """The set a command draws in this look. `--set piece` stays the command; the look picks piece or piece-nb."""
    reg = registry()
    if look != LOOK:
        if set_name in reg['carousel_sets']:
            raise BillError(f'{set_name} is a News Bill set: ask for it with --look {LOOK}, or name the v5 set')
        return set_name
    if set_name in reg['carousel_sets']:
        return set_name
    if set_name in reg['twins']:
        return reg['twins'][set_name]
    raise BillError(f'the News Bill has no {set_name} carousel yet ({reg["not_yet_why"]}) Draw it with --look v5.')


def _plain(value) -> str:
    return ' '.join(value.split()) if isinstance(value, str) else ''


def _uses(given, item_id, count, what):
    """The piece's inputs for each use of one template: an object for one use, a list for more."""
    value = given.get(item_id)
    rows = value if isinstance(value, list) else [value] * (1 if count == 1 else 0) if isinstance(value, dict) else []
    if len(rows) != count or not all(isinstance(row, dict) for row in rows):
        raise BillError(f'{item_id} is used {count} time(s) in this set: give library.{what}{item_id} as '
                        + ('one object' if count == 1 else f'a list of {count} objects, one for each use in order'))
    return rows


def _quote(facts, row, slot, item_id):
    sys.path.insert(0, str(ROOT / 'scripts' / 'covers'))
    import cover_facts
    sources = facts.get('sources') or {}
    own = row.get('quote')
    if own is not None:
        if not isinstance(own, dict) or not _plain(own.get('words')):
            raise BillError(f'{item_id}.quote is {{"words", "source", "mark"}}')
        if own.get('source') not in sources:
            raise BillError(f'{item_id}.quote names no source of the piece ({", ".join(sources) or "none recorded"}): '
                            'evidence is the source\'s own words, so it names where they are from')
        words, mark, source = _plain(own['words']), own.get('mark'), own['source']
    else:
        words = cover_facts.source_quote(facts)
        proof = (facts.get('cover') or {}).get('proof') or {}
        if not words:
            raise BillError(f'{item_id} sets the source\'s own words in type and this piece records none '
                            '(image_led.proof_quote, or a proof alt written "<proof_caption>: <the source\'s line>")')
        if sources and proof.get('source') not in sources:
            raise BillError(f'{item_id}: the piece\'s proof names no source of the piece')
        mark, source = (facts.get('image_led') or {}).get('proof_mark'), proof.get('source')
    if len(words) > slot['max_chars']:
        raise BillError(f'{item_id}: the quote is {len(words)} characters and the slide holds {slot["max_chars"]}: '
                        'quote the key clause of the same source')
    if mark is not None and (not isinstance(mark, str) or mark.casefold() not in words.casefold()):
        raise BillError(f'{item_id}: the marked clause must be words from the quote')
    return {'words': words, 'mark': mark, 'source': source}


def _data(facts, row, slot, item_id, said):
    data = row.get('data')
    if data is None:
        if slot.get('required'):
            raise BillError(f'{item_id} needs its number from the piece (library.{item_id}.data: rows, source)')
        return None
    sources = facts.get('sources') or {}
    if not isinstance(data, dict) or not isinstance(data.get('rows'), list) or not data['rows']:
        raise BillError(f'{item_id}.data is {{"rows": [{{"n", "label"}}], "of", "source"}}')
    if data.get('source') not in sources:
        raise BillError(f'{item_id}: the bars would draw a number with no source. data.source must be one of the '
                        f'piece\'s sources ({", ".join(sources) or "none recorded"})')
    limit = slot.get('max_blocks', 60)
    stated = {m.group().replace(',', '') for m in NUMBER.finditer(said)}
    rows = []
    for entry in data['rows']:
        n = entry.get('n') if isinstance(entry, dict) else None
        if not isinstance(n, int) or isinstance(n, bool) or not 1 <= n <= limit:
            raise BillError(f'{item_id}: one block is one real unit, so a bar is a whole number from 1 to {limit}. '
                            'State the number in a bigger unit the source itself uses, or leave the bars off')
        label = _plain(entry.get('label'))
        if len(label) > 32:
            raise BillError(f'{item_id}: a bar\'s label is one line of 32 characters or fewer')
        if str(n) not in stated | {m.group().replace(',', '') for m in NUMBER.finditer(label)}:
            raise BillError(f'{item_id}: the bars would show {n}, which the slide\'s own words do not state')
        rows.append({'n': n, 'label': label})
    of = data.get('of', max(row['n'] for row in rows))
    if not isinstance(of, int) or isinstance(of, bool) or not max(row['n'] for row in rows) <= of <= limit:
        raise BillError(f'{item_id}: data.of is the whole the bars are out of, a whole number up to {limit}')
    return {'rows': rows, 'of': of, 'source': data['source']}


def slides(facts: dict, base: Path, set_name: str) -> list[dict]:
    """Every slide after the cover, filled from the piece, or BillError naming what is missing."""
    reg = registry()
    if set_name not in reg['carousel_sets']:
        raise BillError(f'{set_name} is not a News Bill set ({", ".join(reg["carousel_sets"])})')
    by_id = {item['id']: item for item in reg['items']}
    chosen = reg['carousel_sets'][set_name]
    given = facts.get('library') or {}
    if not isinstance(given, dict) or not isinstance(given.get('images', {}), dict):
        raise BillError('cover-facts.json needs a library object, with images keyed by template')
    order = list(given.get('order') or [])
    cycle = chosen['inside']
    if not order:
        raise BillError(f'name the inside slides in order (library.order), the set\'s own list repeated whole: {", ".join(cycle)}')
    if len(order) % len(cycle) or order != cycle * (len(order) // len(cycle)):
        raise BillError(f'library.order is {", ".join(map(str, order))}; the {set_name} set runs {", ".join(cycle)} in that '
                        'order, repeated whole')
    order.append(chosen['close'])
    counts = {item_id: order.count(item_id) for item_id in order}
    words_by = {item_id: _uses(given, item_id, n, '') for item_id, n in counts.items()}
    images_by = {item_id: _uses({item_id: given.get('images', {}).get(item_id, {} if n == 1 else [{}] * n)}, item_id, n, 'images.')
                 for item_id, n in counts.items()}
    seen, out, problems = {}, [], []
    whys = [i for i, item_id in enumerate(order) if 'why' in by_id[item_id]['slots']]
    for index, item_id in enumerate(order):
        item, at = by_id[item_id], seen.get(item_id, 0)
        seen[item_id] = at + 1
        row, pictures = words_by[item_id][at], images_by[item_id][at]
        slide = {'template': item_id, 'item': item, 'use': at, 'text': {}, 'images': {}}
        unknown = set(row) - set(item['slots']) - {'quote', 'data', 'why', 'mark'}
        if unknown:
            problems.append(f'{item_id}: unknown slots {", ".join(sorted(unknown))}')
        for name, slot in item['slots'].items():
            role = slot['role']
            try:
                if role == 'document':
                    slide['quote'] = _quote(facts, row, slot, item_id)
                elif role == 'photo':
                    record = pictures.get(name)
                    if not isinstance(record, dict) or not _plain(record.get('src')):
                        raise BillError(f'{item_id}.{name} needs the story\'s own picture (library.images.{item_id}.{name}.src), never a sample')
                    src = (base / record['src']).resolve()
                    if not src.is_file():
                        raise BillError(f'{item_id}.{name}: the picture is missing: {src}')
                    position = record.get('position', [50, 50])
                    if (not isinstance(position, list) or len(position) != 2
                            or not all(isinstance(v, (int, float)) and 0 <= v <= 100 for v in position)):
                        raise BillError(f'{item_id}.{name}: position is x and y percentages between 0 and 100')
                    slide['images'][name] = {'src': src, 'position': position}
                elif role in ('data', 'meter'):
                    continue
                else:
                    said = row.get(name)
                    if said is None and slot.get('optional'):
                        continue
                    if not _plain(said):
                        raise BillError(f'{item_id} needs its {name} from the piece (library.{item_id}.{name} in the cover facts)')
                    if len(_plain(said)) > slot['max_chars']:
                        raise BillError(f'{item_id}.{name} is {len(_plain(said))} characters; the slot holds {slot["max_chars"]}')
                    slide['text'][name] = _plain(said)
            except BillError as error:
                problems.append(str(error))
        try:
            if 'data' in item['slots']:
                slide['data'] = _data(facts, row, item['slots']['data'], item_id, ' '.join(slide['text'].values()))
            if 'why' in item['slots']:
                why = row.get('why') or {'n': whys.index(index) + 1, 'of': len(whys)}
                limits = item['slots']['why']
                n, of = (why.get('n'), why.get('of')) if isinstance(why, dict) else (None, None)
                if (not all(isinstance(v, int) and not isinstance(v, bool) for v in (n, of))
                        or not limits['min'] <= of <= limits['max'] or not 1 <= n <= of):
                    raise BillError(f'{item_id}.why is which why this is and of how many: n from 1 to of, of from '
                                    f'{limits["min"]} to {limits["max"]}')
                slide['why'] = {'n': n, 'of': of}
        except BillError as error:
            problems.append(str(error))
        mark = row.get('mark')
        if mark is not None:
            body = slide['text'].get('body_1', '')
            if not isinstance(mark, str) or mark not in body:
                problems.append(f'{item_id}.mark is the words of its support line that take the heavier weight')
            slide['mark'] = mark
        if 'body_1' in item['slots'] and item['slots']['body_1'].get('optional') and item_id.endswith('-why') \
                and 'body_1' not in slide['text'] and not slide.get('data'):
            problems.append(f'{item_id} needs a support line (body_1) or the piece\'s own sourced bars (data): a why slide '
                            'with neither leaves the page empty')
        out.append(slide)
    if problems:
        raise BillError('the News Bill carousel cannot be filled from this piece:\n  - ' + '\n  - '.join(dict.fromkeys(problems)))
    return out


def deck_roles(slide: dict) -> dict:
    """The words this slide sets, by the role a deck names them under."""
    out: dict[str, list[str]] = {}
    for name, said in slide['text'].items():
        out.setdefault(slide['item']['slots'][name]['deck'], []).append(said)
    for row in (slide.get('data') or {}).get('rows', []):
        if row['label']:
            out.setdefault('label', []).append(row['label'])
    return {role: ' '.join(parts) for role, parts in out.items()}


def binding_problems(deck: dict, drawn: list[dict]) -> list[str]:
    """A checked deck is a receipt for these words only: every role the deck checked is the words drawn, and no
    drawn words went unchecked."""
    out = []
    rest = deck['slides'][1:]
    if [s.get('template') for s in rest] != [s['template'] for s in drawn]:
        return ['the deck and the piece\'s library.order name different slides']
    for n, (checked, slide) in enumerate(zip(rest, drawn), 2):
        want = deck_roles(slide)
        got = {role: _plain(el.get('words')) for role, el in checked['text'].items()}
        for role in sorted(set(want) | set(got)):
            if want.get(role) != got.get(role):
                out.append(f'slide {n}: {role} in the deck differs from the piece\'s facts for {slide["template"]}')
    return out


# The drawing. Only the templates supply layout; these fill them.

def _stylesheet():
    sys.path.insert(0, str(ROOT / 'scripts' / 'covers'))
    import news_bill
    return news_bill.stylesheet() + (HOME / 'carousel.css').read_text(encoding='utf-8')


def _fit():
    return (ROOT / 'scripts' / 'covers' / 'templates' / 'news-bill' / 'bill-fit.js').read_text(encoding='utf-8')


def _marked(text, clause):
    if not clause:
        return escape(text)
    at = text.casefold().find(clause.casefold())
    end = at + len(clause)
    return escape(text[:at]) + f'<span class="mk">{escape(text[at:end])}</span>' + escape(text[end:])


def _heavy(text, clause):
    if not clause:
        return escape(text)
    at = text.find(clause)
    return escape(text[:at]) + f'<b>{escape(clause)}</b>' + escape(text[at + len(clause):])


def bars(n: int, of: int) -> str:
    """One block for one real unit, in the page's ink. Blocks past n are the same block at 30%."""
    pitch = 1000 / of
    block = pitch * .88
    rects = ''.join(f'<rect x="{i * pitch:.3f}" y="0" width="{block:.3f}" height="100"'
                    + ('' if i < n else ' opacity=".3"') + '/>' for i in range(of))
    return (f'<svg class="dev" viewBox="0 0 {1000 - (pitch - block):.3f} 100" preserveAspectRatio="none" role="img" '
            f'aria-label="{n} of {of}" fill="currentColor">{rects}</svg>')


def meter(n: int, of: int) -> str:
    """Slanted blocks, one for each why. The first n are lit; the rest are the same block at 22%."""
    width, height = 560.0, 260.0
    slant, gap = height * .24, width * .025
    block = (width - slant - gap * (of - 1)) / of
    shapes = ''
    for i in range(of):
        x = i * (block + gap)
        points = f'{x + slant:.2f},0 {x + slant + block:.2f},0 {x + block:.2f},{height} {x:.2f},{height}'
        shapes += f'<polygon points="{points}"' + ('' if i < n else ' opacity=".22"') + '/>'
    return (f'<svg class="dev" viewBox="0 0 {width} {height}" preserveAspectRatio="none" role="img" '
            f'aria-label="{n} of {of}" fill="currentColor">{shapes}</svg>')


def _s3h():
    """The locked S3h mark as it is. Only the square tile it ships on (an ink square and its grain) is left out:
    the page is already ink, and this look carries no grain."""
    svg = (ROOT / 'assets/brand/makeyourmindup/v5/s3h.svg').read_text(encoding='utf-8')
    tile = ('<rect width="700" height="700" fill="#0C1512"/>', '<rect width="700" height="700" filter="url(#grain)" opacity=".07"/>')
    if any(svg.count(part) != 1 for part in tile):
        raise BillError('the S3h mark changed. Check how the News Bill close sets it on ink.')
    for part in tile:
        svg = svg.replace(part, '', 1)
    return svg.replace('<svg ', '<svg class="s3h" role="img" aria-label="Make Your Mind Up" ', 1)


def _rows(data):
    out = ''
    for row in data['rows']:
        if row['label']:
            out += f'<div class="lab c" style="margin-top:36px">{escape(row["label"])}</div>'
        out += f'<div style="height:96px;margin-top:{16 if row["label"] else 40}px">{bars(row["n"], data["of"])}</div>'
    return out


def document(slide: dict, facts: dict, colour: str, index: int = 0) -> str:
    """One slide as a page. Every word is escaped; the template supplies the layout and nothing else."""
    item, text = slide['item'], slide['text']
    data = {name: escape(said) for name, said in text.items()}
    for name, slot in item['slots'].items():
        if slot.get('optional') and slot['role'] not in ('data', 'meter'):
            data.setdefault(name, '')
    ground = item['ground']
    if ground == 'alternate':
        ground = 'series' if index % 2 == 0 else 'cream'
    if 'quote' in slide:
        data['quote'] = _marked(slide['quote']['words'], slide['quote']['mark'])
    if 'body_1' in text:
        data['body_1'] = _heavy(text['body_1'], slide.get('mark'))
    if item['id'] == 'carousel-nb-chart':
        # The figure is the first word of the glance line, on the series colour; any words after it are a second
        # bill under it. The bars draw the number those words state.
        figure, _, rest = text['headline_1'].partition(' ')
        data.update(figure=escape(figure), bars=bars(slide['data']['rows'][0]['n'], slide['data']['of']),
                    rest=('<div data-box style="flex:0 0 auto;margin-bottom:40px"><div class="bill fit mid hl" data-bill '
                          f'data-max="250" data-min="83"><span class="ln">{escape(rest)}</span></div></div>' if rest else ''))
    if 'why' in slide:
        data.update(meter=meter(slide['why']['n'], slide['why']['of']), number=str(slide['why']['n']))
        lower = ''
        if 'body_1' in text:
            lower += (f'<div class="slab say c" data-fit="76" data-min="74" style="margin-top:40px;height:170px;display:flex;flex-direction:column;justify-content:center">'
                      f'{data["body_1"]}</div>')
        if slide.get('data'):
            lower += _rows(slide['data'])
        data['lower'] = lower
    if item['id'] == 'carousel-nb-close':
        data['s3h'] = _s3h()
    if 'credit' in item['slots']:
        data['credit'] = f'<div class="lab c" style="margin-top:32px">{data["credit"]}</div>' if data.get('credit') else ''
    if 'counter' in item['slots']:
        data['counter'] = f'<div class="lab c" style="margin-bottom:28px">{data["counter"]}</div>' if data.get('counter') else ''
    if 'prompt' in text:
        data['prompt'] = '&ldquo;' + data['prompt'] + '&rdquo;'
    for name, picture in slide['images'].items():
        x, y = picture['position']
        data.update({name: escape(picture['src'].as_uri()), 'position': f'{x}% {y}%'})
    body = Template((HOME / item['template']).read_text(encoding='utf-8')).substitute(data)
    width, height = CANVAS
    return (f'<!doctype html><html><head><meta charset="utf-8"><style>:root{{--W:{width}px;--H:{height}px;'
            f'--series:{colour}}}{_stylesheet()}</style></head><body class="{GROUNDS[ground]}">{body}'
            f'<script>{_fit()}</script></body></html>')


def series_colour(facts: dict, set_name: str = '') -> str:
    sys.path.insert(0, str(ROOT / 'scripts' / 'covers'))
    import cover_facts
    if set_name == 'good-news-nb':
        return MINT
    try:
        return cover_facts.SERIES[facts['subchannel']]
    except KeyError:
        raise BillError(f'the piece names no series this look has a colour for ({", ".join(cover_facts.SERIES)})') from None


def draw(drawn: list[dict], facts: dict, out_dir: Path, set_name: str = '', first: int = 2) -> list[dict]:
    """Draw each slide to carousel/slide-NN.png, checking the fitted page as it is drawn. Returns one record a slide."""
    from playwright.sync_api import Error as BrowserError, sync_playwright
    colour = series_colour(facts, set_name)
    target = out_dir / 'carousel'
    target.mkdir(parents=True, exist_ok=True)
    # A slide left by an earlier run must never stand in for one this run refuses.
    for stale in target.glob('slide-*.png'):
        if stale.stem[6:].isdigit() and int(stale.stem[6:]) >= first:
            stale.unlink()
    work = out_dir / '.bill-pages'
    work.mkdir(parents=True, exist_ok=True)
    records, problems = [], []
    news = 0
    with sync_playwright() as play:
        browser = play.chromium.launch()
        try:
            for n, slide in enumerate(drawn, first):
                index = 0
                if slide['item']['ground'] == 'alternate':
                    index, news = news, news + 1
                page_file = work / f'slide-{n:02d}.html'
                page_file.write_text(document(slide, facts, colour, index), encoding='utf-8')
                page = browser.new_page(viewport={'width': CANVAS[0], 'height': CANVAS[1]}, device_scale_factor=1, offline=True)
                try:
                    page.goto(page_file.as_uri())
                    regions = page.evaluate('window.coverReady')
                    # Each block of a page sits under the one before it and inside the page: nothing is clipped or overlaid.
                    spill = page.evaluate("""() => {
                        const bad = [];
                        for (const parent of document.querySelectorAll('.page, .band')) {
                            const box = parent.getBoundingClientRect();
                            let last = box.top;
                            const rows = [...parent.children].filter(child => getComputedStyle(child).position !== 'absolute')
                                .sort((a, b) => a.getBoundingClientRect().top - b.getBoundingClientRect().top);
                            for (const child of rows) {
                                const r = child.getBoundingClientRect();
                                if (r.top < last - 1 || r.bottom > box.bottom + 1) bad.push(child.className || child.tagName);
                                last = r.bottom;
                            }
                        }
                        return bad;
                    }""")
                    slabs = page.evaluate("""() => {
                        const out = [], walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
                        while (walker.nextNode()) {
                            const node = walker.currentNode;
                            if (!node.textContent.trim() || node.parentElement.closest('script,svg,[data-bill]')) continue;
                            const range = document.createRange();
                            range.selectNodeContents(node);
                            const style = getComputedStyle(node.parentElement);
                            const line = parseFloat(style.lineHeight) || parseFloat(style.fontSize) * 1.2;
                            for (const r of range.getClientRects()) out.push([r.left, r.top, r.right, r.bottom, Math.min(line, r.height)]);
                        }
                        return out;
                    }""")
                    sizes = page.evaluate("""() => [...document.querySelectorAll('[data-bill] .ln, [data-fit]')]
                        .map(e => parseFloat(getComputedStyle(e).fontSize))""")
                    output = target / f'slide-{n:02d}.png'
                    page.screenshot(path=str(output))
                except BrowserError as error:
                    reason = str(error).split('\n')[0]
                    problems.append(f'slide {n} ({slide["template"]}): {reason[reason.find("Error: ") + 7:] if "Error: " in reason else reason}')
                    continue
                finally:
                    page.close()
                # A bill line reports its own ink. A slab line is reported as the tall box a browser keeps around a
                # line of type, so it is checked as its line box: the line's own height about the same centre.
                loose = {tuple(round(v) for v in row[:4]) for row in slabs}
                words = [r for r in regions if r['role'] == 'text'
                         and tuple(round(r[k]) for k in ('left', 'top', 'right', 'bottom')) not in loose]
                words += [{'left': left, 'right': right, 'top': (top + bottom - line) / 2, 'bottom': (top + bottom + line) / 2}
                          for left, top, right, bottom, line in slabs]
                outside = [r for r in words if (
                    r['left'] < SAFE[0] - .5 or r['right'] > SAFE[2] + .5 or r['top'] < SAFE[1] - .5 or r['bottom'] > SAFE[3] + .5)]
                if outside:
                    worst = outside[0]
                    problems.append(f'slide {n} ({slide["template"]}): words outside the safe box (80 px in from every edge), at x '
                                    f'{worst["left"]:.0f} to {worst["right"]:.0f}, y {worst["top"]:.0f} to {worst["bottom"]:.0f}')
                if spill:
                    problems.append(f'slide {n} ({slide["template"]}): the words do not fit the page at their smallest size')
                records.append({'slide': n, 'template': slide['template'], 'file': f'carousel/slide-{n:02d}.png',
                                'sha256': hashlib.sha256(output.read_bytes()).hexdigest(),
                                'smallest_type_px': round(min(sizes), 1) if sizes else None,
                                **({'data': slide['data']} if slide.get('data') else {}),
                                **({'why': slide['why']} if slide.get('why') else {}),
                                **({'quote_source': slide['quote']['source']} if slide.get('quote') else {})})
        finally:
            browser.close()
    for leftover in work.glob('*.html'):
        leftover.unlink()
    work.rmdir()
    if problems:
        raise BillError('the News Bill refused the carousel:\n  - ' + '\n  - '.join(problems))
    return records


def build(facts_file: Path, set_name: str, out_dir: Path, deck: dict | None = None, pack_only: bool = False):
    """(set name, records). The inside slides and the close for one piece, bound to its checked deck when given."""
    facts = json.loads(Path(facts_file).read_text(encoding='utf-8'))
    if not isinstance(facts, dict):
        raise BillError('cover-facts.json must contain a piece object')
    drawn = slides(facts, Path(facts_file).parent, set_name)
    if deck is not None:
        if deck.get('set') != set_name:
            raise BillError(f'the deck is for set "{deck.get("set")}", this run makes "{set_name}"')
        found = binding_problems(deck, drawn)
        if found:
            raise BillError('the deck and the piece\'s facts disagree:\n  - ' + '\n  - '.join(found))
    pack = {'piece': {'facts': str(facts_file), 'set': set_name, 'look': LOOK, 'date': facts.get('date'),
                      'subchannel': facts.get('subchannel')},
            'slides': [{'template': s['template'], 'text': s['text'],
                        **{k: s[k] for k in ('quote', 'data', 'why', 'mark') if s.get(k)},
                        'images': {k: str(v['src']) for k, v in s['images'].items()}} for s in drawn]}
    (out_dir / 'library-pack.json').write_text(json.dumps(pack, indent=1, ensure_ascii=False), encoding='utf-8')
    if pack_only:
        return set_name, []
    return set_name, draw(drawn, facts, out_dir, set_name)
