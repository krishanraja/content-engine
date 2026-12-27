"""The one reader of numbers for every News Bill maker: covers, slides, article figures and a cut's landing.

A figure has these parts: its sign, its number, its multiplier, its currency or percent sign, the word it counts, the
second number it stands with ("3 of 60", "1 in 5", "9 to 1") and the rate it is at ("a year", "per million input tokens").
An amount in words has a worth ("tripled" is 3 times, "half" is 1 of 2), a period has a length ("a week" is 7 days), and
`stance` says whether a figure is a rise, a fall, or what something rose or fell to. `read` finds every number in a line and
says them all. Two figures are the same only when every part is (`same`). "Nearly 60" and "60" differ too, and `softened`
says so. A number it cannot read in full is a `Figure` of kind "unread": nobody guesses what it says, and a maker refuses
to draw or compare it. Standard library only.
"""
from dataclasses import dataclass
from decimal import Decimal
from fractions import Fraction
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
# Amounts said without a number, and how many times each one is. Nothing is drawn from one.
TIMES = {word: n for n, words in {2: "twice double doubled doubles doubling twofold", 3: "thrice triple tripled triples tripling treble trebled trebles trebling threefold",
                                  4: "quadruple quadrupled quadruples quadrupling fourfold", 5: "quintuple quintupled quintuples quintupling fivefold", 6: "sixfold",
                                  8: "eightfold", 10: "tenfold", 100: "hundredfold"}.items() for word in words.split()}
PARTS = {word: n for n, words in {2: "half halves", 3: "third thirds", 4: "quarter quarters", 5: "fifth fifths", 6: "sixth sixths", 7: "seventh sevenths", 8: "eighth eighths",
                                  9: "ninth ninths", 10: "tenth tenths"}.items() for word in words.split()}
HALVED = {"halved", "halving"}
WORDED = {*TIMES, *HALVED, "half", "halves", "third", "thirds", "quarter", "quarters", "dozen", "dozens"}
HEDGES = ("no more than", "no fewer than", "no less than", "more than", "less than", "fewer than", "as many as", "as much as", "as little as", "as few as", "up to", "at least",
          "at most", "close to", "passed", "topped", "surpassed", "exceeded", "about", "around", "nearly", "almost", "roughly", "approximately", "over", "under", "above", "below", "some", "reportedly", "an estimated", "estimated")
NAMES = {3: "thousand", 6: "million", 9: "billion", 12: "trillion", 15: "quadrillion"}
# Words that count nothing: where one follows a number, the number says no unit.
PLAIN = set("""a an the this that these those it its his her their our your my of in on at by to from for with within per and or but nor as than
    is are was were be been has have had do does did will would can could may might who which what when where while if so then
    went goes go got get gets came come comes paid pay pays said says say more less fewer higher lower up down
    among amongst between across via through without within against toward towards beside below above
    out over under about around nearly almost only just not now still ever again each every all both later ago after before during since until
    """.split())
RELATIONS = {"of", "in", "more", "less", "fewer", "higher", "lower", "up", "down", "off", "faster", "slower", "cheaper", "bigger", "smaller", "larger", "above", "below"}
MEASURES = {"second": "second", "minute": "minute", "min": "minute", "mins": "minute", "hour": "hour", "hr": "hour", "hrs": "hour", "day": "day",
            "week": "week", "fortnight": "fortnight", "month": "month", "year": "year", "yr": "year", "yrs": "year", "decade": "decade", "century": "century", "times": "times", "x": "times"}
STAFF = {"staff", "staffer", "staffers", "employee", "employees", "worker", "workers"}   # one thing in three words
# How long each one is, in the one unit its kind is counted in. A month is no number of days.
LENGTH = {"second": ("seconds", 1), "minute": ("seconds", 60), "hour": ("seconds", 3600), "day": ("seconds", 86400), "week": ("seconds", 604800), "fortnight": ("seconds", 1209600),
          "month": ("months", 1), "year": ("months", 12), "decade": ("months", 120), "century": ("months", 1200)}
EVERY = {"monthly": "month", "yearly": "year", "annually": "year", "annual": "year", "weekly": "week", "daily": "day", "hourly": "hour"}
_UP = set("""rise rises rising rose risen increase increases increased increasing grow grows growing grew grown growth gain gains gained gaining jump jumps jumped jumping surge surges
    surged surging soar soars soared soaring climb climbs climbed climbing leap leaps leapt leaped spike spikes spiked hike hikes hiked boost boosts boosted swell swells swelled expand
    expands expanded expansion accelerate accelerates accelerated up higher more extra additional faster bigger larger add adds added""".split())
