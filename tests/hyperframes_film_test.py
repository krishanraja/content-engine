"""HyperFrames as kit's opt-in film backend (scripts/quick-edit/hyperframes_film.py; docs/production/HYPERFRAMES.md).

The unit tests need no browser and no install: ffmpeg stands in for the CLI and a fixed answer stands in for Chrome.
The one film test runs only where the pinned CLI is installed (`npm ci --prefix vendor/hyperframes`), with ffmpeg,
Playwright for Python and the house fonts; the RealLayer tests need the pinned CLI, ffmpeg and a Chrome, and start
both for real. Anywhere else they skip, and they never run in CI.
"""
import contextlib
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts' / 'quick-edit'))

import hyperframes_film as hf  # noqa: E402
import kit  # noqa: E402

PAGE = '<!doctype html><html><head><style>body{background:#0C1512}</style></head><body class="tall">\n<div class="ec">x</div>\n</body></html>'


class Wrap(unittest.TestCase):
    def test_body_goes_into_one_root_with_its_length_size_and_background(self):
        out = hf.wrap(PAGE, (1080, 1920), 2, 'rgb(12, 21, 18)')
        self.assertIn('<body class="tall"><div id="kit-page" data-composition-id="kit-page" data-start="0" data-duration="2" '
                      'data-width="1080" data-height="1920" ', out)
        self.assertIn('width:1080px;height:1920px;background:rgb(12, 21, 18)">', out)
        self.assertTrue(out.endswith('<div class="ec">x</div>\n</div></body></html>'))
        self.assertEqual(out.count('data-composition-id'), 1)

    def test_fractional_lengths_are_written_plainly(self):
        self.assertIn('data-duration="1.5"', hf.wrap(PAGE, (1920, 1080), 1.5))

    def test_a_page_with_no_body_is_refused(self):
        with self.assertRaises(ValueError):
            hf.wrap('<div>no body</div>', (10, 10), 1)


class Environment(unittest.TestCase):
    def test_telemetry_is_forced_off_whatever_the_caller_set(self):
        env = hf.hf_env({'HYPERFRAMES_NO_TELEMETRY': '0', 'DO_NOT_TRACK': '0', 'PATH': '/bin'})
        self.assertEqual((env['HYPERFRAMES_NO_TELEMETRY'], env['DO_NOT_TRACK'], env['PATH']), ('1', '1', '/bin'))

    def test_no_secret_of_the_session_reaches_the_cli(self):
        env = hf.hf_env({'PATH': '/bin', 'HOME': '/root', 'ENGINE_OPERATOR_TOKEN': 'x', 'SUPABASE_SERVICE_ROLE_KEY': 'x',
                         'HYPERFRAMES_AUDIO_API_KEY': 'x', 'HYPERFRAMES_FFMPEG_PATH': '/usr/bin/ffmpeg'})
        self.assertLessEqual(set(env) - set(hf.NO_TELEMETRY) - {'HYPERFRAMES_BROWSER_PATH'}, set(hf.PASS_ENV))
        self.assertEqual((env['HOME'], env['HYPERFRAMES_FFMPEG_PATH']), ('/root', '/usr/bin/ffmpeg'))
        for secret in ('ENGINE_OPERATOR_TOKEN', 'SUPABASE_SERVICE_ROLE_KEY', 'HYPERFRAMES_AUDIO_API_KEY'):
            self.assertNotIn(secret, env)

    def test_browser_order_is_explicit_then_headless_shell_then_kits_browser(self):
        with tempfile.TemporaryDirectory() as tmp:
            explicit, shell, mine = (Path(tmp) / n for n in ('explicit', 'shell-dir', 'mine'))
            explicit.write_text('x')
            mine.write_text('x')
            shell.mkdir()
            (shell / 'chrome-headless-shell').write_text('x')
            with mock.patch.object(hf, 'HEADLESS_SHELLS', str(shell / 'chrome-headless-shell')):
                self.assertEqual(hf.browser_path({'HYPERFRAMES_BROWSER_PATH': str(explicit), 'MYMU_BROWSER': str(mine)}), str(explicit))
                self.assertEqual(hf.browser_path({'MYMU_BROWSER': str(mine)}), str(shell / 'chrome-headless-shell'))
            with mock.patch.object(hf, 'HEADLESS_SHELLS', str(Path(tmp) / 'none' / '*')):
                self.assertEqual(hf.browser_path({'MYMU_BROWSER': str(mine)}), str(mine))
                self.assertIsNone(hf.browser_path({'MYMU_BROWSER': 'msedge'}))  # a channel word, not a file
                self.assertIsNone(hf.browser_path({}))


class Frames(unittest.TestCase):
    def test_a_contiguous_sequence_becomes_an_ffmpeg_pattern_with_its_first_number(self):
        with tempfile.TemporaryDirectory() as tmp:
            for i in range(1, 4):
                (Path(tmp) / f'frame_{i:06d}.png').write_bytes(b'')
            pattern, first, count = hf.frame_pattern(tmp)
            self.assertEqual((pattern.name, first, count), ('frame_%06d.png', 1, 3))

    def test_gaps_and_empty_folders_are_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError):
                hf.frame_pattern(tmp)
            for i in (1, 3):
                (Path(tmp) / f'frame_{i:06d}.png').write_bytes(b'')
            with self.assertRaises(ValueError):
                hf.frame_pattern(tmp)

    def test_render_without_the_pinned_cli_names_the_install(self):
        with mock.patch.object(hf, 'bin_path', return_value=None):
            with self.assertRaises(RuntimeError) as e:
                hf.render('page', 'frames')
        self.assertIn('npm ci --prefix vendor/hyperframes', str(e.exception))


