"""Depth captions: each caption page split into roles, one behind his head and the rest in front (Krish's references,
29 Nov 2026: "FIX YOUR / VERTICAL framing" and "THE OUTCOME THAT THEY / fear / MOST").

Three caption themes, on anchor and canvas only and only with the subject matte (compile refuses anything else):

- depth-split: the first half of the page's words behind him in big Anton capitals at the height of his hair, the rest
  in front, lower, in Anton under his chin;
- depth-dek: every word but the last behind him in Anton, the last word in front, lower, in Fraunces italic (`hero`);
- depth-chip: the leading small words as a kicker in Archivo capitals above the hero, the hero word (the emphasised one,
  else the longest) huge in Fraunces italic, behind his head when it crosses it (`behind`) and in front when it does
  not (`hero`), and the words after it as a chip (`tag`, Archivo 900 on a rounded rectangle in the channel colour).

Compile writes each page's roles as `page.depth = {role: {words, box}}`, boxes in output frame pixels, sized from the
house faces' own advance widths (apps/renderer/src/house/metrics.ts) and placed from his head over the page's frames
(depth.head_of on the matte) and his face keep-out (keepout.beat_keeps). The renderer draws the behind role between his
take and his matted subject and every other role in front. keepout.py holds every front role to the face rule and lets
only the behind line cross his face box, under config/ve/depth-captions.json's rules (keepout.behind_refusal). Every
number is a row in that file.
"""
from __future__ import annotations

import math
import re

from .common import CONFIG, ROOT, load_json

FRAME = {'9:16': (1080, 1920), '16:9': (1920, 1080)}
_METRICS: dict | None = None


def settings() -> dict:
    return load_json(CONFIG / 'depth-captions.json')


def themes() -> tuple[str, ...]:
    return tuple(settings()['themes'])


def is_depth(theme: str | None) -> bool:
    return bool(theme) and theme in themes()


def metrics() -> dict[str, dict[str, int]]:
    """Every house face's advance widths (thousandths of an em), read from the renderer's own table."""
    global _METRICS
    if _METRICS is None:
        text = (ROOT / 'apps' / 'renderer' / 'src' / 'house' / 'metrics.ts').read_text(encoding='utf-8')
        line = next(l for l in text.splitlines() if l.startswith('const CHARACTERS = '))
        chars = line[len("const CHARACTERS = '"):-1].replace("\\'", "'").replace('\\\\', '\\')
        _METRICS = {name: dict(zip(chars, (int(n) for n in row.split(','))))
                    for name, row in re.findall(r'(\w+): \[([0-9, ]+)\]', text)}
    return _METRICS


def clean(text) -> str:
    return re.sub(r'[,.;:]+$', '', str(text))   # captions/kit.ts clean


def said_case(text: str) -> str:
    """A word as the caption face sets it: lower case, an acronym ("AI") and "I" keeping their capitals
    (captions/styles/outfit-quiet.tsx quietCase)."""
    word = clean(text)
    letters = re.sub(r"[^A-Za-z0-9']", '', word)
    if re.fullmatch(r"[A-Z0-9]{2,}[a-z']*", letters) or re.match(r"I($|')", word):
        return word
    return word.lower()


def face_text(face: str, text: str, cfg: dict | None = None) -> str:
    if face == 'fraunces_italic':
        return text
    case = ((cfg or settings())['faces'].get(face) or {}).get('case')
    if case == 'said':
        return ' '.join(said_case(w) for w in text.split(' '))
    return text.upper()


def role_face(theme: str, role_key: str, cfg: dict | None = None) -> str:
    """The face a theme sets a role in: its theme_faces entry, else the role's own."""
    cfg = cfg or settings()
    return ((cfg.get('theme_faces') or {}).get(theme) or {}).get(role_key) or cfg['roles'][role_key]['face']


