"""What a record of a piece can be trusted for, and what a line of ours may say on the strength of it.

Two covers were once false on records that somebody had written out from memory: a sentence with its subject cut off, and a figure on a
page that does not give it. Every check passed, because each compares the cover with the record. So a record says how its words were
got, a line of our own test is always read whole from its file, and a cover's words are held to the headline the piece was published under."""
from datetime import date
import re

import bill_truth
from cover_facts import ROOT, own_test

WORD = re.compile(r"[^\W_]+(?:['\u2019][^\W_]+)?")
GOT = ("copied", "typed")


def got_problem(entry):
    """Why the record of how a source's words were got cannot stand, or None. A source that keeps no such record says so on its card."""
    got = entry.get("got") if isinstance(entry, dict) else None
    if got is None:
        return None
    if not isinstance(got, dict) or got.get("how") not in GOT or len(re.findall(r"[^\W\d_]", str(got.get("by") or ""))) < 3:
        return 'has a `got` that is not {"how": "copied" or "typed", "by": who read the page, "on": the day, as 2026-12-28}'
    try:
        date.fromisoformat(str(got.get("on")))
    except ValueError:
        return f'was read on "{got.get("on")}", which is not a day written as 2026-12-28'
    return None


def page_line(entry):
    """Where in a long document the words stand, as the card says it, or None for a source that is a page of its own. `page` is what the
    record gives ("12 of 58"). A document with none says so, because nobody finds one sentence in 58 pages."""
    if not isinstance(entry, dict) or own_test(entry):
        return None
    said = " ".join(str(entry.get("page") or "").split())
    if said:
        return f"page {said}"
    return "page not recorded" if entry.get("document") or re.search(r"\.pdf(?:$|[?#])", str(entry.get("url") or ""), re.I) else None


def got_line(entry):
    """(what the card says of how a source's words were got and where they stand in it, whether they were copied off the page) from its
    entry in `sources`."""
    if own_test(entry):
        return "Read from the file of our own test, line by line", True
    got, page = entry.get("got") if isinstance(entry, dict) else None, page_line(entry)
    page = f"; {page}" if page else ""
    if not got:
        return f"Nobody recorded how these words were got{page}", False
    when = date.fromisoformat(str(got["on"]))
    return f'{"Copied from the page" if got["how"] == "copied" else "Typed"} by {got["by"]}, {when.day} {when:%B %Y}{page}', got["how"] == "copied"


UNREAD = "these words may be from memory: nobody has recorded that they were copied from the page. Find them there, word for word"


def test_line(file, said):
    """The whole line of the file of our own test that holds these words, as a reader sees it, or None."""
    try:
        text = (ROOT / str(file)).read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return None
    plain = lambda words: f' {" ".join(re.findall(r"[^\W_]+", str(words).casefold()))} '
    for line in text.splitlines():
        line = re.sub(r"<[^>]+>", " ", line) if file.endswith((".html", ".htm")) else line
        if plain(said) in plain(line):
            line = re.sub(r"^\s*(?:[-*+]|\d+[.)])\s+|^\s*[|#>]+\s*|\s*\|\s*$", "", line)
            return " ".join(re.sub(r"\s*\|\s*", ", ", line.replace("**", "").replace("`", "")).split())
    return None


# Words that open a sentence with a capital and name nothing.
OPENERS = {"the", "a", "an", "all", "both", "in", "on", "at", "it", "its", "we", "our", "they", "their", "this", "that", "these", "those", "there", "no", "not", "each", "every", "one",
           "two", "three", "for", "from", "with", "when", "if", "and", "but", "so", "then", "as", "of", "to", "i", "he", "she", "you", "asked", "same", "test", "run", "runs", "result", "note"}


