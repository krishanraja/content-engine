#!/usr/bin/env python3
"""The weekly standards check-in: the week's data for the one pinned claude.ai artifact Krish answers (Ruling, Krish,
2026-11-15: the weekly standards check-in is one pinned claude.ai artifact refreshed weekly, an exception to "No Claude
artifact, ever"). docs/STANDARDS-CHECKIN.md says how the page, this builder and his answers fit together.

    python3 scripts/standards_checkin.py                 # dry run: read the live floor, print counts only, write nothing
    python3 scripts/standards_checkin.py --apply         # apply his answers, seed the week's groups, store the payload
    python3 scripts/standards_checkin.py --self-test     # the pure parts, on synthetic rows

Code only, deterministic, no model. Each run, in order:

1. His answers. Every standards_checkin_decisions row not yet applied goes through the one decision write the 23
   groups went through on 15 Nov (apps/control-plane/api/_learningDecision.ts: status changes only while 'proposed',
   decided_by 'Krish', decision_note only for a correction). 'amend' on a decided group adds a
   taste_floor_group_amendments row (supabase/migrations/20261204090000_floor_group_amendments.sql), never an overwrite.
2. New floor standards. Every standard on config/rejection-floor.json that config/floor-groups.json does not place is
   proposed into a group: beside the decided group whose members share its theme most (at least two), as that group's
   evolution (a new key, "<parent>_e<yymmdd>", titled as adding to it, so the 4 Nov decision is never rewritten); else
   into a new group by theme. --apply seeds those groups as proposals (scripts/floor_group.py's seed, the week's
   batch) and writes config/floor-groups.json for the workflow's pull request.
   A question is filed once (Ruling, Krish, 2026-12-30): while a proposal for the same group still waits on his
   answer (the same parent, or the same new theme, whatever day it was filed), the run files nothing and changes
   nothing he has seen. The new standards join that group in config/floor-groups.json as its `draft`, with its newer
   words when the parent's words changed, and the week's payload shows the draft. Once he decides the group, the
   standards its draft added, which he was never asked about, are proposed as its next evolution.
3. Evolutions. His amendments, and standards that supersede an older version, since the last check-in.
4. Why. For every item: his quotes (taste_rejection_quotes: text, said_at, said_where), the piece and item they were
   about (taste_rejections), and up to two stills (taste_rejection_media) as JPEGs of 60 KB or less.

This repository and its Actions logs are public, so it prints counts and keys only, never his words or a still; the
payload goes only to the database (standards_checkins). Database access is the Supabase management API, as
scripts/floor_group.py --seed (SUPABASE_ACCESS_TOKEN, SUPABASE_PROJECT_REF), never a key in this file.
"""
import argparse
import base64
import datetime as dt
import io
import json
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import floor_group  # noqa: E402

VENTURE = 'publication'
MAX_STILLS = 2
STILL_BYTES = 60 * 1024
MAX_QUOTES = 5
TOTAL_STILL_BYTES = 400 * 1024  # all stills in one payload; the management API refuses a request body that is too large
DECIDED = ('approved', 'corrected')
CHOICE_STATUS = {'approve': 'approved', 'corrected': 'corrected', 'reject': 'rejected'}
ITEM = re.compile(r'^(group|evolution|standard):([A-Za-z0-9_]{1,80})$')


# ---------------------------------------------------------------- pure parts

def sid(fingerprint):
    return 's' + str(fingerprint)[:10]


def placed(groups):
    out = {}
    for g in groups.get('groups') or []:
        for m in g.get('members') or []:
            out[m] = g['key']
    for m in (groups.get('operating') or {}).get('members') or []:
        out[m] = 'operating'
    return out


def plain(text):
    """Text for a proposed group with no long dash in it, so floor_group.check never refuses the week over one
    (26 Nov: a new group's check, copied from its first standard, carried an em dash and the check-in stopped with
    "its check has a long dash", so the floor pull request stayed red). A range of numbers takes "to"; any other long
    dash becomes a comma."""
    text = re.sub(r'(?<=\d)\s*[\u2013\u2014]\s*(?=\d)', ' to ', str(text or ''))
    text = re.sub(r'\s*[\u2013\u2014]+\s*', ', ', text)
    return re.sub(r',\s*([,.;:!?])', r'\1', text).strip(' ,')


def decided_words(group, db_group):
    """The words he decided for a group: his latest amendment, else his correction, else the group's own words."""
    if db_group:
        if db_group.get('amendment'):
            return db_group['amendment']
        if db_group.get('status') == 'corrected' and db_group.get('decision_note'):
            return db_group['decision_note']
    return group.get('never_beneath')


