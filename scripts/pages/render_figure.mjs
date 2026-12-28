#!/usr/bin/env node
// Draw an article figure from its HTML: one PNG per page, at the page's own size, fonts loaded first.
//
// Krish, 2026-11-01: "this article has only one visual, when there are clearly more we have at hand - the article
// should feel more visual in general, not like a wall of text". Each figure is an HTML page in the piece's pack
// (pack/figure*.html, the house tokens and fonts, checked numbers only); this draws it the same way every time,
// so a cloud session and a home computer make the same picture. publish_manager.py places it from page-facts.json.
//
//   node scripts/pages/render_figure.mjs <figure.html> <out.png> [<more.html> <more.png> ...]
//
// The page sets its width on html/body; its height is its content's (figure.css flows), or a fixed one it sets. Exit 1 when a page draws anything outside its
// frame (a word clipped or overflowing), so a cut-off figure never reaches the article.
//
// Before it draws anything, every figure passes scripts/pages/figure_check.py (Krish, 2026-11-19: "these dont look visually
// good enough and they have the wrong brand mark. Are these to go inside, in line, in the Substack article? If so, we don't
// even need the brand mark."): no mark on an inline figure, one picture form named and no card of words, and nothing drawn
// that the article does not say (config/article-figures.json; config/failures.json article-figure-typed-mark-and-word-cards).
// A refused figure is never drawn.
import { createRequire } from 'node:module'
import { resolve } from 'node:path'
import { mkdirSync, rmSync, writeFileSync } from 'node:fs'
import { dirname } from 'node:path'
import { pathToFileURL, fileURLToPath } from 'node:url'
import { spawnSync } from 'node:child_process'

// News Bill: every shape on the page is one the look's sheet draws. Anything else that is painted could say a size nobody checked.
function drawnShapes() {
  const out = [], name = el => `<${el.tagName.toLowerCase()}${el.className && typeof el.className === 'string' ? ` class="${el.className}"` : ''}>`
  const paints = s => s.backgroundImage !== 'none' || !/^rgba\(\d+, \d+, \d+, 0\)$|^transparent$/.test(s.backgroundColor)
  const borders = s => ['Top', 'Right', 'Bottom', 'Left'].map(side => s[`border${side}Style`] === 'none' ? 0 : parseFloat(s[`border${side}Width`]))
  const page = document.querySelector('.wrap')
  if (!document.querySelector('link[href*="figure-news-bill"]')) out.push('it is set in the News Bill type and does not link scripts/pages/figure-news-bill.css, so its sheet cannot be checked')
  for (const el of document.querySelectorAll('body *')) {
    if (el.closest('[data-source-crop]') || ['STYLE', 'SCRIPT', 'LINK', 'META', 'TITLE'].includes(el.tagName)) continue
    if (['svg', 'canvas', 'video', 'iframe', 'object', 'embed', 'meter', 'progress', 'input'].includes(el.tagName.toLowerCase())) { out.push(`${name(el)} is a drawn shape that is not a bar with its number: set it as a bar, or as words`); continue }
    if (el.ownerSVGElement) continue
    const s = getComputedStyle(el), r = el.getBoundingClientRect()
    if (!r.width || !r.height) continue
    const words = el.textContent.trim(), own = borders(s), band = page && el.parentElement === page && (el.tagName === 'H1' || el.classList.contains('sub'))
    const bar = el.classList.contains('bar') || el.tagName === 'I' && el.parentElement.classList.contains('bar')
    if (s.boxShadow !== 'none' || s.outlineStyle !== 'none' || s.transform !== 'none' || s.clipPath !== 'none') out.push(`${name(el)} has a shadow, an outline, a transform or a clip of its own: the sheet draws none`)
    else if (bar || el.tagName === 'IMG') continue
    else if (Math.max(...own) > 6 || !words && (paints(s) || Math.max(...own) > 0)) out.push(`${name(el)} is a drawn shape that is not a bar with its number: set it as a bar (data-figure, data-whole, data-of), or as words`)
    else if (paints(s)) {
      const range = document.createRange(); range.selectNodeContents(el)
      if (band ? r.width < page.clientWidth - 2 : !(el.classList.contains('up') || el.classList.contains('pill')) || r.width > range.getBoundingClientRect().width + 60)
        out.push(`${name(el)} is a coloured block the sheet does not draw at this size: a block is as wide as its words, and a band as wide as the page`)
    }
    for (const which of ['::before', '::after']) {
      const p = getComputedStyle(el, which)
      if (p.content === 'none' || p.content === 'normal' || !paints(p) && !Math.max(...borders(p))) continue
      const known = which === '::before' && (el.matches('.line > div') || el.matches('ul.list > li')) && parseFloat(p.width) <= 40 && parseFloat(p.height) <= 40
      if (!known) out.push(`${name(el)}${which} draws a shape the sheet does not`)
    }
  }
  return [...new Set(out)].slice(0, 5)
}