_DOWN = set("""fall falls falling fell fallen drop drops dropped dropping decline declines declined declining decrease decreases decreased decreasing shrink shrinks shrinking shrank shrunk
    cut cuts cutting slump slumps slumped plunge plunges plunged plunging tumble tumbles tumbled sink sinks sank slide slides slid slip slips slipped crash crashes crashed reduce reduces
    reduced reducing reduction lower lowers lowered down less fewer cheaper smaller slower off lose loses lost loss losing halve halved halving""".split())
# These say a change only right beside the number: "up 9%", "30% more". Elsewhere they are "set up" and "once more".
_BESIDE = {"off", "up", "down", "more", "less", "fewer", "extra", "additional", "higher", "lower", "faster", "slower", "bigger", "larger", "smaller", "cheaper", "added", "add", "adds"}

GOING = ("went", "go", "goes", "gone", "going", "shot", "moved", "crept", "came", "is", "was", "are", "were", "now", "rose", "climbed", "jumped", "back")

_TOKEN = re.compile(r"[^\s\u2014]+")
_DIGITS = re.compile(r"[0-9]")
_NUMBER = r"[0-9]{1,3}(?:,[0-9]{3})+(?:\.[0-9]+)?|[0-9]+(?:\.[0-9]+)?"
_CUR = r"(?:[A-Za-z]{0,2}\$|[\u00a3\u20ac\u00a5\u20b9]|(?:usd|gbp|eur|jpy|inr)(?=[0-9]))"
# One token that is a figure by itself: "$2.7bn", "40m", "31%", "60,000", "+30%", "3x".
_FIGURE = re.compile(rf"(?P<sign>[+\-\u2212\u2013])?(?P<cur>{_CUR})?(?P<n>{_NUMBER})(?P<pct>%)?(?:-?(?P<mult>[A-Za-z]+))?", re.I)
_OPEN, _CLOSE = "\"'\u2018\u2019\u201c\u201d([{<", "\"'\u2018\u2019\u201c\u201d)]}>,;:!?\u2026."


@dataclass(frozen=True)
class Figure:
    kind: str                   # figure, year, date, rank, name, worded, period or unread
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
    rated: str = ""             # the rate as it is written
    hedge: str = ""             # "nearly", "up to": the words before it that loosen it
    typed: bool = True          # in digits, not in words
    pair: tuple = ()            # ("of", 60) of "3 of 60", "3 in 60" and "3 out of 60"; ("to", 1) of "9 to 1"
    full: str = ""              # both numbers of a pair, as they are written
    base: tuple = ()            # what a share is a share of: ("search",) of "31% of searches", ("session",) of "3 of 60 sessions"
    worth: tuple = ()           # ("times", 3) of "tripled", ("share", 1/2) of "half", ("count", 12) of "a dozen"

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
    if word in STAFF:
        return "staff"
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


def _base(tokens, i):
    """The words after "of" at token i, past "the" and "all": ("technical", "hire") of "of its technical hires"."""
    if i >= len(tokens) or i and tokens[i - 1][3] or tokens[i][2].casefold() != "of":
        return ()
    i += 1
    while i < len(tokens) and tokens[i][2].casefold() in ("the", "all", "its", "our", "their", "his", "her", "these", "those", "this", "every", "a", "an", "total", "new") and not tokens[i][3]:
        i += 1
    return _unit(tokens, i)[0]


def _rate(tokens, i, money=False, shown=False):
    """("year",) of "a year", ("million", "input", "token") of "per million input tokens" and, behind money, of "for every
    million input tokens"."""
    if money and i < len(tokens) and not tokens[i - 1][3] and tokens[i][2].casefold() in EVERY:
        return (tokens[i][2],) if shown else (EVERY[tokens[i][2].casefold()],)
    if money and i + 1 < len(tokens) and not (i and tokens[i - 1][3]) and tokens[i][2].casefold() == "for" and tokens[i + 1][2].casefold() in ("a", "an", "one", "each", "every"):
        i += 1
    if i + 1 >= len(tokens) or i and tokens[i - 1][3]:
        return ()
    word, after = tokens[i][2].casefold(), tokens[i + 1][2]
    if word in ("a", "an", "each", "every", "per") and stem(after) in LENGTH:
        return (word, after) if shown else (stem(after),)
    if word != "per" and not (money and word in ("a", "an", "one", "each", "every") and after.casefold() in MULTIPLIERS) or after.casefold() == "cent":
        return ()
    out = []
    for start, end, said, stops in tokens[i + 1:i + 7]:
        if said.casefold() in PLAIN:
            break
        out.append(said if shown else stem(said))
        if stops:
            break
    return (word, *out) if shown and out else tuple(out)