def ruled_words(key, rulings=None):
    """The ruled statement for a group in a ruled lineage (config/floor-rulings.json "retired" groups: bold_predictions,
    predictions_committed and their weekly evolutions), else None. His 24 Nov amendment in the database quotes his words
    after the statement; the ruling keeps the statement alone, and tests/floor_rulings_test.py holds every group in the
    lineage to it (26 Nov: the check-in's bold_predictions_e261126 copied the amendment and that test went red)."""
    import floor_rulings
    group = ((floor_rulings.load_rulings() if rulings is None else rulings).get('retired') or {}).get('groups') or {}
    if group.get('statement') and floor_rulings.in_lineage(key, group.get('lineage') or []):
        return group['statement']
    return None


def prune(floor, groups):
    """Take out of the grouping every standard the floor no longer holds, in place, and return them as
    {id: where}. The Rejections engine retires a standard when a newer one supersedes it: on 18 Nov the floor dropped
    61 operating holds, the grouping still named them, and the check-in stopped with "not a standard on the floor".
    A retired standard's successor is on the floor as a new id, so it is grouped as new below; a group is never
    emptied silently (the check still refuses a group with no members)."""
    ids = set(floor.get('standards') or {})
    retired = {}
    for g in groups.get('groups') or []:
        gone = [m for m in g.get('members') or [] if m not in ids]
        for m in gone:
            retired[m] = g.get('key', '')
        g['members'] = [m for m in g.get('members') or [] if m in ids]
    op = groups.get('operating') or {}
    gone = [m for m in op.get('members') or [] if m not in ids]
    for m in gone:
        retired[m] = 'operating'
    if op:
        op['members'] = [m for m in op.get('members') or [] if m in ids]
    # A group every member of which the floor retired holds nothing left to decide. It leaves the grouping and is listed,
    # by key and title, in retired_groups, never dropped silently (19 Nov: bold_predictions_e261118 was emptied by the new
    # floor and the check-in stopped with "no members", so every pull request stayed red on check:floor-groups). Its
    # standards' successors are new ids on the floor and are proposed below like any new standard.
    drop_empty(groups, 'every member was retired by a newer floor')
    return dict(sorted(retired.items()))


def question(key):
    """Which question a dated group key asks, whatever day it was filed: ('evolution', parent key) for
    "<parent>_e<yymmdd>", ('new', theme) for "new_<theme>_<yymmdd>", and None for a group named by hand."""
    m = re.match(r'^(.+)_e\d{6}$', str(key or ''))
    if m:
        return ('evolution', m.group(1))
    m = re.match(r'^new_(.+)_\d{6}$', str(key or ''))
    if m:
        return ('new', m.group(1))
    return None


def open_question(key, db_groups):
    """The key of the group still waiting on his answer that asks the same question as `key`, the newest when there
    are several, or None. On 30 Dec 2026, 228 proposals waited and they were 25 questions: every run filed its day's
    new standards under a new dated key, so the same group was put to him on up to 17 days."""
    q = question(key)
    if q is None:
        return None
    same = [k for k, row in db_groups.items() if (row or {}).get('status') == 'proposed' and question(k) == q]
    return max(same, key=lambda k: (str(db_groups[k].get('filed_at') or ''), k)) if same else None


def drop_empty(groups, why):
    """Take every group with no members out of the grouping, listed by key and title in retired_groups."""
    emptied = [g for g in groups.get('groups') or [] if not g.get('members')]
    if emptied:
        groups['groups'] = [g for g in groups.get('groups') or [] if g.get('members')]
        kept = groups.setdefault('retired_groups', [])
        known = {r.get('key') for r in kept}
        kept += [{'key': g.get('key'), 'title': g.get('title'), 'why': why} for g in emptied if g.get('key') not in known]
    return [g.get('key') for g in emptied]