def dropped(line, said, page):
    """The names and limits of a line of our own test that these words leave out, and nothing else on the page says: who did it (named in
    the same sentence, before the words) and what the line is about (its label, before the first colon)."""
    spots = bill_truth.places(said, line) or []
    if not spots:
        return []
    before = line[:spots[0][0]]
    label = line.partition(": ")[0] if ": " in line[:60] else ""
    sentence = re.split(r"(?<=[.!?])\s+", before[len(label):])[-1]
    kept = {word.casefold() for word in WORD.findall(f"{said} {page}")}
    named = [word for part in (label, sentence) for word in WORD.findall(part)
             if word[0].isupper() and len(word) > 2 and not re.search(r"\d", word) and word.casefold() not in OPENERS or word.casefold() in ("only", "except", "unless")]
    return [word for word in dict.fromkeys(named) if word.casefold() not in kept]


def check_test(file, said, recorded, page):
    """The whole line of the file for a card, or Untrue for words that lose what the line is about."""
    line = test_line(file, recorded or said)
    if line is None:
        return None
    lost = dropped(line, said, page) or dropped(line, recorded, page) if recorded else dropped(line, said, page)
    if lost:
        raise bill_truth.Untrue(f'"{said}" leaves out {" and ".join(chr(34) + word + chr(34) for word in lost)}, which says who or what the line of our own test is about. The whole line is: '
                                f'"{line}". Put {"it" if len(lost) == 1 else "them"} in the words printed on this page')
    return line


FIRST = re.compile(r"(?<![^\W_])(?:I|we|our|ours|us|my|mine|me)(?![^\W_])(?!\.)", re.I)


def speaker_missing(quote, signed, by, field):
    """Why a quote cannot be printed over this line, or None: the record names who said it and the line does not, or it says "we" or "I"
    and nobody is on record. A reader takes an unnamed "we" for the outlet's, or ours, and an unnamed judgement for the outlet's own."""
    first = next((hit[0] for hit in FIRST.finditer(str(quote)) if hit[0] != "US"), None)
    if by and bill_truth.places(by, signed) or not (first or by):
        return None
    if not first:
        return f'{field} names {by}, who said this, and the line under the quote is "{signed}": put the name in it'
    return (f'the quote says "{first}", and the line under it does not name who is speaking. ' + (f'{field} names {by}, and the line is "{signed}": put the name in it'
            if by else f"Record who said it in {field}, and name them in the line under the quote"))


# A headline that stops before one of these has dropped what it is limited to: "eating the jobs / of its own humans".
LIMITING = {"of", "for", "in", "at", "from", "by", "with", "on", "to", "about", "when", "if", "that", "who", "which", "until", "unless", "after", "before", "while", "without", "against", "among", "under"}
ONLY = {"only", "some", "most", "almost", "nearly", "about", "over", "under", "up", "may", "might", "could", "reportedly", "one", "own", "just", "not", "never"}


def widened(words, title):
    """The words of the published headline that a shortened one leaves off and that limit what it claims, or None. Only a headline made
    of the published one's own words in their order is held to it: another wording is a line of ours, and stands on its card."""
    said = [word.casefold() for word in WORD.findall(words)]
    stem = lambda word: re.sub(r"['\u2019]s$", "", word)
    for sentence in re.split(r"(?<=[.!?])\s+", str(title or "")):
        whole = [word.casefold() for word in WORD.findall(sentence)]
        at, took = 0, []
        for word in said:
            at = next((n for n in range(at, len(whole)) if stem(whole[n]) == stem(word)), len(whole)) + 1
            took.append(at - 1)
        if len(said) < 2 or took[-1] >= len(whole):
            continue
        rest = whole[took[-1] + 1:]
        # "is" and "Disney" may change places when a question is made a statement, so only the words round what was kept count.
        between = [whole[n] for n in range(took[0], took[-1]) if n not in took and whole[n] in ONLY]
        if rest and rest[0] in LIMITING or between:
            return " ".join(rest) if rest and rest[0] in LIMITING else " ".join(between)
    return None


