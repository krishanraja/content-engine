#!/usr/bin/env python3
"""figure_check: the three checks every article figure passes before anyone sees it (failure report of 19 Nov 2026,
Fri 20 production session; config/failures.json article-figure-typed-mark-and-word-cards).

Krish, 19 Nov 2026: "these dont look visually good enough and they have the wrong brand mark. Are these to go inside, in
line, in the Substack article? If so, we don't even need the brand mark."

    python3 scripts/pages/figure_check.py <figure.html> [--article ARTICLE.md] [--json]

1. The mark. An inline figure (the default, <meta name="figure-kind" content="inline">) carries no mark: no element with
   a mark class, no image named for a wordmark, logo or brand, and never the typed words "makeyourmindup". A share card
   (<meta name="figure-kind" content="share-card">) may carry the wordmark only as the palette's own image, checked by
   its sha256 against config/brand-palette.json marks; typed text is refused there too.
2. Picture first. The figure names its one form in <meta name="figure-form"> (config/article-figures.json forms:
   source-page, scale, timeline, ledger, map, comparison), and holds at most max_running_words of running text outside
   its labels, so a card of words never passes.
3. Nothing the article doesn't say. Every number, date, quoted phrase and mid-sentence name drawn on the figure must be in
   the article (<meta name="figure-article" content="../article.md"> or --article), and every claim label's words must
   stand together in the article (claim_window). Words inside a real source's screenshot (an element with
   data-source-crop, or an image) are the source's own and are not read; the caption around it is.

A figure in the News Bill look (it links figure-news-bill.css) passes three more (docs/ve/cards/library/NEWS-BILL.md,
"Every value it prints"): a bar names its number, its whole and what that is a whole of, and the article says in one sentence
that the one is a share of the other; every number is the article's in every part (its multiplier, its currency, what it
counts); every letter is one the faces hold; the largest type says nothing the page says already; and the source line names
a source the article names. What its words mean is not judged here: each line with a number is a card for a named reader, with the
article's own sentence under it (scripts/covers/bill_cards.py), and the figure goes nowhere until its cards are answered.
render_figure.mjs measures the bars it draws, refuses any other drawn shape, and calls this with --drawn to keep the cards.

Exit 0 when the figure passes, 1 with each problem named, 2 when a file cannot be read. Standard library only.
"""
import argparse
import hashlib
import json
import re
import sys
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RULES = ROOT / 'config' / 'article-figures.json'
PALETTE = ROOT / 'config' / 'brand-palette.json'
MONTHS = ['january', 'february', 'march', 'april', 'may', 'june', 'july', 'august', 'september', 'october', 'november',
          'december']
MONTH_SHORT = {m[:3]: m for m in MONTHS} | {'sept': 'september'}
VOID = {'meta', 'img', 'br', 'hr', 'link', 'input', 'source', 'area', 'col', 'embed', 'param', 'track', 'wbr'}


def rules():
    return json.loads(RULES.read_text(encoding='utf-8'))


