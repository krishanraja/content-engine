#!/usr/bin/env python3
"""The cards a named reader answers before anything in the News Bill look is filed.

Code compares every number it can read (bill_numbers, bill_truth). It cannot tell whether a caption means what its source
means. So every figure, quote, photograph and doubt becomes one plain card: the words as they are printed, the whole recorded
sentence, the source with its date and link, and the pictures that print them. A named reader answers each card, and
scripts/post-pack/build.py files nothing that has an unanswered one. An answer is bound by sha256 to the exact words, the exact
sentence and the exact pictures, so a changed word or a redrawn picture asks again.

    python3 scripts/covers/bill_cards.py FOLDER                                   every card, and which are unanswered
    python3 scripts/covers/bill_cards.py FOLDER --page review.html                the same, each card beside its picture
    python3 scripts/covers/bill_cards.py FOLDER --answer 3f9a1c20 --by "Ada Reed" --yes
    python3 scripts/covers/bill_cards.py FOLDER --answer 3f9a1c20 --by "Ada Reed" --no "the page says 74 trillion"

FOLDER holds the receipts: covers.json, bill-carousel.json or carousel-receipt.json. The answers are kept beside them in
bill-answers.json. There is no way to answer them all at once. The name is whoever read the source: a session gives its own
name, and gives Krish's only when he answered that card himself.
"""
import argparse
import base64
from datetime import date
import hashlib
from html import escape
import json
import os
from pathlib import Path
import re
import sys
import zlib

LOOK = "news-bill"
ANSWERS = "bill-answers.json"
RECEIPTS = ("covers.json", "bill-carousel.json", "carousel-receipt.json")
ASKS = {
    "figure": "Open the source. Does it give this figure for the same thing, over the same time, and in the same direction as the printed words say?",
    "words": "Do the printed words say no more than the recorded sentence and its source do?",
    "quote": "Open the source. Are these its own words, and does the part that is printed mean what the whole sentence means?",
    "picture": "Open the picture's page. Is this that picture, by that artist, under that licence?",
    "made": "Was this picture made for this piece, and does nobody else own it?",
    "mark": "Are these words about that company, and is this its own mark?",
    "look": "Look at the picture. Is it right as it stands?",
}
LINKED = ("figure", "quote", "picture")   # a claim with somewhere to open; without a link its card says so
NOBODY = re.compile(r"(?:a |an |the |some)?(?:reader|person|human|someone|somebody|anyone|nobody|none|n/?a|me|i|x+|tbd|todo|test|unknown|name|editor|session|agent|ai)\W*", re.I)


def card(kind, printed, recorded=None, source="", link="", doubts=(), adds=()):
    """One claim of one picture. `recorded` is the whole sentence the piece records for it, or None when it records none."""
    from cover_facts import _dates
    try:
        found = _dates(source.partition(":")[0])[0] or _dates(source)[0]
    except ValueError:
        found = []
    day, month, year = found[0] if found else (None, None, None)
    when = "-".join(f"{part:02d}" for part in (year, month, day) if part)
    return {"kind": kind, "asks": ASKS[kind], "printed": " ".join(str(printed).split()), "recorded": " ".join(recorded.split()) if recorded else None, "source": source,
            "date": when, "link": link, "words_added": list(adds), "doubts": [line for line in doubts if line]}


