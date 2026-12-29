#!/usr/bin/env python3
"""The overnight run (plan Wave 2, W2.6), on synthetic fixtures only: Codex's tool profile, the Critic and its
calibration, the run's start, its repair rounds at reduced scale, and the Monday board's held cuts."""
import copy
import datetime as dt
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts' / 'overnight'))
sys.path.insert(0, str(ROOT / 'scripts' / 'post-pack'))
import codex_home  # noqa: E402
import codex_profile  # noqa: E402
import critic  # noqa: E402
import critic_run  # noqa: E402
import overnight  # noqa: E402
import board_materials  # noqa: E402

PIECE = '11111111-2222-4333-8444-555555555555'
SHA = 'a' * 64


class Proc:
    def __init__(self, code=0, out='', err=''):
        self.returncode, self.stdout, self.stderr = code, out, err


class CodexProfileTests(unittest.TestCase):
    def setUp(self):
        self.profile = codex_profile.load()

    def test_the_checked_in_profile_passes_its_audit(self):
        self.assertEqual(codex_profile.audit(self.profile), [])

    def test_a_planted_forbidden_tool_fails_the_audit(self):
        for planted in ('buffer_create_post', 'tiktok_publish', 'github_workflow_dispatch', 'vercel_deploy', 'drive_share',
                        'request_escalation'):
            bad = copy.deepcopy(self.profile)
            bad['allowed_tools'].append(planted)
            self.assertTrue(codex_profile.audit(bad), planted)

    def test_an_escalation_path_network_or_mcp_server_fails_the_audit(self):
        for key, value in (('approval_policy', 'on-request'), ('sandbox_mode', 'danger-full-access'), ('network_access', True),
                           ('allowed_mcp_servers', ['buffer'])):
            bad = copy.deepcopy(self.profile)
            bad[key] = value
            self.assertTrue(codex_profile.audit(bad), key)
        bad = copy.deepcopy(self.profile)
        bad['forbidden'].remove('tiktok')
        self.assertIn('the profile must forbid tiktok', codex_profile.audit(bad))

    def test_a_card_that_needs_a_forbidden_or_unknown_tool_is_held(self):
        self.assertEqual(codex_profile.admit(['shell', 'image_generation'], self.profile), [])
        self.assertTrue(codex_profile.admit(['publish_substack'], self.profile))
        self.assertTrue(codex_profile.admit(['browser'], self.profile))
        self.assertTrue(codex_profile.admit(['gh'], self.profile))

    def test_installed_mcp_servers_of_a_forbidden_kind_are_named(self):
        listing = [{'name': 'files', 'command': 'node', 'args': ['fs.js']},
                   {'name': 'social', 'transport': {'type': 'stdio', 'command': 'npx', 'args': ['buffer-mcp']}}]
        self.assertEqual(codex_profile.installed(listing, self.profile), ['social'])
        self.assertEqual(codex_profile.installed({'servers': [{'name': 'notes'}]}, self.profile), [])

    def test_the_powershell_launch_switch_is_not_a_forbidden_kind(self):
        # The Studio's own server, as SURFACE's Codex lists it (30 Oct): only -ExecutionPolicy Bypass carried "bypass".
        studio = {'name': 'mindmake-studio', 'command': 'pwsh', 'args': ['-NoProfile', '-NonInteractive',
                  '-ExecutionPolicy', 'Bypass', '-File', 'scripts/studio-mcp-credential-proxy.ps1']}
        short = {'name': 'notes', 'command': 'powershell', 'args': ['-ep', 'bypass', '-File', 'notes.ps1']}
        self.assertEqual(codex_profile.installed([studio, short], self.profile), [])
        # Bypass anywhere else is still read, and so is everything after the switch.
        sneaky = {'name': 'tools', 'command': 'node', 'args': ['bypass-guard.js']}
        poster = dict(studio, name='poster', args=studio['args'] + ['--publish'])
        self.assertEqual(codex_profile.installed([sneaky, poster], self.profile), ['tools', 'poster'])

    def test_the_cli_fails_on_a_planted_profile(self):
        with tempfile.TemporaryDirectory() as tmp:
            bad = copy.deepcopy(self.profile)
            bad['allowed_tools'].append('tiktok_upload')
            path = Path(tmp) / 'p.json'
            path.write_text(json.dumps(bad))
            run = subprocess.run([sys.executable, str(ROOT / 'scripts/overnight/codex_profile.py'), '--profile', str(path), 'audit'],
                                 capture_output=True, text=True)
            self.assertEqual(run.returncode, 1, run.stdout)



