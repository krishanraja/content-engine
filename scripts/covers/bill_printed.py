"""Every line of ours that the News Bill prints, read from the finished page and never from a list of fields.

A figure, a quote, a picture's credit and a sentence with a number each have a card that a named reader answers (bill_cards.py). Whatever
else stands on a page is a line of ours that nothing has compared with a source: a headline, a note, a slide's words, a figure's
title. This file reads the text off the page itself and takes away what a card already prints whole and the short fixed list of page
furniture. All that is left goes on one card a set, so a field nobody has heard of yet is shown to a person the day it is first drawn.

Used by the covers, the slides, the article figures and the weekly email. A cut's landing has no page, and hands over its words."""
from html.parser import HTMLParser
import re

import bill_cards
import bill_truth
from cover_facts import SERIES

# The page's own furniture: the same on every piece, or a date and a count. (The wordmark is a drawing, and has no text.)
FURNITURE = ("makeyourmindup.ai", "makeyourmindup")
DAY = re.compile(rf"(?:{'|'.join(map(re.escape, SERIES))}) (?:Mon|Tue|Wed|Thu|Fri|Sat|Sun) \d{{1,2}} (?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)"
                 rf"|(?:{'|'.join(map(re.escape, SERIES))}), \d{{1,2}} (?:January|February|March|April|May|June|July|August|September|October|November|December) \d{{4}}")
INLINE = {"span", "b", "strong", "i", "em", "a", "small", "q", "mark", "u", "s", "sub", "sup", "br", "wbr", "img"}
UNSEEN = {"script", "style", "title", "desc", "template", "noscript"}
VOID = {"br", "wbr", "img", "meta", "link", "input", "hr", "source", "area", "base", "col", "embed", "track"}


class _Page(HTMLParser):
    """The blocks of text a page prints: what stands inside one block element, its inline parts joined."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.open, self.blocks = [], [[]]   # [(tag, seen, the block it stands in)], [[its words], ...]
        self.within = [set()]

    def _tags(self):
        return {tag for tag, _, _ in self.open}

    def _new(self):
        self.blocks.append([])
        self.within.append(self._tags())
        return len(self.blocks) - 1

    def handle_starttag(self, tag, attrs):
        said = dict(attrs)
        if tag in VOID:
            if tag in ("br", "wbr"):
                self.handle_data(" ")
            return
        block = self.open[-1][2] if self.open else 0
        seen = (not self.open or self.open[-1][1]) and tag not in UNSEEN and "hidden" not in said \
            and not re.search(r"display\s*:\s*none", said.get("style") or "")
        self.open.append((tag, seen, block))
        if said.get("role"):   # so a table that is a list can be asked for as one ("@list")
            self.open.append((f"@{said['role']}", seen, block))
        if tag not in INLINE:
            self.open[-1] = (self.open[-1][0], seen, self._new())

    def handle_startendtag(self, tag, attrs):
        if tag not in VOID:
            return
        self.handle_starttag(tag, attrs)

    def handle_endtag(self, tag):
        at = next((n for n in range(len(self.open) - 1, -1, -1) if self.open[n][0] == tag), None)
        if at is None:
            return
        inline = tag in INLINE
        del self.open[at:]
        if not inline and self.open:   # words after a block are a block of their own
            up = self.open[-1]
            self.open[-1] = (up[0], up[1], self._new())
        elif not inline:
            self._new()

    def handle_data(self, data):
        if self.open and not self.open[-1][1]:
            return
        self.blocks[self.open[-1][2] if self.open else 0].append(data)


def _read(page):
    reader = _Page()
    reader.feed(page)
    reader.close()
    # A line of a bill is a span of its own, and two of them are two words, whatever the page puts between them.
    return [(" ".join("".join(words).split()), tags) for words, tags in zip(reader.blocks, reader.within) if "".join(words).strip()]


def _spaced(page):
    return re.sub(r"(</span>)(<span\b)", r"\1 \2", page)


def lines(page, tags=None):
    """The blocks of text a page prints, in its own order. `tags` keeps those inside one of these elements."""
    return [words for words, within in _read(_spaced(page)) if tags is None or within & set(tags)]


def key(text):
    """What two printings of the same words have in common: letters, digits and the signs of an amount."""
    return "".join(re.findall(r"[^\W_]|[%$\u00a3\u20ac+\-\u2212]", str(text).casefold()))


def plain(text):
    return " ".join(str(text).translate(str.maketrans("\u2018\u2019\u201c\u201d\u00a0", "''\"\" ")).split())


def fixed(line):
    """Whether a line is the page's own furniture."""
    return key(line) in {key(one) for one in FURNITURE} or bool(DAY.fullmatch(plain(line)))


