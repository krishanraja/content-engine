#!/usr/bin/env python3
"""publish_kit: one page that takes a post from its Drive folder to every
channel, in order, with a Copy button for every word to paste.

Krish, 2026-10-09: "I currently post the video to Substack separately to the
article, with a link to the article, but I have a feeling this is a clumsy
approach ... Build a durable amplification strategy that looks cohesive and is
really easy for me to take from Drive to Publish."

The strategy itself is docs/AMPLIFICATION.md. This file writes it out for one
post as `0 Publish/publish.html`, the first thing in the post's folder:

    python publish_kit.py publish.json --out DIR
    python publish_kit.py --self-test

publish.json holds the words and the file names (every field is optional
except title; a step whose words are missing says so instead of guessing):

    {"title": "...", "subtitle": "...", "date": "2026-10-09",
     "files": {"long_video": "3 Video/....mp4", "short_video": "3 Video/....mp4",
               "wide_thumbnail": "3 Video/<Subject> - wide 16x9 - thumbnail.jpg",
               "vertical_cover": "2 Covers and images/vertical-cover-1080x1920-shorts-tiktok-reels.png",
               "square": "2 Covers and images/square-1080x1080.png",
               "share_card": "2 Covers and images/share-card-1200x675.png",
               "cover": "2 Covers and images/substack-cover-1200x630.png",
               "substack_copy": "1 Article/substack-copy.html"},
     "youtube_title": "...", "youtube_description": "...",
     "short_title": "...", "short_caption": "...", "tiktok_caption": "...",
     "linkedin_post": "...", "whatsapp_text": "...", "note_text": "...",
     "comment_question": "..."}

The order (Krish, 2026-10-11): Substack, YouTube, then Shorts, TikTok and
Instagram, every time; LinkedIn, WhatsApp and Notes after, when he wants
them. "tiktok_caption" falls back to "short_caption".

The wide video's thumbnail goes on YouTube and the Substack video post
(Krish, 2026-10-12: "I always want a video thumbnail for all video sizes
produced as an asset every time"). Every place the cover is shown has its own
image (Krish, 2026-10-12: "the cover crops need to be all individual images, a
vertical cover thumbnail for the shorts/tiktok etc as well"): the vertical
cover on Shorts, TikTok and Reels, the square on the Instagram feed, the
16:9 share card on LinkedIn. The Substack post's cover image is the 1200 x 630 cover
(substack-cover-1200x630.png), the 1.91:1 Substack's upload box asks for: it
crops any other shape itself (Krish, 2026-10-12). A News Bill piece's is
substack-cover-1800x1200.png, the shape of the covers live on the site since
28 December 2026: name it in "files": {"cover": ...}.

A piece Krish called a 15-minute feature for (house rule FEATURE; Krish,
2026-10-21: "From time to time I might do a special 15 min feature";
its piece_id in config/features.json, on his call alone; a "feature" flag in
publish.json counts for nothing) gets two steps
more, beside the 5-minute ones: the feature on YouTube as its own long-form
video, after the 5-minute YouTube step, and the feature as its own Spotify
episode, after the 5-minute episode. Their words are "feature_youtube_title",
"feature_youtube_description", "feature_spotify_title",
"feature_spotify_description" and "feature_spotify_chapters", and their
files "feature_video" and "feature_thumbnail" (its own wide thumbnail);
"feature_waiting" says what is not made yet. No other piece gets them.

Any text may hold {ARTICLE_URL} and {YOUTUBE_URL}. The page has a box for
each: paste the link once and every Copy button carries it. Nothing here
posts anything; Krish publishes every step by hand.
"""
import argparse
import html
import json
import re
import sys
from pathlib import Path

ARTICLE = '{ARTICLE_URL}'
YOUTUBE = '{YOUTUBE_URL}'
# The short cut's ceiling, house rule TWO_CUTS: SHORT_CUT in the house rules (Ruling, Krish, 2026-11-16: "apply 1 to 6
# from the next piece you make this week", 20 to 35 seconds for one day; Ruling, Krish, 2026-11-17: "75 word script is
# insanely short", so 90 again, about the length of his AI music short).
def _short_cut_most_s():
    text = (Path(__file__).resolve().parents[2] / 'apps' / 'control-plane' / 'api' / '_houseRules.ts').read_text(encoding='utf-8')
    block = text.split('// SHORT_CUT:BEGIN', 1)[1].split('// SHORT_CUT:END', 1)[0]
    return int(json.loads(block[block.index('{'):block.rindex('}') + 1])['most_s'])


VERTICAL_MAX_SECONDS = _short_cut_most_s()  # inside WhatsApp Status's limit too


def vertical_max_seconds(p):
    """The short cut's ceiling for one piece: VERTICAL_MAX_SECONDS, or its own length when config/short-cuts.json lifts the
    piece's short cut (short_cut.lift_for; Ruling, Krish, 2026-11-17), so the steps never tell him to expect 35 s of a 104 s cut."""
    here = str(Path(__file__).resolve().parent)
    if here not in sys.path:
        sys.path.insert(0, here)
    import short_cut
    lift = short_cut.lift_for((p or {}).get('piece_id'))[0]
    return max(VERTICAL_MAX_SECONDS, short_cut.most_s(lift)) if lift else VERTICAL_MAX_SECONDS
FEATURE_NAME = '15-minute feature'  # making.CUT_NAME['feature']
# Named so the board's YouTube tick ("YouTube (the ...)") stays the 5-minute video's alone.
FEATURE_YOUTUBE = f'YouTube long-form (the {FEATURE_NAME})'
FEATURE_SPOTIFY = f'Spotify (the {FEATURE_NAME})'

