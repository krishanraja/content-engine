"""The story check for a video script, done by rule rather than by a model.

Krish, 2026-10-06, of the Higgsfield launch script (walk log F75): "I can't
even say it out loud as it confuses the hell out of me reading it", then of
the second version: "what does that mean? We've never introduced that concept
yet ... It also barely connects to the next bits, the takeaways ... now it
just ends randomly on 85%, with nothing after that, no outro." He approved the
five-point story check the same evening ("happy with that idea"); the house
rules FOR_THE_EAR and STORY_ARC carry it to every writer and judge.

A model cannot be trusted to grade its own story, so this file checks the
parts a rule can see, and refuses to pack a script that fails one:

  - it opens on a question (in the first 90 spoken words);
  - a script of a minute or more closes the way Krish ruled on 2026-10-31
    (house rule SCRIPT_CLOSE): one short beat saying the one thing he would
    do, in his first person, never a list of orders, then, as its last
    sentence and nothing after it, "The full story is free at makeyourmindup.ai."
    (SCRIPT_CLOSE_LINE in apps/control-plane/api/_houseRules.ts, read from
    there). The line he set on 2026-10-21 ended on a phrase the voice check
    bans, so every script failed it on its last line; Ruling (Krish,
    2026-11-14): the voice check wins ("stick to voice check"), and that old
    line is refused with the reason;
  - a listener can hold it, heard once (house rule LISTENING, Ruling, Krish,
    2026-10-31): no more figures or names than LISTENING in
    apps/control-plane/api/_houseRules.ts allows for its cut;
  - it never speaks the article's headings or stamps aloud
    ("The billion: REAL, with small print", "One: the billion.");
  - nothing in it is still marked NOT YET FACT-CHECKED;
  - when it says which cut it is, it is that long. Krish, 2026-10-11: "I
    always want a 3-minute video and a 90-second version" (house rule
    TWO_CUTS), then, 2026-10-19: "let's make the 3-minute scripts into
    5-minute scripts and videos". At an unhurried 150 spoken words a minute,
    the long cut is 675 to 825 words (about 4:30 to 5:30) and the short cut 160 to 225
    words (about 1:05 to 1:30). With --piece, a piece whose long cut
    config/long-cuts.json lifts (long_cut.py; Ruling, Krish, 2026-11-14:
    "lift if worth it") is held to its own length instead, never past 1,200
    words (about 8:00), and the check says so; a lift that does not hold
    refuses the long cut with the reason;
  - it no longer opens with a series line. Krish, 2026-10-21: "we need to
    cut that opening line from every content piece moving forward and just
    launch straight in to "I put GrokBot and Muse head to head" etc."
    (house rule SERIES_OPENER, retired as a requirement). Nothing here asks
    for the line any more, and --series is still taken (the piece's
    lane_slot) so older callers work. SERIES_OPENERS stays in
    apps/control-plane/api/_houseRules.ts as history only, and the hook's
    room still starts after a series line that is there;
  - it never says his name. Krish, 2026-10-28: "Remember, no content refers
    to Krish, ever." He speaks as I to camera, so "I'm Krish" and the old
    series lines that end with it are refused (house rule NO_NAME), by the
    copy lint's one name pattern (config/copy-lint.json, no_name);
  - a 12-year-old can follow it, heard once (house rule R7, the hard gate on
    every script). Krish, 2026-10-12: "Every single script should be
    understandable by a 12-year-old. I can't even understand what I'm
    reading off the teleprompter. I thought we had hard gates for this?" No
    spoken sentence over 20 words, at most 12 words a sentence on average, a
    reading grade of 6 or less, no quotation over four words, and none of
    the grown-up words on the list (licensing, settlement, revenue, model,
    copyright and the rest) unless the same sentence says what it means in
    plain words. The numbers and the list are SCRIPT_READING in
    apps/control-plane/api/_houseRules.ts, read from there. A formula alone
    misses a script that loses a child on its ideas, so make-piece then has
    two fresh readers hear it as a 12-year-old would.

Whether every beat follows from the last still needs a reader. The rule
catches the failures that sank the Higgsfield script; reading it aloud once
catches the rest.

    python scripts/post-pack/story_check.py SCRIPT [SCRIPT ...]
    python scripts/post-pack/story_check.py --cut long SCRIPT    # or --cut short
    python scripts/post-pack/story_check.py --cut long --series follow_the_money SCRIPT
    python scripts/post-pack/story_check.py --cut long --piece PIECE_ID SCRIPT   # a long cut config/long-cuts.json lifts
    python scripts/post-pack/story_check.py --cut long --title "Is it AI music or is it human music?" SCRIPT   # the intro must speak that title
    python scripts/post-pack/story_check.py --self-test

The first paragraph of every long cut, and of every short cut config/short-cuts.json lifts, is his intro (house rule
INTRO_PATTERN; Ruling, Krish, 2026-11-17; config/script-floor/intros.json): a named company or person in its first two
sentences, a "Let's..." turn, the title spoken as a question (printed as TITLE <line>), and 85 words at most for a long
cut, 50 for a lifted short. An unlifted vertical is exempt until Krish rules on it.

Without --cut, a file whose name says "90", "short" or "vertical" is the
short cut and one whose name says "long", "3min", "5min" or "wide" is the long cut;
any other name is checked for everything but length.
"""

import functools
import json
import re
import sys
from pathlib import Path

if str(Path(__file__).resolve().parent) not in sys.path:
    sys.path.insert(0, str(Path(__file__).resolve().parent))
import copy_lint  # noqa: E402  the name rule (no_name): one pattern for his name, in copy and in speech

UNCHECKED = 'NOT YET FACT-CHECKED'
OPENING_WORDS = 90
SHORT_WORDS = 160  # under about a minute: no room for the close
WORDS_PER_MINUTE = 150
CUTS = {
    # cut: (fewest words, most words, what Krish asked for)
    'long': (675, 825, 'a 5-minute video'),
    # The short cut's band is SHORT_CUT in the house rules (short_band() below sets it after house_block is defined).
    # Ruling (Krish, 2026-11-16), of Growth's audience brief, change 2: "apply 1 to 6 from the next piece you make
    # this week", made the vertical 20 to 35 seconds for one day. Ruling (Krish, 2026-11-17): "75 word script is insanely
    # short. the AI music short is about the right amount of words, maybe just less", so 60 to 90 seconds, 160 to 210
    # words, one story (ONE_STORY_SHORT). It was 160 to 195 words (a 90-second cut) from 2026-10-14 to 2026-11-15.
    'short': None,
    # The Spotify audio edition (docs/SPOTIFY.md; Krish, 2026-10-14: "create scripts for everything"): the article
    # read for the ear, about 8 to 12 minutes. Its chapters live beside it in <script>.chapters.md: the script is
    # only the spoken words (house rule SCRIPT_ONLY), because it goes straight onto the teleprompter.
    'audio': (1200, 1700, 'a Spotify audio edition of about 8 to 12 minutes'),
    # The week's deep cut (house rule DEEP_CUT; config/deep-cuts.json): one piece a week, chosen by its breakout
    # score, records 8 to 12 minutes in place of its 5-minute cut, for YouTube long-form and Spotify. Krish,
    # 2026-10-14: "perhaps the third video length also becomes the Spotify audio track".
    'deep': (1200, 1700, 'the week\'s deep video of about 8 to 12 minutes'),
    # A special feature (house rule FEATURE; config/features.json), only when Krish calls one: about 15 minutes, a
    # third cut beside the 5-minute and the 90-second. Krish, 2026-10-21: "all videos are generally 90 sec and 5 min.
    # From time to time I might do a special 15 min feature"; it replaced the weekly deep cut. The long cut's pace
    # (675 to 825 words for 5 minutes), times three.
    'feature': (2025, 2475, 'a special feature of about 15 minutes'),
}
# The close, as scripts/quick-edit/kit.py finds the paragraph a picture may not cover: it names makeyourmindup
# and, in a script recorded on the old lines, the full article (house rule HOOK_AND_CTA).
OUTRO = re.compile(r'makeyourmindup', re.I)
ARTICLE = re.compile(r'\b(article|full piece|full story|full teardown|read it|the rest)\b', re.I)
# House rule SCRIPT_CLOSE. Krish, 2026-10-21, asked for the close to lead in with
# "Here's what I'd do with this info if I were you"; on 2026-10-31 he retired that line
# ("the last paragraph of all my scripts still sounds a bit bossy and preachy", then
# "Yes, replace it"), so a close that still says it is refused.
CLOSE_LEAD = re.compile(r"\bhere's what i'd do with this info if i were you\b[:.,]?", re.I)
# The last line itself lives once, in the house rules (SCRIPT_CLOSE_LINE): close_line() reads it. The line of
# 2026-10-21 ended on a phrase the krish-voice kill list bans, so every script failed the voice check on it; Ruling
# (Krish, 2026-11-14): the voice check wins. That line is kept here only to be refused (apps/control-plane/scripts/check-voice-close.ts
# allows this one line), and BANNED_LAST names the phrase in any last line.
RETIRED_CLOSE = 'The full deep dive is at makeyourmindup.ai.'  # retired 2026-11-14: refused, never written
BANNED_LAST = re.compile(r'\bdeep[\s-]*dives?\b', re.I)
CLOSE_BEATS = 3  # the lead-in sits in the last three beats of the script
META_START = re.compile(r'^\s*(changes from|before you record|the story in one line|#{1,3}\s)', re.I)
SAY_LINE = re.compile(r'^\s*(?:\*\*say:\*\*|say:)\s*(.*)$', re.I)
STAGE = re.compile(r'\\?\[[^\]]*\\?\]')
SPOKEN_STAMP = re.compile(r'\b(REAL|THEATRE)\b')
SPOKEN_LABEL = re.compile(r'(^|[.!?]\s+)(One|Two|Three|Four|Five|Six)\s*:\s*the\s+\w+\s*\.', re.I)
HEADING_MARKUP = re.compile(r'\*\*[^*]+:\*\*|\*\*[^*]+\*\*\s*:')
# House rule SCRIPT_ONLY (Krish, 2026-10-09): "make sure my video scripts are
# literally just scripts without all the excess internal monologue commentary
# (forever)". The script is only the words he says, as plain paragraphs.
NOT_SPOKEN = [
    (re.compile(r'\\?\[[^\]]*\\?\]'), 'a bracketed stage direction'),
    (re.compile(r'^\s*(?:\*{1,2}|_)?\s*(?:on screen|screen|say|shot|b-roll|visual|cut to|end card|joke option|alt(?:ernative)?|note)\s*(?:\*{1,2}|_)?\s*:', re.I | re.M), 'a label such as "On screen:" or "Say:"'),
    (re.compile(r'^\s*#{1,6}\s', re.M), 'a heading'),
    (re.compile(r'^\s*(?:\*\*)?\[?\d{1,2}:\d{2}\]?(?:\*\*)?\s*$', re.M), 'a timing'),
    (re.compile(r'^\s*(?:---|\*\*\*)\s*$', re.M), 'a divider'),
    (re.compile(r'^\s*(?:[-*\u2022]|\d+\.)\s', re.M), 'a list'),
    (re.compile(r'^\s*beat\s+\d+', re.I | re.M), 'a beat number'),
]

# Krish's house rules, where the series lines and the reading gate live once
# for every tool (SERIES_OPENERS and SCRIPT_READING, each a JSON object
# between its two marker lines).
HOUSE_RULES = Path(__file__).resolve().parents[2] / 'apps' / 'control-plane' / 'api' / '_houseRules.ts'


def house_block(name, path=HOUSE_RULES):
    """The JSON object between "// NAME:BEGIN" and "// NAME:END" in the
    house rules. Raises ValueError when it is not there or not JSON."""
    text = Path(path).read_text(encoding='utf-8')
    begin, end = f'// {name}:BEGIN', f'// {name}:END'
    if text.count(begin) != 1 or text.count(end) != 1:
        raise ValueError(f'{Path(path).name} has no single {name} block between its markers')
    block = text.split(begin, 1)[1].split(end, 1)[0]
    try:
        return json.loads(block[block.index('{'):block.rindex('}') + 1])
    except ValueError as error:
        raise ValueError(f'the {name} block in {Path(path).name} is not JSON: {error}')


def short_band():
    """The short cut's (fewest words, most words, what Krish asked for) and its spoken cap in seconds, from the
    house rules (SHORT_CUT; Ruling, Krish, 2026-11-16)."""
    cut = house_block('SHORT_CUT')
    for key in ('fewest_s', 'most_s', 'fewest_words', 'most_words', 'from'):
        if key not in cut:
            raise ValueError(f'SHORT_CUT has no {key}')
    asked = f'a vertical of {cut["fewest_s"]} to {cut["most_s"]} seconds, one idea'
    return (cut['fewest_words'], cut['most_words'], asked), cut['most_s']


CUTS['short'], _SHORT_CAP_S = short_band()


@functools.lru_cache(maxsize=None)
def close_line():
    """The last sentence of every script of a minute or more, from the house rules (SCRIPT_CLOSE_LINE)."""
    line = house_block('SCRIPT_CLOSE_LINE').get('line')
    if not isinstance(line, str) or not line.strip() or BANNED_LAST.search(line):
        raise ValueError('SCRIPT_CLOSE_LINE has no line, or one the voice check bans')
    return line.strip()


def _is_close(sentence, close=None):
    return _plain(sentence).rstrip('"\' ').lower() == (close or close_line()).lower()


@functools.lru_cache(maxsize=None)
def series_openers():
    """{lane_slot: the series line}, from the house rules (SERIES_OPENERS)."""
    return {slot: entry['line'] for slot, entry in house_block('SERIES_OPENERS').items()}


@functools.lru_cache(maxsize=None)
def reading_rules():
    """The reading gate's numbers and grown-up words (SCRIPT_READING)."""
    rules = house_block('SCRIPT_READING')
    for key in ('max_sentence_words', 'max_average_words', 'max_grade', 'max_quote_words', 'jargon'):
        if key not in rules:
            raise ValueError(f'SCRIPT_READING has no {key}')
    return rules


def _plain(text):
    """Words as they are said: curly quotes straight, spaces single."""
    return ' '.join(str(text).replace('\u2019', "'").replace('\u2018', "'").replace('\u201c', '"').replace('\u201d', '"').split())


