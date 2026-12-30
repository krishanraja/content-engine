"""ve lint: the schema gate (zod, via check-spec.ts) plus the crew lints. Each finding is one line:
`CODE path: message`. Errors block a render; there are no warnings, only fixes or an override_reason."""
from __future__ import annotations

import json
import math
import re
from pathlib import Path

from .common import picked_caption, CONFIG, ROOT, load_json, run

HEX = re.compile(r'#[0-9a-fA-F]{6}\b|#[0-9a-fA-F]{3}\b')
DIGIT = re.compile(r'\d')
DATA_DEVICES = {'kinetic_stat', 'bar_compare', 'test_grid', 'record_card', 'bar_race'}
SOUNDED_VERBS = {'enter', 'stamp', 'mark'}   # the moves a sound can sit on; none needs one (ruling 11)
SOUND_FROM = '2026-11-09'                      # the date the 9 Nov guards bind from (creative_direction.MOTION_FROM)
WORDS_PER_SECOND = 2.6  # Krish's measured read rate, used only before ingest gives real times
LONG_CUT_S = 90  # a cut allowed past this is a long cut: its bed is episode_bed


def short_cut() -> dict:
    """The short (tall) cut's limits, house rule TWO_CUTS: the JSON between // SHORT_CUT:BEGIN and :END in the house
    rules. Ruling (Krish, 2026-11-16), of Growth's audience brief, changes 1 and 2: "apply 1 to 6 from the next piece
    you make this week" (verticals that win their first two seconds). Ruling (Krish, 2026-11-17): 60 to 90 seconds,
    about the length of his AI music short ("75 word script is insanely short")."""
    text = (ROOT / 'apps' / 'control-plane' / 'api' / '_houseRules.ts').read_text(encoding='utf-8')
    block = text.split('// SHORT_CUT:BEGIN', 1)[1].split('// SHORT_CUT:END', 1)[0]
    return json.loads(block[block.index('{'):block.rindex('}') + 1])


def lifted_short_s(spec: dict) -> int | None:
    """The seconds a 9:16 short may run when config/short-cuts.json lifts this piece's short cut (short_cut.lift_for), else None."""
    import sys  # noqa: PLC0415
    sys.path.insert(0, str(ROOT / 'scripts' / 'post-pack'))
    import short_cut as lift_config  # noqa: PLC0415
    lift = lift_config.lift_for(spec.get('piece_id'))[0]
    return lift_config.most_s(lift) if lift else None


# His name, a spelling or handle of it, or a possessive of it ("KRISH'S TEST", "@TheRealKrisho", "krishraja.com").
# Krish, 28 Oct 2026: "Remember, no content refers to Krish, ever." One pattern: copy-lint's no_name once
# config/copy-lint.json carries it, this same regex until then. "Raja" alone and "Krishna" pass.
NO_NAME = (r'\b(?:the[ \t_.-]?real[ \t_.-]?krisho|krisho|krish(?:an)?raja\d*|krish(?:an)?(?:[ \t]+raja)?)\b', 'i')
NOT_PUBLIC = {'src', 'id', 'path'}  # device params that name a file or an id, never words on screen


def schema(spec_path: Path) -> tuple[dict | None, list[str]]:
    # Installed TypeScript in-process, matching ve_compile_test.py. Avoid
    # tsx/esbuild's child process (EPERM in the Windows card sandbox).
    code = r"""
const fs = require('node:fs'), ts = require('typescript'), Module = require('node:module');
const resolve = Module._resolveFilename;
Module._resolveFilename = function(id, parent, ...rest) {
  try { return resolve.call(this, id, parent, ...rest); }
  catch (error) {
    if (id.startsWith('.') && id.endsWith('.js')) return resolve.call(this, id.slice(0, -3) + '.ts', parent, ...rest);
    throw error;
  }
};
require.extensions['.ts'] = (module, filename) => module._compile(ts.transpileModule(fs.readFileSync(filename, 'utf8'), {
  compilerOptions: { module: ts.ModuleKind.CommonJS, target: ts.ScriptTarget.ES2022, esModuleInterop: true }
}).outputText, filename);
process.argv = [process.argv[0], 'check-spec.ts', process.argv[1], '--normalized'];
require('./packages/contracts/scripts/check-spec.ts');
"""
    result = run(['node', '-e', code, str(spec_path)])
    if result.returncode == 0:
        return json.loads(result.stdout), []
    lines = [line for line in (result.stdout + result.stderr).splitlines() if line.strip()]
    return None, lines or [f'SCHEMA (root): check-spec exited {result.returncode}']


def _strings(node, path=''):
    if isinstance(node, dict):
        for key, value in node.items():
            yield from _strings(value, f'{path}.{key}' if path else key)
    elif isinstance(node, list):
        for index, value in enumerate(node):
            yield from _strings(value, f'{path}.{index}')
    elif isinstance(node, str):
        yield path, node


def no_name_pattern() -> re.Pattern:
    regex, flags = NO_NAME
    rules = CONFIG.parent / 'copy-lint.json'
    if rules.is_file():
        for rule in load_json(rules).get('patterns', []):
            if rule.get('id') == 'no_name':
                regex, flags = rule['regex'], rule.get('flags', '')
    bits = re.ASCII | (re.IGNORECASE if 'i' in flags else 0) | (re.MULTILINE if 'm' in flags else 0)
    return re.compile(regex, bits)


def public_strings(spec: dict):
    """The spec's words that reach the screen: device params (never a src, id or path), each dataset's producer
    label, unit and row labels, each why beat's question and each landing beat's landing. Records such as signed.by,
    licence and take_edits.why name him by right and are never read."""
    for index, obj in enumerate(spec.get('objects', [])):
        for path, text in _strings(obj.get('params', {}), f'objects.{index}.params'):
            if path.rsplit('.', 1)[-1] not in NOT_PUBLIC:
                yield path, text
    for index, dataset in enumerate(spec.get('datasets', [])):
        for key in ('producer_label', 'unit'):
            if isinstance(dataset.get(key), str):
                yield f'datasets.{index}.{key}', dataset[key]
        for row, entry in enumerate(dataset.get('rows', [])):
            if isinstance(entry.get('label'), str):
                yield f'datasets.{index}.rows.{row}.label', entry['label']
    for cut_id, cut in (spec.get('cuts') or {}).items():
        for index, beat in enumerate(cut.get('beats') or []):
            question = (beat.get('why') or {}).get('question')
            if isinstance(question, str):
                yield f'cuts.{cut_id}.beats.{index}.why.question', question
            for key in ('shows', 'open_question'):
                text = (beat.get('landing') or {}).get(key)
                if isinstance(text, str):
                    yield f'cuts.{cut_id}.beats.{index}.landing.{key}', text


def pending_devices_error(format_id: str, fmt: dict | None = None) -> str | None:
    """A format becomes usable only when all its pending devices are registered."""
    if fmt is None:
        fmt = load_json(CONFIG / 'formats' / f'{format_id}.json')
    pending = fmt.get('pending_devices', [])
    if not pending:
        return None
    devices = load_json(CONFIG / 'devices.json')['devices']
    missing = [name for name in pending if name not in devices]
    if missing:
        return f"format {format_id} needs devices not built yet: {', '.join(missing)}"
    return None


def locked_beat_ids(lock: dict, fmt: str) -> tuple[list[str], dict[str, list[str]]]:
    """The format's own locked beat names, and the beat names of every module format (role "module")."""
    own = lock['formats'][fmt]['beats']
    modules = {name: settings['beats'] for name, settings in lock['formats'].items()
               if name != fmt and settings.get('role') == 'module'}
    return own, modules


