"""ve assets: plan a piece's generated pictures, clips and layers, then record what came back.

`ve assets plan <piece>` reads the spec's plate slots and writes docs/plans/<piece>/ve/assets.requests.json: one
request for each generated asset that has no record yet. It is the writer the ve-assets agent
(.claude/agents/ve-assets.md) has been waiting for. `ve assets record <piece>` is the other half: it reads
assets.responses.json, which the runner wrote, checks every answer against its request and against the staged file,
writes each finished asset into the spec with its tool, job id and sha256 (what compile.generated_plate_problem asks
for before a device may draw it), and appends one line a job to the piece's generation ledger.

This module never calls a provider, never uploads and never downloads. A Claude session with the connector, or the
home computer, runs the requests. So nothing here can spend. What it does is make a spend hard to get wrong:

  media    each job type declares the media it needs (config/ve/generation-jobs.json); a request that lacks one is
           blocked, with the sentence that says which one and where to name it.
  changes  every setting the chosen tool cannot take as asked (a length, a shape, a size) is listed as from and to
           before anything is spent. Nothing is altered quietly.
  measure  a setting that is the source clip's own length (a reframe) is measured from the staged clip, never taken
           from the beat it sits in; a clip that cannot be measured, or is too long for the tool, blocks the request.
  quote    a paid request is ready only with the provider's own estimate, read for exactly these settings and for
           the very files the job starts from, and read recently (config/ve/generation-jobs.json, estimate).
  caps     a plan that holds a paid request is refused without Control Center's credit read, exactly as
           velib/credits.py refuses a reservation (credits.standing, credits.cap), and refused over the week's cap or
           over the piece's own budget (the spec's budget.credits).
  waiting  each kind has a poll limit; waiting stops at once on a real failure and the job id is kept, so a job that
           was paid for is never lost.
  record   the result is kept with its job id, model, credits and file fingerprint. An answer is recorded only into
           the spec the plan was written for, and a recorded job's file is never swapped for another.

One route serves Higgsfield, HyperFrames layers, Creago plates and Codex stills. The patterns for media slots, shown
changes and poll limits follow docs/production/HYPERFRAMES.md, "The pattern worth keeping"; the code is written here.

What Claude decides, the plan never invents: the prompt, the tool and the media come from
docs/plans/<piece>/ve/assets.wanted.json, written by the session that proposes the generation (config/ve/tools.json:
"Claude proposes the generation (tool, prompt, credits) for that piece").

    {"schema": "ve-assets-wanted/1", "wanted": [
      {"asset_id": "cotton-push", "tool": "higgsfield", "job": "motion_of_still", "depicts": "metaphor",
       "prompt": "one slow push toward the cotton boll", "media": {"start_image": "asset:cotton-plate"}}]}

The provider's quotes go in assets.estimates.json, each bound to the settings it was read for and to the media the
job starts from (arguments_sha256 covers both), with the time it was read:

    {"schema": "ve-assets-estimates/1", "estimates": [
      {"asset_id": "cotton-push", "credits": 12, "read_at": "2026-12-26T10:00:00Z", "arguments_sha256": "..."}]}
"""
from __future__ import annotations

import copy
import hashlib
import json
import math
import re
from datetime import datetime, time, timedelta, timezone
from pathlib import Path

from . import brief
from .common import CONFIG, ROOT, load_json, sha256_file, write_json
from . import compile as ve_compile
from .compile import (GENERATED_PLATE_DEVICES, LAYER_DEVICES, generated_plate_problem, is_layer,
                      layer_receipt_problem, source)

JOBS = CONFIG / 'generation-jobs.json'
REQUESTS_SCHEMA = 've-assets-requests/1'
WANTED_SCHEMA = 've-assets-wanted/1'
ESTIMATES_SCHEMA = 've-assets-estimates/1'
RECORDED_SCHEMA = 've-assets-recorded/1'
REQUESTS_FILE = 'assets.requests.json'
RESPONSES_FILE = 'assets.responses.json'
WANTED_FILE = 'assets.wanted.json'
ESTIMATES_FILE = 'assets.estimates.json'
RECORDED_FILE = 'assets.recorded.json'
LEDGER_FILE = 'generation-ledger.jsonl'
RESULT_FOLDER = 'generated'
SLUG = re.compile(r'^[a-z0-9][a-z0-9-]{0,62}$')
SIZES = {'9:16': '1080x1920', '16:9': '1920x1080'}
NOT_DRAWN_AS_BEAT_PLATE = ('compile does not yet draw a generated picture as a beat\'s own plate (scripts/velib/compile.py '
                           'refuses it with "asset plates arrive in Phase 2"). Put it in a photo_plate or scene_plate '
                           'object, or make it the beat\'s backdrop.')


def jobs() -> dict:
    return load_json(JOBS)


def digest(value) -> str:
    """The sha256 of a value as canonical JSON: keys sorted, no spaces."""
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode('utf-8')).hexdigest()


def plan_hash(doc: dict) -> str:
    """The sha256 a plan is bound to: the whole document but its own hash."""
    return digest({k: v for k, v in doc.items() if k != 'plan_sha256'})


# ------------------------------------------------------------------------------------------------------------ slots

def _refs(node):
    if isinstance(node, dict):
        for value in node.values():
            yield from _refs(value)
    elif isinstance(node, list):
        for value in node:
            yield from _refs(value)
    elif isinstance(node, str):
        yield node.replace('\\', '/').removeprefix('./')


def _seconds(words, from_w: int, to_w: int) -> tuple[float | None, bool]:
    return brief._duration(words, {'from_w': from_w, 'to_w': to_w})  # noqa: SLF001 - the brief's own measure


