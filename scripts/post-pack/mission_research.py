"""Offline research prompts for plan-week. Never export a receipt's free text or customer data."""
import argparse
import json
import re
from pathlib import Path

# These are questions to investigate. A working feature cannot prove a change in earnings.
QUESTIONS = {
    'heartside': ('personalised artwork', 'Who pays for the redraw when a buyer rejects an AI portrait?'),
    'full-time': ('sports audio', 'Which rights are paid for when match data becomes a personalised broadcast?'),
    'legibility': ('creative discovery', 'Who earns a referral when a buyer finds a studio through an AI answer?'),
    'ctrl': ('creative direction', 'Which part of a creative director’s fee survives when a studio reuses their decisions?'),
    'fractionl-pulse': ('production budgets', 'Who can challenge an AI forecast before it changes the production budget?'),
    'mindmake': ('commercial judgement', 'Who owns a producer’s library of decisions when the producer changes jobs?'),
    'makeyourmindup': ('reader conversion', 'How much of a publisher’s audience can it reach if its platform changes terms?'),
}


def research(rows):
    if not isinstance(rows, list):
        raise ValueError('Expected an array of mission receipts')
    leads, held, seen = [], 0, set()
    for row in rows:
        if not isinstance(row, dict):
            raise ValueError('Invalid mission receipt')
        repo = str(row.get('repo', ''))
        repo = repo.removeprefix('krishanraja/')
        if repo == 'mm-ctrl':
            repo = 'ctrl'
        key = row.get('id')
        evidence = row.get('evidence')
        if (row.get('status') != 'verified' or row.get('blocked') is not False
                or repo not in QUESTIONS or not isinstance(key, str)
                or not re.fullmatch(re.escape(repo) + r':\d{4}-\d{2}-\d{2}(?::qa)?', key)
                or not isinstance(evidence, list) or not evidence
                or not all(isinstance(item, str) and item.strip() for item in evidence)):
            held += 1
            continue
        if (repo, key) in seen:
            raise ValueError('Duplicate verified mission in one export')
        seen.add((repo, key))
        topic, question = QUESTIONS[repo]
        leads.append({
            'repo': repo, 'mission': key, 'evidence_count': len(evidence),
            'topic': topic, 'question': question,
            'next': 'Inspect the private evidence. Find an independent primary source, a named producer and a counterexample. Check the live format mandate before pitching.',
        })
    return {'scope': 'Private research only. Engineering checks cannot establish commercial results. No publication approval.',
            'held': held, 'leads': leads}


def load(path):
    return research(json.loads(Path(path).read_text(encoding='utf-8')))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('receipts')
    args = parser.parse_args()
    print(json.dumps(load(args.receipts), ensure_ascii=False, indent=2))
