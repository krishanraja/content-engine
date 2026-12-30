"""Research leads only. Keep pointers to the gather, never copy private text or infer causation."""
from datetime import date, timedelta
import re
from urllib.parse import urlsplit

KINDS = {'outage', 'pricing', 'partnership', 'policy', 'organisation', 'usage', 'agents', 'model', 'product', 'other'}


def counts(raw):
    """The public weekly news contract. A partial window must not masquerade as zero."""
    keys = {'stories', 'dated', 'selections', 'shifts', 'sequences', 'pairings'}
    whole = lambda n: type(n) is int and 0 <= n <= 10**9
    if not isinstance(raw, dict) or set(raw) != keys | {'published', 'seen', 'cutoff'}:
        return None
    if not re.fullmatch(r'\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d\.\d{3}Z', str(raw['cutoff'])):
        return None
    if not all(whole(raw[k]) for k in keys) or raw['dated'] > raw['stories'] or raw['shifts'] > 4 or max(raw['sequences'], raw['pairings']) > 1:
        return None
    for clock in ('published', 'seen'):
        w = raw[clock]
        fields = {'recent', 'prior', 'tagged', 'tagged_prior'}
        if not isinstance(w, dict) or set(w) != fields | {'comparable', 'types'} or type(w['comparable']) is not bool:
            return None
        if not all(whole(w[k]) for k in fields) or w['tagged'] > w['recent'] or w['tagged_prior'] > w['prior']:
            return None
        t = w['types']
        if not isinstance(t, dict) or set(t) - KINDS or not all(isinstance(v, list) and len(v) == 2 and all(map(whole, v)) for v in t.values()):
            return None
        if w['recent'] + w['prior'] > raw['dated' if clock == 'published' else 'stories']:
            return None
        if any(sum(v[i] for v in t.values()) != w[k] for i, k in enumerate(('recent', 'prior'))):
            return None
    return raw


# Require two different aspects of the same decision on different sites.
ANGLES = {
    'verification': (r'\b(?:ai agents?|agentic|autonomous|automation|claude code)\b', r'\b(?:oversight|approvals?|evaluat\w+|test results?|audit\w*|verif\w+|cheating|safeguards?)\b',
                     'What should a team independently check before accepting completed work?',
                     'A benchmark can differ from work in production. Compare destination records and review time.'),
    'rights': (r'\b(?:training|pretraining|datasets?|catalogue)\b', r'\b(?:licen[cs]\w+|royalties|copyright|permission|rights holders?)\b',
               'Whose permission does a maker need to reuse this work?',
               'Check dated terms, scope and direct testimony. The restriction may predate the dispute.'),
    'distribution': (r'\b(?:shopping|retail\w*|merchants?|checkout|ecommerce)\b', r'\b(?:referrals?|payments?|commissions?|referral traffic|attribution|conversion)\b',
                     'Who gets paid when a buyer goes through an AI intermediary?',
                     'Compare completed orders with referrals. Attribution rules alone may have changed.'),
    'cost': (r'\b(?:inference|tokens?|compute|gpus?)\b', r'\b(?:pricing|prices?|costs?|subscriptions?|per seat)\b',
             'Does a cheaper model reduce the total cost per accepted result?',
             'Hold task quality fixed and count retries and review time.'),
}


ANCHORS = {
    'verification': r'agent(?:s|ic)?|claude code|automation|autonomous',
    'rights': r'copyright|licen[cs]\w+|pretraining|training|royalties|datasets?|catalogue|publishers?|songwriters?',
    'distribution': r'shopping|checkout|ecommerce|merchants?|retailers?|orders?|referrals?',
    'cost': r'inference|tokens?|gpus?|compute|data cent(?:re|er)s?|api pricing',
}