def slots(spec: dict, *, wanted=(), cut: str | None = None, beats=None, words: dict | None = None) -> dict[str, list[dict]]:
    """Every place in the spec that a generated asset fills, by asset id.

    Three kinds of place: a beat's own plate (velib/brief.py, slots), a beat's backdrop, and an object drawn by a
    device that may draw a generated asset (photo_plate, scene_plate, and the clip device for a moving layer). An asset
    counts when the spec marks it generated, or when it is not in the spec yet and assets.wanted.json names it."""
    assets = {a['id']: a for a in spec.get('assets', [])}
    paths = {a['path'].replace('\\', '/').removeprefix('./'): a['id'] for a in spec.get('assets', []) if a.get('path')}
    wanted = set(wanted)
    if beats and not cut:
        raise ValueError('--beat names beats of one cut, so it needs --cut')

    def asset_of(ref: str) -> str | None:
        aid = ref[6:] if ref.startswith('asset:') else paths.get(ref, ref if ref in assets or ref in wanted else None)
        if aid is None:
            return None
        if aid in assets:
            return aid if assets[aid].get('origin') == 'generated' else None
        return aid if aid in wanted else None

    out: dict[str, list[dict]] = {}
    for cut_id in ([cut] if cut else list(spec['cuts'])):
        if cut_id not in spec['cuts']:
            raise ValueError(f'no cut {cut_id} in this piece')
        body = spec['cuts'][cut_id]
        aspect = body['aspect']
        cut_words = (words or {}).get(cut_id)
        by_id = {b['id']: b for b in body['beats']}
        for beat, plate in brief.slots(spec, cut_id, beats):
            seconds, estimated = _seconds(cut_words, beat['span']['from_w'], beat['span']['to_w'])
            out.setdefault(plate, []).append({'where': 'beat_plate', 'cut': cut_id, 'beat': beat['id'], 'device': None,
                                              'aspect': aspect, 'duration_s': seconds, 'duration_estimated': estimated})
        for beat in body['beats']:
            aid = asset_of(str(beat.get('backdrop') or ''))
            if aid:
                seconds, estimated = _seconds(cut_words, beat['span']['from_w'], beat['span']['to_w'])
                out.setdefault(aid, []).append({'where': 'backdrop', 'cut': cut_id, 'beat': beat['id'], 'device': None,
                                                'aspect': aspect, 'duration_s': seconds, 'duration_estimated': estimated})
            plate_ref = str((beat.get('plate') or {}).get('source') or '')
            aid = asset_of(plate_ref) if plate_ref.startswith('asset:') else None
            if aid and not any(s['where'] == 'beat_plate' and s['cut'] == cut_id and s['beat'] == beat['id']
                               for s in out.get(aid, [])):
                seconds, estimated = _seconds(cut_words, beat['span']['from_w'], beat['span']['to_w'])
                out.setdefault(aid, []).append({'where': 'beat_plate', 'cut': cut_id, 'beat': beat['id'], 'device': None,
                                                'aspect': aspect, 'duration_s': seconds, 'duration_estimated': estimated})
        used = {name for beat in body['beats'] for name in beat.get('uses', [])}
        for obj in spec.get('objects', []):
            if obj['obj'] not in used or obj.get('device') not in GENERATED_PLATE_DEVICES | LAYER_DEVICES:
                continue
            first, last = by_id.get(obj['persist']['from_beat']), by_id.get(obj['persist']['to_beat'])
            seconds, estimated = (_seconds(cut_words, first['span']['from_w'], last['span']['to_w'])
                                  if first and last else (None, True))
            for aid in dict.fromkeys(filter(None, (asset_of(ref) for ref in _refs(obj.get('params', {}))))):
                out.setdefault(aid, []).append({'where': 'object', 'cut': cut_id, 'object': obj['obj'],
                                                'device': obj['device'], 'aspect': aspect, 'duration_s': seconds,
                                                'duration_estimated': estimated})
    return out


def recorded(asset: dict | None) -> bool:
    """True when the spec already holds the record compile asks for: the tool, the job and the file's sha256."""
    return bool(asset) and asset.get('origin') == 'generated' and all(asset.get(k) for k in ('tool', 'job_id', 'sha256'))


# ---------------------------------------------------------------------------------------------------------- settings

def fit(name: str, rule: dict, asked, tool: str, job: str) -> tuple[object, dict | None, str | None]:
    """One setting as the tool takes it: (value, the change that was needed or None, why it cannot be met or None).

    A number outside the tool's range is moved to the nearest value the tool takes and that move is returned as a
    change, so it is shown before anything is spent. A choice the tool does not offer is never swapped for another: it
    blocks the request."""
    where = f'{tool} {job}'
    if asked is None:
        if 'default' in rule:
            return rule['default'], None, None
        return None, None, f'{name} is not set and {where} has no default for it'
    kind = rule['type']
    if kind == 'enum':
        if asked in rule['values']:
            return asked, None, None
        return None, None, (f'{name} {asked!r} is not one {where} takes ({", ".join(map(str, rule["values"]))}; '
                            f'{rule["from"]})')
    if isinstance(asked, bool) or not isinstance(asked, (int, float)) or not math.isfinite(asked):
        return None, None, f'{name} {asked!r} is not a number'
    value = min(max(asked, rule['min']), rule['max'])
    if kind == 'integer':
        value = int(min(max(math.floor(value + 0.5), math.ceil(rule['min'])), math.floor(rule['max'])))
    if value == asked:
        return value, None, None
    unit = 'whole numbers from' if kind == 'integer' else 'values from'
    return value, {'setting': name, 'from': asked, 'to': value,
                   'why': f'{where} takes {unit} {rule["min"]:g} to {rule["max"]:g} ({rule["from"]})'}, None


def _asked(name: str, slot: dict, given: dict):
    if name in given:
        return given[name]
    if name == 'duration_s':
        return slot.get('duration_s')
    if name == 'aspect':
        return slot.get('aspect')
    if name == 'size':
        return SIZES.get(slot.get('aspect'))
    return None


def measured(name: str, rule: dict, declared, row: dict | None, assets_dir, tool: str, job: str
             ) -> tuple[object, dict | None, str | None]:
    """A setting that is the length of one of the job's own media: (value, how it was read or None, why it cannot be
    used or None).

    The rule names the media slot it measures (config/ve/generation-jobs.json, measures). The value is read from the
    staged file with ffprobe. It is never the length of the beat or object the result will sit in, which is a
    different thing and, without a words file, only a guess from a word count. A length the session wrote in
    assets.wanted.json must agree with the file. A length outside what the tool takes is never moved to fit: the
    source is what it is, so the request is blocked."""
    where, slot = f'{tool} {job}', rule['measures']
    if row is None or not row.get('present'):
        return None, None, None  # the missing media already blocks the request, in its own sentence
    file = None
    if assets_dir is not None and row.get('path'):
        try:
            file = Path(source(row['path'], assets_dir))
        except ValueError:
            file = None
    seconds = ve_compile.media_seconds(file) if file is not None and file.is_file() else None
    if seconds is None:
        return None, None, (f'{name} is the length of the {slot} clip itself, and that length could not be measured here '
                            f'({"ffprobe could not read one from " + row["path"] if file is not None else "give --assets-dir so the clip can be read"}). '
                            'It sets the price, so it is never guessed from the beat the clip sits in')
    seconds = round(seconds, 3)
    if declared is not None:
        if isinstance(declared, bool) or not isinstance(declared, (int, float)) or not math.isfinite(declared):
            return None, None, f'{name} {declared!r} is not a number'
        if abs(declared - seconds) > rule.get('tolerance_s', 0.1):
            return None, None, (f'{name} is written as {declared:g} in {WANTED_FILE}, but the {slot} clip {row["path"]} '
                                f'is {seconds:g} seconds long. Correct it or leave it out; the measured length is used')
    if not rule['min'] <= seconds <= rule['max']:
        return None, None, (f'the {slot} clip {row["path"]} is {seconds:g} seconds long, and {where} takes a source from '
                            f'{rule["min"]:g} to {rule["max"]:g} seconds ({rule["from"]}). A source is never shortened or '
                            'stretched to fit, so cut the clip first')
    return seconds, {'setting': name, 'media': slot, 'path': row['path'], 'sha256': row.get('sha256'), 'value': seconds,
                     'by': 'ffprobe, the length of the staged clip'}, None


def _when(text) -> datetime | None:
    """A time with its zone, read from an ISO 8601 string; None when it is not one."""
    if not isinstance(text, str) or not text.strip():
        return None
    try:
        moment = datetime.fromisoformat(text.strip().replace('Z', '+00:00').replace('z', '+00:00'))
    except ValueError:
        return None
    return moment if moment.tzinfo is not None else None


