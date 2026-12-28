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
    python3 scripts/covers/bill_cards.py FOLDER --page review.html                the same, each card beside its picture
    python3 scripts/covers/bill_cards.py FOLDER --answer 3f9a1c20 --by "Ada Reed" --yes
    python3 scripts/covers/bill_cards.py FOLDER --answer 3f9a1c20 --by "Ada Reed" --no "the page says 74 trillion"

FOLDER holds the receipts: covers.json, bill-carousel.json, carousel-receipt.json, or the <file>.bill-cards.json that stands beside
a cut and an article figure. The answers are kept beside them in bill-answers.json. There is no way to answer them all at once. The name is typed by the person who read the source, for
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
    "quote": "Open the source. Are these its own words, and does the part that is printed mean what the whole sentence means?",
    "picture": "Open the picture's page. Is this that picture, by that artist, under that licence?",
    "made": "Was this picture made for this piece, and does nobody else own it?",
    "mark": "Are these words about that company, and is this its own mark?",
    "look": "Look at the picture. Is it right as it stands?",
}
WORDED = ("figure", "words", "quote")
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


def card(kind, printed, recorded=None, source="", link="", doubts=(), adds=(), also=()):
    """One claim of one picture. `recorded` is the whole sentence the piece records for it, or None when it records none. `also` is
    [(sentence, source, link)] for each further sentence its words lean on. What was added and what was left out is worked out
    here, by comparing the words (bill_truth.wording), and is never typed."""
    printed, recorded = " ".join(str(printed).split()), " ".join(recorded.split()) if recorded else None
    also = [{"recorded": " ".join(line.split()), "source": title, "date": _when(title), "link": address} for line, title, address in also]
    if link and "://" not in link and (ROOT / link).is_file():   # a test of our own: its record is here, so its words are looked up in it
        import cover_facts
        if recorded and not cover_facts.own_test_says({"file": link}, recorded):
            doubts = [*doubts, "the file our own test is recorded in does not hold this sentence word for word. Find the result in it"]
        link = f"{link} (sha256 {cover_facts.sha_of_text(ROOT / link)[:12]})"
    out = {"kind": kind, "asks": ASKS[kind], "printed": printed, "recorded": recorded, "source": source, "date": _when(source), "link": link,
           "words_added": list(adds), "doubts": [line for line in doubts if line]}
    if also:
        out["also"] = also
    if kind in WORDED:
        import bill_truth
        said = bill_truth.wording(printed, [line for line in (recorded, *(row["recorded"] for row in also)) if line])
        out["wording"] = said
        out["words_added"] = [printed[a:b] for a, b in said["printed_marks"]]
    return out


def _claim(one):
    """What makes two claims one question: their words, the sentence and the source. The same words in capitals are the same words,
    and every company's mark is one question."""
    if one["kind"] == "mark":
        return "mark"
    return [one["kind"] in WORDED or one["kind"], one["printed"].casefold(), one["recorded"], one["source"], one["link"], one.get("also") or [],
            one["doubts"] if one["kind"] == "look" else []]


def identity(one):
    """The sha256 of a card's question. Which pictures were answered for is kept in the answer (`answer`, `standing`)."""
    return _sha(_claim(one))


