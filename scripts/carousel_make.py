#!/usr/bin/env python3
"""The one route a carousel is made by: the deck checked, the Library called by path, the drawn slides checked.

Krish, 26 Nov 2026: "Tell the Content-engine story intelligence for makeyourmindup v5 session that it is to enforce
carousel formatting." Every carousel content-engine makes goes through here (config/carousel-format.json route):

    python3 scripts/carousel_make.py <piece> --set <set> --deck DECK.json --out <folder> [--report PRIVATE.html]

1. The Library must be on this checkout (scripts/library/make_piece.py and scripts/covers/make_covers.py, which land
   on main since #984). Absent: it refuses with "the v5 Library is not on this checkout yet" (exit 2) and
   never falls back to another renderer.
2. The deck (carousel-deck/3) must pass scripts/carousel_check.py: the set and piece it names are this run's, 4 to 7
   slides in the set's registry order, the cover from make_covers.py, the glance lines, the takeaway close. A refusal
   fails the run (exit 1) before anything is drawn.
3. make_piece.py <piece> --set <set> --deck DECK.json --out <folder> draws the inside and close in order, then
   make_covers.py <piece> --out <folder> draws the image-led cover at carousel/slide-01.png and writes covers.json.
   A Library refusal (its REFUSED stamp, a non-zero exit) fails the run.
4. Check the actual PNGs, in deck order, against the same layout bars as carousel_check.py --cards. The cover must
   be the one the approved cover renderer measured and recorded. Work in a clean staging directory so no previous
   slide can fill a gap in a partial render.
5. The repeat gate (scripts/repeat_gate.py --format carousel) runs on the drawn slides and writes
   <folder>/repeat-gate.json: a slide that fails a deterministic check for a correction Krish gave twice or more, traced
   to his own words, stops the run (exit 1); everything else it finds is flagged and printed, never stopped (Ruling,
   Krish, 2026-12-07). An unread list is flagged (exit 3). A broken gate stops the run. Only after every required
   check succeeds does the maker install the new files and write a passing carousel-receipt.json last.

Exit 0 made and passed; 1 refused (the reasons are printed); 2 the Library is not on this checkout. Local renders only:
nothing here posts, sends, publishes or spends.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(1, str(HERE / 'library'))
import bill_carousel  # noqa: E402
import carousel_check  # noqa: E402
import carousel_format  # noqa: E402
import look as looks  # noqa: E402
from covers import cover_outputs  # noqa: E402

ROOT = HERE.parent


class Refused(Exception):
    def __init__(self, message, code=1):
        super().__init__(message)
        self.code = code


RECOVERY = {
    'dependencies': ('Library maintainer', 'Check that both Library and cover tools are present on this checkout.'),
    'deck': ('Editor', 'Match the piece, set and text slots to the deck before drawing any slides.'),
    'library': ('Library maintainer', 'Check the Library refusal below. Keep the previous images aside.'),
    'signed sources': ('Library maintainer', 'Run python3 docs/ve/cards/library/render.py --check-still-sources and reconcile the changed artwork with the reviewed source.'),
    'signed frames': ('Library maintainer', 'Run python3 docs/ve/cards/library/render.py --check-locks --report <new-private-file.json> on the signing host. Preserve the signed hashes.'),
    'cover': ('Cover maker', 'Check the fitted cover words, source and measured cover receipt together.'),
    'slide set': ('Editor', 'Rebuild the complete deck in a fresh output folder. Never mix slides across runs.'),
    'layout': ('Editor', 'Review each named slide at phone size. Refer fixed template conflicts to the Library maintainer.'),
    'repeat check': ('Editor', 'Read the repeat check for these exact slides before retrying.'),
    'integrity': ('Editor', 'Keep the inputs unchanged through the last check and rerun the whole deck.'),
    'installation': ('Operator', 'Check space, file locks and write permissions. Verify the previous files before retrying.'),
}


def _argv(template, **fill):
    return [sys.executable if part == 'python' else part.format(**fill) for part in template]


def _run(argv, run=subprocess.run):
    done = run(argv, cwd=ROOT, capture_output=True, text=True)
    if done.returncode != 0:
        said = (done.stdout or '') + (done.stderr or '')
        raise Refused(f'the Library refused it ({" ".join(map(str, argv[1:3]))}):\n  ' + said.strip()[-1500:])
    return done


def _cover_sha(out: Path, first: str, headline, floor):
    """Use the same byte, dimensions, safe area and 160 px checks as the cover handoff."""
    try:
        data = cover_outputs.receipt(out / 'covers.json')
        slide = cover_outputs.validate_file(out / first, 'carousel', data)
        actual = slide.get('headline') or {}
        if ' '.join(actual.get('words', '').split()).casefold() != ' '.join(headline.split()).casefold():
            raise Refused('the fitted cover headline differs from the checked deck. Reconcile the cover facts and the deck')
        px = actual.get('px')
        if not isinstance(px, (int, float)) or not math.isfinite(px) or px < floor:
            raise Refused(f'the fitted cover headline measures {px} px. It needs at least {floor} px')
        return slide['sha256']
    except (OSError, ValueError, KeyError, AttributeError, TypeError) as error:
        raise Refused(f'{first} is not the slide covers.json records as passed: {error}') from None


def _record(path, record):
    with tempfile.TemporaryDirectory(dir=path.parent) as folder:
        temp = Path(folder) / path.name
        temp.write_text(json.dumps(record, indent=1) + '\n', encoding='utf-8')
        temp.replace(path)


def _install(stage, out, receipt):
    """Move only this maker's outputs. Roll back the batch if a file cannot be installed."""
    files = sorted(path.relative_to(stage) for path in stage.rglob('*') if path.is_file())
    files.remove(receipt)
    cover_outputs.install(stage, out, files, receipt)