def quote_age_problem(read_at, now: datetime, max_age_hours: float) -> str | None:
    """Why an estimate may not be used for its age, or None: it says when it was read, that time is not ahead of now,
    and it is no older than the limit."""
    moment = _when(read_at)
    if moment is None:
        return ('does not say when it was read (read_at, a time with its zone such as 2026-12-26T10:00:00Z); read it '
                'again and save the time')
    if moment - now > timedelta(minutes=5):
        return f'says it was read at {read_at}, which has not happened yet; read it again and save the real time'
    if now - moment > timedelta(hours=max_age_hours):
        return (f'was read at {read_at}, more than {max_age_hours:g} hours ago; a provider\'s prices move, so read it '
                'again')
    return None


# -------------------------------------------------------------------------------------------------------------- media

def _media(entry: dict, given, spec: dict, assets_dir, ve_dir: Path, asset_id: str) -> tuple[dict, str | None]:
    """One media slot of a job as the request records it, and the exact sentence when it is missing."""
    row = {'slot': entry['slot'], 'role': entry['role'], 'required': bool(entry.get('required')), 'takes': entry['takes'],
           'given': given, 'present': False}
    missing = entry.get('missing', '{asset}: the media {slot} is missing').format(asset=asset_id, slot=entry['slot'])
    if entry['takes'] == 'card' and given is None:
        card = Path(ve_dir).resolve() / 'briefs' / f'{asset_id}.card.md'
        given = row['given'] = card.relative_to(ROOT).as_posix() if card.is_relative_to(ROOT) else str(card)
    if not given:
        return row, missing if row['required'] else None
    given = str(given)
    if given.startswith('asset:'):
        asset = next((a for a in spec.get('assets', []) if a['id'] == given[6:]), None)
        if asset is None:
            return row, f'{asset_id}: the media {entry["slot"]} names {given}, which is not an asset in the spec'
        row.update(asset=asset['id'], path=asset['path'], sha256=asset['sha256'])
        if assets_dir is not None:
            staged = Path(source(asset['path'], assets_dir))
            if not staged.is_file():
                return row, (f'{asset_id}: the media {entry["slot"]} ({given}) is not staged at {asset["path"]} under the '
                             'assets folder')
            if sha256_file(staged) != asset['sha256']:
                return row, (f'{asset_id}: the media {entry["slot"]} ({given}) is staged, but the file is not the one '
                             'the spec declares: its sha256 differs')
        row['present'] = True
        return row, None
    if entry['takes'] in ('page', 'card'):
        found = next((p for p in (Path(given), ve_dir.parent / given, ve_dir / given, ROOT / given) if p.exists()), None)
        if found is None:
            return row, missing if entry['takes'] == 'card' else (
                f'{asset_id}: the media {entry["slot"]} names {given}, and there is no such file or folder')
        if entry['takes'] == 'page' and found.is_dir() and not (found / 'index.html').is_file():
            return row, f'{asset_id}: the page folder {given} has no index.html'
        row.update(path=given, present=True)
        if found.is_file():
            row['sha256'] = sha256_file(found)
        return row, None
    if assets_dir is None:
        return row, (f'{asset_id}: the media {entry["slot"]} names the file {given}; give --assets-dir so it can be '
                     'found and fingerprinted')
    staged = Path(source(given, assets_dir))
    if not staged.is_file():
        return row, f'{asset_id}: the media {entry["slot"]} names {given}, which is not under the assets folder'
    row.update(path=given, sha256=sha256_file(staged), present=True)
    return row, None


# ----------------------------------------------------------------------------------------------------------- requests

def _default_route(spec: dict, places: list[dict], table: dict) -> tuple[str | None, str | None]:
    """The tool and job a slot takes when assets.wanted.json names none: a Creago style's plate for a beat, else a
    still from a Codex card (config/ve/tools.json: all publication stills). A paid tool is never a default."""
    module = ((spec.get('style') or {}).get('motion') or {}).get('module')
    if module and all(p['where'] == 'beat_plate' for p in places):
        bank = load_json(ROOT / 'config' / 'style-references.json').get('bank') or []
        if any(m.get('id') == module and m.get('renderer') == 'creago' for m in bank):
            return 'creago', 'motion_plate'
    return 'chatgpt_images', 'still'


def _creago(spec: dict) -> tuple[dict | None, str | None]:
    module = ((spec.get('style') or {}).get('motion') or {}).get('module')
    bank = load_json(ROOT / 'config' / 'style-references.json').get('bank') or []
    style = next((m for m in bank if m.get('id') == module and m.get('renderer') == 'creago'), None)
    if style is None:
        return None, ('a Creago plate needs the piece to name a Creago motion style (style.motion.module, one whose '
                      'renderer is creago in config/style-references.json)')
    host = load_json(CONFIG / 'tools.json')['tools']['creago'].get('host')
    if not host:
        return None, ('no Creago home computer is registered (config/ve/tools.json creago.host), so nothing can draw a '
                      'Creago plate')
    return {'style': module, 'creago_id': style['creago_id'], 'host': host}, None


def _depicts_problem(asset_id: str, kind: str, depicts, tool: str | None = None) -> str | None:
    """grammar.generated, read before anything is made: a generated picture is declared a metaphor, never a stand-in."""
    from . import grammar  # noqa: PLC0415
    found = grammar.generated_lints({'assets': [{'id': asset_id, 'origin': 'generated', 'kind': kind, 'depicts': depicts,
                                                 'tool': tool}]})
    return found[0] if found else None


