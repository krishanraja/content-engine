"""What the News Bill prints, held to where it came from. One rule for each kind of value, for covers, slides, article
figures and the landing card alike, so a value refused on one of them is refused on all.

The table of every printed value, where it comes from and what refuses it is in docs/ve/cards/library/NEWS-BILL.md
("Every value it prints"); tests/news_bill_tricks_test.py draws a trick input for each row of it. Nothing here can open a
source's page. What code can compare it refuses; what it cannot, it puts to a person as a line that starts "compare".
"""
from decimal import Decimal
import re

from cover_facts import _names, names_company, source_entry

# A word that a reader cannot take apart: letters, digits and what joins them ("non-profit", "company's", "1.5", "$2.7").
_EDGE = "\"'\u2018\u2019\u201c\u201d()[]<>{},;:!?\u2026."
_SPLIT = re.compile(r"[^\s\u2014]+")
NEGATIONS = {"not", "no", "never", "without", "neither", "nor", "none", "hardly", "barely", "cannot", "isn't", "wasn't", "aren't", "weren't",
             "don't", "doesn't", "didn't", "won't", "can't", "couldn't", "wouldn't", "shouldn't", "hasn't", "haven't", "hadn't"}
MAGNITUDES = {"thousand": "thousand", "k": "thousand", "million": "million", "mn": "million", "m": "million", "billion": "billion",
              "bn": "billion", "b": "billion", "trillion": "trillion", "tn": "trillion", "t": "trillion"}
QUANTITY = re.compile(
    r"(?<![\w.,-])(?P<cur>[A-Z]{0,2}[$\u00a3\u20ac\u00a5\u20b9])?\s?(?P<n>\d+(?:,\d{3})*(?:\.\d+)?)(?!\d)"
    r"(?:\s?(?P<pct>%|per ?cent\b)|\s(?P<word>thousand|million|billion|trillion)\b|(?P<letter>bn|mn|tn|[kmbt])\b)?", re.I)
UNITS = re.compile(r"^(?:thousand|million|billion|trillion|bn|percent|per|%|seconds?|minutes?|hours?|days?|weeks?|months?|years?|times)\b", re.I)
RISES = r"more|higher|up|rise|rises|rose|increase|increases|growth|gain|gains|jump|extra|faster|bigger|larger|longer|greater"


class Untrue(ValueError):
    """A plain-words reason a value may not be printed."""


def _plainly(text):
    """The words as they are compared, letter for letter: straight quotes, plain spaces, no case. The length never changes, so
    a place found here is the same place in the text as it is set."""
    out = []
    for letter in text:
        letter = {"\u2018": "'", "\u2019": "'", "\u201c": '"', "\u201d": '"', "\u00a0": " "}.get(letter, letter)
        low = letter.lower()
        out.append(low if len(low) == 1 else letter)
    return "".join(out)


def _words(text):
    """[(start, end)] of each whole word, without the punctuation round it."""
    out = []
    for hit in _SPLIT.finditer(text):
        word = hit.group()
        start, end = hit.start() + len(word) - len(word.lstrip(_EDGE)), hit.end() - (len(word) - len(word.rstrip(_EDGE)))
        if start < end:
            out.append((start, end))
    return out


def places(part, whole):
    """Every place `part` stands in `whole` as whole words: [(start, end)] in `whole`. None when the letters are there and
    only inside other words. An empty list when they are not there at all."""
    small, big = " ".join(_plainly(part).split()), _plainly(whole)
    inner = _words(small)
    if not inner:
        return []
    words = _words(big)
    starts, ends = {a for a, _ in words}, {b for _, b in words}
    found, letters, at = [], False, big.find(small)
    while at >= 0:
        letters = True
        if at + inner[0][0] in starts and at + inner[-1][1] in ends:
            found.append((at, at + len(small)))
        at = big.find(small, at + 1)
    return found if found or not letters else None