OVER = re.compile(r"more|over|above|least|minimum|north|upwards?|exceed\w*|pass(?:ed|es|ing)|surpass\w*|beyond|topp\w*|past")
UNDER = re.compile(r"less|fewer|under|below|most|maximum|nearly|almost|approaching|up to|shy")


def bound(hedge):
    """Which side of a number a word beside it puts the truth on: "over" for "more than", "under" for "nearly", or ""."""
    if hedge.startswith("no "):   # "no more than" and "no fewer than"
        return "under" if "more" in hedge else "over"
    return "over" if OVER.search(hedge) else "under" if UNDER.search(hedge) else ""


def _hedge(text, start):
    before = " ".join(text[:start].casefold().split())
    if re.search(rf"(?<!\w)(?:{'|'.join(GOING)}) up to$", before):   # "went up to 9%" is where it got to
        return ""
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
            if low[i] in ("a", "an", "one", "a-half") and i and low[i - 1] in ("in", "within", "over", "after", "for", "inside", "under", "every", "just", "only", "than") and not tokens[i - 1][3] \
                    and not stops and i + 1 < len(tokens) and stem(low[i + 1]) in LENGTH and not (low[i - 1] in ("just", "only", "than") and low[i] != "one"):
                out.append(Figure("period", text[start:tokens[i + 1][1]], start, tokens[i + 1][1], n=Decimal(1), unit=(stem(low[i + 1]),), typed=False))
                i += 2
                continue
            if low[i] in ("first", "second", "third", "fourth", "this", "last", "next", "the", "each", "every", "previous") and not stops and low[i + 1:i + 2] == ["quarter"] and low[i + 2:i + 3] != ["of"]:
                out.append(Figure("date", text[start:tokens[i + 1][1]], start, tokens[i + 1][1]))   # three months of a year
                i += 2
                continue
            part = _part(low, tokens, i)
            if part:
                share, j = part
                out.append(Figure("worded", text[start:tokens[j - 1][1]], start, tokens[j - 1][1], worth=("share", share), base=_base(tokens, j)))
                i = j
                continue
            if low[i] in WORDED:
                worth = ("times", Fraction(TIMES[low[i]])) if low[i] in TIMES else ("share", Fraction(1, 2)) if low[i] in HALVED or low[i] == "half" else ("count", Fraction(12)) if low[i] == "dozen" else ()
                out.append(Figure("worded", word, start, end, worth=worth, base=_base(tokens, i + 1) if worth[:1] == ("share",) else ()))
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
            if not found and low[i] == "one" and not stops and _pair(tokens, low, i + 1, 0)[:1] == ("of",):
                found = Decimal(1), 0, i + 1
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
        slash = re.fullmatch(r"([0-9]{1,6})/([0-9]{1,6})", word)
        if slash and word not in ("24/7", "9/11") and 0 < int(slash[1]) < int(slash[2]):
            out.append(Figure("figure", slash[1], start, start + len(slash[1]), n=Decimal(slash[1]), pair=("of", Decimal(slash[2])), full=word, base=_unit(tokens, i + 1)[0]))
            i += 1
            continue
        if word in ("24/7", "9/11"):
            out.append(Figure("name", shown, start, end))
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


def _part(low, tokens, i):
    """(the share, the next token) of a fraction in words: "two thirds", "a quarter of", "one fifth". "The third quarter" is
    neither, and "half" stands alone (read)."""
    if i + 1 >= len(low) or tokens[i][3] or low[i + 1] not in PARTS:
        return None
    n, of = SPOKEN.get(low[i]), PARTS[low[i + 1]]
    if low[i] == "a" and (low[i + 1] == "half" or not tokens[i + 1][3] and low[i + 2:i + 3] == ["of"]):
        n = 1
    if not n or n >= of or n > 1 and not low[i + 1].endswith("s") and low[i + 1] != "half":
        return None
    return Fraction(n, of), i + 2