def beat_sequence_problem(lock: dict, fmt: str, ids: list) -> str | None:
    """A cut is the format's locked beats, in lock order and complete, plus any extra beats the story needs
    (hook, stats, the why rungs, the landing, close) and the beats of a module format (for example two-passports) in that module's
    order. A beat id the lock does not name has no golden frame: it is composition-checked only."""
    own, modules = locked_beat_ids(lock, fmt)
    if not ids:
        return f'beat ids must be {", ".join(own)} for format {fmt}'
    if [i for i in ids if i in own] != own:
        return f'beat ids must be {", ".join(own)} for format {fmt}'
    for name, names in modules.items():
        used = [i for i in ids if i in names and i not in own]
        if used != [n for n in names if n in used]:
            return f'module {name} beats must keep its order {", ".join(names)}'
    if len(set(ids)) != len(ids):
        return 'beat ids must be unique'
    return None


# The signature format is the why-ladder (Ruling, Krish, 2026-11-24: "the signature format is the 5 Whys; get rid of
# everything that suggests predictions, calls, dated, odds or scores"). A why beat climbs one rung (why: n, question,
# strength) and a landing beat is where the ladder lands (landing: shows, open_question): an insight and an open question
# handed to the viewer, never a verdict, a forecast, odds, a confidence number or a lesson for leaders. The dated call,
# its beat and its card are gone; a spec that still carries one is refused.
WHY_STRENGTHS = ('documented', 'inferred', 'open')
# Ported from WHY_LANDING_VETO, WHY_LANDING_INSTRUCTION and landingVetoes in packages/contracts/src/whys.ts, so this lint
# refuses exactly what the contract refuses: stated odds and stated confidence, never the bare nouns. "Spotify now keeps
# 30% of every AI track's royalties" and "consumer confidence fell" are facts a landing may carry; "a 70% chance" is not.
# Keep the two in step.
LANDING_VETO = (
    ('a forecast', re.compile(
        r"\b(?:predict(?:s|ed|ion|ions)?|forecast(?:s|ed|ing)?|(?:is|are) (?:going|set|poised|likely|expected|bound) to|"
        r"will (?:soon|likely|probably|eventually|inevitably|definitely|certainly|replace|kill|win|lose|collapse|dominate|"
        r"disappear|overtake|become)|by (?:the end of )?(?:19|20)\d\d\b|in the (?:next|coming) (?:few )?(?:\d+ )?"
        r"(?:days|weeks|months|years|decades?))", re.I)),
    ('odds', re.compile(
        r"\b(?:(?:the )?odds (?:are|favou?rs?)|long shot|sure thing|chances are|(?:high|low|good|slim|strong|real|even) "
        r"(?:probability|likelihood|chance) (?:of|that))\b|\d{1,3}(?:\.\d+)?\s?(?:%|per ?cent)\s*(?:chance|likely|likelihood|probability)",
        re.I)),
    ('a confidence number', re.compile(
        r"\b(?:how sure|how confident|confidence (?:level|score|rating|number|interval)|(?:with|at) (?:high|low|medium|moderate|full) "
        r"confidence|(?:we|i)(?:'re|'m| are| am) (?:sure|certain|confident))\b|\d{1,3}(?:\.\d+)?\s?(?:%|per ?cent)\s*(?:sure|confident|certain)",
        re.I)),
    ('a verdict or a lesson', re.compile(
        r"\b(?:lessons? for (?:leaders|executives|ceos|founders|boards|managers|business(?:es)?)|the real question for leaders|"
        r"(?:the|our) verdict|our call|the call is|the (?:key )?takeaway (?:is|here)|takeaway:|the bottom line is|bottom line:)", re.I)),
)
# Telling someone what to do: in what the landing shows, and in the open question only when it is not a question.
LANDING_INSTRUCTION = re.compile(
    r"\b(?:leaders|executives|ceos|founders|boards|managers|businesses|companies|you) (?:should|must|need to|have to|ought to)\b", re.I)


def landing_vetoes(landing: dict) -> list[tuple[str, str]]:
    """The words in a landing that read as a verdict, forecast, odds, confidence or a lesson: [(kind, said)].
    The same reading as landingVetoes in packages/contracts/src/whys.ts."""
    shows = str(landing.get('shows') or '').strip()
    question = str(landing.get('open_question') or '').strip()
    text = f'{shows}\n{question}'
    out = []
    for kind, rx in LANDING_VETO:
        m = rx.search(text)
        if m:
            out.append((kind, m.group(0).strip()))
    if not any(kind == 'a verdict or a lesson' for kind, _ in out):
        asked = re.search(r"\?[\"'”’)]*$", question) is not None
        m = LANDING_INSTRUCTION.search(shows) or (None if asked else LANDING_INSTRUCTION.search(question))
        if m:
            out.append(('a verdict or a lesson', m.group(0).strip()))
    return out


def why_ladder_problems(where: str, beats: list) -> list[str]:
    """A cut's why rungs climb in order, each beat that climbs one names it, at most one landing closes the climb, and
    the landing hands the viewer an open question without a verdict, forecast, odds or confidence."""
    out: list[str] = []
    last_n = 0
    landing_at = None
    for index, beat in enumerate(beats):
        at = f'{where}.beats.{index}'
        role = beat.get('role')
        if role == 'call':
            out.append(f'story.no_call {at}: the dated call beat is retired; the ladder lands on a landing beat instead '
                       '(Ruling, Krish, 2026-11-24: "the signature format is the 5 Whys")')
            continue
        why, landing = beat.get('why'), beat.get('landing')
        if role == 'why':
            if not isinstance(why, dict) or not isinstance(why.get('n'), int) or not str(why.get('question') or '').strip() \
                    or why.get('strength') not in WHY_STRENGTHS:
                out.append(f'story.why {at}.why: a why beat names its rung: n, question and strength ({", ".join(WHY_STRENGTHS)})')
            else:
                if why['n'] <= last_n:
                    out.append(f'story.why {at}.why.n: the rungs climb in order; Why {why["n"]} comes after Why {last_n}')
                last_n = max(last_n, why['n'])
                if landing_at is not None:
                    out.append(f'story.why {at}: a rung after the landing; the ladder lands once, at the top of the climb')
        elif why is not None:
            out.append(f'story.why {at}.why: only a why beat names a rung')
        if role == 'landing':
            if landing_at is not None:
                out.append(f'story.landing {at}: one landing per cut')
            landing_at = index
            if not isinstance(landing, dict) or not str(landing.get('shows') or '').strip() or not str(landing.get('open_question') or '').strip():
                out.append(f'story.landing {at}.landing: a landing beat carries what this shows and the open question (landing: shows, open_question)')
            else:
                if not landing['open_question'].rstrip().endswith('?'):
                    out.append(f'story.landing {at}.landing.open_question: the landing hands the viewer an open question; end it on a question mark')
                for kind, said in landing_vetoes(landing):
                    out.append(f'story.landing {at}.landing: "{said}" reads as {kind}; '
                               'the ladder lands on what this shows and an open question (Ruling, Krish, 2026-11-24)')
        elif landing is not None:
            out.append(f'story.landing {at}.landing: only a landing beat carries the landing')
    return out


# Krish, 2026-11-03: "I even gave literal inspiration in the inspiration board on the quality I expect, and also the
# subtitle builds we could have." A spec names the board cards it is held to: one each for look, motion and the
# caption build. Pieces publishing on or before 5 Nov were in flight when this gate landed and are exempt.
REFERENCE_ROLES = ('look', 'motion', 'captions')
REFERENCE_FROM = '2026-11-06'