def _sha(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8")).hexdigest()


def rank(one):
    """Where a card stands in the list: our own words, then a sentence cut short, then the source's words whole, then pictures, then
    the companies' marks."""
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
    for same, one in out.items():
        seen = one.pop("seen")
        if one["kind"] == "mark":
            one["words_added"] = list(dict.fromkeys(name for _, claim in seen for name in claim["words_added"]))
            one["printed"] = ", ".join(one["words_added"]) or one["printed"]
        doubts = {}
        for file, claim in seen:
            for line in claim["doubts"]:
                doubts.setdefault(line, []).append(file)
        named = len({file for file, _ in seen}) > 1
        one["doubts"] = [f'{", ".join(dict.fromkeys(files))}: {line}' if named and len(set(files)) < len(one["files"]) else line for line, files in doubts.items()]
        cards.append({"id": same, **one})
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


def stated(path):
    """What a file says of itself: the sha256 of the claims it prints, "" when it was drawn before that was kept, or None for a file
    of any other look."""
    path = Path(path)
    with path.open("rb") as file:
        head = file.read(4096)
        if path.suffix.lower() in VIDEOS or head[4:8] == b"ftyp":
            file.seek(max(0, path.stat().st_size - 4096))
            head = file.read(4096)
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
    needed = [{row["sha256"], *(row.get("holds") or [])} for row in one["files"] if digests is None or row["sha256"] in digests]
    settled = [None] * len(needed)
    for row in reversed(answers):
        if row.get("card") != one["id"] or row.get("answer") not in ("yes", "no"):
            continue
        try:
            said = row["answer"], reader(row.get("by")), date.fromisoformat(str(row.get("on"))).isoformat(), str(row.get("why") or "no reason given")
        except ValueError:
            continue
        settled = [known or (said if shas & set(row.get("pictures") or []) else None) for known, shas in zip(settled, needed)]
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
    lines += [f'  {said["lead"]}'] if said else []
    lines.append(f'  printed:  {_bracketed(one["printed"], said.get("printed_marks") or [])}')
    if one["kind"] in WORDED:
        lines += [f"  recorded: {_bracketed(line, marks)}" + (f' (from {row["source"]})' if row is not one and row["source"] else "") for line, marks, row in sentences(one)] \
            or ["  recorded: nothing. The piece records no sentence for it, so find it in the source"]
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


HOW = "Answer each with: python3 scripts/covers/bill_cards.py {} --answer ID --by \"NAME\" --yes (or --no \"what is wrong\"). The name is whoever opened the source and read the card"


def _homes(folder):
    """The folders whose receipts may name a file of this one: its own, and the one above a carousel's slides."""
    folder = Path(folder)
    return [folder, folder.parent] if folder.name == "carousel" else [folder]


def _drawing(path):
    """Whether a file is a picture or a video, by its name or by its first bytes, so one under another ending is known too."""
    if path.suffix.lower() in (*PICTURES, *VIDEOS):
        return True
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

    A file is known by its sha256 in a receipt of this look, wherever in the sent folder that receipt is or wherever on this
    machine it was drawn, and by the mark inside the file itself. A picture set inside a page or a zip is asked for as a file is.
    A file of any other look is let through untouched."""
    files = [(str(name), Path(path)) for name, path in files if Path(path).is_file()]
    seen = [(name, path) for name, path in files if path.suffix.lower() == ".json" or _drawing(path)]
    inside = [(f"{name} (a picture inside it)", hashlib.sha256(data).hexdigest(), _says(data[:4096]) if data[4:8] != b"ftyp" else _says(data[-4096:]))
              for name, path in files if not _drawing(path) for data in _held_in(path)]
    folders = [home for _, path in seen for home in _homes(path.parent)] + [home for folder in homes for home in _homes(folder)]
    if root is not None:
        folders += [path.parent for path in sorted(Path(root).rglob("*.json")) if path.name in RECEIPTS or path.name.endswith(BESIDE)]
    homes = {home: drawn_in(home) for home in dict.fromkeys(folders) if receipts(home)}
    wanted, where, out, loose = {}, {}, [], []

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
        digest = hashlib.sha256(path.read_bytes()).hexdigest() if says is not None or near is not None or homes or DRAWN.is_dir() else None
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
            f"source. {len(found)} to settle:\n" + "\n".join(found) + "\n" + HOW.format(" or ".join(str(home) for home in asked) or "FOLDER"))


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
           "pictures": [row["sha256"] for row in hits[0]["files"]],
           **({"why": " ".join(why.split())} if not yes else {}), "printed": hits[0]["printed"], "recorded": hits[0]["recorded"], "link": hits[0]["link"]}
    target = folder / ANSWERS
    if target.is_symlink():
        raise ValueError(f"{target} is a link: keep the answers beside their receipts")
    kept = {"schema": "bill-answers/1", "answers": [*[old for old in (_read(target) or {}).get("answers") or [] if isinstance(old, dict)], row]}
    temp = target.with_name(f".{ANSWERS}.{os.getpid()}")
    temp.write_text(json.dumps(kept, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    temp.replace(target)
    return row


STYLE = """.sources { list-style: none; margin: 0; padding: 0 } .sources > li { border-top: 2px solid; padding: 1rem 0 1.2rem }
.sources .said { font-weight: 700 } .sources dl { margin: .5rem 0; display: grid; grid-template-columns: max-content minmax(0, 1fr); gap: .3rem 1rem } .sources dt { opacity: .75 }
.compared img { width: 100%; height: auto; display: block }
.sources dd { margin: 0; overflow-wrap: anywhere } .sources .open { font-weight: 700; background: #ff6a4d; padding: .1rem .5rem; display: inline-block }
.sources .yes { background: #7ef0c0; padding: .1rem .5rem; display: inline-block } .sources .doubt { font-weight: 700 } .sources .lead { font-weight: 700; font-size: 1.15em; margin: .5rem 0 } .sources mark { background: #ffd84d; color: inherit }"""


def _shown(text, marks):
    out, at = "", 0
    for a, b in marks:
        out, at = f"{out}{escape(text[at:a])}<mark>{escape(text[a:b])}</mark>", b
    return out + escape(text[at:])


def as_html(cards, answers=()):
    """The cards of one picture, for a private review page. Nothing in it can answer one."""
    if not cards:
        return ""
    rows = []
    for one in cards:
        state, who, when = standing(one, list(answers))
        said = {"open": '<p class="open">Not answered yet</p>', "yes": f'<p class="yes">Yes, by {escape(who)}, {escape(when)}</p>',
                "no": f'<p class="open">No, by {escape(when)}: {escape(who)}</p>'}[state]
        link = f'<a href="{escape(one["link"], quote=True)}">{escape(one["link"])}</a>' if one["link"].startswith("https://") else escape(one["link"] or "none recorded")
        words = one.get("wording") or {}
        lead = f'<p class="lead">{escape(words["lead"])}</p>' if words else ""
        facts = [("Printed", _shown(one["printed"], words.get("printed_marks") or []))]
        if one["kind"] in WORDED:
            facts += [("Recorded", _shown(line, marks)) for line, marks, _ in sentences(one)] or [("Recorded", "Nothing. Find it in the source")]
        facts += [("Source", escape(one["source"]))] if one["source"] else []
        facts += [("Date", escape(one["date"]))] if one["date"] else []
        facts += [("Link", link)] if one["link"] or one["kind"] in LINKED else []
        rows.append(f'<li>{said}{lead}<p class="said">{escape(one["asks"])}</p><dl>{"".join(f"<dt>{a}</dt><dd>{b}</dd>" for a, b in facts)}</dl>'
                    + "".join(f'<p class="doubt">Look at this: {escape(line)}</p>' for line in one["doubts"]) + f'<p class="note"><code>{one["id"][:8]}</code></p></li>')
    return f'<h3 class="label">Compare with the source</h3><ul class="sources">{"".join(rows)}</ul>'


def page(folder, target):
    """A private page with each picture of a folder and its cards beside it. It opens offline and sends nothing."""
    folder = Path(folder)
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "post-pack"))
    from pack_review import PRIVATE_MARKER, private_path, stylesheet, write_private_html
    path = private_path(target, [folder])
    cards, answers, parts = cards_of(folder), answers_of(folder), []
    for digest, name in drawn_in(folder).items():
        file = folder / name
        if not file.is_file() or hashlib.sha256(file.read_bytes()).hexdigest() != digest:
            continue
        kind = "jpeg" if file.suffix.lower() in (".jpg", ".jpeg") else "png"
        mine = [one for one in cards if any(row["sha256"] == digest for row in one["files"])]
        parts.append(f'<section class="card"><h2>{escape(name)}</h2><div class="spread"><div><img alt="{escape(name)} as drawn" '
                     f'src="data:image/{kind};base64,{base64.b64encode(file.read_bytes()).decode("ascii")}"></div>'
                     f'<div>{as_html(mine, answers) or "<p>This picture prints no figure, no quote and no picture credit.</p>"}</div></div></section>')
    left = sum(standing(one, answers)[0] != "yes" for one in cards)
    own = STYLE + "main{width:min(100% - 2.4rem,72rem)}.spread{display:grid;gap:1.5rem 2.2rem;grid-template-columns:minmax(0,1fr) minmax(0,1.3fr)}.spread img{width:100%;height:auto;display:block}@media(max-width:48rem){.spread{grid-template-columns:minmax(0,1fr)}}"
    return write_private_html(path, f'''<!doctype html><html lang="en"><head><meta charset="utf-8">{PRIVATE_MARKER}<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; img-src data:; font-src data:; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<title>Compare with the sources</title><style>{stylesheet(LOOK, own)}</style></head><body class="{"hold" if left else "verified"}"><main>
<header><p>Content Engine</p><p class="status">{f"{left} not answered" if left else "All answered"}</p></header>
<h1>Compare with the sources</h1><p>Open each link, read the sentence, and answer the card with its id: python3 scripts/covers/bill_cards.py FOLDER --answer ID --by "YOUR NAME" --yes</p>
{"".join(parts)}<footer><p>Private review</p><p>Nothing sent</p></footer></main></body></html>''')


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--answer", metavar="ID", help="the card answered, by the first 8 or more characters of its id")
    parser.add_argument("--by", help="the name of whoever opened the source and read the card")
    parser.add_argument("--yes", action="store_true")
    parser.add_argument("--no", metavar="WHY")
    parser.add_argument("--page", type=Path, help="write a private page with each card beside its picture")
    args = parser.parse_args(argv)
    try:
        if args.page:
            print(f"Private page saved to {page(args.folder, args.page)}")
        if args.answer:
            if args.yes == bool(args.no):
                raise ValueError("answer with --yes, or with --no and what is wrong")
            row = answer(args.folder, args.answer, args.by, args.yes, args.no or "")
            print(f'{row["answer"]} kept for {row["card"][:8]}, by {row["by"]}: "{row["printed"]}"')
        remember(args.folder)
        cards, answers = cards_of(args.folder), answers_of(args.folder)
        for one in cards if not args.answer else []:
            state, who, when = standing(one, answers)
            print({"yes": f"answered yes by {who}, {when}", "no": f"answered no by {when}: {who}", "open": "NOT ANSWERED"}[state])
            print(in_words(one) + "\n")
        held = problems(args.folder)
    except (ValueError, OSError) as error:
        parser.exit(2, f"bill_cards: {error}\n")
    open_ = sum(standing(one, answers)[0] != "yes" for one in cards)
    print(f"{len(cards)} cards, {open_} without a yes." + ("" if held else " Every card is answered."))
    for line in held if not cards else []:
        print(line)
    return 1 if held else 0


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    raise SystemExit(main())
