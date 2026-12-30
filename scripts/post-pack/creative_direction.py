#!/usr/bin/env python3
"""The creative direction: what every beat of a cut shows, written by Claude before Krish records, signed by him
after he sees the storyboard, and the only brief a production session (Codex or Claude) renders from.

Krish, 2026-10-24: "Once the videos are recorded, Claude gets the scripts and the visual creative direction locked so
that codex can take over on the video production ... the copy of the article and what goes in the visuals etc is all
Claude responsibility." Wednesday 21 Oct had no direction and the production session improvised 38 one-off scripts;
Friday 23 Oct had one (docs/plans/2026-10-23-friday/creative-direction.md) and it is the model. The standard is
docs/CREATIVE_DIRECTION.md; this file holds it:

    python3 scripts/post-pack/creative_direction.py template docs/plans/PLAN --cut long --script FILE [--take on_camera|voiceover]
    python3 scripts/post-pack/creative_direction.py check docs/plans/PLAN/creative-direction.json [--for-render]
    python3 scripts/post-pack/creative_direction.py choices docs/plans/PLAN/creative-direction.json
    python3 scripts/post-pack/creative_direction.py self-test

`check` refuses a direction that leaves any spoken word without a decided picture, a picture without its source, a
beat without the point it lands (house rule VISUAL_EXPLAINS), crowded on-screen words, a module not in the style bank,
a face in every beat when the style says otherwise, or no brand reference. `--for-render` also needs Krish's signed
words bound to the exact script text (sha256): a script changed after he signed makes the direction stale.
quick-edit's kit.py and make.py call gate() and refuse to render without it.

The choices under test (Rulings, Krish, 2026-10-29: "we need to test and learn"; config/reference-cuts.json
`under_test`) ride on the direction as `production_choices`: the opening, the sound on the big moment, and the lead
picture, which the storyboard he signs shows as two stills, the series picture from the brand book and a story object,
with Claude's pick marked (Krish picked: "Choose per piece"). His signature accepts the pick unless he ticks the other.
`check` never refuses a direction over them, a missing tick included; `choices` prints them for the storyboard, and
making.py <piece> choices records them on the piece.
"""
import argparse
import hashlib
import json
import re
import sys
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from velib.retirement import problems as retired_choices

STYLES = ROOT / 'config' / 'style-references.json'
BAR = ROOT / 'config' / 'reference-cuts.json'  # the bar; its `under_test` holds each choice's default and options
FILE = 'creative-direction.json'
# Pieces published on or after this day render only from a signed direction (the first Sunday of the new loop).
FROM = date(2026, 10, 26)
# Pieces published on or after this day name one motion system from the bank's motion layer (learning
# visuals-add-not-repeat: "one named motion system per piece, decided before the storyboard").
MOTION_FROM = '2026-11-09'
DEVICES = ROOT / 'config' / 've' / 'devices.json'
PICTURES = ('face', 'screen', 'chart', 'card', 'photo', 'footage', 'logo', 'document')
MAX_SCREEN_WORDS = 12        # Wednesday's figures were "too wordy"; a viewer reads about this many in a beat
MIN_POINT_WORDS = 4
DEFAULT_MAX_FACE_SHARE = 0.6  # Krish, 2026-10-23: "not have my face in absolutely everything"
ACCEPTANCE = [
    'Watched end to end at full size, at the speed the audience sees it, by a reviewer who did not make the cut',
    'Every spoken word heard continuously: no chopped syllable at any join (audio compared around each edit boundary)',
    'Every picture lands on the words it proves, framing centred, logos at equal size, no shake left in',
    'Brand matches the reference frame: wordmark, captions, palette and the intro sting',
    'Fact, transport and editorial status reported separately; ready only when all three pass',
]


# Each series' own picture: the brand book (v1.5, p. 11, "Its device.") gives one to each section.
SERIES_PICTURE = {
    'follow.the.money': 'The money map and the receipt: flows between parties, width is the amount.',
    'under.the.hood': 'Real or theatre: the shipped thing, apart, every part stamped.',
    'mind.the.gap': 'Threads on a time axis that bend and meet, ending where they meet.',
}
LEAD_PICTURES = ('series_picture', 'story_object')
# brand.intro_sting: always this sentence. Nothing goes before the hook on any cut (Ruling, Krish, 2026-11-12: "Nothing
# before the hook, ever. Remove the sting exception for good."; config/intro-sting.json, retired). The same sentence as
# the ve contract's VE_NO_STING (packages/contracts/src/production-spec.ts), which tests/ve_thursday_guards_test.py pins.
NO_STING = 'none: this piece opens on its hook, and nothing goes before it'
STUDIO = ROOT / 'config' / 'studio.json'  # the house channels: the day each weekly series runs on


class DirectionError(Exception):
    pass


def words(text):
    """The spoken words, in order, for matching: lower case, letters, digits and apostrophes only."""
    text = re.sub(r'\[[^\]]*\]|\([^)]*cue[^)]*\)', ' ', str(text or ''))  # stage notes are not spoken
    return re.findall(r"[a-z0-9]+(?:'[a-z]+)?", text.lower().replace('’', "'"))


