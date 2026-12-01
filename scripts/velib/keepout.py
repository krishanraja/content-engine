"""Nothing is ever drawn over his face (Krish, 2026-11-19, of the Wed short: "the card generates over my face, the
captions are awful, and the generated animations are tacky and not art directed well within the space at all").

Until now the face check ran only after render (velib/qc_faces.py) and failed open where no detector ran. Now compile
reads the take's face track (faces.<take>.json, written by `ve faces`, whose samples carry the face's box on the take)
and writes, on every beat that shows his take, the box his face takes in the frame (`faceKeepOut`), grown by the same
margin the after-render check uses. Compile then refuses any box it draws that meets it: the devices' region and the
panel on a staged beat, and every caption page on the beat. A cut whose take has no face track is named, never passed
silently: `ve expect` says so, and from floor.RECIPE_FROM `ve lint` refuses it.

The take box and the staged regions are kit/staging.ts's own numbers (tests/ve_quality_floor_test.py holds each one to
that file); the caption bands are read from the renderer (captions/kit.ts REGIONS, WordCaption.tsx through qc_faces).
What compile cannot know is where a device lands inside a non-staged layout's own slots: the renderer's boxes prove that
after render (qc_faces), and it is said here rather than assumed.
"""
from __future__ import annotations

import re
from pathlib import Path

from .common import ROOT, load_json
from . import impact

FPS = 30
MARGIN = 0.10   # qc_faces.MARGIN: hair, chin and a moving head stay clear too
FRAME = {'9:16': (1080, 1920), '16:9': (1920, 1080)}
PILLAR_TAKE_WIDTH = round(1080 * 9 / 16)
# kit/staging.ts stagingGeometry: (take box, the devices' region before it is cut clear of the captions, the panel).
STAGED = {
    ('band', '9:16'): ((0, 1000, 1080, 920), (60, 280, 800, 680), (0, 0, 1080, 1000)),
    # stage: the ink panel is the whole frame UNDER his take (20 Nov 2026 fix), so only the devices' region is drawn over
    # anything; the panel entry is that region. As a cut-out (props.matte) the region reaches his head (CUTOUT below).
    ('stage', '9:16'): ((330, 740, 750, 1180), (60, 280, 800, 436), (60, 280, 800, 436)),
    ('tray', '9:16'): ((0, 0, 1080, 1920), (60, 900, 600, 600), (60, 900, 600, 600)),
    ('pillar', '16:9'): ((1920 - PILLAR_TAKE_WIDTH, 0, PILLAR_TAKE_WIDTH, 1080), (96, 140, 1920 - PILLAR_TAKE_WIDTH - 156, 800),
                         (0, 0, 1920 - PILLAR_TAKE_WIDTH, 1080)),
    ('band', '16:9'): ((1920 - PILLAR_TAKE_WIDTH, 0, PILLAR_TAKE_WIDTH, 1080), (96, 140, 1920 - PILLAR_TAKE_WIDTH - 156, 800),
                       (0, 0, 1920 - PILLAR_TAKE_WIDTH, 1080)),
    # anchor: graphics only above his head (step 5 rebuild); a real image is a prop beside him (ANCHOR_PROPS).
    ('anchor', '9:16'): ((0, 0, 1080, 1920), (60, 280, 960, 220), (60, 280, 960, 220)),
    ('stage', '16:9'): ((1360, 380, 560, 700), (96, 120, 1240, 715), (96, 120, 1240, 715)),
    ('tray', '16:9'): ((0, 0, 1920, 1080), (96, 480, 900, 540), (96, 480, 900, 540)),
}
# canvas (his third reference, 29 Nov 2026): he is always cut out over a full-frame designed ground, so the panel entry is
# the devices' region, as on stage. 16:9 here is the vertical take (props.layout.tallTake); a wide take is CANVAS_WIDE.
STAGED[('canvas', '9:16')] = ((76, 269, 929, 1651), (60, 290, 960, 260), (60, 290, 960, 260))
STAGED[('canvas', '16:9')] = ((656, 0, 608, 1080), (96, 140, 520, 800), (96, 140, 520, 800))
CANVAS_WIDE = ((0, 0, 1920, 1080), (96, 120, 760, 300), (96, 120, 760, 300))
CANVAS_PROPS = [(1304, 140, 520, 800)]   # the props box on the right flank of a vertical take at 16:9
# Stage and canvas cut out by the subject matte: the region reaches down to his head (kit/staging.ts, `cutout`).
CUTOUT = {('stage', '9:16'): (60, 280, 800, 660), ('stage', '16:9'): (96, 120, 1240, 715),
          ('canvas', '9:16'): (60, 290, 960, 260), ('canvas', '16:9'): (96, 140, 520, 800)}
