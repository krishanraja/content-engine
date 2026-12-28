#!/usr/bin/env python3
"""Render the image-led cover set from a piece folder or a cover-facts file."""
import argparse
from contextlib import ExitStack, contextmanager, nullcontext
from datetime import date
import hashlib
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile
from unittest.mock import patch

from PIL import Image

import bill_cards
import bill_picture
import bill_printed
import bill_records
import bill_sheets
import cover_outputs
import his_face
import news_bill
from cover_outputs import OUTPUTS
from cover_facts import WIDE_QUOTE, Wrong, person_eligible, pick, picture_line, previous_families, quote_too_long, resolve_stills, source_entry, source_quote, still_credit, still_entry, tall_stills, wide_still
from layout import ROOT, credit, document

sys.path.insert(0, str(ROOT / "scripts"))
import look as looks

LIBRARY = ROOT / "docs/ve/cards/library"
sys.path.insert(0, str(LIBRARY))
from thumb_gate import measure
from frame_capture import workspace
from proof import capture
from wide_type import measure_wide_type


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_record(path, value):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
        temp = Path(f.name)
    try:
        temp.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        temp.replace(path)
    finally:
        temp.unlink(missing_ok=True)


@contextmanager
def browser_session():
    # Imported here so the tests that never open a browser run where Playwright is not installed (quick CI).
    from playwright.sync_api import sync_playwright
    if os.name == "nt":
        from render import anonymous_driver
        pipe = patch("asyncio.create_subprocess_exec", anonymous_driver)
    else:
        pipe = nullcontext()
    with pipe, sync_playwright() as engine:
        browser = engine.chromium.launch()
        try:
            yield browser
        finally:
            browser.close()


def size_of(fmt, crop_holds=None):
    """The size of one format. Only the News Bill turns the crops on, and its Substack cover has a size of its own."""
    return cover_outputs.outputs(bill_cards.LOOK if crop_holds else None)[fmt][1]


def two_sheets(regions):
    """What leaves the box a two-sheet Substack cover keeps in every crop, or stands under a video's play button (bill_sheets.SAFE, BUTTON)."""
    left, top, right, bottom = bill_sheets.SAFE
    button = next((r for r in regions if r["role"] == "button"), None)
    out = []
    for r in regions:
        if r["role"] not in ("text", "mark", "proof", "subject"):
            continue
        if r["left"] < left - 3 or r["right"] > right + 3 or r["top"] < top - 10 or r["bottom"] > bottom + 10:
            out.append(f"{r['role']} outside {left},{top} to {right},{bottom}, which every crop of a Substack cover keeps: it stands at "
                       f"{r['left']:.0f},{r['top']:.0f} to {r['right']:.0f},{r['bottom']:.0f}. Shorten the words, or show another ground (image_led.substack_ground)")
        if button and r["role"] != "subject":
            x, y, round_ = (button["left"] + button["right"]) / 2, (button["top"] + button["bottom"]) / 2, (button["right"] - button["left"]) / 2
            if (max(r["left"] - x, 0, x - r["right"]) ** 2 + max(r["top"] - y, 0, y - r["bottom"]) ** 2) ** .5 < round_ - 3:
                out.append(f"{r['role']} under the play button Substack lays over a video's cover")
    return out


def safe_area(fmt, regions, crop_holds=None):
    width, height = size_of(fmt, crop_holds)
    issues = []
    if fmt == "substack" and crop_holds:
        issues.extend(two_sheets(regions))
    elif fmt == "substack" and (cover_outputs.SUBSTACK_3X2_HOLDS if crop_holds is None else crop_holds):
        issues.extend(cover_outputs.crop_3x2(regions))
    for rect in regions:
        role = rect["role"]
        if role == "button":
            continue
        top, bottom, left, right = 0, height, 0, width
        if fmt == "vertical":
            if role in ("text", "mark"):
                top, bottom = 330, 1180
            elif role == "subject":
                top, bottom = 240, 1680
            elif role == "proof":
                right = 930
                top, bottom = 330, 1180
        if fmt == "carousel" and role in ("text", "mark"):
            left, right = 34, width - 34
        # YouTube prints the video's length over the bottom right corner (COVERS-PLAYBOOK.md, "Duration badge
        # keep-out"). Held for a look that turns the crops on; v5 is as it was.
        if (fmt == "youtube" and crop_holds and role in ("text", "mark") and rect["right"] > 1080.5
                and rect["bottom"] > 630.5):
            issues.append(f"{role} under the video length badge, right of 1080 and below 630")
        if (rect["left"] < left - 0.5 or rect["right"] > right + 0.5 or
                rect["top"] < top - 0.5 or rect["bottom"] > bottom + 0.5):
            issues.append(f"{role} outside {left},{top} to {right},{bottom}" + (
                f": it stands at {rect['left']:.0f},{rect['top']:.0f} to {rect['right']:.0f},{rect['bottom']:.0f}. Shorten the headline or the words "
                "under it, so all of them have room" if crop_holds and role == "text" else ""))
    return list(dict.fromkeys(issues))


