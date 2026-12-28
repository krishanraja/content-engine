"""What the News Bill prints, held to where it came from. One rule for each kind of value, for covers, slides, article
figures and the landing card alike, so a value refused on one of them is refused on all.

A value earns its place by a field the piece states: the source's whole sentence beside a quote, the whole beside a share,
the exact licence beside a picture. The table of every printed value and its field is in
docs/ve/cards/library/NEWS-BILL.md ("Every value it prints").

Words are compared here and never interpreted. A printed line is one of three things.
- Verbatim: an unbroken run of the recorded sentence, with nothing outside the run that turns the sentence round.
- Reworded: anything else. It is always allowed and never called clean. Its card says "These are our words, not the source's",
  with the source's sentence under it and every word that was added or left out marked in both (`wording`).
- Refused: what arithmetic and spelling can be sure of. A number, scale, currency, unit, date or year that the recorded sentence
  and its source line do not have; a name that neither has; a cut quote that drops a word that turns it round; a bar out of scale.

No rule here says what a phrase means, and none may be added. Whether "31% of questions were junk" says what "Junk made up 31% of
questions" says is for the named reader of its card (bill_cards.py), before anything is filed.
"""
from difflib import SequenceMatcher
from collections import Counter
from decimal import Decimal
import re

import bill_letters
import bill_numbers
from cover_facts import Wrong, _dates, _names, names_company, source_entry

# A word that a reader cannot take apart: letters, digits and what joins them ("non-profit", "company's", "1.5", "$2.7").
_EDGE = "\"'\u2018\u2019\u201c\u201d()[]<>{},;:!?\u2026."
_SPLIT = re.compile(r"[^\s\u2014]+")
NEGATIONS = {"not", "no", "never", "without", "neither", "nor", "none", "nobody", "nothing", "nowhere", "hardly", "barely", "scarcely", "rarely", "seldom", "cannot",
             "isnt", "wasnt", "arent", "werent", "dont", "doesnt", "didnt", "wont", "cant", "couldnt", "wouldnt", "shouldnt", "hasnt", "havent", "hadnt", "aint"}
# Words that limit what a sentence claims, or set a condition on it. A quote that leaves one out says more than its source did.
LIMITS = {"only", "unless", "until", "till", "if", "except", "excluding", "but", "however", "although", "though", "despite", "while", "whether", "when", "before", "after",
          "may", "might", "could", "would", "should", "can", "alleged", "allegedly", "reportedly", "claims", "claimed", "claiming", "plans", "planned", "planning", "hopes", "expects",
          "expected", "proposed", "potentially", "possibly", "perhaps", "probably", "likely", "unlikely", "almost", "nearly", "partly", "partially", "some", "few", "fewer", "less",
          "least", "most", "mostly", "sometimes", "temporarily", "false", "falsely", "untrue", "unlawful", "denied", "denies", "deny", "refused", "refuses", "failed", "fails",
          "stopped", "ended", "former", "formerly", "instead", "rather", "limited", "subject", "provided", "pending", "draft", "within", "during"}

class Untrue(Wrong):
    """The plain-words reasons a value may not be printed."""

    def __init__(self, *reasons):
        super().__init__(reasons)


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


def _cues(words):
    """The words among those left out that turn a claim round or limit it."""
    said, out = [re.sub(r"['\u2019]", "", _plainly(words)[a:b]) for a, b in _words(words)], []
    for at, word in enumerate(said):
        # "No. 1" is a rank, and nothing is denied by it.
        if word in NEGATIONS and not (word == "no" and at + 1 < len(said) and said[at + 1][:1].isdigit()) or word in LIMITS:
            out.append(word)
    return list(dict.fromkeys(out))


def alt_line(alt, entry, caption=None):
    """The source's line a proof's alt text records: what follows its caption, its source's own head or a head that carries a
    date ("Our test, 23 October: ..."). None for an alt that only describes a page."""
    head, colon, line = str(alt or "").partition(": ")
    if not colon or not line.strip():
        return None
    title, _ = source_entry(entry) if entry is not None else ("", "")
    try:
        dated = bool(_dates(head)[0])
    except ValueError:
        dated = False
    return " ".join(line.split()) if dated or head in (caption, title.partition(":")[0]) else None