def opener_of(text):
    """The series line a script opens with, word for word, or None."""
    said = _plain(text)
    for line in series_openers().values():
        want = _plain(line)
        if said.startswith(want) and (len(said) == len(want) or said[len(want)] == ' '):
            return line
    return None


def series_problems(beats, series):
    """Always [] since 2026-10-21: the series line is retired from scripts
    (house rule SERIES_OPENER). Krish, 2026-10-21: "we need to cut that
    opening line from every content piece moving forward and just launch
    straight in". No series line is required, "I'm Krish" is not counted, and
    a series this file has never heard of is not a refusal. The function and
    the --series argument stay so older callers (making.py) keep working."""
    return []


def name_problems(spoken):
    """House rule NO_NAME. Krish, 2026-10-28: "Remember, no content refers to
    Krish, ever. I still see that popping up from time to time. Even articles
    written are not authored by Krish. My face only, for assets and the video
    format." He speaks as I to camera and never says his name, so a script
    that does ("I'm Krish", an old series line) is refused. The pattern is the
    copy lint's no_name, so a script, a caption and a page refuse the same
    words."""
    names = sorted({h['match'] for h in copy_lint.copy_lint(spoken, 'article_body') if h['id'] == 'no_name'})
    if not names:
        return []
    return [f'it says his name ({", ".join(chr(34) + n + chr(34) for n in names)}): he speaks as I to camera and never says it, '
            'so cut the line (house rule NO_NAME; Krish, 2026-10-28: "Remember, no content refers to Krish, ever.")']


def close_problems(beats, close=None):
    """Why the script's close breaks house rule SCRIPT_CLOSE, or [].

    Ruling (Krish, 2026-10-31): "the last paragraph of all my scripts still
    sounds a bit bossy and preachy", then "Yes, replace it": the close is one
    short beat saying the one thing he would do, in his own first person,
    never a list of orders, and never the retired lead-in "Here's what I'd do
    with this info if I were you". Its last sentence is still exactly the
    line in the house rules (SCRIPT_CLOSE_LINE): nothing after it, no
    sign-off, no question for the comments. Ruling (Krish, 2026-11-14): the
    voice check wins, so the line of 2026-10-21 is refused with the reason."""
    found = []
    rules = listen_rules()
    if CLOSE_LEAD.search(_plain(' '.join(beats[-CLOSE_BEATS:]))):
        found.append('it still says "Here\'s what I\'d do with this info if I were you", which Krish retired on 2026-10-31 because '
                     'what followed it was a list of orders ("sounds a bit bossy and preachy"): say the one thing he would do, '
                     'in his own first person (house rule SCRIPT_CLOSE)')
    tail, orders = close_orders(beats, close)
    if not tail:
        found.append('it has no close before the last line: after the answer, one short beat saying the one thing Krish would do, '
                     'in his own first person (house rule SCRIPT_CLOSE, Krish, 2026-10-31)')
    else:
        if len(tail) > rules['close_most_sentences'] or len(orders) > rules['close_most_orders']:
            found.append(f'its close runs to {len(tail)} sentences with {len(orders)} orders'
                         + (' ("' + '", "'.join(o.strip()[:40] for o in orders[:4]) + '")' if orders else '')
                         + f'; Krish, 2026-10-31: the last paragraph "sounds a bit bossy and preachy". Say the one thing he would do, '
                         f'in {rules["close_most_sentences"]} sentences at most, with no list of orders; advice for particular people '
                         'goes in the article (house rule SCRIPT_CLOSE)')
        if not FIRST_PERSON.search(' '.join(tail)):
            found.append(f'its close does not say what Krish would do in his own first person ("{_plain(tail[0])[:70]}"): '
                         '"If I ran a team, I\'d do one thing this week..." (house rule SCRIPT_CLOSE, Krish, 2026-10-31)')
    last = (sentences(beats) or [''])[-1]
    banned = BANNED_LAST.search(_plain(last))
    if banned and not _is_close(last, close):
        found.append(f'its last sentence says "{banned.group(0)}", which the voice check bans, so the script fails it on its last line: '
                     f'end on exactly "{close or close_line()}" with nothing after it (house rule SCRIPT_CLOSE; Ruling, Krish, 2026-11-14: '
                     '"stick to voice check")')
    elif not _is_close(last, close):
        found.append(f'its last sentence must be exactly "{close or close_line()}" with nothing after it: no sign-off, '
                     f'no "I\'m Krish", no question for the comments (house rule SCRIPT_CLOSE). It ends: "{_plain(last)[-90:]}"')
    return found


# ---------------------------------------------------------------- reading age 12

SENTENCE_END = re.compile(r'(?<=[.!?])\s+(?=[A-Z0-9"$\u00a3\u201c\'])|(?<=[.!?]["\u201d\u2019)])\s+')
WORD = re.compile(r"[A-Za-z0-9$\u00a3\u20ac][A-Za-z0-9$\u00a3\u20ac'\u2019,.%-]*[A-Za-z0-9%]|[A-Za-z0-9]")
QUOTE = re.compile(r'"([^"]+)"|\u201c([^\u201d]+)\u201d')
# A word is explained in its own sentence when the sentence says what it is:
# "a token is just a word", "royalties, which are money paid", "called a
# licence", "copyright (who owns a song)".
EXPLAINED = (r'\b{w}\s+(?:is|are|means|mean)\s+(?:just\s+|simply\s+|basically\s+|really\s+)?(?:a|an|the|what|when|how|where|who|money|'
             r'someone|something|like|any|each|every|your|their|its|paying|being|getting|letting)\b',
             r'\b{w},?\s+(?:which|that)\s+(?:is|are|means|mean)\b',
             r'\b{w},\s+(?:or|meaning|in other words|that is)\b',
             r'\b{w}\s*\(',
             r'\bcalled\s+(?:a\s+|an\s+|the\s+)?{w}\b')


def sentences(paragraphs):
    """The spoken sentences, paragraph by paragraph: a sentence ends at . ! or
    ? before a capital, a number or a quote, or inside a closing quote or
    bracket; a paragraph always ends one."""
    out = []
    for para in paragraphs:
        out += [x.strip() for x in SENTENCE_END.split(' '.join(str(para).split())) if re.search(r'[A-Za-z0-9]', x)]
    return out


def words_of(sentence):
    return [w.strip("'\u2019.,") for w in WORD.findall(sentence)]


def syllables(word):
    """A word's syllables, by the usual rough rule: vowel groups, less a
    silent e or ed. A number is said, so it counts as one per digit group."""
    w = re.sub(r'[^a-z]', '', word.lower())
    if not w:
        return max(1, len(re.findall(r'\d+', word))) if re.search(r'\d', word) else 0
    if len(w) <= 3:
        return 1
    w = re.sub(r'(?:[^laeiouy]es|[^laeiouytd]ed|[^laeiouy]e)$', lambda m: m.group(0)[0], w)
    w = re.sub(r'^y', '', w)
    return max(1, len(re.findall(r'[aeiouy]+', w)))


def grade_of(sents):
    """The Flesch-Kincaid grade of the spoken sentences."""
    words = [w for s in sents for w in words_of(s)]
    if not sents or not words:
        return 0.0
    count = sum(syllables(w) for w in words)
    return round(0.39 * len(words) / len(sents) + 11.8 * count / len(words) - 15.59, 1)


def _family(term):
    """The words of the list that are one word to a listener: "token" and
    "tokens", "licence" and "licensing". Five letters in common is the rule."""
    return term.lower()[:5]


def jargon_in(sentence, rules=None):
    """The grown-up words in one sentence that it does not explain, one for
    each family of words: "tokens" is explained by "a token is just a word"."""
    low = _plain(sentence).lower()
    terms = (rules or reading_rules())['jargon']
    pattern = lambda term: re.escape(term.lower()).replace('\\ ', '\\s+')
    used = [t for t in terms if re.search(rf'(?<![\w-]){pattern(t)}(?![\w-])', low)]
    explained = {_family(t) for t in used if any(re.search(p.format(w=pattern(t)), low) for p in EXPLAINED)}
    found, seen = [], set()
    for term in used:
        family = _family(term)
        if family in explained or family in seen:
            continue
        seen.add(family)
        found.append(term)
    return found


def reading(paragraphs, rules=None):
    """The reading-age figures of the spoken words: sentences, words, the
    average, the grade, the long sentences, the long quotes, the grown-up
    words left unexplained (each with its sentence), and the share of long
    words (three syllables or more, names left out)."""
    rules = rules or reading_rules()
    sents = sentences(paragraphs)
    counts = [len(words_of(s)) for s in sents]
    long_s = [(n, s) for n, s in zip(counts, sents) if n > rules['max_sentence_words']]
    quotes = []
    for para in paragraphs:
        for m in QUOTE.finditer(_plain(para)):
            q = m.group(1) or m.group(2) or ''
            if len(words_of(q)) > rules['max_quote_words']:
                quotes.append(q.strip())
    # A word explained once stays explained: a listener remembers it (Krish,
    # 2026-10-13, on scripts made to re-explain every word: "they dont sound like me").
    jargon, explained = {}, set()
    for s in sents:
        unexplained = jargon_in(s, rules)
        for term in rules['jargon']:
            if re.search(rf'(?<![\w-]){re.escape(term.lower())}(?![\w-])', _plain(s).lower()) and term not in unexplained:
                explained.add(_family(term))
        for term in unexplained:
            if _family(term) not in explained:
                jargon.setdefault(term, s)
    hard, total = [], 0
    for s in sents:
        for i, w in enumerate(words_of(s)):
            total += 1
            if i > 0 and w[:1].isupper():
                continue  # a name
            if syllables(w) >= 3 and not re.search(r'\d', w):
                hard.append(w)
    return {'sentences': len(sents), 'words': sum(counts), 'average': round(sum(counts) / len(sents), 1) if sents else 0.0,
            'grade': grade_of(sents), 'long_sentences': long_s, 'quotes': quotes, 'jargon': jargon,
            'long_word_share': round(len(hard) / total, 3) if total else 0.0, 'long_words': sorted(set(hard))}


def reading_problems(paragraphs, rules=None):
    """Why a 12-year-old would not follow the script heard once, or []
    (house rule R7, the hard gate on every script)."""
    rules = rules or reading_rules()
    r = reading(paragraphs, rules)
    found = []
    if r['long_sentences']:
        n, s = max(r['long_sentences'])
        found.append(f'{len(r["long_sentences"])} spoken sentence{"s" if len(r["long_sentences"]) > 1 else ""} over '
                     f'{rules["max_sentence_words"]} words, the longest {n} ("{s[:90]}"): split each into two (house rule R7, reading age 12)')
    if r['sentences'] and r['average'] > rules['max_average_words']:
        found.append(f'its sentences average {r["average"]} words; a 12-year-old hearing it once needs {rules["max_average_words"]} or fewer '
                     '(house rule R7)')
    if r['grade'] > rules['max_grade']:
        found.append(f'it reads at grade {r["grade"]}, above {rules["max_grade"]}: shorter sentences and shorter, everyday words (house rule R7)')
    for q in r['quotes']:
        found.append(f'it quotes {len(words_of(q))} words ("{q[:70]}"): a quote cannot be heard as one, and it brings in grown-up '
                     f'language; say it in plain words, or quote at most {rules["max_quote_words"]} (house rule R7)')
    if r['jargon']:
        listed = '; '.join(f'"{term}" in "{s[:70]}"' for term, s in r['jargon'].items())
        found.append(f'it uses words a 12-year-old does not know, with no plain words for them in the same sentence: {listed}. Use an everyday '
                     'word, or say what it means right there (house rule R7)')
    return found


def spoken_paragraphs(text):
    """The words Krish will say, one entry per beat."""
    lines = text.replace('\r\n', '\n').split('\n')
    said = [m.group(1) for m in (SAY_LINE.match(line) for line in lines) if m]
    if said:
        return [s.strip() for s in said if s.strip()]
    if any(line.strip() == '---' for line in lines):
        lines = lines[[line.strip() for line in lines].index('---') + 1:]
    else:
        first = next((i for i, line in enumerate(lines) if STAGE.search(line)), None)
        if first is not None:
            lines = lines[first:]
    paragraphs, current = [], []
    for line in lines:
        if META_START.match(line):
            break
        words = STAGE.sub(' ', line).strip()
        if not line.strip():
            if current:
                paragraphs.append(' '.join(current))
                current = []
            continue
        if words:
            current.append(words)
        elif current:
            paragraphs.append(' '.join(current))
            current = []
    if current:
        paragraphs.append(' '.join(current))
    return [re.sub(r'\s+', ' ', p).strip() for p in paragraphs if p.strip()]


def cut_of(name):
    """The cut a file name says it is, or None."""
    n = str(name or '').lower()
    # A word of its own, so a slug ("the-feature-store") or a date ("2026-11-15-minimum") is never taken for one.
    if re.search(r'(?:^|[^a-z0-9])(?:feature|fifteen)(?:[^a-z0-9]|$)|(?:^|[^0-9])15[ _-]?min(?:ute)?s?(?:[^a-z0-9]|$)', n) \
            and not re.search(r'(?:^|[^a-z0-9])(?:90|short|vertical|tall)(?:[^a-z0-9]|$)', n):
        return 'feature'
    if re.search(r'deep', n):
        return 'deep'
    if re.search(r'audio|spotify|podcast', n):
        return 'audio'
    if re.search(r'90|short|vertical|tall', n):
        return 'short'
    if re.search(r'long|[35].?min|wide|three|five', n):
        return 'long'
    return None


# The rule each longer cut answers to. DEEP_CUT was retired on 2026-10-21 for FEATURE; a deep cut already recorded is
# still checked at its own length, under its old name.
RULE_OF = {'deep': 'DEEP_CUT, retired 2026-10-21', 'feature': 'FEATURE'}