def build_request(spec: dict, asset_id: str, places: list[dict], want: dict, *, table: dict, ve_dir: Path,
                  assets_dir=None, estimates: dict | None = None, approval: str = '',
                  now: datetime | None = None) -> dict:
    """One request: the call or command exactly as the runner will make it, or the reasons it is blocked."""
    tools = load_json(CONFIG / 'tools.json')['tools']
    tool, job = want.get('tool'), want.get('job')
    if not tool:
        tool, job = _default_route(spec, places, table)
    blocked: list[str] = []
    request = {'id': asset_id, 'asset_id': asset_id, 'tool': tool, 'job': job, 'slots': places}
    entry = table['tools'].get(tool)
    if tool not in tools or entry is None:
        request.update(blocked_by=[f'{asset_id}: {tool} is not a generation route (config/ve/generation-jobs.json names '
                                   f'{", ".join(table["tools"])})'], ready=False)
        return request
    if entry.get('unavailable'):
        request.update(blocked_by=[f'{asset_id}: {entry["unavailable"]}'], ready=False)
        return request
    if tools[tool].get('requires_ruling'):
        request.update(blocked_by=[f'{asset_id}: {tool} waits on a ruling from Krish (config/ve/tools.json '
                                   'requires_ruling), so no request is written for it'], ready=False)
        return request
    if job is None and len(entry['jobs']) == 1:
        job = request['job'] = next(iter(entry['jobs']))
    spec_job = entry['jobs'].get(job)
    if spec_job is None:
        said = f'has no job called {job}' if job else 'has more than one job, and none is named'
        request.update(blocked_by=[f'{asset_id}: {tool} {said}. Name one in {WANTED_FILE} (job): '
                                   f'{", ".join(entry["jobs"])}'], ready=False)
        return request
    kind = table['kinds'][spec_job['kind']]
    request.update(kind=spec_job['kind'], what=spec_job['what'], provider=entry['provider'], booking=entry['booking'])

    # Where it is drawn, and whether compile will draw it there.
    aspects = sorted({p['aspect'] for p in places})
    if len(aspects) > 1:
        blocked.append(f'{asset_id}: it is used in two shapes ({" and ".join(aspects)}); one file cannot fit both, so give '
                       'each cut its own asset')
    refused, gaps = [], []
    for place in places:
        if place['where'] == 'object':
            problem = generated_plate_problem({'tool': tool, 'job_id': 'planned', 'sha256': 'planned'}, place['device'])
            if problem:
                refused.append(f'{asset_id}: object {place["object"]} is a {place["device"]}, and {problem}')
        elif place['where'] == 'beat_plate' and tool != 'creago':
            gaps.append(f'{asset_id}: beat {place["beat"]} in cut {place["cut"]}: {NOT_DRAWN_AS_BEAT_PLATE}')
        elif place['where'] == 'beat_plate':
            gaps.append(f'{asset_id}: beat {place["beat"]} in cut {place["cut"]}: the return of a Creago plate to its '
                        'beat is not built yet (docs/ve/STATUS.md), so this request can be run and recorded but no cut '
                        'draws it yet')
    request['draws'] = {'ok': not (refused or gaps), 'why': refused + gaps}
    # A device that may not draw a generated asset always blocks. A place no cut draws yet blocks a paid job, so
    # nothing is spent on a file that cannot be used; a free job is still planned and the gap is named.
    blocked += refused + (gaps if entry['provider'] else [])

    depicts = want.get('depicts') or next((a.get('depicts') for a in spec.get('assets', []) if a['id'] == asset_id), None)
    problem = _depicts_problem(asset_id, kind['asset_kind'], depicts, tool)
    if problem:
        blocked.append(problem)

    # The media first: a setting may be the length of one of them.
    media, uploads = [], []
    extra = sorted(set(want.get('media') or {}) - {m['slot'] for m in spec_job['media']})
    if extra:
        blocked.append(f'{asset_id}: {tool} {job} takes no media called {", ".join(extra)} (it takes '
                       f'{", ".join(m["slot"] for m in spec_job["media"]) or "none"})')
    for item in spec_job['media']:
        row, problem = _media(item, (want.get('media') or {}).get(item['slot']), spec, assets_dir, ve_dir, asset_id)
        media.append(row)
        if problem:
            blocked.append(problem)
    request['media'] = media

    # Settings: asked, as the tool takes them, and every difference listed. A setting that is the length of the
    # job's own media is measured from the staged file and never taken from the place the result will sit in.
    slot = places[0]
    given = dict(want.get('settings') or {})
    unknown = sorted(set(given) - set(spec_job['settings']))
    if unknown:
        blocked.append(f'{asset_id}: {tool} {job} has no setting {", ".join(unknown)} (it has '
                       f'{", ".join(spec_job["settings"]) or "none"})')
    settings, changes, readings = {}, [], []
    for name, rule in spec_job['settings'].items():
        if rule.get('measures'):
            row = next((m for m in media if m['slot'] == rule['measures']), None)
            value, reading, problem = measured(name, rule, given.get(name), row, assets_dir, tool, job)
            if problem:
                blocked.append(f'{asset_id}: {problem}')
            if value is not None:
                settings[name] = value
                readings.append(reading)
            continue
        value, change, problem = fit(name, rule, _asked(name, slot, given), tool, job)
        if problem:
            blocked.append(f'{asset_id}: {problem}')
            continue
        settings[name] = value
        if change:
            changes.append(change)
    request.update(settings=settings, changes=changes, measured=readings)

    prompt = want.get('prompt')
    if spec_job['prompt'].get('required') and not (isinstance(prompt, str) and prompt.strip()):
        blocked.append(spec_job['prompt']['missing'].format(asset=asset_id))

    extension = kind['extensions'][0]
    result_path = f'{RESULT_FOLDER}/{asset_id}{extension}'
    # Where the runner writes the file: under the assets folder, never in the repository (media is never committed).
    out_file = (Path(assets_dir) / result_path).as_posix() if assets_dir is not None else f'<assets-dir>/{result_path}'
    arguments_for_estimate = None
    if entry.get('connector'):
        params = dict(spec_job.get('fixed') or {})
        if want.get('model'):
            params['model'] = want['model']
        if isinstance(prompt, str) and prompt.strip():
            params['prompt'] = prompt
        for name, value in settings.items():
            params[spec_job['settings'][name]['argument']] = value
        quoted = copy.deepcopy(params)
        medias = []
        for index, row in enumerate(media):
            if not row['present']:
                continue
            known = (want.get('media_ids') or {}).get(row['slot'])
            medias.append({'role': row['role'], 'value': known or f'upload:{row["slot"]}'})
            if not known:
                uploads.append({'slot': row['slot'], 'file': row.get('path'), 'sha256': row.get('sha256'),
                                'call': next(m.get('upload_call') for m in spec_job['media'] if m['slot'] == row['slot']),
                                'fills': f'params.medias.{len(medias) - 1}.value',
                                'with': 'the media id this upload returns'})
        if medias:
            params['medias'] = medias
        request.update(route='connector', connector=entry['connector'], call=spec_job['call'],
                       arguments={'params': params}, uploads=uploads)
        arguments_for_estimate = {'params': {**quoted, **(spec_job.get('estimate_arguments') or {})}}
    elif tool == 'creago':
        style, problem = _creago(spec)
        if problem:
            blocked.append(f'{asset_id}: {problem}')
        request.update(route='home_computer', host=(style or {}).get('host'),
                       arguments={**(style or {}), **{spec_job['settings'][k]['argument']: v for k, v in settings.items()},
                                  **spec_job.get('fixed', {}), 'out': out_file})
    else:
        command = list(spec_job['command'])
        page = next((row.get('path') for row in media if row['present']), None)
        if tool == 'hyperframes':
            command += [page or '<page>', '--out', out_file]
            for name, value in settings.items():
                command += [spec_job['settings'][name]['argument'], str(value)]
        else:
            command += [page or '<card>', '--piece', spec['piece_id']]
        request.update(route='command' if tool == 'hyperframes' else 'card', command=command,
                       arguments={'out': out_file} if tool == 'hyperframes' else {'card': page})

    # The quote: a paid request is ready only with the provider's own estimate, read recently, for exactly these
    # settings and for the very files the job starts from. The estimate call itself may take no media (a quote needs
    # no upload), so the fingerprint covers the call's arguments and, beside them, each media file's own sha256: a
    # quote read for one still does not stand for another.
    if entry['provider']:
        bound_media = [{'slot': row['slot'], 'role': row['role'],
                        **({'sha256': row['sha256']} if row.get('sha256') else {'path': row.get('path')})}
                       for row in media if row['present']]
        want_sha = digest({'arguments': arguments_for_estimate, 'media': bound_media})
        max_age = float(table['estimate']['max_age_hours'])
        quote = (estimates or {}).get(asset_id)
        estimate = {'call': spec_job['estimate_call'], 'arguments': arguments_for_estimate, 'media': bound_media,
                    'arguments_sha256': want_sha, 'max_age_hours': max_age, 'credits': None, 'read_at': None}
        age_problem = quote_age_problem(quote.get('read_at'), now or datetime.now(timezone.utc), max_age) if quote else None
        if quote is None:
            blocked.append(f'{asset_id}: no estimate yet. Read {entry["connector"]} {spec_job["estimate_call"]} with the '
                           f'arguments in this request and save its answer in {ESTIMATES_FILE} (asset_id, credits, read_at, '
                           f'arguments_sha256 {want_sha}). An estimate spends nothing.')
        elif quote.get('arguments_sha256') != want_sha:
            blocked.append(f'{asset_id}: the estimate in {ESTIMATES_FILE} was read for different settings or for a '
                           f'different media file (its arguments_sha256 is not {want_sha}); read it again for this request')
        elif isinstance(quote.get('credits'), bool) or not isinstance(quote.get('credits'), (int, float)) \
                or not math.isfinite(quote['credits']) or quote['credits'] < 0:
            blocked.append(f'{asset_id}: the estimate in {ESTIMATES_FILE} has no credits figure that can be used')
        elif age_problem:
            blocked.append(f'{asset_id}: the estimate in {ESTIMATES_FILE} {age_problem}')
        else:
            estimate.update(credits=quote['credits'], read_at=quote.get('read_at'))
        request.update(estimate=estimate, estimated_credits=estimate['credits'], approval=approval)
    else:
        request.update(estimate=None, estimated_credits=0, approval='No spend, so no approval of credits is needed.')

    poll = dict(kind['poll'])
    if spec_job.get('wait_call'):
        poll.update(call=spec_job['wait_call'], arguments=spec_job.get('wait_arguments', {}))
    poll.update(stop_at_once_on=table['poll_rules']['stop_at_once_on'], keep_job_id=True)
    request['poll'] = poll
    request['result'] = {
        'path': result_path, 'extensions': kind['extensions'],
        'asset': {'id': asset_id, 'kind': kind['asset_kind'], 'origin': 'generated', 'path': result_path,
                  'licence': f'generated for this piece with {tool} ({job})', 'tool': tool,
                  'prompt_ref': f'{REQUESTS_FILE}#{asset_id}', **({'depicts': depicts} if depicts else {})},
    }
    request['fallback'] = spec_job['fallback']
    request['blocked_by'] = list(dict.fromkeys(blocked))
    request['ready'] = not request['blocked_by']
    return request


