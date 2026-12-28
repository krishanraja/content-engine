"""The worked example in docs/ve/cards/library/news-bill/example and the tables beside it in NEWS-BILL.md, held to the
code: the facts fill the slides, the deck says the same words, the logo lines lead to real files, every slot and its
length is the registry's own, and every refusal the page explains is one the code gives.
tests/news_bill_carousel_browser_test.py draws it."""
import json
from pathlib import Path
import re
import shutil
import sys
import tempfile
import unittest

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'scripts'), str(ROOT / 'scripts/library'), str(ROOT / 'scripts/covers')]
import bill_carousel as bc
import cover_facts

LIBRARY = ROOT / 'docs/ve/cards/library'
EXAMPLE = LIBRARY / 'news-bill/example'
PAGE = (LIBRARY / 'NEWS-BILL.md').read_text(encoding='utf-8')


def lay_out(base):
    """The example's folder with stand-ins for the pictures the page says to fetch: two objects on a clear ground."""
    shutil.copytree(EXAMPLE, base)
    (base / 'cover-assets').mkdir()
    cup = Image.new('RGBA', (1500, 1800), (0, 0, 0, 0))
    ImageDraw.Draw(cup).ellipse((100, 60, 1400, 1740), fill=(200, 150, 42, 255))
    cup.save(base / 'cover-assets/trophy.png')
    rat = Image.new('RGBA', (900, 600), (0, 0, 0, 0))
    ImageDraw.Draw(rat).ellipse((60, 90, 840, 520), fill=(12, 21, 18, 255))
    rat.save(base / 'cover-assets/rat.png')


class NewsBillExampleTest(unittest.TestCase):
    def setUp(self):
        self.base = Path(self.enterContext(tempfile.TemporaryDirectory())) / 'example'
        lay_out(self.base)
        self.facts = json.loads((self.base / 'cover-facts.json').read_text(encoding='utf-8'))
        self.deck = json.loads((self.base / 'deck.json').read_text(encoding='utf-8'))

    def test_the_facts_fill_every_slide_and_the_deck_says_the_same_words(self):
        slides = bc.slides(self.facts, self.base, 'piece-nb')
        self.assertEqual([s['template'] for s in slides], [s['template'] for s in self.deck['slides'][1:]])
        self.assertEqual(self.deck['piece'], EXAMPLE.relative_to(ROOT).as_posix())
        self.assertEqual(self.deck['set'], 'piece-nb')
        for slide, planned in zip(slides, self.deck['slides'][1:]):
            said = {row['words'] for row in planned['text'].values()}
            self.assertEqual(said, set(slide['text'].values()), slide['template'])
        self.assertEqual(self.deck['slides'][0]['text']['headline']['words'].casefold(),
                         ' '.join(self.facts['thumbs']['headline']).casefold())

    def test_no_media_is_committed_and_every_logo_line_leads_to_a_file(self):
        # A company's symbol is a small drawing, not media: it is here so the example draws the samples exactly.
        self.assertEqual({p.name for p in EXAMPLE.rglob('*') if p.is_file()}, {'cover-facts.json', 'deck.json', 'SAME-AS.txt', 'meta-symbol.svg', 'trophy.py'})
        cover = self.facts['cover']
        for row in [*cover['rows'], *cover['strip']]:
            self.assertIsNotNone(cover_facts.logo_path(EXAMPLE, row['logo']), row['name'])
        for name in ('trophy.png', 'trophy.py', 'rat.png'):
            self.assertIn(name, PAGE)

    def test_the_page_lists_every_slot_at_the_length_the_registry_holds(self):
        for item in bc.registry()['items']:
            if item['id'] == 'carousel-nb-cover':
                continue
            for name, slot in item['slots'].items():
                row = next((line for line in PAGE.splitlines() if line.startswith(f"| `{item['id']}` `{name}` |")), None)
                self.assertIsNotNone(row, f"{item['id']} {name}")
                cells = [c.strip() for c in row.strip('|').split('|')]
                if 'max_chars' in slot:
                    self.assertEqual(cells[2], str(slot['max_chars']), row)
                if slot.get('deck'):
                    self.assertEqual(cells[1], f"`{slot['deck']}`", row)

    def test_every_refusal_the_page_explains_is_one_the_code_gives(self):
        code = ' '.join((ROOT / f).read_text(encoding='utf-8') for f in (
            'scripts/covers/news_bill.py', 'scripts/covers/bill_picture.py', 'scripts/covers/cover_facts.py', 'scripts/covers/bill_truth.py', 'scripts/covers/bill_numbers.py', 'scripts/covers/bill_letters.py', 'scripts/covers/make_covers.py', 'scripts/carousel_layout.py',
            'scripts/covers/templates/news-bill/bill-fit.js', 'scripts/library/bill_carousel.py', 'scripts/library/make_piece.py',
            'scripts/carousel_make.py')).replace("\\'", "'")
        code = re.sub(r"['\"]\s*\n\s*f?['\"]", '', code)
        for phrase in ('its smallest line would be', '% of the width and the least is', 'ame the clause to highlight', 'of the quote and the most is 60%',
                       'a wide cover takes', 'this piece records none', 'names no source of the piece', 'a number with no source',
                       'This series needs a coloured photograph for a number cover', 'No licence is on record', 'overflows at the smallest size (',
                       'draws a mark in one ink', 'sets a second colour inside its own shape', 'only names the companies whose logos stand under it', 'Tried on this slide, and it stands', 'the labels of the scale run into each other', "the source's own entry gives",
                       'compare these words with the source',
                       'has no logo file in the piece', 'needs its whole named in full', 'so a reader could not tell what the bar is a share of', 'label is gone', 'cannot be read in full as an amount',
                       'no whole sentence is on record', 'starts or ends inside a word', 'cut_confirmed', 'A deck shows each picture once', 'numbered slides count up by one',
                       'the counter outweighs the headline', "has other words beside the licence's own name", 'states no figure', "its source's recorded entry says",
                       'has lettering too small to read', 'cannot fill its box here with the whole of its subject in view', 'does not say what must be seen in it', 'is too small for this cover', 'was not cut clean', 'outside the safe box', 'the words do not fit the page', 'picture on ', 'signed frames',
                       'give the deck for this piece', 'he tall covers need a figure or the source\'s own words', 'his quote will not set evenly',
                       'The licence of the photograph', 'look at this'):
            self.assertIn(phrase, code)
            self.assertIn(phrase, PAGE)

    def test_the_pages_say_where_the_landing_really_keeps_its_words(self):
        code = (ROOT / 'apps/renderer/src/engine/chrome/LandingCard.tsx').read_text(encoding='utf-8')
        box = re.search(r'tallWords: \{ left: (\d+), right: (\d+), top: (\d+), bottom: (\d+) \}', code)
        self.assertIsNotNone(box)
        left, right, top, bottom = box.groups()
        ingredients = (ROOT / 'docs/ve/INGREDIENTS.md').read_text(encoding='utf-8')
        self.assertIn(f'x {left} to {right}, y {top} to {bottom}', ' '.join(ingredients.split()))
        self.assertIn(f'x {left} to {right} and end by y {bottom}', ' '.join(PAGE.split()))
        self.assertNotIn('x 100 to 900', ingredients)


if __name__ == '__main__':
    unittest.main()