# Every post asks for the subscription, with a link Growth's Measurement can credit (Ruling, Krish, 2026-11-12:
# "Just make sure this is fixed moving forward"). Posts from 2 to 11 November named makeyourmindup.ai but none
# linked the subscribe page, and 1 of 86 new subscribers came in that week. The spoken close of a script is untouched
# (house rule SCRIPT_CLOSE): a link is written, never said.
#
# Every subscribe link is built from Growth's one subscribe route, vendored byte for byte with its sha256 (audit
# 2026-11-14, I-09): vendor/makeyourmindup/subscribe-route.json, from growth-makeyourmindup specs/subscribe-route.json.
# A post carries four tags (utm_source from the spec's sources, utm_medium, utm_campaign, utm_content); a profile's
# link in bio carries the spec's profile link. utm_content is content_of(<board item id> + '-' + <channel>), and a
# piece's board item id for one cut is <piece_id>-<cut> (long, short or feature), so Control Center binds a sent post
# to its item by exact match. A change to the rules changes Growth's file first; this copy follows with its new hash.
SUBSCRIBE_SPEC = Path(__file__).resolve().parents[2] / 'vendor' / 'makeyourmindup' / 'subscribe-route.json'
SUBSCRIBE_SPEC_SHA256 = '4325536e71fe126803032d23515ae98dc4b44677af3f9c2f4e08bc2e5b140fb2'


def load_subscribe_route(path=SUBSCRIBE_SPEC, sha256=SUBSCRIBE_SPEC_SHA256):
    """Growth's subscribe route as links are built on it today, refused unless its bytes are the vendored ones."""
    import hashlib
    raw = Path(path).read_bytes()
    if hashlib.sha256(raw).hexdigest() != sha256:
        raise ValueError(f'{path} is not the vendored subscribe route (sha256 differs); copy it again from Growth')
    here = str(Path(__file__).resolve().parent)
    if here not in sys.path:
        sys.path.insert(0, here)
    import subscribe_links
    return subscribe_links.today_route(json.loads(raw))


ROUTE = load_subscribe_route()
SUBSCRIBE_PAGE = ROUTE['page']
# The weekly edition (Ruling, Krish, 2026-11-25): one email a week, every Saturday; the pieces go up on the web without
# an email of their own (growth-makeyourmindup docs/plans/2026-11-25-weekly-edition/). So the ask promises that email.
SUBSCRIBE_ASK = "Get the week's pieces and the news that matters, in one email every Saturday"
# Substack's own label for the box that sends a post by email (Help Centre article 360037831771, read 25 Nov 2026).
WEB_ONLY_BOX = 'Send via email and Substack app inbox'
UTM_CONTENT = re.compile(ROUTE['utm_content_pattern'])


def content_of(text):
    """Growth's content_of: lower case; each run outside a-z, 0-9, _ and - becomes one -; no leading - or _; at most 64."""
    out = re.sub(r'[^a-z0-9_-]+', '-', str(text).lower()).lstrip('-_')[:64]
    return out or 'post'


def board_item_id(p, cut):
    """A piece's own board item for one cut: <piece_id>-<cut> (long, short or feature)."""
    if cut not in ('long', 'short', 'feature'):
        raise ValueError(f'unknown cut {cut!r}')
    return f"{p.get('piece_id') or p.get('date') or 'post'}-{cut}"


def subscribe_url(channel, p, content=None, cut='long'):
    """The subscribe page tagged for one post: the channel's utm_source, the spec's medium and campaign, and
    utm_content = content_of(<board item id>-<channel>). content='bio' gives the profile's link in bio instead, which
    outlives one piece and carries the spec's profile tags."""
    source = (ROUTE['sources'].get(channel) or [channel])[0]
    if content == 'bio':
        tags = {'utm_source': source, **ROUTE['profile_link']}
    else:
        value = content_of(content if content is not None else f'{board_item_id(p, cut)}-{channel}')
        tags = {'utm_source': source, 'utm_medium': ROUTE['medium'], 'utm_campaign': ROUTE['campaign'], 'utm_content': value}
    if not UTM_CONTENT.match(tags['utm_content']):
        raise ValueError(f"utm_content {tags['utm_content']!r} breaks the subscribe route's pattern")
    return SUBSCRIBE_PAGE + '?' + '&'.join(f'{k}={v}' for k, v in tags.items())


def with_subscribe(words, channel, p, cut='long'):
    """The words, then the tagged subscribe line, once. Missing words stay missing, so the step still says so."""
    if not words or not str(words).strip() or SUBSCRIBE_PAGE in words:
        return words
    return f'{words.rstrip()}\n\n{SUBSCRIBE_ASK}: {subscribe_url(channel, p, cut=cut)}'


def with_bio_pointer(words):
    """For a caption that cannot hold a clickable link (TikTok, Reels): the words, then a line pointing to the
    profile's link, which is the tagged subscribe page."""
    if not words or not str(words).strip() or 'link in bio' in words.lower():
        return words
    return f'{words.rstrip()}\n\n{SUBSCRIBE_ASK}: link in bio.'


def pinned_comment(channel, p, question, cut='long'):
    """The pinned comment under a YouTube video: the article, the subscribe page, then the comment question."""
    return (f'The full article, with every source, free: {ARTICLE}\n\n{SUBSCRIBE_ASK}: {subscribe_url(channel, p, cut=cut)}'
            + (f'\n\n{question}' if question else ''))


def is_feature(p):
    """True for a piece Krish called a 15-minute feature for: its piece_id in
    config/features.json (making.feature_piece, on his call alone). A "feature"
    flag in publish.json is never read: a session could set it without his word."""
    if not p.get('piece_id'):
        return False
    here = str(Path(__file__).resolve().parent)
    if here not in sys.path:
        sys.path.insert(0, here)
    import making  # noqa: E402  feature_piece: the one reader of config/features.json here
    return making.feature_piece(str(p['piece_id']))


