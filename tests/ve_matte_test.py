"""The subject matte: probability validation, the engines' caches, RVM's pass-through alpha, head_solid and the echo
tiles. Real hair and hand quality remains an operator gate."""
import functools
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import numpy as np
from velib import depth, matte, matte_rvm
from velib.matte import validate_mask

FFMPEG = shutil.which('ffmpeg') and shutil.which('ffprobe')


def write_json(path, data):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(json.dumps(data), encoding='utf-8')


def make_take(path, size='32x64', frames=3, rate=25, source='testsrc'):
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'lavfi', '-i', f'{source}=size={size}:rate={rate}', '-frames:v',
                    str(frames), '-pix_fmt', 'yuv420p', str(path)], check=True)
    return path


def decode(path, width, height, vf=None, fmt='gray'):
    args = ['ffmpeg', '-v', 'error', '-i', str(path)] + (['-vf', vf] if vf else []) + ['-f', 'rawvideo', '-pix_fmt', fmt, '-']
    data = subprocess.check_output(args)
    channels = 3 if fmt == 'rgb24' else 1
    shape = (-1, height, width, 3) if channels == 3 else (-1, height, width)
    return np.frombuffer(data, dtype=np.uint8).reshape(shape)


class FakeSession:
    """Stands in for onnxruntime: answers a fixed pha (a soft 0.3 wall, a solid 1.0 block) and a red fgr, and records
    what each call was fed so the recurrent state can be checked."""

    def __init__(self):
        self.feeds = []

    def run(self, names, feed):
        self.feeds.append(feed)
        _, _, height, width = feed['src'].shape
        pha = np.full((1, 1, height, width), 0.3, np.float32)
        pha[:, :, height // 4:, width // 4: 3 * width // 4] = 1.0
        fgr = np.zeros((1, 3, height, width), np.float32)
        fgr[:, 0] = 0.8
        n = len(self.feeds)
        state = [np.full((1, c, 2, 2), n, np.float32) for c in (16, 20, 40, 64)]
        out = {'fgr': fgr, 'pha': pha, 'r1o': state[0], 'r2o': state[1], 'r3o': state[2], 'r4o': state[3]}
        return [out[name] for name in names]


class MatteTest(unittest.TestCase):
    def test_empty_subject_refused(self):
        with self.assertRaisesRegex(ValueError, 'no subject'):
            validate_mask(np.zeros((4, 4)), (4, 4))

    def test_malformed_masks_refused(self):
        for mask in (np.ones((2, 2)), np.full((4, 4), np.nan), np.full((4, 4), 2)):
            with self.assertRaises(ValueError):
                validate_mask(mask, (4, 4))

    def test_confidence_is_not_a_quality_approval(self):
        self.assertEqual(validate_mask(np.ones((4, 4)), (4, 4)), 0)
        self.assertAlmostEqual(validate_mask(np.full((4, 4), .75), (4, 4)), .5)


class WeightsTest(unittest.TestCase):
    def test_the_config_pins_rvm_and_keeps_mediapipe_the_default(self):
        cfg = json.loads(matte.CONFIG.read_text(encoding='utf-8'))
        self.assertEqual(cfg['default_engine'], 'mediapipe')
        rvm = cfg['engines']['rvm']
        self.assertEqual(rvm['sha256'], '88d4531297118f595bf2fd60f6f566aec2e559393802d1f436c380f0cbbd2828')
        self.assertEqual(rvm['downsample_ratio'], 0.25)
        self.assertTrue(rvm['url'].endswith('/v1.0.0/' + rvm['file']))

    def test_other_bytes_are_refused(self):
        folder = Path(tempfile.mkdtemp())
        weights = folder / 'rvm.onnx'
        weights.write_bytes(b'not the model')
        with self.assertRaisesRegex(ValueError, 'refused'):
            matte_rvm.verify_weights(weights, '0' * 64)
        self.assertEqual(matte_rvm.verify_weights(weights, matte._sha(weights)), matte._sha(weights))
        with self.assertRaisesRegex(RuntimeError, 'missing'):
            matte_rvm.verify_weights(folder / 'absent.onnx', '0' * 64)

    def test_a_weights_mismatch_stops_the_matte_before_any_frame(self):
        folder = Path(tempfile.mkdtemp())
        weights = folder / 'rvm.onnx'
        weights.write_bytes(b'tampered')
        with mock.patch.dict('os.environ', {'VE_RVM_WEIGHTS': str(weights)}), \
                mock.patch.object(matte_rvm, 'session', side_effect=AssertionError('must not load')):
            with self.assertRaisesRegex(ValueError, 'refused'):
                matte_rvm.make_matte(folder / 'take.mp4', folder)


class CacheTest(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp())
        self.take = self.root / 'take.mov'
        self.take.write_bytes(b'take bytes')
        self.sha = matte._sha(self.take)

    def plant(self, engine, version=None):
        folder = matte.cache_dir(self.sha, self.root, engine)
        folder.mkdir(parents=True, exist_ok=True)
        (folder / 'subject.mov').write_bytes(b's')
        (folder / 'matte.mp4').write_bytes(b'm')
        write_json(folder / 'matte.json', {'take_sha256': self.sha, 'version': version or matte.VERSION, 'engine': engine})
        return folder

    def test_each_engine_has_its_own_folder(self):
        rvm = self.plant('rvm')
        self.assertEqual(rvm, self.root / self.sha / 'rvm')
        self.assertIsNone(matte.cached(self.take, self.root, engine='mediapipe'))
        self.assertEqual(matte.cached(self.take, self.root, engine='rvm')['dir'], str(rvm))
        self.assertEqual(matte.cached(self.take, self.root)['engine'], 'rvm', 'with no engine, any engine that has one')
        self.assertEqual(matte.cache_dir(self.sha, self.root), rvm)
        mp = self.plant('mediapipe')
        self.assertEqual(matte.cached(self.take, self.root)['dir'], str(mp), 'the default engine first')
        self.assertEqual(matte.cached(self.take, self.root, engine='rvm')['dir'], str(rvm))

    def test_the_old_layout_and_an_old_version_are_made_again(self):
        write_json(self.root / self.sha / 'matte.json', {'take_sha256': self.sha, 'version': 1})
        (self.root / self.sha / 'subject.mov').write_bytes(b's')
        (self.root / self.sha / 'matte.mp4').write_bytes(b'm')
        self.assertIsNone(matte.cached(self.take, self.root))
        self.plant('rvm', version=1)
        self.assertIsNone(matte.cached(self.take, self.root, engine='rvm'))

    def test_an_unknown_engine_is_refused(self):
        with self.assertRaisesRegex(ValueError, 'unknown matte engine'):
            matte.cached(self.take, self.root, engine='sam')

    def test_run_ensure_names_the_rvm_interpreter_when_none_is_here(self):
        with mock.patch.object(matte, '_here', return_value=False), mock.patch.object(matte, 'tool_python', return_value=None):
            with self.assertRaisesRegex(RuntimeError, 'VE_RVM_PYTHON'):
                matte.run_ensure(self.take, self.root, engine='rvm')


class HeadSolidTest(unittest.TestCase):
    def test_a_solid_head_is_one_and_holes_lower_it(self):
        alpha = np.zeros((400, 100), np.uint8)
        alpha[80:400, 30:70] = 255
        self.assertEqual(matte.head_solid(alpha, step=40), 1.0)
        holed = alpha.copy()
        holed[90:100, 40:60] = 0              # a hole inside the head rows: type would show through him
        self.assertLess(matte.head_solid(holed, step=40), 0.97)
        low = alpha.copy()
        low[300:310, 40:60] = 0               # a hole below the head rows does not count
        self.assertEqual(matte.head_solid(low, step=40), 1.0)
        self.assertEqual(matte.head_solid(np.zeros((40, 40), np.uint8)), 0.0)

    def test_the_head_rows_are_the_depth_layers(self):
        self.assertEqual(matte.HEAD_ROWS, depth.HEAD_ROWS)


@unittest.skipUnless(FFMPEG, 'ffmpeg')
class RvmTest(unittest.TestCase):
    def test_make_matte_carries_the_recurrent_state_and_writes_pha_and_fgr_losslessly(self):
        folder = Path(tempfile.mkdtemp())
        take = make_take(folder / 'take.mp4')
        sess = FakeSession()
        report = matte_rvm.make_matte(take, folder, name='take', sess=sess)
        self.assertEqual(report['engine'], 'rvm')
        self.assertEqual(report['frames'], 3)
        self.assertEqual(report['downsample_ratio'], 0.25)
        first, second = sess.feeds[0], sess.feeds[1]
        self.assertEqual(first['src'].shape, (1, 3, 64, 32))
        self.assertEqual(first['src'].dtype, np.float32)
        self.assertLessEqual(float(first['src'].max()), 1.0)
        self.assertEqual(first['r1i'].shape, (1, 1, 1, 1))
        self.assertEqual(float(first['r4i'].sum()), 0.0)
        self.assertEqual(second['r1i'].shape, (1, 16, 2, 2), 'r1o feeds the next frame')
        self.assertEqual(float(second['r1i'][0, 0, 0, 0]), 1.0)
        np.testing.assert_array_equal(first['downsample_ratio'], np.array([0.25], np.float32))
        pha = decode(folder / 'take.matte.mp4', 32, 64)
        self.assertEqual(int(pha[0, 0, 0]), round(0.3 * 255))
        self.assertEqual(int(pha[0, 40, 16]), 255)
        fgr = decode(folder / 'take.fgr.mkv', 32, 64, fmt='rgb24')
        self.assertEqual(tuple(fgr[1, 10, 10]), (204, 0, 0))

    def test_rvm_alpha_reaches_the_subject_unchanged_with_fgr_colour_and_head_solid(self):
        folder = Path(tempfile.mkdtemp())
        take = make_take(folder / 'take.mp4')
        fake = functools.partial(matte_rvm.make_matte, sess=FakeSession())
        with mock.patch.object(matte_rvm, 'make_matte', fake):
            record = matte.ensure(take, folder / 'cache', engine='rvm')
        self.assertEqual(record['engine'], 'rvm')
        self.assertEqual(record['alpha'], 'passthrough')
        self.assertIsNone(record['alpha_clip'])
        self.assertEqual(record['subject_colour'], 'fgr')
        self.assertEqual(Path(record['dir']), folder / 'cache' / matte._sha(take) / 'rvm')
        self.assertFalse((Path(record['dir']) / 'fgr.mkv').exists(), 'the fgr is folded into the subject')
        self.assertEqual(len(record['head_solid']), 3)
        self.assertTrue(all(0.0 <= v <= 1.0 for v in record['head_solid']))
        alpha = decode(record['subject'], 32, 64, vf='alphaextract')
        self.assertLessEqual(abs(int(alpha[0, 2, 2]) - round(0.3 * 255)), 1, 'no confidence clip: 0.3 stays 0.3')
        self.assertEqual(int(alpha[0, 40, 16]), 255)
        self.assertLessEqual(abs(int(alpha[0, 40, 8]) - 255), 1, 'no erode at the block edge')
        rgb = decode(record['subject'], 32, 64, fmt='rgb24')
        self.assertGreater(int(rgb[0, 40, 16, 0]), 180)
        self.assertLess(int(rgb[0, 40, 16, 1]), 30)
        self.assertIsNone(matte.cached(take, folder / 'cache', engine='mediapipe'), 'an RVM matte is not MediaPipe\'s')
        self.assertTrue(matte.ensure(take, folder / 'cache', engine='rvm')['cached'])

    def test_mediapipe_still_clips_the_same_matte(self):
        folder = Path(tempfile.mkdtemp())
        take = make_take(folder / 'take.mp4')
        gray = folder / 'take.matte.mp4'
        subprocess.run(['ffmpeg', '-v', 'error', '-f', 'lavfi', '-i', 'color=c=0x4D4D4D:size=32x64:rate=25', '-frames:v',
                        '3', '-c:v', 'libx264', '-qp', '0', '-pix_fmt', 'gray', str(gray)], check=True)
        write_json(gray.with_suffix('.json'), {'take_sha256': matte._sha(take), 'frames': 3})
        out = folder / 'subject.mov'
        result = matte.make_subject(take, gray, out, engine='mediapipe')
        self.assertEqual(int(decode(out, 32, 64, vf='alphaextract').max()), 0, '0.3 is under the 0.45 clip')
        self.assertEqual(result['head_solid'], [0.0, 0.0, 0.0])
        with self.assertRaisesRegex(ValueError, 'made by'):
            write_json(gray.with_suffix('.json'), {'take_sha256': matte._sha(take), 'frames': 3, 'engine': 'mediapipe'})
            matte.ensure(take, folder / 'cache', from_matte=gray, engine='rvm')


@unittest.skipUnless(FFMPEG, 'ffmpeg')
class EchoTilesTest(unittest.TestCase):
    def test_the_tiles_are_deterministic_duotone_pngs_with_a_list(self):
        folder = Path(tempfile.mkdtemp())
        take = make_take(folder / 'take.mp4', size='64x96', frames=50, source='testsrc2')
        one = matte.echo_tiles(take, folder / 'a', 4, size=48, cell=8)
        two = matte.echo_tiles(take, folder / 'b', 4, size=48, cell=8)
        self.assertEqual([t['sha256'] for t in one['tiles']], [t['sha256'] for t in two['tiles']])
        self.assertEqual(len(one['paths']), 4)
        self.assertEqual(len({t['sha256'] for t in one['tiles']}), 4, 'evenly spaced frames, not one frame four times')
        times = [t['time'] for t in one['tiles']]
        self.assertEqual(times, sorted(times))
        manifest = json.loads((folder / 'a' / 'tiles.json').read_text(encoding='utf-8'))
        tokens = json.loads(matte.BRAND.read_text(encoding='utf-8'))['colours']
        self.assertEqual((manifest['ink'], manifest['cream']), (tokens['ink'].upper(), tokens['cream'].upper()))
        from PIL import Image
        image = np.asarray(Image.open(one['paths'][0]).convert('RGB'), dtype=np.float32)
        ink = np.array([int(manifest['ink'][i:i + 2], 16) for i in (1, 3, 5)], np.float32)
        cream = np.array([int(manifest['cream'][i:i + 2], 16) for i in (1, 3, 5)], np.float32)
        t = ((image - ink) @ (cream - ink)) / float((cream - ink) @ (cream - ink))
        off = np.linalg.norm(image - (ink + np.clip(t, 0, 1)[..., None] * (cream - ink)), axis=-1)
        self.assertLess(float(off.max()), 6.0, 'every pixel lies between ink and cream')

    def test_ensure_echo_writes_the_tiles_beside_the_matte(self):
        folder = Path(tempfile.mkdtemp())
        take = make_take(folder / 'take.mp4', frames=25)
        fake = functools.partial(matte_rvm.make_matte, sess=FakeSession())
        with mock.patch.object(matte_rvm, 'make_matte', fake), mock.patch.dict(matte.settings()['echo'], {'size': 32, 'cell_px': 8}):
            record = matte.ensure(take, folder / 'cache', engine='rvm', echo=True)
            self.assertEqual(len(record['echo_tiles']), matte.settings()['echo']['tiles'])
            self.assertTrue(all(Path(p).is_file() for p in record['echo_tiles']))
            again = matte.cached(take, folder / 'cache', engine='rvm')
            self.assertEqual(again['echo_tiles'], record['echo_tiles'])


if __name__ == '__main__':
    unittest.main()