class Figure(HTMLParser):
    """The figure's metas, images, mark elements and visible text, each text run with the classes around it."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.meta, self.images, self.marked, self.runs = {}, [], [], []
        self.stack = []  # (tag, classes, exempt)
        self.skip = 0

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        classes = set((a.get('class') or '').split())
        if tag == 'meta' and a.get('name'):
            self.meta[a['name'].lower()] = (a.get('content') or '').strip()
        if tag == 'img':
            self.images.append({'src': a.get('src') or '', 'alt': a.get('alt') or '', 'classes': classes})
        if tag in ('script', 'style', 'head', 'title'):
            self.skip += 1
        exempt = 'data-source-crop' in a or (self.stack and self.stack[-1][2])
        if classes:
            self.marked.append(classes)
        if tag not in VOID:
            self.stack.append((tag, classes, bool(exempt)))

    def handle_endtag(self, tag):
        if tag in ('script', 'style', 'head', 'title'):
            self.skip = max(0, self.skip - 1)
        for i in range(len(self.stack) - 1, -1, -1):
            if self.stack[i][0] == tag:
                del self.stack[i:]
                break

    def handle_data(self, data):
        text = ' '.join(data.split())
        if not text or self.skip:
            return
        tags = [s[0] for s in self.stack]
        classes = set().union(*[s[1] for s in self.stack]) if self.stack else set()
        exempt = any(s[2] for s in self.stack)
        self.runs.append({'text': text, 'tags': tags, 'classes': classes, 'own': self.stack[-1][1] if self.stack else set(),
                          'exempt': exempt})


def parse(html):
    f = Figure()
    f.feed(html)
    return f


def words(text):
    return re.findall(r"[A-Za-z][A-Za-z'’-]*", text)


# ── 1. the mark ─────────────────────────────────────────────────────────────────────────────────────────────────────

def palette_mark_shas():
    p = json.loads(PALETTE.read_text(encoding='utf-8')).get('marks') or {}
    out = set()
    for key in ('wordmark', 'masthead', 'icon'):
        m = p.get(key) or {}
        if m.get('sha256'):
            out.add(m['sha256'])
        out.update(m.get('same_drawing') or [])
    return out


def mark_problems(fig, base, r):
    kind = fig.meta.get('figure-kind') or r['default_kind']
    m = r['mark']
    out = []
    if kind not in r['kinds']:
        return [f'figure-kind "{kind}" is not one of {", ".join(r["kinds"])}']
    for classes in fig.marked:
        hit = classes & set(m['classes'])
        if hit:
            out.append(f'a mark element (class {sorted(hit)[0]}): an inline figure carries no mark, and a share card\'s mark is the palette\'s own image, never typed')
            break
    for run in fig.runs:
        low = run['text'].lower()
        if not run['exempt'] and any(w in low for w in m['words']):
            out.append(f'the typed words "{run["text"][:40]}": the brand is never set as type on a figure')
            break
    for img in fig.images:
        name = f'{img["src"]} {img["alt"]}'.lower()
        if any(w in name for w in m['image_names']):
            if kind == 'inline':
                out.append(f'an image named for a mark ({img["src"] or img["alt"]}): an inline Substack figure carries no mark (the post already carries the brand)')
            else:
                path = (base / img['src']).resolve() if img['src'] and not re.match(r'^[a-z]+:', img['src']) else None
                sha = hashlib.sha256(path.read_bytes()).hexdigest() if path and path.is_file() else None
                if sha not in palette_mark_shas():
                    out.append(f'a share card\'s mark ({img["src"]}) is not the palette\'s own image by its sha256 (config/brand-palette.json marks)')
    return out


# ── 2. picture first ────────────────────────────────────────────────────────────────────────────────────────────────

def form_problems(fig, r):
    out = []
    form = fig.meta.get('figure-form')
    if form not in r['forms']:
        out.append(f'no picture form: name one in <meta name="figure-form"> ({", ".join(r["forms"])}); a card of words restates the article instead of showing it'
                   if not form else f'figure-form "{form}" is not one of {", ".join(r["forms"])}')
    rt, labels = r['running_text'], set(r['label_classes'])
    running = 0
    for run in fig.runs:
        if run['exempt'] or (run['classes'] & labels):
            continue
        if (set(run['tags']) & set(rt['tags'])) or (run['classes'] & set(rt['classes'])):
            running += len(words(run['text']))
    if running > r['max_running_words']:
        out.append(f'{running} words of running text outside its labels (at most {r["max_running_words"]}): a figure shows, the article tells')
    return out


# ── 3. nothing the article doesn't say ──────────────────────────────────────────────────────────────────────────────

NUM = re.compile(r'(?<![\w.])\$?\d[\d,]*(?:\.\d+)?\s*(?:%|percent|per cent|k\b|m\b|bn\b|million|billion|thousand)?', re.I)


def number_values(text):
    vals = set()
    for m in NUM.finditer(text):
        raw = m.group(0).lower().replace(',', '').replace('$', '').strip()
        mult = 1
        for suf, k in (('thousand', 1e3), ('million', 1e6), ('billion', 1e9), ('bn', 1e9), ('k', 1e3), ('m', 1e6)):
            if raw.endswith(suf):
                raw, mult = raw[: -len(suf)].strip(), k
                break
        pct = raw.endswith('%') or raw.endswith('percent') or raw.endswith('per cent')
        raw = re.sub(r'(%|percent|per cent)$', '', raw).strip()
        try:
            v = float(raw) * mult
        except ValueError:
            continue
        vals.add(('%' if pct else '') + (f'{v:.6g}'))
    return vals


def dates(text):
    out = set()
    low = text.lower()
    for m in re.finditer(r'\b(jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|june?|july?|aug(?:ust)?|sept?(?:ember)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)\.?\s+(\d{4}|\d{1,2})\b', low):
        mon = MONTH_SHORT.get(m.group(1)[:4] if m.group(1).startswith('sept') else m.group(1)[:3], m.group(1))
        out.add(f'{mon} {m.group(2)}')
    for m in re.finditer(r'\b(\d{1,2})\s+(january|february|march|april|may|june|july|august|september|october|november|december)\b', low):
        out.add(f'{m.group(2)} {m.group(1)}')
    return out


def quoted(text):
    return {q.strip().lower() for q in re.findall(r'["“”]([^"“”]{3,})["“”]', text)}


def names(text):
    """Mid-sentence capitalised words (a name the reader must already know from the article)."""
    out = set()
    for sentence in re.split(r'(?<=[.!?:·])\s+', text):
        toks = sentence.split()
        for i, t in enumerate(toks):
            w = t.strip('.,;:!?()[]"“”‘’')
            if i and re.match(r"^[A-Z][a-z][\w'’-]*$", w) and w.lower() not in MONTHS:
                out.add(re.sub(r"['’]s$", '', w))
    return out


def stem(w):
    w = re.sub(r"['’]s$", '', w.lower()).strip("'’")
    for suf in ('ions', 'ion', 'ing', 'ed', 'es', 's'):
        if len(w) > 4 and w.endswith(suf):
            return w[: -len(suf)]
    return w


def content(text, stop):
    out = []
    for w in words(text.replace('-', ' ')):
        low = w.lower().replace('’', "'")
        if low in stop or len(low) <= 2 or re.search(r"n't$|'(re|ve|ll|d|m)$", low):
            continue
        out.append(stem(low))
    return out


def clauses(text):
    """A label's clauses: words are paired only inside one, never across a comma, a stop or a middle dot."""
    return [c for c in re.split(r'[.,;:!?·()\[\]]+', text) if c.strip()]


