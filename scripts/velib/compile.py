"""Compile a linted ProductionSpec to the renderer's single 30 fps clock.

assets_dir holds the cut-ready ``audio.<cut>.wav`` premix and recordings named
by cut.take (or the matching spec asset path). Brand source paths are resolved
under that directory too. Compilation describes assets; rendering checks them.
Word rows carry numeric w, onset_s and word (textual w is also accepted).
Every word needs a finite end_s at or after its onset.
"""
from __future__ import annotations

import dataclasses
import math
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path, PureWindowsPath

from .common import ROOT, load_json, sha256_file
from .lint import pending_devices_error
from . import palettes, takes

FPS = 30
ENDING_FRAMES = 180  # the house close: 6 s, settled by 2.75 s then held (docs/production/CLOSING.md)
# The tall close is a compact end beat of 2 s inside the tall core box (config/brand-palette.json statement_beat;
# Ruling, Krish, 2026-11-12: "I approve the brand palette sheet, but only if it falls in line with the attached").
ENDING_FRAMES_BY_ASPECT = {'16:9': ENDING_FRAMES, '9:16': 60}
# Krish, 10 Nov 2026: "The copy should read: "Built to help you decide."" (the same words as quick-edit's kit TAGLINE).
_PALETTE = load_json(ROOT / 'config' / 'brand-palette.json')
_CLOSE_COPY = _PALETTE['close_copy']  # the one copy of the close's words
# Every video ends on the v5 outro card (Ruling, Krish, 2026-11-26: "1 agreed"; config/brand-palette.json
# series_close): the Library's video-vertical-outro or video-wide-outro (V5Outro.tsx, props ending.look 'v5_outro'),
# with S3h, "Follow for more", the address and the climb bars, no days row and no series name; never the intro sting.
V5_CLOSE = _PALETTE['series_close']
V5_OUTRO_LOOK = V5_CLOSE['outro']['look']
V5_CLOSE_RULING = f'Ruling, Krish, {V5_CLOSE["from"]}: "{V5_CLOSE["words"]}"'
ENDING_TAGLINE = _CLOSE_COPY['tagline']
ENDING_CTA = _CLOSE_COPY['cta']
# One wordmark per video, S3h on its v5 outro (Ruling, Krish, 2026-11-27: "agree"; config/brand-palette.json marks_rule):
# from 27 Nov no V4 in the body or on the why-ladder title card, no series pill on any beat, no wordmark on the title.
MARKS_RULE = _PALETTE['marks_rule']
MARKS_RULING = f'Ruling, Krish, {MARKS_RULE["from"]}: "{MARKS_RULE["words"]}"'
# What names V4: its file, in either drawing (v4.svg, v4-ink.svg), by path or sha256 (config/brand-palette.json marks).
V4_MARKS = {'makeyourmindup/v5/v4.svg', 'makeyourmindup/v5/v4-ink.svg', _PALETTE['marks']['wordmark']['sha256'],
            *_PALETTE['marks']['wordmark'].get('same_drawing', [])}
# The opening, under test (Krish, 29 Oct 2026: "I'd pick number one here but I think that we need to test and learn.
# We need to figure out what the right tone is over time based on real engagement. Let's go with number one for
# now."): the hook is the intro. The first beat owns frame 0 with the logo and the series tag in its corners, and no
# story card comes before it. Nothing goes in front of it on any cut (Ruling, Krish, 2026-11-12: "Nothing before the
# hook, ever. Remove the sting exception for good."): the house sting that opened the 16:9 whole cut of a weekly
# series piece from 5 Nov is retired, sting_props gives no cut one, and sting_problems refuses props that carry one.
# Each compile report records the opening it used ("hook"), so real engagement can still be read against it.
NOTHING_BEFORE_HOOK = 'Nothing before the hook, ever. Remove the sting exception for good.'
STING_ASPECT, STING_SHAPE = '16:9', '16x9'  # the long cut, and the name config/intro-sting.json gives its shape
STING_POSITION = 'after_hook'  # where compile lays the series sting (hook_end; config/brand-palette.json); ve lint reads it


def _render_tokens(t: dict, channel: str) -> dict:
    """The colour roles as the renderer reads them (EngineTokensSchema)."""
    return {'ink': t['ink'], 'inkDeep': t['ink_deep'], 'inkSoft': t['ink_soft'], 'cream': t['cream'], 'mint': t['mint'], 'channel': channel}


def channel_token(tokens: dict, publication: dict, channel: str, off: bool) -> str:
    """props.tokens.channel: the series' channel colour on its own day, the house mint on an off day (F36). In the v5 theme
    every series' channel colour is cream: v5 retired the day colours (docs/production/BRAND_PALETTE.md, "The days"), so a
    series-day cut's channel accents (a depth-chip's chip, a keyword) are cream, and only an off day's are mint."""
    return tokens['mint'] if off else publication['channel_colors'][channel]


def _body_logo(spec: dict, aspect: str, off: bool) -> bool:
    """Whether the palette lets this cut's body carry a logo (scripts/brand_palette.py body_logo). Only a piece dated
    before the logo rule's start (Fri 13 Nov, a frozen engine) may; an undated spec carries none (Krish, 2026-11-18: "we
    have a strict NO ICONS, ONLY THE WORDMARK DURING THE TITLE FRAME AND THE CLOSING FRAME [...] how does this keep creeping
    through randomly"): the old default let every spec that forgot the date draw the icon."""
    if (spec.get('brand') or {}).get('body_logo') is False:
        return False  # a spec may also say so itself (Tue 17, on Krish's word ahead of the rule's date)
    if not spec.get('publish_day'):
        return False
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    import brand_palette  # noqa: PLC0415
    rule = brand_palette.load().get('logo_rule') or {}
    if str(spec['publish_day'])[:10] < str(rule.get('from') or '9999'):
        return True
    fmt = 'long_cut' if aspect == '16:9' else 'short_cut'
    return brand_palette.body_logo(spec['publish_day'], fmt, 'off' if off else None)


def _series_day(series_day: str, publish_day: str | None) -> str:
    """The day the ending band and its strip name. A piece published on its series' own day keeps the series day
    ("Wednesdays"); one published on another day names that day ("Thursday"), so an off-day cut never claims the
    wrong day (Thursday 5 Nov's under.the.hood cut read WEDNESDAYS; Krish, 2026-11-03)."""
    if not publish_day:
        return series_day
    from datetime import date
    weekday = date.fromisoformat(publish_day).strftime('%A')
    return series_day if series_day.lower().rstrip('s') == weekday.lower() else weekday


def _intro():
    """scripts/quick-edit/intro.py: the one reader of config/intro-sting.json and of the clips it names, shared with
    quick-edit, so both engines open a cut on the same bytes."""
    folder = str(ROOT / 'scripts' / 'quick-edit')
    if folder not in sys.path:
        sys.path.append(folder)
    import intro  # noqa: PLC0415  scripts/quick-edit/intro.py
    return intro


def sting_props(cut: dict, channel: str, off: bool, report: dict | None = None) -> dict | None:
    """props.sting for this cut: None, for every cut (Ruling, Krish, 2026-11-12: "Nothing before the hook, ever. Remove
    the sting exception for good."). From 5 Nov to 12 Nov the 16:9 whole cut of a weekly series piece opened on the
    house sting; config/intro-sting.json keeps that record, retired, and is no longer read to open a cut."""
    return None


CLOSE_STING_SHAPE = {'16:9': '16x9', '9:16': '9x16'}


def close_sting_props(spec: dict, cut: dict, channel: str, off: bool) -> tuple[dict | None, str | None]:
    """props.ending.sting for this cut, and why there is none when the close wants one. Every cut dated from 26 Nov ends
    on the plain v5 outro card with no sting (Ruling, Krish, 2026-11-26: "1 agreed"; config/brand-palette.json
    series_close), so this gives one only to a whole cut of a weekly series piece dated 23 to 25 Nov, signed with the
    retired sting close (Ruling, Krish, 2026-11-20; config/intro-sting.json close, applies_from to applies_until), so it
    still renders as signed (F33). Never an opening: the sting at the start stays retired. (None, None) when the cut does
    not close on it; (None, why) when it should and its clip is not on this machine, so ve render refuses
    (ending_problems)."""
    shape = CLOSE_STING_SHAPE.get(cut.get('aspect'))
    if cut.get('excerpt', False) or off or not shape:
        return None, None
    intro = _intro()
    if not intro.close_wanted(shape, channel, spec.get('publish_day')):
        return None, None
    try:
        path, sha256, frames = intro.close_clip(shape, channel)
    except intro.IntroError as error:
        return None, str(error)
    return {'src': str(path), 'series': intro.series_name(channel), 'sha256': sha256, 'frames': int(frames)}, None


def _sting_marks(intro) -> set[str]:
    """What names an intro sting clip: each clip's file name and sha256 (config/intro-sting.json clips), and the
    library folder they live in."""
    marks = {intro.LIBRARY_STING.lower()}
    try:
        clips = intro.load().get('clips') or {}
    except intro.IntroError:
        return marks
    for per in clips.values():
        for entry in (per or {}).values():
            marks.add(Path(str(entry.get('library') or '')).name.lower())
            marks.add(str(entry.get('sha256') or '').lower())
    return {mark for mark in marks if mark}


def carried_stings(value, marks: set[str], where: str = 'props') -> list[str]:
    """Every place in value (props or a spec) that names an intro sting clip: a path, file name or sha256 that
    _sting_marks knows, or a path inside the library folder they live in."""
    if isinstance(value, dict):
        return [hit for key, item in value.items() for hit in carried_stings(item, marks, f'{where}.{key}')]
    if isinstance(value, list):
        return [hit for i, item in enumerate(value) for hit in carried_stings(item, marks, f'{where}.{i}')]
    if isinstance(value, str):
        low = value.lower().replace('\\', '/')
        if low in marks or low.rsplit('/', 1)[-1] in marks or any(mark in low for mark in marks if '/' in mark):
            return [where]
    return []


def ending_problems(props: dict, spec: dict | None = None) -> list[str]:
    """Why a whole cut's close is not the one the palette asks for it. Every video dated from 26 Nov ends on the v5 outro
    card (Ruling, Krish, 2026-11-26: "1 agreed"; config/brand-palette.json series_close): the Library's outro, props
    ending.look 'v5_outro' with no days row, drawn in the locked v5 look (props.renderTheme makeyourmindup-v5), with no
    intro sting clip anywhere in the props. A whole series cut dated 23 to 25 Nov was signed with the retired sting close
    and keeps it (F33): it closes on the sting clip Krish saw. A cut dated before 26 Nov never wears the v5 outro: it
    keeps the close it was signed with."""
    if spec is None:
        return []
    ending = props.get('ending')
    day = str(spec.get('publish_day') or '')[:10]
    cut = (spec.get('cuts') or {}).get(props.get('cutId')) or {}
    whole = bool(cut) and not cut.get('excerpt', False) and props.get('format') != 'why-ladder-v5'
    intro = _intro()
    channel = str((spec.get('brand') or {}).get('series') or '').replace('.', '_')
    shape = CLOSE_STING_SHAPE.get(props.get('aspect'))
    off = not (ending or {}).get('days')
    want = bool(ending) and not off and bool(shape) and intro.close_wanted(shape, channel, day)
    sting = (ending or {}).get('sting')
    marks = _sting_marks(intro)
    if want:
        if not sting:
            return [f'this {props.get("aspect")} cut of a series piece dated {day} was signed with the sting close '
                    '(Ruling, Krish, 2026-11-20; config/intro-sting.json close), and its props close on the plain card: '
                    'run python scripts/quick-edit/intro.py fetch, then ve compile again']
        if sting.get('sha256') != intro.clip_sha256(shape, channel):
            return [f'the close plays sting {str(sting.get("sha256"))[:12]}, not the {shape} {channel} clip Krish saw '
                    '(config/intro-sting.json)']
        hits = [hit for hit in carried_stings(props, marks) if not hit.startswith('props.ending.sting')]
        return [f'the props carry an intro sting clip at {", ".join(hits)}, beyond the close it was signed with'] if hits else []
    out = []
    look = (ending or {}).get('look')
    if sting:
        out.append(f'the props close on the intro sting, and the sting closes no cut: every video ends on the v5 outro '
                   f'card ({V5_CLOSE_RULING}); run ve compile again')
    if look and day < V5_CLOSE['from']:
        out.append(f'the props close on the v5 outro card, and a cut dated {day or "without a date"} keeps the close it was '
                   f'signed with (the v5 outro closes cuts dated from {V5_CLOSE["from"]}; F33); run ve compile again')
    hits = [hit for hit in carried_stings(props, marks) if not hit.startswith('props.ending.sting')]
    if day >= V5_CLOSE['from'] and hits:
        out.append(f'the props carry an intro sting clip at {", ".join(hits)}: no cut dated from {V5_CLOSE["from"]} carries '
                   f'the sting clips anywhere ({V5_CLOSE_RULING}); run ve compile again')
    if day >= V5_CLOSE['from'] and whole:
        if not ending:
            out.append(f'this whole {props.get("aspect")} cut has no close: every video ends on the plain v5 outro card '
                       f'({V5_CLOSE_RULING}); run ve compile again')
        elif props.get('renderTheme') != V5_CLOSE['theme']:
            out.append(f'this cut\'s close is drawn in {props.get("renderTheme") or "the pre-v5 theme"}, not the locked v5 '
                       f'look ({V5_CLOSE["theme"]}): every video ends on the v5 outro card ({V5_CLOSE_RULING}); '
                       'run ve compile again')
        if ending and not sting and look != V5_OUTRO_LOOK:
            out.append(f'this cut closes on the old statement card ("Built to help you decide.", the stacked mark and the days '
                       f'row), not the v5 outro card, the Library\'s outro ({V5_CLOSE_RULING}); run ve compile again')
        elif ending and ending.get('days'):
            out.append('the v5 outro card carries no series days row and no series name (Krish, 2026-11-26: "the sub brands '
                       'do not need to feature"); run ve compile again')
    return out