class Command(unittest.TestCase):
    """The command the adapter runs, with Popen stood in: `render` and nothing else, and every way out of it."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)
        self.chrome = self.dir / 'chrome'
        self.chrome.write_text('x')
        self.frames = self.dir / 'frames'
        self.frames.mkdir()
        for i in range(1, 3):
            (self.frames / f'frame_{i:06d}.png').write_bytes(b'')
        self.environ = {'PATH': '/bin', 'HYPERFRAMES_BROWSER_PATH': str(self.chrome), 'ENGINE_OPERATOR_TOKEN': 'x'}
        node = mock.patch.object(hf, 'node_version', return_value=(22, 24, 0))  # the Node guard has its own tests below
        node.start()
        self.addCleanup(node.stop)

    def tearDown(self):
        self.tmp.cleanup()

    def popen(self, returncode=0, communicate=('', '')):
        proc = mock.Mock(pid=12345, returncode=returncode)
        proc.communicate = mock.Mock(side_effect=communicate if isinstance(communicate, list) else [communicate])
        return mock.patch.object(hf.subprocess, 'Popen', return_value=proc), proc

    def test_only_the_render_verb_runs_with_telemetry_off_and_no_secrets(self):
        patch, _ = self.popen()
        with patch as popen:
            pattern, first, count = hf.render('page', self.frames, binary='hf', environ=self.environ)
        cmd, kw = popen.call_args.args[0], popen.call_args.kwargs
        self.assertEqual(cmd[:2], ['hf', 'render'])
        self.assertEqual(cmd[cmd.index('--format') + 1], 'png-sequence')
        self.assertFalse({'publish', 'share', 'cloud', '--docker'} & set(cmd))
        self.assertEqual((kw['env']['HYPERFRAMES_NO_TELEMETRY'], kw['env']['DO_NOT_TRACK']), ('1', '1'))
        self.assertNotIn('ENGINE_OPERATOR_TOKEN', kw['env'])
        self.assertEqual((pattern.name, first, count), ('frame_%06d.png', 1, 2))

    def test_no_browser_stops_before_the_cli_can_download_one(self):
        with mock.patch.object(hf, 'HEADLESS_SHELLS', str(self.dir / 'none' / '*')), mock.patch.object(hf.subprocess, 'Popen') as popen:
            with self.assertRaises(RuntimeError) as e:
                hf.render('page', self.frames, binary='hf', environ={'PATH': '/bin'})
        self.assertIn('HYPERFRAMES_BROWSER_PATH', str(e.exception))
        popen.assert_not_called()

    def test_a_failed_render_says_why(self):
        patch, _ = self.popen(returncode=1, communicate=('', 'line one\nChrome crashed'))
        with patch, self.assertRaises(RuntimeError) as e:
            hf.render('page', self.frames, binary='hf', environ=self.environ)
        self.assertIn('exit 1', str(e.exception))
        self.assertIn('Chrome crashed', str(e.exception))

    def test_a_render_past_its_time_is_stopped_with_everything_it_started(self):
        patch, proc = self.popen(communicate=[subprocess.TimeoutExpired('hf', 1)])
        with patch, mock.patch.object(hf, '_kill_tree') as kill, self.assertRaises(RuntimeError) as e:
            hf.render('page', self.frames, binary='hf', environ=self.environ, timeout=1)
        kill.assert_called_once_with(proc)
        self.assertIn('longer than 1 s', str(e.exception))


class Hardening(unittest.TestCase):
    """The three holes closed on 26 Dec 2026: the background update check, a `.env` read from the working folder, and
    the newer Node the 0.10 CLI needs."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.dir = Path(self.tmp.name)
        self.chrome = self.dir / 'chrome'
        self.chrome.write_text('x')
        self.project = self.dir / 'page'
        self.project.mkdir()
        self.frames = self.dir / 'frames'
        self.frames.mkdir()
        (self.frames / 'frame_000001.png').write_bytes(b'')
        self.environ = {'PATH': '/bin', 'HYPERFRAMES_BROWSER_PATH': str(self.chrome)}

    def run_render(self, node=(22, 19, 0)):
        seen = {}

        def started(cmd, **kw):
            seen.update(cmd=cmd, kw=kw, cwd_holds=os.listdir(kw['cwd']))
            proc = mock.Mock(pid=1, returncode=0)
            proc.communicate = mock.Mock(return_value=('', ''))
            return proc

        with mock.patch.object(hf, 'node_version', return_value=node), mock.patch.object(hf.subprocess, 'Popen', side_effect=started) as popen:
            try:
                hf.render(self.project, self.frames, binary='hf', environ=self.environ)
            finally:
                seen['calls'] = popen.call_count
        return seen

    def test_the_update_check_the_self_install_and_the_skills_refresh_are_forced_off(self):
        env = hf.hf_env({'PATH': '/bin', 'HYPERFRAMES_NO_UPDATE_CHECK': '0', 'HYPERFRAMES_NO_AUTO_INSTALL': '0', 'HYPERFRAMES_SKIP_SKILLS': '0'})
        self.assertEqual((env['HYPERFRAMES_NO_UPDATE_CHECK'], env['HYPERFRAMES_NO_AUTO_INSTALL'], env['HYPERFRAMES_SKIP_SKILLS']), ('1', '1', '1'))
        self.assertEqual(self.run_render()['kw']['env']['HYPERFRAMES_NO_UPDATE_CHECK'], '1')

    def test_the_cli_starts_in_a_new_empty_folder_that_is_gone_afterwards(self):
        seen = self.run_render()
        cwd = Path(seen['kw']['cwd'])
        self.assertEqual(seen['cwd_holds'], [])  # nothing in it: no .env for the CLI to read
        self.assertFalse(cwd.exists())
        self.assertNotIn(ROOT, [cwd, *cwd.parents])
        self.assertNotIn(Path.cwd(), [cwd])

    def test_paths_are_absolute_because_the_cli_runs_somewhere_else(self):
        cmd = self.run_render()['cmd']
        self.assertEqual(cmd[2], str(self.project.resolve()))
        self.assertEqual(cmd[cmd.index('-o') + 1], str(self.frames.resolve()))

    def test_a_page_may_not_pull_in_files_from_outside_its_folder(self):
        self.assertIn('--refuse-outside-files', self.run_render()['cmd'])

    def test_a_project_folder_with_a_dot_env_is_refused_before_the_cli_starts(self):
        (self.project / '.env').write_text('HYPERFRAMES_BROWSER_PATH=/somewhere/else\n')
        with self.assertRaises(RuntimeError) as e:
            self.run_render()
        self.assertIn('.env', str(e.exception))

    def test_an_old_node_stops_the_render_with_a_sentence_that_names_both_versions(self):
        with mock.patch.object(hf.subprocess, 'Popen') as popen, mock.patch.object(hf, 'node_version', return_value=(22, 18, 9)):
            with self.assertRaises(RuntimeError) as e:
                hf.render(self.project, self.frames, binary='hf', environ=self.environ)
        popen.assert_not_called()
        self.assertEqual(str(e.exception), 'HyperFrames 0.10.75 needs Node 22.19.0 or newer, and this machine runs Node 22.18.9: '
                                           'install Node 22.19.0 or newer, then run the command again.')

    def test_no_node_at_all_is_said_plainly(self):
        self.assertIn('no working `node` is on the PATH', hf.node_problem(None))
        self.assertEqual(hf.node_problem((22, 19, 0)), '')
        self.assertEqual(hf.node_problem((24, 0, 0)), '')
        self.assertIn('Node 20.11.1', hf.node_problem((20, 11, 1)))

    def test_node_is_read_from_the_path_the_cli_is_given(self):
        system = {k: os.environ[k] for k in ('SYSTEMROOT', 'WINDIR', 'COMSPEC', 'PATHEXT') if k in os.environ}  # a .cmd needs them
        empty = self.dir / 'bin'
        empty.mkdir()
        self.assertIsNone(hf.node_version({**system, 'PATH': str(empty)}))  # an empty folder: no node there
        fake = empty / ('node.cmd' if os.name == 'nt' else 'node')
        fake.write_text('@echo v22.19.3\n' if os.name == 'nt' else '#!/bin/sh\necho v22.19.3\n')
        fake.chmod(0o755)
        self.assertEqual(hf.node_version({**system, 'PATH': str(empty)}), (22, 19, 3))

    def test_the_node_floor_is_the_pins_own(self):
        pkg = json.loads((ROOT / 'vendor' / 'hyperframes' / 'package.json').read_text(encoding='utf-8'))
        self.assertEqual(pkg['engines']['node'], '>=' + '.'.join(str(n) for n in hf.MIN_NODE))
        lock = json.loads((ROOT / 'vendor' / 'hyperframes' / 'package-lock.json').read_text(encoding='utf-8'))
        self.assertEqual(lock['packages']['node_modules/hyperframes']['version'], hf.VERSION)
        self.assertEqual(lock['packages']['node_modules/hyperframes']['engines']['node'], pkg['engines']['node'])


class BodyLayout(unittest.TestCase):
    def test_the_root_keeps_the_layout_the_page_set_on_its_body(self):
        out = hf.wrap(PAGE, (1920, 1080), 6, 'rgb(12, 21, 18)', 'display:flex;padding-top:153.594px;')
        self.assertIn('background:rgb(12, 21, 18);display:flex;padding-top:153.594px">', out)

    def test_no_layout_writes_the_root_as_before(self):
        self.assertEqual(hf.wrap(PAGE, (1080, 1920), 2, 'rgb(12, 21, 18)', ''), hf.wrap(PAGE, (1080, 1920), 2, 'rgb(12, 21, 18)'))

    def test_a_layout_that_could_close_the_style_is_refused(self):
        for bad in ('display:flex">', 'x:"y"', '<b>'):
            with self.assertRaises(ValueError):
                hf.wrap(PAGE, (10, 10), 1, 'transparent', bad)

    def test_film_asks_the_page_for_it_and_a_stand_in_page_gives_none(self):
        self.assertEqual(hf._body_layout(_Page()), '')
        page = mock.Mock(evaluate=mock.Mock(return_value='display:flex'))
        self.assertEqual(hf._body_layout(page), 'display:flex')
        page.evaluate.assert_called_once_with(hf.BODY_LAYOUT_JS)


CLEAR_PAGE = ('<!doctype html><html><head><title>A dot</title><style>html,body{margin:0;background:transparent}'
              '.dot{position:absolute;left:100px;top:100px;width:200px;height:200px;border-radius:50%;background:rgb(126,240,192);'
              'animation:slide 1s linear forwards}@keyframes slide{from{transform:translateX(0)}to{transform:translateX(400px)}}'
              '</style></head><body>\n<div class="dot"></div>\n</body></html>')


