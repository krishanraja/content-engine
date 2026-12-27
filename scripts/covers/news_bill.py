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

from PIL import ImageFont

from cover_outputs import OUTPUTS
from cover_facts import SERIES, colour_share, lines, logo_path, source_quote

ROOT = Path(__file__).resolve().parents[2]
TEMPLATES = Path(__file__).with_name("templates") / "news-bill"
FONTS = ROOT / "assets/fonts/makeyourmindup"
INK = "#0C1512"
WIDE_QUOTE = 70  # characters: two lines of a wide cover, where the 160 px gate's busy score stays near .38
PANES = (296, 708)  # px of the tall cover's photograph over its words and under them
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
    at = text.casefold().find(clause.casefold())
    if at < 0:
        raise ValueError("image_led.proof_mark must be words from the source quote.")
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
        if " ".join(short.split()) not in " ".join(quote.split()):
            raise ValueError("image_led.proof_quote_wide must be one unbroken run of the source quote's own words.")
        quote = short
    if len(quote) > WIDE_QUOTE:
        raise ValueError(f"The quote is {len(quote)} characters and a wide cover takes {WIDE_QUOTE}: set "
                         "image_led.proof_quote_wide to a shorter run of the same words that keeps their meaning.")
    return quote


def still_position(facts, fmt, family):
    """(position, where it came from) of the photograph's subject in one format."""
    art = facts.get("image_led", {})
    named = (art.get("positions") or {}).get(fmt)
    if named is not None:
        return named, f"image_led.positions.{fmt}"
    key = "figure_position" if family in {"figure", "number"} else "still_position"
    return (art[key], "image_led." + key) if key in art else ([50, 50], "default")


def warnings(facts, fmt, family):
    """What a maker should look at although nothing is wrong yet."""
    if family == "number" and still_position(facts, fmt, family)[1] == "default":
        return [f"{fmt}: the photograph is a shallow strip here and no position was given. Look at what it cut, and set "
                f"image_led.positions.{fmt} to the subject's x and y percentages."]
    return []


def pale(facts):
    """Whether the 160 px gate reads this series' colour as almost no colour, as it does under.the.hood's lilac."""
    r, g, b = (int(SERIES[facts["subchannel"]][i:i + 2], 16) / 255 for i in (1, 3, 5))
    return (max(r, g, b) - min(r, g, b)) / max(r, g, b) < .35


NEEDS_COLOUR = ("This series needs a coloured photograph for a number cover: its own colour counts as almost none at 160 px. "
                "Use a still with strong colour in it, or record the source's own words, so the piece takes the evidence cover.")


def check_still(facts, path, family):
    """Refuse, before anything is drawn, a photograph that cannot give a pale series' number cover its colour. The floor
    is the gate's own (10% of a tall page). The boxes are the photograph's largest in each layout, so only a still that
    could never pass is stopped here; explain() says the same when the drawn page falls short."""
    if family != "figure" or not pale(facts):
        return
    for fmt, box in (("vertical", (1080, sum(PANES))), ("carousel", (1080, 520))):
        share = colour_share(path, box, still_position(facts, fmt, family)[0]) * box[1] / OUTPUTS[fmt][1][1]
        if share < .10:
            raise ValueError(f"{NEEDS_COLOUR} ({Path(path).name} would colour {share:.0%} of the {fmt} page, and 10% is the floor.)")


def explain(facts, channel, fails):
    """The gate's finding in words a maker can act on."""
    return [f"{channel}: {NEEDS_COLOUR}"] if "colour" in fails and pale(facts) else []


