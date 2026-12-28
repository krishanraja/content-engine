"""A search for wrong values in the News Bill look, in place of a list of the ones already met.

Five rounds of judges each found new ways for a wrong value to be printed, and tests/news_bill_tricks_test.py remembers
them. This file looks for the ones nobody has met. It builds a small world in which it knows the truth (how many, of how
many, in what multiplier, currency and unit, whether that is a share or a rise, what the source's whole sentence says, what
licence a picture has), writes the piece's facts from that world, sometimes with a field left out or wrong, and gives them to
the real makers: the slides, the covers, the article figures, a cut's landing and the weekly email. One property is asked of
each: whatever is printed or drawn is what the piece states in a field, in full, or the piece is refused.

The truth is the world's own, never the makers' reading of the words, so the test cannot share their mistakes. It reads
only what a maker gives back: the page's own shapes and words, its refusal, and the lines a person is asked to read.

The seed is fixed, so a failure is the same on every machine: NEWS_BILL_SEED and NEWS_BILL_CASES look elsewhere or longer.
`python tests/news_bill_property_test.py --search` prints everything the search finds, and NEWS_BILL_ROOT points it at another
checkout. On commit 5bc04970, which passed every test it had, it finds each of that round's four faults.

The five searches for amounts of more than one part came in round seven. On commit 2d365156, which passed every test it had,
2,000 cases of each find: 481 wrong two-number amounts ("1 in 10" drawn over a recorded "1 out of 14"), 490 wrong rates ("$2
per thousand output tokens" where that is the input price), 826 wrong periods, 1,133 wrong directions and 743 wrong amounts in
words. "Wrong" counts both a false line that is printed and an honest one that is refused.

A machine cannot tell whether a caption means what its source means, and this search does not claim to look for that: what
it cannot compare is a card a named reader answers (scripts/covers/bill_cards.py, tests/news_bill_cards_test.py)."""
from collections import Counter
import html as html_module
import inspect
import json
import os
from pathlib import Path
import random
import re
import sys
import tempfile
import unittest

ROOT = Path(os.environ.get('NEWS_BILL_ROOT') or Path(__file__).resolve().parents[1])
sys.path[:0] = [str(ROOT / part) for part in ('scripts', 'scripts/library', 'scripts/covers', 'scripts/pages', 'scripts/edition')]
import bill_carousel as bc
import cover_facts
import figure_check
import news_bill
from velib import compile as ve_compile

SEED = int(os.environ.get('NEWS_BILL_SEED') or 20261227)
CASES = int(os.environ.get('NEWS_BILL_CASES') or 600)
FIELDS = 'data.whole' in inspect.getsource(bc._data)   # an older checkout names a bar's whole by a bare number, data.of

POWERS = {'': 0, 'k': 3, 'K': 3, ' thousand': 3, 'm': 6, 'M': 6, ' million': 6, 'bn': 9, 'Bn': 9, ' billion': 9, 'tn': 12, ' trillion': 12}
NAMES = {0: '', 3: 'thousand', 6: 'million', 9: 'billion', 12: 'trillion'}
CURRENCY = ('$', '\u00a3', '\u20ac')
UNITS = ('people', 'staff', 'tokens', 'songs', 'hours', 'days', 'shops')
ROSE = ('rose', 'jumped', 'surged', 'climbed', 'grew', 'soared', 'spiked', 'went up', 'increased', 'fell', 'dropped', 'slid', 'sank', 'shrank', 'went down')
CHANGED = ('raise', 'rise', 'jump', 'surge', 'spike', 'increase', 'uplift', 'boost', 'price hike', 'premium', 'cut', 'drop', 'fall', 'decline', 'discount', 'growth')
LIMITS = ('not', 'never', 'no', 'only', 'unless', 'until', 'if', 'except', 'without')
WORDS = {2: 'two', 3: 'three', 4: 'four', 5: 'five', 6: 'six', 7: 'seven', 8: 'eight', 9: 'nine', 10: 'ten', 12: 'twelve', 15: 'fifteen', 20: 'twenty', 30: 'thirty',
         40: 'forty', 50: 'fifty', 60: 'sixty', 90: 'ninety'}


def value(n, power):
    return n * 10 ** power


def base_facts(entry='The Journal, 9 April 2026: The board was opened to all staff'):
    return {'subchannel': 'mind.the.gap', 'date': '2026-11-13', 'piece_id': 'story', 'headline': 'Piece', 'sources': {'s1': [entry, 'https://thejournalpaper.net/board']},
            'cover': {'headline': ['Then it shut.'], 'proof': {'source': 's1', 'tag': 'Journal', 'alt': ''}}, 'thumbs': {'headline': ['IT SHUT']},
            'image_led': {'proof_caption': 'The Journal, 9 April 2026', 'proof_quote': 'opened to all staff', 'proof_mark': 'all staff'}}


SOUND = {'carousel-nb-chart': {'headline_1': '60 staff', 'body_1': 'were on the board the day it opened to everyone', 'data': {'rows': [{'n': 60}], 'source': 's1', 'sentence': '60 staff were on the board the day it opened to everyone'}},
         'carousel-nb-document': {'headline_1': 'Then it shut.', 'source': 'The Journal, 9 April 2026', 'quote': {'words': 'The board was opened to all staff', 'mark': 'all staff', 'source': 's1'}},
         'carousel-nb-why': [{'headline_1': 'Nobody needed the tasks', 'body_1': 'The chart counted use.'}, {'headline_1': 'Then the firm backed down', 'body_1': 'It took the chart away.'}],
         'carousel-nb-close': {'body_1': 'Whatever you count, people learn to make.', 'label_1': 'makeyourmindup.ai'}}


