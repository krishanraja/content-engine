"""ve qc --page: read the cut's own page in the browser and judge what it shows.

`ve qc` measures the finished file. Some faults are easier to see one step earlier, on the web page Remotion films:
a headline cut off by its box, two blocks on top of each other, words hidden behind something, pale text on a pale
ground, a line that leaves before it can be read, type too small for a phone. This module plans where to stop the
page (`plan`), has apps/renderer/scripts/ve-page-audit.mjs open it and read it (`run`), and turns what comes back
into four rows for qc.json (`rows`): page.layout, page.contrast, page.reading_hold and page.text_size.

The layout and contrast findings come from two HyperFrames scripts held unchanged in vendor/hyperframes-audit
(SOURCE.md there). Thresholds live in config/ve/page-checks.json. Where a HyperFrames number and the signed motion
standard disagree, the motion standard wins: `threshold` returns the house number and refuses a config that asks
for the other one.

Every row starts as a warning (status advisory, never counted). `enforce: true` on a check in the config makes it a
refusal. Nothing here is a judgement of taste: each row is a count against a threshold.

The contrast measurement (`sample_rect`, `sample_points`, `luminance`, `ratio`, `measure_contrast`) is a Python port of
HyperFrames code, used under the Apache License 2.0:
    Copyright 2026 HeyGen, Inc. Licensed under the Apache License, Version 2.0.
    Source: https://github.com/heygen-com/hyperframes at commit 199c12c743425dcdbef7feecef6284c3b3998b9e (199c12c),
    files packages/cli/src/commands/contrast-measure.ts, contrast-sample.ts and contrast-bg.ts.
    Changed here: rewritten in Python, reading a PNG with Pillow; one required ratio for all text (the house floor)
    in place of WCAG's lower ratio for large text. The licence text is vendor/hyperframes-audit/LICENSE.
"""
from __future__ import annotations

import hashlib
import statistics
import subprocess
from pathlib import Path

from .common import CONFIG, ROOT, load_json, write_json

PAGE_CHECKS = CONFIG / 'page-checks.json'
AUDIT_SCRIPT = ROOT / 'apps' / 'renderer' / 'scripts' / 've-page-audit.mjs'
ROWS = ('page.layout', 'page.contrast', 'page.reading_hold', 'page.text_size')
MAX_LISTED = 40          # findings kept per row in qc.json; the count is always the whole count
SCHEMA = 've-page-audit/1'


def config(path: Path = PAGE_CHECKS) -> dict:
    return load_json(path)


def threshold(block: dict) -> dict:
    """The numbers a check applies: the house block when the signed standard has one, else the HyperFrames block.
    A config that has a house number and asks for the outside one is refused, never obeyed."""
    use = block.get('use')
    if 'house' in block:
        if use != 'house':
            raise ValueError("config/ve/page-checks.json: a threshold with a house number must say use: house "
                             '(the signed motion standard wins over an outside number)')
        return block['house']
    if use != 'hyperframes' or 'hyperframes' not in block:
        raise ValueError('config/ve/page-checks.json: a threshold needs a house block or a hyperframes block, and use naming it')
    return block['hyperframes']


def finish(row: dict, check: dict) -> dict:
    """A check that is not enforced is a warning: measured, shown to the Critic and never counted. A check whose
    config still carries an `open_question` (something only Krish can settle) cannot be enforced: the switch is
    refused until the question is answered and removed."""
    if check.get('enforce') and check.get('open_question'):
        raise ValueError('config/ve/page-checks.json: a check with an open question cannot be enforced; Krish answers it '
                         f"first, then the open_question is removed ({str(check['open_question'])[:160]})")
    if not check.get('enforce'):
        row['status'] = 'advisory'
        if check.get('shadow', True):
            row['shadow'] = True
        row['note'] = 'a warning until config/ve/page-checks.json sets enforce: true for this check'
    return row


def not_run(cfg: dict | None = None, reason: str = 'run ve qc with --page and --props to read the page') -> dict:
    """The four rows when the page was not read. Warnings stay warnings; an enforced check is not_run, so the cut is
    incomplete until the page is read."""
    cfg = cfg or config()
    out = {}
    for name in ROWS:
        row = {'value': None, 'target': 'see config/ve/page-checks.json', 'pass': None, 'reason': reason}
        check = cfg['checks'][name]
        if check.get('enforce'):
            row['status'] = 'not_run'
        out[name] = finish(row, check)
    return out


