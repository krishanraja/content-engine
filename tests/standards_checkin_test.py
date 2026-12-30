"""The weekly standards check-in's builder (scripts/standards_checkin.py): its pure parts on synthetic rows, and the
workflow stays code only (Ruling, Krish, 2026-11-15: the weekly standards check-in is one pinned claude.ai artifact
refreshed weekly, an exception to "No Claude artifact, ever")."""
import json
import re
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import standards_checkin  # noqa: E402


class Builder(unittest.TestCase):
    def test_self_test(self):
        self.assertEqual(standards_checkin.self_test(), 0)

    def test_the_weekly_job_is_code_only_and_prints_no_words(self):
        text = (ROOT / '.github/workflows/standards-checkin.yml').read_text(encoding='utf-8')
        self.assertNotIn('claude-code-action', text)
        self.assertNotIn('CLAUDE_CODE_OAUTH_TOKEN', text)
        self.assertIn("cron: '0 7 * * 0'", text)
        self.assertIn('workflow_dispatch', text)
        self.assertIn('python3 scripts/standards_checkin.py --apply', text)

    def test_the_live_grouping_places_every_standard_today(self):
        floor = standards_checkin.floor_group.load(standards_checkin.floor_group.FLOOR)
        groups = standards_checkin.floor_group.load(standards_checkin.floor_group.GROUPS)
        new, _ = standards_checkin.propose(floor, groups, {}, '2026-11-22')
        merged = dict(groups, groups=groups['groups'] + new)
        self.assertEqual(standards_checkin.floor_group.check(floor, merged), [])

    def test_a_proposed_group_never_carries_a_long_dash(self):
        # 26 Nov: a new group's check, copied from its first standard, carried an em dash, floor_group.check refused
        # it ("its check has a long dash"), and the floor pull request stayed red.
        em, en = '—', '–'
        floor = {'standards': {
            's0000000001': {'theme': 'cover', 'never_beneath': 'A cover stops the scroll.', 'check_before_delivery': 'Look.'},
            's0000000002': {'theme': 'cover', 'never_beneath': 'A cover names who.', 'check_before_delivery': 'Look.'},
            's0000000003': {'theme': 'cover', 'never_beneath': 'A cover looks like one.', 'check_before_delivery': 'Look.'},
            's0000000004': {'theme': 'edit_av', 'never_beneath': f'Cuts land on the beat {em} never off it.',
                            'check_before_delivery': f'Watch it twice {em} sound on, then 3{en}5 seconds muted.'}}}
        groups = {'groups': [{'key': 'covers', 'title': 'Covers', 'never_beneath': 'Covers stop the scroll.',
                              'check': 'Look.', 'members': ['s0000000001', 's0000000002']}],
                  'operating': {'title': 'Ops', 'members': []}}
        db = {'covers': {'status': 'approved', 'amendment': f'Covers stop the scroll {em} every time.'}}
        new, _ = standards_checkin.propose(floor, groups, db, '2026-11-26')
        by_key = {g['key']: g for g in new}
        self.assertEqual(by_key['new_edit_av_261126']['check'], 'Watch it twice, sound on, then 3 to 5 seconds muted.')
        self.assertEqual(by_key['new_edit_av_261126']['never_beneath'], 'Cuts land on the beat, never off it.')
        self.assertEqual(by_key['covers_e261126']['never_beneath'], 'Covers stop the scroll, every time.')
        for g in new:
            for field in ('title', 'never_beneath', 'check'):
                self.assertNotIn(em, g[field])
                self.assertNotIn(en, g[field])
        merged = dict(groups, groups=groups['groups'] + new)
        self.assertEqual(standards_checkin.floor_group.check(floor, merged), [])

    def test_an_evolution_in_a_ruled_lineage_carries_the_ruled_words(self):
        # 26 Nov: bold_predictions_e261126 copied his database amendment, which quotes his words after the statement,
        # and tests/floor_rulings_test.py refused it; the ruling's statement is what every group in the lineage carries.
        import floor_rulings
        statement = floor_rulings.load_rulings()['retired']['groups']['statement']
        floor = {'standards': {
            's0000000001': {'theme': 'close', 'never_beneath': 'An insight.', 'check_before_delivery': 'Read.'},
            's0000000002': {'theme': 'close', 'never_beneath': 'A question.', 'check_before_delivery': 'Read.'},
            's0000000003': {'theme': 'close', 'never_beneath': 'An open end.', 'check_before_delivery': 'Read.'}}}
        groups = {'groups': [{'key': 'bold_predictions', 'title': 'No predictions', 'never_beneath': statement,
                              'check': 'Read the close.', 'members': ['s0000000001', 's0000000002']}],
                  'operating': {'title': 'Ops', 'members': []}}
        db = {'bold_predictions': {'status': 'approved', 'amendment': statement + ' (Krish, 2026-11-24: "his words").'}}
        new, _ = standards_checkin.propose(floor, groups, db, '2026-11-26')
        self.assertEqual([g['key'] for g in new], ['bold_predictions_e261126'])
        self.assertEqual(new[0]['never_beneath'], statement)
        self.assertIsNone(standards_checkin.ruled_words('covers_e261126'))


