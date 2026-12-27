"""The one reader of numbers for every News Bill maker: covers, slides, article figures and a cut's landing.

A figure has these parts: its sign, its number, its multiplier, its currency or percent sign, the word it counts, and the
rate it is at ("a year", "per million tokens"). `read` finds every number in a line and says them all. Two figures are the
same only when every part is (`same`). "Nearly 60" and "60" differ too, and `softened` says so. A number
it cannot read in full is a `Figure` of kind "unread": nobody guesses what it says, and a maker refuses to draw or
compare it. Standard library only.
"""
from dataclasses import dataclass
from decimal import Decimal
import re

MULTIPLIERS = {"hundred": 2, "thousand": 3, "million": 6, "billion": 9, "trillion": 12, "quadrillion": 15,
               "k": 3, "m": 6, "mn": 6, "mln": 6, "bn": 9, "tn": 12, "trn": 12}
# One letter that is a multiplier only behind a currency sign: "$60b" is billions, and "60b" could be anything.
WITH_CURRENCY = {"b": 9, "t": 12}
SPOKEN = {name: n for n, name in enumerate(
    "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split())}
SPOKEN.update({name: 10 * n for n, name in enumerate("twenty thirty forty fifty sixty seventy eighty ninety".split(), 2)})
SIGNS = {"$": "$", "us$": "$", "a$": "A$", "c$": "C$", "hk$": "HK$", "nz$": "NZ$", "s$": "S$", "\u00a3": "\u00a3", "\u20ac": "\u20ac", "\u00a5": "\u00a5",
         "\u20b9": "\u20b9", "usd": "$", "gbp": "\u00a3", "eur": "\u20ac", "jpy": "\u00a5", "inr": "\u20b9"}
MONEY = {"dollar": "$", "dollars": "$", "pound": "\u00a3", "pounds": "\u00a3", "euro": "\u20ac", "euros": "\u20ac", "yen": "\u00a5", "rupee": "\u20b9", "rupees": "\u20b9",
         "usd": "$", "gbp": "\u00a3", "eur": "\u20ac"}
MONTHS = r"(?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|june?|july?|aug(?:ust)?|sept?(?:ember)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)\b"
# Bigger or looser than anything a maker prints: a number beside one is not read.
BEYOND = {"quintillion", "sextillion", "septillion", "zillion", "gazillion", "dozen", "crore", "crores", "lakh", "lakhs", "score", "gross"}
# Amounts said without a number. Nothing is drawn from one, and a landing may say one only as he says it.
WORDED = set("dozen dozens half halves halved third thirds quarter quarters twice double doubled doubles triple tripled quadruple quadrupled quadrupling tenfold".split())
HEDGES = ("no more than", "no fewer than", "no less than", "more than", "less than", "fewer than", "as many as", "as much as", "as little as", "as few as", "up to", "at least",
          "at most", "close to", "about", "around", "nearly", "almost", "roughly", "approximately", "over", "under", "above", "below", "some", "reportedly", "an estimated", "estimated")
NAMES = {3: "thousand", 6: "million", 9: "billion", 12: "trillion", 15: "quadrillion"}
# Words that count nothing: where one follows a number, the number says no unit.
PLAIN = set("""a an the this that these those it its his her their our your my of in on at by to from for with within per and or but nor as than
    is are was were be been has have had do does did will would can could may might who which what when where while if so then
    went goes go got get gets came come comes paid pay pays said says say more less fewer higher lower up down
    out over under about around nearly almost only just not now still ever again each every all both later ago after before during since until
    """.split())
RELATIONS = {"of", "in", "more", "less", "fewer", "higher", "lower", "up", "down", "off", "faster", "slower", "cheaper", "bigger", "smaller", "larger", "above", "below"}
MEASURES = {"second": "second", "minute": "minute", "min": "minute", "mins": "minute", "hour": "hour", "hr": "hour", "hrs": "hour", "day": "day",
            "week": "week", "month": "month", "year": "year", "yr": "year", "yrs": "year", "decade": "decade", "times": "times", "x": "times"}

_TOKEN = re.compile(r"[^\s\u2014]+")
_DIGITS = re.compile(r"[0-9]")
_NUMBER = r"[0-9]{1,3}(?:,[0-9]{3})+(?:\.[0-9]+)?|[0-9]+(?:\.[0-9]+)?"
_CUR = r"(?:[A-Za-z]{0,2}\$|[\u00a3\u20ac\u00a5\u20b9]|(?:usd|gbp|eur|jpy|inr)(?=[0-9]))"
# One token that is a figure by itself: "$2.7bn", "40m", "31%", "60,000", "+30%", "3x".
_FIGURE = re.compile(rf"(?P<sign>[+\-\u2212\u2013])?(?P<cur>{_CUR})?(?P<n>{_NUMBER})(?P<pct>%)?(?:-?(?P<mult>[A-Za-z]+))?", re.I)
_OPEN, _CLOSE = "\"'\u2018\u2019\u201c\u201d([{<", "\"'\u2018\u2019\u201c\u201d)]}>,;:!?\u2026."


@dataclass(frozen=True)
class Figure:
    kind: str                   # figure, year, date, rank, name, worded or unread
    said: str                   # the words it was read from
    at: int
    end: int
    n: Decimal | None = None    # the number as it is written, before its multiplier
    power: int = 0              # the multiplier, as a power of ten
    cur: str = ""
    percent: bool = False
    sign: str = ""
    unit: tuple = ()            # the words after it that say what it counts, up to three, as they are compared
    counts: str = ""            # the first of those words as it is written
    relation: str = ""          # "of", "more", "less": what a percentage says of the thing after it
    rate: tuple = ()            # "a year", "per million tokens": what one of them is for
    hedge: str = ""             # "nearly", "up to": the words before it that loosen it
    typed: bool = True          # in digits, not in words

    @property
    def value(self):
        return self.n * Decimal(10) ** self.power

    @property
    def magnitude(self):
        return NAMES.get(self.power, "")


def stem(word):
    word = re.sub(r"['\u2019]s$", "", word.casefold())
    if word in MEASURES or word.rstrip("s") in MEASURES:
        return MEASURES.get(word) or MEASURES[word.rstrip("s")]
    if word.endswith("ies") and len(word) > 4:
        return word[:-3] + "y"
    return word[:-1] if word.endswith("s") and not word.endswith("ss") and len(word) > 3 else word


def _tokens(text):
    """[(start, end, the bare word, whether a pause follows it)], without the punctuation round each word. A hyphen joins
    a spoken number ("sixty-five") or a number and its word ("60-trillion"), and parts those."""
    out = []
    for hit in _TOKEN.finditer(text):
        start, end = hit.span()
        while start < end and text[start] in _OPEN:
            start += 1
        while end > start and text[end - 1] in _CLOSE:
            end -= 1
        if start == end:
            continue
        word, ends = text[start:end], any(letter in ",;:!?.)\u2026" for letter in text[end:hit.end()])
        pieces = word.split("-")
        if len(pieces) > 1 and all(pieces) and (all(piece.casefold() in SPOKEN or piece.casefold() in MULTIPLIERS for piece in pieces)
                                                or _FIGURE.fullmatch(pieces[0]) and all(piece.isalpha() for piece in pieces[1:])):
            at = start
            for piece in pieces:
                out.append((at, at + len(piece), piece, ends and piece is pieces[-1]))
                at += len(piece) + 1
        else:
            out.append((start, end, word, ends))
    return out


def _unit(tokens, i):
    """(the words that say what is counted, the relation word) after token i - 1."""
    unit, relation = [], ""
    if i < len(tokens) and not (i and tokens[i - 1][3]) and tokens[i][2].casefold() in RELATIONS:
        relation = tokens[i][2].casefold()
    while i < len(tokens) and len(unit) < 3 and not (i and tokens[i - 1][3]):
        word = tokens[i][2]
        if word.casefold() in PLAIN or not re.fullmatch(r"[^\W\d_]+(?:['\u2019&.-][^\W\d_]+)*", word):
            break
        unit.append(stem(word))
        i += 1
    return tuple(unit), relation


def _rate(tokens, i):
    """("year",) of "a year", ("million", "input", "token") of "per million input tokens"."""
    if i + 1 >= len(tokens) or i and tokens[i - 1][3]:
        return ()
    word, after = tokens[i][2].casefold(), tokens[i + 1][2]
    if word in ("a", "an", "each", "every", "per") and stem(after) in set(MEASURES.values()):
        return (stem(after),)
    if word != "per" or after.casefold() == "cent":
        return ()
    out = []
    for start, end, said, stops in tokens[i + 1:i + 4]:
        if said.casefold() in PLAIN:
            break
        out.append(stem(said))
        if stops:
            break
    return tuple(out)


def _hedge(text, start):
    before = " ".join(text[:start].casefold().split())
    return next((words for words in HEDGES if re.search(rf"(?<![\w])(?:{words})$", before)), "")


def read(text):
    """Every number of a line, in order. A number in words counts when it is read out in full ("two point seven billion",
    "a thousand"); a bare "one" is a pronoun and is left out."""
    text = str(text).replace("\u00a0", " ").replace("\u202f", " ")
    tokens, out, i = _tokens(text), [], 0
    low = [word.casefold() for _, _, word, _ in tokens]
    while i < len(tokens):
        start, end, word, stops = tokens[i]
        shown = word
        has = any(letter.isnumeric() for letter in word)
        if not has:
            if low[i] in WORDED:
                out.append(Figure("worded", word, start, end))
                i += 1
                continue
            # "Twenty twenty-four" is a year. "Twenty four" is a number.
            tail = [SPOKEN.get(one, 0) for one in low[i + 1:i + 3]] + [0, 0]
            if low[i] in ("nineteen", "twenty") and not stops and tail[0] >= 10:
                pair = tail[0] >= 20 and 0 < tail[1] < 10 and not tokens[i + 1][3]
                out.append(Figure("year", text[start:tokens[i + 1 + pair][1]], start, tokens[i + 1 + pair][1],
                                  n=Decimal((1900 if low[i] == "nineteen" else 2000) + tail[0] + tail[1] * pair), unit=_unit(tokens, i + 2 + pair)[0], typed=False))
                i += 2 + pair
                continue
            found = _spoken(low, tokens, i)
            if not found:
                i += 1
                continue
            n, power, j = found
            i = _finish(text, tokens, low, out, start, j, n, power, "", "", False, typed=False)
            continue
        if any(letter.isnumeric() and letter not in "0123456789" for letter in word):
            out.append(Figure("unread", shown, start, end))
            i += 1
            continue
        # A day and its month, a year, a rank, and a name that holds a number are none of them amounts.
        bare = re.sub(r"(?<=[0-9])(?:st|nd|rd|th)$", "", word, flags=re.I)
        if re.fullmatch(r"[0-3]?[0-9]", bare) and i + 1 < len(tokens) and re.fullmatch(MONTHS, low[i + 1]) and not stops:
            j = i + 2
            if j < len(tokens) and re.fullmatch(r"(?:19|20)[0-9]{2}", low[j]):
                j += 1
            out.append(Figure("date", text[start:tokens[j - 1][1]], start, tokens[j - 1][1]))
            i = j
            continue
        if re.fullmatch(r"[0-3]?[0-9]", bare) and i and re.fullmatch(MONTHS, low[i - 1]) and low[i - 1] != "may":
            out.append(Figure("date", shown, start, end))
            i += 1
            continue
        if re.fullmatch(r"(?:19|20)[0-9]{2}-[01]?[0-9]-[0-3]?[0-9]", word):
            out.append(Figure("date", shown, start, end))
            i += 1
            continue
        if bare != word and bare.isdigit() or i and low[i - 1] in ("no", "number") and word.isdigit() and (low[i - 1] == "number" or text[tokens[i - 1][1]:start].strip() == "."):
            out.append(Figure("rank", shown, start, end, n=Decimal(bare)))
            i += 1
            continue
        if re.fullmatch(r"(?:19|20)[0-9]{2}(?:s)?", word) and not (i + 1 < len(tokens) and not stops and (low[i + 1] in MULTIPLIERS or low[i + 1] in MONEY)):
            out.append(Figure("year", shown, start, end, n=Decimal(word[:4]), unit=_unit(tokens, i + 1)[0]))
            i += 1
            continue
        if re.match(r"[A-Za-z]", word) and not re.match(rf"{_CUR}[0-9]", word, re.I):
            out.append(Figure("name", shown, start, end))   # GPT-4, v6, Q3, H100
            i += 1
            continue
        hit = _FIGURE.fullmatch(word)
        mult, cur, pct = "", "", False
        if hit:
            mult, cur, pct = (hit["mult"] or "").casefold(), (hit["cur"] or "").casefold(), bool(hit["pct"])
        code = i and low[i - 1] in ("usd", "gbp", "eur", "jpy", "inr") and not cur
        cur = SIGNS.get(low[i - 1]) if code else SIGNS.get(cur, "" if not cur else None)
        sign = {"+": "+"}.get(hit["sign"], "-" if hit["sign"] else "") if hit else ""
        powers = {**MULTIPLIERS, **WITH_CURRENCY} if cur else MULTIPLIERS
        times = mult == "x"
        if not hit or cur is None or mult and not times and mult not in powers or pct and mult or not stops and i + 1 < len(tokens) and re.fullmatch(r"[0-9]{3}(?:[.,][0-9]+)?", low[i + 1]) \
                and re.fullmatch(r"[^0-9]*[0-9]{1,3}", word) and text[end:tokens[i + 1][0]] == " " or text[end:end + 1] == "+" \
                or start and text[start - 1] in "~<>\u2248\u2264\u2265":
            out.append(Figure("unread", text[max(0, start - (start > 0 and not text[start - 1].isspace())):end + (text[end:end + 1] == "+")], start, end))
            i += 1
            continue
        # "3 to 5 million": the first number leaves its multiplier to the second, so on its own it would be read wrong.
        if not mult and not pct and not stops and i + 3 < len(tokens) and low[i + 1] in ("to", "or", "and") and _FIGURE.fullmatch(tokens[i + 2][2]) and low[i + 3] in MULTIPLIERS and not tokens[i + 2][3]:
            out.append(Figure("unread", text[start:tokens[i + 3][1]], start, tokens[i + 3][1]))
            i += 4
            continue
        sign = sign or "-" * (i > 0 and low[i - 1] == "minus")
        i = _finish(text, tokens, low, out, tokens[i - 1][0] if code else start, i + 1, Decimal(hit["n"].replace(",", "")), 0 if times else powers.get(mult, 0), cur, sign, pct, times=times)
    return out


def _spoken(low, tokens, i):
    """(number, power, the next token) of a number in words, or None."""
    whole, j, n = None, i, Decimal(0)
    if low[i] in ("a", "an") and i + 1 < len(low) and low[i + 1] in ("hundred", "thousand", "million", "billion", "trillion", "quadrillion"):
        n, j, whole = Decimal(1), i + 1, True
    elif low[i] == "half" and low[i + 1:i + 2] == ["a"] and low[i + 2:i + 3] and low[i + 2] in ("million", "billion", "trillion"):
        return Decimal("0.5"), MULTIPLIERS[low[i + 2]], i + 3
    else:
        run = []
        while j < len(low) and low[j] in SPOKEN and not (run and (run[-1] < 20 or SPOKEN[low[j]] >= 10)):
            run.append(SPOKEN[low[j]])
            j += 1
            if tokens[j - 1][3]:
                break
        if not run:
            return None
        n, whole = Decimal(sum(run)), True
    if j < len(low) and low[j] == "point" and j + 1 < len(low) and low[j + 1] in SPOKEN and SPOKEN[low[j + 1]] < 10:
        digits, j = "", j + 1
        while j < len(low) and low[j] in SPOKEN and SPOKEN[low[j]] < 10:
            digits += str(SPOKEN[low[j]])
            j += 1
        n = n + Decimal("0." + digits)
    if j < len(low) and low[j] == "hundred" and n < 100 and not tokens[j - 1][3]:
        n, j = n * 100, j + 1
        k = j + 1 if j < len(low) and low[j] == "and" else j
        more = []
        while k < len(low) and low[k] in SPOKEN and not (more and (more[-1] < 20 or SPOKEN[low[k]] >= 10)):
            more.append(SPOKEN[low[k]])
            k += 1
        if more:
            n, j = n + sum(more), k
    power = 0
    if low[i] == "one" and j == i + 1 and not (j < len(low) and (low[j] in MULTIPLIERS and len(low[j]) > 2 or low[j] in ("percent", "per"))):
        return None
    return n, power, j


def _finish(text, tokens, low, out, start, j, n, power, cur, sign, pct, typed=True, times=False):
    """Read on past the number itself: its multipliers, its percent, its money, and the words it counts."""
    pause = lambda k: tokens[k - 1][3]
    while j < len(tokens) and not pause(j) and not pct and not times and low[j] in MULTIPLIERS and (len(low[j]) > 2 or low[j] in ("bn", "mn", "tn")):
        power += MULTIPLIERS[low[j]]
        j += 1
    lone = j < len(tokens) and not pause(j) and typed and not pct and low[j] in ("k", "m", "b", "t")
    if j < len(tokens) and not pause(j) and not pct and low[j] in ("percent", "%"):
        pct, j = True, j + 1
    elif j + 1 < len(tokens) and not pause(j) and low[j] == "per" and low[j + 1] == "cent":
        pct, j = True, j + 2
    more = low[j] if j < len(tokens) and not pause(j) else ""
    if more in BEYOND or re.match(r"(?:hundred|thousand|[mb]illion|trillion|quadrillion)s?(?![a-z])", more) and not pct:
        out.append(Figure("unread", text[start:tokens[j][1]] + ("+" if text[tokens[j][1]:tokens[j][1] + 1] == "+" else ""), start, tokens[j][1]))
        return j + 1
    # "Sixty five thousand two hundred" goes on: a second number straight after the first is read by nobody here.
    if not typed and j < len(tokens) and not pause(j) and low[j] in SPOKEN and low[j] != "one" and power:
        out.append(Figure("unread", text[start:tokens[j][1]], start, tokens[j][1]))
        return j + 1
    if not cur and not pct and j < len(tokens) and not pause(j) and low[j] in MONEY and not lone:
        cur, j = MONEY[low[j]], j + 1
    unit, relation = _unit(tokens, j)
    rate = _rate(tokens, j + len(unit))
    if cur:   # money counts money: "$2.7B first" is not a number of firsts
        unit, rate = (), _rate(tokens, j)
    if times:
        unit = ("times", *unit)
    end = tokens[j - 1][1]
    if lone:   # "60 m" is metres to one reader and millions to another
        out.append(Figure("unread", text[start:tokens[j][1]], start, tokens[j][1]))
        return j + 1
    out.append(Figure("figure", text[start:end].strip(), start, end, n=n, power=power, cur=cur or "", percent=pct, sign=sign, unit=unit,
                      counts=tokens[j][2] if unit and not times else "",
                      relation=relation, rate=rate, hedge=_hedge(text, start), typed=typed))
    return j


def figures(text):
    """The amounts of a line, without its dates, years, ranks and names."""
    return [q for q in read(text) if q.kind == "figure"]


def unread(text):
    return [q for q in read(text) if q.kind == "unread"]


def same_amount(a, b):
    """The number, its multiplier, its currency, its percent sign and its sign. Not what it counts."""
    return a.value == b.value and a.cur == b.cur and a.percent == b.percent and a.sign == b.sign


def same(a, b):
    """Every part. What `a` counts must be among the words `b` counts; a figure that names nothing claims nothing."""
    if not same_amount(a, b):
        return False
    if a.percent and a.relation and b.relation and a.relation != b.relation:
        return False
    if a.rate and a.rate[:1] != b.rate[:1]:
        return False
    # "9% juniors" and "falls to 9%" are one percentage: a source that names no noun beside it contradicts none.
    return not a.unit or a.percent and not b.unit or bool(set(a.unit) & set(b.unit))


def softened(a, b):
    """What `b` says of the same amount and `a` leaves out: "nearly", "a year". "" when nothing is lost."""
    lost = [b.hedge] if b.hedge and b.hedge != a.hedge else []
    return " and ".join(lost + (["per " + " ".join(b.rate)] if b.rate and not a.rate else []))


def plain(n):
    """A Decimal as people write it: 60, 2.7, 60,000."""
    return f"{n:,f}".rstrip("0").rstrip(".") if n != n.to_integral_value() else f"{n:,.0f}"
