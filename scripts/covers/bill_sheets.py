"""The two-sheet covers of the News Bill look: the design of the 51 Substack covers that have been live on home.makeyourmindup.ai
since 28 December 2026 (krishanraja/makeyourmindup, apps/cover/substack-kit/look/LOOK.md), drawn from this engine's own templates.

Two flat sheets meet at the series' own edge: a torn receipt for follow.the.money, a lifted lid for under.the.hood, a platform gap for
mind.the.gap. The short headline stands on the first. The second shows the best thing the piece has, in this order:

1. `person`: somebody the story is about, in a licensed photograph, with their name and the photograph's credit;
2. `source`: a framed piece of the real source page, with the outlet and its date, under the company's mark where there is one;
3. `marks`: the marks of the companies the piece names, each in one ink.

A piece with none of them shows its own licensed still there (`photo`), and one with nothing at all is the headline alone between two
rules. The Substack cover is always one of these, 1800 x 1200. A piece with no picture has the `marks` page on YouTube, on the tall cover
and on the carousel's first slide too, so it is not left without covers.

Every line, mark, name and credit drawn here goes on the set's cards (claims). Nothing here is a second renderer: the lines are fitted by
bill-fit.js, the pictures placed by its one rule, and the marks drawn from the piece's own logo files."""
from html import escape
import math
import re

from PIL import Image

import bill_cards
import bill_picture
import bill_records
import bill_truth
from cover_facts import SERIES, logo_path, own_test, person_eligible, source_entry, still_credit

COLOURS = {"butter": "#FFD84D", "coral": "#FF6A4D", "lilac": "#B7A6FF", "mint": "#7EF0C0", "cream": "#F4EFE4"}
INK = "#0C1512"
OWN = {name: next(key for key, value in COLOURS.items() if value == colour) for name, colour in SERIES.items()}
# The sheet beside each: one the eye parts from it at once. Beside the pale lilac it is never cream, which would leave a tall cover
# with less colour than the 160 px gate asks for.
BESIDE = {"butter": "mint", "coral": "cream", "lilac": "butter", "mint": "cream"}
LIT = {"butter", "mint", "cream"}   # the sheets bright enough for the 160 px gate's light floor: each cover has one of them
GROUNDS = ("person", "source", "marks", "marks-over", "photo")   # marks-over is the article's page: the words above, the marks below
MOST_WORDS = 7
MOST_MARKS = 4
# The box every word, mark, face and framed piece of a Substack cover stays in: a phone keeps y 94 to 1106 and a link preview y 150 to 1050.
SAFE = (72, 162, 1728, 1038)
# Substack lays a play button over the middle of a video post's cover and the running time over its bottom left corner.
BUTTON, VIDEO_FOOT = (900, 600, 178), 985
RECORD = ("artist", "license", "file_page", "share_alike_accepted", "paid_licence")


def art_of(facts):
    return facts.get("image_led") or {}


def is_video(facts):
    """Whether the post is a video one, whose cover Substack lays a play button over. `image_led.substack_post` says so, or the piece's video does."""
    said = art_of(facts).get("substack_post")
    if said not in (None, "video", "article"):
        raise ValueError(f'image_led.substack_post is {said!r}: write "video" or "article"')
    return said == "video" if said else bool(facts.get("video_title") or facts.get("video_length"))


# ---- the sheets and their edge ------------------------------------------------------------------------------------------
def pair(facts, before=None):
    """[the sheet of the words, the sheet beside it], by name. `image_led.sheets` names them. Otherwise the first is the series' own
    colour, or the next one where the last published piece had that: two neighbours in the archive never share a sheet (`before`)."""
    named = art_of(facts).get("sheets")
    if named is not None:
        if (not isinstance(named, list) or len(named) != 2 or named[0] == named[1] or any(name not in COLOURS for name in named) or named[0] == "cream"):
            raise ValueError(f"image_led.sheets is {named!r}: name two of {', '.join(COLOURS)}, the sheet of the words first, which is never cream")
        if not set(named) & LIT:
            raise ValueError(f"image_led.sheets is {named!r}: neither is light enough for the cover to be made out at 160 px. Put {', '.join(sorted(LIT))} beside one of them")
        if before and named[0] == before[0]:
            raise ValueError(f"image_led.sheets puts the words on {named[0]}, as the last published piece did: two covers side by side in the archive never share a sheet. Name another")
        return list(named)
    own = OWN[facts["subchannel"]]
    if before and own == before[0]:
        own = next(name for name in ("butter", "mint", "coral", "lilac") if name != own)
    return [own, BESIDE[own]]


