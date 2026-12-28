"""Resolve cover artwork from one piece's editorial facts."""
import colorsys
from datetime import date
import hashlib
from html import unescape
import json
from pathlib import Path
import re
from urllib.parse import urlsplit

from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
FAMILIES = {"wide": ("portrait", "evidence", "number", "object"),
            "vertical": ("portrait", "receipt", "figure")}
# What a look adds to a system. The News Bill's tall covers of a piece with no picture are the marks of the companies it names.
LOOK_FAMILIES = {"vertical": ("marks",)}
SERIES = {"mind.the.gap": "#FF6A4D", "under.the.hood": "#B7A6FF",
          "follow.the.money": "#FFD84D"}
LICENSE = re.compile(r"(?:public domain|cc0(?: 1\.0)?|cc by(?:-sa)?(?: [1-4]\.0| 2\.5)?)", re.I)


# The licences a picture may carry, each as its page names it. The list is whole: a licence passes only when it is one of
# these and nothing else, because a word beside it ("CC0, claim disputed", "Public domain (published 1931, renewal unclear)")
# makes it a licence nobody has. A date or a doubt goes to the person choosing the picture, never into this field.
LICENCES = {name.casefold(): name for name in (
    "Public domain", "Public Domain Mark 1.0", "CC0", "CC0 1.0", "CC0 1.0 Universal", "CC BY 1.0", "CC BY 2.0", "CC BY 2.5", "CC BY 3.0", "CC BY 4.0",
    "CC BY 3.0 Unported", "CC BY 4.0 International")}
# What is made from one of these must carry its licence, so it also needs Krish's own words in share_alike_accepted.
SHARE_ALIKE = {name.casefold(): name for name in ("CC BY-SA 1.0", "CC BY-SA 2.0", "CC BY-SA 2.5", "CC BY-SA 3.0", "CC BY-SA 4.0")}
# NASA gives no licence and calls nothing public domain. It sets terms, so its pictures are recorded by the name of those terms, and
# only from a page of its own: "generally are not subject to copyright in the United States", NASA named as the source, no endorsement.
NASA = "NASA media usage guidelines"
NASA_TERMS = ("NASA's guidelines say its pictures generally are not subject to copyright in the United States, that NASA should be named as the source, and that one "
              "showing a NASA logo or a NASA employee may need clearance on a cover: check that this one shows neither, and that nothing beside it reads as NASA's approval")
# What the license field may say of a picture that was bought, beside a whole paid_licence record. It is never editorial use.
BOUGHT = {"paid licence": "", "royalty free": "", "royalty-free": ""}
# Everything a picture's record may say. A field nobody reads is a doubt nobody sees.
PICTURE_FIELDS = {"file", "src", "subject", "backdrop", "position", "cutout", "artist", "license", "file_page", "made_for", "paid_licence", "share_alike_accepted", "shows"}
RIGHTS = re.compile(r"rights reserved|\u00a9|\(c\)|copyright|licen[cs]e|editorial use|permission|disput|unclear|unknown|unconfirmed|claimed", re.I)
# Why the commonest others are refused, said plainly. This list refuses nothing by itself: what is not in LICENCES is refused.
WHY_NOT = (
    (re.compile(r"\bnc\b|non.?commercial", re.I), "allows no commercial use, and this channel is a business"),
    (re.compile(r"\bnd\b|no.?deriv", re.I), "allows no changed copies, and a cover crops the picture and prints words over it"),
    (re.compile(r"editorial", re.I), "is for editorial use only, and a cover promotes the channel"),
    (re.compile(r"rights reserved|\u00a9|\(c\)|copyright", re.I), "keeps all its rights, so nobody has said this cover may use it"),
    (re.compile(r"\bsa\b|share.?alike", re.I), "is a share-alike licence written another way: write it as its page does, for example CC BY-SA 4.0"),
    (re.compile(r"^cc.?by\W*$", re.I), "names no version: write it as its page does, for example CC BY 4.0"),
    (re.compile(r"public domain|\bpd\b|cc0|cc.?by", re.I), "has other words beside the licence's own name, and those words are a doubt. Write the name alone, as its page gives it"),
)


