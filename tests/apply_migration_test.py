"""scripts/apply_migration.py: the one-file migration route, offline. The database is a fake that answers the
script's own queries, so the refusals, the transaction and the readback are checked without a key."""
import io
import sys
import unittest
from contextlib import redirect_stdout
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import apply_migration as am  # noqa: E402

NAME = '20261231090000_material_text_chunks.sql'


class FakeDb:
    def __init__(self, ledger, tables=()):
        self.ledger, self.tables, self.sent = ledger, set(tables), []

    def __call__(self, q):
        self.sent.append(q)
        if 'to_regclass' in q:
            return [{'has': self.ledger is not None}]
        if q.startswith('select version from'):
            return [{'version': v} for v in sorted(self.ledger)]
        if q.startswith('select distinct table_schema'):
            return [{'table_schema': 'public', 'table_name': t} for t in sorted(self.tables)]
        if q.startswith('select column_name'):
            return [{'column_name': 'sha256', 'data_type': 'text'}] if 'material_text_chunks' in self.tables else []
        if q.startswith('begin;'):
            self.tables.add('material_text_chunks')
            if self.ledger is not None:
                self.ledger.add('20261231090000')
            return []
        raise AssertionError(q[:80])


def run(db, *argv):
    am.sql_api = db
    out = io.StringIO()
    with redirect_stdout(out):
        am.main(list(argv))
    return out.getvalue()


class ApplyMigration(unittest.TestCase):
    def test_pure_rules(self):
        self.assertEqual(am.self_test(), 0)

    def test_applies_once_in_one_transaction_and_records_the_version(self):
        db = FakeDb(ledger={'20261230090000'})
        out = run(db, '--apply', NAME)
        sent = [q for q in db.sent if q.startswith('begin;')]
        self.assertEqual(len(sent), 1)
        self.assertIn('create table if not exists public.material_text_chunks', sent[0])
        self.assertIn("values ('20261231090000', 'material_text_chunks')", sent[0])
        self.assertIn('readback public.material_text_chunks: sha256 text', out)
        with self.assertRaises(SystemExit):
            run(db, '--apply', NAME)

    def test_check_applies_nothing(self):
        db = FakeDb(ledger=set())
        out = run(db, '--check', NAME)
        self.assertFalse(any(q.startswith('begin;') for q in db.sent))
        self.assertIn('applied: no (--check)', out)

    def test_without_a_ledger_existing_tables_are_left_alone(self):
        db = FakeDb(ledger=None, tables={'material_text_chunks'})
        out = run(db, '--apply', NAME)
        self.assertFalse(any(q.startswith('begin;') for q in db.sent))
        self.assertIn('applied: nothing', out)

    def test_refuses_a_name_outside_the_migrations(self):
        for bad in ('../package.json', 'x.sql', '20991231000000_missing.sql'):
            with self.assertRaises(SystemExit):
                run(FakeDb(ledger=set()), '--apply', bad)


if __name__ == '__main__':
    unittest.main()
