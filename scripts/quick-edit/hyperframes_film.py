#!/usr/bin/env python3
"""hyperframes_film: HyperFrames as kit's opt-in film backend for its HTML pages (the house end card).

kit.py films a moving page by stepping every CSS animation to each frame in Playwright and screenshotting it
(Drawer.film). HyperFrames (github.com/heygen-com/hyperframes, Apache-2.0) is a maintained renderer that does the
same job with a frame clock it owns: every frame is seeked, never played, so two renders are byte-identical, and it
can also seek what kit's stepper cannot (GSAP, Lottie, three.js, <video>) and write transparent ProRes 4444.

This backend keeps everything kit decides and swaps only the frame capture:

  1. Playwright loads the page and runs kit's own CHECK_JS, which fits [data-fit] text and lists layout problems,
     exactly as Drawer.film does;
  2. the settled page is wrapped as a HyperFrames composition (wrap) on the page's own background, and the pinned
     CLI renders it to a PNG sequence;
  3. kit.encode_frames encodes it, the one encoder setting both backends share.

It is chosen with MYMU_FILM=hyperframes and is off by default; no cut changes until Krish says otherwise.

The CLI is kept quiet and alone on every call (hf_env, render):
  - telemetry is off (HYPERFRAMES_NO_TELEMETRY=1, DO_NOT_TRACK=1): the CLI sends usage events by default;
  - its update check, its self-install and its skills refresh are off (QUIET): from 0.10 a background process
    otherwise asks npm and GitHub whether a newer version exists;
  - it runs in a new, empty working folder, because the CLI reads a `.env` file from the folder it is started in, and
    a project folder that holds a `.env` is refused;
  - it is given `--refuse-outside-files`, so a page cannot pull in a file from outside its own folder;
  - Node is checked first: 0.10.75 needs Node 22.19 or newer, and an older Node is named in the message.

    npm ci --prefix vendor/hyperframes          # once per machine, the pinned CLI (82 packages, about 145 MB)
    python scripts/quick-edit/hyperframes_film.py check [--out DIR]
    python scripts/quick-edit/hyperframes_film.py layer PAGE --out FILE.mov --size 1080x1920 --seconds 4

`check` films both house closes (the statement card signed before 26 Nov 2026 and the v5 outro card used since), each
in both shapes, with both backends and twice with HyperFrames. It fails unless, for every card and shape, the two
HyperFrames renders are byte-identical frame for frame and match Playwright's film at SSIM >= 0.995 with the same
streams.

`layer` renders one page as a transparent moving layer: ProRes 4444 with an alpha channel (`--format prores4444`, a
.mov) or a folder of RGBA PNG frames (`--format rgba`). Before it renders it reads the page's files for words and
numbers, takes the files a single page names along with it, and runs the page in the same Chrome to see what it
draws, whether its files load and whether it paints its <body>. After it renders it measures the alpha that was
really written and refuses a layer that is opaque everywhere, clear everywhere or never moves. A refused layer
leaves no file behind; a made one has a receipt beside it. The word check has limits, written in the receipt
(PROBE_BLIND): it cannot see words inside a picture file. It makes a file and nothing else: no cut draws it until a
ve device does (docs/ve/cards/w11-clip). Operating notes, costs and limits: docs/production/HYPERFRAMES.md.
"""
import base64
import glob
import hashlib
import html.parser
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
PIN = REPO / 'vendor' / 'hyperframes'
VERSION = '0.10.75'  # vendor/hyperframes/package.json pins the same; the test holds them together
MIN_NODE = (22, 19, 0)  # the CLI's own `engines.node` at VERSION; the test holds it equal to the pin's package.json
INSTALL = 'npm ci --prefix vendor/hyperframes'
# From 0.10 the CLI starts a background process that asks npm and GitHub for a newer version, may install it, and
# refreshes its agent skills. All three are off: the version is the pin, and a render contacts nobody.
QUIET = {'HYPERFRAMES_NO_UPDATE_CHECK': '1', 'HYPERFRAMES_NO_AUTO_INSTALL': '1', 'HYPERFRAMES_SKIP_SKILLS': '1'}
# Everything the CLI is forced to keep to itself on every call, whatever the caller set: usage events, and QUIET.
NO_TELEMETRY = {'HYPERFRAMES_NO_TELEMETRY': '1', 'DO_NOT_TRACK': '1', **QUIET}
# What a transparent layer may be written as: the CLI's format, the file's ending ('' for a folder of frames) and
# the extra arguments. ProRes 4444 is the only ProRes profile that keeps alpha, so it is named, never left to a default.
LAYER_FORMATS = {
    'prores4444': {'format': 'mov', 'suffix': '.mov', 'args': ['--prores-profile', '4444']},
    'rgba': {'format': 'png-sequence', 'suffix': '', 'args': []},
}
HEADLESS_SHELLS = '/opt/pw-browsers/chromium_headless_shell-*/chrome-headless-shell-*/chrome-headless-shell'
SSIM_FLOOR = 0.995
ROOT_ID = 'kit-page'


def bin_path():
    """The pinned CLI, or None when `npm ci --prefix vendor/hyperframes` has not run on this machine."""
    name = 'hyperframes.cmd' if os.name == 'nt' else 'hyperframes'
    path = PIN / 'node_modules' / '.bin' / name
    return path if path.exists() else None


def browser_path(environ=None):
    """The Chrome HyperFrames drives: HYPERFRAMES_BROWSER_PATH, else the newest headless shell in the cloud
    container (the CLI's own kind of browser), else MYMU_BROWSER when it names a file (kit's browser). None when
    there is none: render() then stops, so the CLI never downloads a browser behind kit's back."""
    env = os.environ if environ is None else environ
    want = (env.get('HYPERFRAMES_BROWSER_PATH') or '').strip()
    if want and Path(want).is_file():
        return want
    shells = sorted(glob.glob(HEADLESS_SHELLS))
    if shells:
        return shells[-1]
    want = (env.get('MYMU_BROWSER') or '').strip()
    return want if want and Path(want).is_file() else None


# What the CLI is given of the session's environment, and nothing else: no engine secret reaches a third-party tool.
PASS_ENV = ('PATH', 'PATHEXT', 'HOME', 'USERPROFILE', 'HOMEDRIVE', 'HOMEPATH', 'TEMP', 'TMP', 'TMPDIR', 'SYSTEMROOT',
            'WINDIR', 'COMSPEC', 'APPDATA', 'LOCALAPPDATA', 'LANG', 'LC_ALL', 'TZ', 'XDG_CACHE_HOME', 'XDG_CONFIG_HOME',
            'FONTCONFIG_PATH', 'FONTCONFIG_FILE', 'HYPERFRAMES_FFMPEG_PATH', 'HYPERFRAMES_FFPROBE_PATH',
            'HYPERFRAMES_CACHE_DIR', 'HYPERFRAMES_CONFIG_DIR', 'HYPERFRAMES_FONT_CACHE_DIR')


def hf_env(environ=None):
    """The CLI's environment: only PASS_ENV from the caller's, telemetry and the update check forced off whatever the
    caller set, and the browser pinned when one is known."""
    src = os.environ if environ is None else environ
    env = {k: src[k] for k in PASS_ENV if k in src}
    env.update(NO_TELEMETRY)  # QUIET is part of it
    found = browser_path(src)
    if found:
        env['HYPERFRAMES_BROWSER_PATH'] = found
    return env