class Wrong(ValueError):
    """Everything wrong with a piece at once: `reasons` holds each, and the text holds them all."""

    def __init__(self, reasons):
        self.reasons = list(dict.fromkeys(reasons))
        super().__init__("; ".join(self.reasons))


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


MONTHS = {name: n for n, name in enumerate("jan feb mar apr may jun jul aug sep oct nov dec".split(), 1)}
WHEN = re.compile(r"(?:\b(\d{1,2})(?:st|nd|rd|th)?\s+(?:of\s+)?)?\b(jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|june?|july?|aug(?:ust)?|sept?(?:ember)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)\b\.?(?:\s+(\d{1,2})(?:st|nd|rd|th)?(?!\d))?(?:,?\s+(\d{4})\b)?", re.I)
ISO = re.compile(r"(?<![\d-])((?:19|20)\d\d)-(\d{1,2})(?:-(\d{1,2}))?(?:T[\d:.]+(?:Z|[+-]\d\d:?\d\d)?)?(?![\d-])")
# 09/04/2026 is April to one reader and September to another.
TWO_WAYS = re.compile(r"(?<![\d/.-])\d{1,4}[/-]\d{1,2}[/-]\d{1,4}(?![\d/-])")
# Words that say what kind of thing a source is, never whose it is.
KINDS = {"the", "a", "an", "our", "own", "via", "per", "from", "newsroom", "blog", "website", "page", "launch", "data", "filing", "official"}


def _dates(text):
    """([(day, month, year)] a line names, the line without them). Each part is None where the line leaves it out. A year
    alone counts as one. "2026-04-09" is read whole. A date that two readers would read as two days is a ValueError."""
    found, rest = [], text
    for hit in ISO.finditer(text):
        year, month, day = (int(part) if part else None for part in hit.groups())
        try:
            date(year, month, day or 1)
        except ValueError:
            raise ValueError(f'"{hit.group()}" is not a day in any calendar') from None
        found.append((day, month, year))
        rest = rest.replace(hit.group(), " ", 1)
    unsure = TWO_WAYS.search(rest)
    if unsure:
        raise ValueError(f'the date "{unsure.group()}" is one day to one reader and another to the next: write it as 2026-04-09 or 9 April 2026')
    for hit in WHEN.finditer(rest):
        day, month, after, year = hit.groups()
        if day or after or year:   # "May" with nothing beside it is a word
            day, month = int(day or after) if day or after else None, MONTHS[month[:3].casefold()]
            try:
                date(int(year or 2024), month, day or 1)
            except ValueError:
                raise ValueError(f'"{hit.group().strip()}" is not a day in any calendar') from None
            found.append((day, month, int(year) if year else None))
            rest = rest.replace(hit.group(), " ", 1)
    if not found:
        for year in re.findall(r"\b(?:19|20)\d\d\b", text):
            found.append((None, None, int(year)))
            rest = rest.replace(year, " ", 1)
    return found, rest


def _names(text):
    """The words of an outlet's name, without the ones that only say what kind of page it is."""
    words = re.findall(r"[^\W_]+(?:[.&][^\W_]+)*", re.sub(r"['\u2019]s\b", "", text.casefold()))
    return frozenset(word for word in words if word not in KINDS) or frozenset(words)


# The publication's own test is a source like any other, with the file that records it in place of a web address:
# {"test": what was tested, "date": "23 October 2026", "by": who ran it, "file": its place in this repository, "sha256": of that file}.
OWN_TEST = ("test", "date", "by", "file", "sha256")


def sha_of_text(path):
    """The sha256 of a text file as git keeps it, so a Windows checkout gives the same one."""
    return hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def own_test(entry):
    """Whether an entry of `sources` is a test of the publication's own."""
    return isinstance(entry, dict) and "test" in entry