def vendor_problems(cfg: dict | None = None, root: Path = ROOT) -> list[str]:
    """Each vendored file that is missing or no longer the bytes its hash names."""
    vendor = (cfg or config())['vendor']
    problems = []
    for name, entry in vendor['files'].items():
        path = root / vendor['dir'] / name
        if not path.is_file():
            problems.append(f"{vendor['dir']}/{name} is missing")
        elif hashlib.sha256(path.read_bytes()).hexdigest() != entry['sha256']:
            problems.append(f"{vendor['dir']}/{name} is not the file from HyperFrames commit {vendor['commit'][:7]} (its sha256 changed)")
    return problems


# ---------------------------------------------------------------------------------------------------- the plan

def plan(duration_frames: int, fps: float, cfg: dict | None = None, beats: list | None = None, events: list | None = None,
         size: tuple[int, int] | None = None) -> dict:
    """Which frames of the cut (on the cut's own clock) the page is stopped at, and at which of them the two audits run."""
    sampling = (cfg or config())['sampling']
    duration_frames, fps = int(duration_frames), float(fps)
    if duration_frames <= 0 or fps <= 0:
        raise ValueError('the page plan needs a cut with frames and a frame rate')
    step = max(1, round(float(sampling['inventory_step_s']) * fps))
    while duration_frames / step > int(sampling['max_inventory_samples']):
        step += 1
    inventory = set(range(0, duration_frames, step))
    count = max(1, int(sampling['audit_samples']))
    audit = {min(duration_frames - 1, int((i + 0.5) * duration_frames / count)) for i in range(count)}
    if sampling.get('audit_each_beat'):
        landed = int(sampling.get('landed_frames', 10))
        for beat in beats or []:
            first, last = int(beat['fromFrame']), int(beat['toFrame']) - 1
            moves = [int(e['atFrame']) for e in events or [] if first <= int(e['atFrame']) <= last]
            built = max([first + landed] + [at + landed for at in moves])
            audit.add(max(first, min(built, last - 2, duration_frames - 1)))
    audit = sorted(audit)
    limit = int(sampling['max_audit_samples'])
    if len(audit) > limit:
        audit = [audit[round(i * (len(audit) - 1) / (limit - 1))] for i in range(limit)]
    frames = sorted(inventory | set(audit))
    doc = {'fps': fps, 'tolerance': sampling['tolerance_px'], 'inventory_step_frames': step,
           'samples': [{'frame': f, 'audit': f in set(audit)} for f in frames]}
    if size:
        doc['width'], doc['height'] = int(size[0]), int(size[1])
    return doc


def run(target: Path | str, plan_doc: dict, out: Path | str, *, html: bool = False, cfg: dict | None = None,
        runner=subprocess.run) -> dict:
    """Open the page (a cut's props, or one HTML file) and read it at the plan's frames. Returns the audit record;
    the contrast screenshots are left in `out` for `rows` to read."""
    cfg = cfg or config()
    problems = vendor_problems(cfg)
    if problems:
        raise ValueError('; '.join(problems))
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    plan_path = write_json(out / 'plan.json', plan_doc)
    done = runner(['node', str(AUDIT_SCRIPT), '--html' if html else '--props', str(Path(target).resolve()),
                   '--plan', str(plan_path), '--out', str(out.resolve())],
                  cwd=ROOT, capture_output=True, text=True, errors='replace', timeout=int(cfg['sampling']['timeout_s']))
    if done.returncode != 0:
        text = (done.stderr or '').strip()
        said = text[text.rfind('ve page audit:'):] if 've page audit:' in text else f'the page audit stopped with exit {done.returncode}: {text[-300:]}'
        raise ValueError(' '.join(said.split())[:400])
    audit = load_json(out / 'page-audit.json')
    if audit.get('schema') != SCHEMA:
        raise ValueError(f"the page audit wrote {audit.get('schema')}, not {SCHEMA}")
    if plan_doc.get('inventory_step_frames'):
        audit['step_s'] = plan_doc['inventory_step_frames'] / float(plan_doc['fps'])
    return audit


