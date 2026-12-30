"""ve lab: every drawable motion style and every caption look on one window of one archived take of his, outside any
piece, for one rating sitting; and the same reel as the engine's regression check.

Krish, 4 Nov 2026 (docs/learning/2026-11-04-thursday-killed.md, answer 5): "When we're experimenting, instead of using
proven, approved templates, we need to experiment carefully, as opposed to just producing videos experimentally and
then seeing that they're shit." The bank's 17 motion styles entered untested (learning upgrade-the-edit-style: "new
looks are tried on his own footage before they are used"); `ve styles` shows three on a live piece. The lab shows all
of them, on his real take, before any piece, at the cost of one render each (ghost-editor: a look is proven on real
footage and saved before a reel uses it).

  stage    rebuild the window's media from the pinned take (fetched by scripts/post-pack/recording.py): conform its
           committed EDL, his voice as the stem (no bed), and the brand marks, each checked against config/studio.json
  render   the house look, each caption look and each drawable style on config/ve/lab.json's window, through the one
           render path, into .cache/ve/lab/<engine>/; a caption style from config/caption-themes.json (theme-<name>) only
           when --only names it, so the regression reel never grows by itself
  sample   records one rendered look, filed in his Drive, as the sample Pick a style shows on the board
           (config/ve/style-samples.json; view contract 1.16.0)
  stills   one 540x960 JPEG per drawable style and caption style the lab rendered, all cut at one frame of the window
           (STILL_FRAME), into .cache, with a manifest (Krish, 16 Nov 2026: "hover over the captions, look, and motion
           style and see a templated screenshot of what it might look like. No need for a video, just a still.")
  still    records one still, filed in his Drive, as the picture the board shows on hover (style-samples.json stills;
           a look's still comes from a design-lock key frame or a Codex plate, not the lab)
  reel     one mp4: a title card then each look; and one sheet of sampled frames (also of a looks folder)
  looks    each look of the bank (config/ve/lab.json looks: every staging, the legacy split and window, the canvas, the
           depth captions, the classy finish) as a 5 second mock on each of his takes (looks.takes), compiled whole with
           that take's face track and the subject matte, into .cache/ve/lab/looks/<take>/<id>/ (plan 2026-11-29);
           separate from the regression take
  diff     every look against the last lab render on another engine (velib.styles.difference): the house must not move
  verdict  his words on a look, through creative_direction.style_verdict with context lab: a lab pick makes a style
           liked, never tested (tested still needs his pick on a piece)

It approves nothing and changes no piece.
"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
from datetime import date
from pathlib import Path

from .common import CONFIG, ROOT, ffmpeg, load_json, sha256_file, write_json

LAB = CONFIG / 'lab.json'
STYLE_SAMPLES = CONFIG / 'style-samples.json'
CAPTION_THEMES = ROOT / 'config' / 'caption-themes.json'
THEME_PREFIX = 'theme-'
SAMPLE_PATH = '/api/board/sign-offs?file='   # the engine's Drive file route the board shows a sample from
SAMPLE_DRIVE_ID = re.compile(r'^[A-Za-z0-9_-]{20,80}$')
CACHE = ROOT / '.cache' / 've' / 'lab'
RESULTS = ROOT / 'docs' / 've' / 'lab'
STUDIO = ROOT / 'config' / 'studio.json'
TITLE_S = 1.0
REEL_W, REEL_H = 540, 960
TITLE_PX = 40
STILL_LAYERS = ('treatment', 'motion', 'captions')   # the board's three pickers: look, motion style, captions
STILL_W, STILL_H = 540, 960   # the 9:16 frame at the lab's scale (0.5 of 1080x1920)
STILL_SLACK = 8               # px a recorded still may differ from 540x960 either way (a plate cropped to 9:16)
STILL_QUALITY = 3             # ffmpeg -q:v for the JPEG: 2 is the best, 31 the worst
# The one frame every still is cut at, on the pinned short cut's own clock (config/ve/lab.json: window 315 to 555), so
# every still shows the same moment and differs only by its style. It was chosen on the take the lab was pinned to until
# Krish retired it on 18 Nov 2026 (retired_takes): a moment where every caption style has finished its entrance, the
# proof beat is mid-way and every motion style's device is on screen and settled. A new take or window needs a new
# frame chosen the same way, from its own beats: still_frame refuses one outside the window.
STILL_FRAME = 445
STILLS_MANIFEST = 'stills.json'
LOOKS_SCHEMA = 've-lab-looks/2'
LOOK_KINDS = ('spec', 'beat_layout')
SAMPLE_LAYERS = ('motion', 'captions', 'staging', 'finish')   # staging and finish are never on the board (_style.ts)


def config(path: Path = LAB) -> dict:
    return load_json(path)


RENDER_SCRIPT = ROOT / 'apps' / 'renderer' / 'scripts' / 've-render.mjs'


def engine_id() -> str:
    """The engine the lab renders with: the frozen engine paths and the render script that encodes the picture
    (its colour and encoder settings are not in the freeze list, and a change there moves every look)."""
    import hashlib  # noqa: PLC0415
    from . import guards  # noqa: PLC0415
    return hashlib.sha256(f'{guards.engine_sha()} {sha256_file(RENDER_SCRIPT)}'.encode()).hexdigest()[:12]


def brand_marks(theme_id: str | None = None) -> list[dict]:
    """The marks of the theme the engine renders with (config/studio.json default_brand_theme, or theme_id) as studio
    pins them: source path and sha256. Only that theme's: the v5 marks are SVGs committed under
    assets/brand/makeyourmindup/v5/, so the retired themes' PNGs, kept outside the repository, never block the lab."""
    studio = load_json(STUDIO)
    theme_id = theme_id or studio['default_brand_theme']
    theme = next((t for t in studio['brand_themes'] if t.get('theme_id') == theme_id), None)
    if theme is None:
        raise ValueError(f'no brand theme {theme_id!r} in config/studio.json')
    found = []

    def walk(node):
        if isinstance(node, dict):
            if isinstance(node.get('source_path'), str) and isinstance(node.get('sha256'), str) and 'brand' in node['source_path']:
                found.append({'source_path': node['source_path'], 'sha256': node['sha256']})
            for value in node.values():
                walk(value)
        elif isinstance(node, list):
            for value in node:
                walk(value)
    walk(theme)
    return found


def retired_take(cfg: dict, pin: str = 'take') -> dict | None:
    """The record of a retirement when the pinned take is one Krish had deleted for good (config/ve/lab.json
    retired_takes). pin 'take' is the regression take; 'looks' the looks block's own take."""
    pinned = look_takes(cfg.get('looks') or {}) if pin == 'looks' else [cfg.get('take') or {}]
    shas = {t.get('sha256') for t in pinned if t.get('sha256')}
    return next((r for r in cfg.get('retired_takes') or [] if r.get('sha256') in shas), None)


def refuse_retired(cfg: dict | None = None, manifest: dict | None = None, pin: str = 'take') -> None:
    """Nothing is staged, rendered, stilled, reeled, sheeted or compared from a take Krish retired (retired_takes): not
    from the pinned take, and not from a render already on disk whose manifest names one. A looks render (its manifest's
    schema) is checked against the looks pin, so the retired regression take never blocks it."""
    cfg = config() if cfg is None else cfg
    if manifest and manifest.get('schema') == LOOKS_SCHEMA:
        pin = 'looks'
    gone = retired_take(cfg, pin)
    if gone is None and manifest:
        shas = {manifest.get('take_sha256')} | {t.get('sha256') for t in manifest.get('takes') or []}
        gone = next((r for r in cfg.get('retired_takes') or [] if r.get('sha256') in shas - {None}), None)
    if gone:
        raise ValueError(f'the lab will not work from {gone["name"]}, which Krish retired on {gone["on"]} ({gone["words"]!r}): '
                         'pin a new take in config/ve/lab.json and render again. ' + gone.get('next', ''))


def stage(cfg: dict, take: Path, brand_dir: Path, out: Path) -> Path:
    """The window's media, rebuilt where the props expect it: the conformed picture and his voice from the pinned take
    (its committed EDL), and the brand marks. Returns the assets folder."""
    from . import conform  # noqa: PLC0415
    refuse_retired(cfg)
    take, brand_dir, out = Path(take), Path(brand_dir), Path(out)
    if sha256_file(take) != cfg['take']['sha256']:
        raise ValueError(f'{take} is not the pinned take ({cfg["take"]["name"]}): fetch it with scripts/post-pack/recording.py')
    piece = ROOT / cfg['piece_dir']
    edl = load_json(piece / f'edl.{cfg["cut"]}.json')
    records = conform.records_for(edl, piece)
    for record in records.values():
        record['media'] = {**record['media'], 'path': str(take.resolve())}
    assets = out / 'assets'
    assets.mkdir(parents=True, exist_ok=True)
    made = conform.render(edl, records, assets)
    stem = assets / f'audio.{cfg["cut"]}.wav'
    shutil.copyfile(made['dialogue'], stem)   # his voice only: the lab judges pictures, and no bed is invented here
    for mark in brand_marks():
        name = Path(mark['source_path']).name
        source = brand_dir / name
        if not source.is_file() or sha256_file(source) != mark['sha256']:
            raise ValueError(f'{source} is missing or is not the pinned {name} (config/studio.json)')
        target = assets / mark['source_path']
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, target)
    return assets