def whole_of(words, field, sentence=None, entry=None, alts=(), confirmed=None):
    """How a quote stands in the whole sentence the piece records for it: {"whole", "cut": [before, after], "left_out": [the
    words before, the words after]}.

    The whole sentence is one the piece states in a field: `sentence`, the source's own title in `sources`, or the line a
    proof's alt records (`alts`). Of several that hold the quote the longest counts, so a short copy of a line never hides
    the long one. A quote with none is refused, because nobody could say what was left out of it. So is one whose left-out
    words hold a negative, a limit or a condition, until a person has confirmed that exact cut in `confirmed`."""
    words = " ".join(str(words).split())
    lines = [" ".join(str(line).split()) for line in (sentence, title_of(entry) if entry is not None else None, *alts) if line and str(line).strip()]
    if sentence and not places(words, lines[0]):
        raise Untrue(f'{field}: the sentence recorded for this quote does not hold its words as whole words. The sentence is "{lines[0]}", and the quote is "{words}"')
    held, inside = [line for line in lines if places(words, line)], any(places(words, line) is None for line in lines)
    if not held:
        if inside:
            raise Untrue(f'{field} starts or ends inside a word of the source ("{words}"): a quote is cut between words, never inside one')
        raise Untrue(f'{field}: no whole sentence is on record for "{words}". Record the source\'s whole sentence, word for word from its page, in '
                     f"{field.rpartition('.')[0] + '.sentence' if field.endswith('.words') else 'image_led.proof_sentence'}, so a reader is shown where it was cut")
    whole = max(held, key=len)
    spots = places(words, whole)
    start, end = next((spot for spot in spots if not (_words(whole[:spot[0]]) or _words(whole[spot[1]:]))), spots[0])
    before, after = whole[:start].strip(), whole[end:].strip()
    cut = [bool(_words(before)), bool(_words(after))]
    closing = re.match(r"[^\w\s]*", whole[end:])[0]
    if "?" in closing and "?" not in words[-2:] and not cut[1]:
        raise Untrue(f'{field} leaves off the question mark its source ends on ("{whole}"), and states what the source asked: keep the mark')
    if cut[1]:
        last, following = words.split()[-1], after.split()[0]
        read = [q for q in bill_numbers.read(" ".join(whole[start:].split())) if q.at < len(words) < q.end or q.end == len(words) and (q.unit or q.rate)]
        if read:
            raise Untrue(f'{field} stops between a number and what it counts ("{last} {following}"): end it after that')
    cues = _cues(before) + _cues(after)
    # "Can now book travel" cut to "book travel" is put to a person beside the whole sentence (left_out_line), and is no refusal.
    if set(cues) - {"can"}:
        named = [row for row in ([confirmed] if isinstance(confirmed, dict) else confirmed or []) if isinstance(row, dict)]
        same = lambda a, b: " ".join(_plainly(str(a or "")).split()) == " ".join(_plainly(b).split())
        ok = [row for row in named if same(row.get("printed"), words) and isinstance(row.get("left_out"), list) and len(row["left_out"]) == 2
              and same(row["left_out"][0], before) and same(row["left_out"][1], after) and str(row.get("by") or "").strip() and re.fullmatch(r"\d{4}-\d\d-\d\d", str(row.get("on") or ""))]
        if not ok:
            where = field.rpartition(".")[0] + ".cut_confirmed" if field.endswith(".words") else "image_led.proof_cut_confirmed"
            raise Untrue(f'{field} leaves out {" and ".join(f"{q}{word}{q}" for q in [chr(34)] for word in cues[:4])}, which may turn the meaning round or limit it. The whole sentence is '
                         f'"{whole}". Quote it with those words, or have a person confirm this exact cut in {where}: printed (the words as set), left_out (the words '
                         "before and the words after), by and on (the date)")
    return {"whole": whole, "cut": cut, "left_out": [before if cut[0] else "", after if cut[1] else ""]}


def left_out_line(where, printed, quote):
    """What a person reads about a shortened quote: what is set, and every word that is not. None for a whole one."""
    if not any(quote["cut"]):
        return None
    left = " and ".join(f'{side} it, "{words}"' for side, words in zip(("before", "after"), quote["left_out"]) if words)
    return f'{where}: the quote is cut to {printed}. Left out: {left}. Check that the short one means what the whole sentence does'


def small_start(quote):
    """The line to put to a person when the sentence on record as whole opens in the middle of one."""
    first = quote["whole"].split()[0].strip(_EDGE)
    if first.isalpha() and first.islower():
        return (f'the sentence recorded as whole opens on a small letter ("{first} ..."): open the page and check that nothing stands before it, '
                "or record the whole sentence")
    return None


def title_of(entry):
    """The source's own headline as the piece records it, without the outlet and the date before it."""
    if isinstance(entry, dict):   # "test" is what a test of our own tested, and is as much on record as a page's title
        return str(next((entry[key] for key in ("test", "title", "name", "label") if entry.get(key)), ""))
    title = source_entry(entry)[0]
    # "Anthropic: How Employment is Changing (16 Oct 2026)": the date behind the title is the entry's, not the title's.
    return re.sub(r"\s*\([^()]*\b(?:19|20)\d\d\)$", "", title.partition(":")[2].strip())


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


def states_share(text, part, whole, unit=""):
    """Whether these words say, straight out, that `part` is a share of `whole`: "31% of the staff asked", "40 of 60 staff",
    "8 in 10 people", "40 staff of the 60 who used it". `whole` is a Figure, or the words a percentage is of."""
    text = " ".join(str(text).split())
    det = r"(?:(?:the|all|its|our|their|his|her|these|those|this|every|a|total|new)\s+){0,3}"
    found = [q for q in bill_numbers.figures(text) if bill_numbers.same_amount(q, part)]
    for q in found:
        rest = text[q.end:].lstrip()
        if q.percent:
            if re.match(rf"of\s+{det}{re.escape(_plainly(whole))}(?![\w])", _plainly(rest)):
                return True
            continue
        noun = re.match(r"([^\W\d_]+)\s+", rest)
        counted = bool(noun and bill_numbers.stem(noun[1]) == bill_numbers.stem(unit))
        link = re.match(rf"(?:out of|of|in|/)\s*{det}(?=\D{{0,2}}\d)", rest[noun.end():] if counted else rest, re.I)
        if not link:
            continue
        if link[0].casefold().split()[0] == "in" and counted:   # "40 staff in 60 days" is no share
            continue
        after = (rest[noun.end():] if counted else rest)[link.end():]
        all_of = next(iter(bill_numbers.figures(after)), None)
        if all_of is None or all_of.at > 2 or not bill_numbers.same_amount(all_of, whole):
            continue
        told = re.match(r"[^\W\d_]+", after[all_of.end:].lstrip())
        if told and (bill_numbers.stem(told[0]) == bill_numbers.stem(unit) or " " in unit and re.match(rf"{re.escape(_plainly(unit))}(?!\w)", _plainly(after[all_of.end:].lstrip()))):
            return True
        if counted and (not told or told[0].casefold() in {"who", "that", "which", "asked", "in", "on", "at", "it", "we", "they", "with", "from", "by", "were", "are", "was", "had", "have"}):
            return True
    return False


