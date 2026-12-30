import { afterEach, describe, expect, it, vi } from 'vitest'
import { createHash } from 'node:crypto'
import { readFileSync } from 'node:fs'
import type { VercelRequest, VercelResponse } from '@vercel/node'
import { CAPTIONS, EXPERIMENTS, LAST_MOTION, StyleError, dayStyle, motionBank, nextStyle, sampleUrl, saveStyle, stylePick, undrawableMotion, type MotionModule, type StyleInputs } from '../../apps/control-plane/api/board/_style.js'
import { createBoardHandler } from '../../apps/control-plane/api/board/_handler.js'
import { lookPresses } from '../../apps/control-plane/api/board/_weekModel.js'
vi.mock('../../packages/core/src/media-rollout.js', () => ({ mediaQualityEnforced: () => false, mediaQualityRollout: () => ({ status: 'candidate_pending_calibration' }) }))

// The style choices on a piece (view contract 1.4.0, day.path.style; docs/PUBLISH_BOARDS.md, "The style choices"):
// Krish picks the motion style and the caption style on the board, beside the treatment, and says "Not this" to any he
// does not want; his press writes meta.style on the piece, guarded so a write in between is kept.

type Body = Record<string, any>
const PIECE = '8287846b-6618-4a19-9fb8-23ad4eca2718'
const m = (id: string, fits: string, krish_verdict: string, point_types: string[], formats = ['long_video', 'short_video'], ve_route = ['headline']): MotionModule =>
  ({ id, name: `The ${id} style`, how: `How ${id} moves.`, rules: [`${id} rule`], point_types, formats, fits, krish_verdict, ve_route })
const BANK = [m('swiss', 'often', 'untested', ['claim', 'number']), m('ladder', 'often', 'liked', ['number', 'comparison']),
  m('morph', 'sometimes', 'untested', ['transformation']), m('tall-only', 'often', 'untested', ['number'], ['short_video']),
  m('retro', 'rarely', 'not for us', ['mood']), m('ink', 'rarely', 'untested', ['mood']),
  m('undrawn', 'often', 'liked', ['number'], ['long_video', 'short_video'], ['needs_device', 'undrawn_stage'])]
const inputs = (extra: Partial<StyleInputs> = {}): StyleInputs => ({ pieceId: PIECE, meta: {}, formats: ['long_video', 'short_video'], points: null,
  motion: BANK, looks: [{ id: 'face-with-proof', name: 'Face-led', pitch: 'His face with the proof.', status: 'proven' }], recommendedLook: 'face-with-proof', ...extra })
const ids = (o: Array<{ id: string; recommended: boolean }>) => o.filter(x => x.recommended).map(x => x.id)

