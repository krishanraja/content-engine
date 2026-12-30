#!/usr/bin/env python3
"""Fold the open taste proposals that ask Krish the same question into one (Ruling, Krish, 2026-12-30: one sitting of
the distinct open questions replaces the waiting taste proposals; nothing is asked twice).

    python3 scripts/fold_duplicate_proposals.py              # dry run: read the open proposals, print counts, write nothing
    python3 scripts/fold_duplicate_proposals.py --apply      # mark the older copies superseded
    python3 scripts/fold_duplicate_proposals.py --self-test  # the pure parts, on invented rows

On 30 Dec 2026, 251 taste proposals waited on his answer and about 45 were distinct: the standards check-in had filed
the same group under a new dated key on up to 17 days (scripts/standards_checkin.py, which now files a group once).

Two open proposals are the same question when they have the same source and the same venture and either the same
group key (a floor group's own key; other sources' keys name a kind of proposal, never one question) or the same title
once the date and the punctuation are taken out. A floor group's title is the group's; any other proposal's title is
its statement. Of each question the newest proposal is kept, untouched. Each older one becomes `superseded`, with
`decided_at` set to the time of the fold and a `decision_note` that names the proposal that replaced it. `decided_by`
stays empty: folding is the engine's housekeeping, never his decision, and nothing here approves, rejects or rewords
anything. A proposal he has already answered is never read and never written.

The database used to require his name on every proposal that is not open. --apply first reads that rule and writes
nothing until supabase/migrations/20270102090100_superseded_without_his_name.sql is applied; it never puts his name
on a fold to get past it.

This repository and its logs are public, so it prints counts only: never a title, a statement or his words. Database
access is the Supabase management API (SUPABASE_ACCESS_TOKEN, SUPABASE_PROJECT_REF), as scripts/floor_group.py.
"""
import argparse
import datetime as dt
import re
import sys
import urllib.error
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import floor_group  # noqa: E402

MIGRATION = 'supabase/migrations/20270102090100_superseded_without_his_name.sql'
# The sources whose scope.key names one question. A taste_ledger or rejections key names a kind (measured 30 Dec: 18
# open taste_ledger proposals shared 9 keys and made 17 different statements), so those match on the statement alone.
GROUP_KEY_SOURCES = ('rejections_group',)
NOTE_MAX = 600


# ---------------------------------------------------------------- pure parts

def normal(text):
    """A title with its dates, punctuation and letter case taken out, so the same group filed on two days reads the
    same: "Covers (evolution, week of 2026-12-06)" and "Covers (evolution, week of 2026-12-13)"."""
    text = re.sub(r'\d{4}-\d{2}-\d{2}', ' ', str(text or '').lower())
    return re.sub(r'[^a-z0-9]+', ' ', text).strip()


def title(row):
    """The words that name the question: the floor group's title, else the proposal's statement."""
    if row.get('group_title'):
        return row['group_title']
    statement = str(row.get('assertion') or '')
    if row.get('source') == 'rejections_group':
        return statement.split('. Never beneath:')[0]
    return statement


def names(row):
    """Every name the row's question goes by. Two rows that share one are the same question."""
    where = (str(row.get('source') or ''), str(row.get('venture') or ''))
    out = []
    if row.get('source') in GROUP_KEY_SOURCES and row.get('key'):
        out.append(('key',) + where + (str(row['key']),))
    words = normal(title(row))
    if words:
        out.append(('title',) + where + (words,))
    return out


