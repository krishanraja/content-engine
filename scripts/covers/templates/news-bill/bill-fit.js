// The News Bill cover fit. Headlines are HTML text, one block per line, so every check that reads the page's words
// (the safe areas, the 160 px type measure, the carousel's headline match) sees them.
//
//   [data-bill]            an Anton bill. Each .ln line is scaled until its ink fills the box's width.
//     data-max             the tallest capital allowed, in px. A line that stops within 10% of the measure under it
//                          (data-snap: another share) goes over it by that much and lands on the measure: a near miss
//                          reads as a mistake. A line that stops short by 10% to 25% is set under 75% instead, so it
//                          is plainly a short line, with the companion beside it where there is one
//     data-one             how far over data-max a headline of one line may go to land on the measure
//     data-min             the smallest capital allowed; a headline that needs less is refused
//     data-gap             px between lines
//     data-room            the height it may take, in px, when its box grows with it (a bill or flush slab text);
//                          "fill" for flush text is all its parent has left; "column" for a bill is all its
//                          [data-column] ancestor has left once every other block has its height. A block with
//                          data-give (a photograph) keeps the px it names in data-like, or, where the words need the
//                          page, the fewer px in data-give, or, for a headline of four lines, those in data-spare. Tall
//                          lines come down first, so long lines keep the measure
//     data-least           the share of the measure every line must fill. A line that cannot takes data-beside: the id
//                          of a block (the company's mark, the figure's caption) set beside it in the same band. With
//                          none, the same words are broken over other lines, and refused if no break fills them. So
//                          are words too long for their own breaks, over up to four lines; the slab text under them
//                          steps down to give them the room
//     data-hold            no line over data-max: one that would land past it is held there and its letters opened a hair
//     data-even            every line should meet both edges: a break whose lines all fill the measure wins over one with
//                          a short line stepped in between two long ones
//     data-tall            prefer more, taller lines: the box has a page to fill
//     data-last            fit after the rest: its box is what they leave
//     data-wrap="n"        the box holds one .ln of running words; break it into at most n lines, each filling the
//                          measure where the words allow, cut where the sentence does
//   [data-fit]             slab text: start at this size and step down until it fits its box (data-min is the floor)
//     data-flush           set it as a justified column: the size (between data-min and data-fit) and the breaks at
//                          which every line, the last included, fills the measure with word spaces a reader does not
//                          notice. Words that cannot do that are set in balanced lines, centred (or as the
//                          attribute's own value says, "left"), never with one word on the last line.
//                          One rule of breaks serves every quote: a highlighted clause (.mk) that can stand on one
//                          line is never cut in two, and no line but the last is under 60% of the measure. Type
//                          steps down before either happens, and a quote that no size sets that way is refused
//     data-grow            the larger size it may take in a [data-column] whose bill left room
//     data-side            the id of the company's mark, set at the right of a quote whose longest line stops under 75%
//                          of the measure
//   [data-logos]           a band of company marks. Each is measured by its own ink and all cover the same area; they
//                          stand in one row or two, whichever sets them larger, across the whole measure
//   [data-foot]            the strip under a tall cover's words: it rises to them, and the photograph takes the room
//   [data-mark]            the brand mark on a strip: its left edge meets a word of the bill above, or follows the source
async function fitBill() {
  await Promise.all([...document.images].map(image => image.decode()));
  await Promise.all([...document.fonts].map(font => font.load()));
  await document.fonts.ready;
  // Where a line's ink is, read from pixels: the words are drawn once in the same face and the drawn pixels are
  // scanned. A font's reported box is a few px looser than its ink, which would leave a bill short of its measure.
  const SCAN = 400;
  const sheet = document.createElement('canvas');
  const pen = sheet.getContext('2d', {willReadFrequently: true});
  const face = `400 ${SCAN}px Anton`;
  const ink = words => {
    const text = words.toUpperCase();
    pen.font = face;
    const m = pen.measureText(text);
    const x0 = 40 + Math.ceil(Math.max(0, m.actualBoundingBoxLeft)), y0 = Math.ceil(SCAN * 1.4);
    sheet.width = Math.ceil(x0 + m.width + Math.max(0, m.actualBoundingBoxRight - m.width) + 80);
    sheet.height = Math.ceil(SCAN * 2);
    pen.font = face;
    pen.fillText(text, x0, y0);
    const {data, width, height} = pen.getImageData(0, 0, sheet.width, sheet.height);
    let left = width, right = -1, top = height, bottom = -1;
    for (let y = 0; y < height; y++) {
      for (let x = 0; x < width; x++) {
        if (data[(y * width + x) * 4 + 3] < 128) continue;
        if (x < left) left = x;
        if (x > right) right = x;
        if (y < top) top = y;
        if (y > bottom) bottom = y;
      }
    }
    if (right < 0) throw new Error('A headline line has no letters to draw');
    return {left: (x0 - left) / SCAN, width: (right + 1 - left) / SCAN, up: (y0 - top) / SCAN,
            down: (bottom + 1 - y0) / SCAN, ascent: m.fontBoundingBoxAscent / SCAN, descent: m.fontBoundingBoxDescent / SCAN};
  };
  const cap = ink('H').up;
  const regions = [];
  const bounds = (role, rect) => regions.push({role, left: rect.left, top: rect.top,
                                               right: rect.right, bottom: rect.bottom});
  // A line's ink width from the face's own metrics, for trying breaks; the line that is drawn is measured from pixels.
  const rough = new Map();
  const wide = words => {
    if (!rough.has(words)) {
      pen.font = face;
      const m = pen.measureText(words.toUpperCase());
      rough.set(words, (m.actualBoundingBoxLeft + m.actualBoundingBoxRight) / SCAN);
    }
    return rough.get(words);
  };
  const cuts = function* (words, count, from = 0) {
    if (count === 1) { yield [words.slice(from).join(' ')]; return; }
    for (let to = from + 1; to <= words.length - count + 1; to++) {
      for (const rest of cuts(words, count - 1, to)) yield [words.slice(from, to).join(' '), ...rest];
    }
  };
  // Words a line should not end on: the next line needs them.
  const GAPS = /[^\S\u00a0]+/;   // a no-break space holds its two words together
  // The strict ones are never parted from it while any other break fits: "your / shopping" reads as a fault.
  const PARTED = /(^|\s)(a|an|the|my|our|your|his|her|its|their|no\.?)$/i;
  const HANGING = /(^|\s)(a|an|the|of|to|were|was|are|be|been|and|or|in|on|by|for|with|at|but|from|as|is|it|its|their|your|that|no\.?|not|only|mr\.?|mrs\.?|dr\.?|vs\.?)$/i;
  const SNAP = .9, SHORT = .74;
  // The room between two lines: the gap, or enough for what hangs under the upper one. A comma's tail over a letter
  // reads as an accent on it at phone size, so a line that ends in one has 11 px more.
  const between = (gap, down, words) => Math.max(gap, down + gap * .45) + (/[,;]["\u201d\u2019]?$/.test(words) ? 11 : 0);
  // Capitals per line, each `full` its height at the full measure. In a set height the tallest lines come down first,
  // together, so a long line keeps the measure and only the short ones pay for the page.
  const level = (full, max, height, gaps, snap = SNAP) => {
    const at = top => full.map(c => c * snap <= Math.min(top, max) ? c : Math.min(top, max));
    const tall = caps => caps.reduce((a, b) => a + b, 0) + gaps(caps);
    let caps = at(Infinity);
    if (!Number.isFinite(height) || tall(caps) <= height) return caps;
    let low = 0, high = Math.max(...caps);
    for (let i = 0; i < 40; i++) { const mid = (low + high) / 2; if (tall(at(mid)) <= height) low = mid; else high = mid; }
    caps = at(low);
    return caps;
  };
  const setBill = (words, most, {width, height, gap, max, min, lean, least = 0, even = false, snap = SNAP, one = 1}) => {
    let best = null, landed = null;   // landed: every line reaches 92% of the measure or more
    const room = Number.isFinite(height) ? height : most * max + (most - 1) * gap;
    for (let count = 1; count <= Math.min(most, words.length); count++) {
      for (const lines of cuts(words, count)) {
        const full = lines.map(line => width / wide(line) * cap);
        const body = lines.slice(0, -1);
        const gaps = body.reduce((sum, line) => sum + between(gap, 0, line), 0);
        const caps = level(full, count === 1 ? max * one : max, height, () => gaps, snap);
        if (Math.min(...caps) + .01 < min) continue;
        const flush = Math.min(...caps.map((c, i) => c / full[i]));
        if (flush < least) continue;
        const used = Math.min(1, (caps.reduce((a, b) => a + b, 0) + gaps) / room);
        // A break where the sentence breaks wins while every line stays above its floor and fills the page.
        const sense = flush >= .7 && body.some(line => /[.,!?:;]["\u201d\u2019]?$/.test(line)) ? .3 : 0;
        const score = used ** lean * Math.sqrt(caps.reduce((sum, c, i) => sum + c / full[i], 0) / count) + .6 * flush ** 4
          - .07 * body.filter(line => HANGING.test(line)).length
          - .5 * body.filter(line => PARTED.test(line)).length + sense + (even && count > 1 && flush >= .947 ? .5 : 0)
          - .10 * lines.filter(line => /[.!?:]\s/.test(line)).length
          - .05 * Math.max(0, Math.max(...caps) / Math.min(...caps) - 1.9);
        if (!best || score > best.score) best = {score, lines};
        // Among breaks whose lines all land, the fewer lines win: two full lines read faster than three. A cover's own
        // headline never comes down to one line for it: a cover needs the size.
        const flat = score - (even ? .3 : 0) * (count - 1);
        if (flush >= .92 && (even || count > 1) && (!landed || flat > landed.score)) landed = {score: flat, lines};
      }
    }
    if (landed && !landed.lines.slice(0, -1).some(line => PARTED.test(line))) return landed.lines;
    // Nothing reaches the floor: hand back the longest cut and let the floor check say so in words.
    if (!best && least) return null;
    return best ? best.lines : [...cuts(words, Math.min(most, words.length))].reduce((a, b) =>
      Math.max(...b.map(wide)) < Math.max(...a.map(wide)) ? b : a);
  };
  const span = words => Object.assign(document.createElement('span'), {className: 'ln', textContent: words});
  const vertical = style => parseFloat(style.paddingTop) + parseFloat(style.paddingBottom);
  // What the page has left for a bill once the blocks above and under it have theirs.
  const columnRoom = (box, stage) => {
    const column = box.closest('[data-column]'), others = [];
    let around = 0;
    // Everything stacked over or under the bill, in its own block and in every block that holds it.
    for (let node = box; node !== column; node = node.parentElement) {
      if (node !== box) around += vertical(getComputedStyle(node)) + parseFloat(getComputedStyle(node).marginTop) + parseFloat(getComputedStyle(node).marginBottom);
      const parent = getComputedStyle(node.parentElement);
      if (parent.display === 'flex' && parent.flexDirection.startsWith('row')) continue;
      others.push(...[...node.parentElement.children].filter(child => child !== node && getComputedStyle(child).position !== 'absolute'
        && getComputedStyle(child).display !== 'none'));
    }
    return others.reduce((sum, child) => {
      const style = getComputedStyle(child), grow = child.style.flexGrow;
      child.style.flexGrow = 0;   // its own height, not the slack it takes up
      const own = child.dataset.give ? Number(child.dataset[stage] || child.dataset.give) : child.offsetHeight;
      child.style.flexGrow = grow;
      return sum - own - parseFloat(style.marginTop) - parseFloat(style.marginBottom);
    }, column.clientHeight - vertical(getComputedStyle(column)) - around);
  };
  // A company's mark by its own ink: a logo file often keeps an empty margin, which would leave the mark short of an edge.
  const marks = new Map();
  const inkOf = async element => {
    const url = getComputedStyle(element).getPropertyValue('--logo').trim().replace(/^url\(["']?|["']?\)$/g, '');
    const image = new Image();
    image.src = url;
    await image.decode();
    const shape = Number(element.dataset.shape) || image.naturalWidth / image.naturalHeight;
    const w = Math.round(shape >= 1 ? 600 : 600 * shape), h = Math.round(shape >= 1 ? 600 / shape : 600);
    const canvas = Object.assign(document.createElement('canvas'), {width: w, height: h}), brush = canvas.getContext('2d');
    brush.drawImage(image, 0, 0, w, h);
    const {data} = brush.getImageData(0, 0, w, h);
    let left = w, right = -1, top = h, bottom = -1;
    for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) if (data[(y * w + x) * 4 + 3] >= 128) {
      left = Math.min(left, x); right = Math.max(right, x); top = Math.min(top, y); bottom = Math.max(bottom, y);
    }
    if (right < 0) throw new Error(`${element.getAttribute('aria-label')}'s logo file has nothing in it to draw`);
    marks.set(element, {w, h, left, top, width: right + 1 - left, height: bottom + 1 - top});
  };
  for (const element of document.querySelectorAll('.logo, .mask')) await inkOf(element);
  // Set a mark so that its ink, not its file's margin, is `width` px wide with its top left corner at the box's own.
  const drawMark = (element, width) => {
    const m = marks.get(element), k = width / m.width, height = m.height * k;
    const set = {Size: `${m.w * k}px ${m.h * k}px`, Position: `${-m.left * k}px ${-m.top * k}px`, Repeat: 'no-repeat'};
    for (const [key, value] of Object.entries(set)) element.style['webkitMask' + key] = element.style['mask' + key] = value;
    Object.assign(element.style, {width: width + 'px', height: height + 'px', flex: 'none'});
    return height;
  };
  // The largest a mark stands in a box, its ink against the box's right edge and half way down it, or level with the
  // top of the capitals beside a 1, whose flag is the only part of it that starts at the left edge.
  const markAt = (element, left, top, width, height, high = false) => {
    const m = marks.get(element), wide = Math.min(width, height * m.width / m.height), tall = drawMark(element, wide);
    Object.assign(element.style, {position: 'absolute', margin: 0, left: left + width - wide + 'px', top: top + (high && tall < height * .6 ? 0 : (height - tall) / 2) + 'px', display: 'block'});
  };
  // A band of company marks: every mark covers the same area, in the one row or two rows that set them largest: one row
  // meets both edges of the measure, and two stand centred. The band names the height it would like and the least it can take, and is as
  // tall as its marks and an even margin, so no mark stands in an empty field.
  const bands = [...document.querySelectorAll('[data-logos]')].map(band => {
    const set = [...band.children], shape = set.map(e => marks.get(e).width / marks.get(e).height), GAP = 72, LEAD = 48;
    const width = band.clientWidth - parseFloat(getComputedStyle(band).paddingLeft) - parseFloat(getComputedStyle(band).paddingRight);
    const tallest = set.length === 1 ? 400 : 300;
    const lay = rows => {
      const own = rows.map(row => {
        const across = (width - GAP * (row.length - 1)) / row.reduce((sum, i) => sum + shape[i] ** .5, 0);
        return Math.min(across, (rows.length === 1 ? tallest : 200) / Math.max(...row.map(i => shape[i] ** -.5)));
      });
      const least = Math.min(...own), units = own.map(u => Math.min(u, least * 1.3));
      const tall = rows.map((row, r) => Math.max(...row.map(i => units[r] * shape[i] ** -.5)));
      return {rows, units, least, height: tall.reduce((a, b) => a + b, 0) + LEAD * (rows.length - 1)};
    };
    const all = set.map((_, i) => i), options = [lay([all])];
    for (let cut = 1; cut < set.length; cut++) options.push(lay([all.slice(0, cut), all.slice(cut)]));
    // Two rows only where they set the marks clearly larger; of two that do, the more even split.
    const best = options.slice(1).reduce((kept, one) => one.least > kept.least * (kept === options[0] ? 1.15 : 1.02) ? one : kept, options[0]);
    const pads = vertical(getComputedStyle(band));
    band.dataset.like = Math.round(best.height + pads);
    band.dataset.give = Math.round(best.height * .7 + pads);
    return {band, set, shape, best, pads, LEAD, GAP};
  });
  const setBands = () => {
    for (const {band, set, shape, best, pads, LEAD, GAP} of bands) {
      const height = Math.max(Number(band.dataset.give), Math.min(Number(band.dataset.like), columnRoom(band, 'give')));
      const k = (height - pads - LEAD * (best.rows.length - 1)) / (best.height - LEAD * (best.rows.length - 1));
      band.replaceChildren(...best.rows.map((row, r) => {
        const line = document.createElement('div');
        line.style.cssText = `display:flex;align-items:center;justify-content:${best.rows.length === 1 && row.length > 1 ? 'space-between' : 'center'};gap:${GAP}px;margin-top:${r ? LEAD : 0}px`;
        for (const i of row) { drawMark(set[i], best.units[r] * k * shape[i] ** .5); line.append(set[i]); }
        return line;
      }));
      band.style.flex = '0 0 auto';
    }
  };
  const bills = [];
  const sizesOf = box => {
    const number = (key, other) => box.dataset[key] === undefined ? other : Number(box.dataset[key]);
    return {width: box.clientWidth, gap: number('gap', 18), max: number('max', 1e9), min: number('min', 0), least: number('least', 0),
            lean: 'tall' in box.dataset ? 1.6 : .7, snap: number('snap', SNAP), one: number('one', 1), even: 'even' in box.dataset, hold: 'hold' in box.dataset,
            beside: box.dataset.beside && document.getElementById(box.dataset.beside), column: box.dataset.room === 'column'};
  };
  // The capitals of these lines in this height, and the room between them.
  const measured = (rows, height, {width, gap, max, snap, one, hold}, share) => {
    const inks = rows.map(ink), full = inks.map(m => width / m.width * cap), top = rows.length === 1 ? max * one : max;
    const clears = caps => caps.slice(1).map((_, i) => between(gap, inks[i].down * caps[i] / cap, rows[i]));
    let caps = level(full, top, height, c => clears(c).reduce((a, b) => a + b, 0), snap);
    if (share) {
      // The line that takes the companion leaves it room: the others are set as they were.
      const kept = caps.reduce((low, c, i) => c / full[i] < caps[low] / full[low] ? i : low, 0);
      const rest = level(full.filter((_, i) => i !== kept), top, Infinity, () => 0, snap);
      const spare = height - rest.reduce((a, b) => a + b, 0) - rows.slice(1).reduce((sum, _, i) => sum + between(gap, inks[i].down * full[i] / cap, rows[i]), 0);
      const own = Math.min(full[kept] * share, top, Math.max(spare, caps[kept]));
      caps = rest.slice();
      caps.splice(kept, 0, own);
    }
    if (hold) {
      // No line stands taller than the cap: one that would land over it is held there and its letters opened by a hair,
      // so it still meets both edges.
      caps.forEach((c, i) => {
        const letters = [...rows[i]].length - 1;
        if (c <= top + .01 || letters < 1) return;
        inks[i] = {...inks[i], open: (width - inks[i].width * top / cap) / letters, width: width / top * cap};
        caps[i] = full[i] = top;
      });
    }
    return {rows, inks, full, caps, clears: [0, ...clears(caps)], fill: caps.map((c, i) => c / full[i])};
  };
  // Lines that stop short of the measure without meaning to.
  const nearly = (set, about) => set.fill.map(f => set.rows.length > 1 && f > SHORT + .01 && f < (about.even ? .99 : about.snap));
  // How a bill is set, without touching the page: its own breaks while they stand, then the same words over more lines.
  // Null when nothing here is tall enough; the smallest capital it came to is kept for the refusal.
  const plan = (box, stage, tried) => {
    const about = sizesOf(box), {min, least, beside, column} = about;
    const height = column ? columnRoom(box, stage) : Number(box.dataset.room) || (box.style.height ? box.clientHeight : Infinity);
    let rows = [...box.querySelectorAll('.ln')].map(line => line.textContent.trim());
    const words = rows.join(' ').split(GAPS), spread = {...about, height};
    // Several .ln already are the breaks the piece fixed itself (image_led.breaks): they are kept.
    if (box.dataset.wrap && rows.length === 1) rows = setBill(words, Number(box.dataset.wrap), {...spread, least: 0});
    const breaks = most => setBill(words, most, {...spread, least}) || beside && setBill(words, most, {...spread, least: .5});
    const stands = set => Math.min(...set.caps) + .01 >= min && set.fill.filter(f => f < least).length <= (beside ? 1 : 0);
    let set = measured(rows, height, about);
    tried.push({smallest: Math.min(...set.caps), rows, fill: set.fill});
    if (!stands(set)) {
      const long = Math.min(...set.caps) + .01 < min;
      if (long && !column) return null;
      const most = Math.max(rows.length + 1, column ? 4 : 0);
      const other = breaks(most);
      if (!other) return null;
      set = measured(other, height, about);
      if (!stands(set)) return null;
    }
    // A cover's headline given in lines comes down to one only when nothing else stands: a cover needs the size, and a
    // short line can be set plainly short instead.
    const shrunk = !about.even && set.rows.length === 1 && box.querySelectorAll('.ln').length > 1;
    return {box, about, height, set, stage, near: nearly(set, about).filter(Boolean).length + (shrunk ? 2 : 0)};
  };
  const refuse = (box, tried) => {
    const {min, least} = sizesOf(box), tall = Math.max(...tried.map(t => t.smallest)), what = box.classList.contains('hl') ? 'headline' : 'figure';
    if (tall + .01 < min) throw new Error(`The ${what} is too long for this cover: its smallest line would be ${Math.round(tall)} px tall and the floor is ${min} px`);
    const {rows, fill} = tried[0], short = fill.indexOf(Math.min(...fill));
    throw new Error(`"${rows[short]}" fills ${Math.round(fill[short] * 100)}% of the width and the least is ${Math.round(least * 100)}%: `
      + `use a longer ${what}, or name the company in cover.rows so its mark can stand beside a short line`);
  };
  const STAGES = ['like', 'give', 'spare'];
  const planned = (box, tried) => {
    let first = null;
    for (const stage of box.dataset.room === 'column' ? STAGES : [STAGES[1]]) {
      const found = plan(box, stage, tried);
      if (found && !found.near) return found;
      if (found && (!first || found.near < first.near)) first = found;
    }
    return first;
  };
  const fitBox = (box, found) => {
    if (!found) { const tried = []; found = planned(box, tried); if (!found) refuse(box, tried); }
    const {about, stage} = found, {width, beside, least} = about;
    let {height, set} = found;
    if (stage === 'spare') for (const photo of document.querySelectorAll('[data-spare]')) photo.style.minHeight = photo.dataset.spare + 'px';
    // A line that stops short of the measure without meaning to is set plainly short.
    const near = nearly(set, about);
    if (near.some(Boolean) && !about.even) {
      set.caps = set.caps.map((c, i) => near[i] ? Math.max(Math.min(c, about.min || c), SHORT * set.full[i]) : c);
      set.fill = set.caps.map((c, i) => c / set.full[i]);
      set.clears = [0, ...set.caps.slice(1).map((_, i) => between(about.gap, set.inks[i].down * set.caps[i] / cap, set.rows[i]))];
    }
    const lowest = Math.min(...set.fill), mark = beside && marks.has(beside);
    const companion = beside && lowest < (mark ? SHORT + .01 : least) ? beside : null;
    if (companion && !mark) {
      const freed = companion.parentElement;
      if (about.column && freed.parentElement.hasAttribute('data-column')) { freed.style.display = 'none'; height = columnRoom(box, 'like'); }
      if (about.column) set = measured(set.rows, height, about, .54);
    } else if (companion && box.dataset.share && set.rows.length === 1) set = measured(set.rows, height, about, Number(box.dataset.share));
    box.replaceChildren(...set.rows.map(span));
    const lines = [...box.querySelectorAll('.ln')], {inks, caps, clears} = set, sizes = caps.map(c => c / cap);
    box.style.fontSize = Math.min(...sizes) + 'px';
    lines.forEach((line, i) => {
      const m = inks[i], size = sizes[i], capital = size * cap;
      // The line box is one capital tall. Move the glyphs so the capital's top meets the box's top and the first
      // glyph's ink starts at the left edge.
      const lift = capital - ((capital - (m.ascent + m.descent) * size) / 2 + m.ascent * size);
      Object.assign(line.style, {fontSize: size + 'px', height: capital + 'px', lineHeight: capital + 'px',
                                 marginTop: clears[i] + 'px', top: lift + 'px', left: m.left * size + 'px', ...(m.open ? {letterSpacing: m.open + 'px'} : {})});
      // The box is the font's advance, a few px wider than the ink. A centred line is centred by its ink.
      if (box.classList.contains('mid')) line.style.marginRight = `calc(50% - ${m.width * size / 2}px)`, line.style.marginLeft = `calc(50% - ${m.width * size / 2}px)`;
      bills.push({line, m, size, capital, lift});
    });
    if (!companion) { if (beside && beside.hidden) beside.remove(); return; }
    // The short line's companion takes the rest of its line: beside it, as tall as its capitals.
    const i = set.fill.indexOf(Math.min(...set.fill)), holder = box.parentElement, strip = companion.parentElement;
    if (box.classList.contains('mid')) lines[i].style.marginLeft = 0;
    const frame = holder.getBoundingClientRect(), at = lines[i].getBoundingClientRect(), base = box.getBoundingClientRect();
    const from = inks[i].width * sizes[i] + Math.max(36, width * (mark ? .055 : .045)), top = at.top - parseFloat(lines[i].style.top) - frame.top;
    holder.style.position = 'relative';
    holder.append(companion);
    companion.hidden = false;
    companion.classList.remove('inseries');
    if (mark) { markAt(companion, base.left - frame.left + from, top, width - from, caps[i], set.rows[i][0] === '1'); return; }
    Object.assign(companion.style, {position: 'absolute', left: base.left - frame.left + from + 'px', top: top + 'px', margin: 0,
                                    width: width - from + 'px', maxWidth: 'none', height: caps[i] + 'px', maxHeight: 'none', display: 'block'});
    if (companion.dataset.besideFit) companion.dataset.fit = companion.dataset.besideFit;
    if (strip.dataset.bare) strip.style.flexBasis = strip.dataset.bare + 'px';
  };
  // Slab text as a justified column. The words keep their own spans (the solid block, the heavier weight): a line is
  // one inline run, and only its word spaces open.
  // data-room="fill": what its flex parent has left once the other blocks have taken theirs.
  const left = element => {
    if (element.dataset.room !== 'fill') return 0;
    const parent = element.parentElement, style = getComputedStyle(parent);
    return [...parent.children].filter(child => child !== element).reduce((sum, child) =>
      sum - child.offsetHeight - parseFloat(getComputedStyle(child).marginTop) - parseFloat(getComputedStyle(child).marginBottom),
      parent.clientHeight - parseFloat(style.paddingTop) - parseFloat(style.paddingBottom));
  };
  const flush = element => {
    const words = [];
    let open = true;   // false while the last word can still take a full stop or a quote mark set in the next span
    const read = (node, kind) => {
      for (const child of node.childNodes) {
        if (child.nodeType !== 3) { read(child, child.className === 'mk' ? 'mk' : child.tagName === 'B' ? 'b' : kind); continue; }
        for (const piece of child.textContent.split(/([^\S\u00a0]+)/)) {
          if (!piece) continue;
          if (GAPS.test(piece)) { open = true; continue; }
          if (open) words.push([{word: piece, kind}]); else words.at(-1).push({word: piece, kind});
          open = false;
        }
      }
    };
    read(element, '');
    // Tight tracking pulls the box in behind the last letter, so the ink stands a few px past it: allow for that.
    const TEST = 200, width = element.clientWidth - 8, height = left(element) || Number(element.dataset.room) || element.clientHeight;
    const top = Number(element.dataset.fit), low = Number(element.dataset.min || 8), most = Number(element.dataset.lines || 7);
    const run = (from, to) => {
      const line = document.createElement('div');
      line.style.whiteSpace = 'nowrap';
      let part = null, kind = null;
      for (let i = from; i < to; i++) {
        words[i].forEach((bit, j) => {
          if (bit.kind !== kind) {
            if (i > from && !j) line.append(' ');
            part = document.createElement(bit.kind === 'b' ? 'b' : 'span');
            if (bit.kind === 'mk') part.className = 'mk';
            kind = bit.kind;
            line.append(part);
          } else if (i > from && !j) part.append(' ');
          part.append(bit.word);
        });
      }
      line.normalize();
      return line;
    };
    // Every word and the space are measured once at a test size; a variable face scales in proportion.
    element.style.fontSize = TEST + 'px';
    const probe = document.createElement('span');
    probe.style.cssText = 'position:absolute;visibility:hidden;white-space:nowrap';
    element.append(probe);
    const measure = (text, weight) => { probe.style.fontWeight = weight; probe.textContent = text; return probe.getBoundingClientRect().width / TEST; };
    const own = words.map(bits => bits.reduce((sum, w) => sum + measure(w.word, w.kind === 'b' ? 850 : ''), 0));
    const space = measure('a a', '') - 2 * measure('a', '');
    probe.remove();
    const tight = parseFloat(getComputedStyle(element).lineHeight) / TEST;
    const spacing = parseFloat(getComputedStyle(element).wordSpacing) / TEST;
    const track = Math.max(0, -parseFloat(getComputedStyle(element).letterSpacing) / TEST || 0);
    const natural = (from, to) => own.slice(from, to).reduce((a, b) => a + b, 0) + space * (to - from - 1) + track;
    const breaks = function* (count, from = 0) {
      if (count === 1) { yield [[from, words.length]]; return; }
      for (let to = from + 1; to <= words.length - count + 1; to++) for (const rest of breaks(count - 1, to)) yield [[from, to], ...rest];
    };
    // The highlighted clause, and whether it can stand on one line at the smallest size the text may take.
    const key = words.map((bits, i) => bits.some(bit => bit.kind === 'mk') ? i : -1).filter(i => i >= 0);
    const whole = key.length && natural(key[0], key.at(-1) + 1) * low <= width;
    const cut = lines => whole && lines.some(([a]) => a > key[0] && a <= key.at(-1));
    let best = null, ragged = null, uneven = null;
    for (let count = 1; count <= Math.min(most, words.length); count++) {
      for (const lines of breaks(count)) {
        const sizes = lines.map(([a, b]) => width / natural(a, b));
        const size = Math.min(top, height / tight / count, ...sizes);
        if (size < low || size * tight * count > height + .5) continue;
        // A short line first takes up to 6% more size, which no eye catches, then opens its spaces.
        const grow = lines.map(([a, b]) => Math.min(1.06, width / size / natural(a, b)));
        const open = lines.map(([a, b], i) => b - a > 1 ? (width / size / grow[i] - natural(a, b)) / (b - a - 1) : (width / size / grow[i] - natural(a, b)) * 9);
        const hang = lines.slice(0, -1).filter(([, b]) => HANGING.test(words[b - 1].at(-1).word)).length;
        // The solid block reads as one clause when it starts a line.
        const clause = lines.some(([a]) => a && words[a][0].kind === 'mk' && words[a - 1].at(-1).kind !== 'mk') ? 1 : 0;
        const score = size / top - 1.6 * Math.max(...open) - .02 * hang + .04 * clause;
        if (Math.max(...open) <= .11 && !cut(lines) && (!best || score > best.score)) best = {score, size, lines, open, grow};
        const last = lines.at(-1), short = natural(...last) / Math.max(...lines.map(l => natural(...l)));
        const fills = lines.map(l => natural(...l) * size / width), longest = Math.max(...fills);
        // The larger the type and the fuller its lines, the better; a quote that spans the page wins over one that stops
        // short of it, and of two that do, the one in fewer lines.
        const loose = size / top * ('tall' in element.dataset ? 1.7 : 1) + (element.dataset.side ? .5 : .9) * Math.min(...fills) - (last[1] - last[0] === 1 && count > 1 ? .5 : 0)
          - (short < .5 ? .3 : 0) - .04 * hang + .08 * clause + (key.length ? (longest >= .8 && (count === 1 || short >= .3) ? .5 : 0) - (element.dataset.side ? .15 : 0) * count : 0);
        const set = {score: loose, size, lines, longest, open: lines.map(() => 0), grow: lines.map(() => 1)};
        if (cut(lines) || fills.slice(0, -1).some(f => f < .6)) { if (!uneven || loose > uneven.score) uneven = set; continue; }
        if (!ragged || loose > ragged.score) ragged = set;
      }
    }
    // A smaller column that comes out flush beats larger centred lines only while it is nearly as large. Where the words
    // have a page to fill (data-tall), larger type wins.
    if (best && ragged && best.size < ('tall' in element.dataset ? .95 : .8) * ragged.size) best = null;
    if (!best && !ragged && uneven && key.length) throw new Error("This quote will not set evenly: choose a shorter run of the source's words");
    const chosen = best || ragged || uneven;
    if (!chosen) throw new Error(`Cover text overflows at its smallest size (${low} px)`);
    element.style.fontSize = chosen.size + 'px';
    element.style.overflow = 'visible';   // every line is measured to fit; a letter's tail may hang below the last one
    element.dataset.set = best ? 'flush' : 'centred';
    if (!best) element.style.textAlign = element.dataset.flush || 'center';
    element.replaceChildren(...chosen.lines.map(([a, b], i) => {
      const line = run(a, b);
      line.style.fontSize = chosen.grow[i] + 'em';
      line.style.lineHeight = tight / chosen.grow[i];
      if (best && !element.dataset.flush) line.style.marginLeft = '3px';
      line.style.wordSpacing = spacing + chosen.open[i] + 'em';
      return line;
    }));
    const side = element.dataset.side && document.getElementById(element.dataset.side);
    if (side && marks.has(side) && !best && chosen.longest < .75) {
      const pane = element.parentElement, frame = pane.getBoundingClientRect(), box = element.getBoundingClientRect();
      const from = box.left - frame.left + chosen.longest * width + width * .06, tall = Math.min(pane.clientHeight - 60, 190);
      pane.style.position = 'relative';
      pane.append(side);
      side.hidden = false;
      markAt(side, from, (pane.clientHeight - tall) / 2, box.right - frame.left - from, tall);
    }
    if (!element.dataset.room && element.scrollHeight > element.clientHeight + chosen.size * .3) throw new Error(`Cover text overflows at its smallest size (${low} px)`);
  };
  // Slab text on a page whose bill takes what is left is set first, so the bill knows what that is.
  const inColumn = [...document.querySelectorAll('[data-column] [data-flush]')].map(element => ({element, words: element.innerHTML}));
  // Words too long for their column take room from the slab text under them, a step at a time, down to its own floor.
  const shown = share => {
    for (const {element, words} of inColumn) {
      element.innerHTML = words;
      element.dataset.top ||= element.dataset.fit;
      element.dataset.fit = Math.max(Number(element.dataset.min), Number(element.dataset.top) * share);
      flush(element);
    }
  };
  shown(1);
  for (const box of document.querySelectorAll('[data-bill]:not([data-last])')) {
    if (box.dataset.room !== 'column') { fitBox(box); continue; }
    const tried = [];
    let found = planned(box, tried);
    let kept = 1, at = 1;
    for (const share of [.88, .76, .66]) {
      if (found && !found.near || !inColumn.length) break;
      shown(at = share);
      const other = planned(box, tried);
      if (other && (!found || other.near < found.near)) [found, kept] = [other, share];
    }
    if (!found) refuse(box, tried);
    if (at !== kept) shown(kept);
    fitBox(box, found);
  }
  setBands();
  for (const box of document.querySelectorAll('[data-bill][data-last]')) fitBox(box);
  // Where the bill left the page room, the words under it take it, up to the size in data-grow.
  for (const {element, words} of inColumn) {
    const pane = element.parentElement, room = pane.clientHeight - vertical(getComputedStyle(pane));
    if (!element.dataset.grow || room < element.offsetHeight * 1.2) continue;
    element.innerHTML = words;
    Object.assign(element.dataset, {fit: element.dataset.grow, room});
    flush(element);
  }
  for (const element of document.querySelectorAll('[data-flush]')) if (!element.closest('[data-column]')) flush(element);
  for (const element of document.querySelectorAll('[data-fit]:not([data-flush])')) {
    // Lay the words out in an inner block and compare its height, lines times line height, with the box. The box's
    // own scroll height also counts the part of a letter's body that hangs outside a tight line, which is not text.
    const inner = document.createElement('div');
    inner.append(...element.childNodes);
    element.append(inner);
    const spills = () => inner.offsetHeight > element.clientHeight + .5 || inner.scrollWidth > element.clientWidth + 1;
    let size = Number(element.dataset.fit);
    const floor = Number(element.dataset.min || 8);
    element.style.fontSize = size + 'px';
    while (size > floor && spills()) element.style.fontSize = --size + 'px';
    if (spills()) throw new Error(`Cover text overflows at its smallest size (${floor} px)`);
  }
  // The strip under a tall cover's words rises to them: the photograph takes the room they left, and none stands empty.
  const foot = document.querySelector('[data-foot]');
  if (foot) {
    const said = document.getElementById('caption'), range = document.createRange(), column = document.querySelector('[data-column]');
    range.selectNodeContents(said);
    const under = Math.max(...bills.map(({line}) => line.getBoundingClientRect().bottom), ...[...range.getClientRects()].map(r => r.bottom));
    const lift = Math.max(0, foot.getBoundingClientRect().top - under - 44);
    document.body.style.setProperty('--lift', Math.round(lift) + 'px');
    column.style.height = column.offsetHeight - Math.round(lift) + 'px';
    const empty = foot.getBoundingClientRect().top - under;
    if (empty > 120) throw new Error(`The words leave ${Math.round(empty)} px of their band empty and the most is 120 px`);
  }
  // Figures are never tracked: a point pulled into the digit after it reads as part of it.
  const figures = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT), digits = [];
  while (figures.nextNode()) if (/\d/.test(figures.currentNode.data) && !figures.currentNode.parentElement.closest('script,style,svg,[data-bill]')) digits.push(figures.currentNode);
  for (const node of digits) {
    const whole = document.createElement('span');   // one run: loose pieces in a flex row lose the spaces between them
    whole.append(...node.data.split(/([$\u00a3\u20ac]?\d[\d.,]*\d|\d)/).filter(Boolean).map(part =>
      /\d/.test(part) ? Object.assign(document.createElement('span'), {className: 'fg', textContent: part}) : part));
    node.replaceWith(whole);
  }
  const holder = document.querySelector('[data-mark]');
  if (holder && bills.length) {
    // The mark stands on the strip under the bill. Its left edge meets a word in the bill's last line where one starts
    // in reach, else it follows the source line.
    const before = holder.previousElementSibling, own = holder.getBoundingClientRect();
    const range = document.createRange();
    // The words' own right edge: the block that holds them is as wide as they may be, not as they are.
    let from = own.left;
    if (before) {
      const words = document.createTreeWalker(before, NodeFilter.SHOW_TEXT);
      for (from = 0; words.nextNode();) { range.selectNodeContents(words.currentNode); for (const r of range.getClientRects()) from = Math.max(from, r.right + 48); }
    }
    const {line, m, size} = bills.at(-1), node = line.firstChild, starts = [];
    for (const hit of node.data.matchAll(/(^|\s)\S/g)) {
      range.setStart(node, hit.index + hit[1].length); range.setEnd(node, hit.index + hit[0].length);
      starts.push(range.getBoundingClientRect().left + m.left * size * .5);
    }
    const last = Number(holder.dataset.mark) - own.width;
    if (before && from <= last) {
      const reach = starts.filter(x => x >= from && x <= last);
      Object.assign(holder.style, {position: 'absolute', marginLeft: 0, left: (reach.length ? reach.at(-1) : from) - holder.parentElement.getBoundingClientRect().left + 'px'});
    }
  }
  for (const {line, m, size, capital, lift} of bills) {
    // The words' own ink, measured from the face: where the letters are, not the taller box the browser keeps
    // around a line of type. Read after every box is sized, so a bill that follows another is where it ends up.
    const box = line.getBoundingClientRect(), x = box.left - m.left * size, y = box.top - lift;
    bounds('text', {left: x, right: x + m.width * size, top: y + capital - m.up * size, bottom: y + capital + m.down * size});
  }
  const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  while (walker.nextNode()) {
    const node = walker.currentNode;
    if (!node.textContent.trim() || node.parentElement.closest('script,svg,[data-bill]')) continue;
    const range = document.createRange();
    range.selectNodeContents(node);
    for (const rect of range.getClientRects()) bounds('text', rect);
  }
  const mark = document.querySelector('.wm');
  if (mark) bounds('mark', mark.getBoundingClientRect());
  const photo = [...document.querySelectorAll('.ph')];
  if (photo.length) {
    const [px, py] = getComputedStyle(photo[0]).objectPosition.split(' ').map(v => parseFloat(v) / 100);
    // A picture cut in two by the words shows its upper part over them and the rest under: the subject is in whichever
    // window its point falls.
    const seen = photo.map(image => ({rect: image.getBoundingClientRect(), pane: image.parentElement.getBoundingClientRect()}))
      .map(({rect, pane}) => ({x: rect.left + rect.width * px, y: rect.top + rect.height * py, pane}));
    const at = seen.find(({y, pane}) => y >= pane.top && y <= pane.bottom) || seen.at(-1);
    bounds('subject', {left: at.x, right: at.x, top: at.y, bottom: at.y});
  }
  return regions;
}
window.coverReady = fitBill();
