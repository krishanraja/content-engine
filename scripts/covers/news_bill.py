"""Fill the News Bill cover layouts (docs/ve/cards/library/NEWS-BILL.md). Only the templates supply markup.

The look is opt-in (config/look.json, scripts/look.py). It draws the same facts as v5 under the same output names,
checked by the same gates. What differs from layout.py:

- A headline is an Anton bill: capitals, each line scaled until its ink fills the measure (templates/news-bill/
  bill-fit.js). The words and their line breaks come from cover-facts; a sentence is broken where it pauses. A line
  too short for the measure takes a companion in the same band: the figure's caption or the company's mark.
- Every other line is Epunda Slab, upright. Emphasis is weight, never a slant or a colour.
- Evidence is the source's own words set in type with a solid block behind the key clause, never a screenshot. A
  piece without quotable source words has no evidence or receipt cover in this look (cover_facts.source_quote).
- The mark is the locked one-line mark exactly as it is, cream and mint, and always on a strip of ink. Every other
  word on a colour block is ink. A Substack cover carries no mark.
- A photograph says who took it and under what licence, or that it was made for the piece (cover_facts.still_credit).
- The portrait family is not drawn here: covers with a face stay on v5 until Krish approves a picture of one.
"""
import base64
from datetime import date
from functools import lru_cache
from html import escape
import math
import mimetypes
from pathlib import Path
import re
from string import Template

from PIL import Image, ImageFilter, ImageFont

import bill_truth
from cover_outputs import OUTPUTS
from cover_facts import (SERIES, colour_share, compare_line, lines, logo_path, names_company, source_entry, source_mismatch,
                         source_quote)

ROOT = Path(__file__).resolve().parents[2]
TEMPLATES = Path(__file__).with_name("templates") / "news-bill"
FONTS = ROOT / "assets/fonts/makeyourmindup"
INK = "#0C1512"
WIDE_QUOTE = 70  # characters: two lines of a wide cover, where the 160 px gate's busy score stays near .38
PANES = (296, 708)  # px of the tall cover's photograph over its words and under them
MAGNITUDE = re.compile(r"\d (?:thousand|million|billion|trillion)$", re.I)
FAMILIES = ("evidence", "number", "object", "receipt", "figure")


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
        bill_truth.run_of(short, quote, "image_led.proof_quote_wide")
        quote = " ".join(short.split())
    if len(quote) > WIDE_QUOTE:
        raise ValueError(f"The quote is {len(quote)} characters and a wide cover takes {WIDE_QUOTE}: set "
                         "image_led.proof_quote_wide to a shorter run of the same words that keeps their meaning.")
    return quote


def recorded_line(facts):
    """The longest line of the quote's own source the piece has on record: the quote, or the source's headline it is part of."""
    quote, entry = source_quote(facts), source_of(facts)[1]
    return bill_truth.shortened(quote, [bill_truth.title_of(entry)] if entry is not None else [], "image_led.proof_quote")[2] or quote


def cuts(facts, fmt):
    """(whether words are left out before the quote this cover sets, whether after it). A full stop that closes the source's
    line is not a word left out."""
    before, after, _ = bill_truth.shortened(cover_quote(facts, fmt), [recorded_line(facts)], "The quote")
    return before, after


def quoted(facts, fmt):
    """The quote as a cover sets it. A shortened one stands in quotation marks with three dots wherever words were left
    out, so nobody takes the piece for the whole."""
    before, after = cuts(facts, fmt)
    words, keep = cover_quote(facts, fmt), facts["image_led"].get("proof_keep") or []
    # Words the maker wants on one line ("stalking horse purchaser"): no rule of breaks can know that they are one thing.
    for phrase in [keep] if isinstance(keep, str) else keep:
        if source_quote(facts) and not bill_truth.clause_at(source_quote(facts), phrase, "image_led.proof_keep"):
            raise ValueError(f'image_led.proof_keep names words that stay on one line, and "{phrase}" is not in the quote.')
        words = bill_truth.held(words, phrase)
    said = marked(words, facts["image_led"].get("proof_mark"))
    if not (before or after):
        return said
    return ("\u201c" + "\u2026" * before) + said + ("\u2026" * after + "\u201d")


def quote_record(facts, fmt):
    """The words this cover sets beside the source's whole line, for the reviewer to compare the meaning."""
    before, after = cuts(facts, fmt)
    said = typeset(cover_quote(facts, fmt))
    if before or after:
        said = "\u201c" + "\u2026" * before + said + "\u2026" * after + "\u201d"
    return {"set": said, "source_line": recorded_line(facts), "shortened": before or after}