def reference_lints(spec: dict) -> list[str]:
    day = spec.get('publish_day')
    if day and day < REFERENCE_FROM:
        return []
    refs = spec['brand'].get('references') or []
    out = []
    for role in REFERENCE_ROLES:
        if not any(role in r.get('for', []) for r in refs):
            out.append(f'reference.required brand.references: name an inspiration-board card for {role} '
                       f'(id, card, for, drive_id, takeaway); take it from the board: GET /api/inspiration/candidates, '
                       f'or ve init')
    # A card is named by its board id, so the board, the making record and card_uses join on it (Wave 3,
    # docs/handovers/2026-11-03-engine-audit.md). Whether the id is a live production card is checked online by ve refs;
    # lint stays offline and deterministic.
    for index, ref in enumerate(refs):
        if not ref.get('id'):
            out.append(f'reference.id brand.references.{index}: {ref["card"]} needs its Inspiration card id '
                       '(inspiration_items.id); read it from GET /api/inspiration/cards or the candidates route')
        if ref.get('offered'):
            out.append(f'reference.offered brand.references.{index}: {ref["card"]} was offered by ve init, not chosen; '
                       'open the card, confirm it serves this piece and delete "offered", or replace it')
    ids = [r['id'] for r in refs if r.get('id')]
    for card_id in sorted({i for i in ids if ids.count(i) > 1}):
        out.append(f'reference.duplicate brand.references: card id {card_id} is listed twice; give it one entry with every role it serves')
    cards = [r['card'] for r in refs]
    for card in sorted({c for c in cards if cards.count(c) > 1}):
        out.append(f'reference.duplicate brand.references: {card} is listed twice; give it one entry with every role it serves')
    return out


def motion_style_problems(spec: dict) -> list[str]:
    """style.motion: one module from the motion layer of config/style-references.json, with the point it lands. The
    same rule and start date the creative direction uses (scripts/post-pack/creative_direction.py motion_problems), so
    the ve route and the quick-edit direction can never hold different motion rules."""
    import sys
    from .common import ROOT
    sys.path.insert(0, str(ROOT / 'scripts' / 'post-pack'))
    import creative_direction  # noqa: E402
    return creative_direction.motion_problems(spec)


def motion_not_drawable(spec: dict) -> list[str]:
    """style.motion names a style the renderer cannot draw yet (kit/motion-profiles.json needs_device): compile would
    carry only its id and the cut would render in the house motion without a word (fleet audit 14 Nov, ve-1). Refused
    here until its device is built and Krish says yes to its test render."""
    from .compile import MOTION_PROFILES, STYLE_BANK  # noqa: PLC0415
    module = ((spec.get('style') or {}).get('motion') or {}).get('module')
    if not module:
        return []
    bank = json.loads(STYLE_BANK.read_text(encoding='utf-8'))
    style = next((m for m in bank.get('bank') or [] if m.get('id') == module and m.get('layer') == 'motion'), {})
    if style.get('renderer') == 'creago':
        if 'needs_host' in (style.get('ve_route') or []):
            return [f'motion.not_drawable style.motion.module: {module} is a Creago style and no Creago home computer is '
                    'registered yet (config/ve/tools.json creago.host), so nothing can draw its plates; pick a style the '
                    'renderer draws, or register the host and run python scripts/ve/creago_bank.py import']
        return []
    table = json.loads(MOTION_PROFILES.read_text(encoding='utf-8'))
    if module in table.get('needs_device', []):
        return [f'motion.not_drawable style.motion.module: {module} waits on its own device (kit/motion-profiles.json '
                'needs_device), so the cut would render in the house motion; pick a style the renderer draws']
    if module == 'speech-only':
        return speech_only_problems(spec)
    evidence = table.get('profiles', {}).get(module, {}).get('evidence')
    if evidence:
        return evidence_motion_problems(spec, evidence, style['ve_route'])
    return []


def speech_only_problems(spec: dict) -> list[str]:
    """The only moving text on the take is the spoken line. The title and close remain separate."""
    from .compile import BILL_CAPTIONS, cut_layout_mode  # noqa: PLC0415
    style = spec['style']
    camera = style.get('camera') or {}
    errors = []
    if (style.get('look') != 'news-bill' or picked_caption(spec) not in BILL_CAPTIONS
            or (style.get('captions') or {}).get('placement') != 'chin'):
        errors.append('select a News Bill caption with placement chin')
    if (camera.get('move', 'none') != 'none' or camera.get('hits') or camera.get('focus')
            or (style.get('transitions') or {}).get('kind', 'cut') != 'cut'):
        errors.append('keep the camera still and cut directly between beats')
    if (spec.get('audio') or {}).get('master') != 'take':
        errors.append('use audio.master take so the presenter stays on screen')
    for cid, cut in spec['cuts'].items():
        if (cut.get('aspect') != '9:16' or not cut.get('take') or cut_layout_mode(spec, cid) != 'anchor'
                or cut.get('impact') or spec.get('format') in ('voice-led-pictures', 'why-ladder-v5')):
            errors.append(f'cuts.{cid} needs a vertical 9:16 anchor take without zooms')
        if cid in (spec.get('character') or {}).get('cuts', []):
            errors.append(f'cuts.{cid} cannot include a character track')
        for i, beat in enumerate(cut['beats']):
            if (beat.get('uses') or beat.get('events') or beat.get('shot') not in ('anchor', 'title', 'end')
                    or beat.get('layout') in ('SPLIT', 'WINDOW') or beat.get('face', 'full') != 'full'
                    or beat.get('plate', {}).get('source') != 'take' or beat.get('transition_out', 'cut') != 'cut'
                    or any(beat.get(k) for k in ('why', 'landing', 'world', 'chapter', 'cutaway', 'backdrop'))):
                errors.append(f'cuts.{cid}.beats.{i} must keep the speaker on screen without other graphics')
    return [f'motion.not_drawable speech-only: {e}' for e in errors]


def speech_cues(cut: dict, cut_id: str, title: dict | None, directory: Path | None) -> set[int]:
    """Count a spoken word once, even when emphasised. Before alignment only authored emphases are known.
    A held title hides the words between its last cue and the end of its beat."""
    from . import grammar  # noqa: PLC0415
    from .compile import _frame  # noqa: PLC0415
    if directory is None or not (directory / f'words.{cut_id}.json').is_file():
        cues = set(cut['captions'].get('emphasis', []))
    else:
        frames = {}
        for w, row in sorted((grammar._words(directory, cut_id) or {}).items()):
            onset = row['onset_s']
            text = row.get('word') or row.get('text')
            if (type(onset) in (int, float) and math.isfinite(onset) and onset >= 0
                    and isinstance(text, str) and text.strip()):
                frames.setdefault(_frame(onset), w)
        cues = set(frames.values())
    for removed in (cut.get('edit') or {}).get('remove', []):
        cues = {w for w in cues if not removed['from_w'] <= w <= removed['to_w']}
    if title:
        end = next((b['span']['to_w'] for b in cut['beats'] if b['span']['to_w'] >= title['to_w']), title['to_w'])
        cues = {w for w in cues if not title['to_w'] < w <= end}
    return cues


def evidence_motion_problems(spec: dict, evidence: str, devices: list[str]) -> list[str]:
    """A device-specific style must visibly run in each full cut. A proof excerpt can miss its beat."""
    matching = {o['obj'] for o in spec.get('objects', []) if o['device'] in devices}
    count = evidence == 'measure-line'
    out = []
    for cut_id, cut in spec.get('cuts', {}).items():
        if cut.get('excerpt'):
            continue
        events = [e for b in cut['beats'] for e in b.get('events', [])
                  if e['obj'] in matching and e['obj'] in b.get('uses', [])]
        # Enter and count_to can land on the same word. They must belong to the same object while it is visible.
        visible = set()
        for event in sorted(events, key=lambda e: (e['at_w'], e['verb'] != 'enter')):
            obj, verb = event['obj'], event['verb']
            if verb == 'enter':
                visible.add(obj)
                if not count:
                    break
            elif verb == 'exit':
                visible.discard(obj)
            elif verb == 'count_to' and obj in visible:
                break
        else:
            cues = 'enter and count_to on the same visible object' if count else 'an enter cue'
            out.append(f'motion.not_drawable cuts.{cut_id}: {evidence} needs {" or ".join(devices)} with {cues} '
                       'or its motion will never appear in this cut')
    return out


