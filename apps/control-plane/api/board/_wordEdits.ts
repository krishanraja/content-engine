// Edit by words on the card (view contract 1.43.0; Krish, 2026-12-31: "add the Edit by words button to Control Centre").
//
// When the take-placing job puts a recording on its piece it files two more things beside it (scripts/quick-edit/
// word_editor.py file): the recording's word clock (role word_clock) and the editor page made from it (role word_editor).
// Control Centre opens that page from the card. What he saves there comes back to the piece as his edit (role word_edit),
// and the one post-production prompt then tells the session to make exactly that cut.
//
// The three share a key, <kind>:<cut>:<first 16 of the clock's sha256>, so an edit counts only for the transcript it was
// made on: a new recording gets a new editor, and an edit of the old one is never applied to it. Only an edit his own
// login saved counts; a session never strikes a word for him.

type Body = Record<string, unknown>
const isObj = (v: unknown): v is Body => Boolean(v) && typeof v === 'object' && !Array.isArray(v)

const KEY = /^(word-clock|word-editor|word-edit):(long|short|feature):([a-f0-9]{16})$/
const ORDER = ['long', 'short', 'feature']
const LABEL: Readonly<Record<string, string>> = { long: 'Long video', short: 'Short video', feature: '15-minute video' }

export interface WordEditTake {
  cut: string; label: string
  /** The editor page's material id: read at /api/content-ideas/store?op=read&id=<id> (its content is the page). */
  editor: string
  /** The material key his saved edit is filed under. */
  save_key: string
  /** His newest saved edit of this recording, or null. */
  saved: { id: string; at: string | null } | null
}

/** An edit is his only when his own sign-in saved it on the board (source 'board'): a session can write any name.
 * Each piece's recordings that can be edited by their words, by piece id. The newest recording of each cut only. */
export function wordEditsOf(overlay: { materials?: unknown[] } | null | undefined): Record<string, WordEditTake[]> {
  const rows = (overlay?.materials ?? []).filter(isObj).filter(m => m.storage === 'text' && !m.archived_at).flatMap(m => {
    const k = typeof m.key === 'string' ? KEY.exec(m.key) : null
    return k && typeof m.scope === 'string' ? [{ m, scope: m.scope.toLowerCase(), kind: k[1], cut: k[2], clock: k[3], at: typeof m.at === 'string' ? m.at : '' }] : []
  }).sort((a, b) => b.at.localeCompare(a.at))
  const out: Record<string, WordEditTake[]> = {}
  for (const e of rows.filter(r => r.kind === 'word-editor')) {
    const list = (out[e.scope] ??= [])
    if (list.some(t => t.cut === e.cut)) continue
    const mine = rows.find(r => r.kind === 'word-edit' && r.scope === e.scope && r.cut === e.cut && r.clock === e.clock && r.m.added_by === 'Krish' && r.m.source === 'board')
    list.push({ cut: e.cut, label: LABEL[e.cut], editor: String(e.m.id), save_key: `word-edit:${e.cut}:${e.clock}`,
      saved: mine ? { id: String(mine.m.id), at: mine.at || null } : null })
  }
  for (const list of Object.values(out)) list.sort((a, b) => ORDER.indexOf(a.cut) - ORDER.indexOf(b.cut))
  return out
}

/** The post-production prompt's part: the edits he saved, and how to make exactly them. Null when he saved none. */
export function wordEditsBrief(pieceId: string, takes: WordEditTake[] | undefined): string | null {
  const saved = (takes ?? []).filter(t => t.saved)
  if (!saved.length) return null
  return 'His edits by words. Krish struck these words out of his own recordings on the board, and they are final: make exactly '
    + 'these cuts, before the edit pass, and never bring a struck word back or strike another for him.\n'
    + saved.map(t => `- ${t.label}: python3 scripts/quick-edit/word_editor.py fetch ${pieceId} --cut ${t.cut} --out .scratch/word-edit/${t.cut} (his edit ${t.saved!.id}${t.saved!.at ? `, saved ${t.saved!.at.slice(0, 16).replace('T', ' ')} UTC` : ''})\n`).join('')
    + 'fetch writes edit.json and clock.json. Then make a second word clock of the same recording and run word_editor.py apply --edit edit.json --clock-a clock.json '
    + '--clock-b SECOND.json --take TAKE --out TRIMMED.mov (.agents/skills/produce-video/references/edit-by-words-and-shorts.md). Tell him every run it '
    + 'names as still in. The trimmed file is the take from then on: transcribe it afresh before any caption or cue. Where the production '
    + 'plan\'s own edit numbers differ, his edit wins.\n\n'
}