def fold(rows):
    """The plan, from the open taste proposals: one entry per question asked more than once,
    {'keep': the newest row, 'older': the rest}, in a fixed order. A row that is not an open taste proposal is left
    out, whatever the caller passed."""
    rows = [r for r in rows if r.get('status', 'proposed') == 'proposed' and r.get('proposal_class', 'taste') == 'taste']
    parent = {r['id']: r['id'] for r in rows}

    def root(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    first = {}
    for r in rows:
        for name in names(r):
            if name in first:
                parent[root(r['id'])] = root(first[name])
            else:
                first[name] = r['id']
    questions = {}
    for r in rows:
        questions.setdefault(root(r['id']), []).append(r)
    plan = []
    for same in questions.values():
        if len(same) < 2:
            continue
        same.sort(key=lambda r: (str(r.get('created_at') or ''), str(r['id'])))
        plan.append({'keep': same[-1], 'older': same[:-1]})
    plan.sort(key=lambda p: str(p['keep']['id']))
    return plan


def note(kept, today):
    """What an older copy says once folded: which proposal replaced it, and that this was not his decision."""
    filed = str(kept.get('created_at') or '')[:10]
    text = (f'Folded on {today}: the same question is open as proposal {kept["id"]}'
            + (f', filed {filed}' if filed else '') + '. The engine folded this copy; it is not a decision by Krish.')
    return text[:NOTE_MAX]


def update_sql(plan, today):
    """One statement for the whole fold, so it is written whole or not at all. It touches only a taste proposal that
    is still open at the moment of the write, and it never sets decided_by."""
    rows = [{'id': str(r['id']), 'note': note(p['keep'], today)} for p in plan for r in p['older']]
    return f"""
with folded as (select (j->>'id')::uuid as id, j->>'note' as note from jsonb_array_elements({floor_group.literal(rows)}) j)
update public.mindmake_studio_learning_proposals p
   set status = 'superseded', decided_at = now(), decision_note = folded.note
  from folded
 where p.id = folded.id and p.status = 'proposed' and p.proposal_class = 'taste' and p.decided_by is null
returning p.id;"""


def accepts_a_fold(definition):
    """Whether the database's rule for who decided a proposal lets one be superseded with no name on it. Pure: reads
    the constraint's own text. No constraint at all also accepts it."""
    text = re.sub(r'\s+', ' ', str(definition or '').lower())
    if not text:
        return True
    # The old rule never names 'superseded'; the new one names it and, after it, lets decided_by be empty.
    return bool(re.search(r"'superseded'.*decided_by is null", text))


def counts(rows, plan):
    """What the run prints: per source, how many are open, how many questions they are, and how many would fold."""
    open_by = Counter(str(r.get('source') or 'no source') for r in rows)
    folded_by = Counter(str(r.get('source') or 'no source') for p in plan for r in p['older'])
    return {s: {'open': open_by[s], 'questions': open_by[s] - folded_by[s], 'older_copies': folded_by[s]}
            for s in sorted(open_by)}


# ---------------------------------------------------------------- the database

def sql(query):
    """The management API, with the reply to a refused write kept off the public log: Postgres names the failing row
    in it, and that row holds his words."""
    try:
        return floor_group.sql_api(query)
    except urllib.error.HTTPError as e:
        raise SystemExit(f'fold_duplicate_proposals: the database refused the request (HTTP {e.code}); nothing was written')


def read_open():
    return sql("""select p.id, p.status, p.proposal_class, p.scope->>'source' as source, p.scope->>'venture' as venture,
        p.scope->>'key' as key, p.assertion, p.created_at, g.title as group_title
        from public.mindmake_studio_learning_proposals p
        left join public.taste_floor_groups g on g.proposal_id = p.id
        where p.status = 'proposed' and p.proposal_class = 'taste'""")


def read_rule():
    rows = sql("""select pg_get_constraintdef(oid) as def from pg_constraint
        where conrelid = 'public.mindmake_studio_learning_proposals'::regclass
        and conname = 'mindmake_studio_learning_decision_owner'""")
    return rows[0]['def'] if rows else ''


# ---------------------------------------------------------------- the run

def run(apply, today):
    rows = read_open()
    plan = fold(rows)
    older = sum(len(p['older']) for p in plan)
    ready = accepts_a_fold(read_rule())
    print(f'open taste proposals: {len(rows)}; distinct questions: {len(rows) - older}; older copies to fold: {older}')
    for source, c in counts(rows, plan).items():
        print(f'  {source}: {c["open"]} open, {c["questions"]} questions, {c["older_copies"]} older copies')
    if not ready:
        print(f'the database still requires his name on a superseded proposal: apply {MIGRATION} before --apply')
    if not apply:
        print('dry run: nothing written')
        return 0
    if not ready:
        print('nothing written')
        return 1
    if not plan:
        print('nothing to fold')
        return 0
    done = sql(update_sql(plan, today))
    print(f'folded: {len(done)} of {older} (a proposal he answered in the meantime is left as he decided it)')
    print(f'open taste proposals now: {len(read_open())}')
    return 0


def self_test():
    def row(i, source, title_or_statement, at, key=None, venture='publication', group=False):
        return {'id': f'00000000-0000-0000-0000-{i:012d}', 'status': 'proposed', 'proposal_class': 'taste', 'source': source,
                'venture': venture, 'key': key, 'created_at': at,
                'group_title': title_or_statement if group else None,
                'assertion': f'{title_or_statement}. Never beneath: invented words.' if group else title_or_statement}
    rows = [row(1, 'rejections_group', 'Covers (evolution, week of 2026-12-06)', '2026-12-06', 'covers_e261206', group=True),
            row(2, 'rejections_group', 'Covers (evolution, week of 2026-12-13)', '2026-12-13', 'covers_e261213', group=True),
            row(3, 'rejections_group', 'Pace (evolution, week of 2026-12-13)', '2026-12-13', 'pace_e261213', group=True),
            row(4, 'taste_ledger', 'An invented statement about tone.', '2026-12-01', 'taste'),
            row(5, 'taste_ledger', 'An invented statement about tone', '2026-12-08', 'taste'),
            row(6, 'taste_ledger', 'Another invented statement.', '2026-12-08', 'taste'),
            row(7, 'taste_ledger', 'An invented statement about tone.', '2026-12-09', 'taste', venture='mindmake')]
    plan = fold(rows)
    ok = [(p['keep']['id'][-1], [r['id'][-1] for r in p['older']]) for p in plan] == [('2', ['1']), ('5', ['4'])]
    text = update_sql(plan, '2026-12-30')
    ok = ok and 'decided_by =' not in text and "set status = 'superseded'" in text and "p.status = 'proposed'" in text
    ok = ok and 'not a decision by Krish' in note(plan[0]['keep'], '2026-12-30') and len(note(plan[0]['keep'], '2026-12-30')) <= NOTE_MAX
    ok = ok and fold([dict(rows[0], status='approved'), rows[1]]) == []
    old_rule = ("CHECK ((((status = 'proposed'::text) AND (decided_at IS NULL) AND (decided_by IS NULL)) OR "
                "((status <> 'proposed'::text) AND (decided_at IS NOT NULL) AND (decided_by = 'Krish'::text))))")
    new_rule = ("CHECK ((((status = 'proposed'::text) AND (decided_at IS NULL) AND (decided_by IS NULL)) OR "
                "((status = 'superseded'::text) AND (decided_at IS NOT NULL) AND ((decided_by IS NULL) OR (decided_by = 'Krish'::text))) OR "
                "((status = ANY (ARRAY['approved'::text, 'corrected'::text, 'rejected'::text])) AND (decided_at IS NOT NULL) AND (decided_by = 'Krish'::text))))")
    ok = ok and not accepts_a_fold(old_rule) and accepts_a_fold(new_rule)
    print('fold_duplicate_proposals self-test: ' + ('ok' if ok else 'FAILED'))
    return 0 if ok else 1


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    ap.add_argument('--apply', action='store_true', help='mark the older copies superseded (the default writes nothing)')
    ap.add_argument('--today', default=dt.datetime.now(dt.timezone.utc).date().isoformat(), help=argparse.SUPPRESS)
    ap.add_argument('--self-test', action='store_true')
    a = ap.parse_args(argv)
    if a.self_test:
        return self_test()
    return run(a.apply, a.today)


if __name__ == '__main__':
    sys.exit(main())