def questions(gather, end):
    items = []
    def add(row, ref, feed):
        text = str(row.get('headline') or row.get('idea') or row.get('title') or '')
        try:
            u = urlsplit(row.get('url') or row.get('source_url') or '')
            when = date.fromisoformat(str(row.get('date') or row.get('at') or row.get('created_at'))[:10])
        except (TypeError, ValueError):
            return
        if not (end - timedelta(days=7) <= when < end and u.scheme == 'https' and u.hostname and text.strip()):
            return
        host = '.'.join(u.hostname.split('.')[-3 if u.hostname.endswith(('.co.uk', '.com.au', '.co.jp', '.co.in')) else -2:])
        items.append((ref, feed, host, re.sub(r'\W+', ' ', text.lower()).strip(), when))
    for i, row in enumerate(gather['hub']['items']):
        add(row, f'hub.items[{i}]', 'radar' if str(row.get('id')).startswith('radar-') else 'hub')
    for i, row in enumerate(gather['inspiration'].get('feed') or []):
        add(row, f'inspiration.feed[{i}]', 'feed')
    leads, seen = [], set()
    for key, rows in [('unassigned', gather.get('unassigned') or [])] + [(f'series[{i}].pool', s.get('pool') or []) for i, s in enumerate(gather['series'])]:
        for j, row in enumerate(rows):
            if row.get('inspiration_origin') == 'mymu_weekly':
                add(row, f'{key}[{j}]', 'mymu')
            if row.get('inspiration_origin') != 'observatory':
                continue
            ref, key_id = f'{key}[{j}]', row.get('id')
            links = row.get('source_links')
            brief = row.get('observatory_brief')
            if not key_id or key_id in seen or not row.get('observatory_angle') or not isinstance(links, list) or not 2 <= len(links) <= (5 if brief else 2):
                continue
            try:
                when = date.fromisoformat(str(row.get('created_at'))[:10])
                urls = [urlsplit(link) for link in links]
                if any(u.scheme != 'https' or not u.hostname or u.username or u.password for u in urls) or len(set(links)) != len(links):
                    continue
                if brief:
                    filed = date.fromisoformat(str(brief['filed_at'])[:10]) if 'filed_at' in brief else when
                    if filed >= end:
                        continue
                    reports = row.get('observatory_reports') or []
                    changes = row.get('observatory_updates') or []
                    if ([r['url'] for r in reports] != links or len({r['host'] for r in reports}) < 2 or
                            any(date.fromisoformat(r['date']) >= end for r in reports + changes) or
                            any(u['change'] not in ('strengthens', 'weakens') for u in changes)):
                        continue
                elif urls[0].hostname == urls[1].hostname:
                    continue
            except (TypeError, ValueError, AttributeError, KeyError):
                continue
            if end - timedelta(days=14) <= when < end:
                leads.append({'topic': row['observatory_angle'], 'idea_ref': ref,
                              'sources': [f'{ref}.source_links[{k}]' for k in range(len(links))],
                              'feeds': ['observatory'] * len(links),
                              'question': row['idea'], 'challenge': 'Check the alternative in the thesis against both original sources. Identify the decision that would change.'})
                if brief:
                    leads[-1].update({k: brief[k] for k in ('question', 'decision', 'rival', 'challenge', 'check', 'watch')})
                    if brief.get('future'):
                        leads[-1]['scenario'] = f'{ref}.observatory_brief.future'
                        leads[-1]['filed'] = filed.isoformat()
                    leads[-1]['changes'] = [f'{ref}.observatory_updates[{i}]' for i in range(len(changes))]
                seen.add(key_id)
    for topic, (left, right, question, alternative) in ANGLES.items():
        # A decision must have the same object in both stories. Testing infrastructure
        # is not evidence about a reviewer, nor is network traffic a shopping referral.
        eligible = [x for x in items if re.search(r'\b(?:' + ANCHORS[topic] + r')\b', x[3]) and
                    not re.search(r'\b(?:breach|scammers?|data leaks?|traffic interception|network traffic|sports agent|nfl agent)\b', x[3])]
        a = [x for x in eligible if re.search(left, x[3])]
        b = [x for x in eligible if re.search(right, x[3])]
        pairs = ((x, y) for x in a for y in b if x[2] != y[2] and x[3] != y[3]
                 and {x[1], y[1]} & {'hub', 'radar'} and (not re.search(right, x[3]) or not re.search(left, y[3])))
        pair = max(pairs, key=lambda p: (p[0][1] != p[1][1], min(p[0][4], p[1][4])), default=None)
        if pair:
            leads.append({'topic': topic, 'sources': [x[0] for x in pair], 'feeds': [x[1] for x in pair],
                          'question': question, 'challenge': alternative})
    return leads