def node_version(environ=None):
    """The version of the Node the CLI would start with (the `node` on the PATH it is given), as a tuple of numbers,
    or None when there is no Node there or it does not answer with a version."""
    env = hf_env(environ)
    node = shutil.which('node', path=env.get('PATH'))
    if not node:
        return None
    try:
        out = subprocess.run([node, '--version'], capture_output=True, text=True, env=env, timeout=30).stdout
    except (OSError, subprocess.SubprocessError):
        return None
    m = re.match(r'v?(\d+)\.(\d+)\.(\d+)', out.strip())
    return tuple(int(n) for n in m.groups()) if m else None


def node_problem(found):
    """Why this Node cannot run the pinned CLI, as one sentence for a person, or '' when it can."""
    need = '.'.join(str(n) for n in MIN_NODE)
    if found is None:
        return (f'HyperFrames {VERSION} needs Node {need} or newer, and no working `node` is on the PATH: install '
                f'Node {need} or newer, then run the command again.')
    if tuple(found) < MIN_NODE:
        have = '.'.join(str(n) for n in found)
        return (f'HyperFrames {VERSION} needs Node {need} or newer, and this machine runs Node {have}: install '
                f'Node {need} or newer, then run the command again.')
    return ''


def _kill_tree(proc):
    """Stop the CLI and every Chrome it started, not just the direct child (cmd.exe on Windows, node elsewhere)."""
    if os.name == 'nt':
        subprocess.run(['taskkill', '/T', '/F', '/PID', str(proc.pid)], capture_output=True)
    else:
        try:
            os.killpg(proc.pid, 9)
        except (ProcessLookupError, PermissionError):
            proc.kill()
    proc.communicate()


# How <body> lays out its children, read from the settled page and carried onto the composition root (wrap): the
# statement card (kit's v5-close.html) pads and spaces its lines on <body> itself, and the root is positioned on its
# own, so without these the lines fall to the top left corner. Found on 26 Dec 2026: `check` read SSIM 0.78 and 0.90
# against Playwright's film, with the old pin and the new one alike, until the root kept the body's layout.
BODY_LAYOUT_JS = """(() => {
  const s = getComputedStyle(document.body)
  const keep = ['display', 'flex-direction', 'flex-wrap', 'justify-content', 'align-items', 'align-content', 'row-gap',
    'column-gap', 'grid-template-columns', 'grid-template-rows', 'grid-auto-flow', 'padding-top', 'padding-right',
    'padding-bottom', 'padding-left', 'box-sizing', 'text-align']
  return keep.map((k) => `${k}:${s.getPropertyValue(k)}`).join(';')
})()"""


def wrap(doc, size, seconds, background='transparent', layout=''):
    """A settled kit page as a HyperFrames composition: everything inside <body> goes into one root that carries
    the composition's id, length and size, painted with the page's own background (HyperFrames paints the frame
    black under a root without one: the first spike lost the ink, #0C1512, that way). `layout` is the body's own
    layout as CSS declarations (BODY_LAYOUT_JS), so a page that lays its children out on <body> keeps its layout."""
    w, h = size
    start = doc.find('<body')
    end = doc.rfind('</body>')
    if start < 0 or end < 0:
        raise ValueError('the page has no <body> to wrap')
    if '"' in layout or '<' in layout or '>' in layout:
        raise ValueError('the body layout is CSS declarations only; it holds a quote or a tag')
    inside = doc.index('>', start) + 1
    keep = f';{layout.strip(";")}' if layout.strip(';') else ''
    root = (f'<div id="{ROOT_ID}" data-composition-id="{ROOT_ID}" data-start="0" data-duration="{seconds:g}" '
            f'data-width="{w}" data-height="{h}" '
            f'style="position:absolute;left:0;top:0;width:{w}px;height:{h}px;background:{background}{keep}">')
    return doc[:inside] + root + doc[inside:end] + '</div>' + doc[end:]


def _body_layout(pg):
    """The body's layout from a loaded page, '' when the page gives none (a stand-in page in a test)."""
    found = pg.evaluate(BODY_LAYOUT_JS)
    return found if isinstance(found, str) else ''


def frame_pattern(folder):
    """The rendered PNG sequence as (ffmpeg pattern, first number, count), refusing gaps."""
    pngs = sorted(Path(folder).rglob('*.png'))
    if not pngs:
        raise ValueError(f'HyperFrames wrote no frames under {folder}')
    parsed = [re.fullmatch(r'(.*?)(\d+)\.png', p.name) for p in pngs]
    if not all(parsed) or len({p.parent for p in pngs}) != 1:
        raise ValueError(f'unexpected frame files under {folder}: {pngs[0].name} ...')
    prefix, digits = parsed[0].group(1), parsed[0].group(2)
    numbers = [int(m.group(2)) for m in parsed]
    if numbers != list(range(numbers[0], numbers[0] + len(numbers))):
        raise ValueError(f'the frames under {folder} have gaps')
    return pngs[0].parent / f'{prefix}%0{len(digits)}d.png', numbers[0], len(numbers)


def _run(project, output, fps, fmt, extra, timeout, binary, environ):
    """Start the pinned CLI's `render` on one composition folder and wait for it. Every guard the adapter keeps is
    here, so the frame route and the layer route cannot differ: the pinned binary, a Node new enough, a known browser,
    no `.env` beside the page, a new empty working folder, the quiet environment, and a hard stop past the time limit.
    Raises RuntimeError on any failure."""
    binary = binary or bin_path()
    if not binary:
        raise RuntimeError(f'the pinned HyperFrames CLI is not installed: run `{INSTALL}` first')
    env = hf_env(environ)
    if 'HYPERFRAMES_BROWSER_PATH' not in env:
        raise RuntimeError('no Chrome for HyperFrames: set HYPERFRAMES_BROWSER_PATH to a Chrome or Chrome Headless Shell '
                           'binary (the adapter never lets the CLI download one)')
    problem = node_problem(node_version(environ))
    if problem:
        raise RuntimeError(problem)
    project, output = Path(project).resolve(), Path(output).resolve()
    if (project / '.env').exists():
        raise RuntimeError(f'{project} holds a `.env` file, and the HyperFrames CLI reads settings from one: move it out '
                           'of the page folder, then run the command again')
    # `render` only: the CLI's publish, share and cloud verbs upload to HeyGen and are never called from here.
    cmd = [str(binary), 'render', str(project), '--format', fmt, '-o', str(output), '--fps', str(fps),
           '--refuse-outside-files', *extra, '--quiet']
    group = {'creationflags': subprocess.CREATE_NEW_PROCESS_GROUP} if os.name == 'nt' else {'start_new_session': True}
    # The CLI loads `.env` from the folder it is started in (cli.ts, loadProjectDotEnv(process.cwd())), so it is started
    # in a folder made for this one call, with nothing in it, never in the repository or the caller's folder.
    with tempfile.TemporaryDirectory(prefix='hyperframes-cwd-') as clean:
        proc = subprocess.Popen(cmd, env=env, cwd=clean, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, **group)
        try:
            out, err = proc.communicate(timeout=timeout)
        except subprocess.TimeoutExpired:
            _kill_tree(proc)
            raise RuntimeError(f'HyperFrames render took longer than {timeout} s and was stopped') from None
    if proc.returncode:
        tail = '\n'.join((err or out or '').strip().splitlines()[-8:])
        raise RuntimeError(f'HyperFrames render failed (exit {proc.returncode}): {tail}')


