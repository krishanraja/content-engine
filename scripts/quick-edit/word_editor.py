#!/usr/bin/env python3
"""word_editor: edit a recording by striking words out of its transcript.

Krish, 2026-12-30, on Concat's "edit a video by its words": "Can you integrate the last two capabilities into my
engine?"

    python3 scripts/quick-edit/word_editor.py page --clock-a A.json [--clock-b B.json] [--script SCRIPT.md] --name NAME --out edit.html
    python3 scripts/quick-edit/word_editor.py apply --edit NAME.word-edit.json --clock-a A.json --clock-b B.json --take TAKE --out OUT.mov [--plan-only]
    python3 scripts/quick-edit/word_editor.py file PIECE --cut long --clock-a A.json [--script SCRIPT.md]
    python3 scripts/quick-edit/word_editor.py fetch PIECE --cut long --out DIR
    python3 scripts/quick-edit/word_editor.py apply --edit NAME.word-edit.json --clock-a words.CUT.json --script-words script.words.json --out edit.json

page writes one file that opens in any browser with no network. He opens the recording in it (it never leaves his
computer), strikes words, false starts, fillers and long pauses, hears the edit play, and saves a small edit file.
A clock is any word clock word_clock.py reads; a ve take record holds both, so give it as --clock-a and --clock-b.
With both clocks a cut that would land too close to a word shows in yellow before he saves.

apply with --take gives the edit to scripts/post-pack/edit_cut.py, whose rules are unchanged: a join sits only in a
quiet gap both clocks agree on, and one that cannot is left in and named here, never forced. The cut must then be
transcribed afresh before captions or cues are timed on it, and heard against its words.
apply with --script-words writes the spec's cuts.<cut>.edit.remove instead, for a cut ve already conformed.
file puts a recording's clock and its page on the piece, which is what the Edit by words button on the board opens (the
take-placing job runs it for every new take). fetch reads back the edit he saved there, with the clock it was made on.
Every edit is his: a session never strikes a word on this page for him.
"""
from __future__ import annotations

import argparse
import hashlib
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


LABEL = {'long': 'Long video', 'short': 'Short video', 'feature': '15-minute video'}
STORE = '/api/content-ideas/store'


def key(kind: str, cut: str, sha: str) -> str:
    """The key the clock, the page and his edit share (apps/control-plane/api/board/_wordEdits.ts reads it)."""
    return f'{kind}:{cut}:{sha[:16]}'


def file_on_piece(piece: str, cut: str, clock, call, by: str, script: str | None = None, other=None) -> dict:
    """File one recording's clock and its editor page on the piece. call(method, path, body) is the engine's."""
    raw = Path(clock).read_bytes()
    sha, words = hashlib.sha256(raw).hexdigest(), word_clock.load(clock)
    html = page(page_data(words, word_clock.load(other, 'b') if other else None, sha, LABEL[cut], script))
    filed = {}
    for role, title, content in (('word_clock', f'The words and their times: {LABEL[cut]}', raw.decode('utf-8')), ('word_editor', f'Edit by words: {LABEL[cut]}', html)):
        status, text = call('POST', f'{STORE}?op=text', {'piece_id': piece.lower(), 'kind': 'file', 'role': role, 'title': title, 'content': content, 'by': by,
                                                         'material_key': key(role.replace('_', '-'), cut, sha)})
        answer = json.loads(text) if isinstance(text, str) and text else text or {}
        if status not in (200, 201) or not (answer.get('material') or {}).get('id'):
            raise ClockError(f'the board did not take the {role.replace("_", " ")} ({status}: {str(answer.get("error"))[:120]})')
        filed[role] = answer['material']['id']
    return filed


def fetch(piece: str, cut: str, out, call) -> dict:
    """His newest saved edit of this cut's newest recording, and the clock it was made on, byte for byte."""
    def get(path):
        status, text = call('GET', path, None)
        answer = json.loads(text) if isinstance(text, str) and text else text or {}
        if status != 200:
            raise ClockError(f'the board could not be read ({status}: {str(answer.get("error"))[:120]})')
        return answer
    rows = sorted(get(f'{STORE}?piece={piece.lower()}').get('materials') or [], key=lambda m: str(m.get('at') or ''), reverse=True)
    editor = next((m for m in rows if str(m.get('key')).startswith(f'word-editor:{cut}:')), None)
    if not editor:
        raise ClockError(f'no {cut} recording on this piece has an editor')
    tail = editor['key'].split(':', 1)[1]
    edit = next((m for m in rows if m.get('key') == f'word-edit:{tail}' and m.get('added_by') == 'Krish' and m.get('source') == 'board'), None)
    clock = next((m for m in rows if m.get('key') == f'word-clock:{tail}'), None)
    if not edit or not clock:
        raise ClockError(f'Krish has saved no edit of the newest {cut} recording' if not edit else 'the clock this edit was made on is not on the piece')
    folder = Path(out)
    folder.mkdir(parents=True, exist_ok=True)
    for name, m in (('edit.json', edit), ('clock.json', clock)):
        (folder / name).write_bytes(str(get(f'{STORE}?op=read&id={m["id"]}').get('content') or '').encode('utf-8'))
    words = word_clock.load(folder / 'clock.json')
    runs = read_edit(json.loads((folder / 'edit.json').read_text(encoding='utf-8')), words, word_clock.sha256_file(folder / 'clock.json'))
    return {'runs': runs, 'struck': [' '.join(w['w'] for w in words[a:b + 1]) for a, b in runs]}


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
    f = sub.add_parser('file', help='put a recording\'s words and its editor on the piece, for the Edit by words button')
    f.add_argument('piece')
    f.add_argument('--cut', required=True, choices=list(LABEL))
    f.add_argument('--clock-a', required=True)
    f.add_argument('--clock-b')
    f.add_argument('--script')
    f.add_argument('--by', default='Claude Code')
    g = sub.add_parser('fetch', help='read back the edit he saved on the board')
    g.add_argument('piece')
    g.add_argument('--cut', required=True, choices=list(LABEL))
    g.add_argument('--out', required=True)
    a = ap.parse_args(argv)
    if a.cmd == 'apply' and bool(a.script_words) == bool(a.take and a.clock_b):
        ap.error('apply needs --take with --clock-b, or --script-words')
    try:
        if a.cmd in ('file', 'fetch'):
            import making  # noqa: PLC0415  the engine's own call, with its key
            if a.cmd == 'file':
                script = Path(a.script).read_text(encoding='utf-8') if a.script else None
                filed = file_on_piece(a.piece, a.cut, a.clock_a, making._engine_call, a.by, script, a.clock_b)
                print(f'word_editor: on the piece, so its card shows Edit by words ({filed["word_editor"]})')
            else:
                got = fetch(a.piece, a.cut, a.out, making._engine_call)
                print(f'word_editor: his edit is in {a.out} (edit.json, clock.json). He struck:')
                for said in got['struck']:
                    print(f'  "{said}"')
            return 0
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
