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
# The tallest inside capital when the cover is not beside the slides: a cover headline is 1.3 times the inside ones
# (config/carousel-layout.json), and this look's covers start at 188 px.
CAP = 142
NUMBER = re.compile(r'\d[\d,]*(?:\.\d+)?')
PERCENT = re.compile(r'(\d[\d,]*(?:\.\d+)?)\s*(?:%|per ?cent\b)', re.I)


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
    import bill_truth
    import cover_facts
    sources = facts.get('sources') or {}
    proof = (facts.get('cover') or {}).get('proof') or {}
    own = row.get('quote')
    if own is not None:
        if not isinstance(own, dict) or not _plain(own.get('words')):
            raise BillError(f'{item_id}.quote is {{"words", "source", "mark"}}')
        if own.get('source') not in sources:
            raise BillError(f'{item_id}.quote names no source of the piece ({", ".join(sources) or "none recorded"}): '
                            'evidence is the source\'s own words, so it names where they are from')
        words, mark, source = _plain(own['words']), own.get('mark'), own['source']
    else:
        words = _plain(cover_facts.source_quote(facts) or '')
        if not words:
            raise BillError(f'{item_id} sets the source\'s own words in type and this piece records none '
                            '(image_led.proof_quote, or a proof alt written "<proof_caption>: <the source\'s line>")')
        if proof.get('source') not in sources:
            raise BillError(f'{item_id}: the piece\'s proof names no source of the piece ({", ".join(sources) or "none recorded"})')
        mark, source = (facts.get('image_led') or {}).get('proof_mark'), proof.get('source')
    if len(words) > slot['max_chars']:
        raise BillError(f'{item_id}: the quote is {len(words)} characters and the slide holds {slot["max_chars"]}: '
                        'quote the key clause of the same source')
    if not _plain(mark):
        raise BillError(f'{item_id}: name the clause to highlight ({"library." + item_id + ".quote.mark" if own is not None else "image_led.proof_mark"}): '
                        'a few words of the quote that carry the story')
    known = [cover_facts.source_quote(facts) if proof.get('source') == source else None, bill_truth.title_of(sources[source])]
    try:
        if not bill_truth.clause_at(words, mark, f'{item_id}.quote.mark'):
            raise BillError(f'{item_id}: the marked clause must be words from the quote')
        keep = [_plain(phrase) for phrase in ([own.get('keep')] if isinstance(own.get('keep'), str) else own.get('keep') or [])] if own else []
        for phrase in keep:
            if not bill_truth.clause_at(words, phrase, f'{item_id}.quote.keep'):
                raise BillError(f'{item_id}: quote.keep names words that stay on one line, and "{phrase}" is not in the quote')
        # A quote that is part of a longer line on record says so, as a shortened one on a cover does.
        before, after, whole = bill_truth.shortened(words, known, f'{item_id}.quote.words')
    except bill_truth.Untrue as error:
        raise BillError(str(error)) from None
    if len(mark) > .6 * len(words):
        raise BillError(f'{item_id}: the marked clause covers {len(mark) / len(words):.0%} of the quote and the most is 60%: '
                        'name fewer words, so the highlight points at something')
    title, address = cover_facts.source_entry(sources[source])
    return {'words': words, 'mark': mark, 'source': source, 'source_entry': title, 'address': address,
            **({'cut': [before, after], 'source_line': whole} if whole else {}), **({'keep': keep} if keep else {})}


def _said(quote) -> str:
    """The quote as the slide prints it: in quotation marks with three dots wherever the source's words were left out."""
    before, after = quote.get('cut') or (False, False)
    return '\u201c' + '\u2026' * before + quote['words'] + '\u2026' * after + '\u201d' if before or after else quote['words']


def _outlet(facts, line, source, item_id):
    """The outlet and date printed beside a quote or a number, held to the named source's own entry."""
    sys.path.insert(0, str(ROOT / 'scripts' / 'covers'))
    import cover_facts
    wrong = cover_facts.source_mismatch(line, (facts.get('sources') or {})[source])
    if wrong:
        raise BillError(f'{item_id}.source: {wrong}. Write the line from that entry, or correct the entry if the page says otherwise')


def look_at(records: list[dict]) -> list[str]:
    """What a person must compare before the hand-off: every quote set, its outlet and its address, every figure and what it
    counts, and every mark, picture and licence that nothing here can check against the page it is from."""
    sys.path.insert(0, str(ROOT / 'scripts' / 'covers'))
    import bill_truth
    import cover_facts
    out = []
    for r in records:
        quote = r.get('quote')
        if quote:
            out.append(f'slide {r["slide"]}: ' + cover_facts.compare_line(quote['words'], quote['outlet'], [quote['source_entry'], quote['address']]))
            if quote.get('source_line'):
                out.append(f'slide {r["slide"]}: the quote is shortened to {_said(quote)} The source\'s whole line is: {quote["source_line"]} '
                           'Check that the short one means the same')
            elif late := bill_truth.opens_late(quote['words']):
                out.append(f'slide {r["slide"]}: {late}')
        out += [f'slide {r["slide"]}: {line}' for line in r.get('compare') or []]
    if sum('why' in r for r in records) > 1 and any('why' in r and not r.get('meter_band_px') for r in records):
        out.append('the numbered slides draw their meters at different sizes, because no one size suits the words of all of them: give the slide '
                   'with the least on it a longer support line, a picture or a company\'s mark')
    return out