def render(project, out_dir, fps=30, timeout=600, binary=None, environ=None):
    """Render one composition folder to a PNG sequence with the pinned CLI. Raises RuntimeError on any failure."""
    _run(project, out_dir, fps, 'png-sequence', [], timeout, binary, environ)
    return frame_pattern(out_dir)


# ---------------------------------------------------------------- transparent layers


def _probe(path):
    r = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-count_frames', '-show_entries',
                        'stream=codec_name,profile,pix_fmt,width,height,r_frame_rate,nb_read_frames', '-of', 'json', str(path)],
                       capture_output=True, text=True, check=True)
    return json.loads(r.stdout)['streams'][0]


def alpha_range(source, start_number=None, every=15):
    """The lowest and highest alpha value (0 to 255) really stored in a video file or a PNG sequence pattern, read from
    the first frame and every 15th after it (two a second at 30 fps) at their full size. (255, 255) means the picture is
    opaque everywhere; a file with no alpha channel reads the same. Raises RuntimeError when ffmpeg cannot read it."""
    cmd = ['ffmpeg', '-v', 'error']
    if start_number is not None:
        cmd += ['-framerate', '30', '-start_number', str(start_number)]
    cmd += ['-i', str(source), '-vf', f"select='not(mod(n\\,{every}))',format=rgba,alphaextract,format=gray", '-fps_mode', 'vfr',
            '-f', 'rawvideo', '-']
    r = subprocess.run(cmd, capture_output=True)
    if r.returncode or not r.stdout:
        raise RuntimeError(f'ffmpeg could not read the alpha of {source}: {r.stderr.decode(errors="replace").strip()[-300:]}')
    return min(r.stdout), max(r.stdout)


def has_alpha(pix_fmt):
    """True when an ffmpeg pixel format carries an alpha channel (yuva444p12le, rgba, rgba64be, ya8, gbrap ...)."""
    name = (pix_fmt or '').lower()
    return name.startswith(('yuva', 'rgba', 'bgra', 'argb', 'abgr', 'gbrap', 'ya'))


