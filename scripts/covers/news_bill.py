"""Fill the News Bill cover layouts (docs/ve/cards/library/NEWS-BILL.md). Only the templates supply markup.

The look is every new piece's (config/look.json, scripts/look.py). It draws the same facts as v5 under the same output names,
checked by the same gates. What differs from layout.py:

- A headline is an Anton bill: capitals, each line scaled until its ink fills the measure (templates/news-bill/
  bill-fit.js). The words and their line breaks come from cover-facts; a sentence is broken where it pauses. A line
  too short for the measure takes a companion in the same band: the figure's caption or the company's mark.
- Every other line is Epunda Slab, upright. Emphasis is weight, never a slant or a colour.
- Evidence is the source's own words set in type with a solid block behind the key clause, never a screenshot. A
  piece without quotable source words has no evidence or receipt cover in this look (cover_facts.source_quote).
- The Substack cover is a page of two sheets, at a size of its own, and so is every cover of a piece with no picture that names a company
  whose mark is on file (bill_sheets.py).
- A YouTube cover is one of three pages (wide_layouts). The picture page, whenever the piece has a picture: a photograph runs the full
  width and is half of the cover or more, and an object cut out of its photograph, or a photograph under words too long for that,
  stands the full height of the cover beside them. The quote page: the source's words across the cover over the headline, where
  they fill it. The headline page: the headline alone, as large as the cover takes it. The page is picked by what fills it.
- The mark is the locked one-line mark exactly as it is, cream and mint, at the left margin and always on ink. Every
  other word on a colour block is ink. A Substack cover carries none (his ruling of 3 Dec 2026).
- A photograph says who took it and under what licence, or that it was made for the piece (cover_facts.still_credit).
- The portrait family is not drawn here. A cover with Krish's face is v5, drawn beside this set (his_face.py), until he approves a picture of one.
"""
import base64
from datetime import date
from functools import lru_cache
import hashlib
from html import escape
import json
import math
import mimetypes
from pathlib import Path
import re
from string import Template
import sys

from PIL import Image, ImageFont

import bill_cards
import bill_letters
import bill_picture
import bill_printed
import bill_records
import bill_sheets
import bill_truth
from bill_picture import cut_out
from cover_outputs import outputs
from cover_facts import (SERIES, WIDE_QUOTE, Wrong, coloured, compare_line, lines, logo_path, names_company, own_test, own_test_problem, picture_terms, source_entry, unnamed_in, source_mismatch,
                         source_quote, stand_in, still_credit, still_entry)

ROOT = Path(__file__).resolve().parents[2]
TEMPLATES = Path(__file__).with_name("templates") / "news-bill"
FONTS = ROOT / "assets/fonts/makeyourmindup"
INK = "#0C1512"
MAGNITUDE = re.compile(r"\d (?:thousand|million|billion|trillion)$", re.I)
OUTPUTS = outputs("news-bill")
FAMILIES = ("evidence", "number", "object", "receipt", "figure")
WIDE = ("youtube", "substack")
LAYOUTS = {"object": ("full", "side", "headline"), "number": ("full", "side"), "evidence": ("quote", "headline")}
# The room round an object cut out of its photograph, in px of its box: top, right, bottom, left, and where it stands.
# On YouTube's side layout it stands on the strip of ink, over its edge. On a tall
# cover it fills the whole height under the words, and a profile grid's 3:4 crop keeps the upper three quarters of it. On the first
# slide it stands on the strip of ink.
CUT_IN = {("side", "youtube"): ("28,34,28,34", ""), ("full", "youtube"): ("18,44,0,44", ""),
          (None, "vertical"): ("30,60,76,60", ""),
          (None, "carousel"): ("36,60,0,60", ""), ("side", "carousel"): ("36,34,0,34", "")}
# The same for the subject of a photograph, which fills the box. On a tall cover it is whole inside the 3:4 crop.
SEEN_IN = {(None, "vertical"): "0,0,262,0"}
# What an object stands on where the page has room under it: the ink strip of a YouTube thumbnail, and on a tall cover a floor of the
# series colour. The floor's edge is at the object's own foot, so no line runs behind it in mid air.
SHELF = {"youtube": '<div class="abs onink" style="left:0;right:0;bottom:0;height:96px"></div>',
         "vertical": '<div class="abs" style="left:0;right:0;bottom:0;height:128px;background:var(--series)"></div>'}
# The strip of paper a photograph's page prints the series and its day on: where it stands, and the width of its words.
SOURCE_STRIP = {("full", "youtube"): ("flex:1 1 0;padding:0 44px", "width:620px"),
                ("side", "youtube"): ("position:absolute;left:640px;right:0;bottom:0;height:96px;padding:0 40px", "width:396px")}
INSIDE_LEAST = 96   # px: the least capitals of a carousel's inside headlines, which are set under the first slide's (bill_carousel.inside_cap)
UPRIGHT = 1.25   # an object wider than this for its height is small in a column, and large across the cover
SLIM = .6   # one narrower than this is lost alone in a wide strip: it only ever stands beside the words, as tall as the page
# The figure of the side layout: the tallest capitals of one line, the room of a figure in two, and the words' largest size.
SIDE_FIGURE = {"youtube": (330, 420, 84)}


@lru_cache(maxsize=1)
def stylesheet():
    css = (TEMPLATES / "bill.css").read_text(encoding="utf-8")
    for font in FONTS.glob("*.ttf"):
        token = "$fonts/" + font.name
        if token in css:
            css = css.replace(token, "data:font/ttf;base64," + base64.b64encode(font.read_bytes()).decode("ascii"))
    if "$fonts/" in css:
        raise ValueError("A News Bill face is missing from assets/fonts/makeyourmindup.")
    return css


def wordmark():
    """The locked one-line mark exactly as it is, cream and mint. It always stands on ink, never on a series colour."""
    svg = (ROOT / "assets/brand/makeyourmindup/v5/oneline.svg").read_text(encoding="utf-8")
    return svg.replace("<svg ", '<svg class="wm" ', 1)


def typeset(text):
    """The piece's words with printer's quotes and apostrophes, and a space that never breaks inside "No. 1". No other
    character changes."""
    text = re.sub(r"\b(No\.) (?=\d)", "\\1\u00a0", text)
    text = re.sub(r"(^|[\s(\[\u2014\u2013/])\"", "\\1\u201c", text).replace('"', "\u201d")
    return re.sub(r"(^|[\s(\[\u201c])'(?!\d\ds?\b)", "\\1\u2018", text).replace("'", "\u2019")


def full_capital(rows, measure):
    """How tall the capitals of a one-line bill stand once its ink fills `measure`."""
    face = ImageFont.truetype(str(FONTS / "Anton-Regular.ttf"), 400)
    left, _, right, _ = face.getbbox(" ".join(rows).upper())
    _, top, _, bottom = face.getbbox("H")
    return math.ceil(measure / (right - left) * (bottom - top))


def bill(rows):
    return "".join(f'<span class="ln">{escape(typeset(row))}</span>' for row in rows)


def data_uri(path):
    kind = mimetypes.guess_type(path.name)[0] or "application/octet-stream"
    return f"data:{kind};base64," + base64.b64encode(path.read_bytes()).decode("ascii")


def image_uri(path):
    return escape(Path(path).resolve(strict=True).as_uri())


def one_ink(path):
    """The logo file itself, once it may be drawn in one ink. A registered full-colour file whose company has a registered
    one-colour file is refused with that file's name; bill-fit.js looks inside every other one (lostInside)."""
    marks = json.loads((ROOT / "config/logo-registry.json").read_text(encoding="utf-8"))["marks"]
    sha = hashlib.sha256(Path(path).read_bytes()).hexdigest()
    entry = next((row for row in marks if row["sha256"] == sha), None)
    if entry and entry["variant"] == "full_colour":
        plain = next((row["file"] for row in marks if row["company"] == entry["company"] and row["variant"] == "one_colour"), None)
        if plain:
            raise ValueError(f"{Path(path).name} is {entry['company']}'s full-colour logo, and this look draws a mark in one ink. "
                             f"Use {entry['company']}'s one-colour file: {plain}.")
    return path


