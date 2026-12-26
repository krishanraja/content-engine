"""Acceptance for one W3.1 device port (docs/ve/cards/w3-1-ports/): written by Claude before the card is dispatched, so
the Codex card cannot weaken it. It fails until the device exists, so it is run by the card and by `ve verify-card`, not
in CI (like the other device cards' tests). The visual behaviour is in the device's own device.test.ts.

    python tests/ve_port_acceptance_test.py <device>     # e.g. receipt_print
"""
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
sys.path.insert(0, str(ROOT / 'scripts' / 've'))
from velib.compile import compile_cut  # noqa: E402
import check_route as route  # noqa: E402

PORTS = ('statement_wall', 'hazard_tape', 'receipt_print', 'chip_transfer', 'ringed_recording', 'logo_card', 'clip')
ALL_VERBS = ('enter', 'move', 'mark', 'fill', 'stamp', 'count_to', 'highlight', 'carry', 'exit', 'draw')
KNOWN = {m['device'] for m in json.loads((ROOT / 'config/ve/moves.json').read_text())['moves']}
DEVICE = sys.argv.pop(1) if len(sys.argv) > 1 and sys.argv[1] in KNOWN else None
FIXTURE = ROOT / 'fixtures/ve/my-test-19s'
DEVICES_DIR = ROOT / 'apps/renderer/src/engine/devices'


def move_for(device):
    return next(m for m in json.loads((ROOT / route.MOVES).read_text())['moves'] if m['device'] == device)


class PortAcceptance(unittest.TestCase):
    def setUp(self):
        if DEVICE is None:
            self.fail(f'name the device: python tests/ve_port_acceptance_test.py <{"|".join(PORTS)}>')
        self.move = move_for(DEVICE)
        self.folder = DEVICES_DIR / DEVICE

    def test_registered_with_exactly_its_verbs(self):
        devices = json.loads((ROOT / 'config/ve/devices.json').read_text())['devices']
        self.assertIn(DEVICE, devices, 'config/ve/devices.json does not register the device')
        self.assertEqual(sorted(devices[DEVICE]['verbs']), sorted(self.move['verbs']))
        registry = (DEVICES_DIR / 'registry.ts').read_text()
        self.assertRegex(registry, rf"from './{DEVICE}'")
        self.assertRegex(registry, rf'\n\s*{DEVICE}: \w+,')

    def test_the_contract_files_exist(self):
        for name in ('index.tsx', 'schema.ts', 'fixture.json', 'device.test.ts'):
            self.assertTrue((self.folder / name).is_file(), f'{DEVICE}/{name} is missing')
        fixture = json.loads((self.folder / 'fixture.json').read_text())
        self.assertIn(DEVICE, json.dumps(fixture), 'fixture.json has no object of this device')

    def test_the_device_keeps_the_rules(self):
        for path in self.folder.glob('*.ts*'):
            if path.name.endswith('.test.ts'):
                continue
            code = path.read_text(encoding='utf-8')
            self.assertNotRegex(code, r'#[0-9a-fA-F]{3,8}\b', f'{path.name}: raw hex colour')
            self.assertNotIn('Math.random', code, f'{path.name}: Math.random')
            self.assertNotIn('useCurrentFrame', code, f'{path.name}: useCurrentFrame inside a device')
            self.assertNotRegex(code, r'Date\.now|performance\.now|new Date\(', f'{path.name}: wall clock')
            self.assertNotRegex(code, r'overflow\s*[:=]\s*["\']?visible', f'{path.name}: overflow visible')
            self.assertNotRegex(code, r'ILLUSTRATION|\bKRISH\b', f'{path.name}: a tag or his name on screen')

    def spec_with(self, verb):
        spec = json.loads((FIXTURE / 'spec-v5.json').read_text(encoding='utf-8'))
        beat = spec['cuts']['proof-tall']['beats'][0]
        event = beat['events'][0]
        obj = next(o for o in spec['objects'] if o['obj'] == event['obj'])
        obj['device'] = DEVICE
        for b in spec['cuts']['proof-tall']['beats']:
            b['events'] = [e for e in b['events'] if e is event or e['obj'] != obj['obj']]
        event['verb'] = verb
        return spec

    def words(self):
        return [dict(w, end_s=w['onset_s'] + 0.2)
                for w in json.loads((FIXTURE / 'words.frames.json').read_text(encoding='utf-8'))]

    def test_compile_accepts_its_verbs_and_refuses_the_rest(self):
        for verb in self.move['verbs']:
            props = compile_cut(self.spec_with(verb), 'proof-tall', self.words(), FIXTURE)
            self.assertEqual(props['events'][0]['verb'], verb)
        other = next(v for v in ALL_VERBS if v not in self.move['verbs'])
        with self.assertRaisesRegex(ValueError, f'{DEVICE}.*{other}'):
            compile_cut(self.spec_with(other), 'proof-tall', self.words(), FIXTURE)

    def test_the_route_check_now_bans_the_move(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / 'config/ve').mkdir(parents=True)
            for rel in (route.MOVES, route.DEVICES):
                (root / rel).write_text((ROOT / rel).read_text())
            (root / route.BASELINE).write_text('{"files": {}}')
            planted = 'docs/plans/2099-01-05-monday/video/panels.py'
            (root / planted).parent.mkdir(parents=True)
            (root / planted).write_text(self.move['example'] + '\n')
            found = route.check(root, [planted])
            self.assertTrue(found, f'check_route does not ban per-piece code for {self.move["id"]}')
        self.assertEqual(route.check(ROOT), [], 'the repository has per-piece code for a move that now has a device')


