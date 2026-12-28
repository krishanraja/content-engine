#!/usr/bin/env python3
"""The cards a named reader answers before anything in the News Bill look is filed, and the one gate that asks for them.

Code compares numbers and words (bill_numbers, bill_truth). It cannot tell whether a caption means what its source means. So
every figure, quote and photograph becomes one plain card: how the printed words stand to the source's sentence, first of
all, then both of them with every word that was added or left out marked, the source with its date and link, and the pictures
that print them. A named reader answers each card. An answer is bound to the exact words and the exact sentence by the card's id,
and to the exact pictures by their sha256s, so a changed word or a redrawn picture asks again, and a copy does not.

`gate` is the one question every route out of the working folder asks: a file of this look goes nowhere until its cards are
answered. The routes are listed in docs/ve/cards/library/NEWS-BILL.md ("Every way out"), and tests/news_bill_routes_test.py fails
when one appears that is not on the list.

    python3 scripts/covers/bill_cards.py FOLDER                                   every card, and which are unanswered
    python3 scripts/covers/bill_cards.py FOLDER --page review.html                the same, each card beside its pictures
    python3 scripts/covers/bill_cards.py FOLDER --sit --by "Ada Reed"             one sitting: each open card in turn, y, n or s
    python3 scripts/covers/bill_cards.py FOLDER --answer 3f9a1c20 --by "Ada Reed" --yes
    python3 scripts/covers/bill_cards.py FOLDER --answer 3f9a1c20 --by "Ada Reed" --no "the page says 74 trillion"

FOLDER holds the receipts: covers.json, bill-carousel.json, carousel-receipt.json, or the <file>.bill-cards.json that stands beside
a cut and an article figure. The answers are kept beside them in bill-answers.json. There is no way to answer them all at once: a sitting asks for each card by itself, at a keyboard. The name is typed by the person who read the source, for
themselves. No session, builder or judge answers one, in any name.
"""
import argparse
import base64
import contextlib
from datetime import date
import hashlib
from html import escape
import json
import os
from pathlib import Path
import re
import sys
import zipfile
import zlib

ROOT = Path(__file__).resolve().parents[2]
LOOK = "news-bill"
ANSWERS = "bill-answers.json"
RECEIPTS = ("covers.json", "bill-carousel.json", "carousel-receipt.json")
BESIDE = ".bill-cards.json"   # one file's own receipt: "short.mp4.bill-cards.json"
PICTURES, VIDEOS = (".png", ".jpg", ".jpeg", ".webp"), (".mp4", ".mov", ".m4v")
ASKS = {
    "figure": "Open the source. Does it give this figure for the same thing, over the same time, and in the same direction as the printed words say?",
    "words": "Do the printed words say no more than the recorded sentence and its source do?",
    "number": "No sentence is on record for this number. Is it our own, and does the article give it for the same thing?",
    "quote": "Open the source. Are these this person's own words, in this place, on this date? Does the part that is printed mean what the whole sentence means?",
    "picture": "Open the picture's page. Is this that picture, by that artist, under that licence? Would a stranger name what it shows, and does it belong to the story?",
    "made": "Was this picture made for this piece, and does nobody else own it?",
    "mark": "Is each of these that company's own mark, on a page that is about it?",
    "own": "Is each of these true, and does the article say it?",
    "look": "Look at the picture. Is it right as it stands?",
}
OWN = "Our own words. Nothing has compared these with a source."
NOT_FOUND = "no sentence found"
WORDED = ("figure", "words", "quote")
LISTED = ("own", "mark")   # one card a set, with every line or company of it on a line of its own
LINKED = ("figure", "quote", "picture")   # a claim with somewhere to open; without a link its card says so
NOBODY = re.compile(r"(?:a |an |the |some)?(?:reader|person|human|someone|somebody|anyone|nobody|none|n/?a|me|i|x+|tbd|todo|test|unknown|name|editor|session|agent|ai"
                    r"|(?:the |a )?(?:claude|codex|chatgpt|gpt|gemini|builder|judge|reviewer|assistant|bot)(?: (?:session|agent|code|cowork|opus|sonnet|haiku|builder|judge|reviewer|ai|bot|\d)\b.*)?)\W*", re.I)


def _when(source):
    from cover_facts import _dates
    try:
        found = _dates(source.partition(":")[0])[0] or _dates(source)[0]
    except ValueError:
        found = []
    day, month, year = found[0] if found else (None, None, None)
    return "-".join(f"{part:02d}" for part in (year, month, day) if part)


def _front_page(link):
    """What to say of an address that is only an outlet's front page, where nobody will find the sentence."""
    from urllib.parse import urlsplit
    parts = urlsplit(link)
    if parts.scheme in ("http", "https") and not parts.path.strip("/") and not parts.query:
        return "the address on record is only the front page of the site. Find the page itself, and record its address"
    return None