def release(groups, db_groups):
    """Standards that go back to being ungrouped, in place, so propose() places them again. Returns
    {'folded_groups': n, 'draft_members': n}.

    A group whose proposal was folded into a newer one (status superseded, scripts/fold_duplicate_proposals.py) holds
    a question nobody will answer. It leaves the grouping, listed in retired_groups, and its standards are proposed
    again, which puts them on the draft of the question that is still open.

    A group he has decided keeps the standards its proposal carried. The ones its draft added after it was filed
    were never put to him, so they leave it and are proposed as its next evolution."""
    folded = [g for g in groups.get('groups') or [] if (db_groups.get(g.get('key')) or {}).get('status') == 'superseded']
    if folded:
        gone = {g['key'] for g in folded}
        groups['groups'] = [g for g in groups['groups'] if g.get('key') not in gone]
        kept = groups.setdefault('retired_groups', [])
        known = {r.get('key') for r in kept}
        kept += [{'key': g['key'], 'title': g.get('title'), 'why': 'its question was folded into a newer one'}
                 for g in folded if g['key'] not in known]
    freed = 0
    for g in groups.get('groups') or []:
        status = (db_groups.get(g.get('key')) or {}).get('status')
        if g.get('draft') and status in DECIDED + ('rejected',):
            added = set(g['draft'].get('added') or [])
            freed += len([m for m in g.get('members') or [] if m in added])
            g['members'] = [m for m in g.get('members') or [] if m not in added]
            del g['draft']
    drop_empty(groups, 'every standard left on it was added after he was asked')
    return {'folded_groups': len(folded), 'draft_members': freed}


def settle(new_groups, groups, db_groups, floor, week_of):
    """Sort the groups propose() made into the ones that are new questions and the ones that only add to a question
    already open. Returns (to_file, joined): to_file are filed as proposals; joined maps each open group's key to the
    standards this run added to its draft. For a joined group nothing he has seen changes: its proposal and its
    database row stay as filed, and config/floor-groups.json records the newer draft (`draft.added`, `draft.as_of`).

    An open group the file does not hold (its grouping pull request has not merged, or the run started from the floor
    branch) is written back from the database row, so the same standards are never filed under a second key."""
    to_file, joined = [], {}
    ids = set(floor.get('standards') or {})
    by_key = {g['key']: g for g in groups.get('groups') or []}
    for e in new_groups:
        # A standard that shares its theme most with a group he has not answered yet is that group's, not a new
        # group "near" it: 87 of the 228 open proposals on 30 Dec were such "New: <theme>" groups, 12 themes in all.
        near = e.get('near') if (db_groups.get(e.get('near')) or {}).get('status') == 'proposed' else None
        target = near or open_question(e['key'], db_groups)
        if target is None:
            to_file.append(e)
            continue
        row = db_groups[target]
        filed = {sid(fp) for fp in row.get('member_fingerprints') or []}
        entry = by_key.get(target)
        if entry is None:
            where = placed(groups)
            entry = {'key': target, 'title': plain(row.get('title') or e['title']),
                     'never_beneath': plain(row.get('never_beneath') or e['never_beneath']),
                     'check': plain(row.get('check_text') or e['check']),
                     'members': sorted(m for m in filed if m in ids and m not in where)}
            if e.get('evolves'):
                entry['evolves'] = e['evolves']
            groups.setdefault('groups', []).append(entry)
            by_key[target] = entry
        prior = list((entry.get('draft') or {}).get('added') or [])
        fresh = [m for m in e['members'] if m not in entry['members']]
        added = prior + [m for m in fresh if m not in filed and m not in prior]
        entry['members'] = entry['members'] + fresh
        if added != prior:
            entry['draft'] = dict(entry.get('draft') or {}, added=added, as_of=week_of)
            joined[target] = [m for m in added if m not in prior]
    return to_file, joined


def redraft(groups, db_groups, week_of):
    """Record the newer words on every evolution still waiting on his answer whose parent's words changed since it
    was filed (he amended the parent, or a ruling replaced its statement). The filed words stay where he saw them;
    the newer ones go on the group's `draft`. Returns the keys whose draft changed."""
    by_key = {g['key']: g for g in groups.get('groups') or []}
    changed = []
    for g in groups.get('groups') or []:
        parent = by_key.get(g.get('evolves'))
        row = db_groups.get(g.get('key')) or {}
        if not parent or row.get('status') != 'proposed' or (db_groups.get(parent['key']) or {}).get('status') not in DECIDED:
            continue
        now = {'never_beneath': plain(ruled_words(g['key']) or decided_words(parent, db_groups.get(parent['key']))),
               'check': plain(parent.get('check'))}
        draft = dict(g.get('draft') or {})
        for field, words in now.items():
            if words and words != g.get(field):
                draft[field] = words
            else:
                draft.pop(field, None)
        if {k: v for k, v in draft.items() if k != 'as_of'} != {k: v for k, v in (g.get('draft') or {}).items() if k != 'as_of'}:
            if set(draft) - {'as_of'}:
                g['draft'] = dict(draft, as_of=week_of)
            else:
                g.pop('draft', None)
            changed.append(g['key'])
    return changed


