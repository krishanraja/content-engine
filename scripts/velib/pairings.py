"""Apply one picker choice to an unsigned News Bill draft. Never copy example material from a picker."""
from __future__ import annotations

import json
import re
from pathlib import Path
from tempfile import TemporaryDirectory

import look
from . import compile as renderer, floor, grammar, harmony, lint, sfx
from .common import CONFIG, load_json
from .verdict import ve_dir


def choice(target: str, aspects: set[str]) -> tuple[dict, dict]:
    """An export identifies the pairing and the aspect previewed. Its style is a snapshot, never authority."""
    export = load_json(target) if target.lower().endswith('.json') else None
    if export is not None:
        if (not isinstance(export, dict) or export.get('schema') != 've-pairing/1'
                or set(export) - {'schema', 'id', 'aspect', 'style', 'reference'}):
            raise ValueError('expected a ve-pairing/1 export')
        if len(aspects) != 1 or export.get('aspect') != next(iter(aspects)):
            raise ValueError('export aspect does not match every cut. For both shapes, choose a compatible id.')
        target = export.get('id')
    item = next((p for p in load_json(CONFIG / 'pairings.json')['pairings'] if p['id'] == target), None)
    if not item:
        raise ValueError(f'unknown pairing {target!r}')
    layouts = item['layouts']
    if not aspects or not aspects.issubset(layouts):
        raise ValueError(f'{target} supports only these aspects: {", ".join(layouts)}')
    layout = layouts[next(iter(aspects))]
    if any(layout != layouts[a] for a in aspects):
        raise ValueError('one style cannot describe both layouts')
    reason = item['reason']
    style = {
        'look': 'news-bill', 'energy': 'calm',
        'captions': {'theme': item['theme'], 'placement': layout['placement'], 'reason': reason},
        'motion': {'module': item['motion'], 'reason': reason},
        'layout': {'mode': layout['mode'], 'reason': reason},
        'camera': {'move': 'none', 'reason': reason},
        'transitions': {'kind': 'cut', 'reason': reason},
    }
    if export is not None and export.get('style') != style:
        raise ValueError('export style differs from the current pairing. Reopen the picker or use the current id.')
    return item, style


def valid_quote(params: dict) -> bool:
    at = params.get('at')
    return (set(params) == {'quote', 'label', 'at'}
            and all(isinstance(params[k], str) and params[k].strip() for k in ('quote', 'label'))
            and isinstance(at, dict) and set(at) == {'x', 'y', 'w'}
            and all(type(n) in (int, float) and n >= 0 for n in at.values()) and at['w'] >= 300)


def evidence(spec: dict, item: dict) -> set[str]:
    """Check the actual visible cues even on excerpts. The renderer selects stat rows by label."""
    motion = item['motion']
    if motion == 'speech-only':
        return set()  # motion_lints checks every speech-only beat.
    # The band reserves part of the frame for the presenter. A voiceover master compiles no video segments.
    if spec['audio']['master'] != 'take':
        raise ValueError('The presenter band needs audio.master take. A voiceover leaves the band empty.')
    device = {'measure-line': 'kinetic_stat', 'source-fold': 'quote_card'}[motion]
    objects = {o['obj']: o for o in spec['objects']}
    datasets = {d['id']: d for d in spec['datasets']}
    drop = 'before' in item.get('stat', {})
    ghosts = set()
    verbs = load_json(CONFIG / 'devices.json')['devices'][device]['verbs']
    if len(objects) != len(spec['objects']) or len(datasets) != len(spec['datasets']):
        raise ValueError('each object and dataset needs a unique identifier')
    for cut_id, cut in spec['cuts'].items():
        if not any(b.get('shot') == 'band' and grammar.face_on(b) for b in cut['beats']):
            raise ValueError(f'{cut_id}: the presenter needs a visible band shot')
        visible = {}
        matched = False
        ids = [b['id'] for b in cut['beats']]
        for i, beat in enumerate(cut['beats']):
            for name in beat['uses']:
                if name not in objects:
                    raise ValueError(f'{cut_id}: unknown object {name}')
                span = objects[name]['persist']
                if not (span['from_beat'] in ids and span['to_beat'] in ids and
                        ids.index(span['from_beat']) <= i <= ids.index(span['to_beat'])):
                    raise ValueError(f'{cut_id}: {name} is outside its visible beat range')
            for event in sorted(beat['events'], key=lambda e: e['at_w']):
                name, verb = event['obj'], event['verb']
                obj = objects[name]
                if obj['device'] != device:
                    continue
                if name not in beat['uses']:
                    raise ValueError(f'{cut_id}: cue on {name} outside its beat')
                params = obj['params']
                if verb not in verbs:
                    raise ValueError(f'{cut_id}: {device} cannot draw {verb}')
                if verb == 'exit':
                    visible.pop(name, None)
                elif verb == 'enter':
                    visible[name] = None
                    if device == 'quote_card':
                        if not valid_quote(params):
                            raise ValueError(f'{cut_id}: quote_card needs a quote, source label and position')
                        matched = True
                elif device == 'kinetic_stat' and verb == 'count_to':
                    if name not in visible:
                        raise ValueError(f'{cut_id}: {name} needs enter before count_to')
                    data = datasets.get(obj.get('dataset'))
                    if set(params) - {'ghost'} or not isinstance(params.get('ghost', False), bool):
                        raise ValueError(f'{cut_id}: invalid kinetic_stat params')
                    if not data or not data['producer_label'].strip() or not data['unit'].strip():
                        raise ValueError(f'{cut_id}: {name} needs a sourced dataset')
                    rows = {r['label']: r['value'] for r in data['rows']}
                    label = event['to_state']
                    if label not in rows or len(rows) != len(data['rows']):
                        raise ValueError(f'{cut_id}: count_to needs an unambiguous row label in {data["id"]}')
                    value, total = rows[label], data['denominator']
                    if total is not None and not 0 <= value <= total:
                        raise ValueError(f'{cut_id}: {label} is outside the stated whole')
                    previous = visible[name]
                    if drop:
                        if previous and previous[0] < event['at_w'] and previous[1] > value and total is None:
                            ghosts.add(name)
                            matched = True
                    else:
                        matched |= total is not None
                    visible[name] = (event['at_w'], value)
        if not matched:
            need = ('quote_card with a source and an enter cue' if device == 'quote_card' else
                    'kinetic_stat with two decreasing count_to cues on distinct words, no denominator'
                    if drop else 'kinetic_stat with a denominator, enter and count_to')
            raise ValueError(f'{cut_id}: {item["name"]} needs {need}. Supply the evidence in the spec.')
    return ghosts