def feature_steps(p, f, article_q):
    """The feature's own two steps (house rule FEATURE): YouTube long-form and a Spotify episode. Its words sit below
    the steps on publish.html, as in every other step."""
    words_at = 'below'
    waiting = p.get('feature_waiting')
    wait = [f'Not ready yet: {waiting}. Everything else in this step is ready.'] if waiting else []
    names = file_names({'files': f})
    video, thumb = names['feature_video'], names['feature_thumbnail']
    youtube = {
        'where': FEATURE_YOUTUBE, 'tag': 'Its own video, uploaded by you',
        'why': f'The {FEATURE_NAME} is a video of its own on YouTube, beside the 5-minute one. Substack does not carry it, '
               'so it is uploaded straight to YouTube.',
        'files': [video, thumb],
        'do': wait + [
            f'In YouTube Studio, Create, then Upload videos: the {FEATURE_NAME} (wide, 16:9).',
            f'Paste the title and description {words_at}. The article link sits at the end of the description, under the read line.',
            f'Under Thumbnail, upload the feature\'s own wide thumbnail, {thumb}. Make it public, then pin the comment {words_at}.',
        ],
        'copy': [('Title', p.get('feature_youtube_title')),
                 ('Description', with_subscribe(p.get('feature_youtube_description'), 'youtube', p, 'feature')),
                 ('Pinned comment', pinned_comment('youtube', p, article_q, 'feature'))],
    }
    spotify = {
        'where': FEATURE_SPOTIFY, 'tag': 'Its own video episode, with its chapters',
        'why': f'Spotify plays the {FEATURE_NAME} as an episode of its own, beside the 5-minute one. '
               'Upload it in Spotify for Creators (not through Substack).',
        'files': [video, thumb],
        'do': wait + [f'In Spotify for Creators, New episode: upload the {FEATURE_NAME} (wide, 16:9).',
                      f'Set the episode thumbnail to {thumb}. Leave episode art empty: the show art is used.',
                      f'Paste the title and description {words_at}, then the chapters into the description. Publish.'],
        'copy': [('Episode title', p.get('feature_spotify_title') or p.get('feature_youtube_title')),
                 ('Description', with_subscribe(p.get('feature_spotify_description') or p.get('feature_youtube_description'),
                                                'spotify', p, 'feature')),
                 ('Chapters', p.get('feature_spotify_chapters'))],
    }
    return youtube, spotify


def file_names(p):
    """{role: the file's name in the post's folder} for every file a step names: the words' own names, or the
    standing ones."""
    f = p.get('files') or {}
    wide_thumb = f.get('wide_thumbnail') or '3 Video/ the wide (16:9) thumbnail'
    return {
        'long_video': f.get('long_video') or '3 Video/ the 5-minute wide (16:9) video',
        'short_video': f.get('short_video') or '3 Video/ the 90-second tall (9:16) video',
        'wide_thumbnail': wide_thumb,
        'spotify_thumbnail': f.get('spotify_thumbnail') or wide_thumb,
        'cover': f.get('cover') or '2 Covers and images/substack-cover-1200x630.png',
        'vertical_cover': f.get('vertical_cover') or '2 Covers and images/vertical-cover-1080x1920-shorts-tiktok-reels.png',
        'share_card': f.get('share_card') or '2 Covers and images/share-card-1200x675.png',
        'square': f.get('square') or '2 Covers and images/square-1080x1080.png',
        'substack_copy': f.get('substack_copy') or '1 Article/substack-copy.html',
        # The 15-minute feature's own files, named only on a feature piece's two steps (feature_steps).
        'feature_video': f.get('feature_video') or f'3 Video/ the {FEATURE_NAME} wide (16:9) video',
        'feature_thumbnail': f.get('feature_thumbnail') or f'3 Video/ the {FEATURE_NAME}\'s own wide (16:9) thumbnail',
    }