ANCHOR_PROPS = [(40, 860, 320, 252)]
# Close framing (kit/staging.ts closeGeometry, 29 Nov 2026): a tight close-up's face is too big for the wide stagings on
# 9:16, so his take is smaller (canvas, stage) or lower (anchor) and the devices sit above his head. Same shape as STAGED.
CLOSE = {
    ('canvas', '9:16'): ((230, 818, 620, 1102), (60, 290, 960, 480), (60, 290, 960, 480)),
    ('stage', '9:16'): ((480, 853, 600, 1067), (60, 280, 800, 853 - 24 - 280), (60, 280, 800, 853 - 24 - 280)),
    # anchor: lowered CLOSE_ANCHOR_TOP so his chin clears the platforms' bottom band (y 1320), the devices in the ink above
    # his hair (29 Nov 2026 fix: it was lowered 500 px, and 760 px under the upper band, his chin at y 1450 to 1600).
    ('anchor', '9:16'): ((0, 0, 1080, 1920), (60, 280, 960, 0), (60, 280, 960, 0)),
}
CLOSE_ANCHOR_TOP = 0   # Ruling, Krish, 2026-12-01: "remove the band" (kit/staging.ts)
CLOSE_ANCHOR_FEATHER_TOP = 0   # kit/staging.ts closeGeometry: no feather since the take fills the frame (1 Dec 2026)
# Anchor close under the upper caption band: the band takes the ink above his hair, so the devices' region is cut to
# nothing (kit/staging.ts clearOfCaptions) and a beat that puts devices there is refused (apply), never drawn over him.
CLOSE_ANCHOR_UP = ((0, 0, 1080, 1920), (60, 280, 960, 0), (60, 280, 960, 0))
# The platforms' bottom band on a tall cut (config/channel-safe-zones.json, Instagram's handle and caption): his chin
# clears it on a close anchor (tests/ve_depth_captions_test.py).
BOTTOM_BAND_TOP = 1320
CLOSE_CUTOUT = {('canvas', '9:16'): (60, 290, 960, 480), ('stage', '9:16'): (60, 280, 800, 900 - 280)}
# A band caption on a close cut goes to the upper band (velib/compile.py): every lower band crosses his face there. A close
# anchor draws his face from the top of the frame since 1 Dec 2026 (no band), so the upper band would cross his eyes: its
# captions go under his chin instead (kit/captions REGIONS chin, y 1136 to 1304).
CLOSE_CAPTION_PLACEMENT = 'upper'
CLOSE_ANCHOR_CAPTION_PLACEMENT = 'chin'


def close_caption_placement(mode: str | None) -> str:
    return CLOSE_ANCHOR_CAPTION_PLACEMENT if mode == 'anchor' else CLOSE_CAPTION_PLACEMENT
# SPLIT (layouts/splitGeometry.ts SPLIT_SEAM_Y): his take fills the camera band under the seam, cropped by its object
# position (no face lift). WINDOW (layouts/index.ts windowCameraBox): his take shrinks into the window box.
SPLIT_SEAM_Y = 760
SPLIT_CAMERA = (0, SPLIT_SEAM_Y, 1080, 1920 - SPLIT_SEAM_Y)
WINDOW_BOX = {'9:16': (48, 1250, 330, 420), '16:9': (1452, 676, 400, 340)}
WINDOW_MOVE_FRAMES = 12   # layouts/index.ts windowCameraState: the take moves into its window over 12 frames
# The house caption's band (kit/staging.ts clearOfCaptions, unthemed).
HOUSE_BAND = {'9:16': (70, 1090, 800, 230), '16:9': (192, 790, 1536, 236)}


def faces_path(directory: Path, take: str) -> Path:
    return Path(directory) / f'faces.{take}.json'


def track(directory: Path | None, take: str) -> list[dict] | None:
    """The face boxes on a take, or None when there is no track with boxes (an older `ve faces` wrote none)."""
    if directory is None:
        return None
    path = faces_path(directory, take)
    if not path.is_file():
        return None
    try:
        found = load_json(path).get('boxes')
    except (OSError, ValueError):
        return None
    return found if isinstance(found, list) and found else None