def wide_layouts(facts, family, still=None):
    """The layouts a wide cover of this family may take, the first choice first. The next is drawn only when the one before
    it is refused, too busy at 160 px, or leaves its page empty. `image_led.wide_layout` names one.

    A wide cover is one of three pages. The picture page (full, side) is drawn whenever the piece has a picture. Without one,
    the quote stands across the page over its headline, but only where its lines fill the page (make_covers.bill_page). Where they
    do not, the marks of the companies the piece names stand beside the headline (bill_sheets.py), and with none of those it stands alone,
    as large as the page takes it. The Substack cover is always one of bill_sheets' pages."""
    asked = facts.get("image_led", {}).get("wide_layout")
    if asked == "marks":
        return (asked,)
    if asked:
        if asked not in LAYOUTS[family]:
            raise ValueError(f"image_led.wide_layout is {asked!r} and the {family} cover has {' and '.join(LAYOUTS[family])}.")
        return (asked,)
    if family == "evidence":
        return LAYOUTS[family]
    if still is None:
        return LAYOUTS[family][2:] or LAYOUTS[family]
    first, other, *rest = LAYOUTS[family]
    shape = object_shape(still)
    if shape and shape < SLIM:
        return (other, *rest)
    return (first, other, *rest) if not shape or shape > UPRIGHT else (other, first, *rest)


def object_shape(still):
    """How wide an object cut out of its photograph is for its height, or None for a photograph."""
    box = still and cut_out(still)
    return (box[2] - box[0]) / (box[3] - box[1]) if box else None


def pages(facts, base, fmt, family, still):
    """[(layout, picture)]: the pages this cover may take, the first choice first. A photograph that cannot fill its box with its
    subject whole gives way to the object cut out of it, where the piece records one."""
    if fmt == "substack" or family == "marks":
        shown, _ = bill_sheets.pages(facts, base, fmt, bill_sheets.words_of(facts, fmt), still)
        return shown + [("headline", None)] * (fmt == "substack")

    def of(picture):
        if fmt in WIDE:
            return wide_layouts(facts, family, picture)
        if fmt == "carousel":
            return first_slide_layouts(facts, base, family, picture)
        return (None,)
    cut = cut_of(facts, base, still, fmt)
    each = [(name, picture) for picture in ((still, cut) if cut else (still,)) for name in of(picture)]
    # The headline alone is the last page of all, once, and it shows no picture. Before it, where the piece has no picture, stand the marks.
    alone = any(name == "headline" for name, _ in each)
    marks = bill_sheets.pages(facts, base, fmt, bill_sheets.words_of(facts, fmt))[0] if alone and still is None and not facts.get("image_led", {}).get("wide_layout") else []
    return [row for row in each if row[0] != "headline"] + marks + [("headline", None)] * alone


def first_slide_layouts(facts, base, family, still):
    """The layouts a carousel's first slide may take. Under a quote an upright subject is small in a band as wide as the page and
    large in a column beside the words: that is drawn first, and the band only where it is refused. A roundup's and a how-to's
    first slide opens on its picture, so its slides after it do not look the same (photo_first)."""
    if family != "receipt" or still is None or photo_first(facts):
        return (None,)
    x, y, w, h = bill_picture.subject(still, picture_record(facts, base, still, "carousel"))
    with Image.open(still) as image:
        return ("side", None) if w * image.width <= UPRIGHT * h * image.height else (None, "side")


PARTED = re.compile(r"(?:^|\s)(?:a|an|the|my|our|your|his|her|its|their|no\.?)$", re.I)


def parted(lines):
    """What to say of a headline broken between a small word and its noun ("your / shopping"), or None. The other layout is
    tried first; where neither breaks it well a person is told. A bill of up to four words ("ITS / OWN AI") reads whole."""
    if len(" ".join(lines).split()) < 5:
        return None
    split = next((at for at, line in enumerate(lines[:-1]) if PARTED.search(line)), None)
    if split is not None:
        return f'the headline breaks between "{lines[split].split()[-1]}" and "{lines[split + 1].split()[0]}"'


def mark_end(text, end):
    """Where the block behind a clause ends: past the punctuation that closes it, so no full stop hangs off its edge."""
    return end + len(re.match("[.,;:!?\u2026]*[)\u2019\u201d]*", text[end:])[0])


def marked(text, clause):
    """The quote with a solid block behind its key clause. The clause must be the quote's own words, and a part of it:
    a block behind every line points at nothing."""
    if not clause:
        raise ValueError("Name the clause to highlight: set image_led.proof_mark to the few words of the source quote "
                         "that carry the story.")
    text, clause = typeset(text), typeset(clause)
    found = bill_truth.clause_at(text, clause, "image_led.proof_mark")
    if not found:
        raise ValueError("image_led.proof_mark must be words from the source quote.")
    at, clause = found[0], text[found[0]:found[1]]
    if len(clause) > .6 * len(text):
        raise ValueError(f"image_led.proof_mark covers {len(clause) / len(text):.0%} of the quote and the most is 60%: "
                         "name fewer words, so the highlight points at something.")
    end = mark_end(text, at + len(clause))
    return escape(text[:at]) + f'<span class="mk">{escape(text[at:end])}</span>' + escape(text[end:])


def cover_quote(facts, fmt):
    """The quote a cover sets. On a wide cover it is read at 160 px, so it is at most WIDE_QUOTE characters: a longer one
    names its shorter run in image_led.proof_quote_wide, word for word from the quote."""
    quote = source_quote(facts)
    if not quote:
        raise ValueError("The News Bill sets evidence from the source's own words, and this piece records none.")
    if fmt not in ("youtube", "substack"):
        return quote
    short = facts["image_led"].get("proof_quote_wide")
    if short:
        if bill_truth.places(short, quote) == []:
            raise ValueError("image_led.proof_quote_wide must be one unbroken run of the source quote's own words")
        quote = " ".join(short.split())
    if len(quote) > WIDE_QUOTE:
        raise ValueError(f"The quote is {len(quote)} characters and a wide cover takes {WIDE_QUOTE}: set "
                         "image_led.proof_quote_wide to a shorter run of the same words that keeps their meaning.")
    return quote


def sentence_of(facts, fmt):
    """How the quote this cover sets stands in the source's whole sentence, which the piece records in a field: the piece's
    own (image_led.proof_sentence), the source's title, or the line the proof's alt records (bill_truth.whole_of)."""
    art, proof = facts.get("image_led", {}), facts["cover"]["proof"]
    entry = source_of(facts)[1]
    field = "image_led.proof_quote_wide" if fmt in ("youtube", "substack") and art.get("proof_quote_wide") else "image_led.proof_quote"
    return bill_truth.whole_of(cover_quote(facts, fmt), field, art.get("proof_sentence"), entry,
                               [bill_truth.alt_line(proof.get("alt"), entry, art.get("proof_caption"))], art.get("proof_cut_confirmed"))


def cuts(known):
    """(before, after): where words of the source's sentence were left out. A sentence on record that itself opens on a small
    letter was taken from the middle of one, so it opens with the dots too, on every cover and slide."""
    before, after = known["cut"]
    return before or bool(bill_truth.small_start(known)), after