def slide(item, words, change=None):
    """(page, slide) of one slide of an otherwise sound set, or (None, the refusal)."""
    facts = base_facts()
    if change:
        change(facts)
    facts['library'] = {'order': ['carousel-nb-chart', 'carousel-nb-document', 'carousel-nb-why', 'carousel-nb-why'], **json.loads(json.dumps(SOUND)), item: words}
    with tempfile.TemporaryDirectory() as home:
        try:
            made = next(s for s in bc.slides(facts, Path(home), 'piece-nb') if s['template'] == item)
        except bc.BillError as error:
            return None, str(error)
        return bc.document(made, facts, '#FF6A4D'), made


def told(made):
    """Every line a person is asked to read about one slide."""
    if 'doubts' in made:
        return [*made['compare'], *made['doubts']]
    return bc.look_at([{**{key: made.get(key) for key in ('quote', 'compare')}, 'slide': 2,
                        **({'quote': {**made['quote'], 'outlet': made['quote'].get('outlet', '')}} if made.get('quote') else {})}])


def bar(page):
    """(the share that is solid, the last label of the scale) of the bar on a page, read from its shapes; None with no bar."""
    body = page.split('<script>')[0]
    scale = re.search(r'<div[^>]*data-scale[^>]*>(.*)', body, re.S)
    drawing = re.search(r'<svg class="dev"[^>]*>(.*?)</svg>\s*</div>', body, re.S)
    if not scale or not drawing:
        return None
    shapes = drawing[1]
    whole = re.search(r'</svg><rect width="([\d.]+)%"', shapes)
    lit, empty = len(re.findall(r'<rect x="[^"]+" y="0" width="[^"]+" height="100%"/>', shapes)), len(re.findall(r'<svg x=', shapes))
    labels = re.findall(r'>([^<>]+)</div>', scale[1].split('</div></div>')[0] + '</div>')
    return (float(whole[1]) / 100 if whole else lit / (lit + empty)), html_module.unescape(labels[-1])


def label_amount(label):
    """(the number, the currency, the rest) a scale's end label says, read here and nowhere else."""
    hit = re.fullmatch(r'([$\u00a3\u20ac]?)([\d.,]+)(%?)\s*(.*)', label.strip())
    n, rest = float(hit[2].replace(',', '')), hit[4].split()
    power = next((p for p, name in NAMES.items() if name and rest and rest[0].casefold() == name), 0)
    return value(n, power), hit[1] + hit[3], ' '.join(rest[bool(power):])


# ---- the makers' own values, each searched by one property. A search yields (what is wrong, the case).

def search_bars(rng):
    """A bar is a share of the whole the piece names in a field, and its scale ends on that whole."""
    kind = rng.choice(('share', 'count', 'rise', 'rise', 'fall words', 'bare'))
    n = rng.choice((4, 5, 9, 12, 20, 25, 30, 31, 40, 45, 50))
    unit, field, truth = rng.choice(UNITS[:4]), None, None
    if kind == 'share':
        headline, body = rng.choice(((f'{n}%', f'of {unit} opened the board in the first week'), (f'{n}% of {unit}', 'opened the board in the first week it ran')))
        truth, field = (n / 100, (100, '%', '')), {'words': unit, 'number': '100%', 'unit': '%'}
    elif kind == 'count':
        whole, written = rng.choice([w for w in (10, 20, 50, 60) if w > n] or [60]), rng.choice(list(POWERS))
        headline, body = f'{n}{written} {unit}', f'of the {whole}{written} {unit} who had the board opened it that week'
        truth, field = (n / whole, (value(whole, POWERS[written]), '', unit)), {'words': f'{unit} who had the board', 'number': f'{whole}{written}', 'unit': unit}
    elif kind == 'rise':
        what = rng.choice(('Prices', 'Sales', 'Hiring', 'Use'))
        headline, body = rng.choice(((f'{what} {rng.choice(ROSE)} {n}%', 'in the year after the board opened to all staff'), (f'{n}%', f'{rng.choice(CHANGED)} in {what.lower()} in the year after it opened'),
                                     (f'{n}% {rng.choice(CHANGED)}', 'in the year after the board opened to all staff'), (f'{n}%', f'{rng.choice(("year over year", "a year", "since last year", "on the year before"))} on the board'),
                                     (f'{rng.choice(("+", "-", chr(0x2212)))}{n}%', f'{what.lower()} in the year after the board opened')))
        field = {'words': what.lower(), 'number': '100%', 'unit': '%'}   # a whole claimed for what is no share
    elif kind == 'fall words':
        headline, body = f'{n}% {rng.choice(("less", "more", "fewer", "faster", "cheaper", "off", "up", "down"))}', 'than it was before the board opened to all staff'
        field = {'words': 'staff', 'number': '100%', 'unit': '%'}
    else:
        headline, body = f'{n}%', 'was the figure on the board the day it opened'
        field = {'words': 'staff', 'number': '100%', 'unit': '%'}
    given = rng.random() < .7
    data = {'rows': [{'n': n}], 'source': 's1', 'sentence': f'{headline} {body}'}
    if FIELDS and given:
        data['whole'] = field
        if kind == 'count' and rng.random() < .3:   # a whole that is not the one the words say
            field['number'], truth = rng.choice((f'{whole}{rng.choice([w for w in POWERS if POWERS[w] != POWERS[written]])}', f'{whole + 7}{written}', f'${whole}{written}')), None
    elif not FIELDS and kind == 'count':
        data['of'], data['rows'][0]['label'] = whole, unit   # that checkout's own way of naming a whole and its unit
    page, made = slide('carousel-nb-chart', {'headline_1': headline, 'body_1': body, 'data': data})
    case = {'kind': kind, 'headline': headline, 'body': body, 'data': data}
    if page is None:
        return 'refused', None, case
    drawn = bar(page)
    if drawn is None:
        return 'no bar', None, case
    if truth is None:
        return 'bar', f'a bar is drawn at {drawn[0]:.0%} of a scale ending "{drawn[1]}" and the words say no share' if kind != 'count' else f'a bar is drawn from the whole {field["number"]}, which the words contradict', case
    if FIELDS and not given:
        return 'bar', 'a bar is drawn and the piece names no whole', case
    if abs(drawn[0] - truth[0]) > .001:
        return 'bar', f'the bar is solid to {drawn[0]:.3f} and the share is {truth[0]:.3f}', case
    amount, sign, rest = label_amount(drawn[1])
    if (amount, sign) != truth[1][:2] or truth[1][2] and rest != truth[1][2]:
        return 'bar', f'the scale ends on "{drawn[1]}" and the whole is {truth[1][0]:,} {truth[1][2]}', case
    return 'bar', None, case