def _sha256(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for block in iter(lambda: f.read(1 << 20), b''):
            h.update(block)
    return h.hexdigest()


def _measure(made, kind, fps, seconds):
    """The facts of one rendered layer, read from the file itself, with every reason to refuse it."""
    facts = {'tool': 'hyperframes', 'version': VERSION, 'format': kind, 'fps': fps}
    if kind == 'rgba':
        pattern, first, count = frame_pattern(made)
        hashes = [_sha256(p) for p in sorted(made.glob('*.png'))]
        probe_ = _probe(Path(str(pattern) % first))
        low, high = alpha_range(pattern, start_number=first)
        if high == 0:  # nothing in the frames sampled: read every frame before calling the layer empty
            low, high = alpha_range(pattern, start_number=first, every=1)
        moving = len(set(hashes))  # how many different pictures the layer holds: 1 means it never moves
        facts.update(pattern=pattern.name, first=first, frames=count, sha256=hashlib.sha256('\n'.join(hashes).encode()).hexdigest())
    else:
        if not made.is_file():
            raise RuntimeError(f'HyperFrames reported success but wrote no file at {made.name}')
        probe_ = _probe(made)
        count = int(probe_.get('nb_read_frames') or 0)
        low, high = alpha_range(made)
        if high == 0:
            low, high = alpha_range(made, every=1)
        moving = len(set(_frame_hashes(made)))
        facts.update(codec=probe_.get('codec_name'), profile=probe_.get('profile'), frames=count, sha256=_sha256(made))
    facts.update(pix_fmt=probe_.get('pix_fmt'), width=probe_.get('width'), height=probe_.get('height'), alpha_min=low, alpha_max=high,
                 moving_frames=moving)
    if not has_alpha(facts['pix_fmt']):
        raise RuntimeError(f'the layer was written as {facts["pix_fmt"]}, which has no alpha channel')
    if kind == 'prores4444' and (facts['codec'] != 'prores' or not str(facts['profile']).startswith('4444')):
        raise RuntimeError(f'the layer was written as {facts["codec"]} {facts["profile"]}, not ProRes 4444')
    if low == 255:
        raise RuntimeError('the layer is opaque in every frame read: something on the page covers the whole frame, so '
                           'nothing would show through it. Keep the page, its root and every full-frame element clear.')
    if high == 0:
        raise RuntimeError('the layer is clear in every frame: nothing was drawn. The page is empty, or what it draws '
                           'did not load or sits outside the frame.')
    if moving < 2:
        raise RuntimeError('the layer never moves: every frame is the same picture. HyperFrames is for moving layers; '
                           'the page has no animation the renderer can seek, or its animation did not start.')
    if seconds is not None and count != round(seconds * fps):
        raise RuntimeError(f'HyperFrames rendered {count} frames, {round(seconds * fps)} wanted')
    return facts


def render_layer(project, out, fps=30, kind='prores4444', seconds=None, timeout=900, binary=None, environ=None):
    """Render one composition folder as a transparent layer and prove the transparency is in the file.

    kind 'prores4444' writes `out` as a .mov in ProRes 4444 with alpha; kind 'rgba' writes a folder of RGBA PNG frames at
    `out`. Never overwrites: an existing `out` is refused. The render is written under a working name beside `out` and
    takes the name `out` only once every check has passed, so a refused layer leaves nothing behind. Returns the facts a
    receipt needs (format, codec, pixel format, size, frames, the alpha range measured, how many frames differ, the
    file's sha256 or each frame's). Raises RuntimeError when the render fails, when the result has no alpha channel,
    when it is opaque everywhere (something covers the whole frame), when it is clear everywhere (nothing was drawn),
    when no frame differs from another (nothing moves), or when the frame count is not seconds x fps."""
    if kind not in LAYER_FORMATS:
        raise RuntimeError(f'{kind!r} is not a layer format; use one of {", ".join(LAYER_FORMATS)}')
    spec, out = LAYER_FORMATS[kind], Path(out)
    if out.exists():
        raise RuntimeError(f'{out} already exists; a layer is never written over another file')
    if spec['suffix'] and out.suffix.lower() != spec['suffix']:
        raise RuntimeError(f'a {kind} layer is a {spec["suffix"]} file; {out.name} is not')
    out.parent.mkdir(parents=True, exist_ok=True)
    work = Path(tempfile.mkdtemp(prefix='.layer-unproved-', dir=out.parent))
    try:
        made = work / out.name
        _run(project, made, fps, spec['format'], spec['args'], timeout, binary, environ)
        facts = _measure(made, kind, fps, seconds)
        if out.exists():
            raise RuntimeError(f'{out} appeared while the layer was rendering; a layer is never written over another file')
        os.replace(made, out)
    finally:
        shutil.rmtree(work, ignore_errors=True)
    return facts


# ---------------------------------------------------------------- the word check, read from the page's files

LETTER = re.compile(r'[^\W_]')
# What a script calls to put text on a page, or to build text that no reader of the file can see. A layer page's own
# scripts hold none of these. The three canvas calls keep the wording the first check gave them.
CANVAS_TEXT = ('fillText', 'strokeText', 'measureText')
TEXT_WRITERS = ('textContent', 'innerText', 'innerHTML', 'outerHTML', 'insertAdjacentHTML', 'insertAdjacentText',
                'createTextNode', 'document.write', 'document.writeln', 'nodeValue', 'fromCharCode', 'fromCodePoint', 'atob', 'eval',
                'new Function', 'setHTMLUnsafe')
# List markers that are a shape and never a number or a letter.
QUIET_MARKERS = {'none', 'disc', 'circle', 'square', 'disclosure-open', 'disclosure-closed', 'inside', 'outside',
                 'inherit', 'initial', 'unset', 'revert', 'revert-layer'}
# Elements that draw words of their own, or whose inside this check cannot read.
OWN_LABEL_INPUTS = {'submit', 'reset', 'file', 'date', 'datetime-local', 'month', 'week', 'time'}
UNREAD_TAGS = {'iframe', 'frame', 'object', 'embed'}


def words_in_css(css):
    """Every place a stylesheet would put a letter or a digit on screen: a `content` string, a `content` taken from a
    counter or an attribute, and a list marker that counts (decimal, roman, alphabetic and the like)."""
    found = []
    for value in re.findall(r'(?<![\w-])content\s*:\s*((?:"[^"]*"|\'[^\']*\'|[^;}"\'])*)', css, re.S):
        for quoted in re.findall(r'(["\'])(.*?)\1', value, re.S):
            if LETTER.search(quoted[1]):
                found.append(f'CSS content: {quoted[1][:60]}')
        bare = re.sub(r'(["\']).*?\1', '', value, flags=re.S)
        if re.search(r'\b(counters?|attr)\s*\(', bare):
            found.append(f'CSS content from a counter or an attribute: {" ".join(value.split())[:60]}')
    for value in re.findall(r'(?<![\w-])list-style(?:-type)?\s*:\s*([^;}]*)', css):
        for token in re.sub(r'url\([^)]*\)', ' ', value.replace('!important', ' ')).split():
            quoted = re.fullmatch(r'(["\'])(.*)\1', token)
            if (LETTER.search(quoted.group(2)) if quoted else token.lower() not in QUIET_MARKERS):
                found.append(f'CSS list marker: {token[:60]}')
    return found


def words_in_script(script):
    """Every way a script could put a letter or a digit on screen: a canvas text call, or a call that writes text into
    the page or builds text from codes. The script is not run here; what it really does is watched by probe()."""
    found = [f'canvas {call}' for call in re.findall(r'\b(' + '|'.join(CANVAS_TEXT) + r')\s*\(', script)]
    for writer in TEXT_WRITERS:
        if re.search(r'(?<![\w$])' + re.escape(writer).replace(r'\ ', r'\s+') + r'(?![\w$])', script):
            found.append(f'script writes text: {writer}')
    return found + words_in_css(script)  # a stylesheet a script carries as a string is read as a stylesheet


class _Words(html.parser.HTMLParser):
    """Reads one page of markup (HTML or SVG): what it would draw as letters or digits (text inside <body>, and the
    attributes a browser shows as text), the elements that draw a label of their own or cannot be read, its inline
    stylesheets and scripts (read apart by words_in_page), and every file it names."""

    SKIP = {'script', 'style', 'template', 'title', 'noscript'}
    SHOWN = ('alt', 'title', 'placeholder', 'value', 'aria-label', 'label')
    NAMES = ('src', 'href', 'xlink:href', 'poster', 'data', 'data-composition-src')

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack, self.found, self.css, self.scripts, self.names = [], [], [], [], []

    def handle_starttag(self, tag, attrs):
        held = dict(attrs)
        if tag in self.SKIP:
            self.stack.append((tag, (held.get('type') or '').lower()))
        for name, value in attrs:
            if name in self.SHOWN and value and LETTER.search(value):
                self.found.append(f'{tag} {name}: {value.strip()[:60]}')
            elif name == 'style' and value:
                self.css.append(value)
            elif name in self.NAMES and value and tag != 'a' and not (tag == 'link' and not _loads(held.get('rel'))):
                self.names.append(value)
            elif name in ('srcset', 'imagesrcset') and value:
                self.names.extend(part.split()[0] for part in value.split(',') if part.split())
        if tag == 'input' and (held.get('type') or '').lower() in OWN_LABEL_INPUTS:
            self.found.append(f'input type={held["type"].lower()} draws a label of its own')
        if tag in ('video', 'audio') and 'controls' in held:
            self.found.append(f'{tag} controls draw a clock')
        if tag in UNREAD_TAGS:
            self.found.append(f'{tag}: what is inside it cannot be read')
        if tag == 'details':
            self.found.append('details draws a label of its own')

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if tag in self.SKIP:
            self.stack.pop()

    def handle_endtag(self, tag):
        if self.stack and self.stack[-1][0] == tag:
            self.stack.pop()

    def handle_data(self, data):
        if not self.stack:
            if LETTER.search(data):
                self.found.append(' '.join(data.split())[:60])
        elif self.stack[-1][0] == 'style':
            self.css.append(data)
        elif self.stack[-1][0] == 'script' and 'json' not in self.stack[-1][1]:
            self.scripts.append(data)


def _loads(rel):
    """True when a <link> with this rel loads a file the page draws with (a stylesheet, a preload, an icon)."""
    return bool({'stylesheet', 'preload', 'modulepreload', 'icon'} & set((rel or '').lower().split()))


def _read_markup(doc):
    parser = _Words()
    parser.feed(doc)
    parser.close()
    return parser


def words_in_page(doc):
    """Every place a page would put a letter or a digit on screen, as short quotes; an empty list for a page that draws
    none. HyperFrames is registered for word-free, number-free moving layers only (config/ve/tools.json), because words
    and figures in a cut are set by the engine's own devices from the piece's sourced data. Read from the page's text,
    without running it: text nodes, shown attributes, elements that draw a label of their own, CSS `content` strings,
    counters and counting list markers, canvas text calls, and script calls that write text into the page. What the
    page does when it runs is read by probe(). A picture of words inside an image file is seen by neither; that is the
    look review's to catch."""
    page = _read_markup(doc)
    found = list(page.found)
    for css in page.css:
        found += words_in_css(css)
    for script in page.scripts:
        found += words_in_script(script)
    return found


def known_libraries():
    """The script files a layer page may carry without the script reading (words_in_script), by sha256: the libraries
    config/ve/tools.json lists under hyperframes.libraries, each read once by a person before it was listed. A
    library draws nothing by itself; what a page makes it draw is still watched by probe()."""
    try:
        tools = json.loads((REPO / 'config' / 've' / 'tools.json').read_text(encoding='utf-8'))['tools']
    except (OSError, ValueError, KeyError):
        return {}
    return dict(tools.get('hyperframes', {}).get('libraries') or {})


MARKUP, STYLES, SCRIPTS = ('.html', '.htm', '.svg'), ('.css',), ('.js', '.mjs')


def words_in_folder(folder, libraries=None):
    """The word check over every page, stylesheet and script file in a composition folder, each read as what it is: a
    stylesheet's own text is not words, and neither is a script's. A finding in any file but index.html names its file."""
    libraries = known_libraries() if libraries is None else libraries
    folder, found = Path(folder), []
    for path in sorted(p for p in folder.rglob('*') if p.is_file()):
        kind = path.suffix.lower()
        if kind not in MARKUP + STYLES + SCRIPTS:
            continue
        if kind in SCRIPTS and _sha256(path) in libraries:
            continue
        text = path.read_text(encoding='utf-8', errors='replace')
        here = words_in_page(text) if kind in MARKUP else words_in_css(text) if kind in STYLES else words_in_script(text)
        name = path.relative_to(folder).as_posix()
        found += here if name == 'index.html' else [f'{name}: {one}' for one in here]
    return found


# ---------------------------------------------------------------- the files a page names


def _names_in_css(css):
    return ([m[1] for m in re.findall(r'url\(\s*(["\']?)(.*?)\1\s*\)', css, re.S)]
            + [m[1] for m in re.findall(r'@import\s+(["\'])(.*?)\1', css, re.S)])


def page_files(start, root):
    """Every file a page names, followed through its stylesheets and the pages and pictures they name in turn.
    Returns (files, remote, problems): the files inside `root` that exist, as paths relative to it; the addresses on
    another machine (http, https), which are fetched at render time; and one sentence for each name that points
    outside the page's folder or at a file that is not there. Names a script builds while it runs are not seen."""
    root, start = Path(root).resolve(), Path(start).resolve()
    files, remote, problems, queue, seen = [], [], [], [start], {start}
    while queue:
        path = queue.pop(0)
        kind = path.suffix.lower()
        if kind not in MARKUP + STYLES:
            continue
        text = path.read_text(encoding='utf-8', errors='replace')
        if kind in STYLES:
            names = _names_in_css(text)
        else:
            page = _read_markup(text)
            names = page.names + [n for css in page.css for n in _names_in_css(css)]
        for name in names:
            name = name.strip()
            if not name or name.startswith('#') or re.match(r'(data|blob|about|javascript):', name, re.I):
                continue
            if re.match(r'(https?:)?//', name, re.I):
                if name not in remote:
                    remote.append(name)
                continue
            local = re.split(r'[?#]', name, maxsplit=1)[0]
            said = f'{path.relative_to(root).as_posix()} names {name}'
            if re.match(r'[a-z][a-z0-9+.-]*:', local, re.I) or local.startswith(('/', '\\')):
                problems.append(f'{said}, which is not a file beside the page')
                continue
            target = (path.parent / local).resolve()
            if not target.is_relative_to(root):
                problems.append(f'{said}, which is outside the page\'s folder')
            elif not target.is_file():
                problems.append(f'{said}, and no such file is there')
            elif target not in seen:
                seen.add(target)
                files.append(target.relative_to(root).as_posix())
                queue.append(target)
    return sorted(files), remote, problems


# ---------------------------------------------------------------- the page probe: what the page does when it runs

# Put first in the page's <head> in a copy of the composition, and read back from the DOM Chrome prints. It notes every
# letter or digit the page holds at any moment it reads (text nodes, CSS content and counters as the browser computed
# them, counting list markers, form controls, canvas text calls as they are made), every file that failed to load, and
# a background on <html> or <body>. It reads the page at rest, then seeked to moments across its length (CSS and Web
# Animations through document.getAnimations(), GSAP timelines through window.__timelines, the name HyperFrames
# compositions register them under), then running by itself for its whole length; a MutationObserver reads every
# change in between.
PROBE_JS = r"""(() => {
  const SECONDS = __SECONDS__, STEPS = __STEPS__
  const R = { text: [], canvas: [], failed: [], errors: [], background: [], times: [], seeked: 0, done: false }
  const LETTER = /[\p{L}\p{N}]/u
  const SKIP = new Set(['script', 'style', 'template', 'title', 'noscript', 'head', 'meta', 'link', 'base'])
  const QUIET = new Set(['none', 'disc', 'circle', 'square', 'disclosure-open', 'disclosure-closed'])
  const OWN = new Set(['submit', 'reset', 'file', 'date', 'datetime-local', 'month', 'week', 'time'])
  const seen = new Set()
  const note = (list, said) => {
    const s = String(said).replace(/\s+/g, ' ').trim().slice(0, 80), key = list + '\n' + s
    if (!seen.has(key) && R[list].length < 40) { seen.add(key); R[list].push(s) }
  }
  for (const C of [self.CanvasRenderingContext2D, self.OffscreenCanvasRenderingContext2D]) {
    if (!C) continue
    for (const call of ['fillText', 'strokeText']) {
      const real = C.prototype[call]
      C.prototype[call] = function (t) { if (LETTER.test(String(t))) note('canvas', call + ': ' + t); return real.apply(this, arguments) }
    }
  }
  const address = (el) => el.getAttribute('src') || el.getAttribute('href') || el.getAttribute('xlink:href') || el.getAttribute('data')
    || el.getAttribute('poster') || el.currentSrc || ''
  addEventListener('error', (e) => {
    const el = e.target
    if (el && el !== self && el.nodeType === 1) note('failed', el.localName + ' ' + address(el))
    else if (e.message) note('errors', e.message)
  }, true)
  const scan = (root) => {
    const walk = document.createTreeWalker(root, 5)
    for (let n = walk.nextNode(); n; n = walk.nextNode()) {
      if (n.nodeType === 3) {
        const p = n.parentElement
        if (LETTER.test(n.data) && !(p && SKIP.has(p.localName))) note('text', n.data)
        continue
      }
      const tag = n.localName
      if (SKIP.has(tag)) continue
      if (n.shadowRoot) scan(n.shadowRoot)
      for (const part of ['::before', '::after', '::marker']) {
        const c = getComputedStyle(n, part).content
        if (!c || c === 'none' || c === 'normal') continue
        if (/counters?\(/.test(c.replace(/"(?:[^"\\]|\\.)*"/g, ''))) note('text', 'a CSS counter on <' + tag + '>' + part)
        for (const m of c.matchAll(/"((?:[^"\\]|\\.)*)"/g)) if (LETTER.test(m[1])) note('text', 'CSS content on <' + tag + '>' + part + ': ' + m[1])
      }
      const cs = getComputedStyle(n)
      if (cs.display === 'list-item' && cs.listStyleImage === 'none') {
        const kind = cs.listStyleType, quoted = /^"(.*)"$/.exec(kind)
        if (quoted ? LETTER.test(quoted[1]) : !QUIET.has(kind)) note('text', 'a counting list marker (' + kind + ') on <' + tag + '>')
      }
      if (tag === 'input' || tag === 'textarea') {
        if (LETTER.test(n.value || '') || LETTER.test(n.placeholder || '')) note('text', '<' + tag + '> shows ' + (n.value || n.placeholder))
        if (OWN.has(n.type)) note('text', '<input type=' + n.type + '> draws a label of its own')
      }
      if (tag === 'details') note('text', '<details> draws a label of its own')
      if ((tag === 'video' || tag === 'audio') && n.controls) note('text', '<' + tag + ' controls> draw a clock')
      if (tag === 'iframe' || tag === 'frame' || tag === 'object' || tag === 'embed') note('text', '<' + tag + '>: what is inside it cannot be read')
      if (tag === 'img' && n.getAttribute('src') && n.complete && n.naturalWidth === 0) note('failed', 'img ' + n.getAttribute('src'))
    }
  }
  const ground = () => {
    for (const el of [document.documentElement, document.body]) {
      if (!el) continue
      const cs = getComputedStyle(el), c = cs.backgroundColor
      if (!(c === 'transparent' || /^rgba\(.*,\s*0\)$/.test(c) || /\/\s*0\)$/.test(c))) note('background', '<' + el.localName + '> ' + c)
      if (cs.backgroundImage !== 'none') note('background', '<' + el.localName + '> ' + cs.backgroundImage)
    }
  }
  const timelines = () => {
    const held = self.__timelines
    return held && typeof held === 'object' ? Object.keys(held).map((k) => held[k]).filter((t) => t && typeof t.seek === 'function') : []
  }
  const seek = (t) => {
    let n = 0
    try { for (const a of document.getAnimations()) { try { a.pause(); a.currentTime = t * 1000; n++ } catch (e) {} } } catch (e) {}
    for (const tl of timelines()) { try { if (tl.pause) tl.pause(); tl.seek(t, false); n++ } catch (e) {} }
    return n
  }
  const wait = (ms) => new Promise((done) => setTimeout(done, ms))
  const all = () => scan(document.documentElement)
  const run = async () => {
    try { await document.fonts.ready } catch (e) {}
    new MutationObserver((records) => {
      for (const r of records) scan((r.target.nodeType === 1 ? r.target : r.target.parentElement) || document.documentElement)
    }).observe(document.documentElement, { subtree: true, childList: true, characterData: true })
    all()
    for (let i = 0; i <= STEPS; i++) {
      const t = SECONDS * i / STEPS
      R.seeked = Math.max(R.seeked, seek(t))
      await wait(0)
      all()
      R.times.push(Math.round(t * 1000) / 1000)
    }
    try { for (const a of document.getAnimations()) { try { a.currentTime = 0; a.play() } catch (e) {} } } catch (e) {}
    for (const tl of timelines()) { try { tl.seek(0, false) } catch (e) {} }
    for (let i = 0; i < STEPS; i++) { await wait(SECONDS * 1000 / STEPS); all() }
    ground()
    R.done = true
    document.documentElement.setAttribute('data-layer-probe-result', btoa(unescape(encodeURIComponent(JSON.stringify(R)))))
  }
  if (document.readyState === 'complete') run(); else addEventListener('load', run)
})()"""
PROBE_BLIND = ('Not seen by the word check: words inside an image or video file, words drawn by WebGL or a shader, and '
               'words a script writes only at a moment between the ones read.')


def _with_probe(doc, seconds):
    """The page with the probe as the first thing its <head> runs, so the probe's hooks are in place before any script
    of the page's own."""
    steps = max(4, min(60, round(seconds * 6)))
    script = ('<script data-layer-probe>' + PROBE_JS.replace('__SECONDS__', f'{seconds:g}').replace('__STEPS__', str(steps))
              + '</script>')
    for pattern in (r'<head\b[^>]*>', r'<html\b[^>]*>', r'<!doctype[^>]*>'):
        m = re.search(pattern, doc, re.I)
        if m:
            return doc[:m.end()] + script + doc[m.end():]
    return script + doc


def _composition(doc):
    """(seconds, (width, height)) as a composition's root states them, None for what it does not state."""
    def number(name):
        m = re.search(r'\bdata-' + name + r'\s*=\s*["\']?([0-9.]+)', doc)
        return float(m.group(1)) if m else None
    w, h = number('width'), number('height')
    return number('duration'), ((int(w), int(h)) if w and h else None)


def probe(project, seconds=None, size=None, environ=None, timeout=180):
    """Open a copy of the composition in the Chrome the render uses, with PROBE_JS in it, and return what the page did:
    {'text', 'canvas', 'failed', 'errors', 'background', 'times', 'seeked'}. The copy lives in a new temporary folder,
    so nothing is written beside the page. Raises RuntimeError when there is no Chrome, when Chrome does not finish, or
    when the probe's answer is not in what Chrome printed: a page that cannot be read is never called word-free."""
    project = Path(project).resolve()
    browser = hf_env(environ).get('HYPERFRAMES_BROWSER_PATH')
    if not browser:
        raise RuntimeError('no Chrome to read the page with: set HYPERFRAMES_BROWSER_PATH to a Chrome or Chrome Headless '
                           'Shell binary')
    doc = (project / 'index.html').read_text(encoding='utf-8', errors='replace')
    said_seconds, said_size = _composition(doc)
    seconds = seconds or said_seconds or 10.0
    w, h = size or said_size or (1920, 1080)
    with tempfile.TemporaryDirectory(prefix='hyperframes-probe-') as tmp:
        copy, profile, clean = Path(tmp) / 'page', Path(tmp) / 'profile', Path(tmp) / 'cwd'
        shutil.copytree(project, copy)
        clean.mkdir()
        (copy / 'index.html').write_text(_with_probe(doc, seconds), encoding='utf-8')
        cmd = [browser, '--headless', '--disable-gpu', '--hide-scrollbars', '--no-first-run', '--disable-extensions',
               '--allow-file-access-from-files', f'--user-data-dir={profile}', f'--window-size={w},{h}',
               f'--virtual-time-budget={int(seconds * 2000) + 10000}', '--dump-dom', (copy / 'index.html').as_uri()]
        if hasattr(os, 'geteuid') and os.geteuid() == 0:
            cmd.insert(2, '--no-sandbox')  # Chrome refuses to start as root with its sandbox on (the cloud container)
        group = {'creationflags': subprocess.CREATE_NEW_PROCESS_GROUP} if os.name == 'nt' else {'start_new_session': True}
        proc = subprocess.Popen(cmd, env=hf_env(environ), cwd=clean, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                text=True, encoding='utf-8', errors='replace', **group)
        try:
            out, err = proc.communicate(timeout=timeout)
        except subprocess.TimeoutExpired:
            _kill_tree(proc)
            raise RuntimeError(f'Chrome took longer than {timeout} s to read the page and was stopped') from None
    m = re.search(r'data-layer-probe-result="([A-Za-z0-9+/=]+)"', out or '')
    if not m:
        tail = ' '.join((err or '').strip().splitlines()[-2:])[:300]
        raise RuntimeError('the page could not be read in Chrome, so it cannot be called word-free'
                           + (f' (exit {proc.returncode}: {tail})' if proc.returncode else ''))
    found = json.loads(base64.b64decode(m.group(1)).decode('utf-8'))
    if not found.get('done'):
        raise RuntimeError('the page check did not finish in Chrome, so the page cannot be called word-free')
    return found


def probe_problems(found, body_background=True):
    """One sentence for each reason the page, as it ran, may not become a layer; an empty list when there is none.
    body_background=False is for a kit page, whose own ground on <body> is left out of the layer on purpose."""
    problems = []
    drawn = list(found.get('text') or []) + [f'canvas {one}' for one in found.get('canvas') or []]
    if drawn:
        problems.append('the page draws words or numbers when it runs, and a HyperFrames layer carries neither '
                        '(config/ve/tools.json): ' + '; '.join(drawn[:5]) + ('' if len(drawn) <= 5 else f'; and {len(drawn) - 5} more'))
    if found.get('failed'):
        problems.append('the page names files that did not load, so the layer would not show what the page shows: '
                        + '; '.join(found['failed'][:5]))
    if body_background and found.get('background'):
        problems.append('the page paints a background on its <html> or <body> (' + '; '.join(found['background'][:2])
                        + '), and the renderer leaves that out of a transparent layer, so the layer would not match the '
                        'page. Take it off, or put what should show on an element inside the body.')
    return problems


def _manifest(folder, names):
    return [{'name': name, 'sha256': _sha256(Path(folder) / name)} for name in names]


def _page_and_project(source, size, seconds, tmp):
    """The composition folder to render and the record of what went into it: a folder is used as it is; a single .html
    page is wrapped as a composition of its own size and length on a transparent root, in a new folder under tmp, with
    every file it names beside it copied to the same place relative to the page. Returns (project, record), the record
    holding the page's sha256, the files that go with it and their sha256, and the outside addresses it names. Raises
    RuntimeError for a page that names a file that is not there or is outside its folder."""
    source = Path(source)
    if source.is_dir():
        index = source / 'index.html'
        if not index.is_file():
            raise RuntimeError(f'{source} has no index.html to render')
        _, remote, problems = page_files(index, source)
        if problems:
            raise RuntimeError('the page names files it cannot have: ' + '; '.join(problems[:5]))
        names = sorted(p.relative_to(source).as_posix() for p in source.rglob('*') if p.is_file())
        files = _manifest(source, names)
        return source, {'source_sha256': hashlib.sha256('\n'.join(f'{f["sha256"]}  {f["name"]}' for f in files).encode()).hexdigest(),
                        'files': files, 'remote': remote}
    if not source.is_file():
        raise RuntimeError(f'{source} is not a page or a folder of one')
    if not size or not seconds:
        raise RuntimeError('a single page needs its size and its length: add --size WIDTHxHEIGHT and --seconds S')
    doc = source.read_text(encoding='utf-8')
    names, remote, problems = page_files(source, source.parent)
    if problems:
        raise RuntimeError('the page names files it cannot have: ' + '; '.join(problems[:5]))
    names = [name for name in names if name != source.name]  # a stylesheet may name the page back
    if 'index.html' in names:
        raise RuntimeError(f'{source.name} names a file called index.html beside it, which is the name the page itself '
                           'is rendered under: give the page as a folder instead')
    project = Path(tmp) / 'page'
    project.mkdir()
    for name in names:
        (project / name).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source.parent / name, project / name)
    (project / 'index.html').write_text(wrap(doc, size, seconds, 'transparent'), encoding='utf-8')
    return project, {'source_sha256': hashlib.sha256(doc.encode('utf-8')).hexdigest(),
                     'files': _manifest(source.parent, names), 'remote': remote}