def repeat_gate(piece, slides, out):
    """The repeat gate on the drawn slides: (exit code, receipt path). Its own output is printed as it runs."""
    import repeat_gate as gate
    receipt = Path(out) / 'repeat-gate.json'
    code = gate.main(['--format', 'carousel', '--piece', str(piece), '--files', *map(str, slides), '--receipt', str(receipt)])
    if code in (0, 3):
        record = gate.read_receipt(receipt)
        files = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in slides}
        problems, _ = gate.file_handoff(record, files, fmt='carousel', piece=str(piece))
        if problems:
            raise Refused('\n'.join(problems))
        if (code == 3) != (record.get('unread') is True):
            raise Refused('The repeat check and its receipt disagree. Run the complete carousel check again.')
    return code, receipt


def make(piece, set_name, deck_path, out, run=subprocess.run, root=ROOT, gate=repeat_gate, *, report=None, look=None):
    """Make the carousel, or Refused. Returns the receipt. `look` is a look asked for by name (scripts/look.py);
    without one the piece's own look is drawn, then the look its cover or its last carousel here was made in, then the default."""
    fmt = carousel_format.rules()
    out = Path(out).resolve()
    try:
        look = looks.look_for(look, [out / 'covers.json', out / fmt['route']['receipt']], piece=root / piece)
        set_name = bill_carousel.twin(set_name, look)
    except (looks.LookError, bill_carousel.BillError) as error:
        raise Refused(str(error)) from error
    if report:
        import carousel_review
        try:
            report = carousel_review.destination(report, [out])
        except (OSError, ValueError) as error:
            raise Refused(str(error), 2) from error
    out.mkdir(parents=True, exist_ok=True)
    lock = out / '.covers-running'
    try:
        lock.touch(exist_ok=False)
    except FileExistsError:
        raise Refused(f'another cover or carousel render owns {lock}') from None
    target = out / fmt['route']['receipt']
    held = {'schema': 'carousel-receipt/1', 'made_by': 'carousel_make', 'passed': False, 'piece': str(piece),
            'set': set_name, 'problems': ['render interrupted or still running']}
    if looks.names_itself(look, root / piece):
        held['look'] = look
    try:
        if target.is_file():
            try:
                prior = json.loads(target.read_text(encoding='utf-8'))
            except ValueError:
                prior = None
            if isinstance(prior, dict) and prior.get('passed') is True:
                _record(out / 'carousel-previous.json', prior)
        _record(target, held)
        held['stage'] = 'dependencies'
        refusal = carousel_format.absent_refusal(fmt, root)
        if refusal:
            raise Refused(refusal, 2)
        with tempfile.TemporaryDirectory(dir=out.parent, prefix='.carousel-') as folder:
            stage = Path(folder)
            rec = _draw(piece, set_name, Path(deck_path).resolve(), stage, out, run, gate, fmt, held, report, look)
            if look != 'v5':
                _run([sys.executable, '-B', 'docs/ve/cards/library/render.py', '--check-still-sources'], run)
            held['stage'] = 'installation'
            _record(stage / target.name, rec)
            _install(stage, out, Path(target.name))
            if look != 'v5':
                bill_carousel.remember(out)
        return rec
    except (Refused, OSError, ValueError) as error:
        stage_name = held.get('stage', 'installation')
        if stage_name == 'library' and ('LOCK FAILED' in str(error) or 'Lock check failed' in str(error)):
            stage_name = 'signed frames'
        if 'STILL SOURCES FAILED' in str(error):
            stage_name = 'signed sources'
        owner, action = RECOVERY[stage_name]
        held.update(passed=False, stage=stage_name, owner=owner, next_action=action, problems=[str(error)])
        _record(target, held)
        message = f'Stopped at {stage_name}. {owner} · {action}\n{error}'
        raise Refused(message, error.code if isinstance(error, Refused) else 1) from error
    finally:
        lock.unlink()