describe('the motion styles on a piece', () => {
  it('reads the bank\'s motion layer, in bank order', () => {
    const styles = JSON.parse(readFileSync('config/style-references.json', 'utf8'))
    const bank = motionBank(styles)
    expect(bank.length).toBeGreaterThan(0)
    expect(bank.every(x => x.name && x.how && x.rules.length && x.formats.length)).toBe(true)
    expect(bank.map(x => x.id)).toEqual(styles.bank.filter((x: Body) => x.layer === 'motion' && x.krish_verdict !== 'not for us').map((x: Body) => x.id))
  })

  it('recommends at most three, made for every format the piece makes: often first, then his liked ones', () => {
    const s = dayStyle(inputs())
    expect(ids(s.motion.options)).toEqual(['ladder', 'swiss', 'morph'])
    expect(s.motion.options.find(o => o.id === 'ladder')!.why).toBe('You liked it before. It often suits your channel.')
    expect(s.motion.options.find(o => o.id === 'tall-only')!.recommended).toBe(false)
    // Every option is listed, with its rules, point types, formats and both presses.
    expect(s.motion.options.map(o => o.id)).toEqual(['ladder', 'swiss', 'morph', 'tall-only', 'retro', 'ink', 'undrawn'])
    expect(s.motion.options[1]).toMatchObject({ line: 'How swiss moves.', rules: ['swiss rule'], point_types: ['claim', 'number'], ready: true, sample_url: null,
      presses: { yes: { label: 'Yes', op: 'style', body: { piece_id: PIECE, motion: 'swiss' } }, not_this: { label: 'Not this', op: 'style', body: { piece_id: PIECE, reject: { layer: 'motion', id: 'swiss' } } } } })
  })

  it('matches the piece\'s point types when its spec names them', () => {
    const s = dayStyle(inputs({ points: ['transformation'] }))
    expect(ids(s.motion.options)).toEqual(['morph'])
    expect(s.motion.options.find(o => o.id === 'morph')!.why).toBe('It is good at showing the transformation points in this piece. It sometimes suits your channel.')
    expect(ids(dayStyle(inputs({ formats: ['short_video'], points: ['number'] })).motion.options)).toEqual(['ladder', 'swiss', 'tall-only'])
  })

  it('shows shape morph last of all, after every other style, and not ready (Krish, 2026-11-17)', () => {
    const styles = JSON.parse(readFileSync('config/style-references.json', 'utf8'))
    const bank = motionBank(styles)
    expect(LAST_MOTION).toBe('shape-morph')
    expect(bank.some(x => x.id === LAST_MOTION)).toBe(true)
    for (const extra of [{}, { points: ['number'] }, { recommendedMotion: bank[0]!.id }] as Partial<StyleInputs>[]) {
      const options = dayStyle(inputs({ motion: bank, ...extra })).motion.options
      expect(options.at(-1)).toMatchObject({ id: LAST_MOTION, ready: false, recommended: false })
      expect(options).toHaveLength(bank.length)
    }
  })

  it('never recommends one ve cannot draw yet (needs_device), the rule ve styles keeps', () => {
    const s = dayStyle(inputs({ points: ['number'] }))
    expect(s.motion.options.find(o => o.id === 'undrawn')).toMatchObject({ ready: false, recommended: false })
    expect(ids(s.motion.options)).toEqual(['ladder', 'swiss'])
  })

  it('shows a Creago style like any other, with its credit, and Coming soon until its home computer is registered (Krish, 2026-12-03)', () => {
    const credit = { maker: 'Addy Osmani', handle: '@addyosmani', url: 'https://x.com/addyosmani/status/2103009037164110327' }
    const bankOf = (route: string[]) => motionBank({ bank: [...BANK.map(x => ({ ...x, layer: 'motion' })),
      { id: 'creago-c023', layer: 'motion', name: 'Storybook and blueprint explainer', how: 'Two worlds.', rules: ['r'], point_types: ['number'],
        formats: ['long_video', 'short_video'], fits: 'often', krish_verdict: 'liked', ve_route: route, renderer: 'creago', creago_id: 'C023', credit }] })
    const waiting = dayStyle(inputs({ motion: bankOf(['creago', 'needs_host']), points: ['number'] }))
    expect(waiting.motion.options.find(o => o.id === 'creago-c023')).toMatchObject({ ready: false, recommended: false, credit })
    expect(undrawableMotion({ bank: [{ id: 'creago-c023', layer: 'motion', ve_route: ['creago', 'needs_host'] }] })).toEqual(new Set(['creago-c023']))
    const hosted = dayStyle(inputs({ motion: bankOf(['creago']), points: ['number'] }))
    expect(hosted.motion.options.find(o => o.id === 'creago-c023')).toMatchObject({ ready: true, recommended: true, credit })
    // The Pick the motion style press carries the same credit on the option (1.38.0).
    const press = lookPresses(PIECE, hosted).find(a => (a as Body).choose?.path === 'motion') as Body
    expect(press.choose.options.find((o: Body) => o.value === 'creago-c023').credit).toEqual(credit)
    expect(press.choose.options.find((o: Body) => o.value === 'ladder').credit).toBeUndefined()
    // A house style carries no credit; an outside link that is not https is never carried.
    expect(hosted.motion.options.find(o => o.id === 'ladder')!.credit).toBeUndefined()
    expect(motionBank({ bank: [{ id: 'x', layer: 'motion', credit: { maker: 'Someone', url: 'javascript:alert(1)' } }] })[0]!.credit).toBeUndefined()
  })

  it('the bank\'s Creago styles all carry a credit and wait on their home computer until it is registered', () => {
    const styles = JSON.parse(readFileSync('config/style-references.json', 'utf8'))
    const tools = JSON.parse(readFileSync('config/ve/tools.json', 'utf8'))
    const creago = motionBank(styles).filter(x => x.id.startsWith('creago-'))
    expect(creago.length).toBeGreaterThan(0)
    expect(creago.every(x => x.credit && x.credit.url.startsWith('https://'))).toBe(true)
    const waiting = !tools.tools.creago.host
    expect(creago.every(x => x.ve_route.includes('needs_host') === waiting)).toBe(true)
  })

  it('never recommends one he called not for us, or one he said Not this to on this piece', () => {
    const s = dayStyle(inputs({ points: ['mood'], meta: { style: { rejected: { motion: ['ink'], captions: [] } } } }))
    expect(ids(s.motion.options)).toEqual([])
    expect(s.motion.options.find(o => o.id === 'retro')!.rejected).toBe(true)
    expect(s.motion.options.find(o => o.id === 'ink')!.rejected).toBe(true)
    expect(ids(dayStyle(inputs({ meta: { style: { rejected: { motion: ['ladder'] } } } })).motion.options)).toEqual(['swiss', 'morph', 'ink'])
  })

  it('passes the week plan\'s pick through the same filter: never one ve cannot draw or one he called not for us', () => {
    // Fleet audit 14 Nov (ve-1): the plan named two 3D styles that wait on a device and he had rejected; a pick on one
    // would have rendered the house motion without a word.
    const planned = dayStyle(inputs({ recommendedMotion: 'swiss' }))
    expect(ids(planned.motion.options)).toEqual(['swiss'])
    for (const id of ['undrawn', 'retro']) {
      const s = dayStyle(inputs({ recommendedMotion: id }))
      expect(ids(s.motion.options)).toEqual(['ladder', 'swiss', 'morph'])
      expect(s.motion.options.find(o => o.id === id)!.recommended).toBe(false)
    }
  })

  it('shows his pick first, then his Pick a style gate, then a creative direction he signed', () => {
    const signed = { piece_id: PIECE, signed: { by: 'Krish', on: '2026-11-15' }, style: { motion: { module: 'morph' } }, brand: { caption_theme: 'cinematic' } }
    const gate = { state: 'picked' as const, at: '2026-11-14T10:00:00Z', sha256: 'a'.repeat(64), module: 'swiss' }
    expect(dayStyle(inputs({ meta: { style: { motion: 'ladder', at: '2026-11-15T11:00:00Z' } }, gate, spec: signed })).motion)
      .toMatchObject({ picked: 'ladder', picked_by: 'Krish', picked_at: '2026-11-15T11:00:00Z' })
    expect(dayStyle(inputs({ gate, spec: signed })).motion).toMatchObject({ picked: 'swiss', picked_by: 'Krish', picked_at: '2026-11-14T10:00:00Z' })
    expect(dayStyle(inputs({ spec: signed })).motion).toMatchObject({ picked: 'morph', picked_by: 'spec', picked_at: '2026-11-15' })
    expect(dayStyle(inputs({ spec: signed })).captions).toMatchObject({ picked: 'cinematic', picked_by: 'spec' })
    // A spec he has not signed is never shown as a pick.
    const unsigned = { ...signed, signed: undefined }
    expect(dayStyle(inputs({ spec: unsigned })).motion).toMatchObject({ picked: null, picked_by: null, picked_at: null })
    expect(dayStyle(inputs({ spec: unsigned })).captions.picked).toBeNull()
  })
})