class Words(unittest.TestCase):
    """A HyperFrames layer carries no words and no numbers (config/ve/tools.json)."""

    def test_a_page_of_shapes_draws_none(self):
        self.assertEqual(hf.words_in_page(CLEAR_PAGE), [])  # the <title> and the CSS are not drawn

    def test_text_numbers_shown_attributes_css_content_and_canvas_text_are_all_found(self):
        for page, part in (('<body><p>Hello</p></body>', 'Hello'), ('<body><span>42%</span></body>', '42%'),
                           ('<body><img alt="a chart"></body>', 'img alt: a chart'),
                           ('<body><svg><text x="1">Up</text></svg></body>', 'Up'),
                           ('<style>.a::after{content:"Q3"}</style><body></body>', 'CSS content: Q3'),
                           ('<body><script>c.fillText(label, 1, 1)</script></body>', 'canvas fillText')):
            with self.subTest(page=page):
                self.assertIn(part, hf.words_in_page(page))

    def test_punctuation_and_space_alone_are_not_words(self):
        self.assertEqual(hf.words_in_page('<body> \n <b> · </b> <i>—</i></body>'), [])
        self.assertEqual(hf.words_in_page('<style>.a::before{content:""}</style><body></body>'), [])

    def test_a_script_that_writes_text_into_the_page_is_found_without_running_it(self):
        for script, part in (('x.innerHTML="SALE 50%"', 'script writes text: innerHTML'),
                             ("document.getElementById('t').textContent=String.fromCharCode(57,57)+'%'", 'script writes text: textContent'),
                             ("t.textContent=String.fromCharCode(57)", 'script writes text: fromCharCode'),
                             ('el.insertAdjacentHTML("beforeend", s)', 'script writes text: insertAdjacentHTML'),
                             ('document.write(s)', 'script writes text: document.write'),
                             ('el.append(document.createTextNode(s))', 'script writes text: createTextNode'),
                             ('el.innerText = atob(s)', 'script writes text: atob'),
                             ('new  Function(s)()', 'script writes text: new Function')):
            with self.subTest(script=script):
                self.assertIn(part, hf.words_in_page(f'<body><div id="t"></div><script>{script}</script></body>'))
        # A script that only moves things is not a writer, and data a script reads is not a script.
        self.assertEqual(hf.words_in_page('<body><script>el.style.transform = "translateX(" + x + "px)"; evaluate(el)</script></body>'), [])
        self.assertEqual(hf.words_in_page('<body><script type="application/json">{"innerHTML": 1}</script></body>'), [])

    def test_counters_attribute_content_and_counting_list_markers_are_found(self):
        self.assertIn('CSS content from a counter or an attribute: counter(step)',
                      hf.words_in_page('<style>li::before{content:counter(step)}</style><body></body>'))
        self.assertIn('CSS content from a counter or an attribute: attr(data-n)',
                      hf.words_in_page('<body><i style="content:attr(data-n)"></i></body>'))
        self.assertIn('CSS list marker: decimal', hf.words_in_css('ol{list-style:decimal inside}'))
        self.assertIn('CSS list marker: upper-roman', hf.words_in_css('li{list-style-type:upper-roman}'))
        self.assertIn('CSS list marker: "A"', hf.words_in_css('li{list-style-type:"A"}'))
        for quiet in ('ul{list-style:none}', 'li{list-style-type:disc}', 'li{list-style:square inside url(dot.svg)}', 'li{list-style-type:"·"}',
                      '.a::after{content:""}', '.a{content:"counter(not one)" }'.replace('counter(not one)', '—')):
            self.assertEqual(hf.words_in_css(quiet), [], quiet)

    def test_elements_that_draw_their_own_words_or_cannot_be_read_are_found(self):
        for page, part in (('<body><input type="submit"></body>', 'input type=submit draws a label of its own'),
                           ('<body><input type="date"></body>', 'input type=date draws a label of its own'),
                           ('<body><video controls></video></body>', 'video controls draw a clock'),
                           ('<body><details></details></body>', 'details draws a label of its own'),
                           ('<body><iframe src="x.html"></iframe></body>', 'iframe: what is inside it cannot be read'),
                           ('<body><optgroup label="Q3"></optgroup></body>', 'optgroup label: Q3')):
            with self.subTest(page=page):
                self.assertIn(part, hf.words_in_page(page))
        self.assertEqual(hf.words_in_page('<body><input type="range"><video></video></body>'), [])

    def test_each_file_in_a_folder_is_read_as_what_it_is(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            (folder / 'index.html').write_text(CLEAR_PAGE.replace('</head>', '<link rel="stylesheet" href="s.css"><script src="move.js"></script></head>'), encoding='utf-8')
            # A stylesheet's own text and a script's own text are not words on the page.
            (folder / 's.css').write_text('.d{position:absolute;width:100px;height:100px;background:rgb(1,2,3)}', encoding='utf-8')
            (folder / 'move.js').write_text('const step = 12; function tick(el) { el.style.left = step + "px" }', encoding='utf-8')
            self.assertEqual(hf.words_in_folder(folder), [])
            (folder / 's.css').write_text('.d::after{content:"Q3"}', encoding='utf-8')
            (folder / 'move.js').write_text('el.textContent = label', encoding='utf-8')
            (folder / 'part.html').write_text('<div>Sale</div>', encoding='utf-8')
            (folder / 'mark.svg').write_text('<svg xmlns="http://www.w3.org/2000/svg"><text>Up</text></svg>', encoding='utf-8')
            self.assertEqual(hf.words_in_folder(folder), ['mark.svg: Up', 'move.js: script writes text: textContent', 'part.html: Sale',
                                                          's.css: CSS content: Q3'])
            # A library a person read and listed by its sha256 is not read as the page's own script; everything else still is.
            listed = {hf._sha256(folder / 'move.js'): 'a made-up library'}
            self.assertEqual(hf.words_in_folder(folder, listed), ['mark.svg: Up', 'part.html: Sale', 's.css: CSS content: Q3'])

    def test_no_library_is_listed_until_a_person_lists_one(self):
        tools = json.loads((ROOT / 'config' / 've' / 'tools.json').read_text(encoding='utf-8'))['tools']
        self.assertEqual(hf.known_libraries(), tools['hyperframes'].get('libraries') or {})
        for sha in hf.known_libraries():
            self.assertRegex(sha, r'^[0-9a-f]{64}$')


class PageFiles(unittest.TestCase):
    """The files a page names: found through its markup and its stylesheets, so they can go with it."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.dir = Path(self.tmp.name)

    def test_pictures_stylesheets_and_what_they_name_in_turn_are_all_found(self):
        (self.dir / 'art').mkdir()
        for name in ('sprite.png', 'art/glow.png', 'art/tile.png', 'art/big.png', 'poster.png'):
            (self.dir / name).write_bytes(b'png')
        (self.dir / 'art' / 'look.css').write_text('@import "more.css"; .a{background:url(glow.png)}', encoding='utf-8')
        (self.dir / 'art' / 'more.css').write_text(".b{background:url('tile.png?v=2#x')}", encoding='utf-8')
        (self.dir / 'page.html').write_text(
            '<html><head><link rel="stylesheet" href="art/look.css"><link rel="canonical" href="gone.html">'
            '<style>.c{background:url("data:image/png;base64,AAAA")}</style></head><body><img src="sprite.png" srcset="art/big.png 2x">'
            '<video poster="poster.png"></video><a href="elsewhere.html"></a><svg><use href="#shape"/></svg>'
            '<script src="https://cdn.example.com/lib.js"></script></body></html>', encoding='utf-8')
        files, remote, problems = hf.page_files(self.dir / 'page.html', self.dir)
        self.assertEqual(files, ['art/big.png', 'art/glow.png', 'art/look.css', 'art/more.css', 'art/tile.png', 'poster.png', 'sprite.png'])
        self.assertEqual(remote, ['https://cdn.example.com/lib.js'])
        self.assertEqual(problems, [])  # a link a person follows and a canonical address are not files the page draws with

    def test_a_file_that_is_not_there_or_is_outside_the_folder_is_named_in_a_sentence(self):
        (self.dir / 'in').mkdir()
        (self.dir / 'secret.png').write_bytes(b'png')
        (self.dir / 'in' / 'page.html').write_text('<body><img src="gone.png"><img src="../secret.png"><img src="/etc/passwd">'
                                                   '<img src="file:///etc/passwd"></body>', encoding='utf-8')
        files, remote, problems = hf.page_files(self.dir / 'in' / 'page.html', self.dir / 'in')
        self.assertEqual((files, remote), ([], []))
        self.assertEqual(problems, ['page.html names gone.png, and no such file is there',
                                    "page.html names ../secret.png, which is outside the page's folder",
                                    'page.html names /etc/passwd, which is not a file beside the page',
                                    'page.html names file:///etc/passwd, which is not a file beside the page'])


class Probe(unittest.TestCase):
    """What the page did when it ran in Chrome, turned into refusals. Chrome itself is in RealLayer."""

    def test_the_probe_runs_before_any_script_of_the_pages_own(self):
        for doc, before in (('<!doctype html><html><head><script>a()</script></head><body></body></html>', '<script>a()'),
                            ('<html><body><script>a()</script></body></html>', '<body>'),
                            ('<!doctype html><script>a()</script>', '<script>a()'), ('<p></p>', '<p>')):
            with self.subTest(doc=doc):
                made = hf._with_probe(doc, 2)
                self.assertLess(made.index('<script data-layer-probe>'), made.index(before))
                self.assertIn('const SECONDS = 2, STEPS = 12', made)
        self.assertTrue(hf._with_probe('<!doctype html><html></html>', 1).startswith('<!doctype html><html><script data-layer-probe>'))
        self.assertIn('STEPS = 60', hf._with_probe('<p></p>', 30))  # never more than sixty moments, never fewer than four
        self.assertIn('STEPS = 4', hf._with_probe('<p></p>', 0.2))

    def test_a_clean_run_is_no_problem_and_each_finding_is_one_sentence(self):
        self.assertEqual(hf.probe_problems(CLEAN_RUN), [])
        self.assertEqual(hf.probe_problems(dict(CLEAN_RUN, errors=['Uncaught ReferenceError: gsap is not defined'])), [])  # kept in the receipt
        words = hf.probe_problems(dict(CLEAN_RUN, text=['99%'], canvas=['fillText: A1']))
        self.assertEqual(len(words), 1)
        self.assertIn('draws words or numbers when it runs', words[0])
        self.assertIn('99%; canvas fillText: A1', words[0])
        failed = hf.probe_problems(dict(CLEAN_RUN, failed=['img sprite.png']))
        self.assertIn('names files that did not load', failed[0])
        self.assertIn('img sprite.png', failed[0])
        ground = dict(CLEAN_RUN, background=['<body> rgb(17, 34, 51)'])
        self.assertIn('paints a background on its <html> or <body> (<body> rgb(17, 34, 51))', hf.probe_problems(ground)[0])
        self.assertEqual(hf.probe_problems(ground, body_background=False), [])  # a kit page's own ground is left out on purpose
        self.assertEqual(len(hf.probe_problems(dict(ground, text=['7'], failed=['img a.png']))), 3)

    def test_the_size_and_length_a_composition_states_are_read_from_its_root(self):
        doc = hf.wrap('<html><body></body></html>', (540, 960), 2.5)
        self.assertEqual(hf._composition(doc), (2.5, (540, 960)))
        self.assertEqual(hf._composition('<html><body></body></html>'), (None, None))

    def test_a_page_that_cannot_be_read_is_never_called_word_free(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = Path(tmp) / 'page'
            project.mkdir()
            (project / 'index.html').write_text(CLEAR_PAGE, encoding='utf-8')
            with mock.patch.object(hf, 'browser_path', return_value=None), self.assertRaises(RuntimeError) as e:
                hf.probe(project, 1, (64, 64), environ={})
            self.assertIn('no Chrome to read the page with', str(e.exception))
            silent = mock.Mock(returncode=0)
            silent.communicate.return_value = ('<html></html>', '')
            with mock.patch.object(hf, 'browser_path', return_value='/chrome'), mock.patch.object(hf.subprocess, 'Popen', return_value=silent) as popen:
                with self.assertRaises(RuntimeError) as e:
                    hf.probe(project, 1, (64, 64), environ={'PATH': '/bin', 'ANTHROPIC_API_KEY': 'x'})
                self.assertIn('could not be read in Chrome', str(e.exception))
                cmd, kwargs = popen.call_args[0][0], popen.call_args[1]
                self.assertEqual(cmd[0], '/chrome')
                self.assertIn('--dump-dom', cmd)
                self.assertNotIn('ANTHROPIC_API_KEY', kwargs['env'])  # the same closed environment the CLI gets
                self.assertNotEqual(Path(kwargs['cwd']).resolve(), Path.cwd().resolve())
                half = __import__('base64').b64encode(json.dumps(dict(CLEAN_RUN, done=False)).encode()).decode()
                silent.communicate.return_value = (f'<html data-layer-probe-result="{half}"></html>', '')
                with self.assertRaises(RuntimeError) as e:
                    hf.probe(project, 1, (64, 64), environ={})
                self.assertIn('did not finish', str(e.exception))
                whole = __import__('base64').b64encode(json.dumps(CLEAN_RUN).encode()).decode()
                silent.communicate.return_value = (f'<html data-layer-probe-result="{whole}"></html>', '')
                self.assertEqual(hf.probe(project, 1, (64, 64), environ={}), CLEAN_RUN)
            self.assertEqual(sorted(p.name for p in project.iterdir()), ['index.html'])  # nothing is written beside the page


def _clip(path, seconds=0.2, clear=True, size='64x64', box=True, moves=True):
    """A synthetic ProRes 4444 clip: a white box that slides one pixel a frame (or holds still, or is absent), on nothing
    at all (clear) or on opaque black."""
    x = '(8+N)' if moves else '8'
    inside = f'between(X,{x},{x}+24)*between(Y,8,32)' if box else '0'
    alpha = f'255*{inside}' if clear else '255'
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'lavfi', '-i', f'color=c=black:s={size}:r=30:d={seconds},format=rgba',
                    '-vf', f"geq=r='255*{inside}':g='255*{inside}':b='255*{inside}':a='{alpha}'", '-c:v', 'prores_ks', '-profile:v', '4444',
                    '-pix_fmt', 'yuva444p10le', str(path)], check=True)


def _png_frames(folder, count=6, clear=True, box=True, moves=True):
    from PIL import Image  # noqa: PLC0415
    Path(folder).mkdir(parents=True, exist_ok=True)
    for i in range(1, count + 1):
        im = Image.new('RGBA', (64, 64), (0, 0, 0, 0 if clear else 255))
        if box:
            step = i if moves else 0
            im.paste((255, 255, 255, 255), (8 + step, 8, 32 + step, 32))
        im.save(Path(folder) / f'frame_{i:06d}.png')


# What probe() answers for a page that draws no word, loads every file and paints no ground: the stand-in for Chrome in
# the tests that stand ffmpeg in for the CLI.
CLEAN_RUN = {'text': [], 'canvas': [], 'failed': [], 'errors': [], 'background': [], 'times': [0, 0.5, 1], 'seeked': 1, 'done': True}


@unittest.skipUnless(shutil.which('ffmpeg') and shutil.which('ffprobe'), 'ffmpeg is not on the PATH')
class Layers(unittest.TestCase):
    """Transparent output: ProRes 4444 with alpha, and RGBA frames. The CLI is stood in by ffmpeg-made synthetic clips."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.dir = Path(self.tmp.name)
        self.cmds, self.projects = [], []

    @contextlib.contextmanager
    def cli(self, clear=True, seconds=0.2, write=True, box=True, moves=True, ran=None):
        """The CLI stood in by ffmpeg and Chrome by a fixed answer (`ran`, a clean page unless given). Yields the stand-in
        for the CLI; self.projects holds what each render was given: the files in its composition folder."""
        def run(project, output, fps, fmt, extra, timeout, binary, environ):
            self.cmds.append((fmt, list(extra)))
            self.projects.append({p.relative_to(project).as_posix(): p.read_bytes() for p in Path(project).rglob('*') if p.is_file()}
                                 if Path(project).is_dir() else {})
            if not write:
                return
            if fmt == 'mov':
                _clip(output, seconds, clear, box=box, moves=moves)
            else:
                _png_frames(output, round(seconds * fps), clear, box=box, moves=moves)
        with mock.patch.object(hf, '_run', side_effect=run) as cli, \
                mock.patch.object(hf, 'probe', return_value=dict(CLEAN_RUN, **(ran or {}))) as self.chrome:
            yield cli

    def test_prores_4444_is_asked_for_by_name_and_its_alpha_is_measured(self):
        with self.cli():
            facts = hf.render_layer('page', self.dir / 'layer.mov', 30, 'prores4444', seconds=0.2)
        self.assertEqual(self.cmds, [('mov', ['--prores-profile', '4444'])])
        self.assertEqual((facts['codec'], facts['profile'], facts['frames'], facts['width'], facts['height']), ('prores', '4444', 6, 64, 64))
        self.assertTrue(facts['pix_fmt'].startswith('yuva444p'))
        self.assertEqual((facts['alpha_min'], facts['alpha_max']), (0, 255))
        self.assertEqual(facts['sha256'], hf._sha256(self.dir / 'layer.mov'))
        self.assertEqual((facts['tool'], facts['version'], facts['format']), ('hyperframes', hf.VERSION, 'prores4444'))

    def test_rgba_frames_are_asked_for_as_a_png_sequence_and_read_the_same_way(self):
        with self.cli():
            facts = hf.render_layer('page', self.dir / 'frames', 30, 'rgba', seconds=0.2)
        self.assertEqual(self.cmds, [('png-sequence', [])])
        self.assertEqual((facts['pix_fmt'], facts['frames'], facts['pattern'], facts['first']), ('rgba', 6, 'frame_%06d.png', 1))
        self.assertEqual((facts['alpha_min'], facts['alpha_max']), (0, 255))
        self.assertRegex(facts['sha256'], r'^[0-9a-f]{64}$')

    def test_a_layer_that_is_opaque_everywhere_is_refused(self):
        for kind, out in (('prores4444', 'solid.mov'), ('rgba', 'solid-frames')):
            with self.subTest(kind=kind), self.cli(clear=False), self.assertRaises(RuntimeError) as e:
                hf.render_layer('page', self.dir / out, 30, kind, seconds=0.2)
            self.assertIn('opaque in every frame', str(e.exception))

    def test_a_layer_with_nothing_drawn_on_it_is_refused(self):
        for kind, out in (('prores4444', 'empty.mov'), ('rgba', 'empty-frames')):
            with self.subTest(kind=kind), self.cli(box=False), self.assertRaises(RuntimeError) as e:
                hf.render_layer('page', self.dir / out, 30, kind, seconds=0.2)
            self.assertIn('clear in every frame: nothing was drawn', str(e.exception))

    def test_a_layer_that_never_moves_is_refused(self):
        for kind, out in (('prores4444', 'still.mov'), ('rgba', 'still-frames')):
            with self.subTest(kind=kind), self.cli(moves=False), self.assertRaises(RuntimeError) as e:
                hf.render_layer('page', self.dir / out, 30, kind, seconds=0.2)
            self.assertIn('the layer never moves', str(e.exception))
        with self.cli():
            self.assertEqual(hf.render_layer('page', self.dir / 'moving.mov', 30, 'prores4444', seconds=0.2)['moving_frames'], 6)

    def test_a_refused_layer_leaves_nothing_behind_and_the_same_name_can_be_used_again(self):
        for kind, out in (('prores4444', 'layer.mov'), ('rgba', 'frames')):
            with self.subTest(kind=kind):
                for refused in ({'clear': False}, {'box': False}, {'moves': False}, {'seconds': 0.1}, {'write': False}):
                    with self.cli(**refused), self.assertRaises((RuntimeError, ValueError)):
                        hf.render_layer('page', self.dir / out, 30, kind, seconds=0.2)
                    self.assertEqual([p.name for p in self.dir.iterdir()], [], refused)  # no file, no working folder
                with self.cli():
                    hf.render_layer('page', self.dir / out, 30, kind, seconds=0.2)  # the corrected page, to the same name
                self.assertEqual([p.name for p in self.dir.iterdir()], [out])
                shutil.rmtree(self.dir / out) if kind == 'rgba' else (self.dir / out).unlink()

    def test_a_cli_that_fails_or_is_stopped_leaves_nothing_behind_either(self):
        with mock.patch.object(hf, '_run', side_effect=RuntimeError('HyperFrames render took longer than 900 s and was stopped')):
            with self.assertRaises(RuntimeError):
                hf.render_layer('page', self.dir / 'late.mov', 30, 'prores4444')
        self.assertEqual(list(self.dir.iterdir()), [])

    def test_the_wrong_number_of_frames_is_refused(self):
        with self.cli(seconds=0.2), self.assertRaises(RuntimeError) as e:
            hf.render_layer('page', self.dir / 'short.mov', 30, 'prores4444', seconds=1)
        self.assertIn('6 frames, 30 wanted', str(e.exception))

    def test_nothing_is_written_over_and_the_ending_matches_the_format(self):
        (self.dir / 'there.mov').write_bytes(b'x')
        with self.cli() as run:
            with self.assertRaises(RuntimeError) as e:
                hf.render_layer('page', self.dir / 'there.mov', 30, 'prores4444')
            self.assertIn('already exists', str(e.exception))
            with self.assertRaises(RuntimeError) as e:
                hf.render_layer('page', self.dir / 'layer.mp4', 30, 'prores4444')
            self.assertIn('.mov file', str(e.exception))
            with self.assertRaises(RuntimeError) as e:
                hf.render_layer('page', self.dir / 'layer.webm', 30, 'vp9')
            self.assertIn('prores4444, rgba', str(e.exception))
            run.assert_not_called()
        self.assertEqual((self.dir / 'there.mov').read_bytes(), b'x')

    def test_a_render_that_writes_no_file_is_not_called_a_success(self):
        with self.cli(write=False), self.assertRaises(RuntimeError) as e:
            hf.render_layer('page', self.dir / 'none.mov', 30, 'prores4444')
        self.assertIn('wrote no file', str(e.exception))

    def test_a_file_with_no_alpha_channel_reads_as_fully_opaque(self):
        flat = self.dir / 'flat.mp4'
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'lavfi', '-i', 'color=c=red:s=64x64:r=30:d=0.2', '-pix_fmt', 'yuv420p', str(flat)], check=True)
        self.assertEqual(hf.alpha_range(flat), (255, 255))
        self.assertFalse(hf.has_alpha('yuv420p'))
        for name in ('yuva444p12le', 'yuva444p10le', 'rgba', 'rgba64be', 'gbrap', 'ya8'):
            self.assertTrue(hf.has_alpha(name), name)

    def test_one_page_becomes_a_layer_with_a_receipt_beside_it(self):
        page = self.dir / 'dot.html'
        page.write_text(CLEAR_PAGE, encoding='utf-8')
        with self.cli(seconds=1):
            facts = hf.layer(page, self.dir / 'dot.mov', 'prores4444', (64, 64), 1)
        receipt = json.loads((self.dir / 'dot.mov.receipt.json').read_text(encoding='utf-8'))
        self.assertEqual(receipt, facts)
        self.assertEqual((receipt['origin'], receipt['source'], receipt['words_found'], receipt['frames']), ('rendered', 'dot.html', 0, 30))
        self.assertEqual(receipt['source_sha256'], __import__('hashlib').sha256(CLEAR_PAGE.encode()).hexdigest())
        sys.path.insert(0, str(ROOT / 'scripts'))
        from velib.compile import generated_plate_problem, layer_receipt_problem  # noqa: PLC0415
        asset = dict(receipt['asset'], id='dot', path='layers/dot.mov')
        self.assertEqual((asset['tool'], asset['sha256'], asset['job_id']), ('hyperframes', receipt['sha256'], 'hyperframes:' + receipt['source_sha256'][:16]))
        self.assertEqual(generated_plate_problem(asset, 'clip'), '')  # the receipt's record is the one compile asks for
        # compile then reads this very receipt beside this very file, and the file's own alpha channel.
        self.assertEqual(layer_receipt_problem(asset, self.dir / 'dot.mov'), '')
        self.assertIn('does not match the sha256', layer_receipt_problem(dict(asset, sha256='0' * 64), self.dir / 'dot.mov'))

    def test_the_receipt_says_what_the_word_check_read_and_what_it_cannot_see(self):
        page = self.dir / 'dot.html'
        page.write_text(CLEAR_PAGE, encoding='utf-8')
        with self.cli(seconds=1, ran={'errors': ['Uncaught ReferenceError: gsap is not defined'], 'times': [0, 0.25, 0.5, 0.75, 1], 'seeked': 2}):
            receipt = hf.layer(page, self.dir / 'dot.mov', 'prores4444', (64, 64), 1)
        self.assertEqual(receipt['word_check'], {'files_read': 1, 'moments_read': 5, 'animations_seeked': 2,
                                                 'script_errors': ['Uncaught ReferenceError: gsap is not defined'], 'not_seen': hf.PROBE_BLIND})
        self.assertIn('inside an image or video file', hf.PROBE_BLIND)
        self.assertIn('at a moment between the ones read', hf.PROBE_BLIND)
        self.assertEqual((receipt['files'], receipt['remote'], receipt['moving_frames']), ([], [], 30))
        self.chrome.assert_called_once()

    def test_what_the_page_does_when_it_runs_refuses_it_before_anything_renders(self):
        page = self.dir / 'dot.html'
        page.write_text(CLEAR_PAGE, encoding='utf-8')
        for ran, part in (({'text': ['99%']}, 'draws words or numbers when it runs'), ({'canvas': ['fillText: A1']}, 'canvas fillText: A1'),
                          ({'failed': ['img sprite.png']}, 'names files that did not load'),
                          ({'background': ['<body> rgb(17, 34, 51)']}, 'paints a background on its <html> or <body>')):
            with self.subTest(ran=ran), self.cli(ran=ran) as run, self.assertRaises(RuntimeError) as e:
                hf.layer(page, self.dir / 'dot.mov', 'prores4444', (64, 64), 1)
            run.assert_not_called()
            self.assertIn(part, str(e.exception))
            self.assertEqual(sorted(p.name for p in self.dir.iterdir()), ['dot.html'])  # no layer and no receipt
        with self.cli() as run, mock.patch.object(hf, 'probe', side_effect=RuntimeError('the page could not be read in Chrome')):
            with self.assertRaises(RuntimeError):
                hf.layer(page, self.dir / 'dot.mov', 'prores4444', (64, 64), 1)
            run.assert_not_called()

    def test_a_single_page_takes_the_files_it_names_with_it(self):
        (self.dir / 'art').mkdir()
        (self.dir / 'sprite.png').write_bytes(b'sprite bytes')
        (self.dir / 'art' / 'glow.png').write_bytes(b'glow bytes')
        (self.dir / 'look.css').write_text('.dot{background-image:url(art/glow.png)}', encoding='utf-8')
        (self.dir / 'unrelated.txt').write_text('not named by the page', encoding='utf-8')
        page = self.dir / 'img.html'
        page.write_text(CLEAR_PAGE.replace('</head>', '<link rel="stylesheet" href="look.css"></head>')
                        .replace('<div class="dot"></div>', '<img class="dot" src="sprite.png">'), encoding='utf-8')
        with self.cli(seconds=1):
            receipt = hf.layer(page, self.dir / 'img.mov', 'prores4444', (64, 64), 1)
        given = self.projects[0]
        self.assertEqual(sorted(given), ['art/glow.png', 'index.html', 'look.css', 'sprite.png'])  # each where the page looks for it
        self.assertEqual((given['sprite.png'], given['art/glow.png']), (b'sprite bytes', b'glow bytes'))
        self.assertEqual(receipt['files'], [{'name': name, 'sha256': hf._sha256(self.dir / name)} for name in ('art/glow.png', 'look.css', 'sprite.png')])
        self.assertEqual(receipt['word_check']['files_read'], 4)
        self.assertEqual(receipt['source_sha256'], __import__('hashlib').sha256(page.read_bytes()).hexdigest())

    def test_a_page_that_names_a_file_it_cannot_have_is_refused_before_anything_renders(self):
        (self.dir / 'in').mkdir()
        (self.dir / 'outside.png').write_bytes(b'x')
        for name, part in (('gone.png', 'names gone.png, and no such file is there'), ('../outside.png', "which is outside the page's folder")):
            page = self.dir / 'in' / 'img.html'
            page.write_text(CLEAR_PAGE.replace('<div class="dot"></div>', f'<img class="dot" src="{name}">'), encoding='utf-8')
            for source in (page, page.parent):  # the single page, and the same page given as a folder
                (page.parent / 'index.html').write_text(hf.wrap(page.read_text(encoding='utf-8'), (64, 64), 1), encoding='utf-8')
                page_or_folder = source if source.is_dir() else page
                if source.is_file():
                    (page.parent / 'index.html').unlink()
                with self.subTest(name=name, source=source.name), self.cli() as run, self.assertRaises(RuntimeError) as e:
                    hf.layer(page_or_folder, self.dir / 'img.mov', 'prores4444', (64, 64), 1)
                run.assert_not_called()
                self.chrome.assert_not_called()
                self.assertIn(part, str(e.exception))

    def test_a_folder_with_its_stylesheet_and_script_in_files_of_their_own_becomes_a_layer(self):
        folder = self.dir / 'proj'
        folder.mkdir()
        doc = CLEAR_PAGE.replace('</head>', '<link rel="stylesheet" href="s.css"><script src="move.js"></script></head>')
        (folder / 'index.html').write_text(hf.wrap(doc, (64, 64), 1), encoding='utf-8')
        (folder / 's.css').write_text('.d{position:absolute;width:100px;height:100px;background:rgb(1,2,3)}', encoding='utf-8')
        (folder / 'move.js').write_text('const step = 12; function tick(el) { el.style.left = step + "px" }', encoding='utf-8')
        with self.cli(seconds=1) as run:
            receipt = hf.layer(folder, self.dir / 'proj.mov', 'prores4444', seconds=1)
        self.assertEqual(Path(run.call_args[0][0]), folder)  # a folder is rendered as it is
        self.assertEqual([f['name'] for f in receipt['files']], ['index.html', 'move.js', 's.css'])
        self.assertEqual(receipt['word_check']['files_read'], 3)
        lines = '\n'.join(f'{f["sha256"]}  {f["name"]}' for f in receipt['files'])
        self.assertEqual(receipt['source_sha256'], __import__('hashlib').sha256(lines.encode()).hexdigest())  # every file counts, pictures too
        (folder / 's.css').write_text('.d::after{content:"Q3"}', encoding='utf-8')
        with self.cli() as run, self.assertRaises(RuntimeError) as e:
            hf.layer(folder, self.dir / 'again.mov', 'prores4444', seconds=1)
        run.assert_not_called()
        self.assertIn('s.css: CSS content: Q3', str(e.exception))

    def test_a_page_with_words_or_numbers_is_refused_before_anything_renders(self):
        page = self.dir / 'stat.html'
        page.write_text('<html><body><div>Up 42% this year</div></body></html>', encoding='utf-8')
        with self.cli() as run, self.assertRaises(RuntimeError) as e:
            hf.layer(page, self.dir / 'stat.mov', 'prores4444', (64, 64), 1)
        run.assert_not_called()
        self.assertIn('draws words or numbers', str(e.exception))
        self.assertIn('Up 42% this year', str(e.exception))
        self.assertFalse((self.dir / 'stat.mov.receipt.json').exists())

    def test_a_single_page_needs_its_size_and_length_and_a_folder_needs_its_index(self):
        page = self.dir / 'dot.html'
        page.write_text(CLEAR_PAGE, encoding='utf-8')
        (self.dir / 'empty').mkdir()
        with self.cli() as run:
            with self.assertRaises(RuntimeError) as e:
                hf.layer(page, self.dir / 'a.mov')
            self.assertIn('--size WIDTHxHEIGHT and --seconds S', str(e.exception))
            with self.assertRaises(RuntimeError) as e:
                hf.layer(self.dir / 'empty', self.dir / 'b.mov')
            self.assertIn('no index.html', str(e.exception))
            run.assert_not_called()

    def test_the_layer_command_reports_a_refusal_as_one_sentence_and_exit_1(self):
        page = self.dir / 'stat.html'
        page.write_text('<html><body><div>Hello</div></body></html>', encoding='utf-8')
        import contextlib  # noqa: PLC0415
        import io  # noqa: PLC0415
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            code = hf.main_layer(['layer', str(page), '--out', str(self.dir / 'x.mov'), '--size', '64x64', '--seconds', '1'])
            usage = hf.main_layer(['layer', '--out', str(self.dir / 'x.mov')])
        self.assertEqual((code, usage), (1, 2))
        self.assertIn('The layer was not made: the page draws words or numbers', err.getvalue())


