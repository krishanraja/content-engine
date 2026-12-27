"""Resolve cover artwork from one piece's editorial facts."""
import colorsys
from datetime import date
import json
from pathlib import Path
import re
from urllib.parse import urlsplit

from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
FAMILIES = {"wide": ("portrait", "evidence", "number", "object"),
            "vertical": ("portrait", "receipt", "figure")}
SERIES = {"mind.the.gap": "#FF6A4D", "under.the.hood": "#B7A6FF",
          "follow.the.money": "#FFD84D"}
LICENSE = re.compile(r"(?:public domain|cc0(?: 1\.0)?|cc by(?:-sa)?(?: [1-4]\.0| 2\.5)?)", re.I)


SHARE_ALIKE = re.compile(r"(?:\bsa\b|share.?alike)", re.I)
# The licences a cover's photograph may carry. Anything else is refused, because a cover crops the picture and prints
# words over it, on a channel that earns money.
FREE_LICENCE = re.compile(r"(?:public domain|pd|cc0|cc by [1-4]\.\d)(?:\b.*)?", re.I)
REFUSED_LICENCES = (
    (re.compile(r"\bnc\b|non.?commercial", re.I),
     "allows no commercial use, and this channel is a business"),
    (re.compile(r"\bnd\b|no.?deriv", re.I),
     "allows no changed copies, and a cover crops the picture and prints words over it"),
    (re.compile(r"editorial", re.I),
     "is for editorial use only, and a cover promotes the channel"),
    (re.compile(r"all rights reserved|(?:©|\(c\)|copyright)", re.I),
     "keeps all its rights, so nobody has said this cover may use it"),
    (re.compile(r"unknown|unlicen[cs]ed|not known|none|n/?a|unclear", re.I),
     "is not known, so nobody can say this cover may use it"),
    (re.compile(r"cc.?by(?: ?-?sa)?", re.I),
     "names no version: write it as its page does, for example CC BY 4.0"),
)


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def lines(value):
    items = value if isinstance(value, list) else [value]
    if not items or any(not isinstance(item, str) or not item.strip() for item in items):
        raise ValueError("A required cover-facts headline or figure is empty.")
    return items


def person_eligible(person, base):
    if not person or person.get("own_story") is not True or person.get("company_accusation") is not False:
        return False
    source = urlsplit(person.get("file_page", ""))
    return bool(source.scheme == "https" and source.hostname == "commons.wikimedia.org"
                and source.path.startswith("/wiki/File:") and LICENSE.fullmatch(person.get("license", ""))
                and all(person.get(key) for key in ("name", "artist", "image"))
                and (base / person["image"]).is_file())


def source_quote(facts):
    """The source's own words for a cover that sets its evidence in type (the News Bill look), or None.

    `image_led.proof_quote` when the piece records one. Otherwise the proof's `alt` when it is written as
    "<proof_caption>: <the source's line>", which is how a quoted headline is recorded. A description of a page
    (an alt that does not start with its caption) is not a quote, and is never set as one."""
    art = facts.get("image_led") or {}
    quote = art.get("proof_quote")
    if isinstance(quote, str) and quote.strip():
        return quote.strip()
    proof = (facts.get("cover") or {}).get("proof") or {}
    caption, alt = art.get("proof_caption"), proof.get("alt")
    if isinstance(caption, str) and isinstance(alt, str) and alt.startswith(caption + ": "):
        return alt[len(caption) + 2:].strip() or None
    return None


def logo_path(base, name):
    """A piece's logo file. Where its folder keeps logos/SAME-AS.txt instead of a second copy ("suno.svg:
    docs/plans/.../suno.svg"), the file that line names inside this repository. None when there is neither."""
    file = base / name
    if file.is_file():
        return file
    same = file.parent / "SAME-AS.txt"
    if same.is_file():
        for line in same.read_text(encoding="utf-8").splitlines():
            key, _, target = line.partition(":")
            found = (ROOT / target.strip()).resolve()
            if key.strip() == file.name and target.strip() and found.is_relative_to(ROOT) and found.is_file():
                return found
    return None


def still_entry(value):
    """(file, its record). A still is a path, or an object whose `file` is the path and whose other keys say whose
    photograph it is: artist, license and file_page, or made_for (who made it for this piece, and how)."""
    if isinstance(value, dict):
        return value.get("file"), {k: v for k, v in value.items() if k != "file"}
    return value, None


