#!/usr/bin/env python3
"""word_editor: edit a recording by striking words out of its transcript.

Krish, 2026-12-30, on Concat's "edit a video by its words": "Can you integrate the last two capabilities into my
engine?"

    python3 scripts/quick-edit/word_editor.py page --clock-a A.json [--clock-b B.json] [--script SCRIPT.md] --name NAME --out edit.html
    python3 scripts/quick-edit/word_editor.py apply --edit NAME.word-edit.json --clock-a A.json --clock-b B.json --take TAKE --out OUT.mov [--plan-only]
    python3 scripts/quick-edit/word_editor.py apply --edit NAME.word-edit.json --clock-a words.CUT.json --script-words script.words.json --out edit.json

page writes one file that opens in any browser with no network. He opens the recording in it (it never leaves his
computer), strikes words, false starts, fillers and long pauses, hears the edit play, and saves a small edit file.
A clock is any word clock word_clock.py reads; a ve take record holds both, so give it as --clock-a and --clock-b.
With both clocks a cut that would land too close to a word shows in yellow before he saves.

apply with --take gives the edit to scripts/post-pack/edit_cut.py, whose rules are unchanged: a join sits only in a
quiet gap both clocks agree on, and one that cannot is left in and named here, never forced. The cut must then be
transcribed afresh before captions or cues are timed on it, and heard against its words.
apply with --script-words writes the spec's cuts.<cut>.edit.remove instead, for a cut ve already conformed.
Every edit is his: a session never strikes a word on this page for him.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / 'post-pack')]
import edit_cut  # noqa: E402
import edit_pass  # noqa: E402
import word_clock  # noqa: E402

SCHEMA = 'content-engine-word-edit/1'
FILLERS = {'um', 'uh', 'er', 'erm', 'uhm', 'umm', 'hmm', 'mm', 'ah'}
ClockError = word_clock.ClockError


def pairs(words) -> list[dict]:
    """The words as edit_cut and edit_pass read them."""
    return [{'word': w['w'], 'start': w['s'], 'end': w['e']} for w in words]


def page_data(words, other, sha, name, script=None) -> dict:
    a, b = pairs(words), pairs(other) if other else None
    timed = [{**w, 'n': edit_pass.norm(w['word'])} for w in a]
    drop, _ = edit_pass.find_restarts(timed, script)
    restarts = []
    for i in sorted(drop):
        if restarts and restarts[-1][-1] == i - 1:
            restarts[-1].append(i)
        else:
            restarts.append([i])
    out = []
    for i, w in enumerate(words):
        clean = i == 0 or (words[i]['s'] - words[i - 1]['e'] >= 0.14 if b is None else
                           edit_cut.gap_between(a, b, a[i - 1]['end'], a[i]['start']) is not None)
        out.append({'w': w['w'], 's': round(w['s'], 3), 'e': round(w['e'], 3), 'clean': clean,
                    'stop': bool(edit_pass.SENTENCE_END.search(w['w']))})
    return {'name': name, 'clock_sha256': sha, 'words': out, 'fillers': [[i] for i, w in enumerate(timed) if w['n'] in FILLERS],
            'restarts': restarts, 'pause': edit_pass.SILENCE, 'breath': edit_pass.BREATH, 'last_s': out[-1]['e']}


def page(data: dict) -> str:
    text = json.dumps(data, ensure_ascii=False).replace('<', '\\u003c').replace('\u2028', '\\u2028').replace('\u2029', '\\u2029')
    return (HERE / 'word_editor.html').read_text(encoding='utf-8').replace('__DATA__', text)


def read_edit(edit: dict, words, sha: str) -> list[tuple[int, int]]:
    """The struck runs, each checked against the words it says it strikes."""
    if not isinstance(edit, dict) or edit.get('schema') != SCHEMA:
        raise ClockError('this is not an edit saved by the transcript editor')
    if edit.get('clock_sha256') != sha:
        raise ClockError('this edit was made on a different transcript: make the page again from this clock')
    runs, end = [], -1
    for r in edit.get('struck') or []:
        a, b = r.get('from'), r.get('to')
        if type(a) is not int or type(b) is not int or not end < a <= b < len(words):
            raise ClockError('the struck words are out of order or outside the transcript')
        if ' '.join(w['w'] for w in words[a:b + 1]) != r.get('words'):
            raise ClockError(f'the edit says it strikes "{r.get("words")}", and the transcript has other words there')
        runs.append((a, b))
        end = b
    if not runs and edit.get('shorten_pauses') is not True:
        raise ClockError('nothing was struck')
    if sum(b - a + 1 for a, b in runs) == len(words):
        raise ClockError('every word was struck: nothing would be left')
    return runs


def keep_spans(words, shorten: bool) -> list[list[float]]:
    spans = [[words[0]['s'], words[0]['e']]]
    for w in words[1:]:
        if shorten and w['s'] - spans[-1][1] > edit_pass.SILENCE:
            spans.append([w['s'], w['e']])
        else:
            spans[-1][1] = w['e']
    return spans


def cut_take(take, words, other, runs, shorten, out, plan_only=False) -> dict:
    """Run edit_cut and return its report, with every struck run it could not cut cleanly under not_cut."""
    with tempfile.TemporaryDirectory() as tmp:
        files = {}
        for name, value in {'keep': {'keep': keep_spans(words, shorten)}, 'a': {'words': pairs(words)}, 'b': {'words': pairs(other)}}.items():
            files[name] = Path(tmp) / f'{name}.json'
            files[name].write_text(json.dumps(value), encoding='utf-8')
        cmd = [sys.executable, str(HERE.parent / 'post-pack' / 'edit_cut.py'), str(take), '--edit', str(files['keep']),
               '--clock-a', str(files['a']), '--clock-b', str(files['b']), '--out', str(out)]
        for a, b in runs:
            said = ' '.join(w['w'] for w in words[a:b + 1])
            cmd += ['--remove', f'{words[a]["s"]}-{words[b]["e"]}:struck in the transcript editor: {said[:200]}']
        done = subprocess.run(cmd + (['--plan-only'] if plan_only else []), capture_output=True, text=True)
        if done.returncode:
            raise ClockError((done.stderr or done.stdout).strip()[-600:])
    report = json.loads(Path(out).with_suffix('.edit-cut.json').read_text(encoding='utf-8'))
    segments = report['segments']
    report['not_cut'] = [' '.join(w['w'] for w in words[a:b + 1]) for a, b in runs
                         if any(s['in_s'] < words[b]['e'] - 0.01 and s['out_s'] > words[a]['s'] + 0.01 for s in segments)]
    return report


def ve_edit(words, runs, length: int) -> dict:
    struck = {i for a, b in runs for i in range(a, b + 1)}
    if any(w['script_w'] is None for w in words):
        raise ClockError("this clock does not carry the signed script's word numbers: use ve's words.<cut>.json")
    return {'remove': word_clock.remove_ranges([w['script_w'] for i, w in enumerate(words) if i not in struck], length,
                                               'struck by Krish in the transcript editor, or already out of this cut')}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    sub = ap.add_subparsers(dest='cmd', required=True)
    p = sub.add_parser('page', help='write the transcript editor for one recording')
    p.add_argument('--clock-a', required=True)
    p.add_argument('--clock-b')
    p.add_argument('--script', help='the approved words, so a phrase the script says twice is not called a false start')
    p.add_argument('--name', required=True)
    p.add_argument('--out', required=True)
    c = sub.add_parser('apply', help='make the cut he saved')
    c.add_argument('--edit', required=True)
    c.add_argument('--clock-a', required=True)
    c.add_argument('--clock-b')
    c.add_argument('--take')
    c.add_argument('--script-words')
    c.add_argument('--out', required=True)
    c.add_argument('--plan-only', action='store_true')
    a = ap.parse_args(argv)
    if a.cmd == 'apply' and bool(a.script_words) == bool(a.take and a.clock_b):
        ap.error('apply needs --take with --clock-b, or --script-words')
    try:
        words, sha = word_clock.load(a.clock_a), word_clock.sha256_file(a.clock_a)
        other = word_clock.load(a.clock_b, 'b') if a.clock_b else None
        if a.cmd == 'page':
            script = Path(a.script).read_text(encoding='utf-8') if a.script else None
            Path(a.out).write_text(page(page_data(words, other, sha, a.name, script)), encoding='utf-8')
            print(f'word_editor: wrote {a.out}' + ('' if other else ' (one clock: the yellow warnings are a guess, and a take needs both to be cut)'))
            return 0
        edit = json.loads(Path(a.edit).read_text(encoding='utf-8'))
        runs = read_edit(edit, words, sha)
        if a.script_words:
            if edit.get('shorten_pauses'):
                print('word_editor: long pauses are the spec\'s cuts.<cut>.edit.pauses, with his words; set it there', file=sys.stderr)
            Path(a.out).write_text(json.dumps(ve_edit(words, runs, word_clock.script_length(a.script_words)), indent=1) + '\n', encoding='utf-8')
            print(f'word_editor: wrote {a.out}, the cut\'s whole edit.remove')
            return 0
        report = cut_take(a.take, words, other, runs, edit.get('shorten_pauses') is True, a.out, a.plan_only)
        print(f'word_editor: {len(runs) - len(report["not_cut"])} of {len(runs)} struck runs cut, {report["final_s"]:.1f} s' + (' (plan only)' if a.plan_only else f' -> {a.out}'))
        for said in report['not_cut']:
            print(f'  STILL IN, no clean gap beside it: "{said}"')
        return 0
    except (ClockError, OSError, ValueError, KeyError) as error:
        print(f'word_editor: {error}', file=sys.stderr)
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