def _data(facts, row, slot, item_id, text):
    """The number a slide draws. Two things are drawn and no others: the figure the slide's own headline states, and the
    whole its own words state. `text` is the slide's words by slot."""
    sys.path.insert(0, str(ROOT / 'scripts' / 'covers'))
    import bill_truth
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
    chart = item_id == 'carousel-nb-chart'
    headline, body = text.get('headline_1', ''), text.get('body_1', '')
    said = f'{headline} {body}'
    rows = []
    for entry in data['rows']:
        n = entry.get('n') if isinstance(entry, dict) else None
        if not isinstance(n, (int, float)) or isinstance(n, bool) or n != n:
            raise BillError(f'{item_id}: a bar\'s n is a number, as the slide\'s own words state it')
        label = _plain(entry.get('label'))
        if len(label) > 32:
            raise BillError(f'{item_id}: a bar\'s label is one line of 32 characters or fewer')
        rows.append({'n': n, 'label': label})
    figures = [q for q in bill_truth.quantities(headline) if not q['year']] or bill_truth.quantities(headline)
    limit = slot.get('max_blocks', 60)
    of = data.get('of')
    if of is not None and (not isinstance(of, (int, float)) or isinstance(of, bool)):
        raise BillError(f'{item_id}: data.of is the whole the bars are out of, a whole number up to {limit}')
    stated = {q['n'] for q in bill_truth.quantities(said) if q['percent']}
    share = any(bill_truth.exact(row['n']) in stated for row in rows)
    # A number slide whose number is the whole draws no bars, so it takes any number its own words state.
    bare = chart and len(rows) == 1 and of in (None, rows[0]['n']) and rows[0]['n'] > 0
    blocks = f'{item_id}: one block is one real unit, so a bar is a whole number from 1 to {limit}. State the number in a bigger unit the source itself uses, or leave the bars off'
    if not share and not bare and any(not isinstance(row['n'], int) or not 1 <= row['n'] <= limit for row in rows):
        raise BillError(blocks)
    # Which of the figures the slide states each bar draws.
    drawn = []
    for r in rows:
        labelled = bill_truth.quantities(r['label'])
        if chart and labelled:
            raise BillError(f'{item_id}: the label "{r["label"]}" holds a number of its own, which would stand beside the scale\'s and read as one with '
                            'it. The label is the unit alone')
        if chart and len(r['label']) > 12:
            raise BillError(f'{item_id}: the label is the unit printed at the end of the scale, 12 characters or fewer')
        # A slide whose headline states a figure draws that figure and no other. Only a why slide's rows may state theirs beside the bar.
        allowed = figures[:1] if figures and len(rows) == 1 else [] if chart else [*figures, *bill_truth.quantities(body), *labelled]
        match = next((q for q in allowed if q['n'] == bill_truth.exact(r['n'])), None)
        if match is None:
            if figures and len(rows) == 1:
                raise BillError(f'{item_id}: the bars would show {r["n"]}, which the slide\'s own words do not state as its figure: the headline says '
                                f'{figures[0]["said"]}, so data.rows[0].n is {figures[0]["n"]}')
            raise BillError(f'{item_id}: the bars would show {r["n"]}, which the slide\'s own words do not state'
                            + (': the figure stands in the headline' if chart else ''))
        if labelled and all(q['n'] != bill_truth.exact(r['n']) for q in labelled):
            raise BillError(f'{item_id}: the label "{r["label"]}" states another number than the {r["n"]} its bar draws')
        drawn.append(match)
    percent = drawn[0]['percent']
    if any(q['percent'] != percent for q in drawn):
        raise BillError(f'{item_id}: some of these bars are percentages and some are counts, and one scale cannot hold both')
    if len({(q['unit'], q['cur']) for q in drawn}) > 1:
        raise BillError(f'{item_id}: these bars count in different units ({", ".join(q["said"] for q in drawn)}), and one scale cannot hold them')
    if percent and of not in (None, 100):
        raise BillError(f'{item_id}: the words say a percentage, and a percentage is out of 100. Set data.of to 100, or leave it out')
    most = max(r['n'] for r in rows)
    out = {'rows': rows, 'of': of, 'source': data['source']}
    if percent and (most > 100 or bill_truth.is_rise(said)):
        # A rise, or more than all of something, is not a part of a whole: a bar out of 100 would say it was.
        if not chart:
            raise BillError(f'{item_id}: {drawn[0]["said"]} is a rise or more than the whole, so no bar out of 100 can show it. Leave data off')
        return {**out, 'of': most}
    if percent:
        if min(r['n'] for r in rows) <= 0:
            raise BillError(f'{item_id}: a bar shows a share over 0%')
        # Fifty blocks of 2%, or twenty of 5% for an odd figure like 45%, or one solid bar for any other.
        return {**out, 'of': 100, 'block': next((worth for worth in (2, 5) if all(r['n'] % worth == 0 for r in rows)), 1)}
    whole = [q for q in bill_truth.wholes(headline, f'{body} {" ".join(r["label"] for r in rows)}')]
    if of is None and len(rows) == 1:
        # The headline that says "40 of 60" states its own whole.
        stated = bill_truth.wholes(headline, '')
        of = next((int(q['n']) for q in stated if q['n'] == q['n'].to_integral_value() and q['n'] > most), None)
    if of is None or of == most and len(rows) == 1:
        # A number that is its own whole draws no bars, so it takes any number its own words state.
        if chart and most > 0:
            return {**out, 'of': most}
        if len(rows) == 1 and most > 0:
            raise BillError(f'{item_id}: one full bar says nothing. Give the whole it is part of (data.of) and say it in words ("{rows[0]["n"]} of 60"), or leave data off')
        of = most
    elif not any(q['n'] == bill_truth.exact(of) for q in whole):
        raise BillError(f'{item_id}: data.of is the whole the bars are out of, and the slide\'s own words do not state {of}. Say it on the slide '
                        f'("{rows[0]["n"]} of {of}", "of the {of} staff"), or leave data.of out')
    if any(not isinstance(r['n'], int) or not 1 <= r['n'] <= limit for r in rows):
        raise BillError(blocks)
    if not isinstance(of, int) or not most <= of <= limit:
        raise BillError(f'{item_id}: data.of is the whole the bars are out of, a whole number up to {limit}')
    unit = drawn[0]['unit']
    if len(rows) == 1 and of != most:
        match = next(q for q in [*bill_truth.wholes(headline, ''), *whole] if q['n'] == bill_truth.exact(of))
        spoken = unit or next((name for name in bill_truth.MAGNITUDES.values() if re.search(rf'\b{name}\b', rows[0]['label'])), '')
        # "40 of 60 million" counts both in millions. Anywhere else the part and the whole each say their own unit.
        if match['unit'] != unit and (unit or not re.search(rf'\b{most}\s*(?:of|in|out of|/)', headline)):
            raise BillError(f'{item_id}: the part is {drawn[0]["said"]} and the whole is {match["said"]}, which are not counted in one unit')
        unit = match['unit'] or spoken
    if unit and unit not in rows[0]['label']:
        out['unit'] = unit
    if drawn[0]['cur']:
        out['cur'] = drawn[0]['cur']
    return {**out, 'of': of}