def steps(p):
    """The channels, in the order they are published (docs/AMPLIFICATION.md).

    Krish, 2026-10-11: "I always want a 3-minute video and a 90-second
    version. I always want to repost to YouTube and then Shorts, TikTok, and
    Instagram." The long video became 5 minutes on 2026-10-19 (Krish: "let's
    make the 3-minute scripts into 5-minute scripts and videos"). Those five come first, every time. LinkedIn and Spotify follow.
    WhatsApp and Substack Notes were dropped on 2026-10-14 (Krish: "I don't think
    I need Substack notes or WhatsApp to be honest, right now")."""
    names = file_names(p)
    # The long cut is the 5-minute video (3-minute until 2026-10-19), or the week's deep cut (house rule DEEP_CUT). Friday 16 Oct's publish
    # page said "the 3-minute video" for a 14-minute deep cut that was not made yet (Krish, 18 Oct: "not
    # downloading or linking the right assets"), so the piece's words name it, and say when it is not ready.
    long_name = p.get('long_name') or '5-minute video'
    waiting = p.get('long_waiting')
    wait = [f'Not ready yet: {waiting}. Everything else in this step is ready.'] if waiting else []
    long_video, short_video, cover = names['long_video'], names['short_video'], names['cover']
    wide_thumb, spotify_thumb, vertical = names['wide_thumbnail'], names['spotify_thumbnail'], names['vertical_cover']
    share_card, square, copy_page = names['share_card'], names['square'], names['substack_copy']
    q = p.get('comment_question') or ''
    short_caption = p.get('short_caption')
    # On publish.html the words follow the steps and the link boxes are at the top. (The old board's run-sheet, which
    # put the words above and its link box below, was retired with the old boards on 13 Nov 2026.)
    words_at = 'below'
    link_box = 'at the top of this page'
    paste_post = f'Open {copy_page}, press Copy post, and paste it into the text under the video.'
    out = [
        {
            'where': 'Substack', 'tag': 'The home: one post, on the web',
            'why': f'One post holds the {long_name} at the top and the whole article under it, so every other channel points '
                   'to one link. It goes up without an email: subscribers get it in the weekly edition on Saturday.',
            'files': [long_video, wide_thumb, cover, copy_page],
            'do': wait + [
                f'Create, then choose Video (not Article). Upload the {long_name} (wide, 16:9).',
                f'Set the video\'s thumbnail to the wide thumbnail, {wide_thumb}.',
                f'Paste the title and subtitle {words_at}.',
                paste_post,
                f'In the post\'s settings, use the cover, {cover}, as the cover image.',
                'Settings, before you publish: YouTube upload on, with the Substack watermark off. '
                'Shorts clips off and LinkedIn clips off (you post your own 90-second cut in steps 3 to 5).',
                f'Press Publish, then untick "{WEB_ONLY_BOX}" so the piece goes up on the web without an email. Once the '
                'section for readers who want every piece exists, choose Advanced, "Only send to a specific audience '
                'segment", and pick its readers instead. If the box is not on the screen, stop and ask Krish before you '
                'publish.',
                f'Then paste the post\'s link into the Article link box {link_box}.',
            ],
            'copy': [('Title', p.get('title')), ('Subtitle', p.get('subtitle'))],
        },
        {
            'where': f'YouTube (the {long_name})', 'tag': 'Substack uploads it privately; you finish it',
            'why': 'Substack puts the video on YouTube as private. Swap in the YouTube words, then make it public.',
            'files': [wide_thumb],
            'do': wait + [
                'In YouTube Studio, open the private video Substack just uploaded.',
                f'Replace the title and description with the ones {words_at}. The article link sits at the end of the description, under the read line.',
                f'Under Thumbnail, upload the wide thumbnail, {wide_thumb}. Make it public, then pin the comment {words_at}.',
                f'Paste the video\'s link into the YouTube link box {link_box}.',
            ],
            'copy': [('Title', p.get('youtube_title')), ('Description', with_subscribe(p.get('youtube_description'), 'youtube', p)),
                     ('Pinned comment', pinned_comment('youtube', p, q))],
        },
        {
            'where': 'YouTube Shorts', 'tag': f'The short cut (at most {vertical_max_seconds(p)} seconds), linked to the full video',
            'why': 'Links in Shorts are not clickable, so the Short points to the full video instead.',
            'files': [short_video, vertical],
            'do': [f'Upload the tall video as a Short with the title {words_at}.',
                   f'Set its cover to the vertical cover, {vertical}, where YouTube lets you add a picture; '
                   'where it offers only a frame, pick the one where you look at the camera.',
                   'Under Related video, choose the full video from step 2.'],
            'copy': [('Title', p.get('short_title') or p.get('youtube_title'))],
        },
        {
            'where': 'TikTok', 'tag': f'The same short cut (at most {vertical_max_seconds(p)} seconds)',
            'why': 'Links in TikTok captions are not clickable, and a clickable link in your profile needs 1,000 followers '
                   'or a business account. The video says makeyourmindup.ai out loud, so the caption only has to name it.',
            'files': [short_video, vertical],
            'do': [f'Upload the tall video and paste the caption {words_at}.',
                   f'Edit cover, and set it to the vertical cover, {vertical}. Then post.',
                   f'Put the subscribe page in your profile: {subscribe_url("tiktok", p, "bio")} in the Website field '
                   'once TikTok offers it, home.makeyourmindup.ai/subscribe as text in your bio until then.'],
            'copy': [('Caption', with_bio_pointer(p.get('tiktok_caption') or short_caption))],
        },
        {
            'where': 'Instagram Reels', 'tag': f'The same short cut (at most {vertical_max_seconds(p)} seconds)',
            'why': 'Reel captions cannot hold a clickable link, so the caption sends people to the link in your bio.',
            'files': [short_video, vertical, square],
            'do': [f'New Reel, add the tall video and paste the caption {words_at}.',
                   f'Edit cover, add from your camera roll and choose the vertical cover, {vertical}. Then share.',
                   f'Check the link in your bio is the subscribe page, {subscribe_url("instagram", p, "bio")}.',
                   f'For the feed, when you want it: post the square cover, {square}, with the same caption.'],
            'copy': [('Caption', with_bio_pointer(short_caption))],
        },
        {
            'where': 'LinkedIn', 'tag': 'Optional: the same cut, uploaded natively',
            'why': 'When you want it: a native video travels further on LinkedIn than a link card. The link goes in the first comment.',
            'files': [short_video, share_card],
            'do': [f'Start a post, add the tall video, paste the post text {words_at} and publish.',
                   f'Straight away, add the first comment {words_at}.',
                   f'Posting a picture with the link instead of the video? Attach the share card, {share_card}.'],
            'copy': [('Post text', p.get('linkedin_post')),
                     ('First comment', f'The full article, free, with every source: {ARTICLE}\n\n'
                                       f'{SUBSCRIBE_ASK}: {subscribe_url("linkedin", p, cut="short")}')],
        },
        {
            # Krish, 2026-10-14: "I think we should create a Spotify strategy ASAP ... treat it as a media channel and
            # create the assets for it as well (in the sizes it requires)". docs/SPOTIFY.md; specs in
            # docs/research/2026-10-14-spotify.md. Hosted on Spotify for Creators, never the Substack feed.
            'where': 'Spotify', 'tag': 'The video episode, with its clip and chapters',
            'why': 'Spotify plays the same 16:9 video as YouTube as a video podcast episode, and the 90-second cut is its clip. '
                   'Upload in Spotify for Creators (not through Substack), the same day as the Substack post.',
            'files': [long_video, spotify_thumb, short_video],
            'do': wait + [f'In Spotify for Creators, New episode: upload the {long_name} (wide, 16:9).',
                   f'Set the episode thumbnail to {spotify_thumb}. Leave episode art empty: the show art is used.',
                   f'Paste the title and description {words_at}, then the chapters into the description.',
                   'Add the 90-second tall video as the episode\'s clip. Publish.'],
            'copy': [('Episode title', p.get('spotify_title') or p.get('youtube_title')),
                     ('Description', with_subscribe(p.get('spotify_description') or p.get('youtube_description'), 'spotify', p)),
                     ('Chapters', p.get('spotify_chapters'))],
        },
    ]
    if is_feature(p):
        # Beside the 5-minute steps: the feature's YouTube after the 5-minute YouTube, its episode after the 5-minute one.
        youtube, spotify = feature_steps(p, p.get('files') or {}, q)
        at = next(i for i, x in enumerate(out) if x['where'].startswith('YouTube (the '))
        out.insert(at + 1, youtube)
        out.insert(next(i for i, x in enumerate(out) if x['where'] == 'Spotify') + 1, spotify)
    return out


