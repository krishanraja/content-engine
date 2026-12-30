import { execFileSync } from 'node:child_process'
import { readFileSync } from 'node:fs'
import { describe, expect, it } from 'vitest'
import { LIBRARY_ABSENT, NEVER_HEADLESS, ROUTE_RULING, makeRoute, routeLine } from '../../apps/control-plane/api/board/_makeRoute'
import { OFFDAY_KINDS, captionOf, itemPrompt, offdayHead } from '../../apps/control-plane/api/board/_weekModel'

// The one route for a carousel, a meme, a Notes image and an off-day voiceover short (Rulings, Krish, 2026-11-13: "all
// the carousels should now be done in Claude, but using the Codex plug in as per the other usual workflows"; "memes and
// Notes images should go the same way"; "Off-day voiceover shorts should go the same way too"). From 26 Nov content-engine
// makes every asset from the locked v5 Library and Growth only posts it (Ruling, Krish, 2026-11-26: "I believe that growth
// should move all asset production to Content Engine"). Every prompt the board
// copies out for one of them, and every document that tells a session how to make one, says the route; the retired
// routes (the Studio's carousel commands and their renderer, Growth's Saturday art-direction run) are named nowhere
// outside docs/history and this guard. `findings` is the guard; the last block proves it can fail on the old words.

/** The retired routes, by every name they went by. */
export const RETIRED: Array<[RegExp, string]> = [
  [/studio carousel/i, 'the Studio carousel commands'],
  [/carousel engine/i, 'the old carousel engine'],
  [/carousel director/i, 'the old carousel director'],
  [/CAROUSEL_ENGINE_STATE/, 'the old carousel engine record (docs/history now)'],
  [/carousel-direction\.md/, 'the old carousel direction reference'],
  [/MindmakeCarouselSlide|HouseCarouselCard|renderCarousel|packageCarousel/, 'the old carousel renderer'],
  [/\bartdirect\b|ARTDIRECT_PROMPT/i, "Growth's retired Saturday art-direction run"],
]
/** A way of making one of these with no Claude session in it. */
export const HEADLESS: Array<[RegExp, string]> = [
  [/\bcodex exec\b|@openai\/codex|codex login --with-api-key/i, 'a headless Codex run'],
  [/\bin (?:the )?Canva\b[^.\n]{0,40}\b(?:memes?|notes? images?)\b|\b(?:memes?|notes? images?)\b[^.\n]{0,40}\bin Canva\b/i, 'memes or Notes images made in Canva'],
]

/** Growth making an asset, by every name it went by (Ruling, Krish, 2026-11-26: content-engine makes it, Growth posts it). */
export const GROWTH_MAKES: Array<[RegExp, string]> = [
  [/\bGrowth (?:makes|made)\b|\bMade by Growth\b/i, 'Growth making an asset'],
  [/render\/(?:templates|pieces|KIT)|growth\.py run kit|codex\/queue\/ on your claude\/ branch|for a card in growth-makeyourmindup/, "Growth's retired renderer or kit queue"],
  [/make_piece\.py[^\n]{0,40}--set (?:covers|video)\b/, 'the retired make_piece.py cover and video sets'],
]

/** Where the new split must already be said: the board's code and fixtures, the scripts, the workflows, the skills, the
 *  config and the documents that tell a session how to make one. learnings.json and failures.json are the record (never
 *  rewritten); config/asset-routes.json names Growth's retired renderer as retired; this guard and the tests that pin
 *  the old words as refused are the guard. The docs stage rewrites the rest of docs/. */
const SAYS_THE_SPLIT = /^(?:apps\/control-plane\/api\/|scripts\/|\.github\/workflows\/|\.agents\/skills\/|\.claude\/skills\/|config\/)/
const SPLIT_RECORD = new Set(['config/learnings.json', 'config/failures.json', 'config/asset-routes.json'])

/** The text a session reads, with the blocks ai-harness renders (and owns) left out. */
export function ownText(text: string): string {
  return text.replace(/<!-- (krish-canon|krish-repo-context|krish-repo-admin):start[\s\S]*?<!-- \1:end -->/g, '')
}

/** Every retired route or headless way of making one that `text` names, as `<file>: <why>`. */
export function findings(file: string, text: string, rules = [...RETIRED, ...HEADLESS]): string[] {
  const own = ownText(text)
  return rules.filter(([re]) => re.test(own)).map(([, why]) => `${file}: names ${why}`)
}