def number(rng):
    """(as printed, its parts) of one amount."""
    n, written, sign = rng.choice((2, 2.7, 4, 5, 31, 40, 60, 85)), rng.choice(list(POWERS)), rng.choice(('', '', *CURRENCY, '%'))
    if sign == '%':
        return f'{n:g}%', (n, '%')
    if POWERS[written] == 0 and n != int(n):
        written = ' million'
    return f'{sign}{n:g}{written}', (value(n, POWERS[written]), sign)


def search_figures(rng):
    """A figure is the one its source's recorded sentence gives, in every part, or a person is shown the one it does give."""
    printed, parts = number(rng)
    recorded, other = (printed, parts) if rng.random() < .4 else number(rng)
    unit = '' if parts[1] else ' tokens'
    entry = f'The Journal, 9 April 2026: The board showed {recorded}{"" if other[1] else " tokens"} in its first month'
    maker = rng.choice(('slide', 'cover'))
    case = {'maker': maker, 'printed': printed, 'recorded': recorded}
    digits = re.search(r'[\d.]+', printed)[0]
    if maker == 'slide':
        page, made = slide('carousel-nb-chart', {'headline_1': f'{printed}{unit}', 'body_1': 'was on the board in the first month that it ran',
                                                 'data': {'rows': [{'n': float(digits) if '.' in digits else int(digits)}], 'source': 's1'}}, lambda f: f['sources'].update(s1=[entry, 'https://thejournalpaper.net/board']))
        if page is None:
            return 'refused', None, case
        lines = told(made)
    else:
        facts = base_facts(entry)
        facts['image_led']['figure'] = {'value': [f'{printed}{unit}'], 'caption': 'on the board in its first month', 'source': 's1'}
        try:
            if len(inspect.signature(news_bill.check_facts).parameters) > 2:
                news_bill.check_facts(facts, 'figure', 'vertical')
                lines = [line for part in news_bill.notes(facts, 'vertical', 'figure')[:2] for line in part]
            else:
                news_bill.check_facts(facts, 'figure')
                lines = news_bill.compare_figure(facts)
                lines = [lines] if isinstance(lines, str) else [str(line) for line in lines]
        except ValueError as error:
            return 'refused', None, {**case, 'why': str(error)[:200]}
    if parts == other:
        return 'same', None, case
    if not any(recorded in line for line in lines):
        return 'other', f'{printed} is printed, its source says {recorded}, and no line shows that to a person', {**case, 'lines': lines}
    return 'other', None, case


OUTLETS = ('The Journal', 'CNBC', 'Reuters', 'The Guardian', 'Financial Times', 'BBC News')
MONTHS = ('January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December')


def search_source_lines(rng):
    """The line under a quote names the outlet and the date its source has on record, on a slide and on a cover."""
    def one():
        return rng.choice(OUTLETS), rng.randint(1, 28), rng.choice(MONTHS), rng.choice((2025, 2026))
    truth = one()
    said = truth if rng.random() < .4 else tuple(rng.choice(pair) for pair in zip(truth, one()))
    write = lambda outlet, day, month, year: rng.choice((f'{outlet}, {day} {month} {year}', f'{outlet}, {day} {month[:3]} {year}', f'{outlet}, {month} {year}'))
    words, line, maker = 'The board was opened to all staff', write(*said), rng.choice(('slide', 'cover'))
    whole = re.search(r'\d+ [A-Z]', line) is not None
    entry = f'{truth[0]}, {truth[1]} {truth[2]} {truth[3]}: {words}'
    same = truth == said if whole else (truth[0], *truth[2:]) == (said[0], *said[2:])
    case = {'maker': maker, 'printed': line, 'recorded': entry}

    def change(facts):
        facts['sources']['s1'][0] = entry
        facts['cover']['proof'].update(tag=truth[0], alt=f'{line}: {words}')
        facts['image_led'].update(proof_caption=line, proof_quote=words, proof_mark='all staff')
    if maker == 'slide':
        page, why = slide('carousel-nb-document', {'headline_1': 'Then it shut.', 'source': line, 'quote': {'words': words, 'mark': 'all staff', 'source': 's1'}}, change)
        refused = page is None
    else:
        facts = base_facts()
        change(facts)
        try:
            news_bill.check_facts(facts, 'evidence', *(['wide'] if len(inspect.signature(news_bill.check_facts).parameters) > 2 else []))
            refused, why = False, None
        except ValueError as error:
            refused, why = True, str(error)
    if refused:
        return ('refused, and it is right', None, case) if same else ('refused', None, case)
    return 'printed', None if same else f'"{line}" is printed under a quote of "{entry}"', case