def own_test_problem(entry):
    """Why the record of the publication's own test cannot stand as a source, or None. The file it names is the one that was
    recorded, to the byte, so a result changed afterwards is no longer the result."""
    missing = [key for key in OWN_TEST if not str(entry.get(key) or "").strip()]
    if missing:
        return f"is the publication's own test and leaves out {', '.join(missing)}: it needs test (what was tested), date, by (who ran it), file (its record in this repository) and sha256 (of that file)"
    try:
        dates, words = _dates(str(entry["date"]))
    except ValueError as error:
        return str(error)
    if len(dates) != 1 or None in dates[0] or re.search(r"\w", words):
        return f'has the date "{entry["date"]}": write the day the test was run in full, 23 October 2026'
    if len(re.findall(r"[^\W\d_]", str(entry["by"]))) < 3:
        return f'was run by "{entry["by"]}", which names nobody'
    path = (ROOT / str(entry["file"])).resolve()
    if not path.is_relative_to(ROOT) or not path.is_file():
        return f'names {entry["file"]}, which is no file of this repository: commit the record of the test, and name it from the top of the repository'
    digest = sha_of_text(path)
    if digest != entry["sha256"]:
        return f'names {entry["file"]}, which has changed since it was recorded (its sha256 is {digest}): read it again, then record the new sha256'
    return None


def own_test_says(entry, line):
    """Whether the file of the publication's own test holds this line, word for word. Case, marks and line breaks aside."""
    try:
        text = (ROOT / str(entry["file"])).read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return False
    plain = lambda said: " ".join(re.findall(r"\w+", unescape(re.sub(r"<style.*?</style>|<script.*?</script>|<[^>]+>", " ", said, flags=re.S | re.I)).casefold()))
    return f" {plain(line)} " in f" {plain(text)} "


def source_entry(entry):
    """(what the piece recorded for a source, its address) from one entry of `sources`, a pair or an object."""
    if own_test(entry):
        return f"Our own test, {entry.get('date')}: {entry.get('test')}, run by {entry.get('by')}", str(entry.get("file") or "")
    if isinstance(entry, dict):
        said = [entry.get(key) for key in ("title", "name", "label") if entry.get(key)]
        head = ", ".join(str(entry[key]) for key in ("producer", "publisher", "date", "published") if entry.get(key))
        return ": ".join([part for part in (head, said[0] if said else "") if part]), str(entry.get("url") or "")
    if isinstance(entry, (list, tuple)):
        return str(entry[0]) if entry else "", str(entry[1]) if len(entry) > 1 else ""
    return str(entry or ""), ""


# Addresses kept back for examples and tests, and the marks people leave where an address is still to come.
NOBODYS = re.compile(r"(?:^|\.)(?:example(?:\.(?:com|org|net|edu))?|test|invalid|localhost|local)$|^(?:127\.|0\.0\.0\.0|\[?::1)|^(?:www\.)?(?:yoursite|yourdomain|website|domain|url|link)\.\w+$")
TO_COME = re.compile(r"(?:x{2,}|tbd|tbc|to-?do|placeholder|url|\.{2,}|\u2026)", re.I)


def stand_in(address):
    """Why an address on record is no page anybody can open, or None. A record once named "weraveyou.com/x" as the source of a quote,
    and every check passed it, because it looks like an address."""
    parts = urlsplit(str(address or ""))
    if parts.scheme not in ("http", "https"):
        return None
    if not parts.hostname or "." not in parts.hostname.strip(".") or ".." in parts.netloc or NOBODYS.search(parts.hostname):
        return "which stands in for the page and is nobody's site. Record the address of the page itself"
    way = re.sub(r"\.(?:html?|pdf|php|aspx?)$", "", parts.path.strip("/"), flags=re.I)
    # One letter is a stand-in where it is the whole path. Deeper in, it can be a real page: "/wiki/X", "/section/6".
    if len(way) == 1 and not parts.query or TO_COME.fullmatch(way.rpartition("/")[2]):
        return "which stands in for the page: its last part names nothing. Record the address of the page itself"
    return None