// CRLF on a Windows checkout reads as LF here, so a source-text match means the same on every runner (full verify was
// red on Windows from 13 Nov over this file's produce_day.py match).
const read = (f: string) => readFileSync(f, 'utf8').replace(/\r\n/g, '\n')

/** The documents and prompts that tell a session how one of these is made. Each says the route. */
const TELLS_HOW = [
  'docs/CAROUSEL-STANDARD.md', 'docs/GROWTH-HANDOFF.md', 'docs/PUBLISH_BOARDS.md', 'AGENTS.md',
  '.agents/skills/plan-week/references/offdays.md', '.agents/skills/produce-video/SKILL.md', '.agents/skills/ve/SKILL.md',
  '.claude/skills/produce-video/SKILL.md', '.claude/skills/ve/SKILL.md', '.agents/skills/ve/references/pictures.md',
  'apps/control-plane/api/board/_makeRoute.ts',
]

/** Kept in the repository on purpose, each with its reason; nothing else outside docs/history may name a retired route. */
const DATED = new Map<string, string>([
  ['NOW.md', 'written only by the closeout fold on main (scripts/check_now_untouched.py); its stale-documents line goes at the next steward pass'],
  ['docs/walks/2026-09-three-piece-walk.md', 'a dated engineering walk of September 2026, describing the Studio as it was'],
  ['docs/handovers/2026-11-03-board-offdays-and-saturday.md', 'a dated handover of 3 November 2026'],
  ['tests/control-plane/make-route.test.ts', 'this guard'],
])