def window_props(cfg: dict, assets: Path) -> dict:
    """The piece's compiled props, its media pointed at the staged assets, cut to the lab window."""
    from . import proof  # noqa: PLC0415
    text = (ROOT / cfg['piece_dir'] / f'props.{cfg["cut"]}.json').read_text(encoding='utf-8')
    # Forward slashes: a Windows path's backslashes would be JSON escapes inside the props text.
    text = text.replace(cfg['assets_prefix'], Path(assets).resolve().as_posix())
    start, end = cfg['window']
    return proof.window_props(json.loads(text), start, end)


def caption_themes() -> list[str]:
    """The caption styles a piece picks (config/caption-themes.json, props captionTheme), in its order."""
    return [k for k in load_json(CAPTION_THEMES) if not k.startswith('_')]


def looks(cfg: dict, only: list[str] | None = None) -> list[dict]:
    """The house look, each caption look the renderer draws (props captionStyle), and each drawable motion style; and
    each caption style --only names as theme-<name> (props captionTheme), drawn only when asked for."""
    from .compile import MOTION_PROFILES  # noqa: PLC0415
    out = [{'id': 'house', 'kind': 'house', 'title': 'House look'}]
    out += [{'id': f'captions-{c}', 'kind': 'captions', 'caption': c, 'title': f'Captions: {c}'} for c in cfg['caption_looks']]
    themes = caption_themes()
    out += [{'id': f'{THEME_PREFIX}{t}', 'kind': 'caption_theme', 'theme': t, 'title': f'Caption style: {t}'}
            for t in themes if only and f'{THEME_PREFIX}{t}' in only]
    sys.path.insert(0, str(ROOT / 'scripts' / 'post-pack'))
    import creative_direction  # noqa: PLC0415
    bank = creative_direction.motion_modules()
    for module in sorted(load_json(MOTION_PROFILES)['profiles']):
        if module in bank:
            out.append({'id': module, 'kind': 'style', 'module': module,
                        'title': f"{bank[module].get('name', module)} ({bank[module].get('krish_verdict', 'untested')})"})
    return out


def props_for(look: dict, window: dict, spec: dict) -> dict:
    from .compile import motion_props  # noqa: PLC0415
    props = {k: v for k, v in window.items() if k != 'motion'}
    if look['kind'] == 'captions':
        props['captionStyle'] = look['caption']
    if look['kind'] == 'caption_theme':
        props['captionTheme'] = look['theme']
    if look['kind'] == 'style':
        trial = json.loads(json.dumps(spec))
        trial.setdefault('style', {})['motion'] = {'module': look['module'], 'reason': 'the lab'}
        props['motion'] = motion_props(trial)
        if (props['motion'].get('profile') or {}).get('speechOnly'):
            # Audition the pinned take itself, with its real word timings and no graphics from the old cut.
            if props['aspect'] != '9:16' or not props.get('segments') or not props.get('captions'):
                raise ValueError('speech-only needs a vertical take with timed captions')
            for key in ('ingredients', 'impact', 'titleMoment', 'title', 'captionStyle'):
                props.pop(key, None)
            props.update(look='news-bill', captionTheme='news-bill-quiet', captionPlacement='chin',
                         bodyLogo=False, layout={'mode': 'anchor', 'grammar': True}, objects=[], events=[],
                         beats=[{'id': 'speech', 'role': 'hook', 'layout': 'P1', 'shot': 'anchor', 'uses': [],
                                 'plate': {'source': 'take'}, 'fromFrame': 0, 'toFrame': props['durationFrames'],
                                 'transitionOut': 'cut', 'sectionBeat': True}])
    return props


def render(cfg: dict, assets: Path, render_fn, out: Path | None = None, only: list[str] | None = None) -> dict:
    """Render every look on the window; write manifest.json beside the clips; return it."""
    refuse_retired(cfg)
    engine = engine_id()
    out = Path(out or CACHE / engine)
    out.mkdir(parents=True, exist_ok=True)
    spec = load_json(ROOT / cfg['piece_dir'] / 'spec.json')
    window = window_props(cfg, assets)
    rows = []
    for look in looks(cfg, only):
        if only and look['id'] not in only:
            continue
        props = props_for(look, window, spec)
        if look['kind'] == 'house':
            look = {**look, 'title': f"House look (captions: {props.get('captionStyle') or 'house'})"}
        props_path = write_json(out / f'props.{look["id"]}.json', props)
        clip = out / f'{look["id"]}.mp4'
        render_fn(props_path, clip)
        if not clip.is_file() or clip.stat().st_size == 0:
            raise ValueError(f'the lab render wrote nothing for {look["id"]}')
        row = {**look, 'file': clip.name, 'sha256': sha256_file(clip)}
        twin = next((r for r in rows if r['sha256'] == row['sha256']), None)
        if twin:
            row['same_as'] = twin['id']   # the same picture as an earlier look: kept for the diff, shown once
        rows.append(row)
    fps = window.get('fps', 30)
    manifest = {'schema': 've-lab/1', 'engine': engine, 'take_sha256': cfg['take']['sha256'], 'cut': cfg['cut'],
                'window': cfg['window'], 'seconds': round((cfg['window'][1] - cfg['window'][0]) / fps, 3),
                'scale': cfg['scale'], 'looks': rows}
    write_json(out / 'manifest.json', manifest)
    return manifest


def shown_looks(manifest: dict) -> list[dict]:
    """The looks the reel and sheet show, each picture once, numbered in the order shown so he can answer by number. A
    looks render on several takes labels each look with its take and framing."""
    shown = [look for look in manifest['looks'] if not look.get('same_as')]
    return [{**look, 'label': f"{n}. {look['title']}" + (f", {look['take']} ({look['framing']} framing)" if look.get('take') else '')}
            for n, look in enumerate(shown, 1)]


def take_card(manifest: dict, take_id: str) -> str:
    """The section card before a take's looks in the reel: the take, its framing and how many looks it refused."""
    section = next((t for t in manifest.get('takes') or [] if t['id'] == take_id), {'id': take_id})
    text = f"Take {take_id}: {section.get('framing', 'wide')} framing"
    if section.get('refused'):
        text += f", {section['refused']} look(s) refused on it (manifest.json says why)"
    return text