# The hero score of captions/kit.ts heroScore, word for word, so compile and the renderer pick the same key word.
_STOP = set(('the a an and or but of to in on at for with from by as it its is was are were be been being have has had '
             'should would could will can may might must do does did they them their we our you your i me my he she his her him '
             'that this these those there here just so very really then than if when what which who how about into over up down '
             'out all some any more most much many also too even still only').split())
_REVERSAL = re.compile(r"n't$|^(no|never|not|none|nothing|nobody|without|instead|yet)$", re.I)


def hero_score(texts: list[str], swipe_index: int | None, i: int) -> int:
    raw = clean(texts[i])
    w = raw.lower()
    s = 0
    stop = w in _STOP
    if re.search(r'\d', raw):
        s += 5
    elif not stop and len(w) >= 4:
        s += 2
    if _REVERSAL.search(w):
        s += 5
    if swipe_index == i:
        s += 2
    if len(raw) <= 10:
        s += 1
    if stop and not _REVERSAL.search(w):
        s -= 3
    return s


def hero(texts: list[str], swipe_index: int | None = None) -> int:
    """captions/kit.ts hero: the highest score of 4 or more, the later word on a tie; -1 when none."""
    best, best_score = -1, -10 ** 9
    for i in range(len(texts)):
        score = hero_score(texts, swipe_index, i)
        if score >= 4 and score >= best_score:
            best, best_score = i, score
    return best


def key_word(texts: list[str], swipe_index: int | None = None) -> int:
    """The page's key word (outfit-quiet quietKey): its emphasis, else its hero, else -1."""
    if swipe_index is not None and 0 <= swipe_index < len(texts):
        return swipe_index
    return hero(texts, swipe_index)


def never_behind(texts: list[str], swipe_index: int | None = None) -> set[int]:
    """The words never set behind his head: the key word and any word with a digit (depth-captions.json key_never_behind)."""
    out = {i for i, t in enumerate(texts) if re.search(r'\d', t)}
    k = key_word(texts, swipe_index)
    if k >= 0:
        out.add(k)
    return out


def text_width(face: str, text: str, size: float, tracking_em: float = 0.0, cfg: dict | None = None) -> float:
    cfg = cfg or settings()
    spec = cfg['faces'][face]
    table = metrics()[spec['metrics']]
    shown = face_text(face, text, cfg)
    per = sum(table.get(ch, 560) for ch in shown) / 1000 * spec.get('italic_scale', 1.0)
    return per * size + tracking_em * size * max(0, len(shown) - 1)


# ------------------------------------------------------------------------------------------------------------ roles

def split(theme: str, texts: list[str], swipe_index: int | None = None) -> dict[str, list[int]]:
    """Which word indices of a page go to which role, before placement (depth-chip's hero is `hero` here)."""
    n = len(texts)
    if n == 0:
        return {}
    if theme == 'depth-split':
        cut = math.ceil(n / 2)
        if settings().get('key_never_behind'):
            # The key word and any number are never behind him: the cut moves left of the first of them.
            kept = never_behind(texts, swipe_index)
            if kept:
                cut = min(cut, min(kept))
        return {k: v for k, v in (('behind', list(range(cut))), ('front', list(range(cut, n)))) if v}
    if theme == 'depth-dek':
        return {k: v for k, v in (('behind', list(range(n - 1))), ('hero', [n - 1])) if v}
    if theme == 'depth-chip':
        if swipe_index is not None and 0 <= swipe_index < n:
            hero = swipe_index
        else:
            pool = range(n - 1) if n > 1 else range(n)
            hero = max(pool, key=lambda i: (len(clean(texts[i])), -i))
        return {k: v for k, v in (('kicker', list(range(hero))), ('hero', [hero]), ('tag', list(range(hero + 1, n)))) if v}
    raise ValueError(f'{theme} is not a depth caption theme')


def _box(x, y, w, h) -> dict:
    return {'left': round(x), 'top': round(y), 'width': round(w), 'height': round(h)}


def _tuple(box: dict) -> tuple:
    return (box['left'], box['top'], box['width'], box['height'])