def spoken(text):
    """The words he says, as quick-edit reads them (story_check.spoken_paragraphs), so the signature and the render
    see the same script: headings and stage notes are not spoken."""
    sys.path.insert(0, str(HERE))
    import story_check
    paras = story_check.spoken_paragraphs(str(text or ''))
    return '\n\n'.join(paras) if paras else str(text or '')


def script_hash(text):
    """sha256 of the script's spoken words: whitespace and markdown changes keep it, a changed word breaks it."""
    return hashlib.sha256(' '.join(words(spoken(text))).encode('utf-8')).hexdigest()


def bank():
    data = json.loads(STYLES.read_text(encoding='utf-8'))
    f = data.get('formats') or {}
    return ({m['id'] for m in data.get('bank') or []},
            {x['id']: x for x in f.get('script') or []}, {x['id']: x for x in f.get('production') or []})


def motion_modules(path=STYLES):
    """id -> module for the bank's motion layer (the styles a piece's motion system is picked from)."""
    data = json.loads(Path(path).read_text(encoding='utf-8'))
    return {m['id']: m for m in data.get('bank') or [] if m.get('layer') == 'motion'}


FITS = {'often': 2, 'sometimes': 1, 'rarely': -2}

CREAGO = 'creago'
NEEDS_HOST = 'needs_host'


def drawn_by(module, devices):
    """What can draw this motion style now: the ve devices of its route that exist, or, for a Creago style (renderer
    creago, scripts/ve/creago_bank.py), the Creago client once its home computer is registered (its route then drops
    needs_host). needs_device always holds a style back, as before."""
    route = module.get('ve_route') or []
    if 'needs_device' in route:
        return []
    if module.get('renderer') == CREAGO:
        return [] if NEEDS_HOST in route else [CREAGO]
    if route == ['captions']:
        return route  # The timed caption track draws independently of the device registry.
    return [d for d in route if d in devices]


def waits_on(module):
    """Why a style cannot be drawn yet, in plain words."""
    if module.get('renderer') == CREAGO:
        return 'waits on the Creago home computer (config/ve/tools.json creago.host)'
    return 'needs a ve device card first'


def pick_motion(point_types, fmt, top=3, modules=None, devices=None):
    """A ranked shortlist of motion modules for a piece: only those made for this format, never one Krish marked not
    for us; his liked ones first, then the most point types matched, how often the style suits the channel, and one
    the ve library can already draw. Returns [(id, score, why)]; the session names one and says why."""
    modules = motion_modules() if modules is None else modules
    if devices is None:
        devices = set(json.loads(DEVICES.read_text(encoding='utf-8')).get('devices') or {})
    wanted = set(point_types or [])
    out = []
    for mid, m in modules.items():
        verdict = m.get('krish_verdict')
        if verdict == 'not for us' or fmt not in (m.get('formats') or []):
            continue
        hit = sorted(wanted & set(m.get('point_types') or []))
        ready = drawn_by(m, devices)
        score = (10 if verdict in ('liked', 'tested') else 0) + 3 * len(hit) + FITS.get(m.get('fits'), 0) + (1 if ready else 0)
        why = (f"{verdict}; matches {', '.join(hit) or 'no point type'}; suits the channel {m.get('fits')}; "
               + (f"drawn by {', '.join(ready)}" if ready else waits_on(m)))
        out.append((mid, score, why))
    out.sort(key=lambda x: -x[1])  # stable: ties keep the bank's order
    return out[:top]


STYLE_VERDICTS = ('picked', 'seen', 'not-for-us')


def style_verdict(data, module, verdict, said, on, context=None):
    """Krish's verdict on one motion style he was shown on his own take (`ve styles`, the board's Pick a style press),
    written onto the bank: a new dict, the input untouched. Every showing counts a trial. Picked once makes it liked,
    picked twice makes it tested; not-for-us makes it not for us, so the picker never offers it again; seen and not
    picked changes only the count. His words and the day go on the module's `verdicts`, exactly as he typed them.
    The board press calls this same rule server-side; it is the only writer of style verdicts."""
    if verdict not in STYLE_VERDICTS:
        raise DirectionError(f'verdict is one of {", ".join(STYLE_VERDICTS)}')
    if not re.match(r'^\d{4}-\d{2}-\d{2}$', str(on or '')):
        raise DirectionError('--on is the day he said it, YYYY-MM-DD')
    if verdict != 'seen' and not str(said or '').strip():
        raise DirectionError('a pick or a not-for-us carries his own words (--said)')
    out = json.loads(json.dumps(data))
    m = next((x for x in out.get('bank') or [] if x.get('id') == module and x.get('layer') == 'motion'), None)
    if m is None:
        raise DirectionError(f'{module!r} is not a motion module in config/style-references.json')
    m['trials'] = int(m.get('trials') or 0) + 1
    if verdict == 'picked' and context == 'lab':
        # Seen in the lab (velib.lab), outside any piece: a pick makes the style liked, never tested; tested still
        # needs his pick on a piece of his own.
        if m.get('krish_verdict') != 'tested':
            m['krish_verdict'] = 'liked'
    elif verdict == 'picked':
        m['picks'] = int(m.get('picks') or 0) + 1
        m['krish_verdict'] = 'tested' if m['picks'] >= 2 else 'liked'
    elif verdict == 'not-for-us':
        m['krish_verdict'] = 'not for us'
    row = {'on': on, 'verdict': verdict, **({'context': context} if context else {})}
    if str(said or '').strip():
        row['said'] = str(said)
    m.setdefault('verdicts', []).append(row)
    return out


