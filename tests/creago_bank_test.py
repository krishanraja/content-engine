"""Creago's styles sit in the motion bank like every house style (Krish, 2026-12-03: "can we include this in our bank to
select from? It might be a slightly different backend but the front end experience should be uniform"). Only the renderer
differs: a Creago style is drawn on the one home computer with the Creago client, and waits as Coming soon until that
computer is registered in config/ve/tools.json."""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
sys.path.insert(0, str(ROOT / 'scripts' / 've'))
sys.path.insert(0, str(ROOT / 'scripts' / 'post-pack'))
import creago_bank  # noqa: E402
import creative_direction as cd  # noqa: E402
from velib import cards, compile as ve_compile, lint  # noqa: E402

STYLES = json.loads((ROOT / 'config' / 'style-references.json').read_text(encoding='utf-8'))
SNAPSHOT = json.loads((ROOT / 'config' / 've' / 'creago-styles.json').read_text(encoding='utf-8'))
TOOLS = json.loads((ROOT / 'config' / 've' / 'tools.json').read_text(encoding='utf-8'))


def tools_with(host):
    t = json.loads(json.dumps(TOOLS))
    t['tools']['creago']['host'] = host
    return t


class CreagoBank(unittest.TestCase):
    def test_the_bank_matches_the_snapshot_and_the_host(self):
        self.assertEqual(creago_bank.problems(STYLES, SNAPSHOT, TOOLS), [])

    def test_every_curated_style_is_an_ordinary_motion_entry_with_its_credit(self):
        creago = [m for m in STYLES['bank'] if m.get('renderer') == 'creago']
        self.assertEqual([m['creago_id'] for m in creago], SNAPSHOT['curated'])
        for m in creago:
            self.assertRegex(m['id'], r'^creago-c\d{3}$')
            self.assertEqual(m['layer'], 'motion')
            self.assertTrue(m['credit']['url'].startswith('https://'))
            self.assertTrue(m['credit']['maker'] and m['how'] and m['rules'] and m['avoid'] and m['point_types'])
            self.assertTrue(set(m['point_types']) <= set(STYLES['motion_point_types']))

    def test_import_keeps_house_entries_byte_for_byte_and_his_verdicts(self):
        text = (ROOT / 'config' / 'style-references.json').read_text(encoding='utf-8')
        data = json.loads(text)
        self.assertEqual(creago_bank.write_text(text, creago_bank.built_bank(data, SNAPSHOT, False)), text)
        liked = json.loads(text)
        target = next(m for m in liked['bank'] if m.get('renderer') == 'creago')
        target['krish_verdict'] = 'liked'
        rebuilt = creago_bank.built_bank(liked, SNAPSHOT, True)
        again = next(m for m in rebuilt['bank'] if m['id'] == target['id'])
        self.assertEqual(again['krish_verdict'], 'liked')
        self.assertEqual(again['ve_route'], ['creago'])
        house = [m for m in data['bank'] if m.get('renderer') != 'creago']
        self.assertEqual([m for m in rebuilt['bank'] if m.get('renderer') != 'creago'], house)

    def test_a_changed_host_is_caught_until_import_runs(self):
        self.assertTrue(creago_bank.problems(STYLES, SNAPSHOT, tools_with('krish-studio')))


class CreagoRoute(unittest.TestCase):
    waiting = {'renderer': 'creago', 've_route': ['creago', 'needs_host'], 'formats': ['short_video'],
               'point_types': ['mechanism'], 'fits': 'often', 'krish_verdict': 'liked'}
    hosted = {**waiting, 've_route': ['creago']}

    def test_drawn_only_once_its_home_computer_is_registered(self):
        self.assertEqual(cd.drawn_by(self.waiting, set()), [])
        self.assertEqual(cd.drawn_by(self.hosted, set()), ['creago'])
        ranked = dict((m, why) for m, _s, why in cd.pick_motion(['mechanism'], 'short_video', modules={'a': self.waiting, 'b': self.hosted}))
        self.assertIn('Creago home computer', ranked['a'])
        self.assertIn('drawn by creago', ranked['b'])

    def test_lint_refuses_a_creago_style_with_no_host(self):
        creago = next(m for m in STYLES['bank'] if m.get('renderer') == 'creago')
        found = lint.motion_not_drawable({'style': {'motion': {'module': creago['id'], 'reason': 'test'}}})
        if 'needs_host' in creago['ve_route']:
            self.assertTrue(found and 'Creago' in found[0])
        else:
            self.assertEqual(found, [])

    def test_compile_carries_the_creago_style_and_no_profile(self):
        creago = next(m for m in STYLES['bank'] if m.get('renderer') == 'creago')
        props = ve_compile.motion_props({'style': {'motion': {'module': creago['id'], 'reason': 'test'}}})
        self.assertEqual(props, {'style': creago['id'], 'renderer': 'creago', 'creago_id': creago['creago_id']})

    def test_a_card_names_the_creago_style_its_credit_and_the_house_rules(self):
        creago = next(m for m in STYLES['bank'] if m.get('renderer') == 'creago')
        text = cards.motion_section(creago['id'])
        self.assertIn(f'## Motion style: {creago["name"]} ({creago["id"]}', text)
        self.assertIn(f'Creago style {creago["creago_id"]}', text)
        self.assertIn(creago['credit']['url'], text)
        self.assertIn('never in the cloud', text)
        house = cards.motion_section('swiss-kinetic-type')
        self.assertNotIn('Creago', house)


if __name__ == '__main__':
    unittest.main()
