// What a writer is given of a research document too long to give whole (docs/PUBLISH_BOARDS.md, "Research on an idea").
//
// Every writer grounds on the piece's materials inside a set number of characters (_content.ts materialsContext), and a
// research document runs to 50,000. Cut at its first 2,400 characters it gave a writer its title and its caveats and none
// of its numbers, so a long one now gives the four parts a script stands on, wherever they are in it: its short answer,
// its numbers, its whys and its sources, and says the rest is on file. A document with none of those headings is cut
// where it always was. Nothing here reads a store or changes a limit. Pure.

/** The parts a writer needs, in the words a research document heads them with. */
const KEY_PARTS: RegExp[] = [
  /^(the )?(short answer|bottom line|in short|summary)\b/i,
  /^(the )?(key )?(numbers|figures)\b/i,
  /^((the )?(five|5) )?(the )?whys\b|^(the )?why[- ]ladder\b/i,
  /^(the )?(sources|references|citations)\b/i,
]
const HEADING = /^#{2,4}[ \t]+(.+?)[ \t#]*$/
/** A machine's record inside a document (its last fenced block): data for a script, never words for a writer. */
const RECORD = /^```[^\n]*research-record[^\n]*\n[\s\S]*?^```[ \t]*$/gm

interface Part { heading: string; body: string; key: number }

/** The document as a reader reads it: without the machine's record at its end. */
const readable = (text: string): string => text.replace(/\r\n/g, '\n').replace(RECORD, '').trimEnd()

/** The key parts of a document in its own order, the first of each kind; a part runs to the next heading of its level or
 *  above, so its own sub-headings stay in it. */
function keyParts(text: string): Part[] {
  const lines = readable(text).split('\n'), out: Part[] = []
  let fenced = false
  for (let i = 0; i < lines.length; i++) {
    if (/^\s*```/.test(lines[i])) fenced = !fenced
    const h = fenced ? null : HEADING.exec(lines[i])
    if (!h) continue
    const key = KEY_PARTS.findIndex(re => re.test(h[1].replace(/[*_`]/g, '').trim()))
    if (key < 0 || out.some(p => p.key === key)) continue
    const level = lines[i].match(/^#+/)![0].length
    let end = i + 1, inside = false
    for (; end < lines.length; end++) {
      if (/^\s*```/.test(lines[end])) inside = !inside
      if (!inside && /^#{1,6}[ \t]/.test(lines[end]) && lines[end].match(/^#+/)![0].length <= level) break
    }
    const body = lines.slice(i + 1, end).join('\n').trim()
    if (body) out.push({ heading: lines[i].trim(), body, key })
  }
  return out
}

/** `room` shared out over the sizes asked for: a small one whole, the rest an equal part each. The parts never add up to
 *  more than `room`. */
export function shareOut(sizes: number[], room: number): number[] {
  const out = sizes.map(() => 0)
  let left = Math.max(0, Math.floor(room)), open = sizes.map((_, i) => i).filter(i => sizes[i] > 0)
  while (left > 0 && open.length) {
    const each = Math.floor(left / open.length)
    if (!each) break
    const done = open.filter(i => sizes[i] - out[i] <= each)
    for (const i of done.length ? done : open) { const add = done.length ? sizes[i] - out[i] : each; out[i] += add; left -= add }
    if (!done.length) break
    open = open.filter(i => !done.includes(i))
  }
  return out
}

/** Text cut to `max` at the end of a line when one is near, so a table row or a source is never left half said. */
function cutAt(text: string, max: number): string {
  if (text.length <= max) return text
  const t = text.slice(0, Math.max(0, max)), nl = t.lastIndexOf('\n')
  return (nl > max * 0.5 ? t.slice(0, nl) : t.replace(/\s+\S*$/, '')).trimEnd()
}

const MORE = '(more of this part is on file)'
const rest = (chars: number): string => `[Its short answer, numbers, whys and sources only. The whole document, ${chars.toLocaleString('en-GB')} characters, is on file on the piece.]`
const cutNote = (chars: number): string => `[Cut here. The whole document, ${chars.toLocaleString('en-GB')} characters, is on file on the piece.]`

/** Whether a document has parts to give a writer in place of its first characters. */
export const hasKeyParts = (text: string): boolean => keyParts(text).length > 0

/** The room its key parts would take, whole. */
export function keyPartsSize(text: string): number {
  const parts = keyParts(text)
  return parts.length ? parts.reduce((n, p) => n + p.heading.length + p.body.length + 3, 0) + rest(text.length).length : text.length
}

/** A document in at most `max` characters: whole when it fits, else its short answer, numbers, whys and sources, each
 *  whole when there is room and cut at a line when there is not, with a line saying the rest is on file. */
export function researchExtract(text: string, max: number): string {
  if (text.length <= max) return text
  const parts = keyParts(text), note = parts.length ? rest(text.length) : cutNote(text.length)
  if (!parts.length) return max <= note.length + 80 ? text.slice(0, max) : `${cutAt(text, max - note.length - 1)}\n${note}`
  const fixed = parts.reduce((n, p) => n + p.heading.length + 3, 0) + note.length
  // Too small a room for all four: the short answer (or the first part it has), as far as it goes.
  if (max - fixed < 200) { const p = parts.find(x => x.key === 0) ?? parts[0]; return cutAt(p.body, max) }
  const sizes = shareOut(parts.map(p => p.body.length), max - fixed)
  return `${parts.map((p, i) => {
    const body = sizes[i] >= p.body.length ? p.body : `${cutAt(p.body, sizes[i] - MORE.length - 1)}\n${MORE}`
    return `${p.heading}\n${body}\n`
  }).join('\n')}\n${note}`.slice(0, max)
}
