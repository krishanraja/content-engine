"""The colour a caption is read in, chosen from the ground under it (30 Nov 2026 plan, "text colour is chosen from the
background, so dark text on his pale wall and cream on night or dark grounds"; Krish, 1 Dec 2026, of the Skool x Jack
Roberts reference: "I quite like them").

For every page of a theme that sets its colour by the ground (outfit-quiet), and every role of a depth caption page, compile
measures his take's own pixels behind the caption's box over the page's frames and writes `tone`: `ink` (#0C1512) when ink
reads better than cream against the worst pixels there, `cream` (#F4EFE4) otherwise. The rule is the WCAG contrast ratio
taken against a percentile of the ground's luminance for each (config/ve/caption-tone.json: the median), and the soft glow
round the letters carries the pixels either side of it. Mint is never
the colour a word is read in. Nothing is drawn or guessed: a page whose frames cannot be read keeps the theme's default.

Every number is here or in config/ve/caption-tone.json; the picture is read once per cut at quarter size with ffmpeg.
"""
from __future__ import annotations

import subprocess

import numpy as np

from .common import CONFIG, load_json

SETTINGS = CONFIG / 'caption-tone.json'
INK = (0x0C, 0x15, 0x12)
CREAM = (0xF4, 0xEF, 0xE4)


def settings() -> dict:
    return load_json(SETTINGS)


def luminance(rgb) -> np.ndarray:
    """WCAG relative luminance of sRGB values 0 to 255 (any shape ending in 3)."""
    c = np.asarray(rgb, dtype=np.float64) / 255.0
    lin = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    return lin[..., 0] * 0.2126 + lin[..., 1] * 0.7152 + lin[..., 2] * 0.0722


def contrast(a: float, b: float) -> float:
    hi, lo = max(a, b), min(a, b)
    return (hi + 0.05) / (lo + 0.05)


L_INK = float(luminance(INK))
L_CREAM = float(luminance(CREAM))


def choose(ground: np.ndarray, cfg: dict | None = None) -> tuple[str, float, float]:
    """(tone, cream's worst contrast, ink's worst contrast) for a ground's luminance values."""
    cfg = cfg or settings()
    values = np.asarray(ground, dtype=np.float64).ravel()
    bright = float(np.percentile(values, cfg['cream_percentile']))
    dark = float(np.percentile(values, cfg['ink_percentile']))
    cream, ink = contrast(L_CREAM, bright), contrast(L_INK, dark)
    return ('ink' if ink > cream else 'cream'), round(cream, 2), round(ink, 2)


def wants(props: dict) -> bool:
    from . import depth_captions  # noqa: PLC0415
    theme = props.get('captionTheme')
    return theme in settings()['themes'] or depth_captions.is_depth(theme)


def boxes(props: dict, page: dict) -> list[tuple[str, tuple]]:
    """(role, box) for what a page draws, in output frame pixels: a depth page's roles, else its theme's band, narrowed
    to the share of its width the words take (centred)."""
    from . import keepout  # noqa: PLC0415
    beat = next((b for b in props['beats'] if b['fromFrame'] <= page['fromFrame'] < b['toFrame']), props['beats'][0])
    out = []
    for role, box in keepout.caption_boxes(props, page, beat):
        if role == 'caption':
            x, y, w, h = box
            share = settings()['band_width_share']
            if props.get('captionPlacement') == 'seam' and props.get('captionTheme') in settings()['themes']:
                h = h * settings()['seam_height_share']   # captions/styles/outfit-quiet.tsx quietBox
            box = (x + w * (1 - share) / 2, y, w * share, h)
        out.append((role, tuple(box)))
    return out


def frame_to_take(props: dict, take_w: int, take_h: int):
    """Frame pixels to take pixels: the inverse of depth.mapper over the staging's take box."""
    from . import depth  # noqa: PLC0415
    layout = props.get('layout') or {}
    bx, by, bw, bh = depth.take_box(layout.get('mode'), props['aspect'], layout, props.get('captionPlacement'))
    s = max(bw / take_w, bh / take_h)
    ox, oy = (bw - take_w * s) / 2, (bh - take_h * s) / 2
    lift = depth.FACE_LIFT if props['aspect'] == '9:16' else 1.0

    def back(x: float, y: float) -> tuple[float, float]:
        px, py = x - bx, y - by
        px = bw / 2 + (px - bw / 2) / lift
        py = bh - (bh - py) / lift
        return (px - ox) / s, (py - oy) / s
    return back


