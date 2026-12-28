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
- A number is set large, and a bar is drawn under it only where the piece names the whole in a field of its own: `data`
  {"rows": [{"n"}], "source", "sentence", "whole": {"words", "number", "unit"}}. Nothing is worked out from a sentence.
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
    art, given = facts.get('image_led') or {}, own or {}
    mine = proof.get('source') == source
    alts = [bill_truth.alt_line(proof.get('alt'), sources[source], art.get('proof_caption')), art.get('proof_sentence')] if mine else []
    # A slide that quotes the cover's own source may lean on the sentence the cover records for it, where that holds its words.
    sentence = given.get('sentence') if own is not None else art.get('proof_sentence')
    confirmed = given.get('cut_confirmed') if own is not None else art.get('proof_cut_confirmed')
    try:
        if not bill_truth.clause_at(words, mark, f'{item_id}.quote.mark'):
            raise BillError(f'{item_id}: the marked clause must be words from the quote')
        keep = [_plain(phrase) for phrase in ([own.get('keep')] if isinstance(own.get('keep'), str) else own.get('keep') or [])] if own else []
        for phrase in keep:
            if not bill_truth.clause_at(words, phrase, f'{item_id}.quote.keep'):
                raise BillError(f'{item_id}: quote.keep names words that stay on one line, and "{phrase}" is not in the quote')
        # A quote that is part of the sentence on record says so, as a shortened one on a cover does.
        known = bill_truth.whole_of(words, f'{item_id}.quote.words' if own is not None else 'image_led.proof_quote', sentence, sources[source], alts, confirmed)
    except bill_truth.Untrue as error:
        raise BillError(str(error)) from None
    if len(mark) > .6 * len(words):
        raise BillError(f'{item_id}: the marked clause covers {len(mark) / len(words):.0%} of the quote and the most is 60%: '
                        'name fewer words, so the highlight points at something')
    title, address = cover_facts.source_entry(sources[source])
    return {'words': words, 'mark': mark, 'source': source, 'source_entry': title, 'address': address, 'sentence': known['whole'],
            'cut': known['cut'], 'left_out': known['left_out'], 'by': _plain(given.get('by') if own is not None else art.get('proof_by')), **({'keep': keep} if keep else {})}


def _cuts(quote):
    """Where the slide's quote takes three dots, by the covers' own rule."""
    import news_bill
    return news_bill.cuts({'cut': quote.get('cut') or (False, False), 'whole': quote.get('sentence') or quote['words']})


def _said(quote) -> str:
    """The quote as the slide prints it: always in quotation marks, with three dots wherever the source's words were left out."""
    before, after = _cuts(quote)
    return '\u201c' + '\u2026' * before + quote['words'] + '\u2026' * after + '\u201d'


def _outlet(facts, line, source, item_id, by=None):
    """The outlet and date printed beside a quote or a number, held to the named source's own entry."""
    sys.path.insert(0, str(ROOT / 'scripts' / 'covers'))
    import cover_facts
    wrong = cover_facts.source_mismatch(line, (facts.get('sources') or {})[source], by)
    if wrong:
        raise BillError(f'{item_id}.source: {wrong}. Write the line from that entry, or correct the entry if the page says otherwise')


def compare_with(records: list[dict]) -> list[str]:
    """What a person compares on every carousel, whatever it says: each quote, figure and picture with the page it is from."""
    return [f'slide {r["slide"]}: {line}' for r in records for line in r.get('compare') or []]


def remember(folder):
    """Keep where these slides were drawn, so a copy of one is known by its sha256 (scripts/covers/bill_cards.py)."""
    sys.path.insert(0, str(ROOT / 'scripts' / 'covers'))
    import bill_cards
    bill_cards.remember(folder)


def cards(records: list[dict]) -> list[dict]:
    """The cards a named reader answers before these slides are filed (scripts/covers/bill_cards.py)."""
    sys.path.insert(0, str(ROOT / 'scripts' / 'covers'))
    import bill_cards
    return bill_cards.gather([(r['file'], r['sha256'], r.get('claims') or []) for r in records])


def look_at(records: list[dict]) -> list[str]:
    """What is in doubt about this carousel. A piece that records every value it prints gets no line here, so a line is worth
    stopping for."""
    out = [f'slide {r["slide"]}: {line}' for r in records for line in r.get('doubts') or []]
    return out