def share(text, said, whole, field):
    """What a bar may draw: (the part, the whole, the noun they count), or Untrue. The piece names the whole in a field of its
    own, {"words", "number", "unit"}, and the page's own words say straight out that the part is a share of it ("31% of
    searches"). A line that says a rise or a fall never does, so it takes no bar."""
    shape = f'{field} is what the number is a share of, in words, with its number and its unit: {{"words": "staff asked", "number": "100%", "unit": "%"}} or {{"words": "staff who used it", "number": "60", "unit": "staff"}}'
    if not isinstance(whole, dict) or set(whole) - {"words", "number", "unit"} or not all(str(whole.get(key) or "").strip() for key in ("words", "number", "unit")):
        raise Untrue(shape)
    words, unit = " ".join(str(whole["words"]).split()), str(whole["unit"]).strip()
    parts, wholes = bill_numbers.read(said), bill_numbers.read(str(whole["number"]))
    if len(parts) < 1 or parts[0].kind != "figure" or len(wholes) != 1 or wholes[0].kind != "figure":
        raise Untrue(f'{field}: "{said}" or "{whole["number"]}" cannot be read in full as an amount, so no bar can show it')
    part, out_of = parts[0], wholes[0]
    if part.sign:
        raise Untrue(f'{field}: "{said}" has a sign, and a share of a whole has none. Leave {field.rpartition(".")[2]} out and the number is set large with no bar')
    if part.percent:
        if unit != "%" or not (out_of.percent or out_of.value == 100) or out_of.value != 100:
            raise Untrue(f'{field}: the number is a percentage, and a percentage is out of 100%: number "100%", unit "%"')
        if not 0 < part.value <= 100:
            raise Untrue(f"{field}: {part.said} is not a share between 0 and 100%")
        if not states_share(text, part, words):
            raise Untrue(f'{field}: the words do not say "{part.said} of {words}", so a reader could not tell what the bar is a share of. Say it, or leave it out')
        return part, out_of, "%"
    if unit.casefold() in bill_numbers.MULTIPLIERS or unit.casefold() in bill_numbers.BEYOND or unit.casefold() in bill_numbers.MONEY or unit.casefold() in ("%", "percent", "per cent", "b", "t") \
            or not re.fullmatch(r"[^\W\d_]+(?:[ -][^\W\d_]+)*", unit):
        raise Untrue(f'{field}.unit is the noun that is counted ("staff"), and "{unit}" is not one. A multiplier belongs in number ("60 million")')
    if out_of.percent or out_of.cur != part.cur:
        raise Untrue(f"{field}: the part is {part.said} and the whole is {out_of.said}, which are not counted in one unit")
    if not 0 < part.value < out_of.value:
        raise Untrue(f"{field}: the whole is {out_of.said}, and a share of it is less than all of it. {part.said} is not")
    if not states_share(text, part, out_of, unit):
        raise Untrue(f'{field}: the words do not say "{part.said} of {out_of.said} {unit}", so a reader could not tell what the bar is a share of. Say it, or leave it out')
    lost = [word for word in (_plainly(words)[a:b] for a, b in _words(words)) if word not in bill_numbers.PLAIN and bill_numbers.stem(word) not in
            {bill_numbers.stem(_plainly(text)[a:b]) for a, b in _words(_plainly(text))}]
    if lost:
        raise Untrue(f'{field}.words says "{lost[0]}", which the page does not')
    return part, out_of, unit


def outlets(text):
    """The names a line gives its words to: "per CNBC", "according to The Verge", "via Reuters"."""
    name = r"((?:[Tt]he\s+)?[A-Z][\w.&'\u2019-]*(?:\s+(?:of|the|and|&)?\s*[A-Z][\w.&'\u2019-]*)*)"
    return [hit[1].rstrip(".'\u2019") for hit in re.finditer(rf"\b(?:[Pp]er|[Vv]ia|[Aa]ccording to|[Rr]eported by|[Ss]ource:)\s+{name}(?=\s*(?:[,.;:)]|$)|\s+(?:and|in|on)\b)", text)]


# Outlets by the names people know them by. One of these in a line, wherever it stands, says where the line is from.
OUTLETS = ("Reuters", "Bloomberg", "CNBC", "CNN", "BBC", "TechCrunch", "New York Times", "NYT", "Wall Street Journal", "WSJ", "Financial Times", "Washington Post", "Business Insider",
           "Ars Technica", "VentureBeat", "Engadget", "ZDNet", "CNET", "Tom's Hardware", "Associated Press", "AFP", "Sky News", "Semafor", "Nikkei", "Rolling Stone", "The Next Web",
           "MIT Technology Review", "Harvard Business Review", "Forbes", "Politico", "Axios", "The Verge", "The Guardian", "The Economist", "The Atlantic", "The Information", "The Register",
           "Al Jazeera", "NPR", "USA Today", "9to5Mac", "9to5Google", "The Telegraph", "The Independent", "Gartner", "Statista", "Pew Research")