def replace_module_text(text, data, module):
    """The bank file with only this module's block rewritten, in the file's own hand layout (one key a line, short
    values inline), so a verdict is a small diff. Falls back to a whole rewrite if the block cannot be found."""
    m = next(x for x in data['bank'] if x.get('id') == module)
    hit = re.search(r'\n([ \t]*)\{\s*\n\s*"id": ' + re.escape(json.dumps(module)) + r',', text)
    if hit:
        start = hit.start() + 1 + len(hit.group(1))
        depth, i, in_str = 0, start, False
        while i < len(text):
            ch = text[i]
            if in_str:
                if ch == '\\':
                    i += 1
                elif ch == '"':
                    in_str = False
            elif ch == '"':
                in_str = True
            elif ch in '{[':
                depth += 1
            elif ch in '}]':
                depth -= 1
                if depth == 0:
                    break
            i += 1
        pad = hit.group(1) + '  '
        block = '{\n' + ',\n'.join(f'{pad}{json.dumps(k)}: {json.dumps(v, ensure_ascii=False)}' for k, v in m.items()) \
            + '\n' + hit.group(1) + '}'
        new = text[:start] + block + text[i + 1:]
        try:
            if json.loads(new) == data:
                return new
        except ValueError:
            pass
    return json.dumps(data, indent=2, ensure_ascii=False) + '\n'


def motion_problems(doc, modules=None):
    """style.motion is {module, reason}: one module from the motion layer, with the point it lands, never one Krish
    turned down. Required for pieces published from MOTION_FROM; checked whenever it is given."""
    retired = retired_choices(doc)
    if retired:
        return retired
    modules = motion_modules() if modules is None else modules
    motion = (doc.get('style') or {}).get('motion')
    if motion is None:
        if str(doc.get('publish_day') or '') >= MOTION_FROM:
            return ['style.motion is missing: name one motion system from the bank\'s motion layer and why '
                    '(creative_direction.py motion --points ... --format ...)']
        return []
    if not isinstance(motion, dict):
        return ['style.motion is one {"module", "reason"}: one motion system per piece, never a list']
    mid = motion.get('module')
    if mid not in modules:
        return [f'style.motion.module {mid!r} is not a motion module in config/style-references.json']
    out = []
    if modules[mid].get('krish_verdict') == 'not for us':
        out.append(f'style.motion.module {mid!r} is one Krish marked not for us')
    if len(str(motion.get('reason') or '').split()) < MIN_POINT_WORDS:
        out.append('style.motion.reason says which point this motion makes land faster')
    return out


def krish_said(signed):
    return isinstance(signed, dict) and signed.get('by') == 'Krish' and len(str(signed.get('said') or '').split()) >= 2 \
        and re.match(r'^\d{4}-\d{2}-\d{2}$', str(signed.get('on') or ''))