STEADY_FROM = '2026-11-18'   # the caption rules bind from the day Krish gave them; an earlier piece is not refused mid-piece (F33)


def caption_steady_problems(spec: dict) -> list[str]:
    """captions.steady: a word-mode cut (one word a page, brand.captions "word") never takes a caption style whose new word
    lands somewhere else from page to page. Krish, 2026-11-18, of the Tue 17 short in art-directed: "They are really
    jolty, and each word moving from left to right is really hard to look at and stressful. We can't have each new word
    appear somewhere else on the screen, and we need the previous word to stick around for a tiny bit longer." The styles
    that do it are measured in real Chromium (scripts/audit-caption-steady.ts, config/ve/caption-steady.json).

    Only a cut with no picked caption style is measured: a picked style (style.captions.theme) turns word mode off in
    compile (word_mode), so its one-word pages are never drawn and measuring them refused a layout nobody sees."""
    day = spec.get('publish_day')
    if not day or day < STEADY_FROM or (spec.get('brand') or {}).get('captions') != 'word':
        return []
    if ((spec.get('style') or {}).get('captions') or {}).get('theme'):
        return []
    chosen = (spec.get('brand') or {}).get('caption_theme')
    measured = (load_json(CONFIG / 'caption-steady.json').get('styles') or {}).get(chosen)
    if not measured or not measured.get('anchor_moves'):
        return []
    return [f'captions.steady style.captions.theme: {chosen} puts each new word somewhere else on the screen on a one-word page '
            f'(its anchor strays {max(measured.get("x_anchor_spread_px") or 0, measured.get("y_anchor_spread_px") or 0)} px between words, '
            'config/ve/caption-steady.json). Krish, 2026-11-18: "We can\'t have each new word appear somewhere else on the screen"; '
            'pick a style whose words land in one place']


def look_named_problems(spec):
    """An unsigned spec for a piece from the day the default look changed names its look, so a new cut is never drawn in
    v5 only because nobody said (config/look.json). A signed spec, or an older piece, is read as it was signed: v5."""
    import sys  # noqa: PLC0415
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    import look as looks  # noqa: PLC0415
    config = looks.config()
    if spec.get('signed') or (spec.get('style') or {}).get('look') or (spec.get('publish_day') or '') < config['before']['day']:
        return []
    return [f'look.named style.look: a new piece says which look it is drawn in: "{config["default"]}", the default, or "v5" by name '
            '(docs/ve/cards/library/NEWS-BILL.md)']


def motion_lints(spec: dict) -> list[str]:
    """The premium motion standard (docs/ve/MOTION_STANDARD.md) where a spec alone can show it."""
    out = []
    objects = {o['obj']: o for o in spec['objects']}
    if spec['signature']['hero']['device'] == 'stamp':
        out.append('motion.stamp_not_hero signature.hero.device: the stamp draws fixed 30 px mono text; it labels, it is '
                   'never the hero (docs/ve/MOTION_STANDARD.md)')
    # No captions.word_default: it forced brand.captions "word" on face-with-proof while compile turns word mode off the
    # moment a caption style is picked (compile.py, word_mode), so it refused specs for a build that is never drawn.
    day = spec.get('publish_day')
    picked = picked_caption(spec)
    if (spec['format'] == 'face-with-proof' and spec['brand'].get('captions') != 'word' and not picked
            and not (day and day < REFERENCE_FROM)):
        # A picked caption style draws its own phrase pages (compile turns word mode off), so the rule asks only of a cut
        # with none: there the word build is the signed default.
        out.append('captions.word_default brand.captions: face-with-proof with no caption style picked uses the word caption '
                   'build, one word at a time off the face (signed by Krish, 3 Nov 2026, docs/ve/MOTION_STANDARD.md); '
                   'set brand.captions "word" or pick a style (style.captions.theme)')
    out.extend(caption_steady_problems(spec))
    from .compile import look_caption  # noqa: PLC0415
    try:
        look_caption(spec)
    except ValueError as exc:
        out.append(f'captions.look {exc}')
    out.extend(look_named_problems(spec))
    out.extend(f'motion.required {problem}' for problem in motion_style_problems(spec))
    out.extend(motion_not_drawable(spec))
    from . import palettes  # noqa: PLC0415
    out.extend(palettes.spec_problems(spec))
    for cut_id, cut in spec['cuts'].items():
        for index, beat in enumerate(cut['beats']):
            used = [objects[name]['device'] for name in beat['uses'] if name in objects]
            if used and all(device == 'stamp' for device in used):
                out.append(f'motion.stamp_not_hero cuts.{cut_id}.beats.{index}: beat {beat["id"]} shows only stamps; '
                           'a stamp labels a hero card, it never carries a beat alone')
    return out


def palette_lints(spec: dict) -> list[str]:
    """brand.palette: each whole cut's opening, sting and close against config/brand-palette.json for its day
    (Ruling, Krish, 2026-11-12: "I approve the brand palette sheet, but only if it falls in line with the
    attached"). What ve will draw is read from compile, the one place it is decided: its close is ENDING_FRAMES
    long on both shapes, the plain v5 outro card (Ruling, Krish, 2026-11-26: "1 agreed"), and no cut carries a sting
    before its hook (Ruling, Krish, 2026-11-12: "Nothing before the hook, ever. Remove the sting exception for good.").
    A spec dated before the palette's applies_from is not checked."""
    import sys  # noqa: PLC0415
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    import brand_palette  # noqa: PLC0415
    from . import compile as ve_compile  # noqa: PLC0415
    from . import accent_kit  # noqa: PLC0415
    when = spec.get('publish_day')
    if not when:
        return accent_kit.accent_problems(spec)
    palette = brand_palette.load()
    series = str((spec.get('brand') or {}).get('series') or '').replace('.', '_')
    day = brand_palette.day(when, palette)
    kind = 'series' if day['kind'] == 'series' and day.get('series') == series else 'off'
    out = []
    for cut_id, cut in spec['cuts'].items():
        if cut.get('excerpt'):
            continue
        shape = {'16:9': '16x9', '9:16': '9x16'}.get(cut.get('aspect'))
        if not shape:
            continue
        sting = 'none'
        # Every cut dated from 26 Nov ends on the v5 outro card, the Library's outro, with no days row (Ruling, Krish,
        # 2026-11-26: "1 agreed"; V5Outro.tsx). A series cut dated 23 to 25 Nov keeps the retired sting close it was signed
        # with (F33); the palette leaves that close unchecked. One dated before keeps the statement card's days row.
        closes_on_sting = kind == 'series' and ve_compile._intro().close_wanted(shape, series, when)
        days_row = kind == 'series' and str(when)[:10] < ve_compile.V5_CLOSE['from'] and not (closes_on_sting and shape == '9x16')
        ids = ('sting_card', 'sting_beat') if closes_on_sting else ('statement_card', 'statement_beat')
        # The body compile will draw: the series pill on a wide series cut's section beats only for a cut dated before 27
        # Nov, never from it (Ruling, Krish, 2026-11-27: "agree"; marks_rule, ve compile bare_body).
        pill = 'section_beats' if kind == 'series' and shape == '16x9' and not ve_compile.bare_body(spec) else False
        record = {'date': when, 'format': 'long_cut' if shape == '16x9' else 'short_cut', 'shape': shape, 'kind': kind,
                  'opening': 'hook', 'sting': sting, 'body': {'series_pill': pill},
                  'close': {'id': ids[0] if shape == '16x9' else ids[1], 'sting': bool(closes_on_sting),
                            'seconds': getattr(ve_compile, 'ENDING_FRAMES_BY_ASPECT', {}).get(cut.get('aspect'), ve_compile.ENDING_FRAMES)
                            / ve_compile.FPS, 'days_row': days_row}}
        out += [f'brand.palette cuts.{cut_id}: {p}' for p in brand_palette.check(record, palette)]
    return out + accent_kit.accent_problems(spec)


