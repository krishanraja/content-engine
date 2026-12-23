"""scripts/post-pack/humour_check.py: humour-engine on call for scripts, joke options and the ideas board's funny
lines. A flat script and a joke that needs explaining are flagged against the floor, unavailable is never a pass, and
the real package runs end to end through Control Center's caller route. Every line here is invented."""
import json
import os
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts' / 'post-pack'))
import humour_check as hc  # noqa: E402


def analysis(reading='supported', attempt='supported_inference', deps=0, missing=(), where='p2'):
    return {
        'comic_reading': reading,
        'humour_attempt': {'status': attempt} if attempt else None,
        'interpretations': [{'id': 'i1', 'is_main': True, 'supported_reading': 'comic' if reading == 'supported' else None,
                             'labels_by_axis': {'mechanism': ['exaggeration']}, 'evidence_refs': ['e1']}],
        'evidence': [{'evidence_id': 'e1', 'segment_id': where}],
        'context_dependencies': [{'source_kind': 'cultural', 'required': True}] * deps,
        'missing_context': list(missing),
    }


SCRIPT = ['The chip rules changed on Tuesday.', 'Which means your laptop now needs a passport.', 'Here is what to watch.']


class Script(unittest.TestCase):
    def test_a_script_with_wit_passes_and_says_where_it_is(self):
        r = hc.read_script(SCRIPT, lambda req: analysis())
        self.assertEqual(r['status'], 'pass', r)
        self.assertEqual(r['wit_in_paragraphs'], [2])

    def test_a_flat_script_is_flagged_against_the_floor(self):
        r = hc.read_script(SCRIPT, lambda req: analysis(reading='not_supported', attempt=None))
        self.assertEqual(r['status'], 'flagged')
        self.assertIn('never flat', r['findings'][0])

    def test_wit_that_needs_explaining_is_flagged(self):
        r = hc.read_script(SCRIPT, lambda req: analysis(deps=2))
        self.assertIn('outside explanation', r['findings'][0])

    def test_unavailable_is_never_a_pass(self):
        self.assertEqual(hc.read_script(SCRIPT, None)['status'], 'unavailable')
        self.assertEqual(hc.read_script(SCRIPT, lambda req: (_ for _ in ()).throw(TimeoutError()))['status'], 'unavailable')
        r = hc.read_script(SCRIPT, lambda req: {'comic_reading': None, 'task_results': [{'errors': [{'code': 'provider_unreachable'}]}]})
        self.assertEqual(r['status'], 'unavailable')
        self.assertIn('provider_unreachable', r['reason'])


class Audience(unittest.TestCase):
    """The humour engine's audience is the North Star reader (Krish approved the line on 2026-11-26), read from
    config/beat.json, never a copy in the script."""

    def test_the_audience_is_the_reader_row(self):
        beat = json.loads((ROOT / 'config' / 'beat.json').read_text(encoding='utf-8'))
        self.assertEqual(hc.AUDIENCE, beat['reader']['audience_short'])
        # Rewritten by design: Ruling (Krish, 2026-12-04): sliders replace the bans; the reader is business leaders broadly, and one curation mix of bucket shares, set by him and versioned, steers every stage.
        self.assertIn('Business leaders broadly', hc.AUDIENCE)
        self.assertNotIn('creative, arts, music, entertainment, media and sports industries', hc.AUDIENCE)
        self.assertNotIn('follow AI news', hc.AUDIENCE)

    def test_a_script_is_about_the_readers_world_not_ai_news(self):
        beat = json.loads((ROOT / 'config' / 'beat.json').read_text(encoding='utf-8'))
        self.assertTrue(hc.SURFACES['script'].endswith(beat['reader']['about']))
        self.assertNotIn('AI news', hc.SURFACES['script'])

    def test_every_request_carries_it(self):
        body = hc.request(['A line.'], 'funny', 'ce:t')
        self.assertIn(hc.AUDIENCE, json.dumps(body))