def source_mismatch(line, entry, by=None):
    """Why the outlet and date printed beside a quote are not the named source's own, or None when they agree.

    `sources` records a source as "Fortune, 9 April 2026: <its title>". The line under a quote must name that publisher
    and no other date. A part of the line that is not the publisher ("Amazon memo, via CNBC") must be words of the entry, or the
    name the piece records for whoever is speaking (`by`), which an entry seldom holds and a person is asked about (unnamed_in)."""
    title, _ = source_entry(entry)
    if not title:
        return "the piece records nothing about this source, so its outlet and date cannot be checked"
    start = title.partition(":")[0] if ":" in title else title
    try:
        dates, named = _dates(line)
        plain = _dates(title)[1]
        # The date is the one the entry opens with, or the one it ends on in brackets or after a comma. One inside its
        # title is a day the story is about, and is nobody's date of publication.
        closing = re.search(r"[,(]\s*([^,(]*\d{4})\)?\.?$", title)
        ended = _dates(closing[1]) if closing else ([], "")
        known = _dates(start)[0] or ([] if re.search(r"\w", ended[1]) else ended[0])
    except ValueError as error:
        return str(error)
    for day, month, year in dates:
        if any(all(mine is None or mine == its for mine, its in zip((day, month, year), other)) for other in known):
            continue
        if any(all(mine is None or its is None or mine == its for mine, its in zip((day, month, year), other)) for other in known):
            return f'the date in "{line}" says more than the source\'s own entry does ("{title}"): record the full date in the entry, from the page'
        if not known:
            return f'the date in "{line}" cannot be checked, because the source\'s own entry records none ("{title}")'
        return f'the date in "{line}" is not one the source\'s own entry gives ("{title}")'
    if known and not dates:
        return f'"{line}" leaves out the date the source\'s own entry gives ("{title}")'
    # A comma inside brackets or a date parts nothing: the dates are already gone.
    parts = [_names(part) for part in re.split(r"[,()]", named) if re.search(r"\w", part)]
    if not parts:
        return f'"{line}" names no publisher'
    head, colon, _ = plain.partition(":")
    whole = _names(plain) | {word for part in re.split(r"[,()]", plain) for word in _names(part)}
    publishers = [_names(part) for part in re.split(r"[,()]", head) if re.search(r"\w", part)]
    if colon or len(publishers) == 1 and len(publishers[0]) <= 4:
        owned = any(part in publishers for part in parts)
    else:   # a description, with no publisher before a colon: "Character.AI bankruptcy motion, US Bankruptcy Court, ..."
        owned = parts[0] <= whole
    if not owned:
        return f'"{line}" does not name the publisher the source\'s own entry names ("{title}")'
    speaker = {word for part in re.split(r"[,()]", _dates(str(by or ""))[1]) for word in _names(part)}
    strange = sorted(word for part in parts for word in part - whole - speaker if part not in publishers)
    if strange:
        return f'"{line}" says "{" ".join(strange)}", which the source\'s own entry does not ("{title}")'
    return None


def unnamed_in(by, entry):
    """What to tell a person whose card signs a quote with somebody its source's entry does not name, or None."""
    lacks = {word for part in re.split(r"[,()]", str(by or "")) for word in _names(part)} - _names(re.sub(r"[,():]", " ", source_entry(entry)[0]))
    said = " ".join(line for line in ((entry.get("facts") or []) if isinstance(entry, dict) else []) if isinstance(line, str))
    if by and lacks - _names(re.sub(r"[,():]", " ", said)):
        return f"the line under the quote names {by}, and nothing recorded from the source does: check that the page gives these words to them"


# First words of company names that are also plain words, so on their own they name nobody.
COMMON = {"make", "open", "next", "general", "first", "good", "best", "united", "universal", "american", "national", "world",
          "black", "blue", "red", "stability", "character", "square", "block", "scale", "figure", "notion"}