def source_of(facts):
    """(the line printed under the quote, the source's own entry in `sources`, or None when the piece keeps no list)."""
    proof = facts["cover"]["proof"]
    return facts.get("image_led", {}).get("proof_caption") or proof["tag"], (facts.get("sources") or {}).get(proof.get("source"))


def check_source(facts):
    """Refuse a cover whose outlet or date is not the named source's own. The words themselves are for a person to
    compare: the receipt records them with the address (receipt)."""
    line, entry = source_of(facts)
    if entry is None:
        raise ValueError(f"cover.proof.source names no source of the piece ({', '.join(facts.get('sources') or {}) or 'none recorded'}): "
                         "a quote says where it is from, so the outlet, the date and the address can be checked.")
    wrong = source_mismatch(line, entry)
    if wrong:
        raise ValueError(f"image_led.proof_caption: {wrong}. Write the line from that entry, or correct the entry if the page says otherwise.")


def check_figure(facts):
    """Refuse a figure with no source of the piece, or one whose caption gives it to an outlet its source is not."""
    figure, sources = facts["image_led"]["figure"], facts.get("sources") or {}
    if figure.get("source") not in sources:
        raise ValueError(f"image_led.figure.source names no source of the piece ({', '.join(sources) or 'none recorded'}): a figure says where "
                         "it is from, so it can be checked.")
    said, entry = " ".join([*lines(figure["value"]), figure["caption"]]), sources[figure["source"]]
    bill_truth.check_outlets(said, [entry], "image_led.figure.caption")
    bill_truth.check_figure_unit(said, entry, "image_led.figure.value")


def check_facts(facts, family):
    """What is refused before anything is drawn: a quote or a figure that is not its source's."""
    if family in ("evidence", "receipt"):
        check_source(facts)
    if family in ("figure", "number"):
        check_figure(facts)
        figure = facts["image_led"]["figure"]
        value, headline = " ".join(lines(figure["value"])), " ".join(headline_rows(facts, "youtube" if family == "number" else "vertical", family)[0])
        for where, others in (("image_led.figure.caption", figure["caption"]), ("the headline", headline)):
            again = bill_truth.repeated(value, others)
            if again and family == "number" or again and where != "the headline":
                raise ValueError(f'The figure "{value}" says "{again}" again, which {where} already says on the same page. Say each thing once: '
                                 "change the headline or the caption, or use another figure of the source.")


def still_position(facts, fmt, family):
    """(position, where it came from) of the photograph's subject in one format."""
    art = facts.get("image_led", {})
    named = (art.get("positions") or {}).get(fmt)
    if named is not None:
        return named, f"image_led.positions.{fmt}"
    key = "figure_position" if family in {"figure", "number"} else "still_position"
    return (art[key], "image_led." + key) if key in art else ([50, 50], "default")


def crosses(still, position):
    """Whether something in the photograph stands in the strip a tall cover shows over its words, and so would be cut in two
    by them. A plain ground, shaded or not, has no edges in it; a subject, or a room, does."""
    wide, tall = OUTPUTS["vertical"][1][0], sum(PANES)
    with Image.open(still) as image:
        image = image.convert("L")
        scale = max(wide / image.width, tall / image.height)
        left, top = ((image.width * scale - wide) * position[0] / 100, (image.height * scale - tall) * position[1] / 100)
        strip = image.crop(tuple(round(edge / scale) for edge in (left, top, left + wide, top + PANES[0]))).resize((270, 74), Image.LANCZOS)
    pixels = list(strip.filter(ImageFilter.GaussianBlur(1)).tobytes())
    edges = sum(1 for y in range(1, 73) for x in range(1, 269)
                if ((pixels[y * 270 + x + 1] - pixels[y * 270 + x - 1]) ** 2 + (pixels[(y + 1) * 270 + x] - pixels[(y - 1) * 270 + x]) ** 2) ** .5 > 8)
    return edges > 20   # of 19,296: a finger's width of an edge


def compare(facts):
    line, entry = source_of(facts)
    return compare_line(source_quote(facts), typeset(line), entry)


def compare_figure(facts):
    figure = facts["image_led"]["figure"]
    return bill_truth.compare_figure(" ".join([*lines(figure["value"]), figure["caption"]]), facts["sources"][figure["source"]])