def screenshot(browser, html, fmt, output, crop_holds=None):
    width, height = size_of(fmt, crop_holds)
    pg = browser.new_page(viewport={"width": width, "height": height}, device_scale_factor=1, offline=True)
    try:
        pg.goto(html.as_uri())
        regions = pg.evaluate("window.coverReady")
        kwargs = {"quality": 95} if output.suffix == ".jpg" else {}
        pg.screenshot(path=output, **kwargs)
        fitted = measure_wide_type(pg, output) if fmt in ("youtube", "substack") else None
        if fitted is not None:
            fitted["words"] = pg.evaluate("""() => (document.querySelector('.hl.fit') ||
                document.querySelector('.fit'))?.innerText || ''""")
        if fitted is not None and crop_holds:   # a page of two sheets may set its headline in two parts
            fitted["words"] = pg.evaluate("() => Array.from(document.querySelectorAll('.hl.fit'), e => e.innerText).join(' ')") or fitted["words"]
        if fmt == "vertical":
            fitted = {"words": pg.evaluate("""() => Array.from(document.querySelectorAll('.fit'),
                e => e.innerText).join(' ')""")}
        if fmt == "carousel":
            # Read the selected, fitted headline from this very frame. The figure family also has a number.
            fitted = pg.evaluate("""() => {
                const title = document.querySelector('.hl.fit') || document.querySelector('.fit');
                return {words: title.innerText, px: parseFloat(getComputedStyle(title).fontSize)};
            }""")
        if crop_holds:
            # The lines as they were broken, and the company marks that were set, read from this very frame.
            fitted["drawn"] = pg.evaluate("""() => ({
                lines: [...(document.querySelector('.hl.fit') || document.querySelector('.fit')).querySelectorAll('.ln')].map(e => e.textContent),
                left_out: document.body.dataset.scrap ? [document.body.dataset.scrap, document.body.dataset.scrapWhy] : null,
                logos: [...document.querySelectorAll('.logo')].filter(e => e.offsetWidth).map(e => e.getAttribute('aria-label')),
                // The page's picture: how it was kept whole, and the size it is drawn at against its own.
                picture: (one => one && {file: decodeURIComponent(one.src.split('/').at(-1)), how: one.dataset.how, scale: Number(one.dataset.scale)})(document.querySelector('img[data-how]')),
                // How much of its band a quote's lines fill, and how much of the measure its shortest line does.
                quote_fill: (quote => quote && quote.offsetHeight / (quote.parentElement.clientHeight || 1))(document.querySelector('[data-field="quote"]')),
                quote_across: (quote => quote && Math.min(...[...quote.children].map(line => {
                    const range = document.createRange(); range.selectNodeContents(line); return range.getBoundingClientRect().width; })) / quote.clientWidth)(document.querySelector('[data-field="quote"]'))})""")
            if fitted["drawn"]["picture"] and (at := bill_picture.seen_at(regions, width, height)):
                fitted["drawn"]["picture"]["seen_at"] = at
        return safe_area(fmt, regions, crop_holds), fitted, regions
    finally:
        pg.close()


def system_of(fmt):
    return "wide" if fmt in ("youtube", "substack") else "vertical"


NOT_FILED = "drawn-not-filed"   # beside a held News Bill receipt: the formats that passed, to look at
# A quote stands on a wide cover only where it fills it: every line at least this share of the measure, and the lines together this
# share of their band. Where they do not, the headline stands alone.
ACROSS, FILLED = .85, .5


def largest_headline(browser, facts, fmt, family, doc, dest, gate):
    """Leave in `doc` the headline page whose lettering is the largest of those the 160 px gate passes, on the piece's own breaks
    where they stand nearly as large. Where none passes, the page is left as it is and the gate says why."""
    html, best = doc.read_text(encoding="utf-8"), None
    for own, pages in news_bill.headline_pages(html, news_bill.headline_rows(facts, fmt, family)[0]):
        for page in pages:
            doc.write_text(page, encoding="utf-8")
            try:
                problems, fitted, regions = screenshot(browser, doc, fmt, dest, crop_holds=True)
            except Exception:
                continue   # a line that cannot meet both edges of this measure may meet a shorter one's
            if problems or measure(dest, fitted, **gate)[1]:
                continue
            letters = [r for r in regions if r["role"] == "text"][:len(fitted["drawn"]["lines"])]
            size = sum((r["bottom"] - r["top"]) * (r["right"] - r["left"]) for r in letters) * (1.25 if own else 1)
            size *= .7 if news_bill.parted(fitted["drawn"]["lines"]) else 1
            if best is None or size > best[0]:
                best = (size, page)
            break
    doc.write_text(best[1] if best else html, encoding="utf-8")