def length_problem(words, cut, lift=None):
    """The reason a script is the wrong length for its cut, or None. `lift` is the piece's lifted long cut
    (long_cut.lift_for: {words, reason, minutes}); it holds the long cut to its own length instead of 825 words."""
    if cut not in CUTS:
        return None
    low, high, asked = CUTS[cut]
    rule = RULE_OF.get(cut, 'TWO_CUTS')
    if cut == 'short' and lift and lift.get('close'):
        high = lift['words']
        asked = (f'a short cut lifted to {lift["words"]} words (about {lift["minutes"]}) for this piece, ending on "{lift["close"]}" '
                 f'({lift["reason"]})')
        rule = 'TWO_CUTS, lifted for this piece by config/short-cuts.json; Ruling, Krish, ' + lift['said_at'] + ': "' + lift['krish'] + '"'
    elif cut == 'long' and lift and not lift.get('close'):
        high = lift['words']
        asked = f'a long cut lifted to about {lift["minutes"]} for this piece ({lift["reason"]})'
        rule = 'TWO_CUTS, lifted for this piece by config/long-cuts.json; Ruling, Krish, 2026-11-14: "lift if worth it"'
    n = len(words)
    secs = round(n / WORDS_PER_MINUTE * 60)
    when = f'{secs // 60}:{secs % 60:02d}'
    if n > high:
        return (f'the {cut} cut runs {n} spoken words, about {when} at an unhurried pace, and Krish asked for {asked}: '
                f'cut it to {low} to {high} words by dropping a whole beat, never words from every sentence (house rule {rule})')
    if n < low:
        return (f'the {cut} cut is {n} spoken words, about {when}, short of {asked}: '
                f'it should run {low} to {high} words (house rule {rule})')
    return None


# How long each cut may run as he says it (seconds): the short cut by SHORT_CUT.most_s (TWO_CUTS), the 5-minute cut
# by about 5:30, the deep cut 8 to 12 minutes (DEEP_CUT).
SPOKEN_CAP_S = {'short': _SHORT_CAP_S, 'long': 330, 'deep': 720, 'feature': 990}


def spoken_length_warning(words, cut, ledger=None, lift=None):
    """How long the script will run as Krish says it, from his own takes
    (config/narration-ledger.json, narration_diff.py): he adds to every script
    (9% on Monday 12 Oct, 38% by Friday 16 Oct) at 170 to 180 words a minute, so
    a script inside its word count can still run over. A warning, never a refusal."""
    if cut not in SPOKEN_CAP_S:
        return None
    import narration_diff
    got = narration_diff.spoken_estimate(len(words), cut, ledger)
    if not got:
        return None
    secs, how = got
    cap = round(lift['words'] / WORDS_PER_MINUTE * 60) if cut in ('long', 'short') and lift else SPOKEN_CAP_S[cut]
    if secs <= cap:
        return None
    return (f'as Krish says it, this {cut} cut will run about {int(secs) // 60}:{int(secs) % 60:02d}, over {cap // 60}:{cap % 60:02d} '
            f'({how}): cut about {round(len(words) * (1 - cap / secs))} words (house rule SCRIPT_AS_HE_TALKS; a warning, not a refusal)')


REJECTED = Path(__file__).resolve().parents[2] / 'config' / 'rejected-lines.json'


def rejected_problems(spoken):
    """Lines Krish has already read and rejected (config/rejected-lines.json),
    refused in every later script so no mistake is made twice. Krish,
    2026-10-13: "I need a system that improves, not regresses"."""
    try:
        items = json.loads(REJECTED.read_text(encoding='utf-8')).get('rejected') or []
    except (OSError, ValueError):
        return []
    out = []
    for r in items:
        m = re.search(r['pattern'], spoken, re.I)
        if m:
            out.append(f'"{m.group(0)}" is a line Krish rejected ({r["on"]}: {r["said"]}); {r["instead"]}')
    return out


# A score said with nothing to measure it against (house rule PLAIN_SCORES).
# Krish, 2026-10-16, of Friday's 90-second script ("In a low gear, it scored
# 42 on their test. In its top gear, 58."): "What does 42 even mean? that is
# not understandable. We need to simplify this". Earlier the same day, of
# "7 to 20 points": "7-20 points of improvement is too complex".
SCORE_TALK = re.compile(r'\b(?:scor(?:e|es|ed|ing)|points?|rated|rank(?:s|ed)?|index|benchmark|test)\b', re.I)
_TENS = r'twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety'
# An ordinal is a place, not a score: "start you in 1st gear" (Krish's own line, 16 Oct).
SCORE_NUMBER = re.compile(rf'(?<![\w$£€.])(?:\d+(?:\.\d+)?(?!(?:st|nd|rd|th)\b)|(?:{_TENS})(?:[- ](?:one|two|three|four|five|six|seven|eight|nine))?)(?![\w.]*\d)', re.I)
# What makes a number mean something to the ear: a share, a multiple, a scale, an amount.
MEASURED = re.compile(r'[\s-]*(?:%|percent\b|per\s+cent\b|times\b|x\b|out\s+of\b|in\s+(?:a|every|each)\s+(?:hundred|ten|thousand)\b|'
                      r'(?:thousand|million|billion|hundred|dollars?|pounds?|euros?|seconds?|minutes?|hours?|days?|weeks?|months?|years?|'
                      r'words?|people|users?)\b)', re.I)


SCORED = re.compile(r'\bscor(?:e|es|ed|ing)\b', re.I)
PERCENT = re.compile(r'[\s-]*(?:%|percent\b|per\s+cent\b)', re.I)
RELATIVE = re.compile(r'[\s-]*(?:%|percent|per\s+cent)\s+(?:higher|lower|more|less|better|worse|cheaper|dearer|up|down)\b', re.I)


def score_problems(paragraphs):
    """Scores a 12-year-old cannot weigh, heard once: a number said as a score
    or points, with no share, multiple or scale to tell the ear what it means.
    A sentence that follows a score sentence and says a bare number is one
    too ("In its top gear, 58.")."""
    found, after_score = [], False
    for s in sentences(paragraphs):
        plain = _plain(s)
        talk = bool(SCORE_TALK.search(plain))
        bare = []
        for m in SCORE_NUMBER.finditer(plain):
            n = m.group(0)
            before = plain[:m.start()].split()
            if re.fullmatch(r'(?:19|20)\d\d', n):
                continue  # a year
            if before and re.match(r'[A-Z]', before[-1]) and not before[-1].endswith((',', '.')):
                continue  # a name's number: Opus 5, GPT 6.1
            # A test score given as a percentage is still a score; "40% higher" is a comparison.
            # Krish, 2026-10-18, of the article's "scored 57.6% for $2.94, against 52.3% for $15.83":
            # vague scores mean nothing to a reader. Kept in step with bareScores in
            # apps/control-plane/api/_publishChecks.ts.
            if SCORED.search(plain) and PERCENT.match(plain[m.end():]) and not RELATIVE.match(plain[m.end():]):
                bare.append(n + '%')
                continue
            if MEASURED.match(plain[m.end():]) or re.search(r'\bout\s+of\s*$', plain[:m.start()], re.I):
                continue  # a share, a multiple, an amount, or the scale itself ("out of 100")
            bare.append(n)
        if bare and (talk or after_score):
            found.append(f'it says a score with nothing to measure it against ("{bare[0]}" in "{s[:80]}"): a listener cannot tell '
                         'what the number means. Say it as a plain comparison ("did much better", "about a third higher", '
                         '"beat the new one"), a share or a multiple (house rule PLAIN_SCORES; Krish, 2026-10-16: '
                         '"What does 42 even mean?")')
        after_score = talk or bool(bare and after_score)
    return found


# A script with two takes of one cut (Krish, 2026-10-23: "Just put the first-person and the voiceover version in
# the one script box in the publish board for each video length. Once it goes to "Have a Prompt" I'll only read the
# part of the script that I need"). Each take starts on its own line "=== TAKE <n>: <what it is> ===" and is checked
# as a whole script of the cut on its own; words before the first marker are a note to him, never checked.
TAKE_MARKER = re.compile(r'^=== TAKE (\d+): (.+?) ===[ \t]*$', re.M)


def takes(text):
    """[(label, words)] for each take of a two-take script, in order, or [] for an ordinary script."""
    marks = list(TAKE_MARKER.finditer(text.replace('\r\n', '\n')))
    body = text.replace('\r\n', '\n')
    return [(f'take {m.group(1)} ({m.group(2).strip()})', body[m.end():marks[i + 1].start() if i + 1 < len(marks) else len(body)])
            for i, m in enumerate(marks)]


# House rule ONE_CONCRETE_THING (Ruling, Krish, 2026-11-16, of Growth's audience brief, change 3: "apply 1 to 6 from
# the next piece you make this week"). Instagram held people longest on named things (Higgsfield 44.6 s, Disney and
# Character.AI 39.7 s) and least on an abstract framing ("Every AI has two passports", 17.5 s, no share), so the first
# sentence of every cut names the thing. A name is a capitalised word other than an ordinary first word, I or AI; a
# number is a digit or a number word from three up (two passports is no number a leader pictures).
NUMBER_WORD = re.compile(r'\b(?:three|four|five|six|seven|eight|nine|ten|eleven|twelve|thirteen|fourteen|fifteen|sixteen|'
                         r'seventeen|eighteen|nineteen|twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety|hundred|'
                         r'thousand|million|billion|trillion|dozen)\b', re.I)
NOT_A_NAME = {'i', "i'm", "i've", "i'd", "i'll", 'ai', 'ok', 'okay'}
COMMON_FIRST = set('''a an the so and but now see this that these those what why how who whom whose when where which if
here there it its your you we they he she my our their every each most some many few imagine picture think meet last
next one two no not all just still yesterday today tonight right look listen remember there's here's it's that's
what's who's you're we're they're let's nobody everyone someone anyone everybody somebody before after in on at for
from by with as while because once then first finally suddenly maybe perhaps ever never always sometimes would could
should can do does did is are was were have has had will may might must let say said ask asked tell told'''.split())


def names_a_thing(sentence):
    """True when the sentence names something concrete: a digit, a number word from three up, or a capitalised
    name (house rule ONE_CONCRETE_THING)."""
    plain = _plain(sentence or '')
    if re.search(r'\d', plain) or NUMBER_WORD.search(plain):
        return True
    for i, token in enumerate(re.findall(r"[A-Za-z][A-Za-z0-9'\u2019&.-]*", plain)):
        bare = token.strip(".'\u2019-").replace('\u2019', "'")
        if not bare or not bare[0].isupper() or bare.lower() in NOT_A_NAME:
            continue
        if i == 0 and bare.lower() in COMMON_FIRST:
            continue
        return True
    return False


# House rule FOR_THE_LEADER (Ruling, Krish, 2026-11-16, of Growth's audience brief, change 4): within the first two
# sentences, what this changes for a business, in a leader's terms. Words cannot judge a stake, so this is a warning
# that names the miss; the read-back's readers judge it.
LEADER_STAKE = re.compile(r"\b(?:business(?:es)?|compan(?:y|ies)|firms?|teams?|staff|employees?|workforce|hir(?:e|es|ed|ing)|"
                          r"budgets?|boss(?:es)?|boards?|customers?|clients?|suppliers?|vendors?|contracts?|deals?|prices?|"
                          r"pricing|margins?|costs?|bills?|invoices?|sales|revenue|profits?|payroll|salar(?:y|ies)|"
                          r"shareholders?|investors?|leaders?|managers?|ceos?|cfos?|ctos?|coos?|office|competitors?|"
                          r"rivals?|jobs?|careers?|spend(?:s|ing)?|brands?|products?|markets?)\b", re.I)


def leader_stake_warning(beats):
    """A warning when the first two spoken sentences say nothing a business leader would recognise as their stake."""
    opening = ' '.join((sentences(beats) or [])[:2])
    if not opening or LEADER_STAKE.search(_plain(opening)):
        return None
    return (f'its first two sentences say nothing about what this changes for a business ("{_plain(opening)[:80]}"): '
            'say who it is for in a leader\'s terms, their budget, team, customers, suppliers or margin, by the second '
            'sentence (house rule FOR_THE_LEADER; a warning, not a refusal)')


def short_close_problems(beats, close=None):
    """The short cut under a minute (SHORT_CUT) keeps SCRIPT_CLOSE's last sentence, with his beat of what he would do
    at most one sentence or left out (house rule TWO_CUTS, Ruling, Krish, 2026-11-16)."""
    last = (sentences(beats) or [''])[-1]
    if _is_close(last, close):
        return []
    return [f'the short cut\'s last sentence must be exactly "{close or close_line()}" with nothing after it (house rules TWO_CUTS '
            f'and SCRIPT_CLOSE). It ends: "{_plain(last)[-90:]}"']


def problems(text, cut=None, series=None, lift=None, title=None):
    """Plain-words reasons this script is not ready, or [] when it passes.
    `cut` ('long' or 'short') adds the length rule; `series` (the piece's
    lane_slot) is accepted and ignored: the series line is retired (house rule
    SERIES_OPENER, 2026-10-21). The close (SCRIPT_CLOSE) holds for a script of
    SHORT_WORDS or more, and the reading gate (house rule R7) for every script. `lift` is the piece's lifted long
    cut (long_cut.lift_for), which holds the long cut to its own length."""
    parts = takes(text)
    if parts:
        return [f'{label}: {why}' for label, words in parts for why in problems(words, cut, series, lift, title)]
    found = []
    if UNCHECKED in text:
        found.append(f'some lines are marked {UNCHECKED}: add those facts to the article and run the fact check, or cut them')
    beats = spoken_paragraphs(text)
    words = ' '.join(beats).split()
    if not words:
        return found + ['no spoken words found: a script is only the words Krish says, one plain paragraph per thought (house rule SCRIPT_ONLY)']
    found += series_problems(beats, series)
    found += name_problems(' '.join(beats))
    found += rejected_problems(' '.join(beats))
    found += score_problems(beats)
    # A script recorded on the old lines still has its series line: the hook's room starts after it.
    opened = opener_of(' '.join(beats))
    hook = words[len(opened.split()):] if opened else words
    if '?' not in ' '.join(hook[:OPENING_WORDS]):
        found.append('it does not open on a question: say, in the first beat, the one question the script answers')
    first = (sentences([' '.join(hook)]) or [''])[0]
    if GREETING_OPENER.search(first):
        found.append(f'it opens on a greeting or an intro ("{first[:60]}"): open straight on the hook, in the first sentence, '
                     'with no "Hey guys", welcome or "in this video" in front of it (house rule HOOK_AND_CTA; Krish, '
                     '2026-11-05: "Stop opening with: Hey guys... Long intros")')
    extra = [name for rx, name in NOT_SPOKEN if rx.search(text)]
    if extra:
        found.append(f'it carries more than the words Krish says ({", ".join(extra)}): a script is only the spoken '
                     'words as plain paragraphs; shots go in the shot list and joke options beside it (house rule SCRIPT_ONLY)')
    close = lift['close'] if cut == 'short' and lift and lift.get('close') else None  # a short cut lifted for this piece
    if len(words) >= SHORT_WORDS:
        found += close_problems(beats, close)
    elif cut == 'short':
        found += short_close_problems(beats, close)
    if cut in CUTS and not names_a_thing(first):
        found.append(f'its first sentence names no concrete thing ("{_plain(first)[:70]}"): open on the piece\'s one named thing, '
                     'a product, company, person or number, then follow the money or the surprise (house rule ONE_CONCRETE_THING; '
                     'Ruling, Krish, 2026-11-16: "apply 1 to 6 from the next piece you make this week")')
    too = length_problem(words, cut, lift)
    if too:
        found.append(too)
    for beat in beats:
        quote_free = re.sub(r'"[^"]*"|\u201c[^\u201d]*\u201d', '', beat)
        if SPOKEN_STAMP.search(quote_free) or SPOKEN_LABEL.search(quote_free) or HEADING_MARKUP.search(beat):
            found.append(f'it speaks a heading or stamp aloud ("{beat[:70]}..."): say what the claim is and why it matters, '
                         'and leave REAL or THEATRE to the stamp on screen')
            break
    found += reading_problems(beats)
    found += listening_problems(beats, cut)
    found += intro_problems(beats, cut, lift, title)  # house rule INTRO_PATTERN, Ruling, Krish, 2026-11-17
    if cut == 'short':
        found += one_story_problems(beats)
    found += call_problems(beats)
    return found


