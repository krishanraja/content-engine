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
        has_host = creago_bank.host(TOOLS) is not None
        self.assertEqual(creago_bank.write_text(text, creago_bank.built_bank(data, SNAPSHOT, has_host)), text)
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
        # A host set or cleared changes the routes (needs_host), so the bank is stale until import runs again.
        flipped = None if creago_bank.host(TOOLS) else 'krish-studio'
        self.assertTrue(creago_bank.problems(STYLES, SNAPSHOT, tools_with(flipped)))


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


class CreagoStill(unittest.TestCase):
    """A Creago style's board still is cut from Creago's own render of it, never a frame of his recordings, and is
    recorded only once its home computer is set."""

    def setUp(self):
        import tempfile
        self.dir = Path(tempfile.mkdtemp())
        sys.path.insert(0, str(ROOT / 'scripts' / 'quick-edit'))
        import archive
        self.archive = archive
        rebuilt = creago_bank.built_bank(STYLES, SNAPSHOT, True)
        self.data = rebuilt
        self.id = rebuilt['bank'][-1]['id']
        self.render = self.dir / 'render.mp4'
        self.render.write_bytes(b'fake')

    def tearDown(self):
        import shutil
        shutil.rmtree(self.dir, ignore_errors=True)

    def fake_ffmpeg(self, cmd, check):
        Path(cmd[-1]).write_bytes(self.archive.jpeg_header(540, 960))

    def test_still_cuts_a_frame_and_names_it_and_lab_records_it(self):
        from unittest.mock import patch
        from velib import lab
        doc = creago_bank.still(self.id, self.render, 1.5, self.dir / 'stills', data=self.data, run=self.fake_ffmpeg)
        row = doc['stills'][0]
        self.assertEqual((doc['source'], row['id'], row['layer']), ('creago', self.id, 'motion'))
        jpeg = Path(row['path'])
        samples = self.dir / 'samples.json'
        samples.write_text(json.dumps({'motion': {}, 'stills': {}}))
        modules = {m['id']: m for m in self.data['bank'] if m.get('layer') == 'motion'}
        drive_id = '1' + 'a' * 32
        with patch.object(cd, 'motion_modules', return_value=modules):
            out = lab.record_still('motion', self.id, drive_id, jpeg, path=samples)
            self.assertEqual(out['stills']['motion'][self.id], f'/api/board/sign-offs?file={drive_id}')
            jpeg.write_bytes(self.archive.jpeg_header(540, 960) + b'x')  # a changed file no longer matches its sha256
            with self.assertRaises(ValueError) as caught:
                lab.record_still('motion', self.id, drive_id, jpeg, path=samples)
            self.assertIn('Creago still', str(caught.exception))
            waiting = {k: {**v, 've_route': ['creago', 'needs_host']} for k, v in modules.items()}
        with patch.object(cd, 'motion_modules', return_value=waiting):
            with self.assertRaises(ValueError) as caught:
                lab.record_still('motion', self.id, drive_id, jpeg, path=samples)
            self.assertIn('needs_host', str(caught.exception))

    def test_still_refuses_a_style_waiting_on_its_host_or_a_house_style(self):
        waiting = creago_bank.built_bank(STYLES, SNAPSHOT, False)
        with self.assertRaises(ValueError):
            creago_bank.still(self.id, self.render, data=waiting, out=self.dir, run=self.fake_ffmpeg)
        with self.assertRaises(ValueError):
            creago_bank.still('paper-cutout', self.render, data=self.data, out=self.dir, run=self.fake_ffmpeg)

    def test_lab_still_takes_the_documented_layer_and_module_form(self):
        # docs/STYLE_REFERENCES.md writes it `ve lab still --layer motion --module <id> --drive-id <id> --file <jpg>`.
        import contextlib
        import io
        from unittest.mock import patch
        from velib import lab
        import ve
        drive_id = '1' + 'b' * 32
        for argv in (['ve', 'lab', 'still', '--layer', 'motion', '--module', self.id, '--drive-id', drive_id, '--file', 'x.jpg'],
                     ['ve', 'lab', 'still', 'motion', self.id, '--drive', drive_id, '--file', 'x.jpg']):
            with patch.object(lab, 'record_still') as record, patch.object(sys, 'argv', argv), \
                    contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(ve.main(), 0)
            record.assert_called_once_with('motion', self.id, drive_id, Path('x.jpg'))

    def test_import_writes_lf_on_every_host(self):
        # The home computer is Windows: import writes LF, so it never rewrites every line of the bank.
        import contextlib
        import io
        from unittest.mock import patch
        bank = self.dir / 'style-references.json'
        bank.write_bytes((ROOT / 'config' / 'style-references.json').read_bytes().replace(b'\r\n', b'\n'))
        with patch.object(creago_bank, 'STYLES', bank), contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(creago_bank.main(['creago_bank.py', 'import']), 0)
        self.assertNotIn(b'\r\n', bank.read_bytes())