def _data(facts, row, slot, item_id, text):
    """The number a slide draws: the figure its own headline states, and no other. It draws a bar only when the piece names the
    whole in a field (data.whole) and the slide's words say the one is a share of the other (bill_truth.share)."""
    sys.path.insert(0, str(ROOT / 'scripts' / 'covers'))
    import bill_numbers
    import bill_truth
    data = row.get('data')
    chart = item_id == 'carousel-nb-chart'
    if data is None:
        if slot.get('required'):
            raise BillError(f'{item_id} needs its number from the piece (library.{item_id}.data: rows, source)')
        return None
    sources = facts.get('sources') or {}
    if not isinstance(data, dict) or not isinstance(data.get('rows'), list) or not data['rows']:
        raise BillError(f'{item_id}.data is {{"rows": [{{"n"}}], "source", "sentence", "whole"}}')
    strange = sorted(set(data) - {'rows', 'source', 'sentence', 'whole', 'of'})
    if strange:
        raise BillError(f'{item_id}.data says {", ".join(strange)}, which nothing reads: it is rows, source, sentence and whole')
    if data.get('source') not in sources:
        raise BillError(f'{item_id}: the bars would draw a number with no source. data.source must be one of the '
                        f'piece\'s sources ({", ".join(sources) or "none recorded"})')
    if len(data['rows']) != 1:
        raise BillError(f'{item_id}: a slide draws one number, the one its headline states')
    entry = data['rows'][0]
    n = entry.get('n') if isinstance(entry, dict) else None
    if not isinstance(n, (int, float)) or isinstance(n, bool) or n != n or abs(n) == float('inf'):
        raise BillError(f'{item_id}: data.rows[0].n is a number, as the slide\'s own headline states it')
    if _plain(entry.get('label')):
        raise BillError(f'{item_id}: data.rows[0].label is gone. What the number counts stands in the slide\'s own words, and at the end of a scale it is '
                        'data.whole.unit, so the two can never differ')
    headline, body = text.get('headline_1', ''), text.get('body_1', '')
    read = bill_numbers.read(headline)
    # The figure is the headline's first; a year in front of it is a date.
    figure = next((q for q in read if q.kind == 'figure'), None) or next((q for q in read if q.kind in ('rank', 'year')), None)
    broken = next((q for q in read if q.kind == 'unread'), None)
    if broken:
        raise BillError(f'{item_id}: "{broken.said}" in the headline cannot be read in full as an amount, so nothing can be drawn or checked from it. Write the '
                        'number, its multiplier and its unit ("60 trillion", "$2.7 billion", "31%")')
    if figure is None:
        raise BillError(f'{item_id}: the slide\'s headline states no figure, and the number drawn would be {n:g}')
    if figure.n != bill_truth.exact(n):
        raise BillError(f'{item_id}: the number would be {n:g}, and the headline says {figure.said}: data.rows[0].n is {bill_numbers.plain(figure.n)}')
    out = {'rows': [{'n': n}], 'said': figure.said, 'source': data['source'], 'sentence': _plain(data.get('sentence')) or None, 'of': None}
    whole = data.get('whole')
    if whole is None:
        if data.get('of') not in (None, n):
            raise BillError(f'{item_id}: data.of is {data["of"]}, and a bar needs its whole named in full: data.whole, with words, number and unit. Leave data.of out '
                            'and the number is set large with no bar')
        if not chart:
            raise BillError(f'{item_id}: data draws a bar, and a bar needs its whole: name it in data.whole (words, number, unit), or leave data off')
        return out
    if figure.kind != 'figure':
        raise BillError(f'{item_id}: {figure.said} is a rank or a year, which is a share of nothing. Leave data.whole out')
    try:
        part, out_of, unit = bill_truth.share(f'{headline} {body}', figure.said, whole, f'{item_id}.data.whole')
    except bill_truth.Untrue as error:
        raise BillError(str(error)) from None
    if data.get('of') not in (None, float(out_of.n), int(out_of.n) if out_of.n == out_of.n.to_integral_value() else None):
        raise BillError(f'{item_id}: data.of is {data["of"]} and data.whole says {out_of.said}. Keep data.whole alone')
    out['whole'] = {'words': _plain(whole['words']), 'number': str(whole['number']).strip(), 'unit': unit}
    if unit == '%':
        # Fifty blocks of 2%, or twenty of 5% for an odd figure like 45%, or one solid bar for any other.
        return {**out, 'of': 100, 'block': next((worth for worth in (2, 5) if n % worth == 0), 1)}
    limit = slot.get('max_blocks', 60)
    if part.power != out_of.power or part.n != part.n.to_integral_value() or out_of.n != out_of.n.to_integral_value() or out_of.n > limit:
        raise BillError(f'{item_id}: one block is one real unit, so the part and the whole are whole numbers from 1 to {limit} in one multiplier, and these are '
                        f'{part.said} and {out_of.said}. State both in a bigger unit the source itself uses, or leave data.whole out')
    if len(unit) > 12:
        raise BillError(f'{item_id}: data.whole.unit is printed at the end of the scale, in 12 characters or fewer')
    return {**out, 'rows': [{'n': int(part.n)}], 'of': int(out_of.n), 'unit': f'{out_of.magnitude} {unit}'.strip(), 'cur': out_of.cur}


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


def _labels(data) -> set[str]:
    """Every word a scale and its two ends may say: the numbers and the noun of the slide's own figure and its whole."""
    whole = data.get('whole') or {}
    said = f'0 1 block of {data["said"]} {data.get("of") or ""} {data.get("block") or ""}% 50% 100% {whole.get("words", "")} {whole.get("number", "")} {whole.get("unit", "")} {data.get("unit", "")}'
    return {word for word in re.findall(r'[^\W_]+|%', _typeset(said).casefold())}


def claims_on(slide, facts, page, base=None) -> list[dict]:
    """What a named reader answers for a slide, from the page as it is printed: the cards of its figure, quote and picture, with the
    labels of a scale on the figure's own, and one for every other line on the page, which is a line of ours (bill_printed.py)."""
    sys.path.insert(0, str(ROOT / 'scripts' / 'covers'))
    import bill_printed
    import bill_records
    import cover_facts
    claims = [dict(one) for one in slide.get('claims') or []]
    data, quote = slide.get('data'), slide.get('quote')
    figure = next((one for one in claims if one['kind'] == 'figure'), None)
    if data and data.get('whole') and figure:
        said = _labels(data)
        labels = [line for line in bill_printed.unclaimed(page, claims) if {word for word in re.findall(r'[^\W_]+|%', line.casefold()) if not word.isdigit()} <= said]
        if labels:
            figure['labels'] = labels
    more = [row['sentence'] for row in (data, quote) if row and row.get('sentence')]
    entries = [line for entry in (facts.get('sources') or {}).values() for line in cover_facts.source_entry(entry)]
    return claims + bill_printed.claim(page, claims, [*bill_printed.on_file(facts), *more, *entries], slide['template'],
                                       also=[str(slide['why']['n'])] if slide.get('why') else (), article=bill_records.article(facts, base))