# --------------------------------------------------------------------------------------------------------------- plan

def _approval() -> str:
    """What a spend needs before it runs, as the design lock states it today."""
    from . import designlock  # noqa: PLC0415
    animation = (designlock.load().get('plates') or {}).get('animation') or {}
    return str(animation.get('spend_needs') or 'Krish\'s yes per generation')


def _wanted(ve_dir: Path, path=None) -> dict[str, dict]:
    file = Path(path) if path else ve_dir / WANTED_FILE
    if not file.is_file():
        if path:
            raise ValueError(f'no such file: {file}')
        return {}
    doc = load_json(file)
    if not isinstance(doc, dict) or doc.get('schema') != WANTED_SCHEMA or not isinstance(doc.get('wanted'), list):
        raise ValueError(f'{file.name} must be a {WANTED_SCHEMA} document with a wanted list')
    out = {}
    for item in doc['wanted']:
        aid = item.get('asset_id') if isinstance(item, dict) else None
        if not isinstance(aid, str) or not SLUG.match(aid):
            raise ValueError(f'{file.name}: every wanted entry names its asset_id in lower case letters, digits and hyphens')
        if aid in out:
            raise ValueError(f'{file.name}: {aid} is wanted twice')
        out[aid] = item
    return out


def _estimates(ve_dir: Path, path=None) -> dict[str, dict]:
    file = Path(path) if path else ve_dir / ESTIMATES_FILE
    if not file.is_file():
        if path:
            raise ValueError(f'no such file: {file}')
        return {}
    doc = load_json(file)
    if not isinstance(doc, dict) or doc.get('schema') != ESTIMATES_SCHEMA or not isinstance(doc.get('estimates'), list):
        raise ValueError(f'{file.name} must be a {ESTIMATES_SCHEMA} document with an estimates list')
    return {e['asset_id']: e for e in doc['estimates'] if isinstance(e, dict) and isinstance(e.get('asset_id'), str)}


def credit_gate(requests: list[dict], spec: dict, *, budget_path=None, today=None) -> dict | None:
    """Refuse a plan that holds a spend, exactly as velib/credits.py and the ledger refuse a reservation.

    With no paid request this returns None and reads nothing. With one, Control Center's credit read must stand
    (credits.standing: pulled, readable, not stale, not held, credits known), the provider must have a pool placed
    (credits.cap), the week's use plus the plan's estimates must stay under that cap, and each tool's estimates must
    stay inside the piece's own budget (the spec's budget.credits). Any of these stops the plan with SystemExit, and
    nothing is written."""
    paid = [r for r in requests if r.get('provider')]
    if not paid:
        return None
    from . import credits, ledger  # noqa: PLC0415
    record = credits.standing(budget_path, today)
    week = credits.week_of(today)
    use = ledger.weekly(week, record)
    out = {'source': record['source'], 'record_sha256': record['record_sha256'], 'pulled_on': record['pulled_on'],
           'week': week, 'providers': {}}
    for provider in sorted({r['provider'] for r in paid}):
        limit = credits.cap(record, provider)
        asked = sum(r['estimated_credits'] or 0 for r in paid if r['provider'] == provider)
        used = use[provider]['used']
        if used + asked > limit:
            raise SystemExit(f've: over the credit cap from Control Center: {provider} {used:g} used or reserved + {asked:g} '
                             f'estimated > {limit:g} for the week of {week}; nothing was planned')
        out['providers'][provider] = {'cap': limit, 'used_or_reserved': used, 'estimated': asked}
    budget = (spec.get('budget') or {}).get('credits') or {}
    for tool in sorted({r['tool'] for r in paid}):
        asked = sum(r['estimated_credits'] or 0 for r in paid if r['tool'] == tool)
        spent = sum(a.get('credits') or 0 for a in spec.get('assets', [])
                    if str(a.get('tool') or '').split(':')[0] == tool)
        allowed = budget.get(tool, 0)
        if asked and spent + asked > allowed:
            raise SystemExit(f've: over the piece\'s own budget: {tool} {spent:g} already recorded + {asked:g} estimated > '
                             f'{allowed:g} (the spec\'s budget.credits.{tool}, which ve lint holds as '
                             'provenance.credits_budget); nothing was planned')
        out.setdefault('piece_budget', {})[tool] = {'allowed': allowed, 'recorded': spent, 'estimated': asked}
    return out