def quoted(facts, fmt):
    """The quote as a cover sets it, always in quotation marks: without them a reader takes somebody else's words for ours. A
    shortened one has three dots wherever words were left out, so nobody takes the piece for the whole."""
    before, after = cuts(sentence_of(facts, fmt))
    words, keep = cover_quote(facts, fmt), facts["image_led"].get("proof_keep") or []
    # Words the maker wants on one line ("stalking horse purchaser"): no rule of breaks can know that they are one thing.
    for phrase in [keep] if isinstance(keep, str) else keep:
        if source_quote(facts) and not bill_truth.clause_at(source_quote(facts), phrase, "image_led.proof_keep"):
            raise ValueError(f'image_led.proof_keep names words that stay on one line, and "{phrase}" is not in the quote.')
        words = bill_truth.held(words, phrase)
    said = marked(words, facts["image_led"].get("proof_mark"))
    return ("\u201c" + "\u2026" * before) + said + ("\u2026" * after + "\u201d")


def quote_record(facts, fmt):
    """The words this cover sets beside the source's whole sentence, for the reviewer to compare the meaning."""
    known = sentence_of(facts, fmt)
    before, after = cuts(known)
    said = typeset(cover_quote(facts, fmt))
    said = "\u201c" + "\u2026" * before + said + "\u2026" * after + "\u201d"
    return {"set": said, "sentence": known["whole"], "shortened": before or after, "left_out": known["left_out"]}


def source_of(facts):
    """(the line printed under the quote, the source's own entry in `sources`, or None when the piece keeps no list)."""
    proof = facts["cover"]["proof"]
    return facts.get("image_led", {}).get("proof_caption") or proof["tag"], (facts.get("sources") or {}).get(proof.get("source"))


def source_said(facts):
    """The small line of a page that carries only our own headline: its series and its day. It never names a source, because nothing on
    the page is that source's: "I tested both" stood over "Source: AI for Mortals", and reads as somebody else's test (28 December 2026)."""
    when = date.fromisoformat(facts["date"])
    return f"{facts['subchannel']}, {when.day} {when:%B %Y}"


def check_source(facts):
    """Refuse a cover whose outlet or date is not the named source's own. The words themselves are for a person to
    compare: the receipt records them with the address (receipt)."""
    line, entry = source_of(facts)
    if entry is None:
        raise ValueError(f"cover.proof.source names no source of the piece ({', '.join(facts.get('sources') or {}) or 'none recorded'}): "
                         "a quote says where it is from, so the outlet, the date and the address can be checked.")
    wrong = source_mismatch(line, entry, facts.get("image_led", {}).get("proof_by"))
    if wrong:
        raise ValueError(f"image_led.proof_caption: {wrong}. Write the line from that entry, or correct the entry if the page says otherwise.")


def records(facts, source=None):
    """Every line the piece has on record, of one source or of all: titles, facts, and the sentences its fields record."""
    art, proof = facts.get("image_led", {}), facts.get("cover", {}).get("proof") or {}
    out = []
    for key, entry in (facts.get("sources") or {}).items():
        if source in (None, key):
            mine = [art.get("proof_sentence"), str(proof.get("alt") or "").partition(": ")[2]] if proof.get("source") == key else []
            out += bill_truth.on_record(entry, *mine, *([(art.get("figure") or {}).get("sentence")] if (art.get("figure") or {}).get("source") == key else []))
    return out


def dated(facts):
    """Each source's entry in full, whose own date a line may say."""
    return [source_entry(entry)[0] for entry in (facts.get("sources") or {}).values()]


def entry_of(facts, line):
    """The source whose own words this recorded line is, or None."""
    return next((entry for key, entry in (facts.get("sources") or {}).items() if line and line in records(facts, key)), None)


def figure_said(facts):
    """The figure as the cover prints it, with the words before and after it."""
    figure = facts["image_led"]["figure"]
    return " ".join([*([figure["before"]] if figure.get("before") else []), *lines(figure["value"]), figure["caption"]])


def check_figure(facts):
    """(what to compare, what is in doubt) about the figure. Refused: a figure with no source of the piece, one its source
    has in another size, currency or unit, or one whose words give it to another outlet."""
    figure, sources = facts["image_led"]["figure"], facts.get("sources") or {}
    if figure.get("source") not in sources:
        raise ValueError(f"image_led.figure.source names no source of the piece ({', '.join(sources) or 'none recorded'}): a figure says where "
                         "it is from, so it can be checked.")
    said, entry = figure_said(facts), sources[figure["source"]]
    bill_truth.check_outlets(said, [entry], "image_led.figure.caption")
    return bill_truth.check_figure(said, entry, "image_led.figure.value", figure.get("sentence"), records(facts, figure["source"]), owned=bill_truth.ours(facts))


def shape_problems(facts, base, families):
    """Everything a piece's facts lack or hold in another shape, all of it at once and each in words a person can act on. Nothing
    is drawn from a piece with one of these. `families` picks the piece's covers, and its reason not to is one of these too."""
    out = []
    if not isinstance(facts, dict):
        return ["cover-facts.json must hold one object"]

    def words(holder, key, field, how):
        given = holder.get(key) if isinstance(holder, dict) else None
        rows = given if isinstance(given, list) else [given]
        if given in (None, "", []):
            out.append(f"{field} is missing: {how}")
        elif any(not isinstance(row, str) for row in rows):
            out.append(f"{field} is {given!r}, and it is printed as words: {how}")
        elif any(not row.strip() for row in rows):
            out.append(f"{field} has an empty line: {how}")
        else:
            return True
        return False

    when, dated_ = facts.get("date"), True
    try:
        if not isinstance(when, str) or not re.fullmatch(r"\d{4}-\d\d-\d\d", when):
            raise ValueError
        date.fromisoformat(when)
    except ValueError:
        dated_ = False
        out.append("date is missing: give the day the piece is published, as 2026-11-13" if when in (None, "") else
                   f'date is "{when}", which is not a day written year first: write it as 2026-11-13')
    if facts.get("subchannel") not in SERIES:
        out.append(f'subchannel is {facts.get("subchannel")!r}: it is one of {", ".join(SERIES)}, and gives the cover its colour')
    for key, where in (("cover", "the Substack cover"), ("thumbs", "the thumbnails and the tall covers")):
        if not isinstance(facts.get(key), dict):
            out.append(f'{key} is {"missing" if facts.get(key) is None else "not an object"}: give {{"headline": ["...", "..."]}}, the words of {where}')
        else:
            words(facts[key], "headline", f"{key}.headline", f"the words of {where}, one line or a list of lines")
    sources = facts.get("sources")
    if not isinstance(sources, dict) or not sources:
        out.append('sources is missing: name each one as "s1": ["The Journal, 9 April 2026: its title", "https://..."]')
        sources = {}
    for key, entry in sources.items():
        if own_test(entry):
            wrong = own_test_problem(entry)
            out += [f"sources.{key} {wrong}"] if wrong else []
            continue
        title, address = source_entry(entry) if isinstance(entry, (dict, list, tuple)) else ("", "")
        if not title or not address.startswith(("https://", "http://")):
            out.append(f'sources.{key} needs its outlet, date and title, and its address: ["The Journal, 9 April 2026: its title", "https://..."]'
                       + (". A test of our own is recorded as test, date, by, file and sha256 (NEWS-BILL.md, \"Our own test as a source\")" if title and address and "://" not in address else ""))
        elif stand_in(address):
            out.append(f"sources.{key} is recorded at {address}, {stand_in(address)}")
        if bill_records.got_problem(entry):
            out.append(f"sources.{key} {bill_records.got_problem(entry)}")
    art = facts.get("image_led")
    if not isinstance(art, dict):
        return [*out, "image_led is missing: it holds the figure or the quote, and the photograph (NEWS-BILL.md, \"Make one, start to finish\")"]
    fig, proof = art.get("figure"), (facts.get("cover") or {}).get("proof") if isinstance(facts.get("cover"), dict) else None
    if fig is not None:
        if not isinstance(fig, dict):
            out.append("image_led.figure is an object: value, caption, source and sentence")
        else:
            words(fig, "value", "image_led.figure.value", 'the figure as it is printed, "60 trillion" or ["60", "trillion"]')
            words(fig, "caption", "image_led.figure.caption", "what the figure counts, in a few words")
            if fig.get("before") is not None:
                words(fig, "before", "image_led.figure.before", 'the word or two the source puts in front of the figure, "Over" or "Up to", or leave it out')
                if isinstance(fig["before"], str) and len(fig["before"]) > 16:
                    out.append(f'image_led.figure.before is "{fig["before"]}", {len(fig["before"])} characters, and the small line in front of the figure takes 16: "Over" or "Up to"')
            if fig.get("source") not in sources:
                out.append(f"image_led.figure.source names no source of the piece ({', '.join(sources) or 'none recorded'}): a figure says where it is from, so it can be checked")
            if fig.get("sentence") is not None:
                words(fig, "sentence", "image_led.figure.sentence", "the source's own sentence that gives the figure, word for word")
    if isinstance(proof, dict) and proof.get("source") in sources and isinstance(art.get("proof_caption"), str) and art["proof_caption"].strip() and not source_quote(facts):
        # The source line is wrong whatever else is missing, and a wrong date or outlet is what a person needs to hear first.
        wrong = source_mismatch(art["proof_caption"], sources[proof["source"]], art.get("proof_by"))
        if wrong:
            out.append(f"image_led.proof_caption: {wrong}. Write the line from that entry, or correct the entry if the page says otherwise")
    stills = art.get("stills")
    if stills is not None and not isinstance(stills, dict):
        out.append('image_led.stills is an object: {"existing": {"file", "artist", "license", "file_page"}}')
        art["stills"] = stills = {}
    chosen = {}
    try:
        chosen = families(facts if dated_ else {**facts, "date": "2000-01-01"})   # with no day, nothing was published before it
    except ValueError as error:
        out.append(str(error))
    except (KeyError, TypeError, AttributeError, OSError):
        if not out:
            raise
    stills = stills or {}
    # Only a picture a cover will show needs its owner: the evidence cover shows none.
    used = [next((key for key in (system, "existing") if stills.get(key)), None) for system in chosen if chosen[system] != "evidence"]
    for key in dict.fromkeys([*used, *(["carousel"] if "vertical" in chosen and stills.get("carousel") else [])]):
        if key is None:
            continue
        value = stills[key]
        name, record = still_entry(value)
        if not isinstance(name, str) or not (base / name).is_file():
            out.append(f"image_led.stills.{key} names {name or 'no file'}, which is not in the piece's folder")
            continue
        for held_to in (lambda: still_credit(name, record), lambda: bill_picture.check(base / name, record, base)):
            try:
                held_to()
            except (ValueError, OSError) as error:
                out.append(f"image_led.stills.{key}: {error}")
    return out