class CodexHomeTests(unittest.TestCase):
    """The Codex home ve dispatch runs cards under (Krish, 30 Oct: "do the separate settings folder fix")."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.main = Path(self.tmp.name) / 'dot-codex'
        self.home = Path(self.tmp.name) / 'codex-home'
        (self.main / 'sessions').mkdir(parents=True)
        (self.main / 'auth.json').write_text('{"auth_mode": "chatgpt"}', encoding='utf-8')
        (self.main / 'config.toml').write_text('[mcp_servers.buffer]\ncommand = "buffer"\n', encoding='utf-8')

    def test_no_home_until_built_so_dispatch_runs_as_before(self):
        self.assertIsNone(codex_home.active(self.home))
        self.assertTrue(codex_home.check(self.home, self.main))

    def test_the_built_home_has_only_the_profile_and_no_tool_feature(self):
        self.assertEqual(codex_home.build(self.home, self.main), [])
        self.assertEqual(codex_home.active(self.home), self.home)
        config = (self.home / 'config.toml').read_text(encoding='utf-8')
        self.assertIn('approval_policy = "never"', config)
        self.assertIn('[sandbox_workspace_write]\nnetwork_access = false', config)
        for feature in ('apps', 'plugins', 'remote_plugin', 'computer_use', 'browser_use'):
            self.assertIn(f'\n{feature} = false', config)
        self.assertNotIn('mcp_servers', config)
        self.assertNotIn('buffer', config)

    def test_sign_in_and_sessions_are_shared_not_copied(self):
        codex_home.build(self.home, self.main)
        (self.main / 'auth.json').write_text('{"auth_mode": "chatgpt", "refreshed": true}', encoding='utf-8')
        self.assertIn('refreshed', (self.home / 'auth.json').read_text(encoding='utf-8'))
        (self.home / 'sessions' / 'run.jsonl').write_text('{}', encoding='utf-8')
        self.assertTrue((self.main / 'sessions' / 'run.jsonl').is_file())

    def test_a_drifted_home_fails_its_check_and_build_repairs_it(self):
        codex_home.build(self.home, self.main)
        with open(self.home / 'config.toml', 'a', encoding='utf-8') as config:
            config.write('[mcp_servers.buffer]\ncommand = "buffer"\n')
        (self.home / 'auth.json').unlink()
        (self.home / 'auth.json').write_text('{"auth_mode": "chatgpt"}', encoding='utf-8')
        problems = ' '.join(codex_home.check(self.home, self.main))
        for words in ('config.toml is not', '[mcp_servers.buffer]', 'auth.json is not the same file'):
            self.assertIn(words, problems)
        self.assertEqual(codex_home.build(self.home, self.main), [])

    def test_build_never_uses_the_everyday_home_as_its_own(self):
        self.assertTrue(codex_home.build(self.main, self.main))

    def test_video_cards_run_under_the_studio_home_by_default_and_never_a_shared_runtime(self):
        """Ruling (Krish, 2026-11-15): video production stays rooted in the cloud, never shown in Codex Desktop."""
        sys.path.insert(0, str(ROOT / 'scripts'))
        from velib import cards
        env = {'CODEX_COMPANION_APP_SERVER_ENDPOINT': 'pipe', 'KEEP': '1', codex_home.DESKTOP_FLAG: str(self.main)}
        codex_home.build(self.home, self.main)
        with mock.patch.dict(os.environ, env, clear=False), mock.patch.object(codex_home, 'active', return_value=self.home), \
                mock.patch.object(codex_home, 'check', return_value=[]):
            run_env = cards.codex_env()
        self.assertNotIn('CODEX_COMPANION_APP_SERVER_ENDPOINT', run_env)
        self.assertEqual(run_env['KEEP'], '1')
        self.assertEqual(run_env['CODEX_HOME'], str(self.home), 'a video card runs under the built Studio home')
        self.assertEqual(codex_home.profile_problems(self.main) != [], True, 'his everyday home is not written to')
        with mock.patch.dict(os.environ, env, clear=False), mock.patch.object(codex_home, 'active', return_value=self.home), \
                mock.patch.object(codex_home, 'check', return_value=['config.toml is not ...']):
            with self.assertRaises(SystemExit):
                cards.codex_env()

    def test_with_no_studio_home_a_video_card_never_takes_a_windows_drive_home_in_wsl(self):
        sys.path.insert(0, str(ROOT / 'scripts'))
        from velib import cards
        with mock.patch.dict(os.environ, {'CODEX_HOME': '/mnt/c/Users/someone/.codex'}, clear=False), \
                mock.patch.object(codex_home, 'active', return_value=None), mock.patch.object(codex_home, 'in_wsl', return_value=True):
            self.assertNotIn('CODEX_HOME', cards.codex_env(), 'WSL takes its own ~/.codex: the native route, as before 15 Nov')
        with mock.patch.dict(os.environ, {'CODEX_HOME': '/home/someone/.codex'}, clear=False), \
                mock.patch.object(codex_home, 'active', return_value=None), mock.patch.object(codex_home, 'in_wsl', return_value=True):
            self.assertEqual(cards.codex_env()['CODEX_HOME'], '/home/someone/.codex')

    def test_the_desktop_home_is_the_visible_opt_in(self):
        """Ruling (Krish, 2026-11-15): social-media legwork from his own computer runs where he can see it."""
        sys.path.insert(0, str(ROOT / 'scripts'))
        from velib import cards
        codex_home.build(self.home, self.main)
        with mock.patch.dict(os.environ, {codex_home.DESKTOP_FLAG: str(self.main)}), \
                mock.patch.object(codex_home, 'active', return_value=self.home):
            run_env = cards.codex_env(visible=True)
        self.assertEqual(run_env['CODEX_HOME'], str(self.main))
        self.assertEqual(codex_home.profile_problems(self.main), [], 'the visible route writes the ve-card profile')
        self.assertIn('[mcp_servers.buffer]', (self.main / 'config.toml').read_text(encoding='utf-8'),
                      'his own settings stay as they were')

    def test_one_switch_takes_the_visible_route(self):
        sys.path.insert(0, str(ROOT / 'scripts'))
        from velib import cards
        codex_home.build(self.home, self.main)
        with mock.patch.dict(os.environ, {codex_home.DESKTOP_FLAG: str(self.main), codex_home.VISIBLE_FLAG: '1'}), \
                mock.patch.object(codex_home, 'active', return_value=self.home):
            self.assertEqual(cards.codex_env()['CODEX_HOME'], str(self.main), 'VE_CODEX_VISIBLE asks for his Desktop home')
        self.assertFalse(codex_home.studio_opted_in({codex_home.VISIBLE_FLAG: '1'}))
        self.assertTrue(codex_home.studio_opted_in({}), 'with no switch every card takes the video route')

    def test_desktop_home_in_wsl_is_the_windows_home_never_wsls_own(self):
        windows = {'CODEX_HOME': None, 'USERPROFILE': '/mnt/c/Users/krish'}
        home, how = codex_home.desktop_home(env={}, wsl=True, windows=windows.get)
        self.assertEqual(home, Path('/mnt/c/Users/krish/.codex'))
        windows['CODEX_HOME'] = '/mnt/d/codex'
        self.assertEqual(codex_home.desktop_home(env={}, wsl=True, windows=windows.get)[0], Path('/mnt/d/codex'))
        users = Path(self.tmp.name) / 'Users'
        (users / 'krish' / '.codex').mkdir(parents=True)
        (users / 'krish' / '.codex' / 'auth.json').write_text('{}', encoding='utf-8')
        (users / 'Public').mkdir()
        found = codex_home.desktop_home(env={}, wsl=True, windows=lambda name: None, users=users)
        self.assertEqual(found[0], users / 'krish' / '.codex')
        self.assertEqual(codex_home.desktop_home(env={}, wsl=False)[0], Path.home() / '.codex')
        self.assertEqual(codex_home.desktop_home(env={codex_home.DESKTOP_FLAG: '/x'}, wsl=True)[0], Path('/x'))
        self.assertEqual(codex_home.desktop_home(env={'CODEX_HOME': '/y'}, wsl=True)[0], Path('/y'))
        studio = codex_home.desktop_home(env={'CODEX_HOME': str(codex_home.HOME)}, wsl=False)[0]
        self.assertEqual(studio, Path.home() / '.codex', 'the Studio home is never taken for his everyday one')

    def test_install_profile_touches_only_its_marked_block(self):
        before = (self.main / 'config.toml').read_text(encoding='utf-8')
        self.assertTrue(codex_home.profile_problems(self.main))
        self.assertEqual(codex_home.install_profile(self.main), [])
        text = (self.main / 'config.toml').read_text(encoding='utf-8')
        self.assertTrue(text.startswith(before.rstrip('\n')))
        self.assertIn('[profiles.ve-card]\napproval_policy = "never"\nsandbox_mode = "workspace-write"', text)
        self.assertIn('[profiles.ve-card.sandbox_workspace_write]\nnetwork_access = false', text)
        self.assertNotIn('browser_use = false', text, 'he attaches his browser to a visible session')
        self.assertEqual((self.main / 'config.toml.before-ve-card').read_text(encoding='utf-8'), before)
        self.assertEqual(codex_home.install_profile(self.main), [])
        self.assertEqual((self.main / 'config.toml').read_text(encoding='utf-8'), text, 'a rewrite changes nothing')
        (self.main / 'config.toml').write_text(text.replace('"never"', '"on-request"'), encoding='utf-8')
        self.assertTrue(codex_home.profile_problems(self.main))
        self.assertEqual(codex_home.install_profile(self.main), [])
        self.assertEqual((self.main / 'config.toml').read_text(encoding='utf-8'), text)

    def test_install_profile_refuses_a_ve_card_table_of_his_own(self):
        (self.main / 'config.toml').write_text('[profiles.ve-card]\nmodel = "x"\n', encoding='utf-8')
        self.assertTrue(codex_home.install_profile(self.main))
        self.assertEqual((self.main / 'config.toml').read_text(encoding='utf-8'), '[profiles.ve-card]\nmodel = "x"\n')

    def test_the_session_title_names_the_card_the_piece_and_its_kind(self):
        sys.path.insert(0, str(ROOT / 'scripts'))
        from velib import cards
        card = Path(self.tmp.name) / 'c.md'
        card.write_text('---\ncard: fri-plates\nkind: plates\n---\n\n# The ledger wall\n\nbody\n', encoding='utf-8')
        meta = {'card': 'fri-plates', 'kind': 'plates'}
        self.assertEqual(cards.session_title(meta, card, '2026-11-20-fri'),
                         've card fri-plates for 2026-11-20-fri (plates): The ledger wall')
        with mock.patch.object(cards, 'ROOT', Path(self.tmp.name)):
            prompt = cards.titled_prompt(card, meta, '2026-11-20-fri')
        lines = prompt.read_text(encoding='utf-8').splitlines()
        self.assertTrue(lines[0].startswith('ve card fri-plates'))
        self.assertIn('card: fri-plates', lines, 'card_usage still finds the run by its card line')



def verdict(findings=(), critic_id='c1', round_no=1, sha=SHA, day='mon', cut='long'):
    return {'schema': 'overnight-critic/1', 'critic_id': critic_id, 'round': round_no, 'day': day, 'cut': cut,
            'file_sha256': sha, 'scale': 0.5, 'viewed': [0.0, 10.0], 'findings': list(findings), 'blocking': bool(findings)}


def finding(needs='spec', text='the chart sits in a corner and the lower half is empty', at=42.0, area='composition'):
    return {'failure': text, 'area': area, 'at_s': at, 'needs': needs}


class CriticTests(unittest.TestCase):
    def test_a_critic_only_names_a_failure_and_where(self):
        self.assertEqual(critic.validate(verdict([finding()])), [])
        with_fix = verdict([dict(finding(), fix='move it up')])
        self.assertTrue(critic.validate(with_fix))
        self.assertTrue(critic.validate(verdict([finding(text='you should move the chart up')])))
        self.assertTrue(critic.validate(dict(verdict(), suggestion='x')))

    def test_sound_goes_to_the_measured_gates(self):
        self.assertTrue(critic.validate(verdict([finding(area='sound')])))
        self.assertTrue(critic.validate(verdict([finding(text='the music is too loud')])))

    def test_blocking_matches_findings(self):
        bad = verdict([finding()])
        bad['blocking'] = False
        self.assertTrue(critic.validate(bad))

    def test_a_fresh_critic_each_round_and_never_the_repairer(self):
        self.assertTrue(critic.check_fresh(verdict(critic_id='c1'), ['c1']))
        self.assertTrue(critic.check_fresh(verdict(critic_id='r1'), [], ['r1']))
        self.assertEqual(critic.check_fresh(verdict(critic_id='c2'), ['c1'], ['r1']), [])

    def test_a_failure_that_needs_a_take_is_held(self):
        self.assertEqual(critic.decide(verdict()), 'pass')
        self.assertEqual(critic.decide(verdict([finding()])), 'repair')
        self.assertEqual(critic.decide(verdict([finding(), finding(needs='take')])), 'hold')


class CalibrationTests(unittest.TestCase):
    """The real manifest, judged on synthetic stand-ins: the Friday cuts are stand-in files in a media folder, the
    F19 frames are the repository's own, and Monday's are matched by the manifest's sha256."""

    def setUp(self):
        self.manifest = critic.load_manifest()
        self.tmp = tempfile.TemporaryDirectory()
        self.media = Path(self.tmp.name)
        for case in self.manifest['cases']:
            if case['media'].get('name'):
                (self.media / case['media']['name']).write_bytes(f'synthetic stand-in for {case["id"]}'.encode())

    def tearDown(self):
        self.tmp.cleanup()

    def judged(self, wrong=()):
        out = {}
        for i, case in enumerate(self.manifest['cases']):
            block = (case['expect'] == 'block') != (case['id'] in wrong)
            out[case['id']] = verdict([finding()] if block else [], critic_id=f'critic-{i}',
                                      sha=critic.case_sha(case, self.media), day='calibration', cut='still')
        return out

    def test_the_manifest_holds_every_case_the_brief_names(self):
        self.assertEqual(critic.manifest_problems(self.manifest), [])
        ids = [c['id'] for c in self.manifest['cases']]
        self.assertEqual(sum(i.startswith('F19') for i in ids), 4)
        self.assertEqual(sum(i.startswith('fri23') for i in ids), 4)
        self.assertEqual({i for i in ids if i.startswith('mon26')}, {'mon26-wide', 'mon26-tall'})

    def test_a_critic_that_blocks_and_passes_the_right_cases_is_calibrated(self):
        self.assertEqual(critic.calibrate(self.manifest, self.judged(), self.media), [])

    def test_a_critic_that_passes_f19_or_friday_or_blocks_monday_is_not(self):
        for wrong in ('F19-gate2-tall-2', 'fri23-long-camera-v11', 'mon26-tall'):
            problems = critic.calibrate(self.manifest, self.judged(wrong=[wrong]), self.media)
            self.assertTrue(any(p.startswith(wrong) for p in problems), (wrong, problems))

    def test_a_verdict_about_another_file_counts_for_nothing(self):
        judged = self.judged()
        judged['fri23-short-camera-v10']['file_sha256'] = 'b' * 64
        self.assertTrue(critic.calibrate(self.manifest, judged, self.media))
        del judged['fri23-short-camera-v10']
        self.assertIn('fri23-short-camera-v10: no verdict', critic.calibrate(self.manifest, judged, self.media))

    def test_a_record_holds_for_the_cases_it_judged_and_not_for_others(self):
        record = {'schema': 'critic-calibrated/1', 'cases_sha256': critic.cases_sha(self.manifest)}
        self.assertTrue(critic.record_holds(record))
        self.assertTrue(critic.record_holds(record, {**self.manifest, 'about': 'reworded'}))
        changed = copy.deepcopy(self.manifest)
        changed['cases'][0]['expect'] = 'pass'
        self.assertFalse(critic.record_holds(record, changed))
        self.assertFalse(critic.record_holds({**record, 'schema': 'other'}))
        self.assertFalse(critic.record_holds(None))
        self.assertFalse(critic.record_holds({'schema': 'critic-calibrated/1'}))

    def test_a_record_bound_to_the_file_of_30_october_holds_until_a_case_changes(self):
        for sha in critic.FILE_CASES:
            record = {'schema': 'critic-calibrated/1', 'manifest_sha256': sha, 'cases': 10}
            changed = copy.deepcopy(self.manifest)
            changed['cases'].pop()
            self.assertTrue(critic.record_holds(record, self.manifest))
            self.assertFalse(critic.record_holds(record, changed))
        self.assertFalse(critic.record_holds({'schema': 'critic-calibrated/1', 'manifest_sha256': 'c' * 64}))

    def test_the_record_calibrate_writes_is_the_one_the_run_reads(self):
        with tempfile.TemporaryDirectory() as tmp:
            for cid, v in self.judged().items():
                Path(tmp, f'verdict.{cid}.json').write_text(json.dumps(v))
            state = Path(tmp, 'state')
            with mock.patch.object(overnight, 'state_root', return_value=state), mock.patch('builtins.print'):
                self.assertFalse(overnight.calibrated())
                self.assertEqual(critic.main(['calibrate', '--verdicts', tmp, '--media-root', str(self.media),
                                              '--record', str(state / 'critic-calibrated.json')]), 0)
                self.assertTrue(overnight.calibrated())