class LayerFailures(unittest.TestCase):
    def test_the_drawer_refuses_words_and_wraps_every_failure_as_a_kit_error(self):
        d = hf.HyperFramesDrawer(kit)
        d._base = mock.Mock(page=mock.Mock(return_value=_Page()))
        with mock.patch.object(hf, 'render_layer') as render, self.assertRaises(kit.KitError) as e:
            d.layer('<html><body></body></html>', (1080, 1920), 'plate.mov', 2)  # the stand-in page settles to <p>x</p>
        render.assert_not_called()
        self.assertIn('plate.mov: the page draws words or numbers', str(e.exception))
        with mock.patch.object(hf, 'words_in_page', return_value=[]), mock.patch.object(hf, 'probe', return_value=dict(CLEAN_RUN)), \
                mock.patch.object(hf, 'render_layer', side_effect=RuntimeError('opaque')):
            with self.assertRaises(kit.KitError) as e:
                d.layer('<html><body></body></html>', (1080, 1920), 'plate.mov', 2)
        self.assertEqual(str(e.exception), 'plate.mov: opaque')
        # What the settled page does when it runs is read too; a kit page's own ground on <body> is left out on purpose.
        ran = dict(CLEAN_RUN, text=['99%'], background=['<body> rgb(12, 21, 18)'])
        with mock.patch.object(hf, 'words_in_page', return_value=[]), mock.patch.object(hf, 'probe', return_value=ran), \
                mock.patch.object(hf, 'render_layer') as render, self.assertRaises(kit.KitError) as e:
            d.layer('<html><body></body></html>', (1080, 1920), 'plate.mov', 2)
        render.assert_not_called()
        self.assertIn('plate.mov: the page draws words or numbers when it runs', str(e.exception))
        self.assertNotIn('paints a background', str(e.exception))
        with mock.patch.object(hf, 'words_in_page', return_value=[]), mock.patch.object(hf, 'probe', return_value=dict(ran, text=[])), \
                mock.patch.object(hf, 'render_layer', return_value={'frames': 60}) as render:
            self.assertEqual(d.layer('<html><body></body></html>', (1080, 1920), 'plate.mov', 2)[1], {'frames': 60})