def check_facts(facts, family, fmt=None):
    """What is refused before anything is drawn: a quote or a figure that is not its source's, a line that names another
    outlet, and a letter the faces do not hold. Every reason is given at once."""
    wrong = []

    def held_to(check, *given):
        try:
            return check(*given)
        except ValueError as error:
            wrong.append(str(error))
    art = facts.get("image_led", {})
    fmts = [fmt] if fmt else ["youtube", "substack"] if family in ("evidence", "number", "object") else ["vertical", "carousel"]
    headlines = {one: " ".join(headline_rows(facts, one, family)[0]) for one in fmts}
    if "substack" in fmts:
        held_to(bill_sheets.check_short, [headlines["substack"]])
    printed = [(words, "the headline", "Anton") for words in headlines.values()]
    if family in ("evidence", "receipt"):
        held_to(check_source, facts)
        printed += [(source_quote(facts), "image_led.proof_quote", "Epunda Slab"), (source_of(facts)[0], "image_led.proof_caption", "Epunda Slab")]
        for one in fmts:
            held_to(sentence_of, facts, one)
            try:
                spoken = cover_quote(facts, one)
            except ValueError:
                continue   # sentence_of has said it
            unnamed = bill_records.speaker_missing(spoken, source_of(facts)[0], art.get("proof_by"), "image_led.proof_by")
            wrong += [f"image_led.proof_caption: {unnamed}"] if unnamed else []
    if family in ("figure", "number"):
        held_to(check_figure, facts)
        figure = art["figure"]
        value = " ".join(lines(figure["value"]))
        printed += [(value, "image_led.figure.value", "Anton"), (figure["caption"], "image_led.figure.caption", "Epunda Slab"),
                    *([(figure["before"], "image_led.figure.before", "Epunda Slab")] if figure.get("before") else [])]
        for where, others in (("image_led.figure.caption", figure["caption"]), *(("the headline", words) for one, words in headlines.items() if one != "substack")):
            again = bill_truth.repeated(value, others)
            if again and family == "number" or again and where != "the headline":
                wrong.append(f'The figure "{value}" says "{again}" again, which {where} already says on the same page. Say each thing once: '
                                 "change the headline or the caption, or use another figure of the source.")
    for words in headlines.values():
        held_to(bill_records.check_title, words, facts.get("headline"), "the headline")
        held_to(bill_truth.check_outlets, words, list((facts.get("sources") or {}).values()), "the headline")
        held_to(bill_truth.loose, words, records(facts), "the headline", dated(facts), bill_truth.ours(facts))
        held_to(bill_printed.names, words, "the headline", bill_printed.on_file(facts))
    wrong += [lacks for words, field, face in printed if (lacks := bill_letters.refusal(words, field, face))]
    if wrong:
        raise Wrong(wrong)


def still_position(facts, fmt, family):
    """(position, where it came from) of the photograph's subject in one format."""
    art = facts.get("image_led", {})
    named = (art.get("positions") or {}).get(fmt)
    if named is not None:
        return named, f"image_led.positions.{fmt}"
    key = "figure_position" if family in {"figure", "number"} else "still_position"
    return (art[key], "image_led." + key) if key in art else ([50, 50], "default")


def picture_card(facts, base, path, fmt, whose, seen=""):
    """The card of the photograph on a page: the picture's own page is its source, and what must be seen in it is said beside it."""
    return bill_cards.card("picture" if whose.get("file_page") else "made", whose["line"], link=whose.get("file_page") or "", seen=seen,
                           doubts=[picture_terms(whose)])


def check_owner(facts, base, fmt, family, still):
    """The line for a page whose picture or mark is one company's and whose figure or quote is another's, or None. Untrue where the large
    words do not say whose it is: small, a castle over $2.7 billion says that Disney paid it."""
    rows = headline_rows(facts, fmt, family)[0]
    if family in ("number", "figure"):
        said = figure_said(facts)
        large = " ".join([*rows, *lines(facts["image_led"]["figure"]["value"])])
    elif family in ("evidence", "receipt"):
        said = f'{facts["image_led"].get("proof_by") or ""} {cover_quote(facts, fmt)}'.strip()
        large = " ".join(rows)
    else:
        return None
    out = []
    owned = [row["name"] for row in [*(facts["cover"].get("rows") or []), *(facts["cover"].get("strip") or [])]]
    whose = picture_record(facts, base, still, fmt) if still and family != "evidence" else {}
    lead = company_beside(facts, fmt, family, rows, base)[0] if fmt in ("vertical", "carousel") or family == "evidence" else []
    mark = lead[0]["name"] if lead and lead[0].get("logo") else ""
    for what, shows in (("picture", " ".join(str(whose.get(key) or "") for key in ("shows", "artist", "file_page"))), ("mark", mark)):
        two = shows and bill_records.crossed(what, shows, said, large, owned)
        if two:
            out.append(f"the {what} is {two[0]}'s and the claim is {two[1]}'s: check that nobody who sees the cover small takes the one for the other")
    return " and ".join(out) or None


