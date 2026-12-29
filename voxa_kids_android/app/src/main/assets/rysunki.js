/* Rysunki: metody liczenia ze świata, Soroban, zegar, pieniądze, ślad do pisania, usta. */
var FONT = '"Voxa Emoji", Roboto, "Noto Sans", Arial, sans-serif';

function Paint(ctx) {
  var o = {
    ctx: ctx,
    style: function (fill, stroke, lw) {
      if (fill) { ctx.fillStyle = fill; ctx.fill(); }
      if (stroke) { ctx.strokeStyle = stroke; ctx.lineWidth = lw || 2; ctx.stroke(); }
    },
    rect: function (x, y, w, h, r, fill, stroke, lw) {
      r = Math.max(0, Math.min(r, w / 2, h / 2));
      ctx.beginPath(); ctx.moveTo(x + r, y);
      ctx.arcTo(x + w, y, x + w, y + h, r); ctx.arcTo(x + w, y + h, x, y + h, r);
      ctx.arcTo(x, y + h, x, y, r); ctx.arcTo(x, y, x + w, y, r); ctx.closePath();
      o.style(fill, stroke, lw);
    },
    ell: function (cx, cy, rx, ry, fill, stroke, lw) {
      ctx.beginPath(); ctx.ellipse(cx, cy, Math.max(0, rx), Math.max(0, ry), 0, 0, Math.PI * 2); o.style(fill, stroke, lw);
    },
    line: function (x1, y1, x2, y2, col, lw) { o.path([[x1, y1], [x2, y2]], col, lw); },
    path: function (pts, col, lw, dash) {
      ctx.beginPath(); ctx.moveTo(pts[0][0], pts[0][1]);
      for (var i = 1; i < pts.length; i++) ctx.lineTo(pts[i][0], pts[i][1]);
      ctx.lineCap = ctx.lineJoin = "round"; ctx.setLineDash(dash || []);
      ctx.strokeStyle = col; ctx.lineWidth = lw; ctx.stroke(); ctx.setLineDash([]);
    },
    text: function (s, x, y, w, h, size, col, align) {   // tekst w ramce, zmniejszany gdy się nie mieści
      s = String(s);
      ctx.font = "bold " + size + "px " + FONT;
      var m = ctx.measureText(s).width;
      if (m > w && w > 0) ctx.font = "bold " + Math.max(9, size * w / m) + "px " + FONT;
      ctx.fillStyle = col; ctx.textBaseline = "middle"; ctx.textAlign = align || "center";
      ctx.fillText(s, align === "left" ? x : align === "right" ? x + w : x + w / 2, y + h / 2 + size * 0.04);
    }
  };
  return o;
}

/* Płótno dopasowane do miejsca. minW: rysunek liczony co najmniej na tę szerokość, potem skalowany. */
function Board(draw, minW, minH) {
  var el = document.createElement("canvas"), box = document.createElement("div"), b = { el: box, canvas: el, scale: 1 };
  box.className = "board"; box.appendChild(el);
  b.redraw = function () {
    var w = box.clientWidth, h = box.clientHeight, dpr = Math.min(3, window.devicePixelRatio || 1);
    if (!w || !h) return;
    el.width = Math.round(w * dpr); el.height = Math.round(h * dpr);
    var s = b.scale = Math.min(1, w / (minW || w), h / (minH || h)), ctx = el.getContext("2d");
    ctx.setTransform(dpr * s, 0, 0, dpr * s, 0, 0);
    ctx.clearRect(0, 0, w / s, h / s);
    draw(Paint(ctx), w / s, h / s);
  };
  b.pos = function (ev) { var r = el.getBoundingClientRect(); return [(ev.clientX - r.left) / b.scale, (ev.clientY - r.top) / b.scale]; };
  return b;
}