def cut_takes(spec: dict, cut_id: str, directory: Path | None) -> list[str]:
    """The takes a cut is cut from: its EDL's when ve conform wrote one, else the spec's own take."""
    if directory is not None and (Path(directory) / f'edl.{cut_id}.json').is_file():
        try:
            return sorted(load_json(Path(directory) / f'edl.{cut_id}.json').get('takes') or {})
        except (OSError, ValueError):
            pass
    take = spec['cuts'][cut_id].get('take')
    return [take] if take else []


def shows_his_take(spec: dict, cut_id: str) -> bool:
    from .floor import shows_take  # noqa: PLC0415
    if (spec.get('audio') or {}).get('master') == 'vo':
        return False   # a voiceover cut lays no picture of a take
    return any(shows_take(b) and not (b.get('plate') or {}).get('source', 'take').startswith('asset:')
               for b in spec['cuts'][cut_id].get('beats') or [])


def missing(spec: dict, directory: Path | None) -> list[tuple[str, str]]:
    """(cut, take) for every whole cut showing his take whose take has no face track."""
    out = []
    for cut_id, cut in spec['cuts'].items():
        if cut.get('excerpt') or not shows_his_take(spec, cut_id):
            continue
        out += [(cut_id, take) for take in cut_takes(spec, cut_id, directory) if track(directory, take) is None]
    return out


def missing_line(spec: dict, directory: Path | None) -> str | None:
    """ve expect's line: the cut is not checked against his face, said, never passed silently."""
    gaps = missing(spec, directory)
    if not gaps:
        return None
    takes = sorted({take for _cut, take in gaps})
    return (f"No face track for take {', '.join(takes)}: nothing is kept off his face before render until `ve faces` reads "
            'it (compile writes the face keep-out from it).')


def missing_lints(spec: dict, directory: Path | None, *, today: str | None = None) -> list[str]:
    from .floor import RECIPE_FROM, binds  # noqa: PLC0415
    if not binds(directory, today):
        return []
    return [f'floor.face_track cuts.{cut_id}: take {take} has no face track (faces.{take}.json with boxes), so compile '
            f'cannot keep cards, devices and captions off his face; run `ve faces <piece> --take {take}` (binds pieces '
            f'frozen from {RECIPE_FROM})' for cut_id, take in missing(spec, directory)]


# --------------------------------------------------------------------------------------------------------- geometry

def overlap(a, b) -> bool:
    ax, ay, aw, ah = a
    bx, by, bw, bh = b
    return min(ax + aw, bx + bw) > max(ax, bx) and min(ay + ah, by + bh) > max(ay, by)


def framing_settings() -> dict:
    from . import depth_captions  # noqa: PLC0415
    return depth_captions.settings().get('framing') or {}


def framing(faces, take_frame: dict | None = None, threshold: float | None = None) -> str:
    """'close' when his face is big on the take (the median face height of the track over close_face_share of the take's
    height, config/ve/depth-captions.json framing), else 'wide'. `faces` is a track (a list of {t, box}) or the tracks of
    every take by name; boxes are shares of the take (`ve faces`), or pixels when a box runs past 1 and take_frame gives
    the take's height. With no face it is 'wide': the stagings as they were."""
    threshold = framing_settings().get('close_face_share', 0.2) if threshold is None else threshold
    samples = [b for track in (faces.values() if isinstance(faces, dict) else [faces]) for b in (track or [])]
    heights = []
    for sample in samples:
        box = sample.get('box') if isinstance(sample, dict) else None
        if not box or len(box) != 4:
            continue
        h = float(box[3])
        if h > 1 and (take_frame or {}).get('height'):
            h /= float(take_frame['height'])
        if 0 < h <= 1:
            heights.append(h)
    if not heights:
        return 'wide'
    heights.sort()
    mid = len(heights) // 2
    median = heights[mid] if len(heights) % 2 else (heights[mid - 1] + heights[mid]) / 2
    return 'close' if median > threshold else 'wide'


def is_close(mode: str | None, aspect: str, layout: dict | None) -> bool:
    return (layout or {}).get('framing') == 'close' and (mode, aspect) in CLOSE