# Names that are plain words too. They name an outlet only beside a word that says so.
OUTLET_WORDS = ("Fortune", "Time", "Wired", "Variety", "Billboard", "Vox", "Quartz", "The Times", "The Sun", "The Journal", "Slate", "Fast Company", "Nature", "Science", "AP")
_SAYS = r"(?:says?|said|reports?|reported|finds?|found|writes?|wrote|told|estimates?|estimated|reveals?|revealed|claims?|claimed|shows?|showed)"


def named_outlets(text):
    """Every outlet a line names, however it names it: "per CNBC", "Reuters reports", "(Bloomberg)", "a Fortune investigation"."""
    text, out = " ".join(str(text).split()), outlets(text)
    seen = lambda name: re.search(rf"(?<![\w.])(?:{re.escape(name)}|{re.escape(name.upper())})(?!\w)", text.replace("\u2019", "'"))
    out += [name for name in OUTLETS if seen(name)]
    for name in OUTLET_WORDS:
        either = f"(?:{re.escape(name)}|{re.escape(name.upper())})"
        if re.search(rf"(?<!\w){either}(?:'s)?\s+{_SAYS}\b|\(\s*{either}\s*[,)]|^{either}\s*[:,]|(?<!\w){either}'s\s+(?:sums|figures|data|survey|poll|reporting|count|analysis)", text.replace("\u2019", "'"), re.I if name.isupper() else 0) \
                or re.search(rf"(?<!\w){either}\s+{_SAYS.upper()}(?!\w)", text):
            out.append(name)
    return list(dict.fromkeys(out))


def check_outlets(text, entries, field):
    """Refuse a line that gives its words to an outlet none of these sources is. A story about an outlet names it in its
    source's own title, and is let through."""
    for name in named_outlets(text):
        want = _names(name)
        if not any(want <= _names(title.replace(",", " ").replace(":", " ")) | _host(address) or "".join(sorted(want)) and _abbreviates(name, title) for title, address in map(source_entry, entries)):
            known = "; ".join(title for title, _ in map(source_entry, entries) if title) or "none recorded"
            raise Untrue(f'{field} says its words are from {name}, and the source it names is another ("{known}"): name the outlet the figure is from')


def _abbreviates(name, title):
    """"NYT" for The New York Times."""
    return name.isupper() and name == "".join(word[0] for word in title.partition(",")[0].split() if word[0].isupper() and word != "The")


def _host(address):
    host = re.sub(r"^https?://(?:www\.)?", "", address or "").partition("/")[0].casefold()
    return frozenset(host.split(".")) | {host}


def on_record(entry, *lines):
    """Every line the piece records from one source: its title, its `facts`, and the sentences other fields record."""
    title = title_of(entry) if entry is not None else ""
    facts = [str(fact) for fact in entry.get("facts") or []] if isinstance(entry, dict) else []
    return [" ".join(str(line).split()) for line in (title, *facts, *lines) if line and str(line).strip()]


def amounts(text, ends=False):
    """Every part of a line that states a number, in order: figures, amounts in words, periods, years and ranks. The second number
    of "3 of 60" is part of the first, and is not said twice. `ends`: every number of the line by itself too, for a recorded one."""
    out, past = [], 0
    for q in bill_numbers.read(text):
        if q.at < past:
            continue
        out.append(q)
        past = q.at + len(q.full) if q.pair and not ends else past
    return out


def counts(q):
    """Whether a source is asked for this amount. A date and a name with a number in it are held to the source without a card."""
    return q.kind not in ("name", "date")


def told(q):
    """A figure as a refusal says it, with what it counts."""
    said = q.full or q.said
    what = q.counts if q.counts and q.counts not in said else " ".join(q.unit[1:]) if q.unit[:1] == ("times",) else ""
    return " ".join(part for part in (said, what, q.rated) if part)


def _line(text):
    """A recorded sentence in quotation marks, closed once."""
    return f'"{text}"' + ("" if text[-1:] in ".!?" else ".")


def _keys(text):
    """[(the word as it is compared, its start, its end)] of a line: no case, no quotation marks, no punctuation round it."""
    low = _plainly(text)
    return [(low[a:b], a, b) for a, b in _words(low)]


def years(text):
    return {int(hit) for hit in re.findall(r"(?<!\d)(?:19|20)\d\d(?!\d)", str(text))}


def _same_day(said, line):
    """Whether a line has the date these words name, however each writes it: "3 March" and "2026-03-03"."""
    try:
        want, its = _dates(said)[0], _dates(line)[0]
    except ValueError:
        return False
    return bool(want) and all(any(all(a is None or a == b for a, b in zip(one, known)) for known in its) for one in want)


def _every(line, known):
    """The measures of time a line names as "each" or "one": "daily", "a day", "year over year". "In 30 days" names no such day."""
    for k in reversed(known):   # from the last one, so the places of the others stand
        if bill_numbers.length(k) and k.n != 1:
            line = line[:k.at] + re.sub(r"^\W*\w+", "", line[k.end:])
    return bill_numbers.named(line)