def _logos(facts, base, named, slot, item_id):
    """[(name, file)]: the companies a slide names, each by its own logo file in the piece's cover facts."""
    if named is None:
        return []
    sys.path.insert(0, str(ROOT / 'scripts' / 'covers'))
    import cover_facts
    cover = facts.get('cover') or {}
    known = {row.get('name'): row.get('logo') for row in [*(cover.get('rows') or []), *(cover.get('strip') or []),
                                                            *(facts.get('tools') or [])] if isinstance(row, dict)}
    if not isinstance(named, list) or not named or len(named) > slot.get('max', 4):
        raise BillError(f'{item_id}.logos is a list of up to {slot.get("max", 4)} companies the piece names')
    out = []
    for name in named:
        path = cover_facts.logo_path(base, known[name]) if known.get(name) else None
        if path is None:
            raise BillError(f'{item_id}: {name} has no logo file in the piece: name the company with its file in cover.rows, '
                            'cover.strip or tools, and put the file at that path or on a line of logos/SAME-AS.txt')
        out.append((name, path.resolve()))
    return out


def _held_to_sources(facts, slide, item_id) -> list[str]:
    """Refuse a slide whose words, marks or credit are not its sources'. Returns what a person must compare, one line each."""
    sys.path.insert(0, str(ROOT / 'scripts' / 'covers'))
    import bill_truth
    sources, text = facts.get('sources') or {}, slide['text']
    # The words a reader takes as this slide's claim: not the source line, the credit, the site or a prompt to type.
    claim = ' '.join(said for name, said in text.items() if slide['item']['slots'][name]['deck'] in ('glance', 'support', 'takeaway'))
    out = []
    data, quote = slide.get('data'), slide.get('quote')
    backed = sources[data['source']] if data else sources[quote['source']] if quote else None
    bill_truth.check_outlets(claim, [backed] if backed is not None else list(sources.values()), item_id)
    if data:
        bill_truth.check_figure_unit(claim, backed, f'{item_id}.headline_1')
        out.append(bill_truth.compare_figure(claim, backed))
        if data['of'] > max(row['n'] for row in data['rows']) or len(data['rows']) > 1:
            drawn = ' and '.join(f'{row["n"]:g}' for row in data['rows'])
            out.append(f'compare the drawing with the words: {drawn} drawn out of {data["of"]:g} {" ".join(part for part in (data.get("unit"), data["rows"][0]["label"]) if part)}'.rstrip())
    else:
        held = [bill_truth.figure_key(q) for q in bill_truth.quantities(quote['words'])] if quote else []
        loose = [q['said'] for q in bill_truth.quantities(claim) if not q['year'] and bill_truth.figure_key(q) not in held]
        if loose:
            out.append(f'compare with the piece\'s sources: the slide states {" and ".join(loose)} and names no source for it')
    marks = slide.get('logos') or []
    for name, path in [*marks, *([slide['company']] if slide.get('company') else [])]:
        whose = bill_truth.check_logo_file(name, path, item_id)
        note = bill_truth.check_mark(' '.join(text.values()), name, f'{item_id}.logos', [other for other, _ in marks])
        out += [line for line in (whose, note) if line]
    for name, photo in slide['images'].items():
        credit = photo.get('credit')
        if credit:
            out.append(f'open {credit["file_page"]} and check that it gives this picture as "{credit["line"]}"')
    if text.get('prompt'):
        # The prompt is the largest type on its page, so it says something the page has not said yet.
        again = bill_truth.repeated(text['prompt'], ' '.join([text.get('step_1', ''), quote['words'] if quote else '', text.get('works', '')]))
        if again:
            raise BillError(f'{item_id}.prompt says "{again}", which is already on the same slide. The largest words on a page say something new: '
                            'shorten the prompt or the quote, or choose another')
    if text.get('credit'):
        # The credit printed under a picture names whose it is on record.
        for photo in slide['images'].values():
            if photo.get('credit') and not bill_truth.credits(text['credit'], photo['credit']['line']):
                raise BillError(f'{item_id}.credit says "{text["credit"]}", and the picture on record is "{photo["credit"]["line"]}": name its artist as the record does')
    return out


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
    sys.path.insert(0, str(ROOT / 'scripts' / 'covers'))
    import bill_truth
    import cover_facts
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
                elif role == 'logos':
                    slide['logos'] = _logos(facts, base, row.get(name), slot, item_id)
                elif role == 'photo':
                    record = pictures.get(name)
                    if record is None and slot.get('optional'):
                        continue
                    if not isinstance(record, dict) or not _plain(record.get('src')):
                        raise BillError(f'{item_id}.{name} needs the story\'s own picture (library.images.{item_id}.{name}.src), never a sample')
                    src = (base / record['src']).resolve()
                    if not src.is_file():
                        raise BillError(f'{item_id}.{name}: the picture is missing: {src}')
                    position = record.get('position', [50, 50])
                    if (not isinstance(position, list) or len(position) != 2
                            or not all(isinstance(v, (int, float)) and 0 <= v <= 100 for v in position)):
                        raise BillError(f'{item_id}.{name}: position is x and y percentages between 0 and 100')
                    if not isinstance(record.get('cutout', False), bool):
                        raise BillError(f'{item_id}.{name}: cutout is true for an object cut out on nothing, else leave it off')
                    try:
                        credit = cover_facts.still_credit(src, record)
                    except ValueError as error:
                        raise BillError(f'{item_id}.{name}: {error}') from None
                    slide['images'][name] = {'src': src, 'position': position, 'cutout': record.get('cutout', False), 'credit': credit}
                elif role in ('data', 'meter'):
                    continue
                else:
                    said = row.get(name)
                    if said is None and slot.get('optional'):
                        continue
                    if not _plain(said):
                        raise BillError(f'{item_id} needs its {name} from the piece (library.{item_id}.{name} in the cover facts)')
                    if len(_plain(said)) > slot['max_chars']:
                        raise BillError(f'{item_id}.{name} is {len(_plain(said))} characters; the slot holds {slot["max_chars"]}' + (
                            '. The room is fixed, and the outlet must still be the one its entry in sources names: print the month in place of the day, or, '
                            'where the publisher signs itself with a shorter name, use that name here and in the entry' if slot.get('deck') == 'source' else ''))
                    slide['text'][name] = _plain(said)
            except BillError as error:
                problems.append(str(error))
        try:
            if 'data' in item['slots']:
                slide['data'] = _data(facts, row, item['slots']['data'], item_id, slide['text'])
            # The outlet and the date printed on a slide are the named source's own, whether they stand by a quote or a number.
            backed = (slide.get('quote') or slide.get('data') or {}).get('source')
            if slide['text'].get('source') and backed:
                _outlet(facts, slide['text']['source'], backed, item_id)
                if slide.get('quote'):
                    slide['quote']['outlet'] = slide['text']['source']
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
            try:
                if not isinstance(mark, str) or not bill_truth.clause_at(body, mark, f'{item_id}.mark'):
                    problems.append(f'{item_id}.mark is the words of its support line that take the heavier weight')
            except bill_truth.Untrue as error:
                problems.append(str(error))
            slide['mark'] = mark
        if item_id in ('carousel-nb-document', 'carousel-nb-why'):
            # Beside a headline too short for the measure stands the company that headline names, and never another one. A
            # headline that names two takes neither: one of the two would stand beside the wrong one.
            headline, cover = slide['text'].get('headline_1', ''), facts.get('cover') or {}
            named = {known['name']: known for known in [*(facts.get('tools') or []), *(cover.get('strip') or []), *(cover.get('rows') or [])]
                     if isinstance(known, dict) and known.get('logo') and known.get('name') and bill_truth.named_in(headline, known['name'])}
            if len(named) == 1 and not bill_truth.others_named(headline, list(named)):
                (name, known), = named.items()
                path = cover_facts.logo_path(base, known['logo'])
                if path:
                    slide['company'] = (name, path.resolve())
        try:
            slide['compare'] = _held_to_sources(facts, slide, item_id)
        except (BillError, bill_truth.Untrue) as error:
            problems.append(str(error))
        if 'body_1' in item['slots'] and item['slots']['body_1'].get('optional') and item_id.endswith('-why') \
                and 'body_1' not in slide['text'] and not slide.get('data') and not slide['images'] and not slide.get('logos'):
            problems.append(f'{item_id} needs a support line (body_1), the piece\'s own sourced bars (data), its picture or its logos: a '
                            'why slide with none leaves the page empty')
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