# The call is retired (Ruling, Krish, 2026-11-24: "the signature format is the 5 Whys; get rid of everything that
# suggests predictions, calls, dated, odds or scores"). A piece lands on what this shows and an open question for the
# viewer; an opinion is said as "I reckon" or "I think". A spoken script that makes a call, forecasts to a date, states
# odds or says a confidence number is refused. A share ("Spotify keeps 30% of the royalties"), a past date ("by 2025 it
# had a million users") and "I'm not sure" are facts and doubt, not calls, and pass.
RULING_5_WHYS = ('Ruling, Krish, 2026-11-24: "the signature format is the 5 Whys; get rid of everything that suggests '
                 'predictions, calls, dated, odds or scores"')
_MONTHS = r'(?:January|February|March|April|May|June|July|August|September|October|November|December)'
_SPOKEN_NUMBER = (r'(?:\d{1,3}(?:\.\d+)?|(?:twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety)(?:[- ](?:one|two|three|four|'
                  r'five|six|seven|eight|nine))?|ten|eleven|twelve|thirteen|fourteen|fifteen|sixteen|seventeen|eighteen|nineteen|'
                  r'(?:a|one) hundred)')
CALL_SAID = [
    ('a call', re.compile(r"\b(?:(?:here(?:'s| is)|that(?:'s| is)|this is) (?:our|my) call|our call|my call (?:is|:)|the call is|"
                          r"(?:my|our) predictions?|(?:i|we) predict|mark (?:it|this|us|me) (?:right or wrong|on the day)|"
                          r"right or wrong on the day)", re.I)),
    ('odds', re.compile(r"\b(?:(?:the )?odds (?:are|favou?rs?)|long shot|(?:high|low|good|slim|strong|real|even) "
                        r"(?:probability|likelihood|chance) (?:of|that))\b|\b" + _SPOKEN_NUMBER +
                        r"\s?(?:%|per ?cent)\s*(?:chance|likely|likelihood|probability)\b", re.I)),
    ('a confidence number', re.compile(r"\b(?:how sure|how confident|confidence (?:level|score|rating|number|interval))\b|\b"
                                       + _SPOKEN_NUMBER + r"\s?(?:%|per ?cent)\s*(?:sure|confident|certain)\b", re.I)),
]
# A date the script forecasts to: "by the end of June 2027", "by 31 December 2027", "by mid-2027", for a year to come.
DATED = re.compile(r"\bby (?:the (?:end|middle|start) of |mid-?|early |late )?(?:\d{1,2}(?:st|nd|rd|th)? )?(?:" + _MONTHS
                   + r",? )?((?:19|20)\d\d)\b|\bby the end of next year\b", re.I)


# Same optional spoken form as packages/contracts/src/whys.ts.
def without_testable_forecast(text):
    import datetime as dt
    def checked(m):
        claim, deadline, source, wrong = m.groups()
        try:
            day = dt.datetime.strptime(deadline, '%d %B %Y').date()
        except ValueError:
            return m[0]
        if (day <= dt.date.today() or not re.match(r'^.{3,100}\bwill\b.{2,}\d', claim, re.I)
                or not re.search(r'\d', wrong)
                or not re.search(r'\b(?:[A-Z]{2,}|[A-Z][a-z]+ [A-Z][a-z]+)\b', source)
                or not re.search(r'\b(?:report|index|release|statistics|register|dataset|data|survey|bulletin|series|figures|filings|table|records)\b', source, re.I)
                or re.search(r'\b(?:ours?|internal|private|rumou?r|company|self.reported|unknown|TBD)\b', source, re.I)):
            return m[0]
        return ''
    return re.sub(r'\bI predict ([^.!?\n]{12,180}) by (\d{1,2} [A-Za-z]+ 20\d\d)\. Check ([^.!?\n]{8,140})\. I am wrong if ([^.!?\n]{10,160})\.',
                  checked, text, count=1, flags=re.I)


def call_problems(beats):
    """Where a spoken script still makes the retired call: a call, a dated forecast, odds or a confidence number."""
    text = re.sub(r'"[^"]*"|“[^”]*”', '', ' '.join(beats))  # a quoted source is reported, not said as ours
    rest = without_testable_forecast(text)
    said = [(kind, m.group(0)) for kind, rx in CALL_SAID for m in [rx.search(rest if kind == 'a call' else text)] if m]
    import datetime as _dt
    dated = next((m for m in DATED.finditer(rest) if not m.group(1) or int(m.group(1)) > _dt.date.today().year), None)
    if dated:
        said.append(('a dated forecast', dated.group(0)))
    return [f'it makes {kind} ("{words}"): a piece lands on what this shows and an open question for the viewer, a forecast needs a measurable '
            f'outcome, an independent public check, deadline and falsifier; never odds or a confidence number; say "So what this shows is ..." and hand the '
            f'viewer the question, and say an opinion as "I reckon" or "I think" ({RULING_5_WHYS})' for kind, words in said]


OPINION = re.compile(r"\b(?:my (?:bet|call|take|guess)|i think|i reckon|i'd bet|i would bet|if you ask me|"
                     r"i'm not convinced|i am not convinced|i don't buy|here's where i land)\b", re.I)


# A line saying the script, the video or the piece was made with AI (house
# rule NO_AI_DISCLOSURE_LINE). Krish, 2026-10-12: "Eliminate the "I made this with AI"
# entirely - no need, it's like verbal diahorrea", then "correct, make that a
# rule".
AI_LINE = re.compile(
    r"\b(?:i|we)(?:'ve| have)?\s+(?:\w+\s+){0,2}?(?:made|make|wrote|written|write|built|build|researched|produced|created)\s+"
    r"(?:all\s+of\s+)?(?:this|the\s+(?:video|script|piece|article|publication|newsletter))\b[^.!?]{0,40}?"
    r"\b(?:with|using|thanks\s+to)\b[^.!?]{0,30}?\b(?:claude|chatgpt|an?\s+ai|ai|a\s+model|an\s+llm)\b"
    r"|\bthis\s+(?:video|script|piece|article|publication|newsletter)\s+(?:was|is)\s+(?:made|written|built|produced)\s+"
    r"(?:with|by|using)\s+(?:the\s+help\s+of\s+)?(?:claude|chatgpt|an?\s+ai|ai)\b", re.I)


PERSONAL_INTRO = re.compile(r"\bI've been\b|\bI have been\b|\bbreak (?:it|this) down\b", re.I)
# A greeting or an intro in front of the hook (house rule HOOK_AND_CTA; Krish, 2026-11-05, sharing an Instagram
# checklist: "Stop opening with: Hey guys... Long intros. Logo animations"). Refused in the first sentence.
GREETING_OPENER = re.compile(
    r"^\W*(?:(?:hey|hi|hello|hiya|yo|good (?:morning|afternoon|evening))\b(?:,?\s*(?:guys|everyone|everybody|folks|all|there|team|friends))?"
    r"|welcome (?:back|to)\b|in (?:this|today'?s|the) (?:video|episode|short)\b|today,? (?:we're|we are|i'm|i am) (?:going to|gonna)\b"
    r"|before we (?:start|begin|get (?:into|started))\b|let me (?:start|begin) by\b)", re.I)
# Since 2026-10-21 the opening beat is the first thing said, with no series line before it: what he did
# with the thing ("I put GrokBot and Muse head to head"). The editor (scripts/quick-edit/kit.py) keeps
# reading PERSONAL_INTRO alone, so this wider net is for the warning only.
OPENING_DID = re.compile(r"\bI (?:put|tried|tested|compared|spent|used|asked|ran|read|looked|took|played)\b", re.I)


def warnings(text):
    """The sixth point, and the made-with-AI line, as warnings and never a refusal.

    Krish, 2026-10-09 (house rule VOICE_ON_CAMERA): the script is him reacting,
    with opinion and dry wit. A rule cannot grade a joke; it can see whether a
    script of a minute or more ever says an opinion as an opinion ("I reckon",
    "I think"), kept apart from the checked facts. Whether the wit
    landed is for him. And it can see a line saying the script was made with
    AI (house rule NO_AI_DISCLOSURE_LINE), which he ruled out of every script on
    2026-10-12: cut it."""
    parts = takes(text)
    if parts:
        return [f'{label}: {why}' for label, words in parts for why in warnings(words)]
    beats = spoken_paragraphs(text)
    words = ' '.join(beats).split()
    found = []
    stake = leader_stake_warning(beats)
    if stake:
        found.append(stake)
    if len(words) >= SHORT_WORDS and not OPINION.search(' '.join(beats)):
        found.append('it states no opinion as an opinion: somewhere say "I reckon" or "I think", kept apart '
                     'from the checked facts (house rule VOICE_ON_CAMERA; a warning, not a refusal)')
    for beat in beats:
        hit = AI_LINE.search(beat)
        if hit:
            found.append(f'it says it was made with AI ("{hit.group(0)[:80]}"): cut the line; Krish, 2026-10-12: "Eliminate the '
                         '"I made this with AI" entirely" (house rule NO_AI_DISCLOSURE_LINE; a warning, not a refusal)')
            break
    # PERSONAL_INTRO (Krish, 2026-10-13): the script opens on what he's been doing with
    # the thing and why it matters. Since 2026-10-21 there is no series line before it,
    # so the opening beat is the first one; a script recorded on the old lines has it second.
    first = (sentences(beats[:1]) or [''])[0]
    if len(words) >= SHORT_WORDS and PERSONAL_INTRO.search(first) and not OPENING_DID.search(first):
        # Krish, 2026-11-05, asked how his personal line meets "no long intros": "Hook first, then you".
        found.append('the script opens on your personal line ("' + first[:60] + '"): put the hook first, in the first '
                     'sentence, and your line second or third (house rules HOOK_AND_CTA and PERSONAL_INTRO; a warning, not a refusal)')
    elif len(words) >= SHORT_WORDS and not (PERSONAL_INTRO.search(' '.join(beats[:2])) or OPENING_DID.search(beats[0])):
        found.append('the opening beat does not open the way Krish would: the hook first ("I put GrokBot and Muse head to head"), '
                     'then, second or third, what you have been doing with the thing, why it matters, and that you wanted to break '
                     'it down (house rule PERSONAL_INTRO; his line is in config/golden-examples.json; a warning, not a refusal)')
    # How he says it, measured from his takes (SCRIPT_AS_HE_TALKS).
    found += spoken_habit_warnings(beats)
    # The share of long words: a rough figure (names left out), told, never refused.
    if beats:
        r = reading(beats)
        if r['long_word_share'] > LONG_WORD_SHARE:
            found.append(f'{r["long_word_share"]:.0%} of its words have three syllables or more (above {LONG_WORD_SHARE:.0%}): '
                         f'{", ".join(r["long_words"][:12])}; swap the ones you can for short words (house rule R7; a warning, not a refusal)')
    return found


LONG_WORD_SHARE = 0.06  # long words above this share are told, never refused

# How Krish says a script, measured from his takes (house rule SCRIPT_AS_HE_TALKS;
# docs/narration/week-of-12-oct): about one sentence in three opens with one of
# these, in every take, about twice the scripts' share.
JOINERS = ('so', 'and', 'but', 'now', 'see')
JOINER_SHARE = 0.25
# Krish, 2026-10-23, of Wednesday's teleprompter script: "the choppy rhythm, sounds robotic".
# His takes average 10 to 15 words a sentence with no run of short ones; the scripts he
# found robotic averaged about 8, with two or three runs of three sentences of five words
# or fewer. A lone short line stays for a punchline.
CHOPPY_AVERAGE = 9.5
CHOPPY_WORDS = 5
# A landing label said on its own ("What this shows:"). The old prediction labels are caught here too, and the call
# itself is refused by call_problems (Ruling, Krish, 2026-11-24).
BARE_LANDING = re.compile(r"^\s*(?:(?:so )?what (?:this|that|it) shows\s*[:.]|the landing\s*[:.]|my prediction\s*[:.]|"
                          r"here'?s my bet\s*[:.]|my bet\s*[:.])\s*$", re.I)
DAY_DEADLINE = re.compile(r"\b\d{1,2}(?:st|nd|rd|th)?\s+(?:January|February|March|April|May|June|July|August|September|October|November|December)"
                          r"\s+20\d\d\b")
HIS_WORDS = [(re.compile(r"\bnobody\b", re.I), '"no one", not "nobody"'),
             (re.compile(r"\b(?:my bet|I bet|I'd bet)\b", re.I), '"I reckon", not "my bet" or "I bet"')]