TITLE_MOMENT_FROM = '2026-11-16'


def _title_words(text: str) -> list[str]:
    return [w for w in re.findall(r"[a-z0-9']+", str(text).lower()) if w not in {'the', 'a', 'an', 'of', 'to', 'and', 'is'}]


def title_moment_lints(spec: dict) -> list[str]:
    """title.moment: a series piece says its episode title as a natural sentence near the start, and the spec marks
    it so the renderer shows it as the title and the captions step aside (Krish, 2026-11-15: the episode title should be
    "integrated into a sentence seamlessly near the start of the video and the production suite knows that this is the
    moment to make it feel like the title, instead of regular captions"). From TITLE_MOMENT_FROM, on a series day."""
    when = spec.get('publish_day')
    if not when or when < TITLE_MOMENT_FROM:
        return []
    import sys  # noqa: PLC0415
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    import brand_palette  # noqa: PLC0415
    series = str((spec.get('brand') or {}).get('series') or '').replace('.', '_')
    day = brand_palette.day(when, brand_palette.load())
    if not (day['kind'] == 'series' and day.get('series') == series):
        return []
    moment = spec.get('title_moment')
    if not moment:
        return ['title.moment: a series piece names its episode title moment (title_moment: {title, line}): the sentence '
                'near the start where he says the title, shown as the title with the captions stepped aside (Krish, 2026-11-15)']
    title, line = _title_words(moment.get('title')), set(_title_words(moment.get('line')))
    if title and sum(w in line for w in title) / len(title) < 0.7:
        return ['title.moment: the line does not carry the title; the title is said inside a natural sentence']
    out = []
    for cut_id, span in (moment.get('spans') or {}).items():
        cut = spec['cuts'].get(cut_id)
        if cut is None:
            out.append(f'title.moment spans.{cut_id}: no such cut')
        elif span['to_w'] < span['from_w']:
            out.append(f'title.moment spans.{cut_id}: the span ends before it starts')
        elif cut.get('beats') and span['from_w'] > cut['beats'][min(2, len(cut['beats']) - 1)]['span']['to_w']:
            out.append(f'title.moment spans.{cut_id}: the title is said near the start, within the first three beats')
    return out


# INV-SYNTHETIC-OFF (config/ve/invariants.json; Krish, 2026-10-27: "on backup until trained and convincing"): no
# synthetic Krish voice or likeness until he approves it. That approval lives once, in krish-clone's registry
# (docs/REGISTRY.md there): one entry per approved clone, his exact words, the date and approved_sha256, the sha256 of
# exactly what he approved. His own say-so is enough (Ruling, Krish, 2026-11-15); a scored listening panel is optional.
# It is read live from krish-clone main, the way voice_score.mjs reads ai-harness, and only when a spec uses a synthetic
# capability or claims a synthetic approval, so every other lint stays offline. An unreadable or malformed registry
# refuses; it never passes.
SYNTHETIC_REGISTRY = 'https://raw.githubusercontent.com/krishanraja/krish-clone/main/config/synthetic-approvals.json'
SYNTHETIC_FORMAT = 'krish-clone.synthetic-approvals/1'
SYNTHETIC_KIND = {'voice_clone': 'voice', 'avatar': 'likeness', 'lipsync': 'likeness'}  # tools.json realism_test keys
SYNTHETIC_FIELDS = ('name', 'kind', 'platform', 'approved_sha256', 'approved_words', 'approved_on')
CLONE_NAME = re.compile(r':\s*([a-z][a-z0-9]*(?:-[a-z0-9]+)+)\s*$')


def synthetic_capabilities() -> dict[str, dict[str, str]]:
    """{tool: {capability: kind}} for each capability config/ve/tools.json holds behind the realism test. A capability
    this file has no kind for is 'unknown', which no registry entry matches, so it is refused until it is named here."""
    found: dict[str, dict[str, str]] = {}
    for tool, entry in load_json(CONFIG / 'tools.json')['tools'].items():
        for capability, ruling in (entry.get('requires_ruling') or {}).items():
            if ruling == 'realism_test':
                found.setdefault(tool, {})[capability] = SYNTHETIC_KIND.get(capability, 'unknown')
    return found


def synthetic_uses(spec: dict) -> list[dict]:
    """Each asset that is a synthetic Krish voice or likeness: its tool names a realism-test capability
    (elevenlabs.voice_clone:krish-voice-1, the clone's registry name after the colon), or it is generated footage from a
    tool whose ruled capabilities make a likeness (HeyGen's other slots only propose cuts of real footage), or it is a
    generated recording, which can only be a voice."""
    ruled = synthetic_capabilities()
    uses = []
    from . import voice_bank  # noqa: PLC0415
    for index, asset in enumerate(spec.get('assets') or []):
        tool = str(asset.get('tool') or '').strip().lower()
        # A stock ElevenLabs voice from the voice bank is never his voice or likeness: voice.clone_route holds it to the
        # bank instead (an approved stock voice; his own voice named as stock is refused there).
        if asset.get('kind') == 'voice' and voice_bank.stock_name(tool):
            continue
        head = CLONE_NAME.sub('', tool)  # the capability is read before the clone's name, never inside it
        base = re.split(r'[.:/\s]', head, maxsplit=1)[0]
        matched = [(owner, capability_kind) for owner, capabilities in ruled.items()
                   for capability, capability_kind in capabilities.items()
                   if re.search(r'(?<![a-z])' + capability.replace('_', '[ _-]?') + r'(?![a-z])', head)]
        kind = None
        if matched:
            kinds = {k for _, k in matched}
            kind = kinds.pop() if len(kinds) == 1 else 'unknown'  # two kinds in one tool fails closed
            owners = {o for o, _ in matched}
            if base not in ruled and len(owners) == 1:
                base = owners.pop()
        if asset.get('kind') == 'voice':  # a clone voice is a synthetic voice whatever its tool says; a likeness tool fails closed
            kind = 'voice' if kind in (None, 'voice') else 'unknown'
        if kind is None and asset.get('origin') == 'generated':
            if asset.get('kind') == 'recording':
                kind = 'voice'
            elif asset.get('kind') in ('broll', 'illustration') and 'likeness' in ruled.get(base, {}).values():
                kind = 'likeness'
        if kind:
            name = CLONE_NAME.search(tool)
            uses.append({'path': f'assets.{index}', 'tool': tool or '(no tool)', 'platform': base, 'kind': kind,
                         'name': name.group(1) if name else None, 'origin': asset.get('origin')})
    return uses


def fetch_synthetic_registry() -> str:
    """krish-clone's registry as main holds it now. curl honours the proxy on every machine ve runs on."""
    result = run(['curl', '-fsSL', '--max-time', '20', SYNTHETIC_REGISTRY])
    if result.returncode != 0:
        raise RuntimeError(f'curl exited {result.returncode}: {(result.stderr or "").strip()[:160]}')
    return result.stdout


def read_synthetic_registry(fetch=None) -> list[dict]:
    """The active entries. Raises on anything unreadable or malformed; the caller refuses."""
    data = json.loads((fetch or fetch_synthetic_registry)())
    if not isinstance(data, dict) or data.get('format') != SYNTHETIC_FORMAT:
        raise ValueError(f'format is not {SYNTHETIC_FORMAT}')
    entries = data.get('approvals')
    if not isinstance(entries, list):
        raise ValueError('approvals is not a list')
    for index, entry in enumerate(entries):
        if not isinstance(entry, dict) or any(not isinstance(entry.get(k), str) or not entry[k].strip() for k in SYNTHETIC_FIELDS):
            raise ValueError(f'approvals[{index}] is incomplete')
        if not re.fullmatch(r'[0-9a-f]{64}', entry['approved_sha256']):
            raise ValueError(f'approvals[{index}] has no approved_sha256')
    return [entry for entry in entries if not entry.get('withdrawn')]