def _typeset(text):
    """Printer's quotes and apostrophes, as the covers set them (news_bill.typeset). Only the drawing changes."""
    sys.path.insert(0, str(ROOT / 'scripts' / 'covers'))
    import news_bill
    return news_bill.typeset(text)


def _clause(text, clause):
    """(start, end) of a clause of the slide's words, whole words only. slides() has refused one that is not there."""
    sys.path.insert(0, str(ROOT / 'scripts' / 'covers'))
    import bill_truth
    return bill_truth.clause_at(text, clause, 'the marked clause')


def _marked(text, clause):
    sys.path.insert(0, str(ROOT / 'scripts' / 'covers'))
    import news_bill
    text, clause = _typeset(text), _typeset(clause) if clause else clause
    if not clause:
        return escape(text)
    at, stop = _clause(text, clause)
    end = news_bill.mark_end(text, stop)
    return escape(text[:at]) + f'<span class="mk">{escape(text[at:end])}</span>' + escape(text[end:])


def _heavy(text, clause):
    text, clause = _typeset(text), _typeset(clause) if clause else clause
    if not clause:
        return escape(text)
    at, stop = _clause(text, clause)
    return escape(text[:at]) + f'<b>{escape(text[at:stop])}</b>' + escape(text[stop:])


MOST_BLOCKS = 60  # more than this in one row are too thin to count, so they are drawn as one bar


def solid(of: int, worth: int = 0) -> bool:
    """Whether a number is drawn as one bar: a percentage no 2% or 5% block divides, or more units than a row can show."""
    return worth == 1 or of // max(1, worth) > MOST_BLOCKS


def bars(n: int, of: int, worth: int = 0) -> str:
    """One block for one real unit (or for `worth` hundredths of a percentage), in the page's ink and in one row, so the
    solid part ends where the scale under it says. The first n are solid and the rest are the same block in outline, so
    the part and the whole both read, at phone size and in grey. A number that blocks cannot show is one bar, filled to
    exactly n of the whole."""
    shapes = ''
    if solid(of, worth):
        line, box = 6, 'x="0" y="0" width="100%" height="100%"'
        shapes = (f'<svg {box}><rect width="100%" height="100%" fill="none" stroke="currentColor" stroke-width="{line * 2}"/></svg>'
                  f'<rect width="{n / of * 100:.4f}%" height="100%"/>')
    else:
        count, lit = of // max(1, worth), n // max(1, worth)
        pitch = 100 / (count - .12)
        wide = pitch * .88
        # An outline is drawn twice as thick as it shows: the block's own box cuts off the half that would lie outside it.
        line = 6 if count > 30 else 8
        for i in range(count):
            box = f'x="{i * pitch:.4f}%" y="0" width="{wide:.4f}%" height="100%"'
            shapes += (f'<rect {box}/>' if i < lit else
                       f'<svg {box}><rect width="100%" height="100%" fill="none" stroke="currentColor" stroke-width="{line}"/></svg>')
    return f'<svg class="dev" role="img" aria-label="{n} of {of}" fill="currentColor">{shapes}</svg>'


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
    # The tile's empty margin is left outside the page's own: the box holds the mark's ink (x 26 to 671, y 37.5 to
    # 664.25 of 700), and carousel.css .s3h hangs the tile round it. The drawing is not touched.
    if 'viewBox="0 0 700 700"' not in svg or 'x="26" y="35" width="645" height="631.237"' not in svg:
        raise BillError('the S3h mark moved in its tile. Check how the News Bill close places it.')
    return svg.replace('<svg ', '<svg class="s3h" role="img" aria-label="Make Your Mind Up" ', 1)


def _logo(path, style):
    """A company's own mark from the piece's logo file, drawn in the ink of the ground it sits on."""
    import mimetypes
    kind = mimetypes.guess_type(path.name)[0] or 'application/octet-stream'
    uri = f'data:{kind};base64,' + base64.b64encode(path.read_bytes()).decode('ascii')
    return f'style="--logo:url({uri});{style}"'


def _aspect(path) -> float:
    """A logo file's width over its height, from its own view box or its pixels."""
    if path.suffix.casefold() == '.svg':
        box = re.search(r'viewBox="([^"]+)"', path.read_text(encoding='utf-8'))
        if not box:
            raise BillError(f'{path.name} has no view box to size it by')
        _, _, w, h = (float(v) for v in re.split(r'[\s,]+', box.group(1).strip()))
    else:
        from PIL import Image
        with Image.open(path) as image:
            w, h = image.size
    return w / h


def _company(name, path):
    """A company's mark that waits to stand beside a line too short for the measure (bill-fit.js, data-beside)."""
    return (f'<div class="mask" id="company" hidden role="img" aria-label="{escape(name)}" data-shape="{_aspect(path):.4f}" '
            + _logo(path, '') + '></div>')