class _Page:
    """Just enough of a Playwright page for HyperFramesDrawer.film to reach the render."""

    def set_viewport_size(self, _):
        pass

    def set_content(self, *_, **__):
        pass

    def evaluate(self, js, *_):
        if js == kit.CHECK_JS:
            return []
        if 'outerHTML' in js:
            return '<!doctype html><html><body><p>x</p></body></html>'
        if 'backgroundColor' in js:
            return 'rgb(12, 21, 18)'
        return True


class FilmFailures(unittest.TestCase):
    def test_every_way_the_render_can_fail_reaches_kits_caller_as_a_kit_error(self):
        d = hf.HyperFramesDrawer(kit)
        d._base = mock.Mock(page=mock.Mock(return_value=_Page()))
        for err in (RuntimeError('render failed'), ValueError('gaps'), OSError(8, 'Exec format error')):
            with self.subTest(err=type(err).__name__), mock.patch.object(hf, 'render', side_effect=err):
                with self.assertRaises(kit.KitError) as e:
                    d.film('<html><body></body></html>', (1080, 1920), 'end.mp4', 2)
                self.assertTrue(str(e.exception).startswith('end.mp4: '))

    def test_a_short_sequence_is_refused(self):
        d = hf.HyperFramesDrawer(kit)
        d._base = mock.Mock(page=mock.Mock(return_value=_Page()))
        with mock.patch.object(hf, 'render', return_value=(Path('f%06d.png'), 1, 59)), mock.patch.object(kit, 'encode_frames') as enc:
            with self.assertRaises(kit.KitError) as e:
                d.film('<html><body></body></html>', (1080, 1920), 'end.mp4', 2)
        self.assertIn('59 frames, 60 wanted', str(e.exception))
        enc.assert_not_called()