def propose(floor, groups, db_groups, week_of):
    """Every standard the grouping does not place, proposed into a group. Returns (new_groups, evolutions_of):
    new_groups are floor-groups.json entries (an evolution carries 'evolves'); evolutions_of maps a new key to its
    parent's key. Deterministic: sorted by standard id, ties broken by group key."""
    standards = floor.get('standards') or {}
    where = placed(groups)
    # A retired standard (config/floor-rulings.json "retired": the 2026-11-24 no-prediction ruling) is never proposed.
    gone = floor_group.retired_ids(floor)
    loose = sorted(ref for ref in standards if ref not in where and ref not in gone)
    if not loose:
        return [], {}
    stamp = dt.date.fromisoformat(week_of).strftime('%y%m%d')
    by_key = {g['key']: g for g in groups.get('groups') or []}
    theme_count = {}
    for g in groups.get('groups') or []:
        theme_count[g['key']] = Counter(standards.get(m, {}).get('theme') for m in g.get('members') or [])
    buckets = {}
    for ref in loose:
        theme = standards[ref].get('theme')
        best, best_n = None, 1
        for key in sorted(theme_count):
            n = theme_count[key].get(theme, 0)
            if n > best_n:
                best, best_n = key, n
        decided = best is not None and (db_groups.get(best) or {}).get('status') in DECIDED
        if decided:
            new_key = f'{best}_e{stamp}'[:63]
            buckets.setdefault(new_key, {'parent': best, 'members': []})['members'].append(ref)
        else:
            slug = re.sub(r'[^a-z0-9]+', '_', str(theme or 'other').lower()).strip('_') or 'other'
            new_key = f'new_{slug}_{stamp}'[:63]
            if best is not None:  # a parent he has not decided yet: the members join a new group, said beside it
                buckets.setdefault(new_key, {'parent': None, 'near': best, 'members': []})['members'].append(ref)
            else:
                buckets.setdefault(new_key, {'parent': None, 'members': []})['members'].append(ref)
    new_groups, evolves = [], {}
    for key in sorted(buckets):
        b = buckets[key]
        members = b['members']
        first = standards[members[0]]
        if b['parent']:
            parent = by_key[b['parent']]
            evolves[key] = b['parent']
            entry = {'key': key, 'title': plain(f'{parent["title"]} (evolution, week of {week_of})')[:120],
                     'never_beneath': plain(ruled_words(key) or decided_words(parent, db_groups.get(b['parent']))),
                     'check': plain(parent['check']), 'members': members, 'evolves': b['parent']}
        else:
            theme = str(first.get('theme') or 'other').replace('_', ' ')
            entry = {'key': key, 'title': plain(f'New: {theme} (week of {week_of})')[:120],
                     'never_beneath': plain(first.get('never_beneath')),
                     'check': plain(first.get('check_before_delivery')), 'members': members}
            if b.get('near'):
                entry['near'] = b['near']
        new_groups.append(entry)
    return new_groups, evolves


def apply_choice(decision, group_row):
    """What one of his answers does, as a plan: ('status', status, note), ('amend', words), or ('skip', reason)."""
    m = ITEM.match(str(decision.get('item_key') or ''))
    if not m:
        return ('skip', 'unknown item')
    kind, _ = m.groups()
    choice = decision.get('choice')
    if decision.get('decided_by') != 'Krish':
        return ('skip', 'not decided by Krish')
    if kind == 'standard':
        return ('skip', 'a standard is decided through its group')
    if group_row is None:
        return ('skip', 'no such group')
    if choice == 'amend':
        if group_row.get('status') not in DECIDED:
            return ('skip', 'only a decided group is amended')
        return ('amend', decision['words'])
    if choice not in CHOICE_STATUS:
        return ('skip', 'unknown choice')
    if group_row.get('status') != 'proposed':
        return ('skip', 'already decided')
    note = decision.get('words') if choice == 'corrected' else None
    return ('status', CHOICE_STATUS[choice], note)


def still(b64, max_bytes=STILL_BYTES):
    """A stored still as a JPEG of max_bytes or less, base64; None when it cannot be made that small."""
    from PIL import Image
    try:
        im = Image.open(io.BytesIO(base64.b64decode(b64)))
        im = im.convert('RGB')
    except Exception:  # noqa: BLE001 - a frame that is not an image is left out, never fatal
        return None
    width = min(im.width, 720)
    while width >= 160:
        frame = im.resize((width, max(1, round(im.height * width / im.width))))
        for quality in (80, 68, 56, 44):
            buf = io.BytesIO()
            frame.save(buf, 'JPEG', quality=quality, optimize=True)
            if buf.tell() <= max_bytes:
                return base64.b64encode(buf.getvalue()).decode('ascii')
        width = int(width * 0.75)
    return None