describe('the one route for carousels, memes, Notes images and off-day voiceover shorts (Rulings, Krish, 2026-11-13)', () => {
  it('sorts every off-day kind onto its route by what it is', () => {
    expect(OFFDAY_KINDS.map(k => k.key)).toEqual(['supporting', 'voiceover', 'explainer', 'good_news', 'meme'])
    const cases: Array<[string, string, ReturnType<typeof makeRoute>]> = [
      ['supporting', 'Level-up move, carousel, 4 cards, 4:5', 'still'],
      ['good_news', 'Uplifting AI news carousel, 6 cards, 4:5', 'still'],
      ['explainer', 'Explainer carousel, infographic, 5 cards, 4:5', 'still'],
      ['meme', 'Meme, 1 image, 4:5', 'still'],
      ['meme', 'Meme carousel, 3 cards, 4:5', 'still'],
      ['explainer', 'Substack Note with an image', 'still'],
      ['voiceover', 'Voiceover short with motion graphics, about 40 seconds, 9:16', 'motion'],
      ['good_news', 'Uplifting AI news short, voiceover over real footage, about 45 seconds, 9:16', 'motion'],
      ['meme', 'Meme video, 9:16', 'motion'],
      ['explainer', "30-second short, cut from Friday's video", null],
    ]
    for (const [kind, format, route] of cases) expect([kind, format, makeRoute(kind, format)]).toEqual([kind, format, route])
  })

  it('puts the route in the Claude prompt of every approved off-day post', () => {
    const base = { day: 'tue' as const, date: '2026-11-17', title: 'An approved post', line: 'Approved by you.', piece_id: null, key: 'off-tue-x' }
    const still = itemPrompt('2026-11-16', { ...base, kind_label: 'Carousel for Monday\'s piece' }, 'post', 'still')
    const motion = itemPrompt('2026-11-16', { ...base, kind_label: 'Voiceover short' }, 'post', 'motion')
    for (const a of [still, motion]) {
      expect(a.label).toBe('Claude production prompt')
      if (a.kind !== 'prompt') throw new Error('not a prompt')
      expect(a.prompt).toContain(ROUTE_RULING)
      expect(a.prompt).toContain(NEVER_HEADLESS)
      expect(a.prompt).toContain('Codex plugin')
      expect(a.prompt).toContain('Keep the board current as you work')
      expect(findings('prompt', a.prompt)).toEqual([])
      expect(findings('prompt', a.prompt, GROWTH_MAKES)).toEqual([])
      // The make flow asks the judges and writes the captions itself; Growth posts.
      for (const words of ['scripts/post-pack/judge_assets.py ask', 'scripts/post-pack/channel_captions.py', 'Growth posts it']) expect(a.prompt).toContain(words)
    }
    if (still.kind !== 'prompt' || motion.kind !== 'prompt') throw new Error('not a prompt')
    for (const words of ['scripts/carousel_check.py', 'carousel_check.py --cards', 'carousel-deck/3', 'config/carousel-format.json', 'scripts/carousel_make.py <piece> --set <set> --deck DECK.json', '4 to 7 slides', 'never "Follow for more"', 'A refusal fails the run', 'python scripts/library/make_piece.py <piece> --set <set>',
      'python scripts/covers/make_covers.py <piece> --out <folder>', 'covers.json', 'scripts/post-pack/asset_routes.py command', `"${LIBRARY_ABSENT}"`, 'never draw it another way',
      'licensed Commons photo', 'No badges', '10/10 judges', '3 Posts', 'inspiration cards Krish ticked']) {
      expect(still.prompt).toContain(words)
    }
    for (const words of ['ve route', 'docs/ve/ENGINE.md', 'signed spec', 've verify-card', 'separate reviewer watches and listens', 'The voice comes from where it comes from today', 'scripts/covers/make_covers.py']) {
      expect(motion.prompt).toContain(words)
    }
    // No Codex-built card for the pictures, no Growth renderer, no retired Library set.
    for (const gone of ['scripts/ve.py card (kind carousel', 'codex/queue', '--set covers', '--set video', 'carousel-deck/1', '8 to 20 words', 'at most 10 cards']) expect(still.prompt).not.toContain(gone)
    expect(still.prompt).toContain('render.py --check-locks')
    expect(still.prompt).toContain('piece-words-nb')
    expect(still.prompt).toContain('--card')
    expect(motion.prompt).toContain('cover_in_cut.py')
    for (const prompt of [still.prompt, motion.prompt, offdayHead(null)]) {
      expect(prompt).not.toMatch(/from the (locked )?v5 Library/)
    }
    expect(routeLine('still')).not.toBe(routeLine('motion'))
    // A post neither route makes says the split: content-engine makes it, Growth posts it.
    expect(offdayHead(null)).toContain('content-engine makes this off-day post')
    expect(offdayHead(null)).toContain('Growth (krishanraja/growth-makeyourmindup) posts it and makes nothing')
    expect(findings('head', offdayHead(null), GROWTH_MAKES)).toEqual([])
  })

  it('says the new split everywhere a session or the board reads it: content-engine makes it, Growth posts it', () => {
    const files = execFileSync('git', ['ls-files', '-z'], { encoding: 'utf8' }).split('\0').filter(Boolean)
      .filter(f => (SAYS_THE_SPLIT.test(f) || TELLS_HOW.includes(f)) && !SPLIT_RECORD.has(f) && /\.(md|ts|tsx|mjs|js|py|json|ya?ml)$/.test(f))
      .filter(f => !['docs/GROWTH-HANDOFF.md', 'docs/PUBLISH_BOARDS.md', 'AGENTS.md'].includes(f))
    expect(files.length).toBeGreaterThan(100)
    const found = files.flatMap(f => {
      let text: string
      try { text = read(f) } catch { return [] }
      return findings(f, text, GROWTH_MAKES)
    })
    expect(found).toEqual([])
  })

  it('every document that tells a session how one is made says the route and names no retired one', () => {
    for (const file of TELLS_HOW) {
      const text = read(file)
      expect([file, findings(file, text)]).toEqual([file, []])
      const flat = ownText(text).replace(/\s+/g, ' ')
      expect([file, /Claude session/.test(flat) && /Codex plugin|ve route/.test(flat)]).toEqual([file, true])
    }
    const standard = read('docs/CAROUSEL-STANDARD.md').replace(/\s+/g, ' ')
    expect(standard).toContain('## How a carousel is made (Ruling, Krish, 13 November 2026)')
    for (const words of ['all the carousels should now be done in Claude', 'memes and Notes images should go the same way', 'Off-day voiceover shorts should go the same way too']) {
      expect(standard).toContain(words)
    }
  })

  it('names the retired routes nowhere in the repository outside docs/history', () => {
    const files = execFileSync('git', ['ls-files', '-z'], { encoding: 'utf8' }).split('\0').filter(Boolean)
      .filter(f => !f.startsWith('docs/history/') && !DATED.has(f) && /\.(md|ts|tsx|mjs|js|py|json|ya?ml|ps1|sh|txt)$/.test(f))
    const found = files.flatMap(f => {
      let text: string
      try { text = read(f) } catch { return [] }
      return findings(f, text, RETIRED)
    })
    expect(found).toEqual([])
  }, 20_000) // Reads every tracked text file on disk, including on a cold cloud checkout.

  it('makes none of them in a scheduled job, a headless model run or a template engine', () => {
    const flows = execFileSync('git', ['ls-files', '.github/workflows'], { encoding: 'utf8' }).split('\n').filter(f => /\.ya?ml$/.test(f))
    expect(flows.length).toBeGreaterThan(5)
    for (const flow of flows) expect(findings(flow, read(flow), HEADLESS)).toEqual([])
    // The day runner makes series days only: an off-day short is made on the ve route from a Claude session.
    expect(read('scripts/produce_day.py')).toMatch(/off = offday_reason\(post_path\)\n\s+if off:\n\s+raise Stop\(off\)/)
  })

  it('can fail: the words the board and the documents carried before the ruling are refused', () => {
    // The off-day prompt as it stood on 12 Nov: no route in it.
    const old = 'Growth makes and posts off-day posts (krishanraja/growth-makeyourmindup), to content-engine docs/CAROUSEL-STANDARD.md and the rejection floor. Make or post exactly what Krish approved, nothing else.'
    expect(old.includes(ROUTE_RULING) || old.includes(NEVER_HEADLESS)).toBe(false)
    expect(findings('old', 'Use content-engine production and editorial guidance, its live mandate, docs/CAROUSEL_ENGINE_STATE.md and docs/STYLE_REFERENCES.md.')).toHaveLength(1)
    expect(findings('old', 'This is the current-state record of the Mindmake Carousel Engine (the `studio carousel` commands).')).toHaveLength(2)
    expect(findings('old', 'python3 growth.py run artdirect check render/pieces/off-sat-goodnews')).toHaveLength(1)
    expect(findings('old', 'Growth makes Substack Notes and memes in Canva, the formats content-engine does not cover')).toHaveLength(1)
    // The split before 26 Nov: Growth made the assets, on its own renderer and kit queue.
    expect(findings('old', old, GROWTH_MAKES)).toHaveLength(1)
    expect(findings('old', "label: p.state === 'made' ? 'Made by Growth' : 'Scheduled'", GROWTH_MAKES)).toHaveLength(1)
    expect(findings('old', 'plugin: ve dispatch, or, for a card in growth-makeyourmindup, its codex/queue/ on your claude/ branch', GROWTH_MAKES)).toHaveLength(1)
    expect(findings('old', "Growth's kit `render/pieces/off-sat-goodnews` holds the words", GROWTH_MAKES)).toHaveLength(1)
    expect(findings('old', 'python scripts/library/make_piece.py docs/plans/mon --set covers', GROWTH_MAKES)).toHaveLength(1)
    expect(findings('old', 'npm install --global @openai/codex@0.165.0 && printenv OPENAI_API_KEY | codex login --with-api-key')).toHaveLength(1)
    // The generated canon block is ai-harness's to change, so it is left out of a file's own text.
    expect(findings('AGENTS.md', '<!-- krish-canon:start x -->\n`docs/CAROUSEL_ENGINE_STATE.md`\n<!-- krish-canon:end -->')).toEqual([])
  })
})

