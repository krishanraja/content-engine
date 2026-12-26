"""The cover time a piece manifest's draft takes from the receipt scripts/covers/cover_in_cut.py writes. Every id and digest
here is made up."""
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts' / 'post-pack'))
import piece_manifest as pm  # noqa: E402


def digest(value):
    return hashlib.sha256(value.encode()).hexdigest()


class CoverFromReceipt(unittest.TestCase):
    CUT, COVER = digest('cut with its cover'), digest('the cover')

    def receipt(self, **change):
        return {'schema': 'content-engine-cover-in-cut/2', 'out': {'sha256': self.CUT}, 'cover': {'sha256': self.COVER}, 'cover_offset_ms': 41500,
                'check': {'frame_matches_cover': True}, **change}

    def spec(self, **change):
        return {'piece_id': 'made-up-piece', 'qa': {'state': 'passed', 'checked_at': '2026-11-06T07:00:00Z'},
                'assets': [{'name': 'short_video', 'drive_id': 'a' * 25, 'sha256': self.CUT}, {'name': 'vertical_cover', 'drive_id': 'b' * 25, 'sha256': self.COVER}],
                'channels': {'instagram': {'words': 'Made up.', 'alt_text': None, 'assets': ['short_video']}}, 'cover_in_cut': [self.receipt()], **change}

    def test_the_draft_takes_the_cover_and_its_time_from_the_receipt(self):
        made = {'asset': 'vertical_cover', 'sha256': self.COVER, 'cover_offset_ms': 41500}
        self.assertEqual(pm.draft(self.spec())['channels']['instagram']['cover'], made)
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / 'short.cover-in-cut.json').write_text(json.dumps(self.receipt()), encoding='utf-8')
            self.assertEqual(pm.draft(self.spec(cover_in_cut=['short.cover-in-cut.json']), Path(tmp))['channels']['instagram']['cover'], made)
            with self.assertRaisesRegex(pm.ManifestError, 'cannot be read'):
                pm.draft(self.spec(cover_in_cut=['missing.json']), Path(tmp))

    def test_a_receipt_that_does_not_match_is_refused(self):
        channels = self.spec()['channels']
        typed = {'instagram': {**channels['instagram'], 'cover': {'asset': 'vertical_cover', 'sha256': self.COVER, 'cover_offset_ms': 1}}}
        for change, why in (({'cover_in_cut': [self.receipt(out={'sha256': digest('another cut')})]}, 'another cut'),
                            ({'cover_in_cut': [self.receipt(cover={'sha256': digest('another cover')})]}, 'not one of this manifest'),
                            ({'cover_in_cut': [self.receipt(check={'frame_matches_cover': False})]}, 'not a passing'),
                            ({'cover_in_cut': [self.receipt(cover_offset_ms=None)]}, 'not a passing'),
                            ({'cover_in_cut': [self.receipt(), self.receipt(cover_offset_ms=2)]}, 'disagree'),
                            ({'channels': typed}, 'not the one its cover_in_cut receipt records')):
            with self.assertRaisesRegex(pm.ManifestError, why):
                pm.draft(self.spec(**change))

    def test_without_a_receipt_nothing_changes(self):
        spec = self.spec()
        spec.pop('cover_in_cut')
        with self.assertRaisesRegex(pm.ManifestError, 'carries its designed cover'):
            pm.draft(spec)

    def test_one_cover_time_is_never_given_to_a_channel_that_posts_two_videos(self):
        other = {'name': 'snackable_video', 'drive_id': 'c' * 25, 'sha256': digest('a second cut')}
        for order in (['short_video', 'snackable_video'], ['snackable_video', 'short_video']):
            spec = self.spec()
            spec['assets'].append(other)
            spec['channels']['instagram']['assets'] = order
            with self.assertRaisesRegex(pm.ManifestError, 'instagram: it posts 2 videos and has one cover time'):
                pm.draft(spec)


if __name__ == '__main__':
    unittest.main()