class Lines(unittest.TestCase):
    def test_each_joke_is_read_alone(self):
        seen = []
        def read(req):
            seen.append(req)
            return analysis(where='p1')
        r = hc.read_line('My laptop needs a passport now.', 'joke', read, 'joke-1')
        self.assertEqual(r['status'], 'pass')
        self.assertEqual(len(seen[0]['segments']), 1)
        self.assertIn('read on its own', seen[0]['context']['provided_facts'][0])
        self.assertEqual(seen[0]['provider_policy']['allowed_provider_ids'], ['controlcenter'])

    def test_a_line_that_is_not_a_joke_or_does_not_land_is_flagged(self):
        self.assertIn('not a joke', hc.read_line('x', 'funny', lambda r: analysis(reading='not_supported', attempt=None), 'mon-1')['findings'][0])
        self.assertIn('does not land', hc.read_line('x', 'funny', lambda r: analysis(reading='ambiguous'), 'mon-1')['findings'][0])
        self.assertIn('outside', hc.read_line('x', 'joke', lambda r: analysis(missing=['who that is']), 'j')['findings'][0])

    def test_funny_lines_come_from_every_option_in_board_order(self):
        ideas = {'days': {'mon': [{'id': 'a', 'funny': 'The model asked for a raise.'}, {'id': 'b'}]},
                 'offdays': {'tue': [{'id': 'c', 'funny': 'Even the chatbot took Friday off.'}]}}
        self.assertEqual(hc.funny_lines(ideas), [('mon-1', 'The model asked for a raise.'), ('off-tue-c', 'Even the chatbot took Friday off.')])

    def test_overall_takes_the_worst(self):
        self.assertEqual(hc.overall([{'status': 'pass'}, {'status': 'unavailable'}, {'status': 'flagged'}]), 'unavailable')
        self.assertEqual(hc.overall([]), 'pass')


class Doctor(unittest.TestCase):
    def setUp(self):
        self.saved = os.environ.pop(hc.TOKEN_ENV, None)

    def tearDown(self):
        os.environ.pop(hc.TOKEN_ENV, None)
        if self.saved is not None:
            os.environ[hc.TOKEN_ENV] = self.saved

    def test_no_token_is_not_ready_and_makes_no_call(self):
        calls = []
        ok, rows = hc.doctor(lambda b: calls.append(b) or (400, {}), package=True)
        self.assertFalse(ok)
        self.assertEqual(calls, [])

    def test_an_empty_body_proves_the_route_without_a_model_call(self):
        os.environ[hc.TOKEN_ENV] = 'synthetic-token-0123456789'
        ok, rows = hc.doctor(lambda b: (400, {'ok': False, 'error': 'invalid_input'}), package=True)
        self.assertTrue(ok, rows)
        ok, rows = hc.doctor(lambda b: (503, {'ok': False, 'error': 'not_configured'}), package=True)
        self.assertFalse(ok)
        self.assertTrue(any('not_configured' in r for r in rows))
        self.assertNotIn('synthetic-token', '\n'.join(rows))

    def test_the_route_is_control_centres_caller_route(self):
        self.assertTrue(hc.url().endswith('/api/humour/content-engine'))


class Live(unittest.TestCase):
    def test_the_real_package_runs_through_the_caller_route(self):
        try:
            import humour_engine  # noqa: F401
        except ImportError:
            self.skipTest('humour-engine not installed (requirements-humour.txt)')
        seen = {}
        payload = {
            'comic_reading': 'supported',
            'humour_attempt': {'status': 'supported_inference', 'evidence': [{'segment_id': 'p2', 'quote': 'needs a passport'}]},
            'interpretations': [{
                'id': 'i1', 'is_main': True, 'literal_reading': 'export rules now apply to laptops',
                'supported_reading': 'a bureaucratic rule is exaggerated to absurdity',
                'expectations': ['rules about chips do not touch ordinary laptops'],
                'connecting_logic': 'treating a laptop like a traveller exaggerates the reach of the rule',
                'labels_by_axis': {'mechanism': ['exaggeration', 'personification'], 'rhetorical_mode': ['observational']},
                'target': {'target': 'institution'},
                'evidence': [{'segment_id': 'p2', 'quote': 'needs a passport'}],
            }],
            'missing_context': [],
        }

        def transport(url, body):
            seen['tool'] = body['tool']['name']
            return 200, {'ok': True, 'payload': payload, 'model': 'claude-sonnet-5', 'prompt': 'comprehension-v1:engine',
                         'usage': {'input_tokens': 1200, 'output_tokens': 300}, 'cost_usd': 0.006, 'cap': 200, 'used': 1}

        r = hc.read_script(SCRIPT, hc.reader(transport=transport))
        self.assertEqual(seen['tool'], 'submit_analysis')
        self.assertEqual(r['status'], 'pass', r)
        self.assertEqual(r['wit_in_paragraphs'], [2])
        json.dumps(r)