def gives(q, line):
    """The recorded amount of this line that is the printed one, by arithmetic, or None. A unit counts as given wherever the line
    names it: "10,000 songs a day" of "10,000 songs uploaded daily"."""
    known = amounts(line, ends=True)
    alone = [k for k in amounts(line) if k.kind == "figure" and not k.pair]   # the numbers that are no part of a pair
    if q.kind == "year":
        return next((k for k in known if k.kind == "year" and k.n == q.n), q if int(q.n) in years(line) else None)
    if q.kind == "date":
        return q if places(q.said, line) or _same_day(q.said, line) else None
    if q.kind == "name":
        return q if any(word == _plainly(re.sub(r"['\u2019]s$", "", q.said)) or word.startswith(_plainly(q.said) + "'") for word, _, _ in _keys(line)) else None
    if q.kind == "worded" and places(q.said, line):
        return q
    for k in known:
        if not bill_numbers.same(q, k):
            continue
        if q.pair and not k.pair and not k.percent and not (k in alone and any(one.value == q.pair[1] for one in alone)):
            continue   # "10 of 1" of "1 of 10" is another amount, and "20 of 36" of "of the 36, 20 did" is not
        # A rate's own units: "a month" and "per million" are part of the amount, and the noun after them is not.
        lost = bill_numbers.units(q.rate) - bill_numbers.units(k.rate)
        if lost and (bill_numbers.units(k.rate) or lost - _every(line, known)):
            continue
        return k
    if bill_numbers.length(q) and q.n == 1 and q.unit[0] in _every(line, known):   # "in a year" of "year over year"
        return q
    return None


def nearest(q, lines):
    """The recorded amount this one was most likely meant to be, and its line: the same number in another size, currency, unit or
    out of another number, or the other amount of its own kind. (None, None) where nothing is like it."""
    known = [(k, line) for line in lines for k in amounts(line, ends=True)]
    alike = lambda k: q.n is not None and k.n is not None and q.kind == k.kind == "figure" and (k.n == q.n or k.value == q.value)
    worth = bill_numbers.worth

    def kind(k):
        if q.pair and k.pair or q.unit[:1] == k.unit[:1] == ("times",) or q.kind == k.kind in ("year", "rank"):
            return True
        if bill_numbers.length(q):
            return bool(bill_numbers.length(k))
        what = worth(q)[:1]
        return bool(q.kind != "figure" or q.pair or k.pair) and what == worth(k)[:1] and what in (("share",), ("times",))
    return next((row for test in (alike, kind) for row in known if test(row[0])), (None, None))


def _shared(said, line):
    """How many words a printed line has from a recorded one."""
    have = Counter(word for word, _, _ in _keys(line))
    return sum((Counter(word for word, _, _ in _keys(said)) & have).values())


def in_record(said, lines, first=None):
    """The recorded lines a person is shown beside these words: the one that gives most of their amounts, in nearly their own
    words, and then one more for each amount that one does not give. `first` is the sentence recorded for them, and leads. []
    when no line gives any."""
    asked = [q for q in amounts(said) if counts(q)]
    if not asked:
        found = next((line for line in ([first] if first else []) + list(lines) if places(said, line)), first)
        return [found] if found else []
    lines = list(dict.fromkeys(([first] if first else []) + list(lines)))
    out, left = [first] if first else [], [q for q in asked if not first or gives(q, first) is None]
    while left:
        best = max(lines, key=lambda line: (sum(gives(q, line) is not None for q in left), _shared(said, line)), default=None)
        if best is None or not any(gives(q, best) for q in left):
            break
        out.append(best)
        left = [q for q in left if gives(q, best) is None]
    return out


def own_count(q, sentence):
    """A small number in words that the writer may have counted ("two founders" of a sentence that names both), unless the sentence
    counts the same thing itself. "Four times" and a length of time are never that."""
    return q.kind == "figure" and not q.typed and not q.power and not q.pair and not q.percent and not q.cur and q.n < 20 and not bill_numbers.length(q) and q.unit[:1] != ("times",) \
        and not any(k.kind == "figure" and set(k.unit) & set(q.unit) for k in amounts(sentence))


def _wrong_year(q, said, line):
    """Whether the recorded sentence gives its own year and the printed one is another. The page's own date never excuses it."""
    own = years(line)
    return bool(own) and int(q.n) not in own


def strangers(said, *known):
    """The names of a printed line that nothing recorded has: a company this file knows, in any case, and a word with a capital in
    the middle of a sentence that is otherwise in small letters. A company may be named by its product."""
    record = " \n ".join(str(line) for line in known if line)
    out = []
    for key, words in KNOWN.items():
        hit = next((word for word in words if re.search(rf"(?<![^\W_])(?:{re.escape(word)}|{re.escape(word.upper())})(?![^\W_])", said)), None)
        if hit and not any(re.search(rf"(?<![^\W_]){re.escape(word)}(?![^\W_])", record, re.I) for word in (key, *words)):
            out.append(hit)
    have = {re.sub(r"'s$", "", word) for word, _, _ in _keys(record)}
    joined = re.sub(r"[^a-z0-9]+", "", _plainly(record))
    small = sum(word[:1].islower() for word in said.split())
    for part in re.split(r"(?<=[.!?:])\s+", said) if small * 2 > len(said.split()) else []:
        for a, b in _words(part)[1:]:
            word = re.sub(r"['\u2019]s$", "", part[a:b])
            if len(word) > 2 and word[0].isupper() and word[1:2].islower() and not re.fullmatch(MONTHS_AND_DAYS, word, re.I) and _plainly(word) not in have \
                    and re.sub(r"[^a-z0-9]+", "", _plainly(word)) not in joined and not any(names_company(word, name) for name in out):
                out.append(word)
    return list(dict.fromkeys(out))


MONTHS_AND_DAYS = r"(?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|june?|july?|aug(?:ust)?|sept?(?:ember)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?|(?:mon|tues|wednes|thurs|fri|satur|sun)day)s?"