def _held_to_sources(facts, slide, item_id) -> tuple[list[str], list[str], list[dict]]:
    """(what a person compares on every slide, what is in doubt about this one, a card for each that a named reader answers). Refuses a slide whose words, marks, letters or
    credit are not its sources' and the faces' own."""
    sys.path.insert(0, str(ROOT / 'scripts' / 'covers'))
    import bill_cards
    import bill_letters
    import bill_picture
    import bill_printed
    import bill_records
    import bill_truth
    import cover_facts
    sources, text, slots = facts.get('sources') or {}, slide['text'], slide['item']['slots']
    # The words a reader takes as this slide's claim: not the source line, the credit, the site or a prompt to type.
    claim = ' '.join(said for name, said in text.items() if slots[name]['deck'] in ('glance', 'support', 'takeaway'))
    routine, doubts = [], []
    data, quote = slide.get('data'), slide.get('quote')
    for name, said in [*text.items(), *([('quote', quote['words'])] if quote else [])]:
        face = 'Anton' if name in ('headline_1', 'step_1', 'prompt') or slots[name]['role'] == 'headline' else 'Epunda Slab'
        lacks = bill_letters.refusal(said, f'{item_id}.{name}', face)
        if lacks:
            raise BillError(lacks)
    art, proof = facts.get('image_led') or {}, (facts.get('cover') or {}).get('proof') or {}
    cards = []

    def lines(only=None):
        out = []
        for key, entry in sources.items():
            if only in (None, key):
                fig = art.get('figure') if isinstance(art.get('figure'), dict) and art['figure'].get('source') == key else {}
                out += bill_truth.on_record(entry, *([art.get('proof_sentence'), str(proof.get('alt') or '').partition(': ')[2]] if proof.get('source') == key else []),
                                            fig.get('sentence'), data['sentence'] if data and data['source'] == key else None,
                                            quote['sentence'] if quote and quote['source'] == key else None)
        return out
    backed = sources[data['source']] if data else sources[quote['source']] if quote else None
    bill_truth.check_outlets(claim, [backed] if backed is not None else list(sources.values()), item_id)
    pictured = [' '.join(str(photo['record'].get(key) or '') for key in ('shows', 'artist', 'file_page')) for photo in slide['images'].values()]
    marked = [name for name, _ in [*(slide.get('logos') or []), *([slide['company']] if slide.get('company') else [])]]
    owned = [row['name'] for row in [*((facts.get('cover') or {}).get('rows') or []), *((facts.get('cover') or {}).get('strip') or [])] if row.get('name')]

    def crossed(said):
        """The lines for a picture or a mark of one company beside a figure or a quote of another."""
        rows = [('picture', shows) for shows in pictured] + ([('mark', ' '.join(marked))] if marked else [])
        two = [(what, bill_records.crossed(what, shows, said, claim, owned)) for what, shows in rows if shows.strip()]
        return [f"the {what} is {pair[0]}'s and the claim is {pair[1]}'s: check that nobody takes the one for the other" for what, pair in two if pair]
    if quote:
        unnamed = bill_records.speaker_missing(quote['words'], f"{claim} {text.get('source') or quote.get('outlet') or ''}", quote.get('by'), 'quote.by')
        if unnamed:
            raise BillError(f'{item_id}.source: {unnamed}')
        routine.append(cover_facts.compare_line(quote['words'], text.get('source') or quote['source_entry'], [quote['source_entry'], quote['address']]))
        mine = [bill_truth.left_out_line('this slide', _said(quote), {'cut': quote['cut'], 'left_out': quote['left_out']}), bill_truth.small_start({'whole': quote['sentence']}), cover_facts.unnamed_in(quote.get('by'), sources[quote['source']]), *crossed(f"{quote.get('by') or ''} {quote['words']}".strip())]
        doubts += mine
        cards.append(bill_cards.card('quote', _said(quote), quote['sentence'], quote['source_entry'], quote['address'], mine[1:], credit=_typeset(text.get('source') or quote.get('outlet') or ''),
                                     got=bill_records.got_line(sources[quote['source']]), page=claim))   # the card marks what was left out
    if data:
        # From the start of the figure's own sentence ("Up 9%"), unless another amount stands before it there.
        at = claim.find(data['said'])
        opens = at - len(re.split(r'(?<=[.!?])\s+', claim[:at])[-1])
        opens = at if bill_truth.amounts(claim[opens:at]) else opens
        own = claim[opens:]
        same, mine = bill_truth.check_figure(own, backed, f'{item_id}.headline_1', data['sentence'], lines(data['source']), whole=False, owned=bill_truth.ours(facts))
        routine, doubts = routine + same, doubts + mine
        mine = [*mine, *crossed(own)]
        doubts += crossed(own)
        asked = [*mine]
        if data.get('whole'):
            asked.append(f'the bar is drawn as {data["said"]} out of {data["whole"]["number"]} ({data["whole"]["words"]}): check that the source counts it out of the same whole')
        if data.get('whole'):
            routine.append(f'compare the bar with the source: {data["said"]} drawn out of {data["whole"]["number"]} '
                           + (f'of {data["whole"]["words"]}' if data['whole']['unit'] == '%' else data['whole']['words']))
    # The figure's own sentence is held to its source above. The rest of the slide is held to everything the piece records.
    rest = claim
    if data:
        ends = re.search(r'[.!?]\s', claim[at + len(data['said']):])
        rest = ' '.join(part for part in (claim[:opens], claim[at + len(data['said']) + ends.end():] if ends else '') if part.strip())
    dated = [cover_facts.source_entry(entry)[0] for entry in sources.values()]
    known = [*lines(), *(line for entry in sources.values() for line in cover_facts.source_entry(entry))]
    for name, said in text.items():
        if slots[name]['deck'] in ('glance', 'support', 'takeaway', 'counter') or name in ('prompt', 'works'):
            bill_printed.names(said, f'{item_id}.{name}', known)
    loose = bill_truth.loose(rest, lines(), item_id, dated, bill_truth.ours(facts))
    doubt = f'the slide states {" and ".join(loose)}, which the piece gives as our own number. Check that no source should stand behind it' if loose else ''
    if doubt:
        doubts.append(doubt)
    # One card for the slide's own words, whatever it draws: every recorded sentence its amounts lean on stands under them, the
    # figure's own first.
    if data or any(bill_truth.counts(q) for q in bill_truth.amounts(rest)):
        named = lambda line, first=None: next(((line, *cover_facts.source_entry(sources[key])) for key in ([first] if first else []) + list(sources) if line in lines(key)), (line, '', ''))
        given = [named(line, data['source']) for line in bill_truth.in_record(own, lines(data['source']), data['sentence'])] if data else []
        given += [named(line) for line in bill_truth.in_record(rest, lines()) if line not in [one[0] for one in given]] if any(bill_truth.counts(q) for q in bill_truth.amounts(rest)) else []
        first = given[0] if given else (None, *(cover_facts.source_entry(backed) if data else ('', '')))
        behind = backed if data else next((entry for key, entry in sources.items() if first[0] and first[0] in lines(key)), None)
        cards.append(bill_cards.card('figure' if data else 'words', claim, *first, doubts=[*(asked if data else []), doubt], also=given[1:],
                                     credit=_typeset(text.get('source') or '') if data else '', got=bill_records.got_line(behind) if behind is not None else None))
    marks = slide.get('logos') or []
    for name, path in [*marks, *([slide['company']] if slide.get('company') else [])]:
        whose = bill_truth.check_logo_file(name, path, item_id)
        bill_truth.check_mark(' '.join(text.values()), name, f'{item_id}.logos', [other for other, _ in marks])
        doubts += [whose] if whose else []
        if whose or not bill_truth.named_in(' '.join(text.values()), name):
            cards.append(bill_cards.card('mark', name, doubts=[whose] if whose else [], adds=[name]))
    for photo in slide['images'].values():
        (routine if photo['credit'].get('file_page') else doubts).append(cover_facts.picture_line(photo['credit']))
        cards.append(bill_cards.card('picture' if photo['credit'].get('file_page') else 'made', photo['credit']['line'], seen=bill_picture.words(photo['subject']) if photo['subject'] else '', link=photo['credit'].get('file_page') or '', credit=_typeset(text.get('credit') or ''),
                                     doubts=[cover_facts.picture_terms(photo['credit'])]))
    if text.get('prompt'):
        # The prompt is the largest type on its page, so it says something the page has not said yet.
        again = bill_truth.repeated(text['prompt'], ' '.join([text.get('step_1', ''), quote['words'] if quote else '', text.get('works', '')]))
        if again:
            raise BillError(f'{item_id}.prompt says "{again}", which is already on the same slide. The largest words on a page say something new: '
                            'shorten the prompt or the quote, or choose another')
    if text.get('credit'):
        # The credit printed under a picture names whose it is on record.
        for photo in slide['images'].values():
            if photo['credit'].get('file_page') and not bill_truth.credits(text['credit'], photo['credit']['line']):
                raise BillError(f'{item_id}.credit says "{text["credit"]}", and the picture on record is "{photo["credit"]["line"]}": name its artist as the record does')
    return routine, [line for line in doubts if line], cards


