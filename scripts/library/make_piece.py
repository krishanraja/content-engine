#!/usr/bin/env python3
"""make_piece: fill the makeyourmindup Library from one piece, and hand the files to post-pack.

Production makes every carousel and Library item from the approved Library templates
(docs/ve/cards/library/LIBRARY-GUIDE.md and PRODUCTION-PLAYBOOK.md); nothing is drawn freehand. Covers and
thumbnails come from the approved cover systems instead, scripts/covers/make_covers.py (Krish, 26 Nov 2026:
"I approve the new cover thumbnail systems, go"), and this tool refuses the old "covers" and "video" sets.
This tool turns a piece's existing facts into a Library pack, renders it with the Library's own
renderer (`render.py --carousel-pack`), and copies the results to the names scripts/post-pack/build.py
expects.

    python scripts/carousel_make.py <piece> --set good-news --deck DECK.json --out <work folder>
    python scripts/library/make_piece.py <piece> --set how-to --pack-only   # write the pack, render nothing

Sets:
  <name>   any carousel set in library.json "carousel_sets" (piece, good-news, simple-advice, how-to,
           explainer, quiz, meme). When carousel_make passes --deck the cover is reserved for make_covers.py and
           this command starts with slide-02. The inside and close must carry exactly the checked words.

One card (Ruling, Krish, 2026-12-17: build the single-image command, starting with the sourced news card):
    python scripts/library/make_piece.py <piece> --card social-quote --out <work folder>
  --card <template>   one Library template in CARD_TEMPLATES, filled from the same facts by the same rules as a
                      carousel (no invented words, no template sample data, the checked proof in a document slot):
                      card/<template>.png. social-quote is the 4:5 feed card (1080 x 1350), social-receipt the wide
                      one (1600 x 900): the evidence at full brightness, a headline and a label naming its producer.
                      social-meme (1080 x 1080) and social-meme-tall (1080 x 1920) are the single meme images,
                      social-note-image the Substack Notes image, social-versus the versus post, social-number the
                      number post, and video-wide-chapter and video-vertical-chapter the chapter cards of a cut,
                      which also write card/<template>.mp4, the template's own 25 frames a second entrance.
                      A new card always takes its picture from the piece, never the template's sample picture.
                      A meme takes the story's original picture with its source and credit. A chapter card and a
                      sourced news card take a picture made for the piece: 4:5, at least 2048 pixels on its long
                      side, with its imagery_style, prompt, model, date and credits (the Library page's own rule).

What it reads from the piece's cover-facts.json:
  cover.proof                                          the piece's checked proof (receipt.proof_of): recorded
                                                       on every receipt, and the evidence card for a slot
                                                       that takes a document
  library                                              optional, per piece:
                                                       {"<template id>": {"<slot>": "words"}} for every text
                                                       slot of a carousel set, {"images": {"<template id>":
                                                       {"<slot>": record}}} for its pictures (imagery.js's
                                                       acceptCarouselImage record, "src" beside the facts),
                                                       and "proof_ink_px", the painted height in source pixels
                                                       of the proof's key line, so the reading floor is checked
  library.data                                         the piece's own sourced numbers for a data device, per
                                                       template: {"<template id>": {"threshold-axis": {"ticks":
                                                       four evenly spaced labels ending on the headline's number
                                                       and short enough to sit side by side on the axis,
                                                       "source": a key of the piece's sources}, "scale": the same,
                                                       "timeline": {"start", "end", "source"}, "meter": [{"count",
                                                       "played", "source"}] one per meter in the template's order,
                                                       "evidence": {"crop": [x, y, w, h], "highlights": [[x, y, w,
                                                       h]]} in the pixels of the piece's proof}}
  library.logos                                        {"<key>": {"src", "name"}}: the story's own company marks,
                                                       named by a template's "logos" list

The look (config/look.json, scripts/look.py): a new piece is drawn in the News Bill, and a piece made or signed before 28
December 2026 stays v5. In the News Bill a set is drawn as its twin (piece as piece-nb, good-news as good-news-nb,
how-to as how-to-nb) by scripts/library/bill_carousel.py from docs/ve/cards/library/news-bill/, under the same output
names. The sets with no twin and every single card are drawn in v5, for the whole piece: `python3 scripts/look.py --piece
<piece> --look v5`, or `--look v5` here on the piece's first asset (docs/ve/cards/library/NEWS-BILL.md).

It never invents words: every text slot of every template it renders must come from the piece, or it refuses
and names the slot. A template's refusal (a red REFUSED stamp in review) stops it too, in the renderer's own
words (PRODUCTION-PLAYBOOK.md section 5 says how to fix each). A data device (a bar meter, a threshold axis, a scale, a
timeline or an evidence crop) draws the template's own sample numbers unless the piece gives its own in
"library.data", each naming one of the piece's sources. A template that holds a device and has no such numbers is
refused rather than drawing another story's data, and so is a moving template, whose motion counts the sample's.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / 'scripts'), str(Path(__file__).resolve().parent)]
import bill_carousel  # noqa: E402  (the News Bill sets, drawn beside the v5 Library)
import look as looks  # noqa: E402  (which look a piece takes)

LIBRARY = ROOT / 'docs' / 've' / 'cards' / 'library'
PACKS = ROOT / '.scratch' / 'library' / 'out' / 'packs'
COVER_ROUTE = ('covers and thumbnails come from the approved cover systems: python scripts/covers/make_covers.py '
               '<piece folder> --out <folder> (docs/ve/cards/library/COVERS-PLAYBOOK.md). The Library cover templates '
               'it replaced are retired (Krish, 26 Nov 2026: "I approve the new cover thumbnail systems, go")')
# Scene ops that draw a story's numbers. Each carries the template's own sample data, so a template that holds one is
# filled only when the piece gives its own sourced numbers (library.data in the cover facts; device_data below).
FIXED_DEVICES = {'meter', 'threshold-axis', 'evidence', 'timeline', 'scale'}
# Single images a card may be made from. A new card template is a row here and in config/asset-routes.json, never
# another renderer. The first two are the sourced news cards (an evidence slot and a label for the producer).
CARD_TEMPLATES = ('social-quote', 'social-receipt', 'social-meme', 'social-meme-tall', 'social-note-image',
                  'social-versus', 'social-number', 'video-wide-chapter', 'video-vertical-chapter')
# The sourced news cards were built first (Ruling, Krish, 2026-12-17) and keep the Library's own picture behind the
# evidence when the piece gives none. Every later card takes each picture from the piece or is refused.
HOUSE_PICTURE_CARDS = ('social-quote', 'social-receipt')
MAX_METER_BARS = 40  # PRODUCTION-PLAYBOOK.md, "Data devices": a meter holds at most 40 bars.
# One number with one short unit, as an axis prints it: "30 s", "60 %", "$5", "1.5 bn".
TICK = re.compile(r'^(?P<before>[£$€]?)(?P<number>\d+(?:\.\d+)?)(?P<after> ?[A-Za-z%]{0,4})$')
# How the Library sets an axis label (motion.js, sceneGraphic): DM Mono, in which every character is 0.6 of the type
# size wide, at 48 px on a threshold axis and 33 px on a scale, both for a template 1080 px wide and scaled with it.
MONO_ADVANCE = 0.6
TICK_SIZE = {'threshold-axis': 48, 'scale': 33}
TICK_GAP = 0.5  # the least gap between two labels, in characters
# The two ends of a timeline: a clock time, a year or a short amount, five characters at most as in the template.
END_LABEL = re.compile(r'^[0-9A-Za-z£$€%.:]{1,5}$')


class PieceError(Exception):
    """A plain-words reason the piece cannot be filled."""


def registry():
    """The v5 registry with the News Bill's beside it (scripts/library/bill_carousel.py): one list of sets and items."""
    return bill_carousel.merged(json.loads((LIBRARY / 'library.json').read_text(encoding='utf-8')))