def _fit(face: str, text: str, role: dict, aspect: str, usable: float, cfg: dict, cap: float | None = None) -> float:
    """The largest size the role's face may take for this text inside the usable width (and under `cap`), never past its
    max; under its min the text is too long for a depth line."""
    per = text_width(face, text, 1.0, role.get('tracking_em', 0.0), cfg)
    size = min(role['max_size'][aspect], usable / max(per, 1e-6))
    if cap is not None:
        size = min(size, cap)
    return size


def place(theme: str, texts: list[str], swipe_index: int | None, aspect: str, head: dict, keep: tuple | None,
          cfg: dict | None = None, behind_ok=None, eye_y: float | None = None) -> tuple[dict, list[str]]:
    """The roles of one page with their boxes, and the problems placing them. `head` is depth.head_of over the page's
    frames, `keep` the face keep-out over them. `behind_ok(box) -> reason or None` is the keep-out's behind rule: a behind
    line it refuses at cap height is lifted clear above his face box when there is room, else left for the keep-out to
    name."""
    cfg = cfg or settings()
    width, height = FRAME[aspect]
    margin = cfg['margin_px'][aspect]
    usable = width - 2 * margin
    safe_top, safe_bottom = cfg['safe_top'][aspect], cfg['safe_bottom'][aspect]
    roles_cfg = cfg['roles']
    head_h = max(1.0, (head['centreY'] - head['top']) / cfg['head_height_from_centre'])
    chin = head['top'] + head_h
    cx = (head['left'] + head['right']) / 2
    face = keep or (head['left'], head['top'] + 0.2 * head_h, head['right'] - head['left'], 0.8 * head_h)
    # `eye_y`: the highest eye line of the beats under the page (keepout.behind_refusal holds the line to each beat's own
    # face box, and the union of a moving head's boxes puts its eye line lower than the highest one).
    eye = face[1] + cfg['eye_line'] * face[3] if eye_y is None else eye_y
    head_box = (head['left'], head['top'], head['right'] - head['left'], chin - head['top'])
    below = max(chin, face[1] + face[3])
    words = [clean(t) for t in texts]
    problems: list[str] = []
    out: dict = {}

    def x_for(w):
        return min(max(cx - w / 2, margin), width - margin - w)

    def line(role_key, face_key, idx, top_floor=safe_top):
        """A line whose bottom sits just above his eye line (behind, or the chip's hero)."""
        role = roles_cfg[role_key]
        text = ' '.join(words[i] for i in idx)
        bottom = eye - role['eye_gap_px']
        size = _fit(face_key, text, role, aspect, usable, cfg, (bottom - top_floor) / role['line_height'])
        if size < role['min_size'][aspect]:
            problems.append(f'"{text}" does not fit as a depth line above his eye line (at most {size:.0f} px, at least '
                            f'{role["min_size"][aspect]} px): shorten the page')
            size = role['min_size'][aspect]
        w, h = text_width(face_key, text, size, 0.0, cfg), size * role['line_height']
        box = _box(x_for(w), bottom - h, w, h)
        if behind_ok is not None and keep is not None and _overlap(_tuple(box), keep) and behind_ok(_tuple(box)):
            lifted_bottom = keep[1] - role['eye_gap_px']
            if lifted_bottom - h >= top_floor:
                box = _box(x_for(w), lifted_bottom - h, w, h)
        return box, size

    def spans_of(face_key, idx, box, size):
        """(word, x0, x1) of each word of a line set in its box, from the face's advance widths."""
        out_spans, x = [], box['left']
        space = text_width(face_key, ' ', size, 0.0, cfg)
        for i in idx:
            w = text_width(face_key, words[i], size, 0.0, cfg)
            out_spans.append((words[i], x, x + w))
            x += w + space
        return out_spans

    def behind_line(face_key, idx):
        """The line behind him, clear space first (depth-captions.json clear_gap_px; Krish, 30 Nov 2026: "considering how
        much space there is to work with"): fully above his hair when it fits there at min_size or more; else its bottom
        a little onto his hair (max_edge_overlap); else down to his eye line; the last two only when the keep-out's
        behind rule, per word, lets it. None when no place reads, and the page then goes in front."""
        role = roles_cfg['behind']
        text = ' '.join(words[i] for i in idx)
        gap, edge = cfg.get('clear_gap_px', 16), cfg.get('max_edge_overlap', 0.0)
        bottoms = [('clear', head['top'] - gap), ('edge', None), ('eye', eye - role['eye_gap_px'])]
        for kind, bottom in bottoms:
            if kind == 'edge':
                probe = _fit(face_key, text, role, aspect, usable, cfg, (head['top'] - safe_top) / role['line_height'])
                bottom = head['top'] + edge * probe * role['line_height']
            size = _fit(face_key, text, role, aspect, usable, cfg, (bottom - safe_top) / role['line_height'])
            if size < role['min_size'][aspect]:
                continue
            w, h = text_width(face_key, text, size, 0.0, cfg), size * role['line_height']
            box = _box(x_for(w), bottom - h, w, h)
            if kind == 'clear' or behind_ok is None:
                return box
            if behind_ok(_tuple(box), spans_of(face_key, idx, box, size)) is None:
                return box
        return None

    def low(role_key, face_key, idx):
        """A line in front, lower: under his chin, over his chest."""
        role = roles_cfg[role_key]
        text = ' '.join(words[i] for i in idx)
        top = below + role['gap_px']
        size = _fit(face_key, text, role, aspect, usable, cfg, (safe_bottom - top) / role['line_height'])
        if size < role['min_size'][aspect]:
            problems.append(f'"{text}" does not fit in front under his chin (at most {size:.0f} px, at least '
                            f'{role["min_size"][aspect]} px): shorten the page')
            size = role['min_size'][aspect]
        w, h = text_width(face_key, text, size, 0.0, cfg), size * role['line_height']
        return _box(x_for(w), top, w, h)

    def lockup_above(idx_b, idx_f):
        """depth-split as one lock-up (Krish, 1 Dec 2026: "I dont like it when different parts of a sentence are
        physically so far apart from one another"): the behind half and the front half stacked, max_line_gap_px apart,
        both in the clear space above his hair. None when they do not both fit there at their roles' min sizes."""
        rb, rf = roles_cfg['behind'], roles_cfg['front']
        fb, ff = role_face(theme, 'behind', cfg), role_face(theme, 'front', cfg)
        tb, tf = ' '.join(words[i] for i in idx_b), ' '.join(words[i] for i in idx_f)
        bottom = head['top'] - cfg.get('clear_gap_px', 16)
        room = bottom - safe_top
        sb = _fit(fb, tb, rb, aspect, usable, cfg)
        sf = _fit(ff, tf, rf, aspect, usable, cfg)
        gap = cfg['max_line_gap_px'][aspect]
        tall = sb * rb['line_height'] + gap + sf * rf['line_height']
        if tall > room:
            scale = (room - gap) / max(1e-6, tall - gap)
            sb, sf = sb * scale, sf * scale
        if sb < rb['min_size'][aspect] or sf < rf['min_size'][aspect]:
            return None
        hb, hf = sb * rb['line_height'], sf * rf['line_height']
        wb, wf = text_width(fb, tb, sb, 0.0, cfg), text_width(ff, tf, sf, 0.0, cfg)
        front_box = _box(x_for(wf), bottom - hf, wf, hf)
        return _box(x_for(wb), front_box['top'] - gap - hb, wb, hb), front_box

    parts = split(theme, words, swipe_index)
    if theme == 'depth-split':
        # One sentence, one lock-up: both halves above his hair, or the whole page in front under his chin. Never his
        # head between the two halves of a line (the old behind-at-the-hair, front-on-the-chest split).
        boxes = lockup_above(parts['behind'], parts['front']) if parts.get('behind') and parts.get('front') else None
        if boxes is not None:
            out['behind'] = {'words': parts['behind'], 'box': boxes[0]}
            out['front'] = {'words': parts['front'], 'box': boxes[1]}
        else:
            every = list(range(len(words)))
            out['front'] = {'words': every, 'box': low('front', role_face(theme, 'front', cfg), every)}
    elif theme == 'depth-dek':
        key = 'hero'
        if parts.get('behind'):
            box = behind_line(role_face(theme, 'behind', cfg), parts['behind'])
            if box is None:
                # Nowhere behind him reads (clear space, his hair's edge, his eye line): the whole page goes in front.
                parts = {'front': list(range(len(words)))}
                key = 'front'
            else:
                out['behind'] = {'words': parts['behind'], 'box': box}
        if parts.get(key):
            out[key] = {'words': parts[key], 'box': low(key, role_face(theme, key, cfg), parts[key])}
    else:
        kick = roles_cfg['kicker']
        kicker_h = kick['size'][aspect] * kick['line_height'] if parts.get('kicker') else 0
        floor = safe_top + (kicker_h + kick['gap_px'] if kicker_h else 0)
        hero_box, _size = line('chip_hero', roles_cfg['chip_hero']['face'], parts['hero'], floor)
        crosses = _overlap(_tuple(hero_box), head_box) or (keep is not None and _overlap(_tuple(hero_box), keep))
        out['behind' if crosses else 'hero'] = {'words': parts['hero'], 'box': hero_box}
        if parts.get('kicker'):
            text = ' '.join(words[i] for i in parts['kicker'])
            size = min(kick['size'][aspect], usable / max(text_width(kick['face'], text, 1.0, kick['tracking_em'], cfg), 1e-6))
            w, h = text_width(kick['face'], text, size, kick['tracking_em'], cfg), size * kick['line_height']
            out['kicker'] = {'words': parts['kicker'],
                             'box': _box(x_for(w), max(safe_top, hero_box['top'] - kick['gap_px'] - h), w, h)}
        if parts.get('tag'):
            tag = roles_cfg['tag']
            text = ' '.join(words[i] for i in parts['tag'])
            size = min(tag['size'][aspect],
                       (usable - 2 * tag['pad_x']) / max(text_width(tag['face'], text, 1.0, tag['tracking_em'], cfg), 1e-6))
            w = text_width(tag['face'], text, size, tag['tracking_em'], cfg) + 2 * tag['pad_x']
            h = size + 2 * tag['pad_y']
            top = min(below + tag['gap_px'], safe_bottom - h)
            out['tag'] = {'words': parts['tag'], 'box': _box(x_for(w), top, w, h)}
    return out, problems