def _synthetic_match(entry: dict, approval: dict) -> bool:
    return (approval.get('gate') == 'synthetic' and approval.get('by') == 'Krish'
            and approval.get('artifact_hash') == entry['approved_sha256']
            and approval.get('said') == entry['approved_words'] and approval.get('on') == entry['approved_on'])


def synthetic_lints(spec: dict, fetch=None) -> list[str]:
    """voice.synthetic: every synthetic Krish voice or likeness names an approved clone in krish-clone's registry, and
    the spec carries that clone's approval (approvals[gate=synthetic]: by Krish, said, on and artifact_hash, copied
    exactly from the registry entry). A synthetic approval the registry does not hold is refused too."""
    uses = synthetic_uses(spec)
    claimed = [(i, a) for i, a in enumerate(spec.get('approvals') or []) if a.get('gate') == 'synthetic']
    if not uses and not claimed:
        return []
    try:
        registry, unreadable = read_synthetic_registry(fetch), None
    except Exception as failed:  # noqa: BLE001 - any failure to read is a refusal, never a pass
        registry, unreadable = [], f'{type(failed).__name__}: {failed}'
    out = []
    for use in uses:
        where = f"voice.synthetic {use['path']}"
        what = f"{use['tool']} is a synthetic Krish {use['kind']}"
        if unreadable:
            out.append(f'{where}: {what}, and the approvals registry could not be read ({unreadable}), so it is refused '
                       f'(INV-SYNTHETIC-OFF; {SYNTHETIC_REGISTRY})')
            continue
        if use['origin'] in ('capture', 'source', 'licensed'):
            out.append(f"{where}: {what} but is marked origin {use['origin']}; a synthetic voice or likeness is generated, "
                       'never evidence (INV-EVIDENCE-REAL)')
            continue
        if not use['name']:
            out.append(f'{where}: {what} that names no approved clone; write its tool as <tool>.<capability>:<clone name> '
                       "with the name from krish-clone's registry (INV-SYNTHETIC-OFF)")
            continue
        entry = next((e for e in registry if e['name'] == use['name'] and e['kind'] == use['kind']
                      and e['platform'] == use['platform']), None)
        if entry is None:
            out.append(f"{where}: {use['name']} is not an approved {use['kind']} from {use['platform']} in krish-clone's "
                       'registry; no spec uses a synthetic Krish until he approves it (INV-SYNTHETIC-OFF)')
        elif not any(_synthetic_match(entry, approval) for _, approval in claimed):
            out.append(f"{where}: {use['name']} is approved, but the spec carries no matching approval: add "
                       'approvals[gate=synthetic] with by Krish, and said, on and artifact_hash copied exactly from its '
                       f"registry entry (artifact_hash {entry['approved_sha256']})")
    for index, approval in claimed:
        if unreadable:
            out.append(f'voice.synthetic approvals.{index}: a synthetic approval cannot be checked; the approvals registry '
                       f'could not be read ({unreadable})')
        elif not any(_synthetic_match(entry, approval) for entry in registry):
            out.append(f"voice.synthetic approvals.{index}: this synthetic approval matches no active entry in krish-clone's "
                       'registry (his words, the date and its approved_sha256, exactly)')
    return out


# Off-day voiceover shorts may be voiced with his approved ElevenLabs clone; hero cuts stay on his real takes (Ruling,
# Krish, 2026-11-15). A spec carries the clone as one asset of kind voice (the schema holds its shape: a voiceover
# master, every cut a 9:16 short taking it). This row holds what the schema cannot read: the piece is published on an
# off day (guards.off_day, from config/studio.json's series days), and the voice is ElevenLabs' voice clone, the one the
# ruling names. voice.synthetic holds his approval of the clone itself in krish-clone's registry.
CLONE_VOICE_RULING = ('Ruling, Krish, 2026-11-15: off-day voiceover shorts may be voiced with his approved ElevenLabs '
                      'clone; hero cuts stay on his real takes')
CLONE_VOICE_PLATFORM, CLONE_VOICE_CAPABILITY = 'elevenlabs', 'voice_clone'


def clone_voices(spec: dict) -> list[tuple[int, dict]]:
    return [(index, asset) for index, asset in enumerate(spec.get('assets') or []) if asset.get('kind') == 'voice']


def clone_route_problems(spec: dict) -> list[str]:
    """Why this spec is not an off-day voiceover short his clone may voice, [] when it is. Read with or without the voice
    asset, so `ve voice clone` checks the route before anything is generated."""
    from . import guards
    route = f'his clone voices an off-day voiceover short only ({CLONE_VOICE_RULING})'
    out = []
    if not guards.off_day(spec):
        day, series = spec.get('publish_day'), (spec.get('brand') or {}).get('series')
        why = (f'{day} is the {series} day, so this is a hero piece and stays on his real takes' if day and guards.series_day(spec)
               else 'no off day can be read for this spec (publish_day and its series day)')
        out.append(f'voice.clone_route publish_day: {why}: {route}')
    if (spec.get('audio') or {}).get('master') != 'vo':
        out.append(f'voice.clone_route audio.master: a clone-voiced spec has the voiceover master (vo): {route}')
    for cut_id, cut in (spec.get('cuts') or {}).items():
        if cut.get('aspect') != '9:16':
            out.append(f'voice.clone_route cuts.{cut_id}.aspect: {cut.get("aspect")} is no short; every cut is 9:16: {route}')
    return out


def clone_tool_problem(asset: dict) -> str | None:
    """None when the asset's tool is ElevenLabs' voice clone with a registry name after the colon, or an approved stock
    voice from the voice bank (elevenlabs.stock_voice:<id>; Krish, 2026-11-17: "We should have some stock voices
    approved in Eleven Labs")."""
    from . import voice_bank  # noqa: PLC0415
    tool = str(asset.get('tool') or '').strip().lower()
    if voice_bank.stock_name(tool):
        return voice_bank.stock_problem(tool)
    head = CLONE_NAME.sub('', tool)
    platform = re.split(r'[.:/\s]', head, maxsplit=1)[0]
    if platform == CLONE_VOICE_PLATFORM and re.search(r'(?<![a-z])voice[ _-]?clone(?![a-z])', head) and CLONE_NAME.search(tool):
        return None
    return (f'{tool or "(no tool)"} is not his ElevenLabs voice clone; write it as '
            f'{CLONE_VOICE_PLATFORM}.{CLONE_VOICE_CAPABILITY}:<name in krish-clone\'s registry>, or an approved stock voice as '
            f'elevenlabs.stock_voice:<id in config/voice-bank.json> ({CLONE_VOICE_RULING})')


def clone_voice_lints(spec: dict) -> list[str]:
    """voice.clone_route: a spec carrying a clone voice is an off-day voiceover short of 9:16 cuts, each taking that
    voice, and the voice is ElevenLabs' voice clone. A hero cut can never carry it."""
    voices = clone_voices(spec)
    if not voices:
        return []
    out = clone_route_problems(spec)
    ids = {asset.get('id') for _, asset in voices}
    if len(voices) > 1:
        out.append(f'voice.clone_route assets: {len(voices)} clone voices; one per spec, the one every cut takes ({CLONE_VOICE_RULING})')
    for cut_id, cut in (spec.get('cuts') or {}).items():
        if cut.get('take') not in ids:
            out.append(f'voice.clone_route cuts.{cut_id}.take: {cut.get("take")} is not the clone voice; his take and his clone '
                       f'never share a clone-voiced spec ({CLONE_VOICE_RULING})')
    for index, asset in voices:
        problem = clone_tool_problem(asset)
        if problem:
            out.append(f'voice.clone_route assets.{index}.tool: {problem}')
    return out