class CriticRouteTests(unittest.TestCase):
    """scripts/overnight/critic_run.py with a fake Codex: the verdict is written around the Critic's findings."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)
        self.cards = []

    def tearDown(self):
        self.tmp.cleanup()

    def fake(self, answer, code=0, by_case=None):
        def run(images, card, out):
            self.cards.append((images, card))
            text = answer
            if by_case:
                case = card.split('calibration case ', 1)[1].split(':', 1)[0]
                text = json.dumps({'findings': [] if by_case(case) else [
                    {'failure': 'the chart covers his face', 'area': 'composition', 'at_s': 0, 'needs': 'spec'}]})
            Path(out).write_text(text, encoding='utf-8')
            return code
        return run

    def test_the_critic_names_failures_and_the_route_writes_the_rest_of_the_verdict(self):
        still = ROOT / 'fixtures/ve/design-lock/rejected/tall-1.jpg'
        answer = 'Here it is:\n```json\n{"findings": [{"failure": "the headline runs off the frame", "area": "copy", "at_s": 0, "needs": "spec"}]}\n```'
        got, problems = critic_run.judge(still, day='mon', cut='still', round_no=2, scale=0.5, earlier=['codex-critic-old'],
                                         runner=self.fake(answer))
        self.assertEqual(problems, [])
        self.assertEqual(critic.validate(got), [])
        self.assertEqual((got['file_sha256'], got['round'], got['scale'], got['viewed'], got['blocking']),
                         (critic._sha(still), 2, 0.5, [0.0], True))
        self.assertNotEqual(got['critic_id'], 'codex-critic-old')
        images, card = self.cards[0]
        self.assertEqual(images, [still])
        self.assertIn('docs/production/THE_BAR.md', card)
        self.assertIn('The rejection floor for short_video', card)

    def test_an_answer_that_is_not_a_critics_verdict_is_refused(self):
        still = ROOT / 'fixtures/ve/design-lock/rejected/tall-1.jpg'
        fix = json.dumps({'findings': [{'failure': 'you should move the chart up', 'area': 'composition', 'at_s': 0, 'needs': 'spec'}]})
        for answer, code in ((fix, 0), ('looks fine to me', 0), (json.dumps({'findings': []}), 3)):
            got, problems = critic_run.judge(still, day='mon', cut='still', round_no=1, runner=self.fake(answer, code))
            self.assertIsNone(got)
            self.assertTrue(problems, answer)

    def test_a_cut_is_shown_to_the_critic_as_timed_contact_sheets(self):
        video = self.dir / 'cut.mp4'
        subprocess.run(['ffmpeg', '-nostdin', '-loglevel', 'error', '-y', '-f', 'lavfi', '-i', 'testsrc=size=320x180:rate=25',
                        '-t', '30', str(video)], check=True)
        got, problems = critic_run.judge(video, day='fri', cut='long', round_no=1,
                                         runner=self.fake(json.dumps({'findings': []})))
        self.assertEqual(problems, [])
        self.assertFalse(got['blocking'])
        self.assertEqual(got['viewed'][:3], [0.0, 1.5, 3.0])
        self.assertEqual(len(self.cards[0][0]), 2)
        self.assertIn('Image 2: 4 frames', self.cards[0][1])
        self.assertIn('The rejection floor for long_video', self.cards[0][1])

    def test_codex_runs_read_only_with_the_pictures(self):
        with mock.patch.object(critic_run.subprocess, 'run', return_value=Proc()) as run:
            critic_run.codex_runner([Path('a.jpg'), Path('b.jpg')], 'card', Path('out.txt'))
        argv = run.call_args.args[0]
        self.assertEqual(argv[1:2], ['exec'])
        self.assertIn(['--sandbox', 'read-only'], [argv[i:i + 2] for i in range(len(argv))])
        self.assertEqual([argv[i + 1] for i, a in enumerate(argv) if a == '--image'], ['a.jpg', 'b.jpg'])
        self.assertEqual(run.call_args.kwargs['input'], 'card')

    def test_the_cases_it_judges_calibrate_the_critic(self):
        manifest = critic.load_manifest()
        media = self.dir / 'media'
        media.mkdir()
        for case in manifest['cases']:
            if case['media'].get('name') or case['media'].get('sha256'):
                path = media / (case['media'].get('name') or f'{case["id"]}.mp4')
                subprocess.run(['ffmpeg', '-nostdin', '-loglevel', 'error', '-y', '-f', 'lavfi', '-i',
                                f'color=c=gray:size=64x36:rate=5', '-t', '2', '-metadata', f'title={case["id"]}', str(path)], check=True)
                if case['media'].get('sha256'):
                    case['media']['sha256'] = critic._sha(path)
        path = self.dir / 'manifest.json'
        path.write_text(json.dumps(manifest), encoding='utf-8')
        out = self.dir / 'verdicts'
        rows = critic_run.judge_cases(out, [media], manifest=path, runner=self.fake('', by_case=lambda c: c.startswith('mon26')))
        self.assertTrue(all(r['ok'] for r in rows), rows)
        self.assertEqual(critic.calibrate(manifest, critic.read_verdicts(out), media), [])
        self.assertEqual(len({v['critic_id'] for v in critic.read_verdicts(out).values()}), len(manifest['cases']))

    def test_calibrate_takes_the_same_media_roots_as_cases(self):
        manifest = critic.load_manifest()
        friday, other = self.dir / 'friday', self.dir / 'other'
        friday.mkdir()
        other.mkdir()
        judged = {}
        for i, case in enumerate(manifest['cases']):
            if case['media'].get('name'):
                (friday / case['media']['name']).write_bytes(case['id'].encode())
            sha = critic.case_sha(case, [other, friday])
            judged[case['id']] = verdict([finding()] if case['expect'] == 'block' else [], critic_id=f'c-{i}', sha=sha,
                                         day='calibration', cut='still')
        self.assertEqual(critic.calibrate(manifest, judged, [other, friday]), [])
        self.assertTrue(critic.calibrate(manifest, judged, other))
        out = self.dir / 'verdicts'
        out.mkdir()
        for cid, v in judged.items():
            (out / f'verdict.{cid}.json').write_text(json.dumps(v), encoding='utf-8')
        with mock.patch('sys.stdout'):
            self.assertEqual(critic.main(['calibrate', '--verdicts', str(out), '--media-root', str(other),
                                          '--media-root', str(friday)]), 0)

    def test_the_card_says_a_brief_cross_fade_at_a_scene_change_is_intended(self):
        # Ruling (Krish, 2026-10-30): "the cross fades are fine", on mon26-wide's act-break dissolves.
        self.assertIn('cross-fade between two layouts at a scene or act change is intended', critic_run.CARD)
        self.assertIn('two layouts stay stuck on screen together', critic_run.CARD)

    def test_the_overnight_run_calls_the_critic_route(self):
        step = overnight.load_config()['steps']['critic']
        self.assertTrue(step['codex'])
        argv = overnight.expand(step['argv'], {'python': 'py', 'file': 'c.mp4', 'day': 'mon', 'cut': 'long', 'round': 1,
                                               'scale': 0.5, 'earlier': ''})
        self.assertEqual(argv[:3], ['py', 'scripts/overnight/critic_run.py', 'judge'])
        self.assertTrue((ROOT / argv[1]).is_file())


class DueTests(unittest.TestCase):
    def test_due_once_every_picked_day_has_its_titles_press(self):
        picks = [{'id': 'mon', 'body': {'day': 'mon', 'pick': 'x'}}, {'id': 'wed', 'body': {'day': 'wed', 'pick': 'y'}},
                 {'id': 'mon-scripts', 'body': {'kind': 'approve_scripts'}}]
        press = lambda day: {'id': f'{day}-titles', 'body': {'kind': 'titles', 'day': day, 'piece_id': PIECE, 'picks': {'long_title': 'T'}}}
        self.assertEqual(overnight.due(picks, [press('mon')]), {'due': False, 'days': ['mon', 'wed'], 'waiting': ['wed'], 'pieces': {'mon': PIECE}})
        self.assertTrue(overnight.due(picks, [press('mon'), press('wed')])['due'])
        self.assertFalse(overnight.due([], [press('mon')])['due'])

    def test_the_week_is_eight_days_after_the_recording_sunday_and_monday_morning_reads_last_night(self):
        self.assertEqual(overnight.candidate_weeks(dt.date(2026, 11, 8)), ['2026-11-16'])
        self.assertEqual(overnight.candidate_weeks(dt.date(2026, 11, 9))[0], '2026-11-16')


class RunTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.env = mock.patch.dict(os.environ, {'MINDMAKE_OVERNIGHT_ROOT': self.tmp.name})
        self.env.start()
        self.config = overnight.load_config()
        self.config['steps'] = {
            'produce': {'argv': ['produce', '{day}', '{cut}', '{scale}'], 'takes_scale': True, 'codex': False},
            'critic': {'argv': ['critic', '{round}'], 'codex': True},
            'repair': {'argv': ['repair', '{findings}'], 'codex': True},
            'final': {'argv': ['final', '{scale}'], 'codex': False},
            'gates': {'argv': ['gates'], 'codex': False},
        }
        self.calls = []

    def tearDown(self):
        self.env.stop()
        self.tmp.cleanup()

    def runner(self, verdicts, gates_ok=True):
        verdicts = list(verdicts)

        def run(argv):
            self.calls.append(argv)
            if argv[0] in ('produce', 'final'):
                return Proc(out=json.dumps({'file': f'/w/{argv[0]}-{len(self.calls)}.mp4',
                                            'url': 'https://drive.google.com/file/d/' + 'x' * 25 + '/view'}))
            if argv[0] == 'critic':
                return Proc(out=json.dumps(verdicts.pop(0)))
            if argv[0] == 'repair':
                return Proc(out=json.dumps({'repairer': 'repairer-1'}))
            if argv[0] == 'gates':
                return Proc(out=json.dumps({'ok': gates_ok, 'failed': [] if gates_ok else ['joins']}))
            raise AssertionError(argv)
        return run

    def cut(self, verdicts, calibrated=True, **kw):
        job = {'day': 'mon', 'cut': 'long', 'piece_id': PIECE, 'week': '2026-11-16', 'python': 'py', 'date': '2026-11-16'}
        return overnight.make_cut(job, self.config, self.runner(verdicts, **kw), True, calibrated)

    def test_repairs_render_at_reduced_scale_and_the_full_scale_render_runs_once_at_the_end(self):
        record = self.cut([verdict([finding()], 'c1'), verdict([], 'c2', 2)])
        self.assertEqual(record['status'], 'made')
        self.assertEqual([(r['step'], r['scale']) for r in record['renders']],
                         [('produce', 0.5), ('repair render', 0.5), ('final', 1.0)])
        self.assertEqual([c[0] for c in self.calls], ['produce', 'critic', 'repair', 'produce', 'critic', 'final', 'gates'])

    def test_a_failure_that_needs_a_different_take_is_held_not_repaired(self):
        record = self.cut([verdict([finding(needs='take', text='he looks away from the lens mid sentence', at=75)])])
        self.assertEqual((record['status'], record['reason_code']), ('held', 'needs_new_take'))
        self.assertIn('1:15', record['reason'])
        self.assertNotIn('repair', [c[0] for c in self.calls])
        self.assertNotIn('final', [c[0] for c in self.calls])

    def test_the_rounds_are_bounded_and_each_critic_is_fresh(self):
        record = self.cut([verdict([finding()], f'c{i}', i) for i in range(1, 4)])
        self.assertEqual(record['reason_code'], 'critic_still_blocks')
        self.assertEqual([c[0] for c in self.calls].count('repair'), self.config['repair']['max_rounds'])
        self.calls.clear()
        record = self.cut([verdict([finding()], 'c1'), verdict([], 'c1', 2)])
        self.assertEqual(record['reason_code'], 'critic_failed')
        self.assertNotIn('final', [c[0] for c in self.calls])

    def test_an_uncalibrated_critic_is_never_asked_and_the_cut_says_so(self):
        record = self.cut([], calibrated=False)
        self.assertEqual((record['status'], record['judged']), ('made', False))
        self.assertNotIn('critic', [c[0] for c in self.calls])

    def test_a_measured_gate_holds_a_cut(self):
        record = self.cut([verdict([], 'c1')], gates_ok=False)
        self.assertEqual((record['status'], record['reason_code']), ('held', 'gate_failed'))

    def test_codex_steps_never_run_when_the_profile_fails(self):
        job = {'day': 'mon', 'cut': 'long', 'piece_id': PIECE, 'week': '2026-11-16', 'python': 'py', 'date': '2026-11-16'}
        record = overnight.make_cut(job, self.config, self.runner([]), False, True)
        self.assertEqual(record['reason_code'], 'codex_profile')
        self.assertNotIn('critic', [c[0] for c in self.calls])

    def test_a_run_starts_once_and_keeps_its_record(self):
        self.config['steps']['critic'] = None
        self.config['steps']['repair'] = None
        with mock.patch.object(overnight, 'calibrated', return_value=False):
            record = overnight.run('primary', '2026-11-16', {'mon': PIECE, 'fri': PIECE}, self.config, self.runner([]))
        self.assertEqual([(c['day'], c['cut'], c['status']) for c in record['cuts']],
                         [(day, cut, 'made') for day in ('mon', 'fri') for cut in ('long', 'short')])
        self.assertEqual(overnight.read_json(overnight.run_path('2026-11-16', 'primary'))['state'], 'finished')
        with self.assertRaises(overnight.RunError):
            overnight.run('primary', '2026-11-16', {'mon': PIECE}, self.config, self.runner([]))
        block = overnight.lane_block(record)
        self.assertNotIn('file', block['cuts'][0])

    def test_only_lorimer_runs_and_never_waits_for_surface(self):
        args = ['run', '--role', 'primary', '--week', '2026-11-16']
        with mock.patch.object(overnight, 'board_read'), \
                mock.patch.object(overnight, 'due', return_value={'due': True, 'pieces': {'mon': PIECE}}), \
                mock.patch.object(overnight, 'run', return_value={'cuts': []}) as start, \
                mock.patch.object(overnight, 'board', return_value={}) as board, \
                mock.patch.object(overnight, 'wait_for_other', side_effect=AssertionError):
            for machine in ('SURFACE', 'unknown', ''):
                os.environ['COMPUTERNAME'] = machine
                self.assertEqual(overnight.main(args), 1)
            start.assert_not_called()
            os.environ['COMPUTERNAME'] = 'lorimer'
            self.assertEqual(overnight.main(args), 0)
            start.assert_called_once()
            self.assertEqual(board.call_args.args[1], [start.return_value])
        with self.assertRaisesRegex(overnight.RunError, 'no cuts'):
            overnight.run('standby', '2026-11-16', {'mon': PIECE}, self.config, self.runner([]))
        self.assertFalse(overnight.run_path('2026-11-16', 'standby').parent.exists())

    def test_the_run_names_every_held_cut_on_the_live_board_and_builds_no_page(self):
        # Reproduce the earlier split for boards built from historical run records.
        self.config['roles']['primary']['cuts'] = ['long']
        self.config['roles']['standby']['cuts'] = ['short']
        # Ruling (Krish, 2026-11-11): one live board, in Control Centre; the old board is a read-only archive; Ruling, Krish, 2026-11-13: the old boards are retired for good and redirect to it.
        records = [{'critic_calibrated': True, 'cuts': [
            {'day': 'mon', 'cut': 'long', 'piece_id': PIECE, 'status': 'made', 'url': 'https://drive.google.com/file/d/' + 'y' * 25 + '/view'}]},
            overnight.unfinished({'state': 'running', 'cuts': []}, 'standby', '2026-11-16', {'mon': PIECE}, self.config)]
        seen = []

        def run(argv):
            seen.append(argv)
            return Proc(out='{}')
        with mock.patch.object(overnight.shutil, 'which', return_value=None):
            result = overnight.board('2026-11-16', records, self.config, runner=run)
        flat = [' '.join(a) for a in seen]
        self.assertFalse([a for a in flat if 'week_board.py' in a or 'publish-web' in a or ' download ' in a], flat)
        filed = next(a for a in seen if 'board_session.py' in ' '.join(a) and 'add' in a)
        self.assertEqual(filed[filed.index('add') - 1], PIECE)
        data = json.loads(Path(filed[filed.index('add') + 1]).read_text())
        board_materials.validate(data, PIECE)
        self.assertEqual(data['status'], 'review')
        self.assertIn('Held: the short cut', data['note'])
        self.assertIn(overnight.REASONS['not_finished'], json.dumps(data))
        report = next(a for a in seen if 'board_session.py' in ' '.join(a) and 'blocked' in a)
        self.assertIn('Held: the short cut', report[report.index('blocked') + 1])
        self.assertEqual(seen[-1][-4:], ['touch', '2026-11-16', '--source', 'overnight'])
        self.assertEqual(result['held'], [{'day': 'mon', 'cut': 'short', 'reason_code': 'not_finished'}])
        self.assertEqual(result['filed'], ['mon'])
        self.assertTrue(result['touched'])
        self.assertIsNone(result['repair_round'])

    def test_a_held_cut_a_repair_could_mend_asks_for_one_repair_round(self):
        held = [{'day': 'wed', 'cut': 'long', 'reason_code': 'critic_still_blocks'}]
        with mock.patch.object(overnight.shutil, 'which', return_value=None):
            self.assertEqual(overnight.repair_round('2026-11-16', held, self.config, None), 'wanted')
        sent = []
        with mock.patch.object(overnight.shutil, 'which', return_value='/usr/bin/gh'):
            state = overnight.repair_round('2026-11-16', held, self.config, lambda argv: sent.append(argv) or Proc())
        self.assertEqual(state, 'dispatched')
        self.assertEqual(sent[0][:4], ['gh', 'workflow', 'run', 'repair-round.yml'])
        self.assertIsNone(overnight.repair_round('2026-11-16', [{'reason_code': 'needs_new_take'}], self.config, None))

    def test_earlier_materials_are_kept_beside_the_overnight_section(self):
        before = {'piece_id': PIECE, 'status': 'ready', 'note': 'Files prepared.', 'sections': [{'id': 'captions', 'title': 'Captions', 'copy': [{'label': 'a', 'text': 'b'}]}]}
        data = overnight.materials_for('mon', PIECE, [{'day': 'mon', 'cut': 'long', 'status': 'made', 'url': None}], before)
        self.assertEqual([s['id'] for s in data['sections']], ['captions', 'overnight'])
        self.assertEqual(data['status'], 'ready')
        again = overnight.materials_for('mon', PIECE, [{'day': 'mon', 'cut': 'long', 'status': 'made'}], data)
        self.assertEqual(again['note'].count('Overnight run:'), 1)
        self.assertTrue(again['note'].endswith('Files prepared.'))


if __name__ == '__main__':
    unittest.main()
