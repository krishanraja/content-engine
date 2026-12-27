"""The weekly package for krishanraja/growth-makeyourmindup, held to that repository's own code.

tests/fixtures/growth-week-package.json is what the board's route answers for a made-up week
(tests/control-plane/board-week-package.test.ts keeps it equal to the route's answer). The growth repository's checker
and planner run when GROWTH_CHECKOUT names a checkout of it; without one those tests are skipped and say so."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts' / 'post-pack'))
import growth_week_package as g  # noqa: E402

GROWTH = os.environ.get('GROWTH_CHECKOUT')
PACKAGE = ROOT / 'tests' / 'fixtures' / 'growth-week-package.json'


# Growth's own Sunday lane on its own stand-in for Control Center: the package goes in the way its job hands it over.
PLAN = '''
import hashlib, json, sys
from pathlib import Path
sys.path[:0] = [".", "tests"]
from test_run_weekplan import ROOT, StandIn, inventory_of, weekplan
data = Path(sys.argv[1]).read_bytes()
wake = {"schema": weekplan.SCHEMA, "week_of": json.loads(data)["week_of"], "package": {"url": "https://files.example/week.json?token=made-up", "sha256": hashlib.sha256(data).hexdigest()}}
with StandIn() as cc:
    cc.reports, cc.calls, cc.decisions = {}, [], []
    summary, code = weekplan.weekplan(wake, cc.client(), "2026-11-08T12:00:00Z", True, ROOT, inventory_of(0),
                                      out_path=Path(sys.argv[2]) / "payload.json", fetch_bytes=lambda url, cap: data)
print(json.dumps([code, summary]))
'''


@unittest.skipUnless(GROWTH, 'GROWTH_CHECKOUT names no checkout of krishanraja/growth-makeyourmindup')
class GrowthTakesIt(unittest.TestCase):
    def check(self, **change):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'package.json'
            path.write_text(json.dumps({**json.loads(PACKAGE.read_text(encoding='utf-8')), **change}), encoding='utf-8')
            return g.growth_check(path, GROWTH)

    def test_its_own_checker_takes_the_routes_answer_and_refuses_a_broken_one(self):
        ideas = json.loads(PACKAGE.read_text(encoding='utf-8'))['ideas']
        self.assertEqual(self.check(), [])
        self.assertEqual(self.check(ideas=[], mocks={'carousel-' + 'a' * 20: {'claim': 'Made up', 'mock_sha256': []}}), [])
        self.assertEqual(self.check(extra=1), ['growth refuses it: package_fields'])
        self.assertIn('growth refuses an idea', self.check(ideas=[{**ideas[2], 'source_date': '2026-01-01'}])[0])
        self.assertEqual(self.check(mocks={'meme-unknown': {'claim': 'Made up', 'mock_sha256': []}}), ['growth does not know a post by its name'])

    def test_its_planner_makes_the_week_from_the_routes_answer(self):
        with tempfile.TemporaryDirectory() as tmp:
            run = subprocess.run([sys.executable, '-c', PLAN, str(PACKAGE), tmp], cwd=GROWTH, capture_output=True, text=True, env={**os.environ, 'PYTHONDONTWRITEBYTECODE': '1'})
        self.assertEqual(run.returncode, 0, run.stderr[-2000:])
        code, said = json.loads(run.stdout.strip().splitlines()[-1])
        self.assertEqual((code, said['plan'], said['error']), (0, 'handed_off', None), said)
        # Three finished posts are ready, claim and files included; nothing the package lists is refused.
        self.assertEqual((said['concepts']['ready'], said['concepts']['refused'], said['concepts']['not_placed']), (3, 0, 0), said)


class Command(unittest.TestCase):
    def test_a_folder_that_is_not_a_growth_checkout_is_said_not_passed(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(g.main([str(PACKAGE), '--growth', tmp]), 2)


if __name__ == '__main__':
    unittest.main()
