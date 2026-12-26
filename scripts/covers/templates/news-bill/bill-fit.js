// The News Bill cover fit. Headlines are HTML text, one block per line, so every check that reads the page's words
// (the safe areas, the 160 px type measure, the carousel's headline match) sees them.
//
//   [data-bill]            an Anton bill. Each .ln line is scaled until its ink fills the box's width.
//     data-max             the tallest capital allowed, in px
//     data-min             the smallest capital allowed; a headline that needs less is refused
//     data-gap             px between lines
//     data-room            the height it may take, in px, when its box grows with it (a bill or flush slab text);
//                          "fill" for flush text is all its parent has left
//     data-tall            prefer more, taller lines: the box has a page to fill
//     data-same            every line takes the smallest line's size
//     data-wrap="n"        the box holds one .ln of running words; break it into at most n lines, each filling the
//                          measure where the words allow, cut where the sentence does
//   [data-fit]             slab text: start at this size and step down until it fits its box (data-min is the floor)
//     data-flush           set it as a justified column: the size (between data-min and data-fit) and the breaks at
//                          which every line, the last included, fills the measure with word spaces a reader does not
//                          notice. Words that cannot do that are set in balanced lines, centred (or as the
//                          attribute's own value says, "left"), never with one word on the last line.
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
  const HANGING = /(^|\s)(a|an|the|of|to|were|was|are|be|been|and|or|in|on|by|for|with|at|but|from|as|is|it|its|their|your|that|no\.?|not|only|mr\.?|mrs\.?|dr\.?|vs\.?)$/i;
  const setBill = (words, most, {width, height, gap, max, min, lean}) => {
    let best = null;
    const room = Number.isFinite(height) ? height : most * max + (most - 1) * gap;
    for (let count = 1; count <= Math.min(most, words.length); count++) {
      const gaps = gap * (count - 1);
      for (const lines of cuts(words, count)) {
        const full = lines.map(line => width / wide(line) * cap);
        let caps = full.map(c => Math.min(c, max));
        const tall = caps.reduce((a, b) => a + b, 0);
        if (Number.isFinite(height) && tall + gaps > height) caps = caps.map(c => c * (height - gaps) / tall);
        if (Math.min(...caps) + .01 < min) continue;
        const flush = Math.min(...caps.map((c, i) => c / full[i]));
        const used = Math.min(1, (caps.reduce((a, b) => a + b, 0) + gaps) / room);
        const body = lines.slice(0, -1);
        const score = used ** lean * Math.sqrt(caps.reduce((sum, c, i) => sum + c / full[i], 0) / count) + .6 * flush ** 4
          - .07 * body.filter(line => HANGING.test(line)).length
          - .10 * lines.filter(line => /[.!?:]\s/.test(line)).length
          + .04 * body.filter(line => /[.,!?:;]["\u201d\u2019]?$/.test(line)).length
          - .05 * Math.max(0, Math.max(...caps) / Math.min(...caps) - 1.9);
        if (!best || score > best.score) best = {score, lines};
      }
    }
    // Nothing reaches the floor: hand back the longest cut and let the floor check say so in words.
    return best ? best.lines : [...cuts(words, Math.min(most, words.length))].reduce((a, b) =>
      Math.max(...b.map(wide)) < Math.max(...a.map(wide)) ? b : a);
  };
  const bills = [];
  for (const box of document.querySelectorAll('[data-bill]')) {
    const width = box.clientWidth, room = Number(box.dataset.room), bounded = Boolean(box.style.height) || Boolean(room);
    const height = room || (bounded ? box.clientHeight : Infinity);
    const gap = Number(box.dataset.gap || 18), max = Number(box.dataset.max || 1e9), min = Number(box.dataset.min || 0);
    if (box.dataset.wrap) {
      const words = box.textContent.trim().split(GAPS);
      const chosen = setBill(words, Number(box.dataset.wrap), {width, height, gap, max, min, lean: 'tall' in box.dataset ? 1.6 : .7});
      box.replaceChildren(...chosen.map(line => Object.assign(document.createElement('span'), {className: 'ln', textContent: line})));
    }
    const lines = [...box.querySelectorAll('.ln')];
    const inks = lines.map(line => ink(line.textContent));
    let sizes = inks.map(m => Math.min(width / m.width, max / cap));
    if ('same' in box.dataset) sizes = sizes.map(() => Math.min(...sizes));
    // A box with a set height holds the whole bill: scale every line down together until it does.
    const gaps = gap * (lines.length - 1), tall = sizes.reduce((sum, size) => sum + size * cap, 0) + gaps;
    if (bounded && tall > height) sizes = sizes.map(size => size * (height - gaps) / (tall - gaps));
    const smallest = Math.min(...sizes) * cap;
    if (smallest + .01 < min) {
      throw new Error(`The headline is too long for this cover: its smallest line would be ${Math.round(smallest)} px tall and the floor is ${min} px`);
    }
    box.style.fontSize = Math.min(...sizes) + 'px';
    lines.forEach((line, i) => {
      const m = inks[i], size = sizes[i], capital = size * cap;
      // The line box is one capital tall. Move the glyphs so the capital's top meets the box's top and the first
      // glyph's ink starts at the left edge.
      const lift = capital - ((capital - (m.ascent + m.descent) * size) / 2 + m.ascent * size);
      // A comma or a Q hangs under its line: the next line starts clear of it.
      const clear = i ? Math.max(gap, inks[i - 1].down * sizes[i - 1] + gap * .45) : 0;
      Object.assign(line.style, {fontSize: size + 'px', height: capital + 'px', lineHeight: capital + 'px',
                                 marginTop: clear + 'px', top: lift + 'px', left: m.left * size + 'px'});
      bills.push({line, m, size, capital, lift});
    });
  }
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
  for (const element of document.querySelectorAll('[data-flush]')) flush(element);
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
  const photo = document.querySelector('.ph');
  if (photo) {
    const rect = photo.getBoundingClientRect();
    const [px, py] = getComputedStyle(photo).objectPosition.split(' ').map(v => parseFloat(v) / 100);
    const at = {x: rect.left + rect.width * px, y: rect.top + rect.height * py};
    bounds('subject', {left: at.x, right: at.x, top: at.y, bottom: at.y});
  }
  return regions;
}
window.coverReady = fitBill();