// Krish, 2026-11-18: "the meme Claude production prompt [...] tries to produce a carousel, when we actually want to make a
// meme - download that exact video, reskin it, put our caption, and the wordmark in the bottom right corner."
describe('a meme template is reskinned, never made as a carousel', () => {
  const template = {
    title: 'AI translator', clip: { url: 'https://v.redd.it/abc/DASH_720.mp4', page: 'https://www.reddit.com/r/memes/comments/abc/x/', poster: null, seconds: 12 },
    found: { place: 'reddit' as const, label: 'r/memes, top of the week', url: null }, credit: 'u/someone', what_happens: 'A man talks to a machine.',
    why_it_works: '', mechanism: [], moment: null, date: null,
  }
  it('routes a meme that carries a template clip to the reskin route, whatever its format says', () => {
    expect(makeRoute('meme', 'Meme, 1 image, 4:5', true)).toBe('reskin')
    expect(makeRoute('meme', 'Meme video, 9:16', true)).toBe('reskin')
    // A meme with no template is made as before.
    expect(makeRoute('meme', 'Meme, 1 image, 4:5', false)).toBe('still')
    expect(makeRoute('meme', 'Meme video, 9:16')).toBe('motion')
    // Only a meme: a template on another kind changes nothing.
    expect(makeRoute('supporting', 'Level-up move, carousel, 4 cards, 4:5', true)).toBe('still')
  })

  it('the prompt says download that exact clip, reskin it, his caption and the wordmark bottom right, and asks for no carousel', () => {
    const base = { day: 'sat' as const, date: '2026-11-21', title: 'AI translator meme', line: 'Approved by you.', piece_id: null, key: 'off-sat-x', kind_label: 'Meme' }
    const a = itemPrompt('2026-11-16', base, 'post', 'reskin', null, null, null, offdayHead('reskin', template, '"When you realize your translator is also a lawyer"'))
    if (a.kind !== 'prompt') throw new Error('not a prompt')
    for (const words of ['not a carousel', 'Download that exact clip', template.clip.url, template.clip.page, 'full frame, never cropped at the sides', 'wordmark small at the bottom right',
      'right-aligned to the clip', 'When you realize your translator is also a lawyer', 'docs/MEME-STANDARD.md', 'social_clip receipt', 'Keep the board current as you work']) {
      expect(a.prompt).toContain(words)
    }
    expect(a.prompt).toContain('cover_in_cut.py')
    expect(a.prompt).toContain('4:5 version on hold')
    expect(a.prompt.indexOf('cover_in_cut.py')).toBeLessThan(a.prompt.indexOf('social_clip receipt'))
    expect(a.prompt).not.toContain('carousel-deck/1')
    expect(a.prompt).not.toContain('scripts/carousel_check.py DECK.json')
    expect(a.prompt).not.toContain('docs/CAROUSEL-STANDARD.md, "How a carousel is made"')
    expect(findings('prompt', a.prompt)).toEqual([])
    // No caption yet: it is asked for once, never invented.
    expect(offdayHead('reskin', template, null)).toContain('He has not written a caption yet: ask him once.')
  })
})