def article_problems(fig, article, r):
    a = r['article_match']
    stop = set(a['stopwords'])
    body = article
    body_low = body.lower()
    body_nums = number_values(body)
    body_dates = dates(body)
    body_words = content(body, stop)
    positions = {}
    for i, w in enumerate(body_words):
        positions.setdefault(w, []).append(i)
    out = []
    claim = set(a['claim_classes'])
    for run in fig.runs:
        if run['exempt']:
            continue
        t = run['text']
        for v in sorted(number_values(t) - body_nums):
            out.append(f'the number {v.lstrip("%")}{"%" if v.startswith("%") else ""} in "{t[:60]}" is not in the article')
        for d in sorted(dates(t) - body_dates):
            out.append(f'the date "{d}" in "{t[:60]}" is not in the article')
        for q in sorted(quoted(t)):
            if q not in body_low:
                out.append(f'the quoted words "{q}" are not in the article')
        for n in sorted(names(t)):
            if not re.search(r'\b' + re.escape(n) + r'\b', body):
                out.append(f'the name "{n}" in "{t[:60]}" is never named in the article')
        if run['own'] & claim:
            missing = [w for w in content(t, stop) if w not in positions]
            if missing:
                out.append(f'the label "{t[:60]}" says "{", ".join(missing)}", which the article never does')
                continue
            if not (run['own'] & set(a.get('pair_classes') or [])):
                continue
            for clause in clauses(t):
                ws = content(clause, stop)
                far = next(((x, y) for x, y in zip(ws, ws[1:])
                            if not any(abs(i - j) <= a['claim_window'] for i in positions[x] for j in positions[y])), None)
                if far:
                    out.append(f'the label "{t[:60]}" puts "{far[0]} … {far[1]}" together, which the article never does')
                    break
    return list(dict.fromkeys(out))


