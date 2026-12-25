import voiceBank from '../../../../config/voice-bank.json' with { type: 'json' }
import musicLibrary from '../../../../config/music-library.json' with { type: 'json' }
import type { PressAction } from './_viewExtras.js'

// The sound of an off-day post, picked by Krish on the Content Board (view contract 1.20.0; docs/PUBLISH_BOARDS.md,
// "The voice and the track"). Krish, 2026-11-17: "for all voiceovers and carousels, I want there to either be an audio
// track over the carousel, or, if it's a voiceover, then I want Eleven Labs voices used to do the voiceovers. I always
// want to be given a few options in my control center. We should have some stock voices approved in Eleven Labs and,
// obviously, my own Krish remix voice too as an option on the control center Content Board. voiceovers would have light
// approved epidemic audio behind the voice."
//
// - A voiceover short offers Pick the voice (config/voice-bank.json: his Krish Remix voice first, then the stock voices,
//   a proposed one marked "proposed", a retired one never) and Pick the track (the bed under the voice).
// - A carousel (supporting, good news, explainer) offers Pick the track (the audio over it).
// - The tracks are the off-day rotation in config/music-library.json ("for": "off-day"), at the one bed shape
//   (config/music-bed.json): light under a voice by the approved levels, never chosen by a session.
// - Each option carries `audio`, a same-site path to hear it (never an outside link in the view): a track is its brand-kit
//   file through GET /api/board/sign-offs?file=<drive id>; a voice is ElevenLabs' own free preview clip through
//   GET /api/board/sign-offs?voice=<bank id>, a redirect to the bank's preview URL only. No sample spends a credit.
//
// His press is one board document, picks/audio-<voice|bed>-<item>, kind audio_pick, the bank or ledger id he chose: his
// press only (the board's save route takes his login), never written by a session. A voice he picks that is still
// proposed in the bank is his choice for this post; it becomes a generated voice only once the bank says approved (a
// session moves it there from his press, and `ve voice clone --voice` refuses anything else).

type Body = Record<string, unknown>
const isObj = (v: unknown): v is Body => Boolean(v) && typeof v === 'object' && !Array.isArray(v)

export type AudioLayer = 'voice' | 'bed'
/** His own take in place of an ElevenLabs voice (Krish, 2026-11-17: "I should be able to choose to record manually myself
 *  as well, and then the teleprompter workflow will activate, as opposed to the ElevenLabs workflow"). */
export const RECORD_MYSELF = 'record-myself'
export const AUDIO_ID = /^audio-(voice|bed)-([a-zA-Z0-9][a-zA-Z0-9_.:-]{0,139})$/
const PICK = /^[a-z0-9][a-z0-9_.-]{0,79}$/
const DRIVE_ID = /^[A-Za-z0-9_-]{20,80}$/
const PREVIEW_HOSTS = new Set(['storage.googleapis.com', 'api.us.elevenlabs.io', 'api.elevenlabs.io'])

export interface BankVoice { id: string; name: string; kind: 'krish' | 'stock'; default: boolean; wholeScript: boolean; voice_id: string; line: string; why: string; preview_url: string; status: string }
export interface Track { id: string; title: string; artist: string; status: string; drive_file_id: string | null; mood: string | null }

/** The voice a voiceover is made in when he has picked none: his default own voice once it has held on a whole script,
 *  else Record it myself (Ruling, Krish, 2026-11-17: "make Record it myself the default until a voice passes"). */
export function defaultVoice(bank: unknown = voiceBank): string {
  const mine = bankVoices(bank).find(v => v.kind === 'krish' && v.default)
  return mine && mine.wholeScript ? mine.id : RECORD_MYSELF
}

/** The voices the board offers: his own first, then the stock voices in bank order; a retired one never. */
export function bankVoices(bank: unknown = voiceBank): BankVoice[] {
  const list = isObj(bank) && Array.isArray(bank.voices) ? bank.voices.filter(isObj) : []
  const voices = list.filter(v => typeof v.id === 'string' && PICK.test(v.id) && (v.kind === 'krish' || v.kind === 'stock') && v.status !== 'retired')
    .map(v => ({ id: String(v.id), name: String(v.name || v.id), kind: v.kind as 'krish' | 'stock', default: v.default === true, wholeScript: isObj(v.whole_script) && v.whole_script.passed === true, voice_id: String(v.voice_id || ''),
      line: String(v.line || ''), why: String(v.why || ''), preview_url: String(v.preview_url || ''), status: String(v.status || 'proposed') }))
  // His default voice first (Krish v2 since 17 Nov 2026), then his other voices, then the stock voices.
  const mine = voices.filter(v => v.kind === 'krish').sort((a, b) => Number(b.default) - Number(a.default))
  return [...mine, ...voices.filter(v => v.kind === 'stock')]
}