describe('the caption styles on a piece', () => {
  it('lists every style ve draws, in names.ts order, each with a name, a line and its rules', () => {
    const names = readFileSync('apps/renderer/src/engine/captions/names.ts', 'utf8')
    // names.ts lists the depth styles twice (CAPTION_THEMES and DEPTH_THEMES): each name counts once, in its first place.
    const listed = [...new Set([...names.matchAll(/'([a-z0-9-]+)'/g)].map(x => x[1]))].filter(x => CAPTIONS.some(c => c.id === x))
    expect(CAPTIONS.map(c => c.id)).toEqual(listed)
    for (const c of CAPTIONS) {
      expect(c.name && c.line && c.rules.length).toBeTruthy()
      expect(`${c.name} ${c.line} ${c.rules.join(' ')}`).not.toMatch(/—/)
    }
  })

  // Ruling (Krish, 2026-12-28): "put everything live". The News Bill is the look of a new piece, and older ones stay v5.
  it('offers and recommends the News Bill\'s caption on a new piece, and only there', () => {
    const bill = (extra: Partial<StyleInputs>) => dayStyle(inputs(extra)).captions.options.filter(o => o.id === 'news-bill-quiet').map(o => o.recommended)
    expect(ids(dayStyle(inputs({ date: '2026-12-28' })).captions.options)).toEqual(['news-bill-quiet'])
    expect(dayStyle(inputs()).captions.options.slice(0, 4).map(o => o.id)).toEqual(['news-bill-quiet', 'news-bill-column', 'news-bill-turn', 'news-bill-underline'])
    expect(dayStyle(inputs()).captions.options.find(o => o.id === 'news-bill-quiet')!.why).toMatch(/put everything live/)
    expect(bill({ spec: { piece_id: PIECE, style: { look: 'news-bill' } } })).toEqual([true])
    // A v5 piece is never offered it: dated before the change, or its spec says v5 or, being older than looks, names none.
    expect(bill({ date: '2026-12-25' })).toEqual([])
    expect(bill({ date: '2026-12-30', spec: { piece_id: PIECE, style: { look: 'v5' } } })).toEqual([])
    expect(bill({ date: '2026-12-30', spec: { piece_id: PIECE, signed: { by: 'Krish', on: '2026-11-15' }, style: {} } })).toEqual([])
    // Turned down, the next is the one with his words. Every other style stays his to pick.
    const no = dayStyle(inputs({ meta: { style: { rejected: { captions: ['news-bill-quiet'] } } } }))
    expect(ids(no.captions.options)).toEqual(['art-directed'])
    expect(no.captions.options.length).toBe(CAPTIONS.length)
    expect(stylePick({ piece_id: PIECE, captions: 'news-bill-quiet' }, null)).toEqual({ captions: 'news-bill-quiet' })
  })

  it.each([['news-bill-column', 'source-fold'], ['news-bill-turn', 'measure-line'], ['news-bill-underline', 'measure-line']])(
    'keeps %s and %s independent through planning, picking and sign-off', (captions, motion) => {
      const bank = motionBank(JSON.parse(readFileSync('config/style-references.json', 'utf8')))
      const plan = dayStyle(inputs({ motion: bank, recommendedCaptions: captions, recommendedMotion: motion }))
      const option = plan.captions.options.find(o => o.id === captions)!
      expect(option).toMatchObject({ recommended: true, rejected: false, sample_url: null })
      expect(stylePick(option.presses.yes.body, null)).toEqual({ captions })
      expect(plan.motion.options.find(o => o.id === motion)).toMatchObject({ recommended: true, ready: true })
      const spec = { signed: { by: 'Krish' }, style: { look: 'news-bill', captions: { theme: captions } },
        brand: { caption_theme: 'news-bill-quiet' } }
      expect(dayStyle(inputs({ spec })).captions).toMatchObject({ picked: captions, picked_by: 'spec' })
      const old = dayStyle(inputs({ spec: { style: { look: 'v5' } }, recommendedCaptions: captions }))
      expect(old.captions.options.some(o => o.id === captions)).toBe(false)
      const rejected = dayStyle(inputs({ recommendedCaptions: captions, meta: { style: { rejected: { captions: [captions] } } } }))
      expect(ids(rejected.captions.options)).toEqual(['news-bill-quiet'])
    })

  it('uses the picker’s companion caption without changing a pick, rejection or explicit plan', () => {
    const bank = motionBank(JSON.parse(readFileSync('config/style-references.json', 'utf8')))
    const model = (extra: Partial<StyleInputs>) => dayStyle(inputs({ motion: bank, recommendedMotion: 'measure-line', ...extra }))
    const options = model({}).captions
    expect(ids(options.options)).toEqual(['news-bill-column'])
    expect(options.options.find(o => o.recommended)?.why).toContain('Measure line')
    expect(options.picked).toBeNull()
    expect(ids(model({ recommendedCaptions: 'news-bill-turn' }).captions.options)).toEqual(['news-bill-turn'])
    const no = model({ meta: { style: { rejected: { captions: ['news-bill-column'] } } } })
    expect(ids(no.captions.options)).toEqual(['news-bill-quiet'])
    const comparison = model({ spec: { style: { look: 'news-bill' }, objects: [{ device: 'kinetic_stat', params: { ghost: true } }] } })
    expect(ids(comparison.captions.options)).toEqual(['news-bill-underline'])
    const speech = (extra: Partial<StyleInputs>) => model({ recommendedMotion: 'speech-only', formats: ['short_video'], ...extra })
      .motion.options.find(o => o.id === 'speech-only')
    expect(speech({})).toMatchObject({ recommended: true, ready: true })
    expect(speech({ spec: { style: { look: 'news-bill' }, audio: { master: 'vo' } } })).toMatchObject({ recommended: false, ready: false })
    const face = model({ formats: ['short_video'], recommendedMotion: 'speech-only', recommendedCaptions: 'art-directed',
      meta: { style: { rejected: { captions: ['news-bill-quiet'] } } } })
    expect(ids(face.captions.options)).toEqual(['news-bill-underline'])
    expect(speech({ formats: ['long_video'] })).toMatchObject({ recommended: false, ready: false })
    expect(speech({ spec: { style: { look: 'v5' } } })).toMatchObject({ recommended: false, ready: false })
  })

  it('recommends his pick, art-directed, with his own words, on a v5 piece, unless he said Not this to it here', () => {
    const s = dayStyle(inputs({ date: '2026-12-25' }))
    expect(ids(s.captions.options)).toEqual(['art-directed'])
    expect(s.captions.options.find(o => o.id === 'art-directed')!.why).toMatch(/like an art director would do them/)
    const no = dayStyle(inputs({ date: '2026-12-25', meta: { style: { rejected: { captions: ['art-directed'] } } } }))
    expect(ids(no.captions.options)).toEqual([])
    expect(no.captions.options.find(o => o.id === 'art-directed')!.rejected).toBe(true)
    expect(s.captions.options[0]!.presses.yes.body).toEqual({ piece_id: PIECE, captions: 'karaoke' })
  })
})