def run_of(part, whole, field):
    """(words left out before, words left out after) for a shortened quote. Refused when it is not one unbroken run of the
    source's own whole words, when the word just before it turns its meaning round, or when it parts a number from its unit."""
    whole = " ".join(whole.split())
    found = places(part, whole)
    if found is None:
        raise Untrue(f'{field} starts or ends inside a word of the source ("{" ".join(part.split())}"): a quote is cut between words, never '
                     "inside one")
    if not found:
        raise Untrue(f"{field} must be one unbroken run of the source quote's own words")
    big, reason = _plainly(whole), None
    for start, end in found:
        before = [big[a:b] for a, b in _words(big[:start])]
        after = [big[a:b] for a, b in _words(big[end:])]
        inside = _words(big[start:end])
        last = big[start:end][inside[-1][0]:inside[-1][1]]
        if before and (before[-1] in NEGATIONS or before[-1].endswith("n't")):
            reason = f'{field} leaves out the "{before[-1]}" that stands just before it, which turns the meaning round: begin the quote there or earlier'
        elif after and (after[0] in NEGATIONS or after[0].endswith("n't")) and not re.search(r"[^\s\w]", big[end - 1:end + 1]):
            reason = f'{field} leaves out the "{after[0]}" that stands just after it, which turns the meaning round: end the quote later'
        elif after and re.fullmatch(r"[^\w]*\d[\d,.]*", last) and UNITS.match(after[0]):
            reason = f'{field} stops between a number and its unit ("{last} {after[0]}"): end it after the unit'
        else:
            return bool(before), bool(after)
    raise Untrue(reason)


def shortened(words, known, field):
    """(before, after, the whole line) when `words` are part of a line the piece has on record, or (False, False, None).
    `known` is every line of the same source that is recorded, longest story first. A run cut inside a word is refused."""
    for line in known:
        if line and places(words, line) != []:
            before, after = run_of(words, line, field)
            if before or after:
                return before, after, " ".join(line.split())
    return False, False, None


def opens_late(words):
    """The line to put to a person when a quote with no longer line on record opens in the middle of a sentence, or None."""
    first = words.split()[0].strip(_EDGE) if words.split() else ""
    if first.isalpha() and first.islower():
        return (f'the quote opens in the middle of a sentence ("{first} ..."), and the piece records no longer line of the source: '
                "record the whole sentence in cover.proof or image_led.proof_quote, so the page can mark what was left out")
    return None


def title_of(entry):
    """The source's own headline as the piece records it, without the outlet and the date before it."""
    if isinstance(entry, dict):
        return str(next((entry[key] for key in ("title", "name", "label") if entry.get(key)), ""))
    title = source_entry(entry)[0]
    return title.partition(":")[2].strip()


def clause_at(text, clause, field):
    """(start, end) of a highlighted clause in the text as it is set. Whole words only."""
    found = places(clause, text)
    if found is None:
        raise Untrue(f'{field}: "{clause}" stands only inside another word of the quote, so the block would sit on part of a word: name whole words')
    if not found:
        return None
    return found[0]


def held(text, phrase):
    """The text with the words of one phrase joined by spaces that never break, so a reader meets them on one line."""
    found = places(phrase, text)
    if not found:
        return text
    at, end = found[0]
    return text[:at] + text[at:end].replace(" ", "\u00a0") + text[end:]


def repeated(big, rest):
    """The words the largest type on a page would say a second time, or "". Three words in a row, or a figure with what it
    counts, are a repeat; one word in common is not."""
    said, others = [_plainly(big)[a:b] for a, b in _words(_plainly(big))], " ".join(_plainly(rest)[a:b] for a, b in _words(_plainly(rest)))
    for size in range(len(said), 1, -1):
        for at in range(len(said) - size + 1):
            run = said[at:at + size]
            if (size > 2 or size == len(said)) and f" {' '.join(run)} " in f" {others} ":
                return " ".join(run)
    return ""


def quantities(text):
    """The figures a line states, in order: {"n", "cur", "percent", "unit", "said"}. A year standing by itself is a date."""
    out = []
    for hit in QUANTITY.finditer(text):
        n, letter = Decimal(hit["n"].replace(",", "")), hit["letter"]
        if letter and len(letter) == 1 and letter in "mbt" and not hit["cur"]:
            letter = None
        out.append({"n": n, "cur": hit["cur"] or "", "percent": bool(hit["pct"]), "said": hit.group().strip(),
                    "unit": MAGNITUDES.get((hit["word"] or letter or "").casefold(), ""),
                    "year": not (hit["cur"] or hit["pct"] or hit["word"] or letter) and bool(re.fullmatch(r"(?:19|20)\d\d", hit["n"])), "at": hit.start()})
    return out


def exact(n):
    """A number from JSON as a Decimal that compares with a figure in words: 2.7 is 2.7."""
    return Decimal(str(n))


def is_rise(text):
    """Whether the first percentage of these words is a rise ("30% more", "up 30%", "+30%"). A rise is not a part of a whole."""
    said = r"\d[\d,]*(?:\.\d+)?\s?(?:%|per ?cent)"
    return bool(re.match(rf"\s*\+\s*{said}", text) or re.search(rf"^[^\d]*{said}\W+(?:\w+\W+)?(?:{RISES})\b", text, re.I)
                or re.search(rf"^[^\d]*\b(?:up|rose|grew|risen|increased?|jumped|gained?|climbed)\b[^\d.]{{0,20}}{said}", text, re.I))