def cover(words):
    return {'theme': 'cover', 'never_beneath': words, 'check_before_delivery': 'Look at it.'}


def fingerprint(member):
    return member[1:] + 'f' * 30


class AskedOnce(unittest.TestCase):
    """A group question is filed once and never again while it waits on his answer (Ruling, Krish, 2026-12-30: one
    sitting of the distinct open questions replaces the waiting taste proposals; nothing is asked twice). On that day
    228 open proposals were 25 questions, each filed again on up to 17 days. Every row here is invented."""

    def setUp(self):
        self.floor = {'standards': {
            's0000000001': cover('A cover stops the scroll.'), 's0000000002': cover('A cover names who.'),
            's0000000003': cover('A cover reads small.'), 's0000000004': cover('A cover has one idea.'),
            's0000000005': cover('A cover shows a face.')}}
        self.groups = {'groups': [
            {'key': 'covers', 'title': 'Covers', 'never_beneath': 'Covers stop the scroll.', 'check': 'Look.',
             'members': ['s0000000001', 's0000000002']},
            {'key': 'covers_e261206', 'title': 'Covers (evolution, week of 2026-12-06)',
             'never_beneath': 'Covers stop the scroll.', 'check': 'Look.', 'members': ['s0000000003'],
             'evolves': 'covers'}], 'operating': {'title': 'Ops', 'members': []}}
        self.db = {'covers': {'status': 'approved', 'member_fingerprints': [fingerprint('s0000000001'), fingerprint('s0000000002')]},
                   'covers_e261206': {'status': 'proposed', 'filed_at': '2026-12-06 07:00:00+00', 'title': 'Covers (evolution, week of 2026-12-06)',
                                      'never_beneath': 'Covers stop the scroll.', 'check_text': 'Look.',
                                      'member_fingerprints': [fingerprint('s0000000003')]}}

    def run_once(self, week_of):
        proposed, _ = standards_checkin.propose(self.floor, self.groups, self.db, week_of)
        return standards_checkin.settle(proposed, self.groups, self.db, self.floor, week_of)

    def test_a_dated_key_names_its_question_whatever_day_it_was_filed(self):
        q = standards_checkin.question
        self.assertEqual(q('covers_e261206'), q('covers_e261220'))
        self.assertEqual(q('new_edit_av_261126'), ('new', 'edit_av'))
        self.assertEqual(q('house_brand_e261123_e261126'), ('evolution', 'house_brand_e261123'))
        self.assertNotEqual(q('covers_e261206'), q('his_voice_e261206'))
        self.assertIsNone(q('covers'))

    def test_while_the_question_is_open_nothing_is_filed_and_nothing_he_saw_changes(self):
        seen = json.loads(json.dumps(self.db))
        to_file, joined = self.run_once('2026-12-07')
        self.assertEqual(to_file, [])
        self.assertEqual(joined, {'covers_e261206': ['s0000000004', 's0000000005']})
        self.assertEqual(self.db, seen)
        open_group = self.groups['groups'][1]
        self.assertEqual([g['key'] for g in self.groups['groups']], ['covers', 'covers_e261206'])
        self.assertEqual(open_group['members'], ['s0000000003', 's0000000004', 's0000000005'])
        self.assertEqual(open_group['draft'], {'added': ['s0000000004', 's0000000005'], 'as_of': '2026-12-07'})
        self.assertEqual(open_group['never_beneath'], 'Covers stop the scroll.')
        self.assertEqual(standards_checkin.floor_group.check(self.floor, self.groups), [])

    def test_a_second_run_changes_nothing(self):
        self.run_once('2026-12-07')
        after_first = json.dumps(self.groups, sort_keys=True)
        to_file, joined = self.run_once('2026-12-08')
        self.assertEqual((to_file, joined), ([], {}))
        self.assertEqual(json.dumps(self.groups, sort_keys=True), after_first)

    def test_with_no_open_question_the_group_is_filed(self):
        self.db['covers_e261206']['status'] = 'approved'
        to_file, joined = self.run_once('2026-12-07')
        self.assertEqual([g['key'] for g in to_file], ['covers_e261207'])
        self.assertEqual(joined, {})

    def test_the_newest_open_proposal_takes_the_draft_when_the_same_question_was_filed_on_several_days(self):
        self.groups['groups'].append({'key': 'covers_e261213', 'title': 'Covers (evolution, week of 2026-12-13)',
                                      'never_beneath': 'Covers stop the scroll.', 'check': 'Look.',
                                      'members': ['s0000000004'], 'evolves': 'covers'})
        self.db['covers_e261213'] = {'status': 'proposed', 'filed_at': '2026-12-13 07:00:00+00',
                                     'member_fingerprints': [fingerprint('s0000000004')]}
        to_file, joined = self.run_once('2026-12-14')
        self.assertEqual((to_file, joined), ([], {'covers_e261213': ['s0000000005']}))

    def test_an_open_group_the_file_lost_is_written_back_and_never_filed_under_a_second_key(self):
        # Its grouping pull request had not merged, so the next day's run found the same standards ungrouped.
        self.groups['groups'] = self.groups['groups'][:1]
        self.floor['standards'].pop('s0000000004')
        self.floor['standards'].pop('s0000000005')
        to_file, joined = self.run_once('2026-12-07')
        self.assertEqual((to_file, joined), ([], {}))
        back = self.groups['groups'][1]
        self.assertEqual((back['key'], back['members'], back['evolves']), ('covers_e261206', ['s0000000003'], 'covers'))
        self.assertNotIn('draft', back)
        self.assertEqual(standards_checkin.floor_group.check(self.floor, self.groups), [])

    def test_a_standard_nearest_an_unanswered_group_joins_it_and_is_no_new_group(self):
        # The open group now holds more cover standards than its decided parent, so propose() calls the next one a
        # new group near it. It is the same question, still open.
        self.groups['groups'][1]['members'] += ['s0000000004', 's0000000005']
        self.floor['standards']['s0000000006'] = cover('A cover is one photograph.')
        proposed, _ = standards_checkin.propose(self.floor, self.groups, self.db, '2026-12-09')
        self.assertEqual([(g['key'], g.get('near')) for g in proposed], [('new_cover_261209', 'covers_e261206')])
        to_file, joined = standards_checkin.settle(proposed, self.groups, self.db, self.floor, '2026-12-09')
        self.assertEqual((to_file, joined), ([], {'covers_e261206': ['s0000000006']}))

    def test_newer_words_are_recorded_as_a_draft_beside_the_words_he_saw(self):
        self.db['covers']['amendment'] = 'Covers stop the scroll and name who it is for.'
        self.assertEqual(standards_checkin.redraft(self.groups, self.db, '2026-12-09'), ['covers_e261206'])
        open_group = self.groups['groups'][1]
        self.assertEqual(open_group['never_beneath'], 'Covers stop the scroll.')
        self.assertEqual(open_group['draft'], {'never_beneath': 'Covers stop the scroll and name who it is for.', 'as_of': '2026-12-09'})
        self.assertEqual(standards_checkin.redraft(self.groups, self.db, '2026-12-10'), [])
        self.assertEqual(open_group['draft']['as_of'], '2026-12-09')
        del self.db['covers']['amendment']
        self.assertEqual(standards_checkin.redraft(self.groups, self.db, '2026-12-11'), ['covers_e261206'])
        self.assertNotIn('draft', open_group)

    def test_once_he_decides_the_standards_he_was_never_asked_about_become_the_next_question(self):
        self.run_once('2026-12-07')
        self.db['covers_e261206']['status'] = 'approved'
        self.assertEqual(standards_checkin.release(self.groups, self.db), {'folded_groups': 0, 'draft_members': 2})
        decided = self.groups['groups'][1]
        self.assertEqual(decided['members'], ['s0000000003'])
        self.assertNotIn('draft', decided)
        to_file, joined = self.run_once('2026-12-13')
        self.assertEqual([(g['key'], g['members']) for g in to_file], [('covers_e261213', ['s0000000004', 's0000000005'])])
        self.assertEqual(joined, {})

    def test_a_folded_group_leaves_the_grouping_and_its_standards_join_the_question_still_open(self):
        self.groups['groups'].insert(1, {'key': 'covers_e261201', 'title': 'Covers (evolution, week of 2026-12-01)',
                                         'never_beneath': 'Covers stop the scroll.', 'check': 'Look.',
                                         'members': ['s0000000004'], 'evolves': 'covers'})
        self.db['covers_e261201'] = {'status': 'superseded', 'member_fingerprints': [fingerprint('s0000000004')]}
        self.floor['standards'].pop('s0000000005')
        self.assertEqual(standards_checkin.release(self.groups, self.db), {'folded_groups': 1, 'draft_members': 0})
        self.assertEqual([g['key'] for g in self.groups['groups']], ['covers', 'covers_e261206'])
        self.assertEqual(self.groups['retired_groups'][0]['key'], 'covers_e261201')
        to_file, joined = self.run_once('2026-12-14')
        self.assertEqual((to_file, joined), ([], {'covers_e261206': ['s0000000004']}))
        self.assertEqual(standards_checkin.floor_group.check(self.floor, self.groups), [])