def check(doc, scripts=None, for_render=False):
    """Problems with a direction, [] when it is ready. scripts: {cut: the script text as it is now}; when given, every
    cut's beats must cover exactly its words in order, and (for_render) Krish's signature must be on that text."""
    out = []
    if not isinstance(doc, dict):
        return ['a direction is a JSON object (docs/CREATIVE_DIRECTION.md)']
    modules, script_formats, production_formats = bank()
    style = doc.get('style') or {}
    if style.get('script') not in script_formats:
        out.append(f'style.script {style.get("script")!r} is not a script format in config/style-references.json')
    if style.get('production') not in production_formats:
        out.append(f'style.production {style.get("production")!r} is not a production format in config/style-references.json')
    out += motion_problems(doc)
    brand = doc.get('brand') or {}
    for key in ('series', 'reference', 'captions', 'intro_sting'):
        if not brand.get(key):
            out.append(f'brand.{key} is missing: the cut is compared with an approved earlier frame and the brand before it renders')
    cuts = doc.get('cuts') or {}
    if not cuts:
        out.append('no cuts: give cuts.long and cuts.short, each with its beats')
    voice_led = style.get('production') == 'voice-led-pictures'
    for cut, c in cuts.items():
        beats = (c or {}).get('beats') or []
        if not beats:
            out.append(f'{cut}: no beats')
            continue
        if c.get('take') not in ('on_camera', 'voiceover'):
            out.append(f'{cut}: take is on_camera or voiceover')
        faces = 0
        for n, b in enumerate(beats, 1):
            where = f'{cut} beat {n}'
            if not words(b.get('words')):
                out.append(f'{where}: no words; every beat carries the exact words it sits under')
            if len(str(b.get('point') or '').split()) < MIN_POINT_WORDS:
                out.append(f'{where}: no point; say what this beat makes the viewer understand (VISUAL_EXPLAINS)')
            pic = b.get('picture') or {}
            kind = pic.get('kind')
            if kind not in PICTURES:
                out.append(f'{where}: picture.kind is one of {", ".join(PICTURES)}')
            elif kind == 'face':
                faces += 1
                if voice_led or c.get('take') == 'voiceover':
                    out.append(f'{where}: his face in a voice-led cut; give the picture that proves the words')
            else:
                if not str(pic.get('what') or '').strip():
                    out.append(f'{where}: picture.what says exactly what is on screen')
                src = str(pic.get('source') or '')
                if not (src.startswith('https://') or src.startswith('capture:') or src.startswith('docs/') or src.startswith('config/')):
                    out.append(f'{where}: picture.source is an https link, a repository path or capture:<what he records>')
                if not str(pic.get('source_label') or '').strip() and kind in ('screen', 'chart', 'photo', 'footage', 'document'):
                    out.append(f'{where}: picture.source_label, shown on screen, names where it came from')
            text = str(b.get('on_screen_text') or '')
            if len(text.split()) > MAX_SCREEN_WORDS:
                out.append(f'{where}: {len(text.split())} words on screen; at most {MAX_SCREEN_WORDS}, or it reads as a slide')
            for m in b.get('modules') or []:
                if m not in modules:
                    out.append(f'{where}: module {m!r} is not in the style bank')
        share = faces / len(beats)
        limit = float(doc.get('max_face_share', DEFAULT_MAX_FACE_SHARE))
        if share > limit:
            out.append(f'{cut}: his face is {round(share * 100)}% of the beats; at most {round(limit * 100)}% (Krish, 2026-10-23)')
        if scripts is not None:
            text = scripts.get(cut)
            if text is None:
                out.append(f'{cut}: no script to check the beats against')
            else:
                said, beat_words = words(spoken(text)), [w for b in beats for w in words(b.get('words'))]
                if said != beat_words:
                    k = next((i for i, (a, z) in enumerate(zip(said, beat_words)) if a != z), min(len(said), len(beat_words)))
                    out.append(f'{cut}: the beats do not cover the script word for word; first difference at word {k + 1}: '
                               f'script "{" ".join(said[k:k + 6])}", beats "{" ".join(beat_words[k:k + 6])}"')
                if for_render:
                    signed = doc.get('signed') or {}
                    if not krish_said(signed):
                        out.append('not signed: Krish signs the storyboard in his own words (signed.by "Krish", said, on)')
                    elif (signed.get('script_sha256') or {}).get(cut) != script_hash(text):
                        out.append(f'{cut}: the script changed after Krish signed; show him the storyboard again')
    article = doc.get('article') or {}
    for n, v in enumerate(article.get('visuals') or [], 1):
        if not all(str(v.get(k) or '').strip() for k in ('point', 'question', 'source')):
            out.append(f'article visual {n}: point, the reader\'s question it answers and its source')
    if doc.get('acceptance') != ACCEPTANCE:
        out.append('acceptance must be the standard list (creative_direction.ACCEPTANCE); it is what the reviewer signs against')
    return out


def under_test(path=BAR):
    """choice id -> its entry in the bar's `under_test` (default, options, ruling): the one home of the defaults."""
    data = json.loads(Path(path).read_text(encoding='utf-8'))
    return {c['id']: c for c in (data.get('under_test') or {}).get('choices') or []}


def series_day(series):
    """The weekday a weekly series runs on ('Friday' for mind.the.gap), from the house channels in config/studio.json;
    None for anything else."""
    key = str(series or '').replace('.', '_')
    for theme in json.loads(STUDIO.read_text(encoding='utf-8')).get('brand_themes') or []:
        day = ((((theme.get('publication') or {}).get('house_style') or {}).get('channels') or {}).get(key) or {}).get('day')
        if day:
            return day.rstrip('s')
    return None


def intro_sting_for(series, publish_day):
    """brand.intro_sting for a piece: NO_STING, for every series and day (Ruling, Krish, 2026-11-12: "Nothing before
    the hook, ever. Remove the sting exception for good."). Until 12 Nov a series piece on its own day named its series'
    sting here."""
    return NO_STING


def choices_block(series='', path=BAR, publish_day=''):
    """A direction's starting production_choices: each default from the bar (an off-day piece's opening is the bar's
    off_day one: it wears no sting), the sound only once he has approved a set by ear, and both lead pictures to draw as
    stills for the storyboard, the pick left for Claude to propose."""
    tested = under_test(path)
    sound = tested.get('big_moment_sound') or {}
    opening = tested.get('opening') or {}
    off = intro_sting_for(series, publish_day) == NO_STING
    return {
        'opening': opening.get('off_day', opening.get('default', '')) if off else opening.get('default', ''),
        'lead_picture': {
            'series_picture': {'what': SERIES_PICTURE.get(series, ''), 'still': ''},
            'story_object': {'what': '', 'still': ''},
            'proposed': '',
            'ticked': None,
        },
        'big_moment_sound': sound.get('default', '') if sound.get('approved_set') else sound.get('until_approved', ''),
    }


def production_choices(doc):
    """What the piece used of each choice under test, flat, for the making record: his tick where he ticked the other
    lead picture, else Claude's proposal. A choice not yet made is left out; nothing here is ever refused."""
    block = (doc or {}).get('production_choices') or {}
    lead = block.get('lead_picture') if isinstance(block.get('lead_picture'), dict) else {}
    out = {'opening': block.get('opening'), 'lead_picture': lead.get('ticked') or lead.get('proposed'),
           'big_moment_sound': block.get('big_moment_sound')}
    return {k: v for k, v in out.items() if isinstance(v, str) and v}