def _tiled(keys, whole):
    """The first set of these blocks that, end to end in some order, is all of `whole` and nothing more: their places, or none."""
    def grown(rest, used):
        if not rest:
            return used
        for at, one in enumerate(keys):
            if at not in used and one and rest.startswith(one):
                found = grown(rest[len(one):], used + [at])
                if found:
                    return found
        return None
    return (grown(whole, []) or []) if whole else []


def unclaimed(page, claims, also=()):
    """The lines of a page that no card holds and that are no furniture, each once, as they are printed.

    A card holds the blocks that together are exactly what it prints, or the line that signs it, or a label it lists. A block that only
    stands somewhere inside a card's words is not held by it: "META FIRED STAFF" is another claim than the quote that denies it."""
    found = [words for words in (page if isinstance(page, list) else lines(page)) if key(words) and not fixed(words) and key(words) not in {key(one) for one in also}]
    keys, held = [key(words) for words in found], set()
    for one in claims:
        if one["kind"] in ("own", "mark"):
            continue
        for said in (one["printed"], one.get("credit"), *(one.get("labels") or ())):
            tiles = _tiled(keys, key(said)) if said else []
            held |= set(tiles) if one["kind"] == "quote" and said == one["printed"] else {at for at, its in enumerate(keys) if its in {keys[n] for n in tiles}}
    out = {}
    for at, words in enumerate(found):
        if at not in held:
            out.setdefault(keys[at], words)
    return list(out.values())


def card(words, article=None, whose="The article"):
    """The claim of one file for the lines of ours it prints. `article` is (its sentences, its link: bill_records.article): each line stands
    over the nearest one, because a reader who is only asked "does the article say it?" says yes. `whose` names what those sentences are
    from: a video's are what he says in the cut."""
    import bill_records
    said, link = article or (None, "")
    doubts = [] if said or article is None else ["the piece records no article to compare these with. Open the one it was published as and find each line in it"]
    return bill_cards.card("own", " / ".join(words), lines=words, link=link, doubts=doubts, near={line: bill_records.closest(line, said) for line in words} if said else None, nearest=whose)


def names(line, field, known):
    """Refuse a line that names a company or a person nothing the piece records names."""
    strange = []
    for word in bill_truth.strangers(line, *known):   # two words of one name are one name
        strange = [*strange[:-1], f"{strange[-1]} {word}"] if strange and f"{strange[-1]} {word}" in line else [*strange, word]
    if strange:
        raise bill_truth.Untrue(f'{field} names {" and ".join(strange)}, and no source of the piece does: "{line}". Record the source\'s sentence that names it '
                                "in that source's `facts`, or leave the name out")


def claim(page, claims, known, where="this page", also=(), article=None):
    """[the claim for a page's own lines], or [] for a page that prints none. Each is held to the names the piece has on record."""
    found = unclaimed(page, claims, also)
    for line in found if known is not None else ():   # None where the maker has held the names already
        names(line, where, known)
    return [card(found, article)] if found else []


def headings(page, house=()):
    """The lines of ours that lead an email: its headings and its list of what is inside, without the house's own section heads."""
    return unclaimed(lines(page, ("h1", "h2", "h3", "@list")), (), house)


def on_file(facts, more=()):
    """What a line of ours may take a name from: every source's entry, its facts, the sentences the piece records, and the piece's tests."""
    from cover_facts import source_entry
    import news_bill
    out = [*news_bill.records(facts), *more]
    for entry in (facts.get("sources") or {}).values():
        out += list(source_entry(entry))
    return [str(line) for line in out if line]