def behind_spans(theme: str, texts: list[str], role: dict, cfg: dict | None = None) -> list[list]:
    """[word, x0, x1] of each word of a behind role, laid across its box in proportion to the face's advance widths (the
    renderer fits the line to the box), for keepout.behind_refusal's per-word rule."""
    cfg = cfg or settings()
    face = role_face(theme, 'behind', cfg)
    words = [clean(texts[i]) for i in role['words']]
    widths = [text_width(face, w, 1.0, 0.0, cfg) for w in words]
    space = text_width(face, ' ', 1.0, 0.0, cfg)
    total = sum(widths) + space * max(0, len(words) - 1)
    k = role['box']['width'] / max(total, 1e-6)
    out, x = [], role['box']['left']
    for w, width in zip(words, widths):
        out.append([w, round(x, 1), round(x + width * k, 1)])
        x += (width + space) * k
    return out


def _overlap(a, b) -> bool:
    ax, ay, aw, ah = a
    bx, by, bw, bh = b
    return min(ax + aw, bx + bw) > max(ax, bx) and min(ay + ah, by + bh) > max(ay, by)


def _union(boxes: list[tuple]) -> tuple | None:
    boxes = [b for b in boxes if b and b[2] > 0 and b[3] > 0]
    if not boxes:
        return None
    x0, y0 = min(b[0] for b in boxes), min(b[1] for b in boxes)
    x1, y1 = max(b[0] + b[2] for b in boxes), max(b[1] + b[3] for b in boxes)
    return (x0, y0, x1 - x0, y1 - y0)


