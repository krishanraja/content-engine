// The News Bill cover fit. Headlines are HTML text, one block per line, so every check that reads the page's words
// (the safe areas, the 160 px type measure, the carousel's headline match) sees them.
//
//   [data-bill]            an Anton bill. Each .ln line is scaled until its ink fills the box's width.
//     data-max             the tallest capital allowed, in px
//     data-min             the smallest capital allowed; a headline that needs less is refused
//     data-gap             px between lines
//     data-same            every line takes the smallest line's size
//     data-wrap="n"        the box holds one .ln of running words; break it into at most n lines, balanced
//   [data-fit]             slab text: start at this size and step down until it fits its box (data-min is the floor)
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
  const balance = (words, count) => {
    // Every way to cut the words into `count` lines; keep the one whose longest line is shortest.
    let best = null;
    const cut = (from, left, lines) => {
      if (left === 1) {
        const all = [...lines, words.slice(from).join(' ')];
        const widest = Math.max(...all.map(line => ink(line).width));
        if (!best || widest < best.widest) best = {widest, lines: all};
        return;
      }
      for (let to = from + 1; to <= words.length - left + 1; to++) cut(to, left - 1, [...lines, words.slice(from, to).join(' ')]);
    };
    cut(0, count, []);
    return best;
  };
  const bills = [];
  for (const box of document.querySelectorAll('[data-bill]')) {
    const width = box.clientWidth, bounded = Boolean(box.style.height), height = bounded ? box.clientHeight : Infinity;
    const gap = Number(box.dataset.gap || 18), max = Number(box.dataset.max || 1e9), min = Number(box.dataset.min || 0);
    if (box.dataset.wrap) {
      const words = box.textContent.trim().split(/\s+/);
      let chosen = null;
      for (let count = 1; count <= Math.min(Number(box.dataset.wrap), words.length); count++) {
        const option = balance(words, count);
        // More lines only when they make the type bigger inside the box.
        const size = Math.min(width / option.widest, max / cap, (height - gap * (count - 1)) / count / cap);
        if (!chosen || size > chosen.size + .5) chosen = {size, lines: option.lines};
      }
      box.replaceChildren(...chosen.lines.map(line => Object.assign(document.createElement('span'), {className: 'ln', textContent: line})));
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
      Object.assign(line.style, {fontSize: size + 'px', height: capital + 'px', lineHeight: capital + 'px',
                                 marginTop: i ? gap + 'px' : '0', top: lift + 'px', left: m.left * size + 'px'});
      bills.push({line, m, size, capital, lift});
    });
  }
  for (const element of document.querySelectorAll('[data-fit]')) {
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