def why(quote_ids, quotes, rejections, media, limit_quotes=MAX_QUOTES, budget=None):
    """His words, the content they were about, and up to two stills, for one item."""
    out, used_stills = [], 0
    for qid in quote_ids:
        q = quotes.get(qid)
        if not q or q.get('attribution') != 'krish_words':
            continue
        about = [r for r in rejections if qid in (r.get('quote_ids') or [])]
        stills = []
        for r in about:
            for sha in r.get('media_sha256') or []:
                if used_stills >= MAX_STILLS or sha not in media:
                    continue
                if budget is not None and budget['left'] <= 0:
                    continue
                jpeg = still(media[sha])
                if jpeg and (budget is None or len(jpeg) <= budget['left']):
                    if budget is not None:
                        budget['left'] -= len(jpeg)
                    stills.append({'sha256': sha, 'mime': 'image/jpeg', 'b64': jpeg})
                    used_stills += 1
        out.append({'quote': q['text'], 'said_at': q.get('said_at'), 'said_where': q.get('said_where'),
                    'content': [{'piece': r.get('piece'), 'item': r.get('item')} for r in about][:3], 'stills': stills})
        if len(out) >= limit_quotes:
            break
    return out


# ---------------------------------------------------------------- the database

def sql(query):
    return floor_group.sql_api(query)


def text_array(values):
    return floor_group.literal(sorted(set(values)))


def read_live(since):
    groups = sql("""select g.key, g.title, g.never_beneath, g.check_text, g.member_fingerprints, p.id as proposal_id,
        p.status, p.decided_at, p.decision_note, p.created_at as filed_at,
        (select a.statement from public.taste_floor_group_amendments a where a.group_key = g.key and a.decided_by = 'Krish'
          order by a.decided_at desc limit 1) as amendment
        from public.taste_floor_groups g left join public.mindmake_studio_learning_proposals p on p.id = g.proposal_id""")
    fresh = sql(f"""select id, fingerprint, statement, theme, quote_ids, supersedes, status, created_at
        from public.taste_floor_standards where venture = '{VENTURE}' and status in ('candidate', 'proposed')
        and created_at > '{since}'::timestamptz""")
    amendments = sql(f"""select group_key, statement, decided_at, source from public.taste_floor_group_amendments
        where created_at > '{since}'::timestamptz order by decided_at""")
    return {r['key']: r for r in groups}, fresh, amendments


def read_why(quote_ids):
    if not quote_ids:
        return {}, [], {}
    ids = floor_group.literal(sorted(set(quote_ids)))
    quotes = sql(f"""select id, text, said_at, said_where, attribution from public.taste_rejection_quotes
        where id::text in (select jsonb_array_elements_text({ids}))""")
    rejections = sql(f"""select id, piece, item, quote_ids, media_sha256 from public.taste_rejections
        where withdrawn_at is null and venture = '{VENTURE}'
        and quote_ids && array(select jsonb_array_elements_text({ids}))::uuid[]""")
    shas = sorted({sha for r in rejections for sha in r.get('media_sha256') or []})
    media = {}
    if shas:
        rows = sql(f"""select distinct on (sha256) sha256, encode(bytes, 'base64') as b64 from public.taste_rejection_media
            where sha256 in (select jsonb_array_elements_text({floor_group.literal(shas)}))
            and mime like 'image/%' order by sha256, created_at""")
        media = {r['sha256']: r['b64'].replace('\n', '') for r in rows}
    return {r['id']: r for r in quotes}, rejections, media


def apply_decisions():
    rows = sql("""select d.id, d.item_key, d.choice, d.words, d.decided_by, c.week_of from public.standards_checkin_decisions d
        join public.standards_checkins c on c.id = d.checkin_id where d.applied_at is null order by d.decided_at""")
    done = Counter()
    for d in rows:
        key = d['item_key'].split(':', 1)[1]
        found = sql(f"""select g.key, p.id as proposal_id, p.status from public.taste_floor_groups g
            join public.mindmake_studio_learning_proposals p on p.id = g.proposal_id
            where g.key = {floor_group.literal([key])}->>0""")
        plan = apply_choice(d, found[0] if found else None)
        if plan[0] == 'status':
            note = 'null' if plan[2] is None else f'{floor_group.literal([plan[2]])}->>0'
            back = sql(f"""update public.mindmake_studio_learning_proposals set status = '{plan[1]}', decided_at = now(),
                decided_by = 'Krish', decision_note = coalesce({note}, decision_note)
                where id = '{found[0]['proposal_id']}' and status = 'proposed' returning status""")
            result = plan[1] if back else 'already decided'
        elif plan[0] == 'amend':
            sql(f"""insert into public.taste_floor_group_amendments (venture, group_key, statement, decided_by, source)
                values ('{VENTURE}', {floor_group.literal([key])}->>0, {floor_group.literal([plan[1]])}->>0, 'Krish',
                'standards check-in {d['week_of']}')""")
            result = 'amended'
        else:
            result = f'skipped: {plan[1]}'
        sql(f"""update public.standards_checkin_decisions set applied_at = now(), applied_result = {floor_group.literal([result])}->>0
            where id = '{d['id']}'""")
        done[result.split(':')[0]] += 1
    return dict(done)