def _second(tokens, low, i):
    """(the number, its multiplier, the next token) that stands at token i, or None."""
    if i >= len(tokens):
        return None
    hit = _FIGURE.fullmatch(tokens[i][2])
    if hit and hit["n"] and not hit["sign"] and not hit["pct"] and (not hit["mult"] or hit["mult"].casefold() in MULTIPLIERS):
        n, power, j = Decimal(hit["n"].replace(",", "")), MULTIPLIERS.get((hit["mult"] or "").casefold(), 0), i + 1
    else:
        found = _spoken(low, tokens, i) or (low[i] == "one" and (Decimal(1), 0, i + 1))
        if not found:
            return None
        n, power, j = found
    if j < len(tokens) and not tokens[j - 1][3] and low[j] in MULTIPLIERS and len(low[j]) > 2:
        power, j = power + MULTIPLIERS[low[j]], j + 1
    return n, power, j


def _pair(tokens, low, j, counted):
    """("of", 60, the end) where a number at token j - 1 goes on "of 60", "in 60" or "out of 60", with `counted` words of what it
    counts between them ("40 staff of the 60"); ("to", 1, the end) for "9 to 1". () where a time or a year follows, and so on."""
    if j >= len(tokens) or tokens[j - 1][3]:
        return ()
    kind, i = "", j
    if low[j] == "in" or low[j] == "to":
        kind, i = "of" if low[j] == "in" else "to", j + 1
    else:
        i += counted if counted and j + counted < len(tokens) and not any(tokens[k][3] for k in range(j, j + counted)) else 0
        if low[i:i + 2] == ["out", "of"] or low[i:i + 1] == ["of"]:
            kind, i = "of", i + 1 + (low[i] == "out")
    if not kind:
        return ()
    while kind == "of" and i < len(tokens) and low[i] in ("the", "all", "its", "every", "their", "those", "these", "our", "his", "her", "this", "that", "total") and not tokens[i][3]:
        i += 1
    if i < len(tokens) and re.fullmatch(r"(?:19|20)[0-9]{2}(?:['\u2019]s|s)?", tokens[i][2]):
        return ()
    second = _second(tokens, low, i)
    if not second:
        return ()
    n, power, k = second
    after = stem(low[k]) if k < len(tokens) and not tokens[k - 1][3] else ""
    if low[j] == "in" and (after in LENGTH or after in ("percent", "%")):   # "60 trillion tokens in 30 days"
        return ()
    return kind, n * Decimal(10) ** power, tokens[k - 1][1], _unit(tokens, k)[0] or tuple(stem(low[m]) for m in range(j, j + counted))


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
    rate, rated = _rate(tokens, j + len(unit)), " ".join(_rate(tokens, j + len(unit), shown=True))
    if cur:   # money counts money: "$2.7B first" is not a number of firsts
        unit, rate, rated = (), _rate(tokens, j, money=True), " ".join(_rate(tokens, j, money=True, shown=True))
    if times:
        unit = ("times", *unit)
    end = tokens[j - 1][1]
    if j < len(tokens) and not pause(j) and low[j] in PARTS and not typed and n < PARTS[low[j]] and low[j].endswith("s"):
        out.append(Figure("worded", text[start:tokens[j][1]], start, tokens[j][1], worth=("share", Fraction(int(n), PARTS[low[j]]))))
        return j + 1
    pair = _pair(tokens, low, j, len(unit) if not cur and not pct and unit[:1] and unit[0] not in LENGTH else 0) if not times and unit[:1] != ("times",) else ()
    if pair and (pair[0] == "of" and not pct and pair[1] <= n * Decimal(10) ** power or pct and pair[0] == "to"):
        pair = ()   # "60 of 3" is no share
    if not unit and not cur and not pct and not pair and not times:
        unit = _base(tokens, j)   # "5,000 of its employees" counts employees
    if lone:   # "60 m" is metres to one reader and millions to another
        out.append(Figure("unread", text[start:tokens[j][1]], start, tokens[j][1]))
        return j + 1
    out.append(Figure("figure", text[start:end].strip(), start, end, n=n, power=power, cur=cur or "", percent=pct, sign=sign, unit=unit,
                      counts=tokens[j][2] if unit and not times and tokens[j][2].casefold() != "of" else unit[0] if unit and not times else "",
                      relation=relation, rate=rate, rated=rated, hedge=_hedge(text, start), typed=typed, pair=pair[:2], full=text[start:pair[2]].strip() if pair else "",
                      base=pair[3] if pair else _base(tokens, j + len(unit)) if pct else ()))
    if cur and rate and j < len(low) and rate[0] in MULTIPLIERS:   # "$2 for every million tokens" says no second amount
        while j < len(low) and low[j] not in MULTIPLIERS:
            j += 1
        return j + 1
    return j


