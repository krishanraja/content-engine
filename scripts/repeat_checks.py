#!/usr/bin/env python3
"""The repeat gate's measures: the deterministic checks scripts/repeat_gate.py runs on an asset for a correction Krish
gave twice or more (config/repeat-checks.json maps each correction to its checks).

Ruling (Krish, 2026-12-07): the repeat gate stops an asset only when a deterministic check fails for a correction traced
to his own words; everything else is flagged, never stopped. So every measure here answers one of three things:

    pass        it ran and the asset clears the bar
    fail        it ran and the asset is under the bar (the gate stops it only for a correction traced to his words)
    unmeasured  it could not run (no layout receipt, no QC report for these bytes, no kill list): never a pass, and
                never a fail; the gate hands the correction to the critic or flags it

Each measure reuses the one that already lives in the repository and never copies it: the carousel layout measure
(scripts/carousel_layout.py: dead space and the smallest line of type), the brand palette (config/brand-palette.json
colour) and the brand faces (scripts/velib/fonts.py), ve qc's rows for captions, joins and sound (scripts/velib/qc.py,
read from the cut's qc.json bound to its sha256), the pace floor (scripts/velib/floor.py pace_problems) and
makeyourmindup's kill list (scripts/post-pack/idea_checks.py kill_list_vetoes). What is new here is only what had no
home: sharpness (Laplacian variance), WCAG contrast on each measured line, flat fills against the palette, and the
upscale test. Thresholds live in config/repeat-checks.json, or are named there by reference (file#path).

Standard library plus Pillow and NumPy (requirements-ci.txt), offline.
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
CONFIG = ROOT / 'config' / 'repeat-checks.json'
PALETTE = ROOT / 'config' / 'brand-palette.json'
for p in (HERE, HERE / 'post-pack'):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

IMAGE_SUFFIXES = {'.png', '.jpg', '.jpeg', '.webp'}
VIDEO_SUFFIXES = {'.mp4', '.mov', '.m4v', '.webm'}


def config(path: Path = CONFIG) -> dict:
    return json.loads(Path(path).read_text(encoding='utf-8'))


def sha256_file(path) -> str:
    h = hashlib.sha256()
    with open(path, 'rb') as stream:
        for chunk in iter(lambda: stream.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


def bar(ref: str):
    """A threshold named by reference, `config/file.json#a.b.c`, read from its one home."""
    file, _, dotted = ref.partition('#')
    value = json.loads((ROOT / file).read_text(encoding='utf-8'))
    for part in dotted.split('.'):
        value = value[part]
    return value


def kind_of(path) -> str:
    suffix = Path(path).suffix.lower()
    if suffix in IMAGE_SUFFIXES:
        return 'image'
    if suffix in VIDEO_SUFFIXES:
        return 'video'
    return 'copy'


def result(check: str, outcome: str, detail: str, value=None, target=None) -> dict:
    return {'check': check, 'result': outcome, 'value': value, 'bar': target, 'detail': detail}


# ------------------------------------------------------------------------------------------------------------ images

def _grey(path, width: int | None = None):
    import numpy as np
    from PIL import Image
    with Image.open(path) as im:
        im = im.convert('L')
        if width and im.width != width:
            im = im.resize((width, max(1, round(im.height * width / im.width))), Image.LANCZOS)
        return np.asarray(im).astype(np.float64)


def laplacian_var(a) -> float:
    import numpy as np
    lap = (-4 * a[1:-1, 1:-1] + a[:-2, 1:-1] + a[2:, 1:-1] + a[1:-1, :-2] + a[1:-1, 2:])
    return float(np.var(lap)) if lap.size else 0.0


def sharpness(path, cfg: dict, ctx: dict) -> dict:
    c = cfg['checks']['sharpness']
    v = round(laplacian_var(_grey(path, c['width'])), 1)
    ok = v >= c['min_laplacian_var']
    return result('sharpness', 'pass' if ok else 'fail',
                  f'Laplacian variance {v} at {c["width"]} px wide ({"at least" if ok else "under"} {c["min_laplacian_var"]}): '
                  + ('sharp' if ok else 'the picture is soft or blurred'), v, c['min_laplacian_var'])


def _layout(path, ctx: dict) -> dict | None:
    """The carousel layout measure of this file, once per run (scripts/carousel_layout.py measure)."""
    key = ('layout', str(path))
    if key not in ctx:
        try:
            import carousel_layout
            ctx[key] = carousel_layout.measure(path)
        except Exception as error:  # noqa: BLE001  a measure that cannot run is unmeasured, never a pass
            ctx[key] = {'error': f'{type(error).__name__}: {error}'}
    return ctx[key]


def _receipt_entry(path, ctx: dict) -> dict | None:
    """This file's entry in the layout receipt the maker passed (--layout): keyed by sha256 or file name."""
    receipt = ctx.get('layout_receipt')
    if not isinstance(receipt, dict):
        return None
    entries = receipt.get('files') if isinstance(receipt.get('files'), list) else []
    sha = ctx.get('sha', {}).get(str(path))
    for e in entries:
        if isinstance(e, dict) and (e.get('sha256') == sha or e.get('file') == Path(path).name):
            return e
    return None