describe('the treatment in the same shape', () => {
  it('lists the looks with the Sunday room\'s recommendation, answered by the look op keeping his experiment and inspiration', () => {
    const s = dayStyle(inputs({ meta: { look: { production: 'face-with-proof', experiment: 'kinetic-movement', inspiration: ['c1'], at: '2026-11-15T10:00:00Z' } } }))
    expect(s.treatment).toMatchObject({ picked: 'face-with-proof', picked_by: 'Krish', picked_at: '2026-11-15T10:00:00Z' })
    expect(s.treatment.options[0]).toMatchObject({ recommended: true, line: 'You talk to the camera. The picture cuts to the evidence on the exact words it proves.',
      presses: { yes: { op: 'look', body: { piece_id: PIECE, production: 'face-with-proof', experiment: null, inspiration: ['c1'] } } } })
    // "Not this" on a look, the same shape as motion and captions (mock M5: Yes, Not this, Change it, Add a note on every
    // option), on every look but the picked one, which he changes by picking another.
    expect(s.treatment.options[0]!.presses.not_this).toBeUndefined()
    const two = [{ id: 'face-with-proof', name: 'Face-led', pitch: 'His face with the proof.', status: 'proven' }, { id: 'data-story', name: 'One number per frame', pitch: 'A number a frame.', status: 'trial' }]
    const other = dayStyle(inputs({ looks: two, meta: { look: { production: 'face-with-proof' } } })).treatment.options.find(o => o.id === 'data-story')!
    expect(other.presses.not_this).toMatchObject({ label: 'Not this', op: 'style', body: { piece_id: PIECE, reject: { layer: 'treatment', id: 'data-story' } } })
    expect(dayStyle(inputs({ looks: two })).treatment.options.every(o => o.presses.not_this)).toBe(true)
  })

  it('a look he said Not this to is not recommended, and is said so, until he picks it', () => {
    const no = dayStyle(inputs({ meta: { style: { rejected: { treatment: ['face-with-proof'] } } } }))
    const face = no.treatment.options.find(o => o.id === 'face-with-proof')!
    expect(face).toMatchObject({ rejected: true, recommended: false, why: null })
    const picked = dayStyle(inputs({ meta: { look: { production: 'face-with-proof' }, style: { rejected: { treatment: ['face-with-proof'] } } } }))
    expect(picked.treatment.options.find(o => o.id === 'face-with-proof')!.rejected).toBe(false)
  })

  it('with no look from the Sunday room, the proven one is recommended with its reason, so a whole set is offered (1.18.0)', () => {
    const two = [{ id: 'data-story', name: 'One number per frame', pitch: 'A number a frame.', status: 'trial' }, { id: 'face-with-proof', name: 'Face-led', pitch: 'His face with the proof.', status: 'proven' }]
    const none = dayStyle(inputs({ looks: two, recommendedLook: null })).treatment.options
    expect(ids(none)).toEqual(['face-with-proof'])
    expect(none.find(o => o.id === 'face-with-proof')!.why).toBe('It has worked before: every piece so far was made with this look.')
    expect(ids(dayStyle(inputs({ looks: two, recommendedLook: 'data-story' })).treatment.options)).toEqual(['data-story'])
    expect(ids(dayStyle(inputs({ looks: two, recommendedLook: null, meta: { style: { rejected: { treatment: ['face-with-proof'] } } } })).treatment.options)).toEqual([])
  })
})