def layer(source, out, kind='prores4444', size=None, seconds=None, fps=30, binary=None, environ=None):
    """One page as a transparent moving layer with its receipt. Before anything is rendered it refuses a page that names
    a file it cannot have, a page whose files hold words or numbers (words_in_folder), and a page that draws words or
    numbers, fails to load a file or paints its <body> when it runs in Chrome (probe). Then it renders (render_layer)
    and writes `<out>.receipt.json` beside the result: the tool and its pinned version, the source page's sha256, the
    files that went with it, the format, the frames, the alpha measured, and what the word check read and cannot see.
    Returns the receipt."""
    with tempfile.TemporaryDirectory(prefix='hyperframes-layer-') as tmp:
        project, record = _page_and_project(source, size, seconds, tmp)
        drawn = words_in_folder(project)
        if drawn:
            raise RuntimeError('the page draws words or numbers, and a HyperFrames layer carries neither (config/ve/tools.json): '
                               + '; '.join(drawn[:5]) + ('' if len(drawn) <= 5 else f'; and {len(drawn) - 5} more'))
        ran = probe(project, seconds, size, environ=environ)
        problems = probe_problems(ran)
        if problems:
            raise RuntimeError(' Also: '.join(problems))
        facts = render_layer(project, out, fps, kind, seconds, binary=binary, environ=environ)
    page_sha = record['source_sha256']
    facts.update(origin='rendered', source=Path(source).name, source_sha256=page_sha, files=record['files'],
                 remote=record['remote'], rendered_on=time.strftime('%Y-%m-%d'), words_found=0,
                 word_check={'files_read': len(record['files']) + (1 if Path(source).is_file() else 0),
                             'moments_read': len(ran.get('times') or []), 'animations_seeked': ran.get('seeked', 0),
                             'script_errors': list(ran.get('errors') or []), 'not_seen': PROBE_BLIND},
                 note='A moving layer in whose page no word or number was found. It is a file only: no cut draws it until a ve device does.',
                 # The record a spec's `assets` entry needs before compile lets the clip device draw it (compile.py,
                 # generated_plate_problem and layer_receipt_problem): the tool, the job (this render, named by its
                 # page) and the file's sha256. compile reads this receipt beside the staged file.
                 asset={'origin': 'generated', 'kind': 'video', 'tool': 'hyperframes', 'job_id': f'hyperframes:{page_sha[:16]}',
                        'sha256': facts['sha256']})
    receipt = Path(str(out) + '.receipt.json')
    receipt.write_text(json.dumps(facts, indent=1) + '\n', encoding='utf-8')
    return facts