def bare_body(spec: dict) -> bool:
    """True for a cut dated from 27 Nov (marks_rule from): its body carries no series pill on any beat and its why-ladder
    title card no V4, so S3h on the v5 outro is the cut's one wordmark (Ruling, Krish, 2026-11-27: "agree"; earlier,
    2026-11-26: "the sub brands do not need to feature"). A cut dated before keeps the body it was signed with (F33)."""
    return str(spec.get('publish_day') or '')[:10] >= MARKS_RULE['from']


def carried_v4(value, where: str = 'props') -> list[str]:
    """Every place in value (props or a spec) that names V4 by path or sha256, outside props.brand (the house marks
    compile always hands the renderer, drawn in the body only when bodyLogo is true)."""
    if isinstance(value, dict):
        return [hit for key, item in value.items() if f'{where}.{key}' != 'props.brand'
                for hit in carried_v4(item, f'{where}.{key}')]
    if isinstance(value, list):
        return [hit for i, item in enumerate(value) for hit in carried_v4(item, f'{where}.{i}')]
    if isinstance(value, str):
        low = value.lower().replace('\\', '/')
        if low in V4_MARKS or any(low.endswith(mark) for mark in V4_MARKS if '/' in mark):
            return [where]
    return []


def marks_problems(props: dict, spec: dict | None = None) -> list[str]:
    """Why this cut's props would draw a wordmark or a series name where the palette has none (Ruling, Krish, 2026-11-27:
    "agree"; config/brand-palette.json marks_rule). From 27 Nov the one wordmark is S3h on the v5 outro, so the props say
    bodyLogo false, seriesPill false (no ChannelPill or StageHeader pill), titleCardMark false (no V4 on the why-ladder
    title card) and titleMoment.wordmark false, and name V4 nowhere outside props.brand. A cut dated before keeps the
    body it was signed with (F33), so its props carry neither new field."""
    if spec is None:
        return []
    day = str(spec.get('publish_day') or '')[:10]
    if day < MARKS_RULE['from']:
        late = [key for key in ('seriesPill', 'titleCardMark') if key in props]
        return [f'the props say {", ".join(late)}, and a cut dated {day or "without a date"} keeps the body it was signed '
                f'with (the marks rule binds cuts dated from {MARKS_RULE["from"]}; F33); run ve compile again'] if late else []
    out = []
    if props.get('bodyLogo') is True:
        out.append(f'bodyLogo is true: from {MARKS_RULE["from"]} the body carries no V4 or icon, and S3h on the v5 outro is '
                   f'the cut\'s one wordmark ({MARKS_RULING}); run ve compile again')
    if props.get('seriesPill') is not False:
        out.append(f'the props do not say seriesPill false: from {MARKS_RULE["from"]} no beat carries a series-name pill '
                   f'({MARKS_RULING}; Krish, 2026-11-26: "the sub brands do not need to feature"); run ve compile again')
    if props.get('titleCardMark') is not False:
        out.append(f'the props do not say titleCardMark false: from {MARKS_RULE["from"]} the why-ladder title card carries '
                   f'no V4 ({MARKS_RULING}); run ve compile again')
    if props.get('titleMoment') and (props['titleMoment'] or {}).get('wordmark') is not False:
        out.append(f'the title lockup carries a wordmark: the opening title carries none, and S3h on the v5 outro is the '
                   f'cut\'s one wordmark ({MARKS_RULING}); run ve compile again')
    hits = carried_v4(props)
    if hits:
        out.append(f'the props name V4 at {", ".join(hits)}: from {MARKS_RULE["from"]} no body beat or title card carries '
                   f'it ({MARKS_RULING}); remove it')
    return out


def hook_end(props: dict) -> int:
    """The cut's own frame the series sting plays at: the frame after the hook's last, the end of beat 0 (config/
    brand-palette.json long_cut sting after_hook; SOCIAL-BEST-PRACTICES-2026 section 4.3, a brand sting follows the hook
    and never precedes it). The hook must run at least the opening gate's windows (config/opening-gate.json), so the gate
    measures his hook and never the sting, and no caption page may run across it; a page that ends on a later word is
    refused, and one that only holds into the sting is closed on the hook's last frame (props changed in place)."""
    beats = props['beats']
    if len(beats) < 2:
        raise ValueError('the series sting follows the hook, so the cut needs a beat after its hook (beat 0)')
    at = int(beats[0]['toFrame'])
    gate = load_json(ROOT / 'config' / 'opening-gate.json')
    need = math.ceil(max(float(gate['dead_window_s']), float(gate['headline_window_s'])) * FPS)
    if at < need:
        raise ValueError(f'the hook (beat {beats[0].get("id")}) runs {at} frames, and the sting follows it: a hook shorter than '
                         f'{need} frames would put the sting inside the opening the gate measures (config/opening-gate.json)')
    for page in props['captions']:
        if page['fromFrame'] < at < page['toFrame']:
            late = [w['text'] for w in page['words'] if w['atFrame'] >= at]
            if late:
                raise ValueError(f'the caption page at frame {page["fromFrame"]} runs across the end of the hook into '
                                 f'"{" ".join(late)}": end the hook beat on a caption page\'s end')
            page['toFrame'] = at
    return at


def sting_problems(props: dict) -> list[str]:
    """Why compiled props must not render for their opening ([] when it is right): anything in front of the hook, a
    sting or an episode card (Ruling, Krish, 2026-11-12: "Nothing before the hook, ever. Remove the sting exception for
    good."); a sting after the hook that config/intro-sting.json does not approve (retired: none is) or that is not its
    clip; or a stem premixed for another sting or another place (ve premix lays his voice from frame 0, with the sting's
    frames of silence only where a sting after the hook plays)."""
    sting = props.get('sting')
    series = (props.get('series') or {}).get('label') or ''
    wide_whole = props.get('aspect') == STING_ASPECT and bool(props.get('ending')) and series not in ('', 'off.day')
    problems = []
    if sting or wide_whole:
        intro = _intro()
        channel = series.replace('.', '_')
        try:
            cfg = intro.load()
        except intro.IntroError as error:
            return [f'the intro sting\'s config cannot be read, so this cut\'s opening cannot be checked: {error}']
        wanted = (cfg['status'] == 'approved' and not cfg.get('paused') and STING_SHAPE in cfg['shapes']
                  and channel in cfg['series'])
        if not sting and wanted:
            problems.append(f'this wide cut of a {series} piece opens on the approved intro sting, and its props have none '
                            '(compiled before the approval): run ve compile again, then ve premix')
        if sting:
            entry = (cfg['clips'].get(STING_SHAPE) or {}).get(sting.get('series')) or {}
            if not wanted:
                problems.append(f'the props carry a sting, and config/intro-sting.json lays none (status {cfg["status"]}): nothing '
                                f'goes before the hook (Ruling, Krish, 2026-11-12: "{NOTHING_BEFORE_HOOK}"), and a sting after '
                                'it plays only once he approves one; run ve compile again')
            elif cfg.get('source_sha256') != intro.source_hash(cfg):
                problems.append('the clips config/intro-sting.json names are not the ones Krish approved (source_sha256)')
            elif not int(sting.get('atFrame') or 0):
                problems.append(f'the props carry a sting in front of the hook: nothing goes before the hook (Ruling, Krish, '
                                f'2026-11-12: "{NOTHING_BEFORE_HOOK}"); run ve compile again')
            elif sting.get('series') != channel or sting.get('sha256') != entry.get('sha256') or sting.get('frames') != cfg['frames']:
                problems.append(f'the props\' sting ({sting.get("series")}, {sting.get("frames")} frames, sha256 {sting.get("sha256")}) '
                                f'is not the approved {channel} clip ({cfg["frames"]} frames, sha256 {entry.get("sha256")}): '
                                'run ve compile again')
    if (props.get('opening') or {}).get('kind') == 'episode_card':
        problems.append(f'the props open on an episode card where the sting was: nothing goes before the hook (Ruling, Krish, '
                        f'2026-11-12: "{NOTHING_BEFORE_HOOK}"); run ve compile again')
    lead = int((sting or {}).get('frames') or 0)
    stem = (props.get('audio') or {}).get('stem') or {}
    sidecar = Path(stem['src']).with_suffix('.bed.json') if stem.get('src') else None
    if sidecar is not None and sidecar.is_file():
        side = load_json(sidecar)
        made, made_at = int(side.get('lead_frames') or 0), int(side.get('sting_at_frame') or 0)
        at = int((sting or {}).get('atFrame') or 0)
        if made != lead or made_at != at:
            problems.append(f'the stem {Path(stem["src"]).name} was premixed with {made} frames of sting at frame {made_at}, and '
                            f'the cut plays {lead} at frame {at}: run ve premix again')
    elif lead:
        problems.append(f'the stem {stem.get("src")} has no ve premix sidecar to say his voice comes in after the sting: '
                        'run ve premix')
    return problems

def source(path: str, assets_dir: str | Path) -> str:
    """Resolve only relative media paths contained by the assets folder."""
    root = Path(assets_dir).resolve()
    if (re.match(r'^https?://', path, re.I) or Path(path).is_absolute()
            or PureWindowsPath(path).drive or PureWindowsPath(path).root):
        raise ValueError(f'asset source must be relative and contained: {path}')
    resolved = (root / path.replace('\\', '/')).resolve()
    if not resolved.is_relative_to(root):
        raise ValueError(f'asset source escapes assets folder: {path}')
    return str(resolved)


# Off-day voiceover shorts may be voiced with his approved ElevenLabs clone; hero cuts stay on his real takes (Ruling,
# Krish, 2026-11-15). The clone is an asset of kind voice that the cut names as its take; ve ingest, hear, said and
# conform treat its file as they treat his recorded voiceover, so the props are the same either way. compile only says
# which voice it is, and refuses it anywhere else, so no hero cut, wide cut or cut showing his take is ever voiced by it.
CLONE_VOICE_RULING = ('Ruling, Krish, 2026-11-15: off-day voiceover shorts may be voiced with his approved ElevenLabs '
                      'clone; hero cuts stay on his real takes')


def clone_voice_master(spec: dict, cut_id: str, *, off: bool, edl: dict | None = None,
                       assets_dir: str | Path | None = None) -> dict | None:
    """The clone voice the cut is read from, or None for a cut read from his own voice. Raises when the clone would voice
    anything but an off-day 9:16 voiceover, when the EDL draws on other bytes than the clone's (or a cut naming his take
    draws on the clone's), when the clone kept a word the signed script does not hold, or, with no EDL, when the clone's
    file in the assets folder is not the bytes the spec names."""
    if any(o.get('device') == 'character_layer' for o in spec.get('objects', [])):
        raise ValueError('character_layer is a cut layer, never a beat object')
    cut = spec['cuts'][cut_id]
    voices = {asset['id']: asset for asset in spec.get('assets', []) if asset.get('kind') == 'voice'}
    voice = voices.get(cut['take'])
    drawn = {}
    if edl is not None:
        used = {segment['take'] for segment in edl.get('segments', [])}
        drawn = {name: ((edl.get('takes') or {}).get(name, {}).get('media') or {}).get('sha256') for name in used}
    if voice is None:
        clone = {asset['sha256'] for asset in voices.values()} & set(drawn.values())
        if clone:
            raise ValueError(f'cut {cut_id} names {cut["take"]}, his own voice, but its EDL draws on the clone voice: a cut '
                             f'is voiced by the take it names ({CLONE_VOICE_RULING})')
        return None
    where = []
    if spec['audio']['master'] != 'vo':
        where.append('the spec has no voiceover master')
    if cut['aspect'] != '9:16':
        where.append(f'it is {cut["aspect"]}, not a 9:16 short')
    if not off:
        where.append('the piece is published on its series day, a hero piece')
    if where:
        raise ValueError(f'cut {cut_id} takes the clone voice {voice["id"]}, but {"; ".join(where)}: hero cuts stay on his '
                         f'real takes ({CLONE_VOICE_RULING})')
    if edl is not None:
        other = sorted(name for name, sha in drawn.items() if sha != voice['sha256'])
        if not drawn or other:
            raise ValueError(f'cut {cut_id} takes the clone voice {voice["id"]}, but its EDL draws on '
                             f'{", ".join(other) or "no take"}: ingest the clone file the spec names (sha256 '
                             f'{voice["sha256"][:12]}) as take {voice["id"]} and conform again')
        if edl.get('unscripted_kept'):
            said = ', '.join(f'"{row["word"]}"' for row in edl['unscripted_kept'][:5])
            raise ValueError(f'cut {cut_id}: the clone voice says {said}, which the signed script does not hold; it reads the '
                             'signed words and nothing else, so generate it again (ve voice clone) rather than keep them')
    else:
        staged = Path(source(voice['path'], assets_dir or '.'))
        if not staged.is_file() or sha256_file(staged) != voice['sha256']:
            raise ValueError(f'cut {cut_id} takes the clone voice {voice["id"]}: {voice["path"]} in the assets folder is '
                             f'missing or not the bytes the spec names (sha256 {voice["sha256"][:12]})')
    return {'master': 'clone', 'asset': voice['id'], 'tool': voice.get('tool'), 'sha256': voice['sha256']}


