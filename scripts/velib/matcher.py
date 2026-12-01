"""Automatic matching: one video-type key, what the take is like, and the recipe that fits both (roadmap Steps 2 to 4,
1 Dec 2026; Krish: "a bulletproof set of templated capabilities for all video styles that get automatically matched
based on what type of video it is producing", and "Ensure everything in this session is at the explicit service of the
durable permanent engine").

- classify(spec): the key {content, series, cuts, source} from config/ve/video-types.json, or the missing field named.
- takeprobe(ve_dir, take): framing (wide, close or walk, measured from his face track) and, when the take's file is at
  hand, the ground (pale or dark, from its pixels).
- match(spec, ...): every recipe Krish rated or approved (floor.rated) that fits the key and the take (its `fits`) and
  passes the harmony rules (velib/harmony.py) with its own captions and motion, ranked by his rating, then the one used
  least recently (so pieces do not all look the same), then by id. Same inputs, same pick. With none, the fallback
  recipe (just-him-clean: his take, his caption face, the classy finish, no devices; approved by Krish, 1 Dec 2026), named as such.

It proposes; it writes style.recipe only with --write, and his override is the spec's own style.recipe."""
from __future__ import annotations

import json
import statistics
import subprocess
from pathlib import Path

import numpy as np

from .common import CONFIG, ROOT, load_json

FALLBACK = 'just-him-clean'
RECIPES = CONFIG / 'recipes'


def types() -> dict:
    return load_json(CONFIG / 'video-types.json')


def story_types() -> list[str]:
    return list(load_json(ROOT / 'config' / 'story-score.json')['types'])


def classify(spec: dict) -> tuple[dict, list[str]]:
    """The video-type key and the problems that leave it incomplete (each names the missing field)."""
    cfg = types()
    problems = []
    series = (spec.get('brand') or {}).get('series')
    content = (spec.get('style') or {}).get('content') or cfg['content']['series_default'].get(series or '')
    if not content:
        problems.append('classify: no story type; a piece with no series names it in style.content '
                        f'({", ".join(story_types())})')
    elif content not in story_types():
        problems.append(f'classify: style.content {content!r} is not a story type in config/story-score.json')
    cuts = {}
    for cut_id, cut in (spec.get('cuts') or {}).items():
        kind = next((k for k, v in cfg['cuts'].items() if v['aspect'] == cut.get('aspect')), None)
        if kind is None:
            problems.append(f'classify: cut {cut_id} has aspect {cut.get("aspect")!r}, which is no cut kind in config/ve/video-types.json')
        cuts[cut_id] = kind
    takes = any(cut.get('take') for cut in (spec.get('cuts') or {}).values())
    voice = any(a.get('kind') == 'voice' for a in spec.get('assets') or [])
    source = ('voiceover' if spec.get('format') == 'voice-led-pictures' or (voice and not takes)
              else 'take' if takes else 'no_face')
    return {'content': content, 'series': series, 'cuts': cuts, 'source': source}, problems


def _boxes(ve_dir: Path, take: str) -> list[list[float]]:
    path = Path(ve_dir) / f'faces.{take}.json'
    if not path.is_file():
        return []
    return [b['box'] for b in load_json(path).get('boxes') or [] if b.get('box') and len(b['box']) == 4]