class StrayKeys(unittest.TestCase):
    """28 Nov 2026: the model added keys the engine's candidate schema forbids (an interpretation's `mechanism`), and with
    one model call a read there is no repair pass, so 264 of 278 reads failed as malformed_output. The engine drops them
    itself since the pin of 21 Dec 2026, so this holds the pin to it: the read is asked for through the real package."""

    def read(self, payload):
        try:
            import humour_engine  # noqa: F401
        except ImportError:
            self.skipTest('humour-engine is not installed')
        reply = {'ok': True, 'payload': payload, 'model': 'synthetic', 'prompt': 'comprehension-v1:engine',
                 'usage': {'input_tokens': 1200, 'output_tokens': 300}, 'cost_usd': 0.006, 'cap': 200, 'used': 1}
        return hc.read_line('My laptop needs a passport now.', 'joke', hc.reader(transport=lambda _u, _b: (200, reply)), 'joke-1')

    def payload(self, **extra):
        quote = [{'segment_id': 'p1', 'quote': 'needs a passport', **extra}]
        return {'comic_reading': 'supported', 'humour_attempt': {'status': 'supported_inference', 'evidence': quote},
                'interpretations': [{'id': 'main', 'is_main': True, 'literal_reading': 'a laptop needs a document',
                                     'supported_reading': 'a rule is exaggerated to absurdity',
                                     'expectations': ['laptops do not carry passports'],
                                     'connecting_logic': 'treating a laptop like a traveller exaggerates the rule',
                                     'labels_by_axis': {'mechanism': ['exaggeration']}, 'evidence': quote,
                                     **({'mechanism': 'irony', 'mechanism_labels': ['x']} if extra else {})}],
                'missing_context': [], **({'stray_top': True} if extra else {})}

    def test_a_key_the_schema_does_not_name_never_costs_the_read(self):
        plain, stray = self.read(self.payload()), self.read(self.payload(stray=1))
        self.assertEqual(plain['status'], 'pass', plain)
        self.assertEqual(stray, plain, 'the stray keys are dropped and nothing else changes')

    def test_a_wrong_value_is_still_refused_by_the_engine(self):
        r = self.read({'comic_reading': 'supported', 'interpretations': 'not a list'})
        self.assertEqual(r['status'], 'unavailable')
        self.assertIn('malformed_output', r['reason'])