describe('a rendered sample', () => {
  it('is only a same-site path, never an outside link', () => {
    expect(sampleUrl('motion', 'ladder', { motion: { ladder: '/api/board/2026-11-16/media/abc' } })).toBe('/api/board/2026-11-16/media/abc')
    expect(sampleUrl('motion', 'ladder', { motion: { ladder: 'https://example.org/x.mp4' } })).toBeNull()
    expect(sampleUrl('motion', 'ladder', { motion: { ladder: '//example.org/x.mp4' } })).toBeNull()
    expect(sampleUrl('captions', 'pop')).toBeNull()
  })
})

describe('his press on a style', () => {
  const motionIds = new Set(BANK.map(x => x.id))
  const refused = (body: Body, ids: Set<string> | null = motionIds) => { try { stylePick(body, ids); return null } catch (e) { return e instanceof StyleError ? [e.status, e.message] : e } }

  it('takes a known motion style, a known caption style, or a Not this on one of either', () => {
    expect(stylePick({ piece_id: PIECE, motion: 'ladder' }, motionIds)).toEqual({ motion: 'ladder' })
    expect(stylePick({ piece_id: PIECE, captions: 'art-directed' }, null)).toEqual({ captions: 'art-directed' })
    expect(stylePick({ piece_id: PIECE, reject: { layer: 'captions', id: 'karaoke' } }, null)).toEqual({ reject: { layer: 'captions', id: 'karaoke' } })
    expect(refused({ motion: 'nope' })).toEqual([400, 'unknown_motion'])
    expect(refused({ captions: 'nope' })).toEqual([400, 'unknown_caption'])
    expect(refused({ reject: { layer: 'motion', id: 'nope' } })).toEqual([400, 'unknown_motion'])
    expect(refused({ reject: { layer: 'look', id: 'x' } })).toEqual([400, 'invalid_reject'])
    expect(stylePick({ piece_id: PIECE, reject: { layer: 'treatment', id: 'face-with-proof' } }, null)).toEqual({ reject: { layer: 'treatment', id: 'face-with-proof' } })
    expect(refused({ reject: { layer: 'treatment', id: 'Not A Look!' } })).toEqual([400, 'unknown_look'])
    expect(refused({})).toEqual([400, 'nothing_to_record'])
    expect(refused({ motion: 'ladder' }, null)).toEqual([503, 'styles_unavailable'])
  })

  it('refuses a pick of a style ve cannot draw yet, and still takes his Not this on one', () => {
    // Krish, 2026-11-17: "Mark them and build all nine." A pick of one rendered the house motion instead.
    const undrawable = new Set(['undrawn'])
    const pick = (body: Body) => { try { return stylePick(body, motionIds, undrawable) } catch (e) { return e instanceof StyleError ? [e.status, e.message] : e } }
    expect(pick({ piece_id: PIECE, motion: 'undrawn' })).toEqual([409, 'not_drawable_yet'])
    expect(pick({ piece_id: PIECE, motion: 'ladder' })).toEqual({ motion: 'ladder' })
    expect(pick({ piece_id: PIECE, reject: { layer: 'motion', id: 'undrawn' } })).toEqual({ reject: { layer: 'motion', id: 'undrawn' } })
    expect(undrawableMotion({ bank: BANK.map(x => ({ ...x, layer: 'motion' })) })).toEqual(new Set(['undrawn']))
  })

  it('keeps what he said before: a Not this takes the pick away, a pick takes a style off the Not this list', () => {
    const before = { look: { production: 'face-with-proof' }, style: { motion: 'ladder', captions: 'pop', rejected: { motion: ['swiss'], captions: [] } } }
    expect(nextStyle(before, { reject: { layer: 'motion', id: 'ladder' } }, 'T')).toEqual({ motion: null, captions: 'pop', experiment: null, experiment_idea: null, rejected: { motion: ['swiss', 'ladder'], captions: [], treatment: [] }, by: 'Krish', at: 'T' })
    expect(nextStyle(before, { motion: 'swiss' }, 'T')).toEqual({ motion: 'swiss', captions: 'pop', experiment: null, experiment_idea: null, rejected: { motion: [], captions: [], treatment: [] }, by: 'Krish', at: 'T' })
    expect(nextStyle({}, { captions: 'cinematic' }, 'T')).toEqual({ motion: null, captions: 'cinematic', experiment: null, experiment_idea: null, rejected: { motion: [], captions: [], treatment: [] }, by: 'Krish', at: 'T' })
    expect(nextStyle(before, { reject: { layer: 'treatment', id: 'face-with-proof' } }, 'T').rejected.treatment).toEqual(['face-with-proof'])
  })
})