def _draw(piece, set_name, deck_path, stage, out, run, gate, fmt, held, report, look='v5'):
    held['stage'] = 'deck'
    raw = deck_path.read_bytes()
    deck = json.loads(raw.decode('utf-8'))
    if not isinstance(deck, dict):
        raise Refused('expected a carousel-deck/3 object')
    held['deck_sha256'] = hashlib.sha256(raw).hexdigest()
    found = carousel_check.problems(deck)
    if deck.get('set') != set_name:
        found.insert(0, f'the deck is for set "{deck.get("set")}", this run makes "{set_name}"'
                     + (f'. A new piece is drawn in the News Bill, whose deck names set "{set_name}" and its carousel-nb-* templates. For the v5 set, choose v5 for the whole piece: {looks.way_to(piece)}'
                        if look != 'v5' and set_name != deck.get('set') else ''))
    if str(deck.get('piece') or '') != str(piece):
        found.insert(0, f'the deck is for piece "{deck.get("piece")}", this run makes "{piece}"')
    if found:
        raise Refused('the deck does not hold the carousel format, so nothing is drawn:\n  ' + '\n  '.join(found))
    route = fmt['route']
    held['stage'] = 'library'
    # Said to both makers, so the slides and the cover are in one look. A piece dated before the switch is v5 with nothing said.
    asked = ['--look', held['look']] if held.get('look') else []
    if look != 'v5':
        # News Bill stills use their own renderer. Check the same source baseline as a v5 still pack.
        _run([sys.executable, '-B', 'docs/ve/cards/library/render.py', '--check-still-sources'], run)
    # News Bill sizes inside headlines from the actual cover. The v5 pack still precedes its cover.
    jobs = {
        'library': _argv(route['carousel'], piece=piece, set=set_name, out=stage) + ['--deck', str(deck_path)] + asked,
        'cover': _argv(route['covers'], piece=piece, out=stage) + asked,
    }
    for job in (('library', 'cover') if look == 'v5' else ('cover', 'library')):
        held['stage'] = job
        _run(jobs[job], run)
    held['stage'] = 'slide set'
    slides = sorted(stage.glob(route['slides_glob']))
    paths = [str(p) for p in slides]
    found = carousel_format.drawn_problems(paths, fmt, deck)
    names = [p.name for p in slides]
    if names != [f'slide-{n:02d}.png' for n in range(1, len(deck['slides']) + 1)]:
        found.append('expected consecutive slides from slide-01.png in deck order')
    if any(p.name not in names for p in out.glob(route['slides_glob'])):
        found.append('the output contains extra slides from a different deck. Use a new output folder')
    if found:
        raise Refused('the drawn carousel does not hold the format:\n  ' + '\n  '.join(found))
    held['stage'] = 'cover'
    want = _cover_sha(stage, route['first_slide'], deck['slides'][0]['text']['headline']['words'],
                      fmt['cover']['headline_px_min'])
    rec = carousel_check.receipt(paths, str(deck_path), made_by='carousel_make', first_slide_sha256=want)
    if asked:
        rec['look'] = look
    if look != 'v5':
        # Whose photographs these are, from the cover's receipt and the slides' record, so the caption can carry them.
        drawn = json.loads((stage / 'bill-carousel.json').read_text(encoding='utf-8')) if (stage / 'bill-carousel.json').is_file() else {}
        cover = json.loads((stage / 'covers.json').read_text(encoding='utf-8')) if (stage / 'covers.json').is_file() else {}
        rec['credits'] = []
        for credit in [*(cover.get('credits') or []), *(c for s in drawn.get('slides') or [] for c in s.get('credits') or [])]:
            if credit not in rec['credits']:
                rec['credits'].append(credit)
        # Each quote as it is set, with its outlet and its address, for a person to compare with the source.
        rec['quotes'] = [{'slide': s.get('slide'), **s['quote']} for s in drawn.get('slides') or [] if s.get('quote')]
        # What is compared on every carousel, then what is in doubt about this one. They never read alike.
        for note in bill_carousel.compare_with(drawn.get('slides') or []):
            print(f'compare: {note}')
        rec['doubts'] = bill_carousel.look_at(drawn.get('slides') or [])
        for note in rec['doubts']:
            print(f'look at this: {note}')
        # The cards a named reader answers before any of these is filed (scripts/covers/bill_cards.py): the cover's and the slides'.
        # One list for the whole set, so a company's mark or a figure on the cover and on a slide is asked about once.
        sys.path.insert(0, str(ROOT / 'scripts' / 'covers'))
        import bill_cards
        rows = [*(cover.get('files') or []), *(drawn.get('slides') or [])]
        for slide in rec['slides']:
            slide['claims'] = next((row.get('claims') or [] for row in rows if row.get('sha256') == slide['sha256']), [])
        rec['cards'] = bill_cards.gather([(row['file'], row['sha256'], row.get('claims') or []) for row in rows])
        print(f'{len(rec["cards"])} cards to compare with their sources. Nothing here is filed until a named reader has answered each: python3 scripts/covers/bill_cards.py {out}')
    held.update(slides=rec['slides'], first_slide_sha256=want)
    held['stage'] = 'layout'
    found, cards = carousel_check.cards_problems(paths, deck)
    if report:
        import carousel_review
        if deck_path.read_bytes() != raw or rec['deck_sha256'] != held['deck_sha256']:
            raise Refused('The deck changed during the layout check. Run it again.')
        saved = carousel_review.save(report, slides, deck, rec, cards, found, exclude=[out])
        print(f'Private layout review saved to {saved}')
    if found:
        raise Refused('the drawn carousel does not hold the format:\n  ' + '\n  '.join(found))
    held['stage'] = 'repeat check'
    code, receipt = gate(piece, slides, stage)
    if code not in (0, 3):
        if receipt.is_file():
            (out / 'carousel-repeat-held.json').write_bytes(receipt.read_bytes())
        reason = 'the repeat gate stopped it' if code == 1 else 'the repeat gate did not run'
        raise Refused(reason + (f': {out / "carousel-repeat-held.json"}' if receipt.is_file() else ''))
    if code == 3:
        print(f'carousel: not checked against his repeated corrections (the list could not be read); flagged: {out / receipt.name}')
    held['stage'] = 'integrity'
    if (deck_path.read_bytes() != raw or rec['deck_sha256'] != held['deck_sha256']
            or sorted(stage.glob(route['slides_glob'])) != slides
            or any(hashlib.sha256(p.read_bytes()).hexdigest() != row['sha256'] for p, row in zip(slides, rec['slides']))):
        raise Refused('the deck or slides changed during the checks. Run the carousel again')
    return rec


def main(argv=None, run=subprocess.run):
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('piece')
    ap.add_argument('--set', required=True, dest='set_name')
    ap.add_argument('--deck', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--report', help='New private layout review HTML outside the output folder')
    looks.add_argument(ap)
    a = ap.parse_args(argv)
    undo = lambda: None  # noqa: E731
    try:
        out = Path(a.out)
        try:
            # One look for the whole piece: this settles it in cover-facts.json, and every other maker reads it there.
            look, undo = looks.settle(ROOT / a.piece, a.look, [out / 'covers.json', out / carousel_format.rules()['route']['receipt']])
        except looks.LookError as error:
            raise Refused(str(error)) from error
        rec = make(a.piece, a.set_name, a.deck, a.out, run, report=a.report, look=look)
    except Refused as r:
        undo()
        print(f'carousel_make: REFUSED {r}\n{looks.way_out(r, a.piece)}'.rstrip(), file=sys.stderr)
        return r.code
    print(f'carousel_make: {len(rec["slides"])} slides made from the Library set {rec.get("set", a.set_name)}; receipt '
          f'{Path(a.out) / carousel_format.rules()["route"]["receipt"]}. Look at every slide at full size and at phone '
          'size, then ask the judges (scripts/post-pack/judge_assets.py).')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