def facts_path(target):
    path = Path(target)
    if path.is_dir():
        path = path / 'cover-facts.json'
    if not path.is_file():
        raise PieceError(f'no cover facts at {path}: give the piece folder (docs/plans/<day>) or its cover-facts.json')
    return path.resolve()


def relative(path, start):
    return Path(os.path.relpath(Path(path).resolve(), Path(start).resolve())).as_posix()


def proof_facts(facts):
    """The piece's proof as its facts give it, checked against the piece's sources: recorded on every receipt."""
    proof = (facts.get('cover') or {}).get('proof') or (facts.get('thumbs') or {}).get('proof')
    if not proof:
        return None
    if not any(proof.get(k) for k in ('image', 'pdf', 'page', 'html')):
        raise PieceError('"proof" names no picture: give "image", "pdf", "page" or "html" from one of the checked sources of the piece')
    sources = facts.get('sources') or {}
    if sources and proof.get('source') not in sources:
        raise PieceError(f'"proof": "source" must be one of the sources of the piece ({", ".join(sources)}), not {proof.get("source")!r}')
    return {k: proof.get(k) for k in ('image', 'pdf', 'page', 'html', 'source', 'tag')}


def proof_image(facts, base):
    """The proof as a picture on this machine, through the old drawer's own capture and checks (receipt.proof_of).
    Only a slot that shows the proof needs it; a page or PDF proof is fetched once into .cache/proofs."""
    proof = (facts.get('cover') or {}).get('proof') or (facts.get('thumbs') or {}).get('proof')
    if not proof:
        return None
    sys.path.insert(0, str(ROOT / 'scripts' / 'pages'))
    import receipt  # noqa: E402  (the proof capture and its source checks)
    try:
        checked = receipt.proof_of({'proof': proof}, facts, base)
    except SystemExit as exc:
        raise PieceError(f'the proof is not usable: {exc}') from exc
    return Path(checked['path'])


def text_slots(item):
    slots = item.get('slots') or {}
    return [name for name, rule in slots.items()
            if rule.get('role') not in ('photo', 'document', 'screenshot', 'logos') and 'headshot' not in name]


def _sourced(facts, entry, where):
    """Why this device entry is not traceable to the piece's sources, or None."""
    sources = facts.get('sources') or {}
    if not sources:
        return f'{where} needs the "sources" of the piece in the cover facts, so its numbers can be traced'
    if not isinstance(entry, dict) or entry.get('source') not in sources:
        return f'{where} needs "source", one of the sources of the piece ({", ".join(sources)})'
    return None