/** The off-day rotation (config/music-library.json "for": "off-day"), in ledger order. */
/** Which tracks a post of this kind is offered (Ruling, Krish, 2026-11-17: "good news stuff should get funky house and
 *  uplifting tunes from epidemic, advice and tips carousels should get a more gym-type focus track. Video memes keep their
 *  original sound"): a good-news carousel the funky-house group, a supporting carousel or explainer the gym group, a
 *  voiceover the light off-day tracks under the voice. A meme is offered none (audioLayers). */
export type TrackGroup = 'off-day' | 'good_news' | 'tips'
export function trackGroup(kind: string): TrackGroup {
  if (kind === 'good_news') return 'good_news'
  if (kind === 'supporting' || kind === 'explainer') return 'tips'
  return 'off-day'
}

/** The tracks of one group (null: every off-day and carousel track, for serving their files and checking a press). */
export function offdayTracks(library: unknown = musicLibrary, group: TrackGroup | null = 'off-day'): Track[] {
  const list = isObj(library) && Array.isArray(library.tracks) ? library.tracks.filter(isObj) : []
  const inGroup = (t: Record<string, unknown>) => group === null ? t.for === 'off-day' || t.for === 'carousel'
    : group === 'off-day' ? t.for === 'off-day' : t.for === 'carousel' && t.carousel === group
  return list.filter(t => inGroup(t) && typeof t.id === 'string' && PICK.test(t.id) && t.status !== 'retired')
    .map(t => ({ id: String(t.id), title: String(t.title || t.id), artist: String(t.artist || ''), status: String(t.status || ''),
      drive_file_id: typeof t.drive_file_id === 'string' && DRIVE_ID.test(t.drive_file_id) ? t.drive_file_id : null,
      mood: typeof t.mood === 'string' ? t.mood : null }))
}

/** A voice's preview to hear, for GET /api/board/sign-offs?voice=<id>: the bank's ElevenLabs preview URL, or null. */
export function voicePreview(id: string, bank: unknown = voiceBank): string | null {
  const v = bankVoices(bank).find(x => x.id === id)
  if (!v) return null
  try {
    const u = new URL(v.preview_url)
    return u.protocol === 'https:' && PREVIEW_HOSTS.has(u.hostname) ? u.toString() : null
  } catch { return null }
}

/** Every Drive id a track sample is served from (GET /api/board/sign-offs?file=), beside the style samples. */
export function trackFiles(library: unknown = musicLibrary): Set<string> {
  return new Set(offdayTracks(library, null).map(t => t.drive_file_id).filter((x): x is string => Boolean(x)))
}

/** Which layers a post of this kind is offered: a voiceover short the voice and the bed; a carousel the track. */
export function audioLayers(kind: string): AudioLayer[] {
  if (kind === 'voiceover') return ['voice', 'bed']
  if (kind === 'supporting' || kind === 'good_news' || kind === 'explainer') return ['bed']
  return []
}

/** His pick on an item's layer, from the week's picks (his presses only). */
export function audioPick(picks: Array<{ doc_id: string; body: Body; updated_by?: string }>, layer: AudioLayer, item: string): string | null {
  const doc = picks.find(p => p.doc_id === `audio-${layer}-${item}` && p.updated_by === 'Krish')
  const pick = doc && isObj(doc.body) ? doc.body.pick : null
  return typeof pick === 'string' && PICK.test(pick) ? pick : null
}

const cut = (s: string, n: number) => (s.length > n ? `${s.slice(0, n - 1).trimEnd()}…` : s)