var Draw = (function () {
  function pick(low, a, b) { return low ? a : b; }

  function tenFrames(p, X, n1, n2, c1, c2, cap, pal) {
    var frames = (cap || n1 + n2) > 10 ? 2 : 1, cell = Math.min(50, (X.w - 40) / (5 * frames + (frames - 1)), (X.h - 16) / 2.2);
    var fw = cell * 5, tw = fw * frames + (frames - 1) * 24, x0 = X.cx - tw / 2, y0 = X.cy - cell, i = 0;
    for (var f = 0; f < frames; f++) {
      var fx = x0 + f * (fw + 24);
      for (var r = 0; r < 2; r++) for (var c = 0; c < 5; c++, i++) {
        p.rect(fx + c * cell, y0 + r * cell, cell, cell, 0, null, pal.tile_border, 1);
        if (i < n1 + n2) p.ell(fx + (c + .5) * cell, y0 + (r + .5) * cell, cell * .36, cell * .36, i < n1 ? c1 : c2);
      }
      p.rect(fx, y0, fw, cell * 2, 0, null, pal.text, 2);
    }
  }
  function singapore(p, X, t, v, pal, low, rev) {
    var a = t.a, b = t.b, op = t.op, sg = v.singapore || {}, c1 = pick(low, "#6E7F75", "#2F7FB8"), c2 = pick(low, "#7F8D85", "#C9720A");
    if (op === "count" && a <= 20) return tenFrames(p, X, a, 0, c1, c2, 0, pal);
    if (op === "count") {                      // większe liczby: dziesiątki jako słupki, jedności jako kropki
      var tens = Math.floor(a / 10), ones = a % 10, u = Math.min(26, X.h / 11.5, X.w / ((tens + 3) * 1.5));
      var x = X.cx - (tens * u * 1.5 + 2.4 * u) / 2, top = X.cy - u * 5.2;
      for (var q = 0; q < tens; q++, x += u * 1.5) for (var z = 0; z < 10; z++) p.rect(x, top + z * u * 1.04, u, u, 3, c1);
      for (var o = 0; o < ones; o++) p.rect(x + u * .4 + (o % 2) * u * 1.15, top + (9 - Math.floor(o / 2)) * u * 1.04, u, u, 3, c2);
      return;
    }
    if ((sg.kind === "make10" || sg.kind === "tenframe") && a + b <= 20 && op === "add")
      return tenFrames(p, X, a, b, c1, c2, a + b > 10 ? 20 : 10, pal);
    if (op === "bonds" && b <= 20) return tenFrames(p, X, a, rev ? b - a : 0, c1, c2, b <= 10 ? 10 : 20, pal);
    var whole = op === "add" ? a + b : op === "bonds" ? b : Math.max(a, b), p1 = op === "sub" ? b : a, p2 = op === "add" ? b : Math.max(0, whole - p1);
    var ratio = Math.max(.18, Math.min(.82, p1 / Math.max(1, whole))), bw = Math.min(X.w * .9, 640), bx = X.cx - bw / 2, bh = Math.min(50, X.h * .3);
    var yt = X.cy - bh - 8, yb = X.cy + 8, w1 = bw * ratio, w2 = bw - w1 - 4, known = op === "add" || rev;
    p.rect(bx, yt, bw, bh, 10, pal.bar, pal.text, 2);
    p.text(tl("Całość:") + " " + (op !== "add" || rev ? whole : "?"), bx, yt, bw, bh, 20, pal.text);
    p.rect(bx, yb, w1, bh, 10, c1, pal.text, 2); p.text(p1, bx, yb, w1, bh, 20, "#fff");
    p.rect(bx + w1 + 4, yb, w2, bh, 10, c2, pal.text, 2); p.text(known ? p2 : "?", bx + w1 + 4, yb, w2, bh, 20, "#fff");
  }
  function compareGroups(p, X, t, pal, low, rev) {
    var half = X.w * .42;
    [[t.a, pick(low, "#6E7F75", "#2F7FB8")], [t.b, pick(low, "#8D9992", "#D9731A")]].forEach(function (g, side) {
      var x = X.x + (side ? X.w - half : 0), n = g[0];
      p.rect(x, X.y, half, X.h, 12, pal.bg, pal.tile_border, 2);
      p.text(n, x, X.y + 4, half, 26, 20, pal.text);
      var r = Math.min(18, half / 13, (X.h - 34) / 7.4), cols = Math.min(n, 5), rows = Math.ceil(n / 5);
      for (var i = 0; i < n; i++)
        p.ell(x + half / 2 + (i % 5 - (cols - 1) / 2) * r * 2.3, X.y + 32 + (X.h - 34) / 2 + (Math.floor(i / 5) - (rows - 1) / 2) * r * 2.3, r * .95, r * .95, g[1]);
    });
    p.text(rev ? t.target : "?", X.x + half, X.y, X.w - 2 * half, X.h, 34, pal.accent);
  }
  function sorobanStatic(p, X, t, v, pal, low, rev) {
    var op = t.op, g = op === "count" || rev ? [[rev ? v.ans : "?", v.rods_ans]]
      : [[v.a, v.rods_a], [op === "add" ? "+" : op === "bonds" ? "→" : "−", null], [v.b, v.rods_b]];
    var on = pick(low, "#6E7F75", "#D9731A"), off = pick(low, "#DCDCDC", "#EFE3CE"), wood = pick(low, "#6E6E6E", "#6D4C3D");
    var symW = g.length > 1 ? 44 : 0, slot = (X.w - symW) / (g.length > 1 ? 2 : 1), x = X.x;
    g.forEach(function (it) {
      if (!it[1]) { p.text(it[0], x, X.y, symW, X.h, 34, pal.text); x += symW; return; }
      var rods = it[1], fw = Math.min(slot - 8, rods.length * 72 + 20), fh = Math.min(X.h - 28, 190), fx = x + (slot - fw) / 2, fy = X.y + 26 + (X.h - 28 - fh) / 2;
      p.text(it[0], x, fy - 26, slot, 24, 19, pal.text);
      p.rect(fx, fy, fw, fh, 8, pal.bg, wood, 3);
      var beam = fy + fh * .28, st = fw / (rods.length + 1), bw = Math.min(46, st * .8), bh = fh * .105;
      rods.forEach(function (rd, ri) {
        var cx = fx + st * (ri + 1);
        p.line(cx, fy + 3, cx, fy + fh - 3, "#AAAAAA", 2);
        p.rect(cx - bw / 2, rd.heaven ? beam - bh - 3 : fy + 5, bw, bh, 6, rd.heaven ? on : off, wood, 1.4);
        for (var e = 1; e <= 4; e++) {
          var up = e <= rd.earth;
          p.rect(cx - bw / 2, up ? beam + 4 + (e - 1) * (bh + 2) : fy + fh - 5 - (5 - e) * (bh + 2), bw, bh, 6, up ? on : off, wood, 1.4);
        }
      });
      p.line(fx, beam, fx + fw, beam, wood, 3);
      x += slot;
    });
  }
  function chisanbop(p, X, t, v, pal, low, rev) {
    var op = t.op, h = op === "count" || rev ? v.hand_ans : v.hand_a;
    var lbl = op === "count" && !rev ? "?" : h.value + (op !== "count" && !rev ? "  (" + tl("start przed {0}", (op === "add" ? "+" : "−") + " " + v.b) + ")" : "");
    p.text((h.hundreds && (rev || op !== "count") ? h.hundreds + " × 100 + " : "") + tl("Dłonie:") + " " + lbl, X.x, X.y, X.w, 24, 18, pal.text);
    var on = pick(low, "#5F7067", "#1E8449"), off = pick(low, "#E0E0E0", "#F0E4D4"), cy = X.cy + 22;
    [[-1, tl("dziesiątki"), h.left_thumb, h.left_fingers, "10", "50"], [1, tl("jedności"), h.right_thumb, h.right_fingers, "1", "5"]].forEach(function (d) {
      var s = d[0], hx = X.cx + s * Math.min(165, X.w * .25), px = hx - 50, py = cy - 10;
      var tw = d[2] ? 42 : 22, tx = s < 0 ? px + 96 : px - tw + 4;
      p.rect(tx, cy + 4, tw, 24, 10, d[2] ? on : off, pal.text, 2);
      if (d[2]) p.text(d[5], tx, cy + 4, tw, 24, 15, "#fff");
      for (var f = 0; f < 4; f++) {
        var act = f < d[3], fh = act ? 52 : 24, fx = s < 0 ? hx + 24 - f * 24 : hx - 46 + f * 24;
        p.rect(fx, py - fh + 5, 21, fh, 9, act ? on : off, pal.text, 2);
        if (act) p.text(d[4], fx, py - fh + 5, 21, fh, 14, "#fff");
      }
      p.rect(px, py, 100, 58, 18, off, pal.text, 2);
      p.text(d[1], px + 5, py, 90, 58, 15, pal.text);
    });
  }
  function mayaPic(p, X, t, v, pal, low, rev) {
    var op = t.op, cols;
    if (op === "count") cols = [[rev ? v.ans : "?", v.maya_ans]];
    else if (op === "compare") cols = [[v.a, v.maya_a], [rev ? t.target : "?", null], [v.b, v.maya_b]];
    else cols = [[v.a, v.maya_a], [op === "add" ? "+" : "−", null], [v.b, v.maya_b], [rev ? "=" : "= ?", null]].concat(rev ? [[v.ans, v.maya_ans]] : []);
    var ink = pick(low, "#4F5D56", "#8C4A1C"), nSym = cols.filter(function (c) { return !c[1]; }).length, symW = 46;
    var cw = Math.min(190, (X.w - nSym * symW) / (cols.length - nSym)), x = X.cx - (cw * (cols.length - nSym) + nSym * symW) / 2;
    cols.forEach(function (c) {
      if (!c[1]) { p.text(c[0], x, X.y, symW, X.h, 30, pal.text); x += symW; return; }
      p.text(c[0], x, X.y, cw, 24, 19, pal.text);
      var y = X.y + 26, H = X.h - 28, lh = H / c[1].length;
      p.rect(x + 4, y, cw - 8, H, 12, pal.bg, pal.tile_border, 2);
      c[1].forEach(function (lv, i) {
        var ly = y + i * lh, cy = ly + lh / 2, cx = x + cw / 2;
        if (i) p.path([[x + 10, ly], [x + cw - 10, ly]], pal.tile_border, 1.5, [3, 5]);
        if (c[1].length > 1) p.text("× " + lv.place, x + 9, ly + 3, 34, 18, 13, pal.text, "left");
        if (lv.zero) return p.text("🐚", x, ly, cw, lh, 28, ink);
        var bw = Math.min(90, cw * .7, c[1].length > 1 ? cw - 84 : 90), bh = Math.min(12, lh / 6.5), gap = bh * .5, r = Math.min(7.5, lh / 9);
        var tot = lv.bars * (bh + gap) + (lv.dots ? r * 2 + gap : 0), yy = cy - tot / 2;
        for (var d = 0; d < lv.dots; d++) p.ell(cx + (d - (lv.dots - 1) / 2) * r * 2.7, yy + r, r, r, ink);
        if (lv.dots) yy += r * 2 + gap;
        for (var b = 0; b < lv.bars; b++, yy += bh + gap) p.rect(cx - bw / 2, yy, bw, bh, 4, ink);
      });
      x += cw;
    });
  }
  function jumpAxis(p, X, js, lo, hi, pal, col, unit) {
    var y = X.y + X.h - 36, x0 = X.x + 34, x1 = X.x + X.w - 34, span = Math.max(1, hi - lo), top = Math.min(84, X.h - 74);
    function px(v) { return x0 + (v - lo) / span * (x1 - x0); }
    p.line(x0, y, x1, y, pal.text, 3);
    var lastX = -99;
    [lo].concat(js.map(function (j) { return j[1]; })).forEach(function (v, i, all) {
      var x = px(v), low2 = x - lastX < 40 && i < all.length;
      p.line(x, y - 7, x, y + 7, pal.text, 3);
      p.text(unit ? zl(v) : v, x - 34, y + (low2 ? -30 : 9), 68, 22, 17, pal.text);
      if (!low2) lastX = x;
    });
    js.forEach(function (j) {
      var a = px(j[0]), b = px(j[1]), c = p.ctx;
      c.beginPath(); c.moveTo(a, y - 5); c.quadraticCurveTo((a + b) / 2, y - top * 1.5, b, y - 5); p.style(null, col, 3.5);
      p.text("+" + (unit ? zl(j[2]) : j[2]), (a + b) / 2 - 40, y - top * .8 - 24, 80, 22, 18, col);
    });
  }
  function austrian(p, X, t, v, pal, low, rev) {
    var js = v.jumps, lo = v.low_n, hi = v.high_n;
    if (!js.length) return p.text(lo + " + 0 = " + hi, X.x, X.y, X.w, X.h, 26, pal.text);
    p.text(tl("Skoki od {0} do {1}:", lo, hi) + "  " + js.map(function (j) { return j[2]; }).join(" + ") + (rev ? " = " + (hi - lo) : " = ?"),
      X.x, X.y, X.w, 24, 18, pal.text);
    jumpAxis(p, X, js, lo, hi, pal, pick(low, "#5F7067", "#C04A00"), "");
  }
  function japaneseLines(p, X, t, v, pal, low, rev) {
    var cl = v.clusters, ca = pick(low, "#5B6E64", "#D63A2B"), cb = pick(low, "#6E7B85", "#2475AB");
    var two = Math.max(cl.da.length, cl.db.length) > 1, H = X.h - 30, cx = X.cx, cy = X.y + H / 2;
    var arm = Math.min(X.w * .3, H * .48, 130), grp = two ? arm * .72 : 0, gap = Math.min(two ? arm * .085 : arm * .15, 14);
    function offs(ds) { return [].concat.apply([], ds.map(function (n, gi) {
      var base = (gi - (ds.length - 1) / 2) * grp, o = [];
      for (var k = 0; k < n; k++) o.push(base + (k - (n - 1) / 2) * gap);
      return o; })); }
    var A = offs(cl.da), B = offs(cl.db), s = arm * .62;
    A.forEach(function (u) { p.line(cx + u - s, cy + u * .72 + s * .72, cx + u + s, cy + u * .72 - s * .72, ca, 2.6); });
    B.forEach(function (w) { p.line(cx + w - s, cy - w * .72 - s * .72, cx + w + s, cy - w * .72 + s * .72, cb, 2.6); });
    A.forEach(function (u) { B.forEach(function (w) { p.ell(cx + u + w, cy + (u - w) * .72, Math.min(4.5, gap * .42), Math.min(4.5, gap * .42), pal.text); }); });
    if (rev) p.text(tl("Kropki:") + " " + cl.raw_zones.map(function (z, i) { return (cl.raw_zones.length > 1 ? tl("strefa {0}", i + 1) + " – " : "") + z; }).join("   "),
      X.x, X.y + X.h - 26, X.w, 24, 18, pal.text);
  }
  function gelosiaPic(p, X, t, v, pal, low) {
    var g = v.gelosia, rows = g.db.length, cols = g.da.length, cell = Math.min(92, (X.w - 90) / cols, (X.h - 34) / rows);
    var x0 = X.cx - cols * cell / 2, y0 = X.cy - rows * cell / 2 + 13, fs = cell * .32;
    g.da.forEach(function (d, c) { p.text(d, x0 + c * cell, y0 - 28, cell, 26, 21, pal.text); });
    g.db.forEach(function (d, r) {
      p.text(d, x0 + cols * cell + 4, y0 + r * cell, 28, cell, 21, pal.text);
      g.grid[r].forEach(function (c, ci) {
        var x = x0 + ci * cell, y = y0 + r * cell;
        p.rect(x, y, cell, cell, 0, pal.bg, pal.text, 2);
        p.line(x + cell, y, x, y + cell, pick(low, "#8E959C", "#D35400"), 2);
        p.text(c.tens, x, y, cell * .55, cell * .55, fs, pal.text);
        p.text(c.ones, x + cell * .45, y + cell * .45, cell * .55, cell * .55, fs, pal.text);
      });
    });
  }
  function peasantPic(p, X, t, v, pal, low, rev) {
    var rows = v.peasant, mul = t.op === "mul", n = Math.min(6, rows.length), rh = Math.min(36, (X.h - 30) / n), tw = Math.min(380, X.w * .92), x = X.cx - tw / 2;
    p.text(mul ? tl("Dzielimy na pół  |  podwajamy") : tl("Podwajamy dzielnik {0}", v.b), X.x, X.y, X.w, 24, 18, pal.text);
    rows.slice(0, 6).forEach(function (r, i) {
      var y = X.y + 30 + i * rh, h = rh - 3, fs = Math.min(18, rh * .62);
      p.ctx.globalAlpha = r.keep ? 1 : .55;
      p.rect(x, y, tw, h, 6, r.keep ? pick(low, "#DCE4DF", "#D5F5E3") : pal.bg, pal.tile_border, 1.5);
      var col = r.keep ? "#22302A" : pal.text;
      p.text(mul ? r.left : r.mult + " × " + v.b, x + 14, y, tw * .38, h, fs, col, "left");
      p.text(mul ? r.right : r.val, x + tw * .42, y, tw * .34, h, fs, col, "right");
      p.text(r.keep ? "✓" : "✗", x + tw * .82, y, tw * .16, h, fs, col);
      p.ctx.globalAlpha = 1;
    });
  }
  function dutch(p, X, t, v, pal, low, rev) {
    var a = v.a, b = v.b, ans = v.ans, i;
    if (a <= 20 && b <= 5) {
      p.text(tl("{0} podzielone po równo, talerzyki: {1}", a, b), X.x, X.y, X.w, 24, 18, pal.text);
      var pw = Math.min(140, X.w / b - 8), ph = Math.min(120, X.h - 32), x0 = X.cx - (b * pw + (b - 1) * 8) / 2, y = X.y + 28 + (X.h - 28 - ph) / 2;
      for (i = 0; i < b; i++) {
        var cx = x0 + i * (pw + 8) + pw / 2, cy = y + ph / 2, cols = Math.min(3, ans), st = Math.min(23, pw / 4.4), r = st * .38;
        p.ell(cx, cy, pw / 2, ph / 2, pal.bg, pal.tile_border, 3);
        if (rev || a <= 12) for (var d = 0; d < ans; d++)
          p.ell(cx + (d % cols - (cols - 1) / 2) * st, cy + (Math.floor(d / cols) - (Math.ceil(ans / cols) - 1) / 2) * st, r, r, pick(low, "#6E7F75", "#D9731A"));
        else p.text("?", cx - 20, cy - 20, 40, 40, 28, pal.accent);
      }
      return;
    }
    p.text(tl("Dzielenie kawałkami:") + " " + a + " ÷ " + b, X.x, X.y, X.w, 24, 18, pal.text);
    var W = Math.min(600, X.w), minW = Math.min(70, W / v.chunks.length), x = X.cx - W / 2, y1 = X.cy - 14, cs = low ? ["#6E7F75", "#7F8D85"] : ["#2F7FB8", "#1E8449", "#B9670A", "#8E4FAE"];
    var free = W - minW * v.chunks.length;
    v.chunks.forEach(function (c, k) {
      var w = minW + free * c.sub / Math.max(1, a);
      p.rect(x, y1, w - 3, 48, 8, cs[k % cs.length], pal.text, 1.5);
      p.text(c.sub, x + 2, y1 + 2, w - 7, 24, 17, "#fff"); p.text(c.mult + "×" + b, x + 2, y1 + 23, w - 7, 22, 14, "#fff");
      x += w;
    });
    p.text(tl("Kawałki razem:") + " " + v.chunks.map(function (c) { return c.mult; }).join(" + ") + (rev ? " = " + ans : " = ?"), X.x, y1 + 54, X.w, 24, 18, pal.text);
  }
  var METHODS = { soroban: sorobanStatic, chisanbop: chisanbop, maya: mayaPic, austrian: austrian, japanese_lines: japaneseLines,
    gelosia: gelosiaPic, peasant: peasantPic, dutch_chunks: dutch, singapore: singapore };

  function method(p, w, h, t, pal, low, rev) {
    p.rect(3, 3, w - 6, h - 6, 16, pal.tile, pal.tile_border, 2);
    var X = { x: 14, y: 11, w: w - 28, h: h - 22, cx: w / 2, cy: h / 2 }, m = t.method;
    if (t.op === "compare" && t.a <= 15 && t.b <= 15 && m !== "maya") return compareGroups(p, X, t, pal, low, rev);
    if (t.op === "compare" && m !== "maya") {     // duże liczby: dwa paski w tej samej skali
      var W = X.w * .8, mx = Math.max(t.a, t.b), bh = Math.min(50, X.h * .32);
      [[t.a, pick(low, "#6E7F75", "#2F7FB8")], [t.b, pick(low, "#7F8D85", "#C9720A")]].forEach(function (g, i) {
        var y = X.cy + (i ? 8 : -bh - 8);
        p.rect(X.x + 4, y, Math.max(8, W * g[0] / mx), bh, 8, g[1]);
        p.text(g[0], X.x + 10 + Math.max(8, W * g[0] / mx), y, X.w * .17, bh, 22, pal.text, "left");
      });
      return;
    }
    (METHODS[m] || singapore)(p, X, t, t.info.visual, pal, low, rev);
  }

  // ------------------------------------------------ Soroban do przesuwania koralików
  function Soroban(rods, pal, low, onChange) {
    var heaven = [], earth = [], boxes = [], hint = null, i;
    for (i = 0; i < rods; i++) { heaven.push(false); earth.push(0); }
    var on = pick(low, "#6E7F75", "#D9731A"), off = pick(low, "#D5D8D6", "#E8D5B7"), edge = pick(low, "#4A4A4A", "#5C3D2E"), wood = pick(low, "#7A6E65", "#6D4C3D");
    function bead(p, x, y, w, h, act, txt, mark) {
      var q = w * .16, c = p.ctx;
      c.beginPath(); c.moveTo(x + q, y); c.lineTo(x + w - q, y); c.lineTo(x + w, y + h / 2); c.lineTo(x + w - q, y + h);
      c.lineTo(x + q, y + h); c.lineTo(x, y + h / 2); c.closePath(); p.style(act ? on : off, edge, 2);
      p.text(txt, x, y, w, h, Math.min(17, h * .6), act ? "#fff" : "#3A2E1F");
      if (mark) { c.setLineDash([7, 5]); p.rect(x - 5, y - 3, w + 10, h + 6, 9, null, pal.accent, 4); c.setLineDash([]); }
    }
    var b = Board(function (p, w, h) {
      boxes = [];
      var W = Math.min(w - 16, rods * 170 + 40), H = Math.min(h - 32, 380), fx = (w - W) / 2, fy = (h - H) / 2 + 12;
      p.rect(fx, fy, W, H, 14, pal.tile, wood, 6);
      var beam = fy + H * .27, st = W / rods, bw = Math.min(110, st * .74), bh = (fy + H - 10 - beam - 8) / 5.3 - 3;
      bh = Math.min(bh, (beam - fy - 12) / 1.75);
      var hd = hint === null ? null : Z.sorobanDigits(hint, rods).slice(-rods);
      for (var r = 0; r < rods; r++) {
        var cx = fx + st * (r + .5);
        p.line(cx, fy + 5, cx, fy + H - 5, "#9E9E9E", 4);
        p.text(Math.pow(10, rods - 1 - r) + "  (" + (earth[r] + (heaven[r] ? 5 : 0)) + ")", cx - st / 2, fy - 28, st, 22, 17, pal.text);
        bead(p, cx - bw / 2, heaven[r] ? beam - bh - 5 : fy + 6, bw, bh, heaven[r], "5", hd && hd[r].heaven !== heaven[r]);
        boxes.push([fx + st * r, fy, st, beam - fy, r, 0]);
        for (var e = 1; e <= 4; e++) {
          var up = e <= earth[r], y = up ? beam + 7 + (e - 1) * (bh + 3) : fy + H - 7 - (5 - e) * (bh + 3);
          bead(p, cx - bw / 2, y, bw, bh, up, "1", hd && (e <= hd[r].earth) !== up);
          boxes.push([fx + st * r, y - 1.5, st, bh + 3, r, e]);
        }
      }
      p.line(fx + 3, beam, fx + W - 3, beam, wood, 6);
    }, 0, 0);
    b.canvas.addEventListener("pointerdown", function (ev) {
      var q = b.pos(ev);
      boxes.some(function (x) {
        if (q[0] < x[0] || q[0] > x[0] + x[2] || q[1] < x[1] || q[1] > x[1] + x[3]) return false;
        if (x[5] === 0) heaven[x[4]] = !heaven[x[4]];
        else earth[x[4]] = earth[x[4]] === x[5] ? x[5] - 1 : x[5];
        b.redraw(); onChange(); return true;
      });
    });
    b.value = function () { return heaven.reduce(function (s, h, i) { return s * 10 + (h ? 5 : 0) + earth[i]; }, 0); };
    b.reset = function () { heaven = heaven.map(function () { return false; }); earth = earth.map(function () { return 0; }); b.redraw(); onChange(); };
    b.debug = function () { return boxes; };
    b.showHint = function (n) { hint = n; b.redraw(); };
    return b;
  }

  // ------------------------------------------------ zegar
  function Clock(h0, m0, pal, low, onChange) {
    var hr = h0, mi = m0, hint = null;
    function hands(p, c, R, h, m, ghost) {
      function hand(deg, len, col, lw) {
        var a = (deg - 90) * Math.PI / 180;
        p.ctx.globalAlpha = ghost ? .5 : 1;
        p.path([c, [c[0] + R * len * Math.cos(a), c[1] + R * len * Math.sin(a)]], col, lw, ghost ? [lw * 1.2, lw * 1.8] : null);
        p.ctx.globalAlpha = 1;
      }
      hand((h % 12 + m / 60) * 30, .5, pick(low, "#4F5D56", "#D35400"), Math.max(6, R * .07));
      hand(m * 6, .78, pick(low, "#6E7B85", "#1F618D"), Math.max(4, R * .045));
    }
    var geo = [0, 0, 1], b = Board(function (p, w, h) {
      var R = Math.min(w, h) * .46, c = [w / 2, h / 2]; geo = [c[0], c[1], R];
      p.ell(c[0], c[1], R, R, pal.tile, pick(low, "#6E7F75", "#3B5998"), Math.max(4, R * .055));
      for (var i = 1; i <= 12; i++) {
        var a = (i * 30 - 90) * Math.PI / 180, x = Math.cos(a), y = Math.sin(a);
        p.line(c[0] + R * .87 * x, c[1] + R * .87 * y, c[0] + R * .93 * x, c[1] + R * .93 * y, pal.text, i % 3 ? 2 : 3.5);
        p.text(i, c[0] + R * .72 * x - 24, c[1] + R * .72 * y - 18, 48, 36, Math.max(13, R * .17), pal.text);
      }
      if (hint) hands(p, c, R, hint[0], hint[1], true);
      hands(p, c, R, hr, mi, false);
      p.ell(c[0], c[1], R * .05, R * .05, pal.text);
    }, 0, 0);
    if (onChange) b.canvas.addEventListener("pointerdown", function (ev) {
      var q = b.pos(ev), dx = q[0] - geo[0], dy = q[1] - geo[1], d = Math.sqrt(dx * dx + dy * dy) / geo[2];
      if (d < .12 || d > 1.15) return;
      var deg = (Math.atan2(dy, dx) * 180 / Math.PI + 450) % 360;
      if (d < .6) hr = Math.round(deg / 30) % 12 || 12; else mi = Math.round(deg / 90) * 15 % 60;
      b.redraw(); onChange(hr, mi);
    });
    b.stepBy = function (dm) { var t = (hr * 60 + mi + dm + 1440) % 720; hr = Math.floor(t / 60) || 12; mi = t % 60; b.redraw(); onChange(hr, mi); };
    b.time = function () { return [hr % 12 || 12, mi]; };
    b.showHint = function (h, m) { hint = [h, m]; b.redraw(); };
    return b;
  }

  // ------------------------------------------------ pieniądze (S: coins, jumps, price, emptyText)
  function money(p, w, h, S, pal, low) {
    p.rect(3, 3, w - 6, h - 6, 18, pal.tile, pal.tile_border, 2.5);
    var top = 12;
    if (S.price) { p.text(S.price, 16, 10, w - 32, 32, 21, pal.text); top = 46; }
    if (S.jumps && S.jumps.length) {
      return jumpAxis(p, { x: 12, y: top, w: w - 24, h: h - top - 6 }, S.jumps, S.jumps[0][0], S.jumps[S.jumps.length - 1][1], pal, pick(low, "#5F7067", "#1E8449"), 1);
    }
    if (!S.coins.length) return p.text(S.emptyText || "", 14, top, w - 28, h - top - 10, 18, pal.text);
    var n = S.coins.length, rows = n > 6 ? 2 : 1, per = Math.ceil(n / rows), ch = (h - top - 12) / rows, iw = Math.min(104, (w - 28) / per);
    S.coins.forEach(function (v, i) {
      var r = Math.floor(i / per), inRow = r === rows - 1 ? n - per * (rows - 1) : per;
      var cx = w / 2 + (i % per - (inRow - 1) / 2) * iw, cy = top + ch * (r + .5);
      if (v < (C.life.note || 10)) {
        var R = Math.min(42, iw * .46, ch * .46), gold = low ? "#C9C5B8" : "#D4AC4C", silver = "#C6CBCF";
        p.ell(cx, cy, R, R, v === 2 ? gold : silver, "#555", 2.2);
        if (v !== 1) p.ell(cx, cy, R * .7, R * .7, v === 2 ? silver : gold, "#777", 1.2);
        p.text(zl(v), cx - R, cy - R, 2 * R, 2 * R, Math.max(14, R * .5), "#222");
      } else {
        var bw = Math.min(100, iw - 6), bh = Math.min(58, ch * .75);
        p.rect(cx - bw / 2, cy - bh / 2, bw, bh, 7, low ? "#C8CCC9" : { 5: "#B9C1BD", 10: "#B79A7C", 20: "#D3A0B6", 50: "#93BAD8", 100: "#97C7A0" }[v], "#3E4A42", 2.2);
        p.text(zl(v), cx - bw / 2, cy - bh / 2, bw, bh, 19, "#1E2420");
      }
    });
  }

  // ------------------------------------------------ pisanie po śladzie
  function Tracer(strokes, pal, low, wide, onDone, onStroke) {
    var cur = 0, pt = 0, trails = [], active = null, done = false, W = 0, H = 0, xs = [];
    strokes.forEach(function (s) { s.forEach(function (q) { xs.push(q[0]); }); });
    var long = Math.max.apply(null, xs) - Math.min.apply(null, xs) > .68;
    function px(q) {
      var bw = W - 12, bh = H - 12, side = Math.min(bw, bh) * .94, sx = long ? bw * .92 : side, sy = long ? Math.min(bh * .94, sx * 1.1) : side;
      return [W / 2 + (q[0] - .5) * sx, H / 2 + (q[1] - .5) * sy];
    }
    function next() {
      cur++; pt = 0; active = null;
      if (cur >= strokes.length) { done = true; onDone(); } else if (onStroke) onStroke();
    }
    function feed(q) {
      if (done) return;
      var s = strokes[cur], tol = Math.max(30, Math.min(W, H) * (wide ? .14 : .105)), adv = false;
      if (long) tol = Math.min(tol, Math.max(24, W * .06));
      for (var i = pt, end = Math.min(s.length, pt + 10); i < end; i++) {
        var a = px(s[i]);
        if (Math.sqrt((q[0] - a[0]) * (q[0] - a[0]) + (q[1] - a[1]) * (q[1] - a[1])) <= tol) { pt = Math.max(pt, i); adv = true; }
      }
      if (adv && pt >= Math.max(1, Math.floor((s.length - 1) * .88))) { pt = s.length - 1; next(); }
    }
    var b = Board(function (p, w, h) {
      if (W && (W !== w || H !== h)) trails = [];
      W = w; H = h;
      p.rect(4, 4, w - 8, h - 8, 22, pal.tile, pal.tile_border, 3);
      [.2, .5, .82].forEach(function (f) { var y = px([.5, f])[1]; p.ctx.globalAlpha = .3; p.path([[22, y], [w - 22, y]], pal.tile_border, 1.5, [6, 6]); p.ctx.globalAlpha = 1; });
      var tw = Math.max(long ? 18 : 26, Math.min(w, h) * (wide ? .12 : .09)); if (long) tw = Math.min(tw, w * .05);
      strokes.forEach(function (s) { p.path(s.map(px), low ? "#D5DBD7" : "#EAE2D3", tw); });
      strokes.forEach(function (s) { p.path(s.map(px), "#8E959C", 2.5, [6, 7]); });
      strokes.forEach(function (s, i) {
        var end = done || i < cur ? s.length : i === cur ? pt + 1 : 0;
        if (end > 1) p.path(s.slice(0, end).map(px), low ? "#6E7F75" : "#2ECC71", tw * .76);
      });
      trails.forEach(function (tr) { if (tr.length > 1) p.path(tr, low ? "#4A5550" : "#2980B9", Math.max(6, tw * .28)); });
      if (!done) {
        var s = strokes[cur], lead = px(s[Math.min(pt, s.length - 1)]), goal = px(s[s.length - 1]), r = Math.max(12, tw * .42);
        p.text("★", goal[0] - 22, goal[1] - 22, 44, 44, Math.max(22, r * 1.7), pal.text);
        p.ell(lead[0], lead[1], r, r, pal.accent, "#fff", 3);
      }
    }, 0, 0);
    var c = b.canvas;
    c.style.touchAction = "none";
    c.addEventListener("pointerdown", function (ev) {
      if (done) return;
      ev.preventDefault();
      try { c.setPointerCapture(ev.pointerId); } catch (e) { /* starszy silnik */ }
      var q = b.pos(ev); active = [q]; trails.push(active); feed(q); b.redraw();
    });
    c.addEventListener("pointermove", function (ev) {
      if (done || !trails.length || !ev.buttons) return;
      var list = ev.getCoalescedEvents ? ev.getCoalescedEvents() : [];
      (list.length ? list : [ev]).forEach(function (e) {
        var q = b.pos(e);
        if (active) active.push(q);
        feed(q);
      });
      b.redraw();
    });
    ["pointerup", "pointercancel"].forEach(function (n) { c.addEventListener(n, function () { active = null; }); });
    b.assist = function () { if (!done) { pt = strokes[cur].length - 1; next(); b.redraw(); } };
    b.clear = function () { cur = 0; pt = 0; trails = []; active = null; if (!done) b.redraw(); };
    b.moved = function () { return cur > 0 || pt > 0; };
    b.debug = function () { return { strokes: strokes, px: px, done: done, cur: cur }; };
    return b;
  }

  // ------------------------------------------------ usta (ułożenie dla samogłoski)
  var SHAPES = { a: [.56, .46, .07, 0], o: [.38, .40, .09, 0], u: [.22, .20, .12, 0], e: [.56, .26, .07, 1], i: [.66, .12, .06, 1], y: [.50, .16, .07, 1] };
  function mouth(p, w, h, v, low) {
    var s = Math.min(w, h), cx = w / 2, cy = h / 2, sh = SHAPES[v] || SHAPES.a, W = s * sh[0], H = s * sh[1], th = s * sh[2], my = cy + s * .08;
    p.ell(cx, cy, s * .46, s * .46, low ? "#E3D9D0" : "#F3D2B8");
    p.ell(cx, cy - s * .27, s * .07, s * .05, low ? "#D2C9C1" : "#E1C2AA");
    p.rect(cx - W / 2 - th, my - H / 2 - th, W + 2 * th, H + 2 * th, H, low ? "#B99A9A" : "#D9727A");
    p.rect(cx - W / 2, my - H / 2, W, H, H / 2, low ? "#6E5A5C" : "#5B2A2E");
    if (sh[3]) p.rect(cx - W * .35, my - H / 2, W * .7, H * .32, 2, "#fff");
    if (v === "a" || v === "o") p.ell(cx, my + H * .3, W * .25, H * .16, low ? "#C9A3A6" : "#E88A93");
  }
  return { method: method, Soroban: Soroban, Clock: Clock, money: money, Tracer: Tracer, mouth: mouth };
})();