def single_moments(audit: dict, shots: Path | str | None, cfg: dict) -> list[int]:
    """The frames at which a layout or contrast finding was seen once only. One sighting cannot tell a fault that
    lasts from one frame of a handover, so `read` looks again either side of each."""
    checks = cfg['checks']
    frames = set()
    for row in (layout_row(audit, checks['page.layout']), contrast_row(audit, shots, checks['page.contrast'])):
        for finding in row.get('findings') or []:
            if len(finding['frames']) == 1 and finding.get('code') not in (checks['page.layout'].get('listed_only') or []):
                frames.add(finding['frames'][0])
    return sorted(frames)


def read(target: Path | str, plan_doc: dict, out: Path | str, *, html: bool = False, cfg: dict | None = None,
         last_frame: int | None = None, runner=subprocess.run) -> dict:
    """`run`, then one more look where it is needed: every finding seen at a single moment is audited again a few
    frames before and after (sampling.confirm_frames), and the extra moments are added to the record. A fault that
    lasts is then seen at two or more moments; one frame of a handover is still seen once."""
    cfg = cfg or config()
    out = Path(out)
    audit = run(target, plan_doc, out, html=html, cfg=cfg, runner=runner)
    gap = int(cfg['sampling'].get('confirm_frames', 0))
    if gap <= 0:
        return audit
    have = {s['frame'] for s in audit['samples'] if 'layout' in s}
    last = last_frame if last_frame is not None else max(s['frame'] for s in audit['samples'])
    extra = sorted({f for at in single_moments(audit, out, cfg) for f in (at - gap, at + gap) if 0 <= f <= last and f not in have})
    extra = extra[:int(cfg['sampling']['max_audit_samples'])]
    if not extra:
        return audit
    again = run(target, {**plan_doc, 'samples': [{'frame': f, 'audit': True} for f in extra]}, out / 'confirm', html=html,
                cfg=cfg, runner=runner)
    for shot in (out / 'confirm').glob('contrast-*.png'):
        shot.replace(out / shot.name)
    known = {s['frame']: s for s in audit['samples']}
    for sample in again['samples']:
        known[sample['frame']] = {**sample, 'confirming': True}
    audit['samples'] = [known[f] for f in sorted(known)]
    audit['confirmed_at'] = extra
    write_json(out / 'page-audit.json', audit)
    return audit


def mark_captions(audit: dict, captions: list | None, slack_frames: int = 3) -> int:
    """Mark as captions the words on the page that are the cut's burned-in captions at that moment, by the cut's own
    caption pages (props.captions), for a caption style the page does not label. Returns how many were marked."""
    def plain(text):
        return ' '.join(''.join(c for c in str(text).lower() if c.isalnum() or c.isspace()).split())
    pages = []
    for page in captions or []:
        words = [plain(w.get('text', '')) for w in page.get('words') or []]
        words = [w for w in words if w]
        if words and 'fromFrame' in page and 'toFrame' in page:
            runs = {' '.join(words[i:j]) for i in range(len(words)) for j in range(i + 1, len(words) + 1)}
            pages.append((int(page['fromFrame']) - slack_frames, int(page['toFrame']) + slack_frames, runs))
    marked = 0
    for sample in audit['samples']:
        active = [runs for first, last, runs in pages if first <= sample['frame'] < last]
        if not active:
            continue
        for row in sample.get('texts') or []:
            if row.get('role') == 'text' and not row.get('device') and any(plain(row['text']) in runs for runs in active):
                row['role'] = 'caption'
                marked += 1
    return marked


# ------------------------------------------------------------------------------------------------ the layout row

def _where(issue: dict) -> str:
    return f"{issue.get('code')}|{issue.get('selector')}|{str(issue.get('text') or '')[:40]}"


