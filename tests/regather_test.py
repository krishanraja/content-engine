"""The Sunday ideas run re-gathers a short hero day by itself (Ruling, Krish, 2026-12-02)."""
import importlib.util
import pathlib
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('regather', ROOT / 'scripts/post-pack/regather.py')
regather = importlib.util.module_from_spec(spec)
spec.loader.exec_module(regather)

# The refusal of run 46858139084 (week of 14 Dec), cut to the lines that matter.
GATE = """gate: REFUSED:
  story_floor: mon-2 (8c612e68) fails its floor (a hero reaches five whys, documented plus labelled inferred); replace it or fix what the floor names
  story_floor: off-tue-paperbags fails its floor (a short leads on humour the engine can read (not read)); replace it or fix what the floor names
  story: fri carries 1 option(s) that pass every floor; a hero day carries 3, or after one re-gather a thin week of 2 with the card saying so (ideas.json thin_week, then order); the floors are never relaxed
  story: mon carries 1 option(s) that pass every floor; a hero day carries 3, or after one re-gather a thin week of 2 with the card saying so (ideas.json thin_week, then order); the floors are never relaxed
  story: wed carries 0 option(s) that pass every floor; a hero day carries 3, or after one re-gather a thin week of 2 with the card saying so (ideas.json thin_week, then order); the floors are never relaxed
"""


class ShortDays(unittest.TestCase):
    def test_reads_every_short_hero_day_in_week_order(self):
        self.assertEqual(regather.short_days(GATE), ['mon', 'wed', 'fri'])

    def test_a_rerun_of_some_days_gathers_only_those(self):
        self.assertEqual(regather.short_days(GATE, {'wed', 'tue'}), ['wed'])

    def test_a_refusal_with_no_short_day_gathers_nothing(self):
        only_humour = '\n'.join(l for l in GATE.splitlines() if 'carries' not in l)
        self.assertEqual(regather.short_days(only_humour), [])
        self.assertEqual(regather.short_days(''), [])

    def test_the_cli_prints_the_days(self):
        import contextlib, io, tempfile
        with tempfile.NamedTemporaryFile('w', suffix='.txt', delete=False) as f:
            f.write(GATE)
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            regather.main(['days', f.name, '--days', 'mon,fri'])
        self.assertEqual(out.getvalue().strip(), 'mon,fri')


# Ruling (Krish, 2026-12-04): sliders replace the bans; the reader is business leaders broadly, and one curation mix of
# bucket shares, set by him and versioned, steers every stage. The re-gather reads the gate's 'mix' lines too, so the one
# more turn asks for options in the buckets the week holds too few of. The lines below are invented in the gate's shape.
MIX_GATE = GATE + """  mix: Economics & macro (economics) has 0 of the week's 12 hero options and the curation mix version 3 wants 2, short by 2 (more than 1 away); add options in Economics & macro
  mix: Capabilities, models & tools (capabilities) has 5 of the week's 12 hero options and the curation mix version 3 wants 1, over by 4 (more than 1 away); swap one for a bucket that is short [mon-1, mon-2]
  mix: Practical advice & tips (practical) has 0 of the week's 12 hero options and the curation mix version 3 wants 2, short by 2 (more than 1 away); add options in Practical advice & tips
"""


class ShortBuckets(unittest.TestCase):
    def test_reads_every_short_bucket_in_the_mix_order_and_never_an_over_one(self):
        self.assertEqual(regather.short_buckets(MIX_GATE), {'economics': 2, 'practical': 2})

    def test_a_gate_with_no_mix_line_asks_for_no_bucket(self):
        self.assertEqual(regather.short_buckets(GATE), {})
        self.assertEqual(regather.short_buckets(''), {})

    def test_the_days_read_is_unchanged_by_mix_lines(self):
        self.assertEqual(regather.short_days(MIX_GATE), ['mon', 'wed', 'fri'])

    def test_the_cli_prints_the_buckets(self):
        import contextlib, io, tempfile
        with tempfile.NamedTemporaryFile('w', suffix='.txt', delete=False) as f:
            f.write(MIX_GATE)
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            regather.main(['buckets', f.name])
        self.assertEqual(out.getvalue().strip(), 'economics=2,practical=2')


if __name__ == '__main__':
    unittest.main()
