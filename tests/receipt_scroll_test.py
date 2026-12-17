"""scripts/pages/receipt.py shot_proof: "scroll": true is opt-in, so an older proof's cache key (and so its picture)
never changes, and a scrolled proof is kept under its own key. No browser: each test pre-places the cached shot."""
import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts' / 'pages'))
import receipt  # noqa: E402

URL = 'https://example.com/announcement'


def key(parts):
    return hashlib.sha256(json.dumps(parts).encode()).hexdigest()[:16]


class ScrollProofTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.proofs = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_a_proof_without_scroll_keeps_its_old_key(self):
        spec = {'url': URL, 'crop': [0, 0, 1, 0.5], 'height': 900}
        old = self.proofs / f'page-{key(["page", URL, 1280, [0, 0, 1, 0.5], 900])}.png'
        old.write_bytes(b'cached')
        with patch.object(receipt, 'PROOFS', self.proofs):
            self.assertEqual(receipt.shot_proof(spec, self.proofs, 'page'), old)

    def test_a_scrolled_proof_has_its_own_key(self):
        spec = {'url': URL, 'crop': [0, 0, 1, 0.5], 'height': 5400, 'width': 300, 'scroll': True}
        scrolled = self.proofs / f'page-{key(["page", URL, 300, [0, 0, 1, 0.5], 5400, "scroll"])}.png'
        scrolled.write_bytes(b'cached')
        unscrolled = self.proofs / f'page-{key(["page", URL, 300, [0, 0, 1, 0.5], 5400])}.png'
        self.assertNotEqual(scrolled, unscrolled)
        with patch.object(receipt, 'PROOFS', self.proofs):
            self.assertEqual(receipt.shot_proof(spec, self.proofs, 'page'), scrolled)


if __name__ == '__main__':
    unittest.main()