def geometry(mode: str | None, aspect: str, layout: dict | None = None, placement: str | None = None) -> tuple | None:
    """(take box, the devices' region, the panel) of a staging, or None when the mode is no staging. A canvas cut at 16:9
    over a wide take (no props.layout.tallTake) draws his take over the whole frame. Close framing (props.layout.framing)
    has its own boxes; an anchor's depend on whether the captions are in the upper band (`placement`)."""
    if is_close(mode, aspect, layout):
        return CLOSE_ANCHOR_UP if mode == 'anchor' and placement == CLOSE_CAPTION_PLACEMENT else CLOSE[(mode, aspect)]
    if mode == 'canvas' and aspect == '16:9' and not (layout or {}).get('tallTake'):
        return CANVAS_WIDE
    return STAGED.get((mode, aspect)) if mode else None


def feather_top(mode: str | None, aspect: str, layout: dict | None) -> float:
    """The share of the take box's height its top edge fades out over (kit/staging.ts closeGeometry feather): a close
    anchor's wall fades into the ink above his head."""
    return CLOSE_ANCHOR_FEATHER_TOP if mode == 'anchor' and is_close(mode, aspect, layout) else 0.0


def region(mode: str | None, aspect: str, layout: dict | None = None, matte: bool = False,
           placement: str | None = None) -> tuple | None:
    """The devices' region as drawn: the cut-out region when the take is matted."""
    found = geometry(mode, aspect, layout, placement)
    if found is None:
        return None
    if matte and is_close(mode, aspect, layout) and (mode, aspect) in CLOSE_CUTOUT:
        return CLOSE_CUTOUT[(mode, aspect)]
    if matte and (mode, aspect) in CUTOUT and found is not CANVAS_WIDE and not is_close(mode, aspect, layout):
        return CUTOUT[(mode, aspect)]
    return found[1]


def has_window(beats: list[dict]) -> bool:
    """A cut with any WINDOW beat draws his take by the window's own moves on every beat (FormatMaster: no staging)."""
    return any(b.get('layout') == 'WINDOW' for b in beats or [])


def window_mode(beat: dict) -> str:
    """layouts/index.ts windowCameraState: the beat's face, else window on a WINDOW beat and full elsewhere."""
    return beat.get('face') or ('window' if beat.get('layout') == 'WINDOW' else 'full')


def take_box(mode: str | None, aspect: str, beat: dict, layout: dict | None = None, *, windowed: bool = False,
             placement: str | None = None) -> tuple | None:
    """Where his take is drawn on this beat, or None when the beat does not show it. A SPLIT beat draws it in the camera
    band under the seam and a cut with a WINDOW beat (`windowed`) in the window box or full frame, by the beat's face
    (F28 card-drawn-over-his-face: the keep-out skipped both until 29 Nov 2026, and the caption crossed his eyes)."""
    from .floor import shows_take  # noqa: PLC0415
    if not shows_take(beat) or (beat.get('plate') or {}).get('source', 'take').startswith('asset:'):
        return None
    if windowed:
        face = window_mode(beat)
        if face == 'off':
            return None
        return WINDOW_BOX[aspect] if face == 'window' else (0, 0) + FRAME[aspect]
    if beat.get('layout') == 'SPLIT' and aspect == '9:16':
        return SPLIT_CAMERA
    found = geometry(mode, aspect, layout, placement)
    if found is not None:
        return found[0]
    return (0, 0) + FRAME[aspect]


def split_position(beat: dict) -> float:
    """The share of the overflow a SPLIT beat's crop puts above the camera band (splitPlatePosition; qc_faces reads it)."""
    from . import qc_faces  # noqa: PLC0415
    return qc_faces.crop_position((beat.get('plate') or {}).get('crop')) / 100


FACE_LIFT = 1.1   # FormatMaster.faceLift: a tall cut's take is framed 1.1 from its box's bottom centre


def to_frame(norm: list[float], box: tuple, take_frame: dict | None, lift: float = 1.0,
             margin: float = MARGIN, position_y: float = 0.5) -> tuple[int, int, int, int]:
    """A face box in shares of the take, as drawn into `box` by cover (the take fills the box, centred, or at
    `position_y` of its vertical overflow, as a SPLIT beat's object position puts it) and scaled `lift` from the box's
    bottom centre (FormatMaster's faceLift on a tall cut: his face sits higher than the cover alone puts it, step 5 found
    the keep-out 80 px low), clipped to the box and grown by MARGIN."""
    bx, by, bw, bh = box
    tw, th = ((take_frame or {}).get('width'), (take_frame or {}).get('height'))
    if not tw or not th:
        tw, th = bw, bh
    s = max(bw / tw, bh / th)
    ox, oy = bx + (bw - tw * s) / 2, by + (bh - th * s) * position_y
    x0, y0 = ox + norm[0] * tw * s, oy + norm[1] * th * s
    x1, y1 = x0 + norm[2] * tw * s, y0 + norm[3] * th * s
    if lift != 1.0:
        cx, base = bx + bw / 2, by + bh
        x0, x1 = cx + (x0 - cx) * lift, cx + (x1 - cx) * lift
        y0, y1 = base - (base - y0) * lift, base - (base - y1) * lift
    x0, y0, x1, y1 = max(x0, bx), max(y0, by), min(x1, bx + bw), min(y1, by + bh)
    if x1 <= x0 or y1 <= y0:
        return (0, 0, 0, 0)
    w, h = x1 - x0, y1 - y0
    return (int(x0 - w * margin), int(y0 - h * margin), int(w * (1 + 2 * margin)), int(h * (1 + 2 * margin)))