def notes(facts, fmt, family, marked_with=None, lines=(), crossed=None):
    """({what a person compares on every cover}, {what is in doubt about this one}, {a card for each, which a named reader
    answers before the cover is filed: bill_cards}). The first is the same few lines each time. The second is empty on a cover
    whose every value the piece records, so a line in it is worth stopping for. How the words stand to their source is on
    the card, worked out by comparing them (bill_truth.wording), and never here. `lines` is the headline as it was broken; `marked_with` is what to compare about the company's mark."""
    routine, doubts, cards = [], [], []
    headline = " ".join(headline_rows(facts, fmt, family)[0])
    backed = records(facts)
    if family in ("evidence", "receipt"):
        line, entry = source_of(facts)
        routine.append(compare_line(source_quote(facts), typeset(line), entry))
        known = sentence_of(facts, fmt)
        opens = bill_truth.small_start(known)
        speaker = unnamed_in(facts["image_led"].get("proof_by"), entry)
        doubts += [bill_truth.left_out_line(fmt, quote_record(facts, fmt)["set"], known), opens, speaker]
        cards.append(bill_cards.card("quote", quote_record(facts, fmt)["set"], known["whole"], *source_entry(entry), [opens, crossed, speaker], credit=typeset(line),
                                     got=bill_records.got_line(entry), page=headline))   # the card marks what was left out
    elif family in ("figure", "number"):
        routine, doubts = check_figure(facts)
        doubts = [*doubts, crossed] if crossed else doubts
        said, key = figure_said(facts), facts["image_led"]["figure"]["source"]
        title, address = source_entry(facts["sources"][key])
        given = bill_truth.in_record(said, records(facts, key), facts["image_led"]["figure"].get("sentence"))
        cards.append(bill_cards.card("figure", said, given[0] if given else None, title, address, doubts, also=[(line, title, address) for line in given[1:]],
                                     got=bill_records.got_line(facts["sources"][key]), page=headline))
        doubts = list(doubts)
        backed.append(said)
    if marked_with:
        doubts += [f"{fmt}: {marked_with[1]}"] if marked_with[1] else []
        cards.append(bill_cards.card("mark", marked_with[0], doubts=[marked_with[1]] if marked_with[1] else [], adds=[marked_with[0]]))
    # A figure in the headline is the piece's own claim: where nothing on record says it, nothing here backs it.
    said = bill_truth.loose(headline, backed, "the headline", dated(facts), bill_truth.ours(facts))
    doubt = f"the headline states {' and '.join(said)}, which the piece gives as our own number. Check that no source should stand behind it" if said else ""
    if doubt:
        doubts.append(f"{fmt}: {doubt}")
    if any(bill_truth.counts(q) for q in bill_truth.amounts(headline)):
        named = lambda line: source_entry(entry) if (entry := entry_of(facts, line)) is not None else ("", "")
        given = [(line, *named(line)) for line in bill_truth.in_record(headline, records(facts))]
        behind = entry_of(facts, given[0][0]) if given else None
        cards.append(bill_cards.card("words", headline, *(given[0] if given else (None,)), doubts=[doubt], also=given[1:],
                                     got=bill_records.got_line(behind) if behind is not None else None))
    split = parted(lines) if fmt in WIDE else None
    if split:
        doubts.append(f"{fmt}: {split}. Set image_led.breaks.{fmt}, or a shorter image_led.wide_headline.{fmt} in approved words.")
    return routine, [line for line in doubts if line], cards


def pale(facts):
    """Whether the 160 px gate reads this series' colour as almost no colour, as it does under.the.hood's lilac."""
    r, g, b = (int(SERIES[facts["subchannel"]][i:i + 2], 16) / 255 for i in (1, 3, 5))
    return (max(r, g, b) - min(r, g, b)) / max(r, g, b) < .35


NEEDS_COLOUR = ("This series needs a coloured photograph for a number cover: its own colour counts as almost none at 160 px. "
                "Use a still with strong colour in it, or record the source's own words, so the piece takes the evidence cover.")


# The 160 px gate's floors and ceilings, as docs/ve/cards/library/thumb_gate.py holds them, in a maker's words.
LIMITS = {"busy": ("busy", "the limit is under .42"), "colour": ("colour", "the floor is .10"), "contrast": ("contrast", "the floor is .55"),
          "light": ("light", "the floor is .025"), "cap_height_px": ("headline capitals in px", "the floor is 7"),
          "local_contrast": ("headline contrast", "the floor is 4.5")}


def no_picture(facts, fmt):
    """Whether the piece says its first slide takes no picture (`stills.carousel` is false): the slide's band is a third as tall as the
    9:16 cover's, and a photograph that shows its subject whole on every other page may not fit it. Only a number cover's slide can."""
    return fmt == "carousel" and ((facts.get("image_led") or {}).get("stills") or {}).get("carousel") is False


def check_still(facts, path, family, fmts=("vertical", "carousel")):
    """Refuse, before anything is drawn, a photograph that can never give a pale series' number cover its colour. The floor is
    the gate's own (10% of the page), and held() says the same when the drawn page falls short."""
    if family != "figure" or not pale(facts) or path is None:
        return
    for fmt in fmts:
        if fmt in WIDE:
            continue
        width, height = OUTPUTS[fmt][1]
        share = coloured(path) / (width * height)
        if share < .10:
            raise ValueError(f"{fmt}: {NEEDS_COLOUR} ({Path(path).name} would colour {share:.0%} of the {fmt} page, and 10% is the floor.)")


def held(facts, channel, family, fail, metrics):
    """One finding of the 160 px gate on one line: what was measured, the limit, and what to change."""
    fmt = "vertical" if channel == "tall" else channel
    name, limit = LIMITS[fail]
    value = metrics.get(fail)
    if family == "marks" and fail in ("busy", "light", "contrast", "colour"):
        words = f"image_led.wide_headline.{fmt}" if fmt in WIDE else "thumbs.headline"
        cure = (f"show fewer company marks (image_led.logo_names), or set a shorter {words}, in approved words" if fail == "busy" else
                "choose another pair of colours in image_led.sheets")
    elif fail == "busy" and family == "evidence":
        cure = (f"set a shorter image_led.wide_headline.{fmt}, in approved words" if fmt == "substack" else
                f"set a shorter image_led.wide_headline.{fmt}, in approved words, or a shorter image_led.proof_quote_wide")
    elif fail == "busy":
        cure = f"use a calmer photograph, or another crop of it (image_led.positions.{fmt})" + (
            ", or quote a shorter run of the source" if family == "receipt" else "")
    elif fail == "colour":
        cure = NEEDS_COLOUR if pale(facts) else "use a photograph with strong colour in it"
    elif fail in ("contrast", "light"):
        cure = "use a photograph with a lighter subject on a darker ground"
    else:
        cure = f"set a shorter image_led.wide_headline.{fmt}, in approved words"
    shown = "not measured" if value is None else f"{value:.3f}".lstrip("0")
    return f"{channel}: 160 px {fail}, {name} {shown} and {limit}. What to change: {cure}{'' if cure.endswith('.') else '.'}"