def spoken_habit_warnings(beats):
    """Where a script is not written the way he says it (house rule
    SCRIPT_AS_HE_TALKS): warnings, never refusals."""
    found = []
    sents = [x for b in beats for x in re.split(r'(?<=[.!?])\s+', b) if words_of(x)]
    if len(sents) >= 12:
        share = sum(1 for x in sents if words_of(x)[0].lower() in JOINERS) / len(sents)
        if share < JOINER_SHARE:
            found.append(f'only {share:.0%} of its sentences open with So, And, But, Now or See; he opens about one in three that way '
                         'in every take (So before a result or the landing, "Now," before a new step or a question): say the link in '
                         'the opening word (house rule SCRIPT_AS_HE_TALKS; a warning, not a refusal)')
    if len(sents) >= 12:
        lengths = [len(words_of(x)) for x in sents]
        average = sum(lengths) / len(lengths)
        runs, run = 0, 0
        for n in lengths:
            run = run + 1 if n <= CHOPPY_WORDS else 0
            runs += run == 3
        if average < CHOPPY_AVERAGE or runs:
            found.append(f'it reads choppy, which sounds robotic aloud: its sentences average {average:.1f} words'
                         + (f', with {runs} run{"s" if runs > 1 else ""} of three or more sentences of {CHOPPY_WORDS} words or fewer' if runs else '')
                         + '; he talks in sentences of 10 to 15 words joined with so, and or but (Krish, 2026-10-23: "the choppy rhythm, '
                         'sounds robotic"): join the short ones into one flowing sentence and keep a lone short line for a punchline '
                         '(house rule SCRIPT_AS_HE_TALKS; a warning, not a refusal)')
    for x in sents:
        if BARE_LANDING.match(x):
            found.append(f'"{x.strip()}" stands alone; he never says a label on its own: run it into what the piece found, "So '
                         'what this shows is..." (house rule SCRIPT_AS_HE_TALKS; a warning, not a refusal)')
            break
    text = ' '.join(beats)
    day = DAY_DEADLINE.search(text)
    if day:
        found.append(f'"{day.group(0)}" is a day number; he says a date as a period ("at the end of December 2025"): keep the '
                     'exact day in the article. A forecast to a date is refused, never warned (call_problems; Ruling, Krish, '
                     '2026-11-24) (house rule SCRIPT_AS_HE_TALKS; a warning, not a refusal)')
    for rx, say in HIS_WORDS:
        if rx.search(text):
            found.append(f'write his words: {say} (house rule SCRIPT_AS_HE_TALKS; a warning, not a refusal)')
    return found


# ---------------------------------------------------------------- what a listener can hold

# Ruling (Krish, 2026-10-31): "I still feel like all my video scripts are a little bit
# hard to follow", then "Yes, a hard rule" (house rule LISTENING). The reading gate above
# passed every script of 19 to 30 October (their sentences average 8 to 11 words), yet
# they said up to 24 figures and named up to 27 things, and their closes ran to 11
# sentences of orders. Short sentences do not make a script easy to hear; how much it
# asks the listener to hold does. The limits are LISTENING in the house rules; a year is
# a date, not a figure to hold. docs/plans/2026-10-31-script-clarity-audit.md.
FIGURE = re.compile(r"[$\u00a3\u20ac]?\b\d[\d,.]*(?:%|\s*(?:per\s*cent|percent))?|\b(?:twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety|"
                    r"hundred|thousand|million|billion|trillion|half a million)(?:[- ]\w+)?(?:\s+(?:per\s*cent|percent|dollars|pounds))?", re.I)
YEAR = re.compile(r"^(?:19|20)\d\d$")
NAME = re.compile(r"\b((?:[A-Z][a-z]+(?:[.-][A-Z]?[a-z]+)*|[A-Z]{2,}[a-z]*)(?:\s+(?:[A-Z][a-z]+|[A-Z]{2,}))*)\b")
NOT_NAMES = {'I', 'AI', 'OK', 'US', 'UK', 'January', 'February', 'March', 'April', 'May', 'June', 'July', 'August',
             'September', 'October', 'November', 'December', 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday',
             'Saturday', 'Sunday', 'Here', 'So', 'And', 'But', 'Now', 'See', 'The', 'Yes', 'No'}
ORDER = re.compile(r"^(?:and\s+|then\s+|so\s+|first,?\s+|second,?\s+|third,?\s+|now,?\s+)?(?:pick|ask|look|give|make|check|write|tell|"
                   r"find|set|decide|line|keep|put|try|name|connect|let|start|stop|use|get|send|move|note|go|read|plan|build|"
                   r"learn|change|turn|book|call|test|compare|list|choose|cut|hand)\b|\b(?:you should|you must|you need to|make sure|"
                   r"decide now|don't forget)\b", re.I)
FIRST_PERSON = re.compile(r"\b(?:I|I'd|I'm|I'll|I've|me|my)\b|\bI\u2019(?:d|m|ll|ve)\b")


@functools.lru_cache(maxsize=None)
def listen_rules():
    """The listening gate's numbers (LISTENING in the house rules)."""
    rules = house_block('LISTENING')
    for key in ('long', 'short', 'feature', 'close_most_sentences', 'close_most_orders'):
        if key not in rules:
            raise ValueError(f'LISTENING has no {key}')
    return rules


def figures_in(text):
    """The figures a listener is asked to hold: amounts, counts and shares, not years."""
    out = [m.group(0).strip().rstrip('.,;:') for m in FIGURE.finditer(text)]
    return [f for f in out if f and not YEAR.match(f)]


def names_in(sents):
    """The distinct names a listener meets (a capital word not opening its sentence)."""
    seen = []
    for x in sents:
        for m in NAME.finditer(x.strip()):
            name = m.group(1)
            if not m.start():  # the sentence opener: drop its first word, keep a name after it
                name = ' '.join(name.split()[1:])
            if name and name not in NOT_NAMES and name not in seen:
                seen.append(name)
    return seen


def close_orders(beats, close=None):
    """The close (the sentences of the beat before the last line, the last line left out) and which are orders."""
    sents_by_beat = [sentences([b]) for b in beats]
    flat = [(i, x) for i, ss in enumerate(sents_by_beat) for x in ss]
    if not flat:
        return [], []
    # The last line is left out when it is the line or another line naming makeyourmindup (the retired one among them),
    # so a script ending on the wrong line is told about that line once, and its close beat is still read as its close.
    body = flat[:-1] if _is_close(flat[-1][1], close) or OUTRO.search(flat[-1][1]) else flat
    if not body:
        return [], []
    beat = body[-1][0]
    tail = [x for i, x in body if i == beat]
    return tail, [x for x in tail if ORDER.search(x.strip())]


def cut_by_length(count):
    """The cut a script's length says it is, or None between the cuts."""
    for name, (low, high, _) in CUTS.items():
        if low * 0.9 <= count <= high * 1.1:
            return name
    return None


# House rule ONE_STORY_SHORT (Ruling, Krish, 2026-11-17): a short cut (the 90-second vertical) follows one clear story thread
# from start to end. Wed 18's short cut brought in a second company beside the story ("his boss has read that Curative, an
# insurer, binned its sales software"), then teased it ("And Curative? That story's in the full video."); he cut it: "cut
# curative, one story only is critical for 90 second pieces", then "permanent rule for 90 second videos, only one clear
# story thread". These catch the words that bring in a second story; the separate reader judges the rest.
ONE_STORY_SAID = ('Krish, 2026-11-17: "cut curative, one story only is critical for 90 second pieces"; '
                  '"only one clear story thread"')
SECOND_STORY = (
    (re.compile(r"\b(?:that|this|the|its|their|whose|his|her)\s+(?:whole\s+|full\s+)?(?:story|one|tale)(?:'s|\s+is|\s+are)?\s+"
                r"(?:all\s+)?in\s+the\s+(?:full|long|longer|five[- ]minute|5[- ]minute)\s+(?:video|cut|version|piece)", re.I),
     'it teases another story into the full video'),
    (re.compile(r"\b(?:more|the\s+rest)\s+(?:of\s+(?:that|this|it)\s+)?(?:is\s+|are\s+)?in\s+the\s+(?:full|long|longer)\s+(?:video|cut|version)", re.I),
     'it teases another story into the full video'),
    (re.compile(r"\banother\s+(?:company|firm|business|example|story|case)\b|\bcase\s+in\s+point\b|"
                r"\bsame\s+(?:thing|story)\s+(?:happened\s+)?(?:at|with)\b|\btake\s+(?:another|a\s+second)\b", re.I),
     'it brings in a second example'),
)
# A company brought in by what it is ("Curative, an insurer,"): two of them in a short cut are two stories.
INTRODUCED = re.compile(r"\b([A-Z][\w&.'-]+(?:\s+[A-Z][\w&.'-]+)*),\s+(?:an?|the)\s+(?:[A-Za-z-]+\s+){0,3}?"
                        r"(?:company|firm|insurer|bank|startup|start-up|lab|maker|retailer|chain|giant|group|business|platform|"
                        r"agency|provider|seller|network|carrier|brand|airline|hospital|charity|council|school|university|app)\b")


def one_story_problems(beats):
    """Why a short cut tells more than one story (house rule ONE_STORY_SHORT), or []."""
    text = ' '.join(beats)
    found = []
    for rx, why in SECOND_STORY:
        hit = rx.search(text)
        if hit and why not in ' '.join(found):
            found.append(f'{why} ("{hit.group(0)}"): a short cut follows one story thread from start to end, with no second '
                         f'example, side-story or named case, not even as a teaser; give it to the long cut or the article '
                         f'(house rule ONE_STORY_SHORT; {ONE_STORY_SAID})')
    introduced = list(dict.fromkeys(m.group(1) for m in INTRODUCED.finditer(text)))
    if len(introduced) > 1:
        found.append(f'it brings in {len(introduced)} companies by what they are ({", ".join(introduced)}): a short cut follows one '
                     f'story thread, so keep the one the story is about and give the other to the long cut or the article '
                     f'(house rule ONE_STORY_SHORT; {ONE_STORY_SAID})')
    return found


def listening_problems(beats, cut=None):
    """Why a listener could not hold this script, heard once (house rule LISTENING), or []."""
    if not beats:
        return []
    text = ' '.join(beats)
    cut = cut if cut in ('long', 'short', 'feature') else cut_by_length(len(text.split()))
    if cut not in ('long', 'short', 'feature'):
        return []
    limit = listen_rules()[cut]
    found = []
    figs = figures_in(text)
    if len(figs) > limit['figures']:
        found.append(f'it asks the listener to hold {len(figs)} figures ({", ".join(figs[:10])}); a {cut} cut keeps at most '
                     f'{limit["figures"]}: keep the ones the story turns on, say them the way people do ("one in four"), and leave '
                     'the rest to the article (house rule LISTENING, Krish, 2026-10-31: "a little bit hard to follow")')
    names = names_in(sentences(beats))
    if len(names) > limit['names']:
        story = ('one story thread and no side-story (ONE_STORY_SHORT)' if cut == 'short'
                 else 'one main story, any other example coherently explained as further evidence or a counterpoint')
        found.append(f'it names {len(names)} things ({", ".join(names[:12])}); a {cut} cut keeps about {limit["names"]}: {story}, '
                     'and the rest to the article (house rule LISTENING, Krish, 2026-10-31)')
    return found

# The intro (house rule INTRO_PATTERN). Ruling (Krish, 2026-11-17): "how can you encode this intro style for the future? I
# want my introductions to be consistent, particularly the 90 second ones". His two intros are the reference
# (config/script-floor/intros.json): a named player and a surprising fact, why it is strange, the viewer's own world, then
# a "Let's..." turn and the title spoken as a question, which the video shows as its title. The check holds the first
# paragraph of every long cut, and of every short cut config/short-cuts.json lifts, to those beats; an unlifted vertical
# is exempt until Krish rules on it (the off-day voiceover shorts are not his on-camera intros).
INTRO_RULING = ('house rule INTRO_PATTERN; Ruling, Krish, 2026-11-17: "how can you encode this intro style for the future? '
                'I want my introductions to be consistent, particularly the 90 second ones"')
INTRO_MOST_WORDS = {'long': 85, 'short': 50}
LETS = re.compile(r"\bLet(?:'|’)s\b", re.I)
INTRO_NOT_NAMES = NOT_NAMES | {'Does', 'Do', 'Did', 'Is', 'Are', 'Was', 'Were', 'It', 'This', 'That', 'These', 'Those', 'There', 'They',
                               'We', 'You', 'He', 'She', 'What', 'Why', 'How', 'When', 'Where', 'Who', 'Which', 'If', 'Then', 'Imagine',
                               'Let', 'Every', 'Most', 'Some', 'Many', 'One', 'Two', 'Three', 'A', 'An', 'In', 'On', 'At', 'To', 'Of',
                               'For', 'With', 'Not', 'Just', 'Even', 'Still', 'Yet', 'Or', 'As', 'My', 'Your', 'Our', 'His', 'Her', 'Its'}
_TOKEN = re.compile(r"[A-Za-z][A-Za-z0-9]*(?:[.'’-][A-Za-z0-9]+)*")


def intro_names(sentence, named=frozenset()):
    """The company or person names in one sentence: a capitalised word that is not the sentence's first word alone (the
    first word counts only when it is written like a brand, TikTok or OpenAI, a second capitalised word follows it, or the
    script also writes it capitalised mid-sentence, as his own "Claude uses a ton of other companies' software" does)."""
    tokens = _TOKEN.findall(sentence)
    caps = [t[0].isupper() and t.split("'")[0].split('’')[0] not in INTRO_NOT_NAMES for t in tokens]
    out = []
    for i, token in enumerate(tokens):
        if not caps[i]:
            continue
        brand = bool(re.search(r'[a-z][A-Z]|[A-Z]{2,}', token))
        if i == 0 and not (brand or (len(tokens) > 1 and caps[1]) or token in named):
            continue
        out.append(token)
    return out


def _norm(text):
    return re.sub(r'\s+', ' ', re.sub(r'[^a-z0-9 ]+', ' ', str(text).lower().replace('’', "'").replace("'", ''))).strip()


def intro_title(paragraph, declared=None):
    """The title line the intro speaks: the declared one when it is said in the paragraph, else its last question."""
    if declared:
        return declared if _norm(declared) in _norm(paragraph) else None
    questions = [x for x in sentences([paragraph]) if x.endswith('?')]
    return questions[-1] if questions else None


def intro_applies(cut, lift=None):
    """True for every long cut and every short cut config/short-cuts.json lifts; an unlifted vertical is exempt."""
    return cut == 'long' or (cut == 'short' and bool(lift and lift.get('close')))