def text_height(path, cfg: dict, ctx: dict) -> dict:
    floor_px = bar(cfg['checks']['text_height']['bar'])
    entry = _receipt_entry(path, ctx)
    width = None
    if entry and isinstance(entry.get('min_text_px'), (int, float)):
        px, source = float(entry['min_text_px']), 'the layout receipt'
        width = entry.get('canvas_width')
    else:
        m = _layout(path, ctx)
        if 'error' in m:
            return result('text_height', 'unmeasured', f'no layout receipt and the layout measure could not run ({m["error"]})')
        # The smallest line of type the measure found, a body line or one under the body band (tiny type is the fault).
        heights = [ln['height'] for ln in m.get('lines') or [] if not ln.get('mark')]
        if m.get('smallest_body_ink_px') is not None:
            heights.append(m['smallest_body_ink_px'])
        if not heights:
            return result('text_height', 'unmeasured', 'no layout receipt gives it and the layout measure found no line of type')
        px, source = float(min(heights)), 'the carousel layout measure'
        width = m['size'][0]
    if not width:
        from PIL import Image
        with Image.open(path) as im:
            width = im.width
    at_1080 = round(px * 1080 / float(width), 1)
    ok = at_1080 >= floor_px
    return result('text_height', 'pass' if ok else 'fail',
                  f'smallest line of type {at_1080} px of ink on a 1080 px card, from {source} (the house mobile floor is '
                  f'{floor_px})' + ('' if ok else ': too small to read on a phone'), at_1080, floor_px)


def _luminance(rgb) -> float:
    def ch(c):
        c = c / 255.0
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = (ch(float(x)) for x in rgb)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def wcag(a_rgb, b_rgb) -> float:
    la, lb = sorted((_luminance(a_rgb), _luminance(b_rgb)), reverse=True)
    return round((la + 0.05) / (lb + 0.05), 2)


def contrast(path, cfg: dict, ctx: dict) -> dict:
    """WCAG contrast of each line the layout measure found: its darkest and lightest tenth, as ground and ink."""
    import numpy as np
    from PIL import Image
    want = cfg['checks']['contrast']['min_ratio']
    entry = _receipt_entry(path, ctx)
    if entry and isinstance(entry.get('min_contrast'), (int, float)):
        v = float(entry['min_contrast'])
        return result('contrast', 'pass' if v >= want else 'fail', f'lowest text contrast {v}:1 from the layout receipt '
                      f'(at least {want}:1)', v, want)
    m = _layout(path, ctx)
    if 'error' in m:
        return result('contrast', 'unmeasured', f'the layout measure could not run ({m["error"]})')
    lines = [ln for ln in m.get('lines') or [] if not ln.get('mark')]
    if not lines:
        return result('contrast', 'unmeasured', 'the layout measure found no line of type to measure')
    a = np.asarray(Image.open(path).convert('RGB')).astype(np.float64)
    lum = a.mean(-1)
    worst = None
    for ln in lines:
        (y0, y1), (x0, x1) = ln['y'], ln['x']
        box, blum = a[y0:y1 + 1, x0:x1 + 1].reshape(-1, 3), lum[y0:y1 + 1, x0:x1 + 1].reshape(-1)
        lo, hi = np.percentile(blum, 10), np.percentile(blum, 90)
        ratio = wcag(box[blum <= lo].mean(0), box[blum >= hi].mean(0))
        worst = ratio if worst is None else min(worst, ratio)
    ok = worst >= want
    return result('contrast', 'pass' if ok else 'fail', f'lowest text contrast {worst}:1 over {len(lines)} line(s) '
                  f'({"at least" if ok else "under"} {want}:1, WCAG)', worst, want)