def band(top, under):
    """The platform gap's own two inks. Beside a cream sheet it is lit, or it would be a line and no gap."""
    return (COLOURS["coral" if top == "butter" else "butter"], INK) if under == "cream" else (INK, COLOURS["cream"])


def across(series, width, k, top, under):
    """(the edge where one sheet hangs over the next, its height), `k` times the size it has on a Substack cover. `top` is a sheet's name or "ink"."""
    over, below = COLOURS.get(top, INK), COLOURS[under]
    if series == "follow.the.money":
        high, teeth = round(60 * k), max(6, round(width / (120 * k)))
        step = width / teeth
        drawn = f'<path d="M0 0H{width}' + "".join(f"L{width - (n + .5) * step:.2f} {high}L{width - (n + 1) * step:.2f} 0" for n in range(teeth)) + f'Z" fill="{over}"/>'
    elif series == "under.the.hood":
        high = round(118 * k)
        drawn = f'<path d="M0 0H{width}L0 {high}Z" fill="{over}"/>' + f'<path d="M0 {high}L{width} 0V{high}Z" fill="{INK}"/>'
        if top == "ink":   # under a strip of ink the lid is the strip's own shadow
            drawn = f'<path d="M0 0H{width}V{high}Z" fill="{INK}"/>'
    else:
        high = round(96 * k)
        ground, stripe = band(top, under) if top != "ink" else (INK, COLOURS["butter" if under == "cream" else "cream"])
        drawn = f'<rect width="{width}" height="{high}" fill="{ground}"/><rect y="{high * .21:.1f}" width="{width}" height="{high * .21:.1f}" fill="{stripe}"/>'
    return f'<svg width="{width}" height="{high}" viewBox="0 0 {width} {high}" style="display:block;flex:none;background:{below}">{drawn}</svg>', high


# How far it reaches over a face: the lid leans away from it as it falls.
STANDS = {"follow.the.money": 76, "under.the.hood": 112, "mind.the.gap": 116}
REACH = {"follow.the.money": 60, "under.the.hood": 172, "mind.the.gap": 100}


def upright(series, left, height, k, first, second, top=0, flip=False, width=0):
    """The same edge standing up, over the side of the second sheet or the photograph on it, from `left`. Drawn mirrored where the picture
    stands on the left of a page `width` wide."""
    colour, x = COLOURS[first], 4
    if series == "follow.the.money":
        teeth = max(4, round((height - top) / (120 * k)))
        step = (height - top) / teeth
        drawn = f'<path d="M0 0H{x}' + "".join(f"L{x + 60 * k:.1f} {(n + .5) * step:.2f}L{x} {(n + 1) * step:.2f}" for n in range(teeth)) + f'H0Z" fill="{colour}"/>'
    elif series == "under.the.hood":
        drawn = (f'<path d="M0 0H{x + 162 * k:.1f}L{x + 12 * k:.1f} {height - top}H0Z" fill="{colour}"/>'
                 f'<path d="M{x + 150 * k:.1f} 0L{x} {height - top}H{x + 22 * k:.1f}L{x + 172 * k:.1f} 0Z" fill="{INK}"/>')
    else:
        ground, stripe = band(first, second)
        drawn = f'<rect width="{x + 96 * k:.1f}" height="{height - top}" fill="{ground}"/><rect x="{x + 14 * k:.1f}" width="{20 * k:.1f}" height="{height - top}" fill="{stripe}"/>'
    wide = math.ceil(x + REACH[series] * k)
    at = width - left - wide + x if flip else left - x
    return (f'<svg class="abs" width="{wide}" height="{height - top}" viewBox="0 0 {wide} {height - top}" style="left:{at}px;top:{top}px'
            f'{";transform:scaleX(-1)" if flip else ""}">{drawn}</svg>')


