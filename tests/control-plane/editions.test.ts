import assert from 'node:assert/strict'
import { existsSync, readdirSync, readFileSync } from 'node:fs'
import { join } from 'node:path'
import { describe, test } from 'vitest'
import { bodyHash } from '../../apps/control-plane/api/_factGate.js'

// A web edition may add pictures, labels and sources, never a fact the gate
// did not check (editions/README.md).
const ROOT = 'editions'
const dirs = readdirSync(ROOT).filter(d => existsSync(join(ROOT, d, 'edition.json')))

// The archive's stored hashes were taken while the fact gate read the number after "How sure we are:" as a
// placeholder. That reading went on 2026-11-24 with every prediction (Ruling, Krish, 2026-11-24), and the editions
// stay as archive, so their hashes are read the way they were taken.
const asHashedThen = (body: string): string => body.replace(/^([ 	]*How sure we are:)[ 	]*\d{1,3}%\.?[ 	]*$/gim, '$1 [Krish to set]')

function pageText(html: string): string {
  // A link or a label inside a sentence is part of it, so its tags go without
  // a gap ("Perplexity</a>," reads "Perplexity,"); any other tag is a break.
  const t = html.replace(/<script[\s\S]*?<\/script>/g, '').replace(/<style[\s\S]*?<\/style>/g, '')
    .replace(/<\/?(?:a|span|strong|em|b|i|cite|mark|code|sup|sub)\b[^>]*>/g, '').replace(/<[^>]+>/g, ' ')
  return t.replace(/&amp;/g, '&').replace(/&quot;/g, '"').replace(/&#39;/g, "'").replace(/\s+/g, ' ')
}

describe('every web edition retains the text that passed the fact gate', () => {
  test('there is at least one edition', () => assert.ok(dirs.length >= 1))
  for (const d of dirs) {
    test(`${d}: body.md is the version that passed`, () => {
      const ed = JSON.parse(readFileSync(join(ROOT, d, 'edition.json'), 'utf8'))
      // Windows checks text out with CRLF; the engine hashed the text with LF.
      const body = readFileSync(join(ROOT, d, 'body.md'), 'utf8').replace(/\r\n/g, '\n')
      assert.equal(ed.fact_check?.passed, true)
      assert.equal(bodyHash(asHashedThen(body.trim())), ed.fact_check.body_hash)
    })
    test(`${d}: every sentence of body.md is on the page`, () => {
      const page = pageText(readFileSync(join(ROOT, d, 'index.html'), 'utf8'))
      const missing: string[] = []
      for (const para of readFileSync(join(ROOT, d, 'body.md'), 'utf8').replace(/\r\n/g, '\n').split(/\n{2,}/)) {
        // Headings are not sentences; a list's or a quote's marker is not a word.
        const text = para.replace(/^#+ .*$/gm, '').replace(/^\s*(?:[-*+]|\d+[.)]|>)\s+/gm, '').replace(/\*\*/g, '').trim()
        if (!text) continue
        for (const raw of text.split(/(?<=[.!?"])\s+(?=[A-Z"])/)) {
          const s = raw.replace(/\s+/g, ' ').trim()
          const labelled = s.match(/^(Winners|Losers|First sign|How sure we are): (.+)$/)
          const need = (labelled ? labelled[2].replace(/^\[|\]$/g, '') : s).replace(/\.$/, '')
          if (!page.toLowerCase().includes(need.toLowerCase())) missing.push(s)
        }
      }
      assert.deepEqual(missing, [])
    })
  }
})

describe('Who picks your AI? · archived preview', () => {
  const folder = join(ROOT, '2026-09-who-picks-your-ai')
  const html = readFileSync(join(folder, 'index.html'), 'utf8')
  const page = pageText(html)
  const ed = JSON.parse(readFileSync(join(folder, 'edition.json'), 'utf8'))

  test('the percentage approved after the historical hash is fixed in the text and on the page', () => {
    // At the time the fact check ran, this number was still a placeholder.
    assert.match(ed.status, /approved by Krish on 2026-09-28 at this text and 75%/)
    for (const text of [readFileSync(join(folder, 'body.md'), 'utf8'), page]) {
      assert.deepEqual(text.match(/How sure we are: \d+%/g), ['How sure we are: 75%'])
    }
  })

  test('the tally separates both checks from each single-source result', () => {
    const { claims, verified, verified_on_file, verified_web, set_aside } = ed.fact_check
    assert.equal(claims, verified + verified_on_file + verified_web)
    const tally = [claims, 'Facts checked', verified, 'Confirmed by both checks',
      verified_on_file, 'Confirmed by the source only', verified_web, 'Confirmed on the web only']
    assert.ok(page.includes(tally.join(' ')))
    assert.ok(page.includes(`${set_aside} sentences were set aside`))
  })

  test('the preview loads its fonts and mark from this checkout', () => {
    assert.match(html, /^<!doctype html>\s*<html lang="en-GB">/i)
    assert.ok(html.includes(`<title>${ed.title}</title>`))
    assert.match(html, /name="viewport" content="width=device-width, initial-scale=1"/)
    assert.doesNotMatch(html, /<(?:link|script)\b[^>]*(?:href|src)=/i)
    const assets = [...html.matchAll(/(?:<img\b[^>]*src=|url\()"([^"]+)"/g)]
      .map(m => m[1]).filter(ref => !ref.startsWith('data:'))
    assert.ok(assets.some(ref => ref.endsWith('.ttf')))
    assert.ok(assets.some(ref => ref.endsWith('/oneline.svg')))
    for (const ref of assets) {
      assert.match(ref, /^\.\.\/\.\.\/assets\//)
      assert.ok(existsSync(join(folder, ref)), ref)
    }
  })
})
