"""The transcript editor and the Shorts finder, on a made recording whose every word is its own tone.

Each word is a tone of its own pitch, so the finished file's sound says which words are in it and whether each is whole.
Started by tests/word-editor.test.ts."""
import array
import json
import math
import subprocess
import sys
import tempfile
import unittest
import wave
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'scripts' / 'quick-edit')]
import clip_finder  # noqa: E402
import word_clock  # noqa: E402
import word_editor  # noqa: E402

RATE = 48000
# (word, start, end). "tight" runs into "joined" with 20 ms between them: no clean gap.
WORDS = [('Sorry', .5, .8), ('We', 1.3, 1.6), ('um', 2.0, 2.3), ('sell', 2.7, 3.0), ('tight', 3.4, 3.7), ('joined', 3.72, 4.0),
         ('tools.', 4.4, 4.7), ('Good.', 6.7, 7.0), ('Bye', 7.4, 7.7)]
TONES = [400 + 170 * i for i in range(len(WORDS))]


def make_take(folder: Path) -> Path:
    sound = array.array('h', [0]) * int(RATE * 8.4)
    for (_, s, e), hz in zip(WORDS, TONES):
        for n in range(int(s * RATE), int(e * RATE)):
            sound[n] = int(9000 * math.sin(2 * math.pi * hz * n / RATE))
    with wave.open(str(folder / 'a.wav'), 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(RATE); w.writeframes(sound.tobytes())
    take = folder / 'take.mov'
    subprocess.run(['ffmpeg', '-y', '-v', 'error', '-f', 'lavfi', '-i', 'testsrc2=size=160x90:rate=30:duration=8.4', '-i', str(folder / 'a.wav'),
                    '-c:v', 'libx264', '-preset', 'ultrafast', '-c:a', 'pcm_s16le', '-shortest', str(take)], check=True)
    return take


def heard(path: Path) -> dict:
    """Seconds of each word's tone in a file, by Goertzel over 20 ms steps."""
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', str(path), '-ac', '1', '-ar', '8000', '-f', 's16le', '-'], capture_output=True, check=True).stdout
    samples, out = array.array('h', raw), {w: 0.0 for w, _, _ in WORDS}
    for at in range(0, len(samples) - 160, 160):
        part = samples[at:at + 160]
        for (word, _, _), hz in zip(WORDS, TONES):
            k, x, y = 2 * math.cos(2 * math.pi * hz / 8000), 0.0, 0.0
            for v in part:
                x, y = v + k * x - y, x
            if math.sqrt(max(0, x * x + y * y - k * x * y)) / 80 > 3500:
                out[word] += 0.02
    return out


class WordEditor(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.dir = Path(cls.tmp.name)
        cls.take = make_take(cls.dir)
        cls.clock = cls.dir / 'clock.json'
        cls.clock.write_text(json.dumps({'words': [{'w': ' ' + w, 's': s, 'e': e} for w, s, e in WORDS]}))
        cls.words, cls.sha = word_clock.load(cls.clock), word_clock.sha256_file(cls.clock)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def edit(self, *runs, pauses=False):
        return {'schema': word_editor.SCHEMA, 'clock_sha256': self.sha, 'shorten_pauses': pauses,
                'struck': [{'from': a, 'to': b, 'words': ' '.join(w['w'] for w in self.words[a:b + 1])} for a, b in runs]}

    def cut(self, name, *runs, pauses=False):
        out = self.dir / f'{name}.mov'
        file = self.dir / f'{name}.json'
        file.write_text(json.dumps(self.edit(*runs, pauses=pauses)))
        done = subprocess.run([sys.executable, str(ROOT / 'scripts/quick-edit/word_editor.py'), 'apply', '--edit', str(file), '--clock-a', str(self.clock),
                               '--clock-b', str(self.clock), '--take', str(self.take), '--out', str(out)], capture_output=True, text=True)
        return done, out

    def test_struck_words_are_gone_and_every_other_word_is_whole(self):
        done, out = self.cut('all', (0, 0), (2, 2), (8, 8), pauses=True)   # the first word, a filler, the last word
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertIn('3 of 3 struck runs cut', done.stdout)
        got = heard(out)
        for word, s, e in WORDS:
            if word in ('Sorry', 'um', 'Bye'):
                self.assertEqual(got[word], 0, f'{word} is still heard')
            else:
                self.assertGreaterEqual(got[word], e - s - 0.05, f'{word} was clipped')
        length = float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', str(out)], capture_output=True, text=True).stdout)
        self.assertLess(length, 5.2)   # the two second pause went too

    def test_a_word_with_no_clean_gap_stays_whole_and_is_named(self):
        done, out = self.cut('tight', (4, 4))
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertIn('STILL IN, no clean gap beside it: "tight"', done.stdout)
        self.assertGreaterEqual(heard(out)['tight'], 0.25)

    def test_an_edit_that_does_not_match_the_transcript_is_refused(self):
        good = self.edit((2, 2))
        self.assertEqual(word_editor.read_edit(good, self.words, self.sha), [(2, 2)])
        for bad in ({**good, 'clock_sha256': 'x'}, {**good, 'struck': [{'from': 2, 'to': 2, 'words': 'sell'}]}, self.edit(), self.edit((0, 8)),
                    {**good, 'struck': good['struck'] * 2}, {**good, 'struck': [{'from': 2, 'to': 99, 'words': 'um'}]}, {}):
            with self.assertRaises(word_clock.ClockError):
                word_editor.read_edit(bad, self.words, self.sha)

    def test_the_page_marks_fillers_false_starts_and_unclean_gaps(self):
        said = 'We went to the. We went to the shop um today.'.replace('the. ', 'the ').split()
        words = word_clock.read([{'word': w, 'start': n * .5, 'end': n * .5 + (.49 if w == 'shop' else .3)} for n, w in enumerate(said)])
        data = word_editor.page_data(words, words, 'x', '</script><b>')
        self.assertEqual(data['restarts'], [[0, 1, 2, 3]])
        self.assertEqual([said[i] for r in data['fillers'] for i in r], ['um'])
        self.assertFalse(data['words'][said.index('um')]['clean'])
        self.assertEqual(word_editor.page(data).count('</script>'), 2)

    def test_a_cut_on_ve_gets_its_whole_removal_list(self):
        words = word_clock.read([{'w': n, 'word': w, 'onset_s': n, 'end_s': n + .5} for n, w in ((0, 'One'), (1, 'two'), (3, 'four'), (4, 'five.'))])
        got = word_editor.ve_edit(words, [(1, 1)], 6)['remove']
        self.assertEqual([(r['from_w'], r['to_w']) for r in got], [(1, 2), (5, 5)])

    def test_the_board_gets_the_editor_and_gives_his_edit_back(self):
        store = []

        def call(method, path, body):
            if method == 'POST':
                store.append({**body, 'id': f'm{len(store)}', 'key': body['material_key'], 'added_by': body['by'], 'source': body.get('src', 'session'), 'at': f'2026-12-31T00:00:{len(store):02d}Z'})
                return 201, json.dumps({'ok': True, 'material': {'id': store[-1]['id']}})
            if 'op=read' in path:
                return 200, json.dumps({'content': next(m['content'] for m in store if m['id'] == path.split('id=')[1])})
            return 200, json.dumps({'materials': [{k: m[k] for k in ('id', 'key', 'added_by', 'source', 'at')} for m in store]})
        with tempfile.TemporaryDirectory() as tmp:
            clock = Path(tmp) / 'take.words.json'
            clock.write_text(json.dumps({'words': [{'w': w, 's': s, 'e': e} for w, s, e in WORDS]}), encoding='utf-8')
            sha = word_clock.sha256_file(clock)
            word_editor.file_on_piece('AB', 'long', clock, call, 'Place takes')
            self.assertEqual([(m['role'], m['kind'], m['key'], m['piece_id']) for m in store],
                             [('word_clock', 'file', f'word-clock:long:{sha[:16]}', 'ab'), ('word_editor', 'file', f'word-editor:long:{sha[:16]}', 'ab')])
            with self.assertRaises(word_clock.ClockError):
                word_editor.fetch('ab', 'long', tmp, call)
            edit = {'schema': word_editor.SCHEMA, 'clock_sha256': sha, 'struck': [{'from': 2, 'to': 2, 'words': 'um'}]}
            filed = {'material_key': f'word-edit:long:{sha[:16]}', 'content': json.dumps(edit)}
            call('POST', '', {**filed, 'by': 'Claude Code'})
            call('POST', '', {**filed, 'by': 'Krish'})
            with self.assertRaises(word_clock.ClockError):  # an edit a session filed is not his
                word_editor.fetch('ab', 'long', tmp, call)
            call('POST', '', {**filed, 'by': 'Krish', 'src': 'board'})
            self.assertEqual(word_editor.fetch('ab', 'long', Path(tmp) / 'got', call), {'runs': [(2, 2)], 'struck': ['um']})
            self.assertEqual(word_clock.sha256_file(Path(tmp) / 'got' / 'clock.json'), sha)

    def test_finder(self):
        self.assertEqual(clip_finder.self_test(), [])

    def test_a_wide_master_is_not_tall(self):
        self.assertFalse(clip_finder.tall(self.take))


if __name__ == '__main__':
    unittest.main()