def wholes(headline, body):
    """The wholes a slide states in words, as figures: "40 of 60", "1 in 4", "of the 60 staff", "out of 60 million users"."""
    out = []
    pair = re.search(r"\d[\d,.]*\s*(?:of|in|out of|/)\s*(?=(\D{0,2}\d))", headline, re.I)
    if pair and not (pair.group().strip().endswith("in") and re.match(r"\S+\s+(?:seconds?|minutes?|hours?|days?|weeks?|months?|years?)\b", headline[pair.end():], re.I)):
        out += [q for q in quantities(headline[pair.end():])[:1] if not q["year"]]
    ahead = r"\b(?:out of|of|among|from)\s+(?:(?:the|all|its|our|their|these|those|some|about|nearly|almost|over|more than|a total of)\s+){0,3}$"
    for line in (headline, body):
        out += [q for q in quantities(line) if re.search(ahead, line[:q["at"]], re.I) and not q["year"]]
    return out


def outlets(text):
    """The names a line gives its words to: "per CNBC", "according to The Verge", "via Reuters"."""
    name = r"((?:[Tt]he\s+)?[A-Z][\w.&'\u2019-]*(?:\s+(?:of|the|and|&)?\s*[A-Z][\w.&'\u2019-]*)*)"
    return [hit[1].rstrip(".'\u2019") for hit in re.finditer(rf"\b(?:[Pp]er|[Vv]ia|[Aa]ccording to|[Rr]eported by|[Ss]ource:)\s+{name}(?=\s*(?:[,.;:)]|$)|\s+(?:and|in|on)\b)", text)]


def check_outlets(text, entries, field):
    """Refuse a line that gives its words to an outlet none of these sources is."""
    for name in outlets(text):
        want = _names(name)
        if not any(want <= _names(title.replace(",", " ").replace(":", " ")) | _host(address) for title, address in map(source_entry, entries)):
            known = "; ".join(title for title, _ in map(source_entry, entries) if title) or "none recorded"
            raise Untrue(f'{field} says its words are from {name}, and the source it names is another ("{known}"): name the outlet the figure is from')


def _host(address):
    host = re.sub(r"^https?://(?:www\.)?", "", address or "").partition("/")[0].casefold()
    return frozenset(host.split(".")) | {host}


def figure_key(q):
    """What makes two figures the same: the number, its magnitude, its currency and whether it is a percentage."""
    return q["n"], q["unit"], q["cur"].upper(), q["percent"]


def _recorded(said, entry):
    """(the first figure of the words, the figures the source's recorded entry states)."""
    title = source_entry(entry)[0] if entry is not None else ""
    facts = " ".join(str(fact) for fact in entry.get("facts") or []) if isinstance(entry, dict) else ""
    return next((q for q in quantities(said) if not q["year"]), None), quantities(f"{title} {facts}")


def check_figure_unit(said, entry, field):
    """Refuse a figure whose number is its source's and whose magnitude or currency is another: 60 billion for 60 trillion."""
    want, known = _recorded(said, entry)
    if want is None or any(figure_key(q) == figure_key(want) for q in known):
        return
    for q in known:
        if q["n"] == want["n"] and not q["percent"] and not want["percent"] and not q["year"] and (
                q["unit"] and want["unit"] and q["unit"] != want["unit"] or q["cur"] and want["cur"] and q["cur"].upper() != want["cur"].upper()):
            raise Untrue(f'{field} says {want["said"]}, and its source\'s recorded entry says {q["said"]}: print the figure in the source\'s own unit, '
                         "or correct the entry if the page says otherwise")


def compare_figure(said, entry):
    """The line that asks a person to compare a printed figure with its source."""
    address = source_entry(entry)[1] if entry is not None else ""
    want, known = _recorded(said, entry)
    held = want and any(figure_key(q) == figure_key(want) for q in known)
    return (f'compare this figure with the source: "{" ".join(said.split())}", from {address or "a source with no address"}. '
            + ("The number is in the source's recorded entry; check that it counts the same thing." if held else
               "The number is not in the source's recorded entry, so open the page and find it."))


