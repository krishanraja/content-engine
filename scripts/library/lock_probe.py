#!/usr/bin/env python3
"""lock_probe: find out why a signed Library template draws different pixels on this machine.

docs/ve/cards/library/LOCKING.md, "Compare two machines", says to compare the browser build, the operating system,
Playwright, the fonts and the Library inputs when a lock differs before encoding. This runs those comparisons on one
machine and writes what each one rules in or out:

    python3 scripts/library/lock_probe.py --report "$HOME/library-probe.json"
    python3 scripts/library/lock_probe.py --report "$HOME/library-probe.json" --revision <signing commit> \\
        --browser /path/to/another/chrome --browser /path/to/a/third/chrome
    python scripts/library/lock_probe.py --report "$HOME/library-probe.json" --installed-browsers    # a home computer

For each signed template it captures the opening and settled frames, by the Library's own capture
(frame_capture.browser_frames), in these ways:

  as-rendered        the renderer's own browser and settings, twice, to see that this machine repeats itself
  --browser          each other Chromium build named, with the same page, fonts and inputs; the report also counts the
                     pixels of each frame that differ from this machine's own and gives the box that holds them
  --installed-browsers  the same for every Chromium build Playwright has kept on this machine, because the signing build
                     may still be there after an update
  --revision         the Library and its fonts as they stood at that commit, in this machine's browser (repeatable)
  --launch-settings  the renderer's browser started in each of the ways in LAUNCH_SETTINGS (the headless shell, the
                     graphics card off or imitated in software, font hinting, LCD text, forced colour profiles, a
                     software compositor, one large raster tile), to see which of them move the pixels

Every run also records what the browser says it painted with (chrome://gpu): in software, or on a graphics card and
which one. A setting that asks for the graphics card proves nothing when the browser answers "Software only".

It only reads and draws. It never signs, unlocks, exports or changes a hash, and its report must be a new file
outside the checkout. Exit 0 when the report is written; 1 when it could not run.
"""
from __future__ import annotations