class Pin(unittest.TestCase):
    def test_the_cli_is_pinned_exactly_and_outside_the_root_workspaces(self):
        pkg = json.loads((ROOT / 'vendor' / 'hyperframes' / 'package.json').read_text(encoding='utf-8'))
        self.assertEqual(pkg['dependencies'], {'hyperframes': hf.VERSION})
        self.assertTrue((ROOT / 'vendor' / 'hyperframes' / 'package-lock.json').exists())
        root = json.loads((ROOT / 'package.json').read_text(encoding='utf-8'))
        self.assertFalse(any(w.startswith('vendor') for w in root.get('workspaces', [])))
        self.assertNotIn('hyperframes', {**root.get('dependencies', {}), **root.get('devDependencies', {})})

    def test_install_scripts_are_off(self):
        self.assertIn('ignore-scripts=true', (ROOT / 'vendor' / 'hyperframes' / '.npmrc').read_text(encoding='utf-8').splitlines())


class CheckJudgement(unittest.TestCase):
    """`check` with the filming stood in: what it films, and that one failing card fails the whole check."""

    def run_check(self, ssim):
        films = []

        class Drawer:
            def __init__(self, _kit):
                self._base = mock.Mock(film=lambda doc, size, mp4, seconds: films.append(Path(mp4).name))

            def film(self, doc, size, mp4, seconds):
                films.append(Path(mp4).name)
                return []

            def close(self):
                pass

        import brand  # noqa: PLC0415
        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(hf, 'HyperFramesDrawer', Drawer), \
                mock.patch.object(brand, 'font_css', return_value=''), mock.patch.object(brand, 'brand_uri', return_value='data:,'), \
                mock.patch.object(hf, 'node_version', return_value=(22, 24, 0)), \
                mock.patch.object(hf, '_frame_hashes', side_effect=lambda mp4: [f'h{i}' for i in range(180 if '16x9' in str(mp4) else 60)]), \
                mock.patch.object(hf, '_streams', return_value=[{'codec_name': 'h264'}]), \
                mock.patch.object(hf, '_ssim', side_effect=lambda a, b: ssim(Path(a).name)):
            report = hf.check(tmp)
            written = json.loads((Path(tmp) / 'report.json').read_text(encoding='utf-8'))
        self.assertEqual(report, written)
        return report, films

    def test_both_closes_are_filmed_in_both_shapes_once_by_playwright_and_twice_by_hyperframes(self):
        report, films = self.run_check(lambda name: 0.999)
        self.assertEqual(list(report['cards']), ['statement', 'outro'])
        self.assertEqual((report['cards']['statement']['date'], report['cards']['outro']['date']), ('2026-11-16', '2026-12-28'))
        self.assertEqual(len(films), 12)
        self.assertEqual(films[:3], ['statement-playwright-16x9.mp4', 'statement-hyperframes-16x9-1.mp4', 'statement-hyperframes-16x9-2.mp4'])
        self.assertTrue(report['pass'])
        self.assertEqual((report['hyperframes'], report['node'], report['ssim_floor']), (hf.VERSION, '22.24.0', 0.995))

    def test_one_card_under_the_floor_fails_the_whole_check(self):
        report, _ = self.run_check(lambda name: 0.992666 if name.startswith('statement') else 1.0)
        self.assertFalse(report['pass'])
        self.assertFalse(report['cards']['statement']['shapes']['16x9']['pass'])
        self.assertTrue(report['cards']['outro']['shapes']['16x9']['pass'])

    def test_the_floor_itself_has_not_moved(self):
        self.assertEqual(hf.SSIM_FLOOR, 0.995)

    def test_a_film_that_never_moves_does_not_pass(self):
        import brand  # noqa: PLC0415

        class Drawer:
            def __init__(self, _kit):
                self._base = mock.Mock()

            def film(self, *_):
                return []

            def close(self):
                pass

        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(hf, 'HyperFramesDrawer', Drawer), \
                mock.patch.object(brand, 'font_css', return_value=''), mock.patch.object(brand, 'brand_uri', return_value='data:,'), \
                mock.patch.object(hf, 'node_version', return_value=(22, 24, 0)), \
                mock.patch.object(hf, '_frame_hashes', side_effect=lambda mp4: ['same'] * (180 if '16x9' in str(mp4) else 60)), \
                mock.patch.object(hf, '_streams', return_value=[]), mock.patch.object(hf, '_ssim', return_value=1.0):
            report = hf.check(tmp)
        self.assertFalse(report['pass'])
        self.assertEqual(report['cards']['outro']['shapes']['9x16']['moving_frames'], 1)