def _frame(seconds: float) -> int:
    if not math.isfinite(seconds) or seconds < 0:
        raise ValueError('word times must be finite and nonnegative')
    return round(seconds * FPS)


# Mirror apps/renderer/src/engine/chrome/CaptionTrack.tsx captionLines.
# Exact advances/fallback from house/metrics.ts; sizes and insets from
# house/geometry.ts and engine/geometry.ts, including 0.1 em swipe padding.
_CAPTION_CHARACTERS = ' !"#$%&\'()*+,-./0123456789:;<=>?@ABCDEFGHIJKLMNOPQRSTUVWXYZ[\\]^_`abcdefghijklmnopqrstuvwxyz{|}~\u2018\u2019\u201c\u201d\u2013\u2026\xa3\u20ac\xb7\xd7'
_CAPTION_ADVANCES = [233, 361, 545, 714, 676, 1080, 973, 300, 389, 389, 419, 703, 356, 373, 356, 307, 736, 698, 735, 737, 740, 737, 738, 709, 744, 738, 351, 356, 703, 703, 703, 674, 1120, 862, 851, 855, 852, 788, 734, 919, 917, 381, 714, 907, 724, 1071, 917, 917, 791, 917, 857, 799, 796, 908, 855, 1110, 866, 868, 796, 389, 307, 389, 703, 615, 325, 735, 728, 735, 728, 736, 455, 729, 725, 331, 328, 718, 331, 1096, 725, 736, 728, 728, 478, 676, 492, 725, 678, 1051, 746, 678, 618, 389, 287, 389, 703, 300, 300, 556, 556, 560, 1068, 730, 740, 374, 703]
_CAPTION_WIDTHS = dict(zip(_CAPTION_CHARACTERS, _CAPTION_ADVANCES))


def _text_width(text: str, size: int) -> float:
    return sum(_CAPTION_WIDTHS.get(char, 600) - 15 for char in text) * size / 1000


def caption_line_count(rows: list[dict], aspect: str = '9:16', emphasis=()) -> int:
    size, available = (54, 1400 - 42 * 2) if aspect == '16:9' else (68, 1080 - 60 - 220 - 42 * 2)  # house/geometry.ts HOUSE.caption
    space = _text_width(' ', size)
    width, lines = 0, 1
    for row in rows:
        word_width = _text_width(row['text'], size) + (0.1 * 2 * size if row['w'] in emphasis else 0)
        if word_width > available:
            raise ValueError(f"caption word exceeds one line: {row['text']}")
        if width and width + space + word_width > available:
            lines += 1
            width = 0
        width += (space if width else 0) + word_width
    return lines


def _zone_runs(rows: list[dict], beats: list[dict]) -> list[list[dict]]:
    """Rows split where a beat change moves the caption between the SPLIT zone and the house zone, so no page jumps
    zones mid-phrase (Thursday 5 Nov: "things. Awesome," began under his chin and finished in the house zone). A run of
    one word stays with its neighbour: a jump beats a one-word orphan."""
    def split_at(frame):
        beat = next((b for b in beats if b['fromFrame'] <= frame < b['toFrame']), None)
        return beat is not None and beat['layout'] == 'SPLIT'
    runs = []
    for row in rows:
        if runs and split_at(row['atFrame']) == split_at(runs[-1][-1]['atFrame']):
            runs[-1].append(row)
        else:
            runs.append([row])
    merged = []
    for run in runs:
        if merged and (len(run) == 1 or len(merged[-1]) == 1):
            merged[-1].extend(run)
        else:
            merged.append(run)
    return merged


LAST_WORD_HELD_FRAMES = 6  # a page's last word shows at least this long before the next page replaces it


def _held(rows: list[dict], end: int) -> bool:
    """Whether a page ending before rows[end] leaves its last word on screen for LAST_WORD_HELD_FRAMES."""
    if end >= len(rows) or 'atFrame' not in rows[end] or 'atFrame' not in rows[end - 1]:
        return True
    return rows[end]['atFrame'] - rows[end - 1]['atFrame'] >= LAST_WORD_HELD_FRAMES


# Words a caption page should not end on: the reader is left mid-phrase (Thursday 5 Nov: "really helpful but a bit |
# dangerous", "or tells | you how to lock it").
_WEAK_ENDS = {'a', 'an', 'the', 'to', 'of', 'in', 'on', 'for', 'and', 'but', 'or', 'so', 'my', 'your', 'our', 'their',
              'its', 'it', 'i', 'you', 'we', 'they', 'is', 'are', 'was', 'be', 'once', 'that', 'this', 'no', 'not',
              'with', 'at', 'by', 'as', 'if', 'how', 'just', 'can', 'will'}
_END = re.compile(r'[.!?]["\x27)\u2019\u201d]*$')
# The words the on-screen phrase check (config/ve/onscreen-checks.json, captions.opens_phrase) refuses at the start of a
# page that follows a page with no closing punctuation (Wed 18, 19 Nov 2026: six pages broke there).
_OPENS_PHRASE = {'a', 'an', 'the', 'of', 'to', 'my', 'your', 'our', 'their', 'his', 'her', 'its'}
_PAUSE = re.compile(r'[,.!?;:]["\x27)\u2019\u201d]*$')


def _page_cost(rows: list[dict], start: int, n: int) -> int:
    """How badly a page of rows[start:start+n] reads. Lower is better; every rule here is a reading, not a limit."""
    page = rows[start:start + n]
    last = re.sub(r'[^a-z\']', '', page[-1]['text'].lower())
    cost = 0
    if any(_END.search(r['text']) for r in page[:-1]):
        cost += 6   # a page runs past the end of a sentence ("myself. I just put")
    if start + n < len(rows) and not _PAUSE.search(page[-1]['text']) and last in _WEAK_ENDS:
        cost += 12  # it ends mid-phrase on a small word: break anywhere else that reads
    if start + n < len(rows) and not _PAUSE.search(page[-1]['text']) and \
            re.sub(r'[^a-z\']', '', rows[start + n]['text'].lower()) in _OPENS_PHRASE:
        cost += 12  # the next page opens on an article or possessive, the half of a phrase ("can't | your pay")
    if any(_PAUSE.search(r['text']) for r in page[:-1]):
        cost += 3   # a clause break inside the page ("Netflix for your evenings, Google")
    if not _held(rows, start + n):
        cost += 5   # its last word flips away before it can be read
    if not _PAUSE.search(page[-1]['text']) and start + n < len(rows):
        cost += 1   # a break at punctuation reads best
    if n == 2:
        cost += 1   # very short pages flicker
    return cost


# Caption themes that draw a page's one word alone shrunk to the width of their region (ArtDirectedCaption's key word,
# fit() down to 72 px). Under one of these a word wider than the house line (the site address on a 9:16 cut, 775 px
# against 716) is its own page, never split and never dropped (config/ve/piece-guards.json caption_words).
FITS_LONE_WORD_THEMES = ('art-directed',)


def _too_wide(row: dict, aspect: str, emphasis=()) -> bool:
    try:
        caption_line_count([row], aspect, emphasis)
    except ValueError:
        return True
    return False


# Caption themes that set a page of fewer words than the house's five: outfit-quiet, the small talking-head caption, sets two
# or three (the Skool x Jack Roberts reference Krish liked on 1 Dec 2026: 2 to 3 words at a time on his chest).
# news-bill-quiet, the News Bill look's caption, pages the same way: two or three words on its block (the approved
# pictures, 25 Dec 2026: "they gamed it", "ranked by AI use").
CAPTION_MAX_WORDS = {'outfit-quiet': 4, 'news-bill-quiet': 4}
# ...and set three as the rule: a fourth word only where the reading asks for it (a page ending on its emphasised word,
# "that you haven't read"), at this cost; and an emphasised word not last on its page costs EMPHASIS_INSIDE, so the
# emphasis lands at the end of the line, where the reference puts it.
CAPTION_LONG_PAGE = {'outfit-quiet': (4, 3), 'news-bill-quiet': (4, 3)}
EMPHASIS_INSIDE = 4


def _caption_groups(rows: list[dict], aspect: str = '9:16', emphasis=(), lone_fits: bool = False,
                    max_words: int = 5, long_page: tuple[int, int] | None = None) -> list[list[dict]]:
    """Fit 2-5 words per page (2 to max_words), choosing the breaks that read best over the whole run, never stranding an
    orphan. With lone_fits (a theme in FITS_LONE_WORD_THEMES) a word too wide for one line is a page on its own."""
    size, available = (54, 1316) if aspect == '16:9' else (68, 816)
    wide = {row['w'] for row in rows if lone_fits and _too_wide(row, aspect, emphasis)}
    for row in rows:
        if row['w'] not in wide:
            caption_line_count([row], aspect, emphasis)
    # best[start] = (cost, page length) for the rest of the run from start; the run's end costs nothing.
    best = {len(rows): (0, 0)}
    for start in range(len(rows) - 1, -1, -1):
        if rows[start]['w'] in wide:
            if start + 1 in best:
                best[start] = (best[start + 1][0], 1)
            continue
        def quiet(n):
            if long_page is None:
                return 0
            page = rows[start:start + n]
            return (long_page[1] if n >= long_page[0] else 0) + \
                (EMPHASIS_INSIDE if any(r['w'] in emphasis for r in page[:-1]) else 0)
        options = [(_page_cost(rows, start, n) + quiet(n) + best[start + n][0], n) for n in range(2, min(max_words, len(rows) - start) + 1)
                   if start + n in best
                   and not any(r['w'] in wide for r in rows[start:start + n])
                   and sum(r['w'] in emphasis for r in rows[start:start + n]) <= 1
                   and caption_line_count(rows[start:start + n], aspect, emphasis) <= 2]
        if options:
            best[start] = min(options, key=lambda option: (option[0], -option[1]))
        elif start + 1 in best:
            row = rows[start]
            width = _text_width(row['text'], size) + (0.2 * size if row['w'] in emphasis else 0)
            if width >= available - _text_width(' ', size):
                best[start] = (best[start + 1][0], 1)
    if not rows or 0 not in best:
        raise ValueError('captions cannot fit 2-5 words per page without a one-word orphan')
    groups, start = [], 0
    while start < len(rows):
        size = best[start][1]
        groups.append(rows[start:start + size])
        start += size
    return groups


# A generated picture reaches a cut only as a picture plate, never as evidence (Ruling, Krish, 2026-11-18: "use codex
# for all asset production, generation, sourcing"; the production prompt of 18 Nov asks for generated stills on the
# comic beats). The first slice of Phase 2: a generated still or clip may fill a photo_plate, once it names the tool
# that made it, the job that made it (the Codex thread or the generation id) and its sha256, and Claude has checked it
# (`ve codex receipt`). Every other device still refuses it, and a beat's own plate still waits for the full pipeline.
# scene_plate (18 Nov 2026, Wed 18): a full-frame generated scene or clip that draws no words, so it is never evidence.
GENERATED_PLATE_DEVICES = frozenset({'photo_plate', 'scene_plate'})
# A moving layer (26 Dec 2026; docs/production/HYPERFRAMES.md, "The decision of 26 December 2026"): a word-free,
# number-free layer rendered by a tool config/ve/tools.json registers as a layer maker may also be drawn by the clip
# device, which lays it over his footage with its own alpha (docs/ve/cards/w11-clip). It keeps the same record every
# generated clip needs. Until the clip device is built and registered, compile refuses it as an unknown device.
# The tool name in a spec is a claim, so compile does not stop at it: the layer's own file and the receipt its maker
# wrote beside it are read before the clip device may draw it (layer_receipt_problem). That shows the staged bytes are
# the ones the receipt describes, that the file does carry an alpha channel, and that the maker's word check and alpha
# check passed. It cannot show who wrote the receipt: a receipt written by hand to match a clip from somewhere else
# would pass, as a hand-written `ve codex receipt` would, so the look still reaches Krish as stills first.
LAYER_TOOLS = frozenset({'hyperframes'})
LAYER_DEVICES = frozenset({'clip'})
ALPHA_PIX_FMTS = ('yuva', 'rgba', 'bgra', 'argb', 'abgr', 'gbrap', 'ya')


def is_layer(asset: dict, device: str) -> bool:
    """True when this generated asset reaches this device as a moving layer from a registered layer maker."""
    return str(asset.get('tool') or '').strip().lower() in LAYER_TOOLS and device in LAYER_DEVICES


def _pix_fmt(path: Path) -> str | None:
    """The pixel format of a video file's first video stream, '' when ffprobe cannot read one, None when there is no
    ffprobe on this machine to ask."""
    ffprobe = shutil.which('ffprobe')
    if not ffprobe:
        return None
    try:
        out = subprocess.run([ffprobe, '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=pix_fmt', '-of',
                              'default=nw=1:nk=1', str(path)], capture_output=True, text=True, timeout=60).stdout
    except (OSError, subprocess.SubprocessError):
        return ''
    return out.strip().splitlines()[0].strip() if out.strip() else ''