def names_company(words, name):
    """Whether these words name this company: its whole name, or the part of it people say ("Warner" of Warner Music Group)."""
    said = re.sub(r"['\u2019]s\b", "", words.casefold())
    whole = re.sub(r"\s+", " ", name.casefold()).strip()
    first = whole.split(" ")[0]
    parts = {whole} | ({first} if len(first) > 3 and first not in COMMON else set())
    return any(re.search(rf"(?<![^\W_]){re.escape(part)}(?![^\W_])", said) for part in parts)


def compare_line(words, line, entry):
    """The sentence that has a person compare a typed quote with its source: nothing here can read the page."""
    return f'compare these words with the source: "{" ".join(words.split())}" printed as {line}, from {source_entry(entry)[1] or "a source with no address"}'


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
    """What stands behind a picture: {"line", "file_page", "license"} for somebody's work, {"line", "made_for"} for one made
    for the piece. Refused: a picture nobody can account for, a licence that is not exactly one of LICENCES (or bought, or
    share-alike with Krish's own words), and a record with a field nobody reads. A picture made for the piece that also
    names a licence is somebody's work, and is held to both."""
    record, file = dict(record or {}), Path(name).name
    strange = sorted(set(record) - PICTURE_FIELDS)
    if strange:
        raise ValueError(f"The record of the picture {file} says {', '.join(strange)}, which nothing here reads: a picture's record is its artist, license and "
                         "file_page, or made_for. Take the rest out, or do not use the picture.")
    made, artist, licence, page = (str(record.get(k) or "").strip() for k in ("made_for", "artist", "license", "file_page"))
    if made and not (licence or page or record.get("paid_licence")):
        if len(made.split()) < 2 or RIGHTS.search(made + " " + artist):
            raise ValueError(f'made_for says who made the picture {file} for this piece and how, in words. "{made}" does not.')
        return {"line": f"Made for this piece: {made}", "made_for": made}
    named = LICENCES.get(" ".join(re.sub(r"^cc[ -]by[ -](?=[1-4]\.\d)", "CC BY ", licence, flags=re.I).split()).casefold())
    paid = paid_licence(file, record)
    if paid and (not licence or " ".join(licence.split()).casefold() in BOUGHT):
        named = licence = f"licensed from {paid['from']}"
    if not (artist and licence and urlsplit(page).scheme == "https"):
        raise ValueError(f"No licence is on record for the photograph {file}: give its artist, license and "
                         "file_page beside it (NEWS-BILL.md, \"Photographs\"), or made_for when it was made for this piece.")
    if re.fullmatch(r"(?:the )?(?:unknown|anonymous|n/?a|none|not known|various|-)(?: (?:artist|author|photographer|maker))?\.?", artist, re.I) or RIGHTS.search(artist):
        raise ValueError(f'The artist on record for the picture {file} is "{artist}", which credits nobody: name the artist, or the collection that holds it.')
    share = SHARE_ALIKE.get(" ".join(licence.split()).casefold())
    if share and not str(record.get("share_alike_accepted") or "").strip():
        raise ValueError(f"The photograph {file} is {licence}, so whatever is made from it must be shared under "
                         "the same licence. Use one in the public domain, under CC0 or CC BY, or licensed; or give "
                         "Krish's own words accepting it, with their date, in share_alike_accepted.")
    named = named or share
    if " ".join(licence.split()).casefold() == NASA.casefold():
        if not nasa_page(page) or not re.match(r"NASA\b", artist):
            raise ValueError(f"The photograph {file} is recorded under {NASA}, which covers a picture on NASA's own pages alone: give its page on nasa.gov, and NASA first in artist.")
        named = NASA
    if not named:
        why = next((said for shape, said in WHY_NOT if shape.search(licence)), "is not one this look knows")
        raise ValueError(f"The licence of the photograph {file} ({licence}) {why}. Use a photograph in the public "
                         "domain, under CC0, or under CC BY with its version; or buy one and record the licence in "
                         "paid_licence (from, reference, date).")
    return {"line": f"Photo: {artist}, {named}", "file_page": page, "license": named, **({"made_for": made} if made else {}),
            **({"paid_licence": paid} if paid else {})}


