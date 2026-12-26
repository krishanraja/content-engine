#!/usr/bin/env python3
"""lock_probe: find out why a signed Library template draws different pixels on this machine.

docs/ve/cards/library/LOCKING.md, "Compare two machines", says to compare the browser build, the operating system,
Playwright, the fonts and the Library inputs when a lock differs before encoding. This runs those comparisons on one
machine and writes what each one rules in or out:

    python3 scripts/library/lock_probe.py --report "$HOME/library-probe.json"
    python3 scripts/library/lock_probe.py --report "$HOME/library-probe.json" --revision <signing commit> \\
        --browser /path/to/another/chrome --browser /path/to/a/third/chrome

For each signed template it captures the opening and settled frames, by the Library's own capture
(frame_capture.browser_frames), in these ways:

  as-rendered   the renderer's own browser and settings, twice, to see that this machine repeats itself
  --browser     each other Chromium build named, with the same page, fonts and inputs
  --revision    the Library and its fonts as they stood at that commit, in this machine's browser

It only reads and draws. It never signs, unlocks, exports or changes a hash, and its report must be a new file
outside the checkout. Exit 0 when the report is written; 1 when it could not run.
"""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
import tarfile
import tempfile

ROOT = Path(__file__).resolve().parents[2]
LIBRARY = ROOT / 'docs' / 've' / 'cards' / 'library'
FONTS = 'assets/fonts/makeyourmindup'
LAUNCH = ['--disable-background-networking', '--allow-file-access-from-files']  # render.py capture_page


def frames(page, here, row, items):
    """The opening and settled frame hashes of one signed template, and whether the opening frame draws any type."""
    sys.path.insert(0, str(LIBRARY))
    from frame_capture import browser_frames
    from PIL import Image
    item = items[row['id']]
    last = (item.get('motion') or {}).get('frames', 1) - 1
    out = {}
    capture = browser_frames(page, here, item, [0, last])
    for name in ('first', 'settled'):
        png = next(capture)
        with Image.open(io.BytesIO(png)) as image:
            out[name] = hashlib.sha256(image.convert('RGB').tobytes()).hexdigest()
        if name == 'first':
            out['first_frame_text_elements'] = page.evaluate(
                "[...document.querySelectorAll('main svg text')].filter(t=>!t.closest('[visibility=hidden]')).length")
    return out


def capture(here, executable=None):
    """{'browser': version, 'templates': {id: frames}} for every signed template, in one browser."""
    from playwright.sync_api import sync_playwright
    here = Path(here)
    rows = json.loads((here / 'lock.json').read_text(encoding='utf-8'))['locked']
    items = {i['id']: i for i in json.loads((here / 'library.json').read_text(encoding='utf-8'))['items']}
    with sync_playwright() as engine:
        if executable:
            folder = Path(executable).parent
            browser = engine.chromium.launch(headless=True, executable_path=str(executable), args=[*LAUNCH, '--no-sandbox'],
                                             env=dict(os.environ, LD_LIBRARY_PATH=str(folder / 'lib')))
        else:
            browser = engine.chromium.launch(channel='chromium', headless=True, args=LAUNCH)
        try:
            page = browser.new_page(device_scale_factor=1, offline=True)
            page.set_default_timeout(180000)
            return {'browser': browser.version, 'templates': {row['id']: frames(page, here, row, items) for row in rows}}
        finally:
            browser.close()


def at_revision(revision, into):
    """The Library and its fonts as they stood at a commit, unpacked under `into`. Returns that Library folder."""
    packed = subprocess.run(['git', '-C', str(ROOT), 'archive', revision, LIBRARY.relative_to(ROOT).as_posix(), FONTS],
                            capture_output=True, check=True).stdout
    with tarfile.open(fileobj=io.BytesIO(packed)) as archive:
        archive.extractall(into, filter='data')
    return Path(into) / LIBRARY.relative_to(ROOT)


