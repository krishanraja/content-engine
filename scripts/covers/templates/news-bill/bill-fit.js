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
//     data-keep            it keeps its size, and the picture in its column takes only what it has to spare
//     data-hold            no line over data-max: one that would land past it is held there and its letters opened a hair
//     data-even            an inside slide's headline, centred. Every line meets both edges where any break of the words
//                          can. Where none can, one short line takes the mark of a company the headline names, and only
//                          while every other line meets both edges. Failing that, all the lines are one size about one
//                          centre. A line is never pushed to one side on its own
//     data-roomy           px of the page that must be left over before an even headline of one line gives way to two
//                          lines a quarter larger or more
//     data-tall            prefer more, taller lines: the box has a page to fill
//     data-steep           what each step costs by which the tallest line passes two and a half times the smallest, so one short
//                          word ("USE.") never stands as the loudest thing on a page it does not carry
//     data-alike           what each step costs by which the tallest line passes one and a half times the smallest, where a headline
//                          should read as one block
//     data-close           what it costs the last line to stand smaller than the lines over it: the end of a headline is
//                          its point, and set small it reads as what was left over
//     data-fewest          the fewest lines to break running words into, where there are that many words
//     data-use=".85"       the share of its room the words should reach, by more and larger lines, before they are left as they are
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
//     data-rest            words under a figure: they take the height it left in their [data-stack] column
//   [data-subject]         a photograph, and the box in it that must be seen (x, y, w, h in shares of the picture). data-at is a
//                          point the piece asked for (percentages), data-in the px of its
//                          room nothing of the subject may stand in (top, right, bottom, left), and data-zoom crops close round it
//   [data-cut]             an object cut out of its photograph (left, top, right and bottom of its own ink in the file, in px).
//                          It is drawn whole, as large as the px in data-in leave it and no larger than its file, on the foot
//                          of its box or, with data-mid, half way down
//   [data-marks]           the marks of a two-sheet page, in the box they are given: of every way to break them into rows, in their
//                          order, the one that draws them largest, uneven rows only where they are a third larger. A long wordmark stands half as tall as a symbol beside it, so
//                          none shouts. data-most is the tallest one may stand, data-gap the px between them, data-at the side they
//                          keep to, and data-spread sets a row out to both edges. Fitted once the words have their room
//   [data-region]          a block the safe areas are asked about under that name; on [data-marks], the name its marks go by
//   [data-button]          the round of the page (x, y, radius) a play button is laid over: nothing may stand under it
//   [data-logos]           a band of company marks. Each is measured by its own ink and all cover the same area; they
//                          stand in one row or two, whichever sets them larger, across the whole measure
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
  // Some browsers round each letter's width to a whole pixel at the size it is drawn (Chromium 151 on Linux does), so a line
  // measured at one size and drawn at another ends up to 4 px from its reported edge. bill.css turns that off for the page; here for the pen.
  const write = font => { pen.font = font; pen.textRendering = 'geometricPrecision'; };
  const ink = words => {
    const text = words.toUpperCase();
    write(face);
    const m = pen.measureText(text);
    const x0 = 40 + Math.ceil(Math.max(0, m.actualBoundingBoxLeft)), y0 = Math.ceil(SCAN * 1.4);
    sheet.width = Math.ceil(x0 + m.width + Math.max(0, m.actualBoundingBoxRight - m.width) + 80);
    sheet.height = Math.ceil(SCAN * 2);
    write(face);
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
      write(face);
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
  const HANGING = /(^|\s)(a|an|the|of|to|were|was|are|be|been|and|or|in|on|by|for|with|at|but|from|as|is|it|its|their|your|that|no\.?|not|only|mr\.?|mrs\.?|dr\.?|vs\.?|since|per|than|into|via|about)$/i;
  const SMALL = /^["\u201c\u2018(]*(i|we|you|he|she|they|this|these|those|there|who|what|when|where|why|how|if|so|then|now|even|every|all|some|most|many|one|two|three|after|before|until|while|because|will|would|can|could|should|do|does|did|has|have|had|here|just|still|our|my|his|her|meet|stop|ask|copy|say|tell|make|use|read|see|try|get|let)$/i;
  // A number and its unit are one word to a reader ("8 months", "$2.7 billion"), and a number belongs with the thing it
  // counts. A year stands by itself.
  const COUNT = /^["\u201c\u2018(]*[$\u00a3\u20ac]?\d[\d,]*(\.\d+)?[kmb]?$/i, YEAR = /^(19|20)\d\d$/;
  const UNIT = /^(thousand|million|billion|trillion|bn|percent|per|%|seconds?|minutes?|hours?|days?|weeks?|months?|years?|times|january|february|march|april|may|june|july|august|september|october|november|december)\b/i;
  const counts = word => COUNT.test(word) && !YEAR.test(word);
  const united = (word, next) => counts(word) && UNIT.test(next);
  // A name and its number are one name: "Gemini 4", "Claude 5". A year after a name stands by itself.
  const edition = (word, next) => /^["\u201c\u2018(]*\p{Lu}[\p{L}\d-]*$/u.test(word) && !HANGING.test(word) && /^\d+(\.\d+)?\b/.test(next) && !YEAR.test(next.replace(/\W+$/, ''));
  // A label and its letter or number are one name too: "Series B", "Plan A", "Phase 2".
  const LABEL = /^["\u201c\u2018(]*(series|class|grade|type|plan|phase|section|part|group|level|tier|stage|round|chapter|page|figure|exhibit|appendix|schedule|article|title|route|gate|version|model|vitamin|generation|gen)$/i;
  const labelled = (word, next) => LABEL.test(word) && /^([A-Z]|\d{1,3}|[IVX]{1,4})\b/.test(next) && !/^[A-Z]['\u2019]/.test(next);
  const NAMED = /^["\u201c\u2018(]*\p{Lu}[\p{L}\d'\u2019.&-]*$/u, STOPS = /[.,!?:;]["\u201d\u2019)]?$/;
  // The one rule of what a line break may not part, for covers, slides and plain text alike: 2 for a number and its unit, a name
  // and its number, or a label and its letter; 1 for two words of a name ("Claude Duet", "Sam Altman"); 0 for anything else. Words
  // that all open on a capital say nothing about which of them are names.
  const oneThing = (words, at) => {
    const word = words[at - 1] || '', next = words[at] || '';
    if (STOPS.test(word)) return 0;
    if (united(word, next) || edition(word, next) || labelled(word, next)) return 2;
    const plain = words.filter(w => /\p{L}/u.test(w)), capitals = plain.filter(w => /^["\u201c\u2018(]*\p{Lu}/u.test(w)).length;
    return NAMED.test(word) && /^["\u201c\u2018(]*\p{Lu}\p{Ll}/u.test(next) && !HANGING.test(word) && !SMALL.test(word) && capitals <= .8 * plain.length ? 1 : 0;
  };
  // The most that any break in these lines parts.
  const partsOf = lines => {
    const words = lines.join(' ').split(GAPS);
    let at = 0;
    return lines.slice(0, -1).map(line => oneThing(words, at += line.split(GAPS).length));
  };
  const TORN = [0, .35, 1.5];   // what each costs a headline's break
  const SNAP = .9, SHORT = .74;
  const FILLS = .6;   // the least of its room's height or width that an object stands in
  // The room between two lines: the gap, or enough for what hangs under the upper one. A comma's tail over a letter
  // reads as an accent on it at phone size, so a line that ends in one has 11 px more.
  // An accent on the lower line ("NESTL\u00c9", "CITRO\u00cbN") stands above its capitals, so the room is the accent's own height more.
  const between = (gap, down, words, rise = 0) => Math.max(gap, down + rise + gap * (/[$]/.test(words) ? .8 : .45)) + (/[,;]["\u201d\u2019]?$/.test(words) ? 11 : 0);
  // How far a line's ink stands over its capitals, as a share of them, or 0: a round letter's overshoot is no accent.
  const accent = up => up > cap * 1.05 ? up / cap - 1 : 0;
  const rises = new Map();
  const riseOf = words => {
    if (!rises.has(words)) { write(face); rises.set(words, accent(pen.measureText(words.toUpperCase()).actualBoundingBoxAscent / SCAN)); }
    return rises.get(words);
  };
  // What hangs under a last line that carries a cedilla or an ogonek. A comma or a dollar sign has its own rule (data-under).
  const tails = words => /[\u0326-\u0328]/.test(words.toUpperCase().normalize('NFD'));
  // The room these lines need between them and over the first, whatever their capitals come to.
  const roomFor = (lines, gap) => {
    const up = lines.map(riseOf), plain = lines.slice(0, -1).reduce((sum, line) => sum + between(gap, 0, line), 0);
    if (!up.some(Boolean)) return {plain, up: 0, at: () => plain};
    return {plain, up: up.reduce((a, b) => a + b, 0), at: caps => caps.reduce((sum, c, i) => sum + (i ? between(gap, 0, lines[i - 1], up[i] * c) : up[0] * c), 0)};
  };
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
  const setBill = (words, most, {width, height, gap, max, min, lean, least = 0, even = false, snap = SNAP, one = 1, fewest = 1, steep = 0, close = 0, alike = 0}) => {
    let best = null, landed = null;   // landed: every line reaches 92% of the measure or more
    const room = Number.isFinite(height) ? height : most * max + (most - 1) * gap;
    for (let count = fewest; count <= Math.min(most, words.length); count++) {
      for (const lines of cuts(words, count)) {
        const full = lines.map(line => width / wide(line) * cap);
        const body = lines.slice(0, -1);
        const need = roomFor(lines, gap), caps = level(full, count === 1 ? max * one : max, height, need.at, snap), gaps = need.at(caps);
        if (Math.min(...caps) + .01 < min) continue;
        const flush = Math.min(...caps.map((c, i) => c / full[i])), torn = partsOf(lines);
        if (flush < least) continue;
        const used = Math.min(1, (caps.reduce((a, b) => a + b, 0) + gaps) / room);
        // A break where the sentence breaks wins while every line stays above its floor and fills the page.
        const sense = flush >= .7 && body.some(line => /[.,!?:;]["\u201d\u2019]?$/.test(line)) ? .3 : 0;
        const score = used ** lean * Math.sqrt(caps.reduce((sum, c, i) => sum + c / full[i], 0) / count) + .6 * flush ** 4
          - .07 * body.filter(line => HANGING.test(line)).length
          - .5 * body.filter(line => PARTED.test(line)).length - torn.reduce((sum, one) => sum + TORN[one], 0) + sense + (even && count > 1 && flush >= .947 ? .5 : 0)
          - .10 * lines.filter(line => /[.!?:]\s/.test(line)).length
          - .05 * Math.max(0, Math.max(...caps) / Math.min(...caps) - 1.9) - steep * Math.max(0, Math.max(...caps) / Math.min(...caps) - 2.5) - alike * Math.max(0, Math.max(...caps) / Math.min(...caps) - 1.5)
          - (close && count > 1 ? close * Math.max(0, caps.slice(0, -1).reduce((a, b) => a + b, 0) / (count - 1) / caps.at(-1) - 1.1) : 0);
        if (!best || score > best.score) best = {score, lines};
        // Among breaks whose lines all land, the fewer lines win: two full lines read faster than three. A cover's own
        // headline never comes down to one line for it: a cover needs the size.
        const flat = score - (even ? .3 : 0) * (count - 1);
        if (flush >= .92 && (even || count > 1) && (!landed || flat > landed.score)) landed = {score: flat, lines};
      }
    }
    if (landed && !close && !landed.lines.slice(0, -1).some(line => PARTED.test(line)) && !partsOf(landed.lines).some(Boolean)) return landed.lines;
    // Nothing reaches the floor: hand back the longest cut and let the floor check say so in words.
    if (!best && least) return null;
    return best ? best.lines : [...cuts(words, Math.min(most, words.length))].reduce((a, b) =>
      Math.max(...b.map(wide)) < Math.max(...a.map(wide)) ? b : a);
  };
  // How a break reads: what it costs to stop a line at a word the next line needs, or between a number and what it counts.
  const reads = lines => lines.slice(0, -1).reduce((sum, line, i) => {
    return sum - (counts(line.split(/\s/).at(-1)) ? .12 : 0) - (HANGING.test(line) ? .07 : 0)
      + (/[.!?:;]["\u201d\u2019]?$/.test(line) ? .2 : /,["\u201d\u2019]?$/.test(line) ? .08 : 0);
  }, -.10 * lines.filter(line => /[.!?:]\s/.test(line)).length - partsOf(lines).reduce((sum, one) => sum + TORN[one], 0));
  // An inside slide's headline (data-even): the break, and how its lines stand. `land`: every line meets both edges.
  // `beside`: one line stops short, every other meets both, and the named company's mark fills the rest of the short one.
  // `stack`: one size, one centre.
  const ALONGSIDE = .055, LEAST_MARK = .4;   // the room before a company's mark, and the least of its line's height it may be
  const LEAST_PRINT = 35 / 1080;   // the smallest lettering inside a mark, as a share of the page's width: the deck check's own floor
  const setEven = (words, most, {width, height, gap, max, min, snap, one, fewest = 1}, shape, legible = 0) => {
    const best = {};
    const keep = (how, score, lines) => { if (!best[how] || score > best[how].score) best[how] = {how, score, lines}; };
    for (let count = fewest; count <= Math.min(most, words.length); count++) {
      for (const lines of cuts(words, count)) {
        const full = lines.map(line => width / wide(line) * cap), top = count === 1 ? max * one : max;
        const need = roomFor(lines, gap), caps = level(full, top, height, need.at, snap), gaps = need.at(caps), fill = caps.map((c, i) => c / full[i]);
        const parted = lines.slice(0, -1).filter(line => PARTED.test(line)), sense = reads(lines) - .3 * parted.length;
        const tall = Math.min(1, (caps.reduce((a, b) => a + b, 0) + gaps) / (2 * max));
        const step = .05 * Math.max(0, Math.max(...caps) / Math.min(...caps) - 1.9);
        if (Math.min(...caps) + .01 >= min) {
          const short = fill.map((f, i) => f < .985 ? i : -1).filter(i => i >= 0);
          if (!short.length) keep(parted.length ? 'forced' : 'land', tall - .1 * (count - 1) + sense - step, lines);
          else if (shape && short.length === 1 && !parted.length) {
            const f = fill[short[0]], room = (1 - f) * width - Math.max(36, width * ALONGSIDE);
            if (f <= SHORT + .01 && room / shape >= LEAST_MARK * caps[short[0]] && Math.min(caps[short[0]], room / shape) >= legible) keep('beside', tall - .1 * (count - 1) + sense - step + .2 * f, lines);
          }
        }
        const same = Math.min(...full.map(c => c * snap <= top ? c : top), Number.isFinite(height) ? (height - need.plain) / (count + need.up) : Infinity);
        if (same + .01 < min) continue;
        const wides = full.map(c => same / c);
        keep('stack', .5 * Math.min(1, (same * count + gaps) / (2 * max)) + Math.max(...wides) + .7 * Math.min(...wides) / Math.max(...wides) - .1 * count + sense, lines);
      }
    }
    return best.land || best.beside || (best.forced && (!best.stack || best.forced.score > .55) ? best.forced : null) || best.stack || null;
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
  // The height of the smallest line of lettering in a mark, or 0: six or more separate shapes of one height, side by side.
  const lettering = (data, w, h) => {
    const seen = new Uint8Array(w * h), shapes = [];
    for (let start = 0; start < w * h; start++) {
      if (seen[start] || data[start * 4 + 3] < 128) continue;
      const queue = [start], box = {l: w, r: 0, t: h, b: 0};
      seen[start] = 1;
      while (queue.length) {
        const at = queue.pop(), x = at % w, y = (at - x) / w;
        box.l = Math.min(box.l, x); box.r = Math.max(box.r, x); box.t = Math.min(box.t, y); box.b = Math.max(box.b, y);
        for (const [nx, ny] of [[x - 1, y], [x + 1, y], [x, y - 1], [x, y + 1]]) {
          const next = ny * w + nx;
          if (nx >= 0 && ny >= 0 && nx < w && ny < h && !seen[next] && data[next * 4 + 3] >= 128) { seen[next] = 1; queue.push(next); }
        }
      }
      const tall = box.b + 1 - box.t;
      if (tall >= 4 && box.r + 1 - box.l <= 2 * tall) shapes.push({...box, tall});
    }
    let least = 0;
    for (const one of shapes) {
      const line = shapes.filter(s => Math.abs(s.tall - one.tall) <= .2 * one.tall && Math.abs(s.t + s.b - one.t - one.b) <= .3 * one.tall).sort((a, b) => a.l - b.l);
      const run = line.filter((s, i) => i === 0 || s.l - line[i - 1].r <= 1.5 * one.tall);
      if (run.length >= 6 && run.length === line.length && (!least || one.tall < least)) least = one.tall;
    }
    return least;
  };
  // What a mark holds inside its own outline and loses when only that outline is drawn in one ink: letters or a glyph set
  // in a second colour on a filled shape. It is a part of the file that a sharp change of colour cuts off from the rest,
  // and that hardly touches the clear ground. A four-coloured G keeps its whole shape: each of its parts makes the outline.
  const lostInside = (data, w, h) => {
    const solid = at => data[at * 4 + 3] >= 200, part = new Int32Array(w * h), parts = [null];
    const near = (a, b) => Math.max(Math.abs(data[a * 4] - data[b * 4]), Math.abs(data[a * 4 + 1] - data[b * 4 + 1]), Math.abs(data[a * 4 + 2] - data[b * 4 + 2])) <= 16;
    let ink = 0;
    for (let start = 0; start < w * h; start++) {
      if (part[start] || !solid(start)) continue;
      const queue = [start], own = parts.length, one = {size: 0, edge: 0, clear: 0};
      parts.push(one); part[start] = own;
      while (queue.length) {
        const at = queue.pop(), x = at % w, y = (at - x) / w;
        one.size++; ink++;
        for (const [dx, dy] of [[-1, 0], [1, 0], [0, -1], [0, 1]]) {
          const nx = x + dx, ny = y + dy, next = ny * w + nx, inside = nx >= 0 && ny >= 0 && nx < w && ny < h;
          if (inside && solid(next) && near(at, next)) { if (!part[next]) { part[next] = own; queue.push(next); } continue; }
          one.edge++;
          // Three px on, past the soft edge a curve is drawn with, is the clear ground or the end of the file.
          const fx = x + 3 * dx, fy = y + 3 * dy;
          if (fx < 0 || fy < 0 || fx >= w || fy >= h || data[(fy * w + fx) * 4 + 3] < 128) one.clear++;
        }
      }
    }
    return parts.slice(1).filter(one => one.size >= 40 && one.clear < .2 * one.edge).reduce((sum, one) => sum + one.size, 0) / (ink || 1);
  };
  // Words that do not fit at their smallest size: which field they are, how long, and how many characters the room holds.
  const tooLong = (element, size, over) => {
    const length = element.innerText.trim().replace(/\s+/g, ' ').length;
    return new Error(`The ${element.dataset.field || 'words'} overflows at the smallest size (${size} px): it is ${length} characters and there is room for about ${Math.floor(length / over / 5) * 5}`);
  };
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
    let left = w, right = -1, top = h, bottom = -1, filled = 0;
    for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) if (data[(y * w + x) * 4 + 3] >= 128) {
      filled++;
      left = Math.min(left, x); right = Math.max(right, x); top = Math.min(top, y); bottom = Math.max(bottom, y);
    }
    if (right < 0) throw new Error(`${element.getAttribute('aria-label')}'s logo file has nothing in it to draw`);
    // Only the file's shape is drawn, in one ink. A mark on a ground of its own (a photograph of it, a coloured tile) is all shape.
    if (filled / ((right + 1 - left) * (bottom + 1 - top)) > .97) throw new Error(`${element.getAttribute('aria-label')}'s logo file is one solid block: it has a background of its own, and only its shape is drawn. Use a file with a clear ground`);
    // The company's own one-colour file, or its symbol alone, is the cure: nothing here redraws a mark.
    if (lostInside(data, w, h) > .004) throw new Error(`${element.getAttribute('aria-label')}'s logo file sets a second colour inside its own shape, and only the shape is drawn, in one ink: what is inside would be lost and the mark would print blank. Use the company's one-colour file`);
    const print = lettering(data, w, h);
    // The least height it can be drawn at and still be read, or none when it holds no lettering.
    marks.set(element, {w, h, left, top, width: right + 1 - left, height: bottom + 1 - top, legible: print ? LEAST_PRINT * document.documentElement.clientWidth * (bottom + 1 - top) / print : 0});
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
    const tallest = Number(band.dataset.most) || (set.length === 1 ? 400 : 300);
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
    // One level row reads as one line-up. Two rows only where they set the marks half as large again, for two take twice the
    // height and the headline is given its own first; of two that do, the more even split.
    const best = options.slice(1).reduce((kept, one) => one.least > kept.least * (kept === options[0] ? 1.5 : 1.02) ? one : kept, options[0]);
    const pads = vertical(getComputedStyle(band));
    band.dataset.like = Math.round(best.height + pads);
    band.dataset.give = Math.round(best.height * .7 + pads);
    band.dataset.spare = Math.round(best.height * (set.length === 1 ? .5 : .7) + pads);   // the headline has its width first
    return {band, set, shape, best, pads, LEAD, GAP};
  });
  const setBands = () => {
    for (const {band, set, shape, best, pads, LEAD, GAP} of bands) {
      const height = Math.max(Number(band.dataset.spare), Math.min(Number(band.dataset.like), columnRoom(band, 'give')));
      let k = (height - pads - LEAD * (best.rows.length - 1)) / (best.height - LEAD * (best.rows.length - 1));
      // A company's name in letters, and marks in a row, are type to the deck check: where the headline is held under the cover's, so is it.
      const held = document.querySelector('[data-bill][data-hold]');
      if (held) best.rows.forEach((row, r) => { for (const i of row) if (shape[i] > 1.6 || row.length > 1) k = Math.min(k, Number(held.dataset.max) / (best.units[r] * shape[i] ** -.5)); });
      const across = band.clientWidth - parseFloat(getComputedStyle(band).paddingLeft) - parseFloat(getComputedStyle(band).paddingRight);
      const apart = (row, r) => row.length !== 2 || best.rows.length > 1 ? GAP
        : Math.max(GAP, Math.min(1.5 * GAP, across - row.reduce((sum, i) => sum + best.units[r] * k * shape[i] ** .5, 0)));
      band.replaceChildren(...best.rows.map((row, r) => {
        const line = document.createElement('div');
        // Three marks or more meet both edges. Two that do not fill the row stand together on the centre: at the far margins they read as strays.
        line.style.cssText = `display:flex;align-items:center;justify-content:${best.rows.length === 1 && row.length > 2 ? 'space-between' : 'center'};gap:${apart(row, r)}px;margin-top:${r ? LEAD : 0}px`;
        for (const i of row) { drawMark(set[i], best.units[r] * k * shape[i] ** .5); line.append(set[i]); }
        return line;
      }));
      band.style.flex = '0 0 auto';
    }
  };
  const LONG_MARK = 2, BESIDE_SYMBOL = .52;
  const standMarks = () => {
    for (const box of document.querySelectorAll('[data-marks]')) {
      const set = [...box.children], shape = set.map(e => marks.get(e).width / marks.get(e).height), W = box.clientWidth, H = box.clientHeight;
      const gap = Number(box.dataset.gap || 44), most = Math.min(H, Number(box.dataset.most || H));
      const ways = function* (from = 0) {
        if (from === set.length) { yield []; return; }
        for (let to = from + 1; to <= set.length; to++) for (const rest of ways(to)) yield [set.slice(from, to).map((_, i) => from + i), ...rest];
      };
      const at = (rows, h) => {
        const tall = rows.map(row => row.map(i => Math.min(h * (set.length > 1 && shape[i] > LONG_MARK ? BESIDE_SYMBOL : 1), row.length === 1 ? W / shape[i] : Infinity)));
        const wide = Math.max(...rows.map((row, r) => row.reduce((sum, i, n) => sum + tall[r][n] * shape[i], gap * (row.length - 1))));
        const high = tall.reduce((sum, row) => sum + Math.max(...row), gap * (rows.length - 1));
        return wide <= W + .5 && high <= H + .5 ? tall : null;
      };
      let best = null;
      for (const rows of ways()) {
        let low = 0, up = most;
        for (let i = 0; i < 30; i++) { const mid = (low + up) / 2; if (at(rows, mid)) low = mid; else up = mid; }
        const tall = low > 8 && at(rows, low);
        // The smallest mark is what a reader loses first, so the way that keeps it largest wins, and one row wins a draw.
        const score = tall && Math.min(...rows.flatMap((row, r) => row.map((i, n) => tall[r][n] * shape[i] ** .5))) * (rows.length === 1 ? 1.04 : 1) * (new Set(rows.map(row => row.length)).size > 1 ? .75 : 1);
        if (tall && (!best || score > best.score)) best = {rows, tall, score};
      }
      if (!best) throw new Error('The company marks have no room beside these words');
      const side = {left: 'flex-start', right: 'flex-end'}[box.dataset.at] || 'center';
      Object.assign(box.style, {display: 'flex', flexDirection: 'column', justifyContent: 'center', gap: gap + 'px'});
      box.replaceChildren(...best.rows.map((row, r) => {
        const line = document.createElement('div');
        line.style.cssText = `display:flex;flex:none;align-items:center;gap:${gap}px;justify-content:${'spread' in box.dataset && row.length > 2 ? 'space-between' : side}`;
        row.forEach((i, n) => {
          if (best.tall[r][n] < marks.get(set[i]).legible) throw new Error(`${set[i].getAttribute('aria-label')}'s mark would be too small to read here: choose fewer marks in image_led.logo_names, or its symbol`);
          drawMark(set[i], best.tall[r][n] * shape[i]);
          line.append(set[i]);
        });
        return line;
      }));
      for (const element of set) bounds(box.dataset.region || 'mark', element.getBoundingClientRect());
    }
  };
  // Figures are never tracked: a point pulled into the digit after it reads as part of it. Words are measured with their
  // figures already so, or a line that fitted would run over once they are opened.
  const FIGURE = /([$\u00a3\u20ac]?\d[\d.,]*\d|\d)/;
  const untrack = root => {
    const figures = document.createTreeWalker(root, NodeFilter.SHOW_TEXT), digits = [];
    while (figures.nextNode()) if (/\d/.test(figures.currentNode.data) && !figures.currentNode.parentElement.closest('script,style,svg,.fg,[data-bill]')) digits.push(figures.currentNode);
    for (const node of digits) {
      const whole = document.createElement('span');   // one run: loose pieces in a flex row lose the spaces between them
      whole.append(...node.data.split(FIGURE).filter(Boolean).map(part =>
        /\d/.test(part) ? Object.assign(document.createElement('span'), {className: 'fg', textContent: part}) : part));
      node.replaceWith(whole);
    }
  };
  // A date is one thing to a reader: "13 October / 2026" on two lines strands its year.
  const MONTH = '(?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|june?|july?|aug(?:ust)?|sept?(?:ember)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)\\.?';
  const DATED = new RegExp(`\\b(?:\\d{1,2}(?:st|nd|rd|th)? ${MONTH}(?:,? \\d{4})?|${MONTH} \\d{1,2}(?:st|nd|rd|th)?(?:,? \\d{4})?|${MONTH} \\d{4})\\b`, 'gi');
  const keepDates = root => {
    const walk = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
    while (walk.nextNode()) {
      const node = walk.currentNode;
      if (!node.parentElement.closest('script,style,svg,[data-bill]')) node.data = node.data.replace(DATED, date => date.replace(/ /g, '\u00a0'));
    }
  };
  keepDates(document.body);
  // Every letter is one the page's own faces hold. A character they lack is drawn by whatever face the machine has: another
  // hand in the middle of a word, and another one again on the next machine.
  const spelled = () => {
    const seen = new Map(), S = 48;
    const drawn = (font, letter) => {
      sheet.width = sheet.height = S * 2;
      write(font);
      pen.fillText(letter, S / 2, S * 1.4);
      return pen.getImageData(0, 0, S * 2, S * 2).data.join();
    };
    const walk = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
    while (walk.nextNode()) {
      const parent = walk.currentNode.parentElement;
      if (parent.closest('script,style,svg')) continue;
      const own = getComputedStyle(parent), family = own.fontFamily.split(',')[0], field = parent.closest('[data-field]')?.dataset.field;
      const said = parent.closest('[data-bill]') || own.textTransform === 'uppercase' ? walk.currentNode.data.toUpperCase() : walk.currentNode.data;
      for (const letter of new Intl.Segmenter('en', {granularity: 'grapheme'}).segment(said)) {
        const key = family + letter.segment;
        if (/^[\s\u200b-\u200d\u2060\ufeff\u00ad]*$/.test(letter.segment) || seen.has(key)) continue;
        seen.set(key, true);
        if (['serif', 'sans-serif'].every(other => drawn(`${S}px ${family}, ${other}`, letter.segment) === drawn(`${S}px ${other}`, letter.segment)))
          throw new Error(`${family.replace(/"/g, '')} has no "${letter.segment}" (in the ${field || 'words'}, "${said.trim().slice(0, 40)}"), so the page would borrow it from another face: write it in letters the face has`);
      }
    }
  };
  spelled();
  const bills = [];
  const sizesOf = box => {
    const number = (key, other) => box.dataset[key] === undefined ? other : Number(box.dataset[key]);
    return {width: box.clientWidth, gap: number('gap', 18), max: number('max', 1e9), min: number('min', 0), least: number('least', 0),
            lean: 'tall' in box.dataset ? 1.6 : .7, steep: number('steep', 0), alike: number('alike', 0), close: number('close', 0), fewest: number('fewest', 1), one: 'hold' in box.dataset ? 1 : number('one', 1), even: 'even' in box.dataset, hold: 'hold' in box.dataset,
            // A headline that should meet both edges may go further over its cap to do it, unless the deck holds it there.
            snap: number('snap', 'even' in box.dataset ? 'hold' in box.dataset ? .94 : .78 : SNAP),
            beside: box.dataset.beside && document.getElementById(box.dataset.beside), column: box.dataset.room === 'column'};
  };
  // The capitals of these lines in this height, and the room between them.
  // The first of `clears` is what an accent on the first line takes over it.
  const clearsOf = (rows, inks, caps, gap) => caps.map((c, i) => i ? between(gap, inks[i - 1].down * caps[i - 1] / cap, rows[i - 1], accent(inks[i].up) * c)
    : accent(inks[0].up) * c);
  const measured = (rows, height, {width, gap, max, snap, one, hold}, share, same) => {
    const inks = rows.map(ink), full = inks.map(m => width / m.width * cap), top = rows.length === 1 ? max * one : max;
    if (tails(rows.at(-1))) height -= inks.at(-1).down / cap * Math.min(top, full.at(-1));
    // Lines of one size stand a like distance apart: a comma's tail opens every gap, and not its own alone.
    const clears = caps => {
      const own = clearsOf(rows, inks, caps, gap), most = Math.max(0, ...own.slice(1));
      return same ? own.map((room, i) => i ? Math.max(room, .85 * most) : room) : own;
    };
    let caps = level(full, top, height, c => clears(c).reduce((a, b) => a + b, 0), snap);
    if (share) {
      // The line that takes the companion leaves it room: the others are set as they were.
      const kept = caps.reduce((low, c, i) => c / full[i] < caps[low] / full[low] ? i : low, 0);
      const rest = level(full.filter((_, i) => i !== kept), top, Infinity, () => 0, snap);
      const spare = height - rest.reduce((a, b) => a + b, 0) - rows.slice(1).reduce((sum, _, i) => sum + between(gap, inks[i].down * full[i] / cap, rows[i], accent(inks[i + 1].up) * full[i + 1]), 0);
      const own = Math.min(full[kept] * share, top, Math.max(spare, caps[kept]));
      caps = rest.slice();
      caps.splice(kept, 0, own);
    }
    if (same) {
      const least = Math.min(...caps);
      caps = caps.map(() => least);
      // One size: the gaps are what the lines under it need, so the size is the largest at which all of them stand.
      if (Number.isFinite(height)) while (caps[0] > 1 && caps.reduce((a, b) => a + b, 0) + clears(caps).reduce((a, b) => a + b, 0) > height + .5) caps = caps.map(c => c - 1);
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
    return {rows, inks, full, caps, clears: clears(caps), fill: caps.map((c, i) => c / full[i])};
  };
  // Lines that stop short of the measure without meaning to.
  const nearly = (set, about) => set.fill.map(f => set.rows.length > 1 && f > SHORT + .01 && f < (about.even ? .99 : about.snap));
  // How far what hangs under a bill's last line reaches past the room the page keeps there, with 16 px to spare.
  const hangs = (box, set) => box.dataset.under ? Math.max(0, Math.round(set.inks.at(-1).down * set.caps.at(-1) / cap + 16 - Number(box.dataset.under))) : 0;
  // How a bill is set, without touching the page: its own breaks while they stand, then the same words over more lines.
  // Null when nothing here is tall enough; the smallest capital it came to is kept for the refusal.
  const plan = (box, stage, tried) => {
    const about = sizesOf(box), {min, least, beside, column} = about;
    const height = column ? columnRoom(box, stage) : Number(box.dataset.room) || (box.style.height ? box.clientHeight : Infinity);
    let rows = [...box.querySelectorAll('.ln')].map(line => line.textContent.trim());
    const words = rows.join(' ').split(GAPS), spread = {...about, height};
    if (about.even) {
      const drawn = beside && marks.has(beside) && marks.get(beside), shape = drawn && drawn.width / drawn.height;
      const most = Number(box.dataset.wrap || 3);
      // The breaks are chosen from the lines' widths. What hangs under a line is known only once it is drawn, and can take
      // the few px a line needed to land: the choice is then made again in the height that is left.
      let found = null;
      const drawnWith = {...about, snap: about.snap - .02};   // a line's ink is a hair narrower than the width it was chosen by
      for (let room = height, turn = 0; turn < 6; turn++, room -= 8) {
        found = setEven(words, most, {...spread, height: room}, shape, drawn?.legible) || column && setEven(words, 4, {...spread, height: room}, shape, drawn?.legible);
        if (!found || found.how === 'stack' || !Number.isFinite(height)) break;
        if (measured(found.lines, height, drawnWith).fill.filter(f => f < .985).length <= (found.how === 'beside' ? 1 : 0)) break;
      }
      // One line on both edges is the smallest the words can be, and two are smaller than three. Where the page has
      // data-roomy px to spare, one line more, a quarter larger or better, takes its place (data-larger: what two lines need instead).
      for (let more = 2; found && more <= most && found.lines.length === more - 1 && box.dataset.roomy; more++) {
        const two = setEven(words, more, {...spread, fewest: more}, null), set = two && measured(two.lines, height, about, 0, two.how === 'stack');
        const used = set ? set.caps.reduce((a, b) => a + b, 0) + set.clears.reduce((a, b) => a + b, 0) : Infinity;
        if (used + Number(box.dataset.roomy) <= height && Math.min(...set.caps) >= (more === 2 && Number(box.dataset.larger) || 1.25) * Math.min(...measured(found.lines, height, drawnWith, 0, found.how === 'stack').caps)) found = two;
      }
      const set = measured(found ? found.lines : [...cuts(words, Math.min(most, words.length))].reduce((a, b) =>
        Math.max(...b.map(wide)) < Math.max(...a.map(wide)) ? b : a), height, drawnWith, 0, !found || found.how === 'stack');
      tried.push({smallest: Math.min(...set.caps), rows: set.rows, fill: set.fill});
      if (!found || Math.min(...set.caps) + .01 < min) return null;
      box.dataset.how = found.how;
      return {box, about, height, set, stage, how: found.how, near: found.how === 'stack' ? 2 : found.how === 'forced' ? 1 : 0};
    }
    // Several .ln already are the breaks the piece fixed itself (image_led.breaks): they are kept.
    if (box.dataset.wrap && rows.length === 1) rows = setBill(words, Number(box.dataset.wrap), {...spread, least: 0, fewest: Math.min(about.fewest, words.length)});
    const breaks = most => setBill(words, most, {...spread, least}) || beside && setBill(words, most, {...spread, least: .5});
    const stands = set => Math.min(...set.caps) + .01 >= min && set.fill.filter(f => f < least).length <= (beside ? 1 : 0);
    // A tall page's headline that the piece wrote on one line takes two or three wherever they stand: the page has the height.
    if (column && rows.length === 1 && words.length > 1 && box.classList.contains('hl')) {
      const taller = setBill(words, 3, {...spread, least: Math.max(least, .92), fewest: 2});
      if (taller && stands(measured(taller, height, about))) rows = taller;
    }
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
    // A carousel cover's first line of two short words stands so tall that the deck check no longer reads it as type, and
    // finds the cover's headline a line too low. It is set plainly short, with the company's mark beside it where one is named.
    if (box.dataset.first && set.rows.length > 1 && set.caps[0] > Number(box.dataset.first)) {
      set.caps[0] = Math.min(Number(box.dataset.first), SHORT * set.full[0]);
      set.fill[0] = set.caps[0] / set.full[0];
      set.clears = clearsOf(set.rows, set.inks, set.caps, about.gap);
    }
    // A set height holds the bill and what hangs under it.
    const tail = column ? 0 : hangs(box, set), used = set.caps.reduce((a, b) => a + b, 0) + set.clears.reduce((a, b) => a + b, 0);
    if (tail && used + tail > height) set = measured(set.rows, height - tail, about);
    // A cover's headline given in lines comes down to one only when nothing else stands: a cover needs the size, and a
    // short line can be set plainly short instead.
    const shrunk = !about.even && set.rows.length === 1 && box.querySelectorAll('.ln').length > 1;
    return {box, about, height, set, stage, near: nearly(set, about).filter(Boolean).length + (shrunk ? 2 : 0)};
  };
  const refuse = (box, tried) => {
    const {min, least} = sizesOf(box), tall = Math.max(...tried.map(t => t.smallest)), what = box.classList.contains('hl') ? 'headline' : 'figure';
    if (tall + .01 < min) throw new Error(`The ${what} is too long for this cover: its smallest line would be ${Math.round(tall)} px tall and the floor is ${min} px`);
    const {rows, fill} = tried[0], short = fill.indexOf(Math.min(...fill));
    throw new Error(`"${rows[short]}" fills ${Math.floor(fill[short] * 100)}% of the width and the least is ${Math.round(least * 100)}%: `
      + `use a longer ${what}, or name the company whose mark stands beside it in image_led.logo_names`);
  };
  const STAGES = ['like', 'give', 'spare'];
  const planned = (box, tried) => {
    let first = null;
    // A cover's headline or figure keeps its size, and the picture takes what it has to spare: the picture's larger room is
    // given only where every line stands as tall in what that leaves.
    if ('keep' in box.dataset) {
      const [large, own] = ['like', 'give'].map(stage => plan(box, stage, []));
      if (large && own && !large.near && large.set.rows.length === own.set.rows.length && large.set.caps.every((c, i) => c >= .96 * own.set.caps[i])) return large;
    }
    for (const stage of box.dataset.room !== 'column' ? [STAGES[1]] : 'keep' in box.dataset ? STAGES.slice(1) : STAGES) {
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
      set.clears = clearsOf(set.rows, set.inks, set.caps, about.gap);
    }
    const lowest = Math.min(...set.fill), mark = beside && marks.has(beside);
    let companion = beside && lowest < (mark ? SHORT + .01 : least) ? beside : null;
    if (about.even && found.how !== 'beside') companion = null;
    if (companion && mark) {
      // A company's mark much smaller than the figure beside it reads as a scrap: it is left out, and the receipt says so.
      const i = set.fill.indexOf(lowest), {width: w, height: h, legible} = marks.get(beside), share = set.rows.length === 1 ? Number(box.dataset.share || 0) : 0;
      const drawn = share ? measured(set.rows, height, about, share) : set;
      const room = width * (1 - drawn.fill[i]) - Math.max(36, width * ALONGSIDE);
      const stands = Math.min(drawn.caps[i], room * h / w);
      if (stands < Math.max(LEAST_MARK * drawn.caps[i], legible)) {
        companion = null;
        beside.dataset.small = '';
        document.body.dataset.scrap = beside.getAttribute('aria-label') || '';
        document.body.dataset.scrapWhy = stands < legible ? 'print' : 'size';
      }
    }
    if (companion && !mark) {
      const freed = companion.parentElement;
      if (about.column && freed.parentElement.hasAttribute('data-column')) { freed.style.display = 'none'; height = columnRoom(box, 'like'); }
      if (about.column) set = measured(set.rows, height, about, .54);
    } else if (companion && box.dataset.share && set.rows.length === 1) set = measured(set.rows, height, about, Number(box.dataset.share));
    box.replaceChildren(...set.rows.map(span));
    const lines = [...box.querySelectorAll('.ln')], {inks, caps, clears} = set, sizes = caps.map(c => c / cap);
    box.style.fontSize = Math.min(...sizes) + 'px';
    if (clears[0]) box.style.paddingTop = clears[0] + 'px';   // the accent's room, inside the box so nothing over it can close it
    lines.forEach((line, i) => {
      const m = inks[i], size = sizes[i], capital = size * cap;
      // The line box is one capital tall. Move the glyphs so the capital's top meets the box's top and the first
      // glyph's ink starts at the left edge.
      const lift = capital - ((capital - (m.ascent + m.descent) * size) / 2 + m.ascent * size);
      Object.assign(line.style, {fontSize: size + 'px', height: capital + 'px', lineHeight: capital + 'px',
                                 marginTop: (i ? clears[i] : 0) + 'px', top: lift + 'px', left: m.left * size + 'px', ...(m.open ? {letterSpacing: m.open + 'px'} : {})});
      // The box is the font's advance, a few px wider than the ink. A centred line is centred by its ink.
      if (box.classList.contains('mid')) line.style.marginRight = `calc(50% - ${m.width * size / 2}px)`, line.style.marginLeft = `calc(50% - ${m.width * size / 2}px)`;
      // So is one on the right margin set on it by its ink.
      if (box.classList.contains('end')) line.style.marginRight = 0, line.style.marginLeft = `calc(100% - ${m.width * size}px)`;
      bills.push({line, m, size, capital, lift});
    });
    // What hangs under the last line, a comma's tail or a dollar sign's foot, keeps clear of the words or the strip below.
    if (box.dataset.under) box.style.marginBottom = hangs(box, set) + 'px';
    else if (tails(set.rows.at(-1))) box.style.marginBottom = inks.at(-1).down * sizes.at(-1) + 'px';
    if (!companion) { if (beside && beside.hidden) beside.remove(); return; }
    // The short line's companion takes the rest of its line: beside it, as tall as its capitals.
    const i = set.fill.indexOf(Math.min(...set.fill)), holder = box.parentElement, strip = companion.parentElement;
    if (box.classList.contains('mid')) lines[i].style.marginLeft = 0;
    const frame = holder.getBoundingClientRect(), at = lines[i].getBoundingClientRect(), base = box.getBoundingClientRect();
    const from = inks[i].width * sizes[i] + Math.max(36, width * (mark ? ALONGSIDE : .045)), top = at.top - parseFloat(lines[i].style.top) - frame.top;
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
            if (bit.kind === 'mk') { part.className = 'mk'; if (j) part.style.marginLeft = '.05em'; }   // the opening mark and dots stand clear of the block too
            else if (j && kind === 'mk') part.style.marginLeft = '.09em';   // a closing quote mark stands clear of the block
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
    const track = Math.max(0, -parseFloat(getComputedStyle(element).letterSpacing) / TEST || 0);
    const probe = document.createElement('span');
    probe.style.cssText = 'position:absolute;visibility:hidden;white-space:nowrap';
    element.append(probe);
    const measure = (text, weight) => { probe.style.fontWeight = weight; probe.textContent = text; return probe.getBoundingClientRect().width / TEST; };
    const opened = word => track * word.split(FIGURE).filter(part => /\d/.test(part)).reduce((sum, part) => sum + part.length, 0);
    const own = words.map(bits => bits.reduce((sum, w) => sum + measure(w.word, w.kind === 'b' ? 850 : '') + opened(w.word), 0)
      + bits.reduce((sum, w, j) => sum + (!j || w.kind === bits[j - 1].kind ? 0 : w.kind === 'mk' ? .1 : bits[j - 1].kind === 'mk' ? .09 : 0), 0));
    const space = measure('a a', '') - 2 * measure('a', '');
    const outer = element.dataset.field !== 'quote' ? [0, 0] : [words[0][0].word.startsWith('\u201c') ? measure('\u201c', '') : 0, words.at(-1).at(-1).word.endsWith('\u201d') ? measure('\u201d', '') : 0];
    probe.remove();
    const tight = parseFloat(getComputedStyle(element).lineHeight) / TEST;
    const spacing = parseFloat(getComputedStyle(element).wordSpacing) / TEST;
    const natural = (from, to) => own.slice(from, to).reduce((a, b) => a + b, 0) + space * (to - from - 1) + track;
    const breaks = function* (count, from = 0) {
      if (count === 1) { yield [[from, words.length]]; return; }
      for (let to = from + 1; to <= words.length - count + 1; to++) for (const rest of breaks(count - 1, to)) yield [[from, to], ...rest];
    };
    // The highlighted clause, and whether it can stand on one line at the smallest size the text may take.
    const key = words.map((bits, i) => bits.some(bit => bit.kind === 'mk') ? i : -1).filter(i => i >= 0);
    const whole = key.length && natural(key[0], key.at(-1) + 1) * low <= width;
    const cut = lines => whole && lines.some(([a]) => a > key[0] && a <= key.at(-1));
    // How many lines the clause's solid block stands on: over three it is a stack of scraps and reads as no clause at all.
    const marked = lines => lines.filter(([a, b]) => a <= key.at(-1) && b > key[0]).length;
    // The last plain word before a break and the first after it: whether they are one to a reader, and what parting them costs.
    const said = words.map(bits => bits.map(bit => bit.word).join(''));
    // A line that starts with "can" or "has" has left its subject behind, and a name in two words is one name.
    const OPENS = /^(can|could|will|would|shall|should|may|might|must|is|are|was|were|has|have|had|does|did|do|not)$/i;
    // And a sentence that opens with its first word or two at the end of a line has been cut from them ("free. The / next 15 years").
    const ends = i => /[.!?]["\u201d\u2019]?$/.test(said[i] || '');
    const severed = b => !ends(b - 1) && (ends(b - 2) || b > 2 && ends(b - 3));
    const parts = b => (severed(b) ? 5 : 0) + (OPENS.test(said[b]) && !/[.,!?:;]["\u201d\u2019]?$/.test(said[b - 1]) ? 1 : 0)
      + [0, 3, 9][oneThing(said, b)] + (words[b - 1].at(-1).kind === 'b' && words[b][0].kind === 'b' ? 2 : 0);   // and the words set heavy
    const split = lines => lines.slice(0, -1).some(([, b]) => oneThing(said, b) === 2);
    const WIDEST = .05, over = Number(element.dataset.over || 0);
    let best = null, ragged = null, uneven = null, across = null, turned = null;
    // One word alone on a line of somebody's sentence reads as a fault, but in a quote of four words or fewer.
    const lone = element.dataset.field === 'quote' && words.length > 4 ? lines => lines.some(([a, b]) => b - a === 1) : () => false;
    let barred = false;
    const fuller = [], stacks = [];   // every setting of more than one line that reads whole, for a page the first choice leaves empty
    for (let count = 1; count <= Math.min(most, words.length); count++) {
      for (const lines of breaks(count)) {
        const sizes = lines.map(([a, b]) => width / natural(a, b));
        const size = Math.min(top, height / tight / count, ...sizes);
        if (size < low || size * tight * count > height + .5) continue;
        if (lone(lines)) { barred = true; continue; }
        // A short line first takes up to 6% more size, which no eye catches, then opens its spaces by a fifth at most.
        const grow = lines.map(([a, b]) => Math.min(1.06, width / size / natural(a, b)));
        const open = lines.map(([a, b], i) => b - a > 1 ? (width / size / grow[i] - natural(a, b)) / (b - a - 1) : (width / size / grow[i] - natural(a, b)) * 9);
        const hang = lines.slice(0, -1).reduce((sum, [, b]) => sum + (HANGING.test(said[b - 1]) ? 1 : 0) + (PARTED.test(said[b - 1]) ? 1 : 0)
          + (counts(said[b - 1]) ? 1 : 0) + parts(b), 0);
        const torn = lines.slice(0, -1).some(([, b]) => severed(b));
        // The solid block reads as one clause when it starts a line.
        const clause = lines.some(([a]) => a && words[a][0].kind === 'mk' && words[a - 1].at(-1).kind !== 'mk') ? 1 : 0;
        const score = size / top - 1.6 * Math.max(...open) - .05 * hang + .04 * clause;
        if (Math.max(...open) <= WIDEST && !cut(lines) && !torn && (!best || score > best.score)) best = {score, size, lines, open, grow};
        const last = lines.at(-1), short = natural(...last) / Math.max(...lines.map(l => natural(...l)));
        // The quotation marks a quote stands in are not its words: they make no other line short.
        const drawn = lines.map((l, i) => natural(...l) - (i ? 0 : outer[0]) - (i < count - 1 ? 0 : outer[1]));
        const widest = lines.reduce((top, l, i) => natural(...l) > natural(...lines[top]) ? i : top, 0);
        const fills = drawn.map(share => Math.min(1, share * size / (width - (natural(...lines[widest]) - drawn[widest]) * size))), longest = Math.max(...fills);
        // The larger the type and the fuller its lines, the better; a quote that spans the page wins over one that stops
        // short of it, and of two that do, the one in fewer lines.
        const loose = size / top * ('tall' in element.dataset ? 1.7 : 1) + (element.dataset.side ? .5 : .9) * Math.min(...fills) - (last[1] - last[0] === 1 && count > 1 ? .5 : 0)
          - (short < .5 ? .3 : 0) - (torn ? .6 : 0) - .07 * hang + .08 * clause - (key.length ? .3 * Math.max(0, marked(lines) - 2) : 0) + (key.length ? (count === 1 || short >= .3 ? .5 * Math.max(0, Math.min(1, (longest - .5) / .3)) : 0) - (element.dataset.side ? .15 : 0) * count : 0);
        const set = {score: loose, hang, size, lines, longest, open: lines.map(() => 0), grow: lines.map(() => 1)};
        // On a page to fill, a short quote whose clause is most of it may run its block over two lines: the type is then
        // half as large again and the page is used.
        // data-over is what the type must gain for that, where a cover's half page is all the quote has and size is all.
        const sized = over ? 3 * size / top + .3 * Math.min(...fills) - .15 * hang : loose;
        if (cut(lines) && marked(lines) === 2 && 'tall' in element.dataset && !split(lines) && fills.every(f => f >= (over ? .45 : .6)) && (!across || sized > across.sized)) across = {...set, sized};
        // A few words alone on a page of their own: short lines of large type hold it where fewer lines leave it empty.
        if (count > 1 && 'tall' in element.dataset && !torn && !cut(lines) && fills.every(f => f >= .3) && marked(lines) < 3) stacks.push(set);
        // Where no setting keeps the clause on one line without leaving a word alone, its block turns once: a true quote is
        // drawn with its highlight over two lines, never refused for it.
        if (cut(lines) && marked(lines) === 2 && !torn && !split(lines) && fills.slice(0, -1).every(f => f >= .6) && (!turned || loose > turned.score)) turned = set;
        if (cut(lines) || torn || fills.slice(0, -1).some(f => f < .6)) { if (!uneven || loose > uneven.score) uneven = set; continue; }
        if (!ragged || loose > ragged.score) ragged = set;
        if (count > 1 && !torn && fills.every(f => f >= .6) && !split(lines) && marked(lines) < 3) fuller.push(set);
      }
    }
    // A smaller column that comes out flush beats larger centred lines only while it is nearly as large. Where the words
    // have a page to fill (data-tall), larger type wins.
    if (best && ragged && best.size < ('tall' in element.dataset ? .95 : .8) * ragged.size) best = null;
    // One thin line in a tall band, or a few on a page of their own, leaves it empty: the same words over more lines,
    // clearly larger, use it.
    const thin = best || ragged;
    const few = 'tall' in element.dataset || thin && thin.lines.length === 1;
    // data-alone is the least type a quote may stand in on one line: a smaller one takes two lines instead.
    const alone = thin && thin.lines.length === 1 && thin.size < Number(element.dataset.alone || 0);
    const larger = alone || thin && few && thin.size * tight * thin.lines.length < Number(element.dataset.use || .36) * height ? fuller.filter(set => set.size >= ('tall' in element.dataset ? 1.1 : 1.15) * thin.size) : [];
    if (larger.length) [best, ragged] = [null, larger.reduce((a, b) => b.score - .15 * b.hang > a.score - .15 * a.hang ? b : a)];
    else if (thin && 'tall' in element.dataset && thin.size * tight * thin.lines.length < .6 * height) {
      const even = one => one.size / top + Math.min(...one.lines.map(l => natural(...l))) / Math.max(...one.lines.map(l => natural(...l))) - .15 * one.hang;
      const taller = stacks.filter(set => set.lines.length > thin.lines.length && set.size >= .9 * thin.size && (thin.lines.length === 1 || set.hang <= thin.hang + 2)
        // More lines of the same size are worth having only while no word stands alone on one.
        && (set.size >= 1.05 * thin.size || set.lines.every(([a, b]) => b - a > 1)));
      if (taller.length) [best, ragged] = [null, taller.reduce((a, b) => even(b) > even(a) ? b : a)];
    }
    const unbroken = best || ragged;
    if (across && (over || !unbroken || unbroken.size * tight * unbroken.lines.length < .36 * height) && across.size >= (over || 1.35) * (unbroken ? unbroken.size : 0)) [best, ragged] = [null, across];
    if (!best && !ragged) ragged = turned;
    if (!best && !ragged && (uneven && key.length || !uneven && barred)) throw new Error("This quote will not set evenly: choose a shorter run of the source's words");
    const chosen = best || ragged || uneven;
    if (!chosen) {
      // How many characters the room does hold at the smallest size, so the maker knows how much to take out.
      const held = Math.floor((height + .5) / (low * tight));
      let line = 0, from = 0, fits = 0;
      for (let to = 1; to <= words.length && line < held; to++) {
        if (natural(from, to) * low > width) { line++; from = to - 1; }
        if (line < held) fits = to;
      }
      const room = said.slice(0, fits).join(' ').length;
      throw new Error(`The ${element.dataset.field || 'words'} ${/s$/.test(element.dataset.field || 'words') ? 'overflow' : 'overflows'} at the smallest size (${low} px): `
        + `it is ${said.join(' ').length} characters and there is room for about ${room} under this headline`);
    }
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
    if (!element.dataset.room && element.scrollHeight > element.clientHeight + chosen.size * .3) throw tooLong(element, low, element.scrollHeight / element.clientHeight);
  };
  // A publisher and its date share a line, one at each edge, while 40 px part them. Longer ones take a line each, centred.
  for (const row of document.querySelectorAll('[data-row]')) {
    const each = [...row.children], tight = parseFloat(getComputedStyle(row).fontSize) * .008;
    if (each.length > 1 && each.reduce((sum, part) => sum + part.scrollWidth + tight, 40) > row.clientWidth) Object.assign(row.style, {flexDirection: 'column', alignItems: 'center'});
  }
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
      at = share;
      try { shown(share); } catch (error) { if (found) break; throw error; }   // a quote too small to break well: the larger one stands
      const other = planned(box, tried);
      if (other && (!found || other.near < found.near)) [found, kept] = [other, share];
    }
    if (!found) refuse(box, tried);
    if (at !== kept) shown(kept);
    fitBox(box, found);
    // An inside headline narrower than the words under it reads as a caption to them: the words take its measure, so
    // the two stand as one column.
    const said = 'even' in box.dataset && box.closest('.band, .page').querySelector('.say'), own = inColumn.find(({element}) => element === said);
    if (!own || box.dataset.how === 'beside') continue;
    for (let turn = 0; ; turn++) {
      const range = document.createRange();
      range.selectNodeContents(said);
      const rects = [...range.getClientRects()], under = Math.max(...rects.map(r => r.right)) - Math.min(...rects.map(r => r.left));
      const widest = Math.max(...bills.filter(({line}) => box.contains(line)).map(({m, size}) => m.width * size));
      if (widest >= under - 2) break;
      const wrong = new Error(`The headline would be ${Math.round(widest)} px wide over words ${Math.round(under)} px wide: use a longer or shorter headline`);
      if (turn === 3 || widest < 400) throw wrong;
      Object.assign(said.style, {width: Math.floor(widest) + 'px', marginLeft: 'auto', marginRight: 'auto'});
      said.innerHTML = own.words;
      said.dataset.lines = Number(said.dataset.lines || 3) + (turn ? 0 : 1);
      try { flush(said); } catch (error) { throw wrong; }
      const tried = [], again = planned(box, tried);
      if (!again) throw wrong;
      for (let i = bills.length - 1; i >= 0; i--) if (box.contains(bills[i].line)) bills.splice(i, 1);
      fitBox(box, again);
    }
  }
  setBands();
  for (const box of document.querySelectorAll('[data-bill][data-last]')) fitBox(box);
  // Where the bill left the page room, the words under it take it, up to the size in data-grow. Where it left them less
  // than they were first set in, they are set again in what there is, or refused.
  for (const {element, words} of inColumn) {
    const pane = element.parentElement, own = getComputedStyle(pane), others = [...pane.children].filter(child => child !== element);
    const room = pane.clientHeight - vertical(own) - others.reduce((sum, child) => sum + child.offsetHeight, 0) - others.length * (parseFloat(own.rowGap) || 0);
    if (!element.dataset.grow || room >= element.offsetHeight - 1 && room < element.offsetHeight * 1.2) continue;
    element.innerHTML = words;
    Object.assign(element.dataset, {fit: element.dataset.grow, room, lines: Number(element.dataset.lines || 7) + 2, tall: ''});
    flush(element);
  }
  for (const element of document.querySelectorAll('[data-flush]')) if (!element.closest('[data-column]')) flush(element);
  // A line never stops at a word the next line needs, or between a number and what it counts: the two are held together.
  // `loose` leaves a small word at a line's end where a name and its number follow it.
  const bind = (element, loose = false) => {
    const walk = document.createTreeWalker(element, NodeFilter.SHOW_TEXT);
    while (walk.nextNode()) {
      const parts = walk.currentNode.data.split(/( +)/), said = parts.filter((_, i) => i % 2 === 0);
      for (let i = 1; i < parts.length - 1; i += 2) {
        const last = parts[i - 1].split(/\u00a0/).at(-1);
        const kin = oneThing(said, (i + 1) / 2);   // said[n] is parts[2n]
        if (parts[i] === ' ' && (HANGING.test(last) && !(loose && parts[i + 3] && edition(parts[i + 1], parts[i + 3])) || counts(last) && !HANGING.test(parts[i + 1]) || kin > (loose ? 1 : 0))) parts[i] = '\u00a0';
      }
      walk.currentNode.data = parts.join('');
    }
  };
  const plain = element => {
    // Lay the words out in an inner block and compare its height, lines times line height, with the box. The box's
    // own scroll height also counts the part of a letter's body that hangs outside a tight line, which is not text.
    const inner = document.createElement('div');
    inner.append(...element.childNodes);
    element.append(inner);
    const spills = () => inner.offsetHeight > element.clientHeight + .5 || inner.scrollWidth > element.clientWidth + 1;
    const floor = Number(element.dataset.min || 8);
    const step = () => {
      let size = Number(element.dataset.fit);
      element.style.fontSize = size + 'px';
      while (size > floor && spills()) element.style.fontSize = --size + 'px';
      return !spills();
    };
    const before = inner.innerHTML;
    // A line that is not the last and stands under half the width of the widest has one word left on it.
    const stranded = () => {
      const range = document.createRange(), rows = [];
      range.selectNodeContents(inner);
      for (const r of [...range.getClientRects()].sort((a, b) => a.top - b.top || a.left - b.left)) {
        const row = rows.find(one => Math.abs(one.bottom - r.bottom) < r.height * .4);
        if (row) Object.assign(row, {left: Math.min(row.left, r.left), right: Math.max(row.right, r.right)});
        else rows.push({bottom: r.bottom, left: r.left, right: r.right});
      }
      const wide = rows.map(row => row.right - row.left);
      return wide.slice(0, -1).some(w => w < .5 * Math.max(...wide));
    };
    bind(inner);
    untrack(inner);
    const stood = step();
    if (stood && stranded()) {
      // A fifth smaller at most, where that puts the word back with its neighbours; else the size stays.
      const full = parseFloat(element.style.fontSize);
      let size = full;
      while (stranded() && size - 1 >= Math.max(floor, full * .78)) element.style.fontSize = --size + 'px';
      if (stranded()) {
        // Too small there: the small word before a long name stays with the word before it, so no line holds one word.
        element.style.fontSize = full + 'px';
        const kept = inner.innerHTML, lines = inner.offsetHeight;
        inner.innerHTML = before;
        bind(inner, true);
        untrack(inner);
        if (spills() || inner.offsetHeight > lines) inner.innerHTML = kept;
      }
    }
    if (!stood) { inner.innerHTML = before; untrack(inner); if (!step()) throw tooLong(element, floor, Math.max(inner.offsetHeight / element.clientHeight, inner.scrollWidth / element.clientWidth)); }
  };
  // data-rest: the words under a figure take what it left of their column ([data-stack]), and no more than they need.
  for (const element of document.querySelectorAll('[data-rest]')) {
    const stack = element.closest('[data-stack]'), style = getComputedStyle(element);
    const others = [...stack.children].filter(child => child !== element).reduce((sum, child) => sum + child.offsetHeight, 0);
    element.style.height = Math.max(0, stack.clientHeight - vertical(getComputedStyle(stack)) - others - parseFloat(style.marginTop)) + 'px';
    plain(element);
    element.style.height = 'auto';
  }
  for (const element of document.querySelectorAll('[data-fit]:not([data-flush]):not([data-rest])')) plain(element);
  // A credit breaks at its commas ("HUGEL, We Rave You, / 27 September 2026"), so no outlet and no date is parted, where that takes no more lines.
  for (const credit of document.querySelectorAll('.bal')) {
    const before = credit.innerHTML, high = credit.offsetHeight, walk = document.createTreeWalker(credit, NodeFilter.SHOW_TEXT);
    while (walk.nextNode()) walk.currentNode.data = walk.currentNode.data.replace(/([^,;:\s]) (?=\S)/g, '$1\u00a0');
    if (credit.scrollWidth > credit.clientWidth + 1 || credit.offsetHeight > high) credit.innerHTML = before;
  }
  untrack(document.body);
  // Every picture keeps the whole of what it is of in view, and none is enlarged past its own pixels. A photograph fills its box from
  // edge to edge, cropped round its subject. An object cut out of its photograph stands whole on the flat ground of its box. Nothing
  // else is drawn there: no px of a picture box is ever made up here.
  const AIR = .05;   // of the room's shorter side: what stands clear round a subject that has it to give
  const place = image => {
    const box = image.parentElement, W = box.clientWidth, H = box.clientHeight, nw = image.naturalWidth, nh = image.naturalHeight;
    const [over, east, under, west] = (image.dataset.in || '0,0,0,0').split(',').map(Number), wide = W - east - west, high = H - over - under;
    const frame = box.getBoundingClientRect(), name = decodeURIComponent(image.src.split('/').at(-1)), cut = image.dataset.cut;
    const [sx, sy, sw, sh] = cut ? cut.split(',').map(Number).map((v, i, all) => i > 1 ? v - all[i - 2] : v)
      : image.dataset.subject.split(',').map((v, i) => Number(v) * (i % 2 ? nh : nw));
    const set = (k, x, y, how) => {
      Object.assign(image.style, {position: 'absolute', inset: 'auto', width: nw * k + 'px', height: nh * k + 'px', maxWidth: 'none', objectFit: 'fill', left: x + 'px', top: y + 'px'});
      Object.assign(image.dataset, {how, scale: k.toFixed(4)});
      bounds(cut ? 'object' : 'subject', {left: frame.left + x + sx * k, top: frame.top + y + sy * k, right: frame.left + x + (sx + sw) * k, bottom: frame.top + y + (sy + sh) * k});
    };
    if (cut) {
      const full = Math.min(wide / sw, high / sh), k = Math.min(1, full);
      // An object fills its room one way or the other. One that would stop short of that is a small file, and drawing it larger would show it.
      if (k < FILLS * full) throw new Error(`The picture ${name} is too small for this cover: the object is ${Math.round(sw)} by ${Math.round(sh)} px, in a room of ${Math.round(wide)} by ${Math.round(high)}, `
        + `and no picture is enlarged past its own pixels. Use the same picture at ${Math.ceil(full * 10) / 10} times its size or more`);
      set(k, west + (wide - sw * k) / 2 - sx * k, over + (high - sh * k) * ('mid' in image.dataset ? .5 : 1) - sy * k, 'cut-out');
      return;
    }
    const air = AIR * Math.min(wide, high), cover = Math.max(W / nw, H / nh);
    // What stands clear on each side: the air, or as much as the picture itself has there.
    const clear = k => ({left: Math.min(air, sx * k), right: Math.min(air, (nw - sx - sw) * k), top: Math.min(air, sy * k), bottom: Math.min(air, (nh - sy - sh) * k)});
    const holds = k => { const c = clear(k); return sw * k + c.left + c.right <= wide + .5 && sh * k + c.top + c.bottom <= high + .5; };
    const largest = () => { let low = 0, up = 1; if (holds(1)) return 1; for (let i = 0; i < 40; i++) { const mid = (low + up) / 2; if (holds(mid)) low = mid; else up = mid; } return low; };
    // Where the picture stands along one side: about the subject or the point the piece asked for, with the subject always in and the
    // picture's own edges never in view.
    const along = (k, size, room, from, length, near, far, first, second, asked) => {
      const c = clear(k), least = Math.max(near + c[first] - from * k, room - size * k), most = Math.min(room - far - c[second] - (from + length) * k, 0);
      if (least > most + .5) return null;
      const wish = asked === undefined ? near + (room - near - far - length * k) / 2 - from * k : (room - size * k) * asked / 100;
      return Math.min(most, Math.max(least, wish));
    };
    const at = image.dataset.at ? image.dataset.at.split(',').map(Number) : [];
    if (cover <= 1) for (const k of new Set([Math.max(cover, 'zoom' in image.dataset ? Math.min(1, largest()) : 0), cover])) {
      if (!holds(k)) continue;
      const x = along(k, nw, W, sx, sw, west, east, 'left', 'right', at[0]), y = along(k, nh, H, sy, sh, over, under, 'top', 'bottom', at[1]);
      if (x !== null && y !== null) return set(k, x, y, 'crop');
    }
    const [w, h] = [W, H].map(Math.round), long = (a, b) => a >= b ? `${(a / b).toFixed(1)} times as wide as it is tall` : `${(b / a).toFixed(1)} times as tall as it is wide`;
    throw new Error(`The picture ${name} cannot fill its box here with the whole of its subject in view: the box is ${w} by ${h} px, `
      + (cover > 1 ? `the file is ${nw} by ${nh} and is never enlarged. ` : `the room in it for the subject is ${long(wide, high)}, and the subject on record is ${long(sw, sh)}. `)
      + `What to do, one of these: ${cover > 1 ? `use the same picture at ${Math.ceil(cover * 10) / 10} times its size or more` : 'mark the smallest part of the picture that must be seen as its subject'}; `
      + `cut the object out of its photograph and record the file as this picture's cutout; or choose another picture`);
  };
  for (const image of document.querySelectorAll('[data-cut], [data-subject]')) place(image);
  standMarks();
  for (const element of document.querySelectorAll('[data-region]:not([data-marks])')) bounds(element.dataset.region, element.getBoundingClientRect());
  for (const element of document.querySelectorAll('[data-button]')) {
    const [x, y, r] = element.dataset.button.split(',').map(Number);
    bounds('button', {left: x - r, top: y - r, right: x + r, bottom: y + r});
  }
  // A scale's labels keep 24 px between them: the two thirds goes first, then the third. The ends always stand.
  for (const scale of document.querySelectorAll('[data-scale]')) {
    const near = (a, b) => b.getBoundingClientRect().left - a.getBoundingClientRect().right < 24;
    for (let i = scale.children.length - 2; i > 0; i--) if (near(scale.children[i], scale.children[i + 1]) || near(scale.children[i - 1], scale.children[i])) scale.children[i].remove();
  }
  for (const {line, m, size, capital, lift} of bills) {
    // The words' own ink, measured from the face: where the letters are, not the taller box the browser keeps
    // around a line of type. Read after every box is sized, so a bill that follows another is where it ends up.
    const box = line.getBoundingClientRect(), x = box.left - m.left * size, y = box.top - lift;
    bounds('text', {left: x, right: x + m.width * size, top: y + capital - m.up * size, bottom: y + capital + m.down * size});
  }
  // The ink of a bill's lines, and of everything they stand beside: capitals with accents reach over their own line.
  const set = bills.map(({line, m, size, capital, lift}) => {
    const box = line.getBoundingClientRect(), y = box.top - lift, x = box.left - m.left * size;
    return {line, said: line.textContent, box: line.closest('[data-bill]'), left: x, right: x + m.width * size, top: y + capital - m.up * size, bottom: y + capital + m.down * size};
  });
  const near = [];
  const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  while (walker.nextNode()) {
    const node = walker.currentNode;
    if (!node.textContent.trim() || node.parentElement.closest('script,svg,[data-bill]')) continue;
    const range = document.createRange();
    range.selectNodeContents(node);
    const own = getComputedStyle(node.parentElement);
    write(`${own.fontWeight} ${own.fontSize} ${own.fontFamily}`);
    const {fontBoundingBoxAscent: over, fontBoundingBoxDescent: under, actualBoundingBoxAscent: up, actualBoundingBoxDescent: down} = pen.measureText(node.data);
    for (const rect of range.getClientRects()) {
      bounds('text', rect);
      // The box round a line of type is taller than its letters: only the letters can be touched.
      const base = rect.top + rect.height * over / (over + under);
      near.push({said: `"${node.data.trim().slice(0, 32)}"`, left: rect.left, right: rect.right, top: base - up, bottom: base + down});
    }
  }
  for (const element of document.querySelectorAll('.wm, .logo, .mask')) if (element.offsetWidth) near.push({said: element.matches('.wm') ? 'the brand mark' : `the ${element.getAttribute('aria-label')} mark`, ...element.getBoundingClientRect().toJSON()});
  for (const photo of document.querySelectorAll('.ph')) near.push({said: 'the photograph', pane: photo.parentElement, ...photo.parentElement.getBoundingClientRect().toJSON()});
  const CLEAR_INK = 3;
  set.forEach((own, i) => {
    for (const other of [...near, ...set.slice(i + 1).map(line => ({...line, said: `"${line.said}"`}))]) {
      if (other.pane?.contains(own.line)) continue;   // words set on a photograph on purpose
      const room = other.pane ? 0 : CLEAR_INK;
      if (own.left < other.right && own.right > other.left && own.top < other.bottom + room && own.bottom > other.top - room)
        throw new Error(`The letters of "${own.said}" touch ${other.said}: shorten the words, or write them without the accent or the mark that reaches over the line`);
    }
    let ground = own.line.parentElement;
    while (ground && getComputedStyle(ground).backgroundColor === 'rgba(0, 0, 0, 0)') ground = ground.parentElement;
    const field = ground && ground.getBoundingClientRect();
    if (field && (own.top < field.top || own.bottom > field.bottom)) throw new Error(`The letters of "${own.said}" reach over the edge of their band: shorten the words, or write them without the accent or the mark that reaches over the line`);
  });
  const mark = document.querySelector('.wm');
  if (mark) bounds('mark', mark.getBoundingClientRect());
  // Everything in a cover's column of words ends inside it: what runs past would stand under the next block, or off the page.
  for (const column of document.querySelectorAll('.abs[data-column]')) {
    const end = column.getBoundingClientRect().bottom;
    for (const child of column.querySelectorAll('*')) if (getComputedStyle(child).position !== 'absolute' && !child.closest('.abs:not([data-column])') && child.getBoundingClientRect().bottom > end + 24)
      throw new Error(`The ${child.closest('[data-field]')?.dataset.field || 'words'} run past the block they stand in: shorten the words over them`);
  }
  return regions;
}
window.coverReady = fitBill();