def nasa_page(address):
    """Whether an address is a page of NASA's own."""
    host = (urlsplit(str(address or "")).hostname or "").casefold()
    return host == "nasa.gov" or host.endswith(".nasa.gov")


def picture_terms(credit):
    """What a person must look for in a picture used on its owner's terms and not under a licence, or ""."""
    return NASA_TERMS if credit.get("license") == NASA else ""


def picture_line(credit):
    """The line that has a person open a picture's page, or ask who made it."""
    if credit.get("file_page"):
        return f'open {credit["file_page"]} and check that it gives this picture as "{credit["line"]}"'
    return f'this picture is recorded as made for the piece ("{credit["made_for"]}"): check that it was, and that nobody else owns it'


def coloured(path):
    """How many of a picture's own pixels show clear colour, by the 160 px gate's measure of one (docs/ve/cards/library/
    thumb_gate.py). A picture is never enlarged, so no page can show more of them than this."""
    with Image.open(path) as image:
        area, small = image.width * image.height, image.convert("RGBA")
    small.thumbnail((320, 320), Image.LANCZOS)
    seen = 0
    for r, g, b, a in small.getdata():
        _, s, v = colorsys.rgb_to_hsv(r / 255, g / 255, b / 255)
        seen += a >= 128 and s >= .35 and v >= .45
    return seen / (small.width * small.height) * area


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
                if prior_receipt.get("sheets"):
                    record["sheets"] = prior_receipt["sheets"]
    if not record:
        return {"families": {}, "source": "No previous image-led family recorded"}
    if isinstance(record, str):
        path = base / record
        prior = read(path)
        if prior.get("status") not in (None, "passed", "published"):
            raise ValueError("The previous published piece must reference a completed cover set.")
        record = {"source": str(record), "families": prior["families"], "date": prior.get("date"), **({"sheets": prior["sheets"]} if prior.get("sheets") else {})}
    families = record["families"]
    if any(k not in FAMILIES or v not in (*FAMILIES[k], *LOOK_FAMILIES.get(k, ())) for k, v in families.items()):
        raise ValueError("Unrecognised family in previous_published.")
    return record


WIDE_QUOTE = 70  # characters: two lines of a wide cover, where the 160 px gate's busy score stays near .38


def quote_too_long(facts):
    """How many characters the quote of a wide News Bill cover is over what one takes, or 0: the piece's own shorter run of it
    (image_led.proof_quote_wide), or the whole of it."""
    said = " ".join(str((facts.get("image_led") or {}).get("proof_quote_wide") or source_quote(facts) or "").split())
    return max(0, len(said) - WIDE_QUOTE)


def wide_still(facts):
    """(file, its record) of the picture a wide cover shows, or (None, None)."""
    stills = (facts.get("image_led") or {}).get("stills") or {}
    return still_entry(stills.get("wide") or stills.get("existing") or facts.get("still"))


def tall_stills(facts):
    """The files a tall cover's picture may be, as the piece records them."""
    stills = (facts.get("image_led") or {}).get("stills") or {}
    return [still_entry(value)[0] for value in (stills.get("vertical"), stills.get("existing"), facts.get("still")) if value]


def marked(facts, base):
    """Whether the piece names a company whose mark can stand on its tall cover (bill_sheets.marks_of)."""
    import bill_sheets
    return bool(bill_sheets.tried("marks", bill_sheets.marks_of, facts, base, " ".join(lines((facts.get("thumbs") or {})["headline"])))[0])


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
        if system == "wide":
            # A wide cover shows the piece's picture whenever it has one, under its number or its headline, turn about where it has
            # both. Without one it is the source's words, and not twice running, or the headline alone (news_bill.wide_layouts).
            if wide_still(facts)[0]:
                return "number" if have_figure and previous.get(system) != "number" else "object"
            return "evidence" if quoted and not quote_too_long(facts) and previous.get(system) != "evidence" else "object"
        # A tall cover opens on a picture. With none, the marks of the companies the piece names stand in its place.
        if system == "vertical" and not any(tall_stills(facts)) and marked(facts, base):
            return "marks"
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