def warnings(facts, fmt, family, shown=None, marked_with=None):
    """What a maker must look at and answer before the hand-off, although nothing is refused for it. `shown` is the share of the
    photograph's height the page kept; `marked_with` is what to compare about the company's mark that was drawn."""
    notes = [compare(facts)] if family in ("evidence", "receipt") else [compare_figure(facts)] if family in ("figure", "number") else []
    if family in ("evidence", "receipt") and (quote := quote_record(facts, fmt))["shortened"]:
        notes.append(f"{fmt}: the quote is shortened to {quote['set']} The source's whole line is: {quote['source_line']} "
                     "Check that the short one means the same.")
    elif family in ("evidence", "receipt") and (late := bill_truth.opens_late(source_quote(facts))):
        notes.append(late)
    if marked_with:
        notes.append(f"{fmt}: {marked_with}")
    # A figure in the headline is the piece's own claim: where neither the quote nor the figure under it says it, nothing here backs it.
    figure = facts.get("image_led", {}).get("figure") or {}
    backed = " ".join([*(lines(figure["value"]) if figure.get("value") else []), str(figure.get("caption") or "")]) if family in ("figure", "number") else \
        source_quote(facts) or "" if family in ("evidence", "receipt") else ""
    held = [bill_truth.figure_key(q) for q in bill_truth.quantities(backed)]
    said = [q["said"] for q in bill_truth.quantities(" ".join(headline_rows(facts, fmt, family)[0])) if not q["year"] and bill_truth.figure_key(q) not in held]
    if said and not (family == "number"):
        notes.append(f"{fmt}: the headline states {' and '.join(said)}, which nothing else on this cover backs: compare it with the piece's sources")
    if family in ("figure", "receipt") and fmt == "carousel" and shown is not None and shown < .5 \
            and still_position(facts, fmt, family)[1] == "default":
        notes.append(f"carousel: the cover shows {shown:.0%} of the photograph's height and no position was given. Look at what it "
                     "cut, and set image_led.positions.carousel to the subject's x and y percentages.")
    if family == "number" and still_position(facts, fmt, family)[1] == "default":
        notes.append(f"{fmt}: the photograph is a shallow strip here and no position was given. Look at what it cut, and set "
                     f"image_led.positions.{fmt} to the subject's x and y percentages.")
    return notes


def pale(facts):
    """Whether the 160 px gate reads this series' colour as almost no colour, as it does under.the.hood's lilac."""
    r, g, b = (int(SERIES[facts["subchannel"]][i:i + 2], 16) / 255 for i in (1, 3, 5))
    return (max(r, g, b) - min(r, g, b)) / max(r, g, b) < .35


NEEDS_COLOUR = ("This series needs a coloured photograph for a number cover: its own colour counts as almost none at 160 px. "
                "Use a still with strong colour in it, or record the source's own words, so the piece takes the evidence cover.")


def check_still(facts, path, family):
    """Refuse, before anything is drawn, a photograph that cannot give a pale series' number cover its colour. The floor
    is the gate's own (10% of a tall page). The boxes are the photograph's largest in each layout, so only a still that
    could never pass is stopped here; held() says the same when the drawn page falls short."""
    if family != "figure" or not pale(facts):
        return
    for fmt, box in (("vertical", (1080, sum(PANES))), ("carousel", (1080, 520))):
        share = colour_share(path, box, still_position(facts, fmt, family)[0]) * box[1] / OUTPUTS[fmt][1][1]
        if share < .10:
            raise ValueError(f"{NEEDS_COLOUR} ({Path(path).name} would colour {share:.0%} of the {fmt} page, and 10% is the floor.)")


# The 160 px gate's floors and ceilings, as docs/ve/cards/library/thumb_gate.py holds them, in a maker's words.
LIMITS = {"busy": ("busy", "the limit is under .42"), "colour": ("colour", "the floor is .10"), "contrast": ("contrast", "the floor is .55"),
          "light": ("light", "the floor is .025"), "cap_height_px": ("headline capitals in px", "the floor is 7"),
          "local_contrast": ("headline contrast", "the floor is 4.5")}