CSS = '''
:root{--bg:#F4EFE4;--ink:#0C1512;--card:#fffdf8;--line:#d9d2c3;--muted:#5b625e;--mint:#7EF0C0;--done:#e8f7ef}
@media (prefers-color-scheme:dark){:root{--bg:#0C1512;--ink:#F4EFE4;--card:#15201b;--line:#2b3832;--muted:#a9b4ae;--done:#17302a}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.5 Archivo,system-ui,sans-serif}
main{max-width:760px;margin:0 auto;padding:24px 16px 64px}
h1{font:400 clamp(28px,6vw,44px)/1 Anton,Impact,sans-serif;text-transform:uppercase;margin:6px 0 4px}
.kick{font:12px "IBM Plex Mono",monospace;text-transform:uppercase;letter-spacing:.08em;color:var(--muted)}
.links{display:grid;gap:8px;margin:18px 0;padding:14px;border:2px solid var(--ink);border-radius:12px;background:var(--card)}
.links label{display:grid;gap:4px;font-weight:700;font-size:14px}
.links input{font:inherit;padding:9px 10px;border:1px solid var(--line);border-radius:8px;background:var(--bg);color:var(--ink);width:100%}
.step{border:1px solid var(--line);border-radius:12px;background:var(--card);padding:16px;margin:14px 0}
.step.done{background:var(--done)}
.head{display:flex;gap:12px;align-items:flex-start}
.head input{width:22px;height:22px;margin-top:4px;accent-color:#2a8f63;flex:none}
.head h2{margin:0;font-size:20px}.tag{color:var(--muted);font-size:14px}
.why{margin:8px 0 0;font-style:italic;color:var(--muted)}
.files{margin:10px 0 0;padding:0;list-style:none;font:13px "IBM Plex Mono",monospace}
.files li:before{content:"\\2192  "}
ol{margin:10px 0 0;padding-left:22px;overflow-wrap:anywhere}
.copy{margin-top:12px;display:grid;gap:4px}
.copy .row{display:flex;justify-content:space-between;align-items:center;gap:8px}
.copy b{font-size:13px;text-transform:uppercase;letter-spacing:.05em}
.copy pre{margin:0;white-space:pre-wrap;word-break:break-word;font:14px/1.45 Archivo,system-ui,sans-serif;background:var(--bg);border:1px solid var(--line);border-radius:8px;padding:10px}
.copy .missing{color:#b0412e;font-style:italic}
button{font:600 13px Archivo,system-ui,sans-serif;padding:8px 12px;border-radius:999px;border:0;background:var(--mint);color:#0C1512;cursor:pointer;min-height:36px}
button:focus-visible,input:focus-visible{outline:3px solid #2a8f63;outline-offset:2px}
'''

JS = '''
const KEY = "publish-kit:" + document.body.dataset.post;
const load = () => { try { return JSON.parse(localStorage.getItem(KEY) || "{}") } catch { return {} } };
const save = s => { try { localStorage.setItem(KEY, JSON.stringify(s)) } catch {} };
const state = load();
const fill = t => t.replaceAll("{ARTICLE_URL}", state.article || "{ARTICLE_URL}").replaceAll("{YOUTUBE_URL}", state.youtube || "{YOUTUBE_URL}");
function render(){ document.querySelectorAll("pre[data-raw]").forEach(p => p.textContent = fill(p.dataset.raw)) }
for (const id of ["article","youtube"]) {
  const el = document.getElementById(id); el.value = state[id] || "";
  el.addEventListener("input", () => { state[id] = el.value.trim(); save(state); render() });
}
document.querySelectorAll(".step").forEach((s, i) => {
  const box = s.querySelector("input[type=checkbox]"); box.checked = !!(state.done || {})[i]; s.classList.toggle("done", box.checked);
  box.addEventListener("change", () => { state.done = state.done || {}; state.done[i] = box.checked; save(state); s.classList.toggle("done", box.checked) });
});
document.addEventListener("click", async e => {
  const b = e.target.closest("button[data-copy]"); if (!b) return;
  const text = document.getElementById(b.dataset.copy).textContent;
  try { await navigator.clipboard.writeText(text); b.textContent = "Copied" }
  catch { const r = document.createRange(); r.selectNodeContents(document.getElementById(b.dataset.copy)); getSelection().removeAllRanges(); getSelection().addRange(r); b.textContent = "Selected: press Ctrl+C" }
  setTimeout(() => b.textContent = "Copy", 1800);
});
render();
'''