# Treatments are different reporting tasks. A blank list is a legitimate result.
TREATMENTS = {
    'follow_the_money': 'Trace a payment before and after the change. Identify who pays for a failed outcome.',
    'under_the_hood': 'Reproduce one task. Show the handoff that changes the result and a case where it fails.',
    'mind_the_gap': 'Compare the promise with a measured outcome on the same population and dates.',
    'supporting': 'Extend one named hero with a worked example its reader can use. Keep the parent day.',
    'voiceover': 'Open on a visible consequence. Demonstrate one move and show how to check it.',
    'recorded': 'Ask Krish for the specific trade-off he faced. Require his actual answer before quoting him.',
    'explainer': 'Draw the mechanism from input to outcome. Show where the competing explanation would diverge.',
    'good_news': 'Verify a concrete benefit for a named group. It can earn one place among four and a spare.',
    'meme': 'Find the recognisable friction between promise and reality. Aim the joke at the process.',
    'newsletter': 'Revisit an earlier position with dated evidence. Say what changes for a reader this week.',
    'podcast': 'Find two people with opposing incentives and the one document that could settle their disagreement.',
    'social': 'Give a reader one decision, one attributable observation and a question they can answer from experience.',
}


# Reporting horizon per treatment. These are investigation prompts, never written pitches.
FOCUS = dict(follow_the_money='year', under_the_hood='month', mind_the_gap='quarter',
             supporting='month', voiceover='month', recorded='quarter', explainer='three_years',
             good_news='month', meme='month', newsletter='quarter', podcast='three_years', social='month')


def format_routes(gather):
    routes = {kind: {'test': test, 'pitches': [], 'scenarios': []} for kind, test in TREATMENTS.items()}
    questions_by_ref = {q['idea_ref']: i for i, q in enumerate(gather['research_questions']) if 'idea_ref' in q}
    pools = [('unassigned', gather.get('unassigned') or [])]
    pools.extend((f'series[{i}].pool', s.get('pool') or []) for i, s in enumerate(gather['series']))
    for prefix, pool in pools:
        for j, row in enumerate(pool):
            ref = f'{prefix}[{j}]'
            if ref not in questions_by_ref:
                continue
            q = questions_by_ref[ref]
            future = (row.get('observatory_brief') or {}).get('future')
            mix = gather.get('curation_mix') or {}
            if future and gather['research_questions'][q].get('scenario') and mix.get('source') != 'unread':
                share = mix.get('shares', {}).get(future['bucket'], 0)
                if share > 0:
                    for kind, horizon in FOCUS.items():
                        routes[kind]['scenarios'].append(dict(
                            question=f'research_questions[{q}]', path=f'{ref}.observatory_brief.future.{horizon}',
                            priority=share, sector_match=bool(set(future['sectors']).intersection(mix.get('sectors') or [])),
                            recheck=True, challenged=any(u['change'] == 'weakens' for u in row.get('observatory_updates', []))))
            for i, pitch in enumerate((row.get('observatory_brief') or {}).get('formats', [])):
                if pitch.get('kind') in routes:
                    routes[pitch['kind']]['pitches'].append({
                        'question': f"research_questions[{questions_by_ref[ref]}]",
                        'treatment': f'{ref}.observatory_brief.formats[{i}]',
                        'recheck': bool(row.get('near_drop') or any(
                            u['change'] == 'weakens' for u in row.get('observatory_updates', []))),
                    })
    for route in routes.values():
        route['scenarios'].sort(key=lambda s: (s['challenged'], -s['priority'], not s['sector_match']))
    return routes