def _tick_room(ticks, kind, op, item):
    """Why these four labels do not fit side by side on this axis, or None. The template draws the first three from
    the left of their marks and the last from the right of its mark, a third of the axis apart, and no Library gate
    measures whether two of them meet. So each label, and a gap of at least half a character after it, must end
    before the next label starts. (The tightest of the Library's own sample axes keeps three quarters of a character.)"""
    step = op['rect'][2] / 3
    advance = MONO_ADVANCE * TICK_SIZE[kind] * item['width'] / 1080
    wide = [len(t) for t in ticks]
    gap = TICK_GAP * advance
    # The first two labels each have a whole step. The third shares the last step with the fourth, which is drawn back
    # from the right end of the axis.
    alone = max(wide[0], wide[1]) * advance + gap
    shared = (wide[2] + wide[3]) * advance + gap
    if alone > step or shared > step:
        room = int((step - gap) // advance)
        return (f'the labels are too long to sit side by side: this axis has room for {room} characters between two marks, '
                f'which the third and fourth labels share (they are {wide[2]} and {wide[3]} characters, and the longest of '
                f'the first two is {max(wide[0], wide[1])}). Use a shorter unit or a rounder number')
    return None


def _ticks(entry, headline, where, kind=None, op=None, item=None):
    """Four evenly spaced axis labels that end on the number the headline shows, short enough to sit side by side on
    the axis of this template. Returns (ticks, problem)."""
    ticks = entry.get('ticks') if isinstance(entry, dict) else None
    if not isinstance(ticks, list) or len(ticks) != 4 or not all(isinstance(t, str) for t in ticks):
        return None, f'{where} needs "ticks", the four labels of its axis from left to right'
    parts = [TICK.match(t) for t in ticks]
    if not all(parts):
        return None, f'{where}: each tick is one number with a short unit, such as "30 s", "60 %" or "$5"'
    if len({(m['before'], m['after']) for m in parts}) != 1:
        return None, f'{where}: the four ticks share one unit'
    values = [float(m['number']) for m in parts]
    steps = [b - a for a, b in zip(values, values[1:])]
    if steps[0] <= 0 or any(abs(step - steps[0]) > 1e-9 for step in steps):
        return None, f'{where}: the ticks rise in equal steps, because the template draws them at equal distances'
    # The filled bar runs the whole axis, so the last tick is the number the headline states.
    if parts[-1]['number'] not in re.findall(r'\d+(?:\.\d+)?', headline or ''):
        return None, (f'{where}: the last tick ({ticks[-1]}) is the number its headline_1 states, '
                      'because the filled bar runs the whole axis')
    if op is not None:
        crowded = _tick_room(ticks, kind, op, item)
        if crowded:
            return None, f'{where}: {crowded}'
    return ticks, None


def _box(value, limit=None):
    """[x, y, w, h] as whole pixels inside limit ([x, y, w, h]), or None."""
    if (not isinstance(value, list) or len(value) != 4
            or not all(isinstance(n, int) and not isinstance(n, bool) for n in value)):
        return None
    x, y, w, h = value
    if x < 0 or y < 0 or w <= 0 or h <= 0:
        return None
    if limit and (x < limit[0] or y < limit[1] or x + w > limit[0] + limit[2] or y + h > limit[1] + limit[3]):
        return None
    return value


def proof_screenshot(facts, base, out_dir, evidence, ink=None):
    """Register the piece's checked proof as the pack's source screenshot, once. Returns its [width, height]."""
    proof_path = proof_image(facts, base)
    if proof_path is None:
        return None
    from PIL import Image
    with Image.open(proof_path) as im:
        size = list(im.size)
    shot = evidence['screenshots'].setdefault('piece-proof', {
        'name': 'The piece\'s proof', 'source': str(facts.get('cover', {}).get('proof', {}).get('tag') or 'source'),
        'src': relative(proof_path, out_dir), 'size': size, 'crops': [[0, 0, *size]]})
    if ink is not None:
        shot['key_ink_px'] = ink
    return size


def device_data(facts, base, item, words, out_dir, evidence):
    """The piece's own sourced numbers for each data device this template draws: (data for the pack, problems).
    A template with no device gives ({}, []). One with a device and no numbers from the piece is a problem, so
    another story's sample data is never drawn."""
    item_id = item['id']
    ops = [op for op in item.get('scene') or [] if op['kind'] in FIXED_DEVICES]
    kinds = sorted({op['kind'] for op in ops})
    if not kinds:
        return {}, []
    all_data = (facts.get('library') or {}).get('data')
    given = all_data.get(item_id) if isinstance(all_data, dict) else None
    if given is None:
        return {}, [f'{item_id} draws the template\'s own sample data ({", ".join(kinds)}) unless the piece gives its '
                    f'own sourced numbers (library.data.{item_id} in the cover facts)']
    if item.get('motion'):
        return {}, [f'{item_id} is a moving template, and its motion counts the template\'s own sample data '
                    f'({", ".join(kinds)}): only a still template takes the numbers of a piece']
    if not isinstance(given, dict):
        return {}, [f'library.data.{item_id} is an object keyed by device ({", ".join(kinds)})']
    problems = [f'library.data.{item_id}.{kind}: {item_id} draws no such device' for kind in sorted(set(given) - set(kinds))]
    data = {}
    for kind in kinds:
        where = f'library.data.{item_id}.{kind}'
        entry = given.get(kind)
        if entry is None:
            problems.append(f'{where} is missing: {item_id} draws that device, and it would show the template\'s sample data')
            continue
        if kind == 'evidence':
            # The source is the piece's proof, which receipt.proof_of has already checked against the piece's sources.
            if not isinstance(entry, dict):
                problems.append(f'{where} is an object with "crop" and "highlights"')
                continue
            size = proof_screenshot(facts, base, out_dir, evidence)
            if size is None:
                problems.append(f'{where} crops the proof of the piece, and the cover facts give none (cover.proof)')
                continue
            crop = _box(entry.get('crop'), [0, 0, *size])
            marks = entry.get('highlights')
            if crop is None:
                problems.append(f'{where}.crop is [x, y, width, height] in whole pixels inside the proof ({size[0]} x {size[1]})')
            elif not isinstance(marks, list) or any(_box(mark, crop) is None for mark in marks):
                problems.append(f'{where}.highlights is a list of [x, y, width, height] boxes inside the crop')
            else:
                data[kind] = {'value': 'piece-proof', 'crop': crop, 'highlights': marks}
            continue
        count = sum(op['kind'] == kind for op in ops)
        entries = entry if isinstance(entry, list) else [entry]
        if len(entries) != count:
            problems.append(f'{where}: {item_id} draws {count} of these, so give {count} in the template\'s order')
            continue
        made = []
        for n, one in enumerate(entries, 1):
            here = where if count == 1 else f'{where}[{n}]'
            unsourced = _sourced(facts, one, here)
            if unsourced:
                problems.append(unsourced)
            elif kind == 'meter':
                bars, played = one.get('count'), one.get('played')
                whole = all(isinstance(v, int) and not isinstance(v, bool) for v in (bars, played))
                if not whole or not 1 <= bars <= MAX_METER_BARS or not 0 <= played <= bars:
                    problems.append(f'{here} needs "count", 1 to {MAX_METER_BARS} bars, and "played", how many of them are lit')
                else:
                    made.append({'count': bars, 'played': played, 'source': one['source']})
            elif kind == 'timeline':
                ends = [one.get('start'), one.get('end')]
                if not all(isinstance(v, str) and END_LABEL.match(v) for v in ends):
                    problems.append(f'{here} needs "start" and "end", each five characters at most, such as "0:00" and "0:30"')
                else:
                    made.append({'start': ends[0], 'end': ends[1], 'source': one['source']})
            else:  # threshold-axis, scale
                ticks, wrong = _ticks(one, words.get('headline_1'), here, kind, [op for op in ops if op['kind'] == kind][n - 1], item)
                if wrong:
                    problems.append(wrong)
                else:
                    made.append({'ticks': ticks, 'source': one['source']})
        if len(made) == count:
            data[kind] = made if kind == 'meter' else made[0]
    return (data if not problems else {}), problems


def _check_bindings(deck, by_id, content, images, fmt):
    """A checked deck cannot be used as a receipt for different words or a sample photograph."""
    def plain(value):
        return ' '.join(value.split()) if isinstance(value, str) else ''

    problems = []
    for n, slide in enumerate(deck['slides'][1:], 2):
        item_id = slide['template']
        item = by_id[item_id]
        remaining = set(text_slots(item))
        extras = set(content[item_id]) - set(item['slots'])
        if extras:
            problems.append(f'slide {n}: unknown {item_id} slots {", ".join(sorted(extras))}')
        for role, element in slide['text'].items():
            primary = fmt['library_slots'].get(role, {}).get(item_id) or {'site': 'label_1'}.get(role)
            slot = element.get('slot') or primary or {'support': 'body_1', 'label': 'label_1'}.get(role, role)
            # The versus slide splits one counted support line over the two comparison columns.
            slots = element.get('slots', [slot])
            if (not isinstance(slots, list) or not slots or not all(isinstance(key, str) for key in slots)
                    or ('slot' in element and 'slots' in element)
                    or len(set(slots)) != len(slots) or not remaining.issuperset(slots)
                    or (role in ('credit', 'source', 'counter') and slots != [role])
                    or (primary and slots != [primary]) or (len(slots) > 1 and role not in ('support', 'label'))):
                problems.append(f'slide {n}: {role} must name its Library text slot(s)')
                continue
            remaining.difference_update(slots)
            values = [plain(content[item_id][key]) for key in slots]
            if not all(values) or ' '.join(values) != plain(element.get('words')):
                problems.append(f'slide {n}: {role} differs from {item_id}.{", ".join(slots)} in cover-facts.json')
        if remaining:
            problems.append(f'slide {n}: the deck omits {item_id} text slots {", ".join(sorted(remaining))}')
        for key, rule in item['slots'].items():
            if rule['role'] == 'photo' and (key not in images.get(item_id, {}) or key in content[item_id]):
                problems.append(f'slide {n}: give {item_id}.{key} in library.images, never a sample image')
    if problems:
        raise PieceError('the deck and Library pack disagree:\n  - ' + '\n  - '.join(problems))


def carousel_pack(facts, base, set_name, library, out_dir, evidence, deck=None):
    sets = library['carousel_sets']
    if set_name not in sets:
        raise PieceError(f'there is no carousel set {set_name!r}: the sets are {", ".join(sets)}')
    chosen = sets[set_name]
    order = [chosen['cover'], *chosen['inside'], chosen['close']]
    if deck is not None:
        sys.path.insert(0, str(ROOT / 'scripts'))
        import carousel_format
        fmt = carousel_format.rules()
        problems = carousel_format.deck_problems(deck, fmt, library)
        if problems:
            raise PieceError('the deck does not hold the format: ' + '; '.join(problems))
        if deck.get('set') != set_name or [s['template'] for s in deck['slides']] != order:
            raise PieceError('the deck differs from the set on this checkout. Repeated slots need distinct piece inputs')
        # The registry's sample opener contains fixed values. Only the cover maker may draw slide 1.
        order = order[1:]
    content, images, data = fill(facts, base, order, library, out_dir, evidence, 'the carousel set')
    if deck is not None:
        _check_bindings(deck, {i['id']: i for i in library['items']}, content, images, fmt)
    outputs = [(item_id, f'carousel/slide-{n:02d}.png') for n, item_id in enumerate(order, 2 if deck is not None else 1)]
    return content, images, data, outputs


def card_pack(facts, base, template, library, out_dir, evidence):
    """One card from one Library template, by the carousel's own rules (fill)."""
    if template not in CARD_TEMPLATES:
        raise PieceError(f'{template!r} is not a card template: the cards are {", ".join(CARD_TEMPLATES)} '
                         '(a new one is a row in CARD_TEMPLATES and config/asset-routes.json)')
    by_id = {item['id']: item for item in library['items'] if item.get('status') != 'retired'}
    if template not in by_id:
        raise PieceError(f'{template} is not a live Library template')
    content, images, data = fill(facts, base, [template], library, out_dir, evidence, 'the card',
                                 own_pictures=template not in HOUSE_PICTURE_CARDS, checked_pictures=True)
    outputs = [(template, f'card/{template}.png')]
    if (by_id[template].get('motion') or {}).get('tracks'):
        # A moving card (a chapter card in a cut) is also filmed, by the template's own timeline at 25 fps.
        outputs.append((template, f'card/{template}.mp4'))
    return content, images, data, outputs


def _logos(given, item, words, base, out_dir, library, evidence):
    """A template that draws a company mark takes the story's own, named in its "logos" list, or none ([]).
    Returns the problems; the marks are registered as the pack's tool logos."""
    item_id = item['id']
    rows = sum(op['kind'] == 'logo' for op in item.get('scene') or [])
    if not rows:
        return []
    names = words.get('logos')
    if not isinstance(names, list) or not all(isinstance(name, str) for name in names) or len(names) > rows:
        return [f'{item_id} draws a company mark from the template\'s sample: give library.{item_id}.logos, the marks of '
                f'this story ({rows} at most), or [] for none']
    own = given.get('logos') if isinstance(given.get('logos'), dict) else {}
    problems = []
    for name in names:
        if name in (library.get('tool_logos') or {}):
            continue
        record = own.get(name)
        src = (base / record['src']).resolve() if isinstance(record, dict) and isinstance(record.get('src'), str) and record['src'].strip() else None
        if src is None or not isinstance(record.get('name'), str) or not record['name'].strip():
            problems.append(f'{item_id} logo {name!r} needs library.logos.{name} with "src", the company\'s own mark, and "name"')
        elif not src.is_file():
            problems.append(f'{item_id} logo {name!r}: the mark is missing: {src}')
        else:
            evidence['tool_logos'][name] = {'name': record['name'], 'src': relative(src, out_dir)}
    return problems


def _headshot(item, library):
    """A slot that stands Krish's approved headshot needs that private file on this machine, or the template would
    draw its camera guide in its place. Returns the problems."""
    problems = []
    for op in item.get('scene') or []:
        if op['kind'] == 'photo' and 'headshot' in str(op.get('slot') or ''):
            filed = ((library.get('photos') or {}).get(op.get('value')) or {}).get('path')
            if not filed or not (ROOT / filed).is_file():
                problems.append(f'{item["id"]} stands the approved headshot on the frame, and that private file '
                                f'({filed or "no path in the registry"}) is not on this machine: make this card where it is filed')
    return problems


def _picture_record(item_id, slot, rule, record, src):
    """Why the Library's page would refuse this picture record, or None: the page's own two rules (imagery.js,
    acceptCarouselImage, and library.html, loadCarouselImage), said here in plain words before anything is drawn. A
    slot marked source_only takes the story's original picture with its source and credit. Every other picture slot
    takes a picture made for the piece, 4:5 and at least 2048 pixels on its long side, with the record of how it was
    made."""
    where = f'library.images.{item_id}.{slot}'
    if rule.get('source_only'):
        if not all(isinstance(record.get(key), str) and record[key].strip() for key in ('source', 'credit')):
            return f'{where} is the story\'s original picture, so it needs "source", where it was published, and "credit"'
        return None
    made = (record.get('imagery_style') == rule.get('imagery_style')
            and all(isinstance(record.get(key), str) and record[key].strip() for key in ('prompt', 'model', 'date'))
            and isinstance(record.get('credits'), (int, float)) and not isinstance(record.get('credits'), bool)
            and record['credits'] >= 0)
    if not made:
        return (f'{where} is a picture made for the piece, so it needs the record of how it was made: "imagery_style" '
                f'{rule.get("imagery_style")} (the style this slot takes, IMAGERY.md), "prompt", "model", "date" and '
                '"credits", what it cost. A photograph with a source and a credit is not taken by this slot')
    from PIL import Image
    try:
        with Image.open(src) as picture:
            width, height = picture.size
    except OSError as error:
        return f'{where}: the picture could not be read: {error}'
    if abs(width / height - 0.8) > 0.006 or max(width, height) < 2048:
        return (f'{where} is {width} x {height}: this slot takes a 4:5 picture at least 2048 pixels on its long side '
                '(2048 x 2560 is the house size)')
    return None


def fill(facts, base, order, library, out_dir, evidence, what, own_pictures=False, checked_pictures=False):
    """Every template in order filled from the piece's facts, or PieceError naming each missing slot. With
    own_pictures, every picture slot must come from the piece too (never the template's sample picture). With
    checked_pictures, each picture record is held to the Library page's own rule for its slot before anything is
    drawn."""
    by_id = {item['id']: item for item in library['items'] if item.get('status') != 'retired'}
    given = facts.get('library') or {}
    if not isinstance(given, dict) or not isinstance(given.get('images', {}), dict):
        raise PieceError('cover-facts.json needs a library object with images keyed by template')
    content, images, data, problems = {}, {}, {}, []
    for item_id in order:
        item = by_id[item_id]
        if not isinstance(given.get(item_id, {}), dict) or not isinstance(given.get('images', {}).get(item_id, {}), dict):
            problems.append(f'{item_id} needs text and image records keyed by Library slot')
            continue
        words = dict(given.get(item_id) or {})
        own, wrong = device_data(facts, base, item, words, out_dir, evidence)
        if wrong:
            problems.extend(wrong)
            continue
        if own:
            data[item_id] = own
        problems.extend(_logos(given, item, words, base, out_dir, library, evidence))
        problems.extend(_headshot(item, library))
        if own_pictures:
            for name, rule in (item.get('slots') or {}).items():
                if rule.get('role') == 'photo' and 'headshot' not in name and name not in (given.get('images', {}).get(item_id) or {}):
                    problems.append(f'{item_id} needs its {name} picture from the piece (library.images.{item_id}.{name} in the '
                                    'cover facts), never the template\'s sample picture')
        for name in text_slots(item):
            if name not in words:
                problems.append(f'{item_id} needs its {name} from the piece (library.{item_id}.{name} in the cover facts)')
        for name, rule in (item.get('slots') or {}).items():
            if rule.get('role') == 'document':
                ink = given.get('proof_ink_px')
                if not isinstance(ink, (int, float)) or ink <= 0:
                    problems.append('a document slot needs "proof_ink_px" in the facts\' "library" block (the painted height of the '
                                    'proof\'s key line in source pixels), so the reading floor is checked')
                    continue
                if proof_screenshot(facts, base, out_dir, evidence, ink) is None:
                    problems.append(f'{item_id} {name} needs the piece\'s proof (cover.proof)')
                    continue
                words[name] = 'piece-proof'
        content[item_id] = words
        for slot, record in ((given.get('images') or {}).get(item_id) or {}).items():
            if item['slots'].get(slot, {}).get('role') != 'photo':
                problems.append(f'{item_id}.{slot} is not a photo slot')
                continue
            if not isinstance(record, dict) or not isinstance(record.get('src'), str) or not record['src'].strip():
                problems.append(f'{item_id}.{slot} needs a picture path in src')
                continue
            record = dict(record)
            src = (base / record['src']).resolve()
            if not src.is_file():
                problems.append(f'{item_id} {slot}: the picture is missing: {src}')
                continue
            if checked_pictures:
                wrong = _picture_record(item_id, slot, item['slots'][slot], record, src)
                if wrong:
                    problems.append(wrong)
                    continue
            record['src'] = relative(src, out_dir)
            images.setdefault(item_id, {})[slot] = record
    if problems:
        raise PieceError(f'{what} cannot be filled from this piece:\n  - ' + '\n  - '.join(problems))
    return content, images, data


def build_pack(facts_file, set_name, out_dir, card=None, deck=None):
    """(pack dict, outputs [(template id, relative output name)], receipt extras). With card, one card instead."""
    if set_name in ('covers', 'video'):
        raise PieceError(COVER_ROUTE)
    facts = json.loads(facts_file.read_text(encoding='utf-8'))
    if not isinstance(facts, dict):
        raise PieceError('cover-facts.json must contain a piece object')
    base = facts_file.parent
    library = registry()
    evidence = {'tool_logos': {}, 'screenshots': {}}
    extra = {'proof': proof_facts(facts)}
    if card:
        content, images, data, outputs = card_pack(facts, base, card, library, out_dir, evidence)
        set_name = f'card:{card}'
    else:
        content, images, data, outputs = carousel_pack(facts, base, set_name, library, out_dir, evidence, deck)
    pack = {'piece': {'facts': relative(facts_file, out_dir), 'set': set_name, 'date': facts.get('date'),
                      'subchannel': facts.get('subchannel')},
            'content': content, 'images': images, 'evidence': evidence}
    if data:
        # The piece's own sourced numbers, drawn by the Library in place of each device's sample (render.py, libraryData).
        pack['data'] = data
    return pack, outputs, extra


def render(pack_file, templates, filmed=()):
    """Run the Library's renderer on the pack, for these templates only: the stills with their fit and ink checks,
    then the film of each template in filmed. Returns the pack's output folder."""
    jobs = [['--items', ','.join(templates)]]
    if filmed:
        jobs.append(['--motion', '--items', ','.join(filmed)])
    env = dict(os.environ, PYTHONUTF8='1')
    for job in jobs:
        command = [sys.executable, '-B', 'render.py', '--carousel-pack', str(pack_file), *job]
        done = subprocess.run(command, cwd=LIBRARY, env=env, capture_output=True, text=True, encoding='utf-8')
        said = (done.stdout or '') + (done.stderr or '')
        if done.returncode:
            refused = re.findall(r'REFUSED[^\n]*|Error: [^\n]*', said)
            raise PieceError('the Library refused the pack:\n  ' + ('\n  '.join(dict.fromkeys(refused)) or said.strip()[-1500:]))
    folder = PACKS / hashlib.sha256(pack_file.read_bytes()).hexdigest()[:16]
    if not (folder / 'items').is_dir():
        raise PieceError(f'the renderer finished but wrote no items under {folder}')
    return folder


def copy_outputs(folder, outputs, out_dir, set_name, extra, pack_sha):
    from PIL import Image
    written = []
    for template, name in outputs:
        filmed = name.endswith('.mp4')
        source = folder / ('motion' if filmed else 'items') / f'{template}{".mp4" if filmed else ".png"}'
        if not source.is_file():
            raise PieceError(f'the renderer wrote no {source.name}')
        target = out_dir / name
        target.parent.mkdir(parents=True, exist_ok=True)
        if target.suffix.lower() == '.jpg':
            with Image.open(source) as im:
                im.convert('RGB').save(target, 'JPEG', quality=92)
        else:
            shutil.copyfile(source, target)
        written.append((template, target))
    return [target for _, target in written]


def post_pack_entries(set_name, written, out_dir, logos):
    """The post.json "files" entries for what was written, as scripts/post-pack/build.py reads them."""
    if set_name.startswith('card:'):
        template = set_name[5:]
        # A chapter card belongs to a cut, so it files with the video; every other card is a social image.
        category = 'video' if template.startswith('video-') else 'social'
        return [{'category': category, 'file': relative(path, out_dir),
                 'purpose': (f'Film of the card ({template}), from the Library.' if path.suffix == '.mp4'
                             else f'Single card ({template}), from the Library.')} for path in written]
    return [{'category': 'social', 'file': relative(path, out_dir),
             'purpose': f'Carousel slide {n} of {len(written)} ({set_name}), from the Library.'} for n, path in enumerate(written, 1)]


def sha256_of(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


RECEIPT = 'library-receipt.json'


def write_receipt(out_dir, pack, pack_file, outputs, written, extra, look=None):
    """library-receipt.json beside the pack: which files this run wrote, from which pack, for which piece. It binds
    each file's bytes to the pack's bytes, so a later step (the Saturday Note) can tell this run's card from any other
    picture of the same name. It is a record, not a signature: it shows what this command wrote, and a file somebody
    wrote by hand with a matching receipt would read the same."""
    receipt = {'schema': 'content-engine-library-receipt/1', **({'look': look} if look else {}), 'set': pack['piece']['set'], 'piece': pack['piece'],
               'pack': {'file': pack_file.name, 'sha256': sha256_of(pack_file)}, 'proof': extra.get('proof'),
               'files': [{'file': relative(path, out_dir), 'template': template, 'sha256': sha256_of(path)}
                         for (template, _), path in zip(outputs, written)]}
    (out_dir / RECEIPT).write_text(json.dumps(receipt, indent=1, ensure_ascii=False) + '\n', encoding='utf-8')
    return receipt


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split('\n\n', 1)[0])
    parser.add_argument('piece', help='the piece folder (docs/plans/<day>) or its cover-facts.json')
    which = parser.add_mutually_exclusive_group(required=True)
    which.add_argument('--set', dest='set_name', help='a carousel set name (covers and thumbnails: scripts/covers/make_covers.py)')
    which.add_argument('--card', help=f'one card from a single Library template ({", ".join(CARD_TEMPLATES)})')
    parser.add_argument('--out', type=Path, help='where the files go (default .cache/library/<piece folder>/<set>)')
    parser.add_argument('--deck', type=Path, help='bind the interior and close to this checked deck, reserving slide 1 for make_covers')
    parser.add_argument('--pack-only', action='store_true', help='write the pack and stop, rendering nothing')
    looks.add_argument(parser)
    args = parser.parse_args(argv)
    undo = lambda: None  # noqa: E731
    try:
        facts_file = facts_path(args.piece)
        kind = args.set_name or f'card-{args.card}'
        out_dir = (args.out or ROOT / '.cache' / 'library' / facts_file.parent.name / kind).resolve()
        out_dir.mkdir(parents=True, exist_ok=True)
        deck = None
        if args.deck:
            if args.card:
                raise PieceError('--deck is for a carousel set only')
            deck = json.loads(args.deck.read_text(encoding='utf-8'))
            if not isinstance(deck, dict) or deck.get('piece') != args.piece:
                named = deck.get('piece') if isinstance(deck, dict) else None
                raise PieceError(f'give the deck for this piece: {args.deck} is for {named or "no piece it names"}, and this run is for '
                                 f'{args.piece}. A copied deck keeps the piece it was copied from: change its "piece" line')
        # One look for the whole piece: this settles it in cover-facts.json, and every other maker reads it there.
        look, undo = looks.settle(facts_file, args.look, [out_dir / 'carousel-receipt.json', out_dir / 'covers.json'])
        if args.set_name:
            args.set_name = bill_carousel.twin(args.set_name, look)
            if bill_carousel.is_set(args.set_name):
                return news_bill(facts_file, args.set_name, out_dir, deck, args.pack_only)
        elif look != 'v5':
            raise PieceError(f'the News Bill has no single card. {looks.NEEDS_V5} A card posted by itself is a piece of its own: give it '
                             'its own folder and cover-facts.json, and the series piece keeps its look')
        pack, outputs, extra = build_pack(facts_file, args.set_name, out_dir, card=args.card, deck=deck)
        set_name = pack['piece']['set']
        pack_file = out_dir / 'library-pack.json'
        pack_file.write_text(json.dumps(pack, indent=1, ensure_ascii=False), encoding='utf-8')
        print(f'Pack: {pack_file}')
        if args.pack_only:
            return 0
        templates = list(dict.fromkeys(template for template, _ in outputs))
        filmed = list(dict.fromkeys(template for template, name in outputs if name.endswith('.mp4')))
        folder = render(pack_file, templates, filmed)
        written = copy_outputs(folder, outputs, out_dir, set_name, extra, sha256_of(pack_file))
        ordered = [out_dir / 'carousel/slide-01.png', *written] if deck is not None else written
        entries = post_pack_entries(set_name, ordered, out_dir, extra.get('logos') or [])
        (out_dir / 'post-pack-files.json').write_text(json.dumps(entries, indent=1), encoding='utf-8')
        write_receipt(out_dir, pack, pack_file, outputs, written, extra, look if looks.names_itself(look, facts_file) else None)
        for path in written:
            print(f'Wrote {path}')
        print(f'post.json "files" entries: {out_dir / "post-pack-files.json"}')
        print(f'Receipt: {out_dir / RECEIPT}')
        print('Next: look at every ' + ('card' if args.card else 'slide') + ' at full and phone size.')
        return 0
    except (PieceError, bill_carousel.BillError, OSError, ValueError) as error:
        undo()
        print(f'make_piece: {error}\n{looks.way_out(error, args.piece)}'.rstrip(), file=sys.stderr)
        return 1


def news_bill(facts_file, set_name, out_dir, deck, pack_only):
    """A News Bill set: the same facts, the same deck check and the same output names, drawn by bill_carousel."""
    if deck is not None:
        import carousel_format
        problems = carousel_format.deck_problems(deck, carousel_format.rules(), carousel_format.library())
        if problems:
            raise PieceError('the deck does not hold the format: ' + '; '.join(problems))
    _, records = bill_carousel.build(facts_file, set_name, out_dir, deck=deck, pack_only=pack_only)
    print(f'Pack: {out_dir / "library-pack.json"}')
    if pack_only:
        return 0
    written = [out_dir / record['file'] for record in records]
    ordered = [out_dir / 'carousel/slide-01.png', *written] if deck is not None else written
    (out_dir / 'post-pack-files.json').write_text(json.dumps(post_pack_entries(set_name, ordered, out_dir, []), indent=1), encoding='utf-8')
    cards = bill_carousel.cards(records)
    (out_dir / 'bill-carousel.json').write_text(json.dumps({'look': bill_carousel.LOOK, 'set': set_name, 'slides': records, 'cards': cards}, indent=1, ensure_ascii=False) + '\n', encoding='utf-8')
    bill_carousel.remember(out_dir)
    for path in written:
        print(f'Wrote {path}')
    for note in bill_carousel.compare_with(records):
        print(f'compare: {note}')
    for note in bill_carousel.look_at(records):
        print(f'look at this: {note}')
    print(f'{len(cards)} cards to compare with their sources. Nothing here is filed until a named reader has answered each: python3 scripts/covers/bill_cards.py {out_dir}')
    print('The first slide comes from scripts/covers/make_covers.py. These slides have no receipt: a '
          'carousel is made, checked and given its receipt only by scripts/carousel_make.py, which checks the signed '
          'frames first.')
    print('Next: look at every slide at full and phone size.')
    return 0


if __name__ == '__main__':
    sys.exit(main())