def check_figure(said, entry, field, sentence=None, alts=(), whole=True, owned=()):
    """(what a person compares on every figure, the numbers in it that are the publication's own: `owned`, see `ours`).

    `said` opens with the figure as it is printed, with the words after it. Refused is what arithmetic and spelling are sure of: a
    number, scale, currency, unit, date, year or name that neither the recorded sentence nor its source line has. Everything
    else about the words is on the figure's card. With `whole` off, only the figure's own sentence is held to it: what a
    slide says after the first full stop may be from another source of the piece."""
    said = " ".join(said.split())
    title, address = source_entry(entry) if entry is not None else ("", "")
    read = amounts(said)
    if any(q.kind == "unread" for q in read[:1]):
        raise Untrue(f'{field}: "{read[0].said}" cannot be read in full as an amount, so nobody could check it. Write the number, its multiplier and its unit ("60 trillion", "$2.7 billion", "31%")')
    sentence = " ".join(str(sentence).split()) if sentence else None
    lines = on_record(entry, sentence, *alts)
    want = next((q for q in read if q.kind == "figure" or q.kind == "worded" and q.worth), None)
    given = in_record(said, lines, sentence)
    routine = [f'compare this figure with the source: "{said}", ' + (f'which the piece records as "{given[0]}"' if given else "for which the piece records no sentence")
               + f", from {address or 'a source with no address'}"]
    if want is None:
        plain_said = read[0].said if read else said
        if sentence and not places(plain_said, sentence):
            raise Untrue(f'{field}: the source sentence on record does not say "{plain_said}": "{sentence}"')
        if not any(places(plain_said, line) for line in lines):
            raise Untrue(UNSAID.format(field, plain_said, f' The entry in full is "{title}".', "as the figure's `sentence`"))
        return routine, []
    doubts, wrong = [], []
    ends = re.search(r"[.!?]\s", said[want.end:])
    own = want.end + ends.start() if ends and not whole else len(said)
    backing = sentence or next((line for line in given if gives(want, line)), None)
    for q in read:
        if q.at > own and q is not want:
            continue
        if q.kind == "year" and backing and _wrong_year(q, said, backing):
            wrong.append(f'{field} says {q.said}, and the source\'s sentence says {" and ".join(map(str, sorted(years(backing))))}: {_line(backing)} Print the year the sentence gives')
            continue
        if q.kind == "year" and int(q.n) in years(title) or any(gives(q, line) for line in lines):
            continue
        if q.kind == "date" and _same_day(q.said, title):
            continue
        if q.kind == "name":   # GPT-5 for GPT-4 is another thing. "Q3" of "the third quarter" is not.
            letters = lambda word: re.sub(r"[\d.]+", "", _plainly(word))
            other = next((k.said for line in (*lines, title) for k in amounts(line) if k.kind == "name" and letters(k.said) == letters(q.said)), None)
            if other and _plainly(other) != _plainly(q.said) and not any(places(q.said, line) for line in (*lines, title)):
                wrong.append(f"{field} says {q.said}, and the source on record says {other}")
            continue
        like, where = nearest(q, lines)
        if backing and not own_count(q, backing) and (q.worth or q.kind != "worded"):
            wrong.append(f'{field}: the source sentence on record does not say {told(q)}' + (f", and says {told(like)}" if like else "") + f'. It is "{backing}"')
            continue
        if _owned(q, said, owned):
            doubts.append(f"{told(q)} is the piece's own number. Check that no source should stand behind it")
            continue
        if q is want and like is not None:
            wrong.append(f'{field} says {told(q)}, and its source\'s recorded entry says {told(like)} ("{where}"): print the figure as the source has it, '
                         "or record the sentence that gives this one")
            continue
        has = [told(k) for one in lines for k in amounts(one) if k.kind in ("figure", "worded")] if q is want else [told(like)] if like else []
        wrong.append(UNSAID.format(field, told(q), f' The entry in full is "{title}", ' + (f'which gives {" and ".join(dict.fromkeys(has))} instead.' if has else "which gives no figure."), "as the figure's `sentence`"))
    if sentence:
        claim = said[:own]
        for name in strangers(claim, *lines, title, address):
            wrong.append(f'{field} names {name}, and neither the recorded sentence nor its source line does: {_line(sentence)} Record the sentence that names it, or leave the name out')
    if wrong:
        raise Untrue(*wrong)
    return routine, list(dict.fromkeys(doubts))


def exact(n):
    """A number from JSON as a Decimal that compares with a figure in words: 2.7 is 2.7."""
    return Decimal(str(n))


# What every maker says of a number with nothing on record behind it: the field, the number, and what is on record instead.
UNSAID = ("{} says {}, and no sentence the piece records says so.{} Record the source's whole sentence that does {}, print the number on record, or, when it is a number "
          'of our own and no source\'s ("3 things to do"), list its words in our_numbers')


def _listable(q, text):
    """The words of a line to list in `our_numbers` for this amount, as they are printed. The refusal names them, and they are taken."""
    text = " ".join(str(text).split())
    words = [(a, b) for a, b in _words(text) if b > q.at]
    for n in range(len(words)):   # from the amount's own first word on, one word more each time
        entry = text[words[0][0]:words[n][1]]
        if _states(entry) and _owned(q, text, [entry]):
            return entry
    return text


def _states(entry):
    """Whether an entry of `our_numbers` states a number, or a measure of time ("a year")."""
    return any(map(counts, amounts(entry))) or bool(bill_numbers.named(entry))


def _owned(q, text, listed):
    """Whether the piece owns this amount of a line as its own, in the words that are printed."""
    return any(_run(entry, text) and gives(q, entry) for entry in listed)