def layout_row(audit: dict, check: dict) -> dict:
    """The layout audit's findings across the sampled moments. A finding the audit calls an error, or one whose code is
    in `held_errors`, fails the row when it is seen at held_samples or more moments; one seen at a single moment (one
    frame of a handover) is listed, as is every other finding."""
    audited = [s for s in audit['samples'] if 'layout' in s]
    seen: dict[str, dict] = {}
    for sample in audited:
        for issue in sample.get('layout') or []:
            entry = seen.setdefault(_where(issue), {'code': issue.get('code'), 'severity': issue.get('severity'),
                                                    'selector': issue.get('selector'), 'text': str(issue.get('text') or '')[:80],
                                                    'rect': issue.get('rect'), 'hint': issue.get('fixHint'), 'frames': []})
            if sample['frame'] not in entry['frames']:
                entry['frames'].append(sample['frame'])
            if issue.get('severity') == 'error':
                entry['severity'] = 'error'
    held_at = int(check.get('held_samples', 2))
    single = len(audited) < 2
    findings = []
    for entry in seen.values():
        held = single or len(entry['frames']) >= held_at
        listed_only = entry['code'] in (check.get('listed_only') or [])
        if listed_only:
            grade = 'listed'
        elif (entry['severity'] == 'error' or entry['code'] in (check.get('held_errors') or [])) and held:
            grade = 'fails'
        else:
            grade = 'listed'
        findings.append({**entry, 'grade': grade, 'held': held})
    findings.sort(key=lambda f: (f['grade'] != 'fails', f['frames'][0], f['code']))
    failing = [f for f in findings if f['grade'] == 'fails']
    codes: dict[str, int] = {}
    for f in findings:
        codes[f['code']] = codes.get(f['code'], 0) + 1
    return finish({'value': {'moments': len(audited), 'failing': len(failing), 'listed': len(findings) - len(failing), 'codes': codes},
                   'target': 'no text cut off, hidden or unpainted, and no block held over another or outside its place',
                   'pass': (not failing) if audited else None, 'findings': findings[:MAX_LISTED],
                   **({} if audited else {'status': 'not_run', 'reason': 'the plan ran the audits at no moment'})}, check)


# ---------------------------------------------------------------------------------------------- the contrast row

def sample_rect(bbox: dict, width: int, height: int) -> tuple[int, int, int, int] | None:
    """The pixels to read behind a text: its own box, one pixel in from each side, inside the picture."""
    x0, x1 = max(0, round(bbox['x']) + 1), min(width - 1, round(bbox['x'] + bbox['w']) - 1)
    y0, y1 = max(0, round(bbox['y']) + 1), min(height - 1, round(bbox['y'] + bbox['h']) - 1)
    if x1 <= x0 or y1 <= y0:
        return None
    return x0, x1, y0, y1


