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
            if not key_id or key_id in seen or not row.get('observatory_angle') or not isinstance(links, list) or len(links) != 2:
                continue
            try:
                when = date.fromisoformat(str(row.get('created_at'))[:10])
                urls = [urlsplit(link) for link in links]
                if any(u.scheme != 'https' or not u.hostname or u.username or u.password for u in urls) or urls[0].hostname == urls[1].hostname:
                    continue
            except (TypeError, ValueError, AttributeError):
                continue
            if end - timedelta(days=14) <= when < end:
                leads.append({'topic': row['observatory_angle'], 'idea_ref': ref,
                              'sources': [f'{ref}.source_links[{k}]' for k in (0, 1)],
                              'feeds': ['observatory', 'observatory'],
                              'question': row['idea'], 'challenge': 'Check the alternative in the thesis against both original sources. Identify the decision that would change.'})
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
