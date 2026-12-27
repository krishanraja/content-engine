"""What the News Bill prints, held to where it came from. One rule for each kind of value, for covers, slides, article
figures and the landing card alike, so a value refused on one of them is refused on all.

A value earns its place by a field the piece states: the source's whole sentence beside a quote, the whole beside a share,
the exact licence beside a picture. Nothing is worked out from how a sentence reads, and what no field states is refused or
drawn plainer. The words these rules do look for (a rise, a "not" that a cut leaves out) can only refuse. They never let a
value in. The table of every printed value and its field is in docs/ve/cards/library/NEWS-BILL.md ("Every value it
prints"); tests/news_bill_tricks_test.py draws a trick input for each row of it, and tests/news_bill_property_test.py
searches for others. Nothing here can open a source's page, so a person compares what is printed with it.
"""
from decimal import Decimal
import re

import bill_letters
import bill_numbers
from cover_facts import _dates, _names, names_company, source_entry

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
# The part of a change's own words: a rise or a fall is never a share of a whole, whatever its field says.
CHANGES = re.compile(r"\b(?:ris(?:e|es|ing|en)|rose|increas\w*|grow\w*|grew|gain\w*|jump\w*|surg\w*|soar\w*|climb\w*|leap\w*|leapt|spik\w*|hik\w*|boost\w*|uplift\w*|premium|"
                     r"doubl\w*|tripl\w*|swell\w*|expand\w*|accelerat\w*|up|higher|more|extra|fall\w*|fell|drop\w*|declin\w*|decreas\w*|shrink\w*|shrank|shrunk|cut|cuts|cutting|slump\w*|"
                     r"plung\w*|tumbl\w*|sank|sink\w*|slid|slid\w*|slip\w*|crash\w*|halv\w*|reduc\w*|lower\w*|down|less|fewer|loss(?:es)?|lost|chang\w*|discount\w*|off(?!-)|year over year|"
                     r"year on year|month over month|month on month|compared|versus|vs|than|faster|slower|cheaper|dearer|bigger|larger|smaller|rais(?:e|es|ed|ing)|growth|add(?:s|ed)?)\b", re.I)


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
    if cues:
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
    if isinstance(entry, dict):
        return str(next((entry[key] for key in ("title", "name", "label") if entry.get(key)), ""))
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
    own, {"words", "number", "unit"}, and the page's own words say the part is a share of it. Nothing is worked out from a
    sentence, and a rise, a fall or a change is never a share."""
    shape = f'{field} is what the number is a share of, in words, with its number and its unit: {{"words": "staff asked", "number": "100%", "unit": "%"}} or {{"words": "staff who used it", "number": "60", "unit": "staff"}}'
    if not isinstance(whole, dict) or set(whole) - {"words", "number", "unit"} or not all(str(whole.get(key) or "").strip() for key in ("words", "number", "unit")):
        raise Untrue(shape)
    words, unit = " ".join(str(whole["words"]).split()), str(whole["unit"]).strip()
    parts, wholes = bill_numbers.read(said), bill_numbers.read(str(whole["number"]))
    if len(parts) < 1 or parts[0].kind != "figure" or len(wholes) != 1 or wholes[0].kind != "figure":
        raise Untrue(f'{field}: "{said}" or "{whole["number"]}" cannot be read in full as an amount, so no bar can show it')
    part, out_of = parts[0], wholes[0]
    if part.sign or CHANGES.search(" ".join(str(text).split())):
        word = part.sign or CHANGES.search(" ".join(str(text).split()))[0]
        raise Untrue(f'{field}: the words say "{word}". A rise, a fall or a change is never a share of a whole, so no bar stands beside a word that can mean one. Leave {field.rpartition(".")[2]} out and the number is set large with no bar, or say the share without that word')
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


def check_figure(said, entry, field, sentence=None, alts=()):
    """(what a person compares on every figure, what is in doubt about this one).

    `said` opens with the figure as it is printed, with the words after it. Where the piece records the source's own words
    for it (`sentence`, or the source's title and facts), every part must be the same: the number, its multiplier, its
    currency, its percent or minus sign and what it counts. The same number with another part is refused."""
    address = source_entry(entry)[1] if entry is not None else ""
    routine = [f'compare this figure with the source: "{" ".join(said.split())}", from {address or "a source with no address"}']
    read = bill_numbers.read(said)
    if any(q.kind == "unread" for q in read[:1]):
        raise Untrue(f'{field}: "{read[0].said}" cannot be read in full as an amount, so nobody could check it. Write the number, its multiplier and its unit ("60 trillion", "$2.7 billion", "31%")')
    lines = on_record(entry, sentence, *alts)
    title = source_entry(entry)[0] if entry is not None else ""
    want = next((q for q in read if q.kind == "figure"), None)
    if want is None:
        plain_said = read[0].said if read else " ".join(said.split())
        if sentence and not places(plain_said, sentence):
            raise Untrue(f'{field}: the source sentence on record does not say "{plain_said}": "{sentence}"')
        return routine, [] if any(places(plain_said, line) for line in lines) else [f'the piece records no words of its source, "{title}", that say "{plain_said}": open the page and find it']
    known = [(q, line) for line in lines for q in bill_numbers.figures(line)]
    match = next(((q, line) for q, line in known if bill_numbers.same(want, q)), None)
    if match:
        lost = bill_numbers.softened(want, match[0])
        return routine, [f'the source says "{lost}" of {want.said}, and the page leaves that out: "{match[1]}"'] if lost else []
    if sentence:
        raise Untrue(f'{field}: the source sentence on record does not say {told(want)}. It is "{sentence}"')
    for q, line in known:
        if q.n == want.n or q.value == want.value:
            raise Untrue(f'{field} says {told(want)}, and its source\'s recorded entry says {told(q)} ("{line}"): print the figure as the source has it, '
                         "or record the sentence that gives this one")
    has = [told(q) for q, _ in known]
    return routine, [f'the piece records no words of its source that give {told(want)}. The source\'s entry in full is "{title}", '
                     + (f'which gives {" and ".join(dict.fromkeys(has))} instead' if has else "which gives no figure") + ". Open the page, find the figure, and record the sentence that gives it"]


def told(q):
    """A figure as a refusal says it, with what it counts."""
    return f"{q.said} {q.counts}" if q.counts and q.counts not in q.said else q.said


def exact(n):
    """A number from JSON as a Decimal that compares with a figure in words: 2.7 is 2.7."""
    return Decimal(str(n))


def loose(text, lines, field):
    """The amounts of a line that no recorded line of the piece gives. A big or money amount with a recorded number's digits
    and another multiplier or currency is refused."""
    known = [(q, line) for line in lines for q in bill_numbers.figures(line)]
    out = []
    for q in bill_numbers.read(text):
        if q.kind == "unread":
            out.append(q.said)
        if q.kind != "figure" or not q.typed and not q.power and q.n < 100 and not q.percent and not q.cur or any(bill_numbers.same(q, k) for k, _ in known):
            continue
        for k, line in known:
            if k.n == q.n and (q.power and k.power and q.power != k.power or q.cur and k.cur and q.cur != k.cur):
                raise Untrue(f'{field} says {told(q)}, and the piece\'s own record says {told(k)} ("{line}"): print the figure as it is recorded')
        out.append(told(q))
    return list(dict.fromkeys(out))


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
