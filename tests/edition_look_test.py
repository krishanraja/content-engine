"""The weekly edition's preview in the News Bill look (scripts/edition/template.py). Opt-in: the plain preview stays the
default. Ruling (Krish, 2026-12-25): "The rest you can upgrade", approved from the picture email-weekly-edition."""
import copy
import html
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts' / 'edition'))
import edition as ed
import template

FIXTURE = json.loads((ROOT / 'tests/fixtures/edition/week-2026-11-09/edition.json').read_text(encoding='utf-8'))
FIXTURE.pop('_about', None)


def words(page):
    """The page's own words: no markup, no style, one space between them, plain quotes."""
    text = html.unescape(re.sub(r'<style.*?</style>|<[^>]+>', ' ', page, flags=re.S))
    return ' '.join(text.translate(str.maketrans('\u2018\u2019\u201c\u201d', '\'\'""')).split())


class EditionLook(unittest.TestCase):
    def setUp(self):
        self.pkg = copy.deepcopy(FIXTURE)
        self.page = ed.render(self.pkg, look='news-bill')

    def section(self, kind, day=None):
        return next(s for s in self.pkg['sections'] if s['kind'] == kind and day in (None, s.get('day')))

    def test_a_new_edition_is_drawn_in_it_and_an_older_one_stays_plain(self):
        plain = ed.render(self.pkg)   # dated before 28 December 2026
        self.assertNotIn('Epunda', plain)
        self.assertEqual(plain, ed.render(self.pkg, look='v5'))
        new = {**self.pkg, 'edition_date': '2027-01-02'}
        self.assertIn('<meta name="look" content="news-bill">', ed.render(new))
        self.assertNotIn('Epunda', ed.render(new, look='v5'), 'the plain preview is there by name for any week')
        # approved is what lets it be drawn, and nothing else reads it.
        cfg = copy.deepcopy(ed.config())
        self.assertTrue(cfg['template']['approved'])
        cfg['template']['approved'] = False
        self.assertNotIn('Epunda', ed.render(new, cfg=cfg))
        with self.assertRaises(Exception):
            ed.render(self.pkg, look='no such look')

    def test_the_unattended_friday_job_draws_the_plain_preview_by_name(self):
        """A News Bill page is filed only when a named person has answered the card of its headings, and nobody is there."""
        job = (ROOT / '.github/workflows/weekly-edition.yml').read_text(encoding='utf-8')
        self.assertRegex(job, r'edition\.py render "\$out/0 Publish/edition\.draft\.json" .*--look v5')
        self.assertIn('add `--look v5` here and in step 8', (ROOT / '.agents/skills/weekly-edition/SKILL.md').read_text(encoding='utf-8'))

    def test_every_word_of_the_package_is_on_the_page_as_text(self):
        said = words(self.page).casefold()
        for s in self.pkg['sections']:
            for key in ('text', 'question', 'title', 'summary'):
                if s.get(key):
                    self.assertIn(' '.join(s[key].split()).casefold(), said, key)
            for line in s.get('paragraphs') or []:
                self.assertIn(' '.join(line.split()).casefold(), said)
            for line in s.get('lines') or []:
                self.assertIn(' '.join(line.split()).casefold(), said)
            for item in [*(s.get('items') or []), *(i for g in s.get('groups') or [] for i in g['items'])]:
                self.assertIn(' '.join(item['text'].split()).casefold(), said)
                self.assertIn(html.escape(item['source_url']), self.page)
        for head in ed.config()['section_heads'].values():
            self.assertIn(head.casefold(), said)
        self.assertIn('the daily editions carried 9 stories this week: music 3', said)

    def test_it_says_what_substack_will_not_carry(self):
        self.assertIn('Nothing here is sent until Krish presses Approve for send.', words(self.page))
        self.assertIn('Substack sets the sent email in its own type on a plain page', words(self.page))

    def test_the_page_is_an_email_a_board_can_frame(self):
        self.assertTrue(self.page.startswith('<!doctype html>\n<html lang="en-GB">'))
        self.assertLess(len(self.page.encode('utf-8')), ed.config()['library']['max_bytes'])
        body = re.sub(r'data:[^)"\']+', '', self.page)
        for banned in ('<script', 'italic', 'border-left', 'border-radius', 'box-shadow', 'gradient', 'background-image', 'display:flex', 'display:grid',
                       'Fraunces', 'Archivo', 'DM Mono', '\u2014'):
            self.assertNotIn(banned, body, banned)
        for spacing in re.findall(r'letter-spacing:([^;"}]+)', body):
            self.assertTrue(spacing.startswith('-'), spacing)
        for size in re.findall(r'font-size:(\d+)px', body):
            self.assertGreaterEqual(int(size), 15)
        self.assertEqual(len(re.findall(r'<h1', self.page)), 1)
        for name in re.findall(r'src:url\(data:([^;]+)', self.page):
            self.assertEqual(name, 'font/woff2')

    def test_each_day_wears_its_colour_and_nothing_else_does(self):
        colours = template.palette()
        for day in ('mon', 'wed', 'fri'):
            article = self.page.index(f'aria-labelledby="piece-{day}"')
            self.assertIn(f'bgcolor="{colours[day]}"', self.page[article - 400:article])

    def test_a_contents_line_that_opens_on_a_day_takes_that_days_row(self):
        self.section('contents')['lines'] = ['Monday: why the app went bust', 'Friday: what a count does', 'Also: three more stories']
        page = ed.render(self.pkg, look='news-bill')
        said = words(page)
        for label, line in (('Monday', 'Why the app went bust'), ('Friday', 'What a count does'), ('Also', 'Three more stories')):
            self.assertIn(f'{label} {line}', said)
        row = page.index('Why the app went bust')
        self.assertIn(f'bgcolor="{template.palette()["mon"]}"', page[row - 330:row])

    def test_a_figure_stands_alone_under_the_headline_and_a_cover_never_repeats_it(self):
        piece = self.section('piece', 'fri')
        title = piece['title']
        self.assertTrue(piece['figure'])
        self.assertIn('id="piece-fri" class="an"', self.page)
        self.assertNotIn(html.escape(piece['cover']['url']), self.page, 'the figure is drawn, so the cover is not')
        # Only the cover, and it says the title: the title stays on the page as text, and is not set twice.
        piece['figure'] = None
        piece['cover']['alt'] = 'Fortune, over the headline ' + title
        page = ed.render(self.pkg, look='news-bill')
        self.assertIn('id="piece-fri" class="heard"', page)
        self.assertIn(title.casefold(), words(page).casefold())
        article = page[page.index('aria-labelledby="piece-fri"'):]
        self.assertLess(article.index('<img'), article.index('<h3'), 'the cover opens the block')
        # A cover that words it another way: the title is there to read, small.
        piece['cover']['alt'] = 'They faked it, over a photograph of an office'
        page = ed.render(self.pkg, look='news-bill')
        self.assertIn('id="piece-fri" class="said"', page)
        self.assertNotIn('id="piece-fri" class="an"', page)

    def test_a_cover_that_asks_the_title_another_way_round_is_not_followed_by_it_again(self):
        self.assertTrue(template.carried('Why is Disney eating the scraps of bankrupt Character.AI?',
                                         {'alt': 'The motion, over the headline Disney is eating the scraps of bankrupt Character.AI'}))
        self.assertFalse(template.carried('Why is Disney eating the scraps of bankrupt Character.AI?', {'alt': 'Disney buys the scraps of an app'}))
        self.assertFalse(template.carried('They gamed it', {'alt': 'It was gamed'}), 'three words are too few to know by')

    def test_a_cover_stands_under_a_rule_and_describes_itself_inside_the_margins(self):
        piece = self.section('piece', 'fri')
        piece['figure'] = None
        page = ed.render(self.pkg, look='news-bill')
        block = page[page.index('aria-labelledby="piece-fri"'):]
        block = block[:block.index('<h3')]
        self.assertIn(f'border-top:2px solid {template.palette()["ink"]}', block)
        # What shows when the picture does not load is the description on the page's own margins, and once.
        self.assertRegex(block, r'<div class="pad" aria-hidden="true" style="position:absolute;[^"]*padding:22px 32px 0')
        self.assertIn('color:transparent', block[block.index('<img'):])
        self.assertEqual(block.count(html.escape(piece['cover']['alt'])), 2)

    def test_a_letter_the_faces_lack_and_a_headline_too_long_to_lead_are_refused(self):
        piece = self.section('piece', 'mon')   # its title is set in Anton
        for title, why in (('Suno paid 40 \u20b9 a song', 'has no "\u20b9"'), ('What 5\u00b5g of data costs', 'has no "(\u039c|\u03bc)"'),
                           ('Donaudampfschifffahrtsgesellschaftskapitaen paid twice', 'is too long for the column')):
            piece['title'] = title
            with self.assertRaisesRegex(ed.EditionError, why):
                ed.render(self.pkg, look='news-bill')
            ed.render(self.pkg)   # the plain preview is as it was
        piece['title'] = 'Nestl\u00e9 paid \u00a34 million'
        ed.render(self.pkg, look='news-bill')
        self.section('news')['groups'][0]['items'][0]['text'] = 'It said \u0645\u0631\u062d\u0628\u0627'
        with self.assertRaisesRegex(ed.EditionError, 'Epunda Slab has no'):
            ed.render(self.pkg, look='news-bill')

    def test_a_news_topic_stands_over_its_first_storys_source(self):
        news, at = self.page[self.page.index('id="news"'):], 0
        for group in self.section('news')['groups']:
            at = news.index(html.escape(group['items'][0]['source_url']), at)
            topic, _ = news[:at].split('<tr>')[-2:]   # the row over the first story's own
            self.assertTrue(topic.startswith('<td class="lab bare"'), topic)
            self.assertEqual(html.unescape(re.search(r'<h3[^>]*>(.*?)</h3>', topic)[1]).replace('\u2019', "'"), group['topic'].replace('\u2019', "'"))

    def test_the_emails_letters_are_the_ones_its_two_font_files_hold(self):
        try:
            from fontTools.ttLib import TTFont
            import brotli  # noqa: F401
        except ImportError:
            self.skipTest('fontTools with brotli reads the woff2 files')
        held = set.intersection(*(set(TTFont(template.FONTS / name).getBestCmap()) for name in ('Anton-latin.woff2', 'EpundaSlab-latin.woff2')))
        self.assertEqual(template.bill_letters.EMAIL - held, set())

    def test_no_headline_is_wider_than_a_320_px_phone(self):
        for title in (s['title'] for s in self.pkg['sections'] if s['kind'] == 'piece' and s.get('figure')):
            size, rows = template.bill(title)
            self.assertIn(f'calc((100vw - 40px) * {size / template.MEASURE:.4f})', self.page)
            self.assertLessEqual(max(template.width(r) for r in rows) * size / template.MEASURE * (320 - 40), 320 - 40)

    def test_a_covers_words_start_on_the_pages_own_edge(self):
        # The cover's words run from x 128 to 1072 of 1200 (the 3:2 crop every Substack cover is held to).
        for column, pad in ((600, 32), (390, 20)):
            wide = column * template.COVER
            left = column * (1 - template.COVER) / 2 + 128 / 1200 * wide
            self.assertLess(abs(left - pad), 1.5, column)
            self.assertGreaterEqual(36 / 1200 * 390 * template.COVER, 13, 'the smallest source line, on a phone')

    def test_the_weeks_figures_are_capitals_clear_of_their_text_and_each_link_keeps_its_line(self):
        self.section('numbers')['items'][0].update(figure='7 days')
        self.section('numbers')['items'][1].update(figure='£4 million')
        page = ed.render(self.pkg, look='news-bill')
        found = re.findall(r'<b class="an f(\d+)"[^>]*font-size:(\d+)px[^>]*>([^<]+)</b>', page)
        self.assertEqual([figure for _, _, figure in found], ['7 DAYS', '£4 MILLION'])
        for narrow, big, figure in found:
            self.assertLessEqual(template.width(figure) * int(big), template.LABEL - 16, figure)
            self.assertLessEqual(template.width(figure) * int(narrow), template.PHONE_LABEL - 16, figure)
            self.assertIn(f'.f{narrow}{{font-size:{narrow}px!important}}', page)
        # On a phone a piece's links stand one to a line, so none of them breaks in two.
        self.assertIn('.go{display:block', page)
        self.assertRegex(page, '<span class="go"><a [^>]*>Watch the 5-minute video</a></span>')

    def test_on_a_phone_the_words_take_the_whole_column(self):
        phone = self.page.partition('@media(max-width:480px){')[2].partition('</style>')[0]
        self.assertIn('.lab:not(.first),.lab:not(.first)+td{display:block;width:100%!important', phone)

    def test_a_look_nobody_drew_is_refused_in_one_plain_line(self):
        with tempfile.TemporaryDirectory() as tmp:
            draft = Path(tmp) / 'edition.json'
            draft.write_text(json.dumps(FIXTURE), encoding='utf-8')
            done = subprocess.run([sys.executable, str(ROOT / 'scripts/edition/edition.py'), 'render', str(draft), '--look', 'bold', '--out', str(Path(tmp) / 'x.html')],
                                  capture_output=True, text=True, encoding='utf-8')
            self.assertEqual((done.returncode, done.stderr.strip()), (2, "edition: Unknown look 'bold'. The looks are: v5, news-bill."))
            self.assertFalse((Path(tmp) / 'x.html').exists())

    def test_letters_are_not_squeezed(self):
        body = re.sub(r'data:[^)"\']+', '', self.page)
        self.assertNotIn('word-spacing', body)
        for spacing in re.findall(r'letter-spacing:-([.\d]+)em', body):
            self.assertLessEqual(float(spacing), .015)

    def test_the_page_says_its_look_for_the_board(self):
        marker = '<meta name="look" content="news-bill">'
        self.assertIn(marker, self.page[:1024])
        self.assertNotIn(marker, ed.render(self.pkg))

    def test_words_are_escaped_and_only_web_addresses_are_links(self):
        self.section('close')['text'] = 'Close <b>bold</b>.'
        self.section('piece', 'wed')['url'] = 'javascript:alert(1)'
        page = ed.render(self.pkg, look='news-bill')
        self.assertIn('Close &lt;b&gt;bold&lt;/b&gt;.', page)
        self.assertNotIn('javascript:', page)

    def test_a_section_the_week_does_not_have_leaves_no_trace(self):
        self.pkg['sections'] = [s for s in self.pkg['sections'] if s['kind'] in ('opener', 'piece', 'close')]
        for s in self.pkg['sections']:
            if s['kind'] == 'piece':
                s['figure'] = s['cover'] = s['video_url'] = None
        page = ed.render(self.pkg, look='news-bill')
        self.assertNotIn('Watch the', page)
        self.assertNotIn('alt=""', page)
        self.assertEqual(page.count('<img'), 1)  # the mark

    def test_titles_are_sized_by_the_faces_own_widths_and_break_at_sense(self):
        # The renderer holds the same table, read from the font file; the two never drift.
        metrics = (ROOT / 'apps/renderer/src/house/metrics.ts').read_text(encoding='utf-8')
        order = re.search(r"const CHARACTERS = '((?:[^'\\]|\\.)*)'", metrics).group(1).replace("\\'", "'").replace('\\\\', '\\')
        table = [int(n) for n in re.search(r'anton: \[([^\]]+)\]', metrics).group(1).split(',')]
        held = dict(zip(order, table))
        for c, advance in template.ADVANCE.items():
            self.assertEqual(held[c], advance, c)
        for title in ('How long is a hit?', 'Meta staff were ranked by AI use. They gamed it.', 'Why is Disney eating the scraps of bankrupt Character.AI?',
                      'A very long title that somebody wrote on a Friday evening, with far more to say than any headline ought to hold, and then a little more'):
            size, rows = template.bill(title)
            self.assertEqual(' '.join(rows), title)
            self.assertGreaterEqual(size, 34)
            self.assertLessEqual(max(template.width(r) for r in rows) * size, template.MEASURE)
            self.assertFalse(len(rows) > 1 and len(rows[-1].split()) == 1)


if __name__ == '__main__':
    unittest.main()