// Krish, 2026-11-18: "the meme template prompt does not pull through if I choose my own caption instead of selecting one of the
// choices? not sure if it pulls that through either". Both routes fill one box and arrive as the words on his Approve press.
describe('a meme template prompt carries his caption however he gave it', () => {
  const opt = (over: Record<string, unknown>) => ({ id: 'x', doc_id: 'off-sat-x', status: 'approved', said: null, outcome: null, ...over }) as unknown as Parameters<typeof captionOf>[0]
  it('takes the words on his Approve press, typed or tapped from an idea, the same way', () => {
    const typed = 'POV: Anthropic counting what you paid it to summarize an email.'
    expect(captionOf(opt({ outcome: { id: 'approved', label: 'Approved', at: null, words: typed } }), null)).toBe(typed)
    // The caption ideas are only ideas: one he did not choose is never his caption.
    expect(captionOf(opt({ caption_ideas: ['When you realize it is a meme'], outcome: { id: 'approved', label: 'Approved', at: null, words: null } }), null)).toBeNull()
    expect(captionOf(opt({ said: typed }), null)).toBe(typed)
  })
  it('falls back to his words on the option, then a note on its record, and never a session\'s unpressed words', () => {
    expect(captionOf(opt({ said: 'Noted by an AI session, but you have not approved it here: a caption' }), { note: 'POV: from the record' })).toBe('POV: from the record')
    expect(captionOf(opt({}), null)).toBeNull()
  })
  it('puts his caption in the prompt exactly, and asks for it once when there is none', () => {
    const t = { title: 'T', clip: { url: 'https://v.redd.it/a.mp4', page: 'https://www.reddit.com/r/memes/c/a/', poster: null, seconds: 9 }, found: { place: 'reddit' as const, label: 'r/memes', url: null }, credit: '', what_happens: '', why_it_works: '', mechanism: [], moment: null, date: null }
    expect(offdayHead('reskin', t, 'POV: Anthropic counting what you paid it to summarize an email.')).toContain('set exactly these): POV: Anthropic counting what you paid it to summarize an email.')
    expect(offdayHead('reskin', t, null)).toContain('He has not written a caption yet: ask him once.')
  })
})