// News Bill: a bar is read off the drawn picture, so no style rule can make it say another share than the one figure_check.py held it to.
async function drawnBars(shot) {
  const out = [], picture = new Image()
  picture.src = `data:image/png;base64,${shot}`
  await picture.decode()
  const canvas = Object.assign(document.createElement('canvas'), { width: picture.width, height: picture.height }), pen = canvas.getContext('2d', { willReadFrequently: true })
  pen.drawImage(picture, 0, 0)
  const scale = picture.width / document.body.getBoundingClientRect().width
  for (const bar of document.querySelectorAll('.bar')) {
    const r = bar.getBoundingClientRect(), want = parseFloat(bar.querySelector('i')?.getAttribute('style')?.match(/width:\s*([\d.]+)%/)?.[1])
    const whole = bar.closest('.card, .bars, .col, .wrap').getBoundingClientRect()
    if (r.height < 8 || r.width < whole.width / 3) { out.push(`the bar for ${bar.dataset.figure} is not drawn at its own size`); continue }
    for (const at of [.25, .5, .75]) {
      const width = Math.round(r.width * scale), row = pen.getImageData(Math.round(r.left * scale), Math.round((r.top + r.height * at) * scale), width, 1).data
      let solid = 0, last = 0
      for (let x = 0; x < width; x++) if (row[4 * x] + row[4 * x + 1] + row[4 * x + 2] < 150) { solid++; last = x + 1 }
      const [share, reach] = [100 * solid / width, 100 * last / width]
      if (!(Math.abs(share - want) <= .6 && Math.abs(reach - want) <= .6)) { out.push(`the bar for ${bar.dataset.figure} is drawn solid over ${share.toFixed(1)}% of its length, and its number is ${want}%: take out the style that changes it`); break }
    }
  }
  return out
}