def read(signed, runs):
    """What the captures show, as plain sentences. `signed` is {id: fingerprint}; `runs` is a list of
    {'label', 'kind' ('as-rendered', 'repeat', 'browser' or 'revision'), 'browser', 'templates': {id: frames}}."""
    def same(a, b, key):
        return all(a['templates'][i][key] == b['templates'][i][key] for i in signed)

    def matches(run, key):
        return all(run['templates'][i][key] == signed[i][f'{key}_rgb24_sha256'] for i in signed)

    base = next(r for r in runs if r['kind'] == 'as-rendered')
    found = []
    if matches(base, 'first') and matches(base, 'settled'):
        return ['Every signed opening and settled frame matches on this machine. Nothing here explains a mismatch.']
    found.append('This machine does not draw the signed frames: ' + ', '.join(
        f'{i} ({" and ".join(k for k in ("first", "settled") if base["templates"][i][k] != signed[i][f"{k}_rgb24_sha256"])} frame)'
        for i in signed if any(base['templates'][i][k] != signed[i][f'{k}_rgb24_sha256'] for k in ('first', 'settled'))) + '.')
    for run in runs:
        if run['kind'] == 'repeat':
            found.append('This machine repeats itself: a second capture gave the same pixels.' if same(base, run, 'first') and same(base, run, 'settled')
                         else 'This machine does not repeat itself: a second capture gave different pixels, so fix that before comparing machines.')
        if run['kind'] == 'revision':
            if same(base, run, 'first') and same(base, run, 'settled'):
                found.append(f'The Library inputs are ruled out: the Library and fonts at {run["label"]} draw the same pixels here as today\'s.')
            else:
                found.append(f'The Library inputs changed the pixels: the Library and fonts at {run["label"]} draw differently here from today\'s.')
            if matches(run, 'first') and matches(run, 'settled'):
                found.append(f'The Library at {run["label"]} matches the signed frames on this machine.')
    others = [r for r in runs if r['kind'] == 'browser']
    if others:
        builds = ', '.join(dict.fromkeys(r['browser'] for r in others))
        winners = [r for r in others if matches(r, 'first') and matches(r, 'settled')]
        if winners:
            found.append('A browser build draws the signed frames on this machine: ' + ', '.join(r['browser'] for r in winners) + '.')
        if all(same(base, r, 'first') for r in others):
            found.append(f'The browser build does not change the opening frames here: {base["browser"]} and {builds} draw the same pixels.')
        else:
            found.append(f'The browser build changes the opening frames here ({base["browser"]} against {builds}).')
        if all(same(base, r, 'settled') for r in others):
            found.append('The browser build does not change the settled frames here either.')
        else:
            found.append('The browser build changes the settled frames here, so two machines agree on them only with the same build.')
    if all(base['templates'][i].get('first_frame_text_elements') == 0 for i in signed) and not matches(base, 'first'):
        found.append('The opening frames draw no type and still differ from the signed ones, so the fonts cannot be the whole cause.')
    return found


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split('\n\n', 1)[0])
    parser.add_argument('--report', type=Path, required=True, help='a new .json file in an existing folder outside the checkout')
    parser.add_argument('--browser', type=Path, action='append', default=[], help='another Chromium executable to draw with (repeatable)')
    parser.add_argument('--revision', help='also draw the Library and fonts as they stood at this commit, such as the signing commit')
    args = parser.parse_args(argv)
    report = args.report
    try:
        if (report.suffix.lower() != '.json' or report.exists() or not report.parent.is_dir()
                or report.resolve().is_relative_to(ROOT)):
            raise ValueError('choose a new .json file in an existing folder outside the checkout')
        signed = {row['id']: row['fingerprint'] for row in json.loads((LIBRARY / 'lock.json').read_text(encoding='utf-8'))['locked']}
        if not signed:
            raise ValueError('lock.json holds no signed template, so there is nothing to compare')
        runs = [dict(capture(LIBRARY), label='this machine', kind='as-rendered'),
                dict(capture(LIBRARY), label='this machine again', kind='repeat')]
        for executable in args.browser:
            runs.append(dict(capture(LIBRARY, executable), label=str(executable), kind='browser'))
        if args.revision:
            with tempfile.TemporaryDirectory() as tmp:
                runs.append(dict(capture(at_revision(args.revision, tmp)), label=args.revision, kind='revision'))
        from importlib import metadata
        data = {'schema': 'library-lock-probe/1',
                'runtime': {'system': platform.system(), 'release': platform.release(), 'machine': platform.machine(),
                            'python': platform.python_version(), 'playwright': metadata.version('playwright'),
                            'Pillow': metadata.version('Pillow')},
                'signed': {i: {k: v for k, v in fp.items() if k.endswith('_rgb24_sha256')} for i, fp in signed.items()},
                'runs': runs, 'findings': read(signed, runs)}
        with open(report, 'x', encoding='utf-8', newline='\n') as stream:
            stream.write(json.dumps(data, indent=2) + '\n')
    except (ValueError, OSError, ImportError, subprocess.CalledProcessError) as error:
        print(f'lock_probe: {error}', file=sys.stderr)
        return 1
    for line in data['findings']:
        print(line)
    print(f'Report: {report}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
