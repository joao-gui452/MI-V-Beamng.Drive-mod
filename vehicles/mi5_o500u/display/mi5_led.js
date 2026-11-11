// Mobitec-style LED matrix for the Millenium V destination signs (front, rear).
// 5x7 dot font (HD44780 shapes), proportional spacing, optional 2x scale for route numbers.
var MI5_FONT = {
  ' ': [0, 0, 0, 0, 0, 0, 0], '0': [14, 17, 19, 21, 25, 17, 14], '1': [4, 12, 4, 4, 4, 4, 14], '2': [14, 17, 1, 2, 4, 8, 31],
  '3': [31, 2, 4, 2, 1, 17, 14], '4': [2, 6, 10, 18, 31, 2, 2], '5': [31, 16, 30, 1, 1, 17, 14], '6': [6, 8, 16, 30, 17, 17, 14],
  '7': [31, 1, 2, 4, 8, 8, 8], '8': [14, 17, 17, 14, 17, 17, 14], '9': [14, 17, 17, 15, 1, 2, 12],
  'A': [14, 17, 17, 17, 31, 17, 17], 'B': [30, 17, 17, 30, 17, 17, 30], 'C': [14, 17, 16, 16, 16, 17, 14], 'D': [28, 18, 17, 17, 17, 18, 28],
  'E': [31, 16, 16, 30, 16, 16, 31], 'F': [31, 16, 16, 30, 16, 16, 16], 'G': [14, 17, 16, 23, 17, 17, 15], 'H': [17, 17, 17, 31, 17, 17, 17],
  'I': [14, 4, 4, 4, 4, 4, 14], 'J': [7, 2, 2, 2, 2, 18, 12], 'K': [17, 18, 20, 24, 20, 18, 17], 'L': [16, 16, 16, 16, 16, 16, 31],
  'M': [17, 27, 21, 21, 17, 17, 17], 'N': [17, 17, 25, 21, 19, 17, 17], 'O': [14, 17, 17, 17, 17, 17, 14], 'P': [30, 17, 17, 30, 16, 16, 16],
  'Q': [14, 17, 17, 17, 21, 18, 13], 'R': [30, 17, 17, 30, 20, 18, 17], 'S': [15, 16, 16, 14, 1, 1, 30], 'T': [31, 4, 4, 4, 4, 4, 4],
  'U': [17, 17, 17, 17, 17, 17, 14], 'V': [17, 17, 17, 17, 17, 10, 4], 'W': [17, 17, 17, 21, 21, 21, 10], 'X': [17, 17, 10, 4, 10, 17, 17],
  'Y': [17, 17, 17, 10, 4, 4, 4], 'Z': [31, 1, 2, 4, 8, 16, 31], '-': [0, 0, 0, 31, 0, 0, 0], '.': [0, 0, 0, 0, 0, 12, 12],
  '/': [0, 1, 2, 4, 8, 16, 0], ':': [0, 12, 12, 0, 12, 12, 0], '(': [2, 4, 8, 8, 8, 4, 2], ')': [8, 4, 2, 2, 2, 4, 8],
  "'": [12, 4, 8, 0, 0, 0, 0], ',': [0, 0, 0, 0, 12, 4, 8], '!': [4, 4, 4, 4, 0, 0, 4], '?': [14, 17, 1, 2, 4, 0, 4],
  '+': [0, 4, 4, 31, 4, 4, 0], '&': [12, 18, 20, 8, 21, 18, 13], '>': [8, 4, 2, 1, 2, 4, 8], '<': [2, 4, 8, 16, 8, 4, 2],
  '#': [10, 10, 31, 10, 31, 10, 10], '*': [0, 4, 21, 14, 21, 4, 0], '=': [0, 0, 31, 0, 31, 0, 0], '°': [12, 18, 18, 12, 0, 0, 0]
};
var MI5_COLOURS = {
  ambar: ['#ffb000', 'rgba(255,170,0,0.55)', '#20160a'],
  branco: ['#fff4dc', 'rgba(255,240,210,0.5)', '#1a1a1a'],
  verde: ['#8dff5a', 'rgba(120,255,80,0.45)', '#0d1a0a'],
  vermelho: ['#ff3020', 'rgba(255,40,20,0.5)', '#1c0a08']
};

function mi5Norm(s) {
  return (s === undefined || s === null ? '' : String(s)).normalize('NFD').replace(/[̀-ͯ]/g, '').toUpperCase();
}