def check(spec: dict, item: dict, directory: Path) -> set[str]:
    style = spec['style']
    if style.get('experiment') and not floor.experiment(spec):
        raise ValueError('invalid style.experiment')
    if style.get('recipe'):
        if not re.fullmatch(r'[a-z0-9_-]+', style['recipe']):
            raise ValueError('invalid recipe id')
        # An experiment must not mask a conflict with a named recipe.
        recipe_spec = dict(spec, style={k: v for k, v in style.items() if k != 'experiment'})
        issues = floor.recipe_lints(recipe_spec, directory)
        if issues:
            raise ValueError('\n'.join(issues))
        recipe = floor.recipe(style['recipe'])
        if recipe['motion'] != item['motion'] or any(recipe['layout'].get(c['aspect']) != style['layout']['mode']
                                                    for c in spec['cuts'].values()):
            raise ValueError('recipe motion or layout conflicts with the pairing')
    renderer.caption_props(spec)
    renderer.ingredient_props(spec)
    renderer.motion_props(spec)
    # Check the production cue rules without requiring a finished script, audio bed or review record.
    checks = ('motion.', 'captions.', 'story.hook_event ', 'creative.no_repeat ', 'creative.decision_engine ',
              'brand.digit_producer ', 'palette.', 'sound.one_moment ')
    issues = [p for p in lint.crew_lints(spec, directory=directory) if p.startswith(checks)]
    issues += harmony.check(spec) + grammar.check(spec, directory) + floor.dead_panel_lints(spec, directory)
    issues += sfx.style_problems(spec)
    if issues:
        raise ValueError('\n'.join(issues))
    return evidence(spec, item)


def write_draft(target: str, source: Path, out: Path) -> dict:
    if out.suffix.lower() != '.json' or out.exists() or out.is_symlink():
        raise ValueError('--out must be a new .json file. Existing files are never replaced.')
    try:
        spec = load_json(source)
        style = spec.get('style') or {}
        locked = any(record.get(k) for record in (spec, style) for k in ('signed', 'approvals', 'locked', 'lock'))
        for directory in {ve_dir(source.resolve()), ve_dir(out.resolve())}:
            if locked or (directory / 'engine.json').exists():
                raise ValueError('signed, approved or locked content cannot be paired. Start from an unsigned draft.')
            if look.look_for(piece=directory.parent) != 'news-bill':
                raise ValueError('the piece is recorded in v5')
        if (renderer.spec_look(spec) != 'news-bill' or spec.get('format') == 'why-ladder-v5'
                or spec.get('publish_day', '9999') < look.config()['before']['day']):
            raise ValueError('only unsigned News Bill drafts can take a pairing. A missing style.look means v5.')
        item, chosen = choice(target, {c['aspect'] for c in spec['cuts'].values()})
        layout = style.get('layout') or {}
        if layout.get('one_typeface') or layout.get('ground'):
            raise ValueError('one_typeface and canvas grounds conflict with the News Bill pairing')
        if any(m != chosen['layout']['mode'] for m in (layout.get('cuts') or {}).values()):
            raise ValueError('style.layout.cuts conflicts with the pairing')
        if style.get('palette') or (renderer.finish_props(spec) or {}).get('glow'):
            raise ValueError('the News Bill uses the house palette without glow')
        chosen['layout'] = {**layout, **chosen['layout']}
        spec['style'] = {**style, **chosen}
        text = json.dumps(spec, ensure_ascii=False, indent=2, allow_nan=False) + '\n'
        # Validate the proposed output with ve's actual schema. Keep its implicit defaults out of the user's file.
        with TemporaryDirectory() as work:
            candidate = Path(work) / 'draft.json'
            candidate.write_text(text, encoding='utf-8')
            validated, errors = lint.schema(candidate)
        if errors:
            raise ValueError('\n'.join(errors))
        ghosts = check(validated, item, ve_dir(source.resolve()))
        # Only a verified decrease needs this visual switch. The readings and their cues are never synthesized.
        for obj in spec.get('objects', []):
            if obj['obj'] in ghosts:
                obj.setdefault('params', {})['ghost'] = True
    except (AttributeError, KeyError, TypeError) as exc:
        raise ValueError(f'invalid pairing or spec: {exc}') from exc
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open('x', encoding='utf-8') as stream:
        json.dump(spec, stream, ensure_ascii=False, indent=2, allow_nan=False)
        stream.write('\n')
    return spec