def intro_problems(beats, cut, lift=None, declared=None):
    """Why the first paragraph is not his intro (house rule INTRO_PATTERN), or []."""
    if not beats or not intro_applies(cut, lift):
        return []
    para = beats[0]
    sents = sentences([para])
    found = []
    named = frozenset(t for x in sentences(beats) for t in _TOKEN.findall(x)[1:]
                      if t[0].isupper() and t not in INTRO_NOT_NAMES)
    if not any(intro_names(x, named) for x in sents[:2]):
        found.append('the intro opens on no named company or person in its first two sentences: his intros open on a surprising '
                     'fact about a named player ("Anthropic, which makes Claude, subscribe to other tools...")')
    if not LETS.search(para):
        found.append('the intro has no "Let\'s..." turn (Let\'s find out, Let\'s dive in) leading into the title')
    if not any(x.endswith('?') for x in sents) or (declared and not intro_title(para, declared)):
        found.append('the intro does not speak the title as a question' + (f' ("{declared}")' if declared else '')
                     + ': the title is a question the video shows as its title')
    cap = INTRO_MOST_WORDS['short' if cut == 'short' else 'long']
    n = len(re.findall(r"[A-Za-z0-9][A-Za-z0-9'\u2019.,-]*", para))  # words, not stray punctuation
    if n > cap:
        found.append(f'the intro is {n} words; a {"90-second" if cut == "short" else "5-minute"} cut holds it to {cap}: compress the four beats, never a different opening')
    return [f'{p} ({INTRO_RULING})' for p in found]


def title_of(text, cut=None, lift=None, declared=None):
    """The title line a script's intro speaks (printed as TITLE <line>), or None when the intro check does not apply or finds none."""
    beats = spoken_paragraphs(text)
    if not beats or not intro_applies(cut, lift):
        return None
    return intro_title(beats[0], declared)


CHAPTER_START = re.compile(r'starts:\s*"([^"]+)"')


def chapter_problems(text, chapters):
    """Why a chapter list beside a script (<script>.chapters.md) no longer
    fits it, or []. Each chapter's "starts:" words must be said in the
    script, in the list's order: once a script is cut, a stale start would
    put a YouTube or Spotify chapter on words that are never said."""
    said = _plain(' '.join(spoken_paragraphs(text)))
    found, at = [], 0
    for want in CHAPTER_START.findall(chapters):
        where = said.find(_plain(want), at)
        if where < 0:
            where_any = said.find(_plain(want))
            found.append(f'chapter start "{want}" is ' + ('said before the chapter above it' if where_any >= 0 else 'not in the script')
                         + '; fix the .chapters.md beside it')
        else:
            at = where
    return found


def check_file(path, cut=None, series=None, lift=None, title=None):
    text = Path(path).read_text(encoding='utf-8-sig')
    found = problems(text, cut or cut_of(Path(path).name), series, lift, title)
    chapters = Path(path).with_suffix('.chapters.md')
    if chapters.is_file():
        found += chapter_problems(text, chapters.read_text(encoding='utf-8-sig'))
    return found


def warn_file(path):
    return warnings(Path(path).read_text(encoding='utf-8-sig'))


# ---------------------------------------------------------------- self-test

HIGGSFIELD_V1 = '''Higgsfield, taken apart: the video script (about 3 minutes)
Square brackets say what is on screen. Everything else is said to camera.

\\[To camera\\] Before OpenAI shut down Sora, its biggest customer, Tech Times reported, was a company called Higgsfield. Then in September, Higgsfield's founder said it had crossed a billion dollars a year. So we took it apart.

\\[On screen: 4 WEEKS x 13\\] One: the billion. Real, with small print. The founder says they take the last four weeks of sales and multiply by thirteen. It's a pace, worked out from four weeks.

\\[On screen: OUR CALL\\] Our call: by the end of June 2027, Higgsfield raises money at a valuation of ten billion dollars or more. Eighty-five per cent sure.
'''

HIGGSFIELD_V2_END = '''[To camera]
In September, the boss of an AI video company called Higgsfield said it had crossed a billion dollars a year in sales. So is that billion real? Let's take it apart.

[On screen: THEATRE stamp]
Now the one bit that's theatre. On a podcast, the founder was asked, "You don't do paid?" He said, "We don't do paid." That's paid advertising in a nicer jacket. ''' + ' '.join(['More words that fill the middle of the script.'] * 20) + '''

[On screen: OUR CALL, BY 30 JUNE 2027, 85%]
So here's our call. By the end of June 2027, Higgsfield raises money at a valuation of ten billion dollars or more. How sure are we? Eighty-five per cent.

[End card, added in the edit]

Changes from version 1, and why
- No spoken sign-off.
'''

# The ladder lands on what this shows and an open question (Ruling, Krish, 2026-11-24); the call it replaced is refused.
GOOD_LANDING = ('So what this shows is that the billion is a pace, worked out from four weeks of sales. '
                'And the question that leaves you with: would you trust a number no one can check?')
OLD_CALL_CLOSE = "So here's our call. We're eighty-five per cent sure, and we'll mark it right or wrong on the day."

GOOD = '''Higgsfield says it crossed a billion dollars a year.

So how do you lose your biggest supplier and keep growing? Let's take it apart.

One claim doesn't stand up. On a podcast, the founder was asked if Higgsfield pays for advertising. "We don't do paid," he said. ''' + ' '.join(['More words that fill the middle of the script.'] * 20) + '''

''' + GOOD_LANDING + '''

If I ran an AI firm, I'd do one thing. I'd show everyone how I count my sales.

The full story is free at makeyourmindup.ai.
'''

ONE_OFF = '''# 01 A one-off

## Script

**[0:00]**

**Say:** Why does your AI sound like a stranger? Because it has never met you.

*On screen:* Face.

**[0:10]**

**Say:** ''' + ' '.join(['Words that carry the middle of the script along.'] * 20) + '''

**[2:00]**

**Say:** So, this week: write your five lines. That's makeyourmindup. Make your mind up.

*On screen:* Full face.

## Before you record

- A note that is never spoken: REAL.
'''


