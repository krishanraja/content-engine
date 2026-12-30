"""scripts/fold_duplicate_proposals.py: the open taste proposals that ask Krish the same question fold into the newest
one, and the fold is never written as his decision (Ruling, Krish, 2026-12-30: one sitting of the distinct open
questions replaces the waiting taste proposals; nothing is asked twice). Every row here is invented."""
import contextlib
import io
import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import fold_duplicate_proposals as fold  # noqa: E402

OLD_RULE = ("CHECK ((((status = 'proposed'::text) AND (decided_at IS NULL) AND (decided_by IS NULL)) OR "
            "((status <> 'proposed'::text) AND (decided_at IS NOT NULL) AND (decided_by = 'Krish'::text))))")


def uid(i):
    return f'00000000-0000-0000-0000-{i:012d}'


def group(i, title, at, key, venture='publication'):
    return {'id': uid(i), 'status': 'proposed', 'proposal_class': 'taste', 'source': 'rejections_group', 'venture': venture,
            'key': key, 'created_at': at, 'group_title': title,
            'assertion': f'{title}. Never beneath: invented words for group {i}. Check before delivery: look.'}


def claim(i, statement, at, venture='publication', source='taste_ledger', key='taste'):
    return {'id': uid(i), 'status': 'proposed', 'proposal_class': 'taste', 'source': source, 'venture': venture, 'key': key,
            'created_at': at, 'group_title': None, 'assertion': statement}


def shape(plan):
    return [(p['keep']['id'], [r['id'] for r in p['older']]) for p in plan]


class SameQuestion(unittest.TestCase):
    def test_a_group_filed_on_three_days_keeps_the_newest_and_folds_the_two_older(self):
        rows = [group(1, 'Covers (evolution, week of 2026-12-06)', '2026-12-06 07:00:00+00', 'covers_e261206'),
                group(3, 'Covers (evolution, week of 2026-12-20)', '2026-12-20 07:00:00+00', 'covers_e261220'),
                group(2, 'Covers (evolution, week of 2026-12-13)', '2026-12-13 07:00:00+00', 'covers_e261213')]
        self.assertEqual(shape(fold.fold(rows)), [(uid(3), [uid(1), uid(2)])])

    def test_different_groups_are_different_questions(self):
        rows = [group(1, 'Covers (evolution, week of 2026-12-06)', '2026-12-06', 'covers_e261206'),
                group(2, 'Pace (evolution, week of 2026-12-06)', '2026-12-06', 'pace_e261206'),
                group(3, 'New: cover (week of 2026-12-06)', '2026-12-06', 'new_cover_261206')]
        self.assertEqual(fold.fold(rows), [])

    def test_the_same_group_key_is_the_same_question_even_when_its_title_was_reworded(self):
        rows = [group(1, 'Covers', '2026-12-06', 'covers_x'), group(2, 'Covers, said another way', '2026-12-13', 'covers_x')]
        self.assertEqual(shape(fold.fold(rows)), [(uid(2), [uid(1)])])

    def test_a_statement_proposed_twice_folds_but_a_shared_kind_key_does_not(self):
        # A taste_ledger key names a kind of proposal, so two different statements under it are two questions.
        rows = [claim(1, 'Invented: he prefers short captions.', '2026-12-01'),
                claim(2, 'Invented: he prefers short captions', '2026-12-08'),
                claim(3, 'Invented: he prefers one idea a slide.', '2026-12-08')]
        self.assertEqual(shape(fold.fold(rows)), [(uid(2), [uid(1)])])

    def test_another_venture_or_another_source_is_never_folded_in(self):
        rows = [claim(1, 'Invented: he prefers short captions.', '2026-12-01'),
                claim(2, 'Invented: he prefers short captions.', '2026-12-08', venture='mindmake'),
                claim(3, 'Invented: he prefers short captions.', '2026-12-09', source='rejections')]
        self.assertEqual(fold.fold(rows), [])

    def test_a_proposal_he_answered_is_never_part_of_a_fold(self):
        rows = [dict(group(1, 'Covers (evolution, week of 2026-12-06)', '2026-12-06', 'covers_e261206'), status='approved'),
                group(2, 'Covers (evolution, week of 2026-12-13)', '2026-12-13', 'covers_e261213')]
        self.assertEqual(fold.fold(rows), [])

    def test_the_pile_of_30_december_folds_to_its_distinct_questions(self):
        # 25 group titles, each filed on several days, as counts only: the shape that was measured, with invented words.
        rows, n = [], 0
        for g in range(25):
            for day in range(1, 2 + g % 9):
                n += 1
                rows.append(group(n, f'Invented group {g} (evolution, week of 2026-12-{day:02d})', f'2026-12-{day:02d}', f'g{g}_e2612{day:02d}'))
        plan = fold.fold(rows)
        self.assertEqual(len(rows) - sum(len(p['older']) for p in plan), 25)
        for p in plan:
            self.assertTrue(all(r['created_at'] < p['keep']['created_at'] for r in p['older']))


