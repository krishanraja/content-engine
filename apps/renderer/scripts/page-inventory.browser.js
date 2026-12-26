// The text a page shows at one moment, read from the page itself (ve qc --page; scripts/velib/qc_page.py).
// Written for content-engine; it is not HyperFrames code. window.__vePageInventory(options) returns one row for each
// element that holds words of its own: what it says, where it sits, how tall its type is drawn and how opaque it is.
// Nothing on the page is changed.
/* eslint-disable */
window.__vePageInventory = function (options) {
  var minOpacity = options && typeof options.minOpacity === 'number' ? options.minOpacity : 0.05;
  var width = window.innerWidth, height = window.innerHeight;

  function ownText(el) {
    var out = '';
    for (var n = el.firstChild; n; n = n.nextSibling) if (n.nodeType === 3) out += n.nodeValue || '';
    return out.replace(/\s+/g, ' ').trim();
  }
  function keyOf(el) {
    var parts = [];
    for (var cur = el; cur && cur !== document.body && parts.length < 14; cur = cur.parentElement) {
      var index = 1;
      for (var s = cur.previousElementSibling; s; s = s.previousElementSibling) index++;
      var mark = cur.getAttribute && (cur.getAttribute('data-device') || cur.getAttribute('data-part') || cur.id);
      parts.push(cur.tagName.toLowerCase() + (mark ? '[' + mark + ']' : '') + ':' + index);
    }
    return parts.reverse().join('>');
  }
  function chain(el) {
    // Opacity multiplies down the tree; visibility and display end the walk.
    var opacity = 1;
    for (var cur = el; cur && cur !== document.documentElement; cur = cur.parentElement) {
      var cs = getComputedStyle(cur);
      if (cs.display === 'none' || cs.visibility === 'hidden') return 0;
      opacity *= parseFloat(cs.opacity);
      if (!(opacity > 0)) return 0;
    }
    return opacity;
  }
  function textRect(el) {
    var range = document.createRange(), left = Infinity, top = Infinity, right = -Infinity, bottom = -Infinity;
    for (var n = el.firstChild; n; n = n.nextSibling) {
      if (n.nodeType !== 3 || !/\S/.test(n.nodeValue || '')) continue;
      range.selectNodeContents(n);
      var rects = range.getClientRects();
      for (var i = 0; i < rects.length; i++) {
        var r = rects[i];
        if (r.width <= 0 || r.height <= 0) continue;
        left = Math.min(left, r.left); top = Math.min(top, r.top);
        right = Math.max(right, r.right); bottom = Math.max(bottom, r.bottom);
      }
    }
    range.detach();
    if (!(right > left && bottom > top)) {
      var box = el.getBoundingClientRect();
      left = box.left; top = box.top; right = box.right; bottom = box.bottom;
    }
    return { left: left, top: top, right: right, bottom: bottom };
  }
  function drawnScale(el) {
    // How much larger or smaller than its CSS size the element is drawn: every transform above it, multiplied.
    if (el.ownerSVGElement && el.getScreenCTM) {
      var m = el.getScreenCTM();
      return m ? Math.sqrt(Math.abs(m.a * m.d - m.b * m.c)) : 1;
    }
    var scale = 1;
    for (var cur = el; cur && cur !== document.documentElement; cur = cur.parentElement) {
      var cs = getComputedStyle(cur);
      var t = cs.transform;
      if (t && t !== 'none') {
        var m2 = new DOMMatrixReadOnly(t);
        scale *= Math.sqrt(Math.abs(m2.a * m2.d - m2.b * m2.c));
      }
      if (cs.zoom && cs.zoom !== 'normal') { var z = parseFloat(cs.zoom); if (z > 0) scale *= z; }
    }
    return scale;
  }

  var rows = [];
  var walker = document.createTreeWalker(document.body, NodeFilter.SHOW_ELEMENT);
  var el;
  while ((el = walker.nextNode())) {
    if (/^(SCRIPT|STYLE|TEMPLATE|NOSCRIPT)$/.test(el.tagName)) continue;
    var text = ownText(el);
    if (!text) continue;
    var opacity = chain(el);
    if (opacity < minOpacity) continue;
    var r = textRect(el);
    var seenLeft = Math.max(r.left, 0), seenTop = Math.max(r.top, 0);
    var seenRight = Math.min(r.right, width), seenBottom = Math.min(r.bottom, height);
    if (seenRight - seenLeft < 2 || seenBottom - seenTop < 2) continue;   // wholly off the canvas
    var cs = getComputedStyle(el);
    var scale = drawnScale(el);
    rows.push({
      key: keyOf(el),
      text: text.slice(0, 200),
      words: text.split(' ').filter(function (w) { return /[A-Za-z0-9]/.test(w); }).length,
      role: el.closest('[data-layout-ignore]') ? 'ignored' : el.closest('[data-caption-theme]') ? 'caption' : 'text',
      device: (el.closest('[data-device]') || { getAttribute: function () { return null; } }).getAttribute('data-device'),
      font_px: Math.round(parseFloat(cs.fontSize) * 100) / 100,
      drawn_px: Math.round(parseFloat(cs.fontSize) * scale * 100) / 100,
      opacity: Math.round(opacity * 1000) / 1000,
      box: [Math.round(r.left * 10) / 10, Math.round(r.top * 10) / 10,
            Math.round((r.right - r.left) * 10) / 10, Math.round((r.bottom - r.top) * 10) / 10],
    });
  }
  return rows;
};