/** content_ideas with one row: reads and guarded writes, and another writer that can land between a read and a write. */
function fakeDb(row: Body, landBetween = 0) {
  const state = { row: JSON.parse(JSON.stringify(row)) as Body, writes: 0, conflicts: 0 }
  const db = {
    from: (_table: string) => {
      const filters: Array<[string, unknown]> = []
      let update: Body | null = null
      const match = () => filters.every(([k, v]) => state.row[k] === v)
      const q: any = {
        select: () => q,
        eq: (k: string, v: unknown) => { filters.push([k, v]); return q },
        update: (u: Body) => { update = u; return q },
        single: async () => (match() ? { data: JSON.parse(JSON.stringify(state.row)), error: null } : { data: null, error: { message: 'none' } }),
        maybeSingle: async () => ({ data: match() ? JSON.parse(JSON.stringify(state.row)) : null, error: null }),
        then: (resolve: (v: unknown) => unknown, reject: (e: unknown) => unknown) => {
          if (update && landBetween > 0) {
            landBetween--
            state.conflicts++
            state.row = { ...state.row, updated_at: `2026-11-16T09:00:0${state.conflicts}Z`, meta: { ...state.row.meta, making: { scripts: 'done' } } }
          }
          const ok = Boolean(update) && match()
          if (ok) { state.row = { ...state.row, ...update }; state.writes++ }
          return Promise.resolve({ data: ok ? [{ id: state.row.id }] : [], error: null }).then(resolve, reject)
        },
      }
      return q
    },
  }
  return { db, state }
}
const ROW = { id: PIECE, idea: 'A piece', scheduled_for: '2026-11-16', lane_slot: 'follow_the_money', updated_at: '2026-11-16T08:00:00Z',
  meta: { look: { production: 'face-with-proof', experiment: null, inspiration: [], at: '2026-11-15T10:00:00Z' } } }

describe('his experiment tick (contract 1.27.0)', () => {
  // Krish, 2026-11-18: "add a checkbox on every future piece that I'm planning, as I do the motion picking and caption
  // picking, etc., that can activate this skill alongside what I pick ... Make it available as a feature in all."
  const pick = (body: Body) => { try { return stylePick(body, null) } catch (e) { return e instanceof StyleError ? [e.status, e.message] : e } }

  it('offers the directed shoot, a skill that exists', () => {
    expect(EXPERIMENTS.map(e => e.id)).toEqual(['directed-shoot'])
    for (const e of EXPERIMENTS) expect(readFileSync(`.agents/skills/${e.id}/SKILL.md`, 'utf8')).toContain(`name: ${e.id}`)
  })

  const IDEA = 'Turn me into Sam Altman for one line, then back, while I explain who owns the model.'
  it('takes the tick with his idea in his words, unticks, and refuses a tick with no idea, an unknown or a second one (1.28.0)', () => {
    expect(pick({ piece_id: PIECE, experiment: ['directed-shoot'], experiment_idea: IDEA })).toEqual({ experiment: 'directed-shoot', experiment_idea: IDEA })
    expect(pick({ piece_id: PIECE, experiment: 'directed-shoot', experiment_idea: `  ${IDEA}  ` })).toEqual({ experiment: 'directed-shoot', experiment_idea: IDEA })
    expect(pick({ piece_id: PIECE, experiment: ['directed-shoot'] })).toEqual([400, 'experiment_idea_required'])
    expect(pick({ piece_id: PIECE, experiment: ['directed-shoot'], experiment_idea: '   ' })).toEqual([400, 'experiment_idea_required'])
    expect(pick({ piece_id: PIECE, experiment: ['directed-shoot'], experiment_idea: 'x'.repeat(6001) })).toEqual([400, 'experiment_idea_too_long'])
    expect(pick({ piece_id: PIECE, experiment: [] })).toEqual({ experiment: null, experiment_idea: null })
    expect(pick({ piece_id: PIECE, experiment: ['moon-landing'], experiment_idea: IDEA })).toEqual([400, 'unknown_experiment'])
    expect(pick({ piece_id: PIECE, experiment: ['directed-shoot', 'directed-shoot'], experiment_idea: IDEA })).toEqual([400, 'unknown_experiment'])
  })

  it('keeps the tick and his idea through his other picks; only his tick changes them', () => {
    const on = nextStyle({}, { experiment: 'directed-shoot', experiment_idea: IDEA }, 'T')
    expect([on.experiment, on.experiment_idea]).toEqual(['directed-shoot', IDEA])
    expect(nextStyle({ style: on }, { motion: 'swiss' }, 'U').experiment_idea).toBe(IDEA)
    expect(nextStyle({ style: on }, { captions: 'pop' }, 'U').experiment).toBe('directed-shoot')
    const off = nextStyle({ style: on }, { experiment: null, experiment_idea: null }, 'U')
    expect([off.experiment, off.experiment_idea]).toEqual([null, null])
  })

  it('shows on the piece with his idea, and an unknown id on the record reads as none', () => {
    const s = dayStyle(inputs({ meta: { style: { experiment: 'directed-shoot', experiment_idea: IDEA } } }))
    expect([s.experiment, s.experiment_idea]).toEqual(['directed-shoot', IDEA])
    expect(dayStyle(inputs({ meta: { style: { experiment: 'moon-landing', experiment_idea: IDEA } } })).experiment_idea).toBeNull()
    expect(dayStyle(inputs()).experiment).toBeNull()
  })
})