def crew_lints(spec: dict, history: list[dict] | None = None, *, directory: Path | None = None) -> list[str]:
    from . import guards
    out: list[str] = (reference_lints(spec) + motion_lints(spec) + guards.spec_lints(spec) + palette_lints(spec)
                      + title_moment_lints(spec) + clone_voice_lints(spec) + synthetic_lints(spec))
    speech = (((spec.get('style') or {}).get('motion') or {}).get('module') == 'speech-only'
              and not any(p.startswith('motion.not_drawable') for p in out))
    from . import character
    out.extend(character.spec_lints(spec))  # nothing unless the spec names a character
    from . import designlock
    lock = designlock.load()
    if spec['format'] in lock['formats'] and not designlock.frozen(lock, spec['format'])[0]:
        out.append(f'format {spec["format"]} has no frozen design lock')
    fmt = load_json(CONFIG / 'formats' / f"{spec['format']}.json")
    objects = {o['obj']: o for o in spec['objects']}
    if spec['format'] in lock['formats']:
        allowed = lock.get('thresholds', {}).get('scribbles_per_beat', 1)
        for cut_id, cut in spec['cuts'].items():
            for index, beat in enumerate(cut['beats']):
                scribbles = sum(objects.get(name, {}).get('device') == 'scribble' for name in set(beat['uses']))
                if scribbles > allowed:
                    out.append(f'scribbles_per_beat cuts.{cut_id}.beats.{index}: beat {beat["id"]} uses {scribbles} scribbles, the design lock allows {allowed}')
    pending_error = pending_devices_error(spec['format'], fmt)
    if pending_error:
        return out + [pending_error]

    # brand
    for path, text in _strings(spec):
        if HEX.search(text) and not path.startswith('assets.'):
            out.append(f'brand.no_hex {path}: name a colour role from config/ve/brand-tokens.json, not hex')
    for obj in spec['objects']:
        if obj['device'] in DATA_DEVICES and not obj.get('dataset'):
            out.append(f"brand.digit_producer objects.{obj['obj']}: a {obj['device']} binds a dataset so its numbers name their producer")
    # No override: any Krish on screen is refused, another person's included (Krish picked "Yes, block it", 28 Oct 2026).
    name = no_name_pattern()
    for path, text in public_strings(spec):
        hit = name.search(text)
        if hit:
            out.append(f'brand.no_name {path}: "{hit.group(0)}" puts his name on screen; no public word names him, '
                       'and a test the publication ran reads OUR TEST · <date>')

    budget = spec['budget']['credits']
    used: dict[str, float] = {}
    for asset in spec['assets']:
        if asset.get('credits'):
            used[asset.get('tool', '?')] = used.get(asset.get('tool', '?'), 0) + asset['credits']
    for tool, total in used.items():
        if tool in budget and total > budget[tool]:
            out.append(f'provenance.credits_budget budget.credits.{tool}: {total} used against {budget[tool]} approved')

    for cut_id, cut in spec['cuts'].items():
        beats = cut['beats']
        where = f'cuts.{cut_id}'
        if spec['format'] in lock['formats']:
            problem = beat_sequence_problem(lock, spec['format'], [beat.get('id') for beat in beats])
            if problem:
                out.append(f'{where}: {problem}')
            if not beats:
                continue
        # sound: one, on the big moment only (Krish, 29 Oct 2026, THE_BAR ruling 11: "Only the big moment"); every
        # other move is silent by default, so a move with no sound is no longer a finding. Binds pieces from 9 Nov.
        # style.sound places one sound on every handover and every device hit (docs/ve/INGREDIENTS.md), so it counts
        # here too: until Krish says in his words that ruling 11 changed, it cannot get round the one sound (audit ve-4).
        sounded = [e for b in beats for e in b['events'] if e.get('sfx')]
        styled = (spec.get('style') or {}).get('sound')
        styled = styled if isinstance(styled, dict) else {}
        placed = (max(len(beats) - 1, 0) if styled.get('handover') else 0) + \
            (sum(len(b['events']) for b in beats) if styled.get('hit') else 0)
        if len(sounded) + placed > 1 and (spec.get('publish_day') or '') >= SOUND_FROM:
            via = f' ({placed} placed by style.sound)' if placed else ''
            out.append(f'sound.one_moment {where}: {len(sounded) + placed} moves carry a sound{via}; one sound, on the big '
                       'moment only (THE_BAR ruling 11)')
        # dialogue
        short = short_cut()
        vertical_now = cut['aspect'] == '9:16' and (spec.get('publish_day') or '') >= short['from']
        lifted_s = lifted_short_s(spec) if cut['aspect'] == '9:16' else None
        if lifted_s is not None:
            # config/short-cuts.json lifts this piece's short cut (Ruling, Krish, 2026-11-17): it runs to its own length.
            if cut['max_s'] > lifted_s:
                out.append(f'dialogue.short_max {where}.max_s: this piece\'s short cut is lifted to {lifted_s} s by '
                           'config/short-cuts.json (Ruling, Krish, 2026-11-17); the cut runs no longer')
        elif vertical_now and cut['max_s'] > short['most_s']:
            out.append(f'dialogue.short_max {where}.max_s: a 9:16 short published from {short["from"]} is {short["most_s"]} s or '
                       'less, one story (house rule TWO_CUTS, SHORT_CUT; Ruling, Krish, 2026-11-17)')
        elif not vertical_now and cut['aspect'] == '9:16' and cut['max_s'] > 89:
            out.append(f'dialogue.short_max {where}.max_s: a 9:16 short is 89 s or less')
        # story
        first = beats[0]
        # A vertical wins its first two seconds (house rule FIRST_TWO_SECONDS): its first visual event lands by the
        # hook's second word, about 0.8 s at his pace, so the concrete thing and its words are on screen inside a second.
        reach = 1 if vertical_now else 4
        title = ((spec.get('title_moment') or {}).get('spans') or {}).get(cut_id)
        cues = speech_cues(cut, cut_id, title, directory) if speech else set()
        cue_help = ('. Check the aligned caption words. Before alignment, mark the spoken word indices in '
                    f'{where}.captions.emphasis.' if speech else '')
        hook_end = first['span']['from_w'] + reach
        if (not any(e['at_w'] <= hook_end for e in first['events'])
                and not any(first['span']['from_w'] <= w <= min(hook_end, first['span']['to_w']) for w in cues)):
            out.append(f'story.hook_event {where}.beats.0: the first visual event must land within the first {reach + 1} words of '
                       'the hook (' + ('by his second word, inside the first second, on a vertical: house rule FIRST_TWO_SECONDS'
                                       if vertical_now else 'about 1.5 s after his first word') +
                       '; the cut\'s first frame: nothing goes before the hook)' + cue_help)
        roles = [b['role'] for b in beats]
        whole = not cut.get('excerpt')
        if whole and roles.count('payoff') != 1:
            out.append(f'story.one_payoff {where}: exactly one payoff beat (found {roles.count("payoff")})')
        out.extend(why_ladder_problems(where, beats))
        run_role, run_len = None, 0
        for index, role in enumerate(roles):
            run_len = run_len + 1 if role == run_role else 1
            run_role = role
            if role in ('anchor', 'bridge') and run_len == 3:
                out.append(f'story.alternation {where}.beats.{index}: three {role} beats in a row; alternate anchor and bridge')
        # creative, motion, sound
        for index, beat in enumerate(beats):
            at = f'{where}.beats.{index}'
            words = beat['span']['to_w'] - beat['span']['from_w'] + 1
            cue_count = sum(beat['span']['from_w'] <= w <= beat['span']['to_w'] for w in cues)
            if index and not beat.get('override_reason'):
                prev = beats[index - 1]
                new_state = [e for e in beat['events'] if e['verb'] != 'carry']
                if prev['layout'] == beat['layout'] and prev['uses'] == beat['uses'] and not new_state and not cue_count:
                    out.append(f'creative.no_repeat {at}: same layout and devices as the beat before with no new state change')
            if DIGIT.search(beat['point']) and not beat.get('override_reason'):
                devices = {objects[u]['device'] if u in objects else u.split('@')[0] for u in beat['uses']}
                if not devices & DATA_DEVICES:
                    out.append(f'creative.decision_engine {at}: the point carries a number, so a data device shows it (kinetic_stat, bar_compare, test_grid, record_card) or give override_reason')
            needed = max(1, math.ceil(words / (WORDS_PER_SECOND * 3)))
            found = len(beat['events']) + cue_count
            if beat['role'] not in ('landing',) and found < needed and not beat.get('override_reason'):
                out.append(f'motion.event_cadence {at}: {words} words need at least {needed} events (one every 3 s), found {found}{cue_help}')
            for j, event in enumerate(beat['events']):
                obj = objects.get(event['obj'])
                if obj and event['obj'] not in beat['uses'] and f"{obj['device']}@" not in ' '.join(beat['uses']):
                    out.append(f"motion.carry {at}.events.{j}: event on {event['obj']}, which this beat does not use")
            for used_obj in beat['uses']:
                if used_obj in objects:
                    persist = objects[used_obj]['persist']
                    ids = [b['id'] for b in beats]
                    if persist['from_beat'] in ids and persist['to_beat'] in ids:
                        lo, hi = ids.index(persist['from_beat']), ids.index(persist['to_beat'])
                        if not lo <= index <= hi:
                            out.append(f'motion.carry {at}.uses: {used_obj} is used outside its persist range {persist["from_beat"]}..{persist["to_beat"]}')
        first_verb: dict[str, tuple[int, str]] = {}
        for beat in beats:
            for event in beat['events']:
                first_verb.setdefault(event['obj'], (event['at_w'], event['verb']))
        for obj_id, (word, verb) in first_verb.items():
            if verb != 'enter' and not ((verb, objects.get(obj_id, {}).get('device')) in {('draw', 'scribble'), ('draw', 'mint_ring'), ('stamp', 'stamp')}):
                out.append(f'motion.enters {where}: {obj_id} first acts with "{verb}" at word {word}; an object enters before anything else happens to it, or it never appears')
        # No layout-variety rule: it forced switching (Ruling, Krish, 2026-11-20: one staging per cut; the shot grammar,
        # velib/grammar.py, holds the body to one staging instead).

    bed_mode = spec['audio']['bed']['mode']
    if spec['audio']['master'] == 'vo' and bed_mode not in ('continuous', 'ducked', 'episode_bed'):
        if not any(a['gate'] == 'exception' and a.get('scope') != 'engine' for a in spec['approvals']):
            out.append('sound.bed_continuous audio.bed.mode: a voiceover cut carries a continuous, ducked or episode_bed bed (episode mode needs an exception approval)')
    # A long cut carries the approved episode bed: one low level under the voice, lifts only at chapter cards
    # (config/learnings.json deep-cut-music-always-under). Krish, Gate 2, 2026-10-30, of a ducked long cut:
    # "Sometimes it just turns off randomly. Sometimes it's quiet. Sometimes it gets louder." and of its ducked
    # 90-second cut: "Same issue with the 90-second video on that day". So no cut carries a ducked bed.
    long_cuts = [cid for cid, cut in spec['cuts'].items() if cut['max_s'] > LONG_CUT_S and not cut.get('excerpt')]
    # Every finished cut carries the approved episode bed, short cuts too: its ledger levels lift the music before
    # the first word and over the ending band, which a flat continuous bed never does (Krish, 2026-11-03: "We
    # fucking have standards for intro, background audio and outro"). Only a proof excerpt may run a plain bed.
    whole_cuts = [cid for cid, cut in spec['cuts'].items() if not cut.get('excerpt')]
    if whole_cuts and bed_mode != 'episode_bed' and not long_cuts:
        out.append(f'sound.whole_cut_bed audio.bed.mode: {", ".join(whole_cuts)} is a finished cut, so the bed is episode_bed (the approved intro, bed and outro levels), not {bed_mode}')
    if long_cuts and bed_mode != 'episode_bed':
        out.append(f'sound.long_cut_bed audio.bed.mode: {", ".join(long_cuts)} run past {LONG_CUT_S} s, so the bed is episode_bed, not {bed_mode}')
    elif bed_mode == 'ducked':
        out.append('sound.bed_steady audio.bed.mode: a ducked bed swings with the voice; use episode_bed (or continuous)')

    return out