// columns of one glyph, empty columns trimmed (proportional font); space is 3 wide
function mi5Glyph(ch) {
  if (ch === ' ') return [0, 0, 0];
  var rows = MI5_FONT[ch] || MI5_FONT['?'];
  var cols = [];
  for (var c = 0; c < 5; c++) {
    var v = 0;
    for (var r = 0; r < 7; r++) if ((rows[r] >> (4 - c)) & 1) v |= 1 << r;
    cols.push(v);
  }
  while (cols.length && !cols[0]) cols.shift();
  while (cols.length && !cols[cols.length - 1]) cols.pop();
  return cols.length ? cols : [0];
}

// bitmap of a text: {w, h, px(x, y)}
function mi5Text(s, scale, gap) {
  s = mi5Norm(s); scale = scale || 1; gap = gap === undefined ? 1 : gap;
  var cols = [];
  for (var i = 0; i < s.length; i++) {
    if (i) for (var g = 0; g < gap; g++) cols.push(0);
    cols = cols.concat(mi5Glyph(s[i]));
  }
  return {
    w: cols.length * scale, h: 7 * scale,
    px: function (x, y) { var c = cols[Math.floor(x / scale)]; return c !== undefined && ((c >> Math.floor(y / scale)) & 1); }
  };
}

function mi5Grid(cols, rows) {
  var g = [];
  for (var y = 0; y < rows; y++) { g.push(new Array(cols).fill(0)); }
  g.cols = cols; g.rows = rows;
  return g;
}

function mi5Blit(grid, t, x0, y0) {
  for (var y = 0; y < t.h; y++) for (var x = 0; x < t.w; x++) {
    var gx = x0 + x, gy = y0 + y;
    if (gx >= 0 && gy >= 0 && gx < grid.cols && gy < grid.rows && t.px(x, y)) grid[gy][gx] = 1;
  }
}

// split words into lines of at most `width` dots
function mi5Wrap(s, width, maxLines) {
  var words = mi5Norm(s).split(/\s+/).filter(function (w) { return w.length; });
  var lines = [], cur = '';
  words.forEach(function (w) {
    var t = cur ? cur + ' ' + w : w;
    if (mi5Text(t).w <= width || !cur) cur = t; else { lines.push(cur); cur = w; }
  });
  if (cur) lines.push(cur);
  if (lines.length > maxLines) { lines = lines.slice(0, maxLines - 1).concat([lines.slice(maxLines - 1).join(' ')]); }
  return lines;
}

// text in the box [x0, x0 + w) x [0, rows): big if it fits on one line, otherwise up to two small lines (tighter
// letter spacing if a line is still too long)
function mi5Fill(grid, s, x0, w) {
  var rows = grid.rows;
  var big = mi5Text(s, 2, 1);
  if (big.w <= w && rows >= 14) { mi5Blit(grid, big, x0 + Math.floor((w - big.w) / 2), Math.floor((rows - 14) / 2)); return; }
  var one = mi5Text(s);
  var lines = one.w <= w ? [mi5Norm(s)] : mi5Wrap(s, w, 2);
  var total = lines.length * 7 + (lines.length - 1) * 2, y = Math.floor((rows - total) / 2);
  lines.forEach(function (l) {
    var t = mi5Text(l); if (t.w > w) t = mi5Text(l, 1, 0);
    mi5Blit(grid, t, x0 + Math.max(0, Math.floor((w - t.w) / 2)), y); y += 9;
  });
}

function mi5Draw(canvas, grid, colour, lit) {
  var ctx = canvas.getContext('2d'), W = canvas.width, H = canvas.height;
  var c = MI5_COLOURS[colour] || MI5_COLOURS.ambar;
  ctx.fillStyle = '#040404'; ctx.fillRect(0, 0, W, H);
  var px = W / grid.cols, py = H / grid.rows, r = Math.min(px, py) * 0.36;
  for (var y = 0; y < grid.rows; y++) for (var x = 0; x < grid.cols; x++) {
    var on = lit && grid[y][x];
    ctx.beginPath(); ctx.arc((x + 0.5) * px, (y + 0.5) * py, on ? r * 1.08 : r, 0, 2 * Math.PI);
    if (on) { ctx.shadowColor = c[1]; ctx.shadowBlur = r * 1.6; ctx.fillStyle = c[0]; }
    else { ctx.shadowBlur = 0; ctx.fillStyle = c[2]; }
    ctx.fill();
  }
  ctx.shadowBlur = 0;
}