describe('the write', () => {
  it('writes meta.style beside meta.look, and keeps a write that lands in between', async () => {
    const { db, state } = fakeDb(ROW, 1)
    const saved = await saveStyle(db as never, PIECE, { motion: 'ladder' }, new Date('2026-11-16T09:30:00Z'))
    expect(saved).toEqual({ motion: 'ladder', captions: null, experiment: null, experiment_idea: null, rejected: { motion: [], captions: [], treatment: [] }, by: 'Krish', at: '2026-11-16T09:30:00.000Z' })
    expect(state.conflicts).toBe(1)
    expect(state.writes).toBe(1)
    expect(state.row.meta.style).toEqual(saved)
    expect(state.row.meta.look.production).toBe('face-with-proof')
    expect(state.row.meta.making).toEqual({ scripts: 'done' })
  })

  it('says the piece is busy when the writes in between never stop', async () => {
    const { db } = fakeDb(ROW, 99)
    await expect(saveStyle(db as never, PIECE, { captions: 'pop' })).rejects.toMatchObject({ status: 409, message: 'piece_busy' })
  })
})

describe('POST /api/board/<Monday>/style', () => {
  const previous = { ...process.env }
  afterEach(() => {
    for (const key of ['ACCESS_CODE', 'ENGINE_OPERATOR_TOKEN']) { if (previous[key] === undefined) delete process.env[key]; else process.env[key] = previous[key] }
    vi.unstubAllGlobals()
  })
  async function press(body: Body, opts: { row?: Body; operator?: boolean; bank?: Body | null } = {}) {
    process.env.ACCESS_CODE = 'synthetic-board-test'
    process.env.ENGINE_OPERATOR_TOKEN = 'synthetic-operator'
    const bank = opts.bank === undefined ? { bank: BANK.map(x => ({ ...x, layer: 'motion' })) } : opts.bank
    vi.stubGlobal('fetch', vi.fn(async () => ({ ok: bank !== null, json: async () => bank })))
    const { db, state } = fakeDb(opts.row || ROW)
    const handler = createBoardHandler(async () => db as never)
    const cookie = `cc_access=${createHash('sha256').update(process.env.ACCESS_CODE).digest('hex')}`
    const headers = opts.operator ? { authorization: 'Bearer synthetic-operator' } : { cookie, origin: 'https://controlcenter.krishraja.com' }
    let status = 0; let out: Body = {}
    const res = { setHeader() {}, status(code: number) { status = code; return this }, json(v: Body) { out = v } } as unknown as VercelResponse
    await handler({ method: 'POST', headers, query: { week: '2026-11-16', op: 'style' }, body: { piece_id: PIECE, ...body } } as unknown as VercelRequest, res)
    return { status, out, state }
  }

  it('records his pick on the piece and answers with the style', async () => {
    const { status, out, state } = await press({ motion: 'ladder' })
    expect(status).toBe(200)
    expect(out).toMatchObject({ ok: true, style: { motion: 'ladder', captions: null, by: 'Krish' } })
    expect(state.row.meta.style.motion).toBe('ladder')
    expect(state.row.meta.look.production).toBe('face-with-proof')
  })

  it('records a Not this on a caption style with no read of the bank', async () => {
    const { status, state } = await press({ reject: { layer: 'captions', id: 'karaoke' } }, { bank: null })
    expect(status).toBe(200)
    expect(state.row.meta.style.rejected).toEqual({ motion: [], captions: ['karaoke'], treatment: [] })
  })

  it('takes a pick on an off-day video post\'s record linked to this week, never scheduled (Krish, 2026-11-17)', async () => {
    // "at no point does a voiceover short give me the same controls as a mon/wed/fri piece in terms of the motion, captions"
    const linked = { ...ROW, scheduled_for: null, lane_slot: null, meta: { offday_link: { week: '2026-11-16', day: 'tue', item: 'off-tue-habits' } } }
    const { status, state } = await press({ motion: 'ladder', item: 'off-tue-habits' }, { row: linked })
    expect(status).toBe(200)
    expect(state.row.meta.style.motion).toBe('ladder')
    expect(state.row.meta.offday_link).toEqual({ week: '2026-11-16', day: 'tue', item: 'off-tue-habits' })
    // Linked to another week is not this week's.
    const other = { ...linked, meta: { offday_link: { week: '2026-11-23', day: 'tue', item: 'off-tue-habits' } } }
    expect((await press({ motion: 'ladder' }, { row: other })).status).toBe(404)
  })

  it('is his press only, on a piece of this week, with a style the engine knows', async () => {
    expect((await press({ motion: 'ladder' }, { operator: true })).out).toMatchObject({ error: 'his_press' })
    expect(await press({ motion: 'ladder' }, { row: { ...ROW, scheduled_for: '2026-11-25' } })).toMatchObject({ status: 404, out: { error: 'piece_not_in_week' } })
    expect(await press({ captions: 'nope' })).toMatchObject({ status: 400, out: { error: 'unknown_caption' } })
    expect(await press({ motion: 'nope' })).toMatchObject({ status: 400, out: { error: 'unknown_motion' } })
    // The bank read from main says which styles ve cannot draw yet: a pick of one is refused and nothing is written.
    const undrawn = await press({ motion: 'undrawn' })
    expect(undrawn).toMatchObject({ status: 409, out: { error: 'not_drawable_yet' } })
    expect(undrawn.state.writes).toBe(0)
    expect(await press({ motion: 'ladder' }, { bank: null })).toMatchObject({ status: 503, out: { error: 'styles_unavailable' } })
    const none = await press({})
    expect(none).toMatchObject({ status: 400, out: { error: 'nothing_to_record' } })
    expect(none.state.writes).toBe(0)
  })
})