def plan(spec: dict, ve_dir: Path, *, cut=None, beats=None, tool=None, remake=(), assets_dir=None, wanted_path=None,
         estimates_path=None, budget_path=None, today=None, spec_sha256: str | None = None,
         now: datetime | None = None) -> dict:
    """The plan document for a piece. Raises ValueError on an input it cannot read and SystemExit when a spend may not
    be planned; it writes nothing (write_plan does).

    now is the moment an estimate's age is measured from. Given today and no now, it is the end of that day, so a
    quote read on the day of the plan stands. spec_sha256 is the fingerprint of the spec file the plan is for; record
    refuses a plan without it."""
    table = jobs()
    if now is None:
        now = datetime.combine(today, time.max, tzinfo=timezone.utc) if today else datetime.now(timezone.utc)
    wanted = _wanted(ve_dir, wanted_path)
    words = {}
    for cut_id in spec.get('cuts', {}):
        file = ve_dir / f'words.{cut_id}.json'
        if file.is_file():
            words[cut_id] = load_json(file)
    found = slots(spec, wanted=wanted, cut=cut, beats=beats, words=words)
    stray = sorted(set(wanted) - set(found)) if not cut else []
    if stray:
        raise ValueError(f'{WANTED_FILE} names {", ".join(stray)}, and no plate slot in the spec uses '
                         f'{"it" if len(stray) == 1 else "them"}: a plate slot is a beat\'s plate or backdrop, or a '
                         'photo_plate, scene_plate or clip object, that names the asset as asset:<id>')
    unknown = sorted(set(remake) - set(found))
    if unknown:
        raise ValueError(f'--remake names {", ".join(unknown)}, which no plate slot in the spec uses')
    assets = {a['id']: a for a in spec.get('assets', [])}
    estimates = _estimates(ve_dir, estimates_path)
    approval = _approval()
    requests, already = [], []
    for asset_id in sorted(found):
        if recorded(assets.get(asset_id)) and asset_id not in remake:
            a = assets[asset_id]
            already.append({'asset_id': asset_id, 'tool': a['tool'], 'job_id': a['job_id'], 'sha256': a['sha256']})
            continue
        want = dict(wanted.get(asset_id) or {})
        if tool and not want.get('tool'):
            want['tool'] = tool
        requests.append(build_request(spec, asset_id, found[asset_id], want, table=table, ve_dir=ve_dir,
                                      assets_dir=assets_dir, estimates=estimates, approval=approval, now=now))
    gate = credit_gate(requests, spec, budget_path=budget_path, today=today)
    totals: dict[str, float] = {}
    for r in requests:
        if r.get('provider') and r.get('estimated_credits') is not None:
            totals[r['provider']] = totals.get(r['provider'], 0) + r['estimated_credits']
    doc = {
        'schema': REQUESTS_SCHEMA, 'piece': spec['piece_id'], 'written_by': 've assets plan',
        'planned_on': (today or datetime.now(timezone.utc).date()).isoformat(),
        'spec_sha256': spec_sha256,
        'rule': ('Run only the requests marked ready, in order, exactly as written. Fill an argument only where a '
                 'request\'s uploads list says to. Write one answer a request to ' + RESPONSES_FILE + '.'),
        'requests': requests,
        'already_recorded': already,
        'totals': {'requests': len(requests), 'ready': sum(r['ready'] for r in requests),
                   'blocked': sum(not r['ready'] for r in requests),
                   'changes': sum(len(r.get('changes') or []) for r in requests),
                   'estimated_credits': totals,
                   'not_quoted': [r['id'] for r in requests if r.get('provider') and r.get('estimated_credits') is None]},
        'credit_read': gate,
        'poll_rules': table['poll_rules'],
        'response': {'file': RESPONSES_FILE, **table['response']},
    }
    doc['plan_sha256'] = plan_hash(doc)
    return doc


def write_plan(doc: dict, ve_dir: Path) -> Path:
    return write_json(Path(ve_dir) / REQUESTS_FILE, doc)


def summary(doc: dict) -> list[str]:
    """The plan as plain lines for the terminal: each request, what changes, what it costs and what blocks it."""
    lines = []
    for r in doc['requests']:
        cost = ('no spend' if not r.get('provider') else 'not quoted yet' if r.get('estimated_credits') is None
                else f'about {r["estimated_credits"]:g} {r["provider"]}')
        lines.append(f'{r["id"]}: {r["tool"]} {r.get("job") or "(no job)"}, {cost}, '
                     f'{"ready" if r["ready"] else "blocked"}')
        for change in r.get('changes') or []:
            lines.append(f'  change: {change["setting"]} from {change["from"]} to {change["to"]}, because {change["why"]}')
        for reading in r.get('measured') or []:
            lines.append(f'  measured: {reading["setting"]} is {reading["value"]:g}, the length of {reading["path"]}')
        for reason in r.get('blocked_by') or []:
            lines.append(f'  blocked: {reason}')
        for reason in (r.get('draws') or {}).get('why') or []:
            if reason not in (r.get('blocked_by') or []):
                lines.append(f'  note: {reason}')
    for a in doc['already_recorded']:
        lines.append(f'{a["asset_id"]}: already recorded ({a["tool"]}, job {a["job_id"]}); no request')
    return lines


# ------------------------------------------------------------------------------------------------------------- record

def _number(value) -> bool:
    return not isinstance(value, bool) and isinstance(value, (int, float)) and math.isfinite(value) and value >= 0


def _ledger_rows(ve_dir: Path) -> list[dict]:
    path = Path(ve_dir) / LEDGER_FILE
    if not path.is_file():
        return []
    with path.open(encoding='utf-8') as handle:
        return [json.loads(line) for line in handle if line.strip()]


