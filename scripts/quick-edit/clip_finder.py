#!/usr/bin/env python3
"""clip_finder: find the stretches of a long cut that could stand alone as a Short, from its own word clock.

Krish, 2026-12-30, on Concat's "turn a long recording into shorts": "Can you integrate the last two capabilities into
my engine?"

    python3 scripts/quick-edit/clip_finder.py find --words WORDS.json [--min 20] [--max 60] [--top 8] --out clips.json
    python3 scripts/quick-edit/clip_finder.py pick --clips clips.json --clip 2 --why "..." --words WORDS.json
        --script script.words.json --out pick.json            a new tall cut on ve, in the piece's own look
    python3 scripts/quick-edit/clip_finder.py pick --clips clips.json --clip 2 --why "..." --words WORDS.json
        --master CUT.mp4 --manifest "0 Publish/manifest.json" --out pick.json     a cut of an approved tall master
    ... pick --lines 12-18 instead of --clip 2           any stretch the session chose by reading the cut
    python3 scripts/quick-edit/clip_finder.py self-test

find is a shortlist by rule, with no model and no spend. A candidate starts at the start of a sentence and ends at the
end of one, is one continuous stretch, and carries its reasons for and against. The score only orders the reading: it
cannot tell a good story from a tidy paragraph (on three real cuts, 30 Dec 2026, its first choice was often not the
best one). So clips.md also holds the whole cut in numbered lines: the session reads that, takes a listed clip or its
own lines, and writes why.

pick turns the choice into the input of a tool that already exists:
  --script   the spec's cuts.<cut>.edit.remove for a new 9:16 cut: every signed word outside the stretch comes out, and
             ve conform makes the joins. WORDS.json is then ve's words.<cut>.json, whose w is the script's index. The
             new cut goes through every gate a cut goes through, his Approve cut press included.
  --master   the plan snackable.py renders. The master must be one he approved, and tall: a wide master is refused,
             because cropping a finished wide cut would cut through its captions and graphics.
Nothing here renders, files or posts.
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import word_clock  # noqa: E402

SCHEMA = 'content-engine-clips/1'
LONG_PAUSE = 0.7       # a pause this long starts a new thought even where the transcript wrote no full stop
OVERLAP_MAX = 0.35     # two shortlisted clips share at most this much of the shorter one
SENTENCE = re.compile(r'[.?!]["\u201d\')\]]*$')
# An opening that needs the sentence before it. A viewer who starts here is lost.
LEANS = {'and', 'but', 'so', 'or', 'because', 'then', 'also', 'plus', 'which', 'that', "that's", 'this', "it's", 'it',
         'he', "he's", 'she', "she's", 'they', "they're", 'his', 'her', 'their', 'these', 'those', 'there', 'both',
         'either', 'except', 'meanwhile', 'instead', 'now'}
SIGN_OFF = re.compile(r"makeyourmindup|let's find out|let's dive in|subscribe|see you|link in|follow (me|us|for)", re.I)
ABSENT = re.compile(r'\b(he|she|him|his|her|the same)\b', re.I)
TURN = re.compile(r"\b(but|except|instead|actually|turns out|even though|yet|until)\b", re.I)
FIGURE = re.compile(r'\d|\b(half|double|twice|hundred|thousand|million|billion|percent)\b', re.I)


def plain(word: str) -> str:
    return re.sub(r"[^a-z0-9']", '', word.lower().replace('\u2019', "'"))


def thoughts(words: list[dict]) -> list[tuple[int, int, bool]]:
    """(first, last, closed) for each thought: closed when its last word ends a written sentence."""
    out, start = [], 0
    for i, word in enumerate(words):
        closed = bool(SENTENCE.search(word['w']))
        last = i + 1 == len(words)
        if closed or last or words[i + 1]['s'] - word['e'] >= LONG_PAUSE:
            out.append((start, i, closed))
            start = i + 1
    return out


def opens_clean(words, parts, i) -> bool:
    """A clip starts where a sentence starts: after a written full stop, or on a capital after a long pause. A pause
    alone is not enough: he pauses inside sentences too."""
    word = words[parts[i][0]]['w']
    return (i == 0 or parts[i - 1][2]) and not word[:1].islower() or word[:1].isupper()


def weigh(words, a, b, group) -> tuple[float, list[str], list[str]]:
    opening = ' '.join(w['w'] for w in words[group[0][0]:group[0][1] + 1])
    closing = ' '.join(w['w'] for w in words[group[-1][0]:group[-1][1] + 1])
    text = ' '.join(w['w'] for w in words[a:b + 1])
    seconds = words[b]['e'] - words[a]['s']
    score, good, bad = 0.0, [], []

    def note(points, why):
        nonlocal score
        score += points
        (good if points > 0 else bad).append(why)

    first = plain(words[a]['w'])
    if first in LEANS:
        note(-3, f'opens on "{words[a]["w"]}", which leans on the line before it')
    else:
        note(2, 'opens on a line that needs nothing before it')
    if ABSENT.search(opening):
        note(-2, 'its first line speaks of someone the viewer has not met')
    if '?' in opening:
        note(1.5, 'opens on a question')
    if FIGURE.search(opening):
        note(1.5, 'has a figure in its first line')
    elif FIGURE.search(text):
        note(0.5, 'has a figure')
    if any(w['w'][:1].isupper() and plain(w['w']) not in LEANS and plain(w['w']) != 'i' for w in words[a + 1:group[0][1] + 1]):
        note(1, 'names someone or something in its first line')
    if TURN.search(' '.join(w['w'] for w in words[group[0][1] + 1:b + 1])):
        note(1, 'has a turn in it')
    if len(closing.split()) <= 14 and '?' not in closing:
        note(1, 'closes on a short line')
    if '?' in closing:
        note(-2, 'ends on a question it does not answer')
    if SIGN_OFF.search(text):
        note(-4, "holds the long cut's own sign-off or hand-over line")
    if group[0][1] - group[0][0] + 1 > 30:
        note(-1.5, f'its first thought runs {group[0][1] - group[0][0] + 1} words: read it for a missing full stop')
    if 25 <= seconds <= 45:
        note(0.5, 'runs 25 to 45 seconds')
    return score, good, bad


def find(words: list[dict], low: float, high: float, top: int) -> list[dict]:
    if not 0 < low < high:
        raise word_clock.ClockError('--min must be over 0 and under --max')
    parts = thoughts(words)
    found = []
    for i in range(len(parts)):
        if not opens_clean(words, parts, i):
            continue
        for j in range(i, len(parts)):
            a, b = parts[i][0], parts[j][1]
            seconds = words[b]['e'] - words[a]['s']
            if seconds > high:
                break
            if seconds < low or not parts[j][2]:
                continue
            score, good, bad = weigh(words, a, b, parts[i:j + 1])
            found.append({'a': a, 'b': b, 'score': round(score, 2), 'seconds': round(seconds, 1), 'for': good, 'against': bad})
    found.sort(key=lambda c: (-c['score'], c['seconds'], c['a']))
    kept = []
    for c in found:
        if all(min(c['b'], k['b']) - max(c['a'], k['a']) + 1 <= OVERLAP_MAX * min(c['b'] - c['a'] + 1, k['b'] - k['a'] + 1) for k in kept):
            kept.append(c)
        if len(kept) == top:
            break
    return [{'clip': n, 'from': words[c['a']]['n'], 'to': words[c['b']]['last_n'], 'start_s': round(words[c['a']]['s'], 2),
             'end_s': round(words[c['b']]['e'], 2), 'seconds': c['seconds'], 'score': c['score'], 'for': c['for'],
             'against': c['against'], 'words': ' '.join(w['w'] for w in words[c['a']:c['b'] + 1])}
            for n, c in enumerate(kept, 1)]


def lines(words) -> list[dict]:
    return [{'line': n, 'from': words[a]['n'], 'to': words[b]['last_n'], 'start_s': round(words[a]['s'], 2), 'end_s': round(words[b]['e'], 2),
             'words': ' '.join(w['w'] for w in words[a:b + 1])} for n, (a, b, _) in enumerate(thoughts(words), 1)]


def page(clips: list[dict], cut: list[dict]) -> str:
    out = ['# Shorts this cut could hold', '',
           'A shortlist by rule. Read each one as if you had never seen the long cut, then pick, or pick none.', '']
    for c in clips:
        out += [f'## {c["clip"]}. {c["start_s"]:.0f} to {c["end_s"]:.0f} seconds ({c["seconds"]:.0f} s)', '', c['words'], '',
                'For: ' + ('; '.join(c['for']) or 'nothing found') + '.', 'Against: ' + ('; '.join(c['against']) or 'nothing found') + '.', '']
    out += ['## The whole cut, line by line', '', 'Any run of these lines can be a clip: `pick --lines FIRST-LAST`.', '']
    out += [f'{x["line"]}. ({x["start_s"]:.0f} s) {x["words"]}' for x in cut]
    return '\n'.join(out)


def tall(master) -> bool:
    out = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=width,height', '-of', 'json', str(master)],
                         capture_output=True, text=True, check=True)
    stream = json.loads(out.stdout)['streams'][0]
    return stream['height'] * 9 >= stream['width'] * 16 * 0.99


def chosen_lines(cut: list[dict], span: str) -> dict:
    match = re.fullmatch(r'(\d+)-(\d+)', span.strip())
    if not match or not 1 <= int(match[1]) <= int(match[2]) <= len(cut):
        raise word_clock.ClockError(f'--lines is FIRST-LAST, from 1 to {len(cut)}')
    run = cut[int(match[1]) - 1:int(match[2])]
    return {'clip': f'lines {span.strip()}', 'from': run[0]['from'], 'to': run[-1]['to'], 'start_s': run[0]['start_s'], 'end_s': run[-1]['end_s'],
            'seconds': round(run[-1]['end_s'] - run[0]['start_s'], 1), 'words': ' '.join(x['words'] for x in run)}


def pick(found: dict, number, why: str, words: list[dict], words_sha: str, *, script=None, master=None, manifest=None, raw=None) -> dict:
    if found.get('schema') != SCHEMA or found.get('words_sha256') != words_sha:
        raise word_clock.ClockError('these clips were found in a different word clock: run find again')
    clip = chosen_lines(lines(words), number) if isinstance(number, str) else next((c for c in found['clips'] if c['clip'] == number), None)
    if clip is None:
        raise word_clock.ClockError(f'there is no clip {number}')
    if len(why.split()) < 5:
        raise word_clock.ClockError('--why says in a sentence why this stretch stands alone')
    out = {'schema': 'content-engine-clip-pick/1', 'clip': clip, 'why': why, 'words_sha256': words_sha}
    if script:
        kept = [w['script_w'] for w in words if clip['from'] <= w['n'] <= clip['to']]
        if any(w is None for w in kept):
            raise word_clock.ClockError("this clock does not carry the signed script's word numbers: use ve's words.<cut>.json")
        reason = f'outside the Short taken from the long cut: {why}'
        return {**out, 'route': 've', 'edit': {'remove': word_clock.remove_ranges(kept, word_clock.script_length(script), reason)}}
    import snackable  # noqa: PLC0415
    sha = snackable.sha256_file(master)
    refused = snackable.approved(json.loads(Path(manifest).read_text(encoding='utf-8')), sha)
    if refused:
        raise word_clock.ClockError(refused)
    if not tall(master):
        raise word_clock.ClockError('this master is wide: cropping it would cut through its captions and graphics. '
                                    'Make the Short on ve instead (--script), which draws it tall')
    return {**out, 'route': 'snackable', 'plan': snackable.plan(snackable.read_words(raw), clip['from'], clip['to'], sha, Path(master).resolve())}


def self_test() -> list[str]:
    bad = []
    check = lambda name, ok: None if ok else bad.append(name)  # noqa: E731

    def clock(text, step=0.4):
        out, t = [], 0.0
        for n, token in enumerate(text.split()):
            out.append({'w': n, 'word': token, 'onset_s': round(t, 3), 'end_s': round(t + 0.28, 3)})
            t += step + (0.3 if SENTENCE.search(token) else 0)
        return out

    text = ('Welcome back to the show this week everybody. '
            'And that is why it matters to them all today. '
            'Acme paid 40 million dollars for a tool nobody opened. The boss found out from an invoice, but by then it was too late. '
            'Nobody had checked the list for three years. Check your list today. '
            'So what happens next year then? Read more at makeyourmindup.ai today.')
    raw = clock(text)
    words = word_clock.read(raw)
    clips = find(words, 8, 20, 3)
    check('something is found', bool(clips))
    best = clips[0]
    check('the best clip opens on the line that stands alone', best['words'].startswith('Acme paid 40 million'))
    check('it never ends inside a sentence', all(SENTENCE.search(c['words'].split()[-1]) for c in clips))
    check('it stays inside the length asked for', all(8 <= c['seconds'] <= 20 for c in clips))
    check('the sign-off is not in the best clip', 'makeyourmindup' not in best['words'])
    check('a leaning opening is said', any('leans on' in r for c in find(words, 3, 6, 9) for r in c['against']))
    check('a cut with nothing long enough gives nothing', find(words, 90, 120, 3) == [])

    paused = word_clock.read([{'word': w, 'start': s, 'end': s + .3} for w, s in (('The', 0), ('man', .4), ('reported', 2), ('a', 2.4), ('loss.', 2.8), ('Then', 3.4), ('Ann', 5), ('paid.', 5.4))])
    parts = thoughts(paused)
    check('a clip never starts after a pause inside a sentence', [paused[p[0]]['w'] for i, p in enumerate(parts) if opens_clean(paused, parts, i)] == ['The', 'Then', 'Ann'])

    split = word_clock.read([{'w': ' Go', 's': 0, 'e': .3}, {'w': ' to', 's': .3, 'e': .5}, {'w': ' x', 's': .5, 'e': .8}, {'w': '.ai.', 's': .8, 'e': 1.1}, {'w': ' Now', 's': 2, 'e': 2.2}])
    check('a split-off ending is joined to its word', [w['w'] for w in split] == ['Go', 'to', 'x.ai.', 'Now'] and split[2]['last_n'] == 4 and split[3]['n'] == 5)

    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        script = Path(tmp) / 'script.words.json'
        script.write_text(json.dumps([{'w': n, 'text': w['word']} for n, w in enumerate(raw)] + [{'w': len(raw), 'text': 'cut'}]))
        found = {'schema': SCHEMA, 'words_sha256': 'a', 'clips': clips}
        got = pick(found, best['clip'], 'It is one whole story with its own ending', words, 'a', script=script)
        gone = {w for r in got['edit']['remove'] for w in range(r['from_w'], r['to_w'] + 1)}
        left = ' '.join(w['word'] for n, w in enumerate(raw) if n not in gone)
        check('the ve edit keeps exactly the clip\'s words', left == best['words'])
        check('a word the long cut had already dropped stays out', len(raw) in gone)
        check('every removal says why, as the spec needs', all(len(r['why']) >= 3 for r in got['edit']['remove']))
        run = pick(found, '3-4', 'The two lines make one whole story', words, 'a', script=script)
        check('any run of lines can be taken', run['clip']['words'].startswith('Acme') and run['clip']['words'].endswith('too late.'))
        for name, args in {'lines past the end': (found, '3-99', 'It is one whole story here', words, 'a'), 'another clock': (found, best['clip'], 'It is one whole story here', words, 'b'),
                           'no reason': (found, best['clip'], 'good', words, 'a'), 'no such clip': (found, 99, 'It is one whole story here', words, 'a')}.items():
            try:
                pick(*args, script=script)
                check(f'{name} is refused', False)
            except word_clock.ClockError:
                pass
    return bad


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    sub = ap.add_subparsers(dest='cmd', required=True)
    f = sub.add_parser('find', help='shortlist the stretches that could stand alone')
    f.add_argument('--words', required=True)
    f.add_argument('--min', type=float, default=20)
    f.add_argument('--max', type=float, default=60)
    f.add_argument('--top', type=int, default=8)
    f.add_argument('--out', required=True, help='clips.json; the same words to read go beside it as .md')
    p = sub.add_parser('pick', help='turn one clip into the input of ve or snackable.py')
    p.add_argument('--clips', required=True)
    which = p.add_mutually_exclusive_group(required=True)
    which.add_argument('--clip', type=int)
    which.add_argument('--lines', metavar='FIRST-LAST')
    p.add_argument('--why', required=True)
    p.add_argument('--words', required=True)
    p.add_argument('--script', help="the piece's signed ve/script.words.json")
    p.add_argument('--master')
    p.add_argument('--manifest')
    p.add_argument('--out', required=True)
    sub.add_parser('self-test')
    a = ap.parse_args(argv)
    if a.cmd == 'self-test':
        bad = self_test()
        print('clip_finder self-test ' + ('FAILED:\n  ' + '\n  '.join(bad) if bad else 'passed'))
        return 1 if bad else 0
    if a.cmd == 'pick' and bool(a.script) == bool(a.master and a.manifest):
        ap.error('pick needs --script, or --master with --manifest')
    try:
        words, sha = word_clock.load(a.words), word_clock.sha256_file(a.words)
        if a.cmd == 'find':
            clips = find(words, a.min, a.max, a.top)
            Path(a.out).write_text(json.dumps({'schema': SCHEMA, 'words': str(a.words), 'words_sha256': sha, 'clips': clips}, indent=1) + '\n', encoding='utf-8')
            Path(a.out).with_suffix('.md').write_text(page(clips, lines(words)) + '\n', encoding='utf-8')
            print(f'clip_finder: {len(clips)} to read in {Path(a.out).with_suffix(".md")}' if clips else 'clip_finder: nothing in this cut stands alone at that length')
            return 0
        got = pick(json.loads(Path(a.clips).read_text(encoding='utf-8')), a.lines or a.clip, a.why, words, sha, script=a.script, master=a.master,
                   manifest=a.manifest, raw=json.loads(Path(a.words).read_text(encoding='utf-8')) if a.master else None)
        Path(a.out).write_text(json.dumps(got['plan'] if got['route'] == 'snackable' else got, indent=1) + '\n', encoding='utf-8')
        print(f'clip_finder: wrote {a.out} for ' + ('snackable.py render --plan' if got['route'] == 'snackable' else "the new tall cut's edit.remove in the spec"))
        return 0
    except Exception as error:  # noqa: BLE001
        if type(error).__name__ in ('ClockError', 'SnackError') or isinstance(error, (OSError, ValueError, KeyError, subprocess.CalledProcessError)):
            print(f'clip_finder: {error}', file=sys.stderr)
            return 1
        raise


if __name__ == '__main__':
    raise SystemExit(main())