def _companion(slide):
    """The story's own company for a slide whose headline may stop short, or nothing."""
    lead = slide.get('company')
    return {'beside': 'data-beside="company" data-share=".5"' if lead else '', 'company': _company(*lead) if lead else ''}


def _picture(photo, least, pad='0 60px 40px', stand=''):
    """The story's picture: a photograph runs to the page's edges, an object cut out on nothing stands on the ground."""
    x, y = photo['position']
    src = escape(photo['src'].as_uri())
    if photo.get('cutout'):
        return (f'<div class="grow {stand}" data-give="{least}" style="min-height:{least}px;padding:{pad};display:flex"><div style="position:relative;flex:1 1 0">'
                f'<img class="ph abs cut" src="{src}" style="inset:0;object-position:{x}% {y}%"></div></div>')
    return (f'<div class="grow" data-give="{least}" style="min-height:{least}px;position:relative"><img class="ph abs" src="{src}" '
            f'style="inset:0;object-position:{x}% {y}%"></div>')


def _ticks(of, unit, worth=0, cur=''):
    """The scale under the blocks: nothing, a third, two thirds and the whole when they are whole units, else the ends. The
    unit is the row's own label as it was typed, or none. A percentage's scale says what one block is worth, or marks the
    half of a solid bar."""
    if worth:
        middle = '50%' if solid(of, worth) else f'1 block = {worth}%'
        return ('<div class="abs" style="left:0;top:0">0</div><div class="abs" style="left:50%;top:0;transform:translateX(-50%);'
                f'white-space:nowrap">{middle}</div><div class="abs" style="right:0;top:0">100%</div>')
    steps = next((n for n in (3, 4, 2) if of % n == 0 and of // n > 1), 1)
    out = ''
    for i in range(steps + 1):
        side = 'left:0' if i == 0 else 'right:0' if i == steps else f'left:{i / steps * 100:.3f}%;transform:translateX(-50%)'
        said = f'{escape(cur)}{of // steps * i}' + (f' {escape(unit)}' if i == steps and unit else '')
        out += f'<div class="abs tick" style="{side};top:0;white-space:nowrap">{said}</div>'
    return out


def _rows(data):
    """The piece's bars, filling the page under the words: each bar's label at the left and its number at the right."""
    out, cur, unit = '', escape(data.get('cur', '')), f' {data["unit"]}' if data.get('unit') else ''
    for row in data['rows']:
        value = f'{row["n"]}%' if data.get('block') else (f'{cur}{row["n"]} of {cur}{data["of"]}' if len(data['rows']) == 1 and data['of'] > row['n'] else f'{cur}{row["n"]}') + unit
        label = (f'<div class="lab" style="flex:0 0 auto;margin:26px 0 14px;display:flex;justify-content:space-between;white-space:nowrap">'
                 f'<span>{escape(_typeset(row["label"]))}</span><span>{value}</span></div>' if row['label'] else '')
        out += f'{label}<div class="grow" style="min-height:90px;max-height:300px{"" if label else ";margin-top:34px"}">{bars(row["n"], data["of"], data.get("block", 0))}</div>'
    if data.get('block', 1) > 1:
        out += f'<div class="lab" style="flex:0 0 58px;margin-top:14px">1 block = {data["block"]}%</div>'
    least = 84 + sum(130 + (100 if row['label'] else 0) for row in data['rows']) + (72 if data.get('block', 1) > 1 else 0)
    return f'<div class="grow col pad" data-give="{least}" style="padding-bottom:84px">{out}</div>'


def _source_row(source):
    """The publisher at the left, its date at the right, from the one source line the piece records. A line that names no
    date parts at its first comma."""
    sys.path.insert(0, str(ROOT / 'scripts' / 'covers'))
    import cover_facts
    at = next((hit.start() for hit in cover_facts.WHEN.finditer(source) if any(hit.groups()[i] for i in (0, 2, 3))), 0)
    name, when = (source[:at].rstrip(' ,'), source[at:]) if at else source.partition(', ')[::2]
    return f'<span>{escape(_typeset(name))}</span>' + (f'<span style="font-weight:480">{escape(_typeset(when))}</span>' if when else '')


# The evidence slide's two bands share the room their words leave. The first share that leaves neither with an empty band
# over the deck check's limit is drawn: a one-line headline needs its band low, a two-line one needs the paper taller.
SPLITS = (2, 1.4, 1)


# px of the band the meter and its number stand in, the largest first. One is drawn on every numbered slide of a set: a
# meter twice the size of the last one says this reason is twice the reason.
LEVELS = (686, 560, 460, 380, 290)
# Tried only where none of those suits every slide.
BETWEEN = (620, 520, 490, 430, 400, 330)


def _tried(browser, page_html, work, layout):
    """(what the deck check finds in one page, how well its words stand: their size, less any empty band), or None when the
    page's own fit refuses it."""
    page = browser.new_page(viewport={'width': CANVAS[0], 'height': CANVAS[1]}, device_scale_factor=1, offline=True)
    try:
        (work / 'try.html').write_text(page_html, encoding='utf-8')
        page.goto((work / 'try.html').as_uri())
        page.evaluate('window.coverReady')
        page.screenshot(path=str(work / 'try.png'))
        found = layout.measure(work / 'try.png')
        capitals, support = page.evaluate("""() => [[...document.querySelectorAll('.hl .ln')].map(e => e.offsetHeight),
            [...document.querySelectorAll('.say')].map(e => parseFloat(getComputedStyle(e).fontSize))]""")
        size = sum(capitals) / max(1, len(capitals)) + sum(support[:1])
        return layout.card_problems(1, found), size - 12 * max(0, found['tallest_empty_band_pct'] - 4.5)
    except Exception:  # the page's own refusal: the real draw says it in words
        return None
    finally:
        page.close()
        (work / 'try.png').unlink(missing_ok=True)
        (work / 'try.html').unlink(missing_ok=True)


def _level(browser, slides_of, facts, colour, held, work, layout):
    """The one height every numbered slide of the set can take its meter at, or None when there is none. Of several, the
    one that leaves the words largest and no band empty; of two alike, the taller."""
    best = None
    for height in (*LEVELS, *BETWEEN) if len(slides_of) > 1 else ():
        if best and height not in LEVELS:
            break
        total = 0
        for n, slide in slides_of:
            tried = _tried(browser, document(slide, facts, colour, 0, *held(n), level=height), work, layout)
            if tried is None or tried[0]:
                break
            total += tried[1]
        else:
            if best is None or total > best[0] + 1:
                best = (total, height)
    return best and best[1]


def _split(browser, slide, facts, colour, index, cap, hold, work, layout) -> float:
    if not slide['item']['id'].endswith('-document'):
        return SPLITS[0]
    for split in SPLITS:
        tried = _tried(browser, document(slide, facts, colour, index, cap, hold, split), work, layout)
        if tried is None:
            return SPLITS[0]
        if not any('empty' in one for one in tried[0]):
            return split
    return SPLITS[0]


def document(slide: dict, facts: dict, colour: str, index: int = 0, cap: int = CAP, hold: bool = False, split: float = SPLITS[0],
             level: int | None = None) -> str:
    """One slide as a page. Every word is escaped; the template supplies the layout and nothing else. `hold` keeps every
    line of the headline at the cap or under it. `split` is how much more of the room to spare the headline's band takes
    than the quote's paper (carousel-nb-document). `level` is the height a set's numbered slides share for their meters."""
    sys.path.insert(0, str(ROOT / 'scripts' / 'covers'))
    import bill_truth
    item, text = slide['item'], slide['text']
    data = {name: escape(_typeset(said)) for name, said in text.items()}
    data['cap'], data['hold'], data['split'] = str(cap), 'data-hold' if hold else '', str(split)
    for name, slot in item['slots'].items():
        if slot.get('optional') and slot['role'] not in ('data', 'meter', 'photo', 'logos'):
            data.setdefault(name, '')
    ground = item['ground']
    if ground == 'alternate':
        ground = 'series' if index % 2 == 0 else 'cream'
    if 'quote' in slide:
        before, after = slide['quote'].get('cut') or (False, False)
        words = _typeset(slide['quote']['words'])
        for phrase in slide['quote'].get('keep') or []:
            words = bill_truth.held(words, _typeset(phrase))
        data['quote'] = _marked(words, slide['quote']['mark'])
        if before or after:
            data['quote'] = '\u201c' + '\u2026' * before + data['quote'] + '\u2026' * after + '\u201d'
    if 'body_1' in text and item['slots']['body_1']['role'] == 'body':
        data['body_1'] = _heavy(text['body_1'], slide.get('mark'))
    logos = slide.get('logos') or []
    if item['id'] == 'carousel-nb-chart':
        # The figure is the first word of the glance line; any words after it are a second bill under it, or finish the
        # figure's own line when they are too short to fill one ("50% AI", "8 of 10"). The piece's company mark stands beside the
        # figure when it gives one. The bars draw the number those words state.
        figure, _, rest = _typeset(text['headline_1']).partition(' ')
        if len(rest) <= 3 or rest.casefold().startswith('of ') and len(rest) <= 6:
            figure, rest = f'{figure} {rest}'.strip(), ''
        # A part of a whole stands on a band of the series colour, over its scale. A number that is the whole has no scale to
        # draw, so nothing is drawn for it, whatever it is: "$2.7 billion" is no count of blocks.
        shown = slide['data']
        part = shown['rows'][0]['n'] < shown['of']
        worth = shown.get('block', 0)
        # Blocks say something only where there is a part and a whole. A number that is the whole is already the figure, so
        # its height goes to the figure and to the words, which stand on a band of the series colour.
        scale = '' if not part else (f'<div class="grow under" data-give="100" style="margin-top:88px;min-height:100px">{bars(shown["rows"][0]["n"], shown["of"], worth)}</div>'
                 f'<div class="lab" data-scale style="flex:0 0 58px;margin-top:14px;position:relative">{_ticks(shown["of"], _typeset(" ".join(part for part in (shown.get("unit"), shown["rows"][0]["label"]) if part)), worth, shown.get("cur", ""))}</div>')
        # The company's mark stands beside the figure as it does on the covers, where the figure leaves its line short. A
        # headline whose every line fills the measure leaves it no room, and the receipt says it was left out.
        data.update(part='part' if part else '',
                    lines=''.join(f'<span class="ln">{escape(line)}</span>' for line in (figure, rest) if line),
                    beside='data-beside="company" data-share=".5"' if logos else '', company=_company(*logos[0]) if logos else '',
                    )
        said = lambda size, room, top, tall='', most=3: (f'<div class="slab say" data-flush {tall} data-field="support line" data-fit="{size}" data-min="52" data-room="{room}" data-lines="{most}" '
                                        f'style="margin-top:{top}px;flex:0 0 auto">{data["body_1"]}</div>')
        source = (f'<div class="lab" data-row style="flex:0 0 auto;margin-top:18px;display:flex;justify-content:space-between;white-space:nowrap">'
                  f'{_source_row(text["source"])}</div>' if text.get('source') else '')
        # A figure of one line leaves half the page, so its words are set larger and on more lines to use it.
        data['under'] = (scale + said(78, 180, 34) + source if part else
                         f'<div class="onseries col" style="flex:1 0 auto;min-height:330px;margin:60px -86px -84px;padding:52px 86px 84px;justify-content:center">'
                         f'{said(118, 300, 0, "data-tall") if rest else said(160, 580, 0, "data-tall data-use=.9", 4)}{source}</div>')
    if item['id'] in ('carousel-nb-document', 'carousel-nb-howto-step'):
        data['source'] = _source_row(text['source'])
    if item['id'] == 'carousel-nb-document':
        data.update(_companion(slide))
    if 'why' in slide:
        n, of = slide['why']['n'], slide['why']['of']
        photo = slide['images'].get('photo_1')
        visual = ''
        if photo:
            visual = _picture(photo, 300)
        elif logos:
            # bill-fit.js sets the marks: each by its own ink and the same area, in the one or two rows that fill the measure.
            each = ''.join(f'<div class="mask" role="img" aria-label="{escape(name)}" data-shape="{_aspect(path):.4f}" ' + _logo(path, '') + '></div>'
                           for name, path in logos)
            visual = f'<div class="onink" data-logos style="flex:0 0 auto;padding:60px 86px 84px">{each}</div>'
        lower = ''
        if 'body_1' in text:
            lower += (f'<div class="slab say" data-field="support line" data-flush data-fit="{84 if visual or slide.get("data") else 92}" data-min="52" '
                      f'data-room="{200 if visual or slide.get("data") else 330}" data-lines="4" style="margin-top:34px">{data["body_1"]}</div>')
        if slide.get('data') and not visual:
            visual = _rows(slide['data'])
        # One block of the meter is the same size whatever the ladder's length, up to five; longer ladders share the width.
        full = bool(visual or slide.get('data'))
        data.update(meter=meter(n, of), number=str(n), lower=lower, visual=visual, foot='20px' if slide.get('data') else '46px' if visual else '86px',
                    meter_width=f'{round(560 * of / 5) if full and of < 5 else 560}px',
                    # The marks' band and the bars are as tall as they need to be, so the meter over the words takes the room that is left.
                    # It stops where a wide digit meets the side of its box, so the number and its blocks end on one line; the words take the rest.
                    meter_give='290', words='0' if photo or slide.get('data') else '1',
                    band='flex:0 0 290px' if photo else 'flex:1 1 290px;min-height:290px' if slide.get('data')
                    else f'flex:1000 1 {290 if full else 0}px;min-height:290px;max-height:686px')
        if level:
            # The blocks keep one shape and one size on every numbered slide of the set.
            tall = level - 126
            data.update(band=f'flex:0 0 {level}px', meter_give=str(level), meter_width=f'{min(560, round(of * .5 * tall + .24 * tall))}px')
        data.update(_companion(slide) if not logos else {'beside': '', 'company': ''})
    if item['id'] == 'carousel-nb-close':
        data['s3h'] = _s3h()
    if 'credit' in item['slots']:
        data['credit'] = (f'<div class="band pad lab c" style="padding-top:20px;padding-bottom:84px;font-weight:480">{data["credit"]}</div>'
                          if data.get('credit') else '')
    if 'counter' in item['slots']:
        data['counter'] = f'<div class="lab c" style="margin-bottom:24px">{data["counter"]}</div>' if data.get('counter') else ''
    if 'prompt' in text:
        data['prompt'] = '&ldquo;' + data['prompt'] + '&rdquo;'
    if item['id'] == 'carousel-nb-howto-step':
        marks = ''.join(f'<div class="mask" role="img" aria-label="{escape(name)}" ' + _logo(path, 'flex:0 0 76px;height:76px') + '></div>'
                        for name, path in logos)
        data['works'] = (f'<div class="lab" style="flex:0 0 auto;margin-top:44px;display:flex;align-items:center;justify-content:space-between">'
                         f'<span>{data["works"]}</span><span style="display:flex;gap:28px">{marks}</span></div>' if data.get('works') else '')
    if item['id'] == 'carousel-nb-news-item':
        # An object stands on the other ground, so the slide has one block of picture whatever the object's shape.
        data['photo_1'] = _picture(slide['images']['photo_1'], 460, '44px 60px 0', 'oncream' if ground == 'series' else 'onseries')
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


def inside_cap(out_dir: Path) -> int:
    """The tallest inside capital: the drawn cover's headline over 1.32, so the cover stays the biggest thing in the deck."""
    cover = out_dir / 'carousel' / 'slide-01.png'
    if not cover.is_file():
        return CAP
    sys.path.insert(0, str(ROOT / 'scripts'))
    import carousel_layout
    head = carousel_layout.measure(cover)['headline_px']
    return max(96, min(230, int(head / 1.32))) if head else CAP


# What a maker can change, for each fault of the page's own that its words or its pictures decide.
CURES = {'why': 'add a line of body text, use a picture, or name one company', 'document': 'quote a shorter or longer run of the source, or highlight fewer words of it',
         'chart': 'write a longer support line, or add the source line'}


def _cured(template, found):
    """A layout finding with what to change on this slide, where the finding is about room the words left."""
    cure = CURES.get(template.rsplit('-', 1)[-1])
    return f'{found}. What to change: {cure}' if cure and 'empty' in found else found


def draw(drawn: list[dict], facts: dict, out_dir: Path, set_name: str = '', first: int = 2, cap: int | None = None, hold: tuple = ()) -> list[dict]:
    """Draw each slide to carousel/slide-NN.png, checking the fitted page as it is drawn. Returns one record a slide.
    `hold` names the slides whose headline keeps to `cap` on every line; the others may land a little over their own."""
    from playwright.sync_api import Error as BrowserError, sync_playwright
    sys.path.insert(0, str(ROOT / 'scripts'))
    import carousel_layout
    bars_set = carousel_layout.bars()
    body_ink = bars_set['body']['body_min_ink_px']
    colour, own = series_colour(facts, set_name), inside_cap(out_dir) if cap is None or hold else cap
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
            keeps = lambda n: (cap if n in hold else own, n in hold)
            numbered = [(n, slide) for n, slide in enumerate(drawn, first) if 'why' in slide]
            level = _level(browser, numbered, facts, colour, keeps, work, carousel_layout)
            for n, slide in enumerate(drawn, first):
                index = 0
                if slide['item']['ground'] == 'alternate':
                    index, news = news, news + 1
                page_file = work / f'slide-{n:02d}.html'
                held = keeps(n)
                split = _split(browser, slide, facts, colour, index, *held, work, carousel_layout)
                page_file.write_text(document(slide, facts, colour, index, *held, split, level), encoding='utf-8')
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
                    if page.evaluate("document.querySelectorAll('[data-logos]').length"):
                        # A row of marks is centred by what is seen of it: a mark whose foot runs wider than its letter
                        # (Amazon's smile) otherwise leaves its row to one side.
                        off = [line for line in carousel_layout.measure(output)['lines'] if abs(line['centre_offset']) > 12]
                        moved = page.evaluate("""lines => {
                            let moved = false;
                            for (const row of document.querySelectorAll('[data-logos] > div')) {
                                const r = row.getBoundingClientRect(), line = lines.find(l => l.y[0] >= r.top - 4 && l.y[1] <= r.bottom + 4);
                                if (!line) continue;
                                // Its marks then stand together on the centre: one pushed off its margin alone reads as a slip.
                                row.style.justifyContent = 'center';
                                row.style[line.centre_offset > 0 ? 'marginRight' : 'marginLeft'] = 2 * Math.abs(line.centre_offset) + 'px';
                                const each = [...row.children], gaps = parseFloat(getComputedStyle(row).columnGap) * (each.length - 1);
                                const fits = (row.clientWidth - gaps) / each.reduce((sum, mark) => sum + mark.offsetWidth, 0);
                                if (fits < 1) for (const mark of each) mark.style.zoom = fits;
                                moved = true;
                            }
                            return moved;
                        }""", off)
                        if moved:
                            page.screenshot(path=str(output))
                    marks = page.evaluate("""() => [...document.querySelectorAll('.mask, .s3hbox')].map(e => {
                        const r = e.getBoundingClientRect();
                        return {name: e.getAttribute('aria-label') || 'closing', logo: e.className === 'mask',
                                left: r.left, top: r.top, right: r.right, bottom: r.bottom};
                    })""")
                    scrap, why = page.evaluate("[document.body.dataset.scrap || '', document.body.dataset.scrapWhy || '']")
                    small = {'print': 'beside these words its own lettering would be too small to read', 'size': 'beside this figure it would stand under 40% of '
                             'the figure\'s height'}.get(why, '') + '. Its symbol may fit where its wordmark does not'
                    gone = [name for name, _ in slide.get('logos') or [] if name not in [m['name'] for m in marks]]
                    left_out = [f'the {name} logo is left out: ' + (small if name == scrap else 'the headline fills the whole line')
                                for name, _ in slide.get('logos') or [] if name not in [m['name'] for m in marks]]
                    # Two labels of a scale that touch read as one number, and a wrong one.
                    crowded = page.evaluate("""() => [...document.querySelectorAll('[data-scale]')].some(scale => {
                        const all = [...scale.children].map(e => e.getBoundingClientRect()).sort((a, b) => a.left - b.left);
                        return all.some((r, i) => i && r.left - all[i - 1].right < 24);
                    })""")
                except BrowserError as error:
                    reason = str(error).split('\n')[0]
                    problems.append(f'slide {n} ({slide["template"]}): {(reason[reason.find("Error: ") + 7:] if "Error: " in reason else reason).replace("this cover", "this slide")}')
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
                # The deck check's own bars on the drawn pixels, here where the slide can still be changed: an empty band,
                # the 35 px of ink a line of type needs, the centring (config/carousel-layout.json). A company mark's own
                # lettering is held to the same floor and named, so nobody hunts for it in the words.
                card = carousel_layout.measure(output)
                within = lambda line, m: (line['y'][0] >= m['top'] - 4 and line['y'][1] <= m['bottom'] + 4
                                          and line['x'][0] >= m['left'] - 8 and line['x'][1] <= m['right'] + 8)
                tiny = [line for line in card['lines'] if body_ink // 2 <= line['height'] < body_ink]
                faint = [m['name'] for m in marks if m['logo'] and any(within(line, m) for line in tiny)]
                for name in dict.fromkeys(faint):
                    problems.append(f'slide {n} ({slide["template"]}): the {name} logo has lettering too small to read at phone size: use its symbol')
                said = [line['height'] for line in card['lines'] if not line['mark'] and body_ink // 2 <= line['height'] < bars_set['headline_min_px']
                        and not any(m['logo'] and within(line, m) for m in marks)]
                card['smallest_body_ink_px'] = min(said) if said else None
                problems += [f'slide {n} ({slide["template"]}): {_cured(slide["template"], found.split(": ", 1)[1])}' for found in carousel_layout.card_problems(n, card)
                             if 'outside the safe box' not in found]
                for m in marks:
                    if m['left'] < SAFE[0] - .5 or m['right'] > SAFE[2] + .5 or m['top'] < SAFE[1] - .5 or m['bottom'] > SAFE[3] + .5:
                        problems.append(f'slide {n} ({slide["template"]}): the {m["name"]} {"logo" if m["logo"] else "mark"} is outside the safe box (80 px in '
                                        f'from every edge), at x {m["left"]:.0f} to {m["right"]:.0f}, y {m["top"]:.0f} to {m["bottom"]:.0f}')
                if outside:
                    worst = outside[0]
                    problems.append(f'slide {n} ({slide["template"]}): words outside the safe box (80 px in from every edge), at x '
                                    f'{worst["left"]:.0f} to {worst["right"]:.0f}, y {worst["top"]:.0f} to {worst["bottom"]:.0f}')
                if crowded:
                    problems.append(f'slide {n} ({slide["template"]}): the labels of the scale run into each other: use a shorter unit in data.rows label')
                if spill:
                    problems.append(f'slide {n} ({slide["template"]}): the words do not fit the page at their smallest size')
                records.append({'slide': n, 'template': slide['template'], 'file': f'carousel/slide-{n:02d}.png',
                                'sha256': hashlib.sha256(output.read_bytes()).hexdigest(),
                                'headline_px': card['headline_px'],
                                'smallest_type_px': round(min(sizes), 1) if sizes else None,
                                **({'credits': found} if (found := [v['credit'] for v in slide['images'].values() if v.get('credit')]) else {}),
                                **({'notes': left_out} if left_out else {}),
                                **({'data': slide['data']} if slide.get('data') else {}),
                                **({'why': slide['why'], 'meter_band_px': level} if slide.get('why') else {}),
                                **({'compare': kept} if (kept := [line for line in slide.get('compare') or [] if not any(line.startswith((f'the {name} mark', f'the logo file recorded for {name} ')) for name in gone)]) else {}),
                                **({'quote_source': slide['quote']['source'],
                                    'quote': {**{key: slide['quote'].get(key, '') for key in ('words', 'outlet', 'source_entry', 'address')},
                                              **{key: slide['quote'][key] for key in ('cut', 'source_line') if slide['quote'].get(key)}}} if slide.get('quote') else {})})
        finally:
            browser.close()
    for leftover in work.glob('*.html'):
        leftover.unlink()
    work.rmdir()
    # A line may land a little over the cap. The deck check compares the cover's headline with the middle one of the
    # slides', so where too many land high, as few as put that right are drawn once more, held a few px under the tallest
    # capital the check allows: the ones already nearest to it. The close's tallest line is the brand's own name, which keeps its size.
    cover = target / 'slide-01.png'
    heads = sorted((r['headline_px'], r['slide']) for r in records if r['headline_px'])
    if cap is None and not problems and heads and cover.is_file():
        head, middle = carousel_layout.measure(cover)['headline_px'], len(heads) // 2
        tallest = max(96, int((head - 2) / bars_set['cover']['headline_ratio']))
        if head and heads[middle][0] > tallest:
            close = {r['slide'] for r in records if r['template'].endswith('-close')}
            low, high = sum(px <= tallest for px, _ in heads), [n for px, n in heads if px > tallest and n not in close]
            return draw(drawn, facts, out_dir, set_name, first, tallest - 3, tuple(high[:middle + 1 - low]))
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
                        'images': {k: str(v['src']) for k, v in s['images'].items()},
                        **({'credits': found} if (found := [v['credit'] for v in s['images'].values() if v.get('credit')]) else {})}
                       for s in drawn]}
    (out_dir / 'library-pack.json').write_text(json.dumps(pack, indent=1, ensure_ascii=False), encoding='utf-8')
    if pack_only:
        return set_name, []
    return set_name, draw(drawn, facts, out_dir, set_name)