def ours(facts):
    """The words of the piece's `our_numbers`: amounts the publication says of itself ("3 things to do"), which no source gives."""
    listed = facts.get("our_numbers") or []
    if not isinstance(listed, list) or not all(isinstance(one, str) and _states(one) for one in listed):
        raise Untrue('our_numbers is a list of printed words that each state a number of our own, for example ["3 things to do"]')
    return listed


def _run(words, text):
    """Whether the words stand in the text as one run."""
    plain = lambda s: f" {' '.join(re.findall(r'[^\W_]+', str(s).casefold()))} "
    return bool(plain(words).strip()) and plain(words) in plain(text)


def loose(text, lines, field, dates=(), ours=()):
    """The amounts of a line that are the publication's own, each as a person is told of it: an amount no recorded line gives is
    refused, unless the piece says in `our_numbers` (`ours`) that no source stands behind it. `dates` are the sources' entries in
    full, whose own years a line may say. Refused too: a recorded number's digits with another multiplier or currency, and another
    year than the recorded sentence of the same number gives."""
    text, out = " ".join(str(text).split()), []
    every = {year for line in (*lines, *dates) for year in years(line)}
    for part in re.split(r"(?i)(?<=[.!?])(?<!\bno\.)\s+", text):   # "No. 1" is one thing
        read = amounts(part)
        said_years = {int(q.n) for q in read if q.kind == "year"}
        for q in read:
            if not counts(q) or q.kind == "year" and int(q.n) in every:
                continue
            if q.kind == "unread":
                out.append(q.said)
                continue
            backing = [line for line in lines if gives(q, line)]
            if backing:
                # The years of every recorded sentence with this number: one of them must be the year this line gives it.
                own = set().union(*map(years, backing)) if all(years(line) for line in backing) else set()
                if q.kind != "year" and said_years and own and not said_years & own:
                    raise Untrue(f'{field} says {told(q)} and {" and ".join(map(str, sorted(said_years)))}, and the piece\'s own record says {" and ".join(map(str, sorted(own)))}: '
                                 f"{_line(backing[0])} Print the year the sentence gives")
                continue
            for one in lines:
                for k in amounts(one):
                    if q.kind == k.kind == "figure" and k.n == q.n and (q.power and k.power and q.power != k.power or q.cur and k.cur and q.cur != k.cur):
                        raise Untrue(f'{field} says {told(q)}, and the piece\'s own record says {told(k)} ("{one}"): print the figure as it is recorded')
            like, _ = nearest(q, lines)
            record = f" (the record says {told(like)})" if like is not None else ""
            if not _owned(q, text, ours):
                raise Untrue(UNSAID.format(field, told(q) + record, "", "in its entry's `facts` in sources") + f': "{_listable(q, text)}"')
            out.append(told(q) + record)
    return list(dict.fromkeys(out))


LEADS = {"whole": "These are the source's own words, all of them.",
         "cut": "These words are cut from a longer sentence. The source also says the words marked in it.",
         "turned": "These are the source's own words, cut from a sentence that also says {}.",
         "reworded": "These are our words, not the source's.",
         "unrecorded": "The piece records no sentence of a source for these words."}


# The words that limit an amount, by what they say of it, and the words that say whom it is for. Compared as words, and never read for
# their meaning: two that differ are put to a person beside the amount.
LIMITED = {"over": ("over", "more than", "exceeded", "exceeds", "exceed", "exceeding", "above", "passed", "passes", "surpassed", "surpasses", "surpassing", "tops", "topped", "topping", "beyond",
                    "upwards of", "crossed", "north of"),
           "under": ("under", "less than", "fewer than", "below", "just under", "just short of"), "nearly": ("nearly", "almost", "close to", "approaching", "not quite"),
           "about": ("about", "around", "roughly", "approximately", "some", "an estimated", "estimated", "circa", "or so"),
           "at least": ("at least", "no less than", "no fewer than", "or more"), "up to": ("up to", "at most", "as much as", "as many as", "no more than", "or less", "or fewer")}
_LIMIT = {phrase: kind for kind, phrases in LIMITED.items() for phrase in phrases}
_ANY = "|".join(sorted(map(re.escape, _LIMIT), key=len, reverse=True))
_BEFORE = re.compile(rf"(?<![\w-])({_ANY})\s+(?:(?:the|a|an|half)\s+)?$", re.I)
_VERB = re.compile(r"(?<![\w-])(exceed(?:ed|s|ing)?|pass(?:ed|es)|surpass(?:ed|es|ing)|topp?(?:ed|s|ing)|crossed)\s+(?:[^\W\d_]+\s+){0,2}$", re.I)
_AFTER = re.compile(r"^(?:\s+[^\W\d_]+){0,2}?\s+(or more|or so|or less|or fewer|at least|at most)\b", re.I)
EACH = ("each", "per", "every", "apiece"), ("one", "a single", "single"), ("all",)


def _limit_of(q, line):
    """(what limits this amount in its line, the words that do), or ("", "")."""
    hit = _BEFORE.search(line[:q.at]) or _VERB.search(line[:q.at])
    if hit is None:
        hit = _AFTER.search(line[q.at + len(q.full or q.said):])
    if hit is None:
        return "", ""
    words = " ".join(hit[1].split())
    return _LIMIT.get(words.casefold(), "over"), words


