"""Fill the News Bill cover layouts (docs/ve/cards/library/NEWS-BILL.md). Only the templates supply markup.

The look is opt-in (config/look.json, scripts/look.py). It draws the same facts as v5 under the same output names,
checked by the same gates. What differs from layout.py:

- A headline is an Anton bill: capitals, each line scaled until its ink fills the measure (templates/news-bill/
  bill-fit.js). The words and their line breaks come from cover-facts; a sentence is broken into balanced lines.
- Every other line is Epunda Slab, upright. Emphasis is weight, never a slant or a colour.
- Evidence is the source's own words set in type with a solid block behind the key clause, never a screenshot. A
  piece without quotable source words has no evidence or receipt cover in this look (cover_facts.source_quote).
- The mark is the locked one-line mark in one ink, because type on a colour block is always ink.
- The portrait family is not drawn here: covers with a face stay on v5 until Krish approves a picture of one.
"""
import base64
from datetime import date
from functools import lru_cache
from html import escape
import mimetypes
from pathlib import Path
import re
from string import Template

from cover_outputs import OUTPUTS
from cover_facts import SERIES, lines, read, source_quote

ROOT = Path(__file__).resolve().parents[2]
TEMPLATES = Path(__file__).with_name("templates") / "news-bill"
FONTS = ROOT / "assets/fonts/makeyourmindup"
INK = "#0C1512"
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
    """The locked one-line mark, every part in ink. Nothing is redrawn: only its two colours are set to one."""
    svg = (ROOT / "assets/brand/makeyourmindup/v5/oneline.svg").read_text(encoding="utf-8")
    cream, mint = 'color="#F4EFE4"', 'fill="#7EF0C0"'
    if svg.count(cream) != 1 or mint not in svg:
        raise ValueError("The one-line mark changed. Check how the News Bill sets it in one ink.")
    svg = svg.replace(cream, f'color="{INK}"', 1).replace(mint, f'fill="{INK}"', 1)
    return svg.replace("<svg ", '<svg class="wm" ', 1)


def wordmark_ink():
    """The locked one-line mark exactly as it is, cream and mint, for an ink strip."""
    svg = (ROOT / "assets/brand/makeyourmindup/v5/oneline.svg").read_text(encoding="utf-8")
    return svg.replace("<svg ", '<svg class="wm" ', 1)


def typeset(text):
    """The piece's words with printer's quotes and apostrophes. No other character changes."""
    text = re.sub(r"(^|[\s(\[\u2014\u2013/])\"", "\\1\u201c", text).replace('"', "\u201d")
    return re.sub(r"(^|[\s(\[\u201c])'(?!\d\ds?\b)", "\\1\u2018", text).replace("'", "\u2019")


def bill(rows):
    return "".join(f'<span class="ln">{escape(typeset(row))}</span>' for row in rows)


def data_uri(path):
    kind = mimetypes.guess_type(path.name)[0] or "application/octet-stream"
    return f"data:{kind};base64," + base64.b64encode(path.read_bytes()).decode("ascii")


def image_uri(path):
    return escape(Path(path).resolve(strict=True).as_uri())


def marked(text, clause):
    """The quote with a solid block behind its key clause. The clause must be the quote's own words."""
    text = typeset(text)
    if not clause:
        return escape(text)
    clause = typeset(clause)
    at = text.casefold().find(clause.casefold())
    if at < 0:
        raise ValueError("image_led.proof_mark must be words from the source quote.")
    end = at + len(clause)
    return escape(text[:at]) + f'<span class="mk">{escape(text[at:end])}</span>' + escape(text[end:])


def photo_first(facts):
    """Where the carousel cover's picture sits. A front cover may not look like the slides after it (Krish, 15 Nov 2026;
    config/carousel-layout.json), so its headline starts where theirs do not: at the top for a piece, whose slides open
    lower down, and under the picture for a roundup or a how-to, whose slides open on their headline."""
    order = (facts.get("library") or {}).get("order") or [""]
    return str(order[0]).endswith(("news-item", "howto-step"))


def headline_rows(facts, fmt, family):
    cover, thumbs = facts["cover"], facts["thumbs"]
    art = facts.get("image_led", {})
    if fmt in ("youtube", "substack"):
        chosen = art.get("wide_headline", {}).get(fmt)
        if chosen:
            return [chosen]
    rows = lines((cover if fmt == "substack" else thumbs)["headline"])
    if family == "figure" and art["figure"].get("headline_from") == "cover":
        rows = lines(cover["headline"])
    return rows