def held(facts, channel, family, fail, metrics):
    """One finding of the 160 px gate on one line: what was measured, the limit, and what to change."""
    fmt = "vertical" if channel == "tall" else channel
    name, limit = LIMITS[fail]
    value = metrics.get(fail)
    if fail == "busy" and family == "evidence":
        cure = (f"set a shorter image_led.wide_headline.{fmt}, in words Krish approved" if fmt == "substack" else
                f"set a shorter image_led.wide_headline.{fmt}, in words Krish approved, or a shorter image_led.proof_quote_wide")
    elif fail == "busy":
        cure = f"use a calmer photograph, or another crop of it (image_led.positions.{fmt})" + (
            ", or quote a shorter run of the source" if family == "receipt" else "")
    elif fail == "colour":
        cure = NEEDS_COLOUR if pale(facts) else "use a photograph with strong colour in it"
    elif fail in ("contrast", "light"):
        cure = "use a photograph with a lighter subject on a darker ground"
    else:
        cure = f"set a shorter image_led.wide_headline.{fmt}, in words Krish approved"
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
        text += f". This cover's headline is {field}: change it there, in words Krish approved"
    elif "The quote overflows" in text and "characters" in text:
        room = re.search(r"room for about (\d+)", text)[1]
        if fmt in ("youtube", "substack"):
            text += (f". What to change: image_led.proof_quote_wide needs {room} characters or fewer under this headline, or set a shorter "
                     f"image_led.wide_headline.{fmt}, in words Krish approved")
        else:
            text += f". What to change: quote {room} characters or fewer of the source (cover.proof), or set a shorter thumbs.headline, in words Krish approved"
    elif "figure caption overflows" in text or "figure caption leaves" in text:
        holds = re.search(r"room for about (\d+)", text)
        text += ". What to change: image_led.figure.caption" + (f" needs {holds[1]} characters or fewer" if holds else ", which must be shorter")
    elif "source line overflows" in text or "source line leaves" in text:
        holds = re.search(r"room for about (\d+)", text)
        text += (". What to change: image_led.proof_caption, the publisher and the date" + (f", needs {holds[1]} characters or fewer" if holds else
                 ", which must be shorter"))
    elif "quote will not set evenly" in text:
        text += f" ({'image_led.proof_quote_wide' if fmt in ('youtube', 'substack') else 'cover.proof'})"
    return f"{fmt}: {text}."


def receipt(facts, channel, family, drawn, base=None):
    """What the receipt says about one drawn file beyond v5's fields: the breaks and the photograph's position, which a
    maker overrides with image_led.breaks.<format> and image_led.positions.<format>, and what to look at."""
    fmt = "vertical" if channel == "tall" else channel
    item = {"lines": drawn["lines"]}
    if family not in ("evidence",):
        position, source = still_position(facts, fmt, family)
        item["still_position"] = {"at": position, "from": source}
    if family in ("evidence", "receipt"):
        line, entry = source_of(facts)
        title, address = source_entry(entry)
        item["quote"] = {**quote_record(facts, fmt), "outlet": line, "source": facts["cover"]["proof"]["source"],
                         "source_entry": title, "address": address}
    beside = None
    if drawn["logos"]:
        item["logos"] = drawn["logos"]
        beside = company_beside(facts, fmt, family, headline_rows(facts, fmt, family)[0], base)[1]
    if drawn.get("left_out"):
        name, why = drawn["left_out"]
        item["notes"] = [f"the {name} logo is left out: " + ("beside these words its own lettering would be too small to read" if why == "print" else
                         "beside these words it would stand under 40% of their height") + ". Its symbol may fit where its wordmark does not"]
    return {"item": item, "warnings": warnings(facts, fmt, family, drawn.get("photo_share"), beside)}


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
    if not chosen and family == "figure" and art["figure"].get("headline_from") == "cover":
        rows = lines(cover["headline"])
    named = (art.get("breaks") or {}).get(fmt)
    if named:
        if " ".join(" ".join(lines(named)).split()) != " ".join(" ".join(rows).split()):
            raise ValueError(f"image_led.breaks.{fmt} must be the headline's own words, only broken into lines.")
        return lines(named), True
    return rows, not wide


def leaner(html):
    """The same page with its slab text a step smaller each time, down to each box's own floor. A bill never changes."""
    for share in (.94, .88, .82, .76, .7, .64, .58, .5, .4):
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
    figure = " ".join([*lines(fig["value"]), fig["caption"]]) if fig else ""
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