# ---------------------------------------------------------------------------------------------------------- compile

def ground_tone(props: dict, box: dict) -> str:
    """What sits behind a behind line (props captions[].depth.behind.ground; captions/depth/draw.tsx behindInk): 'dark' on a
    canvas ground, and on an anchor where his take box starts below the line or fades its wall into the ink over it
    (kit/staging.ts feather, a close anchor), else 'pale', his real wall. The wall shows by the share of the line's rows
    it reaches, its fade counted linearly; under half, the ground is dark (29 Nov 2026: depth-split on a close anchor drew
    ink letters on that ink band)."""
    from . import keepout  # noqa: PLC0415
    layout = props.get('layout') or {}
    mode = layout.get('mode')
    if mode == 'canvas':
        return 'dark'
    found = keepout.geometry(mode, props['aspect'], layout, props.get('captionPlacement'))
    if found is None:
        return 'pale'
    take = found[0]
    fade = keepout.feather_top(mode, props['aspect'], layout) * take[3]
    top, bottom = box['top'], box['top'] + box['height']
    if bottom <= top:
        return 'pale'

    def shown(y: float) -> float:
        if y < take[1]:
            return 0.0
        return 1.0 if fade <= 0 else min(1.0, (y - take[1]) / fade)
    rows = range(int(top), int(bottom))
    share = sum(shown(y + 0.5) for y in rows) / max(1, len(rows))
    return 'pale' if share >= 0.5 else 'dark'