class SuppliedFacts(unittest.TestCase):
    """Every read here supplies the format as a fact. Until the pin of 22 Dec 2026 the engine threw a sound reading away
    when the reply cited that fact as `provided_facts[0]`, named no number, or put a target or a second structure among the
    labels: three of eight real replies. This holds the pin to it, through the real package."""
    read, payload = StrayKeys.read, StrayKeys.payload

    def test_a_sound_reading_is_never_lost_to_how_it_cites_the_format(self):
        for ref in ({'source_ref': 'provided_facts[0]'}, {'source_ref': '0'}, {}):
            payload = self.payload()
            payload['interpretations'][0].update(
                context_claims=[{'claim': 'it is one line offered on its own', 'source_kind': 'provided_fact', **ref}],
                labels_by_axis={'mechanism': ['exaggeration'], 'structure': ['one_liner', 'notice'], 'target': ['self', 'behaviour']},
                target={'target': 'institution'})
            r = self.read(payload)
            self.assertEqual(r['status'], 'pass', (ref, r))
            self.assertEqual(r['labels'], {'mechanism': ['exaggeration'], 'structure': ['one_liner'], 'target': ['institution']})
            self.assertEqual(r['engine']['target'], ['institution'])

    def test_a_fact_that_was_not_supplied_is_still_refused(self):
        payload = self.payload()
        payload['interpretations'][0]['context_claims'] = [{'claim': 'c', 'source_kind': 'provided_fact', 'source_ref': 'provided_facts[1]'}]
        r = self.read(payload)
        self.assertEqual(r['status'], 'unavailable')
        self.assertTrue(hc.rejected(r['reason']) and not hc.capped(r['reason']), r)


class MissingContext(unittest.TestCase):
    """A line needs explaining when the reply lists anything missing (humour_check._needs_explaining). Until the pin of 23
    Dec 2026 the engine never told the model what that list was for, so replies filled it with "speaker, setting and
    audience" and every line on three boards needed explaining. This holds the pin to it, through the real package."""

    def test_the_pinned_engine_tells_the_model_what_the_list_is_for(self):
        try:
            from humour_engine.analysis.prompt import candidate_tool_schema
        except ImportError:
            self.skipTest('humour-engine is not installed')
        fields = candidate_tool_schema()['input_schema']['properties']
        self.assertIn('before this reading works', fields['missing_context'].get('description') or '')
        self.assertIn('go in limitations', fields['missing_context'].get('description') or '')

    def test_a_reply_that_does_list_something_still_needs_explaining(self):
        self.assertTrue(hc.labels(analysis(missing=['Who Dave is, which the joke turns on.']))['needs_explaining'])
        self.assertFalse(hc.labels(analysis())['needs_explaining'])


class Target(unittest.TestCase):
    def test_the_target_is_read_from_the_readings_own_field(self):
        own = {'labels_by_axis': {'mechanism': ['irony'], 'target': ['self'], 'register': []}, 'target_and_subject': {'target': 'institution'}}
        self.assertEqual(hc._labels(own), {'mechanism': ['irony'], 'target': ['institution']})
        for said_nothing in ({}, {'target_and_subject': None}, {'target_and_subject': {'target': 'unknown'}}):
            self.assertEqual(hc._labels({'labels_by_axis': {'mechanism': ['irony']}, **said_nothing}), {'mechanism': ['irony']})
        self.assertEqual(hc._labels(None), {})


class Refusals(unittest.TestCase):
    """A read's reason carries the refusal's own code, so a caller can tell the day's cap from a passing fault."""

    def test_the_daily_cap_is_named_through_the_real_package(self):
        try:
            import humour_engine  # noqa: F401
        except ImportError:
            self.skipTest('humour-engine is not installed')
        refused = {'ok': False, 'error': 'daily_humour_cap_reached', 'cap': 200, 'used': 200}
        r = hc.read_line('x', 'joke', hc.reader(transport=lambda _u, _b: (429, refused)), 'joke-1')
        self.assertEqual(r['status'], 'unavailable')
        self.assertTrue(hc.capped(r['reason']), r)

    def test_a_raised_refusal_keeps_its_code_and_never_its_message(self):
        def cap(_req):
            raise RuntimeError('refused: controlcenter_daily_humour_cap_reached for synthetic-secret')
        r = hc.read_line('x', 'joke', cap, 'joke-1')
        self.assertEqual(r['reason'], 'humour engine failed: RuntimeError (controlcenter_daily_humour_cap_reached)')
        self.assertTrue(hc.capped(r['reason']))

        def slow(_req):
            raise TimeoutError('synthetic-secret')
        r = hc.read_script(SCRIPT, slow)
        self.assertEqual(r['reason'], 'humour engine failed: TimeoutError')
        self.assertFalse(hc.capped(r['reason']))


if __name__ == '__main__':
    unittest.main()