class HyperFramesDrawer:
    """kit's Drawer with HyperFrames filming the moving pages. Stills, layout checks and the browser stay kit's own;
    kit passes itself in (kit.default_drawer), so this module never imports a second copy of kit."""

    film_tag = ':hyperframes'

    def __init__(self, kit):
        self.kit = kit
        self._base = kit.Drawer()

    def page(self):
        return self._base.page()

    def shoot(self, doc, size, path, clear=False):
        return self._base.shoot(doc, size, path, clear)

    def close(self):
        self._base.close()

    def film(self, doc, size, mp4, seconds=None, fps=30):
        kit = self.kit
        seconds = kit.ENDCARD_SECONDS if seconds is None else seconds
        pg = self.page()
        pg.set_viewport_size({'width': size[0], 'height': size[1]})
        pg.set_content(doc, wait_until='load')
        pg.evaluate('document.fonts.ready.then(() => true)')
        bad = pg.evaluate(kit.CHECK_JS)  # fits [data-fit] text in place, as Drawer.film does, and lists problems
        settled = pg.evaluate('"<!doctype html>" + document.documentElement.outerHTML')
        background = pg.evaluate('getComputedStyle(document.body).backgroundColor')
        layout = _body_layout(pg)
        with tempfile.TemporaryDirectory() as tmp:
            project, frames = Path(tmp) / 'page', Path(tmp) / 'frames'
            project.mkdir()
            (project / 'index.html').write_text(wrap(settled, size, seconds, background, layout), encoding='utf-8')
            try:
                pattern, first, count = render(project, frames, fps)
            except (RuntimeError, ValueError, OSError) as e:  # OSError: a shim that cannot start (WinError 193, a lost +x)
                raise kit.KitError(f'{Path(mp4).name}: {e}') from e
            want = round(seconds * fps)
            if count != want:
                raise kit.KitError(f'{Path(mp4).name}: HyperFrames rendered {count} frames, {want} wanted')
            kit.encode_frames(pattern, seconds, mp4, fps, start_number=first)
        return bad

    def layer(self, doc, size, out, seconds, fps=30, kind='prores4444'):
        """A kit page as a transparent moving layer: settled exactly as film settles it (fonts loaded, [data-fit] text
        fitted), then rendered on a transparent root with its alpha proved (render_layer). Returns (problems, facts).
        A page that draws words or numbers is refused, as every HyperFrames layer is: the settled page is read
        (words_in_page) and then run in Chrome (probe). A kit page's own ground on <body> is left out of the layer on
        purpose, so that one finding of the probe is not a refusal here."""
        kit = self.kit
        pg = self.page()
        pg.set_viewport_size({'width': size[0], 'height': size[1]})
        pg.set_content(doc, wait_until='load')
        pg.evaluate('document.fonts.ready.then(() => true)')
        bad = pg.evaluate(kit.CHECK_JS)
        settled = pg.evaluate('"<!doctype html>" + document.documentElement.outerHTML')
        layout = _body_layout(pg)
        drawn = words_in_page(settled)
        if drawn:
            raise kit.KitError(f'{Path(out).name}: the page draws words or numbers, and a HyperFrames layer carries neither: '
                               + '; '.join(drawn[:5]))
        with tempfile.TemporaryDirectory() as tmp:
            project = Path(tmp) / 'page'
            project.mkdir()
            (project / 'index.html').write_text(wrap(settled, size, seconds, 'transparent', layout), encoding='utf-8')
            try:
                problems = probe_problems(probe(project, seconds, size), body_background=False)
                if problems:
                    raise RuntimeError(' Also: '.join(problems))
                facts = render_layer(project, out, fps, kind, seconds)
            except (RuntimeError, ValueError, OSError) as e:
                raise kit.KitError(f'{Path(out).name}: {e}') from e
        return bad, facts