class TheWholeRun(unittest.TestCase):
    """build() against an invented database held in memory: the count of proposals filed is what the run is for."""

    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        self.floor_path = Path(self.dir.name) / 'floor.json'
        self.groups_path = Path(self.dir.name) / 'groups.json'
        self.floor = {'standards': {'s0000000001': cover('A cover stops the scroll.'), 's0000000002': cover('A cover names who.'),
                                    's0000000003': cover('A cover reads small.')}}
        self.groups_path.write_text(json.dumps({'groups': [
            {'key': 'covers', 'title': 'Covers', 'never_beneath': 'Covers stop the scroll.', 'check': 'Look.',
             'members': ['s0000000001', 's0000000002']}], 'operating': {'title': 'Ops', 'members': []}}), encoding='utf-8')
        self.db = {'covers': {'key': 'covers', 'status': 'approved', 'member_fingerprints': []}}
        self.filed, self.payloads = [], []
        for target, name, value in ((standards_checkin, 'sql', self.sql), (standards_checkin.floor_group, 'FLOOR', self.floor_path),
                                    (standards_checkin.floor_group, 'GROUPS', self.groups_path)):
            patch = mock.patch.object(target, name, value)
            patch.start()
            self.addCleanup(patch.stop)

    def sql(self, query):
        if 'insert into public.taste_floor_groups' in query:
            item = json.loads(re.search(r'\$j\$(.*)\$j\$::jsonb', query, re.S).group(1))
            if item['key'] in self.db:
                return []
            self.filed.append(item['key'])
            self.db[item['key']] = {'key': item['key'], 'status': 'proposed', 'filed_at': f'{len(self.filed):04d}',
                                    'title': item['title'], 'never_beneath': item['never_beneath'], 'check_text': item['check'],
                                    'member_fingerprints': item['fingerprints']}
            return [{'key': item['key']}]
        if 'insert into public.standards_checkins' in query:
            self.payloads.append(query)
            return []
        if 'max(built_at)' in query:
            return [{'at': '2026-12-01 07:00:00+00'}]
        if 'from public.taste_floor_groups g left join' in query:
            return list(self.db.values())
        if 'select fingerprint, quote_ids, how_to_check' in query:
            return [{'fingerprint': fingerprint(m), 'quote_ids': ['00000000-0000-0000-0000-000000000001'], 'how_to_check': 'Look.'}
                    for m in self.floor['standards']]
        return []

    def run_day(self, week_of):
        self.floor_path.write_text(json.dumps(self.floor), encoding='utf-8')
        return standards_checkin.build(week_of, apply=True)

    def group(self, key):
        return next(g for g in json.loads(self.groups_path.read_text(encoding='utf-8'))['groups'] if g['key'] == key)

    def test_the_same_group_is_put_to_him_once_however_many_days_the_floor_changes(self):
        first = self.run_day('2026-12-06')
        self.assertEqual((self.filed, first['seeded']), (['covers_e261206'], ['covers_e261206']))
        for day, member in (('2026-12-07', 's0000000004'), ('2026-12-08', 's0000000005'), ('2026-12-09', 's0000000006')):
            self.floor['standards'][member] = cover(f'A cover, invented standard {member[-1]}.')
            payload = self.run_day(day)
            self.assertEqual(self.filed, ['covers_e261206'], day)
            self.assertNotIn('seeded', payload)
            self.assertEqual(payload['counts']['questions_already_open'], 1)
            self.assertEqual(payload['counts']['waiting_on_krish'], 1)
        self.assertEqual(self.db['covers_e261206']['member_fingerprints'], [fingerprint('s0000000003')])
        open_group = self.group('covers_e261206')
        self.assertEqual(open_group['draft']['added'], ['s0000000004', 's0000000005', 's0000000006'])
        item = next(i for i in payload['items'] if i['key'] == 'evolution:covers_e261206')
        self.assertEqual(item['group']['draft']['added'], open_group['draft']['added'])
        self.assertEqual(len(item['members']), 4)
        # The same day again: the file does not change, so the workflow opens no pull request.
        before = self.groups_path.read_text(encoding='utf-8')
        self.run_day('2026-12-09')
        self.assertEqual(self.groups_path.read_text(encoding='utf-8'), before)
        # He answers; the standards he was never asked about are one new question, filed once.
        self.db['covers_e261206']['status'] = 'approved'
        self.run_day('2026-12-13')
        self.run_day('2026-12-14')
        self.assertEqual(self.filed, ['covers_e261206', 'covers_e261213'])
        self.assertEqual(self.group('covers_e261213')['members'], ['s0000000004', 's0000000005', 's0000000006'])


if __name__ == '__main__':
    unittest.main()