def figures(text):
    """The amounts of a line, without its dates, years, ranks and names."""
    return [q for q in read(text) if q.kind == "figure"]


def unread(text):
    return [q for q in read(text) if q.kind == "unread"]


def worth(q):
    """What an amount comes to, however it is said: ("times", 3) of "tripled" and "3x", ("share", 1/2) of "half", "1 in 2" and
    "50%". () where it says none."""
    if q.worth:
        return q.worth
    if q.kind != "figure":
        return ()
    if q.unit[:1] == ("times",):
        return "times", Fraction(q.value)
    if q.pair and q.pair[0] == "of" and not q.percent and not q.cur:
        return "share", Fraction(q.value) / Fraction(q.pair[1])
    if q.percent and not q.sign:
        return "share", Fraction(q.value) / 100
    return ("count", Fraction(q.value)) if not q.cur and not q.sign else ()


def length(q):
    """How long a period is: ("seconds", 604800) of "7 days" and "a week". () for anything else."""
    if q.kind not in ("figure", "period") or q.cur or q.percent or not q.unit or q.unit[0] not in LENGTH:
        return ()
    kind, each = LENGTH[q.unit[0]]
    return kind, q.value * each


def same_amount(a, b):
    """The number, its multiplier, its currency and its percent sign. Not what it counts, and not which way it went: a plus or a
    minus says that as "rose" and "fell" do, so bill_truth holds it to the source's own way (stance)."""
    return a.value == b.value and a.cur == b.cur and a.percent == b.percent and not (a.sign and b.sign and a.sign != b.sign)


def same(a, b):
    """Every part. What `a` counts must be among the words `b` counts; a figure that names nothing claims nothing."""
    if "worded" in (a.kind, b.kind):
        if a.kind == b.kind and a.said.casefold() == b.said.casefold():
            return True
        return bool(worth(a)) and worth(a) == worth(b)
    if length(a) or length(b):
        return bool(length(a)) and length(a) == length(b) and set(a.rate) <= set(b.rate)
    if a.kind != b.kind:
        return False
    if a.kind in ("year", "rank"):
        return a.n == b.n
    if a.kind in ("name", "date"):
        return a.said.casefold() == b.said.casefold()
    if a.percent != b.percent and worth(a)[:1] == worth(b)[:1] == ("share",):   # "50%" and "1 in 2" are one share
        return worth(a) == worth(b)
    if not same_amount(a, b) or a.pair and a.pair != b.pair:
        return False
    if a.pair:   # "40 staff of the 60" and "40 of 60 staff" are one share: what they are of is put beside each other (bill_truth)
        return True
    if a.unit[:1] == ("times",):   # "10x cheaper" is not "10 times faster"
        return b.unit[:1] == ("times",) and (not a.unit[1:] or not b.unit[1:] or bool(set(a.unit[1:]) & set(b.unit[1:])))
    # "Per million tokens" says less than "per million input tokens", and "per million output tokens" says another thing.
    if a.rate and not set(a.rate) <= set(b.rate):
        return False
    # "9% juniors" and "falls to 9%" are one percentage: a source that names no noun beside it contradicts none.
    return not a.unit or a.percent and not b.unit or bool(set(a.unit) & set(b.unit))


def softened(a, b):
    """What `b` says of the same amount and `a` leaves out: "nearly", "a year", "of 60". "" when nothing is lost."""
    if b.kind != "figure" or a.kind != "figure":
        return ""
    lost = [b.hedge] if b.hedge and b.hedge != a.hedge else []
    if b.pair and not a.pair:
        lost.append(b.full[len(b.said):].strip() if b.full.startswith(b.said) else b.full)
    if b.rate and set(b.rate) - set(a.rate):
        lost.append(b.rated)
    return " and ".join(lost)