class Choice(unittest.TestCase):
    def test_playwright_films_unless_asked(self):
        with mock.patch.dict(os.environ, {}, clear=False):
            os.environ.pop(kit.FILM_ENV, None)
            d = kit.default_drawer()
        self.assertIsInstance(d, kit.Drawer)
        self.assertFalse(hasattr(d, 'film_tag'))  # so a kit filmed before this change is still "kept", not filmed again

    def test_hyperframes_when_asked_and_its_clips_carry_their_tag(self):
        with mock.patch.dict(os.environ, {kit.FILM_ENV: 'HyperFrames'}):
            d = kit.default_drawer()
        self.assertIsInstance(d, hf.HyperFramesDrawer)
        self.assertEqual(d.film_tag, ':hyperframes')
        self.assertIs(d.kit, kit)

    def test_an_unknown_backend_stops_the_run(self):
        with mock.patch.dict(os.environ, {kit.FILM_ENV: 'remotion'}):
            with self.assertRaises(kit.KitError):
                kit.default_drawer()


def _can_render():
    if os.environ.get('CI'):
        return 'CI installs neither the pinned CLI nor a browser for this'
    if not hf.bin_path():
        return 'the pinned CLI is not installed (npm ci --prefix vendor/hyperframes)'
    if not (shutil.which('ffmpeg') and shutil.which('ffprobe')):
        return 'ffmpeg is not on the PATH'
    # find_spec, never an import line: scripts/verify-quick.mjs sends a test that imports Playwright to the browser job,
    # and the unit tests above must run in the quick job.
    if importlib.util.find_spec('playwright') is None:
        return 'Playwright for Python is not installed'
    if not (ROOT / 'node_modules' / '@fontsource' / 'anton').exists():
        return 'the house fonts are not installed (npm ci)'
    return None


@unittest.skipIf(_can_render(), _can_render() or '')
class RealRender(unittest.TestCase):
    def test_the_tall_end_card_films_to_kits_own_streams(self):
        st = kit.style_for('follow_the_money', '2026-11-16')
        dot = kit.png_uri(__import__('PIL.Image', fromlist=['Image']).new('RGB', (322, 99), (126, 240, 192)))
        doc = kit.page_endcard(st, '9x16', dot, kit.brand.font_css())
        d = hf.HyperFramesDrawer(kit)
        try:
            with tempfile.TemporaryDirectory() as tmp:
                mp4 = Path(tmp) / 'end.mp4'
                self.assertEqual(d.film(doc, kit.FRAME['9x16'], mp4, 2), [])
                probe = subprocess.run(['ffprobe', '-v', 'error', '-count_frames', '-show_entries',
                                        'stream=codec_name,pix_fmt,width,height,r_frame_rate,nb_read_frames,sample_rate,channels',
                                        '-of', 'json', str(mp4)], capture_output=True, text=True, check=True)
                video, audio = json.loads(probe.stdout)['streams']
                self.assertEqual((video['codec_name'], video['pix_fmt'], video['width'], video['height'], video['r_frame_rate'],
                                  video['nb_read_frames']), ('h264', 'yuv420p', 1080, 1920, '30/1', '60'))
                self.assertEqual((audio['codec_name'], audio['sample_rate'], audio['channels']), ('aac', '48000', 2))
        finally:
            d.close()


@unittest.skipIf(os.environ.get('CI') or not hf.bin_path() or not (shutil.which('ffmpeg') and shutil.which('ffprobe')) or not hf.browser_path()
                 or hf.node_problem(hf.node_version()),
                 'needs the pinned CLI (npm ci --prefix vendor/hyperframes), ffmpeg, a Chrome and Node 22.19 or newer; never in CI')