def bill_page(get_browser, facts, base, fmt, family, still, doc, dest, vertical_family):
    """Draw one News Bill page: (problems, fitted, regions). Its words stay inside Substack's 3:2 crop; v5 templates predate
    that hold. A wide family has more than one page (news_bill.wide_layouts): the first that passes every check is kept, and
    `passed_over` on the receipt says why the one before it was not. A quote that leaves its page empty is not drawn. A figure that
    no wide page can set gives way to the headline over the same picture, and a first slide whose headline stands too low on its own
    breaks is broken again over more lines."""
    wide = fmt in news_bill.WIDE
    gate = dict(vertical_family=None if wide else vertical_family, sidebar=fmt != "substack")
    if fmt == "substack":
        family = "object"   # its pages print no quote of the family's and no figure (bill_sheets.py)
    options = [(name, picture, family, False) for name, picture in news_bill.pages(facts, base, fmt, family, still)]
    if wide and family == "number":
        options += [(name, picture, "object", False) for name, picture in news_bill.pages(facts, base, fmt, "object", still)]
    if fmt == "carousel" and family != "marks" and not (facts.get("image_led", {}).get("breaks") or {}).get(fmt):
        options = [(name, picture, kind, again) for name, picture, kind, _ in options for again in (False, True)]
    refused, unfit, best, passed_over, asked = None, None, None, {}, family
    for at, (name, picture, family, again) in enumerate(options):
        if name == "headline" and best and not best[0][0]:
            break   # a picture is given up for a page that is refused, never for a line of the headline that could break better
        page_name = ("headline and " if family != asked and name != "headline" else "") + (name or "band") + (" with the cut-out" if picture != still and name != "person" else "") + (" on other breaks" if again else "")
        if at or name in bill_sheets.GROUNDS:
            html = news_bill.document(facts, base, fmt, family, picture, None, name)[0]
            doc.write_text(news_bill.broken_again(html) if again else html, encoding="utf-8")
        try:
            crossed = None if name == "headline" or name in bill_sheets.GROUNDS else news_bill.check_owner(facts, base, fmt, family, picture)
            if name == "headline":
                largest_headline(get_browser(), facts, fmt, family, doc, dest, gate)
            drawn = screenshot(get_browser(), doc, fmt, dest, crop_holds=True)
            # The words under a bill start as large as their box allows. Where that is too busy at stamp size they step
            # down, never below the template's floor, and the first size that passes is kept. So do a page's company marks.
            smaller = bill_sheets.calmer if name in ("marks", "marks-over") else news_bill.leaner
            for leaner in smaller(doc.read_text(encoding="utf-8")):
                if "busy" not in measure(dest, drawn[1] if wide else None, **gate)[1]:
                    break
                doc.write_text(leaner, encoding="utf-8")
                drawn = screenshot(get_browser(), doc, fmt, dest, crop_holds=True)
        except Exception as exc:
            # Beside the picture the words have the most room, so what is wrong with them there is what a person can act on. A
            # picture that does not fit one page and words that do not fit the other are two ways out, and both are said.
            if "cannot fill its box" in str(exc):
                unfit = unfit or exc
            else:
                refused = exc if refused is None or name == "side" else refused
            passed_over[page_name] = news_bill.refusal(facts, fmt, family, exc)
            continue
        low = fmt == "carousel" and news_bill.low_headline(dest)
        if low:
            drawn[0].append(low)
        fails, about = measure(dest, drawn[1] if wide else None, **gate)[1], drawn[1]["drawn"]
        about["crossed"] = crossed
        if family != asked:
            about["family"] = family
        fill, across = about.get("quote_fill"), about.get("quote_across")
        if wide and fill is not None and (fill < FILLED or across < ACROSS):
            passed_over[page_name] = f"the quote's shortest line fills {across:.0%} of the measure and its lines {fill:.0%} of their band, and the least is {ACROSS:.0%} and {FILLED:.0%}"
            refused = refused or ValueError(passed_over[page_name])
            continue
        split = wide and news_bill.parted(about["lines"])
        if fmt == "carousel" and not again and len(about["lines"]) == 1 and " " in about["lines"][0].strip():
            split = "a headline on one line leaves the first slide half empty"   # kept only where two or more lines do not pass
        if name:
            about["layout"] = name
        standing = (bool(fails or drawn[0]), bool(split))
        if best is None or standing < best[0]:
            best = (standing, drawn, dest.read_bytes(), doc.read_text(encoding="utf-8"), page_name)
        if standing == (False, False):
            break
        passed_over[page_name] = "; ".join([*(f"160 px {fail}" for fail in fails), *drawn[0], *([split] if split else [])])
    if best is None:
        said = [news_bill.refusal(facts, fmt, family, exc) for exc in (unfit, refused) if exc]
        raise ValueError(" Or, on its other page: ".join([said[0], *(line.partition(": ")[2] for line in said[1:])])) from (unfit or refused)
    _, drawn, image, page, page_name = best
    dest.write_bytes(image)
    doc.write_text(page, encoding="utf-8")
    passed_over.pop(page_name, None)
    if passed_over:
        drawn[1]["drawn"]["passed_over"] = passed_over
    return drawn