def _palette_colours() -> list:
    colour = json.loads(PALETTE.read_text(encoding='utf-8'))['colour']
    found = []

    def walk(v):
        if isinstance(v, str) and v.startswith('#') and len(v) == 7:
            found.append(tuple(int(v[i:i + 2], 16) for i in (1, 3, 5)))
        elif isinstance(v, dict):
            for x in v.values():
                walk(x)
        elif isinstance(v, list):
            for x in v:
                walk(x)
    walk(colour)
    return sorted(set(found))


def palette(path, cfg: dict, ctx: dict) -> dict:
    """Each flat fill (one colour bin covering min_share of the picture) near a brand colour, or a neutral grey."""
    import numpy as np
    from PIL import Image
    c = cfg['checks']['palette']
    with Image.open(path) as im:
        a = np.asarray(im.convert('RGB')).astype(np.int32)
    q = c['quantum']
    bins = (a // q).reshape(-1, 3)
    keys = bins[:, 0] * 65536 + bins[:, 1] * 256 + bins[:, 2]
    uniq, counts = np.unique(keys, return_counts=True)
    share = counts / keys.size
    tokens = np.array(_palette_colours(), dtype=np.float64)
    off = []
    for key, s in zip(uniq[share >= c['min_share']], share[share >= c['min_share']]):
        rgb = np.array([key // 65536, (key // 256) % 256, key % 256], dtype=np.float64) * q + q / 2
        if c.get('allow_neutral') and rgb.max() - rgb.min() <= c['neutral_chroma']:
            continue
        d = float(np.sqrt(((tokens - rgb) ** 2).sum(1)).min())
        if d > c['max_distance']:
            off.append(('#%02X%02X%02X' % tuple(int(x) for x in rgb), round(float(s) * 100, 1), round(d)))
    if off:
        listed = ', '.join(f'{h} on {p}% (distance {d})' for h, p, d in off[:4])
        return result('palette', 'fail', f'flat fills off the brand palette: {listed} (within {c["max_distance"]} of a '
                      'config/brand-palette.json colour)', [o[0] for o in off], c['max_distance'])
    return result('palette', 'pass', 'every flat fill is a brand palette colour or a neutral', [], c['max_distance'])


def fonts(path, cfg: dict, ctx: dict) -> dict:
    entry = _receipt_entry(path, ctx)
    named = entry.get('fonts') if entry else (ctx.get('layout_receipt') or {}).get('fonts')
    if not isinstance(named, list) or not named:
        return result('fonts', 'unmeasured', 'no layout receipt names the faces used')
    from velib import fonts as brand_fonts
    allowed = {f.lower() for f in brand_fonts.CSS_FAMILIES.values()}
    allowed |= {f.lower().removeprefix('mymu ') for f in brand_fonts.CSS_FAMILIES.values()}
    try:
        manifest = json.loads(brand_fonts.MANIFEST.read_text(encoding='utf-8'))
        allowed |= {str(f.get('family') or '').lower() for f in manifest.get('families') or []} - {''}
    except (OSError, ValueError):
        pass
    bad = [f for f in named if str(f).lower() not in allowed]
    if bad:
        return result('fonts', 'fail', f'faces outside the brand faces: {", ".join(map(str, bad))}', bad, sorted(allowed))
    return result('fonts', 'pass', f'{len(named)} face(s), all brand faces', named, None)


def dead_space(path, cfg: dict, ctx: dict) -> dict:
    c = cfg['checks']['dead_space']
    rows_bar, band_bar = bar(c['empty_rows_bar']), bar(c['empty_band_bar'])
    m = _layout(path, ctx)
    if 'error' in m:
        return result('dead_space', 'unmeasured', f'the layout measure could not run ({m["error"]})')
    rows, band = m['empty_rows_pct'], m['tallest_empty_band_pct']
    ok = rows <= rows_bar and band <= band_bar
    return result('dead_space', 'pass' if ok else 'fail',
                  f'{rows}% of the rows inside the safe box empty (at most {rows_bar}%), the tallest empty band {band}% '
                  f'(at most {band_bar}%)' + ('' if ok else ': the frame is not used'), {'empty_rows_pct': rows,
                  'tallest_empty_band_pct': band}, {'empty_rows_pct': rows_bar, 'tallest_empty_band_pct': band_bar})


def export_size(path, cfg: dict, ctx: dict) -> dict:
    """At least the format's export size, and not upscaled: a picture already upscaled loses almost no detail when it is
    halved and doubled again."""
    import numpy as np
    from PIL import Image
    c = cfg['checks']['export_size']
    want = cfg['export'].get(cfg['formats'].get(ctx.get('format'), {}).get('export') or '', {})
    with Image.open(path) as im:
        w, h = im.size
        g = im.convert('L')
        small = g.resize((max(1, w // 2), max(1, h // 2)), Image.BICUBIC).resize((w, h), Image.BICUBIC)
        full, again = laplacian_var(np.asarray(g).astype(np.float64)), laplacian_var(np.asarray(small).astype(np.float64))
    problems = []
    if want.get('min_size') and (w < want['min_size'][0] or h < want['min_size'][1]):
        problems.append(f'{w}x{h} is under the export size {want["min_size"][0]}x{want["min_size"][1]}')
    if want.get('min_long_edge') and max(w, h) < want['min_long_edge']:
        problems.append(f'its long edge {max(w, h)} px is under {want["min_long_edge"]} px')
    ratio = round(full / again, 2) if again > 0 else None
    if ratio is None:
        problems.append('a flat picture: no detail to measure')
    elif ratio < c['min_detail_ratio']:
        problems.append(f'upscaled or soft: halving and doubling it loses almost no detail ({ratio}x, at least '
                        f'{c["min_detail_ratio"]}x for a picture made at its size)')
    return result('export_size', 'fail' if problems else 'pass', '; '.join(problems) or f'{w}x{h}, made at its size '
                  f'(detail ratio {ratio}x)', {'size': [w, h], 'detail_ratio': ratio}, {**want, 'min_detail_ratio': c['min_detail_ratio']})


# ------------------------------------------------------------------------------------------------------------- video

def _qc_rows(path, cfg: dict, ctx: dict, check: str) -> dict:
    """ve qc's rows for this check, from the cut's qc.json, bound to this file's sha256 (scripts/velib/qc.py)."""
    qc = ctx.get('qc')
    if not isinstance(qc, dict):
        return result(check, 'unmeasured', 'no ve qc report for this cut (--qc qc.<cut>.json)')
    if qc.get('sha256') != ctx.get('sha', {}).get(str(path)):
        return result(check, 'unmeasured', 'the ve qc report is for other bytes: run ve qc on this file')
    rows = qc.get('checks') or {}
    failed, missing = [], []
    for name in cfg['checks'][check]['rows']:
        row = rows.get(name)
        if not isinstance(row, dict):
            continue
        if row.get('pass') is False and row.get('status') not in ('advisory', 'not applicable'):
            failed.append(name)
        elif row.get('pass') is not True and row.get('status') not in ('advisory', 'not applicable'):
            missing.append(name)
    if failed:
        return result(check, 'fail', 've qc fails ' + ', '.join(failed), failed, cfg['checks'][check]['rows'])
    if missing:
        return result(check, 'unmeasured', 've qc did not measure ' + ', '.join(missing), missing, cfg['checks'][check]['rows'])
    return result(check, 'pass', 've qc passes ' + ', '.join(n for n in cfg['checks'][check]['rows'] if n in rows), [], None)


def captions(path, cfg, ctx):
    return _qc_rows(path, cfg, ctx, 'captions')


def joins(path, cfg, ctx):
    return _qc_rows(path, cfg, ctx, 'joins')


def audio(path, cfg, ctx):
    return _qc_rows(path, cfg, ctx, 'audio')


def pace(path, cfg: dict, ctx: dict) -> dict:
    """The pace floor, as ve status reads it (scripts/velib/floor.py pace_problems): below every reference is a fail."""
    try:
        problems = ctx.get('pace_problems')
        if problems is None:
            from velib import floor as ve_floor
            problems = ve_floor.pace_problems
        found = problems(path, ctx.get('sha', {}).get(str(path)), Path(path).parent, Path(path).stem)
    except Exception as error:  # noqa: BLE001
        return result('pace', 'unmeasured', f'the pace floor could not run ({type(error).__name__}: {error})')
    if any('not measured' in f for f in found):
        return result('pace', 'unmeasured', '; '.join(found))
    if found:
        return result('pace', 'fail', '; '.join(found))
    return result('pace', 'pass', 'at or above the bottom of his references on every ve pace measure')


# -------------------------------------------------------------------------------------------------------------- copy

def copy_text(path) -> str:
    """The words a reader sees: an edition draft's prose fields (scripts/edition/edition.py), else the file's text."""
    text = Path(path).read_text(encoding='utf-8')
    if Path(path).suffix.lower() == '.json':
        try:
            data = json.loads(text)
        except ValueError:
            return text
        if isinstance(data, dict) and str(data.get('schema') or '').startswith('content-engine-edition'):
            sys.path.insert(0, str(HERE / 'edition'))
            import edition
            return '\n'.join(t for _, t in edition.prose_fields(data))
    return text


def hype(path, cfg: dict, ctx: dict, kill=None) -> dict:
    kill = kill or ctx.get('kill')
    if kill is None:
        import idea_checks
        kill = idea_checks.kill_list_vetoes
    words = ctx.get('words', {}).get(str(path))
    if words is None:
        words = copy_text(path) if kind_of(path) == 'copy' else None
    if not words:
        return result('hype', 'unmeasured', 'no words to read for this asset (give --words for a picture or a cut)')
    vetoes = kill(words)
    if any(str(v).startswith('the kill list could not run') for v in vetoes):
        return result('hype', 'unmeasured', vetoes[0])
    if vetoes:
        return result('hype', 'fail', 'the kill list vetoes: ' + '; '.join(map(str, vetoes[:4])), vetoes, None)
    return result('hype', 'pass', 'clean of makeyourmindup\'s kill list')


MEASURES = {'sharpness': sharpness, 'text_height': text_height, 'contrast': contrast, 'palette': palette, 'fonts': fonts,
            'dead_space': dead_space, 'export_size': export_size, 'captions': captions, 'joins': joins, 'audio': audio,
            'pace': pace, 'hype': hype}


def run(check: str, path, cfg: dict, ctx: dict) -> dict:
    """One check on one file: pass, fail or unmeasured. A check for another kind of asset is never run."""
    if check not in MEASURES:
        return result(check, 'unmeasured', f'no measure is built for "{check}"')
    kinds = cfg['checks'][check]['kinds']
    if kind_of(path) not in kinds and not (check == 'hype' and ctx.get('words', {}).get(str(path))):
        return result(check, 'unmeasured', f'{check} measures {", ".join(kinds)}, not a {kind_of(path)} file')
    try:
        return MEASURES[check](path, cfg, ctx)
    except Exception as error:  # noqa: BLE001  never a pass, never a stop on a crash
        return result(check, 'unmeasured', f'{check} could not run ({type(error).__name__}: {error})')