def apply(props: dict, record: dict, keeps: dict[str, tuple], take_frame: dict | None = None) -> list[str]:
    """Write page.depth on every caption page of a depth-theme cut. Returns the problems (a page with no head in the
    matte, or too long to set as depth lines)."""
    from . import depth, keepout  # noqa: PLC0415
    theme = props.get('captionTheme')
    if not is_depth(theme):
        return []
    cfg = settings()
    aspect = props['aspect']
    layout = props.get('layout') or {}
    take_w = record.get('width') or (take_frame or {}).get('width') or 1080
    take_h = record.get('height') or (take_frame or {}).get('height') or 1920
    to_frame = depth.mapper(depth.take_box(layout.get('mode'), aspect, layout, props.get('captionPlacement')), take_w, take_h, aspect)
    problems = []
    for page in props.get('captions') or []:
        texts = [w['text'] for w in page.get('words') or []]
        if not texts:
            continue
        frames = range(page['fromFrame'], page['toFrame'])
        head = depth.head_of(record, frames, to_frame, take_h)
        if head is None:
            problems.append(f'depth_captions: the matte finds no head under "{" ".join(texts)}" (frames {page["fromFrame"]} to '
                            f'{page["toFrame"]}), so nothing can be set behind him there')
            continue
        under = [keeps[b['id']] for b in props['beats']
                 if b['id'] in keeps and b['fromFrame'] < page['toFrame'] and b['toFrame'] > page['fromFrame']]
        keep = _union(under)
        eye_y = min(k[1] + cfg['eye_line'] * k[3] for k in under) if under else None

        def behind_ok(box, spans=None, page=page, keep=keep):
            return keepout.behind_refusal(props, page, box, keep, record, take_frame, spans=spans)
        roles, found = place(theme, texts, page.get('swipeIndex'), aspect, head, keep, cfg, behind_ok, eye_y)
        problems += [f'depth_captions: {p}' for p in found]
        if roles.get('behind'):
            roles['behind']['ground'] = ground_tone(props, roles['behind']['box'])
        page['depth'] = roles
    return problems