def _union(boxes: list[tuple]) -> tuple | None:
    boxes = [b for b in boxes if b[2] > 0 and b[3] > 0]
    if not boxes:
        return None
    x0, y0 = min(b[0] for b in boxes), min(b[1] for b in boxes)
    x1, y1 = max(b[0] + b[2] for b in boxes), max(b[1] + b[3] for b in boxes)
    return (x0, y0, x1 - x0, y1 - y0)


def cut_times(t: float, take: str, edl: dict | None, cut_take: str) -> list[float]:
    """Where a moment of a take lands in the cut: through the EDL's segments, or as itself when there is none."""
    if edl is None:
        return [t] if take == cut_take else []
    out = []
    for s in edl.get('segments') or []:
        if s['take'] == take and s['src_in_s'] <= t < s['src_out_s']:
            out.append(s['out_in_s'] + (t - s['src_in_s']) / (s.get('speed') or edl.get('speed') or 1.0))
    return out


def theme_bands() -> dict:
    text = (ROOT / 'apps' / 'renderer' / 'src' / 'engine' / 'captions' / 'kit.ts').read_text(encoding='utf-8')
    out = {}
    for aspect in FRAME:
        row = re.search(re.escape(f"'{aspect}'") + r': \{(.*?)\}\s*\}', text, re.S).group(1) + '}'
        out[aspect] = {name: tuple(int(n) for n in nums) for name, *nums in
                       re.findall(r'(\w+): \{ left: (\d+), top: (\d+), width: (\d+), height: (\d+) \}', row)}
    return out


def caption_box(props: dict, page: dict, beat: dict) -> tuple:
    from . import qc_faces  # noqa: PLC0415
    aspect = props['aspect']
    if props.get('captionTheme'):
        return theme_bands()[aspect][props.get('captionPlacement') or 'lower']
    if props.get('captionStyle') == 'word':
        return qc_faces.caption_box(page, 'word', aspect, None, layout=beat['layout'],
                                    plate=(beat.get('plate') or {}).get('source'))
    return HOUSE_BAND[aspect]


DEPTH_ORDER = ('behind', 'kicker', 'hero', 'front', 'tag')


def caption_boxes(props: dict, page: dict, beat: dict) -> list[tuple[str, tuple]]:
    """(role, box) for everything a caption page draws. A depth theme's page draws its roles (page.depth, written by
    velib/depth_captions.py); every other page draws one box, ('caption', caption_box(...)), as it always did."""
    from . import depth_captions  # noqa: PLC0415
    roles = page.get('depth') if depth_captions.is_depth(props.get('captionTheme')) else None
    if roles:
        return [(role, tuple(roles[role]['box'][k] for k in ('left', 'top', 'width', 'height')))
                for role in DEPTH_ORDER if role in roles]
    return [('caption', tuple(caption_box(props, page, beat)))]


def depth_lines(props: dict, beat: dict) -> list[tuple[str, str, tuple]]:
    """(role, words, box) of every depth caption role on a page under the beat; none on a cut with no depth theme."""
    from . import depth_captions  # noqa: PLC0415
    if not depth_captions.is_depth(props.get('captionTheme')):
        return []
    out = []
    for page in props.get('captions') or []:
        if page['toFrame'] <= beat['fromFrame'] or page['fromFrame'] >= beat['toFrame'] or not page.get('depth'):
            continue
        texts = [w['text'] for w in page.get('words') or []]
        for role in DEPTH_ORDER:
            found = page['depth'].get(role)
            if found:
                words = ' '.join(texts[i] for i in found['words'] if 0 <= i < len(texts))
                out.append((role, words, tuple(found['box'][k] for k in ('left', 'top', 'width', 'height'))))
    return out