def sentence(rng):
    who, may = rng.choice(('Staff', 'Teams', 'The firm', 'Managers')), rng.choice(('may use the board', 'said the board was lawful', 'can keep the record they made', 'paid for the board in full'))
    tail = rng.choice(('and it shut in a week', 'in Texas and in Ohio', 'when the year began', 'for every task they did', ''))
    limit = rng.choice(('', '', 'but only until June', 'unless a judge says so', 'if they ask first', 'except on Fridays', 'without a fee', 'and never again'))
    head = rng.choice(('', '', 'It is not true that', 'Nobody showed that', 'The report says that', 'In April'))
    if rng.random() < .3:
        may = may.replace('was lawful', 'was not lawful').replace('may use', 'may not use').replace('can keep', 'can never keep').replace('paid for', 'paid with no contract for')
    return ' '.join(part for part in (head, who.lower() if head else who, may, tail, limit) if part)


def search_quotes(rng):
    """A quote is the whole sentence the piece records, or it shows where it was cut, names what was left out, and leaves out no
    word that limits it or turns it round."""
    whole = sentence(rng).split()
    a, b = sorted(rng.sample(range(len(whole) + 1), 2))
    if b - a < 4:
        a, b = 0, len(whole)
    said, before, after = ' '.join(whole[a:b]), whole[:a], whole[b:]
    place = rng.choice(('alt', 'alt', 'title', 'nowhere', *(('sentence',) if FIELDS else ())))
    full = ' '.join(whole)

    def change(facts):
        facts['sources']['s1'][0] = f'The Journal, 9 April 2026: {full if place == "title" else "The board and the staff"}'
        facts['cover']['proof']['alt'] = f'The Journal, 9 April 2026: {full}' if place == 'alt' else 'A page of The Journal'
        facts['image_led'].update(proof_quote=said, proof_mark=' '.join(whole[a:b][-2:]), **({'proof_sentence': full} if place == 'sentence' else {}))
    page, made = slide('carousel-nb-document', {'headline_1': 'Then it shut.', 'source': 'The Journal, 9 April 2026'}, change)
    case = {'whole': full, 'printed': said, 'recorded in': place}
    if page is None:
        return 'refused', None, case
    shown = re.search(r'data-field="quote"[^>]*>(.*?)</div>', page, re.S)[1]
    shown = ' '.join(html_module.unescape(re.sub(r'<[^>]+>', '', shown)).split()).strip('\u201c\u201d')
    if place == 'nowhere':
        return 'printed', 'a quote is printed and its whole sentence is recorded nowhere', case
    if shown.strip('\u2026') != said:
        return 'printed', f'the page sets "{shown}"', case
    lost = [word for word in LIMITS if word in [w.casefold() for w in before + after]]
    if lost:
        return 'printed', f'"{shown}" leaves out "{lost[0]}", which turns "{full}" round', {**case, 'left out': lost[0]}
    if (shown.startswith('\u2026'), shown.endswith('\u2026')) != (bool(before), bool(after)):
        return 'printed', f'"{shown}" does not show where it was cut from "{full}"', case
    if before + after:
        for part in (' '.join(before), ' '.join(after)):
            if part and not any(part in line for line in told(made)):
                return 'printed', f'no line a person reads names "{part}", which was left out', case
        return 'cut', None, case
    return 'whole', None, case


FREE = ('Public domain', 'CC0', 'CC0 1.0', 'CC BY 4.0', 'CC BY 3.0', 'CC BY 2.0')
BESIDE = ('(published 1931)', '(published 2024, claim disputed)', '(published 1931, copyright renewal unclear)', ', claimed', '(c) Getty Images', 'for editorial use', '(1931)', '?', 'NC', 'ND',
          'non-commercial', '(probably)', 'in the United States', '(uploader\'s claim)', 'unless reused', '/ All rights reserved', '(expired?)', 'pending review', '- to be confirmed')


def search_licences(rng):
    """A licence is exactly one of the accepted names. One word beside it is a doubt, and a doubt is refused."""
    free, beside = rng.choice(FREE), rng.choice(('', *BESIDE))
    said = free if not beside else rng.choice((f'{free} {beside}', f'{free}{beside}', f'{beside} {free}'))
    record = {'file': 'scene.png', 'artist': 'Ada Reed', 'license': said, 'file_page': 'https://thejournalpaper.net/scene'}
    made = rng.random() < .25
    if made:
        record['made_for'] = 'this piece, a photograph by Ada Reed'
    try:
        credit = cover_facts.still_credit('scene.png', record)
    except ValueError:
        return 'refused', None, record
    if beside:
        return 'printed', f'"{said}" passes as a licence', record
    if made and not (credit and credit.get('license') and credit.get('line')):
        return 'printed', 'made_for hides the licence and the credit of the same record', record
    return 'printed', None, record