def self_test():
    failures, count = [], 0

    def check(label, got, want):
        nonlocal count
        count += 1
        if got != want:
            failures.append(f'{label}: got {got!r}, want {want!r}')

    # House rule ONE_STORY_SHORT (Krish, 2026-11-17): Wed 18's short cut with Curative beside the story, as it was written.
    curative = ['So he tries vibe coding instead. Now he wants to build a bot for your customers over a weekend. And his boss '
                'has read that Curative, an insurer, binned its sales software and built its own.',
                "So what did Anthropic do? It went shopping. It bought a help desk bot. And Curative? That story's in the full video."]
    told = one_story_problems(curative)
    check('Wed 18\'s short cut with Curative teased into the full video is refused, citing his words',
          (len(told) >= 1, all('ONE_STORY_SHORT' in p and 'cut curative' in p for p in told)), (True, True))
    check('the same short cut without Curative passes',
          one_story_problems(['So he tries vibe coding instead. Now he wants to build a bot for your customers over a weekend.',
                              'So what did Anthropic do? It went shopping. It bought a help desk bot, and that bot runs on Claude.']), [])
    check('two companies brought in by what they are are two stories',
          len(one_story_problems(['Anthropic, the AI lab, bought a help desk bot. Curative, an insurer, built its own.'])), 1)
    check('another example and "case in point" are a second story',
          [bool(one_story_problems([t])) for t in ('Another company did the same.', 'Case in point: Klarna.', 'The labs bought it.')],
          [True, True, False])
    check('a short script is checked for one story, a long one is not',
          (any('ONE_STORY_SHORT' in p for p in problems('\n\n'.join(curative), 'short')),
           any('ONE_STORY_SHORT' in p for p in problems('\n\n'.join(curative), 'long'))), (True, False))

    v1 = problems(HIGGSFIELD_V1)
    check('version 1 has no opening question', any('open on a question' in p for p in v1), True)
    check('version 1 speaks a heading', any('heading or stamp' in p for p in v1), True)
    v2 = problems(HIGGSFIELD_V2_END)
    check('version 2 ends on the number', any('SCRIPT_CLOSE' in p for p in v2), True)
    check('version 2 opens on a question', any('open on a question' in p for p in v2), False)
    check('a quoted "We don\'t do paid" is no heading', any('heading or stamp' in p for p in v2), False)
    check('version 3 shape passes', problems(GOOD), [])
    check('unchecked facts block it', any(UNCHECKED in p for p in problems(GOOD + '\n[NOT YET FACT-CHECKED]\n')), True)
    one_off = problems(ONE_OFF)
    check('a script with Say: lines, timings and notes is more than words', any('SCRIPT_ONLY' in p for p in one_off), True)
    check('stage directions are more than words', any('SCRIPT_ONLY' in p for p in problems(HIGGSFIELD_V1)), True)
    # House rule SCRIPT_CLOSE (Krish, 2026-10-21, then 2026-11-14): the beat, then exactly one last sentence.
    line = close_line()
    check('the last line is read from the house rules, and it is the one Krish\'s voice check passes',
          (line, bool(BANNED_LAST.search(line))), ('The full story is free at makeyourmindup.ai.', False))
    check('the old close (series sign-off and a question) is refused on its last sentence',
          any('last sentence must be exactly' in p for p in problems(GOOD.replace(line, "That's under.the.hood for this week. The full teardown is free at makeyourmindup.ai. What do you think? Make your mind up."))), True)
    retired = [p for p in problems(GOOD.replace(line, RETIRED_CLOSE)) if 'SCRIPT_CLOSE' in p]
    check('the line of 2026-10-21 is refused because the voice check bans its phrase, naming the ruling and the line to say',
          (len(retired), 'voice check bans' in ''.join(retired), '"stick to voice check"' in ''.join(retired), line in ''.join(retired)), (1, True, True, True))
    check('the banned phrase in any other last line, in any case or with a hyphen, is refused the same way',
          [any('voice check bans' in p for p in problems(GOOD.replace(line, t))) for t in
           (RETIRED_CLOSE.upper(), RETIRED_CLOSE.replace(' dive', '-dive'), 'Read it at makeyourmindup.ai.')], [True, True, False])
    check('the retired lead-in is refused (Krish, 2026-10-31)',
          any('Krish retired on 2026-10-31' in p for p in problems(GOOD.replace("If I ran an AI firm", "Here's what I'd do with this info if I were you. If I ran an AI firm"))), True)
    check('a last sentence that is not the line is refused, with the sign-off named',
          any('last sentence must be exactly' in p for p in problems(GOOD.replace(line, 'Find us at makeyourmindup.ai.'))), True)
    check('anything after the line is refused', any('last sentence must be exactly' in p for p in problems(GOOD + "\nMake your mind up.\n")), True)
    check('the line in any case passes', problems(GOOD.replace(line, line.lower())), [])
    check('a close in the third person is refused', any('own first person' in p for p in problems(GOOD.replace(
          "If I ran an AI firm, I'd do one thing. I'd show everyone how I count my sales.", "Firms that count their sales openly win trust."))), True)
    check('notes after the script are never spoken', any('heading or stamp' in p for p in problems(ONE_OFF)), False)
    short = 'Why does it matter? Because the price doubled. That is the whole story.\n'
    check('a short hook needs no outro', problems(short), [])
    once = reading(['Models are the AI engines underneath. ChatGPT has lots of models now.'])['jargon']
    check('a word explained once stays explained for the rest of the script', 'models' in once or 'model' in once, False)
    def warns(t):
        # The voice check alone: the intro and the spoken-habit warnings have their own tests.
        return [w for w in warnings(t) if 'PERSONAL_INTRO' not in w and 'SCRIPT_AS_HE_TALKS' not in w and 'LISTENING' not in w]
    check('a long script with no opinion gets a warning, never a refusal', len(warns(GOOD)), 1)
    check('a script whose opening beat skips the personal intro gets a PERSONAL_INTRO warning',
          any('PERSONAL_INTRO' in w for w in warnings(GOOD)), True)
    check('"I put GrokBot and Muse head to head" is the opening he asked for (2026-10-21): no warning',
          any('PERSONAL_INTRO' in w for w in warnings(GOOD.replace('Higgsfield says it crossed a billion dollars a year.', 'I put GrokBot and Muse head to head.'))), False)
    old_draft = open(Path(__file__).resolve().parents[2] / 'docs/plans/2026-10-14-draft-script.md', encoding='utf-8').read()
    check("his intro, \"I've been having a little play around with...\", as the first sentence is now told to come after the hook (2026-11-05)",
          any('put the hook first' in w for w in warnings(old_draft)), True)
    check('the hook first and his personal line second clears it',
          any('PERSONAL_INTRO' in w for w in warnings(GOOD.replace('Higgsfield says it crossed a billion dollars a year.',
              "Higgsfield says it crossed a billion dollars a year. I've been playing with it, and I wanted to break it down for you."))), False)
    for opener in ('Hey guys, Higgsfield says', 'Welcome back. Higgsfield says', 'In this video, Higgsfield says', 'Hi everyone. Higgsfield says'):
        check(f'"{opener[:16]}..." in front of the hook is refused (HOOK_AND_CTA, 2026-11-05)',
              any('greeting or an intro' in x for x in problems(GOOD.replace('Higgsfield says', opener, 1))), True)
    check('a hook that starts with a plain claim is not taken for a greeting',
          any('greeting or an intro' in x for x in problems(GOOD)), False)
    talky = ' '.join(['So it costs more. And nobody checks. Now, is that fair? The app starts low.'] * 4)
    flat = ' '.join(['It costs more. People never check. Is that fair? The app starts low.'] * 4)
    check('a script that opens few sentences with a joiner is warned; one written his way is not',
          (any('So, And, But, Now or See' in w for w in spoken_habit_warnings([flat])),
           any('So, And, But, Now or See' in w for w in spoken_habit_warnings([talky]))), (True, False))
    bare = [w for w in spoken_habit_warnings(['What this shows:', 'On 31 December 2025, it shipped.']) if 'stands alone' in w]
    check('a bare "What this shows:" is warned towards "So what this shows is...", with no prediction in the advice; a day number is warned',
          (len(bare), 'So what this shows is' in ''.join(bare), 'prediction' in ''.join(bare).lower(),
           any('day number' in w and 'prediction record' not in w for w in spoken_habit_warnings(['On 31 December 2025, it shipped.']))),
          (1, True, False, True))
    # The call is retired (Ruling, Krish, 2026-11-24): GOOD's old close is refused, quoting the ruling.
    old = [p for p in problems(GOOD.replace(GOOD_LANDING, OLD_CALL_CLOSE)) if 'the signature format is the 5 Whys' in p]
    check("GOOD's old close (\"So here's our call. We're eighty-five per cent sure...\") is refused, quoting the ruling",
          (len(old) >= 2, any('a call' in p for p in old), any('a confidence number' in p for p in old)), (True, True, True))
    for said in ("We're 85 per cent sure it happens.", "So here's our call: it happens.", "And we'll mark it right or wrong.",
                 'So my prediction is that it happens.', "There's a 70% chance labels fold.", 'How sure are we? Very.',
                 'By the end of June 2099, Higgsfield raises money.', 'By 31 December 2099, one of them signs.'):
        check(f'"{said}" in a script is refused as a call', bool(call_problems([said])), True)
    for said in ("Spotify now keeps 30% of every AI track's royalties.", 'By 2025 it had a million users.',
                 "I'm not sure that adds up.", 'I reckon the billion is a pace.', 'I think the deal holds.',
                 'He said, "We are ninety per cent sure."'):
        check(f'"{said}" is not a call', call_problems([said]), [])
    flowing = ' '.join(['So the price went up last year, and most firms never noticed it on the bill.'] * 12)
    robotic = ' '.join(['The price went up. Nobody noticed. It was on the bill. Then it doubled.'] * 4)
    check('a choppy script is warned that it sounds robotic (Krish, 2026-10-23); one that flows the way he talks is not',
          (any('sounds robotic' in w for w in spoken_habit_warnings([robotic])),
           any('sounds robotic' in w for w in spoken_habit_warnings([flowing]))), (True, False))
    check('"nobody" is warned towards his "no one"', any('"no one"' in w for w in spoken_habit_warnings([talky])), True)
    check('a long script that says "I reckon" passes the voice check',
          warns(GOOD.replace('So what this shows is', 'So I reckon what this shows is')), [])
    check('the voice check now asks for "I reckon" or "I think", never "my call"',
          any('"I reckon" or "I think"' in w and 'my call' not in w for w in warns(GOOD)), True)
    check('a short hook needs no opinion', warnings(short), [])
    # House rule NO_AI_DISCLOSURE_LINE: the line Krish cut from Monday's and Friday's scripts on 2026-10-12.
    said_ai = warnings(GOOD.replace('So what this shows is', "I reckon so. Yes, I made this with Claude's help. So what this shows is"))
    check('a line saying it was made with Claude is a warning naming his rule, never a refusal',
          ([w for w in said_ai if 'NO_AI_DISCLOSURE_LINE' in w] != [], problems(GOOD.replace('So what this shows is', "I made this with Claude's help. So what this shows is"))
           == problems(GOOD)), (True, True))
    check('a song made with an app, or "it", is not that line', [bool(AI_LINE.search(x)) for x in (
        'I made a song with Suno in ten minutes.', 'I made it with AI in ten minutes.', 'A fan made this with AI.')], [False, False, False])
    check('the voice warning never refuses', problems(GOOD), [])
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        led = Path(tmp) / 'ledger.json'
        led.write_text(json.dumps({'takes': [{'take': 'x', 'cut': 'short', 'date': '2026-10-14', 'said_more_pct': 38.3, 'words_a_minute': 174.2}]}))
        warned = spoken_length_warning(['w'] * 230, 'short', led)
        check('a short script that will run past SHORT_CUT.most_s as he says it is a warning naming the time and the cut to make',
              (bool(warned), '1:4' in (warned or ''), '1:30' in (warned or ''), 'SCRIPT_AS_HE_TALKS' in (warned or '')), (True, True, True, True))
        check('one that fits is not', spoken_length_warning(['w'] * 60, 'short', led), None)
        check('no take of the cut, no warning', spoken_length_warning(['w'] * 900, 'deep', led), None)
    filler = lambda n: 'Why does the price matter? ' + ' '.join(['word'] * (n - 5))
    check('a 5-minute long cut passes the length rule', length_problem(filler(750).split(), 'long'), None)
    check('a 7-minute long cut is refused', 'cut it to 675 to 825' in (length_problem(filler(1000).split(), 'long') or ''), True)
    check('a short cut inside SHORT_CUT passes', length_problem(filler(185).split(), 'short'), None)
    check('the 75-word short cut of 16 Nov is refused since 17 Nov, naming TWO_CUTS (Krish: "75 word script is insanely short")',
          'TWO_CUTS' in (length_problem(filler(75).split(), 'short') or ''), True)
    check('the short cut\'s band is the house rules\' SHORT_CUT', CUTS['short'][:2],
          (house_block('SHORT_CUT')['fewest_words'], house_block('SHORT_CUT')['most_words']))
    check('a two-minute short cut is refused', 'TWO_CUTS' in (length_problem(filler(300).split(), 'short') or ''), True)
    # Growth's audience brief of 16 Nov, changes 3 and 4 (Ruling, Krish, 2026-11-16): the first lines it measured.
    check('the openings that held people name a concrete thing; the abstract one and a bare question do not',
          [names_a_thing(t) for t in ('In the belly of the $1B beast: Higgsfield', 'Google paid $2.7 billion for the founders.',
                                      "The UK number two you've been dancing to started as an AI demo.",
                                      'Imagine waiting forty minutes for a refund you never asked for.',
                                      'Claude Duet messages you first.', 'Every AI has two passports.', 'Why does it matter?',
                                      'So this changes everything for you.')],
          [True, True, True, True, True, False, False, False])
    short_good = ('Disney is paying Character.AI to put its films inside a chatbot. Your customers could soon be '
                  'chatting to your brand the same way. Let\'s ask the real question: what does your brand lose when fans can talk to it?\n\n'
                  'Here is the deal. Fans chat with the heroes. Disney gets paid each time. And the chatbot learns what fans '
                  'want, chat by chat. That last part is the bit most people miss. Every chat is a fan telling Disney '
                  'what they love, in their own words, for free.\n\nThink about what that used to cost. A survey nobody '
                  'finished. A focus group in a room with bad biscuits. Now the fans queue up to do it themselves, and they '
                  'even enjoy it. Honestly, it is the cheapest market research ever invented, and the fans think it is a '
                  'treat.\n\nSo I reckon every big brand signs a deal like this by next summer. And the brands that wait '
                  'will be guessing while their rivals are listening. If I ran a brand, I\'d ask who owns those chats.\n\n'
                  'The full story is free at makeyourmindup.ai.')
    check('a short cut on one named thing, with its stake and the last line, passes', problems(short_good, 'short'), [])
    check('and carries no leader-stake warning', leader_stake_warning(spoken_paragraphs(short_good)), None)
    abstract = short_good.replace('Disney is paying Character.AI to put its films inside a chatbot.', 'Every AI has two passports.')
    check('a cut that opens on an abstract framing is refused naming ONE_CONCRETE_THING',
          any('ONE_CONCRETE_THING' in p for p in problems(abstract, 'short')), True)
    check('with no cut named, the opening rule waits for the cut (a bare hook passes as before)',
          any('ONE_CONCRETE_THING' in p for p in problems(abstract)), False)
    check('a short cut that ends past the last line is refused naming SCRIPT_CLOSE (a 160-word short has the full close)',
          any('SCRIPT_CLOSE' in p for p in problems(short_good + ' What do you think?', 'short')), True)
    check('an opening with no business stake in two sentences is a FOR_THE_LEADER warning',
          'FOR_THE_LEADER' in (leader_stake_warning(['Every AI has two passports. It travels light and fast.']) or ''), True)
    check('a long cut far too short is refused', 'short of a 5-minute video' in (length_problem(filler(250).split(), 'long') or ''), True)
    # A piece whose long cut config/long-cuts.json lifts (long_cut.py; Ruling, Krish, 2026-11-14: "lift if worth it").
    lifted = {'words': 1200, 'minutes': '8:00', 'reason': 'Two stories in one piece.'}
    check('a lifted long cut of about 7 minutes passes, and the same script is refused without the lift',
          (length_problem(filler(1050).split(), 'long', lifted), 'cut it to 675 to 825' in (length_problem(filler(1050).split(), 'long') or '')), (None, True))
    over = length_problem(filler(1300).split(), 'long', lifted) or ''
    check('a lifted long cut past its own length is refused, naming the length, the reason and the ruling',
          ('cut it to 675 to 1200' in over, 'about 8:00' in over, 'Two stories in one piece.' in over, 'lift if worth it' in over), (True, True, True, True))
    check('a lift never moves the short cut', 'TWO_CUTS' in (length_problem(filler(300).split(), 'short', lifted) or ''), True)
    # A piece whose short cut config/short-cuts.json lifts (short_cut.py; Ruling, Krish, 2026-11-17).
    short_lift = {'words': 260, 'minutes': '1:44', 'close': 'The full five-minute video is on my channel.',
                  'reason': 'A 90-second cut that sends viewers on.', 'said_at': '2026-11-17',
                  'krish': 'The 90-second script needs to be hilarious and relatable to all.'}
    long_short = ('Disney is paying Character.AI to put its films inside a chatbot. So what does your brand lose when fans '
                  'can talk to it? Let\'s find out.\n\n' + '\n\n'.join(['Here is the deal. Fans chat with the heroes. Disney gets paid each time. '
                  'The chatbot learns what fans want from every single chat they have.'] * 7)
                  + '\n\nSo I reckon every big brand signs a deal like this by next summer. If I ran a brand, I\'d ask who owns '
                  'those chats.\n\n')
    words230 = len(' '.join(spoken_paragraphs(long_short + 'The full five-minute video is on my channel.')).split())
    check('the test short is about 230 words', 215 <= words230 <= 245, True)
    on_lift = long_short + 'The full five-minute video is on my channel.'
    check('a lifted piece accepts a 230-word short ending on its own close', problems(on_lift, 'short', None, short_lift), [])
    check('a piece that is not lifted still refuses that 230-word short, naming TWO_CUTS',
          any('TWO_CUTS' in p for p in problems(on_lift, 'short')), True)
    check('a lifted short ending on the old house close is refused: it must end on the lift\'s close',
          [bool(any('must be exactly "The full five-minute video is on my channel."' in p for p in problems(
              long_short + 'The full story is free at makeyourmindup.ai.', 'short', None, short_lift)))], [True])
    check('a lifted short past its own words is refused, naming the lift', 'config/short-cuts.json' in (length_problem(
          filler(300).split(), 'short', short_lift) or ''), True)
    check('a lifted short under the floor is still refused', 'TWO_CUTS' in (length_problem(filler(30).split(), 'short', short_lift) or ''), True)
    check('a short lift never moves the long cut', 'cut it to 675 to 825' in (length_problem(filler(1000).split(), 'long', short_lift) or ''), True)
    import tempfile as _t
    with _t.TemporaryDirectory() as tmp:
        led = Path(tmp) / 'ledger.json'
        led.write_text(json.dumps({'takes': [{'take': 'x', 'cut': 'short', 'date': '2026-10-14', 'said_more_pct': 38.3, 'words_a_minute': 174.2}]}))
        check('the 20-to-35-second warning respects a short lift: 200 words warns without it, not with it',
              (bool(spoken_length_warning(['w'] * 200, 'short', led)), spoken_length_warning(['w'] * 200, 'short', led, short_lift)), (True, None))
    check('the ordinary long cut is the house rules\' LONG_CUT', CUTS['long'][:2],
          (house_block('LONG_CUT')['fewest_words'], house_block('LONG_CUT')['most_words']))
    check('no cut, no length rule', length_problem(filler(900).split(), None), None)
    check('a file named 90s is the short cut', cut_of('script-90s.md'), 'short')
    check('a file named long is the long cut', cut_of('script_long.md'), 'long')
    check('a file named audio is the Spotify audio edition', cut_of('2026-10-12-warner-suno-audio.md'), 'audio')
    check('a file named deep is the week\'s deep cut', cut_of('2026-10-09-draft-script-deep.md'), 'deep')
    check('a 1,500-word deep cut passes the length rule', length_problem(filler(1500).split(), 'deep'), None)
    check('a file named feature or 15-minute is the special feature', (cut_of('2026-11-02-script-feature.md'), cut_of('15-min.md')), ('feature', 'feature'))
    check('a date on the 15th, a word holding "feature" or a 90-second file named after a feature is never the feature',
          (cut_of('2026-11-15-minimum-wage-short.md'), cut_of('2026-10-15-mind-the-gap-90.md'), cut_of('the-features-long.md'),
           cut_of('the-feature-store-short.md')), ('short', 'short', 'long', 'short'))
    check('a 2,200-word feature passes its length, and a 900-word one is refused naming FEATURE',
          (length_problem(filler(2200).split(), 'feature'), 'FEATURE' in (length_problem(filler(900).split(), 'feature') or '')), (None, True))
    check('a 450-word deep cut is refused, naming DEEP_CUT', 'DEEP_CUT' in (length_problem(filler(450).split(), 'deep') or ''), True)
    check('a 1,400-word audio edition passes the length rule', length_problem(filler(1400).split(), 'audio'), None)
    check('a plain name says nothing', cut_of('script.md'), None)
    check('problems() carries the length rule when the cut is known', any('TWO_CUTS' in p for p in problems(GOOD, 'long')), len(' '.join(spoken_paragraphs(GOOD)).split()) not in range(675, 826))

    # The series line is retired (house rule SERIES_OPENER; Krish, 2026-10-21): nothing asks for it,
    # and an unknown series is not a refusal. The lines stay readable, as history only: each ends
    # "I'm Krish.", so since 2026-10-28 saying one is refused (house rule NO_NAME).
    lines = series_openers()
    check('the three retired series lines are still readable from the house rules', lines, {
        'follow_the_money': "I've been following how money is changing because of AI. I'm Krish.",
        'under_the_hood': "I've been looking at what's really inside the AI everyone's selling us. I'm Krish.",
        'mind_the_gap': "I've been keeping a beady eye on what's coming with AI, before everyone notices. I'm Krish."})
    check('a script with no series line passes, whatever series it is given',
          [problems(GOOD, None, s_) for s_ in (None, 'under_the_hood', 'money_of_ai', 'nothing_at_all')], [[], [], [], []])
    for slot_, line_ in lines.items():
        check(f'a script that says the old {slot_} line is refused, naming NO_NAME',
              [p for p in problems(line_ + '\n\n' + GOOD, None, slot_) if 'NO_NAME' in p][:1],
              ['it says his name ("Krish"): he speaks as I to camera and never says it, so cut the line '
               '(house rule NO_NAME; Krish, 2026-10-28: "Remember, no content refers to Krish, ever.")'])
    check('the old line is the only thing refused in it', len(problems(lines['under_the_hood'] + '\n\n' + GOOD, None, 'under_the_hood')), 1)
    again = GOOD.replace("I'd show everyone how I count my sales.", "I'm Krish. I'd show everyone how I count my sales.")
    check('"I\'m Krish" is refused, naming NO_NAME, and the series rule still asks nothing',
          (series_problems([again], 'under_the_hood'), [p for p in problems(again) if 'NO_NAME' in p] != []), ([], True))
    check('a name refused in any spelling or handle, and other names pass',
          [bool(name_problems(w)) for w in ("I'm Krish Raja.", 'Follow TheRealKrisho.', 'Arvind Krishna said so.', 'Raja Koduri left Intel.')],
          [True, True, False, False])
    late = lines['follow_the_money'] + ' ' + ' '.join(['Word'] * 80) + ' and so who gets paid?'
    check('the hook\'s room starts after the series line: a question 81 words in passes', any('open on a question' in p for p in problems(late)), False)

    # Reading age 12 (house rule R7), read from the house rules.
    rules = reading_rules()
    check('the gate\'s numbers', (rules['max_sentence_words'], rules['max_average_words'], rules['max_grade'], rules['max_quote_words']), (20, 12, 6, 4))
    fine = 'Why does it matter? Because the price doubled. That is the whole story.'
    check('a plain short script passes the gate', reading_problems([fine]), [])
    long_one = 'Why does it matter? It ran ' + ' '.join(['and ran'] * 10) + '.'
    check('a sentence over 20 words is refused', any('over 20 words, the longest 22' in p for p in reading_problems([long_one])), True)
    wordy = ' '.join(['The cat sat on the big mat by the warm red door today.'] * 4)
    check('sentences averaging more than 12 words are refused', any('average 13' in p for p in reading_problems([wordy])), True)
    hard = 'Unprecedented regulatory uncertainty complicates international cooperation.'
    check('a reading grade above 6 is refused', any('reads at grade' in p for p in reading_problems([hard])), True)
    check('a quote over four words is refused; four are fine',
          (any('quotes 6 words' in p for p in reading_problems(['They called it "a functioning market for every song".'])),
           reading_problems(['They called it "a portion" of the cake.'])), (True, []))
    check('a grown-up word is refused unless its sentence says what it means',
          (any('"royalties"' in p for p in reading_problems(['Singers get royalties.'])),
           reading_problems(['Singers get royalties, which are money paid each time a song plays.']),
           reading_problems(['A token is just a word, and tokens are cheap.'])), (True, [], []))
    check('a list word inside a longer word is not that word', reading_problems(['The modelling clay was red.']), [])
    check('two words of the list: "fair use"', jargon_in('They say it was fair use.'), ['fair use'])
    check('a name inside a sentence is no long word', reading([fine + ' Ask Anthropic.'])['long_words'], [])
    check('syllables: rough, but right for the usual words',
          [syllables(w) for w in ('cat', 'table', 'wanted', 'jumped', 'everyone', 'music', '2027', '$150,000')], [1, 2, 2, 1, 3, 2, 1, 2])
    check('a line Krish rejected is refused in any later script (config/rejected-lines.json)',
          any('Krish rejected' in p for p in problems('It lives in a locked box on the company\'s computers.')), True)
    check('the gate refuses through problems(), for every script', any('house rule R7' in p for p in problems(fine + ' ' + long_one)), True)

    # A score with nothing to measure it against (house rule PLAIN_SCORES; Krish, 2026-10-16: "What does 42 even mean?").
    old_90s = ('In a low gear, it scored 42 on their test. In its top gear, 58. '
               'The older Opus 5, trying its hardest, only got 51.')
    check('Friday\'s bare scores are refused, each one, the follow-on "58." and "got 51" too',
          [p.split('"')[1] for p in score_problems([old_90s])], ['42', '58', '51'])
    check('"7 to 20 points" is a bare score', len(score_problems(['It scored 7 to 20 points higher in top gear.'])), 1)
    check('the forty-two said as a word is the same score', len(score_problems(['It scored forty-two on their test.'])), 1)
    check('plain comparisons, shares, multiples, names and years pass', score_problems([
        'In a hard test, the newest Claude in low gear lost to the older Claude in top gear.',
        'In its top gear, it did much better than in its lowest. The older Opus 5, in its top gear, beat the new one.',
        'Its score only goes up by about a third. It costs about eleven times as much.',
        'It scored 58 out of 100. I\'m 85% sure. In March 2025, a test ran on GPT 6.1 for 4 seconds.',
        'Before, one user in a hundred used thinking. After, seven in a hundred did.']), [])
    check('an ordinal after a test sentence is a place, not a score; a bare score next to one still is', (score_problems([
        'In a tough reasoning test, the newest Claude Opus in its lowest gear lost to the older one in top gear.',
        'So why do these tools start you in 1st gear? How hard it thinks is the gear - 1st, 2nd, 3rd, 21st.']),
        [p.split('"')[1] for p in score_problems(['In 1st gear it scored 42 on their test.'])]), ([], ['42']))
    check('a test score as a percentage is still a score (Krish, 2026-10-18)',
          bool(score_problems(['Opus 5.5 at medium scored 57.6% for $2.94, against 52.3% for $15.83.'])), True)
    check('a percentage that compares is fine', score_problems(['It scored 40% higher in its top gear.']), [])
    check('a score refuses through problems(), for every script', any('PLAIN_SCORES' in p for p in problems(fine + ' ' + old_90s)), True)

    # Two takes of one cut in one script box (Krish, 2026-10-23): each take is checked as a whole script.
    two = 'A note to Krish.\n\n=== TAKE 1: ON CAMERA ===\n\n' + GOOD + '\n\n=== TAKE 2: VOICEOVER ===\n\n' + GOOD
    check('an ordinary script has no takes', takes(GOOD), [])
    check('two takes are found, in order', [label for label, _ in takes(two)], ['take 1 (ON CAMERA)', 'take 2 (VOICEOVER)'])
    check('two good takes pass', problems(two), [])
    broke = problems(two.replace('=== TAKE 2: VOICEOVER ===\n\n' + GOOD, '=== TAKE 2: VOICEOVER ===\n\n' + HIGGSFIELD_V1))
    check('a take that fails is named', bool(broke) and all(p.startswith('take 2 (VOICEOVER): ') for p in broke), True)

    # The chapter list beside a deep cut follows the words as they are now.
    listed = '- One | starts: "Why does it"\n- Two | starts: "That is the whole"\n'
    check('chapter starts said in order pass', chapter_problems(fine, listed), [])
    check('a chapter start the script no longer says is refused',
          any('not in the script' in p for p in chapter_problems(fine.replace('That is the whole story.', 'Some of both.'), listed)), True)
    check('chapter starts out of order are refused',
          any('before the chapter above it' in p for p in chapter_problems(fine, '- Two | starts: "That is the whole"\n- One | starts: "Why does it"\n')), True)

    # What a listener can hold (LISTENING, Ruling, Krish, 2026-10-31).
    check('a year is not a figure to hold', figures_in('By 2030, about 27% of jobs, 400,000 clerks.'), ['27%', '400,000'])
    check('names skip the sentence opener and I', names_in(['Disney hired the team.', 'Then I asked Google and Disney.']), ['Google', 'Disney'])
    bossy = GOOD.replace("If I ran an AI firm, I'd do one thing. I'd show everyone how I count my sales.",
                         "Pick one tool. Ask its maker four things. Look at your last three hires. Make sure you check every draft.")
    check('a close of four orders is refused', any('bossy' in p for p in problems(bossy)), True)
    check('one thing he would do passes', [p for p in problems(GOOD) if 'SCRIPT_CLOSE' in p], [])
    check('the limits come from the house rules', listen_rules()['long']['figures'], 3)
    many = ' '.join(f'It cost {n} dollars.' for n in range(11, 16))
    check('a short cut holding five figures is refused', any('LISTENING' in p for p in listening_problems([many], 'short')), True)
    check('a long cut holding three figures passes', listening_problems(['It cost 11 dollars, then 12, then 13.'], 'long'), [])
    check('a script between the cuts is not held to a cut', listening_problems([many]), [])

    # His intro (house rule INTRO_PATTERN; Ruling, Krish, 2026-11-17): config/script-floor/intros.json is the reference.
    intros = json.loads((Path(__file__).resolve().parents[2] / 'config' / 'script-floor' / 'intros.json').read_text(encoding='utf-8'))['intros']
    rest = ('\n\n' + GOOD.split('\n\n', 1)[1]) if '\n\n' in GOOD else ''
    for ref in intros:
        check(f'his reference intro "{ref["title"]}" passes as a long cut and names its title',
              (intro_problems([ref['text']], 'long'), intro_title(ref['text'], ref['title']) == ref['title']), ([], True))
    check('a reference intro speaks its own title, and the check prints the last question when none is declared',
          [intro_title(r['text']) for r in intros],
          ['And is it AI music or is it human music?', 'So does that mean that the one engineer in your team who now feels like a Crocodile Hunter and build anything internally is completely wrong?'])
    plain = 'Anthropic subscribes to other tools. That is odd. Plenty of firms do the same.'
    check('a long script whose first paragraph is a plain statement, no Let\'s and no question, is refused naming INTRO_PATTERN and his words',
          (len(intro_problems([plain], 'long')), all('INTRO_PATTERN' in p and 'consistent' in p for p in intro_problems([plain], 'long'))), (3, True))
    check('no named company or person in the first two sentences is refused',
          [('named company' in p) for p in intro_problems(["Does this sound familiar? It is all over the charts. Let's find out, is it real?"], 'long')], [True])
    check('a first word the script names again mid-sentence is a name', intro_names('Claude uses other software.', frozenset({'Claude'})), ['Claude'])
    check('a first word alone is no name; a brand-shaped first word is', (intro_names('Does it work?'), intro_names('TikTok took over.'), intro_names('Why did Disney pay?')),
          ([], ['TikTok'], ['Disney']))
    long_intro = intros[1]['text'] + ' ' + ' '.join(['Word'] * 20) + ' Let\'s go?'
    check('an intro past 85 words is refused for a long cut, 50 for a lifted short', (any('85' in p for p in intro_problems([long_intro], 'long')),
          any('50' in p for p in intro_problems([intros[1]['text']], 'short', {'close': 'x.'}))), (True, True))
    check('a declared title the intro never says is refused', any('title as a question' in p for p in intro_problems(
          [intros[0]['text']], 'long', None, 'Should you build or buy?')), True)
    unlifted = ' '.join(['Plain word here.'] * 23)
    check('an unlifted vertical is not checked, and a cut with no name is not checked', (intro_problems([unlifted], 'short'), intro_problems([unlifted], None),
          intro_title(unlifted, 'short')), ([], [], None))
    check('problems() refuses a long script that opens plain, and passes one that opens on his intro',
          (any('INTRO_PATTERN' in p for p in problems(plain + '\n\n' + GOOD, 'long')),
           any('INTRO_PATTERN' in p for p in problems(intros[1]['text'] + '\n\n' + GOOD, 'long'))), (True, False))
    check('the title is read from the script text', title_of(intros[1]['text'] + '\n\n' + GOOD, 'long') is not None, True)

    if failures:
        print('story check self-test FAILED:\n  ' + '\n  '.join(failures))
        return 1
    print(f'story check self-test passed: {count} checks')
    return 0