import argparse
from contextlib import nullcontext
import hashlib
import io
import json
import os
from pathlib import Path
import platform
import re
import subprocess
import sys
import tarfile
import tempfile
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
LIBRARY = ROOT / 'docs' / 've' / 'cards' / 'library'
FONTS = 'assets/fonts/makeyourmindup'
LAUNCH = ['--disable-background-networking', '--allow-file-access-from-files']  # render.py capture_page
# Other ways to start the same browser, each added to LAUNCH. "channel" False starts Playwright's headless shell
# instead of the full browser the renderer uses. A setting this build no longer knows is simply ignored by it.
LAUNCH_SETTINGS = {
    'headless-shell': {'channel': False, 'args': []},
    'gpu-off': {'args': ['--disable-gpu']},
    'gpu-in-software': {'args': ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader']},
    'gpu-raster-in-software': {'args': ['--enable-gpu-rasterization', '--ignore-gpu-blocklist', '--use-gl=angle',
                                        '--use-angle=swiftshader', '--enable-unsafe-swiftshader']},
    'gpu-raster-vulkan-in-software': {'args': ['--enable-gpu-rasterization', '--ignore-gpu-blocklist', '--use-angle=vulkan',
                                               '--enable-features=Vulkan', '--enable-unsafe-swiftshader']},
    # Paints on the graphics path where the machine has an OpenGL driver; Mesa's software driver is enough on Linux.
    'gpu-raster-opengl': {'args': ['--use-gl=angle', '--use-angle=gl-egl', '--ignore-gpu-blocklist',
                                   '--enable-gpu-rasterization']},
    'no-accelerated-canvas-or-raster': {'args': ['--disable-accelerated-2d-canvas', '--disable-gpu-rasterization']},
    'software-compositor': {'args': ['--disable-gpu-compositing']},
    'one-large-raster-tile': {'args': ['--default-tile-width=4096', '--default-tile-height=4096']},
    'font-hinting-none': {'args': ['--font-render-hinting=none']},
    'font-hinting-full': {'args': ['--font-render-hinting=full']},
    'no-lcd-text': {'args': ['--disable-lcd-text']},
    'no-subpixel-positioning': {'args': ['--disable-font-subpixel-positioning']},
    'colour-profile-srgb': {'args': ['--force-color-profile=srgb']},
    'colour-profile-display-p3': {'args': ['--force-color-profile=display-p3-d65']},
    'colour-profile-scrgb-linear': {'args': ['--force-color-profile=scrgb-linear']},
}


def frames(page, here, row, items, keep=None):
    """The opening and settled frame hashes of one signed template, and whether the opening frame draws any type.
    With `keep`, a dict, the frames themselves are kept in it as {(id, 'first' or 'settled'): picture}, in memory only."""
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
            picture = image.convert('RGB')
            out[name] = hashlib.sha256(picture.tobytes()).hexdigest()
            if keep is not None:
                keep[(row['id'], name)] = picture
        if name == 'first':
            out['first_frame_text_elements'] = page.evaluate(
                "[...document.querySelectorAll('main svg text')].filter(t=>!t.closest('[visibility=hidden]')).length")
    return out


def painting(browser):
    """What this browser says it paints with: {'compositing' and 'rasterization': 'Software only...'
    or 'Hardware accelerated...', 'renderer': the graphics driver it names}. A value is None when chrome://gpu does not say."""
    try:
        page = browser.new_page()
        try:
            page.goto('chrome://gpu', timeout=20000)
            text = ''
            for _ in range(20):  # the page fills in after it loads
                text = page.evaluate('''() => { const read = n => (n.shadowRoot ? read(n.shadowRoot) : '') + [...n.childNodes].map(
                    c => c.nodeType === 3 ? c.data : read(c)).join('\\n'); return read(document.body); }''')
                if 'GL_RENDERER' in text:
                    break
                page.wait_for_timeout(250)
        finally:
            page.close()
    except Exception:  # a build without this page still draws the frames
        text = ''
    return read_painting(text)


def read_painting(text):
    """The facts `painting` keeps, from the text of chrome://gpu."""
    out = {}
    for name in ('Compositing', 'Rasterization'):
        row = re.search(rf'(?m)^\s*\*?\s*{name}\s*:?\s*((?:Software|Hardware|Disabled|Enabled)[^\n]*)', text)
        out[name.lower()] = row[1].strip() if row else None
    renderer = re.search(r'GL_RENDERER\s*:?\s*([^\n]*\S)', text)
    return {**out, 'renderer': renderer[1].strip() if renderer else None}


def on_graphics_card(run):
    """Both rows must say so: a browser that composes in software paints in software, whatever its other row says."""
    told = run.get('painting') or {}
    return all((told.get(name) or '').startswith('Hardware') for name in ('compositing', 'rasterization'))


def plain(error):
    """The first line of an error, without the folders that would put a user name in the report."""
    line = (str(error).strip().splitlines() or ['no message'])[0]
    for folder, short in ((ROOT, '<checkout>'), (Path.home(), '~')):
        for written in {str(folder), folder.as_posix(), str(folder).replace('\\', '\\\\')}:
            line = re.sub(re.escape(written), lambda _: short, line, flags=re.IGNORECASE)
    return line[:300]


def installed_browsers(root=None):
    """Every full Chromium build Playwright has kept on this machine, newest first."""
    if root is None:
        named = os.environ.get('PLAYWRIGHT_BROWSERS_PATH')
        root = (Path(named) if named and named != '0' else
                Path(os.environ.get('LOCALAPPDATA') or Path.home() / 'AppData/Local') / 'ms-playwright' if os.name == 'nt' else
                Path.home() / ('Library/Caches' if sys.platform == 'darwin' else '.cache') / 'ms-playwright')
    names = ('chrome-win*/chrome.exe', 'chrome-linux*/chrome', 'chrome-mac*/*.app/Contents/MacOS/*')
    folders = [f for f in Path(root).glob('chromium-*') if f.name.rpartition('-')[2].isdigit()]
    folders.sort(key=lambda f: int(f.name.rpartition('-')[2]), reverse=True)
    return [found for folder in folders for name in names for found in sorted(folder.glob(name)) if found.is_file()]


def windows_pipes():
    """On Windows, start Playwright the way render.py does, because its usual pipes can be refused there."""
    if os.name != 'nt':
        return nullcontext()
    sys.path.insert(0, str(LIBRARY))
    from render import anonymous_driver
    return patch('asyncio.create_subprocess_exec', anonymous_driver)


def differing(mine, other):
    """How two pictures of one size differ: {'pixels', 'of', 'box' [left, top, right, bottom] or None}."""
    from PIL import ImageChops
    if mine.size != other.size:
        return {'pixels': None, 'of': mine.size[0] * mine.size[1], 'box': None, 'sizes_differ': True}
    # A pixel differs when any of its three channels does, so each channel is tested on its own.
    bands = [band.point(lambda value: 255 if value else 0) for band in ImageChops.difference(mine, other).split()]
    changed = ImageChops.lighter(ImageChops.lighter(bands[0], bands[1]), bands[2])
    box = changed.getbbox()
    return {'pixels': changed.histogram()[255], 'of': mine.size[0] * mine.size[1], 'box': list(box) if box else None}


def capture(here, executable=None, ids=None, setting=None, keep=None):
    """{'browser': version, 'templates': {id: frames}} for every signed template, in one browser. `ids` names the
    templates to draw; without it they are the ones signed in the lock.json of `here`. A Library unpacked from a commit
    made before the signing has an empty lock.json, so the caller names today's signed templates for it."""
    from playwright.sync_api import sync_playwright
    here = Path(here)
    rows = ([{'id': i} for i in ids] if ids is not None
            else json.loads((here / 'lock.json').read_text(encoding='utf-8'))['locked'])
    items = {i['id']: i for i in json.loads((here / 'library.json').read_text(encoding='utf-8'))['items']}
    absent = [row['id'] for row in rows if row['id'] not in items]
    if absent:
        raise ValueError(f'the Library at {here} has no template {", ".join(absent)}, so it cannot be compared')
    with windows_pipes(), sync_playwright() as engine:
        if executable:
            folder = Path(executable).parent
            browser = engine.chromium.launch(headless=True, executable_path=str(executable), args=[*LAUNCH, '--no-sandbox'],
                                             env=dict(os.environ, LD_LIBRARY_PATH=str(folder / 'lib')))
        elif setting:
            how = LAUNCH_SETTINGS[setting]
            channel = {} if how.get('channel') is False else {'channel': 'chromium'}
            browser = engine.chromium.launch(headless=True, args=[*LAUNCH, *how['args']], **channel)
        else:
            browser = engine.chromium.launch(channel='chromium', headless=True, args=LAUNCH)
        try:
            page = browser.new_page(device_scale_factor=1, offline=True)
            page.set_default_timeout(180000)
            return {'browser': browser.version, 'painting': painting(browser),
                    'templates': {row['id']: frames(page, here, row, items, keep) for row in rows}}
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
    drawn = base.get('painting') or {}
    if drawn.get('rasterization'):
        rows = [str(drawn.get(name)) for name in ('compositing', 'rasterization')]
        if on_graphics_card(base):
            found.append(f'The renderer\'s own browser paints on the graphics path here ({drawn["renderer"]}).')
        elif all(row.startswith('Software') for row in rows):
            found.append('The renderer\'s own browser paints in software here, without a graphics card.')
        else:
            found.append(f'How the renderer\'s own browser paints here is mixed: compositing "{rows[0]}", rasterization "{rows[1]}".')
    for run in runs:
        if run['kind'] == 'repeat':
            found.append('This machine repeats itself: a second capture gave the same pixels.' if same(base, run, 'first') and same(base, run, 'settled')
                         else 'This machine does not repeat itself: a second capture gave different pixels, so fix that before comparing machines.')
    if matches(base, 'first') and matches(base, 'settled'):
        return [*found, 'Every signed opening and settled frame matches on this machine. Nothing here explains a mismatch.']
    found.append('This machine does not draw the signed frames: ' + ', '.join(
        f'{i} ({" and ".join(k for k in ("first", "settled") if base["templates"][i][k] != signed[i][f"{k}_rgb24_sha256"])} frame)'
        for i in signed if any(base['templates'][i][k] != signed[i][f'{k}_rgb24_sha256'] for k in ('first', 'settled'))) + '.')
    if matches(base, 'first'):
        found.append('The opening frames match and the settled ones do not, so this machine paints as the signing machine did '
                     'and only the type differs. The browser build has most likely changed since the signing.')
    for run in runs:
        if run['kind'] == 'revision':
            if same(base, run, 'first') and same(base, run, 'settled'):
                found.append(f'The Library inputs are ruled out: the Library and fonts at {run["label"]} draw the same pixels here as today\'s.')
            else:
                found.append(f'The Library inputs changed the pixels: the Library and fonts at {run["label"]} draw differently here from today\'s.')
            if matches(run, 'first') and matches(run, 'settled'):
                found.append(f'The Library at {run["label"]} matches the signed frames on this machine.')
    for run in runs:
        if run['kind'] == 'revision-not-drawn':
            found.append(f'The Library at {run["label"]} could not be drawn on this machine, so it says nothing: {run["error"]}')
    tried = [r for r in runs if r['kind'] in ('launch', 'launch-not-started')]
    if tried:
        started = [r for r in tried if r['kind'] == 'launch']
        unchanged = [r['label'] for r in started if same(base, r, 'first') and same(base, r, 'settled')]
        opening = [r['label'] for r in started if not same(base, r, 'first')]
        settled_only = [r['label'] for r in started if same(base, r, 'first') and not same(base, r, 'settled')]
        winners = [r['label'] for r in started if matches(r, 'first') and matches(r, 'settled')]
        card = [r['label'] for r in started if on_graphics_card(r)]
        moved = [r['label'] for r in started if on_graphics_card(r) and not same(base, r, 'first')]
        if moved and not on_graphics_card(base):
            found.append('Painting on the graphics path instead of in software changes the opening frames here: ' + ', '.join(moved) + '.')
        if not card and not on_graphics_card(base) and any(r.get('painting') for r in started):
            found.append('No launch setting made this browser paint on a graphics path, so graphics-card painting is untested here.')
        if unchanged:
            found.append(f'{len(unchanged)} of {len(tried)} launch settings give the same pixels as the renderer\'s own: ' + ', '.join(unchanged) + '.')
        if opening:
            found.append('These launch settings change the opening frames, which draw no type: ' + ', '.join(opening) + '.')
        if settled_only:
            found.append('These launch settings leave the opening frames alone and change the settled frames, which set type: '
                         + ', '.join(settled_only) + '.')
        if winners:
            found.append('A launch setting draws the signed frames on this machine: ' + ', '.join(winners) + '.')
        elif started:
            found.append('No launch setting tried draws the signed frames on this machine.')
        failed = [r['label'] for r in tried if r['kind'] == 'launch-not-started']
        if failed:
            found.append('These launch settings could not start the browser here, so they say nothing: ' + ', '.join(failed) + '.')
    for run in runs:
        if run['kind'] == 'browser-not-started':
            found.append(f'The browser at {run["label"]} could not draw the frames, so it says nothing: {run["error"]}')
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
        for r in others:
            for i, per_frame in (r.get('differs_from_this_machine') or {}).items():
                for key, count in per_frame.items():
                    if count.get('pixels'):
                        found.append(f'{i}, {key} frame: {count["pixels"]} of {count["of"]} pixels differ between {base["browser"]} and '
                                     f'{r["browser"]}, all inside the box {count["box"]} (left, top, right, bottom).')
    if all(base['templates'][i].get('first_frame_text_elements') == 0 for i in signed) and not matches(base, 'first'):
        found.append('The opening frames draw no type and still differ from the signed ones, so the fonts cannot be the whole cause.')
    return found


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split('\n\n', 1)[0])
    parser.add_argument('--report', type=Path, required=True, help='a new .json file in an existing folder outside the checkout')
    parser.add_argument('--browser', type=Path, action='append', default=[], help='another Chromium executable to draw with (repeatable)')
    parser.add_argument('--installed-browsers', action='store_true',
                        help='also draw with every Chromium build Playwright has kept on this machine')
    parser.add_argument('--revision', action='append', default=[],
                        help='also draw the Library and fonts as they stood at this commit, such as the signing commit (repeatable)')
    parser.add_argument('--launch-settings', action='store_true',
                        help='also start the renderer\'s browser in each way in LAUNCH_SETTINGS and compare the pixels')
    args = parser.parse_args(argv)
    report = args.report
    try:
        if (report.suffix.lower() != '.json' or report.exists() or not report.parent.is_dir()
                or report.resolve().is_relative_to(ROOT)):
            raise ValueError('choose a new .json file in an existing folder outside the checkout')
        signed = {row['id']: row['fingerprint'] for row in json.loads((LIBRARY / 'lock.json').read_text(encoding='utf-8'))['locked']}
        if not signed:
            raise ValueError('lock.json holds no signed template, so there is nothing to compare')
        kept = [b for b in installed_browsers() if b not in args.browser] if args.installed_browsers else []
        mine = {} if args.browser or kept else None
        runs = [dict(capture(LIBRARY, keep=mine), label='this machine', kind='as-rendered'),
                dict(capture(LIBRARY), label='this machine again', kind='repeat')]
        for executable in [*args.browser, *kept]:
            theirs = {}
            # The build's own folder names it. Its full path would put a user name in the report.
            label = executable.parent.parent.name if executable in kept else plain(executable)
            try:
                run = dict(capture(LIBRARY, executable, keep=theirs), label=label, kind='browser')
            except Exception as error:
                if executable in args.browser:
                    raise
                runs.append({'label': label, 'kind': 'browser-not-started', 'error': plain(error)})
                continue
            if executable in kept and run['browser'] == runs[0]['browser']:
                runs.append(dict(run, kind='the-same-browser'))  # comparing a build with itself says nothing
                continue
            run['differs_from_this_machine'] = {i: {key: differing(mine[(i, key)], theirs[(i, key)]) for key in ('first', 'settled')}
                                                for i in signed}
            runs.append(run)
        for revision in args.revision:
            with tempfile.TemporaryDirectory() as tmp:
                unpacked = at_revision(revision, tmp)
                try:
                    runs.append(dict(capture(unpacked, ids=list(signed)), label=revision, kind='revision'))
                except Exception as error:  # an old Library may not draw from an unpacked copy; say so and go on
                    runs.append({'label': revision, 'kind': 'revision-not-drawn', 'error': plain(error)})
        if args.launch_settings:
            for name in LAUNCH_SETTINGS:
                try:
                    runs.append(dict(capture(LIBRARY, setting=name), label=name, kind='launch', args=LAUNCH_SETTINGS[name]['args']))
                except Exception as error:  # this build cannot start that way on this machine
                    runs.append({'label': name, 'kind': 'launch-not-started', 'error': plain(error)})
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