def check_responses(plan_doc: dict, responses, *, assets_dir) -> tuple[list[dict], list[str]]:
    """Every answer checked against its request and its staged file: (rows, problems). A row is the answer with what
    was read here (the staged file, its sha256, the spec asset it becomes); nothing is written."""
    table = jobs()
    statuses = table['response']['statuses']
    problems: list[str] = []
    if not isinstance(plan_doc, dict) or plan_doc.get('schema') != REQUESTS_SCHEMA:
        return [], [f'{REQUESTS_FILE} is not a {REQUESTS_SCHEMA} document: run ve assets plan first']
    if plan_doc.get('plan_sha256') != plan_hash(plan_doc):
        return [], [f'{REQUESTS_FILE} was edited after it was planned: its plan_sha256 no longer matches. Plan again; '
                    'an answer to an edited plan is not recorded']
    if isinstance(responses, dict):
        responses = responses.get('responses')
    if not isinstance(responses, list):
        return [], [f'{RESPONSES_FILE} must be a list of answers, or an object with a responses list']
    requests = {r['id']: r for r in plan_doc['requests']}
    seen, rows = set(), []
    for index, answer in enumerate(responses):
        where = f'answer {index + 1}'
        if not isinstance(answer, dict):
            problems.append(f'{where}: it is not an object')
            continue
        rid = answer.get('request_id') or answer.get('asset_id')
        request = requests.get(rid)
        if request is None:
            problems.append(f'{where}: {rid!r} is not a request in the plan')
            continue
        where = f'{rid}'
        if rid in seen:
            problems.append(f'{where}: it is answered twice; one answer a request')
            continue
        seen.add(rid)
        status = answer.get('status')
        if status not in statuses:
            problems.append(f'{where}: status {status!r} is not one of {", ".join(statuses)}')
            continue
        row = {'request': request, 'answer': answer, 'status': status, 'asset': None, 'staged': None}
        rows.append(row)
        paid = bool(request.get('provider'))
        if status != 'not_run' and not request['ready']:
            problems.append(f'{where}: the plan marks this request blocked, so it was not to be run')
        if status == 'not_run':
            continue
        job_id = answer.get('job_id')
        if status in ('failed', 'timed_out'):
            if not answer.get('error'):
                problems.append(f'{where}: a {status} answer says why in error')
            if paid and status == 'timed_out' and not job_id:
                problems.append(f'{where}: a paid job that timed out keeps its job id, so it can be found later')
            if paid and answer.get('credits_used') is not None and not _number(answer['credits_used']):
                problems.append(f'{where}: credits_used is not a number')
            continue
        if not isinstance(job_id, str) or not job_id.strip():
            problems.append(f'{where}: a completed answer names its job_id')
        if paid and not _number(answer.get('credits_used')):
            problems.append(f'{where}: a completed paid job says what it cost in credits_used')
        target = request['result']['path']
        given = str(answer.get('url_or_path') or '')
        if not given:
            problems.append(f'{where}: a completed answer says where the result is in url_or_path')
        if assets_dir is None:
            problems.append(f'{where}: give --assets-dir so the result can be found and fingerprinted')
            continue
        try:
            staged = Path(source(target, assets_dir))
            if given and not re.match(r'^https?://', given, re.I) and Path(given).is_file() and not staged.is_file():
                # The runner wrote the file somewhere else on this machine: it is read from there, and the answer must
                # still be a file under the assets folder at the planned path before anything is recorded.
                problems.append(f'{where}: the result is at {given}; move it to {target} under the assets folder, where '
                                'the spec will name it')
                continue
        except ValueError as error:
            problems.append(f'{where}: {error}')
            continue
        if not staged.is_file():
            problems.append(f'{where}: the result is not staged at {target} under the assets folder; download it there '
                            '(media is never committed)')
            continue
        if staged.suffix.lower() not in request['result']['extensions']:
            problems.append(f'{where}: {staged.name} is not a {request["kind"]} file ({", ".join(request["result"]["extensions"])})')
        sha = sha256_file(staged)
        if answer.get('sha256') and answer['sha256'] != sha:
            problems.append(f'{where}: the staged file is not the one the answer describes: its sha256 differs')
        asset = {**request['result']['asset'], 'sha256': sha, 'job_id': str(job_id or '').strip()}
        if paid and _number(answer.get('credits_used')):
            asset['credits'] = answer['credits_used']
        for place in request['slots']:
            if place['where'] != 'object':
                continue
            problem = generated_plate_problem(asset, place['device'])
            if not problem and is_layer(asset, place['device']):
                problem = layer_receipt_problem(asset, staged)
            if problem:
                problems.append(f'{where}: object {place["object"]}: {problem}')
        if request['tool'] == 'hyperframes' and not any(p['where'] == 'object' for p in request['slots']):
            problem = layer_receipt_problem(asset, staged)
            if problem:
                problems.append(f'{where}: {problem}')
        problem = _depicts_problem(asset['id'], asset['kind'], asset.get('depicts'), asset['tool'])
        if problem:
            problems.append(f'{where}: {problem}')
        row.update(asset=asset, staged=str(staged))
    return rows, problems


def binding_problem(plan_doc: dict, spec_file: Path, ve_dir: Path) -> str | None:
    """Why the answers may not be recorded into this spec, or None: the spec file is the one the plan was written for.

    A plan is approved against one spec. The spec's sha256 must be the one the plan holds, or, after an earlier
    record of this same plan, the one that record left behind (assets.recorded.json, spec_sha256_after), so recording
    twice, or recording a late answer, still works. Any other change to the spec means the plan is for a spec that no
    longer exists, and it is planned again."""
    bound = plan_doc.get('spec_sha256') if isinstance(plan_doc, dict) else None
    if not bound:
        return (f'{REQUESTS_FILE} does not say which spec it was written for (spec_sha256), so its answers cannot be '
                'tied to this one. Write the plan with python scripts/ve.py assets plan <piece>')
    current = sha256_file(spec_file)
    if current == bound:
        return None
    last = Path(ve_dir) / RECORDED_FILE
    if last.is_file():
        try:
            done = load_json(last)
        except (OSError, ValueError):
            done = None
        if isinstance(done, dict) and done.get('plan_sha256') == plan_doc.get('plan_sha256') \
                and done.get('spec_sha256_after') == current:
            return None
    return (f'{Path(spec_file).name} changed after the plan was written (the plan is for the spec with sha256 '
            f'{bound[:12]}, and the file is now {current[:12]}). A plan approved against one spec is not recorded into '
            'another: run ve assets plan again, then record')


def swap_problems(rows: list[dict], spec: dict, ledger_rows: list[dict]) -> list[str]:
    """A finished job that is already recorded keeps the file it was recorded with.

    When the spec, or a completed line of the generation ledger, already holds this asset under this job id with one
    sha256, and the staged file now has another, the file was replaced after it was recorded. That is refused: the
    same job id never comes to stand for a different file. A new file is a new job (ve assets plan --remake)."""
    problems = []
    assets = {a.get('id'): a for a in spec.get('assets', [])}
    for row in rows:
        asset = row.get('asset')
        if not asset:
            continue
        held = []
        prior = assets.get(asset['id'])
        if recorded(prior) and prior['job_id'] == asset['job_id']:
            held.append(('the spec', prior['sha256']))
        held += [(LEDGER_FILE, line['sha256']) for line in ledger_rows
                 if line.get('asset_id') == asset['id'] and line.get('job_id') == asset['job_id']
                 and line.get('status') == 'completed' and line.get('sha256')]
        for where, sha in dict.fromkeys(held):
            if sha != asset['sha256']:
                problems.append(f'{asset["id"]}: job {asset["job_id"]} is already recorded in {where} with the file whose '
                                f'sha256 is {sha[:12]}, and the staged file at {asset["path"]} is now a different one '
                                f'({asset["sha256"][:12]}). A recorded job never comes to stand for another file: put '
                                'the recorded file back, or plan the asset again with --remake and record the new job')
    return problems


def check_record(plan_doc: dict, responses, spec_file: Path, ve_dir: Path, *, assets_dir) -> tuple[list[dict], list[str]]:
    """Everything record checks before it writes, with nothing written: the plan is for this spec (binding_problem),
    each answer fits its request and its staged file (check_responses), and no recorded job's file was replaced
    (swap_problems). Returns (rows, problems)."""
    problems = []
    bound = binding_problem(plan_doc, spec_file, ve_dir)
    if bound:
        problems.append(bound)
    rows, found = check_responses(plan_doc, responses, assets_dir=assets_dir)
    problems += found
    problems += swap_problems(rows, load_json(spec_file), _ledger_rows(ve_dir))
    return rows, problems


