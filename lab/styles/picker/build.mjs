/** One self-contained, private style selector. Optional reference packs supply pictures and text only. */
import { build } from 'esbuild'
import { createHash } from 'node:crypto'
import { readFileSync, existsSync, mkdirSync, writeFileSync, mkdtempSync, rmSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import { tmpdir } from 'node:os'
import { dirname, join, resolve } from 'node:path'
import { execFileSync } from 'node:child_process'
import { parseArgs } from 'node:util'

const { values } = parseArgs({options: { out: {type: 'string'}, references: {type: 'string'} }})
const base = dirname(fileURLToPath(import.meta.url))
const root = resolve(base, '../../..')
const source = f => readFileSync(join(root, f))
const catalog = JSON.parse(source('config/ve/reference-catalog.json'))
const out = resolve(values.out || '.ve-work/style-picker.html')
if (!out.endsWith('.html')) throw Error('Choose an .html file for the picker')
const embed = (type, data) => 'data:' + type + ';base64,' + data.toString('base64')
const art = { logo: embed('image/svg+xml', source('assets/brand/makeyourmindup/v5/oneline-ink.svg')) }
if (values.references) {
  // The original archive names and their shorter local aliases are both accepted.
  function input(name, alias) {
    const original = join(values.references, name)
    const path = existsSync(original) ? original : join(values.references, alias)
    if (createHash('sha256').update(readFileSync(path)).digest('hex') !== catalog.sources[alias])
      throw Error('This is a different version of ' + name + '. Check its numbering before using the reference pictures.')
    return path
  }
  const captions = input('dynamic-captions.zip', 'captions.zip')
  const looks = input('ad-editor-looks-pack-v2.0.zip', 'looks.zip')
  const read = (zip, name) => execFileSync(process.env.PYTHON || (process.platform === 'win32'?'python':'python3'),
    ['-c', 'import sys,zipfile;sys.stdout.buffer.write(zipfile.ZipFile(sys.argv[1]).read(sys.argv[2]))',zip,name],{maxBuffer:6*1024*1024})
  const jpeg = (zip, name) => embed('image/jpeg',read(zip,name))
  art.sheet = jpeg(captions,'dynamic-captions/styles.jpg')
  art.guide = jpeg(captions,'dynamic-captions/film-it-like-this.jpg')
  for (const look of catalog.looks) art[look.id] = jpeg(looks,'ad-editor-looks-pack/looks/'+look.id+'/board.jpg')
  const pdf = input('50-Motion-Design-Prompts.pdf','prompts.pdf')
  // A short-lived cache for the original page designs, indexed by the verified edition.
  const temp = mkdtempSync(join(tmpdir(),'mymu-style-pages-'))
  try {
    execFileSync('pdftoppm',['-f','5','-l','63','-scale-to','560','-jpeg','-jpegopt','quality=84',pdf,join(temp,'page')])
    art.pages = catalog.prompts.map(row => embed('image/jpeg',readFileSync(join(temp,'page-'+String(row.page).padStart(2,'0')+'.jpg'))))
  } catch (error) {
    if (error.code !== 'ENOENT' || error.syscall !== 'spawnSync pdftoppm') throw error
    console.warn('Poppler is unavailable. Including all 50 motion prompts as text only.')
  } finally { rmSync(temp,{recursive:true,force:true}) }
  const text = readFileSync(input('50-Motion-Design-Prompts.txt','prompts.txt'),'utf8')
  art.prompts = [...text.matchAll(/^\d+\. .+\r?\n(.+)$/gm)].map(match=>match[1])
  if (art.prompts.length !== 50) throw Error('Expected 50 numbered prompts')
}
const font = (name,path,weight) => '@font-face{font-family:"MYMU '+name+'";src:url("'+embed('font/woff2',source(path))+'");font-weight:'+weight+'}'
const css = font('Anton','node_modules/@fontsource/anton/files/anton-latin-400-normal.woff2','400') +
  font('Epunda Slab','assets/fonts/makeyourmindup/EpundaSlab-latin.woff2','100 900') +
  readFileSync(join(base,'style.css'),'utf8')
const {outputFiles} = await build({entryPoints:[join(base,'picker.jsx')], platform:'browser',jsx:'automatic',target:'es2022',
  bundle:true,write:false,minify:true,define:{'process.env.NODE_ENV':'"production"'}})
const include = s => s.replace(/<\/script/gi, '<\\/script')
const fontLicences = ['Anton', 'Epunda-Slab'].map(name =>
  source('assets/fonts/makeyourmindup/OFL-'+name+'.txt').toString()).join('\n').replaceAll('--','- -')
const html = `<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; img-src data: blob:; font-src data:; media-src blob:; base-uri 'none'">
<title>Video styles · Make Your Mind Up</title><style>${css}</style></head>
<body><!-- ${fontLicences} --><div id="root"></div><script>window.art=${include(JSON.stringify(art))}</script>
<script>${include(outputFiles[0].text)}</script></body></html>`
mkdirSync(dirname(out),{recursive:true})
writeFileSync(out, html, {mode:0o600})
console.log('Private style picker written to ' + out)