def paid_licence(name, record):
    """The licence bought for a photograph, or None. It counts only with who sold it, its reference and its date."""
    paid = record.get("paid_licence")
    if paid is None:
        return None
    paid = paid if isinstance(paid, dict) else {}
    sold, reference, bought = (str(paid.get(k) or "").strip() for k in ("from", "reference", "date"))
    try:
        date.fromisoformat(bought)
    except ValueError:
        bought = ""
    if not (sold and reference and bought):
        raise ValueError(f"The paid licence for the photograph {name} is not on record: give paid_licence its from (who sold "
                         "it), its reference (the order or licence number) and its date (like 2026-11-13).")
    return {"from": sold, "reference": reference, "date": bought}


def still_credit(name, record):
    """The credit a photograph's licence asks for, or None for one made for the piece. A photograph nobody can account
    for is refused, and so is any licence but the public domain, CC0, CC BY with its version, or one that was paid for.
    A share-alike one is refused too: what is made from it would have to carry its licence."""
    record = record or {}
    if str(record.get("made_for") or "").strip():
        return None
    artist, licence, page = (str(record.get(k) or "").strip() for k in ("artist", "license", "file_page"))
    paid = paid_licence(Path(name).name, record)
    if paid and not licence:
        licence = f"licensed from {paid['from']}"
    if not (artist and licence and urlsplit(page).scheme == "https"):
        raise ValueError(f"No licence is on record for the photograph {Path(name).name}: give its artist, license and "
                         "file_page beside it (NEWS-BILL.md, \"Photographs\"), or made_for when it was made for this piece.")
    if SHARE_ALIKE.search(licence) and not str(record.get("share_alike_accepted") or "").strip():
        raise ValueError(f"The photograph {Path(name).name} is {licence}, so whatever is made from it must be shared under "
                         "the same licence. Use one in the public domain, under CC0 or CC BY, or licensed; or give "
                         "Krish's own words accepting it, with their date, in share_alike_accepted.")
    why = next((said for shape, said in REFUSED_LICENCES[:3] if shape.search(licence)), None)
    if not why and not paid and not SHARE_ALIKE.search(licence):
        if re.search(r"all rights reserved", licence, re.I) or not FREE_LICENCE.fullmatch(licence):
            why = next((said for shape, said in REFUSED_LICENCES[3:] if shape.search(licence)), "is not one this look knows")
    if why:
        raise ValueError(f"The licence of the photograph {Path(name).name} ({licence}) {why}. Use a photograph in the public "
                         "domain, under CC0, or under CC BY with its version; or buy one and record the licence in "
                         "paid_licence (from, reference, date).")
    return {"line": f"Photo: {artist}, {licence}", "file_page": page, "license": licence,
            **({"paid_licence": paid} if paid else {})}


def colour_share(path, box, position):
    """The share of a cover's `box` (width, height) that would show clear colour once the photograph fills it: the 160 px
    gate's own measure of a coloured pixel (docs/ve/cards/library/thumb_gate.py)."""
    with Image.open(path) as image:
        image = image.convert("RGB")
        scale = max(box[0] / image.width, box[1] / image.height)
        # Rounding can make the crop a hair larger than the picture, which Pillow refuses: it is held to the picture.
        w, h = min(image.width, box[0] / scale), min(image.height, box[1] / scale)
        x, y = max(0, (image.width - w) * position[0] / 100), max(0, (image.height - h) * position[1] / 100)
        crop = (x, y, min(image.width, x + w), min(image.height, y + h))
        small = image.resize((160, max(1, round(160 * box[1] / box[0]))), Image.LANCZOS, box=crop)
    pixels = [colorsys.rgb_to_hsv(r / 255, g / 255, b / 255) for r, g, b in small.getdata()]
    return sum(s >= .35 and v >= .45 for _, s, v in pixels) / len(pixels)


def latest_published(entries, facts):
    before = date.fromisoformat(facts["date"])
    published = [row for row in entries if (row.get("status") == "published" or row.get("published_at"))
                 and date.fromisoformat(row["date"]) < before]
    return max(published, key=lambda row: (row["date"], row.get("published_at") or ""), default=None)