class NotHisDecision(unittest.TestCase):
    def setUp(self):
        self.plan = fold.fold([group(1, 'Covers (evolution, week of 2026-12-06)', '2026-12-06 07:00:00+00', 'covers_e261206'),
                               group(2, 'Covers (evolution, week of 2026-12-13)', '2026-12-13 07:00:00+00', 'covers_e261213')])

    def test_the_note_names_the_proposal_that_replaced_it_and_fits_the_column(self):
        text = fold.note(self.plan[0]['keep'], '2026-12-30')
        self.assertIn(uid(2), text)
        self.assertIn('2026-12-13', text)
        self.assertIn('not a decision by Krish', text)
        self.assertLessEqual(len(text), 600)
        self.assertNotIn('—', text)

    def test_the_write_never_sets_his_name_and_touches_only_open_taste_proposals(self):
        text = fold.update_sql(self.plan, '2026-12-30')
        self.assertNotIn('decided_by =', text)
        self.assertIn("p.status = 'proposed'", text)
        self.assertIn("p.proposal_class = 'taste'", text)
        self.assertIn('p.decided_by is null', text)
        self.assertIn(uid(1), text)
        self.assertNotIn(f'"id": "{uid(2)}"', text)
        self.assertEqual(text.count('update public.mindmake_studio_learning_proposals'), 1)
        self.assertNotIn('delete', text.lower())

    def test_the_old_database_rule_is_recognised_and_the_new_one_from_the_migration_too(self):
        self.assertFalse(fold.accepts_a_fold(OLD_RULE))
        migration = (ROOT / fold.MIGRATION).read_text(encoding='utf-8')
        rule = migration.split('add constraint mindmake_studio_learning_decision_owner')[1]
        self.assertTrue(fold.accepts_a_fold(rule))
        self.assertIn("status in ('approved', 'corrected', 'rejected') and decided_at is not null and decided_by = 'Krish'", rule)
        self.assertIn("status = 'proposed' and decided_at is null and decided_by is null", rule)


class TheRun(unittest.TestCase):
    """main() against an invented database: what it writes, and that the public log carries counts only."""

    def run_it(self, argv, rule):
        rows = [group(1, 'Covers secretword (evolution, week of 2026-12-06)', '2026-12-06', 'covers_e261206'),
                group(2, 'Covers secretword (evolution, week of 2026-12-13)', '2026-12-13', 'covers_e261213'),
                claim(3, 'Invented secretword statement.', '2026-12-08')]
        queries = []

        def sql_api(query):
            queries.append(query)
            if 'pg_get_constraintdef' in query:
                return [{'def': rule}]
            if query.lstrip().startswith('with folded'):
                return [{'id': uid(1)}]
            return rows

        out = io.StringIO()
        with mock.patch.object(fold.floor_group, 'sql_api', sql_api), contextlib.redirect_stdout(out):
            code = fold.main(argv + ['--today', '2026-12-30'])
        return code, out.getvalue(), [q for q in queries if 'update public.' in q]

    def test_the_default_is_a_dry_run_that_writes_nothing_and_prints_counts_only(self):
        code, said, writes = self.run_it([], OLD_RULE)
        self.assertEqual((code, writes), (0, []))
        self.assertIn('open taste proposals: 3; distinct questions: 2; older copies to fold: 1', said)
        self.assertIn('rejections_group: 2 open, 1 questions, 1 older copies', said)
        self.assertIn('dry run: nothing written', said)
        self.assertNotIn('secretword', said)
        self.assertNotIn(uid(1), said)

    def test_apply_writes_nothing_while_the_database_still_requires_his_name(self):
        code, said, writes = self.run_it(['--apply'], OLD_RULE)
        self.assertEqual((code, writes), (1, []))
        self.assertIn(fold.MIGRATION, said)
        self.assertIn('nothing written', said)

    def test_apply_writes_one_statement_once_the_rule_allows_it(self):
        rule = "CHECK (((status = 'proposed') ...) OR ((status = 'superseded'::text) AND (decided_at IS NOT NULL) AND ((decided_by IS NULL) OR (decided_by = 'Krish'::text))) OR (...))"
        code, said, writes = self.run_it(['--apply'], rule)
        self.assertEqual((code, len(writes)), (0, 1))
        self.assertIn('folded: 1 of 1', said)
        self.assertNotIn('secretword', said)

    def test_a_refused_request_never_prints_the_reply(self):
        import urllib.error

        def refused(query):
            raise urllib.error.HTTPError('https://example.invalid', 400, 'Bad Request', {}, io.BytesIO(b'Failing row contains (secretword)'))

        err = io.StringIO()
        with mock.patch.object(fold.floor_group, 'sql_api', refused), contextlib.redirect_stdout(err), contextlib.redirect_stderr(err):
            with self.assertRaises(SystemExit) as stop:
                fold.main([])
        self.assertNotIn('secretword', str(stop.exception) + err.getvalue())
        self.assertIn('nothing was written', str(stop.exception))

    def test_the_self_test_passes(self):
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(fold.self_test(), 0)


if __name__ == '__main__':
    unittest.main()