def document(facts, base, fmt, family, still=None, proof=None):
    if family not in FAMILIES:
        raise ValueError(f"The News Bill look has no {family} cover. Draw this piece with --look v5.")
    width, height = OUTPUTS[fmt][1]
    art = facts.get("image_led", {})
    cover = facts["cover"]
    colour = SERIES[facts["subchannel"]]
    when = date.fromisoformat(facts["date"])
    rows, fixed = headline_rows(facts, fmt, family)
    # Substack post covers carry no mark: the publication header above the grid is the one mark (Krish, 3 Dec 2026).
    data = {"series": escape(facts["subchannel"]), "wordmark": "" if fmt == "substack" else wordmark(),
            "date": f"{when:%a} {when.day} {when:%b}", "headline": bill(rows),
            "headline_rows": bill(rows if fixed else [" ".join(rows)])}
    if fmt == "carousel":
        first = photo_first(facts)
        data.update(photo_order="0" if first else "9", text_top="44px" if first else "86px",
                    text_foot="46px" if first else "40px",
                    # Under a picture the headline starts at least a tenth of the page over the close's own last line.
                    photo_max="540px" if first else "none", words_flex="1" if first else "0")
    if still:
        x, y = still_position(facts, fmt, family)[0]
        if not 0 <= x <= 100 or not 0 <= y <= 100:
            raise ValueError("Still position must give x and y percentages between 0 and 100.")
        data.update(still=image_uri(still), position=f"{x}% {y}%")
        # A tall cover's words stand on a block laid across one photograph: its top shows behind the platforms' bars,
        # where no word may go, and the rest under the block. Nothing of the picture is hidden, and none of it is twice.
        # That is only for a plain top. Where something stands in it, the words would cut it in two and leave a stray piece
        # over the headline: the photograph then stands whole under the words, and the top is the series colour.
        whole = fmt == "vertical" and crosses(still, (x, y))
        over = 0 if whole else PANES[0]
        image = f'<img class="ph" src="{data["still"]}" style="height:calc({over + PANES[1]}px + var(--lift));object-position:{data["position"]}'
        data["panes"] = ("" if whole else f'<div class="abs" style="left:0;right:0;top:0;height:{PANES[0]}px;overflow:hidden">{image}"></div>') + (
                         f'<div class="abs" style="left:0;right:0;bottom:0;height:calc({PANES[1]}px + var(--lift));overflow:hidden">'
                         f'{image};margin-top:-{over}px"></div>')
    logos = []
    check_facts(facts, family)
    lead, _ = company_beside(facts, fmt, family, rows, base)

    file = logo_path(base, lead[0]["logo"]) if lead and lead[0].get("logo") else None

    def company(style, extra=""):
        if not file:
            raise ValueError(f"{lead[0]['name']} has no logo file at {lead[0].get('logo')}, and logos/SAME-AS.txt names none.")
        return (f'<div class="logo" role="img" aria-label="{escape(lead[0]["name"])}" {extra}'
                f'style="--logo:url({data_uri(file)});{style}"></div>')
    data["company"] = company("", 'id="company" hidden ') if file and (fmt in ("vertical", "carousel") or family == "evidence") else ""
    if family in ("evidence", "receipt"):
        data.update(quote=quoted(facts, fmt),
                    source=escape(typeset(art.get("proof_caption") or cover["proof"]["tag"])))
    if family in ("number", "figure"):
        fig = art["figure"]
        number = lines(fig["value"])
        if family == "figure" and fmt == "vertical" and len(number) == 1 and " " in number[0] and (
                MAGNITUDE.search(number[0]) or full_capital(number, 920) < 200):
            # A money figure on one line stands too low for a phone: the number is one line and its unit the next.
            number = number[0].split(" ", 1)
        data.update(figure_caption=escape(typeset(fig["caption"])), figure_words=escape(" ".join(number)))
        if family == "figure" and fmt == "vertical":
            pair = bool(lead) and len(number) > 1
            logos = lead if pair else []
            data.update(figure_lead=bill(number[:1] if pair else number), lead_width="400px" if pair else "100%",
                        logo=company("flex:1 1 0;margin-left:64px;height:100%") if pair else "",
                        # Beside the company's mark a short numeral has its companion already; alone, the caption joins it.
                        lead_least="" if pair else 'data-least=".7" data-beside="caption"',
                        figure_max="236" if pair else "1000",
                        figure_rest=(f'<div data-box data-give="{min(290, full_capital(number[1:], 920))}" style="margin-top:32px"><div class="bill fit" data-bill '
                                     f'data-under="28" data-max="290" data-min="110" data-gap="24" data-least=".7">{bill(number[1:])}</div></div>'
                                     if pair else ""))
    body = Template((TEMPLATES / f"{family}-{fmt}.html").read_text(encoding="utf-8")).substitute(data)
    fit = (TEMPLATES / "bill-fit.js").read_text(encoding="utf-8")
    html = (f'<!doctype html><html><head><meta charset="utf-8"><style>:root{{--W:{width}px;--H:{height}px;'
            f'--series:{colour}}}{stylesheet()}</style></head><body>{body}<script>{fit}</script></body></html>')
    return html, [row["name"] for row in logos]