def _title(text: str, path: Path) -> Path:
    from PIL import Image, ImageDraw, ImageFont  # noqa: PLC0415
    image = Image.new('RGB', (REEL_W, REEL_H), (16, 18, 20))
    draw = ImageDraw.Draw(image)
    font = ImageFont.load_default(size=TITLE_PX)   # Pillow's own face: no font file to find on any machine
    lines, line = [], ''
    for word in text.split():
        trial = f'{line} {word}'.strip()
        if line and draw.textlength(trial, font=font) > REEL_W - 80:
            lines.append(line)
            line = word
        else:
            line = trial
    lines.append(line)
    step = round(TITLE_PX * 1.3)
    for k, part in enumerate(lines):
        draw.text((40, REEL_H // 2 - step * len(lines) // 2 + step * k), part, font=font, fill=(240, 240, 240))
    image.save(path)
    return path


def reel(out: Path) -> Path:
    """One mp4 of every look, each after a one-second title card, all at the same size, rate and sound format."""
    out = Path(out)
    manifest = load_json(out / 'manifest.json')
    refuse_retired(manifest=manifest)
    parts, segments = [], []   # each segment: (video input, audio input)
    shown = shown_looks(manifest)
    previous_take = None

    def add_card(text: str, name: str) -> None:
        card = _title(text, out / f'title.{name}.png')
        parts.extend(['-loop', '1', '-t', f'{TITLE_S}', '-i', str(card), '-f', 'lavfi', '-t', f'{TITLE_S}', '-i',
                      'anullsrc=r=48000:cl=stereo'])
        n = len(parts_inputs)
        parts_inputs.extend(['card', 'silence'])
        segments.append((n, n + 1))
    parts_inputs: list[str] = []
    for look in shown:
        if look.get('take') and look['take'] != previous_take:
            add_card(take_card(manifest, look['take']), f'take-{look["take"]}')
            previous_take = look['take']
        add_card(look['label'], (f'{look["take"]}.' if look.get('take') else '') + look['id'])
        parts.extend(['-i', str(out / look['file'])])
        parts_inputs.append('clip')
        segments.append((len(parts_inputs) - 1, len(parts_inputs) - 1))
    graph, n = [], len(segments)
    scale = f'scale={REEL_W}:{REEL_H}:force_original_aspect_ratio=decrease,pad={REEL_W}:{REEL_H}:(ow-iw)/2:(oh-ih)/2,fps=30,format=yuv420p,setsar=1'
    for k, (v, a) in enumerate(segments):
        graph.append(f'[{v}:v]{scale}[v{k}]')
        graph.append(f'[{a}:a]aformat=sample_rates=48000:channel_layouts=stereo[a{k}]')
    graph.append(''.join(f'[v{k}][a{k}]' for k in range(n)) + f'concat=n={n}:v=1:a=1[v][a]')
    target = out / 'lab-reel.mp4'
    subprocess.run([ffmpeg(), '-nostdin', '-v', 'error', '-y', *parts, '-filter_complex', ';'.join(graph), '-map', '[v]',
                    '-map', '[a]', '-c:v', 'libx264', '-crf', '20', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k',
                    '-movflags', '+faststart', str(target)], check=True, capture_output=True)
    return target


def sheet(out: Path, frames: int = 6, width: int = 160) -> Path:
    """One row per look: frames sampled across its clip, labelled."""
    from io import BytesIO  # noqa: PLC0415
    from PIL import Image, ImageDraw  # noqa: PLC0415
    out = Path(out)
    manifest = load_json(out / 'manifest.json')
    refuse_retired(manifest=manifest)
    rows = []
    for look in shown_looks(manifest):
        grabbed = []
        for k in range(frames):
            at = manifest['seconds'] * (k + 0.5) / frames
            raw = subprocess.run([ffmpeg(), '-v', 'error', '-ss', f'{at:.3f}', '-i', str(out / look['file']), '-frames:v', '1',
                                  '-vf', f'scale={width}:-2', '-f', 'image2pipe', '-vcodec', 'png', '-'],
                                 capture_output=True, check=True).stdout
            grabbed.append(Image.open(BytesIO(raw)).convert('RGB'))
        rows.append((look['label'], grabbed))
    tile_h = rows[0][1][0].height
    image = Image.new('RGB', (width * frames, (tile_h + 18) * len(rows)), (24, 24, 24))
    draw = ImageDraw.Draw(image)
    for r, (title, grabbed) in enumerate(rows):
        top = r * (tile_h + 18)
        draw.text((4, top + 2), title, fill=(235, 235, 235))
        for c, frame in enumerate(grabbed):
            image.paste(frame, (c * width, top + 18))
    target = out / 'lab-sheet.jpg'
    image.save(target, quality=85)
    return target


def diff(out: Path, previous: Path, sample=None, moved_at: float | None = None, regions=None) -> dict:
    """Every look against the same look on the last lab render: mean absolute difference of sampled grey frames
    (velib.styles). The house look moving is the regression; a style moving is listed for his eye.

    A changed look also carries `regions`, the worst-region score of velib.regress: the picture cut into a grid and
    each cell scored on its own, so one wrong element is caught where the mean hides it. `house_region_moved` says the
    house look missed those thresholds (config/ve/lab.json regression); it is a warning until regression.enforce."""
    from . import regress, styles  # noqa: PLC0415
    out, previous = Path(out), Path(previous)
    now, before = load_json(out / 'manifest.json'), load_json(previous / 'manifest.json')
    refuse_retired(manifest=now)
    refuse_retired(manifest=before)
    moved_at = config()['house_moves_at'] if moved_at is None else moved_at
    rules = regress.settings()
    sample = sample or (lambda clip: styles.sample_frames(clip, now['seconds']))
    old = {look['id']: look for look in before['looks']}
    rows = []
    for look in now['looks']:
        if look['id'] not in old:
            rows.append({'id': look['id'], 'status': 'new'})
            continue
        same = look['sha256'] == old[look['id']]['sha256']
        score = 0.0 if same else styles.difference(sample(out / look['file']), sample(previous / old[look['id']]['file']))
        row = {'id': look['id'], 'status': 'same' if same else 'changed', 'difference': round(score, 3)}
        if not same:
            try:
                row['regions'] = (regions or (lambda a, b: regress.compare(a, b, rules)))(out / look['file'],
                                                                                         previous / old[look['id']]['file'])
            except (OSError, ValueError, KeyError, subprocess.CalledProcessError) as error:
                row['regions'] = {'status': 'not_run', 'reason': str(error)[:200]}
        rows.append(row)
    house = next((r for r in rows if r['id'] == 'house'), None)
    report = {'schema': 've-lab-diff/1', 'engine': now['engine'], 'against': before['engine'], 'looks': rows,
              'house_moved': bool(house and house.get('difference', 0) > moved_at), 'moved_at': moved_at,
              'house_region_moved': bool(house and (house.get('regions') or {}).get('pass') is False),
              'regression_enforced': bool(rules.get('enforce'))}
    return report


def as_shot(out: Path) -> dict:
    """Each shown look's picture.as_shot reading on his take (advisory): does a look treat his room?"""
    from . import qc, qc_as_shot  # noqa: PLC0415
    out = Path(out)
    rows = {}
    for look in shown_looks(load_json(out / 'manifest.json')):
        inputs = qc.inputs_from_props(load_json(out / f'props.{look["id"]}.json'))
        if not inputs.get('plate_video'):
            continue
        row = qc_as_shot.as_shot(str(out / look['file']), inputs['plate_video'], inputs['beats'], 30,
                                 inputs['plate_offset'], inputs['pages'])
        worst = {axis: max([beat[axis] for beat in row['value'].values()], default=0.0) for axis in 'Lab'}
        rows[look['id']] = {'worst': worst, 'moved': row['moved']}
    return rows


def record(manifest: dict, report: dict | None = None, today: str | None = None, shot: dict | None = None) -> Path:
    """docs/ve/lab/<date>.json: what was rendered (hashes, never media), how it compares with the last render, and
    whether any look moved his room off the take as shot."""
    RESULTS.mkdir(parents=True, exist_ok=True)
    return write_json(RESULTS / f'{today or date.today().isoformat()}.json',
                      {'manifest': manifest, 'diff': report, 'as_shot': shot})


def record_sample(layer: str, style_id: str, drive_id: str, clip: Path | None = None, path: Path = STYLE_SAMPLES) -> dict:
    """One rendered look, filed in his Drive, recorded in config/ve/style-samples.json: its value the engine's same-site
    Drive file route (/api/board/sign-offs?file=<drive id>), its Drive id in the drive map, its waiting note gone.

    motion and captions are the layers Pick a style shows on the board, and a cut of his recordings is never an example
    there (Krish, 2026-11-16), so they are refused. staging (<staging>@<aspect>, config/ve/shot-grammar.json) and finish
    (config/ve/treatments.json) are the looks catalogue's own (ve looks), which the board does not read: one is recorded
    only with --clip, the looks render of an item whose sample it is (its manifest one folder up). It writes only
    config/ve/style-samples.json; filing in Drive is the session's (docs/DRIVE.md)."""
    if layer not in SAMPLE_LAYERS:
        raise ValueError(f'the layer is {", ".join(SAMPLE_LAYERS[:-1])} or {SAMPLE_LAYERS[-1]}')
    if not SAMPLE_DRIVE_ID.match(str(drive_id or '')):
        raise ValueError(f'"{drive_id}" is not a Drive file id (the id in drive.google.com/file/d/<id>/view)')
    if layer == 'motion' and style_id not in {look['id'] for look in looks(config()) if look['kind'] == 'style'}:
        raise ValueError(f'{style_id} is not a motion style the lab draws')
    if layer == 'captions' and style_id not in caption_themes():
        raise ValueError(f'{style_id} is not a caption style (config/caption-themes.json)')
    if layer in ('motion', 'captions'):
        # Every lab render is a cut of his take, and a cut of his recordings is never an example on the board
        # (Krish, 2026-11-16: "Please don't tell me this is going on the board as an example or a gold standard template").
        # The board shows the StyleStill cover art (a shop window of each style at its best); a sample waits for its own.
        raise ValueError('a style sample is a render of his take, and a cut of his recordings is never an example on the '
                         'board; the board shows the StyleStill cover art\'s stills (ve lab still) instead')
    if layer == 'staging' and style_id not in staging_ids():
        raise ValueError(f'{style_id} is not a staging and aspect the shot grammar draws (config/ve/shot-grammar.json)')
    if layer == 'finish' and style_id not in finish_ids():
        raise ValueError(f'{style_id} is not a built finish (config/ve/treatments.json)')
    if clip is None:
        raise ValueError(f'a {layer} sample is recorded with --clip, its ve lab looks render, so it is checked')
    clip = Path(clip)
    beside = clip.parent.parent / 'manifest.json'
    manifest = load_json(beside) if beside.is_file() else {}
    row = next((look for look in manifest.get('looks') or []
                if look.get('sample') == {'layer': layer, 'id': style_id} and look.get('file') == clip.relative_to(beside.parent).as_posix()), None) \
        if manifest.get('schema') == LOOKS_SCHEMA and clip.is_relative_to(beside.parent) else None
    if not row or sha256_file(clip) != row.get('sha256'):
        raise ValueError(f'{clip} is not a ve lab looks render of the {layer} {style_id} (its manifest one folder up names another file or none)')
    refuse_retired(manifest=manifest)
    doc = load_json(path)
    doc.setdefault(layer, {})[style_id] = f'{SAMPLE_PATH}{drive_id}'
    doc.setdefault('drive', {}).setdefault(layer, {})[style_id] = drive_id
    (doc.get('waiting') or {}).get(layer, {}).pop(style_id, None)
    write_json(path, doc)
    return doc


def still_frame(cfg: dict) -> int:
    """The frame of the window's clip every still is cut at: STILL_FRAME on the take's own clock, less the window's
    start (the lab's clip begins at the window's first frame)."""
    start, end = cfg['window']
    if not start <= STILL_FRAME < end:
        raise ValueError(f'the still frame {STILL_FRAME} is outside the lab window {start} to {end}: choose another '
                         '(velib/lab.py STILL_FRAME)')
    return STILL_FRAME - start


def still_target(look: dict) -> tuple[str, str] | None:
    """(layer, id) a lab look's still is recorded under: a drawable style by its motion id, a caption style
    (theme-<id>) by its caption id. The house look and the caption builds have none."""
    if look.get('kind') == 'style':
        return 'motion', look['module']
    if look.get('kind') == 'caption_theme':
        return 'captions', look['theme']
    return None


def stills_dir(out: Path) -> Path:
    """Where the stills of a lab folder go: <out>/stills, under .cache when it is inside the repository, never in it."""
    folder = (Path(out) / 'stills').resolve()
    root = ROOT.resolve()
    if folder.is_relative_to(root) and not folder.is_relative_to(root / '.cache'):
        raise ValueError(f'{folder}: stills go under .cache, never in the repository (no media is committed)')
    return folder


def jpeg_size(path: Path) -> tuple[int, int] | None:
    """(width, height) of a JPEG from its header (quick-edit/archive.image_size, no image library), or None when the
    file is not a JPEG."""
    sys.path.insert(0, str(ROOT / 'scripts' / 'quick-edit'))
    import archive  # noqa: PLC0415
    try:
        with open(path, 'rb') as f:
            if f.read(2) != b'\xff\xd8':
                return None
    except OSError:
        return None
    return archive.image_size(path)


def grab(clip: Path, frame: int, target: Path) -> Path:
    """One frame of a clip, chosen by its number (never by a timestamp), as a 540x960 JPEG."""
    target = Path(target)
    target.unlink(missing_ok=True)
    pad = f'scale={STILL_W}:{STILL_H}:force_original_aspect_ratio=decrease,pad={STILL_W}:{STILL_H}:(ow-iw)/2:(oh-ih)/2,setsar=1'
    done = subprocess.run([ffmpeg(), '-nostdin', '-v', 'error', '-y', '-i', str(clip), '-vf', f'select=eq(n\\,{frame}),{pad}',
                           '-frames:v', '1', '-q:v', str(STILL_QUALITY), str(target)], capture_output=True, text=True, errors='replace')
    if done.returncode or not target.is_file() or target.stat().st_size == 0:
        target.unlink(missing_ok=True)
        raise ValueError(f'{clip} gave no frame {frame}' + (f': {done.stderr.strip()[-300:]}' if done.stderr.strip() else ''))
    return target


def stills(out: Path, only: list[str] | None = None, cfg: dict | None = None, grab_fn=grab) -> dict:
    """One still per drawable style and caption style the lab rendered in out, every one cut at the same frame
    (STILL_FRAME), as <out>/stills/<layer>-<id>.jpg, with stills.json beside them; returns that manifest. --only
    narrows it to the looks it names. Nothing is filed or recorded: that is ve lab still, after he has seen them."""
    cfg = cfg or config()
    out = Path(out)
    if not (out / 'manifest.json').is_file():
        raise ValueError(f'no lab render in {out}: run ve lab render first, or pass --take and --brand-dir')
    manifest = load_json(out / 'manifest.json')
    refuse_retired(cfg, manifest)
    if (manifest.get('take_sha256'), manifest.get('cut'), manifest.get('window')) != (cfg['take']['sha256'], cfg['cut'], cfg['window']):
        raise ValueError(f'{out} is not a render of the pinned take\'s window (config/ve/lab.json): the still frame is chosen for it')
    frame = still_frame(cfg)
    rendered = {look['id'] for look in manifest['looks']}
    missing = [look_id for look_id in only or [] if look_id not in rendered]
    if missing:
        raise ValueError(f'{out} has no render of {", ".join(missing)}: render it first (ve lab render --only)')
    folder = stills_dir(out)
    folder.mkdir(parents=True, exist_ok=True)
    rows = []
    for look in manifest['looks']:
        target = still_target(look)
        if not target or (only and look['id'] not in only):
            continue
        layer, still_id = target
        clip = out / look['file']
        if sha256_file(clip) != look.get('sha256'):
            raise ValueError(f'{clip} is not the render its manifest names')
        jpg = grab_fn(clip, frame, folder / f'{layer}-{still_id}.jpg')
        size = jpeg_size(jpg)
        if size != (STILL_W, STILL_H):
            raise ValueError(f'{jpg} is {size or "not a JPEG"}, not {STILL_W}x{STILL_H}')
        rows.append({'id': still_id, 'layer': layer, 'path': Path(jpg).as_posix(), 'sha256': sha256_file(jpg),
                     'width': size[0], 'height': size[1], 'look': look['id'], 'clip_sha256': look['sha256']})
    if not rows:
        raise ValueError(f'no drawable style or caption style rendered in {out} to cut a still from')
    doc = {'schema': 've-lab-stills/1', 'source': 'take', 'engine': manifest['engine'], 'take_sha256': manifest['take_sha256'],
           'cut': manifest['cut'], 'window': manifest['window'], 'frame': STILL_FRAME, 'clip_frame': frame, 'stills': rows}
    write_json(folder / STILLS_MANIFEST, doc)
    return doc


COVER_CARD = 've-style-still-template-2'


def cover_ids(cfg: dict | None = None) -> list[dict]:
    """Every cover the board's pickers can show: each look, each motion style the lab draws, each caption style."""
    cfg = cfg or config()
    motion = [look['id'] for look in looks(cfg) if look['kind'] == 'style']
    return ([{'layer': 'treatment', 'id': t} for t in treatments()] + [{'layer': 'motion', 'id': m} for m in motion]
            + [{'layer': 'captions', 'id': c} for c in caption_themes()])


def render_covers(folder: Path, ids: list[dict]) -> None:
    """The StyleStill cover art through apps/renderer/scripts/ve-covers.mjs, one JPEG per id in folder."""
    folder.mkdir(parents=True, exist_ok=True)
    listing = folder / 'ids.json'
    write_json(listing, ids)
    subprocess.run(['node', str(ROOT / 'apps/renderer/scripts/ve-covers.mjs'), str(folder), str(listing)], cwd=ROOT, check=True)


def covers(out: Path, only: list[str] | None = None, render_fn=render_covers) -> dict:
    """The cover art of every look, motion style and caption style (Krish, 2026-11-16: "I should be showing shop window
    examples of how that element looks"), drawn by the StyleStill composition (card ve-style-still-template-2), never a
    frame of a take: <out>/stills/<layer>-<id>.jpeg with stills.json beside them, source template, which ve lab still
    checks before a cover is recorded for the board. A cover the composition cannot draw is left out and said. Nothing
    is filed or recorded here: he sees them first."""
    folder = stills_dir(out)
    folder.mkdir(parents=True, exist_ok=True)
    ids = [i for i in cover_ids() if not only or i['id'] in only]
    render_fn(folder, ids)
    rows, missing = [], []
    for i in ids:
        jpg = folder / f"{i['layer']}-{i['id']}.jpeg"
        size = jpeg_size(jpg) if jpg.is_file() else None
        if size is None:
            missing.append(f"{i['layer']} {i['id']}")
            continue
        if abs(size[0] - STILL_W) > STILL_SLACK or abs(size[1] - STILL_H) > STILL_SLACK:
            raise ValueError(f'{jpg} is {size[0]}x{size[1]}, not {STILL_W}x{STILL_H}')
        rows.append({'id': i['id'], 'layer': i['layer'], 'path': jpg.as_posix(), 'sha256': sha256_file(jpg), 'width': size[0], 'height': size[1]})
    if not rows:
        raise ValueError('the StyleStill composition drew no cover: is its card built and merged?')
    doc = {'schema': 've-lab-stills/1', 'source': 'template', 'card': COVER_CARD, 'stills': rows, 'missing': missing}
    write_json(folder / STILLS_MANIFEST, doc)
    return doc


def treatments() -> list[str]:
    """The looks the board's Look picker offers (config/style-references.json formats.production), in its order."""
    sys.path.insert(0, str(ROOT / 'scripts' / 'post-pack'))
    import creative_direction  # noqa: PLC0415
    return list(creative_direction.bank()[2])


def _creago_module(style_id: str) -> dict | None:
    """The bank entry of a Creago motion style (renderer creago), or None."""
    sys.path.insert(0, str(ROOT / 'scripts' / 'post-pack'))
    import creative_direction  # noqa: PLC0415
    module = creative_direction.motion_modules().get(style_id) or {}
    return module if module.get('renderer') == creative_direction.CREAGO else None


def record_still(layer: str, still_id: str, drive_id: str, file: Path | None = None, path: Path = STYLE_SAMPLES) -> dict:
    """One still, filed in his Drive, recorded as the picture the board shows when he hovers a look, a motion style or
    a caption style: its value the same Drive file route as a sample (/api/board/sign-offs?file=<drive id>), its Drive id
    in stills_drive, by layer. A motion still is a drawable style's (never one whose device is not built); a caption
    still is a caption style's; a look's (treatment) too. Every one is the StyleStill cover art, a shop window of the style at
    its best, never a frame of a take (Krish, 2026-11-16): a still beside a take's stills.json is refused.
    With file, it must be a JPEG of about 540x960 and, for motion and captions, the lab's still of that style (stills.json
    beside it). It writes only config/ve/style-samples.json; filing in Drive is the session's (docs/DRIVE.md)."""
    if layer not in STILL_LAYERS:
        raise ValueError(f'the layer is {", ".join(STILL_LAYERS[:-1])} or {STILL_LAYERS[-1]}')
    if not SAMPLE_DRIVE_ID.match(str(drive_id or '')):
        raise ValueError(f'"{drive_id}" is not a Drive file id (the id in drive.google.com/file/d/<id>/view)')
    if layer == 'treatment' and still_id not in treatments():
        raise ValueError(f'{still_id} is not a look (config/style-references.json formats.production)')
    creago = layer == 'motion' and _creago_module(still_id)
    if creago and 'needs_host' in (creago.get('ve_route') or []):
        raise ValueError(f'{still_id} is drawn by Creago on its home computer, which is not set yet (ve_route needs_host): '
                         'it has no still')
    if layer == 'motion' and not creago and still_id not in {look['id'] for look in looks(config()) if look['kind'] == 'style'}:
        sys.path.insert(0, str(ROOT / 'scripts' / 'post-pack'))
        import creative_direction  # noqa: PLC0415
        module = creative_direction.motion_modules().get(still_id) or {}
        if 'needs_device' in (module.get('ve_route') or []):
            raise ValueError(f'{still_id} needs a device the lab cannot draw yet (ve_route needs_device): it has no still')
        raise ValueError(f'{still_id} is not a motion style the lab draws')
    if layer == 'captions' and still_id not in caption_themes():
        raise ValueError(f'{still_id} is not a caption style (config/caption-themes.json)')
    # A motion or caption still is always the lab's own frame, checked against stills.json: never recorded blind.
    if file is None and layer in ('motion', 'captions'):
        raise ValueError(f'a {layer} still is recorded with --file, the lab\'s still of it (ve lab stills), so it is checked')
    if file is not None:
        file = Path(file)
        size = jpeg_size(file)
        if size is None:
            raise ValueError(f'{file} is not a JPEG')
        if abs(size[0] - STILL_W) > STILL_SLACK or abs(size[1] - STILL_H) > STILL_SLACK:
            raise ValueError(f'{file} is {size[0]}x{size[1]}, not a {STILL_W}x{STILL_H} still')
        beside = file.parent / STILLS_MANIFEST
        made = load_json(beside) if beside.is_file() else {}
        # A board still is the StyleStill cover art, never a frame of a take: the first stills were frames
        # of his Thu 5 Nov take, which he hates (Krish, 2026-11-16: "Please don't tell me this is going on the board as
        # an example or a gold standard template that we could use in future projects").
        if made.get('take_sha256') or made.get('source') == 'take':
            raise ValueError(f'{file} is a frame of a take; a board still is the StyleStill cover art '
                             '(card ve-style-still-template-1), never a frame of his recordings')
        if creago:
            # A Creago style's still is cut from Creago's own render of it on its home computer (creago_bank.py still),
            # never a frame of his recordings.
            rows = (made.get('stills') or []) if made.get('source') == 'creago' else []
            row = next((r for r in rows if r.get('layer') == 'motion' and r.get('id') == still_id
                        and r.get('creago_id') == creago.get('creago_id')), None)
            if not row or Path(str(row.get('path'))).name != file.name or sha256_file(file) != row.get('sha256'):
                raise ValueError(f'{file} is not the Creago still of {still_id} ({STILLS_MANIFEST} beside it, source creago, '
                                 'from python scripts/ve/creago_bank.py still)')
        elif layer in ('motion', 'captions'):
            rows = (made.get('stills') or []) if made.get('source') == 'template' else []
            row = next((r for r in rows if r.get('layer') == layer and r.get('id') == still_id), None)
            if not row or Path(str(row.get('path'))).name != file.name or sha256_file(file) != row.get('sha256'):
                raise ValueError(f'{file} is not the StyleStill cover art\'s still of {layer} {still_id} ({STILLS_MANIFEST} beside it, '
                                 'source template, names another file or none)')
    doc = load_json(path)
    doc.setdefault('stills', {}).setdefault(layer, {})[still_id] = f'{SAMPLE_PATH}{drive_id}'
    doc.setdefault('stills_drive', {}).setdefault(layer, {})[still_id] = drive_id
    write_json(path, doc)
    return doc


def verdict(module: str, said: str, on: str, choice: str, path: Path | None = None) -> dict:
    """His words on a style he saw in the lab, through the one verdict writer (creative_direction.style_verdict)."""
    sys.path.insert(0, str(ROOT / 'scripts' / 'post-pack'))
    import creative_direction  # noqa: PLC0415
    path = Path(path or creative_direction.STYLES)
    text = path.read_text(encoding='utf-8')
    out = creative_direction.style_verdict(json.loads(text), module, choice, said, on, context='lab')
    path.write_text(creative_direction.replace_module_text(text, out, module), encoding='utf-8')
    return next(m for m in out['bank'] if m.get('id') == module)


# ------------------------------------------------------------------------------------------- the looks (29 Nov 2026)
# Krish, 29 Nov 2026, asked for every look of the bank as a 5 second mock on his newest take: the split-screen family,
# "one that cuts out my background and puts me over a full-screen canvas", and "a few where the captions intersect with
# my real-world head and background". config/ve/lab.json looks holds them; nothing here approves a look (a recipe does,
# once he rates it with ve recipe rate).

SHOT_GRAMMAR = CONFIG / 'shot-grammar.json'
TREATMENTS = CONFIG / 'treatments.json'
RECIPES = CONFIG / 'recipes'
LOOK_REASON = 'the lab looks (config/ve/lab.json)'
PLACEMENTS = ('lower', 'centre', 'upper', 'seam', 'chin')
BEAT_LAYOUTS = ('P1', 'P3', 'P6', 'F1', 'F3', 'STAGE', 'SPLIT', 'WINDOW')
BODY_SHOTS = ('band', 'stage', 'anchor', 'canvas')
REASONED = ('layout', 'captions', 'motion', 'transitions', 'camera', 'sound')


def staging_ids() -> list[str]:
    """Every staging and aspect the shot grammar draws, as <staging>@<aspect> (config/ve/shot-grammar.json stagings)."""
    return [f'{name}@{aspect}' for name, row in load_json(SHOT_GRAMMAR)['stagings'].items() for aspect in row.get('aspects') or []]


def finish_ids() -> list[str]:
    """The finishes the renderer draws (config/ve/treatments.json: a treatment of kind finish, built)."""
    return [tid for tid, t in load_json(TREATMENTS)['treatments'].items() if t.get('kind') == 'finish' and t.get('built')]


def looks_settings(cfg: dict | None = None) -> dict:
    return ((config() if cfg is None else cfg).get('looks')) or {}


TAKE_KEYS = ('id', 'name', 'sha256', 'piece_dir', 'assets_dir', 'window_frames')


def look_takes(settings: dict) -> list[dict]:
    """The takes the looks render on (config/ve/lab.json looks.takes, 29 Nov 2026: "I'll also record a version a bit
    further out so you can show me all of the different outputs"), each {id, name, sha256, piece_dir, assets_dir,
    window_frames}. An older block with one `take` beside its piece_dir, assets_dir and window_frames is one take, `take`."""
    if settings.get('takes') is not None:
        return list(settings['takes'] or [])
    if settings.get('take'):
        return [{'id': 'take', **settings['take'], **{k: settings[k] for k in ('piece_dir', 'assets_dir', 'window_frames')
                                                       if k in settings}}]
    return []


def take_framing(piece: Path) -> str:
    """How the take's own face track frames it (velib/keepout.py framing): close or wide, over every face track in the
    lab piece."""
    from . import keepout  # noqa: PLC0415
    tracks = {}
    for path in sorted(Path(piece).glob('faces.*.json')):
        found = keepout.track(Path(piece), path.name[len('faces.'):-len('.json')])
        if found:
            tracks[path.name] = found
    return keepout.framing(tracks) if tracks else 'wide'


def _look_names() -> tuple[str, ...]:
    """The looks config/look.json registers, read through the one resolver (scripts/look.py)."""
    scripts = str(ROOT / 'scripts')
    if scripts not in sys.path:
        sys.path.insert(0, scripts)
    import look as looks  # noqa: PLC0415
    return looks.names()


def _override_problem(path: str, value) -> str | None:
    """Why a dotted spec path is not one the looks route sets, or None: each path is a real field of the spec contract
    (packages/contracts/src/production-spec.ts style), checked against what that field takes."""
    from .compile import CANVAS_GROUNDS, FINISH_KEYS, GROUND_WORD_MAX, LAYOUTS  # noqa: PLC0415
    checks = {
        'style.layout.mode': lambda v: v in LAYOUTS,
        'style.layout.ground': lambda v: isinstance(v, dict) and v.get('kind') in CANVAS_GROUNDS and set(v) <= {'kind', 'word'}
        and (v.get('word') is None or 1 <= len(str(v['word'])) <= GROUND_WORD_MAX),
        'style.layout.framing': lambda v: v in ('wide', 'close'),
        'style.captions.theme': lambda v: v in caption_themes(),
        'style.captions.placement': lambda v: v in PLACEMENTS,
        'style.finish': lambda v: isinstance(v, dict) and set(v) <= set(FINISH_KEYS) and all(isinstance(x, bool) for x in v.values()),
        'style.energy': lambda v: v in ('calm', 'medium', 'high'),
        'style.layout.one_typeface': lambda v: v is True,
        # The look the cut is drawn in (config/look.json; a lab item asks for the News Bill by name).
        'style.look': lambda v: v in _look_names(),
        # The plate look a generated plate is made in (config/ve/plate-looks.json; 1 Dec 2026), so the harmony rules see it.
        'style.plates': lambda v: isinstance(v, dict) and set(v) == {'look', 'reason'}
        and v['look'] in load_json(CONFIG / 'plate-looks.json')['looks'],
    }
    if path not in checks:
        return f'{path} is not a spec path the looks route sets ({", ".join(checks)})'
    return None if checks[path](value) else f'{path} cannot be {value!r}'


def check_looks(cfg: dict | None = None) -> list[str]:
    """Every fault in config/ve/lab.json looks, empty when it holds: unique ids, a known kind, a cut with a window, an
    engine config/ve/matte.json names, overrides on real spec paths, and a sample target the catalogue knows."""
    from . import matte as matte_mod  # noqa: PLC0415
    settings = looks_settings(cfg)
    faults, seen = [], set()
    length = settings.get('window_length') or 150
    take = settings.get('take')
    if take is not None and not (isinstance(take, dict) and re.fullmatch(r'[0-9a-f]{64}', str(take.get('sha256'))) and take.get('name')):
        faults.append('take is null or {name, sha256}')
    if settings.get('takes') is not None and not isinstance(settings['takes'], list):
        faults.append('takes is a list of {id, name, sha256, piece_dir, assets_dir, window_frames}')
    takes = look_takes(settings) if isinstance(settings.get('takes', []), list) else []
    take_ids, windows = set(), {}
    for t in takes:
        tid = t.get('id') if isinstance(t, dict) else None
        if not re.fullmatch(r'[a-z0-9][a-z0-9-]{0,63}', str(tid or '')):
            faults.append(f'{tid!r} is not a take id')
        elif tid in take_ids:
            faults.append(f'take {tid} is listed twice')
        take_ids.add(tid)
        if not isinstance(t, dict):
            continue
        if settings.get('takes') is not None:
            missing = [k for k in TAKE_KEYS if not t.get(k)]
            if missing or not re.fullmatch(r'[0-9a-f]{64}', str(t.get('sha256'))):
                faults.append(f'take {tid}: a take is {{{", ".join(TAKE_KEYS)}}}' + (f' (no {", ".join(missing)})' if missing else ''))
        word = t.get('ground_word')
        if word is not None and not (isinstance(word, str) and 1 <= len(word) <= 12):
            faults.append(f'take {tid}: ground_word is one word of his line, 1 to 12 characters, not {word!r}')
        for cut, window in (t.get('window_frames') or {}).items():
            windows.setdefault(cut, []).append(tid)
            if window is not None and (not isinstance(window, list) or len(window) != 2 or window[1] - window[0] != length or window[0] < 0):
                faults.append(f'take {tid}: window_frames.{cut} is [start, start + {length}], not {window!r}')
    for item in settings.get('items') or []:
        look_id = item.get('id')
        if not re.fullmatch(r'[a-z0-9][a-z0-9-]{0,63}', str(look_id or '')):
            faults.append(f'{look_id!r} is not a look id')
        if look_id in seen:
            faults.append(f'{look_id} is listed twice')
        seen.add(look_id)
        if item.get('kind') not in LOOK_KINDS:
            faults.append(f'{look_id}: kind is {" or ".join(LOOK_KINDS)}, not {item.get("kind")!r}')
        if takes and item.get('cut') not in windows:
            faults.append(f'{look_id}: cut {item.get("cut")!r} has no window_frames entry on any take')
        if item.get('engine') is not None and item['engine'] not in matte_mod.engine_names():
            faults.append(f'{look_id}: engine {item["engine"]!r} is not in config/ve/matte.json')
        override = item.get('override') or {}
        if item.get('kind') == 'beat_layout':
            if set(override) != {'layout'} or override.get('layout') not in BEAT_LAYOUTS:
                faults.append(f'{look_id}: a beat_layout override is {{"layout": one of {", ".join(BEAT_LAYOUTS)}}}')
        else:
            faults += [f'{look_id}: {p}' for path, value in override.items() if (p := _override_problem(path, value))]
        if item.get('takes') is not None and (not isinstance(item['takes'], list) or not item['takes']
                                              or any(t not in take_ids for t in item['takes'])):
            faults.append(f'{look_id}: takes is a list of take ids from looks.takes, not {item.get("takes")!r}')
        if item.get('devices') not in (None, False):
            faults.append(f'{look_id}: devices is false (every device off the cut) or absent, not {item["devices"]!r}')
        faults += [f'{look_id}: {p}' for p in motion_problems(item)]
        theme = override.get('style.captions.theme')
        if override.get('style.layout.one_typeface') and theme:
            from .compile import caption_families  # noqa: PLC0415
            try:
                families = caption_families(theme)
            except ValueError as error:
                families = [str(error)]
            if len(families) > 1:
                faults.append(f'{look_id}: one_typeface, but the caption theme {theme} is designed on {", ".join(families)}')
        world = item.get('world')
        if world is not None and not (isinstance(world, dict) and set(world) == {'beat', 'text', 'at_w'}
                                      and isinstance(world['at_w'], int) and 1 <= len(str(world['text'])) <= 4):
            faults.append(f'{look_id}: world is {{beat, text (1 to 4 characters), at_w}}, not {world!r}')
        if world is not None and (item.get('override') or {}).get('style.layout.mode') not in ('anchor', 'canvas'):
            faults.append(f'{look_id}: a world number stands behind him only on anchor or canvas')
        sample = item.get('sample')
        if sample is not None:
            known = {'staging': staging_ids, 'finish': finish_ids, 'captions': caption_themes}.get((sample or {}).get('layer'))
            if known is None or sample.get('id') not in known():
                faults.append(f'{look_id}: sample {sample!r} is not a staging, finish or caption style the catalogue lists')
    return faults


MOTION_KEYS = {'beat', 'objects', 'events', 'datasets'}
CUTAWAY_KEYS = {'beat', 'from_w', 'to_w', 'key_w', 'point', 'objects', 'events', 'assets'}


def motion_problems(item: dict) -> list[str]:
    """What is wrong with a look's `motion` (one live device on one beat, changing on its words) or `cutaway` (a beat cut out
    of one of the take's beats for a 1 to 3 s full-frame plate): at most one object, verbs its device draws
    (config/ve/devices.json), every event on the objects it names, inside its words; nothing else."""
    out = []
    verbs = load_json(CONFIG / 'devices.json')['devices']
    for key, allowed in (('motion', MOTION_KEYS), ('cutaway', CUTAWAY_KEYS)):
        block = item.get(key)
        if block is None:
            continue
        if not isinstance(block, dict) or not set(block) <= allowed or 'beat' not in block:
            out.append(f'{key} is {{{", ".join(sorted(allowed))}}}')
            continue
        objects = block.get('objects') or []
        if len(objects) != 1:
            out.append(f'{key} puts back exactly one device (one on screen at a time), not {len(objects)}')
        names = {o.get('obj'): o.get('device') for o in objects if isinstance(o, dict)}
        for o in objects:
            if o.get('device') not in verbs:
                out.append(f'{key}: device {o.get("device")!r} is not in config/ve/devices.json')
        low, high = (block.get('from_w'), block.get('to_w')) if key == 'cutaway' else (None, None)
        if key == 'cutaway' and not (isinstance(low, int) and isinstance(high, int) and low <= high):
            out.append('cutaway: from_w and to_w are the phrase\'s first and last word')
        if key == 'cutaway' and not (block.get('key_w') and all(isinstance(k, int) and low <= k <= high for k in block['key_w'])):
            out.append('cutaway: key_w names words of its own phrase')
        for e in block.get('events') or []:
            device = names.get(e.get('obj'))
            if device is None:
                out.append(f'{key}: event on {e.get("obj")!r}, which is not its object')
            elif e.get('verb') not in verbs.get(device, {}).get('verbs', []):
                out.append(f'{key}: {device} does not draw verb {e.get("verb")!r}')
            if key == 'cutaway' and isinstance(low, int) and isinstance(high, int) and not low <= e.get('at_w', -1) <= high:
                out.append(f'cutaway: event at word {e.get("at_w")} is outside its phrase {low}-{high}')
    if item.get('motion') and item.get('cutaway'):
        out.append('a look has motion or a cutaway, not both (one device on screen at a time)')
    return out


def _put_back(trial: dict, beat_id: str, block: dict) -> None:
    """Put one look's own device on a beat: its object (persisting on that beat only), its dataset and its events."""
    for obj in block['objects']:
        trial.setdefault('objects', []).append({**json.loads(json.dumps(obj)), 'persist': {'from_beat': beat_id, 'to_beat': beat_id}})
    for dataset in block.get('datasets') or []:
        trial.setdefault('datasets', []).append(json.loads(json.dumps(dataset)))
    # A generated plate the device draws (a cutaway's scene_plate): its asset record, with its tool, job and sha256, so
    # compile's generated-plate rule checks it like any piece's.
    for asset in block.get('assets') or []:
        trial.setdefault('assets', []).append(json.loads(json.dumps(asset)))


def apply_motion(trial: dict, beats: list[dict], block: dict, look_id: str) -> None:
    """`motion`: the beat shows the look's one device, changing state on the words its events name (data only from his own
    words: the producer label says so)."""
    beat = next((b for b in beats if b.get('id') == block['beat']), None)
    if beat is None:
        raise ValueError(f'{look_id}: motion.beat {block["beat"]!r} is not a beat of the cut')
    beat['uses'] = [o['obj'] for o in block['objects']]
    beat['events'] = json.loads(json.dumps(block.get('events') or []))
    _put_back(trial, beat['id'], block)


def apply_cutaway(trial: dict, beats: list[dict], block: dict, look_id: str) -> None:
    """`cutaway`: the phrase from_w..to_w of one beat becomes a beat of its own with shot `cutaway` (kit/cutaway.tsx), the
    words before and after it staying on his face; its one device and events, its lock-up's key words."""
    index = next((i for i, b in enumerate(beats) if b.get('id') == block['beat']), None)
    if index is None:
        raise ValueError(f'{look_id}: cutaway.beat {block["beat"]!r} is not a beat of the cut')
    beat = beats[index]
    lo, hi = block['from_w'], block['to_w']
    span = beat['span']
    if not span['from_w'] < lo <= hi <= span['to_w']:
        raise ValueError(f'{look_id}: the cutaway {lo}-{hi} is not inside beat {beat["id"]}\'s words after its first')
    away = {k: v for k, v in beat.items() if k not in ('uses', 'events', 'shot', 'world', 'span', 'id', 'point', 'plate')}
    away.update(id=f'{beat["id"]}-away', span={'from_w': lo, 'to_w': hi}, shot='cutaway', plate={'source': 'none'},
                point=block.get('point') or f'cutaway on his words {lo}-{hi}', cutaway={'key_w': list(block['key_w'])},
                uses=[o['obj'] for o in block['objects']], events=json.loads(json.dumps(block.get('events') or [])))
    before = {**beat, 'span': {'from_w': span['from_w'], 'to_w': lo - 1}}
    parts = [before, away]
    if hi < span['to_w']:
        after = {**json.loads(json.dumps(beat)), 'id': f'{beat["id"]}-back', 'span': {'from_w': hi + 1, 'to_w': span['to_w']}}
        after.pop('events', None)
        after.pop('uses', None)
        parts.append(after)
    beats[index:index + 1] = parts
    _put_back(trial, away['id'], block)


def set_path(doc: dict, path: str, value) -> None:
    node = doc
    *parents, last = path.split('.')
    for key in parents:
        node = node.setdefault(key, {})
        if not isinstance(node, dict):
            raise ValueError(f'{path}: {key} is not an object in the spec')
    node[last] = json.loads(json.dumps(value))


def strip_devices(trial: dict, beats: list[dict]) -> None:
    """Take the devices off these beats (their uses and events), and drop each object no beat of any cut uses any more:
    the look shows him and its captions clean (29 Nov 2026, "not overload it with AI-feeling visuals"). The lab piece's
    spec is never changed; only the look's copy."""
    for beat in beats:
        beat.pop('uses', None)
        beat.pop('events', None)
    used = {obj for cut in trial.get('cuts', {}).values() for beat in cut.get('beats') or [] for obj in beat.get('uses') or []}
    trial['objects'] = [o for o in trial.get('objects') or [] if o.get('obj') in used]


def look_spec(spec: dict, item: dict, take: dict | None = None) -> dict:
    """The lab piece's spec with one look's overrides. A new staging takes its body shot on every body beat (the shot
    grammar's one staging per cut); a beat_layout look puts every body beat on the legacy layout on the house staging.
    `devices: false` takes every device off the cut (depth captions shown clean); `world: {beat, text, at_w}` makes that
    beat the in-world number behind him (a number shot, its devices off); a type wall with no word of its own takes the
    take's `ground_word` (a word from his own line in its window)."""
    from . import grammar  # noqa: PLC0415
    trial = json.loads(json.dumps(spec))
    item = json.loads(json.dumps(item))
    ground = (item.get('override') or {}).get('style.layout.ground')
    if isinstance(ground, dict) and ground.get('kind') == 'type-wall' and not ground.get('word') and (take or {}).get('ground_word'):
        ground['word'] = take['ground_word']
    style = trial.setdefault('style', {})
    beats = trial['cuts'][item['cut']]['beats']
    body = [b for b in beats if b.get('shot') in (None, *BODY_SHOTS)]
    override = item.get('override') or {}
    if item['kind'] == 'beat_layout':
        style['layout'] = {'mode': 'house', 'reason': LOOK_REASON}
        for beat in body:
            beat.pop('shot', None)
            beat['layout'] = override['layout']
    else:
        layout_before = dict(style.get('layout') or {})
        for path, value in override.items():
            set_path(trial, path, value)
        layout = style.get('layout') or {}
        if 'style.layout.mode' in override:
            layout.pop('cuts', None)
            if layout['mode'] != 'canvas' and 'style.layout.ground' not in override:
                layout.pop('ground', None)
            shot = grammar.body_shot(layout['mode'])
            for beat in body:
                if shot:
                    beat['shot'] = shot
                else:
                    beat.pop('shot', None)
        elif layout_before != layout:
            layout.setdefault('mode', layout_before.get('mode') or 'house')
    world = item.get('world')
    if world:
        beat = next((b for b in beats if b.get('id') == world['beat']), None)
        if beat is None:
            raise ValueError(f'{item["id"]}: world.beat {world["beat"]!r} is not a beat of the {item["cut"]} cut')
        beat['shot'] = 'number'
        beat['world'] = {'text': world['text'], 'at_w': world['at_w']}
        strip_devices(trial, [beat])
    if item.get('devices') is False:
        strip_devices(trial, beats)
    if item.get('motion'):
        strip_devices(trial, beats)
        apply_motion(trial, beats, item['motion'], item['id'])
    if item.get('cutaway'):
        strip_devices(trial, beats)
        apply_cutaway(trial, beats, item['cutaway'], item['id'])
    for key in REASONED:
        if isinstance(style.get(key), dict) and not style[key].get('reason'):
            style[key]['reason'] = LOOK_REASON
    return trial


def _ground_kind(item: dict) -> str | None:
    return ((item.get('override') or {}).get('style.layout.ground') or {}).get('kind')


def compile_look(trial: dict, item: dict, piece: Path, assets: Path, engine: str) -> dict:
    """The look's cut compiled whole, as ve compile does it: its conformed EDL, the face track of every take it uses and
    the subject matte of its engine (made here when it is not cached: local, nothing downloaded or spent)."""
    from . import compile as comp, keepout, takes, matte as matte_mod  # noqa: PLC0415
    cut = item['cut']
    edl = load_json(piece / f'edl.{cut}.json')
    _source, take_frame = takes.cut_frame(trial, cut, piece)
    faces = {take: found for take in sorted(edl['takes']) if (found := keepout.track(piece, take)) is not None}
    stem, dialogue = assets / f'audio.{cut}.wav', assets / edl['conformed']['dialogue']
    if not stem.is_file() and dialogue.is_file():
        shutil.copyfile(dialogue, stem)   # his voice only: the lab judges pictures, and no bed is invented here
    picture = comp.source(edl['conformed']['picture'], assets)
    echo = _ground_kind(item) == 'echo-grid'
    record = matte_mod.cached(picture, engine=engine)
    if record is None or (echo and not record.get('echo_tiles')):
        record = matte_mod.run_ensure(picture, engine=engine, echo=echo)
    return comp.compile_cut(trial, cut, edl['words'], assets, edl=edl, take_frame=take_frame, faces=faces, matte=record)


def render_looks(cfg: dict | None = None, only: list[str] | None = None, scale: float | None = None, render_fn=None,
                 compile_fn=compile_look, schema_fn=None, out: Path | None = None, takes: list[str] | None = None) -> dict:
    """Each look in config/ve/lab.json looks (or those --only names) on each of its takes (or those `takes` names): its spec
    checked by the contract, compiled whole, cut to its cut's 5 second window on that take with proof.window_props,
    rendered once into <out>/<take>/<id>/<id>.mp4. Each take's folder keeps its own manifest.json (the shape a sample is
    recorded from); <out>/manifest.json joins them, one section per take, each look labelled with its take and framing
    (ve lab reel puts a card before each take and each look). A look compile or the renderer refuses on a take is listed
    under `refused` with its take and reason, and the others still render. Returns the joined manifest."""
    from . import matte as matte_mod, proof  # noqa: PLC0415
    cfg = config() if cfg is None else cfg
    settings = looks_settings(cfg)
    faults = check_looks(cfg)
    if faults:
        raise ValueError('config/ve/lab.json looks: ' + '; '.join(faults))
    refuse_retired(cfg, pin='looks')
    pinned = look_takes(settings)
    if not pinned:
        raise ValueError('config/ve/lab.json looks has no take pinned: cut the lab piece from his newest take, then pin it in '
                         'looks.takes ({id, name, sha256, piece_dir, assets_dir, window_frames})')
    unknown_takes = [t for t in takes or [] if t not in {take['id'] for take in pinned}]
    if unknown_takes:
        raise ValueError(f'no take {", ".join(unknown_takes)} in config/ve/lab.json looks.takes')
    pinned = [take for take in pinned if not takes or take['id'] in takes]
    items = settings['items']
    unknown = [i for i in only or [] if i not in {item['id'] for item in items}]
    if unknown:
        raise ValueError(f'no look {", ".join(unknown)} in config/ve/lab.json looks')
    items = [item for item in items if not only or item['id'] in only]
    out = Path(out or ROOT / settings['out'])
    scale = scale or settings.get('scale') or 1.0
    if render_fn is None:
        from .render import render  # noqa: PLC0415

        def render_fn(props_path, clip):
            render(props_path, clip, scale)
    if schema_fn is None:
        from .lint import schema  # noqa: PLC0415

        def schema_fn(path):
            return schema(path)[1]
    fps = 30
    seconds = round(settings.get('window_length', 150) / fps, 3)
    sections, rows, refused = [], [], []
    for take in pinned:
        piece, assets = ROOT / take['piece_dir'], ROOT / take['assets_dir']
        spec = load_json(piece / 'spec.json')
        recorded = [str(a.get('sha256') or '') for a in spec.get('assets') or [] if a.get('kind') == 'recording']
        if recorded and not any(take['sha256'] in sha for sha in recorded):
            raise ValueError(f'the lab piece in {take["piece_dir"]} is not cut from the pinned take {take["id"]} ({take["name"]})')
        framing = take_framing(piece)
        folder_take = out / take['id']
        take_rows, take_refused = [], []
        for item in items:
            if item.get('takes') and take['id'] not in item['takes']:
                continue   # the look is on the slate for other takes only (config/ve/lab.json looks.items[].takes)
            folder = folder_take / item['id']
            folder.mkdir(parents=True, exist_ok=True)
            clip = folder / f'{item["id"]}.mp4'
            # A look compile or the renderer refuses on this take (his face keep-out, a device that cannot fit) is named in
            # the manifest with its reason and the run goes on, so one refusal never hides the other looks (29 Nov 2026: on
            # his close-up take every tall staging but the legacy layouts refused, and the reel had nothing to show). No
            # clip of an earlier run stands in for it.
            clip.unlink(missing_ok=True)
            (folder / 'props.json').unlink(missing_ok=True)
            engine = matte_mod.resolve(item.get('engine'))
            window = (take.get('window_frames') or {}).get(item['cut'])
            base = {'id': item['id'], 'title': item.get('title') or item['id'], 'cut': item['cut'], 'engine': engine,
                    'take': take['id']}
            if not window:
                take_refused.append({**base, 'reason': f'take {take["id"]} has no window for the {item["cut"]} cut '
                                                       '(config/ve/lab.json looks.takes window_frames)'})
                continue
            if item['cut'] not in spec.get('cuts', {}):
                take_refused.append({**base, 'reason': f'the lab piece of take {take["id"]} has no {item["cut"]} cut'})
                continue
            trial = look_spec(spec, item, take)
            spec_path = write_json(folder / 'spec.json', trial)
            problems = schema_fn(spec_path)
            if problems:
                raise ValueError(f'{item["id"]}: the spec with its overrides fails the contract: ' + '; '.join(problems[:5]))
            start, end = window
            try:
                props = proof.window_props(compile_fn(trial, item, piece, assets, engine), start, end)
                props_path = write_json(folder / 'props.json', props)
                render_fn(props_path, clip)
            except (ValueError, subprocess.CalledProcessError) as error:
                take_refused.append({**base, 'reason': str(error)})
                continue
            if not clip.is_file() or clip.stat().st_size == 0:
                raise ValueError(f'the looks render wrote nothing for {item["id"]} on take {take["id"]}')
            # The framing the look was drawn with: a staging with no close framing (band, tray, pillar, the house) is wide.
            look_framing = (props.get('layout') or {}).get('framing') or 'wide'
            take_rows.append({**base, 'kind': item['kind'], 'sample': item.get('sample'), 'framing': look_framing,
                              'file': f'{item["id"]}/{clip.name}', 'sha256': sha256_file(clip)})
        write_json(folder_take / 'manifest.json', {
            'schema': LOOKS_SCHEMA, 'engine': engine_id(), 'take': take['id'], 'take_name': take['name'],
            'take_sha256': take['sha256'], 'framing': framing, 'piece_dir': take['piece_dir'],
            'window_frames': take['window_frames'], 'seconds': seconds, 'scale': scale, 'looks': take_rows,
            'refused': take_refused})
        sections.append({'id': take['id'], 'name': take['name'], 'sha256': take['sha256'], 'framing': framing,
                         'piece_dir': take['piece_dir'], 'window_frames': take['window_frames'],
                         'manifest': f'{take["id"]}/manifest.json', 'looks': len(take_rows), 'refused': len(take_refused)})
        rows += [{**row, 'file': f'{take["id"]}/{row["file"]}'} for row in take_rows]
        refused += take_refused
    manifest = {'schema': LOOKS_SCHEMA, 'engine': engine_id(), 'takes': sections, 'seconds': seconds, 'scale': scale,
                'looks': rows, 'refused': refused}
    write_json(out / 'manifest.json', manifest)
    return manifest


def recipes() -> list[dict]:
    """Every style recipe (config/ve/recipes/) with its rating, retired ones marked."""
    from .floor import rated  # noqa: PLC0415
    from .retirement import registry  # noqa: PLC0415
    rows = []
    for path in sorted(RECIPES.glob('*.json')):
        r = load_json(path)
        rating = r.get('rated')
        status = 'retired' if ('recipe', path.stem) in registry() else ('rated' if rated(r) else 'unrated')
        rows.append({'id': path.stem, 'name': r.get('name') or path.stem, 'status': status, 'staging': r.get('staging'),
                     'caption_themes': r.get('caption_themes') or [], 'finish': r.get('finish'),
                     'verdict': (rating or {}).get('words') if isinstance(rating, dict) else None,
                     'rated': rating if isinstance(rating, dict) else None})
    return rows


def catalogue() -> dict:
    """One joined catalogue of the looks bank (ve looks): every staging and aspect (config/ve/shot-grammar.json), every
    caption style (config/caption-themes.json), every finish (config/ve/treatments.json) and every recipe
    (config/ve/recipes/), each with its status, its sample's Drive id (config/ve/style-samples.json) or what waits for
    one, and Krish's verdict: his words on a recipe that uses it, or none yet."""
    from .retirement import registry  # noqa: PLC0415
    samples = load_json(STYLE_SAMPLES)
    recipe_rows = recipes()

    def sample(layer, key):
        drive = ((samples.get('drive') or {}).get(layer) or {}).get(key)
        return {'drive_id': drive or None, 'waiting': None if drive else ((samples.get('waiting') or {}).get(layer) or {}).get(key)}

    def verdict(match):
        used = [r for r in recipe_rows if r['status'] != 'retired' and match(r)]
        rated = [r for r in used if r['status'] == 'rated']
        if rated:
            return '; '.join(f"rated in recipe {r['id']} ({r['rated'].get('score', 'approved')}, {r['rated'].get('on')})" for r in rated)
        return f"unrated (recipe {', '.join(r['id'] for r in used)})" if used else None

    grammar = load_json(SHOT_GRAMMAR)['stagings']
    stagings = [{'id': f'{name}@{aspect}', 'staging': name, 'aspect': aspect, 'status': 'drawable', **sample('staging', f'{name}@{aspect}'),
                 'verdict': verdict(lambda r, n=name: r['staging'] == n)}
                for name, row in grammar.items() for aspect in row.get('aspects') or []]
    captions = [{'id': c, 'status': 'retired' if ('caption_theme', c) in registry() else 'drawable', **sample('captions', c),
                 'verdict': verdict(lambda r, c=c: c in r['caption_themes'])} for c in caption_themes()]
    bank = load_json(TREATMENTS)['treatments']
    finishes = [{'id': tid, 'status': 'built' if t.get('built') else 'not built', **sample('finish', tid),
                 'verdict': verdict(lambda r, tid=tid: r['finish'] == tid)}
                for tid, t in bank.items() if t.get('kind') == 'finish']
    return {'stagings': stagings, 'captions': captions, 'finishes': finishes, 'recipes': recipe_rows}