# ---------------------------------------------------------------- the parity check


def _ssim(a, b):
    r = subprocess.run(['ffmpeg', '-hide_banner', '-i', str(a), '-i', str(b), '-lavfi', '[0:v][1:v]ssim', '-f', 'null', '-'],
                       capture_output=True, text=True)
    m = re.search(r'All:([0-9.]+)', r.stderr)
    return float(m.group(1)) if m else None


def _streams(path):
    r = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'stream=codec_type,codec_name,profile,pix_fmt,width,height,'
                        'r_frame_rate,sample_rate,channels', '-of', 'json', str(path)], capture_output=True, text=True, check=True)
    return json.loads(r.stdout)['streams']


def _frame_hashes(mp4):
    r = subprocess.run(['ffmpeg', '-v', 'error', '-i', str(mp4), '-map', '0:v', '-f', 'framemd5', '-'], capture_output=True, text=True, check=True)
    return [ln.rsplit(',', 1)[-1].strip() for ln in r.stdout.splitlines() if ln and not ln.startswith('#')]


# The two closes kit films, each named by a date that draws it (kit.page_endcard): the statement card every piece dated
# before 26 Nov 2026 was signed with, and the v5 outro card every piece closes on since. `check` films both, because a
# pass on one says nothing about the other: on 26 Dec 2026 the outro matched exactly and the statement card did not.
CHECK_CARDS = (('statement', '2026-11-16'), ('outro', '2026-12-28'))


