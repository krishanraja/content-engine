"""Class, minimalism and visual impact (config/ve/harmony.json): the captions, the motion and the pictures of a cut
work together. Krish, 1 Dec 2026: "not a sheperds pie of crap (huge caption animations with 3D visuals on top etc)".

Two rules, read from the spec alone:
- one_loud_thing: a loud caption style never shares a cut with a heavy picture (a 3D, photoreal or full-frame device, a
  heavy motion style, or a generated plate look of its own);
- one_heavy_a_beat: at most one heavy device on a beat."""
from __future__ import annotations

from .common import CONFIG, load_json


def table() -> dict:
    return load_json(CONFIG / 'harmony.json')


def binds(spec: dict, cfg: dict | None = None) -> bool:
    day = spec.get('publish_day')
    return not day or day >= (cfg or table())['binds_from']


def caption_weight(theme: str | None, cfg: dict | None = None) -> str | None:
    """quiet, loud, or None for no picked style (the house build). A picked style the table does not weigh is refused."""
    if not theme:
        return None
    caps = (cfg or table())['captions']
    for weight in ('quiet', 'loud'):
        if theme in caps[weight]:
            return weight
    raise ValueError(f'caption style {theme!r} has no weight in config/ve/harmony.json; weigh it quiet or loud')


def heavy_reasons(spec: dict, cut_id: str, cfg: dict | None = None) -> list[str]:
    """What makes a cut's pictures heavy, in words."""
    cfg = cfg or table()
    style = spec.get('style') or {}
    out = []
    module = (style.get('motion') or {}).get('module')
    if module in cfg['visuals']['heavy_motion']:
        out.append(f'its motion style {module}')
    look = (style.get('plates') or {}).get('look')
    if look and look != load_json(CONFIG / 'plate-looks.json')['default']:
        out.append(f'its plate look {look}')
    objects = {o['obj']: o['device'] for o in spec.get('objects', [])}
    heavy = cfg['visuals']['heavy_devices']
    used = sorted({objects[u] for beat in spec['cuts'][cut_id]['beats'] for u in beat.get('uses', [])
                   if objects.get(u) in heavy})
    if used:
        out.append('the device' + ('s ' if len(used) > 1 else ' ') + ', '.join(used))
    return out


def check(spec: dict, cfg: dict | None = None) -> list[str]:
    cfg = cfg or table()
    out = []
    theme = ((spec.get('style') or {}).get('captions') or {}).get('theme')
    weight = caption_weight(theme, cfg)
    objects = {o['obj']: o['device'] for o in spec.get('objects', [])}
    heavy = cfg['visuals']['heavy_devices']
    for cut_id, cut in spec['cuts'].items():
        reasons = heavy_reasons(spec, cut_id, cfg)
        if weight == 'loud' and reasons:
            out.append(f'harmony.one_loud_thing cuts.{cut_id}: the loud caption style {theme} sits on heavy pictures '
                       f'({"; ".join(reasons)}). Krish, 1 Dec 2026: "not a sheperds pie of crap (huge caption animations '
                       f'with 3D visuals on top etc)"; pick a quiet caption style ({", ".join(cfg["captions"]["quiet"][:4])}, ...) '
                       'or light pictures')
        for i, beat in enumerate(cut['beats']):
            many = [objects[u] for u in beat.get('uses', []) if objects.get(u) in heavy]
            if len(many) > 1:
                out.append(f'harmony.one_heavy_a_beat cuts.{cut_id}.beats.{i}: beat {beat["id"]} shows {len(many)} heavy '
                           f'pictures ({", ".join(many)}); one hero picture at a time')
    return out


def lints(spec: dict) -> list[str]:
    cfg = table()
    return check(spec, cfg) if binds(spec, cfg) else []