# ---- the words ----------------------------------------------------------------------------------------------------------
def short_line(facts):
    """The lines of a Substack cover's headline: the piece's own for it, or its first headline of seven words or fewer."""
    from cover_facts import lines
    art = art_of(facts)
    wide = art.get("wide_headline") or {}
    given = [[wide["substack"]]] if wide.get("substack") else [lines(facts["cover"]["headline"]), *([[wide["youtube"]]] if wide.get("youtube") else []), lines(facts["thumbs"]["headline"])]
    return next((rows for rows in given if len(" ".join(rows).split()) <= MOST_WORDS), given[0])


def check_short(rows):
    count = len(" ".join(rows).split())
    if count > MOST_WORDS:
        raise ValueError(f'A Substack cover takes {MOST_WORDS} words and this one has {count}: "{" ".join(rows)}". Set image_led.wide_headline.substack to a shorter line, in approved words')


def parts(rows):
    """(what stands above the edge, what stands under it): the headline's last sentence goes under it, where it has more than one."""
    said = re.split(r"(?<=[.?!])\s+", " ".join(rows).strip())
    return (" ".join(said[:-1]), said[-1]) if len(said) > 1 else (said[0], "")


def story(facts):
    """Every word of its own the piece records: its titles, its headlines and its sources."""
    import bill_printed
    said = [facts.get("headline"), facts.get("video_title")]
    for key in ("cover", "thumbs"):
        rows = (facts.get(key) or {}).get("headline")
        said += rows if isinstance(rows, list) else [rows]
    said += (art_of(facts).get("wide_headline") or {}).values()
    return " \n".join(str(line) for line in [*said, *bill_printed.on_file(facts)] if line)


# ---- what the second sheet may show --------------------------------------------------------------------------------------
def marks_of(facts, base, words):
    """[(name, its logo file, what is in doubt)] of the companies whose marks may stand beside `words`, or [] where the piece lists none.

    A headline that names companies takes the marks of those, all of them. One that names none takes the companies of the piece's own list
    (cover.rows), each of which the piece's words must name. `image_led.logo_names` chooses among them. Refused: a company the piece never
    names, a mark that would leave out another company the headline names, and one with no logo on file."""
    import news_bill
    art, cover = art_of(facts), facts.get("cover") or {}
    listed = {}
    for row in [*(cover.get("rows") or []), *(cover.get("strip") or [])]:
        listed.setdefault(row["name"], row)
    chosen = art.get("logo_names")
    if chosen is not None:
        lost = [name for name in chosen if name not in listed]
        if lost:
            raise ValueError(f"image_led.logo_names names {', '.join(lost)}, which cover.rows does not list")
        lead = [listed[name] for name in chosen]
        missed = bill_truth.others_named(words, chosen) if any(bill_truth.named_in(words, name) for name in chosen) else []
    else:
        missed = []
        lead = [row for row in listed.values() if bill_truth.named_in(words, row["name"])]
        strange = bill_truth.others_named(words, [row["name"] for row in lead]) if lead else []
        if strange:
            raise bill_truth.Untrue(f"the headline also names {' and '.join(strange)}, whose mark the piece does not list: add it to cover.rows with its logo, or choose the marks in image_led.logo_names")
        lead = lead or list({row["name"]: row for row in cover.get("rows") or []}.values())
    if not lead:
        return []
    if len(lead) > MOST_MARKS:
        raise ValueError(f"the piece lists {len(lead)} companies and this page takes {MOST_MARKS} marks: choose them in image_led.logo_names")
    names, told, out = [row["name"] for row in lead], story(facts), []
    for row in lead:
        name = row["name"]
        if not bill_truth.named_in(told, name):
            raise bill_truth.Untrue(f"nothing the piece records names {name}, so its mark has no place on this cover")
        if not any(bill_truth.named_in(words, other) for other in names):
            bill_truth.check_mark(words, name, "cover.rows", names)
        file = logo_path(base, row["logo"]) if row.get("logo") else None
        if not file:
            raise ValueError(f"{name} has no logo file at {row.get('logo')}, and logos/SAME-AS.txt names none")
        doubt = None if bill_truth.named_in(words, name) else f"the headline does not name {name}: check that the story is about it"
        left = f"the headline also names {' and '.join(missed)}, whose mark is not on this cover: check that it is fair to show {name}'s without it" if missed else None
        out.append((name, news_bill.one_ink(file), " and ".join(line for line in (doubt, left, bill_truth.check_logo_file(name, file, "cover.rows")) if line) or None))
    return out