def _repeats(facts, base, drawn) -> list[str]:
    """What a deck may not hold twice: one picture, or one number on two numbered slides."""
    sys.path.insert(0, str(ROOT / 'scripts' / 'covers'))
    import cover_facts
    out, seen = [], {}
    still = ((facts.get('image_led') or {}).get('stills') or {})
    name, _ = cover_facts.still_entry(still.get('vertical') or still.get('existing') or facts.get('still'))
    if name and (base / name).is_file():
        seen[hashlib.sha256((base / name).read_bytes()).hexdigest()] = 'the cover'
    for n, slide in enumerate(drawn, 2):
        for photo in slide['images'].values():
            key = hashlib.sha256(photo['src'].read_bytes()).hexdigest()
            if key in seen:
                out.append(f'slide {n} ({slide["template"]}): {photo["src"].name} is the picture on {seen[key]} already. A deck shows each picture once: use another, or none')
            seen.setdefault(key, f'slide {n}')
    whys = [(n, slide['why']) for n, slide in enumerate(drawn, 2) if slide.get('why')]
    for (a, one), (b, two) in zip(whys, whys[1:]):
        if two['of'] != one['of'] or two['n'] != one['n'] + 1:
            out.append(f'slides {a} and {b} are numbered {one["n"]} of {one["of"]} and {two["n"]} of {two["of"]}: numbered slides count up by one, out of one whole')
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
    if set_name == 'piece-nb' and 'carousel-nb-chart' not in given:
        words = reg['carousel_sets']['piece-words-nb']['inside']
        raise BillError('piece-nb opens on the number the story turns on (library.carousel-nb-chart), and this piece gives none. A story with no number runs '
                        f'as --set piece-words-nb, with library.order {", ".join(words)}: the source\'s own words, then three reasons')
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
    import bill_picture
    import bill_truth
    import cover_facts
    seen, out, problems = {}, [], []
    for key, entry in (facts.get('sources') or {}).items():
        wrong = cover_facts.own_test_problem(entry) if cover_facts.own_test(entry) else None
        problems += [f'sources.{key} {wrong}'] if wrong else []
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
                    position = record.get('position')
                    if position is not None and (not isinstance(position, list) or len(position) != 2
                            or not all(isinstance(v, (int, float)) and 0 <= v <= 100 for v in position)):
                        raise BillError(f'{item_id}.{name}: position is x and y percentages between 0 and 100')
                    try:
                        credit = cover_facts.still_credit(src, record)
                        bill_picture.check(src, record, base)
                        cut = bill_picture.cutout_of(record)
                    except (ValueError, OSError) as error:
                        raise BillError(f'{item_id}.{name}: {error}') from None
                    slide['images'][name] = {'src': src, 'position': position, 'subject': record.get('subject'), 'credit': credit, 'record': record,
                                             'cutout': cut and {'src': (base / cut[0]).resolve(), 'position': position, 'subject': None, 'credit': credit, 'record': record}}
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
                _outlet(facts, slide['text']['source'], backed, item_id, (slide.get('quote') or {}).get('by'))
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
                try:
                    # A mark wider than this is the company's name in letters: beside a headline that says the name it would say it twice.
                    if path and _aspect(path) <= WORDMARK:
                        slide['company'] = (name, path.resolve())
                except BillError as error:
                    problems.append(str(error))
        try:
            slide['compare'], slide['doubts'], slide['claims'] = _held_to_sources(facts, slide, item_id)
        except (BillError, bill_truth.Untrue) as error:
            problems.append(str(error))
        # A support line that only names the companies whose marks stand under it says the same thing twice.
        if item_id.endswith('-why') and slide.get('logos') and slide['text'].get('body_1'):
            left = slide['text']['body_1']
            for name, _ in slide['logos']:
                left = re.sub(rf'(?<!\w){re.escape(name)}(?!\w)', '', left, flags=re.I)
            if not re.sub(r'\b(and|or|then|plus)\b|[^\w]', '', left, flags=re.I):
                problems.append(f'{item_id}.body_1 only names the companies whose logos stand under it ("{slide["text"]["body_1"]}"): '
                                'say what the logos do not, or leave body_1 out')
        if 'body_1' in item['slots'] and item['slots']['body_1'].get('optional') and item_id.endswith('-why') \
                and 'body_1' not in slide['text'] and not slide.get('data') and not slide['images'] and not slide.get('logos'):
            problems.append(f'{item_id} needs a support line (body_1), the piece\'s own sourced bars (data), its picture or its logos: a '
                            'why slide with none leaves the page empty')
        out.append(slide)
    problems += _repeats(facts, base, out)
    if problems:
        raise BillError('the News Bill carousel cannot be filled from this piece:\n  - ' + '\n  - '.join(dict.fromkeys(problems)))
    return out


def deck_roles(slide: dict) -> dict:
    """The words this slide sets, by the role a deck names them under."""
    out: dict[str, list[str]] = {}
    for name, said in slide['text'].items():
        out.setdefault(slide['item']['slots'][name]['deck'], []).append(said)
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


def meter(n: int, of: int, width: float = 560.0, height: float = 260.0) -> str:
    """Slanted blocks, one for each why, in one outlined track: the first n are lit and the rest are the same block at 22%. The track
    is what makes two lit blocks of two a full measure and not a pause sign."""
    slant, line, inset = height * .24, height * .035, height * .09
    gap = height * .055
    block = (width - slant - 2 * inset - gap * (of - 1)) / of
    lean = lambda y: slant * (height - y) / height   # how far right the slant has carried an edge at this height
    corners = lambda left, right, top, foot: f'{left + lean(top):.2f},{top:.2f} {right + lean(top):.2f},{top:.2f} {right + lean(foot):.2f},{foot:.2f} {left + lean(foot):.2f},{foot:.2f}'
    half = line / 2
    shapes = f'<path d="M{corners(half, width - slant - half, half, height - half)}Z" fill="none" stroke="currentColor" stroke-width="{line:g}" stroke-linejoin="miter"/>'
    for i in range(of):
        x = inset + i * (block + gap)
        shapes += f'<polygon points="{corners(x, x + block, inset, height - inset)}"' + ('' if i < n else ' opacity=".22"') + '/>'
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
    import news_bill
    try:
        news_bill.one_ink(path)
    except ValueError as exc:
        raise BillError(str(exc)) from exc
    kind = mimetypes.guess_type(path.name)[0] or 'application/octet-stream'
    uri = f'data:{kind};base64,' + base64.b64encode(path.read_bytes()).decode('ascii')
    return f'style="--logo:url({uri});{style}"'


WORDMARK = 1.6   # a mark's width over its height: a wider one is lettering (bill-fit.js holds it as type by the same figure)