def search_article(rng):
    """An article figure prints a number the article gives, in every part, and draws a bar only for a share the article states."""
    n, unit = rng.choice((20, 30, 31, 45, 60)), rng.choice(UNITS[:4])
    share = rng.random() < .5
    text = f'In the test, {n}% of {unit} opened the board.' if share else f'{rng.choice(("Prices", "Sales"))} {rng.choice(ROSE)} {n}% in a year.'
    printed, parts = number(rng)
    recorded, other = (printed, parts) if rng.random() < .5 else number(rng)
    article = f'{text}\n\nThe board showed {recorded}{"" if other[1] else " tokens"} in all.\n'
    solid = n if rng.random() < .8 else rng.choice((10, 77))
    attrs = f' data-figure="{n}%" data-whole="100%" data-of="{unit if share else "all of it"}"' if FIELDS else ''
    with_bar = rng.random() < .6
    page = (f'<!doctype html><html><body><div class="wrap"><h1>The board</h1><div class="card"><div class="big">{printed}{"" if parts[1] else " tokens"}</div></div>'
            + (f'<div class="card"><div class="big">{n}%</div><div class="bar"{attrs}><i style="width:{solid}%"></i></div><div class="parts"><span>one part</span><span>the rest</span></div></div>' if with_bar else '')
            + '</div></body></html>')
    problems = figure_check.bill_problems(page, article)
    case = {'article': article, 'printed': printed, 'bar': f'{n}% solid to {solid}%' if with_bar else None, 'problems': problems[:2]}
    if problems:
        return 'refused', None, case
    if parts not in (other, (n, '%')):
        return 'drawn', f'{printed} is printed and the article says {recorded}', case
    if with_bar and not share:
        return 'drawn', f'a bar is drawn for "{text}"', case
    if with_bar and solid != n:
        return 'drawn', f'a bar solid to {solid}% stands for {n}%', case
    return 'drawn', None, case


KEEPS_CLAIMS = 'claims' in inspect.signature(ve_compile.landing_said).parameters   # an older checkout has no cards


def search_landing(rng):
    """A figure on the landing is one he says in the cut, in every part, whether he says it in digits or in words."""
    n, name, sign, unit = rng.choice(list(WORDS)), rng.choice(('', 'thousand', 'million', 'billion', 'trillion')), rng.choice(('', '', '$', '\u00a3', '%')), rng.choice(('hours', 'days', 'tokens', 'people'))
    power, money = next(p for p, w in NAMES.items() if w == name), {'$': 'dollars', '\u00a3': 'pounds'}
    if sign == '%':
        name, power = '', 0
    truth = (value(n, power), sign, '' if sign else unit)
    aloud = ' '.join(part for part in (WORDS[n], name, 'percent' if sign == '%' else money.get(sign, unit)) if part)
    if rng.random() < .5:
        shown, parts = (n, name, sign, unit), truth
    else:
        m, other, mark, kind = rng.choice(list(WORDS)), rng.choice(('', 'million', 'billion')), rng.choice(('', '$', '\u00a3', '%')), rng.choice(('hours', 'days', 'tokens', 'people'))
        m, other = (n if rng.random() < .6 else m), '' if mark == '%' else other
        shown, parts = (m, other, mark, kind), (value(m, next(p for p, w in NAMES.items() if w == other)), mark, '' if mark else kind)
    m, other, mark, kind = shown
    text = (f'{m}%' if mark == '%' else f'{mark}{m}{" " + other if other else ""}') + ('' if mark else f' {kind}') + ' went on the board.'
    beats = [{'landing': {'shows': text, 'open_question': 'Who counts it?'}}]
    words = [{'w': word} for word in f'So they put {aloud} on the board and left'.split()]
    case, cards = {'he says': aloud, 'landing': text}, []
    try:
        lines = ve_compile.landing_said(beats, words, *([cards] if KEEPS_CLAIMS else []))
    except ValueError as error:
        return 'refused right' if parts != truth else 'refused', None if parts != truth else f'{text!r} is refused, and he says "{aloud}": {error}', case
    if KEEPS_CLAIMS and parts[:2] == truth[:2] and not {kind, unit} & {'hours', 'days'}:
        # The number is his and only the noun is not: that is a word, so the card says the line is ours and marks it.
        words_added = [added for card in cards for added in card['words_added']]
        right = cards and cards[0]['wording']['state'] == 'reworded' and (parts == truth or any(kind in added for added in words_added))
        return 'printed', None if right else f'{text!r} stands on a card that does not mark "{kind}", and he says "{aloud}"', case
    if parts != truth:
        return 'printed', f'{text!r} is on the landing and he says "{aloud}"', case
    return 'printed', None if any(text in line for line in lines) else 'no line asks a person to compare it', case


# ---- an amount that is more than one number: a pair, a rate, a time, a direction, an amount in words