def person_of(facts, base):
    """The person of the story as this look may show them: {"file", "record", "credit", "said", "doubt"}, or None where the piece records nobody.
    Refused: anybody who is not eligible (cover_facts.person_eligible), whose licence this look does not take, or whom the story does not name."""
    person = art_of(facts).get("person")
    if not person:
        return None
    if not person_eligible(person, base):
        raise ValueError("image_led.person needs a photograph in the piece's folder with its artist, licence and page on Wikimedia Commons, own_story true, because the story is about them, "
                         "and company_accusation false")
    record = {**{key: person[key] for key in RECORD if person.get(key)}, **({"subject": person["subject"]} if person.get("subject") else {})}
    credit = still_credit(person["image"], record)
    file = (base / person["image"]).resolve()
    if bill_picture.cut_out(file):
        raise ValueError("the person's picture is cut out of its photograph: use the photograph itself")
    if not person.get("subject"):
        raise ValueError(f"image_led.person does not say where the face is. Give it `subject`: {bill_picture.HOW}")
    bill_picture.check(file, record, base)
    told, name, role = story(facts), person["name"], person.get("role") or ""
    doubt = None
    if not re.search(rf"(?<!\w){re.escape(name.split()[-1])}(?!\w)", told, re.I):
        theirs = [key for key in bill_truth.KNOWN if bill_truth.named_in(role, key) and bill_truth.named_in(told, key)]
        if not theirs:
            raise bill_truth.Untrue(f"nothing the piece records names {name}, so the story is not about them")
        doubt = f"the piece names {theirs[0]} and not {name}: check that the story is about them"
    return {"file": file, "record": record, "credit": credit, "said": ", ".join(part for part in (name, role) if part), "doubt": doubt}


def source_piece(facts, base):
    """The framed piece of the source's own page: {"file", "says", "whole", "line", "entry"}, or None where the piece has none on file.
    It is the crop the piece keeps (image_led.proof_capture, or cover.proof.image), with no photograph in it, and the words it shows are on record."""
    art, proof = art_of(facts), (facts.get("cover") or {}).get("proof") or {}
    name = art.get("proof_capture") or proof.get("image")
    if not name or not (base / name).is_file():
        return None
    if art.get("proof_photo_free") is not True:
        raise ValueError("the piece of the source's page is not confirmed to hold no photograph: look at it, and set image_led.proof_photo_free")
    import news_bill
    news_bill.check_source(facts)
    shows = " ".join(str(art.get("proof_shows") or "").split())
    if not shows:
        raise ValueError("image_led.proof_shows is missing: write out the words that can be read in the piece of the source's page, all of them, so they can be compared with it")
    line, entry = news_bill.source_of(facts)
    if own_test(entry):
        raise ValueError("our own test is not a page of somebody else's: show its figure, or the companies' marks")
    wrong = bill_records.speaker_missing(shows, line, art.get("proof_by"), "image_led.proof_by")
    if wrong:
        raise ValueError(f"image_led.proof_caption: {wrong}")
    return {"file": (base / name).resolve(), "says": shows, "line": line, "entry": entry}


def tried(ground, given, *args):
    """(what a ground has to show, why it is refused). Nothing on record is no reason."""
    try:
        return given(*args) or None, None
    except (ValueError, OSError) as error:
        return None, f"{ground}: {str(error).rstrip('.')}"