def choice_lines(doc):
    """The choices as the storyboard shows them: both lead pictures as stills, the proposal marked."""
    block = (doc or {}).get('production_choices') or {}
    lead = block.get('lead_picture') if isinstance(block.get('lead_picture'), dict) else {}
    picked = lead.get('ticked') or lead.get('proposed')
    lines = [f'Opening (under test): {block.get("opening") or "not set"}']
    for n, key in enumerate(LEAD_PICTURES):
        still = lead.get(key) if isinstance(lead.get(key), dict) else {}
        mark = ' <- his tick' if lead.get('ticked') == key else ' <- Claude proposes' if lead.get('proposed') == key else ''
        lines.append(f'Lead picture {"AB"[n]}, {key.replace("_", " ")}: {still.get("what") or "(to draw)"}; still: '
                     f'{still.get("still") or "(to draw)"}{mark}')
    lines.append(f'His signature accepts {picked.replace("_", " ") if picked else "the proposal"} unless he ticks the '
                 'other; no storyboard waits on a tick.')
    lines.append(f'Sound on the big moment (under test): {block.get("big_moment_sound") or "not set"}')
    return lines


def gate(post_path, cut, script_text, publish_day=None):
    """For quick-edit before it draws or renders: the signed direction beside post.json, checked against the script
    it is about to use. Returns {path, sha256, signed} or raises DirectionError. Before FROM it returns None."""
    if publish_day is not None and publish_day < FROM:
        return None
    path = Path(post_path).resolve().parent / FILE
    if not path.exists():
        raise DirectionError(f'no {FILE} beside {Path(post_path).name}: Claude writes the creative direction before Krish records '
                             f'and he signs the storyboard (docs/CREATIVE_DIRECTION.md); nothing renders without it')
    raw = path.read_bytes()
    try:
        doc = json.loads(raw.decode('utf-8'))
    except ValueError as e:
        raise DirectionError(f'{path}: not JSON ({e})')
    if cut not in (doc.get('cuts') or {}):
        raise DirectionError(f'{path} has no {cut} cut: every cut is directed and signed before it renders')
    problems = [p for p in check(doc, {cut: script_text}, for_render=True) if p.startswith(f'{cut}') or not re.match(r'^(long|short|feature)\b', p)]
    if problems:
        raise DirectionError(f'{path} is not ready to render the {cut} cut:\n  ' + '\n  '.join(problems))
    try:
        shown = path.relative_to(ROOT).as_posix()  # the same file on either runner machine
    except ValueError:
        shown = str(path)
    return {'path': shown, 'sha256': hashlib.sha256(raw).hexdigest(), 'signed': doc['signed']}


def template(plan, cut, script_text, take='on_camera'):
    """A starting direction: one beat per sentence of the script, every decision left for Claude to make."""
    sentences = [s.strip() for s in re.split(r'(?<=[.!?])\s+', ' '.join(spoken(script_text).split())) if s.strip()]
    beats = [{'words': s, 'point': '', 'picture': {'kind': '', 'what': '', 'source': '', 'source_label': ''},
              'on_screen_text': '', 'modules': [], 'motion': '', 'timing': 'from the take (narration_diff.py)'} for s in sentences]
    path = Path(plan) / FILE
    doc = json.loads(path.read_text(encoding='utf-8')) if path.exists() else {
        'piece_id': '', 'publish_day': '', 'style': {'script': '', 'production': '', 'motion': {'module': '', 'reason': ''}},
        'brand': {'series': '', 'reference': '', 'captions': '', 'intro_sting': ''},
        'max_face_share': DEFAULT_MAX_FACE_SHARE, 'cuts': {}, 'article': {'visuals': []}, 'do_not': [],
        'acceptance': ACCEPTANCE, 'signed': {'by': '', 'said': '', 'on': '', 'script_sha256': {}}}
    doc['cuts'][cut] = {'take': take, 'beats': beats}
    series = str((doc.get('brand') or {}).get('series') or '')
    doc.setdefault('production_choices', choices_block(series, publish_day=doc.get('publish_day') or ''))
    brand = doc.setdefault('brand', {})
    if not brand.get('intro_sting'):
        brand['intro_sting'] = intro_sting_for(series, doc.get('publish_day'))
    return path, doc


