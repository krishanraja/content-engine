"""ve coach (V03, a teleprompter coach that listens): a fake recogniser emits timed words, the tracker follows them through
the script line by line, flags skipped, fumbled and drifting lines as it leaves them, and the pass bar is measured. No
model, no media, no network."""
from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from velib import coach  # noqa: E402

SCRIPT = ('Most leaders buy the wrong model. They pay for power they never use. '
          'The fix is a simple test you can run this week. Ask three teams what they need. '
          'Then pick the cheapest model that passes.')


class FakeRecognizer:
    """Gives timed words a chunk at a time, as a streaming recogniser would: each word arrives 0.2 s after it ends."""
    name = 'fake'
    streaming = True

    def __init__(self, spoken: str, step: float = 0.3, start: float = 0.5, lag: float = 0.2):
        self.spoken, self.step, self.start, self.lag = spoken, step, start, lag

    def words(self, samples=None, rate=16000, chunk_s=0.1):
        t = self.start
        for word in self.spoken.split():
            yield {'text': word, 's': round(t, 3), 'e': round(t + 0.25, 3), 'at_s': round(t + 0.25 + self.lag, 3)}
            t += self.step


def tokens():
    return coach.script_lines_from_text(SCRIPT)


def verdicts(spoken: str) -> dict[int, str]:
    tracker = coach.follow(tokens(), FakeRecognizer(spoken).words())
    return {row['line']: row['verdict'] for row in tracker.log()}