def media_seconds(path: str | Path) -> float | None:
    """How long a staged clip runs, in seconds, as ffprobe reads its container; None when there is no ffprobe on this
    machine or it cannot read a length from the file. `ve assets plan` uses it for a setting that is the source clip's
    own length (a reframe), so that length is measured and never guessed from the beat the clip sits in."""
    ffprobe = shutil.which('ffprobe')
    if not ffprobe:
        return None
    try:
        out = subprocess.run([ffprobe, '-v', 'error', '-show_entries', 'format=duration', '-of', 'default=nw=1:nk=1',
                              str(path)], capture_output=True, text=True, timeout=60).stdout
        seconds = float(out.strip().splitlines()[0])
    except (OSError, subprocess.SubprocessError, ValueError, IndexError):
        return None
    return seconds if math.isfinite(seconds) and seconds > 0 else None


def layer_receipt_problem(asset: dict, staged: str | Path) -> str:
    """Why a moving layer may not be drawn, read from its staged file and the receipt beside it (`<file>.receipt.json`,
    written by scripts/quick-edit/hyperframes_film.py layer); '' when it may. The file must be staged and match the
    sha256 the spec declares; the receipt must be there, name the same tool, the same sha256 and the same job, say that
    no word or number was found, and record an alpha that is clear somewhere and solid somewhere; and, where ffprobe is
    on the machine, the file itself must be a video with an alpha channel."""
    staged = Path(staged)
    if not staged.is_file():
        return f'the layer is not staged at {asset["path"]}'
    if sha256_file(staged) != asset.get('sha256'):
        return 'the staged layer does not match the sha256 the spec declares'
    beside = Path(str(staged) + '.receipt.json')
    if not beside.is_file():
        return (f'the layer has no receipt beside it ({beside.name}); scripts/quick-edit/hyperframes_film.py layer writes '
                'one when it makes a layer')
    try:
        receipt = json.loads(beside.read_text(encoding='utf-8'))
    except (OSError, ValueError):
        receipt = None
    if not isinstance(receipt, dict):
        return f'the layer\'s receipt ({beside.name}) cannot be read'
    tool = str(asset.get('tool') or '').strip().lower()
    if str(receipt.get('tool') or '').strip().lower() != tool:
        return f'the layer\'s receipt names the tool {receipt.get("tool")!r}, and the spec names {asset.get("tool")!r}'
    if receipt.get('sha256') != asset.get('sha256'):
        return 'the layer\'s receipt is for a different file: its sha256 is not the one the spec declares'
    if (receipt.get('asset') or {}).get('job_id') != asset.get('job_id'):
        return 'the layer\'s receipt names a different job from the one the spec declares'
    if receipt.get('words_found') != 0 or isinstance(receipt.get('words_found'), bool):
        return 'the layer\'s receipt does not say that no word or number was found on its page'
    low, high = receipt.get('alpha_min'), receipt.get('alpha_max')
    if not all(isinstance(n, int) and not isinstance(n, bool) for n in (low, high)) or not (low < 255 and high > 0):
        return 'the layer\'s receipt does not record an alpha that is clear somewhere and solid somewhere'
    pix_fmt = _pix_fmt(staged)
    if pix_fmt is not None and not pix_fmt.lower().startswith(ALPHA_PIX_FMTS):
        return ('the staged layer cannot be read as a video' if not pix_fmt
                else f'the staged layer is {pix_fmt}, which has no alpha channel, so it is not a transparent layer')
    return ''


def generated_plate_problem(asset: dict, device: str) -> str:
    """Why a generated asset may not be drawn by this device, '' when it may."""
    if device not in GENERATED_PLATE_DEVICES and not is_layer(asset, device):
        return 'the generated assets pipeline arrives in Phase 2 (a generated picture fills a photo_plate only)'
    missing = [key for key in ('tool', 'job_id', 'sha256') if not asset.get(key)]
    if missing:
        return f'a generated plate names its {", ".join(missing)} before it is drawn'
    return ''


def title_without_wordmark(spec: dict) -> bool:
    """True for a cut dated from 26 Nov (series_close from): its title lockup carries no wordmark, since the stacked V10
    it carried is retired and S3h on the v5 outro is the cut's one wordmark (Krish, 2026-11-25, ONE-MARK.md: "there
    should only be one of these wordmarks on any given artifact"). A cut dated before keeps the lockup it was signed with."""
    return str(spec.get('publish_day') or '')[:10] >= V5_CLOSE['from']


def title_moment_props(spec: dict, cut_id: str, rows: list[dict], duration: int) -> dict | None:
    """The episode title moment on this cut's clock (title_moment.spans; Krish, 2026-11-15 and 2026-11-17: the line he
    says becomes the title, "seamlessly flowing out of the captions and back in to them again"; 2026-11-18, Tue 17:
    "should be seamlessly made the title with epic hero title treatment as I am saying that line"). Each word keeps the
    frame its sound starts; the moment ends where his next word starts, when the captions take over again."""
    span = ((spec.get('title_moment') or {}).get('spans') or {}).get(cut_id)
    if not span:
        return None
    said = [row for row in rows if span['from_w'] <= row['w'] <= span['to_w']]
    if len(said) != span['to_w'] - span['from_w'] + 1:
        raise ValueError(f'title_moment.spans.{cut_id}: words {span["from_w"]}-{span["to_w"]} are not all in the cut')
    # The finished title holds until the beat that carries it ends (Tue 17: "Let's find out" follows "no?" by a third of a
    # second, so a title that left on his next word was never seen whole); the captions take his next words meanwhile.
    holder = next((b for b in spec['cuts'][cut_id].get('beats', []) if b['span']['from_w'] <= span['to_w'] <= b['span']['to_w']), None)
    end_w = holder['span']['to_w'] if holder else span['to_w']
    after = next((row['atFrame'] for row in rows if row['w'] > end_w), duration)
    return {'fromFrame': said[0]['atFrame'], 'toFrame': after, 'span': (span['from_w'], span['to_w']),
            'release': 'captions',  # the captions stay away while it holds, so it always flows back into them
            'words': [{'text': row['text'][:1].upper() + row['text'][1:] if i == 0 else row['text'], 'atFrame': row['atFrame']}
                      for i, row in enumerate(said)]}


# The full-frame title lockup holds at most 2 s (shot grammar, from AI music's 13 to 14.9 s; Wed 18's 6 s card was rejected).
TITLE_FULL_MAX_FRAMES = 60


def grammar_title(cut: dict, moment: dict, mode: str | None = None) -> dict:
    """Under the shot grammar (every beat carries its shot type, or the cut is staged; Ruling, Krish, 2026-11-20) the title builds in
    the staging's panel as he says the line and goes full frame only from his last title word, for at most
    TITLE_FULL_MAX_FRAMES, then the cut is back on its one staging. Off the grammar the lockup draws as before."""
    beats = cut.get('beats') or []
    # Every staged cut holds the lockup to the lock (the coordinator's 20 Nov recipe samples held it 4 to 8 s full frame
    # and tripped the plain-dark-band guard), not only a cut whose beats carry their shot types.
    if not beats or not (all(b.get('shot') for b in beats) or mode in ('band', 'stage', 'pillar', 'anchor', 'canvas')):
        return {}
    last = max(w['atFrame'] for w in moment['words'])
    moment['toFrame'] = min(moment['toFrame'], last + TITLE_FULL_MAX_FRAMES)
    return {'fullFrom': last, 'toFrame': moment['toFrame']}


def backdrop(spec: dict, beat: dict, assets_dir) -> dict:
    """The one real picture under a beat's graphics (Krish, 2026-11-18: "making actual use of the full screen when it
    isn't my face"): a photo, a screenshot or a scene from the spec's assets, its staged bytes checked against the
    sha256 the spec declares. A generated scene may sit here, never as evidence: it names the tool and job that made it and its sha256."""
    aid = beat['backdrop'].removeprefix('asset:')
    asset = next((a for a in spec.get('assets', []) if a['id'] == aid), None)
    if asset is None:
        raise ValueError(f'beat {beat["id"]}: backdrop asset {aid} is not in the spec')
    if asset['kind'] not in ('photo', 'screenshot', 'illustration', 'broll', 'document'):
        raise ValueError(f'beat {beat["id"]}: a backdrop is a picture, not a {asset["kind"]}')
    if asset.get('origin') == 'generated':
        missing = [key for key in ('tool', 'job_id', 'sha256') if not asset.get(key)]
        if missing:
            raise ValueError(f'beat {beat["id"]}: generated backdrop {aid} names its {", ".join(missing)} before it is drawn')
    src = source(asset['path'], assets_dir)
    if not Path(src).is_file():
        raise ValueError(f'beat {beat["id"]}: backdrop {aid} is not staged at {asset["path"]}')
    if asset.get('sha256') and sha256_file(Path(src)) != asset['sha256']:
        raise ValueError(f'beat {beat["id"]}: backdrop {aid} does not match its declared sha256')
    return {'src': src}


def _params(params: dict, source) -> dict:
    """Copy device params, resolving media paths (src, rows[].logoSrc) against the assets folder."""
    def visit(value):
        if isinstance(value, list):
            return [visit(item) for item in value]
        if isinstance(value, dict):
            return {key: source(item) if key in ('src', 'logoSrc') and isinstance(item, str)
                    else visit(item) for key, item in value.items()}
        return value
    return visit(params)