def device_band(region_box: tuple, lines: list[tuple], count: int, aspect: str) -> tuple | None:
    """The devices' region moved clear of a depth caption's lines: the tallest full-width band of `region_box` that every
    line's box (grown by the gap) leaves free, when it gives each of `count` devices at least min_slot_px; else None. The
    region itself when no line meets it."""
    from . import depth_captions  # noqa: PLC0415
    cfg = depth_captions.settings()['devices']
    gap, slot = cfg['gap_px'], cfg['min_slot_px'][aspect]
    x, y, w, h = region_box
    blocks = sorted((max(y, b[1] - gap), min(y + h, b[1] + b[3] + gap)) for _r, _t, b in lines if overlap(region_box, b))
    if not blocks:
        return region_box
    free, cursor = [], y
    for top, bottom in blocks:
        if top > cursor:
            free.append((cursor, top))
        cursor = max(cursor, bottom)
    if cursor < y + h:
        free.append((cursor, y + h))
    need = slot * max(1, count) + 24 * (max(1, count) - 1)   # kit/layout.ts regionSlots: GAP between shared slots
    best = max(free, key=lambda band: band[1] - band[0], default=None)
    if best is None or best[1] - best[0] < need:
        return None
    return (x, best[0], w, best[1] - best[0])


def _matte_mapper(props: dict, record: dict, take_frame: dict | None):
    from . import depth  # noqa: PLC0415
    layout = props.get('layout') or {}
    take_w = record.get('width') or (take_frame or {}).get('width') or 1080
    take_h = record.get('height') or (take_frame or {}).get('height') or 1920
    return depth.mapper(depth.take_box(layout.get('mode'), props['aspect'], layout, props.get('captionPlacement')),
                        take_w, take_h, props['aspect'])


def occluded_share(record: dict, frames: range, to_frame, box: tuple) -> float:
    """The most of the line's width his silhouette covers on any row the line spans, on any of these frames."""
    step = record['profile_step']
    bx, by, bw, bh = box
    if bw <= 0 or bh <= 0:
        return 0.0
    worst = 0.0
    for f in frames:
        if not 0 <= f < len(record['profile']):
            continue
        for i, row in enumerate(record['profile'][f]):
            if not row:
                continue
            x0, y0 = to_frame(row[0], i * step)
            x1, y1 = to_frame(row[1] + 1, (i + 1) * step)
            if y1 <= by or y0 >= by + bh:
                continue
            worst = max(worst, max(0.0, min(x1, bx + bw) - max(x0, bx)) / bw)
    return worst


def behind_refusal(props: dict, page: dict, box: tuple, keep: tuple | None, record: dict | None,
                   take_frame: dict | None = None, spans: list | None = None) -> str | None:
    """Why a behind line that meets his face box may not cross his head, or None when it may. Only the behind line is
    ever let across: the cut has the subject matte, the line's bottom edge is above his eye line, his head hides at most
    max_occluded of its width, and his head rows are at least head_solid_min solid on every frame of the page."""
    from . import depth_captions  # noqa: PLC0415
    cfg = depth_captions.settings()
    if not props.get('matte') or record is None:
        return 'it is set behind his head, which needs the subject matte of his take (`ve matte`)'
    if keep is not None:
        eye = keep[1] + cfg['eye_line'] * keep[3]
        if box[1] + box[3] > eye + 1e-6:
            return (f'its bottom edge, y {box[1] + box[3]}, is below his eye line, y {eye:.0f} (the face box top plus '
                    f'{cfg["eye_line"]} of its height): behind type sits at the height of his hair, never across his eyes or mouth')
    frames = range(page['fromFrame'], page['toFrame'])
    solid = record.get('head_solid')
    if not isinstance(solid, list):
        return 'the matte record has no head_solid (made before 29 Nov 2026); run `ve matte` again before type goes behind his head'
    seen = [solid[f] for f in frames if 0 <= f < len(solid) and isinstance(solid[f], (int, float))]
    if not seen:
        return 'the matte has no head_solid on these frames'
    if min(seen) < cfg['head_solid_min'] - 1e-9:
        return (f'his head rows are only {min(seen):.2f} solid in the matte on these frames (at least {cfg["head_solid_min"]}), '
                'so letters would show through his hair')
    to_frame = _matte_mapper(props, record, take_frame)
    hidden = occluded_share(record, frames, to_frame, box)
    if hidden > cfg['max_occluded'] + 1e-9:
        return f'his head hides {hidden:.0%} of its width (at most {cfg["max_occluded"]:.0%}), so the line cannot be read'
    # Each word on its own (Krish, 30 Nov 2026: "Important words should not go behind my head to the point where you cannot
    # read them"): no word hidden past max_word_occluded of its own width; the spans are the words across the line's box.
    limit = cfg.get('max_word_occluded')
    if limit is not None:
        if spans is None and page.get('depth', {}).get('behind', {}).get('box') and \
                tuple(page['depth']['behind']['box'][k] for k in ('left', 'top', 'width', 'height')) == tuple(box):
            texts = [w['text'] for w in page.get('words') or []]
            spans = depth_captions.behind_spans(props.get('captionTheme'), texts, page['depth']['behind'], cfg)
        for word, x0, x1 in spans or []:
            share = occluded_share(record, frames, to_frame, (x0, box[1], max(1e-6, x1 - x0), box[3]))
            if share > limit + 1e-9:
                return f'his head hides {share:.0%} of "{word}" (at most {limit:.0%} of any one word), so it cannot be read'
    return None