/** The presses that answer an off-day post's sound: one per layer, each with its options to hear, his pick marked. */
export function audioPresses(item: { key: string; kind: string }, picks: Array<{ doc_id: string; body: Body; updated_by?: string; revision?: number }>,
  bank: unknown = voiceBank, library: unknown = musicLibrary): PressAction[] {
  if (!AUDIO_ID.test(`audio-voice-${item.key}`)) return []
  return audioLayers(item.kind).flatMap(layer => {
    const picked = audioPick(picks, layer, item.key)
    const id = `audio-${layer}-${item.key}`
    const revision = picks.find(p => p.doc_id === id)?.revision ?? 0
    const options = layer === 'voice'
      ? [...bankVoices(bank).map(v => ({ value: v.id,
        label: `${v.name}${v.id === picked ? ' (picked)' : v.kind === 'krish' ? ' (your voice)' : v.status === 'proposed' ? ' (suggested)' : ''}`,
        // Whether it has held on a whole script, said first (the Tue 17 habits voiceover: Krish v2 drifted to an accent he does
        // not have on the full script).
        line: cut(`${v.wholeScript ? '' : 'It has not been tested on a whole script yet. '}${v.line} ${v.why}`, 240), audio: `/api/board/sign-offs?voice=${v.id}` } as { value: string; label: string; line: string; audio?: string })),
        { value: RECORD_MYSELF, label: `Record it myself${picked === RECORD_MYSELF ? ' (picked)' : ''}`,
          line: 'You record it yourself, instead of using a computer voice. The script goes to your Teleprompter once you approve its words, and the video is made from your recording.' }]
      : offdayTracks(library, trackGroup(item.kind)).map(t => ({ value: t.id, label: `${t.title}${t.artist ? `, ${t.artist}` : ''}${t.id === picked ? ' (picked)' : ''}`,
        line: layer === 'bed' && item.kind === 'voiceover' ? 'It starts loud, stays low under the voice, and gets louder again at the end.'
          : item.kind === 'good_news' ? 'It plays with the slides. Uplifting funky house music from Epidemic Sound, which we are licensed to use.'
          : 'It plays with the slides. Energetic gym music from Epidemic Sound, which we are licensed to use.',
        ...(t.drive_file_id ? { audio: `/api/board/sign-offs?file=${t.drive_file_id}` } : {}) }))
    if (!options.length) return []
    // His pick first, else the default (Record it myself until a voice holds on a whole script), then the rest in order.
    const lead = picked ?? (layer === 'voice' ? defaultVoice(bank) : null)
    if (layer === 'voice' && !picked) {
      const d = options.find(o => o.value === lead)
      if (d) d.label = `${d.label} (used unless you choose another)`
    }
    options.sort((a, b) => Number(b.value === lead) - Number(a.value === lead))
    const word = layer === 'voice' ? 'the voice' : item.kind === 'voiceover' ? 'the music under the voice' : 'the track'
    return [{ kind: 'press', label: `${picked ? 'Change' : 'Pick'} ${word}`, collection: 'picks', id, revision,
      body: { kind: 'audio_pick', layer, item: item.key },
      choose: { path: 'pick', ask: layer === 'voice' ? 'Which voice? Listen to each one first.' : 'Which track? Listen to each one first.', multi: false, required: true, options },
      stamp: ['at'], done: 'Chosen. Your choice is saved for this post.' } as PressAction]
  })
}

/** His press, checked: picks/audio-<layer>-<item>, the item and layer it names, and a voice in the bank or a track in
 *  the off-day rotation. */
export function audioBody(id: string, body: Body, bank: unknown = voiceBank, library: unknown = musicLibrary): boolean {
  const m = AUDIO_ID.exec(id)
  if (!m || body.kind !== 'audio_pick' || body.layer !== m[1] || body.item !== m[2] || 'send' in body) return false
  if (typeof body.pick !== 'string' || !PICK.test(body.pick)) return false
  if (!(typeof body.at === 'string' && Number.isFinite(Date.parse(body.at)))) return false
  const known = m[1] === 'voice' ? body.pick === RECORD_MYSELF || bankVoices(bank).some(v => v.id === body.pick) : offdayTracks(library, null).some(t => t.id === body.pick)
  return known && Object.keys(body).every(k => ['kind', 'layer', 'item', 'pick', 'at'].includes(k))
}

/** What the session making the post is told about his sound picks, appended to its Claude prompt: the voice route
 *  (ElevenLabs, or his own take through Teleprompter) and the track. Empty when he has picked nothing. */
/** The voice a post is made with: his pick on the board, else the default (Record it myself until a voice holds). */
export function voiceOf(picks: Array<{ doc_id: string; body: Body; updated_by?: string }>, item: string, bank: unknown = voiceBank): string {
  return audioPick(picks, 'voice', item) ?? defaultVoice(bank)
}

export function soundLine(item: { key: string; kind: string }, picks: Array<{ doc_id: string; body: Body; updated_by?: string }>, bank: unknown = voiceBank, library: unknown = musicLibrary): string {
  const layers = audioLayers(item.kind)
  const lines: string[] = []
  if (layers.includes('voice')) {
    const own = audioPick(picks, 'voice', item.key)
    const v = voiceOf(picks, item.key, bank)
    if (v === RECORD_MYSELF) {
      lines.push(`Voice: Krish records this one himself (${own ? 'his pick on the board, Record it myself' : 'the default until a voice holds on a whole script; he has not picked a voice'}). Do not generate a voice: once he approves the `
        + 'script\'s exact words, send them to his Teleprompter (scripts/post-pack/teleprompter_send.py), then make the cut from his take in the Video '
        + 'Engine Inbox on the ve route, as for any recording.')
    } else if (v) {
      const name = bankVoices(bank).find(x => x.id === v)?.name ?? v
      lines.push(`Voice: ${name}, ElevenLabs (${own ? 'his pick on the board' : 'the default, proven on a whole script'}): python scripts/ve.py voice clone <piece> --voice ${v}; never Teleprompter for this one.`)
    }
  }
  if (layers.includes('bed')) {
    const t = audioPick(picks, 'bed', item.key)
    const track = t ? offdayTracks(library, null).find(x => x.id === t) : null
    if (track) lines.push(`${item.kind === 'voiceover' ? 'Music under the voice' : 'Track over the carousel'}: ${track.title} (config/music-library.json ${track.id}), at the one bed shape.`)
  }
  return lines.length ? `\n\nThe sound Krish picked on the board:\n${lines.map(l => `- ${l}`).join('\n')}` : ''
}