def _aspect(path) -> float:
    """A logo file's width over its height, from its own view box, its width and height, or its pixels."""
    if path.suffix.casefold() == '.svg':
        head = re.search(r'<svg\b[^>]*>', path.read_text(encoding='utf-8'), re.S)
        said = dict(re.findall(r'\b(viewBox|width|height)="\s*([^"]*?)\s*"', head.group(0))) if head else {}
        size = [re.fullmatch(r'([\d.]+)(?:px)?', said.get(key, '')) for key in ('width', 'height')]
        if said.get('viewBox'):
            w, h = (float(v) for v in re.split(r'[\s,]+', said['viewBox'])[2:4])
        elif all(size):   # no view box: a file drawn at one size says it as its width and height
            w, h = (float(found.group(1)) for found in size)
        else:
            raise BillError(f'{path.name} has no view box and no width and height in px to size it by')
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


def _picture(photo, least, room='0,60,40,60', stand='', order=''):
    """The story's picture, whole by the covers' own rule (bill_picture.py): a photograph runs to the page's edges round its
    subject, an object cut out on nothing stands on the ground inside `room`."""
    sys.path.insert(0, str(ROOT / 'scripts' / 'covers'))
    import bill_picture
    src, box = escape(photo['src'].as_uri()), bill_picture.cut_out(photo['src'])
    said = (f'class="ph cut" data-cut="{",".join(map(str, box))}" data-in="{room}"' if box else
            f'class="ph" {bill_picture.attributes(photo["src"], photo, photo["position"])} data-zoom')
    return (f'<div class="grow {stand if box else ""}" data-give="{least}" style="{order}min-height:{least}px;position:relative;overflow:hidden">'
            f'<img {said} src="{src}"></div>')


def _ticks(of, unit, worth=0, cur=''):
    """The scale under the blocks: nothing, a third, two thirds and the whole when they are whole units, else the ends. The
    unit is the whole's own, from the piece's field, with its multiplier. A percentage's scale says what one block is worth, or marks the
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
    """The piece's bar on a numbered slide, filling the page under the words, with its share over it from the piece's own
    field: "of songs sent in" and "31%", or "3 of 5" and "companies", one at each margin."""
    n, of, cur, whole = data['rows'][0]['n'], data['of'], escape(data.get('cur') or ''), data['whole']
    worth = data.get('block', 0)
    ends = [f'of {whole["words"]}', f'{n:g}%'] if worth else [f'{cur}{n} of {cur}{of}', data['unit']]
    ends = ends[1:] if len(' '.join(ends)) > 32 and worth else ends
    out = (f'<div class="lab" style="flex:0 0 auto;margin:26px 0 14px;display:flex;justify-content:{"space-between" if len(ends) > 1 else "center"};white-space:nowrap">'
           + ''.join(f'<span>{escape(_typeset(end))}</span>' for end in ends) + '</div>'
           f'<div class="grow" style="min-height:90px">{bars(n, of, worth)}</div>')
    if worth > 1:
        out += f'<div class="lab" style="flex:0 0 58px;margin-top:14px">1 block = {worth}%</div>'
    return f'<div class="grow col pad" data-give="{314 + 72 * (worth > 1)}" style="padding-bottom:84px">{out}</div>'


def _source_row(source):
    """The publisher at the left, its date at the right, from the one source line the piece records. A line that names no
    date parts at its first comma."""
    sys.path.insert(0, str(ROOT / 'scripts' / 'covers'))
    import cover_facts
    at = next((hit.start() for hit in cover_facts.WHEN.finditer(source) if any(hit.groups()[i] for i in (0, 2, 3))), 0)
    name, when = (source[:at].rstrip(' ,'), source[at:]) if at else source.partition(', ')[::2]
    # A name that opens on a W or a V has ink left of its own box, and the deck check reads that as outside the safe box.
    return f'<span style="margin-left:3px">{escape(_typeset(name))}</span>' + (f'<span style="font-weight:480">{escape(_typeset(when))}</span>' if when else '')


# The evidence slide's two bands share the room their words leave. The share drawn is the one that leaves the least empty band and
# the largest words: a short headline on one line is lost in a tall band, and a two-line one needs the paper taller.
SPLITS = (2, 1.4, 1, .5)


# px of the band the meter and its number stand in, the largest first. One is drawn on every numbered slide of a set: a
# meter twice the size of the last one says this reason is twice the reason.
LEVELS = tuple(range(400, 240, -20))
# A numbered slide's headline leads and its counter follows. In the picture Krish approved the capitals are 170 px over blocks
# of 298 px: a counter may stand no taller against its headline than that (measured from carousel-04-why-3).
LEADS = 170 / 298
AROUND = 126   # px of the counter's band over and under its blocks


def _tried(browser, page_html, work, layout):
    """(what the deck check finds in one page, how well its words stand: their size, less any empty band, its headline's
    capitals, the mean of its lines), or None when the page's own fit refuses it."""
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
        return layout.card_problems(1, found), size - 12 * max(0, found['tallest_empty_band_pct'] - 4.5), sum(capitals) / max(1, len(capitals))
    except Exception:  # the page's own refusal: the real draw says it in words
        return None
    finally:
        page.close()
        (work / 'try.png').unlink(missing_ok=True)
        (work / 'try.html').unlink(missing_ok=True)


def _pictured(browser, slide, facts, colour, index, cap, hold, work, level):
    """The slide with the picture it can take: its photograph, or the object cut out of it (the record's `cutout`) where the
    photograph cannot fill the slide with its subject whole (bill_picture.py)."""
    photo = slide['images'].get('photo_1') or {}
    if not photo.get('cutout'):
        return slide
    page = browser.new_page(viewport={'width': CANVAS[0], 'height': CANVAS[1]}, device_scale_factor=1, offline=True)
    try:
        (work / 'try.html').write_text(document(slide, facts, colour, index, cap, hold, level=level), encoding='utf-8')
        page.goto((work / 'try.html').as_uri())
        page.evaluate('window.coverReady')
        return slide
    except Exception as error:
        return {**slide, 'images': {**slide['images'], 'photo_1': photo['cutout']}} if 'cannot fill its box' in str(error) else slide
    finally:
        page.close()
        (work / 'try.html').unlink(missing_ok=True)


def _words_alone(slide):
    """A why slide of words alone: no picture, no logos and no bars."""
    return 'why' in slide and 'body_1' in slide['text'] and not (slide['images'].get('photo_1') or slide.get('logos') or slide.get('data'))


def _level(browser, slides_of, facts, colour, held, work, layout):
    """The one height every numbered slide of the set takes its counter at. The headline comes first: of the heights at which
    every headline leads its counter (LEADS), the one that leaves the words largest and no band empty, and of two alike the
    taller. Where the deck check has something to say at every height, the one it says least at, so the refusal is about the
    words and not about a counter that took their room."""
    best = None
    for height in LEVELS if slides_of else ():
        total, faults = 0, 0
        for n, slide in slides_of:
            tried = _tried(browser, document(slide, facts, colour, 0, *held(n), level=height), work, layout)
            if tried is None or tried[2] < LEADS * (height - AROUND) - 1:
                faults += 10
                continue
            faults += len(tried[0])
            total += tried[1]
        if best is None or faults < best[0] or faults == best[0] and total > best[1] + 1:
            best = (faults, total, height)
    return best and best[2]