def pages(facts, base, fmt, words, still=None):
    """([(layout, picture)], [why something the piece records is not shown]): what the second sheet may show, the first choice first."""
    out, why = [], []
    asked = art_of(facts).get("substack_ground") if fmt == "substack" else None
    if asked not in (None, "person", "source", "marks", "photo", "headline"):
        raise ValueError(f"image_led.substack_ground is {asked!r}: it is person, source, marks, photo or headline")
    if fmt == "substack":
        for ground, given in (("person", person_of), ("source", source_piece)):
            has, wrong = tried(ground, given, facts, base)
            out += [(ground, has["file"] if ground == "person" else None)] if has else []
            why += [wrong] if wrong else []
    has, wrong = tried("marks", marks_of, facts, base, words)
    why += [wrong] if wrong else []
    if has:
        out += [("marks-over", None)] if fmt == "substack" and not is_video(facts) else []
        out.append(("marks", None))
    if fmt == "substack" and still is not None:
        out.append(("photo", still))
    if asked:
        out = [row for row in out if row[0].partition("-")[0] == asked]
        if not out and asked != "headline":
            raise ValueError(f"image_led.substack_ground asks for {asked}, and the piece has none this cover may show" + (f" ({'; '.join(why)})" if why else ""))
    return out, why


# ---- the pages ----------------------------------------------------------------------------------------------------------
def logo_row(marks):
    from news_bill import data_uri
    return "".join(f'<div class="logo" role="img" aria-label="{escape(name)}" style="--logo:url({data_uri(file)})"></div>' for name, file, _ in marks)


def credit_lines(text, size, width):
    return 1 if len(text) * size * .5 <= width else 2


def photograph(path, record, room, position=None):
    from news_bill import image_uri
    box = bill_picture.cut_out(path)
    if box:
        return f'<img class="ph cut" src="{image_uri(path)}" data-cut="{",".join(map(str, box))}" data-in="{room}" data-mid>'
    return f'<img class="ph" src="{image_uri(path)}" {bill_picture.attributes(path, record, position)} data-in="{room}">'