def receipt(facts, channel, family, drawn):
    """What the receipt says about one drawn file beyond v5's fields: the breaks and the photograph's position, which a
    maker overrides with image_led.breaks.<format> and image_led.positions.<format>, and what to look at."""
    fmt = "vertical" if channel == "tall" else channel
    item = {"lines": drawn["lines"]}
    if family not in ("evidence",):
        position, source = still_position(facts, fmt, family)
        item["still_position"] = {"at": position, "from": source}
    if drawn["logos"]:
        item["logos"] = drawn["logos"]
    return {"item": item, "warnings": warnings(facts, fmt, family)}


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
    for share in (.9, .82, .74, .66, .58):
        steps = []

        def step(match):
            size, floor = int(match[2]), int(match[3])
            steps.append(size * share >= floor)
            beside = f'data-beside-fit="{max(floor, round(int(match[1]) * share))}" ' if match[1] else ""
            return f'{beside}data-fit="{max(floor, round(size * share))}" data-min="{floor}"'
        page = re.sub(r'(?:data-beside-fit="(\d+)" )?data-fit="(\d+)" data-min="(\d+)"(?! data-room="\d+" data-flush)', step, html)
        if not steps:
            return
        yield page
        if not any(steps):
            return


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
        image = f'<img class="ph" src="{data["still"]}" style="height:{PANES[0] + PANES[1]}px;object-position:{data["position"]}'
        data["panes"] = (f'<div class="abs" style="left:0;right:0;top:0;height:{PANES[0]}px;overflow:hidden">{image}"></div>'
                         f'<div class="abs" style="left:0;right:0;bottom:0;height:{PANES[1]}px;overflow:hidden">'
                         f'{image};margin-top:-{PANES[0]}px"></div>')
    logos = []
    # The story's company, in ink, from the piece's own logo file: beside a figure, or beside a line too short to fill.
    named = cover.get("rows") or []
    if art.get("logo_names") is not None:
        named = [next(row for row in named if row["name"] == name) for name in art["logo_names"]]
    lead = named[:1]

    file = logo_path(base, lead[0]["logo"]) if lead and lead[0].get("logo") else None

    def company(style, extra=""):
        if not file:
            raise ValueError(f"{lead[0]['name']} has no logo file at {lead[0].get('logo')}, and logos/SAME-AS.txt names none.")
        return (f'<div class="logo" role="img" aria-label="{escape(lead[0]["name"])}" {extra}'
                f'style="--logo:url({data_uri(file)});{style}"></div>')
    data["company"] = company("", 'id="company" hidden ') if file and fmt in ("vertical", "carousel") else ""
    if family in ("evidence", "receipt"):
        data.update(quote=marked(cover_quote(facts, fmt), art.get("proof_mark")),
                    source=escape(typeset(art.get("proof_caption") or cover["proof"]["tag"])))
    if family in ("number", "figure"):
        fig = art["figure"]
        number = lines(fig["value"])
        data.update(figure_caption=escape(typeset(fig["caption"])), figure_words=escape(" ".join(number)))
        if family == "figure" and fmt == "vertical":
            pair = bool(lead) and len(number) > 1
            logos = lead if pair else []
            data.update(figure_lead=bill(number[:1] if pair else number), lead_width="400px" if pair else "100%",
                        logo=company("flex:1 1 0;margin-left:64px;height:100%") if pair else "",
                        # Beside the company's mark a short numeral has its companion already; alone, the caption joins it.
                        lead_least="" if pair else 'data-least=".7" data-beside="caption"',
                        figure_max="280" if pair else "1000",
                        figure_rest=(f'<div data-box data-give="{min(290, full_capital(number[1:], 920))}" style="margin-top:32px"><div class="bill fit" data-bill '
                                     f'data-max="290" data-min="110" data-gap="24" data-least=".7">{bill(number[1:])}</div></div>'
                                     if pair else ""))
    body = Template((TEMPLATES / f"{family}-{fmt}.html").read_text(encoding="utf-8")).substitute(data)
    fit = (TEMPLATES / "bill-fit.js").read_text(encoding="utf-8")
    html = (f'<!doctype html><html><head><meta charset="utf-8"><style>:root{{--W:{width}px;--H:{height}px;'
            f'--series:{colour}}}{stylesheet()}</style></head><body>{body}<script>{fit}</script></body></html>')
    return html, [row["name"] for row in logos]