class CoachTest(unittest.TestCase):
    def test_script_is_split_into_lines_at_sentence_ends(self):
        lines = coach.line_texts(tokens())
        self.assertEqual(len(lines), 5)
        self.assertEqual(lines[1], 'Most leaders buy the wrong model.')
        self.assertEqual(lines[5], 'Then pick the cheapest model that passes.')

    def test_a_clean_read_flags_nothing(self):
        self.assertEqual(set(verdicts(SCRIPT).values()), {'ok'})

    def test_a_skipped_line_is_flagged_skipped(self):
        spoken = SCRIPT.replace('They pay for power they never use. ', '')
        got = verdicts(spoken)
        self.assertEqual(got[2], 'skipped')
        self.assertEqual({n for n, v in got.items() if v != 'ok'}, {2})

    def test_a_restart_and_a_hesitation_are_fumbles(self):
        spoken = SCRIPT.replace('The fix is a simple test', 'The fix is a um simple simple test')
        self.assertEqual(verdicts(spoken)[3], 'fumbled')
        spoken = SCRIPT.replace('Ask three teams', 'Ask three Ask three teams')
        self.assertEqual(verdicts(spoken)[4], 'fumbled')

    def test_a_paraphrase_drifts(self):
        spoken = SCRIPT.replace('Then pick the cheapest model that passes.', 'Then pick the cheapest one that does the job.')
        got = verdicts(spoken)
        self.assertIn(got[5], ('drifting', 'fumbled'))
        self.assertEqual({n for n, v in got.items() if v != 'ok'}, {5})

    def test_a_line_is_flagged_the_moment_he_leaves_it(self):
        spoken = SCRIPT.replace('They pay for power they never use. ', '')
        flags = []
        tracker = coach.follow(tokens(), FakeRecognizer(spoken).words(), on_flag=flags.append)
        self.assertEqual([f['line'] for f in flags], [2])
        # Flagged when line 3 was first matched ("The" is too common to move the cursor that far; "fix" does), not at the
        # end of the take.
        first_of_three = next(w for w in FakeRecognizer(spoken).words() if w['text'] == 'fix')
        self.assertEqual(flags[0]['at_s'], first_of_three['at_s'])
        self.assertEqual(tracker.flags, flags)

    def test_a_common_word_far_ahead_does_not_move_the_cursor(self):
        # "the" appears later in the script; heard as an aside it must not skip lines.
        spoken = SCRIPT.replace('Most leaders buy', 'Most leaders the buy')
        self.assertEqual(verdicts(spoken)[2], 'ok')

    def test_evaluate_measures_the_pass_bar(self):
        ev = coach.evaluate({2, 4}, {2, 3}, duration_s=120, processing_s=30)
        self.assertEqual(ev['recall'], 0.5)
        self.assertEqual(ev['false_alarms'], [4])
        self.assertEqual(ev['false_alarms_per_min'], 0.5)
        self.assertEqual(ev['rtf'], 0.25)
        self.assertFalse(ev['checks']['recall'])
        self.assertTrue(ev['checks']['false_alarms_per_min'])
        self.assertTrue(ev['checks']['rtf'])
        self.assertFalse(ev['passes'])
        self.assertTrue(coach.evaluate({2, 3}, {2, 3}, duration_s=60, processing_s=10)['passes'])
        self.assertFalse(coach.evaluate(set(), set(), duration_s=60, processing_s=40)['passes'])  # too slow

    def test_run_writes_an_advisory_take_log_bound_to_the_media_and_script(self):
        spoken = SCRIPT.replace('They pay for power they never use. ', '')
        ticks = iter([0.0, 3.0])
        result = coach.run(tokens(), FakeRecognizer(spoken), duration_s=12.0, clock=lambda: next(ticks))
        self.assertEqual(result['rtf'], 0.25)
        doc = coach.report(result, take='take-1', media_sha256='a' * 64, script_file='script.txt', script_sha256='b' * 64,
                           truth={2}, truth_source='labels')
        self.assertTrue(doc['advisory'])
        self.assertEqual(doc['counts']['skipped'], 1)
        self.assertEqual(doc['evaluation']['recall'], 1.0)
        with tempfile.TemporaryDirectory() as tmp:
            json_path, md_path = coach.write(doc, tmp)
            self.assertEqual(json.loads(json_path.read_text())['schema'], coach.SCHEMA)
            self.assertIn('| 2 | skipped |', md_path.read_text())

    def test_the_record_recognizer_reads_the_take_clock(self):
        words = [{'i': i, 'text': w, 'onset_s': i * 0.3, 'end_s': i * 0.3 + 0.25} for i, w in enumerate(SCRIPT.split())]
        record = {'aligners': {'a': {'name': 'torchaudio:mms-fa', 'words': words}}}
        rec = coach.recognizer('record', record=record)
        self.assertEqual(rec.name, 'record:torchaudio:mms-fa')
        self.assertEqual(set(coach.flagged_lines(coach.follow(tokens(), rec.words()).log())), set())

    def test_labels_and_signed_words(self):
        with tempfile.TemporaryDirectory() as tmp:
            labels = Path(tmp) / 'labels.json'
            labels.write_text(json.dumps({'lines': [2, 5]}))
            self.assertEqual(coach.load_labels(labels), {2, 5})
            labels.write_text(json.dumps(['x']))
            with self.assertRaises(ValueError):
                coach.load_labels(labels)
            signed = Path(tmp) / 'script.words.json'
            signed.write_text(json.dumps({'words': [{'w': i, 'word': w} for i, w in enumerate(SCRIPT.split())]}))
            toks, sha = coach.load_script(signed)
            self.assertEqual(len(coach.line_texts(toks)), 5)
            self.assertEqual(len(sha), 64)

    def test_sherpa_pieces_become_words(self):
        words = coach.tokens_to_words(['▁MO', 'ST', '▁LEAD', 'ERS'], [0.0, 0.1, 0.4, 0.5], offset=2.0)
        self.assertEqual([w['text'] for w in words], ['MOST', 'LEADERS'])
        self.assertEqual(words[0]['s'], 2.0)
        self.assertLessEqual(words[0]['e'], words[1]['s'])

    def test_sherpa_needs_its_model_folder(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError):
                coach.model_files(tmp)
            for name in ('tokens.txt', 'encoder-epoch-99.onnx', 'encoder-epoch-99.int8.onnx', 'decoder.onnx', 'joiner.onnx'):
                (Path(tmp) / name).write_text('')
            self.assertEqual(coach.model_files(tmp)['encoder'].name, 'encoder-epoch-99.int8.onnx')

    def test_auto_falls_back_to_whisper_without_sherpa(self):
        rec = coach.recognizer('auto', model_dir=None, whisper='tiny')
        self.assertEqual(rec.name, 'whisper:tiny')
        self.assertFalse(rec.streaming)


if __name__ == '__main__':
    unittest.main()