def sample_points(rect: tuple[int, int, int, int], max_cols: int = 12, max_rows: int = 6) -> list[tuple[int, int]]:
    x0, x1, y0, y1 = rect
    step_x, step_y = max(1, (x1 - x0) // max_cols), max(1, (y1 - y0) // max_rows)
    return [(x, y) for y in range(y0, y1 + 1, step_y) for x in range(x0, x1 + 1, step_x)]


def luminance(rgb) -> float:
    def channel(value):
        v = value / 255
        return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
    r, g, b = (channel(float(c)) for c in rgb[:3])
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def ratio(first, second) -> float:
    a, b = luminance(first), luminance(second)
    return (max(a, b) + 0.05) / (min(a, b) + 0.05)


def _over(paint, ground) -> tuple[list[int], float]:
    alpha = float(paint[3]) if len(paint) > 3 else 1.0
    colour = [round(float(paint[i]) * alpha + float(ground[i]) * (1 - alpha)) for i in range(3)]
    return colour, round(ratio(colour, ground), 2)


def measure_contrast(candidate: dict, image=None) -> dict | None:
    """One text's contrast against what is behind its letters: the ground the page proved from its styles, else the
    median of the pixels inside its box in the screenshot taken with the text's own paint hidden. None when unknown."""
    own, solid = candidate.get('ownBg'), candidate.get('solidBg')
    ground = None
    if own and len(own) >= 4 and own[3] >= 0.99:
        ground = [own[0], own[1], own[2]]
    elif solid and len(solid) >= 3:
        ground = list(solid[:3])
    if ground is None:
        if image is None:
            return None
        rect = sample_rect(candidate['bbox'], image.width, image.height)
        if rect is None:
            return None
        pixels = image.load()
        points = [pixels[x, y] for x, y in sample_points(rect)]
        ground = [statistics.median_high(p[i] for p in points) for i in range(3)]
    elif sample_rect(candidate['bbox'], 10 ** 6, 10 ** 6) is None:
        return None
    fills = candidate.get('fgStops') or [candidate['fg']]
    colour, worst = min((_over(fill, ground) for fill in fills), key=lambda pair: pair[1])
    stroke = candidate.get('stroke')
    if stroke:
        s_colour, s_ratio = _over(stroke, ground)
        if s_ratio > worst:      # a solid outline is letter paint too: the stronger of fill and outline decides
            colour, worst = s_colour, s_ratio
    return {'ratio': worst, 'text_rgb': colour, 'ground_rgb': [int(c) for c in ground]}


def _plain(text) -> str:
    return ' '.join(str(text or '').split())


def _words_stayed(between: list[dict], words: str) -> bool:
    """Whether a text's words were on the page at every moment read between two sightings of it. A moment whose
    words were not read says nothing either way."""
    if not words:
        return True
    for sample in between:
        if 'texts' not in sample:
            continue
        said = [_plain(row.get('text')) for row in sample.get('texts') or []]
        if not any(t and (t[:50] == words or (len(t) >= 3 and t in words)) for t in said):
            return False
    return True


def contrast_row(audit: dict, shots: Path | str | None, check: dict) -> dict:
    """Every text at every audited moment against the house ratio. A text fails the row when the same text, in the same
    place, fails at held_samples or more audited moments in a row; failing at one moment only (a fade) is listed.

    The audit's selector does not name one element (most are a bare `div` or `span`), so a sighting is the same text
    as an earlier one only when it says the same words, sits where that one sat (allowing for a slow drift), failed at
    the audited moment just before, and its words stayed on the page at every moment read in between. Two texts with
    the same words in different places, or the same word shown again much later (a caption word), are separate
    findings."""
    need = float(threshold(check['min_ratio'])['value'])
    near, drift = float(check.get('same_place_px', 24)), float(check.get('same_place_px_per_s', 40))
    audited = [(i, s) for i, s in enumerate(audit['samples']) if 'contrast' in s]
    tracks: list[dict] = []
    measured = unknown = 0
    for order, (index, sample) in enumerate(audited):
        image = None
        shot = sample.get('contrast_shot')
        if shot and shots is not None and (Path(shots) / shot).is_file():
            from PIL import Image  # noqa: PLC0415
            with Image.open(Path(shots) / shot) as opened:
                image = opened.convert('RGB')
        at = float(sample.get('time_s', sample['frame'] / 30))
        for candidate in sample.get('contrast') or []:
            got = measure_contrast(candidate, image)
            if got is None:
                unknown += 1
                continue
            measured += 1
            if got['ratio'] >= need:
                continue
            box = candidate['bbox']
            centre = (box['x'] + box['w'] / 2, box['y'] + box['h'] / 2)
            words = _plain(candidate.get('text'))[:50]
            key = f"{candidate.get('selector')}|{words[:40]}"
            same = None
            for track in tracks:
                if track['key'] != key or track['order'] != order - 1:
                    continue
                away = max(abs(centre[0] - track['centre'][0]), abs(centre[1] - track['centre'][1]))
                if away > near + drift * max(0.0, at - track['at']):
                    continue
                if not _words_stayed(audit['samples'][track['index'] + 1:index], words):
                    continue
                if same is None or away < same[0]:
                    same = (away, track)
            if same is None:
                track = {'key': key, 'selector': candidate.get('selector'), 'text': candidate.get('text', '')[:80],
                         'font_px': candidate.get('fontSize'), 'frames': [], 'worst_ratio': got['ratio'], **got}
                tracks.append(track)
            else:
                track = same[1]
            track.update(order=order, index=index, at=at, centre=centre)
            track['frames'].append(sample['frame'])
            if got['ratio'] <= track['worst_ratio']:
                track.update(worst_ratio=got['ratio'], **got)
    held_at = int(check.get('held_samples', 2))
    single = len(audited) < 2
    working = ('key', 'order', 'index', 'at', 'centre')
    findings = [{**{k: v for k, v in track.items() if k not in working}, 'place': [round(c, 1) for c in track['centre']],
                 'held': single or len(track['frames']) >= held_at,
                 'grade': 'fails' if single or len(track['frames']) >= held_at else 'listed'} for track in tracks]
    findings.sort(key=lambda f: (f['grade'] != 'fails', f['worst_ratio']))
    failing = [f for f in findings if f['grade'] == 'fails']
    return finish({'value': {'moments': len(audited), 'texts_measured': measured, 'not_measurable': unknown,
                             'failing': len(failing), 'listed': len(findings) - len(failing),
                             'lowest_ratio': min((f['worst_ratio'] for f in findings), default=None)},
                   'target': f'every text at least {need}:1 against the pixels behind it',
                   'pass': (not failing) if audited else None, 'findings': findings[:MAX_LISTED],
                   **({} if audited else {'status': 'not_run', 'reason': 'the plan ran the audits at no moment'})}, check)


# ------------------------------------------------------------------------------------- reading hold and text size

def _step_s(audit: dict) -> float:
    if audit.get('step_s'):
        return float(audit['step_s'])
    times = [s['time_s'] for s in audit['samples']]
    gaps = [b - a for a, b in zip(times, times[1:]) if b > a]
    return statistics.median(gaps) if gaps else 0.0


def _digits_masked(text: str) -> str:
    return ''.join('0' if c.isdigit() else c for c in text)


def lines_at(sample: dict, opaque: float) -> list[dict]:
    """The lines of words on the page at one moment. Words that sit side by side on one row under one parent element
    are one line (a headline drawn as one element per word is read as a headline, not word by word); words under the
    same parent on different rows stay separate lines. Captions are left out."""
    groups: dict[str, list[dict]] = {}
    for row in sample.get('texts') or []:
        if row.get('role') != 'text' or float(row.get('opacity', 1)) < opaque or not row.get('words'):
            continue
        groups.setdefault(row['key'].rpartition('>')[0] or row['key'], []).append(row)
    lines = []
    for members in groups.values():
        rows_: list[list[dict]] = []
        for member in members:
            middle = member['box'][1] + member['box'][3] / 2
            for row_ in rows_:
                first = row_[0]
                if abs(middle - (first['box'][1] + first['box'][3] / 2)) <= 0.5 * min(member['box'][3], first['box'][3]):
                    row_.append(member)
                    break
            else:
                rows_.append([member])
        for row_ in rows_:
            lines.append({'key': row_[0]['key'] + ('+' if len(row_) > 1 else ''), 'text': ' '.join(m['text'] for m in row_),
                          'words': sum(int(m['words']) for m in row_), 'device': row_[0].get('device'),
                          'box': [min(m['box'][0] for m in row_), min(m['box'][1] for m in row_)]})
    return lines


def text_runs(audit: dict, check: dict) -> list[dict]:
    """Each stretch a line of words stays settled: the same words in the same place, opaque, at consecutive moments.
    A stretch that ended because its element went on to hold the same words and more (typing), or the same words with
    other digits (a number counting), is marked `grew`."""
    opaque, speed = float(check['settled_opacity']), float(check['settled_px_per_s'])
    open_runs: dict[tuple, dict] = {}
    done: list[dict] = []
    last_t = None
    for sample in audit['samples']:
        t = float(sample['time_s'])
        here = {(line['key'], line['text']): line for line in lines_at(sample, opaque)}
        for key in list(open_runs):
            run_ = open_runs[key]
            row = here.get(key)
            still = False
            if row is not None and last_t is not None and t > last_t:
                moved = max(abs(row['box'][0] - run_['box'][0]), abs(row['box'][1] - run_['box'][1]))
                still = moved / (t - last_t) <= speed
            if still:
                run_.update(last_s=t, last_frame=sample['frame'], box=row['box'])
            else:
                closed = open_runs.pop(key)
                # Words being typed or built up in place: the same element now holds these words and more. The part
                # is not a line of its own; the finished line is judged when it stops growing.
                # A number counting up or down in place is one line too: the same element, the same words, other digits.
                closed['grew'] = any(k[0].rstrip('+') == key[0].rstrip('+') and k[1] != key[1]
                                     and (k[1].startswith(key[1]) or _digits_masked(k[1]) == _digits_masked(key[1])) for k in here)
                done.append(closed)
        for key, row in here.items():
            if key not in open_runs:
                open_runs[key] = {'key': row['key'], 'text': row['text'], 'words': int(row['words']), 'device': row.get('device'),
                                  'first_s': t, 'last_s': t, 'first_frame': sample['frame'], 'last_frame': sample['frame'],
                                  'box': row['box']}
        last_t = t
    for run_ in open_runs.values():
        run_['to_end'] = True      # still on the page at the last moment read
        done.append(run_)
    return done


def reading_row(audit: dict, check: dict) -> dict:
    """Each settled line against the time its words need. A line is credited one sampling step more than the moments
    it was seen at, so the gap between two samples never makes a readable line look too short."""
    hold = threshold(check['hold'])
    most = int(threshold(check['max_words'])['value'])
    step = _step_s(audit)
    runs = text_runs(audit, check)
    # The longest stretch counts for a line that settles more than once (it is read in its longest hold).
    best: dict[tuple, dict] = {}
    for run_ in runs:
        if run_.get('grew'):
            continue
        held = run_['last_s'] - run_['first_s'] + step
        key = (run_['key'], run_['text'])
        if key not in best or held > best[key]['held']:
            best[key] = {**run_, 'held': held, 'held_s': round(held, 3)}
    findings = []
    for run_ in best.values():
        need = max(float(hold['min_s']), float(hold['base_s']) + float(hold['per_word_s']) * run_['words'])
        if run_['held'] + 1e-6 < need:       # the unrounded hold: a line held exactly as long as it needs passes
            findings.append({'text': run_['text'][:80], 'words': run_['words'], 'held_s': run_['held_s'], 'needs_s': round(need, 2),
                             'from_frame': run_['first_frame'], 'to_frame': run_['last_frame'], 'device': run_.get('device'),
                             **({'cut_off_by_the_end': True} if run_.get('to_end') else {})})
    # The word limit is per card (floor F8: "per state"): the words one device shows at one moment. Words outside any
    # device belong to no card the page names, so they are never pooled into one: a headline, a lower third and a
    # source line on screen together are three things, not one crowded card. Each block of them (the words under one
    # parent element, as `lines_at` groups them) is held to the limit by itself, and the most such words on the page
    # at once is reported as a number only.
    crowded = []
    loose_most = 0
    for sample in audit['samples']:
        per_card: dict[tuple, int] = {}
        loose = 0
        for r in sample.get('texts') or []:
            if r.get('role') == 'text' and float(r.get('opacity', 1)) >= float(check['settled_opacity']):
                words = int(r.get('words') or 0)
                if r.get('device'):
                    card = ('device', r['device'])
                else:
                    card = ('block', r['key'].rpartition('>')[0] or r['key'])
                    loose += words
                per_card[card] = per_card.get(card, 0) + words
        loose_most = max(loose_most, loose)
        for (kind, card), words in per_card.items():
            if words > most:
                crowded.append({'frame': sample['frame'], 'card': card, 'words': words,
                                **({} if kind == 'device' else {'outside_any_device': True})})
    findings.sort(key=lambda f: f['held_s'] - f['needs_s'])
    return finish({'value': {'lines': len(best), 'too_short': len(findings), 'step_s': round(step, 3),
                             'most_words_at_once': max([c['words'] for c in crowded], default=None) if crowded else None,
                             'moments_over_word_limit': len(crowded),
                             'most_words_outside_any_device_at_once': loose_most},
                   'target': (f"each line settled for {hold['base_s']} s plus 1 s for every {round(1 / float(hold['per_word_s']), 2):g} words, "
                              f"at least {hold['min_s']} s; at most {most} words on one card at once; captions exempt"),
                   'pass': not findings and not crowded, 'findings': findings[:MAX_LISTED], 'crowded': crowded[:MAX_LISTED]}, check)


def text_size_row(audit: dict, check: dict) -> dict:
    """The largest drawn size each text reaches against the smallest readable size (floor F9: 33 px per 1080 px of
    width).

    On a tall or square page there is one reading of that floor: sizes are scaled to a page 1080 px wide. On a page
    wider than it is tall there are two, and the floor does not say which it means. Scaled by width, a 1920 px wide
    cut needs 58.7 px. Scaled by the shorter side, it needs 33 px, which is the reading the same floor's other numbers
    fit (F9 allows evidence words at 40 px, F10 sets wide captions at 64 px against 72 on tall). Until Krish settles
    it (the check's `open_question`), the row fails only a text that is too small on both readings, and counts the
    texts that are too small on the width reading alone beside it, so neither number is lost."""
    need = float(threshold(check['min_px_per_1080_width'])['value'])
    visible = float(check['visible_opacity'])
    width = float(audit['width'])
    short = min(width, float(audit.get('height') or width))
    by_width = 1080 / width
    scale = 1080 / short
    best: dict[tuple, dict] = {}
    for sample in audit['samples']:
        for row in sample.get('texts') or []:
            if row.get('role') == 'ignored' or float(row.get('opacity', 1)) < visible:
                continue
            px = round(float(row['drawn_px']) * scale, 2)
            key = (row['key'], _digits_masked(row['text']))      # a number counting in place is one text
            if key not in best or px > best[key]['px_per_1080']:
                best[key] = {'text': row['text'][:80], 'role': row.get('role'), 'device': row.get('device'), 'px_per_1080': px,
                             'drawn_px': row['drawn_px'], 'frame': sample['frame']}
    findings = sorted((b for b in best.values() if b['px_per_1080'] + 1e-6 < need), key=lambda b: b['px_per_1080'])
    value = {'texts': len(best), 'too_small': len(findings),
             'smallest_px_per_1080': min((b['px_per_1080'] for b in best.values()), default=None)}
    target = f'no text a viewer reads under {need:g} px per 1080 px of width'
    more = {}
    if short < width:
        # The other reading, kept beside the verdict: texts under the floor only if it scales with the full width.
        only_by_width = sum(1 for b in best.values()
                            if b['px_per_1080'] + 1e-6 >= need and float(b['drawn_px']) * by_width + 1e-6 < need)
        value.update(floor_px_on_this_page=round(need / scale, 1), floor_px_if_scaled_by_width=round(need / by_width, 1),
                     too_small_only_if_scaled_by_width=only_by_width)
        target = (f'no text a viewer reads under {need / scale:g} px on this {width:g} px wide page (the {need:g} px floor '
                  f'scaled by the shorter side; scaled by width it would be {need / by_width:.1f} px, a question open for Krish)')
        more['open_question'] = check.get('open_question') or 'whether the floor scales with the width of a wide cut'
    return finish({'value': value, 'target': target, 'pass': not findings, 'findings': findings[:MAX_LISTED], **more}, check)


def rows(audit: dict, shots: Path | str | None = None, cfg: dict | None = None, captions: list | None = None) -> dict:
    """The four page rows from one audit record (and the folder its contrast screenshots are in). `captions` is the
    cut's caption pages (props.captions), so its burned-in captions are told from the lines a viewer has to read."""
    checks = (cfg or config())['checks']
    if captions:
        audit['captions_marked'] = mark_captions(audit, captions)
    return {'page.layout': layout_row(audit, checks['page.layout']),
            'page.contrast': contrast_row(audit, shots, checks['page.contrast']),
            'page.reading_hold': reading_row(audit, checks['page.reading_hold']),
            'page.text_size': text_size_row(audit, checks['page.text_size'])}


def findings_doc(audit: dict, page_rows: dict) -> dict:
    """What `ve qc --page` and `ve page` write beside the cut: where the page was read and every row in full."""
    return {'schema': 've-page-findings/1', 'page': audit.get('page'), 'mode': audit.get('mode'), 'seek': audit.get('seek'),
            'width': audit.get('width'), 'height': audit.get('height'),
            'moments_read': len(audit['samples']), 'moments_audited': sum(1 for s in audit['samples'] if 'layout' in s),
            'looked_again_at': audit.get('confirmed_at') or [], 'caption_words_marked': audit.get('captions_marked'),
            'vendor': {k: config()['vendor'][k] for k in ('source', 'commit', 'licence')}, 'rows': page_rows}


def clear_shots(out: Path | str) -> None:
    """Remove the contrast screenshots once they have been read (they are working files, never evidence to keep)."""
    for shot in Path(out).glob('contrast-*.png'):
        shot.unlink()