def read_frames(src: str, frames: list[int], width: int, height: int, cfg: dict | None = None) -> dict[int, np.ndarray]:
    """The take's frames at these indices, scaled by cfg read_scale, as RGB arrays."""
    cfg = cfg or settings()
    if not frames:
        return {}
    k = cfg['read_scale']
    w, h = max(2, int(width * k) // 2 * 2), max(2, int(height * k) // 2 * 2)
    wanted = sorted(set(frames))
    expr = '+'.join(f'eq(n\\,{f})' for f in wanted)
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', src, '-vf', f'select={expr},scale={w}:{h}', '-vsync', '0',
                          '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True, check=True).stdout
    size = w * h * 3
    got = [np.frombuffer(raw[i * size:(i + 1) * size], dtype=np.uint8).reshape(h, w, 3) for i in range(len(raw) // size)]
    return dict(zip(wanted, got))


def probe_size(src: str) -> tuple[int, int]:
    out = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=width,height',
                          '-of', 'csv=p=0', src], capture_output=True, text=True, check=True).stdout.strip().split(',')
    return int(out[0]), int(out[1])


def sample_frames(page: dict, cfg: dict) -> list[int]:
    a, b = page['fromFrame'], max(page['fromFrame'] + 1, page['toFrame'])
    n = cfg['frames_per_page']
    return sorted({min(b - 1, a + round((b - 1 - a) * i / max(1, n - 1))) for i in range(n)})


def ground_values(props: dict, box: tuple, img: np.ndarray, back, k: float, cfg: dict) -> np.ndarray:
    """The luminance of what is drawn behind a box, on a grid of frame points: his take's pixel where the staging shows his
    take uncut there, else the staging's own ink (band's panel above the seam; stage and canvas cut him out of his wall
    over ink or a ground, so the ground there is dark whatever his wall was)."""
    from . import keepout  # noqa: PLC0415
    layout = props.get('layout') or {}
    mode = layout.get('mode')
    found = keepout.geometry(mode, props['aspect'], layout, props.get('captionPlacement'))
    take_box = found[0] if found is not None else (0, 0) + keepout.FRAME[props['aspect']]
    cut_out = mode in cfg['cut_out_stagings']
    x, y, w, h = box
    step = cfg['grid_px']
    xs, ys = np.meshgrid(np.arange(x + step / 2, x + w, step), np.arange(y + step / 2, y + h, step))
    xs, ys = xs.ravel(), ys.ravel()
    tx, ty, tw, th = take_box
    on_take = (xs >= tx) & (xs < tx + tw) & (ys >= ty) & (ys < ty + th) & (not cut_out)
    out = np.full(xs.shape, L_INK)
    if on_take.any():
        ih, iw = img.shape[:2]
        px, py = zip(*(back(a, b) for a, b in zip(xs[on_take], ys[on_take])))
        cx = np.clip((np.asarray(px) * k).astype(int), 0, iw - 1)
        cy = np.clip((np.asarray(py) * k).astype(int), 0, ih - 1)
        out[on_take] = luminance(img[cy, cx])
    return out


def apply(props: dict, reader=None) -> list[dict]:
    """Write `tone` on every page (and every depth role) of a cut whose caption sets its colour by the ground, from his
    take's own pixels behind it. Returns one report row per page: its words, tone and the two worst contrasts."""
    if not wants(props) or not props.get('segments'):
        return []
    cfg = settings()
    segment = props['segments'][0]
    src = segment['src']
    try:
        take_w, take_h = probe_size(src)
    except (OSError, subprocess.CalledProcessError, ValueError, IndexError):
        return []
    back = frame_to_take(props, take_w, take_h)
    k = cfg['read_scale']
    trim = segment.get('trimBeforeFrames') or 0
    wanted = {page_i: [f + trim - segment.get('fromFrame', 0) for f in sample_frames(page, cfg)]
              for page_i, page in enumerate(props.get('captions') or [])}
    frames = (reader or read_frames)(src, [f for fs in wanted.values() for f in fs], take_w, take_h, cfg)
    report = []
    for page_i, page in enumerate(props.get('captions') or []):
        pixels = {}
        for role, box in boxes(props, page):
            vals = [v for f in wanted[page_i] if (img := frames.get(f)) is not None
                    for v in [ground_values(props, box, img, back, k, cfg)] if v.size]
            if vals:
                pixels[role] = np.concatenate(vals)
        if not pixels:
            continue
        row = {'words': ' '.join(w['text'] for w in page['words'])}
        for role, values in pixels.items():
            tone, cream, ink = choose(values, cfg)
            if role == 'behind' and (page.get('depth', {}).get('behind') or {}).get('ground') == 'dark':
                # The staging lays ink (a close anchor's fade, a canvas ground) over his wall there: cream, whatever the
                # take's own pixels under it are (depth_captions.ground_tone measured it).
                tone = 'cream'
            if role == 'caption':
                page['tone'] = tone
            elif page.get('depth', {}).get(role):
                page['depth'][role]['tone'] = tone
            row[role] = {'tone': tone, 'cream': cream, 'ink': ink}
        report.append(row)
    return report