def _ground(take_file: Path, boxes: list[list[float]]) -> str | None:
    """pale or dark: the take's wall beside and above his face on five frames, read as caption_tone reads a ground."""
    from . import caption_tone  # noqa: PLC0415
    try:
        out = subprocess.run(['ffmpeg', '-v', 'error', '-i', str(take_file), '-vf', 'fps=1/2,scale=108:192,format=gray',
                              '-frames:v', '5', '-f', 'rawvideo', '-'], capture_output=True, check=True, timeout=120).stdout
    except (OSError, subprocess.SubprocessError):
        return None
    frames = np.frombuffer(out, dtype=np.uint8)
    if frames.size < 108 * 192:
        return None
    frames = frames[: frames.size // (108 * 192) * 108 * 192].reshape(-1, 192, 108).astype(np.float64)
    top = 0.12
    if boxes:
        top = max(0.05, min(0.3, statistics.median(b[1] for b in boxes)))
    wall = frames[:, : int(192 * top), :] / 255.0
    luminance = np.where(wall <= 0.04045, wall / 12.92, ((wall + 0.055) / 1.055) ** 2.4)
    tone, _cream, _ink = caption_tone.choose(luminance)
    return 'pale' if tone == 'ink' else 'dark'


def takeprobe(ve_dir: Path, take: str, take_file: Path | None = None) -> dict:
    """What the take is like: framing (wide, close or walk) from his face track, and its ground when the file is at hand."""
    from . import keepout  # noqa: PLC0415
    boxes = _boxes(ve_dir, take)
    framing = keepout.framing([{'box': b} for b in boxes]) if boxes else 'wide'
    centres = [b[1] + b[3] / 2 for b in boxes]
    y_sd = round(statistics.pstdev(centres), 4) if len(centres) > 1 else 0.0
    points = [(b[0] + b[2] / 2, b[1] + b[3] / 2) for b in boxes]
    jumps = [((x1 - x0) ** 2 + (y1 - y0) ** 2) ** 0.5 for (x0, y0), (x1, y1) in zip(points, points[1:])]
    jump = round(statistics.median(jumps), 4) if jumps else 0.0
    cfg = types()['framing']
    if (framing == 'close' and y_sd >= cfg['walk_face_y_sd']) or jump >= cfg['shake_face_jump']:
        framing = 'walk'   # a walk-and-talk, or a take that shakes like one
    return {'take': take, 'faces': len(boxes), 'framing': framing,
            'face_height': round(statistics.median(b[3] for b in boxes), 3) if boxes else None, 'face_y_sd': y_sd,
            'face_jump': jump,
            'ground': _ground(take_file, boxes) if take_file and Path(take_file).is_file() else None}


def recipes() -> dict[str, dict]:
    from .retirement import registry  # noqa: PLC0415
    retired = registry()
    return {p.stem: load_json(p) for p in sorted(RECIPES.glob('*.json')) if ('recipe', p.stem) not in retired}


def score(r: dict) -> float:
    rating = r.get('rated') or {}
    if rating.get('approved') is True:
        return 10.0
    value = rating.get('score')
    return float(value) if isinstance(value, (int, float)) and not isinstance(value, bool) else 0.0


def misfits(r: dict, key: dict, probes: dict[str, dict]) -> list[str]:
    """Why a recipe does not fit this key and these takes; empty when it fits."""
    fits = r.get('fits') or {}
    out = []
    content = fits.get('content') or ['*']
    if '*' not in content and key.get('content') not in content:
        out.append(f'its stories are {", ".join(content)}, not {key.get("content")}')
    if key.get('source') not in (fits.get('sources') or []):
        out.append(f'it draws {", ".join(fits.get("sources") or ["nothing"])}, not {key.get("source")}')
    for cut_id, kind in (key.get('cuts') or {}).items():
        if kind not in (fits.get('cuts') or []):
            out.append(f'it has no {kind} cut ({cut_id})')
    for take, probe in probes.items():
        if probe.get('framing') not in (fits.get('framing') or []):
            out.append(f'it does not frame a {probe.get("framing")} take ({take})')
        if probe.get('ground') and probe['ground'] not in (fits.get('ground') or []):
            out.append(f'it does not sit on a {probe["ground"]} ground ({take})')
    return out


def _trial(spec: dict, r: dict) -> dict:
    trial = json.loads(json.dumps(spec))
    style = trial.setdefault('style', {})
    if (r.get('captions') or {}).get('theme'):
        style['captions'] = {'theme': r['captions']['theme'], 'reason': 'recipe'}
    if r.get('motion'):
        style['motion'] = {'module': r['motion'], 'reason': 'recipe'}
    else:
        style.pop('motion', None)
    return trial


def history(root: Path | None = None) -> dict[str, str]:
    """When each recipe was last used: the latest publish_day of a piece whose spec names it (docs/plans)."""
    last: dict[str, str] = {}
    for path in sorted(Path(root or ROOT / 'docs' / 'plans').glob('*/**/*.json')):
        if path.name not in ('spec.json', 'creative-direction.json'):
            continue
        try:
            spec = json.loads(path.read_text(encoding='utf-8'))
        except (OSError, ValueError):
            continue
        name = (spec.get('style') or {}).get('recipe') if isinstance(spec, dict) else None
        day = str(spec.get('publish_day') or '') if isinstance(spec, dict) else ''
        if name and day > last.get(name, ''):
            last[name] = day
    return last


def match(spec: dict, probes: dict[str, dict], *, used: dict[str, str] | None = None,
          bank: dict[str, dict] | None = None) -> dict:
    """The pick, its reason, every candidate ranked and every recipe refused with why. Deterministic."""
    from . import floor, harmony  # noqa: PLC0415
    from .lint import motion_not_drawable  # noqa: PLC0415
    key, problems = classify(spec)
    bank = recipes() if bank is None else bank
    used = history() if used is None else used
    ranked, refused = [], []
    for rid, r in bank.items():
        if rid == FALLBACK:
            continue
        why = [] if floor.rated(r) else ['Krish has not rated or approved it']
        why += misfits(r, key, probes)
        if not why:
            trial = _trial(spec, r)
            try:
                why += [p.split(': ', 1)[-1] for p in harmony.check(trial)]
            except ValueError as error:
                why.append(str(error))
            # Never a recipe whose motion the engine cannot draw yet (ve lint motion.not_drawable).
            why += [p.split(': ', 1)[-1] for p in motion_not_drawable(trial)]
        if why:
            refused.append({'recipe': rid, 'why': why})
        else:
            ranked.append({'recipe': rid, 'score': score(r), 'last_used': used.get(rid) or None})
    ranked.sort(key=lambda c: (-c['score'], c['last_used'] or '', c['recipe']))
    if problems:
        pick, reason = None, '; '.join(problems)
    elif ranked:
        top = ranked[0]
        pick = top['recipe']
        reason = (f'fits {key["content"]} from {key["source"]} on '
                  f'{", ".join(sorted(set(key["cuts"].values())))}, the takes framed '
                  f'{", ".join(sorted({p["framing"] for p in probes.values()})) or "wide"}; rated {top["score"]:g}, '
                  + (f'last used {top["last_used"]}' if top['last_used'] else 'not used yet'))
    elif FALLBACK in bank and not misfits(bank[FALLBACK], key, probes):
        pick = FALLBACK
        reason = 'no rated recipe fits this video and take, so the fallback: his take, his caption face, no devices'
    else:
        # The fallback is his own take; a video without his face has nothing it can fall back to, so it is refused by name.
        pick = None
        reason = (f'no rated recipe draws a {key["source"].replace("_", " ")} video on '
                  f'{", ".join(sorted(set(key["cuts"].values())))}, and the fallback needs his take: rate a recipe for it')
    return {'key': key, 'probes': probes, 'pick': pick, 'reason': reason, 'fallback': pick == FALLBACK,
            'ranked': ranked, 'refused': refused, 'problems': problems}


BANK = CONFIG / 'recipe-bank.json'


def bank_index() -> dict:
    """The recipes the board offers (config/ve/recipe-bank.json, generated from config/ve/recipes): every recipe not
    retired, its name, one line, whether Krish rated or approved it, and what it fits. The board reads this file, never
    the recipes folder, so the TypeScript side and ve agree; tests/ve_match_test.py fails when it is stale."""
    from . import floor  # noqa: PLC0415
    from .lint import motion_not_drawable  # noqa: PLC0415
    return {'schema': 've-recipe-bank/1',
            'about': 'Generated by `python scripts/ve.py match --bank` from config/ve/recipes (velib/matcher.py bank_index); '
                     'never edited by hand. The board\'s template pick lists the rated ones (contract 1.36.0).',
            'recipes': [{'id': rid, 'name': r.get('name') or rid, 'line': r.get('description') or '', 'rated': floor.rated(r),
                         # ready: ve can draw its motion now (ve lint motion.not_drawable); the board marks the rest
                         # "not ready yet" and refuses a pick of one, as it does a motion style.
                         'ready': not motion_not_drawable({'style': {'motion': {'module': r['motion']}}} if r.get('motion') else {}),
                         'fallback': bool(r.get('fallback')), 'fits': {k: v for k, v in (r.get('fits') or {}).items() if k != 'why'}}
                        for rid, r in recipes().items()]}


def write_bank(path: Path | None = None) -> Path:
    path = Path(path or BANK)
    path.write_text(json.dumps(bank_index(), indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    return path


def board_pick(directory: Path, call=None) -> tuple[str | None, str]:
    """His template pick on the board (content_ideas.meta.style.recipe, read through the making route as velib/gates.py
    reads his gates): (recipe or None, where it came from). NOT CHECKED, in those words, when the piece has no id or the
    engine cannot be read; never a guess."""
    from . import gates  # noqa: PLC0415
    uuid = gates.piece_uuid(Path(directory))
    if not uuid:
        return None, 'NOT CHECKED: the piece folder names no content_ideas id (post.json piece_id)'
    try:
        status, text = (call or gates._engine_call)('GET', f'/api/content-ideas/{uuid}/making', None)
        data = json.loads(text) if isinstance(text, str) else text
    except Exception as error:  # noqa: BLE001 - no key, no network, a timeout: all mean NOT CHECKED
        return None, f'NOT CHECKED: {str(error).splitlines()[0] if str(error) else type(error).__name__}'
    if status != 200 or not isinstance(data, dict):
        return None, f'NOT CHECKED: the engine answered {status}'
    style = data.get('style') if isinstance(data.get('style'), dict) else {}
    pick = style.get('recipe')
    return (pick if isinstance(pick, str) and pick else None), 'the board'