# Companies and the products people know them by. A mark may never stand beside words about one of these unless it is that
# company's own. Not a complete list, which is why a mark beside words that do not name it is also put to a person.
KNOWN = {"Google": ("Google", "Gemini", "YouTube", "DeepMind", "Waymo", "Alphabet"), "Meta": ("Meta", "Facebook", "Instagram", "WhatsApp", "Llama", "Zuckerberg"),
         "OpenAI": ("OpenAI", "ChatGPT", "Sora", "Codex", "Altman"), "Anthropic": ("Anthropic", "Claude"),
         "Microsoft": ("Microsoft", "Copilot", "GitHub", "LinkedIn"), "Amazon": ("Amazon", "Alexa", "AWS"), "Apple": ("Apple", "Siri", "iPhone"),
         "xAI": ("xAI", "Grok"), "X": ("Twitter",), "Tesla": ("Tesla",), "Nvidia": ("Nvidia",), "Netflix": ("Netflix",), "Disney": ("Disney",),
         "Spotify": ("Spotify",), "Deezer": ("Deezer",), "Suno": ("Suno",), "Udio": ("Udio",), "Perplexity": ("Perplexity",), "Midjourney": ("Midjourney",),
         "Mistral": ("Mistral",), "DeepSeek": ("DeepSeek",), "ByteDance": ("ByteDance", "TikTok"), "Samsung": ("Samsung",), "IBM": ("IBM",), "Oracle": ("Oracle",),
         "Salesforce": ("Salesforce", "Slack"), "Adobe": ("Adobe",), "Uber": ("Uber",), "Shopify": ("Shopify",), "Duolingo": ("Duolingo",),
         "Klarna": ("Klarna",), "Walmart": ("Walmart",), "Target": (), "Warner": ("Warner Music", "Warner Bros"), "Universal": ("Universal Music",),
         "Sony": ("Sony",), "Character.AI": ("Character.AI",), "Stability AI": ("Stability AI",), "Runway": (), "ElevenLabs": ("ElevenLabs",),
         "Higgsfield": ("Higgsfield",), "McKinsey": ("McKinsey",), "Accenture": ("Accenture",), "Deloitte": ("Deloitte",)}


def _own(name):
    """The words that name one company: its own name and, for a known one, its products."""
    return (name, *next((said for key, said in KNOWN.items() if names_company(name, key)), ()))


def named_in(words, name):
    return any(names_company(words, said) for said in _own(name))


def others_named(words, names):
    """The known companies these words name that are none of `names`."""
    mine = {said.casefold() for name in names for said in _own(name)}
    out = []
    for key, said in KNOWN.items():
        # One capital or more: "apple" the fruit, "meta" the prefix and "sora" are plain words in lower case, but a bill
        # is all capitals, where they are names.
        hit = next((word for word in said if word.casefold() not in mine and re.search(
            rf"(?<![^\W_])(?:{re.escape(word)}|{re.escape(word.upper())})(?![^\W_])", words)), None)
        if hit and not any(names_company(key, name) or names_company(name, key) for name in names):
            out.append(hit)
    return out


def check_mark(words, name, field, others=()):
    """Refuse one company's mark beside words about another. A line to put to a person when the words name nobody."""
    if named_in(words, name):
        return None
    strange = others_named(words, [name, *others])
    if strange:
        raise Untrue(f"{field}: the mark is {name}'s and the words beside it name {' and '.join(strange)}. Use that company's own mark, or none")
    return f"the {name} mark stands beside words that do not name {name}: check that they are about {name}"


def credits(printed, record):
    """Whether a printed credit names the artist on record: every word of the artist's name, in any order round it."""
    artist = re.sub(r"^photo:\s*", "", record, flags=re.I).rpartition(",")[0] or record
    names = {word for word in re.findall(r"[^\W_]+", artist.casefold()) if len(word) > 2 and word not in ("the", "for", "and", "photo", "photograph")}
    return names <= set(re.findall(r"[^\W_]+", printed.casefold()))


def check_logo_file(name, path, field):
    """Refuse a logo file named for another known company. For a name this list does not know, which may be that company's
    own product ("Muse" in Meta's mark), a line for a person."""
    stem = re.sub(r"[-_.]+", " ", path.stem)
    strange = [key for key, said in KNOWN.items() if said and any(re.search(rf"(?<![a-z]){re.escape(word.casefold())}(?![a-z])", stem.casefold()) for word in said)]
    if strange and not any(names_company(name, said) or names_company(said, name) for key in strange for said in (key, *KNOWN[key])):
        if any(names_company(name, word) or names_company(word, name) for key, words in KNOWN.items() for word in (key, *words)):
            raise Untrue(f"{field}: the logo file recorded for {name} is {path.name}, which is {strange[0]}'s")
        return f"the logo file recorded for {name} is {path.name}, which is {strange[0]}'s own mark: check that {name} is {strange[0]}'s"
    return None