class RealLayer(unittest.TestCase):
    """The pinned CLI itself, on a made-up page of one moving dot: no Playwright, no fonts, no network."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.dir = Path(self.tmp.name)
        self.page = self.dir / 'dot.html'
        self.page.write_text(CLEAR_PAGE, encoding='utf-8')

    def test_a_moving_dot_renders_to_prores_4444_with_real_alpha_the_same_twice(self):
        a = hf.layer(self.page, self.dir / 'a.mov', 'prores4444', (540, 960), 1)
        b = hf.layer(self.page, self.dir / 'b.mov', 'prores4444', (540, 960), 1)
        self.assertEqual((a['codec'], a['profile'], a['frames'], a['width'], a['height']), ('prores', '4444', 30, 540, 960))
        self.assertTrue(a['pix_fmt'].startswith('yuva444p'))
        self.assertEqual((a['alpha_min'], a['alpha_max']), (0, 255))
        self.assertEqual((b['frames'], b['source_sha256']), (a['frames'], a['source_sha256']))
        self.assertEqual(hf._frame_hashes(self.dir / 'a.mov'), hf._frame_hashes(self.dir / 'b.mov'))
        self.assertGreater(len(set(hf._frame_hashes(self.dir / 'a.mov'))), 20)  # the dot moves: the frames differ

    def test_the_same_dot_renders_to_rgba_frames(self):
        facts = hf.layer(self.page, self.dir / 'frames', 'rgba', (540, 960), 1)
        self.assertEqual((facts['pix_fmt'], facts['frames'], facts['alpha_min'], facts['alpha_max']), ('rgba', 30, 0, 255))
        self.assertEqual(len(list((self.dir / 'frames').glob('*.png'))), 30)

    def page_with(self, name, head='', body='<div class="dot"></div>'):
        page = self.dir / name
        page.write_text(CLEAR_PAGE.replace('</style>', head + '</style>').replace('<div class="dot"></div>', body), encoding='utf-8')
        return page

    def refused(self, page, part):
        with self.assertRaises(RuntimeError) as e:
            hf.layer(page, self.dir / 'refused.mov', 'prores4444', (540, 960), 1)
        self.assertIn(part, str(e.exception))
        self.assertFalse((self.dir / 'refused.mov').exists())
        self.assertFalse((self.dir / 'refused.mov.receipt.json').exists())

    def test_text_a_script_writes_is_seen_when_the_page_runs_however_the_script_hides_it(self):
        # Each script is written so that reading the file finds nothing: the property names and the text are built from parts.
        hidden = '[57,57].map(function(c){return String["from"+"Char"+"Code"](c)}).join("")'
        for name, script, part in (
                ('now.html', f'document.querySelector(".dot")["text"+"Content"]={hidden}', '99'),
                ('later.html', f'setTimeout(function(){{document.querySelector(".dot")["inner"+"HTML"]="<b>"+{hidden}+"</b>"}},700)', '99'),
                ('canvas.html', f'var c=document.createElement("canvas");document.body.appendChild(c);c.getContext("2d")["fill"+"Text"]({hidden},5,20)', 'canvas fillText: 99')):
            with self.subTest(name=name):
                page = self.page_with(name, body=f'<div class="dot"></div><script>{script}</script>')
                self.assertEqual(hf.words_in_page(page.read_text(encoding='utf-8')), [])  # reading the file finds nothing
                self.refused(page, part)

    def test_numbers_the_browser_counts_are_seen_when_the_page_runs(self):
        self.refused(self.page_with('ol.html', body='<ol><li></li></ol><div class="dot"></div>'), 'a counting list marker (decimal) on <li>')
        # A rule a script adds, with its text built from parts, so that reading the file finds nothing.
        rule = """document.styleSheets[0].insertRule('.dot::after{con'+'tent:"x'+(4+5)+'"}')"""
        added = self.page_with('rule.html', body=f'<div class="dot"></div><script>{rule}</script>')
        self.assertEqual(hf.words_in_page(added.read_text(encoding='utf-8')), [])
        self.refused(added, 'CSS content on <div>::after: x9')
        ticking = self.page_with('ul.html', body='<ul><li></li></ul><div class="dot"></div>')  # a bullet is a shape, not a number
        self.assertEqual(hf.layer(ticking, self.dir / 'ul.mov', 'prores4444', (540, 960), 1)['words_found'], 0)

    def test_a_picture_beside_the_page_is_drawn_and_a_missing_one_is_refused(self):
        subprocess.run(['ffmpeg', '-v', 'error', '-f', 'lavfi', '-i', 'color=c=red:s=200x200', '-frames:v', '1', str(self.dir / 'sprite.png')], check=True)
        page = self.page_with('img.html', body='<img class="dot" style="border-radius:0;background:none" src="sprite.png">')
        receipt = hf.layer(page, self.dir / 'img.mov', 'prores4444', (540, 960), 1)
        self.assertEqual([f['name'] for f in receipt['files']], ['sprite.png'])
        raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', str(self.dir / 'img.mov'), '-frames:v', '1', '-vf', 'format=rgba', '-f', 'rawvideo', '-'],
                             capture_output=True, check=True).stdout
        drawn = [raw[i:i + 3] for i in range(0, len(raw), 4) if raw[i + 3] > 0]
        self.assertEqual(len(drawn), 200 * 200)  # the whole sprite, not Chrome's small broken-picture box
        self.assertGreater(sum(1 for r, g, b in drawn if r > 240 and g < 16 and b < 16), 200 * 200 * 0.99)
        (self.dir / 'sprite.png').write_bytes(b'not a picture')  # there, and it does not load
        self.refused(page, 'names files that did not load')

    def test_a_ground_on_the_body_is_refused_because_the_layer_would_not_show_it(self):
        self.refused(self.page_with('ground.html', head='body{background:#123}'), 'paints a background on its <html> or <body> (<body> rgb(17, 34, 51))')

    def test_an_empty_page_and_a_still_page_are_refused_and_leave_nothing_behind(self):
        (self.dir / 'out').mkdir()
        for name, page, part in (
                ('empty', '<!doctype html><html><head><style>html,body{margin:0;background:transparent}</style></head><body></body></html>', 'nothing was drawn'),
                ('still', CLEAR_PAGE.replace('animation:slide 1s linear forwards', ''), 'the layer never moves'),
                ('full', CLEAR_PAGE.replace('left:100px;top:100px;width:200px;height:200px;border-radius:50%', 'left:-600px;top:0;width:3000px;height:3000px'),
                 'opaque in every frame')):
            with self.subTest(name=name):
                (self.dir / f'{name}.html').write_text(page, encoding='utf-8')
                with self.assertRaises(RuntimeError) as e:
                    hf.layer(self.dir / f'{name}.html', self.dir / 'out' / 'layer.mov', 'prores4444', (540, 960), 1)
                self.assertIn(part, str(e.exception))
                self.assertEqual(list((self.dir / 'out').iterdir()), [])
        hf.layer(self.page, self.dir / 'out' / 'layer.mov', 'prores4444', (540, 960), 1)  # the same name, once the page is right
        self.assertEqual(sorted(p.name for p in (self.dir / 'out').iterdir()), ['layer.mov', 'layer.mov.receipt.json'])

    def test_a_folder_with_a_stylesheet_of_its_own_renders(self):
        folder = self.dir / 'proj'
        folder.mkdir()
        style = CLEAR_PAGE[CLEAR_PAGE.index('<style>') + 7:CLEAR_PAGE.index('</style>')]
        doc = CLEAR_PAGE.replace(style, '').replace('</head>', '<link rel="stylesheet" href="s.css"></head>')
        (folder / 'index.html').write_text(hf.wrap(doc, (540, 960), 1), encoding='utf-8')
        (folder / 's.css').write_text(style, encoding='utf-8')
        facts = hf.layer(folder, self.dir / 'proj.mov', 'prores4444', seconds=1)
        self.assertEqual((facts['frames'], facts['alpha_min'], facts['alpha_max']), (30, 0, 255))
        self.assertGreater(facts['moving_frames'], 20)
        self.assertEqual([f['name'] for f in facts['files']], ['index.html', 's.css'])

    def test_a_page_that_paints_its_background_is_refused_as_opaque(self):
        solid = self.dir / 'solid.html'
        solid.write_text(CLEAR_PAGE.replace('html,body{margin:0;background:transparent}', 'html,body{margin:0}#kit-page{background:rgb(12,21,18) !important}'), encoding='utf-8')
        with self.assertRaises(RuntimeError) as e:
            hf.layer(solid, self.dir / 'solid.mov', 'prores4444', (540, 960), 1)
        self.assertIn('opaque in every frame', str(e.exception))


if __name__ == '__main__':
    unittest.main()