def cutaway_props(beat: dict, index: int, rows: list[dict], start: int, end: int) -> dict:
    """A cutaway beat's lock-up on the cut's clock (props beat.cutaway; kit/cutaway.tsx): its span's words, each on its
    spoken frame, the key_w ones marked. Refused when it opens the cut or lasts outside the shot grammar's hold (2 to 3.5 s
    from 1 Dec 2026), so a cutaway always starts and ends on its phrase's own word timings; it eases in and back to his face."""
    from . import grammar  # noqa: PLC0415
    rule = grammar.table()['cutaway']
    if index == 0:
        raise ValueError(f'beat {beat["id"]}: a cutaway never opens the cut; the hook is his face')
    seconds = (end - start) / FPS
    if not rule['min_s'] - 1e-6 <= seconds <= rule['max_s'] + 1e-6:
        raise ValueError(f'beat {beat["id"]}: a cutaway holds {rule["min_s"]:g} to {rule["max_s"]:g} s on its phrase\'s words, '
                         f'not {seconds:.2f} s (words {beat["span"]["from_w"]}-{beat["span"]["to_w"]})')
    keys = set((beat.get('cutaway') or {}).get('key_w') or [])
    said = [row for row in rows if beat['span']['from_w'] <= row['w'] <= beat['span']['to_w']]
    if not said or len(said) > rule['max_lockup_words']:
        raise ValueError(f'beat {beat["id"]}: a cutaway\'s lock-up is 1 to {rule["max_lockup_words"]} of its own words')
    if not keys or not keys <= {row['w'] for row in said}:
        raise ValueError(f'beat {beat["id"]}: cutaway.key_w names words of the beat\'s own span')
    # It eases in and out (shot-grammar.json cutaway in_frames, out_frames; Krish, 1 Dec 2026: "not transitioning nicely
    # at all"), never more than a third of its own length each way.
    third = max(0, (end - start) // 3)
    return {'words': [{'text': row['text'], 'atFrame': row['atFrame'], 'key': row['w'] in keys} for row in said],
            'inFrames': min(int(rule.get('in_frames', 0)), third), 'outFrames': min(int(rule.get('out_frames', 0)), third)}


def _split_at(rows: list[dict], away: list[tuple[int, int]]) -> list[list[dict]]:
    """Rows split wherever a cutaway falls between two of them, so no caption page runs across one."""
    out: list[list[dict]] = []
    for row in rows:
        if out and not any(out[-1][-1]['atFrame'] < a <= row['atFrame'] for a, _b in away):
            out[-1].append(row)
        else:
            out.append([row])
    return out


def compile_cut(spec: dict, cut_id: str, words: list[dict], assets_dir: str | Path, *, report: dict | None = None,
                edl: dict | None = None, take_frame: dict | None = None, faces: dict | None = None,
                matte: dict | str | None = 'auto', matte_engine: str | None = None) -> dict:
    """Return EngineRenderProps without writing files or changing the spec.

    With an EDL from ve conform (already through its F09 lint), the source edits are applied: the words are the
    conformed clock and the picture is the conformed take, rendered from the same graph as the dialogue.
    take_frame is the take's frame as ve ingest measured it (velib.takes.cut_frame); a typed asset frame is the
    fallback, so an older spec still compiles."""
    from .retirement import problems
    retired = problems(spec)
    if retired:
        raise ValueError('; '.join(retired))
    pending_error = pending_devices_error(spec['format'])
    if pending_error:
        raise ValueError(pending_error)
    cut = spec['cuts'][cut_id]
    # These words already describe the dialogue master's final clock. Do not
    # silently apply source edits a second time, or retime only the picture.
    edit = cut.get('edit', {})
    if edl is not None:
        if edl.get('piece') != spec['piece_id'] or edl.get('cut') != cut_id:
            raise ValueError('the EDL is for a different piece or cut')
        if (edl.get('edit', {}).get('remove') != edit.get('remove', []) or edl.get('speed') != edit.get('speed', 1)
                or edl.get('edit', {}).get('speed_said') != edit.get('speed_said')):
            raise ValueError("the EDL's edit differs from the spec's approved edit: run ve conform again")
    elif edit.get('remove') or edit.get('speed', 1) != 1:
        raise ValueError('compile needs a cut-ready dialogue master; source edits must be conformed before compilation')
    assets_dir = Path(assets_dir).resolve()

    def resolve_source(path: str) -> str:
        return source(path, assets_dir)

    rows = []
    by_word = {}
    previous = -1
    for index, word in enumerate(words):
        key = word['w'] if isinstance(word['w'], int) and not isinstance(word['w'], bool) else index
        text = word.get('word', word.get('text', word['w'] if isinstance(word['w'], str) else ''))
        onset = float(word['onset_s'])
        frame = _frame(onset)
        if key in by_word or key < 0 or onset < previous or not isinstance(text, str) or not text.strip():
            raise ValueError('words need unique nonnegative indexes, ordered onsets and caption text')
        end_s = word.get('end_s')
        if (isinstance(end_s, bool) or not isinstance(end_s, (int, float))
                or not math.isfinite(end_s) or end_s < onset):
            raise ValueError(f'words need end_s finite and at least onset_s: word {key}')
        # A profane word shows masked wherever words go on screen (Ruling, Krish, 2026-12-01: "bleep profanity").
        from .profanity import mask as _mask  # noqa: PLC0415
        row = {'w': key, 'text': _mask(text), 'atFrame': frame, 'end_s': float(end_s)}
        rows.append(row)
        by_word[key] = row
        previous = onset
    if not rows:
        raise ValueError('words cannot be empty')

    def at(index: int) -> int:
        if index not in by_word:
            raise ValueError(f'no timing for word {index}')
        return by_word[index]['atFrame']

    beats = []
    events = []
    selected = cut['beats']
    device_verbs = load_json(ROOT / 'config' / 've' / 'devices.json')['devices']
    by_object = {obj['obj']: obj for obj in spec.get('objects', [])}
    duration = _frame(rows[-1]['end_s']) + 12
    for index, beat in enumerate(selected):
        plate_root = ROOT / 'assets' / 'plates' / spec['format']
        has_phone = any(by_object.get(name, {}).get('device') == 'hand_phone_stage'
                        for name in beat.get('uses', []))
        plate_source = beat.get('plate', {}).get('source', 'take')
        sidecar = plate_root / 'plates.json'
        plate_backed = has_phone and sidecar.is_file()
        if plate_source not in ('take', 'none'):
            asset = next((a for a in spec.get('assets', [])
                          if 'asset:' + a['id'] == plate_source), {})
            manifest = load_json(sidecar) if plate_backed else {}
            allowed_paths = {'plates/' + spec['format'] + '/' + name
                             for name in manifest.get('files', {})}
            if asset.get('path') not in allowed_paths:
                raise ValueError(f'beat {beat["id"]}: asset plates arrive in Phase 2')
        if has_phone and spec['format'] == 'hand-held-screen' and not plate_backed:
            raise ValueError(f'beat {beat["id"]}: missing plate sidecar {sidecar}')
        # The first beat owns the opening frames (pre-roll included), so a cut never opens on bare ink.
        start = 0 if index == 0 else at(beat['span']['from_w'])
        at(beat['span']['to_w'])
        end = at(selected[index + 1]['span']['from_w']) if index + 1 < len(selected) else duration
        if end <= start:
            raise ValueError(f'beat {beat["id"]} has no positive frame interval')
        cutaway = cutaway_props(beat, index, rows, start, end) if beat.get('shot') == 'cutaway' else None
        beats.append({'id': beat['id'], 'role': beat['role'], 'layout': beat['layout'],
                      **({'shot': beat['shot']} if beat.get('shot') else {}),
                      **({'cutaway': cutaway} if cutaway else {}),
                      # A why beat's rung and a landing beat's landing, as the spec names them (chrome/WhyStep.tsx,
                      # chrome/LandingCard.tsx; Ruling, Krish, 2026-11-24: the signature format is the 5 Whys).
                      **({'why': {k: beat['why'][k] for k in ('n', 'question', 'strength')}} if beat.get('why') else {}),
                      **({'landing': {k: beat['landing'][k] for k in ('shows', 'open_question')}} if beat.get('landing') else {}),
                      'fromFrame': start, 'toFrame': end, 'uses': list(beat.get('uses', [])),
                      **({'face': beat['face']} if 'face' in beat else {}),
                      'transitionOut': beat.get('transition_out', 'cut'), 'sectionBeat': index == 0,
                      **({'plate': {k: v for k, v in beat['plate'].items() if k in ('source', 'crop')}} if beat.get('plate') else {}),
                      **({'backdrop': backdrop(spec, beat, assets_dir)} if beat.get('backdrop') else {})})
        # The v2 spec reserves extensible metadata in style; beat-level keyFrame
        # is not yet in its strict schema. Always emit an explicit engine frame.
        fraction = spec.get('style', {}).get('keyFrames', {}).get(beat['id'], 0.8)
        if isinstance(fraction, bool) or not isinstance(fraction, (int, float)) or not 0 <= fraction < 1:
            raise ValueError(f'beat {beat["id"]}: keyFrames fraction must be in [0, 1)')
        beats[-1]['keyFrame'] = min(end - 1, start + round((end - start) * fraction))
        for event_index, event in enumerate(beat.get('events', [])):
            event_frame = at(event['at_w'])
            # The hook is the intro: an entrance on the cut's first word lands on frame 0, so the first frame is the
            # hook in the brand's dress, never a bare stage waiting for the first syllable (Krish, 2026-11-03: "We
            # fucking have standards for intro, background audio and outro"). Text typed on that word is typed by then
            # too (the renderer lands frame-0 entrances and typing whole, ve-thu-9).
            if index == 0 and event['verb'] in ('enter', 'type') and event['at_w'] == beat['span']['from_w']:
                event_frame = 0
            if not start <= event_frame < end:
                raise ValueError(f'event outside beat {beat["id"]}')
            compiled = {'id': f'{beat["id"]}-{event_index}', 'obj': event['obj'], 'verb': event['verb'],
                        'toState': event['to_state'], 'atFrame': event_frame}
            obj = by_object.get(event['obj'])
            if obj is None:
                raise ValueError(f'event {compiled["id"]}: object {event["obj"]} is missing')
            device = obj['device']
            if device not in device_verbs:
                raise ValueError(f'event {compiled["id"]}: object {event["obj"]}, device {device}, '
                                 f'verb {event["verb"]}: device missing from devices.json')
            if event['verb'] not in device_verbs[device]['verbs']:
                raise ValueError(f'event {compiled["id"]}: object {event["obj"]}, device {device} '
                                 f'does not draw verb {event["verb"]}')
            if event.get('sfx'):
                compiled['sfx'] = event['sfx']
            events.append(compiled)
    by_beat = {beat['id']: beat for beat in beats}
    datasets = {dataset['id']: dataset for dataset in spec.get('datasets', [])}
    objects = []
    used = {name for beat in selected for name in beat.get('uses', [])}
    generated = {ref: asset for asset in spec.get('assets', []) if asset.get('origin') == 'generated'
                 for ref in (asset['id'], 'asset:' + asset['id'], asset['path'])}

    def check_generated(node, device):
        if isinstance(node, dict):
            for value in node.values():
                check_generated(value, device)
        elif isinstance(node, list):
            for value in node:
                check_generated(value, device)
        elif isinstance(node, str) and node.replace('\\', '/').removeprefix('./') in generated:
            asset = generated[node.replace('\\', '/').removeprefix('./')]
            problem = generated_plate_problem(asset, device)
            if not problem and is_layer(asset, device):
                problem = layer_receipt_problem(asset, resolve_source(asset['path']))
            if problem:
                raise ValueError(f'generated asset {node}: {problem}')

    for obj in spec.get('objects', []):
        if obj['obj'] not in used:
            continue
        check_generated(obj.get('params', {}), obj.get('device', ''))
        persist = obj['persist']
        if persist['from_beat'] not in by_beat or persist['to_beat'] not in by_beat:
            raise ValueError(f'object {obj["obj"]} references a persist beat missing from cut {cut_id}')
        compiled = {key: obj[key] for key in ('obj', 'device', 'meaning')}
        compiled.update(fromFrame=by_beat[persist['from_beat']]['fromFrame'],
                        toFrame=by_beat[persist['to_beat']]['toFrame'],
                        variants=dict(spec['signature'].get('variants', {}).get(obj['device'], {})), params=_params(obj.get('params', {}), resolve_source))
        if compiled['toFrame'] <= compiled['fromFrame']:
            raise ValueError(f'object {obj["obj"]} has reversed persistence')
        if obj.get('dataset'):
            dataset = datasets[obj['dataset']]
            compiled['dataset'] = {'unit': dataset['unit'], 'denominator': dataset['denominator'],
                                   'producerLabel': dataset['producer_label'], 'rows': dataset['rows']}
        objects.append(compiled)

    studio = load_json(ROOT / 'config' / 'studio.json')
    theme_id = spec['theme']
    theme = next((entry for entry in studio['brand_themes'] if entry['theme_id'] == theme_id), None)
    if not theme or not theme.get('publication'):
        raise ValueError(f'unknown publication theme {theme_id!r}')
    if theme_id != studio['default_brand_theme']:
        raise ValueError(f'publication theme {theme_id!r} is retired for new compiles')
    publication = theme['publication']
    house = publication['house_style']
    tokens = house['tokens']
    channel = spec['brand']['series'].replace('.', '_')
    identity = house['channels'][channel]
    emphasis = set(cut['captions'].get('emphasis', []))
    # A picked caption style (style.captions; Krish, 2026-11-13: "the captions should be decoupled from the animation
    # styles") draws ve's phrase pages itself: one word a page would undo it (rack-focus racks focus along the phrase), so
    # the word build applies to the house caption only (18 Nov 2026, Wed 18, his rack-focus pick of 17 Nov).
    # With no style picked the caption is the look's own: the house caption, or under the News Bill (style.look, opt-in)
    # its quiet caption.
    look = spec_look(spec)
    picked_theme = (((spec.get('style') or {}).get('captions') or {}).get('theme')
                    or spec['brand'].get('caption_theme')
                    or (LOOK_CAPTION.get(look, 'house-v5') if spec['brand'].get('captions') != 'word' else None))
    look_caption(spec)
    word_mode = spec['brand'].get('captions') == 'word' and not picked_theme
    moment = title_moment_props(spec, cut_id, rows, duration)
    # The captions step aside for the title's words, so they appear once (docs/ve/INGREDIENTS.md, the episode title moment).
    # They stay away while the title holds too, so no lone caption word sits under it (Tue 17, 18 Nov: "find" under
    # the held title); the title flows back into the caption line as the next caption starts.
    # A cutaway's words are its lock-up (kit/cutaway.tsx), so the captions leave them out too, and no page runs across one.
    away = [(b['fromFrame'], b['toFrame']) for b in beats if b.get('shot') == 'cutaway']
    spoken = [row for row in rows if not (moment and (moment['span'][0] <= row['w'] <= moment['span'][1]
                                                      or moment['fromFrame'] <= row['atFrame'] < moment['toFrame']))
              and not any(a <= row['atFrame'] < b for a, b in away)]
    max_words = CAPTION_MAX_WORDS.get(picked_theme, 5)
    groups = [[row] for row in spoken] if word_mode else \
        [g for zone in _zone_runs(spoken, beats) for part in _split_at(zone, away)
         for g in ([part] if len(part) == 1 and away else
                   _caption_groups(part, cut['aspect'], emphasis, picked_theme in FITS_LONE_WORD_THEMES, max_words,
                                   CAPTION_LONG_PAGE.get(picked_theme)))]
    captions = []
    for index, group in enumerate(groups):
        hits = [i for i, word in enumerate(group) if word['w'] in emphasis]
        if len(hits) > 1:
            raise ValueError('a caption page can swipe only one emphasized word')
        captions.append({'fromFrame': group[0]['atFrame'],
                         'toFrame': groups[index + 1][0]['atFrame'] if index + 1 < len(groups) else duration,
                         'words': [{'text': word['text'], 'atFrame': word['atFrame']} for word in group],
                         'swipeIndex': hits[0] if hits else None})
    if moment:
        # The page before the title gives way to it as he starts the line; the title flows back into the next page.
        for page in captions:
            if page['fromFrame'] < moment['fromFrame'] < page['toFrame']:
                page['toFrame'] = moment['fromFrame']
    for a, _b in away:
        # The page before a cutaway leaves on its hard cut in; the next page starts on his first word after it.
        for page in captions:
            if page['fromFrame'] < a < page['toFrame']:
                page['toFrame'] = a
    assets = {asset['id']: asset for asset in spec.get('assets', [])}
    if edl is not None:
        take = resolve_source(edl['conformed']['picture'])
    else:
        take = resolve_source(assets[cut['take']]['path'] if cut['take'] in assets else cut['take'])
    # An off day (published on a day that is not its series' day) has its own look: the house mint, never the series
    # colour or its promise (Krish, 2026-11-04: "Yes, give off days their own music and look - Rotate.").
    off = _series_day(identity['day'], spec.get('publish_day')) != identity['day']
    # Which voice the cut is read from: his own, or his approved clone on an off-day voiceover short. The props below
    # are the same either way, since a voiceover master lays no picture of the take.
    clone = clone_voice_master(spec, cut_id, off=off, edl=edl, assets_dir=assets_dir)
    opening = {}
    # Nothing goes before the hook (Ruling, Krish, 2026-11-12): no sting, and no episode card in its place (the
    # brand.opening_exception of 9 Nov, which ve lint now refuses).
    if (spec.get('brand') or {}).get('opening_exception'):
        raise ValueError(f'brand.opening_exception puts an episode card before the hook: nothing goes before the hook (Ruling, '
                         f'Krish, 2026-11-12: "{NOTHING_BEFORE_HOOK}"); remove it from the spec')
    sting = sting_props(cut, channel, off, opening)
    props = {
        **({'renderTheme': theme_id} if theme_id == 'makeyourmindup-v5' else {}),
        'pieceId': spec['piece_id'], 'cutId': cut_id, 'format': spec['format'], 'aspect': cut['aspect'],
        'fps': FPS, 'durationFrames': duration,
        # A style may bring its own colours (style.palette, config/ve/style-palettes.json; Ruling, Krish,
        # 2026-11-16): the cut is drawn in them, and his brand marks keep the house's (brandTokens).
        'tokens': _render_tokens(palettes.tokens_for(spec, tokens),
                                 look_channel(look, spec['brand']['series'], channel_token(tokens, publication, channel, off), off)),
        **({'brandTokens': _render_tokens(tokens, look_channel(look, spec['brand']['series'], channel_token(tokens, publication, channel, off), off))}
           if (spec.get('style') or {}).get('palette') else {}),
        # An off-day piece wears the house dress of a series but never another day's name (Krish, 2026-11-03, of
        # Thursday's under.the.hood tag: "The branding is wrong").
        'series': {'label': spec['brand']['series'] if _series_day(identity['day'], spec.get('publish_day')) == identity['day']
                   else 'off.day', 'day': _series_day(identity['day'], spec.get('publish_day')),
                   'promise': house['copy']['site'] if off else identity['promise'], 'site': house['copy']['site']},
        'brand': {key: {'src': (source(publication[key]['source_path'], ROOT) if theme['theme_id'] == 'makeyourmindup-v5' else resolve_source(publication[key]['source_path'])), 'pixelWidth': publication[key]['pixel_width'],
                        'pixelHeight': publication[key]['pixel_height']} for key in ('mark', 'logo', 'stacked')},
        # The logo only on the title frame and the close (Ruling, Krish, 2026-11-17; config/brand-palette.json logo_rule):
        # from its date the body carries no mark tile and no header logo. Absent for older pieces, so their props hold.
        # Always said, never left to a default: false from the palette's logo rule (Mon 16 Nov), true only for a piece dated before
        # it. The renderer also draws no body logo unless bodyLogo is true, so a spec that bypasses compile cannot draw one.
        'bodyLogo': _body_logo(spec, cut['aspect'], off),
        # From 27 Nov no series pill on any beat and no V4 on the why-ladder title card: S3h on the outro is the cut's one
        # wordmark (Ruling, Krish, 2026-11-27: "agree"; marks_rule). Absent for older cuts, so their props hold (F33).
        **({'seriesPill': False, 'titleCardMark': False} if bare_body(spec) else {}),
        'segments': [] if spec['audio']['master'] == 'vo' else [
            {'src': take, 'trimBeforeFrames': 0, 'fromFrame': 0, 'durationFrames': duration}],
        'audio': {'stem': {'src': resolve_source(f'audio.{cut_id}.wav'), 'trimBeforeFrames': 0}, 'sfx': []},
        'captions': captions, 'captionStyle': 'word' if word_mode else 'house',
        **({'captionTheme': picked_theme} if picked_theme else {}),
        **caption_props(spec),
        # The look, carried only when it is not v5, so every v5 cut's props are byte for byte what they were (F33).
        **({'look': look} if look != 'v5' else {}),
        **({'title': spec['brand']['title']} if spec['brand'].get('title') else {}),
        # The title is one full-frame lockup with the wordmark inside it (Ruling, Krish, 2026-11-19); 'lockup' tells ve qc
        # the cut was rendered after the lockup replaced the panel card and the separate wordmark.
        # From 26 Nov the lockup carries no wordmark: the stacked V10 is retired (S3h replaced it) and S3h on the v5 outro
        # is the cut's one wordmark (Krish, 2026-11-25, ONE-MARK.md); a cut dated before keeps its lockup as signed (F33).
        **({'titleMoment': {**{k: moment[k] for k in ('fromFrame', 'toFrame', 'release', 'words')}, 'card': True, 'lockup': True,
                            **({'wordmark': False} if title_without_wordmark(spec) else {}),
                            **grammar_title(cut, moment, cut_layout_mode(spec, cut_id, take_frame))}}
           if moment else {}),
        'beats': beats, 'objects': objects, 'events': events,
    }
    if sting:
        # After the hook, never in front of it (config/brand-palette.json long_cut sting after_hook): every frame in the
        # props stays on the cut's own clock, and the render plays the sting from this one (VeCut.tsx).
        sting = dict(sting, atFrame=hook_end(props))
        if 'sting' in opening:
            opening['sting']['at_frame'] = sting['atFrame']
    sfx, missing = [], []
    kit_path = ROOT / 'config' / 've' / 'sfx-kits' / f"{spec['audio']['sfx_kit']}.json"
    kit = load_json(kit_path) if kit_path.is_file() else {}
    for event in events:
        if not event.get('sfx'):
            continue
        sound = kit.get(event['sfx'])
        if sound is None:
            missing.append(event['id'])
            continue
        gain = sound['gain_db']
        if isinstance(gain, bool) or not isinstance(gain, (int, float)) or not math.isfinite(gain) or gain > 0:
            raise ValueError(f'invalid sfx gain for {event["id"]}')
        # The approved sound itself, staged into the cut's assets from MINDMAKE_MUSIC_ROOT (the brand kit's Music
        # folder) and checked by its sha256; a sound missing on this machine stops the compile, never drops out.
        from .sfx import ensure_staged  # noqa: PLC0415
        sfx.append({'src': resolve_source(ensure_staged(event['sfx'], sound['path'], assets_dir)), 'atFrame': event['atFrame'],
                    'gainDb': gain})
    props['audio']['sfx'] = sfx
    if report is not None:
        report.update(lint='clean', sfx_missing=missing, opening='sting' if sting else 'hook', **opening)
        if clone:
            report['voice'] = clone
        if edl is not None:
            report['edl'] = {'cut': cut_id, 'joins_s': [join['at_s'] for join in edl.get('joins', [])],
                             'duration_frames': edl.get('duration_frames'),
                             'picture_short_frames': max(0, duration - int(edl.get('duration_frames') or 0))}
    # Every whole cut closes on the ending band (one calm close, held long enough to read: config/ve/formats
    # intro_outro; Krish, 2026-11-03: "We fucking have standards for intro, background audio and outro").
    if not cut.get('excerpt', False) and spec['format'] == 'why-ladder-v5':
        close_ids = {obj['obj'] for obj in spec['objects'] if obj['device'] == 'v5_close'}
        if not close_ids.intersection(cut['beats'][-1]['uses']):
            raise ValueError('a whole v5 ladder must finish on its close card')
    if not cut.get('excerpt', False) and spec['format'] != 'why-ladder-v5':
        props['ending'] = (
            # From 26 Nov, the v5 outro card, the Library's (Ruling, Krish, 2026-11-26: "1 agreed"; V5Outro.tsx): its own
            # words and S3h, no tagline, no days row, no series name (Krish, 2026-11-26: "the sub brands do not need to
            # feature"). A cut dated before keeps the statement card it was signed with (F33).
            {'fromFrame': duration, 'url': props['series']['site'], 'days': [], 'look': V5_OUTRO_LOOK}
            if str(spec.get('publish_day') or '')[:10] >= V5_CLOSE['from'] else
            {'fromFrame': duration, 'url': props['series']['site'], 'tagline': ENDING_TAGLINE, 'cta': ENDING_CTA,
             'days': [{'day': house['channels'][c]['day'], 'colour': publication['channel_colors'][c]}
                      for c in house['channels'] if c in publication['channel_colors']] if not off else []})
        if spec.get('style', {}).get('ending_ticker') is False:
            props['ending']['ticker'] = False  # no scrolling promise strip (Krish: no marquee)
        # The v5 outro card (Ruling, Krish, 2026-11-26: "1 agreed"; V5Outro.tsx): 60 frames tall, 180 wide. Only a series
        # cut dated 23 to 25 Nov keeps the retired sting close it was signed with (F33); without its clip here the props
        # close on the plain card and ve render refuses them.
        close_sting, close_why = close_sting_props(spec, cut, channel, off)
        if close_sting:
            props['ending']['sting'] = close_sting
        if report is not None:
            report['close'] = ('sting' if close_sting else
                               ('v5_outro' if not close_why else f'v5_outro, sting missing: {close_why}'))
        props['durationFrames'] += ENDING_FRAMES_BY_ASPECT.get(cut['aspect'], ENDING_FRAMES)
        # The ending band is drawn by BrandFrame, which FormatMaster mounts only for an active beat, so the last
        # beat (and what persists to it) runs through the ending. Captions stop at its start.
        end_frame = props['durationFrames']
        props['beats'][-1]['toFrame'] = end_frame
        for compiled in props['objects']:
            if compiled['toFrame'] == duration:
                compiled['toFrame'] = end_frame
    if sting:
        # Never: sting_props gives no cut one (Ruling, Krish, 2026-11-12), and sting_problems refuses props that carry one.
        props['sting'] = sting
    motion = motion_props(spec)
    if motion is not None:
        props['motion'] = motion
    ingredients = ingredient_props(spec)
    if ingredients is not None:
        props['ingredients'] = ingredients
    if 'sound' in (spec.get('style') or {}):
        props['audio']['sfx'] = sound_props(spec, props, assets_dir)
    finish = finish_props(spec)
    if finish:
        props['finish'] = finish
    if ((spec.get('style') or {}).get('layout') or {}).get('one_typeface'):
        if props.get('look') == 'news-bill':
            raise ValueError('style.layout.one_typeface sets every role in one family, Outfit, but style.look news-bill sets '
                             'Anton headlines over Epunda Slab text: drop one of the two')
        props['oneFace'] = one_typeface(props.get('captionTheme'))
    if props.get('look') == 'news-bill':
        said = landing_said(beats, words)
        if said and report is not None:
            report['landing_compare'] = said
    layout = cut_layout_mode(spec, cut_id, take_frame)
    if layout and layout != 'house':
        if layout not in LAYOUTS:
            raise ValueError(f"style.layout.mode {layout} is not one of {', '.join(LAYOUTS)}")
        if layout == 'tray' and props.get('captionPlacement') != 'upper':
            raise ValueError('style.layout.mode tray leaves his face clear, so the captions go in the upper strip: '
                             'set style.captions.placement upper')
        if layout == 'anchor' and spec['cuts'][cut_id]['aspect'] != '9:16':
            raise ValueError('style.layout anchor is 9:16 only until a good wide face-as-frame cut is measured '
                             '(docs/ve/INGREDIENTS.md, "Shot grammar")')
        props['layout'] = {'mode': layout, **canvas_layout(spec, cut_id, layout, take_frame)}
        framed = cut_framing(spec, cut_id, layout, faces, take_frame)
        if framed:
            props['layout']['framing'] = framed
            if report is not None:
                report['framing'] = framed
            # On a close cut every band below his hair crosses his face, so a band caption goes to the upper band, and on a
            # close anchor (full frame since 1 Dec 2026, no band) under his chin (a depth caption sets its own lines).
            from . import depth_captions as _depth_captions, keepout as _keepout  # noqa: PLC0415
            to = _keepout.close_caption_placement(layout)
            if framed == 'close' and not _depth_captions.is_depth(props.get('captionTheme')) \
                    and props.get('captionPlacement') != to:
                if report is not None:
                    report['caption_placement_moved'] = {'from': props.get('captionPlacement') or 'lower', 'to': to}
                props['captionPlacement'] = to
        # A cut whose every beat carries its shot type is drawn by the shot grammar (Ruling, Krish, 2026-11-20: one staging
        # per cut): its graphics-only beats stay in the staging's panel with his face on screen, except an anchor cut's plates.
        if cut['beats'] and all(b.get('shot') for b in cut['beats']):
            props['layout']['grammar'] = True
    if spec.get('character') and cut_id in spec['character'].get('cuts', []):
        from .character_track import compile_track
        props['character'] = compile_track(spec, cut_id, rows, props, assets_dir)
    # Depth (shot grammar step 5): the subject matte of his take (`ve matte`, cached by the take's sha256), the type set
    # behind him, the title behind his head on an anchor cut, and the body keep-out (velib/depth.py). 'auto' reads the
    # cache for the take's bytes; a cut that wants type behind him with no matte is refused there.
    from . import depth as depth_mod  # noqa: PLC0415
    record = matte
    if matte == 'auto':
        record = auto_matte(props, matte_engine)
    depth_problems = depth_mod.apply(props, spec, cut_id, rows, record, assets_dir, take_frame)
    if report is not None and (record or depth_problems):
        report['depth'] = {'matte': (record or {}).get('subject_sha256'), 'items': len(props.get('depth') or []),
                           'title_behind': bool((props.get('titleMoment') or {}).get('behind'))}
    if depth_problems:
        raise ValueError('; '.join(depth_problems))
    # Canvas (his third reference, 29 Nov 2026) cuts him out over a designed ground, so it needs the subject matte and the
    # face track that keeps the devices and the captions off his face; the echo grid is drawn from his own frames.
    if layout == 'canvas':
        if not props.get('matte'):
            raise ValueError('style.layout canvas cuts him out of his wall over a designed ground, which needs the subject matte '
                             'of his take: run `ve matte` (nothing is generated or spent)')
        if not faces:
            raise ValueError('style.layout canvas needs the face track of his take, so nothing is drawn over his face: run '
                             '`ve faces`')
        ground = props['layout'].get('ground') or {}
        if ground.get('kind') == 'echo-grid':
            ground['tiles'] = echo_tiles(record, ((props.get('segments') or [{}])[0]).get('src'), assets_dir)
    # A close anchor (kit/staging.ts closeGeometry) is lowered off the top of the frame and its wall fades into the ink there,
    # with his matted subject drawn whole over it, so his hair never fades: it needs the matte.
    if layout == 'anchor' and (props.get('layout') or {}).get('framing') == 'close' and not props.get('matte'):
        raise ValueError('style.layout anchor on a close take lowers his take and fades his wall at the top, drawing him whole '
                         'over it through the subject matte of his take: run `ve matte`, or force style.layout.framing wide')
    # Depth captions cross his head (Krish's references, 29 Nov 2026): anchor and canvas only, and only with the matte.
    from . import depth_captions  # noqa: PLC0415
    deep = depth_captions.is_depth(props.get('captionTheme'))
    if deep:
        allowed = depth_captions.settings()['stagings']
        if layout not in allowed:
            raise ValueError(f"caption theme {props['captionTheme']} sets type behind his head, which needs a staging that shows "
                             f"his head whole over his wall or a ground ({', '.join(allowed)}), not {layout or 'the house staging'}")
        if not props.get('matte'):
            raise ValueError(f"caption theme {props['captionTheme']} sets a line behind his head through the subject matte of his "
                             'take: run `ve matte` (nothing is generated or spent)')
    # Impact zoom (Krish, 2026-11-26: "Zoom for impact ... classy and subtle rather than too aggressive"): a small push
    # onto his face on the cut's most impactful words, on the take layer only, planned and measured by velib/impact.py
    # from config/ve/impact-zoom.json. Planned before the keep-out, so the keep-out grows with the pushed face.
    from . import impact as impact_mod  # noqa: PLC0415
    planned = None if impact_banned(props) else impact_mod.plan(spec, cut_id, rows, words, props, edl=edl, faces=faces,
                                                                 take_frame=take_frame, fps=FPS, report=report)
    if planned:
        props['impact'] = planned
        impact_problems = impact_mod.problems(props)
        if impact_problems:
            raise ValueError('; '.join(impact_problems))
    # Nothing is drawn over his face (Krish, 2026-11-19: "the card generates over my face"): the face keep-out per beat from
    # the take's face track (faces: take -> its boxes, velib/keepout.py), and a refusal of anything compile places on it.
    from . import keepout  # noqa: PLC0415
    if deep:
        keeps = keepout.beat_keeps(props, spec, cut_id, edl=edl, tracks=faces, take_frame=take_frame)
        caption_problems = depth_captions.apply(props, record, keeps, take_frame)
        if caption_problems:
            raise ValueError('; '.join(caption_problems))
    face_problems, face_report = keepout.apply(props, spec, cut_id, edl=edl, tracks=faces, take_frame=take_frame,
                                               record=record if props.get('matte') else None)
    if report is not None:
        report['face_keepout'] = face_report
    if face_problems:
        raise ValueError('; '.join(face_problems))
    # The colour each caption is read in follows the ground under it (velib/caption_tone.py): measured from his take's own
    # pixels behind each page's box, for the themes that set their colour so and every depth caption role.
    from . import caption_tone  # noqa: PLC0415
    toned = caption_tone.apply(props)
    if report is not None and toned:
        report['caption_tone'] = toned
    return props


def caption_families(theme: str | None) -> list[str]:
    """The type families a caption theme sets (config/caption-themes.json _families; house-v5 when none is picked)."""
    families = load_json(ROOT / 'config' / 'caption-themes.json').get('_families') or {}
    name = theme or 'house-v5'
    if name not in families:
        raise ValueError(f'config/caption-themes.json _families names no families for the caption theme {name}')
    return list(families[name])


def one_typeface(theme: str | None) -> bool:
    """style.layout.one_typeface (30 Nov 2026, Krish of depth-chip: "too many different things to look at ... lots of
    different font styles"): every house role is set in the caption face (props.oneFace), and a caption theme designed on
    more than one family is refused rather than flattened into one."""
    families = caption_families(theme)
    if len(families) > 1:
        raise ValueError(f'style.layout.one_typeface sets one family a frame, but the caption theme {theme} is designed on '
                         f'{", ".join(families)}: pick a one-family theme (outfit-quiet, depth-split)')
    if families != ['outfit'] and 'epunda' in families:
        # One face is Outfit on every role; a caption set in the News Bill's own face would put a second family on the frame.
        raise ValueError(f'style.layout.one_typeface sets every role in Outfit, but the caption theme {theme} is set in '
                         'Epunda Slab, the News Bill look\'s text face: pick a theme in Outfit (outfit-quiet, depth-split)')
    return True


def landing_said(beats: list, words: list) -> list[str]:
    """Under the News Bill the landing is the largest type in the cut, so a figure on it is one he says in the cut, in every
    part: the number, its multiplier, its currency or percent sign, and what it counts. "Sixty trillion" and "60 trillion" are
    one figure (scripts/covers/bill_numbers.py reads both). One he never says is refused, and so is a letter its face does not
    hold. Returns the lines a person compares, or nothing when the landing states no figure."""
    covers = str(ROOT / 'scripts' / 'covers')
    if covers not in sys.path:
        sys.path.insert(0, covers)
    import bill_letters  # noqa: PLC0415
    import bill_numbers  # noqa: PLC0415
    import bill_truth  # noqa: PLC0415
    said = ' '.join(str(word.get('w') or word.get('word') or word.get('text') or '') for word in words)
    plain = lambda text: ' '.join(re.sub(r"[^\w$\u00a3\u20ac%.' ]+", ' ', text.lower()).split())
    heard, out = bill_truth.amounts(said, ends=True), []

    def around(h):
        """(the amount, the words he says round it): a "not" somewhere else in the cut says nothing about this one."""
        start = max(said.rfind(mark, 0, h.at) + 1 for mark in '.?!') if any(mark in said[:h.at] for mark in '.?!') else 0
        start = max(start, said.find(' ', max(0, h.at - 90)) + 1 if h.at > 90 else 0)
        stop = re.search(r'[.?!](?:\s|$)', said[h.end:])
        return dataclasses.replace(h, at=h.at - start, end=h.end - start), said[start:h.end + min(stop.start() if stop else 90, 90)]
    for beat in beats:
        for key, face in (('shows', 'Epunda Slab'), ('open_question', 'Anton')):
            text = str((beat.get('landing') or {}).get(key) or '')
            lacks = bill_letters.refusal(text, f'landing.{key}', face)
            if lacks:
                raise ValueError(lacks)
            figures = [q for q in bill_truth.amounts(text) if q.kind != 'name']
            strange, soft, like, his = [], [], [], []
            for q in figures:
                match, turned = None, ''
                if q.kind in ('worded', 'unread') and f' {plain(q.said)} ' in f' {plain(said)} ':
                    match = q
                elif q.kind != 'unread':
                    # "One in fourteen" as he says it and "1 in 14" on the card are one amount, and so are "tripled" and "3x".
                    alike = [h for h in heard if h.kind not in ('unread', 'name') and bill_numbers.same(q, h)]
                    ways = [bill_truth.turned_round(q, text, *around(h)) for h in alike]
                    match = next((h for h, way in zip(alike, ways) if not way), None)
                    turned = next((way for way in ways if way), '') if match is None else ''
                if turned:
                    raise ValueError(f'landing.{key} {turned.replace("the source says", "he says")}, in this cut: "{text}". Say it as he does')
                way = bill_truth.way_unsaid(q, text, [said]) if match is not None else None
                if way:
                    raise ValueError(f'landing.{key} says {q.said} is {way}, and he never says so of it in this cut: "{text}". Say it as he does')
                if match is None:
                    bare = q.kind == 'figure' and any(h.kind == 'figure' and bill_numbers.same_amount(q, h) for h in heard)
                    close = bill_truth.nearest(q, [said])[0]
                    like += [bill_truth.told(close)] if close is not None else []
                    strange.append(bill_truth.told(q) + (f' (he says {q.said}, and not beside {q.counts}: write the number alone)' if bare and q.counts else ''))
                    continue
                if match is not q:
                    his.append(f'"{around(match)[1].strip()}"')
                if match is not q and bill_numbers.softened(q, match):
                    soft.append(f'he says "{bill_numbers.softened(q, match)}" of {q.full or q.said}, and the landing leaves that out')
            if strange:
                near = f'. What he says is {" and ".join(dict.fromkeys(like))}' if like else ''
                raise ValueError(f'landing.{key} says {" and ".join(dict.fromkeys(strange))}, which he never says in this cut: "{text}"{near}. '
                                 'A figure on the landing is one the cut has already said, in the same unit')
            if figures:
                out.append(f'compare landing.{key} with what he says: "{text}"' + (f', where he says {" and ".join(dict.fromkeys(his))}' if his else ''))
                out += soft
    return out


def look_channel(look: str, series: str, channel_colour: str, off: bool) -> str:
    """props.tokens.channel under a look. v5 retired the day colours, so its channel colour is cream on a series day
    (channel_token). The News Bill pictures Krish approved on 25 Dec 2026 set the caption block and the landing band in
    the series colour, so under that look, and only there, a series day's channel colour is the series' own: the same
    table the look's covers and carousels read (scripts/covers/cover_facts.py SERIES), never a second copy. An off
    day keeps the house mint either way."""
    if look != 'news-bill' or off:
        return channel_colour
    covers = str(ROOT / 'scripts' / 'covers')
    if covers not in sys.path:
        sys.path.insert(0, covers)
    import cover_facts  # noqa: PLC0415
    if series not in cover_facts.SERIES:
        raise ValueError(f'style.look news-bill: no series colour for {series} (scripts/covers/cover_facts.py SERIES)')
    return cover_facts.SERIES[series]


# The caption a look draws when a spec picks none (config/look.json; the News Bill is opt-in, style.look).
LOOK_CAPTION = {'v5': 'house-v5', 'news-bill': 'news-bill-quiet'}


def spec_look(spec: dict) -> str:
    """The look a spec asks for: style.look, checked against config/look.json by the one resolver (scripts/look.py).
    Absent, it is v5: a spec written before looks existed was signed as v5, and while the News Bill is opt-in a cut
    takes it only when its own spec says so. (What an unsigned spec with no look gets after a switch of the default is
    that change's own decision, not made here.)"""
    value = (spec.get('style') or {}).get('look')
    if value is None:
        return 'v5'
    scripts = str(ROOT / 'scripts')
    if scripts not in sys.path:
        sys.path.insert(0, scripts)
    import look as looks  # noqa: PLC0415
    try:
        return looks.canonical(value)
    except looks.LookError as exc:
        raise ValueError(f'style.look: {exc}') from exc


# A caption that belongs to one look and is drawn in no other: the News Bill's block in Epunda Slab beside v5's cards and
# faces would be the new look leaking into a cut that never asked for it. Every other style is his pick in any look.
CAPTION_LOOK = {'news-bill-quiet': 'news-bill'}


def look_caption(spec: dict) -> None:
    """Refuses a caption style that belongs to a look the spec does not ask for. Read by compile and by ve lint."""
    theme = ((spec.get('style') or {}).get('captions') or {}).get('theme') or (spec.get('brand') or {}).get('caption_theme')
    needs = CAPTION_LOOK.get(theme)
    if needs and spec_look(spec) != needs:
        raise ValueError(f'style.captions.theme: {theme} is the {needs} look\'s own caption and this cut is {spec_look(spec)}: '
                         f'set style.look to {needs}, or pick another caption style')


# The ingredients chosen per piece apart from the motion style (docs/ve/INGREDIENTS.md; Krish, 2026-11-13: "the
# captions should be decoupled from the animation styles"). Names as the renderer's captions/names.ts and
# kit/ingredients.ts; engine.test.ts holds the two lists in step.
CAPTION_PLACEMENTS = ('lower', 'centre', 'upper', 'seam', 'chin')
ENERGIES = ('calm', 'medium', 'high')
TRANSITIONS = ('cut', 'whip', 'push', 'zoom-through', 'flash', 'punch', 'crossfade')
CAMERAS = ('none', 'drift', 'phased', 'punch')
# The handovers whose exit can lead their entrance (style.transitions.lead, 15 Nov 2026): the ones that travel.
LEAD_TRANSITIONS = ('whip', 'push', 'zoom-through', 'punch')
LAYOUTS = ('house', 'fill', 'stack', 'band', 'stage', 'tray', 'pillar', 'anchor', 'canvas')
# The canvas staging's grounds (kit/canvasGround.tsx) and the type wall's longest word.
CANVAS_GROUNDS = ('type-wall', 'echo-grid')
GROUND_WORD_MAX = 12
WIDE_ASPECTS = ('16:9',)


FINISH_KEYS = ('lift', 'vignette', 'glow')


def finish_props(spec: dict) -> dict | None:
    """props.finish from style.finish (treatments/Finish.tsx; treatments.json finish-classy): his take a touch brighter and
    less saturated, a soft vignette and a cream glow on hero type, each on its own flag. No blur and no rim light."""
    finish = (spec.get('style') or {}).get('finish')
    if finish is None:
        return None
    if not isinstance(finish, dict) or set(finish) - set(FINISH_KEYS) or not all(isinstance(v, bool) for v in finish.values()):
        raise ValueError(f"style.finish takes only {', '.join(FINISH_KEYS)}, each true or false")
    on = {k: True for k in FINISH_KEYS if finish.get(k)}
    return on or None


def cut_layout_mode(spec: dict, cut_id: str, take_frame: dict | None = None) -> str | None:
    """The staging a cut is drawn with: its own style.layout.cuts entry, else style.layout.mode, else the default (one
    staging per cut, picked at the lock with the recipe; Ruling, Krish, 2026-11-20). One rule, read by compile and lint."""
    layout = (spec.get('style') or {}).get('layout') or {}
    return (layout.get('cuts') or {}).get(cut_id) or layout.get('mode') or default_layout(spec, cut_id, take_frame)


def default_layout(spec: dict, cut_id: str, take_frame: dict | None = None) -> str | None:
    """The staging when the spec names none: pillar for a wide cut over a vertical take (kit/staging.ts draws the take
    whole at full height), so a vertical long take never lands on 16:9 layouts that cut off his head (Wed 18 and Fri 20
    Nov 2026; Krish, 19 Nov: "Pillar: whole take on the right"). The frame is the one ve ingest measured; when none is
    given, takes.cut_frame reads an older spec's typed asset frame (one rule, one place). None otherwise: the house staging."""
    cut = (spec.get('cuts') or {}).get(cut_id) or {}
    if cut.get('aspect') not in WIDE_ASPECTS:
        return None
    frame = take_frame if take_frame is not None else takes.cut_frame(spec, cut_id, None)[1]
    if isinstance(frame, dict) and frame.get('width') and frame.get('height') and frame['height'] > frame['width']:
        return 'pillar'
    return None


FRAMINGS = ('wide', 'close')
FRAMED_STAGINGS = ('canvas', 'stage', 'anchor')


def cut_framing(spec: dict, cut_id: str, layout: str, faces: dict | None, take_frame: dict | None = None) -> str | None:
    """props.layout.framing for a 9:16 canvas, stage or anchor cut: the spec's style.layout.framing when it names one, else
    measured from his face track (velib/keepout.py framing: close when his face is over close_face_share of the take's
    height). None for any other staging or aspect, and with no face track and no override (the stagings as they were)."""
    from . import keepout  # noqa: PLC0415
    forced = ((spec.get('style') or {}).get('layout') or {}).get('framing')
    if forced is not None and forced not in FRAMINGS:
        raise ValueError(f"style.layout.framing {forced} is not one of {', '.join(FRAMINGS)}")
    if layout not in FRAMED_STAGINGS or spec['cuts'][cut_id].get('aspect') != '9:16':
        return None
    if forced:
        return forced
    return keepout.framing(faces, take_frame) if faces else None


def canvas_layout(spec: dict, cut_id: str, layout: str, take_frame: dict | None = None) -> dict:
    """props.layout's ground and tallTake for a canvas cut: the ground the spec names (style.layout.ground, a type wall
    when it names none), and whether a 16:9 cut is over a vertical take (kit/staging.ts draws it in the middle with a
    flank either side). Any other staging takes no ground."""
    ground = ((spec.get('style') or {}).get('layout') or {}).get('ground')
    if layout != 'canvas':
        if ground and ((spec.get('style') or {}).get('layout') or {}).get('mode') == layout:
            raise ValueError(f'style.layout.ground is the canvas staging\'s designed ground; {layout} draws none')
        return {}
    ground = dict(ground or {'kind': 'type-wall'})
    if ground.get('kind') not in CANVAS_GROUNDS:
        raise ValueError(f"style.layout.ground.kind {ground.get('kind')} is not one of {', '.join(CANVAS_GROUNDS)}")
    if ground.get('word') is not None:
        word = str(ground['word']).strip().upper()
        if not word or len(word) > GROUND_WORD_MAX:
            raise ValueError(f'style.layout.ground.word "{ground["word"]}" is set in Anton across the frame: one to '
                             f'{GROUND_WORD_MAX} characters')
        ground['word'] = word
    out = {'ground': ground}
    if spec['cuts'][cut_id]['aspect'] in WIDE_ASPECTS:
        frame = take_frame if take_frame is not None else takes.cut_frame(spec, cut_id, None)[1]
        out['tallTake'] = bool(isinstance(frame, dict) and frame.get('width') and frame.get('height')
                               and frame['height'] > frame['width'])
    return out


def auto_matte(props: dict, engine: str | None) -> dict | None:
    """The cached matte of a one-segment cut's take, from the engine the cut's `ve matte` note names (ve compile passes it),
    so compile reads the same matte ve lint checked; with no note, the cache's own order."""
    if not props.get('segments') or len(props['segments']) != 1:
        return None
    from . import matte as matte_mod  # noqa: PLC0415
    return matte_mod.cached(props['segments'][0]['src'], engine=engine)


def echo_tiles(record: dict | None, take_src: str | None, assets_dir) -> list[str]:
    """The echo grid's tiles, staged beside the take in the assets folder: the matte's own (`ve matte --echo`), else made
    now from the take and its matte (matte.echo_tiles). Refused when neither can be had."""
    from . import matte as matte_mod  # noqa: PLC0415
    tiles = list((record or {}).get('echo_tiles') or [])
    if not tiles and take_src and record and record.get('dir') and hasattr(matte_mod, 'echo_tiles'):
        folder = Path(record['dir'])
        try:
            made = matte_mod.echo_tiles(take_src, folder / 'echo', matte_media=folder / 'matte.mp4')
            tiles = list(made.get('paths') or [])
        except (OSError, ValueError, RuntimeError, subprocess.CalledProcessError) as error:
            raise ValueError(f'style.layout.ground echo-grid needs the echo tiles of his take, which could not be made '
                             f'({error}); run `ve matte --echo`') from error
    if not tiles or not take_src:
        raise ValueError('style.layout.ground echo-grid needs the echo tiles of his take: run `ve matte --echo`')
    target = Path(take_src).with_name(Path(take_src).stem + '.echo')
    if not target.resolve().is_relative_to(Path(assets_dir).resolve()):
        raise ValueError('the echo tiles must sit in the assets folder')
    target.mkdir(parents=True, exist_ok=True)
    out = []
    for tile in tiles:
        src, dst = Path(tile), target / Path(tile).name
        if not dst.is_file() or dst.stat().st_size != src.stat().st_size:
            dst.unlink(missing_ok=True)
            try:
                os.link(src, dst)
            except OSError:
                shutil.copyfile(src, dst)
        out.append(str(dst))
    return out


def impact_banned(props: dict) -> bool:
    """No impact push on a staging or caption theme config/ve/impact-zoom.json bans (canvas and the depth captions, for
    now: the push scales his take, never the matted subject over it)."""
    from . import impact as impact_mod  # noqa: PLC0415
    beats = impact_mod.load()['beats']
    return ((props.get('layout') or {}).get('mode') in beats.get('ban_staging_modes', [])
            or props.get('captionTheme') in beats.get('ban_caption_themes', []))


def caption_props(spec: dict) -> dict:
    """props.captionTheme and props.captionPlacement from style.captions, which wins over brand.caption_theme. A caption
    style is chosen on its own and draws over any motion style (it also wins over a style's own lead captions)."""
    chosen = (spec.get('style') or {}).get('captions')
    if not chosen:
        return {}
    out = {'captionTheme': chosen['theme']}
    if chosen.get('placement'):
        if chosen['placement'] not in CAPTION_PLACEMENTS:
            raise ValueError(f"style.captions.placement {chosen['placement']} is not one of {', '.join(CAPTION_PLACEMENTS)}")
        out['captionPlacement'] = chosen['placement']
    return out


def sound_props(spec: dict, props: dict, assets_dir: Path) -> list[dict]:
    """Approved cues on the picture's clock, one frame ahead, at least six frames apart.

    Beat starts match lastHandover and device frames match hitFrames in kit/ingredients.ts.
    Existing explicit cues participate in spacing only when style.sound is chosen.
    """
    from . import sfx  # noqa: PLC0415
    problems = sfx.style_problems(spec)
    if problems:
        raise ValueError('; '.join(problems))
    sound = (spec.get('style') or {}).get('sound')
    existing = (props.get('audio') or {}).get('sfx') or []
    if sound is None:
        return existing
    ok = sfx.approved(sfx.APPROVED)
    handovers = {beat['fromFrame'] for beat in props.get('beats', [])[1:]}
    cues = []
    if sound.get('handover'):
        cues.extend((frame, 'handover') for frame in handovers)
    ingredients = ingredient_props(spec)
    if sound.get('hit') and ingredients and ingredients['hits']:
        hits = []
        for frame in sorted({event['atFrame'] for event in props.get('events', [])}):
            if not hits or frame - hits[-1] >= 3:
                hits.append(frame)
        cues.extend((frame, 'hit') for frame in hits if not (sound.get('handover') and frame in handovers))
    # Handovers win ties, including frame 0 when the lead is clamped.
    candidates = [(cue['atFrame'], 1, cue) for cue in existing]
    paths = {}
    for frame, role in cues:
        sid = sound[role]
        if sid not in paths:
            row = ok[sid]
            rel = f"sfx/{sid}{Path(row['file']).suffix.lower()}"
            paths[sid] = source(sfx.ensure_staged(sid, rel, assets_dir, sfx.APPROVED), assets_dir)
        at = max(0, frame - 1)
        candidates.append((at, 0 if role == 'handover' else 2,
                           {'src': paths[sid], 'atFrame': at,
                            'gainDb': sound.get('gainDb', -14 if role == 'handover' else -12)}))
    out = []
    for at, _priority, cue in sorted(candidates, key=lambda item: item[:2]):
        if not out or at - out[-1]['atFrame'] >= 6:
            out.append(cue)
    return out


def ingredient_props(spec: dict) -> dict | None:
    """props.ingredients from style.transitions, style.camera and style.energy. None of them means none, and the cut
    draws exactly as before (every beat cuts under a still camera). style.transitions.lead (the exit leads the
    entrance) and style.camera.focus (the graphics layer pushes onto the line a device reports) are carried only when
    true, so a spec that leaves them out compiles to the props it always did."""
    style = spec.get('style') or {}
    if not any(style.get(k) for k in ('transitions', 'camera', 'energy')):
        return None
    energy = style.get('energy') or 'medium'
    transitions = style.get('transitions') or {}
    transition = transitions.get('kind', 'cut')
    camera = style.get('camera') or {}
    move = camera.get('move', 'none')
    for value, allowed, name in ((energy, ENERGIES, 'style.energy'), (transition, TRANSITIONS, 'style.transitions.kind'),
                                 (move, CAMERAS, 'style.camera.move')):
        if value not in allowed:
            raise ValueError(f"{name} {value} is not one of {', '.join(allowed)}")
    if transitions.get('lead') and transition not in LEAD_TRANSITIONS:
        raise ValueError(f"style.transitions.lead leads a handover that travels ({', '.join(LEAD_TRANSITIONS)}), "
                         f'not {transition}')
    props = {'energy': energy, 'transition': transition, 'camera': move, 'hits': bool(camera.get('hits', move in ('punch', 'phased')))}
    if transitions.get('lead'):
        props['lead'] = True
    if camera.get('focus'):
        props['focus'] = True
    return props


MOTION_PROFILES = ROOT / 'apps' / 'renderer' / 'src' / 'engine' / 'kit' / 'motion-profiles.json'
STYLE_BANK = ROOT / 'config' / 'style-references.json'


def motion_props(spec: dict) -> dict | None:
    """props.motion from the spec's style.motion: the style id and, when the renderer can draw it, its profile.

    The profiles live once, in the renderer's kit/motion-profiles.json; a style that needs its own device carries only
    its id and renders with the house motion. No style.motion means no props.motion, so the cut renders exactly as before.
    """
    module = ((spec.get('style') or {}).get('motion') or {}).get('module')
    if not module:
        return None
    style = next((m for m in load_json(STYLE_BANK).get('bank') or [] if m.get('id') == module and m.get('layer') == 'motion'), {})
    if style.get('renderer') == 'creago':
        # Drawn as plates on the Creago home computer (scripts/ve/creago_bank.py); ve composes them with the house frame.
        return {'style': module, 'renderer': 'creago', 'creago_id': style['creago_id']}
    table = load_json(MOTION_PROFILES)
    if module in table['profiles']:
        return {'style': module, 'profile': json.loads(json.dumps(table['profiles'][module]))}
    if module in table['needs_device']:
        return {'style': module}
    raise ValueError(f'style.motion.module {module} is not a motion style the renderer knows')