def previous_families(facts, base):
    """Read the latest earlier published record, or the editor's recorded predecessor."""
    art = facts.get("image_led", {})
    record = art.get("previous_published")
    if record is None and art.get("catalogue"):
        record = latest_published(read(base / art["catalogue"]), facts)
    if record is None:
        post = base / "post.json"
        record = read(post).get("previous_published") if post.is_file() else None
    if record is None:
        known = []
        for path in base.parent.glob("*/post.json"):
            row = read(path)
            if row.get("date") and (row.get("published_at") or row.get("status") == "published"):
                known.append(dict(row, folder=path.parent))
        prior = latest_published(known, facts)
        if prior:
            folder = prior["folder"]
            record = {"date": prior["date"], "source": f"{folder.name}/post.json", "families": {}}
            if prior.get("cover_set"):
                prior_receipt = read(folder / prior["cover_set"])
                if prior_receipt.get("status") != "passed":
                    raise ValueError("The preceding published post points to a held cover receipt.")
                record["families"] = prior_receipt["families"]
    if not record:
        return {"families": {}, "source": "No previous image-led family recorded"}
    if isinstance(record, str):
        path = base / record
        prior = read(path)
        if prior.get("status") not in (None, "passed", "published"):
            raise ValueError("The previous published piece must reference a completed cover set.")
        record = {"source": str(record), "families": prior["families"], "date": prior.get("date")}
    families = record["families"]
    if any(k not in FAMILIES or v not in FAMILIES[k] for k, v in families.items()):
        raise ValueError("Unrecognised family in previous_published.")
    return record


def pick(facts, base, system, previous, look="v5"):
    art = facts.get("image_led", {})
    cover = facts.get("cover", {})
    proof = cover.get("proof") or {}
    figure = art.get("figure") or {}
    have_proof = bool(any(proof.get(k) for k in ("page", "html", "pdf", "image")) and proof.get("source"))
    have_figure = bool(figure.get("value") and figure.get("caption") and figure.get("source"))
    supported = {"portrait": person_eligible(art.get("person"), base),
                 "evidence": have_proof, "receipt": have_proof, "number": have_figure,
                 "figure": have_figure, "object": True}
    if look == "news-bill":
        # This look sets evidence from the source's own words, and draws no cover with a face (those stay on v5).
        quoted = bool(source_quote(facts) and proof.get("source"))
        supported.update(portrait=False, evidence=quoted, receipt=quoted)
    for family in FAMILIES[system]:
        if supported[family] and family != previous.get(system):
            return family
    if look == "news-bill" and system == "vertical":
        used = previous.get(system)
        if used not in FAMILIES[system] or not supported[used]:
            raise ValueError("The tall covers need a figure or the source's own words: add image_led.figure (value, caption, source) "
                             "or a proof quote (image_led.proof_quote, with cover.proof.source).")
        raise ValueError(f"The last published piece used the {used} cover on its tall covers, and this piece records nothing for "
                         + ("another: add image_led.figure (value, caption, source)." if used == "receipt" else
                            "another: add the source's own words (image_led.proof_quote, with cover.proof.source)."))
    raise ValueError(f"No supported {system} family differs from the previous {previous.get(system)!r}.")


def generate_still(brief, aspect):
    """Codex supplies a native plate for this slot."""
    raise ValueError(f"A {aspect} still is needed. See the still brief in covers.json.")


def resolve_stills(facts, base, families, briefs):
    art = facts.get("image_led", {})
    stills = {}
    for system, family in families.items():
        if family not in {"object", "number", "figure", "receipt"}:
            continue
        aspect = "16:9" if system == "wide" else "9:16"
        images = art.get("stills", {})
        name, _ = still_entry(images.get(system) or images.get("existing") or facts.get("still"))
        if name and (base / name).is_file():
            stills[system] = (base / name).resolve()
        else:
            subject = art.get("still_subject") or facts["headline"]
            brief = (f"Photograph the specific real object or setting in this story: {subject}. "
                     "Editorial photojournalism in natural light. No people, readable logos or text. "
                     f"Compose natively at {aspect}.")
            briefs.append({"system": system, "aspect": aspect, "brief": brief})
    for row in briefs:
        generated = Path(generate_still(row["brief"], row["aspect"])).resolve(strict=True)
        w, h = map(int, row["aspect"].split(":"))
        with Image.open(generated) as image:
            if image.width * h != image.height * w:
                raise ValueError(f"Generate the {row['system']} still natively at {row['aspect']}.")
        stills[row["system"]] = generated
    return stills