# ── the News Bill look ──────────────────────────────────────────────────────────────────────────────────────────────

BILL_SHEET = 'figure-news-bill.css'
LARGEST = {'big', 'quote', 'mid'}


class Tree(HTMLParser):
    """The page as nested blocks, for a bar and what stands beside it."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.root = {'tag': '', 'classes': set(), 'attrs': {}, 'kids': [], 'up': None}
        self.at, self.hidden = self.root, 0

    def handle_starttag(self, tag, attrs):
        node = {'tag': tag, 'classes': set((dict(attrs).get('class') or '').split()), 'attrs': dict(attrs), 'kids': [], 'up': self.at}
        self.at['kids'].append(node)
        if tag not in VOID:
            self.at = node

    def handle_endtag(self, tag):
        node = self.at
        while node['up'] is not None and node['tag'] != tag:
            node = node['up']
        if node['up'] is not None:
            self.at = node['up']

    def handle_data(self, data):
        if data.strip() and self.at['tag'] not in ('style', 'script', 'title'):
            self.at['kids'].append(' '.join(data.split()))


def blocks(node):
    for kid in node['kids']:
        if isinstance(kid, dict):
            yield kid
            yield from blocks(kid)


def said(node, skip=()):
    return ' '.join(kid if isinstance(kid, str) else said(kid, skip) for kid in node['kids'] if isinstance(kid, str) or not kid['classes'] & set(skip)).strip()


def bar_problems(bar, article, field):
    """What is refused on one bar. It names its own number, its whole and what that is a whole of, and the article says in one
    sentence that the one is a share of the other. Nothing is worked out from the words beside it."""
    import bill_numbers
    import bill_truth
    card = bar
    while card['up'] is not None and not card['classes'] & {'card', 'bars', 'wrap'}:
        card = card['up']
    text, attrs = said(card, skip=('parts',)), bar['attrs']
    fills = [kid for kid in bar['kids'] if isinstance(kid, dict) and kid['tag'] == 'i']
    if bar['classes'] - {'bar'}:
        return [f'{field} is a "{" ".join(sorted(bar["classes"]))}": every bar on a page is read one way, solid ink for the number beside it']
    if fills and any(kid['attrs'].get('class') for kid in fills):
        return [f'{field} has a part with a class of its own: the solid part is plain ink']
    width = re.fullmatch(r'\s*width:\s*(\d+(?:\.\d+)?)%;?\s*', fills[0]['attrs'].get('style') or '') if len(fills) == 1 else None
    if not width:
        return [f'{field} has no one solid part with its width in percent (<i style="width:31%">)']
    if not all(attrs.get(key) for key in ('data-figure', 'data-whole', 'data-of')):
        return [f'{field} does not say what it is a share of: give it data-figure="31%" data-whole="100%" data-of="queries", or for a count '
                'data-figure="40" data-whole="60" data-unit="staff" data-of="staff who used it". With none of these the number is set large and has no bar']
    percent = '%' in attrs['data-whole']
    whole = {'words': attrs['data-of'], 'number': attrs['data-whole'], 'unit': '%' if percent else attrs.get('data-unit') or ''}
    # The one sentence of the article that says the share.
    why, part = None, None
    want = bill_numbers.read(attrs['data-figure'])
    if len(want) != 1 or want[0].kind != 'figure':
        return [f'{field}: data-figure="{attrs["data-figure"]}" cannot be read in full as an amount']
    for one in sentences(article):
        if not any(bill_numbers.same_amount(q, want[0]) for q in bill_numbers.figures(one)):
            continue
        try:
            part, out_of, _ = bill_truth.share(one, attrs['data-figure'], whole, field)
            break
        except bill_truth.Untrue as error:
            why = str(error)
    if part is None:
        return [why or f'{field}: no sentence of the article says {attrs["data-figure"]}']
    out = []
    if not any(bill_numbers.same_amount(q, part) for q in bill_numbers.figures(text)):
        out.append(f'{field} draws {attrs["data-figure"]}, and the number printed beside it is another ("{text[:60]}")')
    share = 100 * part.value / out_of.value
    if abs(float(share) - float(width[1])) > .1:
        out.append(f'{field} is solid to {width[1]}% and {attrs["data-figure"]} of {attrs["data-whole"]} is {float(share):.4g}%: solid ink is the number printed beside the bar')
    kids = [kid for kid in bar['up']['kids'] if isinstance(kid, dict)]
    after = kids[kids.index(bar) + 1] if kids.index(bar) + 1 < len(kids) else None
    names = [said(kid) for kid in after['kids'] if isinstance(kid, dict)] if after and 'parts' in after['classes'] else []
    if float(share) < 100 and (len(names) != 2 or not all(names)):
        out.append(f'{field} does not name its two parts: put <div class="parts"><span>what is solid</span><span>the rest</span></div> under it')
    return out


def sentences(article):
    article = re.sub(r'\*\*|__|(?<!\w)[*_](?=\w)|(?<=[\w.!?,;:])[*_](?!\w)', '', article)   # bold and italic marks are no part of a number
    return [' '.join(one.split()) for one in re.split(r'(?<=[.!?])\s+|\n{2,}', article) if one.strip()]


def _claim(node):
    """The words a number of this node is read with: its own, and for the large type of a card its label and its small line.
    (the words, where the node's own begin in them)."""
    own = ' '.join(said(node).split())
    if not node['classes'] & LARGEST or not node['up']['classes'] & {'card', 'col'}:
        return own, 0
    before, after, met = [], [], False
    for kid in node['up']['kids']:
        if kid is node:
            met = True
        elif isinstance(kid, dict) and not kid['classes'] & {'bar', 'parts', *LARGEST}:
            (after if met else before).append(' '.join(said(kid).split()))
    lead = ' '.join(word for word in before[-1:] if word)
    return ' '.join([lead, own, *after[:1]]).strip(), len(lead) + 1 if lead else 0


def _amounts(node, given):
    """[(a number of this node, the words it is read with)], each number placed where it stands in those words."""
    import bill_numbers
    import bill_truth
    words, start = _claim(node)
    own = ' '.join(said(node).split())
    out = []
    for q in bill_truth.amounts(words):
        if not start <= q.at < start + len(own):
            continue
        # A small number in words ("two founders") is the writer's own count. As the large type of a card it is a claim, so there
        # it is not, once the article counts the same thing itself.
        small = q.kind == 'figure' and not q.cur and not q.percent and all(bill_truth.own_count(q, line) for line in (given if node['classes'] & LARGEST else ['']))
        if q.kind in ('name', 'date') or small or q.kind == 'worded' and not bill_numbers.worth(q):
            continue
        out.append((q, words))
    return out


def _steps(every):
    """The numbers of numbered steps, which count the figure's own rows and no source's: 1, 2, 3 in order at the head of rows of
    one kind. {the node's id}. The large type of a card is always read as a figure."""
    rows = {}
    for node in every:
        head = re.match(r'(\d{1,2})[.)]?(?=\s|$)(?!\s+(?:of|in|out|to|per|percent|million|billion|trillion|thousand)\b)', ' '.join(said(node).split()))
        if head and not node['classes'] & LARGEST:
            rows.setdefault((node['tag'], *sorted(node['classes'])), []).append((int(head[1]), id(node)))
    return {who for row in rows.values() if len(row) > 1 and [n for n, _ in row] == list(range(1, len(row) + 1)) for _, who in row}


def timeline_problems(node):
    """A dated line is read as time: equal steps say equal gaps. Its dates stand as far apart as they are, or it says it is not
    to scale."""
    import cover_facts
    stops = []
    for kid in (kid for kid in node['kids'] if isinstance(kid, dict)):
        words = ' '.join(said(kid).split())
        alone = re.match(r'[A-Za-z]+', words)
        found = cover_facts._dates(words)[0] or ([(None, cover_facts.MONTHS[alone[0][:3].casefold()], None)] if alone and cover_facts.WHEN.fullmatch(alone[0]) else [])
        if not found:
            return []
        stops.append(found[0])
    if len({year is None for _, _, year in stops}) > 1:
        return ['the dated line gives a year to some of its dates and not to others: give it to all of them, so the steps can be checked']
    stops = [(year or 0) * 12 + (month or 1) - 1 + ((day or 1) - 1) / 30 for day, month, year in stops]
    gaps = [b - a for a, b in zip(stops, stops[1:])]
    page = node
    while page['up'] is not None:
        page = page['up']
    if len(gaps) < 2 or 'not to scale' in ' '.join(said(page).split()).casefold() or max(gaps) - min(gaps) < .5:
        return []
    if min(gaps) <= 0:
        return ['the dated line does not run in the order of its dates. Where it runs past a year, write the years']
    columns = re.search(r'grid-template-columns:\s*([\d.]+)fr((?:\s+[\d.]+fr)*)', node['attrs'].get('style') or '')
    widths = [float(n) for n in re.findall(r'([\d.]+)fr', columns[0])] if columns else []
    if len(widths) == len(stops) and all(abs(w / sum(widths[:-1]) - g / sum(gaps)) < .03 for w, g in zip(widths, gaps)):
        return []
    shares = ' '.join(f'{gap / min(gaps):.3g}fr' for gap in gaps)
    return [f'the dated line sets its dates at equal steps, and they are {", ".join(f"{gap:.3g}" for gap in gaps)} months apart: space it by date '
            f'(style="grid-template-columns:{shares} 1fr" on the line), or say "Not to scale" on the figure']


def bill_problems(html, article):
    """What is refused on a figure in the News Bill look, beyond the checks every figure passes."""
    sys.path.insert(0, str(ROOT / 'scripts' / 'covers'))
    import bill_letters
    import bill_numbers
    import bill_truth
    tree = Tree()
    tree.feed(html)
    out, every = [], list(blocks(tree.root))
    for n, bar in enumerate((node for node in every if 'bar' in node['classes']), 1):
        out += bar_problems(bar, article, f'bar {n}')
    # Every number on the page is one the article gives, in every part, and every letter is one the faces hold.
    given, steps = sentences(article), _steps(every)
    known = [q for one in given for q in bill_truth.amounts(one)]
    for node in every:
        own = ' '.join(kid if isinstance(kid, str) else said(kid) for kid in node['kids'] if isinstance(kid, str) or kid['tag'] in ('b', 'em', 'strong', 'span', 'br')) \
            if any(isinstance(kid, str) for kid in node['kids']) else said(node) if node['classes'] & LARGEST else ''
        if not own or node['tag'] in ('span', 'b', 'em', 'strong') and (node['up']['classes'] & LARGEST or any(isinstance(kid, str) for kid in node['up']['kids'])) or node['tag'] in ('style', 'script', 'title'):
            continue
        for q in bill_numbers.read(own):
            if q.kind == 'unread':
                out.append(f'"{q.said}" in "{own[:60]}" cannot be read in full as an amount, so nobody could check it: write the number, its multiplier and its unit')
        big = node['tag'] == 'h1' or node['classes'] & LARGEST
        lacks = bill_letters.refusal(own, node['tag'] if node['tag'] == 'h1' else f'the {" ".join(sorted(node["classes"])) or node["tag"]} text', 'Anton' if big and 'quote' not in node['classes'] else 'Epunda Slab')
        if lacks:
            out.append(lacks)
        for q, words in _amounts(node, given) if 'src' not in node['classes'] else []:
            if q.at == 0 and id(node) in steps:
                continue
            if q.kind == 'unread' or q.kind == 'worded' and any(bill_truth.places(q.said, one) for one in given):
                continue
            if any(bill_truth.gives(q, one) for one in given):
                try:   # the article's own sentence for this number may give another year
                    bill_truth.loose(words, given, f'"{words[:60]}"', given)
                except bill_truth.Untrue as error:
                    out.append(str(error))
            else:
                near = next((k for k in known if q.kind == k.kind == 'figure' and k.n == q.n), None) or bill_truth.nearest(q, given)[0]
                out.append(f'"{own[:60]}" says {bill_truth.told(q)}, and the article ' + (f'says {bill_truth.told(near)}' if near else 'never does')
                           + ': print a figure as the article has it, in every part')
    for line in (node for node in every if 'line' in node['classes']):
        out += timeline_problems(line)
    rest = [node for node in every if node['tag'] == 'h1' or 'sub' in node['classes']]
    for big in (node for node in every if node['classes'] & LARGEST):
        again = bill_truth.repeated(said(big), ' . '.join(said(node) for node in rest if node is not big))
        if again:
            out.append(f'the largest type says "{again}" and the headline already says it: show something the words do not')
    for source in (node for node in every if 'src' in node['classes']):
        for name in re.split(r',|\band\b|;', re.sub(r'^\s*(?:sources?|from)\s*:?', '', said(source), flags=re.I)):
            name = name.strip(' .')
            if name and not dates(name) and not re.fullmatch(r'[\d\s]+', name) and name.casefold() not in article.casefold():
                out.append(f'the source line names "{name}", which the article never does')
    return list(dict.fromkeys(out))


def _within(node, classes):
    while node is not None and not node['classes'] & classes:
        node = node['up']
    return node


def claims(path, article_path=None):
    """What a named reader compares on a figure in the News Bill look (scripts/covers/bill_cards.py): each line with a number and each
    bar with the names of its two parts, over the sentences of the article they are from, each picture, each company's logo, and every
    other line the figure prints, its title and its notes, which are our own words (scripts/covers/bill_printed.py)."""
    path = Path(path)
    html = path.read_text(encoding='utf-8')
    art = article_path or parse(html).meta.get('figure-article')
    if BILL_SHEET not in html or not art:
        return []
    article = Path(art) if article_path else path.parent / art
    given = sentences(article.read_text(encoding='utf-8'))
    sys.path.insert(0, str(ROOT / 'scripts' / 'covers'))
    import bill_cards
    import bill_printed
    import bill_truth
    tree = Tree()
    tree.feed(html)
    every = list(blocks(tree.root))
    source = next((said(node) for node in every if 'src' in node['classes']), '') or f'the article, {article.name}'
    out, steps, held = [], _steps(every), set()

    def add(words, first=None, doubts=(), labels=()):
        words = ' '.join(words.split())
        if words not in [one['printed'] for one in out]:
            lines = bill_truth.in_record(words, given, first)
            out.append(bill_cards.card('figure', words, lines[0] if lines else None, source, '', doubts, also=[(line, source, '') for line in lines[1:]], labels=labels))
    for bar in (node for node in every if 'bar' in node['classes']):
        card = _within(bar, {'card', 'bars', 'wrap'}) or bar['up']
        if 'wrap' not in card['classes']:
            held.add(id(card))
        kids = [kid for kid in bar['up']['kids'] if isinstance(kid, dict)]
        after = kids[kids.index(bar) + 1] if kids.index(bar) + 1 < len(kids) else None
        names = [said(kid) for kid in after['kids'] if isinstance(kid, dict)] if after and 'parts' in after['classes'] else []
        figure = bar['attrs'].get('data-figure') or ''
        beside = said(card, skip=('parts',)) if 'wrap' not in card['classes'] else figure
        line = next((one for one in given if any(bill_truth.gives(q, one) for q in bill_truth.amounts(figure))), None)
        # The two names compared with the sentence, word by word: which of them it has is said, and what they mean is not.
        inside = lambda name: bool(content(name, set())) and set(content(name, set())) <= set(content(line or '', set()))
        swapped = len(names) == 2 and inside(names[1]) and not inside(names[0])
        add(f'{beside}. The solid part of the bar: {names[0] if names else "no name"}. The rest: {names[1] if len(names) > 1 else "none"}', line,
            [f'the words of the sentence stand under the pale part ("{names[1]}"), and not under the solid one'] if swapped else [], [one for one in (beside, *names) if one])
    for node in every:
        if _within(node, {'src'}) or any(id(up) in held for up in _ups(node)) or node['tag'] in ('style', 'script', 'title'):
            continue
        if node['tag'] in ('span', 'b', 'em', 'strong') and (node['up']['classes'] & LARGEST or any(isinstance(kid, str) for kid in node['up']['kids'])):
            continue
        if not any(isinstance(kid, str) for kid in node['kids']) and not node['classes'] & LARGEST:
            continue
        words, start = _claim(node)
        own = start + len(' '.join(said(node).split()))
        if any(bill_truth.counts(q) and start <= q.at < own and (q.at or id(node) not in steps) for q in bill_truth.amounts(words)):
            card = _within(node, {'card', 'col'})   # a label and its number are one statement, and are read together
            add(said(card) if card else words)
    for node in every:
        if node['tag'] == 'img':
            alt = node['attrs'].get('alt') or node['attrs'].get('src') or 'a picture'
            out.append(bill_cards.card('mark', alt, adds=[alt]) if 'logo' in node['classes'] else bill_cards.card('picture', alt, source=source))
    # The names in these lines are held to the article already (article_problems).
    return out + bill_printed.claim(html, out, None, path.name, article=(given, ''))


def _ups(node):
    while node is not None:
        yield node
        node = node['up']


def look_at(path, article_path=None):
    """The same, as lines for whoever makes the figure."""
    return [f'compare "{one["printed"][:160]}" with the article: ' + (f'"{one["recorded"]}"' if one['recorded'] else 'no sentence of it') + f'. {one["wording"]["lead"]}'
            + ''.join(f' Look at this: {note}' for note in one['doubts']) for one in claims(path, article_path) if one.get('wording')]


# ── the whole check ─────────────────────────────────────────────────────────────────────────────────────────────────

def check(path, article_path=None):
    r = rules()
    path = Path(path)
    fig = parse(path.read_text(encoding='utf-8'))
    out = mark_problems(fig, path.parent, r) + form_problems(fig, r)
    art = article_path or fig.meta.get('figure-article')
    if art:
        ap = Path(art) if article_path else (path.parent / art)
        if not ap.is_file():
            out.append(f'the article it is checked against ({art}) is not there')
        else:
            out += article_problems(fig, ap.read_text(encoding='utf-8'), r)
            html = path.read_text(encoding='utf-8')
            if BILL_SHEET in html:
                out += bill_problems(html, ap.read_text(encoding='utf-8'))
    else:
        out.append('no article named: <meta name="figure-article" content="<path to the article>"> or --article, so its words can be checked against the article before anyone sees it')
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('figure', nargs='+')
    ap.add_argument('--article')
    ap.add_argument('--json', action='store_true')
    ap.add_argument('--drawn', type=Path, help='the PNG render_figure.mjs has just drawn of this one figure: keep its cards beside it')
    args = ap.parse_args(argv)
    bad = 0
    report = {}
    for f in args.figure:
        try:
            probs = check(f, args.article)
        except OSError as e:
            print(f'figure_check: {f}: {e}', file=sys.stderr)
            return 2
        report[f] = probs
        if probs:
            bad += 1
            if not args.json:
                print(f'figure_check: {f} is refused:', file=sys.stderr)
                for p in probs:
                    print(f'  - {p}', file=sys.stderr)
        elif not args.json:
            if args.drawn:
                sys.path.insert(0, str(ROOT / 'scripts' / 'covers'))
                import bill_cards
                held = claims(f, args.article)
                bill_cards.beside(args.drawn, held)
                print(f'{len(bill_cards.gather([(args.drawn.name, "", held)]))} cards to compare with the article. This figure goes nowhere until a named reader has '
                      f'answered each: python3 scripts/covers/bill_cards.py {args.drawn.parent}')
                continue
            print(f'figure_check: {f} passes the mark, form and article checks')
            for line in look_at(f, args.article):
                print(f'  {line}')
    if args.json:
        print(json.dumps(report, indent=1))
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