def _split(browser, slide, facts, colour, index, cap, hold, work, layout) -> float:
    if not slide['item']['id'].endswith('-document'):
        return SPLITS[0]
    best = None
    for split in SPLITS:
        tried = _tried(browser, document(slide, facts, colour, index, cap, hold, split), work, layout)
        if tried is None:
            continue
        standing = (-len(tried[0]), tried[1])
        if best is None or standing[0] > best[0][0] or standing[0] == best[0][0] and standing[1] > best[0][1] + 1:
            best = (standing, split)
    return best[1] if best else SPLITS[0]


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
        before, after = _cuts(slide['quote'])
        words = _typeset(slide['quote']['words'])
        for phrase in slide['quote'].get('keep') or []:
            words = bill_truth.held(words, _typeset(phrase))
        data['quote'] = _marked(words, slide['quote']['mark'])
        data['quote'] = '\u201c' + '\u2026' * before + data['quote'] + '\u2026' * after + '\u201d'
    if 'body_1' in text and item['slots']['body_1']['role'] == 'body':
        data['body_1'] = _heavy(text['body_1'], slide.get('mark'))
    logos = slide.get('logos') or []
    if item['id'] == 'carousel-nb-chart':
        # The figure is the first word of the glance line; any words after it are a second bill under it, or finish the
        # figure's own line when they are too short to fill one ("50% AI", "8 of 10"). The piece's company mark stands beside the
        # figure when it gives one. The bars draw the number those words state.
        # A word that limits the number ("Over 50%") is the small line in front of it, as it is on the covers: set as a bill of its own
        # it would be the larger of the two.
        said_1 = _typeset(text['headline_1'])
        limit = re.match(r'(?:Over|Under|Nearly|Almost|About|Around|Only|Just|Up to|At least|At most|More than|Less than|Fewer than) (?=\S*\d)', said_1, re.IGNORECASE)
        figure, _, rest = said_1[limit.end() if limit else 0:].partition(' ')
        if len(rest) <= 3 or rest.casefold().startswith('of ') and len(rest) <= 6:
            figure, rest = f'{figure} {rest}'.strip(), ''
        # A part of a whole stands on a band of the series colour, over its scale. A number that is the whole has no scale to
        # draw, so nothing is drawn for it, whatever it is: "$2.7 billion" is no count of blocks.
        shown = slide['data']
        part = bool(shown.get('whole'))
        worth = shown.get('block', 0)
        # Blocks say something only where there is a part and a whole. A number that is the whole is already the figure, so
        # its height goes to the figure and to the words, which stand on a band of the series colour.
        scale = '' if not part else (f'<div class="grow under" data-give="100" style="margin-top:88px;min-height:100px">{bars(shown["rows"][0]["n"], shown["of"], worth)}</div>'
                 f'<div class="lab" data-scale style="flex:0 0 58px;margin-top:14px;position:relative">{_ticks(shown["of"], _typeset(shown.get("unit") or ""), worth, shown.get("cur", ""))}</div>')
        # The company's mark stands beside the figure as it does on the covers, where the figure leaves its line short. A
        # headline whose every line fills the measure leaves it no room, and the receipt says it was left out.
        data.update(part='part' if part else '', before=f'<div class="slab mid" style="flex:none;text-align:center;font-size:72px;line-height:1;margin-bottom:22px;letter-spacing:-.01em;font-weight:620">{escape(limit[0].strip())}</div>' if limit else '',
                    lines=''.join(f'<span class="ln">{escape(line)}</span>' for line in (figure, rest) if line),
                    beside='data-beside="company" data-share=".5"' if logos else '', company=_company(*logos[0]) if logos else '',
                    )
        said = lambda size, room, top, tall='', most=3: (f'<div class="slab say" data-flush {tall} data-field="support line" data-fit="{size}" data-min="52" data-room="{room}" data-lines="{most}" '
                                        f'style="margin-top:{top}px;flex:0 0 auto">{data["body_1"]}</div>')
        source = (f'<div class="lab" data-row style="flex:0 0 auto;margin-top:18px;display:flex;justify-content:space-between;white-space:nowrap">'
                  f'{_source_row(text["source"])}</div>' if text.get('source') else '')
        # A figure of one line leaves half the page, so its words are set larger and on more lines to use it; where the figure
        # fills that line, the company's mark has a band of its own under them.
        import news_bill
        foot = ''
        if not part and not rest and logos and news_bill.full_capital([figure], 908) < 440:
            name, path = logos[0]
            foot = (f'<div class="onink" data-logos data-most="{cap or 143}" style="flex:0 0 auto;margin:0 -86px -84px;padding:56px 86px 84px"><div class="mask" role="img" aria-label="{escape(name)}" '
                    f'data-shape="{_aspect(path):.4f}" ' + _logo(path, '') + '></div></div>')
            data.update(beside='', company='')
        # A long number ("$195,000") meets both edges at half the height of a short one: its words take the room that leaves.
        long = not foot and news_bill.full_capital([figure], 908) < 300
        data['under'] = (scale + said(78, 180, 34) + source if part else
                         f'<div class="onseries col" style="flex:1 0 auto;min-height:330px;margin:60px -86px {"0" if foot else "-84px"};padding:52px 86px {"56px" if foot else "84px"};justify-content:center">'
                         # The words stand in the middle of what the band has, and their source at its foot. Over a band of marks they take
                         # less, so the figure stays the largest thing on the page.
                         f'<div class="col" style="flex:1 0 auto;justify-content:center">{said(118, 300, 0, "data-tall") if rest else said(*((216, 800) if long else (122 if limit else 170, 430 if foot else 660)), 0, "data-tall data-use=.9", 5 if long else 4)}</div>'
                         f'{source}</div>' + foot)
    if item['id'] in ('carousel-nb-document', 'carousel-nb-howto-step'):
        data['source'] = _source_row(text['source'])
    if item['id'] == 'carousel-nb-document':
        turned = slide.get('turned')
        data.update(_companion(slide), band_order='0' if turned else '2', paper_foot='padding-top:52px;padding-bottom:84px' if turned else 'padding-top:84px;padding-bottom:56px',
                    band_foot='padding-top:84px;padding-bottom:72px' if turned else 'padding-top:64px;padding-bottom:100px')
        if not hold:
            # Its band is the tallest a headline has inside the set, so its words may stand over the set's own cap. The deck check
            # reads the middle headline of the slides, and draw() holds this one down where that lands too high.
            data['cap'] = str(round(cap * 1.4))
    if 'why' in slide:
        n, of = slide['why']['n'], slide['why']['of']
        photo = slide['images'].get('photo_1')
        visual, data['words_on'] = '', ''
        over = bool(photo and slide.get('turned'))
        if photo:
            visual = _picture(photo, 300, *(('44,60,0,60', '') if over else ()), order='order:-1;' if over else '')
        elif logos:
            # bill-fit.js sets the marks: each by its own ink and the same area, in the one or two rows that fill the measure.
            each = ''.join(f'<div class="mask" role="img" aria-label="{escape(name)}" data-shape="{_aspect(path):.4f}" ' + _logo(path, '') + '></div>'
                           for name, path in logos)
            visual = f'<div class="onink" data-logos style="flex:0 0 auto;padding:60px 86px 84px">{each}</div>'
        lower = ''
        if 'body_1' in text and not visual and not slide.get('data'):
            # Words alone would leave half the page empty once the counter gives its room to the headline. The support line then
            # has a band of its own, in type large enough to use it, as it has on the number slide.
            # A few words take two large lines, more take three a little smaller, and none speaks over the headline.
            give, size = next(row[1:] for row in ((24, 464, 150), (38, 424, 138), (999, 524, 120)) if len(text['body_1']) <= row[0])
            # data-grow sets them again in the room the page is found to have, once the headline has taken its own.
            size = f'data-tall data-use=".7" data-grow="{size}" data-fit="{size}"'
            # The second of two such slides in a row changes its grounds over: the headline on cream, its support on the colour.
            if index % 2:
                data['words_on'] = 'oncream'
            visual = (f'<div class="{"onseries" if index % 2 else "oncream"} pad col" data-give="{give}" style="flex:1 1 {give}px;min-height:{give}px;padding-top:56px;padding-bottom:84px;justify-content:center">'
                      f'<div class="slab say" data-flush data-field="support line" {size} data-min="52" data-room="{give - 140}" data-lines="4">{data["body_1"]}</div></div>')
        elif 'body_1' in text:
            lower += (f'<div class="slab say" data-field="support line" data-flush data-fit="{92 if logos else 84}" data-min="52" '
                      f'data-room="{260 if logos else 200}" data-lines="4" style="margin-top:34px">{data["body_1"]}</div>')
        if slide.get('data') and not visual:
            visual = _rows(slide['data'])
        # The blocks keep one shape and one size on every numbered slide of the set, and end where a wide digit meets the side of
        # its box, so the number and its blocks stand on one line. The headline and its support take the rest.
        level = level or 290
        tall = level - AROUND
        wide = min(560, round(of * .5 * tall + .24 * tall))
        data.update(meter=meter(n, of, wide, tall), number=str(n), lower=lower, visual=visual, foot='20px' if slide.get('data') else '84px' if over else '46px' if visual else '86px',
                    words='0' if photo or slide.get('data') else '1' if logos else '.6',
                    band=f'flex:0 0 {level}px' + ';order:-2' * over, meter_give=str(level), meter_width=f'{wide}px')
        data.update(_companion(slide) if not logos else {'beside': '', 'company': ''})
        if not hold:
            # A line a little taller than the set's own cap lets the others meet both edges ("nobody needed the tasks, / only the tokens").
            # The deck check reads the middle headline of the slides, and draw() holds this one down where that lands too high.
            data['cap'] = str(round(cap * 1.25))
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
        data['photo_1'] = _picture(slide['images']['photo_1'], 460, '44,60,0,60', 'oncream' if ground == 'series' else 'onseries')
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