def card(kind, printed, recorded=None, source="", link="", doubts=(), adds=(), also=(), credit="", labels=(), lines=(), got=None, page="", seen="", near=None, nearest="The article"):
    """One claim of one picture. `recorded` is the whole sentence the piece records for it, or None when it records none. `also` is
    [(sentence, source, link)] for each further sentence its words lean on. What was added and what was left out is worked out
    here, by comparing the words (bill_truth.wording), and is never typed. `credit` is the line printed to sign a quote or a picture,
    `labels` are the short words drawn round a figure (the ends of its scale), and `lines` the lines of a card that lists them. `got` is
    (how the recorded words were got, whether they were copied off the page: bill_records.got_line), `page` the other words on the same
    page, `seen` what must be seen in a picture, and `near` {a line of ours: the nearest sentence of the article, or of what `nearest` names, or None}."""
    printed, recorded = " ".join(str(printed).split()), " ".join(recorded.split()) if recorded else None
    import cover_facts
    for address in (link, *(address for _, _, address in also)):
        wrong = cover_facts.stand_in(address)
        if wrong:
            raise cover_facts.Wrong([f"the source of \"{printed[:80]}\" is recorded at {address}, {wrong}"])
    also = [{"recorded": " ".join(line.split()), "source": title, "date": _when(title), "link": address} for line, title, address in also]
    if link and "://" not in link and (ROOT / link).is_file():   # a test of our own: its record is here, so its words are looked up in it
        import bill_records
        whole = bill_records.check_test(link, printed if kind == "quote" else recorded or printed, recorded, f"{printed} {credit} {page}") if kind in WORDED else recorded
        if whole:
            recorded = whole   # the reader is always shown the whole line of the file
        elif recorded and not cover_facts.own_test_says({"file": link}, recorded):
            doubts = [*doubts, "the file our own test is recorded in does not hold this sentence word for word. Find the result in it"]
        link = f"{link} (sha256 {cover_facts.sha_of_text(ROOT / link)[:12]})"
    if got and recorded and not got[1]:
        import bill_records
        doubts = [*doubts, bill_records.UNREAD]
    out = {"kind": kind, "asks": ASKS["number" if kind == "words" and not recorded else kind], "printed": printed, "recorded": recorded, "source": source, "date": _when(source), "link": link,
           "words_added": list(adds), "doubts": [line for line in doubts if line]}
    if kind in LINKED and (front := _front_page(link)):
        out["doubts"].append(front)
    if also:
        out["also"] = also
    if got and recorded:
        out["got"] = got[0]
    if seen:
        out["seen"] = seen
    if near is not None:
        out["asks"] += " The nearest sentence stands under each line."
        out["near"] = {" ".join(line.split()): said for line, said in near.items()}
        out["nearest"] = nearest
    if credit:
        out["credit"] = " ".join(credit.split())
    if labels:
        out["labels"] = [" ".join(label.split()) for label in labels]
    if lines or kind == "mark":
        out["lines"] = [" ".join(line.split()) for line in lines or [printed]]
    if kind in WORDED:
        import bill_truth
        said = bill_truth.wording(printed, [line for line in (recorded, *(row["recorded"] for row in also)) if line])
        out["wording"] = said
        out["words_added"] = [printed[a:b] for a, b in said["printed_marks"]]
        if kind != "quote":
            out["doubts"] += [line for line in bill_truth.limits(printed, [line for line in (recorded, *(row["recorded"] for row in also)) if line]) if line not in out["doubts"]]
    return out


def _claim(one):
    """What makes two claims one question: their words, the sentence and the source. The same words in capitals are the same words,
    every company's mark is one question, as every line of ours is, and so is one photograph, however it was cropped."""
    if one["kind"] in LISTED:
        return one["kind"]
    if one["kind"] in ("picture", "made"):
        return [one["kind"], one["printed"].casefold(), one["link"]]
    return [one["kind"] in WORDED or one["kind"], one["printed"].casefold(), one["recorded"], one["source"], one["link"], one.get("also") or [],
            one.get("credit") or "", one.get("labels") or [], one["doubts"] if one["kind"] == "look" else []]


def identity(one):
    """The sha256 of a card's question. Which pictures were answered for is kept in the answer (`answer`, `standing`). The card of our own
    lines is known by the lines it lists, so one word changed is another card."""
    return _sha([_claim(one), sorted(_said(row).casefold() for row in one.get("lines") or [])] if one["kind"] == "own" else _claim(one))


def _said(row):
    return row["words"] if isinstance(row, dict) else row


