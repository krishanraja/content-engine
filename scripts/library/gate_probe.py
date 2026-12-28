#!/usr/bin/env python3
"""gate_probe: run the Library's own fit, ink and spacing gates on a filled pack, and draw nothing that is kept.

    python3 scripts/library/make_piece.py <piece> --card <template> --out <folder> --pack-only
    python3 scripts/library/gate_probe.py <folder>/library-pack.json --report "$HOME/gate-probe.json"

`render.py --carousel-pack` checks the signed endings before it draws anything, so on a machine where that lock check
is held (docs/ve/cards/library/LOCK-MISMATCH-LINUX.md), as it is on every cloud machine, nobody can learn whether a newly filled card would pass the
Library's gates. This probe answers that one question. It loads the pack into the Library's own page with the
Library's own code (render.py, render_full in its --alignment-only mode, which measures every template and saves no
picture) and reports, for each template of the pack, whether its words fit their boxes, whether its ink sits on the
template's columns, and whether its gaps hold. With --film it also runs each moving template's own timeline to the
end, in a temporary folder that is deleted, and reports only whether the film could be made.

It is a measurement, never a route. It makes no asset: no still and no film is kept, nothing is copied to a piece
folder, and nothing is signed, unlocked or exported. A card is made only by make_piece.py, which checks the locks
first. A pass here says the gates pass in this machine's browser; it does not say the locks pass, and it does not
stand in for a person looking at the card. The report must be a new file outside the checkout.

Exit 0 every template passed; 1 a gate failed or the probe could not run, with the reason in plain words.
"""
from __future__ import annotations

import argparse
import contextlib
import io
import json
from pathlib import Path
import platform
import subprocess
import sys
import tempfile
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[2]
LIBRARY = ROOT / 'docs' / 've' / 'cards' / 'library'


class ProbeError(Exception):
    """A plain-words reason the probe could not run."""


def pack_templates(pack):
    """The templates a pack fills, in its own order."""
    names = list((pack.get('content') or {}).keys())
    if not names:
        raise ProbeError('the pack fills no template: write it with make_piece.py --pack-only first')
    return names


def summarise(names, fit, ink, spacing):
    """One row per template from the three files render_full writes: fit-failures.json, ink-alignment.json and
    ink-spacing.json."""
    rows = []
    for name in names:
        boxes = sorted({slot for folder, item, slots in fit if item == name for slot in slots})
        aligned = (ink.get('items') or {}).get(name)
        gaps = (spacing.get('items') or {}).get(name)
        off = [row.get('name') or row.get('id') or row for row in (aligned or {}).get('elements') or [] if not row.get('passed')]
        short = [row for row in (gaps or {}).get('pairs') or [] if not row.get('passed')]
        measured = aligned is not None and gaps is not None
        rows.append({'template': name, 'measured': measured,
                     'fit': {'passed': not boxes, 'slots_outside_their_box': boxes},
                     'ink': {'passed': bool(aligned and aligned.get('passed')), 'elements_off_their_column': off,
                             'elements_measured': len((aligned or {}).get('elements') or [])},
                     'spacing': {'passed': bool(gaps and gaps.get('passed')), 'gaps_too_small': short,
                                 'gaps_measured': len((gaps or {}).get('pairs') or [])},
                     'passed': measured and not boxes and bool(aligned.get('passed')) and bool(gaps.get('passed'))})
    return rows


def runtime():
    """What drew the page, so a result can be compared with another machine's."""
    said = {'python': platform.python_version(), 'system': f'{platform.system()} {platform.release()} {platform.machine()}'}
    try:
        from importlib.metadata import version
        said['playwright'] = version('playwright')
        said['pillow'] = version('pillow')
    except Exception:  # a version nobody can read is left out, never guessed
        pass
    try:
        from playwright.sync_api import sync_playwright
        with sync_playwright() as engine:
            browser = engine.chromium.launch(channel='chromium', headless=True)
            said['browser'] = browser.version
            browser.close()
    except Exception:
        pass
    done = subprocess.run(['git', 'rev-parse', 'HEAD'], cwd=ROOT, capture_output=True, text=True)
    if done.returncode == 0:
        said['revision'] = done.stdout.strip()
    return said


