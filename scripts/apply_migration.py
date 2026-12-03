"""Apply one reviewed migration file to the main database, by hand, and read it back.

Run only by .github/workflows/apply-migration.yml (workflow_dispatch), on main, with the repository's Supabase
management key and project ref (SUPABASE_ACCESS_TOKEN, SUPABASE_PROJECT_REF), the same two secrets
standards-checkin.yml uses. Never a blanket `db push`: one named file a run.

It refuses a name that is not one file directly under supabase/migrations, and a version the migration ledger already
holds. With a ledger it applies the file and records its version in one transaction. Without one it looks at the
tables the file creates: when they all exist already it applies nothing and says so; otherwise it applies the file
alone. Then it reads back each created table's columns, and lists the other migration files the ledger does not hold,
as information only.

The repository is public, so it prints names and counts only: never a row, never the project.

  python3 scripts/apply_migration.py --check 20261231090000_material_text_chunks.sql   what it would do, nothing applied
  python3 scripts/apply_migration.py --apply 20261231090000_material_text_chunks.sql
  python3 scripts/apply_migration.py --self-test
"""
import argparse
import json
import os
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MIGRATIONS = ROOT / 'supabase' / 'migrations'
NAME = re.compile(r'^(\d{14})_([a-z0-9_]+)\.sql$')
CREATES = re.compile(r'create\s+table\s+(?:if\s+not\s+exists\s+)?(?:"?(\w+)"?\.)?"?(\w+)"?', re.I)


def parse_name(name: str):
    """(version, slug) for a migration file name, or None. Pure."""
    m = NAME.match(name or '')
    return (m.group(1), m.group(2)) if m else None


def migration_path(name: str) -> Path:
    """The file's path, or SystemExit when the name is not one migration file under supabase/migrations."""
    if not parse_name(name) or '/' in name or '\\' in name:
        raise SystemExit(f'apply_migration: refused, "{name}" is not a migration file name (YYYYMMDDHHMMSS_slug.sql)')
    path = MIGRATIONS / name
    if not path.is_file():
        raise SystemExit(f'apply_migration: refused, supabase/migrations/{name} does not exist on this checkout')
    return path


def created_tables(sql: str):
    """Every (schema, table) the file creates, schema public when unnamed, in order, once each. Pure."""
    out = []
    for m in CREATES.finditer(re.sub(r'--[^\n]*', '', sql)):
        t = ((m.group(1) or 'public').lower(), m.group(2).lower())
        if t not in out:
            out.append(t)
    return out


def quote(text: str) -> str:
    return "'" + text.replace("'", "''") + "'"


def apply_sql(sql: str, version: str, slug: str, ledger: bool) -> str:
    """The one statement sent: the file, and with a ledger its version, in one transaction. Pure."""
    record = (f"\ninsert into supabase_migrations.schema_migrations(version, name) values ({quote(version)}, {quote(slug)});"
              if ledger else '')
    return f'begin;\n{sql.rstrip().rstrip(";")};{record}\ncommit;'


def sql_api(query):
    token = os.environ.get('SUPABASE_ACCESS_TOKEN')
    project = os.environ.get('SUPABASE_PROJECT_REF')
    if not token or not project:
        raise SystemExit('apply_migration: needs SUPABASE_ACCESS_TOKEN and SUPABASE_PROJECT_REF in the environment')
    req = urllib.request.Request(f'https://api.supabase.com/v1/projects/{project}/database/query',
                                 data=json.dumps({'query': query}).encode('utf-8'), method='POST',
                                 headers={'Authorization': f'Bearer {token}', 'Content-Type': 'application/json'})
    try:
        with urllib.request.urlopen(req, timeout=180) as r:
            return json.loads(r.read().decode('utf-8') or '[]')
    except urllib.error.HTTPError as e:
        # The database's own message names the failing statement; it carries no key and no row.
        body = e.read().decode('utf-8', 'replace')[:600]
        raise SystemExit(f'apply_migration: the database refused the query ({e.code}): {body}')