def _sha(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8")).hexdigest()


def rank(one):
    """Where a card stands in the list: our own words, then a sentence cut short, then the source's words whole, then pictures, then
    the companies' marks."""
    if one["kind"] == "own":
        return -1
    if one["kind"] in WORDED:
        state = (one.get("wording") or {}).get("state")
        return 0 if state not in ("whole", "cut") or one["doubts"] else 1 if state == "cut" else 2
    return 4 if one["kind"] == "mark" else 3


def gather(pictures):
    """The cards of a set, from [(file, sha256, [its claims])], in the order a busy person needs them. One claim printed on several
    pictures is one card that names them all, and every company mark of the set is one card."""
    out = {}
    for file, digest, claims in pictures:
        for claim in claims:
            known = out.setdefault(_sha(_claim(claim)), {**claim, "doubts": [], "files": [], "seen": []})
            if digest not in [row["sha256"] for row in known["files"]]:
                known["files"].append({"file": file, "sha256": digest})
            known["seen"].append((file, claim))
    cards = []
    for one in out.values():
        seen = one.pop("seen")
        if one["kind"] in LISTED:
            listed = {}
            for file, claim in seen:   # a line in capitals and the same line without are one line, shown as a sentence is written
                for words in claim.get("lines") or [claim["printed"]]:
                    row = listed.setdefault(words.casefold(), {"words": words, "files": []})
                    if words in (claim.get("near") or {}):
                        row["near"] = claim["near"][words]
                    row["words"] = words if row["words"].isupper() and not words.isupper() else row["words"]
                    row["files"] += [file] if file not in row["files"] else []
            one["lines"] = list(listed.values())
            one["printed"] = (", " if one["kind"] == "mark" else " / ").join(row["words"] for row in one["lines"])
            one["words_added"] = [row["words"] for row in one["lines"]] if one["kind"] == "mark" else []
        doubts = {}
        for file, claim in seen:
            for line in claim["doubts"]:
                doubts.setdefault(line, []).append(file)
        named = len({file for file, _ in seen}) > 1
        one["doubts"] = [f'{", ".join(dict.fromkeys(files))}: {line}' if named and len(set(files)) < len(one["files"]) else line for line, files in doubts.items()]
        cards.append({"id": identity(one), **one})
    return sorted(cards, key=rank)


# A file in this look says so inside itself, with the sha256 of the claims it prints. So one that was renamed or copied away from
# its receipts is still asked for its cards, and a receipt that had a card taken out no longer matches its own pictures.
MARK = b"makeyourmindup-look\0news-bill"
LONG = len(MARK) + 1 + 64


def claims_sha(claims):
    return _sha(json.loads(json.dumps(list(claims or []), ensure_ascii=False)))


def mark(path, claims=()):
    """Write the look's name and the sha256 of its claims into a finished PNG, JPEG or MP4. Not one pixel changes."""
    path = Path(path)
    data = path.read_bytes()
    if stated(path) is not None:
        return
    if path.suffix.lower() in PAGES:
        if PAGE_LOOK not in data[:4096]:
            raise ValueError(f"{path.name} is no page of this look")
        path.write_bytes(data.replace(PAGE_LOOK, PAGE_LOOK + b'\n<meta name="look-claims" content="' + claims_sha(claims).encode("ascii") + b'">', 1))
        return
    note = MARK + b" " + claims_sha(claims).encode("ascii")
    if data[:8] == b"\x89PNG\r\n\x1a\n":
        end = 8 + 12 + int.from_bytes(data[8:12], "big")   # the header chunk always comes first
        chunk = b"tEXt" + note
        data = data[:end] + len(note).to_bytes(4, "big") + chunk + zlib.crc32(chunk).to_bytes(4, "big") + data[end:]
    elif data[:2] == b"\xff\xd8":
        end = 4 + int.from_bytes(data[4:6], "big") if data[2:4] == b"\xff\xe0" else 2
        data = data[:end] + b"\xff\xfe" + (len(note) + 2).to_bytes(2, "big") + note + data[end:]
    elif data[4:8] == b"ftyp":   # a free box at the end of an MP4, which every player skips
        data += (len(note) + 8).to_bytes(4, "big") + b"free" + note
    else:
        raise ValueError(f"{path.name} is no PNG, no JPEG and no MP4")
    path.write_bytes(data)


# The weekly email is a page and no picture. It says the same of itself in its head.
PAGES = (".html", ".htm")
PAGE_LOOK, PAGE_MARK = b'<meta name="look" content="news-bill">', re.compile(rb'<meta name="look-claims" content="([0-9a-f]{64})">')


def stated(path):
    """What a file says of itself: the sha256 of the claims it prints, "" when it was drawn before that was kept, or None for a file
    of any other look."""
    path = Path(path)
    with path.open("rb") as file:
        head = file.read(4096)
        if path.suffix.lower() in VIDEOS or head[4:8] == b"ftyp":
            file.seek(max(0, path.stat().st_size - 4096))
            head = file.read(4096)
    if path.suffix.lower() in PAGES:
        said = PAGE_MARK.search(head)
        return said[1].decode("ascii") if said else None
    return _says(head)


def _says(data):
    at = data.find(MARK)
    if at < 0:
        return None
    said = data[at + len(MARK) + 1:at + LONG]
    return said.decode("ascii") if re.fullmatch(rb"[0-9a-f]{64}", said) else ""


def marked(path):
    """Whether a file is one this look drew."""
    return stated(path) is not None


# Where each file of this look was drawn on this machine, one small file for each sha256. A route that is given a sha256 and no
# folder (the piece manifest) and a file that was copied away both find their receipts and answers through it.
DRAWN = ROOT / ".cache" / "news-bill-drawn"


def remember(folder):
    """Keep where the pictures of a folder's receipts were drawn."""
    folder = Path(folder).resolve()
    for digest in drawn_in(folder):
        if re.fullmatch(r"[0-9a-f]{64}", str(digest)):
            DRAWN.mkdir(parents=True, exist_ok=True)
            (DRAWN / digest).write_text(str(folder), encoding="utf-8")


def drawn_at(digest):
    """The folder a file was drawn in on this machine, or None for a file nobody here drew in this look."""
    note = DRAWN / str(digest)
    return Path(note.read_text(encoding="utf-8")) if re.fullmatch(r"[0-9a-f]{64}", str(digest)) and note.is_file() else None


def carry(path, held):
    """A new file made out of files of this look ([(the folder of its receipts, its sha256)]), such as a cut with its cover built in:
    it carries their claims, and the answers they were given."""
    rows = {digest: claims for folder, digest in held for _, its, claims in _rows(folder) if its == digest and claims}
    if rows:
        path, claims = Path(path), [claim for its in rows.values() for claim in its]
        target = beside(path, claims)
        data = _read(target)
        data["files"][0]["holds"] = list(rows)
        target.write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
        kept = [row for folder in dict.fromkeys(folder for folder, _ in held) for row in answers_of(folder)]
        path.with_name(f"bill-answers.{path.stem}.json").write_text(json.dumps({"schema": "bill-answers/1", "answers": kept}, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")


def carry_from(path, *sources):
    """The same for a new file cut or shrunk out of these ones, which its own encoder strips of their mark."""
    held = []
    for source in map(Path, sources):
        if source.is_file() and (stated(source) is not None or DRAWN.is_dir()):
            digest = hashlib.sha256(source.read_bytes()).hexdigest()
            home = next((home for home in (*_homes(source.parent), drawn_at(digest)) if home and digest in drawn_in(home)), None)
            held += [(home, digest)] if home else []
    carry(path, held)


def beside(path, claims):
    """Mark one finished cut or figure and write its own receipt beside it. A file that prints no claim needs none."""
    path = Path(path)
    mark(path, claims)
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    target = path.with_name(path.name + BESIDE)
    row = {"file": path.name, "sha256": digest, "claims": list(claims)}
    if claims:
        target.write_text(json.dumps({"look": LOOK, "files": [row], "cards": gather([(path.name, digest, claims)])}, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
        remember(path.parent)
    else:
        target.unlink(missing_ok=True)
    return target


def _read(path):
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError, RecursionError):
        return None
    return data if isinstance(data, dict) else None


def receipts(folder):
    """[(name, receipt)] of the News Bill receipts in a folder. Any other look's receipt is left alone."""
    folder = Path(folder)
    names = [name for name in RECEIPTS if (folder / name).is_file()] + sorted(path.name for path in folder.glob("*" + BESIDE))
    return [(name, data) for name in names if (data := _read(folder / name)) and data.get("look") == LOOK]


def _rows(folder):
    """[(the file's name, its sha256, its claims or None)] of every picture a folder's receipts say they drew."""
    out = []
    for _, data in receipts(folder):
        for row in [*(data.get("files") or []), *(data.get("slides") or [])]:
            if isinstance(row, dict) and row.get("sha256"):
                out.append((str(row.get("file") or f"slide {row.get('slide')}"), row["sha256"], row.get("claims")))
    return out


def cards_of(folder):
    """Every card of a folder's receipts, each once. Where a receipt keeps the claims of its files the cards are made from those, so the
    covers and the slides of one piece are asked for together."""
    rows, holds = {}, {}
    for file, digest, claims in _rows(folder):
        if claims is not None:
            rows.setdefault(digest, (file, digest, claims))
    out = {one["id"]: one for one in gather(rows.values())}
    for _, data in receipts(folder):
        holds.update({row["sha256"]: row["holds"] for row in data.get("files") or [] if isinstance(row, dict) and row.get("holds")})
        for one in data.get("cards") or []:
            if not one.get("files") or not all(row.get("sha256") in rows for row in one["files"]):
                out.setdefault(identity(one), {**one, "id": identity(one)})
    for one in out.values():
        one["files"] = [{**row, "holds": holds[row["sha256"]]} if row.get("sha256") in holds else row for row in one.get("files") or []]
    return sorted(out.values(), key=rank)


def drawn_in(folder):
    """{sha256: file} of every picture a folder's receipts say they drew."""
    out = {}
    for file, digest, _ in _rows(folder):
        out.setdefault(digest, file)
    return out


def answers_of(folder):
    """Every answer kept in a folder. A pack of covers and slides keeps two files of them (build.py)."""
    return [row for path in sorted(Path(folder).glob("bill-answers*.json")) for row in (_read(path) or {}).get("answers") or [] if isinstance(row, dict)]


def reader(name):
    """The name a card was answered by, or ValueError for one that names nobody."""
    said = " ".join(str(name or "").split())
    if len(re.findall(r"[^\W\d_]", said)) < 3 or NOBODY.fullmatch(said):
        raise ValueError(f'"{said}" names nobody: give the name of whoever opened the source and read this card')
    return said


def standing(one, answers, digests=None):
    """("yes", who, when), ("no", why, who) or ("open", "", ""). A card stands when each picture that prints it was answered for; of
    `digests` alone when some are given. The newest answer about a picture counts."""
    files = [row for row in one["files"] if digests is None or row["sha256"] in digests]
    needed = [{row["sha256"], *(row.get("holds") or [])} for row in files]
    # A yes about our own lines is a yes to the lines it listed. A set's covers and its slides may be answered in two sittings, and
    # a cut with its cover built in needs an answer only for the lines the cover did not have.
    unread = [{row["words"].casefold() for row in one["lines"] if file["file"] in row["files"]} if one["kind"] == "own" else set() for file in files]
    settled = [None] * len(needed)
    for row in reversed(answers):
        heard = {str(line).casefold() for line in row.get("lines") or []}
        if row.get("answer") not in ("yes", "no") or row.get("card") != one["id"] and not (heard and one["kind"] == "own"):
            continue
        try:
            said = row["answer"], reader(row.get("by")), date.fromisoformat(str(row.get("on"))).isoformat(), str(row.get("why") or "no reason given")
        except ValueError:
            continue
        for at, shas in enumerate(needed):
            if settled[at] or not shas & set(row.get("pictures") or []) or unread[at] and not unread[at] & heard:
                continue
            unread[at] -= heard
            settled[at] = said if said[0] == "no" or not unread[at] else None
    wrong = next((said for said in settled if said and said[0] == "no"), None)
    if wrong:
        return "no", wrong[3], wrong[1]
    if not settled or None in settled:
        return "open", "", ""
    return "yes", settled[0][1], settled[0][2]


def _bracketed(text, marks):
    out, at = "", 0
    for a, b in marks:
        out, at = f"{out}{text[at:a]}[{text[a:b]}]", b
    return out + text[at:]


def sentences(one):
    """[(the recorded sentence, its marked words, its source, date and link)] of a card, the first being the one it leads with."""
    marks = (one.get("wording") or {}).get("recorded_marks") or []
    rows = [one, *(one.get("also") or [])] if one["recorded"] else []
    return [(row["recorded"], marks[n] if n < len(marks) else [], row) for n, row in enumerate(rows)]


def in_words(one):
    """A card as a reader is shown it in a terminal or in a refusal: first how the words stand to the source's, then both, with what
    was added or left out in brackets."""
    said = one.get("wording") or {}
    lines = [f'[{one["id"][:8]}] {one["kind"]} on {", ".join(row["file"] for row in one["files"])}']
    lines += [f'  {said["lead"]}'] if said else [f"  {OWN}"] if one["kind"] == "own" else []
    if one["kind"] in LISTED:
        quote = '"' if one["kind"] == "own" else ""
        for row in one["lines"]:
            lines.append(f'  - {quote}{row["words"]}{quote}, on {", ".join(row["files"])}')
            lines += [f'      {one.get("nearest", "The article").lower()}: {row["near"] or NOT_FOUND}'] if "near" in row else []
    else:
        lines.append(f'  printed:  {_bracketed(one["printed"], said.get("printed_marks") or [])}')
    if one.get("credit"):
        lines.append(f'  signed:   {one["credit"]}')
    if one.get("labels"):
        lines.append(f'  beside it: {", ".join(one["labels"])}')
    if one["kind"] in WORDED:
        lines += [f"  recorded: {_bracketed(line, marks)}" + (f' (from {row["source"]})' if row is not one and row["source"] else "") for line, marks, row in sentences(one)] \
            or ["  recorded: nothing. The piece records no sentence for it, so find it in the source"]
    if one.get("got"):
        lines.append(f'  got:      {one["got"]}')
    if one.get("seen"):
        lines.append(f'  must be seen in it: {one["seen"]}')
    if one["source"]:
        lines.append(f'  source:   {one["source"]}')
    if one["date"]:
        lines.append(f'  date:     {one["date"]}')
    if one["link"] or one["kind"] in LINKED:
        lines.append(f'  link:     {one["link"] or "none recorded"}')
    lines += [f'  link:     {row["link"]}' for row in one.get("also") or [] if row["link"] and row["link"] != one["link"]]
    if said.get("printed_marks") or any(said.get("recorded_marks") or []):
        lines.append("  Words in brackets were added, left out or moved.")
    lines += [f"  look at this: {line}" for line in one["doubts"]]
    return "\n".join([*lines, f'  {one["asks"]}'])


def problems(folder, digests=None, answers=None, files=None):
    """Why the pictures of a folder may not be filed yet, or []. `digests` are the sha256s about to be filed ({sha256: name}); all
    of the folder's own when None. `files` ({sha256: path}) says where each one is, when it is not in the folder itself."""
    folder = Path(folder)
    found, drawn = receipts(folder), drawn_in(folder)
    if not found:
        return [f"{folder} holds no receipt of a News Bill set, so nobody can say what was compared"]
    out = [f"{name} was drawn before its cards were kept: draw the set again" for name, data in found if "cards" not in data]
    wanted = drawn if digests is None else digests
    out += [f"{name} is not a picture its receipts in {folder} drew: file the ones they name, or draw the set again" for digest, name in wanted.items() if digest not in drawn]
    kept = {}
    for file, digest, claims in _rows(folder):
        if claims is not None or digest not in kept:
            kept[digest] = file, claims
    for digest, (file, claims) in kept.items():
        path = (files or {}).get(digest) or folder / file
        if digest not in wanted or not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest() != digest:
            continue
        says = stated(path)
        if says is not None and (says != claims_sha(claims) if claims is not None else bool(says)):
            out.append(f"{wanted[digest]} prints other claims than its receipt lists, so a card was taken out or changed after it was drawn: draw the set again")
    answers = answers_of(folder) if answers is None else answers
    for one in cards_of(folder):
        if not any(row["sha256"] in wanted for row in one["files"]):
            continue
        state, why, who = standing(one, answers, wanted)
        if state == "no":
            out.append(f"{who} answered no to this card, because {why}. Correct the piece and draw it again\n{in_words(one)}")
        elif state == "open":
            out.append(f"no reader has answered this card\n{in_words(one)}")
    return out


HOW = ("Answer them one after another at a keyboard with: python3 scripts/covers/bill_cards.py {0} --sit --by \"NAME\", or one with --answer ID --by \"NAME\" --yes "
       "(or --no \"what is wrong\"). The name is whoever opened the source and read the card")


def _homes(folder):
    """The folders whose receipts may name a file of this one: its own, and the one above a carousel's slides."""
    folder = Path(folder)
    return [folder, folder.parent] if folder.name == "carousel" else [folder]


def _drawing(path):
    """Whether a file is a picture or a video, by its name or by its first bytes, so one under another ending is known too."""
    if path.suffix.lower() in (*PICTURES, *VIDEOS):
        return True
    if path.suffix.lower() in PAGES:
        return stated(path) is not None
    with path.open("rb") as file:
        head = file.read(12)
    return head.startswith((b"\x89PNG\r\n\x1a\n", b"\xff\xd8\xff")) or head[4:8] == b"ftyp"


def _held_in(path):
    """[the bytes of each picture] set inside a page (an email, a preview, a data file) or packed in a zip."""
    if zipfile.is_zipfile(path):
        with zipfile.ZipFile(path) as packed:
            return [packed.read(row) for row in packed.infolist() if Path(row.filename).suffix.lower() in (*PICTURES, *VIDEOS)]
    data = path.read_bytes()
    out = []
    for text in re.findall(rb"data:image/[\w.+-]+;base64,([A-Za-z0-9+/=\s]+)", data) if b"data:image/" in data else ():
        with contextlib.suppress(ValueError):
            out.append(base64.b64decode(text))
    return out


def gate(files, root=None, shas=None, homes=()):
    """(why these files may not leave their working folder, the folders whose receipts were read). The one question every route out
    asks. `files` is [(the name to say, its path)], `root` the folder that is sent whole, if one is, `shas` {sha256: name} of files
    known by nothing else, and `homes` more folders whose receipts may name them.

    A v5 picture beside one of this look is refused, and so is a cover under a maker's own file name that no receipt records, but for a
    cover with his face that make_covers.py recorded as one (his_face.py). A file is known by its sha256 in a receipt of this look, wherever in the sent folder that receipt is or wherever on this
    machine it was drawn, and by the mark inside the file itself. A picture set inside a page or a zip is asked for as a file is.
    With no file of this look among them, a file of any other look is let through untouched."""
    import cover_outputs
    import his_face
    files = [(str(name), Path(path)) for name, path in files if Path(path).is_file()]
    seen = [(name, path) for name, path in files if path.suffix.lower() == ".json" or _drawing(path)]
    inside = [(f"{name} (a picture inside it)", hashlib.sha256(data).hexdigest(), _says(data[:4096]) if data[4:8] != b"ftyp" else _says(data[-4096:]))
              for name, path in files if not _drawing(path) or path.suffix.lower() in PAGES for data in _held_in(path)]
    folders = [home for _, path in seen for home in _homes(path.parent)] + [home for folder in homes for home in _homes(folder)]
    if root is not None:
        folders += [path.parent for path in sorted(Path(root).rglob("*.json")) if path.name in RECEIPTS or path.name.endswith(BESIDE)]
    homes = {home: drawn_in(home) for home in dict.fromkeys(folders) if receipts(home)}
    wanted, where, out, loose = {}, {}, [], []
    beside = {home for _, path in seen for home in _homes(path.parent)} | ({path.parent for path in Path(root).rglob("*.json")} if root is not None else set())
    faces = {digest for home in beside for digest in his_face.recorded(home)}
    plain = {digest for home in beside for digest in his_face.drawn_in_v5(home)} - faces
    v5, bill = [], False

    def home_of(digest):
        found = next((home for home, drawn in homes.items() if digest in drawn), None)
        if found is None and (away := drawn_at(digest)) is not None:
            if digest not in drawn_in(away):
                return away, False
            homes[away] = drawn_in(away)
            found = away
        return found, True
    for name, path in seen:
        if path.suffix.lower() == ".json":
            if path.parent in homes and (path.name in RECEIPTS or path.name.endswith(BESIDE)):
                wanted.setdefault(path.parent, {})
            continue
        says, near = stated(path), next((home for home in _homes(path.parent) if home in homes), None)
        digest = hashlib.sha256(path.read_bytes()).hexdigest() if says is not None or near is not None or homes or faces or plain or DRAWN.is_dir() else None
        bill = bill or says is not None
        if digest in faces and says is None:
            continue
        if says is None and path.suffix.lower() in PICTURES and (digest in plain or path.name in {Path(file).name for one in (None, LOOK) for file, _ in cover_outputs.outputs(one).values()}
                                                                 and not any(digest in drawn for drawn in homes.values()) and (digest is None or drawn_at(digest) is None)):
            v5.append((name, digest in plain))
        home, kept = home_of(digest) if digest else (None, True)
        if home is None and says is None and near is not None and path.suffix.lower() in PICTURES and not (path.parent / (path.name + BESIDE)).is_file() \
                and any(name in RECEIPTS for name, _ in receipts(near)):
            home = near   # an unmarked picture where the covers and the slides are kept
        if home is not None and kept:
            wanted.setdefault(home, {})[digest] = name
            where[digest] = path
        elif home is not None or says is not None and says != claims_sha(()):
            out.append(f"{name} was drawn in the News Bill, and its receipt is not beside it: file it from the folder it was drawn in")
        elif says is None and (re.fullmatch(r"slide[-_ ]?\d+", path.stem, re.I) or re.search(r"\bslide[-_ ]?\d+", Path(name).name, re.I)):
            loose.append(name)
    for name, digest, says in inside:
        home, kept = home_of(digest)
        if home is not None and kept:
            wanted.setdefault(home, {})[digest] = name
        elif home is not None or says is not None and says != claims_sha(()):
            out.append(f"{name} was drawn in the News Bill, and its receipt is not beside it: file it from the folder it was drawn in")
    for digest, name in (shas or {}).items():
        home, kept = home_of(digest)
        if home is not None and kept:
            wanted.setdefault(home, {})[digest] = name
        elif home is not None:
            out.append(f"{name} was drawn in the News Bill in {home}, and its receipt is no longer there: draw the set again")
    if bill or any(wanted.values()):
        out += [(f"{name} was drawn in v5" if known else f"{name} has no receipt that says which look it was drawn in") + ", and the files with it are in the News Bill. One piece is in one "
                "look, and the one v5 picture it may hold is a cover with his face that make_covers.py recorded as one (image_led.his_face)" for name, known in v5]
    answers = [row for home in homes for row in answers_of(home)]
    if root is not None:
        answers += [row for path in sorted(Path(root).rglob("bill-answers*.json")) for row in (_read(path) or {}).get("answers") or [] if isinstance(row, dict)]
    for home, digests in wanted.items():
        out += problems(home, digests, answers, where)
    if wanted or out:
        out += [f"{name} is a slide with no receipt beside it, in a set drawn in the News Bill: file it from the folder it was drawn in" for name in loose]
    return list(dict.fromkeys(out)), list(wanted)


def refusal(files, root=None, shas=None, homes=()):
    """The gate as one message, or None: what every route out prints when it stops."""
    found, asked = gate(files, root, shas, homes)
    if not found:
        return None
    return ("a set in the News Bill look leaves its working folder only when a named reader has compared every figure, quote and picture with its "
            f"source, and every line of ours with the article. {len(found)} to settle:\n" + "\n".join(found) + "\n" + HOW.format(" or ".join(str(home) for home in asked) or "FOLDER"))


def answer(folder, card_id, by, yes, why="", on=None):
    """Keep one reader's answer to one card. ValueError when the card, the name or the reason is missing."""
    folder, wanted = Path(folder), str(card_id or "").casefold()
    if not re.fullmatch(r"[0-9a-f]{8,64}", wanted):
        raise ValueError("name one card by the first 8 or more characters of its id")
    hits = [one for one in cards_of(folder) if one["id"].startswith(wanted)]
    if len(hits) != 1:
        raise ValueError(f'{len(hits) or "no"} cards here begin with {wanted}: list them again, because a changed word or picture is a new card')
    who = reader(by)
    if not yes and not str(why or "").strip():
        raise ValueError("say what is wrong with it")
    row = {"card": hits[0]["id"], "answer": "yes" if yes else "no", "by": who, "on": date.fromisoformat(on).isoformat() if on else date.today().isoformat(),
           "pictures": [row["sha256"] for row in hits[0]["files"]], **({"lines": [row["words"] for row in hits[0]["lines"]]} if hits[0]["kind"] == "own" else {}),
           **({"why": " ".join(why.split())} if not yes else {}), "printed": hits[0]["printed"], "recorded": hits[0]["recorded"], "link": hits[0]["link"]}
    target = folder / ANSWERS
    if target.is_symlink():
        raise ValueError(f"{target} is a link: keep the answers beside their receipts")
    kept = {"schema": "bill-answers/1", "answers": [*[old for old in (_read(target) or {}).get("answers") or [] if isinstance(old, dict)], row]}
    temp = target.with_name(f".{ANSWERS}.{os.getpid()}")
    temp.write_text(json.dumps(kept, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    temp.replace(target)
    return row


def sit(folder, by, ask=input, out=print):
    """One sitting: each card without an answer in turn, once, with the files it is printed on, and one key for each: y, n or s. The name is given
    once. It is still one person reading one card, and there is no key for all of them."""
    who, folder = reader(by), Path(folder)
    waiting = [one for one in cards_of(folder) if standing(one, answers_of(folder))[0] == "open"]
    out(f"{len(waiting)} cards to answer. y: yes. n: no, and what is wrong. s: skip it for now. q: stop.")
    for at, one in enumerate(waiting, 1):
        out(f"\n{at} of {len(waiting)}\n{in_words(one)}")
        while True:
            said = str(ask("  y, n, s or q: ")).strip().casefold()
            if said in ("y", "yes", "n", "no", "s", "q"):
                break
        if said == "q":
            break
        if said == "s":
            continue
        why = ""
        while said[0] == "n" and not why:
            why = str(ask("  What is wrong with it? ")).strip()
        answer(folder, one["id"], who, said[0] == "y", why)
        out(f"  Kept: {'yes' if said[0] == 'y' else 'no'}, by {who}.")


STYLE = """.sources { list-style: none; margin: 0; padding: 0 } .sources > li { border-top: 2px solid; padding: 1rem 0 1.2rem }
.sources .said { font-weight: 700 } .sources dl { margin: .5rem 0; display: grid; grid-template-columns: max-content minmax(0, 1fr); gap: .3rem 1rem } .sources dt { opacity: .75 }
.compared img { width: 100%; height: auto; display: block } .sources a { color: inherit; text-decoration-thickness: 2px; text-underline-offset: 3px }
.sources .lines { margin: .5rem 0; padding: 0 0 0 1.1rem } .sources .lines li { margin: .3rem 0 }
.sources dd { margin: 0; overflow-wrap: anywhere } .sources .open { font-weight: 700; background: #ff6a4d; color: #0c1512; padding: .1rem .5rem; display: inline-block }
.sources .yes { background: #7ef0c0; color: #0c1512; padding: .1rem .5rem; display: inline-block } .sources .doubt { font-weight: 700 } .sources .lead { font-weight: 700; font-size: 1.15em; margin: .5rem 0 } .sources mark { background: #ffd84d; color: inherit }"""


def _shown(text, marks):
    out, at = "", 0
    for a, b in marks:
        out, at = f"{out}{escape(text[at:a])}<mark>{escape(text[a:b])}</mark>", b
    return out + escape(text[at:])


def _places(folder):
    """{sha256: [x, y, w, h]}: where a receipt says the part of a photograph that must be seen stands on the drawn page, in shares of it."""
    return {row["sha256"]: at for _, data in receipts(folder) for row in [*(data.get("files") or []), *(data.get("slides") or [])]
            if isinstance(row, dict) and row.get("sha256") and isinstance(at := (row.get("picture") or {}).get("seen_at"), list) and len(at) == 4}


def _outlined(shot, at):
    """A drawn picture on the page, with a line round the part of its photograph that must be seen, where its receipt says where that is."""
    if not at:
        return shot
    x, y, w, h = (f"{100 * float(v):.2f}%" for v in at)
    return shot.replace("></div>", f'><i class="must" style="left:{x};top:{y};width:{w};height:{h}"></i></div>')


def _row(one, answers, outlined=False):
    """One card as a list item, with the files it is printed on. Nothing in it can answer it. `outlined` says its picture carries
    the box that must be seen, so the words do not give it again in percentages."""
    state, who, when = standing(one, list(answers))
    said = {"open": '<p class="open">Not answered yet</p>', "yes": f'<p class="yes">Yes, by {escape(who)}, {escape(when)}</p>',
            "no": f'<p class="open">No, by {escape(when)}: {escape(who)}</p>'}[state]
    link = f'<a href="{escape(one["link"], quote=True)}">{escape(one["link"])}</a>' if one["link"].startswith("https://") else escape(one["link"] or "none recorded")
    words = one.get("wording") or {}
    lead = f'<p class="lead">{escape(words.get("lead") or OWN)}</p>' if words or one["kind"] == "own" else ""
    facts, listed = [], ""
    if one["kind"] in LISTED:
        listed = '<ul class="lines">' + "".join(f'<li>{escape(row["words"])}' + (f'<br><span class="near">{escape(one.get("nearest", "The article"))}: {escape(row["near"] or NOT_FOUND)}</span>' if "near" in row else "") + f'<br><small>on {escape(", ".join(row["files"]))}</small></li>' for row in one["lines"]) + "</ul>"
    else:
        facts.append(("Printed", _shown(one["printed"], words.get("printed_marks") or [])))
    facts += [("Signed", escape(one["credit"]))] if one.get("credit") else []
    facts += [("Beside it", escape(", ".join(one["labels"])))] if one.get("labels") else []
    if one["kind"] in WORDED:
        facts += [("Recorded", _shown(line, marks)) for line, marks, _ in sentences(one)] or [("Recorded", "Nothing. Find it in the source")]
    facts += [("How it was got", escape(one["got"]))] if one.get("got") else []
    facts += [("Outlined", "What must be seen in it")] if outlined else [("Must be seen", escape(one["seen"]))] if one.get("seen") else []
    facts += [("Source", escape(one["source"]))] if one["source"] else []
    facts += [("Date", escape(one["date"]))] if one["date"] else []
    facts += [("Link", link)] if one["link"] or one["kind"] in LINKED else []
    facts += [("Printed on", escape(", ".join(row["file"] for row in one["files"])))] if one["kind"] not in LISTED else []
    return (f'<li>{said}{lead}<p class="said">{escape(one["asks"])}</p>{listed}' + (f'<dl>{"".join(f"<dt>{a}</dt><dd>{b}</dd>" for a, b in facts)}</dl>' if facts else "")
            + "".join(f'<p class="doubt">Look at this: {escape(line)}</p>' for line in one["doubts"]) + f'<p class="note"><code>{one["id"][:8]}</code></p></li>')


def as_html(cards, answers=()):
    """The cards of one picture, for a private review page."""
    return f'<h3 class="label">Compare with the source</h3><ul class="sources">{"".join(_row(one, answers) for one in cards)}</ul>' if cards else ""


def _held(folder):
    """Why a folder has nothing drawn in it: what its receipts say stopped the maker."""
    return [str(line) for _, data in receipts(folder) for line in data.get("issues") or data.get("problems") or []]


NOTHING = "Nothing is drawn here, so there is nothing to answer"


def page(folder, target):
    """A private page with each card of a folder once, beside the pictures it is printed on. It opens offline and sends nothing."""
    folder = Path(folder)
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "post-pack"))
    from pack_review import PRIVATE_MARKER, private_path, stylesheet, write_private_html
    from PIL import Image
    path = private_path(target, [folder])
    cards, answers, seen, kept = cards_of(folder), answers_of(folder), {}, []
    for digest, name in drawn_in(folder).items():
        file = folder / name
        if file.suffix.lower() not in PICTURES or not file.is_file() or hashlib.sha256(file.read_bytes()).hexdigest() != digest:
            continue
        with Image.open(file) as image:
            shape = image.width / image.height
        kind = "jpeg" if file.suffix.lower() in (".jpg", ".jpeg") else "png"
        # Each picture is in the page once, however many cards it is printed under.
        kept.append(f'--p{len(seen)}:url("data:image/{kind};base64,{base64.b64encode(file.read_bytes()).decode("ascii")}")')
        seen[digest] = f'<div class="shot" role="img" aria-label="{escape(name)} as drawn" style="background-image:var(--p{len(seen)});aspect-ratio:{shape:.4f}"></div>'
    parts, places = [], _places(folder)
    for one in cards:
        shots = [(seen[row["sha256"]], places.get(row["sha256"]) if one["kind"] in ("picture", "made") else None) for row in one["files"] if row["sha256"] in seen]
        parts.append(f'<section class="card"><div class="spread"><div class="shots">{"".join(_outlined(*shot) for shot in shots)}</div><ul class="sources">{_row(one, answers, any(at for _, at in shots))}</ul></div></section>')
    left = sum(standing(one, answers)[0] != "yes" for one in cards)
    held, drawn = _held(folder), bool(drawn_in(folder))
    status = NOTHING if not drawn else f"{left} not answered" if left else "Every card is answered" if cards else "These pictures print nothing to compare"
    own = STYLE + ("main{width:min(100% - 2.4rem,72rem)}.spread{display:grid;gap:1.5rem 2.2rem;grid-template-columns:minmax(0,1fr) minmax(0,1.3fr)}"
                   ".shots{display:grid;gap:.8rem;grid-template-columns:repeat(2,minmax(0,1fr));align-content:start}.shots>:first-child{grid-column:1/-1}.shot{background-size:cover;width:100%;position:relative}"
                   ".must{position:absolute;box-sizing:border-box;border:3px solid #0c1512;outline:2px solid #f4efe4}"
                   "main>section.card{padding:2rem 0 2.4rem;margin-top:1.6rem}.sources>li{border-top:0;padding-top:0}.near{opacity:.85}@media(max-width:48rem){.spread{grid-template-columns:minmax(0,1fr)}.shots{order:2;grid-template-columns:repeat(3,minmax(0,1fr))}.shots>:first-child{grid-column:auto}}") + (f":root{{{';'.join(kept)}}}" if kept else "")
    how = (f'<p>Open each link, read the sentence, and answer the cards one after another, at a keyboard:<br><code>python3 scripts/covers/bill_cards.py FOLDER --sit --by&nbsp;"YOUR&nbsp;NAME"</code></p>' if drawn else
           "<p>The maker stopped before it drew anything:</p><ul>" + "".join(f"<li>{escape(line)}</li>" for line in held or ["it left no reason"]) + "</ul>")
    return write_private_html(path, f'''<!doctype html><html lang="en"><head><meta charset="utf-8">{PRIVATE_MARKER}<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; img-src data:; font-src data:; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<title>Compare with the sources</title><style>{stylesheet(LOOK, own)}</style></head><body class="{"hold" if left or not drawn else "verified"}"><main>
<header><p>Content Engine</p><p class="status">{status}</p></header>
<h1>Compare with the sources</h1>{how}
{"".join(parts)}<footer><p>Private review</p><p>Nothing sent</p></footer></main></body></html>''')


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--answer", metavar="ID", help="the card answered, by the first 8 or more characters of its id")
    parser.add_argument("--by", help="the name of whoever opened the source and read the card")
    parser.add_argument("--yes", action="store_true")
    parser.add_argument("--no", metavar="WHY")
    parser.add_argument("--sit", action="store_true", help="answer the open cards one after another at a keyboard, with --by")
    parser.add_argument("--page", type=Path, help="write a private page with each card beside its pictures")
    args = parser.parse_args(argv)
    try:
        if args.page:
            print(f"Private page saved to {page(args.folder, args.page)}")
        if args.sit:
            if args.answer or args.yes or args.no:
                raise ValueError("a sitting asks for each answer itself: give it --by and nothing else")
            if not sys.stdin.isatty():   # answers piped in were read off no card
                raise ValueError("a sitting needs a person at a keyboard, and nobody is at one here. Run it in a terminal, or answer one card with --answer")
            sit(args.folder, args.by)
        if args.answer:
            if args.yes == bool(args.no):
                raise ValueError("answer with --yes, or with --no and what is wrong")
            row = answer(args.folder, args.answer, args.by, args.yes, args.no or "")
            print(f'{row["answer"]} kept for {row["card"][:8]}, by {row["by"]}: "{row["printed"]}"')
        remember(args.folder)
        cards, answers = cards_of(args.folder), answers_of(args.folder)
        for one in cards if not args.answer and not args.sit else []:
            state, who, when = standing(one, answers)
            print({"yes": f"answered yes by {who}, {when}", "no": f"answered no by {when}: {who}", "open": "NOT ANSWERED"}[state])
            print(in_words(one) + "\n")
        held = problems(args.folder)
    except (ValueError, OSError) as error:
        parser.exit(2, f"bill_cards: {error}\n")
    if not drawn_in(args.folder):
        print(NOTHING + ". The maker stopped before it drew anything:")
        for line in _held(args.folder) or ["it left no reason"]:
            print(f"  {line}")
        return 1
    open_ = sum(standing(one, answers)[0] != "yes" for one in cards)
    print(f"{len(cards)} cards, {open_} without a yes." + ("" if held else " Every card is answered."))
    for line in held if not cards else []:
        print(line)
    return 1 if held else 0


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    raise SystemExit(main())