def build(facts_path, out, systems, assets=None, review=None, look=None):
    """`look` is a name asked for (scripts/look.py). Without one the piece's own look is drawn, then the look of the set
    already made here, then the default in config/look.json."""
    facts_path = facts_path.resolve()
    if facts_path.is_dir():
        facts_path /= "cover-facts.json"
    base = (assets or facts_path.parent).resolve()
    out = out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    if review:
        review = review.resolve()
        if review == out:
            raise ValueError("Use separate review and post-pack directories.")
        review.mkdir(parents=True, exist_ok=True)
    record = {"renderer": "scripts/covers/make_covers.py", "facts": facts_path.name,
              "families": {}, "inputs": {}, "credits": [], "still_briefs": [], "files": [], "issues": []}
    # A consumer verifies this receipt before taking bytes, including during a rerun.
    lock = out / ".covers-running"
    try:
        lock.touch(exist_ok=False)
    except FileExistsError:
        raise ValueError(f"Another render owns {lock}. If the process died, remove its lock before retrying.") from None
    target = out / "covers.json"
    try:
        shutil.rmtree(out / NOT_FILED, ignore_errors=True)
        record["status"] = "rendering"
        prior = None
        if target.is_file() and not target.is_symlink():
            try:
                prior = json.loads(target.read_text(encoding="utf-8"))
            except (ValueError, RecursionError):
                prior = None
            if isinstance(prior, dict) and prior.get("status") == "passed":
                write_record(out / "covers-previous.json", prior)
        look = looks.look_for(look, [prior] if isinstance(prior, dict) and prior.get("status") == "passed" else [], piece=facts_path)
        if looks.names_itself(look, facts_path):
            record["look"] = look   # a receipt that names no look is v5, as every receipt was before looks existed
        write_record(target, record)
        facts_bytes = facts_path.read_bytes()
        record["facts_sha256"] = hashlib.sha256(facts_bytes).hexdigest()
        facts = json.loads(facts_bytes.decode("utf-8-sig"))
        if look == "news-bill":
            def picked(given):
                before = previous_families(given, facts_path.parent)["families"]
                return {system: pick(given, base, system, before, look) for system in systems}
            lacks = news_bill.shape_problems(facts, base, picked)
            if lacks:
                raise Wrong(lacks)
        record.update(piece_id=facts.get("piece_id"), date=facts["date"])
        previous = previous_families(facts, facts_path.parent)
        record["previous_published"] = previous
        if look == "news-bill":
            sheets = bill_sheets.pair(facts, previous.get("sheets"))
            facts["image_led"]["sheets"] = record["sheets"] = sheets   # the next piece reads them, so no two neighbours share a sheet
        if look == "news-bill" and "wide" in systems:
            if facts["image_led"].get("source_frame") is True and not facts["image_led"].get("proof_capture"):
                try:
                    with ExitStack() as own:
                        facts["image_led"]["proof_capture"] = str(capture(lambda: own.enter_context(browser_session()), facts, base, ROOT / ".cache/image-led-proofs"))
                    facts["image_led"]["proof_photo_free"] = True   # proof.py takes every picture off the page before it photographs it
                except Exception as error:
                    record.setdefault("notes", []).append(f"substack: the source's page could not be photographed ({(str(error) or type(error).__name__).splitlines()[0]}), so its cover shows the next thing the piece has")
            record.setdefault("notes", []).extend(f"substack: {line}" for line in bill_sheets.pages(facts, base, "substack", bill_sheets.words_of(facts, "substack"))[1])
        if look == "news-bill" and person_eligible(facts.get("image_led", {}).get("person"), base):
            record.setdefault("notes", []).append("this piece holds a portrait (image_led.person): the News Bill shows it on the Substack cover alone. For a cover with it on every "
                                                  f"channel, draw the whole piece in v5: {looks.way_to(facts_path)}. A cover with the maker's own "
                                                  "face needs no such move: ask for it in image_led.his_face")
        families = record["families"]
        for system in systems:
            families[system] = pick(facts, base, system, previous["families"], look)
        if look == "news-bill" and families.get("wide") == "object" and quote_too_long(facts) and not wide_still(facts)[0]:
            record.setdefault("notes", []).append(f"the quote is {quote_too_long(facts) + WIDE_QUOTE} characters and a wide cover takes {WIDE_QUOTE}, so the wide covers carry "
                                                  "no quote. For a quote cover, record a shorter run of the same words that keeps their meaning in image_led.proof_quote_wide")
        if look == "news-bill" and "vertical" in systems and families["vertical"] != "marks" and not any(tall_stills(facts)):
            why = bill_sheets.tried("marks", bill_sheets.marks_of, facts, base, bill_sheets.words_of(facts, "vertical"))[1]
            record.setdefault("notes", []).extend([f"tall covers: {why}"] if why else [])
        art = facts.get("image_led", {})
        record["inputs"].update(series=facts["subchannel"], thumbnails=facts["thumbs"]["headline"],
                                cover=facts["cover"]["headline"], figure=art.get("figure"))
        if "portrait" in families.values():
            per = art["person"]
            record["credits"].append({"line": credit(per), "file_page": per["file_page"], "license": per["license"]})
            record["inputs"]["portrait"] = {"file": per["image"], "sha256": digest(base / per["image"])}
        if look == "news-bill":
            lacks = []
            for family in families.values():
                try:
                    news_bill.check_facts(facts, family)
                except ValueError as error:
                    lacks += getattr(error, "reasons", [str(error)])
            if lacks:
                raise Wrong(lacks)
        # The headline page needs no picture, so no brief asks for one.
        bare = look == "news-bill" and not wide_still(facts)[0]
        stills = resolve_stills(facts, base, {k: v for k, v in families.items() if not (bare and k == "wide")}, record["still_briefs"])
        owners, seen, pictures = {}, {}, []   # whose each picture is, what must be seen in it, and what each cover claims (bill_cards)
        art_stills = art.get("stills") or {}
        if look == "news-bill" and "vertical" in stills and art_stills.get("carousel"):
            # The first slide's picture is a third as tall as the 9:16 cover's: a piece may give it a still of its own.
            name, _ = still_entry(art_stills["carousel"])
            if not name or not (base / name).is_file():
                raise ValueError(f"image_led.stills.carousel names {name or 'no file'}, which is not in the piece's folder")
            stills["carousel"] = (base / name).resolve()
        for system, path in stills.items():
            name, whose = still_entry(art_stills.get(system) or art_stills.get("existing") or facts.get("still"))
            if look == "news-bill" and name:
                still = still_credit(name, whose)   # refused when nobody can say whose photograph it is
            else:
                still = still_credit(name, whose) if whose else None
            if still and look != "news-bill" and not still.get("license"):
                still = None   # v5 credits a photograph somebody else took, and no other
            if still:
                owners[system] = still
                seen[system] = bill_picture.words(whose["subject"]) if look == "news-bill" and (whose or {}).get("subject") else None
            if still and still not in record["credits"]:
                record["credits"].append(still)
                if look == "news-bill":
                    # What is compared on every cover is routine; what is owned by the piece's own word is a doubt.
                    record.setdefault("compare" if still.get("file_page") else "warnings", []).append(picture_line(still))
        record["inputs"]["stills"] = {key: {"file": path.name, "sha256": digest(path)} for key, path in stills.items()}
        if look == "news-bill":
            for key, path in stills.items():
                cut = news_bill.cut_of(facts, base, path)
                if cut:
                    record["inputs"]["stills"][key]["cutout"] = {"file": cut.name, "sha256": digest(cut)}
        with workspace(out) as stage, ExitStack() as stack:
            browser = None

            def get_browser():
                nonlocal browser
                if browser is None:
                    browser = stack.enter_context(browser_session())
                return browser

            proof = None
            if set(families.values()) & {"receipt", "evidence"}:
                spec = facts["cover"]["proof"]
                if look == "news-bill":
                    # This look sets the source's own words in type, so no page is captured.
                    record["inputs"]["proof"] = {"source": spec, "quote": source_quote(facts),
                                                 "mark": art.get("proof_mark"),
                                                 "wide_quote": art.get("proof_quote_wide"),
                                                 "address": source_entry((facts.get("sources") or {}).get(spec.get("source")))[1]}
                else:
                    proof = capture(get_browser, facts, base, ROOT / ".cache/image-led-proofs")
                    record["inputs"]["proof"] = {"source": spec, "file": proof.name, "sha256": digest(proof)}
            jobs, named = [], cover_outputs.outputs(look)
            picture_of = lambda fmt, system: None if look == "news-bill" and news_bill.no_picture(facts, fmt) else stills.get(fmt) or stills.get(system)
            for system, family in families.items():
                for fmt in (("youtube", "substack") if system == "wide" else ("vertical", "carousel")):
                    html, logos = document(facts, base, fmt, family, picture_of(fmt, system), proof, look)
                    doc = stage / f"{fmt}.html"
                    doc.write_text(html, encoding="utf-8")
                    if review:
                        shutil.copyfile(doc, review / doc.name)
                    jobs.append((fmt, doc, logos))
            for fmt, doc, logos in jobs:
                name, size = named[fmt]
                dest = stage / name
                dest.parent.mkdir(exist_ok=True)
                family = families[system_of(fmt)]
                if look == "news-bill":
                    still = picture_of(fmt, system_of(fmt))
                    try:
                        news_bill.check_still(facts, still, family, (fmt,))
                        problems, fitted, regions = bill_page(get_browser, facts, base, fmt, family, still, doc, dest, families.get("vertical"))
                    except ValueError as error:
                        # One format that cannot be drawn does not keep the rest from being seen. The set stays held: nothing files it.
                        record["issues"].append(str(error))
                        continue
                    if review:
                        shutil.copyfile(doc, review / doc.name)
                else:
                    problems, fitted, regions = screenshot(get_browser(), doc, fmt, dest)
                drawn = fitted.pop("drawn", None) if fitted else None
                files = [(fmt, dest)]
                if fmt == "vertical":
                    tall = stage / named["tall"][0]
                    with Image.open(dest) as image:
                        image.convert("RGB").save(tall, quality=95)
                    files.append(("tall", tall))
                for channel, path in files:
                    if look == "news-bill":
                        # What it prints is worked out first, because the file itself says the sha256 of its claims.
                        notes = news_bill.receipt(facts, channel, family, drawn, base)
                        whose = (owners.get(fmt) or owners.get(system_of(fmt))) if drawn.get("picture") else None
                        people = []
                        if drawn.get("layout") == "person":
                            person = bill_sheets.person_of(facts, base)
                            whose, people = person["credit"], [person["said"]]
                            record["inputs"]["portrait"] = {"file": person["file"].name, "sha256": digest(person["file"])}
                            if whose not in record["credits"]:
                                record["credits"].append(whose)
                                record.setdefault("compare", []).append(picture_line(whose))
                        if drawn.get("layout") == "source":
                            piece = bill_sheets.source_piece(facts, base)
                            record["inputs"]["source_frame"] = {"file": piece["file"].name, "sha256": digest(piece["file"]), "says": piece["says"], "line": piece["line"]}
                        claims = notes.pop("claims") + ([news_bill.picture_card(facts, base, still, fmt, whose, f"this is {people[0]}, and the story is about them" if people else seen.get(fmt) or seen.get(system_of(fmt)) or "")]
                                                         if whose else [])
                        # Every other line the finished page prints is a line of ours, and goes on the set's one card for those.
                        claims += bill_printed.claim(doc.read_text(encoding="utf-8"), claims, bill_printed.on_file(facts, people), f"the {channel} cover", article=bill_records.article(facts, base))
                        bill_cards.mark(path, claims)
                    item = {"format": channel, "file": named[channel][0], "dimensions": list(size),
                            "sha256": digest(path), "logos": logos, "safe_area": problems}
                    if channel == "substack":
                        # Measured always; it holds only once SUBSTACK_3X2_HOLDS is on (cover_outputs.py).
                        item["crop_3x2"] = cover_outputs.crop_3x2(regions, look)
                    if channel == "vertical":
                        # The tall JPEG is encoded directly from this PNG and shares its geometry.
                        item["regions"] = regions
                    if channel != "carousel" and fitted and fitted.get("words"):
                        item["headline"] = {"words": fitted["words"]}
                    vertical_family = families.get("vertical") if fmt in ("vertical", "carousel") else None
                    if channel == "carousel":
                        item["headline"] = fitted
                    metrics, fails = measure(path, fitted if channel in ("youtube", "substack") else None,
                                             vertical_family=vertical_family,
                                             sidebar=channel != "substack")
                    item["gate_160"] = {"metrics": metrics, "fails": fails}
                    record["issues"].extend(news_bill.held(facts, channel, "marks" if ((drawn or {}).get("layout") or "").startswith("marks") else family, failure, metrics) if look == "news-bill"
                                            else f"{channel}: 160 px {failure}" for failure in fails)
                    if channel == "youtube" and path.stat().st_size > 2 * 1024 * 1024:
                        record["issues"].append("YouTube thumbnail exceeds 2 MiB")
                    record["files"].append(item)
                    record["issues"].extend(f"{channel}: {issue}" for issue in problems)
                    if look == "news-bill":
                        item.update(notes.pop("item"))
                        item["claims"] = claims
                        pictures.append((item["file"], item["sha256"], claims))
                        notes["notes"] = news_bill.remarks(channel, family, drawn, path)
                        for key, rows in notes.items():
                            record.setdefault(key, []).extend(row for row in rows if row not in record.get(key, []))
                    if review:
                        preview = review / item["file"]
                        preview.parent.mkdir(exist_ok=True)
                        shutil.copyfile(path, preview)
            if look == "news-bill":
                record["cards"] = bill_cards.gather(pictures)
            if not record["issues"]:
                write_record(stage / target.name, dict(record, status="passed"))
                cover_outputs.install(stage, out, [item["file"] for item in record["files"]], target.name)
                record["status"] = "passed"
                if look == "news-bill":
                    bill_cards.remember(out)
            elif look == "news-bill":
                # What passed is kept where a person can look at it and nothing files it: the receipt says the set is held.
                stopped = {issue.split(":")[0] for issue in record["issues"]}
                passed = [item for item in record["files"] if item["format"] not in stopped]
                for item in passed:
                    shown = out / NOT_FILED / item["file"]
                    shown.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copyfile(stage / item["file"], shown)
                record["held"] = {"formats": [fmt for fmt in OUTPUTS if fmt in [*(job[0] for job in jobs), *(["tall"] if "vertical" in families else [])]
                                              and fmt not in {item["format"] for item in passed}],
                                  "drawn": [f'{NOT_FILED}/{item["file"]}' for item in passed]}
    except Exception as exc:
        # A failed run invalidates the previous receipt even if a browser or converter crashed.
        record["status"] = "held"
        record["issues"].extend(getattr(exc, "reasons", None) or [(str(exc) or type(exc).__name__).splitlines()[0]])
    finally:
        if record["status"] != "passed":
            record["status"] = "held"
            write_record(out / "covers.json", record)
        # Keep the lock if even writing a held receipt failed. An old pass must not become current.
        lock.unlink()
    return record