def refusal(facts, fmt, family, reason):
    """A page that would not draw, said with its format and the field that changes it."""
    text = (str(reason) or type(reason).__name__).splitlines()[0]
    text = re.sub(r"^Page\.evaluate: |^Error: ", "", re.sub(r"^Page\.evaluate: ", "", text)).rstrip(".")
    if "headline is too long" in text or "use a longer headline" in text:
        field = (f"image_led.wide_headline.{fmt}" if fmt in ("youtube", "substack") else
                 "cover.headline" if family == "figure" and facts["image_led"]["figure"].get("headline_from") == "cover" else
                 "thumbs.headline")
        text += f". This cover's headline is {field}: change it there, in approved words"
    elif "The quote overflows" in text and "characters" in text:
        room = re.search(r"room for about (\d+)", text)[1]
        if fmt in ("youtube", "substack"):
            text += (f". What to change: image_led.proof_quote_wide needs {room} characters or fewer under this headline, or set a shorter "
                     f"image_led.wide_headline.{fmt}, in approved words")
        else:
            text += f". What to change: quote {room} characters or fewer of the source (cover.proof), or set a shorter thumbs.headline, in approved words"
    elif "figure caption overflows" in text or "figure caption leaves" in text:
        holds = re.search(r"room for about (\d+)", text)
        text += ". What to change: image_led.figure.caption" + (f" needs {holds[1]} characters or fewer" if holds else ", which must be shorter")
    elif "source line overflows" in text or "source line leaves" in text:
        holds = re.search(r"room for about (\d+)", text)
        text += (". What to change: image_led.proof_caption, the publisher and the date" + (f", needs {holds[1]} characters or fewer" if holds else
                 ", which must be shorter"))
    elif "of the width and the least is" in text and family == "number":
        text += ". The headline over the same picture is drawn instead where it can be"
    elif "quote will not set evenly" in text:
        text += f" ({'image_led.proof_quote_wide' if fmt in ('youtube', 'substack') else 'cover.proof'})"
    return f"{fmt}: {text}."


def shown(family, drawn):
    """The family of what the page prints: the headline alone and a page of two sheets print no quote of the family's and no figure, whichever
    family they stood in for."""
    return "object" if (drawn or {}).get("layout") in ("headline", *bill_sheets.GROUNDS) else (drawn or {}).get("family") or family


def receipt(facts, channel, family, drawn, base=None):
    """What the receipt says about one drawn file beyond v5's fields: the breaks and the photograph's position, which a
    maker overrides with image_led.breaks.<format> and image_led.positions.<format>, and what to look at."""
    fmt = "vertical" if channel == "tall" else channel
    family = shown(family, drawn)
    item = {"lines": drawn["lines"]}
    if drawn.get("layout"):
        item["layout"] = drawn["layout"]
    if drawn.get("passed_over"):
        item["passed_over"] = drawn["passed_over"]
    if drawn.get("picture"):
        item["picture"] = drawn["picture"]
        if drawn["picture"]["how"] != "cut-out":
            position, source = still_position(facts, fmt, family)
            if source != "default":
                item["still_position"] = {"at": position, "from": source}
    if family in ("evidence", "receipt"):
        line, entry = source_of(facts)
        title, address = source_entry(entry)
        item["quote"] = {**quote_record(facts, fmt), "outlet": line, "source": facts["cover"]["proof"]["source"],
                         "source_entry": title, "address": address}
    beside, sheet = None, ([], [])
    if drawn.get("layout") in bill_sheets.GROUNDS:
        item["logos"] = drawn["logos"]
        sheet = bill_sheets.claims(facts, base, fmt, drawn["layout"], drawn["logos"])
    elif drawn["logos"]:
        item["logos"] = drawn["logos"]
        rows = headline_rows(facts, fmt, family)[0]
        row, note = company_beside(facts, fmt, family, rows, base)
        # A mark whose own name is in the words beside it asks nothing. Beside words that name no company it is on the set's one card.
        page = " ".join([*rows, figure_said(facts) if family in ("figure", "number") else ""])
        beside = (row[0]["name"], note) if note or not bill_truth.named_in(page, row[0]["name"]) else None
    if drawn.get("left_out"):
        name, why = drawn["left_out"]
        item["notes"] = [f"the {name} logo is left out: " + ("beside these words its own lettering would be too small to read" if why == "print" else
                         "beside these words it would stand under 40% of their height") + ". Its symbol may fit where its wordmark does not"]
    crossed = drawn.get("crossed")
    routine, doubts, cards = notes(facts, fmt, family, beside, drawn.get("lines") or [], crossed)
    return {"item": item, "compare": routine, "warnings": doubts + sheet[1], "claims": cards + sheet[0]}


def remarks(channel, family, drawn, path):
    """What the person at the desk can still change for a better cover, said while the words are in hand: the page the maker had
    to pass over for a few letters."""
    out = []
    alone, shows = drawn.get("layout") == "headline", drawn.get("layout") in bill_sheets.GROUNDS
    lost = {"quote": "the quote is", "marks": "the companies' marks are", "marks-over": "the companies' marks are", "person": "the person of the story is", "source": "the piece of the source's page is"}
    for page, said in (drawn.get("passed_over") or {}).items() if alone or shows else ():
        if page != "headline" and not (shows and page.startswith("marks")):
            said = said.removeprefix(f"{channel}: ")
            out.append(f"{channel}: {lost.get(page, 'the picture is')} not on this cover, so {'its headline stands alone' if alone else 'it shows the next thing the piece has'}. {said[:1].upper()}{said[1:]}")
            break
    over = re.search(r"figure caption overflows[^.]*?: it is (\d+) characters and there is room for about (\d+)", str((drawn.get("passed_over") or {}).get("side", "")))
    if over and family == "number" and not alone:
        long, room = int(over[1]), int(over[2])
        letters = long - room
        out.append(f"{channel}: the picture is drawn small, over the number, because the caption is {letters} letter{'s' * (letters > 1)} too long for the page with the large picture: "
                   f"it is {long} and that page takes {room}. Shorten image_led.figure.caption and draw again")
    return out


def low_headline(path):
    """Why a first slide cannot open its carousel, or None: its headline stands too low over the ones after it. It is held here, where
    the words are in hand, and not by the check of the whole carousel once every slide is drawn."""
    sys.path.insert(0, str(ROOT / "scripts"))
    import carousel_layout
    tall = carousel_layout.measure(Path(path))["headline_px"]
    ratio = json.loads((ROOT / "config" / "carousel-layout.json").read_text(encoding="utf-8"))["cover"]["headline_ratio"]
    if tall and tall < ratio * INSIDE_LEAST:
        return (f"the first slide's headline stands {tall} px tall, and it is held to {ratio} times the headlines after it, which stand {INSIDE_LEAST} px at the least. "
                "Give the first slide a shorter headline (thumbs.headline), in approved words")


def broken_again(html):
    """The same first slide with its headline free to break over two to four lines, where the piece's own breaks set it too low."""
    line = re.search(r'(<div class="bill fit hl" data-bill)([^>]*>)((?:<span class="ln">.*?</span>)+)', html)
    words = " ".join(re.findall(r'<span class="ln">(.*?)</span>', line[3]))
    # A short word on a line of its own ("WANTS") stands taller to meet both edges.
    rest = re.sub(r'data-max="\d+"', 'data-max="340"', line[2])
    return html[:line.start()] + f'{line[1]} data-wrap="4" data-fewest="2"{rest}<span class="ln">{words}</span>' + html[line.end():]


def photo_first(facts):
    """Where the carousel cover's picture sits. A front cover may not look like the slides after it (Krish, 15 Nov 2026;
    config/carousel-layout.json), so its headline starts where theirs do not: at the top for a piece, whose slides open
    lower down, and under the picture for a roundup or a how-to, whose slides open on their headline."""
    order = (facts.get("library") or {}).get("order") or [""]
    return str(order[0]).endswith(("news-item", "howto-step"))


def headline_rows(facts, fmt, family):
    """(lines, whether their breaks are fixed). A wide cover breaks its own words unless image_led.breaks gives them."""
    cover, thumbs = facts["cover"], facts["thumbs"]
    art = facts.get("image_led", {})
    wide = fmt in ("youtube", "substack")
    chosen = art.get("wide_headline", {}).get(fmt) if wide else None
    rows = [chosen] if chosen else lines((cover if fmt == "substack" else thumbs)["headline"])
    if fmt == "substack":
        rows = bill_sheets.short_line(facts)
    if not chosen and family == "figure" and art["figure"].get("headline_from") == "cover":
        rows = lines(cover["headline"])
    named = (art.get("breaks") or {}).get(fmt)
    plain = lambda given: " ".join(re.findall(r"\w+", " ".join(given).casefold()))
    if fmt == "youtube" and not named and len(rows) == 1:   # the same words on another cover of the piece say where they break
        rows = next((said for said in (lines(thumbs["headline"]), lines(cover["headline"])) if len(said) > 1 and plain(said) == plain(rows)), rows)
    if named:
        if " ".join(" ".join(lines(named)).split()) != " ".join(" ".join(rows).split()):
            raise ValueError(f"image_led.breaks.{fmt} must be the headline's own words, only broken into lines.")
        return lines(named), True
    return rows, not wide


