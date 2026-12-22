"""Stop a separate writer without running its cleanup. Exercise the real directory switch."""
import hashlib
import multiprocessing
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
from post_pack_recovery_test import build, fixture, pack_integrity, pack_review, send  # noqa: E402


def stop_writer(root, boundary):
    rename = Path.rename
    post = fixture(root, 24)

    def switch(source, target):
        if source.name == build.MANIFEST:
            step = 'archived marker'
        elif target.name == 'pack':
            step = 'moved original'
            if boundary == 'before switch':
                os._exit(77)
        else:
            step = 'installed replacement'
        result = rename(source, target)
        if boundary == step:
            os._exit(77)
        return result

    with patch.object(Path, 'rename', switch):
        build.build(post, root / 'out', replace=True, today='2026-12-22')


class SwitchRecovery(unittest.TestCase):
    def test_interrupted_writer_keeps_one_recoverable_original(self):
        for point in ('before switch', 'moved original', 'archived marker', 'installed replacement'):
            with self.subTest(point=point), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp).resolve()
                out = root / 'out'
                pack = Path(build.build(fixture(root, 42), out, today='2026-12-20')['path'])
                marker = pack / build.MANIFEST
                old = marker.read_bytes()
                code = hashlib.sha256(old).hexdigest()[:12]
                writer = multiprocessing.get_context('spawn').Process(target=stop_writer, args=(root, point))
                writer.start()
                writer.join(30)
                if writer.is_alive():
                    writer.terminate()
                    writer.join()
                    self.fail('The fixture writer did not reach the switch.')
                self.assertEqual(77, writer.exitcode)

                review = pack_review.review(pack)
                absent = point in ('moved original', 'archived marker')
                self.assertEqual(1 if absent else 2, review.status)
                self.assertEqual(absent, review.current is None)
                self.assertTrue(review.interrupted)
                self.assertEqual([] if point == 'before switch' else [code],
                                 [version.digest[:12] for version in review.previous])
                with self.assertRaisesRegex(build.PackError, 'lock'):
                    build.build(root / 'post.json', out, replace=True)

                # This fixture owns the writer, which has exited. Never guess at ownership in a shared directory.
                pack_integrity.lock_path(out, pack.name).rmdir()
                stage, = out.glob('.building-*')
                if (stage / 'pack').exists():
                    with self.assertRaises(send.SendError):
                        send.plan(stage / 'pack')
                stage.rename(root / 'quarantine')
                if point != 'before switch':
                    build.restore_pack(out, code)
                self.assertEqual(old, marker.read_bytes())
                self.assertEqual(0, pack_review.review(pack).status)
                for attempt in range(2):
                    result = build.build(root / 'post.json', out, replace=True, today='2026-12-22')
                    self.assertEqual(attempt == 0, 'previous' in result)
                    self.assertEqual([marker], list(out.rglob(build.MANIFEST)))
                    self.assertEqual(0, pack_review.review(pack).status)
                    self.assertNotEqual(old, marker.read_bytes())


if __name__ == '__main__':
    unittest.main()