const args = process.argv.slice(2)
if (args.length < 2 || args.length % 2) {
  console.error('usage: render_figure.mjs <figure.html> <out.png> [...]')
  process.exit(2)
}
// The three checks first, on every figure, so a refused one is never drawn (and never reaches anyone).
const checker = resolve(dirname(fileURLToPath(import.meta.url)), 'figure_check.py')
let bad = 0
const pairs = []
for (let i = 0; i < args.length; i += 2) {
  const r = spawnSync(process.env.PYTHON || 'python3', [checker, args[i]], { encoding: 'utf-8' })
  if (r.status !== 0) { bad++; process.stderr.write(r.stderr || r.stdout || `render_figure: ${args[i]} could not be checked\n`); continue }
  pairs.push([args[i], args[i + 1]])
}
if (!pairs.length) process.exit(1)
// Playwright is installed globally on the cloud machines and per checkout at home: require finds either. Loaded only once
// a figure has passed its checks, so a refusal never needs a browser.
const { chromium } = createRequire(import.meta.url)('playwright')
const browser = await chromium.launch()
try {
  for (const [figure, png] of pairs) {
    const [src, out] = [resolve(figure), resolve(png)]
    const page = await browser.newPage({ deviceScaleFactor: 2 })  // sharp on high-density screens, as the pack figures were
    await page.goto(pathToFileURL(src).href)
    await page.evaluate(() => document.fonts.ready)
    // The News Bill's figures are measured by their words, so every face the page declares is there before anything is measured.
    await page.evaluate(async () => {
      if (document.querySelector('link[href*="figure-news-bill"]')) await Promise.all([...document.fonts].map(face => face.load()))
    })
    const size = await page.evaluate(() => {
      const b = document.body.getBoundingClientRect()
      return { w: Math.round(b.width), h: Math.round(b.height) }
    })
    await page.setViewportSize({ width: size.w, height: size.h })
    // Anything drawn past the frame, or a box whose words overflow it, is a clipped figure.
    const spill = await page.evaluate(({ w, h }) => {
      const out = []
      for (const el of document.querySelectorAll('body *')) {
        const r = el.getBoundingClientRect()
        if (!r.width || !r.height) continue
        if (r.right > w + 1 || r.bottom > h + 1 || r.left < -1 || r.top < -1) out.push(`${el.className || el.tagName}: outside the frame`)
        if (el.scrollWidth > el.clientWidth + 2 && getComputedStyle(el).overflow !== 'visible') out.push(`${el.className || el.tagName}: words overflow`)
      }
      // In the News Bill look a line that does not wrap keeps its box's width, so its words are measured, not its box.
      if (document.querySelector('link[href*="figure-news-bill"]')) {
        const walk = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT)
        for (let node = walk.nextNode(); node; node = walk.nextNode()) {
          if (!node.data.trim()) continue
          const range = document.createRange(); range.selectNodeContents(node)
          // The page's margin is on each block of the page, so the block that holds the words says where they stop.
          const block = node.parentElement.closest('.wrap > *'), edge = block ? block.getBoundingClientRect().right - parseFloat(getComputedStyle(block).paddingRight) : w
          for (const r of range.getClientRects()) {
            if (r.right > edge + 2 || r.left < -1 || r.bottom > h + 1) { out.push(`"${node.data.trim()}" runs ${Math.round(r.right - edge)} px past the page's margin: set it smaller or shorten it`); break }
          }
        }
      }
      // A card's words never run past the card's own edge (a fixed-height box with too much in it).
      for (const box of document.querySelectorAll('.card, .col, .rcpt, .step')) {
        const b = box.getBoundingClientRect()
        for (const el of box.querySelectorAll('*')) {
          const r = el.getBoundingClientRect()
          if (r.height && r.bottom > b.bottom + 1) { out.push(`${el.className || el.tagName}: runs past its ${box.className.split(' ')[0]}`); break }
        }
      }
      // A share card's mark (the palette's own image, figure_check.py) never touches the headline or any words.
      const mark = document.querySelector('img[src*="wordmark"], img[src*="masthead"]')
      if (mark) {
        const m = mark.getBoundingClientRect()
        for (const el of document.querySelectorAll('h1, .sub')) {
          const r = el.getBoundingClientRect()
          const range = document.createRange(); range.selectNodeContents(el)
          for (const line of range.getClientRects()) {
            if (line.right > m.left && line.left < m.right && line.bottom > m.top && line.top < m.bottom) { out.push(`${el.tagName}: runs into the wordmark`); break }
          }
        }
      }
      return out.slice(0, 5)
    }, size)
    mkdirSync(dirname(out), { recursive: true })
    const clip = { x: 0, y: 0, width: size.w, height: size.h }
    // A figure in the News Bill look is measured as it is drawn before a file of it exists.
    const bill = await page.evaluate(() => Boolean(document.querySelector('link[href*="figure-news-bill"]')) || getComputedStyle(document.body).fontFamily.includes('Epunda'))
    if (bill) {
      const shot = await page.screenshot({ clip })
      spill.push(...await page.evaluate(drawnShapes), ...await page.evaluate(drawnBars, shot.toString('base64')))
      if (spill.length) rmSync(out, { force: true })
      else writeFileSync(out, shot)
    } else await page.screenshot({ path: out, clip })
    await page.close()
    if (spill.length) { bad++; console.error(`render_figure: ${figure} ${bill ? 'is refused' : 'draws past its frame'}: ${spill.join('; ')}`) }
    else if (bill && (kept => { process.stdout.write(kept.stdout || ''); process.stderr.write(kept.stderr || ''); return kept.status !== 0 })(
      spawnSync(process.env.PYTHON || 'python3', [checker, figure, '--drawn', out], { encoding: 'utf-8' }))) {
      bad++; rmSync(out, { force: true }); console.error(`render_figure: ${figure}: its cards could not be kept, so it is not drawn`)
    }
    else console.log(`render_figure: ${figure} -> ${png} (${size.w}x${size.h})`)
  }
} finally {
  await browser.close()
}
process.exit(bad ? 1 : 0)