def page(p):
    e = html.escape
    out, n = [], 0
    for i, s in enumerate(steps(p), 1):
        blocks = []
        for label, text in s['copy']:
            n += 1
            if isinstance(text, str) and text.strip():
                blocks.append(f'<div class="copy"><div class="row"><b>{e(label)}</b><button data-copy="c{n}">Copy</button></div>'
                              f'<pre id="c{n}" data-raw="{e(text.strip())}">{e(text.strip())}</pre></div>')
            else:
                blocks.append(f'<div class="copy"><b>{e(label)}</b><span class="missing">Not written yet: ask the engine for it before publishing.</span></div>')
        files = ''.join(f'<li>{e(x)}</li>' for x in s['files'])
        out.append(f'''<section class="step"><div class="head"><input type="checkbox" aria-label="Step {i} done">
<div><h2>{i}. {e(s["where"])}</h2><div class="tag">{e(s["tag"])}</div></div></div>
<p class="why">{e(s["why"])}</p>{f'<ul class="files">{files}</ul>' if files else ''}
<ol>{''.join(f'<li>{e(d)}</li>' for d in s["do"])}</ol>{''.join(blocks)}</section>''')
    title = (p.get('title') or '').strip()
    return f'''<!doctype html><html lang="en-GB"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Publish: {e(title)}</title><style>{CSS}</style></head>
<body data-post="{e(p.get("date") or "")} {e(title)}"><main>
<div class="kick">Start here · {e(p.get("date") or "")} · nothing has been posted</div><h1>{e(title)}</h1>
<p>Publish in this order. Tick each step as you go; the ticks and links are remembered in this browser.</p>
<div class="links"><label for="article">Article link (from step 1)<input id="article" type="url" placeholder="https://..."></label>
<label for="youtube">YouTube link (from step 2)<input id="youtube" type="url" placeholder="https://youtu.be/..."></label></div>
{''.join(out)}
<p class="tag">The plan behind this page: docs/AMPLIFICATION.md in the engine.</p></main><script>{JS}</script></body></html>
'''


def build(src, out_dir):
    p = json.loads(Path(src).read_text(encoding='utf-8-sig'))
    if not isinstance(p, dict) or not str(p.get('title') or '').strip():
        raise ValueError('publish.json needs at least a "title"')
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    target = out / 'publish.html'
    target.write_text(page(p), encoding='utf-8')
    return target