@unittest.skipUnless(DEVICE == 'clip', 'only the clip device carries a transparent layer')
class ClipTransparency(unittest.TestCase):
    """The transparency the clip card asks for (docs/ve/cards/w11-clip/ref/transparent-layer.md), written by Claude on
    26 Dec 2026 before the card is dispatched. The picture itself is proved by the device's own device.test.ts."""

    def setUp(self):
        self.folder = DEVICES_DIR / 'clip'
        self.code = '\n'.join(p.read_text(encoding='utf-8') for p in sorted(self.folder.glob('*.ts*')) if not p.name.endswith('.test.ts'))

    def test_the_params_declare_alpha_and_the_video_takes_transparent_only_with_it(self):
        self.assertRegex((self.folder / 'schema.ts').read_text(encoding='utf-8'), r'\balpha\b', 'schema.ts does not declare `alpha`')
        self.assertIn('OffthreadVideo', self.code)
        self.assertRegex(self.code, r'\bmuted\b', 'the clip is always muted')
        # The takeLayer pattern in FormatMaster.tsx: `transparent` is spread in only when the layer has alpha.
        self.assertRegex(self.code, r'\?\s*\{\s*transparent:\s*true\s*\}\s*:\s*\{\s*\}', '`transparent` must be conditional on `alpha`, as takeLayer writes it')
        self.assertNotRegex(self.code, r'<OffthreadVideo[^>]*\stransparent(?=[\s/>])(?!\s*=)', 'never a bare `transparent` on every clip')

    def test_its_own_test_covers_both_cases(self):
        test = (self.folder / 'device.test.ts').read_text(encoding='utf-8')
        self.assertRegex(test, r'alpha:\s*true', 'device.test.ts has no case with `alpha: true`')
        self.assertIn('transparent', test, 'device.test.ts never looks at `transparent`')

    def test_a_hyperframes_layer_compiles_in_the_clip_and_another_generators_clip_does_not(self):
        spec = json.loads((FIXTURE / 'spec-v5.json').read_text(encoding='utf-8'))
        beat = spec['cuts']['proof-tall']['beats'][0]
        event = beat['events'][0]
        obj = next(o for o in spec['objects'] if o['obj'] == event['obj'])
        obj['device'] = 'clip'
        for b in spec['cuts']['proof-tall']['beats']:
            b['events'] = [e for e in b['events'] if e is event or e['obj'] != obj['obj']]
        event['verb'] = 'enter'
        obj['params'] = {'src': 'layers/sweep.mov', 'alpha': True}
        words = [dict(w, end_s=w['onset_s'] + 0.2) for w in json.loads((FIXTURE / 'words.frames.json').read_text(encoding='utf-8'))]
        # compile reads the layer's own file and the receipt its maker wrote beside it (compile.py, layer_receipt_problem),
        # so a made-up layer is staged the way `hyperframes_film.py layer` leaves one: a ProRes 4444 file with a real alpha
        # channel and `<file>.receipt.json` beside it. Added 26 Dec 2026, after a review found compile trusted the tool name.
        with tempfile.TemporaryDirectory() as tmp:
            assets = Path(tmp) / 'assets'
            shutil.copytree(FIXTURE, assets)
            staged = assets / 'layers' / 'sweep.mov'
            staged.parent.mkdir()
            subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'lavfi', '-i', 'color=c=black:s=64x64:r=30:d=0.2,format=rgba', '-vf',
                            "geq=r=255:g=255:b=255:a='255*between(X,8+N,32+N)*between(Y,8,32)'", '-c:v', 'prores_ks', '-profile:v', '4444',
                            '-pix_fmt', 'yuva444p10le', str(staged)], check=True)
            sha = hashlib.sha256(staged.read_bytes()).hexdigest()
            layer = {'id': 'sweep', 'path': 'layers/sweep.mov', 'origin': 'generated', 'kind': 'video', 'tool': 'hyperframes',
                     'job_id': 'hyperframes:5d9182e97bb1766f', 'sha256': sha}
            receipt = Path(str(staged) + '.receipt.json')
            receipt.write_text(json.dumps({'tool': 'hyperframes', 'sha256': sha, 'alpha_min': 0, 'alpha_max': 255, 'words_found': 0,
                                           'asset': {'tool': 'hyperframes', 'job_id': layer['job_id'], 'sha256': sha}}), encoding='utf-8')
            spec.setdefault('assets', []).append(layer)
            props = compile_cut(spec, 'proof-tall', words, assets)
            drawn = next(o for o in props['objects'] if o['obj'] == obj['obj'])
            self.assertIs(drawn['params']['alpha'], True)
            receipt.rename(receipt.with_name('kept.json'))
            with self.assertRaisesRegex(ValueError, 'generated asset layers/sweep.mov: the layer has no receipt beside it'):
                compile_cut(spec, 'proof-tall', words, assets)
            receipt.with_name('kept.json').rename(receipt)
            layer['tool'] = 'higgsfield'
            with self.assertRaisesRegex(ValueError, 'generated asset layers/sweep.mov'):
                compile_cut(spec, 'proof-tall', words, assets)


if __name__ == '__main__':
    unittest.main()
