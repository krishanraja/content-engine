"""For the tests of how a News Bill page is laid out: the same facts with every printed number on record.

A number that no recorded sentence gives is refused (docs/ve/cards/library/NEWS-BILL.md, "Every value it prints"), and that is held by
news_bill_amounts_test.py, news_bill_property_test.py and news_bill_tricks_test.py. A layout test is about where the words stand, so it
records the words it prints as their source's own."""
import copy
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts/covers'))
import bill_truth  # noqa: E402


def _said(*parts):
    return ' '.join(' '.join(part) if isinstance(part, list) else str(part or '') for part in parts).strip()


def on_record(facts):
    """A copy of the facts in which each figure has a recorded sentence and each other number is owned by the piece."""
    facts = copy.deepcopy(facts)
    figure = (facts.get('image_led') or {}).get('figure') or {}
    if figure.get('value'):
        figure.setdefault('sentence', _said(figure['value'], figure.get('caption')))
    lines = [_said((facts.get(where) or {}).get('headline')) for where in ('thumbs', 'cover')]
    wide = (facts.get('image_led') or {}).get('wide_headline')
    lines += [_said(words) for words in (wide.values() if isinstance(wide, dict) else [wide])]
    for name, items in (facts.get('library') or {}).items():
        for item in (items if isinstance(items, list) else [items]) if name.startswith('carousel-nb-') else ():
            words = _said(item.get('headline_1'), item.get('body_1'))
            lines.append(words)
            if isinstance(item.get('data'), dict):
                item['data'].setdefault('sentence', words)
    owned = [line for line in lines if any(map(bill_truth.counts, bill_truth.amounts(line)))]
    if owned:
        facts['our_numbers'] = [*(facts.get('our_numbers') or []), *owned]
    return facts