def measure(pack_file, film=False):
    """Run the gates on the pack's templates. Returns the report."""
    pack_file = Path(pack_file).resolve()
    try:
        pack = json.loads(pack_file.read_text(encoding='utf-8'))
    except (OSError, ValueError) as error:
        raise ProbeError(f'the pack could not be read: {error}') from error
    names = pack_templates(pack)
    sys.path.insert(0, str(LIBRARY))
    try:
        import render  # the Library's own renderer; only its measuring mode is used
    except ImportError as error:
        raise ProbeError(f'the Library\'s renderer could not be loaded on this machine: {error}') from error
    registry = json.loads((LIBRARY / 'library.json').read_text(encoding='utf-8'))
    moving = [i['id'] for i in registry['items'] if i['id'] in names and (i.get('motion') or {}).get('tracks')]
    said = io.StringIO()
    with tempfile.TemporaryDirectory(prefix='gate-probe-') as scratch:
        out = Path(scratch)
        args = SimpleNamespace(rasterizer='browser', carousel_pack=pack_file, check_only=False, motion=False,
                               phone=False, alignment_only=True, items=names)
        render.FIT_FAILURES.clear()
        stopped = None
        try:
            with contextlib.redirect_stdout(said):
                render.render_full(args, out)
        except SystemExit as stop:  # render_full ends this way when a gate fails; the three files are already written
            stopped = str(stop)
        except Exception as error:  # the page refused the pack, or no browser could be started
            # The page's own refusal is the first line; what follows it is the browser's call stack.
            said_why = (str(error).strip().splitlines() or ['no message'])[0][:600]
            raise ProbeError(f'the Library\'s page refused the pack before any gate could measure it: {said_why}') from error

        def read(name, default):
            path = out / name
            return json.loads(path.read_text(encoding='utf-8')) if path.is_file() else default

        rows = summarise(names, read('fit-failures.json', []), read('ink-alignment.json', {}), read('ink-spacing.json', {}))
        kept = sorted(p.name for p in out.rglob('*') if p.is_file() and p.suffix.lower() in ('.png', '.jpg', '.mp4'))
        if kept:
            raise ProbeError(f'the measuring mode saved pictures ({", ".join(kept)}), which it must never do')
        films = []
        if film:
            for name in moving:
                row = {'template': name}
                try:
                    with contextlib.redirect_stdout(said):
                        render.render_full(SimpleNamespace(rasterizer='browser', carousel_pack=pack_file, check_only=False,
                                                           motion=True, phone=False, alignment_only=False, items=[name]),
                                           out)
                    made = out / 'motion' / f'{name}.mp4'
                    row['made'] = made.is_file() and made.stat().st_size > 0
                    if row['made']:
                        row['frames'] = int(subprocess.run(
                            ['ffprobe', '-v', 'error', '-count_frames', '-select_streams', 'v:0', '-show_entries',
                             'stream=nb_read_frames', '-of', 'csv=p=0', str(made)], capture_output=True, text=True).stdout.strip() or 0)
                        row['frames_in_the_template'] = next(i['motion']['frames'] for i in registry['items'] if i['id'] == name)
                        row['made'] = row['frames'] == row['frames_in_the_template']
                except (SystemExit, Exception) as error:
                    row.update(made=False, said=str(error).strip()[-600:])
                films.append(row)
    passed = all(row['passed'] for row in rows) and all(row['made'] for row in films)
    return {'schema': 'content-engine-library-gate-probe/1', 'pack': {'file': pack_file.name, 'set': (pack.get('piece') or {}).get('set')},
            'what_this_is': 'A measurement of the Library\'s fit, ink and spacing gates on this machine, outside the lock check. '
                            'No asset was made and no picture was kept. A card is made only by make_piece.py.',
            'runtime': runtime(), 'templates': rows, 'films': films, 'moving_templates_not_filmed': [] if film else moving,
            'renderer_said': stopped, 'passed': passed}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split('\n\n', 1)[0])
    parser.add_argument('pack', type=Path, help='a library-pack.json written by make_piece.py --pack-only')
    parser.add_argument('--report', type=Path, help='write the report here: a new file outside the checkout')
    parser.add_argument('--film', action='store_true', help='also run each moving template\'s timeline, in a folder that is deleted')
    args = parser.parse_args(argv)
    try:
        if args.report:
            report = args.report.resolve()
            if report.exists() or ROOT in report.parents or not report.parent.is_dir():
                raise ProbeError('the report is a new file in a folder that exists, outside the checkout')
        result = measure(args.pack, film=args.film)
    except ProbeError as error:
        print(f'gate_probe: {error}', file=sys.stderr)
        return 1
    for row in result['templates']:
        if row['passed']:
            print(f'PASS  {row["template"]}: fit, ink ({row["ink"]["elements_measured"]} elements) and spacing '
                  f'({row["spacing"]["gaps_measured"]} gaps)')
        else:
            why = [f'words outside their box: {", ".join(row["fit"]["slots_outside_their_box"])}' if not row['fit']['passed'] else '',
                   f'ink off its column: {row["ink"]["elements_off_their_column"]}' if row['measured'] and not row['ink']['passed'] else '',
                   f'gaps too small: {row["spacing"]["gaps_too_small"]}' if row['measured'] and not row['spacing']['passed'] else '',
                   '' if row['measured'] else 'the page did not measure it']
            print(f'FAIL  {row["template"]}: ' + '; '.join(part for part in why if part))
    for row in result['films']:
        print(f'{"PASS" if row["made"] else "FAIL"}  {row["template"]} film: '
              + (f'{row.get("frames")} frames' if row['made'] else str(row.get('said') or f'{row.get("frames")} frames, not {row.get("frames_in_the_template")}')))
    if args.report:
        args.report.write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
        print(f'Report: {args.report}')
    print('This measured the gates only. No asset was made; a card is made by make_piece.py, which checks the locks first.')
    return 0 if result['passed'] else 1


if __name__ == '__main__':
    sys.exit(main())