def check(out_dir, subchannel='follow_the_money', cards=CHECK_CARDS):
    """Film each house close, both shapes, with Playwright and twice with HyperFrames; report and judge parity. The
    whole check passes only when every card and shape passes."""
    sys.path.insert(0, str(HERE))
    import kit  # noqa: PLC0415  run as a command, kit is an ordinary import here
    import brand  # noqa: PLC0415
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    fonts, masthead = brand.font_css(), brand.brand_uri('masthead', full=True)
    hf = HyperFramesDrawer(kit)
    pw = hf._base  # one browser for both backends
    report = {'hyperframes': VERSION, 'node': '.'.join(str(n) for n in node_version() or ()) or None,
              'browser': browser_path(), 'subchannel': subchannel, 'ssim_floor': SSIM_FLOOR, 'cards': {}}
    ok = True
    try:
        for card, date in cards:
            st = kit.style_for(subchannel, date)
            shapes = {}
            report['cards'][card] = {'date': date, 'shapes': shapes}
            for shape in ('16x9', '9x16'):
                size, seconds = kit.FRAME[shape], kit.ENDCARD_SECONDS_BY_SHAPE[shape]
                doc = kit.page_endcard(st, shape, masthead, fonts)
                row = shapes[shape] = {'seconds': seconds}
                t = time.time()
                pw.film(doc, size, out / f'{card}-playwright-{shape}.mp4', seconds)
                row['playwright_s'] = round(time.time() - t, 1)
                hashes = []
                for n in (1, 2):
                    t = time.time()
                    row['problems'] = hf.film(doc, size, out / f'{card}-hyperframes-{shape}-{n}.mp4', seconds)
                    row[f'hyperframes_{n}_s'] = round(time.time() - t, 1)
                    hashes.append(_frame_hashes(out / f'{card}-hyperframes-{shape}-{n}.mp4'))
                row['frames'] = len(hashes[0])
                row['identical_frames'] = sum(a == b for a, b in zip(*hashes))
                row['moving_frames'] = len(set(hashes[0]))  # 1 would mean a still: a match on a still proves nothing
                row['ssim'] = _ssim(out / f'{card}-playwright-{shape}.mp4', out / f'{card}-hyperframes-{shape}-1.mp4')
                row['same_streams'] = _streams(out / f'{card}-playwright-{shape}.mp4') == _streams(out / f'{card}-hyperframes-{shape}-1.mp4')
                row['pass'] = (row['frames'] == round(seconds * 30) and row['identical_frames'] == row['frames']
                               and row['moving_frames'] > 1 and (row['ssim'] or 0) >= SSIM_FLOOR and row['same_streams']
                               and not row['problems'])
                ok = ok and row['pass']
    finally:
        hf.close()
    report['pass'] = ok
    (out / 'report.json').write_text(json.dumps(report, indent=1) + '\n', encoding='utf-8')
    return report


def _option(argv, name, default=None):
    return argv[argv.index(name) + 1] if name in argv and argv.index(name) + 1 < len(argv) else default


def main_layer(argv):
    """`layer PAGE --out FILE [--format prores4444|rgba] [--size WxH] [--seconds S] [--fps 30]`."""
    if len(argv) < 2 or argv[1].startswith('--') or not _option(argv, '--out'):
        print('Name the page and where the layer goes: hyperframes_film.py layer PAGE --out FILE.mov --size 1080x1920 '
              '--seconds 4 [--format prores4444|rgba] [--fps 30]. PAGE is one .html page or a folder with an index.html.',
              file=sys.stderr)
        return 2
    size = _option(argv, '--size')
    seconds = _option(argv, '--seconds')
    try:
        facts = layer(argv[1], _option(argv, '--out'), _option(argv, '--format', 'prores4444'),
                      tuple(int(n) for n in size.lower().split('x')) if size else None,
                      float(seconds) if seconds else None, int(_option(argv, '--fps', '30')))
    except (RuntimeError, ValueError, OSError) as e:
        print(f'The layer was not made: {e}', file=sys.stderr)
        return 1
    print(f"The layer is written: {_option(argv, '--out')} ({facts['format']}, {facts['pix_fmt']}, {facts['width']}x{facts['height']}, "
          f"{facts['frames']} frames, alpha from {facts['alpha_min']} to {facts['alpha_max']} of 255). "
          f"Its receipt is {_option(argv, '--out')}.receipt.json.")
    return 0


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if not argv or argv[0] not in ('check', 'layer'):
        print(__doc__)
        return 2
    if not bin_path():
        print(f'the pinned HyperFrames CLI is not installed: run `{INSTALL}` first', file=sys.stderr)
        return 2
    if not (shutil.which('ffmpeg') and shutil.which('ffprobe')):
        print('ffmpeg and ffprobe are not both on the PATH', file=sys.stderr)
        return 2
    problem = node_problem(node_version())
    if problem:
        print(problem, file=sys.stderr)
        return 2
    if argv[0] == 'layer':
        return main_layer(argv)
    out = _option(argv, '--out', str(REPO / '.cache' / 'hyperframes-check'))
    report = check(out)
    for card, held in report['cards'].items():
        for shape, row in held['shapes'].items():
            print(f"{card} {shape}: {'PASS' if row['pass'] else 'FAIL'}  ssim {row['ssim']} (floor {SSIM_FLOOR})  identical "
                  f"{row['identical_frames']}/{row['frames']}  moving {row['moving_frames']}  same streams {row['same_streams']}"
                  f"  playwright {row['playwright_s']} s  hyperframes {row['hyperframes_1_s']} s"
                  + (f"  problems {row['problems']}" if row['problems'] else ''))
    print(f"report: {Path(out) / 'report.json'}")
    return 0 if report['pass'] else 1


if __name__ == '__main__':
    sys.exit(main())