# --------------------------------------------------------------------------------------------------------- compile

def beat_keeps(props: dict, spec: dict, cut_id: str, *, edl: dict | None, tracks: dict[str, list[dict]] | None,
               take_frame: dict | None) -> dict[str, tuple]:
    """The box his face takes on each beat that shows his take (the union of the track's boxes on its frames, grown by
    MARGIN and with any impact push), by beat id."""
    if not tracks:
        return {}
    aspect = props['aspect']
    layout = props.get('layout') or {}
    mode = layout.get('mode')
    placement = props.get('captionPlacement')
    spec_beats = {b['id']: b for b in spec['cuts'][cut_id]['beats']}
    cut_take = spec['cuts'][cut_id]['take']
    windowed = has_window(props['beats'])
    cropped = any(seg.get('crop') for seg in props.get('segments') or [])
    by_beat: dict[str, list[tuple]] = {}

    def drawn(sample_box, beat, frame) -> list[tuple]:
        """His face on this frame, as each box his take is drawn in then puts it (a window move: both ends of it)."""
        source = spec_beats.get(beat['id'], beat)
        box = take_box(mode, aspect, source, layout, windowed=windowed, placement=placement)
        if box is None:
            return []
        split = source.get('layout') == 'SPLIT' and box == SPLIT_CAMERA
        window = windowed and box == WINDOW_BOX[aspect]
        lift = FACE_LIFT if aspect == '9:16' and not cropped and not split and not window else 1.0
        out = [to_frame(sample_box, box, take_frame, lift, position_y=split_position(source) if split else 0.5)]
        index = props['beats'].index(beat)
        if windowed and index > 0 and frame < beat['fromFrame'] + WINDOW_MOVE_FRAMES:
            # The take is still moving from the previous beat's box: keep where it came from clear as well.
            before = take_box(mode, aspect, spec_beats.get(props['beats'][index - 1]['id'], props['beats'][index - 1]),
                              layout, windowed=True)
            if before is not None and before != box:
                lifted = FACE_LIFT if aspect == '9:16' and not cropped and before != WINDOW_BOX[aspect] else 1.0
                out.append(to_frame(sample_box, before, take_frame, lifted))
        return out

    for take, samples in tracks.items():
        for sample in samples:
            for t in cut_times(float(sample['t']), take, edl, cut_take):
                frame = round(t * FPS)
                beat = next((b for b in props['beats'] if b['fromFrame'] <= frame < b['toFrame']), None)
                if beat is None:
                    continue
                for face in drawn(sample['box'], beat, frame):
                    box = take_box(mode, aspect, spec_beats.get(beat['id'], beat), layout, windowed=windowed,
                                   placement=placement)
                    # An impact push (props.impact, velib/impact.py) grows his face about its eyes on these frames: the
                    # keep-out grows with it, so nothing is drawn where the pushed face reaches.
                    hit = impact.hit_at(props.get('impact'), frame)
                    if hit is not None and face[2] > 0:
                        scale = impact.scale_at(props['impact'], frame)
                        x, y, w, h = impact.scaled_box(face, (box[0] + hit['originX'], box[1] + hit['originY']), scale)
                        face = (int(x), int(y), int(w), int(h))
                    by_beat.setdefault(beat['id'], []).append(face)
    out = {}
    for beat_id, faces in by_beat.items():
        keep = _union(faces)
        if keep is not None:
            out[beat_id] = keep
    return out