def main(argv):
    if argv[1:2] == ['--self-test']:
        return self_test()
    args = list(argv[1:])
    cut = series = piece = title = None
    while args[:1] in (['--cut'], ['--series'], ['--piece'], ['--title']) and len(args) >= 2:
        flag, value, args = args[0], args[1], args[2:]
        if flag == '--cut':
            cut = value if value in CUTS else None
            if cut is None:
                print(f'--cut must be one of {", ".join(CUTS)}')
                return 2
        elif flag == '--title':
            title = value  # the title line the video's title animation is keyed to (ve spec title_line); the intro must speak it
        elif flag == '--piece':
            piece = value  # its long cut may be lifted by config/long-cuts.json (long_cut.py)
        else:
            series = value  # accepted and ignored: the series line is retired (house rule SERIES_OPENER, 2026-10-21)
    if not args:
        print(__doc__.strip())
        return 2
    long_lift, long_why, short_lift, short_why = None, [], None, []
    if piece:
        import long_cut
        import short_cut
        long_lift, long_why = long_cut.lift_for(piece)
        short_lift, short_why = short_cut.lift_for(piece)  # config/short-cuts.json, keyed on his own typed words
    worst = 0
    for path in args:
        this_cut = cut or cut_of(Path(path).name)
        lift, lift_why = (short_lift, short_why) if this_cut == 'short' else (long_lift, long_why)
        found = check_file(path, cut, series, lift if this_cut in ('long', 'short') else None, title)
        if this_cut in ('long', 'short') and lift_why:
            found = lift_why + found  # a lift that does not hold is never applied quietly
        if found:
            worst = 1
            print(f'NOT READY  {path}')
            for item in found:
                print(f'  - {item}')
        else:
            print(f'ready      {path}')
        if this_cut == 'long' and lift:
            print(f'  LIFTED {long_cut.notice(lift)} (config/long-cuts.json; Ruling, Krish, 2026-11-14: "lift if worth it")')
        if this_cut == 'short' and lift:
            print(f'  LIFTED {short_cut.notice(lift)} (config/short-cuts.json; Ruling, Krish, {lift["said_at"]}: "{lift["krish"]}")')
        said_title = title_of(Path(path).read_text(encoding='utf-8-sig'), this_cut, lift if this_cut == 'short' else None, title)
        if said_title:
            print(f'  TITLE {said_title}')  # the question the video shows as its title (ve spec title_line)
        for item in warn_file(path):
            print(f'  WARN {item}')
        long_said = spoken_length_warning(words_of(' '.join(spoken_paragraphs(Path(path).read_text(encoding='utf-8-sig')))), this_cut,
                                          lift=lift if this_cut in ('long', 'short') else None)
        if long_said:
            print(f'  WARN {long_said}')
    return worst


if __name__ == '__main__':
    sys.exit(main(sys.argv))