def ledger_versions():
    """The ledger's versions, or None when this database keeps no ledger."""
    has = sql_api("select to_regclass('supabase_migrations.schema_migrations') is not null as has")
    if not has or not has[0].get('has'):
        return None
    return {r['version'] for r in sql_api('select version from supabase_migrations.schema_migrations')}


def tables_present(tables):
    if not tables:
        return []
    names = ' or '.join(f'(table_schema = {quote(s)} and table_name = {quote(t)})' for s, t in tables)
    rows = sql_api(f'select distinct table_schema, table_name from information_schema.tables where {names}')
    return [(r['table_schema'], r['table_name']) for r in rows]


def columns(schema, table):
    rows = sql_api('select column_name, data_type from information_schema.columns '
                   f'where table_schema = {quote(schema)} and table_name = {quote(table)} order by ordinal_position')
    return [f"{r['column_name']} {r['data_type']}" for r in rows]


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('name', nargs='?')
    mode = ap.add_mutually_exclusive_group(required=True)
    mode.add_argument('--check', action='store_true')
    mode.add_argument('--apply', action='store_true')
    mode.add_argument('--self-test', action='store_true')
    a = ap.parse_args(argv)
    if a.self_test:
        return self_test()
    path = migration_path(a.name)
    version, slug = parse_name(a.name)
    sql = path.read_text(encoding='utf-8')
    tables = created_tables(sql)

    ledger = ledger_versions()
    print(f'migration {a.name}: creates {len(tables)} table(s): ' + (', '.join(f'{s}.{t}' for s, t in tables) or 'none'))
    print('ledger: ' + ('none on this database' if ledger is None else f'{len(ledger)} versions recorded'))
    if ledger is not None and version in ledger:
        raise SystemExit(f'apply_migration: refused, version {version} is already in the ledger')
    present = tables_present(tables)
    if ledger is None and tables and len(present) == len(tables):
        print('applied: nothing; with no ledger, every table this file creates already exists')
        to_apply = False
    else:
        to_apply = True

    if to_apply and a.apply:
        sql_api(apply_sql(sql, version, slug, ledger is not None))
        print('applied: yes' + (f', version {version} recorded in the ledger' if ledger is not None else ', no ledger to record in'))
    elif to_apply:
        print('applied: no (--check)')

    for s, t in tables:
        cols = columns(s, t)
        print(f'readback {s}.{t}: ' + (', '.join(cols) if cols else 'MISSING'))
    if ledger is not None:
        after = ledger_versions() or set()
        if a.apply and to_apply and version not in after:
            raise SystemExit(f'apply_migration: version {version} is not in the ledger after applying')
        missing = sorted(p.name for p in MIGRATIONS.glob('*.sql') if parse_name(p.name) and parse_name(p.name)[0] not in after)
        print(f'other files the ledger does not hold: {len(missing)}' + (''.join(f'\n  {m}' for m in missing[:40]) if missing else ''))
    if a.apply and to_apply and any(not columns(s, t) for s, t in tables):
        raise SystemExit('apply_migration: a table the file creates is missing after applying')
    return 0


def self_test():
    assert parse_name('20261231090000_material_text_chunks.sql') == ('20261231090000', 'material_text_chunks')
    for bad in ('../x.sql', '2026_x.sql', '20261231090000_x.txt', '', 'sub/20261231090000_x.sql'):
        assert parse_name(bad) is None or '/' in bad, bad
    try:
        migration_path('../../etc/passwd')
        raise AssertionError('a path outside supabase/migrations was accepted')
    except SystemExit:
        pass
    sql = ('-- create table public.not_this (x int);\ncreate extension if not exists vector;\n'
           'create table if not exists public.material_text_chunks (sha256 text);\ncreate table private.other(x int);')
    assert created_tables(sql) == [('public', 'material_text_chunks'), ('private', 'other')], created_tables(sql)
    one = apply_sql('select 1;\n', '20261231090000', 'material_text_chunks', True)
    assert one.startswith('begin;') and one.endswith('commit;') and "values ('20261231090000', 'material_text_chunks')" in one, one
    assert 'schema_migrations' not in apply_sql('select 1;', '1', 'x', False)
    print('apply_migration: self-test passed')
    return 0


if __name__ == '__main__':
    sys.exit(main())