def identity(one):
    """The sha256 of everything on a card and of the pictures that carry it."""
    rest = {key: value for key, value in one.items() if key != "id"}
    return hashlib.sha256(json.dumps(rest, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8")).hexdigest()


def gather(pictures):
    """The cards of a set, from [(file, sha256, [its claims])]. One claim printed on several pictures is one card that names them
    all."""
    out = []
    for file, digest, claims in pictures:
        for claim in claims:
            known = next((one for one in out if {k: v for k, v in one.items() if k != "files"} == claim), None)
            if known is None:
                known = {**claim, "files": []}
                out.append(known)
            if file not in [row["file"] for row in known["files"]]:
                known["files"].append({"file": file, "sha256": digest})
    return [{"id": identity(one), **one} for one in out]


# A picture in this look says so inside its own file, so one that was copied away from its receipts is still asked for its cards.
MARK = b"makeyourmindup-look\0news-bill"


def mark(path):
    """Write the look's name into a finished PNG or JPEG. Not one pixel changes."""
    path = Path(path)
    data = path.read_bytes()
    if MARK in data[:4096]:
        return
    if data[:8] == b"\x89PNG\r\n\x1a\n":
        end = 8 + 12 + int.from_bytes(data[8:12], "big")   # the header chunk always comes first
        chunk = b"tEXt" + MARK
        data = data[:end] + len(MARK).to_bytes(4, "big") + chunk + zlib.crc32(chunk).to_bytes(4, "big") + data[end:]
    elif data[:2] == b"\xff\xd8":
        end = 4 + int.from_bytes(data[4:6], "big") if data[2:4] == b"\xff\xe0" else 2
        data = data[:end] + b"\xff\xfe" + (len(MARK) + 2).to_bytes(2, "big") + MARK + data[end:]
    else:
        raise ValueError(f"{path.name} is no PNG and no JPEG")
    path.write_bytes(data)


def marked(path):
    """Whether a file is a picture this look drew."""
    with Path(path).open("rb") as file:
        return MARK in file.read(4096)


def _read(path):
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError, RecursionError):
        return None
    return data if isinstance(data, dict) else None


def receipts(folder):
    """[(name, receipt)] of the News Bill receipts in a folder. Any other look's receipt is left alone."""
    folder = Path(folder)
    found = [(name, _read(folder / name)) for name in RECEIPTS if (folder / name).is_file()]
    return [(name, data) for name, data in found if data and data.get("look") == LOOK]


def cards_of(folder):
    """Every card of a folder's receipts, each once."""
    out = {}
    for _, data in receipts(folder):
        for one in data.get("cards") or []:
            out[identity(one)] = {**one, "id": identity(one)}
    return list(out.values())


def drawn_in(folder):
    """{sha256: file} of every picture a folder's receipts say they drew."""
    out = {}
    for name, data in receipts(folder):
        for row in data.get("files") or [] if name == "covers.json" else data.get("slides") or []:
            if isinstance(row, dict) and row.get("sha256"):
                out[row["sha256"]] = str(row.get("file") or f"slide {row.get('slide')}")
    return out


def answers_of(folder):
    data = _read(Path(folder) / ANSWERS)
    return [row for row in (data or {}).get("answers") or [] if isinstance(row, dict)]


def reader(name):
    """The name a card was answered by, or ValueError for one that names nobody."""
    said = " ".join(str(name or "").split())
    if len(re.findall(r"[^\W\d_]", said)) < 3 or NOBODY.fullmatch(said):
        raise ValueError(f'"{said}" names nobody: give the name of whoever opened the source and read this card')
    return said


def standing(one, answers):
    """("yes", who, when), ("no", why, who) or ("open", "", ""). The newest answer to this exact card counts."""
    for row in reversed(answers):
        if row.get("card") != one["id"]:
            continue
        try:
            who, when = reader(row.get("by")), date.fromisoformat(str(row.get("on"))).isoformat()
        except ValueError:
            continue
        if row.get("answer") == "yes":
            return "yes", who, when
        if row.get("answer") == "no":
            return "no", str(row.get("why") or "no reason given"), who
    return "open", "", ""


def in_words(one):
    """A card as a reader is shown it in a terminal or in a refusal."""
    lines = [f'[{one["id"][:8]}] {one["kind"]} on {", ".join(row["file"] for row in one["files"])}', f'  printed:  {one["printed"]}']
    if one["kind"] in ("figure", "quote", "words"):
        lines.append(f'  recorded: {one["recorded"] or "nothing. The piece records no sentence for it, so find it in the source"}')
    if one["source"]:
        lines.append(f'  source:   {one["source"]}')
    if one["date"]:
        lines.append(f'  date:     {one["date"]}')
    if one["link"] or one["kind"] in LINKED:
        lines.append(f'  link:     {one["link"] or "none recorded"}')
    if one["words_added"]:
        lines.append(f'  words on the picture that the recorded sentence does not have: {", ".join(one["words_added"])}')
    lines += [f"  look at this: {line}" for line in one["doubts"]]
    return "\n".join([*lines, f'  {one["asks"]}'])


def problems(folder, digests=None):
    """Why the pictures of a folder may not be filed yet, or []. `digests` are the sha256s about to be filed ({sha256: name}); all
    of the folder's own when None."""
    folder = Path(folder)
    found, drawn = receipts(folder), drawn_in(folder)
    if not found:
        return [f"{folder} holds no receipt of a News Bill set, so nobody can say what was compared"]
    out = [f"{name} was drawn before its cards were kept: draw the set again" for name, data in found if "cards" not in data]
    wanted = drawn if digests is None else digests
    out += [f"{name} is not a picture its receipts in {folder} drew: file the ones they name, or draw the set again" for digest, name in wanted.items() if digest not in drawn]
    answers = answers_of(folder)
    for one in cards_of(folder):
        if not any(row["sha256"] in wanted for row in one["files"]):
            continue
        state, why, who = standing(one, answers)
        if state == "no":
            out.append(f"{who} answered no to this card, because {why}. Correct the piece and draw it again\n{in_words(one)}")
        elif state == "open":
            out.append(f"no reader has answered this card\n{in_words(one)}")
    return out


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
           **({"why": " ".join(why.split())} if not yes else {}), "printed": hits[0]["printed"], "recorded": hits[0]["recorded"], "link": hits[0]["link"]}
    target = folder / ANSWERS
    if target.is_symlink():
        raise ValueError(f"{target} is a link: keep the answers beside their receipts")
    kept = {"schema": "bill-answers/1", "answers": [*answers_of(folder), row]}
    temp = target.with_name(f".{ANSWERS}.{os.getpid()}")
    temp.write_text(json.dumps(kept, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    temp.replace(target)
    return row


STYLE = """.sources { list-style: none; margin: 0; padding: 0 } .sources > li { border-top: 2px solid; padding: 1rem 0 1.2rem }
.sources .said { font-weight: 700 } .sources dl { margin: .5rem 0; display: grid; grid-template-columns: max-content minmax(0, 1fr); gap: .3rem 1rem } .sources dt { opacity: .75 }
.compared img { width: 100%; height: auto; display: block }
.sources dd { margin: 0; overflow-wrap: anywhere } .sources .open { font-weight: 700; background: #ff6a4d; padding: .1rem .5rem; display: inline-block }
.sources .yes { background: #7ef0c0; padding: .1rem .5rem; display: inline-block } .sources .doubt { font-weight: 700 }"""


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
        facts = [("Printed", escape(one["printed"]))]
        if one["kind"] in ("figure", "quote", "words"):
            facts.append(("Recorded", escape(one["recorded"] or "Nothing. Find it in the source")))
        facts += [("Source", escape(one["source"]))] if one["source"] else []
        facts += [("Date", escape(one["date"]))] if one["date"] else []
        facts += [("Link", link)] if one["link"] or one["kind"] in LINKED else []
        facts += [("Words the sentence does not have", escape(", ".join(one["words_added"])))] if one["words_added"] else []
        rows.append(f'<li>{said}<p class="said">{escape(one["asks"])}</p><dl>{"".join(f"<dt>{a}</dt><dd>{b}</dd>" for a, b in facts)}</dl>'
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