def check_title(words, title, field):
    """Refuse a shorter headline that claims more than the one the piece was published under."""
    # A question's verb comes first ("Why is Disney eating"): it is put after its subject before the two are compared.
    turned = re.sub(r"^(?:Why|How|When|Where|What)\s+(is|are|was|were|does|did|do|can|will)\s+([^\W_]+(?:['\u2019]s)?)\s", r"\2 \1 ", str(title or ""), flags=re.I)
    lost = widened(words, turned)
    if lost:
        raise bill_truth.Untrue(f'{field} is "{words}", and the published headline goes on: "{title}". Without "{lost}" it claims more than the piece does. Use the published words')


def _stems(text):
    return {re.sub(r"(?:ing|ed|es|s)$", "", word.casefold()) if len(word) > 4 else word.casefold() for word in re.findall(r"[^\W_]+", str(text)) if len(word) > 2 and word.casefold() not in OPENERS}


def sentences(text):
    """The sentences of an article kept as Markdown or as a page, in order, without its marks."""
    text = re.sub(r"<style.*?</style>|<script.*?</script>|<!--.*?-->", " ", str(text), flags=re.S | re.I)
    text = re.sub(r"!\[[^\]]*\]\([^)]*\)", " ", text)
    text = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", re.sub(r"</(?:p|li|h\d|div|td|tr)>|<br[^>]*>", "\n", text, flags=re.I))
    text = re.sub(r"<[^>]+>|^[\s>#*+-]+|\*\*|__|`", " ", text, flags=re.M)
    out = [" ".join(said.split()) for line in text.splitlines() for said in re.split(r"(?<=[.!?])[\"\u201d\u2019]?\s+(?=[\"\u201c\u2018A-Z0-9])", line)]
    return [said for said in out if len(WORD.findall(said)) > 1]


def closest(line, said):
    """The sentence of the article nearest to a line of ours, or None where none shares half of its words."""
    mine = _stems(line)
    best = max(said, key=lambda one: (len(mine & _stems(one)), -len(one)), default=None)
    return best if best and mine and len(mine & _stems(best)) >= max(1, len(mine) / 2) else None


def article(facts, base):
    """(the article's sentences, its link) from the piece's `article`: {"file": its text, "link": where it is published}, or (None, "")."""
    given = facts.get("article")
    if not isinstance(given, dict):
        return None, str(given) if isinstance(given, str) and given.startswith("https://") else ""
    named = str(given.get("file") or "")
    path = next((place / named for place in (base, ROOT) if named and place and (place / named).is_file()), None)
    if named and path is None:
        raise bill_truth.Untrue(f"article.file names {named}, which is in neither the piece's folder nor this repository")
    return sentences(path.read_text(encoding="utf-8")) if path else None, str(given.get("link") or "")


def companies(words, more=()):
    """The companies these words name: the ones people know (bill_truth.KNOWN), and the piece's own rows."""
    known = [name for name in dict.fromkeys([*bill_truth.KNOWN, *more]) if bill_truth.named_in(words, name)]
    first = lambda name: min([hit.start() for said in bill_truth._own(name) for hit in re.finditer(re.escape(said), words, re.I)] or [len(words)])
    return sorted(known, key=first)


def crossed(what, shows, said, large, more=()):
    """(whose the picture is, whose the claim is) where a page's picture or mark (`what`) shows one company and its claim is another's, or None. Untrue
    when the large words do not name the other: at feed size the picture says whose number it is."""
    pictured, claimed = companies(shows, more), companies(said, more)
    if not pictured or not claimed or set(pictured) & {claimed[0]}:
        return None
    if not bill_truth.named_in(large, claimed[0]):
        raise bill_truth.Untrue(f'the {what} is {pictured[0]}\'s, and "{said}" is about {claimed[0]}. Whoever sees the cover small reads it as {pictured[0]}\'s. Use a figure or a quote about '
                                f"{pictured[0]}, put {claimed[0]} in the large words, or change the {what}")
    return pictured[0], claimed[0]
