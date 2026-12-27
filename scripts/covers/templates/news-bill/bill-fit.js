// The News Bill cover fit. Headlines are HTML text, one block per line, so every check that reads the page's words
// (the safe areas, the 160 px type measure, the carousel's headline match) sees them.
//
//   [data-bill]            an Anton bill. Each .ln line is scaled until its ink fills the box's width.
//     data-max             the tallest capital allowed, in px. A line that stops within 4% of the measure under it
//                          goes over it by that much and lands on the measure: a near miss reads as a mistake
//     data-min             the smallest capital allowed; a headline that needs less is refused
//     data-gap             px between lines
//     data-room            the height it may take, in px, when its box grows with it (a bill or flush slab text);
//                          "fill" for flush text is all its parent has left; "column" for a bill is all its
//                          [data-column] ancestor has left once every other block has its height. A block with
//                          data-give (a photograph) keeps the px it names in data-like, or, where the words need the
//                          page, the fewer px in data-give. Tall lines come down first, so long lines keep the measure
//     data-least           the share of the measure every line must fill. A line that cannot takes data-beside: the id
//                          of a block (the company's mark, the figure's caption) set beside it in the same band. With
//                          none, the same words are broken over other lines, and refused if no break fills them
//     data-even            every line should meet both edges: a break whose lines all fill the measure wins over one with
//                          a short line stepped in between two long ones
//     data-tall            prefer more, taller lines: the box has a page to fill
//     data-same            every line takes the smallest line's size
//     data-wrap="n"        the box holds one .ln of running words; break it into at most n lines, each filling the
//                          measure where the words allow, cut where the sentence does
//   [data-fit]             slab text: start at this size and step down until it fits its box (data-min is the floor)
//     data-flush           set it as a justified column: the size (between data-min and data-fit) and the breaks at
//                          which every line, the last included, fills the measure with word spaces a reader does not
//                          notice. Words that cannot do that are set in balanced lines, centred (or as the
//                          attribute's own value says, "left"), never with one word on the last line.
//     data-grow            the larger size it may take in a [data-column] whose bill left room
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
  const SNAP = .96;
  // The room between two lines: the gap, or enough for what hangs under the upper one. A comma's tail over a letter
  // reads as an accent on it at phone size, so a line that ends in one has 11 px more.
  const between = (gap, down, words) => Math.max(gap, down + gap * .45) + (/[,;]["\u201d\u2019]?$/.test(words) ? 11 : 0);
  // Capitals per line, each `full` its height at the full measure. In a set height the tallest lines come down first,
  // together, so a long line keeps the measure and only the short ones pay for the page.
  const level = (full, max, height, gaps) => {
    const at = top => full.map(c => c * SNAP <= Math.min(top, max) ? c : Math.min(top, max));
    const tall = caps => caps.reduce((a, b) => a + b, 0) + gaps(caps);
    let caps = at(Infinity);
    if (!Number.isFinite(height) || tall(caps) <= height) return caps;
    let low = 0, high = Math.max(...caps);
    for (let i = 0; i < 40; i++) { const mid = (low + high) / 2; if (tall(at(mid)) <= height) low = mid; else high = mid; }
    caps = at(low);
    return caps;
  };
  const setBill = (words, most, {width, height, gap, max, min, lean, least = 0, even = false}) => {
    let best = null;
    const room = Number.isFinite(height) ? height : most * max + (most - 1) * gap;
    for (let count = 1; count <= Math.min(most, words.length); count++) {
      for (const lines of cuts(words, count)) {
        const full = lines.map(line => width / wide(line) * cap);
        const body = lines.slice(0, -1);
        const gaps = body.reduce((sum, line) => sum + between(gap, 0, line), 0);
        const caps = level(full, max, height, () => gaps);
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
      }
    }
    // Nothing reaches the floor: hand back the longest cut and let the floor check say so in words.
    if (!best && least) return null;
    return best ? best.lines : [...cuts(words, Math.min(most, words.length))].reduce((a, b) =>
      Math.max(...b.map(wide)) < Math.max(...a.map(wide)) ? b : a);
  };
  const span = words => Object.assign(document.createElement('span'), {className: 'ln', textContent: words});
  const vertical = style => parseFloat(style.paddingTop) + parseFloat(style.paddingBottom);
  // What the page has left for a bill once the blocks above and under it have theirs.
  const columnRoom = (box, like) => {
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
      const own = child.dataset.give ? Number(like && child.dataset.like || child.dataset.give) : child.offsetHeight;
      child.style.flexGrow = grow;
      return sum - own - parseFloat(style.marginTop) - parseFloat(style.marginBottom);
    }, column.clientHeight - vertical(getComputedStyle(column)) - around);
  };
  const bills = [];
  const fitBox = box => {
    const width = box.clientWidth, column = box.dataset.room === 'column';
    const room = column ? columnRoom(box, true) : Number(box.dataset.room), bounded = Boolean(box.style.height) || Boolean(room);
    let height = room || (bounded ? box.clientHeight : Infinity);
    const gap = Number(box.dataset.gap || 18), max = Number(box.dataset.max || 1e9), min = Number(box.dataset.min || 0);
    const least = Number(box.dataset.least || 0), lean = 'tall' in box.dataset ? 1.6 : .7;
    const beside = box.dataset.beside && document.getElementById(box.dataset.beside);
    // Several .ln already are the breaks the piece fixed itself (image_led.breaks): they are kept.
    if (box.dataset.wrap && box.querySelectorAll('.ln').length === 1) {
      const words = box.textContent.trim().split(GAPS);
      box.replaceChildren(...setBill(words, Number(box.dataset.wrap), {width, height, gap, max, min, lean, even: 'even' in box.dataset}).map(span));
    }
    const measured = (share = 1) => {
      const lines = [...box.querySelectorAll('.ln')], inks = lines.map(line => ink(line.textContent));
      const full = inks.map(m => width / m.width * cap);
      if (share < 1) {
        // The short line leaves its companion room: the others are set as they were.
        const kept = short(), limit = full[kept] * share;
        const rest = level(full.filter((_, i) => i !== kept), max, Infinity, () => 0);
        const spare = height - rest.reduce((a, b) => a + b, 0) - lines.slice(1).reduce((sum, _, i) => sum + between(gap, inks[i].down * full[i] / cap, lines[i].textContent.trim()), 0);
        const caps = rest.slice();
        caps.splice(kept, 0, Math.min(limit, max, Math.max(spare, set.caps[kept])));
        return {lines, inks, full, caps, clears: [0, ...caps.slice(1).map((_, i) => between(gap, inks[i].down * caps[i] / cap, lines[i].textContent.trim()))]};
      }
      const clears = caps => caps.slice(1).map((_, i) => between(gap, inks[i].down * caps[i] / cap, lines[i].textContent.trim()));
      let caps = level(full, max, height, c => clears(c).reduce((a, b) => a + b, 0));
      if ('same' in box.dataset) caps = caps.map(() => Math.min(...caps));
      return {lines, inks, full, caps, clears: [0, ...clears(caps)]};
    };
    let set = measured();
    const short = () => set.caps.findIndex((c, i) => c / set.full[i] < least);
    const refuse = smallest => { throw new Error(`The headline is too long for this cover: its smallest line would be ${Math.round(smallest)} px tall and the floor is ${min} px`); };
    if (column && (short() >= 0 || Math.min(...set.caps) < min)) { height = columnRoom(box, false); set = measured(); }
    if (Math.min(...set.caps) + .01 < min) refuse(Math.min(...set.caps));
    let companion = null;
    if (short() >= 0 && beside) {
      companion = beside;
      const freed = beside.parentElement;
      if (column && freed.parentElement.hasAttribute('data-column')) { freed.style.display = 'none'; height = columnRoom(box, true); set = measured(.54); }
    }
    else if (short() >= 0) {
      const words = set.lines.map(line => line.textContent.trim()).join(' ').split(GAPS), filled = set.caps[short()] / set.full[short()];
      const other = setBill(words, set.lines.length + 1, {width, height, gap, max, min, lean, least});
      if (!other) throw new Error(`"${set.lines[short()].textContent.trim()}" fills ${Math.round(filled * 100)}% of the width and the least is ${Math.round(least * 100)}%: `
        + 'use a longer headline, or name the company in cover.rows so its mark can stand beside a short line');
      box.replaceChildren(...other.map(span));
      set = measured();
    }
    const {lines, inks, caps, clears} = set, sizes = caps.map(c => c / cap);
    box.style.fontSize = Math.min(...sizes) + 'px';
    lines.forEach((line, i) => {
      const m = inks[i], size = sizes[i], capital = size * cap;
      // The line box is one capital tall. Move the glyphs so the capital's top meets the box's top and the first
      // glyph's ink starts at the left edge.
      const lift = capital - ((capital - (m.ascent + m.descent) * size) / 2 + m.ascent * size);
      Object.assign(line.style, {fontSize: size + 'px', height: capital + 'px', lineHeight: capital + 'px',
                                 marginTop: clears[i] + 'px', top: lift + 'px', left: m.left * size + 'px'});
      bills.push({line, m, size, capital, lift});
    });
    if (!companion) { if (beside && beside.hidden) beside.remove(); return; }
    // The short line's companion takes the rest of its line: beside it, as tall as its capitals.
    const i = set.caps.findIndex((c, n) => c / set.full[n] < least), holder = box.parentElement, strip = companion.parentElement;
    const frame = holder.getBoundingClientRect(), at = lines[i].getBoundingClientRect(), base = box.getBoundingClientRect();
    const from = inks[i].width * sizes[i] + Math.max(36, width * .045), top = at.top - parseFloat(lines[i].style.top) - frame.top;
    holder.style.position = 'relative';
    holder.append(companion);
    companion.hidden = false;
    companion.classList.remove('inseries');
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
    let best = null, ragged = null;
    for (let count = 1; count <= Math.min(most, words.length); count++) {
      for (const lines of breaks(count)) {
        const sizes = lines.map(([a, b]) => width / natural(a, b));
        const size = Math.min(top, ...sizes);
        if (size < low || size * tight * count > height + .5) continue;
        // A short line first takes up to 6% more size, which no eye catches, then opens its spaces.
        const grow = lines.map(([a, b]) => Math.min(1.06, width / size / natural(a, b)));
        const open = lines.map(([a, b], i) => b - a > 1 ? (width / size / grow[i] - natural(a, b)) / (b - a - 1) : (width / size / grow[i] - natural(a, b)) * 9);
        const hang = lines.slice(0, -1).filter(([, b]) => HANGING.test(words[b - 1].at(-1).word)).length;
        // The solid block reads as one clause when it starts a line.
        const clause = lines.some(([a]) => a && words[a][0].kind === 'mk' && words[a - 1].at(-1).kind !== 'mk') ? 1 : 0;
        const score = size / top - 1.6 * Math.max(...open) - .02 * hang + .04 * clause;
        if (Math.max(...open) <= .11 && (!best || score > best.score)) best = {score, size, lines, open, grow};
        const last = lines.at(-1), short = natural(...last) / Math.max(...lines.map(l => natural(...l)));
        const loose = size / top + .5 * Math.min(...lines.map(l => natural(...l) * size / width)) - (last[1] - last[0] === 1 && count > 1 ? .5 : 0)
          - (short < .5 ? .3 : 0) - .04 * hang + .08 * clause;
        if (!ragged || loose > ragged.score) ragged = {score: loose, size, lines, open: lines.map(() => 0), grow: lines.map(() => 1)};
      }
    }
    // A smaller column that comes out flush beats larger centred lines only while it is nearly as large.
    if (best && ragged && best.size < .8 * ragged.size) best = null;
    const chosen = best || ragged;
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
    if (!element.dataset.room && element.scrollHeight > element.clientHeight + chosen.size * .3) throw new Error(`Cover text overflows at its smallest size (${low} px)`);
  };
  // Slab text on a page whose bill takes what is left is set first, so the bill knows what that is.
  const inColumn = [...document.querySelectorAll('[data-column] [data-flush]')].map(element => ({element, words: element.innerHTML}));
  for (const {element} of inColumn) flush(element);
  for (const box of document.querySelectorAll('[data-bill]')) fitBox(box);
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