def merge_assets(spec: dict, new: list[dict]) -> dict:
    """The spec with each recorded asset added, or put in place of the generated asset of the same id. An asset that
    is not generated is never replaced."""
    out = copy.deepcopy(spec)
    assets = out.setdefault('assets', [])
    for asset in new:
        index = next((i for i, a in enumerate(assets) if a.get('id') == asset['id']), None)
        if index is None:
            assets.append(asset)
        elif assets[index].get('origin') != 'generated':
            raise ValueError(f'{asset["id"]} is a {assets[index].get("origin")} asset in the spec; a generated result never '
                             'replaces a real one')
        else:
            kept = {k: v for k, v in assets[index].items() if k in ('label', 'depicts', 'licence')}
            assets[index] = {**asset, **{k: v for k, v in kept.items() if k not in asset or k == 'label'}}
    return out


def record(spec_file: Path, ve_dir: Path, *, assets_dir, responses_path=None, write_spec=True, validate=None,
           add_credits=None, now: str | None = None) -> dict:
    """Check the answers and record them: the spec's assets, assets.recorded.json and the generation ledger.

    The spec must be the one the plan was written for (binding_problem), and a job already recorded keeps its file
    (swap_problems). All or nothing: any problem raises ValueError naming every one, and nothing is written. validate is the spec's
    schema check (velib.lint.schema by default), run on the changed spec before it replaces the file. add_credits is
    ledger.add by default, called once for each paid job newly entered in the generation ledger."""
    ve_dir = Path(ve_dir)
    plan_file = ve_dir / REQUESTS_FILE
    answers_file = Path(responses_path) if responses_path else ve_dir / RESPONSES_FILE
    if not plan_file.is_file():
        raise ValueError(f'no {REQUESTS_FILE} in {ve_dir}: run ve assets plan first')
    if not answers_file.is_file():
        raise ValueError(f'no {answers_file.name} in {answers_file.parent}: the runner writes it as it runs the plan')
    plan_doc = load_json(plan_file)
    rows, problems = check_record(plan_doc, load_json(answers_file), spec_file, ve_dir, assets_dir=assets_dir)
    if problems:
        raise ValueError('the answers cannot be recorded: ' + '; '.join(problems))
    spec = load_json(spec_file)
    new = [row['asset'] for row in rows if row['asset']]
    changed = merge_assets(spec, new)
    if write_spec and new:
        if validate is None:
            from .lint import schema as validate  # noqa: PLC0415
        trial = Path(spec_file).with_name('.' + Path(spec_file).stem + '.assets-check.json')
        try:
            write_json(trial, changed)
            _checked, found = validate(trial)
        finally:
            trial.unlink(missing_ok=True)
        if found:
            raise ValueError('the spec would not pass its schema with these assets, so nothing was recorded: '
                             + '; '.join(found[:5]))
    stamp = now or datetime.now(timezone.utc).isoformat(timespec='seconds')
    known = {(r.get('asset_id'), r.get('job_id'), r.get('status')) for r in _ledger_rows(ve_dir)}
    lines = []
    for row in rows:
        request, answer = row['request'], row['answer']
        if row['status'] == 'not_run':
            continue
        line = {'ts': stamp, 'piece': plan_doc['piece'], 'asset_id': request['asset_id'], 'tool': request['tool'],
                'job': request['job'], 'model': answer.get('model') or (request.get('arguments') or {}).get('params', {}).get('model'),
                'job_id': answer.get('job_id'), 'status': row['status'], 'provider': request.get('provider'),
                'credits_estimated': request.get('estimated_credits'), 'credits_used': answer.get('credits_used'),
                'path': request['result']['path'] if row['asset'] else None,
                'sha256': row['asset']['sha256'] if row['asset'] else None,
                'plan_sha256': plan_doc['plan_sha256'], 'used_fallback': bool(answer.get('used_fallback')),
                'adjustments': answer.get('adjustments'), 'error': answer.get('error')}
        if (line['asset_id'], line['job_id'], line['status']) not in known:
            lines.append(line)
    if write_spec and new:
        write_json(spec_file, changed)
    if lines:
        path = ve_dir / LEDGER_FILE
        with path.open('a', encoding='utf-8', newline='\n') as handle:
            for line in lines:
                handle.write(json.dumps(line, ensure_ascii=False, allow_nan=False) + '\n')
        if add_credits is None:
            from . import ledger  # noqa: PLC0415
            add_credits = ledger.add
        for line in lines:
            if line['provider'] and _number(line['credits_used']) and line['credits_used'] > 0:
                add_credits(str(Path(ve_dir).parent), 'credits', line['credits_used'],
                            f'{line["tool"]} {line["job"]} for {line["asset_id"]}, job {line["job_id"]}')
    unfinished = [{'asset_id': row['request']['asset_id'], 'status': row['status'], 'job_id': row['answer'].get('job_id'),
                   'error': row['answer'].get('error'), 'fallback': row['request']['fallback']['what'],
                   'used_fallback': bool(row['answer'].get('used_fallback'))}
                  for row in rows if not row['asset']]
    answered = {row['request']['id'] for row in rows}
    doc = {'schema': RECORDED_SCHEMA, 'piece': plan_doc['piece'], 'recorded_at': stamp,
           'plan_sha256': plan_doc['plan_sha256'], 'responses_sha256': sha256_file(answers_file),
           'spec_sha256_planned': plan_doc['spec_sha256'], 'spec_sha256_after': sha256_file(spec_file),
           'assets': new, 'spec_written': bool(write_spec and new),
           'changed_by_provider': [{'asset_id': row['request']['asset_id'], 'adjustments': row['answer']['adjustments']}
                                   for row in rows if row['answer'].get('adjustments')],
           'unfinished': unfinished,
           'not_answered': [r['id'] for r in plan_doc['requests'] if r['ready'] and r['id'] not in answered],
           'ledger_lines': len(lines)}
    write_json(ve_dir / RECORDED_FILE, doc)
    return doc


def status(ve_dir: Path) -> list[str]:
    """Where a piece's generation stands, read from its files: planned, answered, recorded."""
    ve_dir = Path(ve_dir)
    if not (ve_dir / REQUESTS_FILE).is_file():
        return [f'no plan yet: python scripts/ve.py assets plan <piece> writes {REQUESTS_FILE}']
    doc = load_json(ve_dir / REQUESTS_FILE)
    lines = [f'plan {doc.get("plan_sha256", "")[:12]}: {doc["totals"]["requests"]} request(s), {doc["totals"]["ready"]} '
             f'ready, {doc["totals"]["blocked"]} blocked']
    if doc.get('plan_sha256') != plan_hash(doc):
        lines.append('the plan was edited after it was written: plan again')
    rows = _ledger_rows(ve_dir)
    by_asset = {}
    for row in rows:
        by_asset[row['asset_id']] = row
    for r in doc['requests']:
        last = by_asset.get(r['id'])
        lines.append(f'{r["id"]}: ' + (f'{last["status"]}, job {last["job_id"]}, {last["credits_used"] or 0:g} credits'
                                       if last else 'ready, not run' if r['ready'] else 'blocked'))
    return lines