def limits(printed, recorded):
    """What a person looks at in the words that limit a number: "over", "nearly", "up to", "each", "one", "all". A line for each one
    that differs between the printed words and the recorded sentences, or that the printed words leave out."""
    out, mine = [], amounts(printed)
    for q in mine:
        given = [(k, line) for line in recorded for k in [gives(q, line)] if k is not None and k is not q and k.said in line]
        if not given or not counts(q) or q.kind == "year":
            continue
        kind, said = _limit_of(q, printed)
        theirs = [(its, words) for k, line in given for its, words in [_limit_of(k, line)] if its]
        if kind and theirs and kind not in [its for its, _ in theirs]:
            out.append(f'the printed words say "{said}" of {told(q)}, and the recorded sentence says "{theirs[0][1]}"')
        elif kind and not theirs:
            out.append(f'the printed words say "{said}" of {told(q)}, and the recorded sentence puts no such limit on it')
        elif theirs and not kind:
            out.append(f'the recorded sentence says "{theirs[0][1]}" of {told(q)}, and the printed words leave it out')
    # "Per Fortune" gives the words to Fortune, and "1 in 3" is an amount: neither says whom a number is for.
    ours_, source = " ".join(re.sub(r"\b(?:[Pp]er|PER)(?=\s+(?:[Tt]he\s+)?[A-Z])", " ", printed).split()), " ".join(recorded)
    for group in EACH if any(gives(q, line) for q in mine if counts(q) for line in recorded) else ():
        has = lambda text: next((hit[0] for word in group for hit in [re.search(rf"(?<![\w-]){word}(?![\w-])", text, re.I)] if hit
                                 and not any(q.at <= hit.start() < q.at + len(q.full or q.said) for q in amounts(text) if q.pair or q.power or q.percent)), None)
        here, there = has(ours_), has(source)
        if here and not there:
            out.append(f'the printed words say "{here}", and the recorded sentence does not')
        elif there and not here:
            near = [line[max(0, k.at - 24):k.at + len(k.full or k.said) + 24] for q in mine if counts(q) for line in recorded for k in [gives(q, line)] if k is not None and k is not q]
            if any(re.search(rf"(?<![\w-]){re.escape(there)}(?![\w-])", part, re.I) for part in near):
                out.append(f'the recorded sentence says "{there}" beside this number, and the printed words leave it out')
    return list(dict.fromkeys(out))


def _runs(keys, marked):
    """[[start, end]] of the marked words, those that stand together joined."""
    out, last = [], None
    for at, (_, a, b) in enumerate(keys):
        if at in marked:
            if last == at - 1:
                out[-1][1] = b
            else:
                out.append([a, b])
            last = at
    return out


def wording(printed, recorded):
    """How a printed line stands to the sentences recorded for it: {"state", "lead", "printed_marks", "recorded_marks"}.

    The words are compared one by one and in their order. A marked word of the printed line is one no recorded sentence has in
    that place, and a marked word of a recorded sentence is one the printed line leaves out or moves. Nothing is said about
    what either of them means."""
    recorded = [recorded] if isinstance(recorded, str) else [line for line in recorded or [] if line]
    if not recorded:
        return {"state": "unrecorded", "lead": LEADS["unrecorded"], "printed_marks": [], "recorded_marks": []}
    bare = printed.strip(_EDGE + " ")
    for line in recorded if len(recorded) == 1 else []:
        spots = places(bare, line)
        if spots:
            start, end = spots[0]
            keys = _keys(line)
            left = {at for at, (_, a, b) in enumerate(keys) if b <= start or a >= end}
            cues = list(dict.fromkeys(_cues(line[:start]) + _cues(line[end:])))
            state = "turned" if cues else "cut" if left else "whole"
            return {"state": state, "lead": LEADS[state].format(" and ".join(f'"{word}"' for word in cues)), "printed_marks": [], "recorded_marks": [_runs(keys, left)]}
    keys, marks = _keys(printed), []
    strange = set(range(len(keys)))
    for line in recorded:
        its = _keys(line)
        pairs = SequenceMatcher(None, [word for word, _, _ in keys], [word for word, _, _ in its], autojunk=False).get_matching_blocks()
        strange -= {pair.a + n for pair in pairs for n in range(pair.size)}
        marks.append(_runs(its, set(range(len(its))) - {pair.b + n for pair in pairs for n in range(pair.size)}))
    return {"state": "reworded", "lead": LEADS["reworded"], "printed_marks": _runs(keys, strange), "recorded_marks": marks}


# Companies and the products people know them by. A mark may never stand beside words about one of these unless it is that
# company's own. Not a complete list, which is why a mark beside words that do not name it is also put to a person.
KNOWN = {"Google": ("Google", "Gemini", "YouTube", "DeepMind", "Waymo", "Alphabet"), "Meta": ("Meta", "Facebook", "Instagram", "WhatsApp", "Llama", "Zuckerberg"),
         "OpenAI": ("OpenAI", "ChatGPT", "Sora", "Codex", "Altman"), "Anthropic": ("Anthropic", "Claude"),
         "Microsoft": ("Microsoft", "Copilot", "GitHub", "LinkedIn"), "Amazon": ("Amazon", "Alexa", "AWS"), "Apple": ("Apple", "Siri", "iPhone"),
         "xAI": ("xAI", "Grok"), "X": ("Twitter",), "Tesla": ("Tesla",), "Nvidia": ("Nvidia",), "Netflix": ("Netflix",), "Disney": ("Disney", "Disneyland"),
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
    """Refuse one company's mark beside words about another. Beside words that name no company there is nothing to doubt: the card of the
    set's marks asks about each one in any case."""
    if named_in(words, name):
        return None
    strange = others_named(words, [name, *others])
    if strange:
        raise Untrue(f"{field}: the mark is {name}'s and the words beside it name {' and '.join(strange)}. Use that company's own mark, or none")
    return None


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