def stance(text, q):
    """(whether the line says this amount is a rise or a fall: "up", "down" or "", how it says so: "by", "to", "from" or ""):
    ("down", "by") of "fell 9%" and "9% fewer", ("down", "to") of "fell to 9%", ("", "") of "9% are juniors"."""
    if q.kind == "worded":
        return ("up", "by") if q.worth[:1] == ("times",) and q.said.casefold() not in ("double", "triple") else ("down", "by") if q.said.casefold() in HALVED else ("", "")
    if q.kind != "figure" or length(q):
        return "", ""
    text = str(text).replace("\u00a0", " ").replace("\u202f", " ")
    tokens = _tokens(text)
    low = [word.casefold() for _, _, word, _ in tokens]
    first = next((k for k, row in enumerate(tokens) if row[0] >= q.at), None)
    if first is None:
        return "", ""
    last = max(k for k, row in enumerate(tokens) if row[1] <= max(q.end, tokens[first][1]))
    way = lambda word: "up" if word in _UP else "down" if word in _DOWN else ""
    if q.sign:
        return ("up" if q.sign == "+" else "down"), "by"
    # What stands before it: "to 9%", "from 31%", past the words that only loosen it.
    k = first - 1
    if k >= 0 and low[k] in ("usd", "gbp", "eur"):
        k -= 1
    while k >= 0 and not tokens[k][3] and low[k] in ("just", "only", "about", "around", "nearly", "almost", "roughly", "some", "over", "under", "a", "an", "the", "than", "more", "less", "fewer", "another", "estimated") \
            and (low[k] not in ("more", "less", "fewer", "over", "under") or low[k + 1] == "than" or low[k] in ("over", "under")):
        k -= 1
    if k > 0 and low[k] == "to" and low[k - 1] == "up":   # "up to 9%" loosens it, and "went up to 9%" is where it got to
        return ("up", "to") if k > 1 and low[k - 2] in GOING and not tokens[k - 2][3] else ("", "")
    role = low[k] if k >= 0 and not tokens[k][3] and low[k] in ("to", "from", "by") else ""
    if role:
        k -= 1
    found = ""
    for step in range(7):
        if k < 0 or tokens[k][3] or low[k] in ("and", "but", "while", "whereas", "or"):
            break
        if way(low[k]) and (low[k] not in _BESIDE or step == 0 and (role or q.percent or q.cur or q.unit[:1] == ("times",))) and not (low[k] in ("up", "down") and low[k + 1:k + 2] == ["to"] and role != "to"):
            found = way(low[k])
            break
        if any(letter.isdigit() for letter in low[k]) and not (role == "to" and k and low[k - 1] == "from"):
            break
        k -= 1
    if not found:   # A label opens on the change it names: "Rise in monthly sales, among sales staff" over "7%".
        opens = first
        while opens and not any(letter.isdigit() for letter in low[opens - 1]) and not any(letter in ".!?;:" for letter in text[tokens[opens - 1][1]:tokens[opens][0]]):
            opens -= 1
        if way(low[opens]) and low[opens] not in _BESIDE and low[opens + 1:opens + 2] == ["in"] and opens + 1 < first:
            found = way(low[opens])
    if not found and not role:
        for step, k in enumerate(range(last + 1, min(last + 4, len(tokens)))):
            if tokens[k - 1][3] or low[k] in ("of", "in", "and", "but", "while", "or", "to", "from", "who", "that", "which") or any(letter.isdigit() for letter in low[k]):
                break
            if way(low[k]) and not (low[k] in _BESIDE and step):
                found = way(low[k])
                break
    number = lambda k: 0 <= k < len(tokens) and not tokens[min(k, first - 1) if k < first else k - 1][3] and bool(re.match(r"[^\w\s]?\d", low[k]))
    if not found and low[last + 1:last + 2] == ["to"] and (role == "from" or not role and q.percent and number(last + 2)):   # "9% to 31%"
        return "", "from"
    if not found and role == "to" and q.percent and number(first - 2):
        return "", "to"
    if role == "to" and not found:
        return "", "to" if first > 2 and "from" in low[max(0, first - 6):first] else ""
    return (found, role or "by") if found else ("", "")


def plain(n):
    """A Decimal as people write it: 60, 2.7, 60,000."""
    return f"{n:,f}".rstrip("0").rstrip(".") if n != n.to_integral_value() else f"{n:,.0f}"
