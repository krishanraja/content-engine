#!/usr/bin/env node
/** Render the renderer's own preview compositions (e.g. the why-ladder-v5 cards, V5<Card>Tall) so Krish can see a
 *  template that has no saved sample (Krish, 2026-12-01: "show me again why-ladder-v5").
 *
 *    node apps/renderer/scripts/ve-previews.mjs <out dir> <public dir> <composition id> [...]
 *
 *  <public dir> holds the files the previews' staticFile paths name (for the v5 cards, the fixture's Library captures,
 *  fixtures/ve/why-ladder-v5/spec.json assets; labelled stand-ins when those are not on the checkout). Each id renders
 *  to <out dir>/<id>.mp4 and prints ok or fail with the reason; nothing else is written. */
import path from 'node:path'
import { fileURLToPath } from 'node:url'
import { bundle } from '@remotion/bundler'
import { selectComposition, renderMedia } from '@remotion/renderer'

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../../..')
const [out, publicDir, ...ids] = process.argv.slice(2)
if (!out || !publicDir || !ids.length) {
  console.error('usage: ve-previews.mjs <out dir> <public dir> <composition id> [...]')
  process.exit(2)
}
const browserExecutable = process.env.REMOTION_BROWSER || '/opt/pw-browsers/chromium'
const serveUrl = await bundle({ entryPoint: path.join(root, 'apps/renderer/src/index.ts'), publicDir: path.resolve(publicDir) })
let failed = 0
for (const id of ids) {
  try {
    const composition = await selectComposition({ serveUrl, id, browserExecutable, chromiumOptions: { gl: 'swangle' } })
    await renderMedia({ serveUrl, composition, codec: 'h264', outputLocation: path.join(out, `${id}.mp4`), browserExecutable,
      chromiumOptions: { gl: 'swangle' } })
    console.log('ok', id)
  } catch (error) {
    failed += 1
    console.log('fail', id, String(error).split('\n')[0].slice(0, 200))
  }
}
process.exit(failed ? 1 : 0)