def _self_test():
    probs = []
    _, sf, pf = bank()
    script = 'I put two assistants head to head. One deleted its own answer. Here is what I would do with this info if I were you.'
    good = {
        'piece_id': '11111111-2222-4333-8444-555555555555', 'publish_day': '2026-10-26',
        'style': {'script': 'head-to-head', 'production': 'scoreboard-test'},
        'brand': {'series': 'mind.the.gap', 'reference': 'docs/plans/2026-10-23-friday/creative-direction.md', 'captions': 'kinetic-serif-captions', 'intro_sting': NO_STING},
        'cuts': {'long': {'take': 'on_camera', 'beats': [
            {'words': 'I put two assistants head to head.', 'point': 'the test is fair and the same for both', 'picture': {'kind': 'face'}, 'modules': ['live-scoreboard']},
            {'words': 'One deleted its own answer.', 'point': 'the censor acts after the answer is written', 'picture': {'kind': 'screen', 'what': 'the answer vanishing', 'source': 'capture:the DeepSeek moment', 'source_label': 'My test, 22 Oct'}, 'on_screen_text': 'It wrote it. Then deleted it.'},
            {'words': "Here is what I'd do with this info if I were you.", 'point': 'the viewer leaves with an action', 'picture': {'kind': 'card', 'what': 'three actions', 'source': 'docs/plans/x/actions.md'}}]}},
        'acceptance': ACCEPTANCE,
        'signed': {'by': 'Krish', 'said': 'storyboard signed, go', 'on': '2026-10-25', 'script_sha256': {}},
    }
    if 'head-to-head' not in sf or 'scoreboard-test' not in pf:
        probs.append('the formats it names are in the bank')
    script2 = script.replace("Here is what I would do", "Here is what I'd do")
    good['signed']['script_sha256']['long'] = script_hash(script2)
    if check(good, {'long': script2}, for_render=True) != []:
        probs.append(f'a complete signed direction passes: {check(good, {"long": script2}, for_render=True)}')
    dropped = json.loads(json.dumps(good)); dropped['cuts']['long']['beats'].pop(1)
    if not any('word for word' in p for p in check(dropped, {'long': script2})):
        probs.append('a line with no beat is refused')
    nosrc = json.loads(json.dumps(good)); nosrc['cuts']['long']['beats'][1]['picture']['source'] = ''
    if not any('picture.source' in p for p in check(nosrc, {'long': script2})):
        probs.append('a picture with no source is refused')
    wordy = json.loads(json.dumps(good)); wordy['cuts']['long']['beats'][1]['on_screen_text'] = ' '.join(['word'] * 20)
    if not any('words on screen' in p for p in check(wordy)):
        probs.append('a crowded frame is refused')
    pointless = json.loads(json.dumps(good)); pointless['cuts']['long']['beats'][2]['point'] = 'card'
    if not any('no point' in p for p in check(pointless)):
        probs.append('a beat with no point is refused')
    allface = json.loads(json.dumps(good))
    for b in allface['cuts']['long']['beats']:
        b['picture'] = {'kind': 'face'}
    if not any('his face is 100%' in p for p in check(allface)):
        probs.append('his face in every beat is refused')
    vo = json.loads(json.dumps(good)); vo['cuts']['long']['take'] = 'voiceover'
    if not any('face in a voice-led cut' in p for p in check(vo)):
        probs.append('a face in a voiceover take is refused')
    stale = json.loads(json.dumps(good))
    if not any('changed after Krish signed' in p for p in check(stale, {'long': script2 + ' One more line.'}, for_render=True)):
        probs.append('a script changed after signing is refused')
    unsigned = json.loads(json.dumps(good)); unsigned['signed'] = {'by': 'Claude', 'said': 'looks good', 'on': '2026-10-25'}
    if not any('not signed' in p for p in check(unsigned, {'long': script2}, for_render=True)):
        probs.append('a direction signed by anyone else is refused for render')
    nobrand = json.loads(json.dumps(good)); nobrand['brand'].pop('reference')
    if not any('brand.reference' in p for p in check(nobrand)):
        probs.append('a direction with no brand reference is refused')
    if script_hash('Hello,  **world**.') != script_hash('hello world'):
        probs.append('the script hash ignores formatting')
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        post = Path(tmp) / 'post.json'
        post.write_text('{}')
        try:
            gate(post, 'long', script2, date(2026, 10, 28))
            probs.append('no direction beside post.json stops the render')
        except DirectionError:
            pass
        if gate(post, 'long', script2, date(2026, 10, 23)) is not None:
            probs.append('a piece before the new loop is not held to it')
        (Path(tmp) / FILE).write_text(json.dumps(good))
        try:
            gate(post, 'short', script2, date(2026, 10, 28))
            probs.append('a cut the direction does not cover is refused')
        except DirectionError:
            pass
        try:
            rec = gate(post, 'long', script2, date(2026, 10, 28))
            if not rec or len(rec['sha256']) != 64:
                probs.append('the gate returns the direction it rendered from, by hash')
        except DirectionError as e:
            probs.append(f'a signed direction lets the render through: {e}')
        path, doc = template(tmp, 'short', script)
        if len(doc['cuts']['short']['beats']) != 3 or check(doc) == []:
            probs.append('the template has one beat per sentence and is not ready until filled')
        fresh = Path(tmp) / 'fresh'
        fresh.mkdir()
        _, new = template(fresh, 'long', script)
        if new['brand'].get('intro_sting') != NO_STING:
            probs.append('a new direction names no sting, even with no series or day')
        # The opening (Ruling, Krish, 2026-11-12: "Nothing before the hook, ever. Remove the sting exception for good."):
        # a series piece on its series' day and an off-day piece both name no sting and open on the hook.
        tested = under_test()
        for day, sting, opening in (('2026-11-13', NO_STING, 'hook_is_intro'),
                                    ('2026-11-12', NO_STING, 'hook_is_intro')):
            dated = Path(tmp) / f'dated-{day}'
            dated.mkdir()
            (dated / FILE).write_text(json.dumps({'publish_day': day, 'brand': {'series': 'mind.the.gap'}, 'cuts': {}}))
            _, piece = template(dated, 'long', script)
            if (piece['brand'].get('intro_sting'), piece['production_choices'].get('opening')) != (sting, opening) \
                    or any('brand.intro_sting' in p for p in check(piece)):
                probs.append(f'a mind.the.gap piece on {day} names {sting!r} and opens {opening}: '
                             f'{piece["brand"].get("intro_sting")!r}, {piece["production_choices"].get("opening")}')
        if (tested['opening']['default'], tested['opening']['off_day'], tested['opening']['options']) != ('hook_is_intro', 'hook_is_intro', ['hook_is_intro']):
            probs.append('the bar\'s opening: the hook, on every cut, with nothing else to choose')
        # The choices under test: each default from the bar, both lead pictures to draw, the pick left to Claude.
        # The good direction is a mind.the.gap piece on a Monday: an off day, so it opens on its hook.
        seeded = doc.get('production_choices') or {}
        if seeded.get('opening') != tested['opening']['off_day']:
            probs.append('the template opens an off-day piece on the bar\'s off-day opening, the hook')
        if seeded.get('big_moment_sound') != 'none':
            probs.append('no sound on the big moment until he approves a set by ear')
        if sorted(k for k in seeded.get('lead_picture', {}) if k in LEAD_PICTURES) != sorted(LEAD_PICTURES) \
                or seeded['lead_picture'].get('proposed') or seeded['lead_picture'].get('ticked') is not None:
            probs.append('the template carries both lead pictures, with no pick made for Claude or him')
        bar = json.loads(BAR.read_text(encoding='utf-8'))
        bar['under_test']['choices'][2]['approved_set'] = 'config/music-library.json sfx, approved by ear'
        approved = Path(tmp) / 'bar.json'
        approved.write_text(json.dumps(bar))
        if choices_block('mind.the.gap', approved)['big_moment_sound'] != 'big_moment_only':
            probs.append('once he approves a set, the default is one sound on the big moment')
        if choices_block('mind.the.gap')['lead_picture']['series_picture']['what'] != SERIES_PICTURE['mind.the.gap']:
            probs.append('the series picture is the brand book\'s device for the piece\'s series')
    # No new refusal: a direction with no choices, or no pick and no tick, is checked exactly as before.
    for block in (None, choices_block()):
        undecided = json.loads(json.dumps(good))
        if block is not None:
            undecided['production_choices'] = block
        if check(undecided, {'long': script2}, for_render=True) != []:
            probs.append('a missing pick or tick never holds a direction back')
    picked = json.loads(json.dumps(good))
    picked['production_choices'] = choices_block('mind.the.gap')
    picked['production_choices']['lead_picture']['proposed'] = 'story_object'
    if production_choices(picked) != {'opening': 'hook_is_intro', 'lead_picture': 'story_object', 'big_moment_sound': 'none'}:
        probs.append(f'his signature accepts Claude\'s pick: {production_choices(picked)}')
    if not any(line.endswith('<- Claude proposes') and 'story object' in line for line in choice_lines(picked)):
        probs.append('the storyboard marks the proposal')
    picked['production_choices']['lead_picture']['ticked'] = 'series_picture'
    if production_choices(picked).get('lead_picture') != 'series_picture':
        probs.append('his tick on the other picture wins')
    if production_choices(good) != {}:
        probs.append('a direction with no choices records none')
    # One named motion system per piece, from the bank's motion layer.
    mm = {'a': {'formats': ['short_video'], 'point_types': ['number'], 'fits': 'often', 've_route': ['kinetic_stat'], 'krish_verdict': 'untested'},
          'b': {'formats': ['short_video'], 'point_types': ['mood'], 'fits': 'rarely', 've_route': ['needs_device'], 'krish_verdict': 'liked'},
          'c': {'formats': ['short_video'], 'point_types': ['number'], 'fits': 'often', 've_route': [], 'krish_verdict': 'not for us'},
          'd': {'formats': ['cover'], 'point_types': ['number'], 'fits': 'often', 've_route': [], 'krish_verdict': 'untested'}}
    ranked = [x[0] for x in pick_motion(['number'], 'short_video', modules=mm, devices={'kinetic_stat'})]
    if ranked != ['b', 'a']:
        probs.append(f'the picker puts his liked first, drops not for us and other formats: {ranked}')
    if len(pick_motion(['number'], 'short_video', top=1, modules=mm, devices=set())) != 1:
        probs.append('the picker returns at most top')
    if len(motion_modules()) < 17 or not pick_motion(['number'], 'long_video'):
        probs.append('the committed bank has the motion layer and the picker finds a style for a number in a long cut')
    new = json.loads(json.dumps(good)); new['publish_day'] = MOTION_FROM
    if not any('style.motion is missing' in p for p in check(new)):
        probs.append('a piece from MOTION_FROM with no motion system is refused')
    new['style']['motion'] = {'module': 'data-story', 'reason': 'the cost drop lands as a drawn bar'}
    if motion_problems(new):
        probs.append(f'a named motion module with its reason passes: {motion_problems(new)}')
    new['style']['motion'] = [{'module': 'data-story'}, {'module': 'dark-keynote'}]
    if not any('never a list' in p for p in motion_problems(new)):
        probs.append('two motion systems are refused')
    new['style']['motion'] = {'module': 'live-scoreboard', 'reason': 'the score lands as it changes'}
    if not any('not a motion module' in p for p in motion_problems(new)):
        probs.append('a module from another layer is refused as the motion system')
    new['style']['motion'] = {'module': 'c', 'reason': 'four words of reason'}
    if not any('not for us' in p for p in motion_problems(new, mm)):
        probs.append('a motion module he turned down is refused')
    return probs


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    sub = ap.add_subparsers(dest='cmd')
    t = sub.add_parser('template', help='start or extend a plan folder\'s creative-direction.json from a script')
    t.add_argument('plan')
    t.add_argument('--cut', required=True, choices=['long', 'short', 'feature'])
    t.add_argument('--script', required=True)
    t.add_argument('--take', default='on_camera', choices=['on_camera', 'voiceover'])
    c = sub.add_parser('check', help='check a direction; --for-render also needs his signature on the exact scripts')
    c.add_argument('path')
    c.add_argument('--script', action='append', default=[], metavar='CUT=FILE', help='the cut\'s script, to check word coverage')
    c.add_argument('--for-render', action='store_true')
    h = sub.add_parser('hash', help='the sha256 Krish signs for a script (signed.script_sha256.<cut>)')
    h.add_argument('script')
    k = sub.add_parser('choices', help='the choices under test, as the storyboard shows them and the record keeps them')
    k.add_argument('path')
    mo = sub.add_parser('motion', help='a ranked shortlist of motion systems for a piece, from the bank\'s motion layer')
    mo.add_argument('--points', required=True, help='comma list of point types (config/style-references.json motion_point_types)')
    mo.add_argument('--format', required=True, help='long_video, short_video, carousel, cover, thumbnail or article')
    mo.add_argument('--top', type=int, default=3)
    v = sub.add_parser('verdict', help='write his verdict on a motion style he was shown onto the bank (style_verdict)')
    v.add_argument('--module', required=True)
    v.add_argument('--verdict', required=True, choices=STYLE_VERDICTS)
    v.add_argument('--said', default='', help="his exact words")
    v.add_argument('--on', required=True, help='YYYY-MM-DD, the day he said it')
    v.add_argument('--bank', default=str(STYLES), help=argparse.SUPPRESS)
    sub.add_parser('self-test')
    args = ap.parse_args(argv)
    if args.cmd == 'hash':
        print(script_hash(Path(args.script).read_text(encoding='utf-8-sig')))
        return 0
    if args.cmd == 'choices':
        doc = json.loads(Path(args.path).read_text(encoding='utf-8'))
        print('\n'.join(choice_lines(doc)))
        print('Recorded as: ' + json.dumps(production_choices(doc)))
        return 0
    if args.cmd == 'motion':
        points = [x.strip() for x in args.points.split(',') if x.strip()]
        known = json.loads(STYLES.read_text(encoding='utf-8')).get('motion_point_types') or {}
        if set(points) - set(known):
            print(f'unknown point types {sorted(set(points) - set(known))}; known: {", ".join(known)}')
            return 2
        for mid, score, why in pick_motion(points, args.format, args.top):
            print(f'{mid}  ({score})  {why}')
        return 0
    if args.cmd == 'verdict':
        path = Path(args.bank)
        text = path.read_text(encoding='utf-8')
        try:
            data = style_verdict(json.loads(text), args.module, args.verdict, args.said, args.on)
        except DirectionError as e:
            print(f'verdict: {e}')
            return 1
        path.write_text(replace_module_text(text, data, args.module), encoding='utf-8')
        m = next(x for x in data['bank'] if x.get('id') == args.module)
        print(f"{args.module}: {m['krish_verdict']} ({m['trials']} trial(s), {m.get('picks', 0)} pick(s))")
        return 0
    if args.cmd == 'self-test':
        probs = _self_test()
        print('creative_direction self-test ' + ('FAILED:\n  ' + '\n  '.join(probs) if probs else 'passed'))
        return 1 if probs else 0
    if args.cmd == 'template':
        path, doc = template(args.plan, args.cut, Path(args.script).read_text(encoding='utf-8'), args.take)
        path.write_text(json.dumps(doc, indent=1, ensure_ascii=False) + '\n', encoding='utf-8')
        print(f'wrote {path}: {len(doc["cuts"][args.cut]["beats"])} beats for the {args.cut} cut to direct')
        return 0
    if args.cmd == 'check':
        doc = json.loads(Path(args.path).read_text(encoding='utf-8'))
        scripts = {k: Path(v).read_text(encoding='utf-8') for k, v in (s.split('=', 1) for s in args.script)} or None
        probs = check(doc, scripts, args.for_render)
        print('direction ' + ('NOT READY:\n  ' + '\n  '.join(probs) if probs else 'ready' + (' to render' if args.for_render else ' for his storyboard sign-off')))
        return 1 if probs else 0
    ap.print_help()
    return 2


if __name__ == '__main__':
    raise SystemExit(main())