def beside(facts, base, fmt, layout, picture, sheets, size):
    """What fills the page with the words beside the second sheet: the geometry, the edge, and the sheet's own blocks."""
    from news_bill import image_uri, picture_record, typeset
    width, height = size
    series, video, flip = facts["subchannel"], fmt == "substack" and is_video(facts), art_of(facts).get("flip") is True
    substack = fmt == "substack"
    k = 1 if substack else .6
    reach = math.ceil(REACH[series] * k)
    left, foot = (960 if video else 1000, VIDEO_FOOT if video else SAFE[3]) if substack else (664, height - 84 - 36)
    edge_x, top = (SAFE[0], SAFE[1]) if substack else (44, 36)
    column = 636 if video else left - edge_x - (80 if substack else 60)
    block = width - left
    at = lambda x, wide: width - x - wide if flip else x   # the same place on the page, mirrored
    pane = lambda inner, x, wide, y, high, more="": f'<div class="abs" style="left:{at(x, wide)}px;top:{y}px;width:{wide}px;height:{high}px;{more}">{inner}</div>'
    room, under, art, marks = foot - top, "", "", None
    ground = f'<div class="abs" style="left:{at(left, block)}px;top:0;width:{block}px;height:{height}px;background:{COLOURS[sheets[1]]}"></div>'
    if layout in ("person", "photo"):
        if layout == "person":
            person = person_of(facts, base)
            record, said, credit, position = person["record"], person["said"], person["credit"]["line"], None
        else:
            record = picture_record(facts, base, picture, fmt)
            whose = still_credit(picture.name, {key: value for key, value in record.items() if key not in ("file", "src")})
            said, credit = "", whose["line"] if whose.get("file_page") else ""
            position = (art_of(facts).get("positions") or {}).get(fmt)
        rows = credit_lines(credit, 44, column) if credit else 0
        words = (62 * 1.12 if said else 0) + rows * 52
        room -= math.ceil(words + 48) if words else 0
        if said:
            under += f'<div class="slab" data-field="person\'s name" data-fit="62" data-min="44" style="height:70px;line-height:1.12;letter-spacing:-.015em;font-weight:800">{escape(typeset(said))}</div>'
        if credit:
            under += f'<div class="slab bal" data-field="photo credit" data-fit="44" data-min="30" style="height:{rows * 52}px;line-height:1.16;letter-spacing:-.01em;font-weight:600">{escape(typeset(credit))}</div>'
        marks = tried("marks", marks_of, facts, base, " ".join(short_line(facts)))[0] if layout == "person" else None
        if marks:
            room -= 236
            under = f'<div data-marks data-at="left" style="height:180px;margin:0 0 56px">{logo_row(marks)}</div>' + under
        # The photograph starts where the link preview's crop does, so a crop never cuts a face. Its subject stands clear of the edge.
        # An object cut out of its photograph has the whole sheet, so it stands inside the crop at the top as well.
        cut = bill_picture.cut_out(picture)
        hold = [SAFE[1] if cut else 0, SAFE[0], height - SAFE[3], STANDS[series]]
        if flip:
            hold[1], hold[3] = hold[3], hold[1]
        shown = photograph(picture, record, ",".join(map(str, hold)), position)
        art = pane(shown, left, block, 0 if cut else top, height - (0 if cut else top), f"overflow:hidden;background:{COLOURS[sheets[1]]}")
        ground = ground if cut else ""
        edge = upright(series, left, height, k, *sheets, top=0 if cut else top, flip=flip, width=width)
    else:
        edge = upright(series, left, height, k, *sheets, flip=flip, width=width)
        inside = left + reach + (56 if substack else 40)
        wide = width - edge_x - inside
        if layout == "source":
            piece = source_piece(facts, base)
            with Image.open(piece["file"]) as image:
                across_, down = image.size
            rule, pad, line = 10, 24, 46
            drawn = min(wide - 2 * (rule + pad), across_, 560 * across_ / down)
            tall = drawn * down / across_
            marks = (tried("marks", marks_of, facts, base, " ".join(short_line(facts)))[0] or [])[:2]
            art = pane(
                (f'<div data-marks data-at="left" style="flex:0 1 230px;width:{wide}px;margin-bottom:72px">{logo_row(marks)}</div>' if marks else "")
                + f'<div data-region="proof" style="flex:none;width:{drawn + 2 * (rule + pad):.0f}px;border:{rule}px solid {INK};padding:{pad}px;background:{bill_picture.ground_of(piece["file"])}">'
                  f'<img src="{image_uri(piece["file"])}" style="display:block;width:{drawn:.1f}px;height:{tall:.1f}px"></div>'
                + f'<div class="slab bal" data-field="source line" data-fit="{line}" data-min="30" style="flex:none;height:{58 * credit_lines(piece["line"], line, wide)}px;margin-top:22px;line-height:1.16;letter-spacing:-.01em;font-weight:650">{escape(typeset(piece["line"]))}</div>',
                inside, wide, top, foot - top, "display:flex;flex-direction:column;justify-content:center;align-items:flex-start;")
        else:
            marks = marks_of(facts, base, words_of(facts, fmt))
            art = pane(f'<div data-marks data-gap="{72 if substack else 44}" data-most="{430 if substack else 300}" style="width:100%;height:100%">{logo_row(marks)}</div>', inside, wide, top, foot - top)
    return {"art": ground + art + edge, "column": column, "column_x": at(edge_x, column), "top": top, "high": foot - top, "room": room, "under": f'<div style="flex:none;margin-top:auto">{under}</div>' if under else "",
            "align": "flex-start" if layout == "person" else "center", "names": [name for name, _, _ in marks or []], "button": '<div data-button="{},{},{}"></div>'.format(*BUTTON) if video else ""}


def words_of(facts, fmt):
    import news_bill
    return " ".join(news_bill.headline_rows(facts, fmt, "object")[0])