def draw_faces(facts_path, out, systems, review=None):
    """Draw the covers with his face a piece asks for (image_led.his_face), in v5, into `out`, whatever look the piece is in. The piece's
    look is neither read nor written. They pass v5's own gates, and each file's row says why it is v5 and which channels it is for."""
    facts_path = facts_path / "cover-facts.json" if facts_path.is_dir() else facts_path
    out = out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    lock = out / ".covers-running"
    try:
        lock.touch(exist_ok=False)
    except FileExistsError:
        raise ValueError(f"Another render owns {lock}. If the process died, remove its lock before retrying.") from None
    record = {"renderer": "scripts/covers/make_covers.py", "facts": facts_path.name, "look": his_face.plan()["look"], "why": his_face.plan()["why"], "status": "rendering",
              "families": {system: his_face.FAMILY for system in systems}, "inputs": {}, "credits": [], "still_briefs": [], "files": [], "issues": []}
    target = out / "covers.json"
    try:
        write_record(target, record)
        facts_bytes = facts_path.read_bytes()
        facts = json.loads(facts_bytes.decode("utf-8-sig"))
        record.update(facts_sha256=hashlib.sha256(facts_bytes).hexdigest(), piece_id=facts.get("piece_id"), date=facts["date"])
        photo, sha = his_face.photo_of(facts)
        record["inputs"].update(series=facts["subchannel"], thumbnails=facts["thumbs"]["headline"], his_photo={"file": photo.name, "sha256": sha})
        if date.fromisoformat(facts["date"]).isocalendar().week % 2 == 0:
            record["notes"] = ["this is an even week, whose face covers are the generated variant. No template draws that one, so these are the real one: say so when you send them"]
        with workspace(out) as stage, browser_session() as browser:
            for system in systems:
                fmt = "youtube" if system == "wide" else "vertical"
                name, size = OUTPUTS[fmt]
                doc, dest = stage / f"{fmt}.html", stage / name
                doc.write_text(his_face.document(facts, fmt, size), encoding="utf-8")
                problems, fitted, regions = screenshot(browser, doc, fmt, dest)
                files = [(fmt, dest)]
                if fmt == "vertical":
                    with Image.open(dest) as image:
                        image.convert("RGB").save(stage / OUTPUTS["tall"][0], quality=95)
                    files.append(("tall", stage / OUTPUTS["tall"][0]))
                for shape, path in files:
                    metrics, fails = measure(path, fitted if fmt == "youtube" else None, vertical_family=his_face.FAMILY if fmt == "vertical" else None)
                    item = {"format": shape, "file": path.name, "dimensions": list(size), "sha256": digest(path), "logos": [], "safe_area": problems,
                            "headline": {"words": " ".join(his_face.words(facts))}, "gate_160": {"metrics": metrics, "fails": fails}, "his_face": his_face.entry(shape)}
                    if shape == "vertical":
                        item["regions"] = regions
                    record["files"].append(item)
                    record["issues"] += [f"{shape}: {issue}" for issue in problems] + [f"{shape}: 160 px {fail}" for fail in fails]
                    if shape == "youtube" and path.stat().st_size > 2 * 1024 * 1024:
                        record["issues"].append("YouTube thumbnail exceeds 2 MiB")
                    if review:
                        review.mkdir(parents=True, exist_ok=True)
                        shutil.copyfile(path, review / path.name)
            if not record["issues"]:
                write_record(stage / target.name, dict(record, status="passed"))
                cover_outputs.install(stage, out, [item["file"] for item in record["files"]], target.name)
                record["status"] = "passed"
    except Exception as exc:
        record["issues"].append((str(exc) or type(exc).__name__).splitlines()[0])
    finally:
        if record["status"] != "passed":
            record["status"] = "held"
            write_record(target, record)
        lock.unlink()
    return record


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("piece", type=Path)
    parser.add_argument("--wide", action="store_true")
    parser.add_argument("--vertical", action="store_true")
    parser.add_argument("--out", type=Path)
    parser.add_argument("--assets", type=Path, help="Base directory for the piece's relative asset paths")
    parser.add_argument("--review-dir", type=Path, help="Keep review HTML and candidate images, including held candidates")
    looks.add_argument(parser)
    args = parser.parse_args()
    facts = args.piece / "cover-facts.json" if args.piece.is_dir() else args.piece
    out = args.out or ROOT / ".cache/covers" / facts.parent.name / facts.stem
    systems = [k for k in ("wide", "vertical") if getattr(args, k)] or ["wide", "vertical"]
    undo = lambda: None  # noqa: E731
    try:
        # One look for the whole piece: this settles it in cover-facts.json, and every other maker reads it there.
        look, undo = looks.settle(facts, args.look, [out / "covers.json", out / "carousel-receipt.json"])
        result = build(facts, out, systems, args.assets, args.review_dir, look)
    except (ValueError, OSError, KeyError) as exc:
        undo()
        parser.exit(2, f"Cover render held: {exc}\n" + looks.way_out(exc, args.piece))
    if result["status"] != "passed":
        undo()
    faces = his_face.asked(json.loads(facts.read_text(encoding="utf-8-sig")))
    print(f"{result['status']}: {out / 'covers.json'}")
    for note in result.get("compare", []):
        print("compare:", note)
    for note in result.get("warnings", []):
        print("look at this:", note)
    for note in result.get("notes", []):
        print("note:", note)
    for issue in result["issues"]:
        print(issue)
    if way := looks.way_out(" ".join(result["issues"]), args.piece):
        print(way, end="")
    if result["still_briefs"] and result["status"] != "passed":
        # Neither look draws a tall cover without a picture, so the way on is a picture, or the wide covers alone.
        print(("No picture, and no company whose mark could stand in its place: a tall cover needs one or the other. Record a licensed still (docs/ve/cards/library/IMAGERY.md), or list "
               "the company the piece names in cover.rows with its logo. The wide covers need neither: add --wide." if look == bill_cards.LOOK else
               "No picture: a tall cover needs one in this look (docs/ve/cards/library/IMAGERY.md). The wide covers need none: add --wide.")
              + (f" v5 can draw a tall cover from a licensed portrait of a person in the story (image_led.person) and a wide one from the source's own page: {looks.way_to(args.piece)}"
                 if look == bill_cards.LOOK else ""))
    if (result.get("held") or {}).get("drawn"):
        print(f"held: {', '.join(result['held']['formats'])}. The other formats passed and are drawn in {out / NOT_FILED}, to look at. A set is filed only when every format of it passes")
    if result.get("look") == bill_cards.LOOK and result["status"] == "passed":
        waiting = [one for one in bill_cards.cards_of(out) if bill_cards.standing(one, bill_cards.answers_of(out))[0] != "yes"]
        print(f'{len(result["cards"])} cards to compare with their sources, {len(waiting)} without a yes. Nothing here is filed until a named reader has answered each: '
              f"python3 scripts/covers/bill_cards.py {out}")
    if not faces:
        return 0 if result["status"] == "passed" else 2
    # The covers with his face stand beside the piece's own, in v5, and the piece's look stays what it is.
    home = out / his_face.FOLDER
    drawn = draw_faces(facts, home, systems, args.review_dir and args.review_dir / his_face.FOLDER)
    print(f"{drawn['status']}: {home / 'covers.json'} (covers with his face, in {drawn['look']}: {drawn['why']})")
    for note in drawn.get("notes", []):
        print("note:", note)
    for issue in drawn["issues"]:
        print(issue)
    for item in drawn["files"] if drawn["status"] == "passed" else []:
        print(f"{item['file']}: for {', '.join(f'{name} ({what})' for name, what in item['his_face']['channels'].items())}")
    return 0 if result["status"] == drawn["status"] == "passed" else 2


if __name__ == "__main__":
    raise SystemExit(main())