it('refuses retired styles supplied directly and hides rejected bank rows', () => {
  expect(() => stylePick({ motion: 'toy-3d' }, new Set(['toy-3d']))).toThrow('unknown_motion')
  expect(() => stylePick({ captions: 'pop' }, null)).toThrow('unknown_caption')
  expect(motionBank({ bank: [{ id: 'experimental', layer: 'motion', krish_verdict: 'not for us' }] })).toEqual([])
})

describe('the video template on a piece (contract 1.36.0)', () => {
  it('lists every template he rated or approved, recommends the one ve match picked with its reason, and his press wins', () => {
    const none = dayStyle(inputs()).recipe!
    expect(none.options.length).toBeGreaterThan(1)
    expect(none.options.map(o => o.id)).toContain('just-him-clean')
    expect(none.options.every(o => !o.recommended)).toBe(true)
    expect(none.picked).toBeNull()
    const spec = { style: { recipe: 'dark-keynote', recipe_reason: 've match: fits hero_fri from take on short, the takes framed wide' } }
    const matched = dayStyle(inputs({ spec })).recipe!
    const top = matched.options.find(o => o.recommended)!
    expect(top.id).toBe('dark-keynote')
    expect(top.why).toBe('fits hero_fri from take on short, the takes framed wide')
    expect([matched.picked, matched.picked_by]).toEqual(['dark-keynote', 'spec'])
    expect(top.presses.yes.body).toEqual({ piece_id: PIECE, recipe: 'dark-keynote' })
    const his = dayStyle(inputs({ spec, meta: { style: { recipe: 'just-him-clean', at: '2026-12-01T18:00:00Z' } } })).recipe!
    expect([his.picked, his.picked_by]).toEqual(['just-him-clean', 'Krish'])
  })

  it('takes a rated template, refuses any other, and keeps it through his other presses', () => {
    expect(stylePick({ recipe: 'just-him-clean' }, null)).toEqual({ recipe: 'just-him-clean' })
    for (const bad of ['canvas-echo', 'ai-music-slam', 'nope', 3]) {
      expect(() => stylePick({ recipe: bad }, null)).toThrow(StyleError)
    }
    // A template ve cannot draw yet (its motion waits on a device) is shown not ready and refused, as a motion style is.
    expect(dayStyle(inputs()).recipe!.options.find(o => o.id === 'ladder')!.ready).toBe(false)
    expect(() => stylePick({ recipe: 'ladder' }, null)).toThrow(/not_drawable_yet/)
    const saved = nextStyle({}, { recipe: 'just-him-clean' }, '2026-12-01T18:00:00Z')
    expect(saved.recipe).toBe('just-him-clean')
    const after = nextStyle({ style: saved }, { captions: CAPTIONS[0]!.id }, '2026-12-01T18:05:00Z')
    expect(after.recipe).toBe('just-him-clean')
  })
})