def self_test():
    failures = []
    sample = {'title': 'Why are there suddenly so many AIs?', 'date': '2026-10-09',
              'youtube_title': 'T', 'linkedin_post': 'L', 'short_caption': 'C'}
    text = page(sample)
    for where in ('1. Substack', '2. YouTube', '3. YouTube Shorts', '4. TikTok', '5. Instagram Reels', '6. LinkedIn', '7. Spotify'):
        if where not in text:
            failures.append(f'missing step {where}')
    if 'Optional: the same cut, uploaded natively' not in text:
        failures.append('LinkedIn must read as optional after the standing five')
    tiktok = next(x for x in steps(sample) if x['where'] == 'TikTok')
    if tiktok['copy'][0][1] != with_bio_pointer('C'):
        failures.append('TikTok must fall back to the short caption')
    # Every post asks for the subscription (Ruling, Krish, 2026-11-12): the tagged subscribe link where the channel
    # holds a clickable one, a pointer to the profile's link where it cannot, and the profile link set to it.
    sub = dict(sample, piece_id='abc-123', youtube_description='D', comment_question='Q?',
               feature_youtube_description='FD')
    sub_steps = steps(sub)
    got = {x['where']: dict(x['copy']) for x in sub_steps}
    # Growth's subscribe route, vendored (I-09): four tags, utm_content = content_of(<board item id>-<channel>), where a
    # piece's board item id is <piece_id>-<cut>.
    for where, label, source, content in (('YouTube (the 5-minute video)', 'Description', 'youtube', 'abc-123-long-youtube'),
                                          ('YouTube (the 5-minute video)', 'Pinned comment', 'youtube', 'abc-123-long-youtube'),
                                          ('LinkedIn', 'First comment', 'linkedin', 'abc-123-short-linkedin'),
                                          ('Spotify', 'Description', 'spotify', 'abc-123-long-spotify')):
        want = f'{SUBSCRIBE_PAGE}?utm_source={source}&utm_medium=social&utm_campaign=growth&utm_content={content}'
        if want not in (got[where].get(label) or ''):
            failures.append(f'{where} {label} must carry the tagged subscribe link {want}')
    if SUBSCRIBE_PAGE != 'https://home.makeyourmindup.ai/subscribe' or ROUTE.get('schema') != 'mymu-subscribe-route/2' or ROUTE.get('live') is not False:
        failures.append('the subscribe page and schema come from the vendored route')
    if content_of('Engine:2026-11-09:Gitbroke-threads') != 'engine-2026-11-09-gitbroke-threads' or content_of('__-X') != 'x':
        failures.append('content_of follows Growth: lower case, runs become one -, no leading - or _')
    # The weekly edition (Ruling, Krish, 2026-11-25): the piece goes up on the web only, and the ask promises Saturday.
    substack = next(x for x in steps(sample) if x['where'] == 'Substack')
    said = ' '.join(substack['do']) + ' ' + substack['why']
    if 'send to everyone' in said.lower() or 'one email' in substack['tag'].lower():
        failures.append('the Substack step must not send the piece to everyone: the weekly edition is the one email')
    if f'untick "{WEB_ONLY_BOX}"' not in said:
        failures.append('the Substack step must say to untick the email box')
    if 'Get the next one in your inbox' in SUBSCRIBE_ASK or 'every Saturday' not in SUBSCRIBE_ASK:
        failures.append('the subscribe line promises the Saturday email, never the retired line')
    if subscribe_url('x', {'piece_id': 'P1'}, cut='short') != f'{SUBSCRIBE_PAGE}?utm_source=twitter&utm_medium=social&utm_campaign=growth&utm_content=p1-short-x':
        failures.append('a pinned channel takes its utm_source from the route (x is twitter)')
    if subscribe_url('instagram', {}, 'bio') != f'{SUBSCRIBE_PAGE}?utm_source=instagram&utm_medium=social&utm_content=bio':
        failures.append('the profile link carries the route\'s profile tags')
    try:
        load_subscribe_route(sha256='0' * 64)
        failures.append('a subscribe route with other bytes is refused')
    except ValueError:
        pass
    for where in ('TikTok', 'Instagram Reels'):
        if not (got[where]['Caption'] or '').endswith(f'{SUBSCRIBE_ASK}: link in bio.'):
            failures.append(f'{where}: the caption must point to the link in bio')
        step = next(x for x in sub_steps if x['where'] == where)
        if not any(f'{SUBSCRIBE_PAGE}?utm_source=' in d and 'utm_content=bio' in d for d in step['do']):
            failures.append(f'{where}: the profile link must be the tagged subscribe page')
    if with_subscribe(None, 'youtube', sub) is not None or with_bio_pointer('') != '':
        failures.append('a missing text stays missing, never a bare subscribe line')
    if with_subscribe(with_subscribe('D', 'youtube', sub), 'youtube', sub).count(SUBSCRIBE_PAGE) != 1:
        failures.append('the subscribe line is added once')
    if got['YouTube (the 5-minute video)']['Pinned comment'].split('\n\n')[-1] != 'Q?':
        failures.append('the comment question stays last in the pinned comment')
    feature_youtube, feature_spotify = feature_steps(sub, {}, 'Q?')
    if not all('utm_content=abc-123-feature-' in (dict(x['copy']).get('Description') or '') for x in (feature_youtube, feature_spotify)):
        failures.append('the feature\'s YouTube and Spotify descriptions carry the tagged subscribe link')
    if 'choose Video (not Article)' not in text:
        failures.append('step 1 must use one Substack video post')
    if '{ARTICLE_URL}' not in text or 'id="article"' not in text:
        failures.append('the article link must be filled in once, from the box')
    if 'Not written yet' not in text:
        failures.append('a missing text must say so, never be guessed')
    if '<script>alert' in page({'title': '<script>alert(1)</script>'}):
        failures.append('the title is not escaped')
    # Which picture each channel uses: the wide thumbnail on YouTube and the
    # Substack video post; the vertical cover on Shorts, TikTok and Reels
    # (Krish, 2026-10-12: "a vertical cover thumbnail for the shorts/tiktok
    # etc as well"); the square on the Instagram feed; the share card on LinkedIn.
    named = dict(sample, files={'wide_thumbnail': '3 Video/W - wide 16x9 - thumbnail.jpg'})
    by_where = {x['where']: x for x in steps(named)}
    vertical = '2 Covers and images/vertical-cover-1080x1920-shorts-tiktok-reels.png'
    for where, name in (('Substack', '3 Video/W - wide 16x9 - thumbnail.jpg'), ('YouTube (the 5-minute video)', '3 Video/W - wide 16x9 - thumbnail.jpg'),
                        ('YouTube Shorts', vertical), ('TikTok', vertical), ('Instagram Reels', vertical),
                        ('Instagram Reels', '2 Covers and images/square-1080x1080.png'), ('LinkedIn', '2 Covers and images/share-card-1200x675.png')):
        step = by_where[where]
        if name not in step['files'] or not any(name in d for d in step['do']):
            failures.append(f'{where} must name {name}, as a file to upload and in its steps')
    if any('thumbnail' in d.lower() for d in by_where['YouTube Shorts']['do']):
        failures.append('a Short\'s picture is the vertical cover, never a thumbnail')
    if 'Set the thumbnail to the cover' in text or 'Use the cover as the thumbnail' in text:
        failures.append('the 3:2 cover is no longer the video thumbnail')
    if 'as the cover image' not in text:
        failures.append('the cover stays the Substack post\'s cover image')
    if 'substack-cover-1200x630.png' not in ' '.join(steps({'title': 'T'})[0]['do']) or 'substack-cover-3x2' in ' '.join(steps({'title': 'T'})[0]['do']):
        failures.append('the Substack cover to upload is the 1200 x 630 one its upload box asks for, never the 3:2 one')
    spotify_named = dict(named, files=dict(named['files'], spotify_thumbnail='3 Video/Spotify 1920x1080.jpg'))
    spotify = next(x for x in steps(spotify_named) if x['where'] == 'Spotify')
    if '3 Video/Spotify 1920x1080.jpg' not in spotify['files'] or not any('3 Video/Spotify 1920x1080.jpg' in d for d in spotify['do']):
        failures.append('Spotify must use its dedicated thumbnail in both files and instructions')
    if named['files']['wide_thumbnail'] not in by_where['Spotify']['files']:
        failures.append('Spotify must retain the existing wide-thumbnail fallback')
    first = steps(sample)[0]['do']
    if not (any('Open 1 Article/substack-copy.html, press Copy post, and paste' in d for d in first)
            and any('box at the top of this page' in d for d in first)):
        failures.append('publish.html keeps its own words: the steps above, the link boxes at the top')
    if file_names({})['spotify_thumbnail'] != file_names({})['wide_thumbnail'] or file_names({'files': {'cover': 'c.png'}})['cover'] != 'c.png':
        failures.append('file_names: the standing names, the words\' own, and Spotify falling back to the wide thumbnail')
    if (file_names({'files': {'feature_video': 'v.mp4'}})['feature_video'] != 'v.mp4'
            or FEATURE_NAME not in file_names({})['feature_thumbnail']):
        failures.append('file_names: the feature\'s video and thumbnail, its words\' own or the standing ones, so the board links them')
    # The 15-minute feature (house rule FEATURE): two steps more, beside the 5-minute ones, only on a feature piece.
    # A feature is only a piece in config/features.json: a "feature": true in publish.json is never read (review,
    # 2026-10-21), so the checks below call one through a features file of their own.
    import tempfile
    here = str(Path(__file__).resolve().parent)
    if here not in sys.path:
        sys.path.insert(0, here)
    import making
    feature_id = '11111111-2222-4333-8444-555555555555'
    flagged = dict(sample, feature=True, piece_id='22222222-2222-4333-8444-555555555555')
    tmp = tempfile.TemporaryDirectory()
    saved_features, making.FEATURES = making.FEATURES, Path(tmp.name) / 'features.json'
    making.FEATURES.write_text(json.dumps({'pieces': {feature_id: {'called_on': '2026-10-25'}}}), encoding='utf-8')
    if is_feature(dict(sample, feature=True)) or is_feature(flagged) or any(FEATURE_NAME in x['where'] for x in steps(flagged)):
        failures.append('a "feature": true in publish.json makes no feature: only config/features.json does')
    feature = dict(sample, piece_id=feature_id, feature_youtube_title='FT', feature_youtube_description='FD',
                   files={'feature_video': '3 Video/F - feature.mp4', 'feature_thumbnail': '3 Video/F - feature - wide 16x9 - thumbnail.jpg'})
    wheres = [x['where'] for x in steps(feature)]
    if wheres != ['Substack', 'YouTube (the 5-minute video)', FEATURE_YOUTUBE, 'YouTube Shorts', 'TikTok', 'Instagram Reels', 'LinkedIn',
                  'Spotify', FEATURE_SPOTIFY]:
        failures.append(f'a feature piece gets its YouTube long-form step after the 5-minute YouTube and its episode after Spotify, not {wheres}')
    if any(FEATURE_NAME in x['where'] for x in steps(sample)) or any(FEATURE_NAME in x['where'] for x in steps({'title': 'T', 'piece_id': 'not-a-feature'})):
        failures.append('a piece Krish did not call a feature for never gets the feature\'s steps')
    by_feature = {x['where']: x for x in steps(feature)}
    for where in (FEATURE_YOUTUBE, FEATURE_SPOTIFY):
        step = by_feature[where]
        if '3 Video/F - feature.mp4' not in step['files'] or not any('3 Video/F - feature - wide 16x9 - thumbnail.jpg' in d for d in step['do']):
            failures.append(f'{where} must upload the feature video with its own wide thumbnail')
    if dict(by_feature[FEATURE_YOUTUBE]['copy'])['Title'] != 'FT' or dict(by_feature[FEATURE_SPOTIFY]['copy'])['Episode title'] != 'FT':
        failures.append('the feature\'s YouTube words are its own, and its episode falls back to them')
    if 'Not written yet' not in page(dict(feature, feature_youtube_title=None)) or '15-minute feature' not in page(feature):
        failures.append('the feature\'s steps are on the page, and a missing title says so')
    import re
    if any(re.fullmatch(r'YouTube \(the .+\)', w) for w in (FEATURE_YOUTUBE, FEATURE_SPOTIFY)):
        failures.append('the feature\'s steps never take the board\'s 5-minute YouTube tick')
    waiting = {x['where']: x for x in steps(dict(feature, feature_waiting='being cut'))}
    if not all(any('Not ready yet: being cut' in d for d in waiting[w]['do']) for w in (FEATURE_YOUTUBE, FEATURE_SPOTIFY)):
        failures.append('a feature not made yet says so in its steps')
    # On publish.html the feature's words are below its steps, as every other step's are.
    for where in (FEATURE_YOUTUBE, FEATURE_SPOTIFY):
        if ' above' in ' '.join(by_feature[where]['do']):
            failures.append(f'{where}: its words are below its steps on publish.html')
    making.FEATURES = saved_features
    tmp.cleanup()
    wed = 'db9f9f6a-1092-49be-8024-f335e060305a'
    if vertical_max_seconds({'piece_id': wed}) != 104 or vertical_max_seconds(sample) != VERTICAL_MAX_SECONDS or vertical_max_seconds(None) != VERTICAL_MAX_SECONDS:
        failures.append('the short cut\'s ceiling is its own length for a piece config/short-cuts.json lifts (104 s), the house ceiling for any other')
    if not any('at most 104 seconds' in x['tag'] for x in steps(dict(sample, piece_id=wed)) if x['where'] == 'TikTok'):
        failures.append('a lifted piece\'s TikTok step names its own ceiling')
    checks = 36
    if failures:
        print('publish kit self-test FAILED:\n  ' + '\n  '.join(failures))
        return 1
    print(f'publish kit self-test passed: {checks} checks')
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    ap.add_argument('publish', nargs='?')
    ap.add_argument('--out', default='.')
    ap.add_argument('--self-test', action='store_true')
    a = ap.parse_args(argv)
    if a.self_test:
        return self_test()
    if not a.publish:
        ap.error('give publish.json')
    print(build(a.publish, a.out))
    return 0


if __name__ == '__main__':
    sys.exit(main())