def _stretched(words, length):
    """The same words, repeated or cut to about `length` characters: a stand-in that shows whether a line of that length would
    fit. It is never printed."""
    words = words.split()
    out, at = [], 0
    while len(' '.join(out)) < length:
        out.append(words[at % len(words)])
        at += 1
    return ' '.join(out)


def _cures(slide):
    """(what a maker could change, the slide with that change) for each change a slide's own fields allow, the smallest
    first. Every one is drawn before it is said (`_cured`)."""
    text, slots = slide['text'], slide['item']['slots']
    other = lambda **fields: {**slide, 'text': {**text, **fields}}
    kind, body = slide['template'].rsplit('-', 1)[-1], text.get('body_1', '')
    most = (slots.get('body_1') or {}).get('max_chars', 0)
    head, longest = text.get('headline_1', ''), (slots.get('headline_1') or {}).get('max_chars', 0)
    if kind == 'chart' and len(head.split()) == 1 and longest - len(head) > 4:
        # A long number fills one line at half the height of a short one. What it counts, on a second line, has the rest.
        word = max((w.strip('.,') for w in body.split() if len(w.strip('.,')) < longest - len(head)), key=len, default='')
        if word:
            yield f'say what the number counts in headline_1, in {longest - len(head) - 1} characters or fewer after "{head}"', other(headline_1=f'{head} {word}')
    for length in (30, 45, 60, 75):
        if 'body_1' in slots and len(body) + 8 <= length <= most and not slide.get('mark'):
            yield f'{"write a longer support line" if body else "add a support line (body_1)"}, of about {length} characters', other(body_1=_stretched(body or text.get('headline_1', 'words'), length))
    if kind == 'chart' and not text.get('source'):
        yield 'add the source line (source), the publisher and the date', other(source='The publisher, 13 October 2026')
    for share in (.75, .5):
        if body and not slide.get('mark') and len(body) * share >= 12:
            yield f'write a shorter support line, of about {round(len(body) * share)} characters', other(body_1=_stretched(body, len(body) * share - 5))
    if body and slots['body_1'].get('optional') and not slide.get('mark') and (slide['images'] or slide.get('logos') or slide.get('data')):
        yield 'leave the support line (body_1) out', {**slide, 'text': {key: value for key, value in text.items() if key != 'body_1'}}
    for share in (.7, .5):
        if kind != 'chart' and len(head.split()) > 2:
            yield f'write a shorter headline, of about {round(len(head) * share)} characters', other(headline_1=_stretched(head, len(head) * share - 4))
    if slide.get('quote'):
        said, mark = slide['quote']['words'], slide['quote']['mark']
        at = said.find(mark)
        if at > 0:
            yield 'quote a shorter run of the source', {**slide, 'quote': {**slide['quote'], 'words': said[said.rfind(' ', 0, max(0, at // 2)) + 1:]}}
        yield 'quote a longer run of the source', {**slide, 'quote': {**slide['quote'], 'words': f'{said} {_stretched(said, len(said) * .4)}'}}


def _cured(slide, found, stands):
    """A finding with the first change that puts it right. `stands` draws a changed slide and says whether it passes: a
    change that was tried and did not work is never offered, and where none does the line says that."""
    for cure, changed in _cures(slide):
        if stands(changed):
            return f'{found}. What to change: {cure}. Tried on this slide, and it stands'
    return f'{found}. Nothing this slide takes was found that puts it right: give these words another slide'


def draw(drawn: list[dict], facts: dict, out_dir: Path, set_name: str = '', first: int = 2, cap: int | None = None, hold: tuple = (), base: Path | None = None) -> list[dict]:
    """Draw each slide to carousel/slide-NN.png, checking the fitted page as it is drawn. Returns one record a slide.
    `hold` names the slides whose headline keeps to `cap` on every line; the others may land a little over their own."""
    from playwright.sync_api import Error as BrowserError, sync_playwright
    sys.path.insert(0, str(ROOT / 'scripts'))
    sys.path.insert(0, str(ROOT / 'scripts' / 'covers'))
    import bill_cards
    import bill_picture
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
    news = plain = 0
    with sync_playwright() as play:
        browser = play.chromium.launch()
        try:
            keeps = lambda n: (cap if n in hold else own, n in hold)
            drawn = [_pictured(browser, slide, facts, colour, 0, *keeps(n), work, None) for n, slide in enumerate(drawn, first)]
            numbered = [(n, slide) for n, slide in enumerate(drawn, first) if 'why' in slide]
            level = _level(browser, numbered, facts, colour, keeps, work, carousel_layout)
            for n, slide in enumerate(drawn, first):
                index = 0
                if slide['item']['ground'] == 'alternate':
                    index, news = news, news + 1
                plain = plain + 1 if _words_alone(slide) else 0
                if plain:
                    index = plain - 1
                page_file = work / f'slide-{n:02d}.html'
                held = keeps(n)
                split = _split(browser, slide, facts, colour, index, *held, work, carousel_layout)
                printed = document(slide, facts, colour, index, *held, split, level)
                page_file.write_text(printed, encoding='utf-8')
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
                    # The headline leads its counter, by the proportion of the approved picture.
                    counter = page.evaluate("""() => { const m = document.querySelector('.page > .onink > .abs > svg'); return m && [m.getBoundingClientRect().height,
                        [...document.querySelectorAll('.hl .ln')].reduce((sum, e, i, all) => sum + e.offsetHeight / all.length, 0)]; }""")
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
                redrawn = lambda changed: _tried(browser, document(changed, facts, colour, index, *held, split, level), work, carousel_layout)
                stands = lambda changed: (tried := redrawn(changed)) is not None and not tried[0]
                problems += [f'slide {n} ({slide["template"]}): ' + (_cured(slide, found.split(": ", 1)[1], stands) if 'empty' in found or 'picture on' in found else found.split(": ", 1)[1]) for found in carousel_layout.card_problems(n, card)
                             if 'outside the safe box' not in found]
                for m in marks:
                    if m['left'] < SAFE[0] - .5 or m['right'] > SAFE[2] + .5 or m['top'] < SAFE[1] - .5 or m['bottom'] > SAFE[3] + .5:
                        problems.append(f'slide {n} ({slide["template"]}): the {m["name"]} {"logo" if m["logo"] else "mark"} is outside the safe box (80 px in '
                                        f'from every edge), at x {m["left"]:.0f} to {m["right"]:.0f}, y {m["top"]:.0f} to {m["bottom"]:.0f}')
                if outside:
                    worst = outside[0]
                    problems.append(f'slide {n} ({slide["template"]}): words outside the safe box (80 px in from every edge), at x '
                                    f'{worst["left"]:.0f} to {worst["right"]:.0f}, y {worst["top"]:.0f} to {worst["bottom"]:.0f}')
                if counter and counter[1] < LEADS * counter[0] - 1:
                    leads = lambda changed: (tried := redrawn(changed)) is not None and not tried[0] and tried[2] >= LEADS * counter[0] - 1
                    problems.append(f'slide {n} ({slide["template"]}): ' + _cured(slide, f'the counter outweighs the headline: its blocks are {counter[0]:.0f} px tall over capitals of '
                                    f'{counter[1]:.0f} px, and the headline is held to at least {LEADS:.0%} of them', leads))
                if crowded:
                    problems.append(f'slide {n} ({slide["template"]}): the labels of the scale run into each other: use a shorter data.whole.unit')
                if spill:
                    problems.append(f'slide {n} ({slide["template"]}): the words do not fit the page at their smallest size')
                claims = [one for one in claims_on(slide, facts, printed, base) if one['kind'] != 'mark' or one['words_added'][0] not in gone]
                bill_cards.mark(output, claims)
                records.append({'slide': n, 'template': slide['template'], 'file': f'carousel/slide-{n:02d}.png',
                                'sha256': hashlib.sha256(output.read_bytes()).hexdigest(),
                                'headline_px': card['headline_px'],
                                'smallest_type_px': round(min(sizes), 1) if sizes else None,
                                **({'credits': found} if (found := [v['credit'] for v in slide['images'].values() if v.get('credit')]) else {}),
                                **({'notes': left_out} if left_out else {}),
                                **({'data': slide['data']} if slide.get('data') else {}),
                                **({'why': slide['why'], 'meter_band_px': level} if slide.get('why') else {}),
                                **({'compare': slide['compare']} if slide.get('compare') else {}),
                                **({'doubts': kept} if (kept := [line for line in slide.get('doubts') or [] if not any(line.startswith((f'the {name} mark', f'the logo file recorded for {name} ')) for name in gone)]) else {}),
                                'claims': claims,
                                **({'picture': {'seen_at': at}} if (at := bill_picture.seen_at(regions, *CANVAS)) else {}),
                                **({'quote_source': slide['quote']['source'],
                                    'quote': {**{key: slide['quote'].get(key, '') for key in ('words', 'outlet', 'source_entry', 'address')},
                                              **{key: slide['quote'][key] for key in ('sentence', 'cut', 'left_out')}}} if slide.get('quote') else {})})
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
            # The number slide goes last: its figure fills the page whatever the cap is.
            number = {r['slide'] for r in records if r['template'].endswith('-chart')}
            low, high = sum(px <= tallest for px, _ in heads), sorted((n for px, n in heads if px > tallest and n not in close), key=lambda n: n in number)
            return draw(drawn, facts, out_dir, set_name, first, tallest - 3, tuple(high[:middle + 1 - low]), base)
    # A front cover may not look like the slides after it, and one of them can open where the cover's headline stands. The quote's page
    # is then turned over, its headline on top, and a reason's picture goes over its words, as few as put them apart.
    if not problems and heads and cover.is_file() and not any('turned' in slide for slide in drawn):
        alike = lambda: any('the cover differs from the body cards' in said for said in
                            carousel_layout.problems([str(path) for path in [cover, *(target / f'slide-{r["slide"]:02d}.png' for r in records)]])[0])
        quote = lambda slide: slide['item']['id'].endswith('-document')
        reason = lambda slide: 'why' in slide and slide['images'].get('photo_1')
        plans = []
        for turns in (quote, reason, lambda slide: quote(slide) or reason(slide)):
            turned = [{**slide, 'turned': True} if turns(slide) else slide for slide in drawn]
            if turned != drawn and turned not in plans:
                plans.append(turned)
        if plans and alike():
            for turned in plans:
                try:
                    tried = draw(turned, facts, out_dir, set_name, first, cap, hold, base)
                except BillError:
                    continue
                if not alike():
                    return tried
            return draw([{**slide, 'turned': False} for slide in drawn], facts, out_dir, set_name, first, cap, hold, base)
        return records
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
    return set_name, draw(drawn, facts, out_dir, set_name, base=Path(facts_file).parent)