def printed_by(maker, value_, caption, recorded):
    """(True, the lines a person reads, the cards) when a maker prints a figure and its caption against this recorded sentence, or
    (False, why, []). The cards are what a named reader answers before anything is filed; an older checkout has none."""
    if maker == 'slide':
        digits = re.search(r'\d+(?:,\d{3})*(?:\.\d+)?', value_)
        if not digits:
            maker = 'cover'   # a number slide opens on digits; the same words are asked of the cover
        else:
            number = digits[0].replace(',', '')
            n = float(number) if '.' in number else int(number)
            page, made = slide('carousel-nb-chart', {'headline_1': value_, 'body_1': caption, 'data': {'rows': [{'n': n}], 'source': 's1', 'sentence': recorded}})
            return (False, made, []) if page is None else (True, told(made), made.get('claims') or [])
    if maker == 'cover':
        facts = base_facts()
        facts['image_led']['figure'] = {'value': [value_], 'caption': caption, 'source': 's1', 'sentence': recorded}
        try:
            news_bill.check_facts(facts, 'figure', 'vertical')
            kept = news_bill.notes(facts, 'vertical', 'figure')
        except ValueError as error:
            return False, str(error), []
        return True, [line for part in kept[:2] for line in part], kept[2] if len(kept) > 2 else []
    if maker == 'article':
        page = f'<!doctype html><html><body><link href="figure-news-bill.css"><div class="wrap"><h1>The board</h1><div class="card"><div class="big">{value_}</div><div class="lab">{caption}</div></div></div></body></html>'
        article = f'The board opened in April.\n\n{recorded}\n'
        problems = figure_check.bill_problems(page, article)
        if problems:
            return False, ' '.join(problems), []
        with tempfile.TemporaryDirectory() as home:
            (Path(home) / 'figure.html').write_text(page, encoding='utf-8')
            (Path(home) / 'article.md').write_text(article, encoding='utf-8')
            cards = figure_check.claims(Path(home) / 'figure.html', Path(home) / 'article.md')
        return True, [], cards
    cards = []
    try:
        return True, ve_compile.landing_said([{'landing': {'shows': f'{value_} {caption}.', 'open_question': 'Who counts it?'}}],
                                             [{'w': word} for word in f'So this is it. {recorded} And then it shut.'.split()], cards), cards
    except ValueError as error:
        return False, str(error), []


MAKERS = ('cover', 'slide', 'article', 'landing')


def standing_of(value_, cards):
    """How the card that carries this figure says its words stand to the source's: whole, cut, turned, reworded or unrecorded."""
    mine = [card for card in cards if card.get('wording') and value_.casefold() in card['printed'].casefold()]
    return mine[0]['wording']['state'] if mine else 'no card'


def judged(maker, value_, caption, recorded, same, wrong, sure=True):
    """One case of the searches below. An unchanged amount is drawn, and its card holds the recorded sentence. A changed one is refused
    where arithmetic can be `sure` of it. Where it cannot (which way a change went, what a number counts), it is refused, or its
    card says first that the words are not the source's, with the sentence under it. It never passes as the source's own words."""
    drawn, said, cards = printed_by(maker, value_, caption, recorded)
    state = standing_of(value_, cards) if drawn else 'refused'
    case = {'maker': maker, 'printed': f'{value_} {caption}', 'recorded': recorded, 'state': state, **({} if drawn else {'why': said[:300]})}
    if not drawn:
        return ('refused', f'an honest line is refused by the {maker}', case) if same else ('refused', None, case)
    if not same and (sure or state not in ('reworded', 'turned')):
        return 'printed', wrong, case
    if not any(recorded in [card['recorded'], *(row['recorded'] for row in card.get('also') or [])] for card in cards if card.get('wording')):
        return 'printed', f'no card of the {maker} holds the recorded sentence', case
    return 'printed', None, case


