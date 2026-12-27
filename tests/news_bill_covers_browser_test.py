"""The News Bill covers, drawn in Chromium (scripts/covers/news_bill.py, templates/news-bill/bill-fit.js).

A bill's safe-area box is the words' own ink, measured from the face, where v5 reports the taller box a browser keeps
around a line of type. So this proves, from the drawn pixels, that the reported boxes are where the ink is: no ink
outside them, and none of them larger than its ink. It also proves a whole set passes the same gates as v5 (the
160 px gate, the vertical safe area, Substack's 3:2 crop) and that a headline too long for a bill is refused.
Runs in CI's browser job; without Playwright it skips here and fails there."""
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "scripts/covers")]
from cover_outputs import OUTPUTS, pack_entries
import make_covers

try:
    from playwright.sync_api import sync_playwright  # noqa: F401
except ImportError:  # pragma: no cover
    sync_playwright = None
    if os.environ.get("CI"):
        raise

INK = (12, 21, 18)


def is_ink(pixel):
    return all(abs(a - b) <= 24 for a, b in zip(pixel[:3], INK))


@unittest.skipIf(sync_playwright is None, "Playwright is not installed")
class NewsBillCoversBrowserTest(unittest.TestCase):
    def setUp(self):
        self.base = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.facts = {"cover": {"headline": ["Staff were ranked by use.", "They gamed it."],
                                "proof": {"source": "s1", "tag": "Journal",
                                          "alt": "The Journal, 9 April 2026: A worker built a board so the team can "
                                                 "compete to be the top user"}},
                      "thumbs": {"headline": ["THEY FAKED", "THE USE"]}, "headline": "Piece", "date": "2026-11-13",
                      "subchannel": "mind.the.gap", "piece_id": "story",
                      "image_led": {"figure": {"value": ["60", "trillion"], "caption": "tokens in 30 days on one board",
                                               "source": "s1"},
                                    "wide_headline": {"youtube": "They faked it."},
                                    "proof_caption": "The Journal, 9 April 2026", "proof_mark": "compete to be the top user",
                                    "stills": {"existing": "scene.png"}}}
        # A calm, light still: one flat sky. The gate's numbers then come from the layout alone.
        Image.new("RGB", (1600, 900), "#DDE6EC").save(self.base / "scene.png")

    def build(self, previous):
        self.facts["image_led"]["previous_published"] = {"families": previous}
        (self.base / "cover-facts.json").write_text(json.dumps(self.facts), encoding="utf-8")
        out = self.base / ("out-" + "-".join(previous.values()))
        return out, make_covers.build(self.base, out, ["wide", "vertical"], look="news-bill")

    def test_both_sets_pass_every_gate_and_the_reported_boxes_are_the_ink(self):
        for previous, families in (({}, {"wide": "evidence", "vertical": "receipt"}),
                                   ({"wide": "evidence", "vertical": "receipt"}, {"wide": "number", "vertical": "figure"})):
            out, record = self.build(previous)
            with self.subTest(families=families):
                self.assertEqual(record["issues"], [])
                self.assertEqual((record["status"], record["look"], record["families"]), ("passed", "news-bill", families))
                rows = {row["format"]: row for row in record["files"]}
                for row in rows.values():
                    self.assertEqual((row["safe_area"], row["gate_160"]["fails"]), ([], []))
                    self.assertLess(row["gate_160"]["metrics"]["busy"], .42)
                self.assertEqual(rows["substack"]["crop_3x2"], [])
                self.assertGreaterEqual(rows["carousel"]["headline"]["px"], 120)
                self.assertEqual(" ".join(rows["carousel"]["headline"]["words"].split()), "THEY FAKED THE USE")
                self.assertEqual(len(pack_entries(out / "covers.json", "story")), 6)
                # The vertical cover: every word and the mark sit in the Reels and profile-grid safe box, and the
                # boxes the page reported are where the ink really is.
                regions = [r for r in rows["vertical"]["regions"] if r["role"] in ("text", "mark")]
                self.assertTrue(all(r["top"] >= 330 and r["bottom"] <= 1180 for r in regions))
                with Image.open(out / OUTPUTS["vertical"][0]) as image:
                    pixels = image.convert("RGB").load()
                    covered = lambda x, y: any(r["left"] - 3 <= x <= r["right"] + 3 and r["top"] - 3 <= y <= r["bottom"] + 3
                                               for r in regions)
                    # The date and the mark stand on one band of ink, edge to edge, from under the words to the
                    # picture. There ink is the ground, so type outside its box is any pixel that is not ink.
                    band = [y for y in range(0, 1205) if is_ink(pixels[0, y]) and is_ink(pixels[1079, y])]
                    mark = next(r for r in regions if r["role"] == "mark")
                    self.assertEqual(band, list(range(band[0], 1205)))
                    self.assertTrue(1100 <= band[0] <= mark["top"] - 12)
                    stray = [(x, y) for y in range(0, 1205, 2) for x in range(0, 1080, 2)
                             if is_ink(pixels[x, y]) != (y >= band[0]) and not covered(x, y)]
                    self.assertEqual(stray[:5], [])
                    bills = [r for r in regions if r["role"] == "text" and r["bottom"] - r["top"] > 100]
                    self.assertGreaterEqual(len(bills), 2)
                    for r in bills:
                        inked = [(x, y) for y in range(round(r["top"]) - 4, round(r["bottom"]) + 5)
                                 for x in range(max(0, round(r["left"]) - 4), min(1080, round(r["right"]) + 5))
                                 if is_ink(pixels[x, y])]
                        xs, ys = [p[0] for p in inked], [p[1] for p in inked]
                        for edge, found in ((r["left"], min(xs)), (r["right"], max(xs)), (r["top"], min(ys)), (r["bottom"], max(ys))):
                            self.assertLess(abs(edge - found), 3)

    def test_a_headline_too_long_for_a_bill_is_refused(self):
        self.facts["thumbs"]["headline"] = ["THEY FAKED THE USE OF EVERY ONE OF THEIR TOOLS FOR A WHOLE YEAR", "TWICE"]
        _, record = self.build({})
        self.assertEqual(record["status"], "held")
        self.assertRegex(record["issues"][0], "headline is too long for this cover")


if __name__ == "__main__":
    unittest.main()