def leaner(html):
    """The same page with its slab text a step smaller each time, down to each box's own floor. A bill never changes."""
    for share in (step / 100 for step in range(97, 39, -3)):
        steps = []

        def step(match):
            size, floor = int(match[2]), int(match[3])
            steps.append(size * share >= floor)
            beside = f'data-beside-fit="{max(floor, round(int(match[1]) * share))}" ' if match[1] else ""
            return f'{beside}data-fit="{max(floor, round(size * share))}" data-min="{floor}"'
        page = re.sub(r'(?:data-beside-fit="(\d+)" )?data-fit="(\d+)" data-min="(\d+)"', step, html)
        if not steps:
            return
        yield page
        if not any(steps):
            return


HEADLINE_SHARES = (1, .94, .88, .82, .76, .7, .64, .58)   # how much of the page's measure the headline page may set its lines to


def headline_pages(html, rows):
    """The headline page once for each way of breaking its words: (whether the breaks are the piece's own, the page at each measure,
    the widest first). The 160 px gate lets lettering cover about two fifths of a page, so two lines the full width of the cover are too
    busy for it, and one line leaves it empty: the same two on a shorter measure, each still meeting both of its edges, are the
    largest the cover takes."""
    line = re.search(r'style="width:(\d+)px" data-bill(.*?)data-wrap="4"(.*?)>(<span class="ln">.*?</span>)</div>', html)
    whole = int(line[1])

    def page(share, lines, kept):
        given = bill(rows) if kept else line[4]
        return (html[:line.start()] + f'style="width:{round(whole * share)}px" data-bill{line[2]}data-fewest="{lines}" data-wrap="{lines}"{line[3]}>{given}</div>'
                + html[line.end():])
    count = len(" ".join(rows).split())
    if len(rows) > 1:
        yield True, [page(share, len(rows), True) for share in HEADLINE_SHARES]
    for lines in range(1, min(4, count) + 1):
        yield False, [page(share, lines, False) for share in HEADLINE_SHARES]


def company_beside(facts, fmt, family, rows, base=None):
    """([the company whose mark may stand beside this cover's words], what a person must compare about it, or None).

    Beside a headline or a figure stands the company those very words name. Where they name none, it is the one the maker
    names (image_led.logo_names) or the only company of the story, and never the first of several. A mark never stands
    beside words about another company, in the piece's own list or not (bill_truth.KNOWN)."""
    art, cover = facts.get("image_led", {}), facts["cover"]
    named = cover.get("rows") or []
    if art.get("logo_names") is not None:
        named = [next(row for row in named if row["name"] == name) for name in art["logo_names"]]
    fig = art["figure"] if family in ("figure", "number") else None
    figure = figure_said(facts) if fig else ""
    words = figure if family == "figure" and fmt == "vertical" else " ".join(rows)
    known = [*named, *(row for row in cover.get("strip") or [] if art.get("logo_names") is None)]
    said = {row["name"]: row for row in known if bill_truth.named_in(words, row["name"])}
    # Words that name two companies ("Muse vs Grok Bot") take neither mark: one of the two would stand beside the wrong one.
    if len(said) > 1 or said and bill_truth.others_named(words, list(said)):
        return [], None
    def file_note(row):
        path = logo_path(base, row["logo"]) if base and row.get("logo") else None
        return path and bill_truth.check_logo_file(row["name"], path, "cover.rows")
    if said:
        row = next(iter(said.values()))
        return [row], file_note(row)
    lead = named[:1] if art.get("logo_names") or len(named) == 1 else []
    if not lead:
        return [], None
    # The words beside it name nobody the piece lists: they may still name somebody else, and so may the rest of the page.
    page = " ".join([" ".join(rows), figure, cover_quote(facts, fmt) if family in ("evidence", "receipt") else ""])
    try:
        for text in (words, page):
            note = bill_truth.check_mark(text, lead[0]["name"], "image_led.logo_names")
    except bill_truth.Untrue:
        if art.get("logo_names"):
            raise
        return [], None
    return lead, " and ".join(line for line in (note, file_note(lead[0])) if line) or None


def picture_record(facts, base, path, fmt=None):
    """What the piece records about the picture at `path`: whose it is, and what must be seen in it. One photograph may stand under
    two names with a subject for each: the few words of a sign on the wide covers (stills.wide), and the whole of it on the tall ones."""
    stills = (facts.get("image_led") or {}).get("stills") or {}
    for key in dict.fromkeys([key for key in (fmt, "wide" if fmt in WIDE else "vertical", "existing") if fmt and key in stills] + list(stills)):
        name, record = still_entry(stills[key])
        for file, whose in ((name, record or {}), bill_picture.cutout_of(record) or (None, {})):
            if isinstance(file, str) and (Path(base) / file).resolve() == Path(path).resolve():
                return whose
    return {}


def cut_of(facts, base, still, fmt=None):
    """The object cut out of this photograph, where its record names one: drawn on a page the photograph cannot fill."""
    cut = still and bill_picture.cutout_of(picture_record(facts, base, still, fmt))
    return (Path(base) / cut[0]).resolve() if cut else None


def picture(facts, base, path, fmt, family, layout):
    """The page's picture: whole, by the one rule of bill_picture.py and bill-fit.js."""
    (x, y), given = still_position(facts, fmt, family)
    if not 0 <= x <= 100 or not 0 <= y <= 100:
        raise ValueError("Still position must give x and y percentages between 0 and 100.")
    said, box = bill_picture.attributes(path, picture_record(facts, base, path, fmt), None if given == "default" else (x, y)), cut_out(path)
    if box:
        room, stands = CUT_IN[layout, fmt]
        return f'<img class="ph cut" src="{image_uri(path)}" data-cut="{",".join(map(str, box))}" data-in="{room}" {stands}>'
    room = SEEN_IN.get((layout, fmt), "0,0,0,0")
    return f'<img class="ph" src="{image_uri(path)}" {said} data-in="{room}"{"" if fmt in WIDE else " data-zoom"}>'


def sheets_document(facts, base, fmt, family, picture, layout):
    """One page of bill_sheets, or the headline alone on a Substack cover, in the same shell as every other page of this look, and the companies whose marks are on it."""
    rows, fixed = headline_rows(facts, fmt, "object")
    check_facts(facts, "marks" if family == "marks" else "object", fmt)
    when = date.fromisoformat(facts["date"])
    name, data = bill_sheets.page(facts, base, fmt, layout, picture, OUTPUTS[fmt][1], rows, fixed and bool((facts["image_led"].get("breaks") or {}).get(fmt)))
    data.update(series=escape(facts["subchannel"]), date=f"{when:%a} {when.day} {when:%b}", wordmark="" if fmt == "substack" else wordmark())
    return shell(Template((TEMPLATES / name).read_text(encoding="utf-8")).substitute(data), OUTPUTS[fmt][1], bill_sheets.COLOURS[bill_sheets.pair(facts)[0]]), data["names"]


def shell(body, size, colour):
    fit = (TEMPLATES / "bill-fit.js").read_text(encoding="utf-8")
    return (f'<!doctype html><html><head><meta charset="utf-8"><style>:root{{--W:{size[0]}px;--H:{size[1]}px;'
            f'--series:{colour}}}{stylesheet()}</style></head><body>{body}<script>{fit}</script></body></html>')