def page(facts, base, fmt, layout, picture, size, rows, fixed):
    """(the page's template, its values with `names`, the companies whose marks are on it)."""
    from news_bill import bill
    sheets = pair(facts)
    first, second = (COLOURS[name] for name in sheets)
    data = {"first": first, "second": second, "names": [], "headline_rows": bill(rows if fixed or (fmt in ("vertical", "carousel") and len(rows) > 1) else [" ".join(rows)])}
    if layout == "headline":
        return "headline-substack.html", data
    if fmt in ("substack", "youtube") and layout != "marks-over":
        return f"sheets-{fmt}.html", {**data, **beside(facts, base, fmt, layout, picture, sheets, size)}
    marks = marks_of(facts, base, " ".join(rows))
    data.update(marks=logo_row(marks), names=[name for name, _, _ in marks])
    series = facts["subchannel"]
    if layout == "marks-over":
        above, under = parts(rows)
        # The words under the edge stand beside the marks, on the other side of them from one post to the next.
        data.update(above=bill([above]), edge=across(series, size[0], 1, *sheets)[0], order="1" if art_of(facts).get("flip") is True else "3",
                    under=(f'<div data-under style="flex:0 0 800px;order:$order;height:100%;display:flex;align-items:center"><div class="bill fit hl" style="width:800px;height:100%" data-bill data-last data-tall data-alike=".6" data-wrap="3" '
                           f'data-max="420" data-min="110" data-gap="30" data-least=".85" data-snap=".85">{bill([under])}</div></div>'.replace("$order", "1" if art_of(facts).get("flip") is True else "3")) if under else "")
        return "sheets-over-substack.html", data
    if fmt == "vertical":
        return "sheets-vertical.html", {**data, "edge": across(series, size[0], .7, "ink", sheets[1])[0]}
    from news_bill import photo_first
    turned = photo_first(facts)
    return "sheets-carousel.html", {**data, "edge": across(series, size[0], .7, *(reversed(sheets) if turned else sheets))[0],
                                    "words_order": "3" if turned else "1", "marks_order": "1" if turned else "3"}


def calmer(html):
    """The same page with its marks, and the words that stand beside them under an edge, a step smaller each time: two rows of large
    shapes can be too busy at stamp size (the 160 px gate), and the first step that is not is kept."""
    steps = [(.9, 800), (.9, 740), (.9, 680), (.8, 680), (.8, 620), (.7, 680), (.7, 620), (.7, 560), (.6, 560), (.5, 520)] if "data-under" in html else [(share, 800) for share in (.9, .8, .72, .64, .56, .48, .4)]
    for share, words in steps:
        page = re.sub(r'data-most="(\d+)"', lambda m: f'data-most="{round(int(m[1]) * share)}"', html)
        yield re.sub(r'(data-under style="flex:0 0 |width:)800px', lambda m: f"{m[1]}{words}px", page)


# ---- what a named reader compares ----------------------------------------------------------------------------------------
def claims(facts, base, fmt, layout, names):
    """(the cards, what is in doubt) of everything the second sheet shows. The photograph's own card is made with every other picture's."""
    import news_bill
    cards, doubts = [], []
    if names:
        known = {name: doubt for name, _, doubt in marks_of(facts, base, words_of(facts, fmt))}
        for name in names:
            cards.append(bill_cards.card("mark", name, doubts=[known.get(name)] if known.get(name) else [], adds=[name]))
            doubts += [f"{fmt}: {known[name]}"] if known.get(name) else []
    if layout == "source":
        piece = source_piece(facts, base)
        cards.append(bill_cards.card("quote", piece["says"], art_of(facts).get("proof_sentence") or piece["says"], *source_entry(piece["entry"]), credit=news_bill.typeset(piece["line"]),
                                     got=bill_records.got_line(piece["entry"]), page=words_of(facts, fmt),
                                     seen="a piece of the page itself, framed: these are all the words in it, and nothing beside it on the page changes what it means"))
    if layout == "person" and (doubt := person_of(facts, base)["doubt"]):
        doubts.append(f"{fmt}: {doubt}")
    return cards, doubts