# ---------------------------------------------------------------- the run

def build(week_of, apply):
    floor = floor_group.load(floor_group.FLOOR)
    groups = floor_group.load(floor_group.GROUPS)
    untouched = json.dumps(groups, sort_keys=True)
    retired = prune(floor, groups)
    last = sql('select max(built_at) as at from public.standards_checkins')
    since = (last[0]['at'] if last and last[0].get('at') else
             (dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=7)).isoformat())
    applied = apply_decisions() if apply else {}
    db_groups, fresh, amendments = read_live(since)
    released = release(groups, db_groups)
    proposed, _ = propose(floor, groups, db_groups, week_of)
    # A question is filed once: a group that asks what an open proposal already asks adds to that proposal's draft.
    new_groups, joined = settle(proposed, groups, db_groups, floor, week_of)
    redrafted = redraft(groups, db_groups, week_of)
    # Every group still waiting on his answer is on the page, not only those proposed by this run: a second run the
    # same week (18 Nov) would otherwise store a week with no items over the one he has not answered yet.
    fresh_keys = {g['key'] for g in new_groups}
    pending = [g for g in groups.get('groups') or [] if g.get('key') not in fresh_keys
               and (db_groups.get(g.get('key')) or {}).get('status') == 'proposed']
    in_file = set(floor.get('standards') or {})
    waiting = sorted({sid(r['fingerprint']) for r in fresh} - in_file)
    revised = [r for r in fresh if r.get('supersedes')]

    by_sid = {}
    for r in fresh:
        by_sid[sid(r['fingerprint'])] = r
    # A new group's members may have been written before the last check-in (18 Nov: a second run the same day found
    # every member older than its `since`, and the 13 items carried no quotes). Read their quotes by fingerprint.
    missing = sorted({m for g in new_groups + pending for m in g['members'] if m not in by_sid})
    if missing:
        prefixes = text_array(m[1:] for m in missing)
        for r in sql(f"""select id, fingerprint, statement, theme, quote_ids, supersedes, status, created_at
            from public.taste_floor_standards where venture = '{VENTURE}'
            and left(fingerprint, 10) in (select jsonb_array_elements_text({prefixes})) order by created_at"""):
            by_sid.setdefault(sid(r['fingerprint']), r)
    quote_ids = []
    for g in new_groups + pending:
        for m in g['members']:
            quote_ids += (by_sid.get(m) or {}).get('quote_ids') or []
    for r in revised:
        quote_ids += r.get('quote_ids') or []
    quotes, rejections, media = read_why(quote_ids)

    items = []
    budget = {'left': TOTAL_STILL_BYTES}
    for g in new_groups + pending:
        qids = [q for m in g['members'] for q in (by_sid.get(m) or {}).get('quote_ids') or []]
        items.append({
            'key': f'{"evolution" if g.get("evolves") else "group"}:{g["key"]}',
            'kind': f'evolution of {g["evolves"]}' if g.get('evolves') else 'new group',
            'group': {k: g.get(k) for k in ('key', 'title', 'never_beneath', 'check', 'evolves', 'near', 'draft')},
            'members': [{'id': m, 'never_beneath': floor['standards'][m].get('never_beneath'),
                         'check': floor['standards'][m].get('check_before_delivery'),
                         'theme': floor['standards'][m].get('theme')} for m in g['members']],
            'choices': ['approve', 'corrected', 'reject'],
            'why': why(qids, quotes, rejections, media, budget=budget)})
    for a in amendments:
        items.append({'key': f'group:{a["group_key"]}', 'kind': 'amended', 'group': {'key': a['group_key']},
                      'statement': a['statement'], 'decided_at': a['decided_at'], 'source': a['source'],
                      'choices': ['amend'], 'why': []})
    for r in revised:
        items.append({'key': f'standard:{sid(r["fingerprint"])}', 'kind': 'standard revised',
                      'statement': r['statement'], 'supersedes': r['supersedes'], 'choices': [],
                      'why': why(r.get('quote_ids') or [], quotes, rejections, media, budget=budget)})
    payload = {'week_of': week_of, 'since': since, 'built_by': 'scripts/standards_checkin.py',
               'counts': {'new_groups': sum(1 for g in new_groups if not g.get('evolves')),
                          'evolutions': sum(1 for g in new_groups if g.get('evolves')),
                          'new_standards_grouped': sum(len(g['members']) for g in new_groups),
                          'new_standards_in_database': len(fresh), 'waiting_on_krish': len(pending), 'waiting_for_floor_file': len(waiting),
                          'amendments': len(amendments), 'standards_revised': len(revised),
                          'quotes': sum(len(i['why']) for i in items),
                          'stills': sum(len(w['stills']) for i in items for w in i['why'])},
               'applied': applied, 'items': items}

    payload['counts']['retired_from_grouping'] = len(retired)
    payload['retired'] = retired
    payload['counts'].update({
        'questions_already_open': len(joined), 'standards_added_to_open_drafts': sum(len(v) for v in joined.values()),
        'drafts_reworded': len(redrafted), 'folded_groups_released': released['folded_groups'],
        'draft_standards_released': released['draft_members']})
    if apply:
        groups['groups'] = (groups.get('groups') or []) + new_groups
        if json.dumps(groups, sort_keys=True) != untouched:
            problems = floor_group.check(floor, groups)
            if problems:
                raise SystemExit('standards_checkin: the proposed grouping is not whole: ' + '; '.join(problems[:5]))
            floor_group.GROUPS.write_text(json.dumps(groups, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
        if new_groups:
            rows = sql(f"select fingerprint, quote_ids, how_to_check from public.taste_floor_standards "
                       f"where venture = '{VENTURE}' and status in ('candidate', 'proposed')")
            seeded = []
            for item in floor_group.plan(floor, {'groups': new_groups}, rows):
                if item['key'] not in db_groups:
                    seeded += [r['key'] for r in sql(floor_group.seed_sql(item, batch=f'standards-checkin-{week_of}'))]
            payload['seeded'] = seeded
        sql(f"""insert into public.standards_checkins (week_of, payload) values ('{week_of}', {floor_group.literal(payload)})
            on conflict (week_of) do update set payload = excluded.payload, built_at = now()""")
    return payload


def self_test():
    floor = {'standards': {
        's0000000001': {'theme': 'cover', 'never_beneath': 'A cover stops the scroll.', 'check_before_delivery': 'Look.'},
        's0000000002': {'theme': 'cover', 'never_beneath': 'A cover names who.', 'check_before_delivery': 'Look.'},
        's0000000003': {'theme': 'cover', 'never_beneath': 'A cover looks like a cover.', 'check_before_delivery': 'Side by side.'},
        's0000000004': {'theme': 'pace', 'never_beneath': 'Never slow.', 'check_before_delivery': 'Watch.'}}}
    groups = {'groups': [{'key': 'covers', 'title': 'Covers', 'never_beneath': 'Covers stop the scroll.', 'check': 'Look.',
                          'members': ['s0000000001', 's0000000002']}], 'operating': {'title': 'Ops', 'members': []}}
    db = {'covers': {'status': 'approved', 'amendment': 'His amended words.'}}
    new, evolves = propose(floor, groups, db, '2026-11-22')
    keys = [g['key'] for g in new]
    # A group the floor emptied leaves the grouping, listed in retired_groups, and the rest stays whole.
    g2 = {'groups': [{'key': 'gone_e1', 'title': 'Gone', 'never_beneath': 'x', 'check': 'y', 'members': ['sold']},
                     {'key': 'kept', 'title': 'Kept', 'never_beneath': 'x', 'check': 'y', 'members': ['snew']}], 'operating': {'members': []}}
    prune({'standards': {'snew': {}}}, g2)
    emptied_ok = [g['key'] for g in g2['groups']] == ['kept'] and g2['retired_groups'][0]['key'] == 'gone_e1'
    ok = keys == ['covers_e261122', 'new_pace_261122'] and evolves == {'covers_e261122': 'covers'}
    ok = ok and new[0]['never_beneath'] == 'His amended words.' and new[0]['members'] == ['s0000000003']
    ok = ok and floor_group.check(floor, {'groups': groups['groups'] + new, 'operating': groups['operating']}) == []
    stale = {'groups': [{'key': 'covers', 'members': ['s0000000001', 's00000000ff']}],
             'operating': {'title': 'Ops', 'members': ['s00000000fe', 's0000000004']}}
    ok = ok and prune(floor, stale) == {'s00000000fe': 'operating', 's00000000ff': 'covers'}
    ok = ok and stale['groups'][0]['members'] == ['s0000000001'] and stale['operating']['members'] == ['s0000000004']
    undecided, _ = propose(floor, groups, {'covers': {'status': 'proposed'}}, '2026-11-22')
    ok = ok and [g['key'] for g in undecided] == ['new_cover_261122', 'new_pace_261122'] and undecided[0]['near'] == 'covers'
    ok = ok and apply_choice({'item_key': 'group:x', 'choice': 'approve', 'decided_by': 'Krish'},
                             {'status': 'proposed'}) == ('status', 'approved', None)
    ok = ok and apply_choice({'item_key': 'group:x', 'choice': 'corrected', 'words': 'His words here.', 'decided_by': 'Krish'},
                             {'status': 'proposed'}) == ('status', 'corrected', 'His words here.')
    ok = ok and apply_choice({'item_key': 'group:x', 'choice': 'approve', 'decided_by': 'Krish'},
                             {'status': 'approved'}) == ('skip', 'already decided')
    ok = ok and apply_choice({'item_key': 'group:x', 'choice': 'amend', 'words': 'New words now.', 'decided_by': 'Krish'},
                             {'status': 'approved'}) == ('amend', 'New words now.')
    ok = ok and apply_choice({'item_key': 'group:x', 'choice': 'approve', 'decided_by': 'session'},
                             {'status': 'proposed'})[0] == 'skip'
    from PIL import Image
    buf = io.BytesIO()
    Image.effect_noise((1600, 900), 90).convert('RGB').save(buf, 'PNG')
    small = still(base64.b64encode(buf.getvalue()).decode())
    ok = ok and small is not None and len(base64.b64decode(small)) <= STILL_BYTES
    w = why(['q1', 'q2'], {'q1': {'text': 'Too plain.', 'attribution': 'krish_words', 'said_where': 'chat'},
                           'q2': {'text': 'engine note', 'attribution': 'observation'}},
            [{'piece': 'p', 'item': 'card 2', 'quote_ids': ['q1'], 'media_sha256': []}], {})
    ok = ok and len(w) == 1 and w[0]['content'] == [{'piece': 'p', 'item': 'card 2'}]
    ok = ok and emptied_ok
    # A question is filed once: while covers_e261122 waits on his answer, the next day's cover standard joins its draft.
    floor['standards']['s0000000005'] = {'theme': 'cover', 'never_beneath': 'A cover is one idea.', 'check_before_delivery': 'Look.'}
    asked = {'groups': groups['groups'] + new, 'operating': groups['operating']}
    waiting = dict(db, covers_e261122={'status': 'proposed', 'member_fingerprints': ['0000000003' + 'f' * 30]},
                   new_pace_261122={'status': 'approved'})
    again, _ = propose(floor, asked, waiting, '2026-11-23')
    to_file, joined = settle(again, asked, waiting, floor, '2026-11-23')
    ok = ok and [g['key'] for g in again] == ['covers_e261123'] and to_file == [] and joined == {'covers_e261122': ['s0000000005']}
    ok = ok and asked['groups'][1]['draft'] == {'added': ['s0000000005'], 'as_of': '2026-11-23'}
    ok = ok and floor_group.check(floor, asked) == []
    print('standards_checkin self-test: ' + ('ok' if ok else 'FAILED'))
    return 0 if ok else 1


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    ap.add_argument('--apply', action='store_true', help='apply his answers, seed the groups, write the payload')
    ap.add_argument('--week-of', default=dt.datetime.now(dt.timezone.utc).date().isoformat())
    ap.add_argument('--self-test', action='store_true')
    a = ap.parse_args(argv)
    if a.self_test:
        return self_test()
    payload = build(a.week_of, a.apply)
    print(f'standards check-in, week of {payload["week_of"]} ({"applied" if a.apply else "dry run, nothing written"}):')
    for k, v in payload['counts'].items():
        print(f'  {k}: {v}')
    if payload['applied']:
        print(f'  answers applied: {payload["applied"]}')
    if payload.get('seeded') is not None:
        print(f'  groups seeded: {len(payload["seeded"])}')
    print(f'  payload: {len(json.dumps(payload)) // 1024} KB')
    return 0


if __name__ == '__main__':
    sys.exit(main())