def leaner(html):
    """The same page with its slab text a step smaller each time, down to each box's own floor. A bill never changes."""
    for share in (.9, .82, .74, .66, .58):
        steps = []

        def step(match):
            size, floor = int(match[1]), int(match[2])
            steps.append(size * share >= floor)
            return f'data-fit="{max(floor, round(size * share))}" data-min="{floor}"'
        page = re.sub(r'data-fit="(\d+)" data-min="(\d+)"(?! data-room="\d+" data-flush)', step, html)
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
    rows = headline_rows(facts, fmt, family)
    # Substack post covers carry no mark: the publication header above the grid is the one mark (Krish, 3 Dec 2026).
    data = {"series": escape(facts["subchannel"]), "wordmark": "" if fmt == "substack" else wordmark(),
            "wordmark_ink": "" if fmt == "substack" else wordmark_ink(),
            "date": f"{when:%a} {when.day} {when:%b}", "headline": bill(rows),
            "headline_words": escape(typeset(" ".join(rows)))}
    if fmt == "carousel":
        first = photo_first(facts)
        data.update(photo_order="0" if first else "9", text_top="44px" if first else "86px",
                    photo_most="460px" if first else "none",
                    text_foot="84px" if first else "40px")
    if still:
        position = art.get("figure_position" if family in {"figure", "number"} else "still_position", [50, 50])
        # The crops differ by a factor of three, so a piece may say where its subject sits in one format alone.
        x, y = (art.get("positions") or {}).get(fmt, position)
        if not 0 <= x <= 100 or not 0 <= y <= 100:
            raise ValueError("Still position must give x and y percentages between 0 and 100.")
        data.update(still=image_uri(still), position=f"{x}% {y}%")
    logos = []
    if family in ("evidence", "receipt"):
        quote = source_quote(facts)
        if not quote:
            raise ValueError("The News Bill sets evidence from the source's own words, and this piece records none.")
        # On the series colour the block is cream, and with no clause named it sits behind the whole quote: the cover
        # needs that light. On the cream paper of a wide cover a quote with no clause named stays plain.
        clause = art.get("proof_mark") or (quote if family == "receipt" else None)
        data.update(quote=marked(quote, clause),
                    source=escape(typeset(art.get("proof_caption") or cover["proof"]["tag"])))
    if family in ("number", "figure"):
        fig = art["figure"]
        number = lines(fig["value"])
        data.update(figure_lines=bill(number), figure_caption=escape(typeset(fig["caption"])),
                    figure_words=escape(" ".join(number)))
        if family == "figure":
            rows_named = cover.get("rows", [])
            names = art.get("logo_names")
            if names is not None:
                rows_named = [next(row for row in rows_named if row["name"] == name) for name in names]
            lead = rows_named[:1]
            logos = lead
            logo = ""
            if lead and len(number) > 1:
                # The story's company mark beside the figure, in ink, from the piece's own logo file.
                logo = (f'<div class="logo" role="img" aria-label="{escape(lead[0]["name"])}" '
                        f'style="--logo:url({data_uri(base / lead[0]["logo"])});flex:1 1 0;margin-left:64px;height:100%"></div>')
            data.update(figure_lead=bill(number[:1] if len(number) > 1 else number), logo=logo,
                        lead_width="400px" if logo else "100%",
                        figure_rest=("" if len(number) < 2 else
                                     '<div data-box style="margin-top:32px"><div class="bill fit" data-bill '
                                     f'data-max="290" data-min="110" data-gap="24">{bill(number[1:])}</div></div>'))
    body = Template((TEMPLATES / f"{family}-{fmt}.html").read_text(encoding="utf-8")).substitute(data)
    fit = (TEMPLATES / "bill-fit.js").read_text(encoding="utf-8")
    html = (f'<!doctype html><html><head><meta charset="utf-8"><style>:root{{--W:{width}px;--H:{height}px;'
            f'--series:{colour}}}{stylesheet()}</style></head><body>{body}<script>{fit}</script></body></html>')
    return html, [row["name"] for row in logos]