def document(facts, base, fmt, family, still=None, proof=None, layout=None):
    if fmt == "substack" or family == "marks" or layout == "marks":
        if layout is None:
            shown_, why = bill_sheets.pages(facts, base, fmt, bill_sheets.words_of(facts, fmt), still)
            if not shown_ and fmt != "substack":
                raise ValueError("; ".join(why) or "the piece lists no company whose mark this cover could show (cover.rows)")
            layout, still = shown_[0] if shown_ else ("headline", None)
        return sheets_document(facts, base, fmt, family, still, layout)
    if family not in FAMILIES:
        raise ValueError(f"The News Bill look has no {family} cover. Draw the whole piece in v5.")
    width, height = OUTPUTS[fmt][1]
    art = facts.get("image_led", {})
    cover = facts["cover"]
    colour = SERIES[facts["subchannel"]]
    when = date.fromisoformat(facts["date"])
    rows, fixed = headline_rows(facts, fmt, family)
    wide = fmt in WIDE
    if wide and layout is None:
        layout = wide_layouts(facts, family, still)[0]
    if fmt == "carousel" and layout is None:
        layout = first_slide_layouts(facts, base, family, still)[0]
    data = {"series": escape(facts["subchannel"]), "wordmark": wordmark(),
            "date": f"{when:%a} {when.day} {when:%b}", "headline": bill(rows),
            "headline_rows": bill(rows if fixed else [" ".join(rows)])}
    if fmt == "carousel":
        first = photo_first(facts)
        data.update(photo_order="0" if first else "9", text_top="44px" if first else "86px",
                    text_foot="46px" if first else "40px",
                    # Under a picture the headline starts at least a tenth of the page over the close's own last line.
                    photo_max="540px" if first else "none", words_flex="1" if first else "0")
    bare = fmt == "carousel" and family == "figure" and not still
    if layout == "headline" or bare:
        data.update(source_said=escape(typeset(source_said(facts))))
    elif still:
        data.update(picture=picture(facts, base, still, fmt, family, layout), shelf=SHELF.get(fmt, "") if cut_out(still) else "",
                    picture_ground="paper" if cut_out(still) else "")
    if wide and family == "object":
        # Over a photograph the headline stands on its series and its day, as it does on the page without a picture. A cut-out has cream
        # ground of its own round it, and takes no line.
        line = source_said(facts) if still and not cut_out(still) and layout != "headline" else ""
        data.update(source_foot="0", source_strip="")
        if line:
            style, words = SOURCE_STRIP[layout, fmt]
            data.update(source_foot="96px" if fmt == "youtube" else "80px", source_strip=(
                f'<div class="paper" style="{style};display:flex;align-items:center"><div class="slab bal" data-field="source line" data-min="26" data-fit="36" '
                f'style="max-height:76px;{words};line-height:1.06;letter-spacing:-.008em;font-weight:620">{escape(typeset(line))}</div></div>'))
    logos = []
    check_facts(facts, family, fmt)
    lead, _ = company_beside(facts, fmt, family, rows, base)

    file = logo_path(base, lead[0]["logo"]) if lead and lead[0].get("logo") else None

    def company(style, extra=""):
        if not file:
            raise ValueError(f"{lead[0]['name']} has no logo file at {lead[0].get('logo')}, and logos/SAME-AS.txt names none.")
        return (f'<div class="logo" role="img" aria-label="{escape(lead[0]["name"])}" {extra}'
                f'style="--logo:url({data_uri(one_ink(file))});{style}"></div>')
    data["company"] = company("", 'id="company" hidden ') if file and layout != "headline" and (fmt in ("vertical", "carousel") or family == "evidence") else ""
    if family in ("evidence", "receipt"):
        said = quoted(facts, fmt)
        # The band a tall cover's headline leaves the quote: 72 px a line of 34 characters, and its source under it.
        data["quote_band"] = min(404, 116 + 72 * math.ceil(len(re.sub(r"<[^>]+>|&#?\w+;", "", said)) / 34))
        data.update(quote=said,
                    source=escape(typeset(art.get("proof_caption") or cover["proof"]["tag"])),
                    # A line that names who is speaking, their firm, the outlet and the day takes two lines on a tall cover.
                    source_lines="max-height:96px;text-wrap:balance" if len(source_of(facts)[0]) > 56 else "max-height:60px;white-space:nowrap")
    if family in ("number", "figure"):
        fig = art["figure"]
        number = lines(fig["value"])
        if family == "figure" and fmt == "vertical" and len(number) == 1 and " " in number[0] and (
                MAGNITUDE.search(number[0]) or full_capital(number, 920) < 200):
            # A money figure on one line stands too low for a phone: the number is one line and its unit the next.
            number = number[0].split(" ", 1)
        before = escape(typeset(fig.get("before") or ""))
        size, under = {"youtube": (48, 16), "substack": (44, 18), "vertical": (52, 18)}.get(fmt, (0, 0))
        data.update(figure_caption=escape(typeset(fig["caption"])), figure_words=escape(" ".join(number)), figure_before=before + " " * bool(before),
                    before_line=f'<div class="slab" data-before style="flex:none;font-size:{size}px;line-height:1;margin-bottom:{under}px;{"padding:0 80px;" if fmt == "vertical" else ""}letter-spacing:-.01em;font-weight:620">{before}</div>' if before else
                    # A caption beside the figure may stand a hair over it, and the safe box begins at 330.
                    '<div style="flex:0 0 12px"></div>' if fmt == "vertical" else "")
        if wide:
            one, two, words = SIDE_FIGURE[fmt]
            lost = size + under if before else 0   # the words in front of the figure stand in its room
            data["band_room"] = (246 if fmt == "youtube" else 200) - lost
            amount = " ".join(number).split(" ", 1)
            # A figure in millions stands on two lines, the number over its unit; one digit is too narrow to stand on its own.
            stack = bool(MAGNITUDE.search(" ".join(amount))) and len(re.findall(r"\d", amount[0])) > 1
            data.update(figure_rows=bill(amount if stack else [" ".join(amount)]), figure_room=(two if stack else one + 60) - lost * (fmt == "youtube"), figure_least=".3" if before else ".45",
                        figure_cap=two if stack else one, caption_fit=words)
        if family == "figure" and fmt == "vertical":
            most = 200 if before else 236
            # The mark stands beside a short numeral. First words that fill the page have no room for it, and stand as lines of one width.
            beside = math.ceil(most * 100 / full_capital(number[:1], 100)) + 6
            pair = bool(lead) and len(number) > 1 and beside <= 640
            logos = lead if pair else []
            # The mark stands as near to the numeral as two words of the headline stand to each other, never at the far edge of the page.
            data.update(figure_lead=bill(number[:1] if pair else number), lead_width=f"{beside}px" if pair else "100%",
                        logo=company("flex:1 1 0;margin-left:52px;height:100%;-webkit-mask-position:left center;mask-position:left center") if pair else "",
                        # Beside the company's mark a short numeral has its companion already; alone, the caption joins it.
                        lead_least="" if pair else 'data-least=".7" data-beside="caption"',
                        figure_max=str(most) if pair else "1000",
                        figure_rest=(f'<div data-box data-give="{min(290, full_capital(number[1:], 920))}" style="flex:0 0 auto;padding:32px 80px 0"><div class="bill fit" data-bill '
                                     f'data-under="28" data-max="290" data-min="110" data-gap="24" data-least=".7">{bill(number[1:])}</div></div>'
                                     if pair else ""))
    body = Template((TEMPLATES / f"{'headline' if layout == 'headline' else 'bare' if bare else family}-{'side-' if layout == 'side' else ''}{fmt}.html").read_text(encoding="utf-8")).substitute(data)
    return shell(body, (width, height), colour), [row["name"] for row in logos]