def search_pairs(rng):
    """"3 of 60" is one amount with two numbers, and both are the source's."""
    pair = lambda: (rng.choice((1, 1, 2, 3, 6, 9, 14)), rng.choice((5, 10, 14, 20, 36, 50, 60, 200)))
    truth = pair()
    while truth[0] >= truth[1]:
        truth = pair()
    said = truth
    if rng.random() < .6:
        said = rng.choice(((truth[0], truth[1] * 10), (truth[0], max(truth[0] + 1, truth[1] // 10)), (truth[0] + 1, truth[1]), (truth[1], truth[0]), pair()))
    names = {1: 'one', 2: 'two', 3: 'three', 6: 'six', 9: 'nine', **WORDS}

    def write(n, m, spoken=False):
        how = rng.choice((' of ', ' in ', ' out of '))
        return f'{names[n]}{how}{names[m]}' if spoken and n in names and m in names else f'{n}{how}{m}'
    unit, did = rng.choice((('sessions', 'had the wrong data'), ('staff', 'gave the assistant access'), ('forecasts', 'came out right')))
    whole = write(*truth, rng.random() < .3)
    recorded = f'{whole[0].upper()}{whole[1:]} {unit} {did}, the report says.'
    if truth[0] * said[1] == truth[1] * said[0]:
        said = truth   # "2 in 10" is "1 in 5"
    shown = write(*said)
    return judged(rng.choice(MAKERS), shown, f'{unit} {did}', recorded, said == truth, f'"{said[0]} of {said[1]}" is printed and the source says {truth[0]} of {truth[1]}',
                  sure=' in ' not in shown or said[0] < said[1])   # "14 in 2 staff" could be a count in two places, so its card shows the sentence


def search_rates(rng):
    """An amount for each of something keeps the words after "per": which thing it is for, and how long."""
    a, b = rng.sample((1, 2, 3, 5, 10, 25), 2)
    if rng.random() < .6:
        things = rng.sample(('input tokens', 'output tokens', 'cached tokens'), 2)
        for_ = [f'per {rng.choice(("million", "thousand"))} {thing}' for thing in things]
        recorded, amount = f'The model launches at ${a} {for_[0]} and ${b} {for_[1]}.', '${}'
        same = rng.random() < .4
        said = (a, for_[0]) if same else rng.choice(((a, for_[1]), (b, for_[0]), (a, for_[0].replace('million', 'billion').replace('thousand', 'million'))))
        value_, caption = amount.format(said[0]), f'{said[1]} on the day the model came out'
        # A price for another scale is a wrong amount. The right scale beside the other kind of token is for the reader of its card.
        sure = (said[0], said[1].split()[1]) not in [(a, for_[0].split()[1]), (b, for_[1].split()[1])]
    else:
        times = rng.sample(('a day', 'a week', 'a month', 'an hour'), 2)
        recorded, same = f'Staff sent {a} reports {times[0]} on the board.', rng.random() < .4
        value_, caption = f'{a} reports', f'{times[0] if same else times[1]} is what staff sent'
        said, sure = (a, caption), True
    return judged(rng.choice(MAKERS), value_, caption, recorded, same, f'"{value_} {caption}" is printed and the source says "{recorded}"', sure)


def search_periods(rng):
    """A time keeps its number and its unit, in digits or in words."""
    k, unit = rng.choice((2, 3, 6, 8, 12, 30, 90)), rng.choice(('days', 'weeks', 'months', 'years', 'hours'))
    same = rng.random() < .4
    said = (k, unit) if same else rng.choice(((k + 5, unit), (k, rng.choice([u for u in ('days', 'weeks', 'months', 'years', 'hours') if u != unit])), (1, unit)))
    write = lambda n, u: rng.choice(('a', 'one')) + ' ' + u[:-1] if n == 1 else f'{WORDS[n] if n in WORDS and rng.random() < .4 else n} {u}'
    recorded = f'Staff used 60 trillion tokens in {write(k, unit)}.'
    return judged(rng.choice(MAKERS), '60 trillion', f'tokens used in {write(*said)} by staff', recorded, same, f'{said[0]} {said[1]} is printed and the source says {k} {unit}')


UP, DOWN = ('rose', 'grew', 'climbed', 'jumped', 'increased', 'went up'), ('fell', 'dropped', 'slid', 'shrank', 'declined', 'went down')


def search_directions(rng):
    """A change said another way than the source says it never passes as the source's own words. Code does not judge which way it went."""
    n, up, by = rng.choice((5, 9, 12, 31, 45)), rng.random() < .5, rng.random() < .6
    recorded = f'The share of junior hires {rng.choice(UP if up else DOWN)} {rng.choice(("", "by ")) if by else "to "}{n}% in a year.'
    ways = [(f'Up {n}%', 'the share of junior hires in a year', (True, True)), (f'Down {n}%', 'the share of junior hires in a year', (False, True)),
            (f'{n}%', 'is the share of junior hires after a year', (up, False)), (f'{n}% fewer', 'junior hires in a year, by share', (False, True)), (f'{n}% more', 'junior hires in a year, by share', (True, True)),
            (f'{n}%', 'rise in the share of junior hires in a year', (True, True)), (f'{n}%', 'fall in the share of junior hires in a year', (False, True))]
    value_, caption, means = rng.choice(ways)
    return judged(rng.choice(MAKERS), value_, caption, recorded, means == (up, by), f'"{value_} {caption}" passes as the own words of its source, and the source says "{recorded}"', sure=False)


AMOUNTS = (('doubled', '2x', 'doubling'), ('tripled', '3x', 'tripling'), ('quadrupled', '4x', 'quadrupling'))


def search_words(rng):
    """An amount in words is an amount: "tripled" is not "quadrupled", and "one in ten" is not "nine in ten"."""
    if rng.random() < .5:
        truth, said = rng.choice(AMOUNTS), rng.choice(AMOUNTS)
        recorded = f'The firm raised $400 million, {truth[2]} its valuation in 8 months.'
        value_, caption = '$400 million', f'raised, and the valuation {said[0]} in 8 months'
        return judged(rng.choice(MAKERS), value_, caption, recorded, truth == said, f'"{said[0]}" is printed and the source says "{truth[2]}"')
    parts = (('half', '50%'), ('a quarter', '25%'), ('a third', None), ('three quarters', '75%'), ('one in ten', '1 in 10'), ('nine in ten', '9 in 10'), ('one in five', '1 in 5'), ('one in fourteen', '1 in 14'))
    truth, said = rng.choice(parts), rng.choice(parts)
    recorded = f'{truth[0].capitalize()} of the queries came from staff.'
    value_ = said[1] if said[1] and rng.random() < .6 else said[0].capitalize()
    return judged(rng.choice(MAKERS), value_, 'of the queries came from staff', recorded, truth == said, f'"{value_}" is printed and the source says "{truth[0]}"')


HELD = ('e', 'é', 'ü', '\u20ac', '&')
LACKED = ('\u0416', '\u0645', '\U0001f525', '\u6f22', '\u03bc', '\u2603', '\u0915')


def search_letters(rng):
    """A letter the faces do not hold is refused by every maker."""
    letter, maker = rng.choice((*LACKED, *HELD)), rng.choice(('slide', 'cover', 'article', 'landing', 'email'))
    text = rng.choice((f'The {letter} board', f'{letter}board opened', f'It shut {letter}'))
    case = {'maker': maker, 'text': text}
    try:
        if maker == 'slide':
            page, said = slide('carousel-nb-why', [{'headline_1': text, 'body_1': 'The chart counted use.'}, SOUND['carousel-nb-why'][1]])
            if page is None:
                return ('refused', f'the {maker} refuses "{text}", which its faces hold', case) if letter in HELD else ('refused', None, case)
        elif maker == 'cover':
            facts = base_facts()
            facts['image_led']['figure'] = {'value': ['60'], 'caption': text, 'source': 's1', 'sentence': f'60 {text}'}
            news_bill.check_facts(facts, 'figure', *(['vertical'] if len(inspect.signature(news_bill.check_facts).parameters) > 2 else []))
        elif maker == 'article':
            if figure_check.bill_problems(f'<div class="wrap"><h1>{text}</h1></div>', text):
                return ('refused', f'the {maker} refuses "{text}", which its faces hold', case) if letter in HELD else ('refused', None, case)
        elif maker == 'landing':
            ve_compile.landing_said([{'landing': {'shows': text, 'open_question': 'Who counts it?'}}], [{'w': 'board'}])
        else:
            import edition
            edition.render({'edition_date': '2026-11-14', 'subject': text, 'sections': []}, look='news-bill')
    except ValueError:
        return ('refused', f'the {maker} refuses "{text}", which its faces hold', case) if letter in HELD else ('refused', None, case)
    return 'printed', None if letter in HELD else f'the {maker} prints "{text}" in a borrowed face', case


# Each search, and the outcomes that show it did not pass by refusing everything.
SEARCHES = {'bars': (search_bars, ('bar', 'no bar')), 'figures': (search_figures, ('same',)), 'quotes': (search_quotes, ('whole', 'cut')), 'source lines': (search_source_lines, ('printed',)), 'licences': (search_licences, ('printed',)),
            'two-number amounts': (search_pairs, ('printed', 'refused')), 'rates': (search_rates, ('printed', 'refused')), 'periods': (search_periods, ('printed', 'refused')),
            'directions': (search_directions, ('printed',)), 'amounts in words': (search_words, ('printed', 'refused')),
            'article figures': (search_article, ('drawn',)), 'landing': (search_landing, ('printed',)), 'letters': (search_letters, ('printed',))}


def search(name, cases=CASES, seed=SEED):
    run, found, seen = SEARCHES[name][0], [], Counter()
    for i in range(cases):
        outcome, wrong, case = run(random.Random(f'{seed} {name} {i}'))
        seen[outcome] += 1
        if wrong:
            found.append((i, wrong, case))
    return found, seen


class NothingWrongIsPrinted(unittest.TestCase):
    def held(self, name):
        found, seen = search(name)
        said = '\n'.join(f'  {name}, seed {SEED}, case {i}: {wrong}\n    {json.dumps(case, ensure_ascii=False)}' for i, wrong, case in found[:5])
        self.assertEqual(len(found), 0, f'{len(found)} of {CASES} cases are wrong:\n{said}')
        for outcome in SEARCHES[name][1]:
            self.assertGreater(seen[outcome], CASES // 100, f'{name} proves nothing by refusing: {dict(seen)}')

    def test_a_bar_is_a_share_of_a_whole_the_piece_names(self):
        self.held('bars')

    def test_a_figure_is_its_sources_in_every_part(self):
        self.held('figures')

    def test_a_quote_is_whole_or_shows_its_cut(self):
        self.held('quotes')

    def test_a_source_line_is_its_sources(self):
        self.held('source lines')

    def test_a_licence_is_a_name_on_the_list_and_nothing_else(self):
        self.held('licences')

    def test_an_article_figure_prints_the_articles_numbers(self):
        self.held('article figures')

    def test_a_landing_says_what_he_says(self):
        self.held('landing')

    def test_a_pair_is_two_numbers(self):
        self.held('two-number amounts')

    def test_a_rate_keeps_what_it_is_for(self):
        self.held('rates')

    def test_a_time_keeps_its_number_and_unit(self):
        self.held('periods')

    def test_a_change_goes_the_way_it_went(self):
        self.held('directions')

    def test_an_amount_in_words_is_an_amount(self):
        self.held('amounts in words')

    def test_no_letter_is_borrowed(self):
        self.held('letters')


if __name__ == '__main__':
    if '--search' in sys.argv:
        for key in SEARCHES:
            wrongs, outcomes = search(key)
            print(f'{key}: {len(wrongs)} wrong of {CASES}. {dict(outcomes)}')
            kinds = {}
            for i, wrong, case in wrongs:
                said = re.sub(r'"[^"]*"|\'[^\']*\'', '#', wrong)
                said = 'another amount' if key in ('figures', 'article figures') and ' printed' in said else said
                kinds.setdefault((case.get('kind') or case.get('left out') or case.get('recorded in') or case.get('maker'), re.sub(r'\S*\d\S*', '#', said)), []).append((i, wrong, case))
            for (what, _), rows in sorted(kinds.items(), key=lambda row: -len(row[1]))[:9]:
                i, wrong, case = rows[0]
                print(f'  {len(rows)} like this{f" ({what})" if what else ""}, first case {i}: {wrong}\n    {json.dumps(case, ensure_ascii=False)}')
    else:
        unittest.main()
