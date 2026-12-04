"""The clone gate's consumer (V02): a clone take krish-clone's gate report marks fail is refused at ve ingest and at
filing; with no report the gate is off. It never generates anything. No media, no network."""
from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from velib import clone_gate, filing  # noqa: E402

GOOD, BAD = 'a' * 64, 'b' * 64


def report(path: Path, takes) -> Path:
    path.write_text(json.dumps({'schema': 'krish-clone-gate/1', 'takes': takes}))
    return path


def spec(sha=BAD):
    return {'cuts': {'short': {'take': 'vo-1', 'aspect': '9:16'}},
            'assets': [{'id': 'vo-1', 'kind': 'voice', 'origin': 'generated', 'sha256': sha}]}


class CloneGateTest(unittest.TestCase):
    def test_off_without_a_report(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertIsNone(clone_gate.find(tmp))
            self.assertEqual(clone_gate.cut_problems(spec(), 'short', tmp), [])
            self.assertIn('off', clone_gate.status(None, BAD))

    def test_a_fail_is_refused_and_a_pass_or_an_unnamed_take_is_not(self):
        with tempfile.TemporaryDirectory() as tmp:
            report(Path(tmp) / clone_gate.REPORT_FILE, [
                {'sha256': GOOD, 'file': 'vo-1.wav', 'verdict': 'pass'},
                {'sha256': BAD.upper(), 'file': 'vo-2.wav', 'pass': False, 'reasons': ['speaker match 0.41 under 0.62']}])
            doc = clone_gate.find(tmp)
            self.assertIsNone(clone_gate.problem(doc, GOOD, 'take vo-1'))
            self.assertIsNone(clone_gate.problem(doc, 'c' * 64, 'take vo-3'))
            refused = clone_gate.problem(doc, BAD, 'take vo-2')
            self.assertIn('failed', refused)
            self.assertIn('speaker match 0.41', refused)
            self.assertIn('ungated', clone_gate.status(doc, 'c' * 64))
            self.assertEqual(clone_gate.cut_problems(spec(GOOD), 'short', tmp), [])
            problems = clone_gate.cut_problems(spec(BAD), 'short', tmp)
            self.assertEqual(len(problems), 1)
            self.assertTrue(problems[0].startswith('clone gate:'))

    def test_krish_clones_own_summary_is_read_unchanged(self):
        summary = {'format': 'krish-clone.gate-report/1', 'mode': 'takes', 'takes': 2, 'passed': 1,
                   'verdicts': {'vo-1.wav': 'fail', 'vo-2.wav': 'pass'},
                   'gated': [{'file': 'vo-1.wav', 'sha256': BAD, 'verdict': 'fail', 'reasons': ['identity']},
                             {'file': 'vo-2.wav', 'sha256': GOOD, 'verdict': 'pass', 'reasons': []}]}
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / clone_gate.REPORT_FILE
            path.write_text(json.dumps(summary))
            loaded = clone_gate.find(tmp)
            self.assertEqual(clone_gate.verdict(loaded, BAD)['reasons'], ['identity'])
            self.assertEqual(clone_gate.verdict(loaded, GOOD)['verdict'], 'pass')
            self.assertTrue(clone_gate.cut_problems(spec(BAD), 'short', tmp))
            self.assertEqual(clone_gate.cut_problems(spec(GOOD), 'short', tmp), [])
            del summary['gated']
            path.write_text(json.dumps(summary))
            with self.assertRaises(ValueError):
                clone_gate.find(tmp)

    def test_a_malformed_report_is_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'r.json'
            path.write_text(json.dumps({'schema': 'other', 'takes': []}))
            with self.assertRaises(ValueError):
                clone_gate.load(path)
            report(path, [{'sha256': 'short', 'verdict': 'pass'}])
            with self.assertRaises(ValueError):
                clone_gate.load(path)
            report(path, [{'sha256': GOOD, 'verdict': 'maybe'}])
            with self.assertRaises(ValueError):
                clone_gate.load(path)

    def test_filing_readiness_carries_the_gate(self):
        with tempfile.TemporaryDirectory() as tmp:
            report(Path(tmp) / clone_gate.REPORT_FILE, [{'sha256': BAD, 'verdict': 'fail'}])
            state = {'mechanical': [], 'design': [], 'video': 'v.mp4', 'digest': 'd'}
            with mock.patch('velib.packet.readiness', return_value=state):
                reasons, _video, _digest = filing.readiness(spec(BAD), 'short', Path(tmp))
                self.assertEqual(len(reasons), 1)
                self.assertIn('clone gate', reasons[0])
                reasons, _video, _digest = filing.readiness(spec(GOOD), 'short', Path(tmp))
                self.assertEqual(reasons, [])

    def test_his_own_take_is_never_gated(self):
        with tempfile.TemporaryDirectory() as tmp:
            report(Path(tmp) / clone_gate.REPORT_FILE, [{'sha256': BAD, 'verdict': 'fail'}])
            own = {'cuts': {'long': {'take': 'take-1'}}, 'assets': []}
            self.assertEqual(clone_gate.cut_problems(own, 'long', tmp), [])


if __name__ == '__main__':
    unittest.main()