NOVELTY_LAST = 3
HISTORY = 'history.json'   # config/ve/history.json, one row per filed piece (velib.filing.record_history)


def novelty_note(spec: dict, history: list[dict] | None = None) -> str | None:
    """A line for the expectations sheet when the hero device or motion style repeats one of the last three filed
    pieces (ghost-editor's rule: a reel uses parts the last reels did not). Advisory, never a refusal: no repeat rule
    has his approval, and every earlier ve spec used the same hero (F14: no gate on an unproven method)."""
    if history is None:
        path = CONFIG / HISTORY
        history = load_json(path)['pieces'] if path.exists() else []
    recent = history[-NOVELTY_LAST:]
    hero = (spec.get('signature') or {}).get('hero', {}).get('device')
    motion = ((spec.get('style') or {}).get('motion') or {})
    module = motion.get('module') if isinstance(motion, dict) else None
    repeats = []
    if hero and any(h.get('hero') == hero for h in recent):
        repeats.append(f'the hero device {hero}')
    if module and any(h.get('motion') == module for h in recent):
        repeats.append(f'the motion style {module}')
    if not repeats:
        return None
    return f"Repeats {' and '.join(repeats)} from one of the last {NOVELTY_LAST} pieces filed; say why, or change it."


def _said_words(text: str) -> list[str]:
    return re.findall(r"[a-z0-9]+", str(text).lower().replace('\u2019', "'").replace("'", ''))


def title_line_lints(spec: dict, spec_path: Path) -> list[str]:
    """title.line: a spec's title_line (the title question his intro speaks, which the title animation is keyed to) is
    words the script says, in order, ignoring case and punctuation (house rule INTRO_PATTERN; Ruling, Krish, 2026-11-17).
    The script is the spec's own script.words.json beside it, else title_moment.line; with neither there is nothing to
    check it against here, and the making record's script_check.title_line is the other witness."""
    line = spec.get('title_line')
    if not line:
        return []
    want = _said_words(line)
    text = None
    words_file = Path(spec_path).parent / 'script.words.json'
    if words_file.is_file():
        try:
            text = (json.loads(words_file.read_text(encoding='utf-8')) or {}).get('text')
        except (OSError, ValueError):
            text = None
    if not text:
        text = (spec.get('title_moment') or {}).get('line')
    if not text:
        return []
    said = _said_words(text)
    if not want or not any(said[i:i + len(want)] == want for i in range(len(said) - len(want) + 1)):
        return [f'title.line title_line: "{line}" is not in the script\'s spoken words; the title animation is keyed to words '
                'he says, so title_line is the question exactly as the intro speaks it (house rule INTRO_PATTERN)']
    return []


def lint(spec_path: Path) -> tuple[dict | None, list[str]]:
    spec, problems = schema(spec_path)
    if spec is None:
        return None, problems
    from . import guards, showgate  # noqa: PLC0415
    from .verdict import ve_dir  # noqa: PLC0415
    guards.set_bind_day(showgate.effective_day(spec, ve_dir(spec_path)))
    try:
        from . import floor, grammar, harmony, impact, piece_guards  # noqa: PLC0415
        from .retirement import problems as retired_choices
        return spec, (retired_choices(spec) + impact.spec_lints(spec) + crew_lints(spec, directory=ve_dir(spec_path)) + title_line_lints(spec, spec_path) + guards.pre_critic_lints(spec, spec_path)
                      + piece_guards.lints(spec, guards.bind_day(spec), Path(spec_path).parent)
                      + floor.lints(spec, Path(spec_path)) + grammar.lints(spec, Path(spec_path))
                      + harmony.lints(spec))
    finally:
        guards.set_bind_day(None)