def apply(props: dict, spec: dict, cut_id: str, *, edl: dict | None, tracks: dict[str, list[dict]] | None,
          take_frame: dict | None, record: dict | None = None) -> tuple[list[str], dict]:
    """Write faceKeepOut on every beat that shows his take and refuse what meets it. Returns (problems, report). `record`
    is the subject matte's record, which a depth caption's behind line needs to cross his head (behind_refusal)."""
    if not tracks:
        return [], {'source': 'missing', 'beats': 0}
    aspect = props['aspect']
    layout = props.get('layout') or {}
    mode = layout.get('mode')
    spec_beats = {b['id']: b for b in spec['cuts'][cut_id]['beats']}
    objects = {o['obj']: o for o in spec.get('objects', [])}
    keeps = beat_keeps(props, spec, cut_id, edl=edl, tracks=tracks, take_frame=take_frame)
    placement = props.get('captionPlacement')
    windowed = has_window(props['beats'])
    problems = []
    for beat in props['beats']:
        keep = keeps.get(beat['id'])
        if keep is None:
            continue
        beat['faceKeepOut'] = dict(zip(('left', 'top', 'width', 'height'), keep))
        source = spec_beats.get(beat['id'], {})
        # A SPLIT or WINDOW beat keeps its own lock (kit/staging.ts staged()): its devices are not in the staging's region.
        locked = windowed or (source.get('layout') or beat.get('layout')) in ('SPLIT', 'WINDOW')
        staged = None if locked else geometry(mode, aspect, layout, placement)
        if staged is not None:
            _take, panel = staged[0], staged[2]
            drawn = region(mode, aspect, layout, bool(props.get('matte')), placement)
            devices = [u for u in source.get('uses', []) if u in objects and objects[u]['device'] != 'stamp']
            if devices and drawn[3] <= 0:
                problems.append(f"face.keep_out beat {beat['id']}: the {mode} staging leaves the devices no room here (its region "
                                f'{drawn} is cut to nothing by the caption band above his head); the devices are never drawn '
                                'over him: drop them from the beat or move the captions')
                continue
            lines = depth_lines(props, beat) if devices else []
            met = [line for line in lines if overlap(drawn, line[2])]
            if met:
                moved = device_band(drawn, lines, len(devices), aspect)
                if moved is None:
                    role, words, line_box = met[0]
                    problems.append(f"face.keep_out beat {beat['id']}: the devices' region {drawn} on the {mode} staging meets "
                                    f'the {role} line "{words}" of the depth caption at {line_box}, and no band of the region '
                                    f'clear of its lines holds {len(devices)} device(s); a device is never drawn over a depth '
                                    'line: shorten the pages or drop a device from the beat')
                    continue
                beat['deviceRegion'] = dict(zip(('left', 'top', 'width', 'height'), moved))
                drawn = moved
            if devices and overlap(drawn, keep):
                problems.append(f"face.keep_out beat {beat['id']}: the devices' region {drawn} on the {mode} staging meets his "
                                f'face {keep}')
            if source.get('backdrop') and overlap(panel, keep):
                problems.append(f"face.keep_out beat {beat['id']}: the {mode} panel and its backdrop {panel} meet his face {keep}")
        for page in props.get('captions', []):
            if page['toFrame'] <= beat['fromFrame'] or page['fromFrame'] >= beat['toFrame']:
                continue
            found = None
            for role, box in caption_boxes(props, page, beat):
                if not overlap(box, keep):
                    continue
                words = ' '.join(w['text'] for w in page.get('words', []))
                if role == 'caption':
                    found = f"face.keep_out beat {beat['id']}: the caption \"{words}\" at {tuple(box)} meets his face {keep}"
                elif role != 'behind':
                    found = (f"face.keep_out beat {beat['id']}: the {role} words of the caption \"{words}\" at {tuple(box)} "
                             f'meet his face {keep}; only the line behind him may cross his head')
                else:
                    why = behind_refusal(props, page, box, keep, record, take_frame)
                    if why:
                        found = (f"face.keep_out beat {beat['id']}: the line behind him in the caption \"{words}\" at "
                                 f'{tuple(box)} meets his face {keep} and may not cross his head: {why}')
                if found:
                    break
            if found:
                problems.append(found)
                break
    return problems, {'source': ', '.join(f'faces.{t}.json' for t in sorted(tracks)), 'beats': len(keeps)}
