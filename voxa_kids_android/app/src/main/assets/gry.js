/* Gry głosowe: zasady ruchu i rysunki przeniesione z voxa/modules/biofeedback/games*.py.
   Każda gra ma tick(stan mikrofonu, czas) i draw(p, w, h). Każda próba się liczy, nie ma porażek. */
var Games = (function () {
  var PI = Math.PI, sin = Math.sin, cos = Math.cos, min = Math.min, max = Math.max, floor = Math.floor;
  var DEF = { sens: 10, balloon_goal_s: 3, frog_leaves: 6, wake_need_s: 1.5, pitch_low_hz: 200, pitch_high_hz: 450, snake_need_s: 2.5, blow_need_s: 2,
    mouse_lo: .12, mouse_hi: .6, mouse_need_s: 5, parrot_pause_s: .8, train_need_s: 3, train_wait_s: 2.5, train_stations: 4, fog_need_s: 4,
    wood_level: 1, rainbow_span: .35, sleep_pet: "bear", breath_pace: "kid", breath_need: 5, breath_loud: .65, breath_mode: "mouth" };

  function rgb(h) { return [1, 3, 5].map(function (i) { return parseInt(h.substr(i, 2), 16); }); }
  function mix(a, b, t) { var x = rgb(a), y = rgb(b); return "rgb(" + x.map(function (v, i) { return Math.round(v + (y[i] - v) * t); }).join(",") + ")"; }

  function Base(s, low, anim) {
    var G = { s: s, low: low, anim: anim && !low, rewards: 0, t: 0, W: 800, H: 500, sparks: [], praise: true, onReward: null };
    G.base = function (dt) {
      G.t += dt;
      G.sparks = G.sparks.filter(function (q) { return q[4] > 0; });
      G.sparks.forEach(function (q) { q[0] += q[2] * dt; q[1] -= q[3] * dt; q[3] -= 30 * dt; q[4] -= dt; });
    };
    G.reward = function (x, y) {
      G.rewards++;
      if (G.anim) for (var i = 0; i < 18; i++) { var a = Math.random() * 2 * PI, v = 60 + Math.random() * 120; G.sparks.push([x, y, cos(a) * v, sin(a) * v + 60, 1.4]); }
      if (G.onReward) G.onReward();
    };
    G.c = function (l, n) { return low ? l : n; };
    G.sky = function (p, a, b) { var g = p.ctx.createLinearGradient(0, 0, 0, G.H); g.addColorStop(0, a); g.addColorStop(1, b); p.ctx.fillStyle = g; p.ctx.fillRect(0, 0, G.W, G.H); };
    G.box = function (p, x, y, w, h, col) { p.ctx.fillStyle = col; p.ctx.fillRect(x, y, w, h); };
    G.poly = function (p, pts, col) { var c = p.ctx; c.beginPath(); pts.forEach(function (q, i) { if (i) c.lineTo(q[0], q[1]); else c.moveTo(q[0], q[1]); }); c.closePath(); c.fillStyle = col; c.fill(); };
    G.star = function (p, x, y, r, col) { var o = []; for (var i = 0; i < 10; i++) { var q = i % 2 ? r * .45 : r, a = -PI / 2 + i * PI / 5; o.push([x + q * cos(a), y + q * sin(a)]); } G.poly(p, o, col); };
    G.smile = function (p, x, y, w, h, col, lw) { var c = p.ctx; c.beginPath(); c.ellipse(x + w / 2, y + h / 2, w / 2, h / 2, 0, PI * .11, PI * .89); c.strokeStyle = col; c.lineWidth = lw; c.lineCap = "round"; c.stroke(); };
    G.emoji = function (p, x, y, size, e, alpha) { p.ctx.globalAlpha = alpha === undefined ? 1 : alpha; if (low) p.ctx.filter = "grayscale(1)"; p.text(e, x - size, y - size, size * 2, size * 2, size, "#000"); p.ctx.filter = "none"; p.ctx.globalAlpha = 1; };
    G.caption = function (p, text, y) { if (text) p.text(text, 10, G.H * (y || .88), G.W - 20, G.H * .1, max(24, min(40, G.font || 0), min(34, G.H * .045)), "#282828"); };
    G.over = function (p) {
      G.sparks.forEach(function (q) { p.ctx.globalAlpha = max(0, min(1, q[4])); G.star(p, q[0], q[1], 9, "#FFC93C"); }); p.ctx.globalAlpha = 1;
      for (var i = 0; i < min(G.rewards, 10); i++) G.star(p, 30 + i * 34, 30, 13, G.c("#9AA79F", "#F2B84B"));
    };
    return G;
  }
  var K = {};

  // ------------------------------------------------------------ 🎈 wiatrak i balon
  K.balloon = function (s, low, anim) {
    var G = Base(s, low, anim), ang = 0, spin = 0, party = 0; G.progress = 0;
    function y() { return G.H * .72 - G.H * .52 * G.progress; }
    G.tick = function (st, dt) {
      G.base(dt);
      spin += ((st.active ? (.25 + st.level) * 720 : 0) - spin) * min(1, (low ? 1 : 2) * dt); ang = (ang + spin * dt) % 360;
      if (party > 0) { party -= dt; if (party <= 0) G.progress = 0; return; }
      G.progress = st.active ? G.progress + dt / s.balloon_goal_s : max(0, G.progress - dt / (s.balloon_goal_s * 6));
      if (G.progress >= 1) { G.progress = 1; party = 2.5; G.reward(G.W * .66, y()); }
    };
    G.draw = function (p, w, h) {
      G.sky(p, G.c("#E4EAEE", "#8FD3FF"), G.c("#EEF0EE", "#E9F7FF"));
      [[-50, 8, 38], [0, -6, 50], [52, 8, 40], [0, 22, 40]].forEach(function (q) { p.ell(w * .66 + q[0], h * .13 + q[1], q[2] * 1.2, q[2], G.c("#F7F7F5", "#FFFFFF")); });
      G.box(p, 0, h * .8, w, h * .2, G.c("#C9D3CB", "#8BD17C"));
      var bx = w * .24, by = h * .42, L = min(w, h) * .2, c = p.ctx, R = min(w, h) * .085, cy = y(), cx = w * .66;
      G.poly(p, [[bx - 26, h * .8], [bx + 26, h * .8], [bx + 10, by], [bx - 10, by]], G.c("#D9D6CF", "#E9D8B4"));
      c.save(); c.translate(bx, by); c.rotate(ang * PI / 180);
      G.c(["#B7C4BB", "#C9D1CB", "#B7C4BB", "#C9D1CB"], ["#FFD166", "#06D6A0", "#118AB2", "#EF476F"]).forEach(function (col) { G.poly(p, [[0, 0], [L * .25, -L * .18], [L, -L * .12], [L, L * .05]], col); c.rotate(PI / 2); });
      c.restore(); p.ell(bx, by, 8, 8, "#555");
      var sway = G.anim ? sin(G.t * 1.3) * 6 : 0;
      p.line(cx + sway * .3, cy + R * 1.2, cx + sway, cy + R * 3.2, "#666", 2);
      p.ell(cx, cy, R, R * 1.2, G.c("#C99A9A", "#FF6B6B")); p.ell(cx - R * .35, cy - R * .45, R * .22, R * .32, "rgba(255,255,255,.43)");
      p.rect(w * .92, h * .2, 18, h * .52, 9, "rgba(0,0,0,.1)"); p.rect(w * .92, h * .72 - h * .52 * G.progress, 18, h * .52 * G.progress, 9, G.c("#7D9483", "#F28C38"));
      G.caption(p, party > 0 ? tl("Balon jest w chmurce!") : tl("Mów długo „aaaa” albo dmuchaj."), .87); G.over(p);
    };
    return G;
  };

  // ------------------------------------------------------------ 🐸 żabka
  K.frog = function (s, low, anim) {
    var G = Base(s, low, anim), n = s.frog_leaves, q = 0, jump = null, rest = 0; G.pos = 0;
    function leaf(i) { var m = G.W * .1; return [m + (G.W - 2 * m) * i / max(1, n - 1), G.H * .62 + sin(i * 1.7) * G.H * .06]; }
    G.tick = function (st, dt) {
      G.base(dt);
      st.events.forEach(function (e) { if (e[0] === "onset") q = min(q + 1, 3); });
      if (rest > 0) { rest -= dt; if (rest <= 0) G.pos = 0; return; }
      if (jump === null && q > 0) { q--; jump = 0; }
      if (jump !== null) {
        jump += dt / (low ? .55 : .38);
        if (jump >= 1) { jump = null; G.pos++; if (G.pos >= n - 1) { G.pos = n - 1; q = 0; rest = 2.5; G.reward.apply(G, leaf(G.pos)); } }
      }
    };
    G.draw = function (p, w, h) {
      G.sky(p, G.c("#E8ECEA", "#BDE8FF"), G.c("#DCE4E2", "#E9F7FF")); G.box(p, 0, h * .45, w, h * .55, G.c("#C8D6D6", "#5DADE2"));
      var lr = min(w / (n * 2.6), h * .09), a = leaf(G.pos), x = a[0], y = a[1], fr = lr * .8, col = G.c("#8FA897", "#2ECC71"), g = leaf(n - 1);
      for (var i = 0; i < n; i++) p.ell(leaf(i)[0], leaf(i)[1], lr * 1.35, lr * .55, i === n - 1 ? G.c("#9DB3A2", "#48A858") : G.c("#AFC2B3", "#58C46A"));
      p.ell(g[0], g[1] - lr * 2.6, lr * .5, lr * .5, G.c("#D8D2BE", "#FFD166"));
      if (jump !== null && G.pos + 1 < n) { var b = leaf(G.pos + 1); x += (b[0] - x) * jump; y += (b[1] - y) * jump - sin(PI * jump) * h * .18; }
      y -= fr * .6 - (G.anim && jump === null ? sin(G.t * 2) * 2 : 0);
      p.ell(x, y, fr * 1.15, fr * .9, col);
      [-.5, .5].forEach(function (d) { p.ell(x + d * fr, y - fr * .75, fr * .36, fr * .36, col); p.ell(x + d * fr, y - fr * .75, fr * .24, fr * .24, "#fff"); p.ell(x + d * fr, y - fr * .72, fr * .11, fr * .11, "#222"); });
      G.smile(p, x - fr * .45, y - fr * .25, fr * .9, fr * .6, "#1E6B3A", 3);
      G.caption(p, tl("Każde krótkie „pa” to jeden skok.")); G.over(p);
    };
    return G;
  };

  // ------------------------------------------------------------ 🐻 obudź misia
  K.wake = function (s, low, anim) {
    var G = Base(s, low, anim), up = 0, ci = 0; G.wake = 0;
    G.tick = function (st, dt) {
      G.base(dt);
      if (up > 0) { up -= dt; if (up <= 0) { G.wake = 0; ci = (ci + 1) % 4; } return; }
      G.wake = st.active ? G.wake + dt / s.wake_need_s * (.6 + st.level) : max(0, G.wake - dt * .08);
      st.events.forEach(function (e) { if (e[0] === "onset") G.wake += .12; });
      if (G.wake >= 1) { G.wake = 1; up = 3.5; G.reward(G.W / 2, G.H * .35); }
    };
    G.draw = function (p, w, h) {
      var night = 1 - G.wake, body = G.c(["#B8ADA3", "#C2BAB2", "#AFA79F", "#BDB5AD"], ["#B9825A", "#C9A27E", "#9C7B63", "#D4A373"])[ci], light = mix(body, "#ffffff", .3), cx = w / 2, cy = h * .56, R = min(w, h) * .21, br = G.wake < 1 ? sin(G.t * 1.4) * R * .02 : 0;
      if (low) G.sky(p, mix("#E6E9EC", "#C9CED6", night * .6), "#EEF0EE"); else { G.sky(p, mix("#FFF3C4", "#2B3A67", night), mix("#FFF8EC", "#4A5A8C", night)); p.ell(w * .82, h * (.5 - .32 * G.wake), 45, 45, mix("#F6F1D5", "#FFD166", G.wake)); }
      [-.75, .75].forEach(function (d) { p.ell(cx + d * R, cy - R * .8, R * .32, R * .32, body); p.ell(cx + d * R, cy - R * .8, R * .17, R * .17, light); });
      p.ell(cx, cy, R + br, R * .92 + br, body); p.ell(cx, cy + R * .32, R * .42, R * .3, light); p.ell(cx, cy + R * .2, R * .11, R * .08, "#3B2A20");
      var o = max(0, min(1, (G.wake - .3) / .7));
      [-.38, .38].forEach(function (d) { var ex = cx + d * R, ey = cy - R * .18; if (o < .08) G.smile(p, ex - R * .13, ey - R * .08, R * .26, R * .16, "#3B2A20", max(3, R * .04)); else { p.ell(ex, ey, R * .13, R * .13 * o, "#fff"); p.ell(ex, ey, R * .07, R * .07 * o, "#3B2A20"); } });
      if (up > 0) G.smile(p, cx - R * .2, cy + R * .25, R * .4, R * .25, "#3B2A20", max(3, R * .035));
      if (G.wake < .5) [.9, 1.2, 1.5].forEach(function (k, i) { p.ctx.globalAlpha = .8 * (1 - G.wake * 2); var dr = G.anim ? (G.t * .4 + i * .33) % 1 : i * .3; p.text("z", cx + R * (.8 + i * .25), cy - R * (1.1 + dr * .9), R * .4, R * .4, R * .2 * k, low ? "#5A645F" : "#fff"); p.ctx.globalAlpha = 1; });
      p.rect(w * .3, h * .84, w * .4, 16, 8, "rgba(0,0,0,.15)"); p.rect(w * .3, h * .84, w * .4 * G.wake, 16, 8, G.c("#9AA79F", "#FFD166"));
      p.text(up > 0 ? tl("Dzień dobry, misiu!") : tl("Obudź misia głosem."), 10, h * .88, w - 20, h * .1, max(24, h * .045), low || night < .5 ? "#282828" : "#fff"); G.over(p);
    };
    return G;
  };

  // ------------------------------------------------------------ ✈️ samolot
  K.plane = function (s, low, anim) {
    var G = Base(s, low, anim), scroll = 0, stars = [], spawn = 0; G.y = .5;
    function yy(v) { return G.H * .85 - v * G.H * .7; }
    G.tick = function (st, dt) {
      G.base(dt);
      if (st.kind === "voice" && st.f0) G.y += (st.pitch - G.y) * min(1, (low ? 3 : 5) * dt); else if (!st.active) G.y += (.15 - G.y) * min(1, .4 * dt);
      var v = st.active ? .12 : .04; scroll += v * dt; spawn -= dt;
      if (spawn <= 0 && stars.length < 3) { stars.push([1.05, stars.length ? (stars[stars.length - 1][1] < .5 ? .8 : .2) : .2]); spawn = 3.5; }
      stars = stars.filter(function (q) {
        q[0] -= v * dt * 1.6;
        if (Math.abs(q[0] - .22) < .04 && Math.abs(q[1] - G.y) < .14) { G.reward(q[0] * G.W, yy(q[1])); return false; }
        return q[0] > -.05;
      });
    };
    G.draw = function (p, w, h) {
      G.sky(p, G.c("#E4EAEE", "#7EC8F5"), G.c("#EEF0EE", "#E3F4FF"));
      for (var i = 0; i < 5; i++) { var m = (i * .27 - scroll * .5) % 1.3, cx = ((m < 0 ? m + 1.3 : m) - .15) * w, cy = h * (.15 + .15 * (i % 3)); p.ell(cx, cy, 60, 22, G.c("#F4F5F3", "#fff")); p.ell(cx + 30, cy - 10, 40, 20, G.c("#F4F5F3", "#fff")); }
      p.text("wysoko", 12, yy(1) - 14, 140, 28, 20, "#44505A", "left"); p.text("nisko", 12, yy(0) - 4, 140, 28, 20, "#44505A", "left");
      stars.forEach(function (q) { G.star(p, q[0] * w, yy(q[1]), max(18, h * .035), G.c("#B9B49E", "#FFC93C")); });
      var x = w * .22, y = yy(G.y), r = max(28, h * .05), col = G.c("#8C9AA3", "#E74C3C");
      p.rect(x - r * 1.6, y - r * .35, r * 3.2, r * .7, r * .35, col); G.poly(p, [[x - r * .2, y], [x - r * .9, y + r], [x + r * .3, y]], col); G.poly(p, [[x - r * 1.4, y - r * .2], [x - r * 1.8, y - r * .9], [x - r, y - r * .2]], col);
      for (i = 0; i < 3; i++) p.ell(x + r * (.2 + i * .4), y - r * .05, r * .12, r * .12, "#fff");
      G.caption(p, tl("Wyższe „uuuu” podnosi samolot, niższe obniża."), .9); G.over(p);
    };
    return G;
  };

  // ------------------------------------------------------------ 🐍 wąż i pszczoła
  K.snake = function (s, low, anim) {
    var G = Base(s, low, anim), rest = 0, last = ""; G.snake = G.bee = 0;
    G.tick = function (st, dt) {
      G.base(dt); last = st.active ? st.kind : "";
      if (rest > 0) { rest -= dt; if (rest <= 0) G.snake = G.bee = 0; return; }
      if (last === "hiss") { G.snake = min(1, G.snake + dt / s.snake_need_s); if (G.snake >= 1) { rest = 2.5; G.reward(G.W * .88, G.H * .72); } }
      else if (last === "voice") { G.bee = min(1, G.bee + dt / s.snake_need_s); if (G.bee >= 1) { rest = 2.5; G.reward(G.W * .88, G.H * .3); } }
    };
    G.draw = function (p, w, h) {
      G.sky(p, G.c("#E8EEE9", "#C9F0FF"), G.c("#DDE6DF", "#E8FFE0")); G.box(p, 0, h * .55, w, h * .45, G.c("#CBD8CC", "#9BDB7E"));
      var x0 = w * .12, x1 = w * .82, fx = w * .9, i;
      for (i = 0; i < 6; i++) p.ell(fx + cos(i * PI / 3) * 22, h * .3 + sin(i * PI / 3) * 22, 16, 16, G.c("#E3C6D2", "#FF7AB6"));
      p.ell(fx, h * .3, 14, 14, G.c("#E8DDB0", "#FFD166")); p.ell(fx, h * .72, 26, 24, G.c("#D9B3B3", "#E63946"));
      var bx = x0 + (x1 - x0) * G.bee, by = h * .3 + (G.anim ? sin(G.t * 6) * 6 : 0);
      p.ell(bx, by, 34, 24, G.c("#E0D7A8", "#FFD43B")); G.box(p, bx - 10, by - 22, 7, 44, G.c("#5B5B5B", "#222")); G.box(p, bx + 6, by - 22, 7, 44, G.c("#5B5B5B", "#222"));
      p.ell(bx - 4, by - 30, 16, 12, "rgba(255,255,255,.75)"); p.ell(bx + 12, by - 28, 14, 10, "rgba(255,255,255,.75)");
      var sx = x0 + (x1 - x0) * G.snake, sy = h * .72, ph = G.anim && last === "hiss" ? G.t * 4 : 0;
      for (i = 9; i >= 0; i--) p.ell(sx - i * 14, sy + sin(i * .8 + ph) * 8, 16 - i * .6, 16 - i * .6, G.c("#A7BFA9", "#2FBF71"));
      p.ell(sx + 6, sy - 6, 5, 5, "#fff");
      G.caption(p, { hiss: tl("Sssss… wąż pełznie"), voice: tl("Bzzz… pszczoła leci"), blow: tl("Fffu… dmuchanie") }[last] || tl("„Sss” dla węża, „zzz” dla pszczoły")); G.over(p);
    };
    return G;
  };

  // ------------------------------------------------------------ 🌼 dmuchawiec
  K.dandelion = function (s, low, anim) {
    var G = Base(s, low, anim), N = 24, fly = [], rest = 0, hint = ""; G.blown = 0;
    G.tick = function (st, dt) {
      G.base(dt); hint = "";
      fly = fly.filter(function (q) { return q[0] < G.W + 30 && q[1] > -30; }); fly.forEach(function (q) { q[0] += q[2] * dt; q[1] += q[3] * dt; q[3] -= 4 * dt; });
      if (rest > 0) { rest -= dt; if (rest <= 0) G.blown = 0; return; }
      if (st.active && st.kind === "blow") {
        var b = floor(G.blown * N), cx = G.W * .4, cy = G.H * .38; G.blown = min(1, G.blown + dt / s.blow_need_s * (.6 + st.level));
        for (var i = b; i < floor(G.blown * N); i++) fly.push([cx + cos(2 * PI * i / N) * 60, cy + sin(2 * PI * i / N) * 60, 120 + Math.random() * 140, -60 + Math.random() * 50]);
        if (G.blown >= 1) { rest = 3; G.reward(cx, cy); }
      } else if (st.active && st.kind === "voice") hint = tl("Dmuchnij bez głosu: fffuuu");
    };
    G.draw = function (p, w, h) {
      G.sky(p, G.c("#E6ECEE", "#A8DBFF"), G.c("#EEF0EE", "#F2FBFF")); G.box(p, 0, h * .8, w, h * .2, G.c("#CDD8CE", "#7CCB6A"));
      var cx = w * .4, cy = h * .38; p.line(cx, cy + 20, cx, h * .82, G.c("#8FA390", "#3E8E41"), 6);
      for (var i = floor(G.blown * N); i < N; i++) { var ex = cx + cos(2 * PI * i / N) * 60, ey = cy + sin(2 * PI * i / N) * 60; p.line(cx, cy, ex, ey, "#A0A0A0", 2); p.ell(ex, ey, 7, 7, "#fff", "#A0A0A0", 1.5); }
      p.ell(cx, cy, 12, 12, G.c("#B9A98A", "#A47148"));
      fly.forEach(function (q) { p.line(q[0], q[1], q[0] - 10, q[1] + 10, "#969696", 2); p.ell(q[0], q[1], 6, 6, "#fff", "#A0A0A0", 1); });
      G.caption(p, rest > 0 ? tl("Fruu! Wszystkie nasionka poleciały.") : hint || tl("Dmuchaj cicho: fffuuu"), .87); G.over(p);
    };
    return G;
  };

  // ------------------------------------------------------------ 🐭 myszka i kotek
  K.mouse = function (s, low, anim) {
    var G = Base(s, low, anim), lo = s.mouse_lo, hi = s.mouse_hi <= lo ? min(1, lo + .2) : s.mouse_hi, eye = 0, pause = 0, zone = "", level = 0, rest = 0; G.progress = 0;
    G.tick = function (st, dt) {
      G.base(dt); level = st.active ? st.level : 0; pause = max(0, pause - dt);
      if (rest > 0) { rest -= dt; if (rest <= 0) G.progress = 0; eye = max(0, eye - dt * .5); return; }
      if (!st.active) zone = "";
      else if (st.level > hi) { zone = "loud"; eye = 1; pause = 1; }
      else if (st.level >= lo) { zone = "ok"; if (pause <= 0) G.progress = min(1, G.progress + dt / s.mouse_need_s); }
      else zone = "quiet";
      if (zone !== "loud") eye = max(0, eye - dt * .5);
      if (G.progress >= 1) { rest = 3; G.reward(G.W * .86, G.H * .7); }
    };
    G.draw = function (p, w, h) {
      G.sky(p, G.c("#E9ECE8", "#FFF1D6"), G.c("#DCE2DC", "#F6DDB8")); var fy = h * .74; G.box(p, 0, fy, w, h - fy, G.c("#CBD2CB", "#C98F5A"));
      var cx = w * .5, cy = h * .42, R = min(w, h) * .13, cat = G.c("#B9B3AA", "#F2A65A"), hx = cx - R * .65, hy = cy + R * .05, br = eye < .3 ? sin(G.t * 1.2) * R * .03 : 0;
      p.ell(cx, cy + R * .9, R * 2, R * .45, G.c("#D5D9DD", "#B7A3E0")); p.ell(cx + R * .5, cy + R * .35, R * 1.25, R * .62 + br, cat);
      [-.45, .45].forEach(function (d) { G.poly(p, [[hx + d * R - R * .25, hy - R * .35], [hx + d * R, hy - R * .95], [hx + d * R + R * .25, hy - R * .35]], cat); });
      p.ell(hx, hy, R * .62, R * .55, cat); G.smile(p, hx - R * .38, hy - R * .12, R * .22, R * .14, "#5A4636", max(2, R * .05));
      if (eye > .3) { p.ell(hx + R * .27, hy - R * .05, R * .11, R * .11 * eye, "#FFF7D6"); p.ell(hx + R * .27, hy - R * .05, R * .04, R * .09 * eye, "#3A2E1F"); p.ell(hx, hy + R * .25, R * .1, R * .13 * eye, "#8C4A3A"); }
      else { G.smile(p, hx + R * .16, hy - R * .12, R * .22, R * .14, "#5A4636", max(2, R * .05)); p.text("z", hx + R * .5, hy - R * (1 + (G.anim ? (G.t * .3) % 1 : .3) * .5), R * .4, R * .4, R * .3, "#5A5A78"); }
      var x1 = w * .84; G.poly(p, [[x1 + 10, fy], [x1 + 70, fy], [x1 + 70, fy - 40]], G.c("#E3DAB3", "#FFD43B"));
      var mx = w * .14 + (x1 - w * .14) * G.progress, my = fy - 18 + (zone === "ok" && pause <= 0 && G.anim ? sin(G.t * 12) * 3 : 0), mc = G.c("#A9A9A9", "#9AA0A6"), c = p.ctx;
      c.beginPath(); c.moveTo(mx - 28, my + 4); c.bezierCurveTo(mx - 50, my - 10, mx - 60, my + 16, mx - 76, my); c.strokeStyle = "#7D8287"; c.lineWidth = 3; c.stroke();
      p.ell(mx, my, 30, 18, mc); p.ell(mx + 26, my - 6, 14, 12, mc); p.ell(mx + 22, my - 20, 9, 9, "#E8B4B8"); p.ell(mx + 32, my - 8, 2.6, 2.6, "#222");
      var bx = w - 40, by = h * .18, bh = h * .5; p.rect(bx, by, 18, bh, 9, "rgba(0,0,0,.1)"); G.box(p, bx, by + bh * (1 - hi), 18, bh * (hi - lo), G.c("#9DC7A6", "#7BD389")); p.rect(bx - 6, by + bh * (1 - min(1, level)) - 3, 30, 6, 3, "#2D3047");
      G.caption(p, rest > 0 ? tl("Myszka ma ser!") : { loud: tl("Ciii… kotek śpi. Spokojniej."), quiet: tl("Troszkę głośniej."), ok: tl("Dobrze, myszka idzie.") }[zone] || tl("Mów spokojnie, a myszka pójdzie po ser.")); G.over(p);
    };
    return G;
  };

  // ------------------------------------------------------------ 🦜 papuga echo
  K.parrot = function (s, low, anim) {
    var G = Base(s, low, anim), left = 0, heard = false; G.praise = false; G.phase = "listen";
    G.setup = function () { if (G.mic) G.mic.capture(4); };
    G.tick = function (st, dt) {
      G.base(dt);
      if (G.phase === "listen") {
        heard = st.active || heard; var u = G.mic && G.mic.take(s.parrot_pause_s);
        if (u) { left = max(.6, Voice.play(Voice.parrot(u, 1.25))) + .1; G.phase = "speak"; heard = false; G.reward(G.W * .55, G.H * .3); }
      } else {                                          // mikrofon słyszy papugę, tego nie powtarzamy
        left -= dt; if (G.mic) G.mic.clearCapture();
        if (left <= 0) { if (G.phase === "speak") { G.phase = "cool"; left = .4; } else G.phase = "listen"; }
      }
    };
    G.draw = function (p, w, h) {
      G.sky(p, G.c("#E6ECE8", "#C8F2D9"), G.c("#EEF0EE", "#F4FFF6")); p.rect(w * .2, h * .66, w * .6, 18, 9, G.c("#B8AE9C", "#8B5E3C"));
      var sp = G.phase === "speak", cx = w / 2, cy = h * .47 - (sp ? Math.abs(sin(G.t * (low ? 3 : 9))) * (G.anim ? 22 : 8) : 0), R = min(w, h) * .16, body = G.c("#A7B5AA", "#2ECC71");
      if (G.phase === "listen") { p.ctx.globalAlpha = .6; p.rect(cx - R * 1.9, h * .08, R * 3.8, h * .7, 28, null, G.c("#7D9483", "#2ECC71"), 10); p.ctx.globalAlpha = 1; }
      G.poly(p, [[cx - R * .2, cy + R * .8], [cx - R * .5, cy + R * 1.9], [cx + R * .2, cy + R * 1.9], [cx + R * .3, cy + R * .8]], G.c("#C9B8A8", "#3498DB"));
      p.ell(cx, cy + R * .35, R * .75, R * .95, body); p.ell(cx + R * .1, cy - R * .55, R * .55, R * .5, body); p.ell(cx - R * .35, cy + R * .4, R * .35, R * .7, G.c("#8FA195", "#1E9E57"));
      G.poly(p, [[cx + R * .5, cy - R * .6], [cx + R, cy - R * (sp && floor(G.t * 4) % 2 ? .2 : .45)], [cx + R * .5, cy - R * .3]], G.c("#D8C9A8", "#F7C548"));
      p.ell(cx + R * .28, cy - R * .65, R * .13, R * .13, "#fff"); p.ell(cx + R * .3, cy - R * .65, R * .06, R * .06, "#222");
      G.caption(p, sp ? tl("Papuga powtarza…") : G.phase === "listen" ? (heard ? tl("Słucham…") : tl("Twoja kolej! Powiedz coś do papugi.")) : "", .82); G.over(p);
    };
    return G;
  };

  // ------------------------------------------------------------ 🚂 pociąg na światłach
  var ANIMALS = ["🐰", "🐻", "🦊", "🐸", "🐷", "🐥", "🐼", "🐨"];
  K.train = function (s, low, anim) {
    var G = Base(s, low, anim), silence = 0, board = 0, red = false, rest = 0; G.mode = "GO"; G.progress = 0; G.boarded = [];
    G.tick = function (st, dt) {
      G.base(dt);
      if (rest > 0) { rest -= dt; if (rest <= 0) { G.boarded = []; G.progress = 0; G.mode = "GO"; } return; }
      if (G.mode === "GO") { if (st.active) G.progress = min(1, G.progress + dt / s.train_need_s); if (G.progress >= 1) { G.mode = "WAIT"; silence = 0; } }
      else if (G.mode === "WAIT") {
        red = st.active; silence = st.active ? 0 : silence + dt;
        if (silence >= s.train_wait_s) { G.mode = "BOARD"; board = 1.2; G.boarded.push(ANIMALS[G.boarded.length % 8]); G.reward(G.W * .8, G.H * .5); }
      } else if (G.mode === "BOARD") { board -= dt; if (board <= 0) { if (G.boarded.length >= s.train_stations) { rest = 3; G.mode = "DONE"; } else { G.mode = "GO"; G.progress = 0; } } }
    };
    G.draw = function (p, w, h) {
      G.sky(p, G.c("#E4EAEE", "#9FD8FF"), G.c("#EEF0EE", "#E9F7FF")); var g = h * .7, i; G.box(p, 0, g, w, h - g, G.c("#CDD5CE", "#8BD17C"));
      for (i = 0; i <= w / 40; i++) G.box(p, i * 40, g + 8, 22, 10, G.c("#9A8F85", "#7A5C45")); G.box(p, 0, g + 6, w, 4, "#8A8F94");
      var sx = w * .8; G.box(p, sx - 40, g - 24, w * .2 + 40, 24, G.c("#D7CFC4", "#E8C07D")); G.box(p, sx + 70, g - 150, 10, 130, "#555"); p.rect(sx + 55, g - 230, 40, 92, 10, "#555");
      var on = G.mode === "GO" ? (G.progress >= .85 ? 1 : 2) : G.mode === "WAIT" ? (silence >= s.train_wait_s * .6 ? 1 : 0) : 2;
      ["#E74C3C", "#F1C40F", "#2ECC71"].forEach(function (c, k) { p.ell(sx + 75, g - 214 + k * 28, 11, 11, on === k ? c : "#3C3C3C"); });
      if (G.mode === "GO" || G.mode === "WAIT") G.emoji(p, sx + 25, g - 58 + (G.anim ? sin(G.t * 3) * 3 : 0), 46, ANIMALS[G.boarded.length % 8]);
      var tx = w * .08 + (sx - 90 - w * .08) * (G.mode === "GO" ? G.progress : 1);
      for (i = 0; i < max(1, G.boarded.length + (G.mode === "WAIT" ? 1 : 0)); i++) { var wx = tx - 110 - i * 92; if (G.boarded[i]) G.emoji(p, wx + 42, g - 76, 34, G.boarded[i]); p.rect(wx, g - 58, 84, 50, 8, G.c("#AAB5AD", "#3498DB")); p.ell(wx + 18, g - 4, 10, 10, "#333"); p.ell(wx + 66, g - 4, 10, 10, "#333"); }
      p.rect(tx - 20, g - 76, 100, 68, 10, G.c("#8C9AA3", "#E74C3C")); G.box(p, tx + 42, g - 104, 22, 30, G.c("#8C9AA3", "#E74C3C")); G.box(p, tx - 8, g - 66, 32, 26, "#FFE9A8"); p.ell(tx, g - 4, 13, 13, "#333"); p.ell(tx + 54, g - 4, 13, 13, "#333");
      if (G.mode === "GO" && G.anim) for (i = 0; i < 3; i++) { var f = (G.t * .8 + i * .33) % 1; p.ell(tx + 53 - f * 60, g - 110 - f * 70, 10 + f * 14, 8 + f * 10, "rgba(255,255,255,.6)"); }
      G.caption(p, G.mode === "GO" ? (G.progress < .85 ? tl("Zielone! „Czu-czu” albo „uuu” i jedziemy.") : tl("Uwaga, stacja!")) : G.mode === "WAIT" ? (red ? tl("Ciii… zwierzątko czeka.") : tl("Cisza… zwierzątko wsiada.")) : G.mode === "BOARD" ? tl("Wsiadło!") : tl("Wszyscy jadą!"), .86); G.over(p);
    };
    return G;
  };

  // ------------------------------------------------------------ 🪟 zaparowane okno
  K.fog = function (s, low, anim) {
    var G = Base(s, low, anim), order = [], rest = 0, recent = [], img = null, i; G.praise = false; G.cleared = 0; G.card = [1, "", "piesek", "🐶"];
    for (i = 0; i < 24; i++) order.push(i);
    G.setup = function () { next(); };
    function next() {
      var fresh = (G.cards || []).filter(function (c) { return recent.indexOf(c[2]) < 0; }); if (!fresh.length) fresh = G.cards || [];
      if (fresh.length) { G.card = fresh[floor(Math.random() * fresh.length)]; recent = recent.concat(G.card[2]).slice(-5); }
      img = null; var f = C.vocab.symbols[G.card[2]]; if (f) { img = new Image(); img.src = "symbols/" + f; }
      G.cleared = 0; order.sort(function () { return Math.random() - .5; });
    }
    G.tick = function (st, dt) {
      G.base(dt);
      if (rest > 0) { rest -= dt; if (rest <= 0) next(); return; }
      if (st.active) G.cleared = min(1, G.cleared + dt / s.fog_need_s * (.6 + st.level));
      if (G.cleared >= 1) { rest = 4; G.reward(G.W / 2, G.H * .2); if (G.say) G.say(G.card[2]); }
    };
    G.draw = function (p, w, h) {
      G.sky(p, G.c("#E9ECEA", "#DDEBF7"), G.c("#EEF0EE", "#F5F9FC")); var d = min(w * .62, h * .68), x = (w - d) / 2, y = h * .1, c = p.ctx, base = low ? "238,241,243" : "222,232,240", frame = G.c("#C8C2B8", "#A9774C");
      p.rect(x - 16, y - 16, d + 32, d + 32, 18, frame); G.box(p, x, y, d, d, "#fff");
      if (img && img.complete && img.naturalWidth) c.drawImage(img, x + d * .15, y + d * .15, d * .7, d * .7); else if (!img) G.emoji(p, x + d / 2, y + d / 2, d * .55, G.card[3]);
      c.save(); c.beginPath(); c.rect(x, y, d, d); c.clip();
      for (var j = 0; j < 24; j++) {
        var a = max(0, min(1, 1 - (G.cleared * 24 - order.indexOf(j)))); if (a <= 0) continue;
        var gx = x + (j % 6 + .5) * d / 6, gy = y + (floor(j / 6) + .5) * d / 4, R = d / 4 * .8, g = c.createRadialGradient(gx, gy, 0, gx, gy, R);
        g.addColorStop(0, "rgba(" + base + "," + .97 * a + ")"); g.addColorStop(.62, "rgba(" + base + "," + .97 * a + ")"); g.addColorStop(1, "rgba(" + base + ",0)"); c.fillStyle = g; c.fillRect(gx - R, gy - R, 2 * R, 2 * R);
      }
      c.fillStyle = "rgba(" + base + "," + .35 * (1 - G.cleared) + ")"; c.fillRect(x, y, d, d); c.restore();
      if (rest <= 0) { G.box(p, x + d / 2 - 5, y, 10, d, frame); G.box(p, x, y + d / 2 - 5, d, 10, frame); }
      G.caption(p, rest > 0 ? G.card[2].charAt(0).toUpperCase() + G.card[2].slice(1) + "!" : tl("Dmuchaj albo mów, a mgła zniknie."), .86); G.over(p);
    };
    return G;
  };

  // ------------------------------------------------------------ 🥁 dzięcioł
  var PAT = { 1: ["SS", "SSS", "L", "SL", "SSSS"], 2: ["SL", "LS", "SSL", "LL", "SLS"], 3: ["SLS", "SSLL", "LSL", "SLSS", "LSSL"] }, FOREST = ["🐿️", "🦉", "🦔", "🐦", "🦊", "🐞", "🐌", "🦋"];
  K.woodpecker = function (s, low, anim) {
    var G = Base(s, low, anim), pats = PAT[s.wood_level] || PAT[1], pi = 0, tries = 0, left = 1, shown = 0, peck = 0, since = 0, heard = false, note = "", steps = [], dt0 = 0; G.praise = false; G.pattern = pats[0]; G.got = ""; G.phase = "intro"; G.friends = 0;
    function demo() { G.phase = "demo"; shown = 0; G.got = ""; steps = []; var t = .4; G.pattern.split("").forEach(function (c) { var d = c === "L" ? .7 : .18; steps.push([t, c, d]); t += d + .4; }); left = t + .2; dt0 = 0; }
    function cls(d) { return d < .06 ? "" : d < .4 ? "S" : "L"; }
    function judge() {
      if (G.got.slice(0, G.pattern.length) === G.pattern) { G.friends++; G.reward(G.W * .3, G.H * .35); note = tl("Tak samo! Ktoś wygląda z dziupli."); tries = 0; pi = (pi + 1) % pats.length; }
      else if (++tries >= 3) { note = tl("Spróbujemy innego rytmu."); tries = 0; pi = (pi + 1) % pats.length; } else note = tl("Posłuchaj jeszcze raz.");
      G.next = pats[pi]; G.phase = "show"; left = 2.2;
    }
    G.tick = function (st, dt) {
      G.base(dt); peck = max(0, peck - dt);
      if (G.phase === "intro") { left -= dt; if (left <= 0) demo(); }
      else if (G.phase === "demo") {
        dt0 += dt; while (shown < steps.length && dt0 >= steps[shown][0]) { Voice.play(Voice.knock(steps[shown][1] === "L")); peck = steps[shown][2]; shown++; }
        left -= dt; if (left <= 0) { G.phase = "cool"; left = .4; }
      } else if (G.phase === "cool") { left -= dt; if (left <= 0) { G.phase = "listen"; heard = false; since = 0; } }
      else if (G.phase === "listen") {
        st.events.forEach(function (e) { if (e[0] === "onset") heard = true; else if (e[0] === "end" && heard) G.got += cls(e[1]); });
        since = st.active ? 0 : since + dt; if (G.got.length >= G.pattern.length || (G.got && since >= 1.5)) judge();
      } else { left -= dt; if (left <= 0) { G.pattern = G.next; demo(); } }
    };
    function marks(p, t, cx, y, z, col) { var tot = 0, x; t.split("").forEach(function (c) { tot += z * (c === "L" ? 2.6 : 1) + z * .8; }); x = cx - (tot - z * .8) / 2; t.split("").forEach(function (c) { if (c === "L") p.rect(x, y - z * .25, z * 2.6, z * .5, z * .25, col); else p.ell(x + z / 2, y, z / 2, z / 2, col); x += z * (c === "L" ? 2.6 : 1) + z * .8; }); }
    G.draw = function (p, w, h) {
      G.sky(p, G.c("#E6ECE8", "#CFEFD2"), G.c("#EEF0EE", "#F3FFF0")); var tx = w * .22, by = h * .3, bx = tx + 62 - (peck > 0 && floor(G.t * (low ? 6 : 10)) % 2 ? 10 : 0), px = w * .7, z = max(18, h * .04);
      G.box(p, tx - 45, h * .12, 90, h * .88, G.c("#B4A99A", "#8B5E3C")); p.ell(tx, h * .1, w * .2, h * .14, G.c("#C4CFC6", "#5DBB63")); p.ell(tx, h * .46, 32, 40, "#4A3626"); if (G.friends) G.emoji(p, tx, h * .46, 44, FOREST[(G.friends - 1) % 8]);
      p.ell(bx + 20, by + 20, 22, 34, G.c("#B6BCC2", "#2D3047")); p.ell(bx + 14, by - 18, 16, 16, G.c("#D9B3B3", "#E63946")); G.poly(p, [[bx + 2, by - 22], [bx - 22, by - 16], [bx + 2, by - 12]], G.c("#E3DAB3", "#F7C548")); p.ell(bx + 10, by - 21, 4, 4, "#fff");
      p.rect(px - w * .27, h * .18, w * .54, h * .46, 20, "rgba(255,255,255,.8)"); p.text(tl("Dzięcioł"), px - w * .25, h * .2, w * .5, h * .06, max(20, h * .035), "#3C3C3C"); p.text(tl("Ty"), px - w * .25, h * .41, w * .5, h * .06, max(20, h * .035), "#3C3C3C");
      marks(p, G.phase === "demo" || G.phase === "intro" ? G.pattern.slice(0, shown) : G.pattern, px, h * .33, z, G.c("#7D9483", "#8B5E3C")); marks(p, G.got, px, h * .55, z, G.c("#6F7F76", "#2E86DE"));
      G.caption(p, { intro: tl("Posłuchaj dzięcioła…"), demo: tl("Posłuchaj dzięcioła…"), cool: tl("Teraz Ty!"), listen: tl("Teraz Ty! ● krótko „pa”, ▬ długo „baaa”"), show: note }[G.phase], .84); G.over(p);
    };
    return G;
  };

  // ------------------------------------------------------------ 🌈 zjeżdżalnia na tęczy
  K.rainbow = function (s, low, anim) {
    var G = Base(s, low, anim), dir = 1, glide = false, p0 = 0, pos = 0, gap = 0, rest = 0; G.best = 0;
    function pt(k) { var R = min(G.W * .42, G.H * .66) * .86, a = dir > 0 ? PI - k * PI / 2 : PI / 2 - k * PI / 2; return [G.W / 2 + cos(a) * R, G.H * .82 - sin(a) * R]; }
    G.tick = function (st, dt) {
      G.base(dt); pos += (G.best - pos) * min(1, 6 * dt);
      if (rest > 0) { rest -= dt; if (rest <= 0) { dir = -dir; G.best = pos = 0; } return; }
      if (st.active && st.kind === "voice" && st.f0) {
        gap = 0; if (!glide) { glide = true; p0 = st.pitch; }
        G.best = max(G.best, min(1, (st.pitch - p0) * dir / max(.05, s.rainbow_span)));
        if (G.best >= 1) { rest = 2.5; glide = false; G.reward.apply(G, pt(1)); }
      } else { gap += dt; if (gap > .25) { glide = false; G.best = max(0, G.best - dt * .5); } }
    };
    G.draw = function (p, w, h) {
      G.sky(p, G.c("#E4EAEE", "#A8DBFF"), G.c("#EEF0EE", "#F2FBFF")); var cx = w / 2, cy = h * .82, R = min(w * .42, h * .66), c = p.ctx, g = pt(1), q = pt(pos), r = max(16, h * .035);
      G.c(["#D7C9C9", "#DDD3C6", "#DEDAC6", "#CBD6CB", "#C6D2DA", "#CCC8DA", "#D6CCD9"], ["#FF595E", "#FF924C", "#FFCA3A", "#8AC926", "#1982C4", "#4267AC", "#6A4C93"]).forEach(function (col, i) { c.beginPath(); c.arc(cx, cy, R * .86 + (3 - i) * R * .045, PI, 2 * PI); c.strokeStyle = col; c.lineWidth = R * .045 + 1; c.lineCap = "butt"; c.stroke(); });
      G.box(p, 0, cy, w, h - cy, G.c("#CDD8CE", "#7CCB6A")); G.star(p, g[0], g[1] - 34, 18, G.c("#D8D2BE", "#FFD166"));
      c.beginPath(); c.moveTo(q[0], q[1] - r * 1.8); c.bezierCurveTo(q[0] + r * 1.2, q[1] - r * .4, q[0] + r, q[1] + r, q[0], q[1] + r); c.bezierCurveTo(q[0] - r, q[1] + r, q[0] - r * 1.2, q[1] - r * .4, q[0], q[1] - r * 1.8); p.style(G.c("#9FB3C8", "#3FA9F5"), "#fff", 2);
      p.ell(q[0] - r * .3, q[1] - r * .1, r * .18, r * .18, "#fff"); p.ell(q[0] + r * .3, q[1] - r * .1, r * .18, r * .18, "#fff");
      G.caption(p, rest > 0 ? tl("Hop! Jedziemy dalej.") : dir > 0 ? tl("Z niskiego do wysokiego: uuuUUU!") : tl("Z wysokiego do niskiego: UUUuuu…")); G.over(p);
    };
    return G;
  };

  // ------------------------------------------------------------ 🌙 usypianie misia (oddech)
  K.sleep = function (s, low, anim) {
    var G = Base(s, low, anim), pace = C.voice.paces[s.breath_pace], IN = pace[0], OUT = pace[1], pet = C.voice.pets[s.sleep_pet], nose = s.breath_mode === "nose", ex = false, exT = 0, gapT = 0, quiet = 0, lastGap = null, stir = 0, rest = 0, res = "", gt = 0;
    G.praise = false; G.sleep = 0; G.good = 0; G.breaths = 0; G.guide = false;       // guide: bez mikrofonu usypia sam rytm koła
    function count() { G.good++; res = "good"; G.sleep = min(1, G.good / s.breath_need); if (G.good >= s.breath_need) { rest = 5; G.reward(G.W / 2, G.H * .3); } }
    function phase() { var t = gt % (IN + OUT); return t < IN ? ["in", t / IN] : ["out", (t - IN) / OUT]; }
    G.tick = function (st, dt) {
      G.base(dt); var cyc = IN + OUT, prev = gt; gt += dt; stir = max(0, stir - dt * .6);
      if (rest > 0) { rest -= dt; if (rest <= 0) { G.sleep = 0; G.good = 0; } return; }
      if (G.guide) { if (floor(gt / cyc) > floor(prev / cyc)) { G.breaths++; count(); } return; }
      if (st.active && (st.kind === "voice" || st.level > s.breath_loud)) {
        if (stir < .5) { G.sleep = max(0, G.sleep - .15); G.good = max(0, G.good - 1); }
        stir = 1; res = "loud"; ex = false; exT = gapT = 0; return;
      }
      var e = st.kind !== "voice" && ((st.active && (st.kind === "blow" || st.kind === "hiss")) || (nose && st.db - st.noise_db >= 4 && st.f0 <= 0));
      if (e) { if (!ex) { ex = true; lastGap = G.breaths ? gapT : null; exT = 0; } exT += dt; quiet = 0; }
      else if (ex) {
        quiet += dt;
        if (quiet >= (nose ? .5 : .3)) {
          ex = false; G.breaths++;
          if (exT < .75 * OUT) res = "short"; else if (lastGap === null || (lastGap >= .5 && lastGap <= max(exT, IN * 1.5))) count(); else res = "fast";
          gapT = quiet;
        }
      } else gapT += dt;
    };
    G.draw = function (p, w, h) {
      G.sky(p, mix(G.c("#E4E6E8", "#DDE8F3"), G.c("#B9BDC2", "#9FB0C8"), G.sleep), mix(G.c("#D6DADD", "#C9D8EA"), G.c("#A9AEB4", "#8C9DB8"), G.sleep));
      var cx = w / 2, cy = h * .5, R = min(w, h) * .24, f = phase(), k = .5 - .5 * cos(PI * f[1]), sc = 1 + .25 * (f[0] === "in" ? k : 1 - k), i;
      p.ell(cx, cy, R * 1.25 * sc, R * 1.25 * sc, null, G.c("rgba(142,149,156,.6)", "rgba(95,128,170,.6)"), max(3, R * .05));
      p.ell(cx, cy + R * .55, R * 1.15, R * .35, G.c("#EDEDED", "#F4EEE2")); G.emoji(p, cx, cy - stir * R * .12, R * 1.25, pet[0], 1 - .25 * G.sleep);
      p.rect(cx - R * 1.05, cy + R * .4 + (1 - G.sleep) * R * .15, R * 2.1, R * .6, R * .25, G.c("#CFCFCF", "#B9C9E6"));
      if (G.sleep > .3) for (i = 0; i < 1 + floor(G.sleep * 2.99); i++) p.text("z", cx + R * (.7 + i * .25), cy - R * (1 + i * .3), R * .3, R * .3, R * .28, "#46465A");
      var d = max(8, R * .08); for (i = 0; i < s.breath_need; i++) p.ell(cx - (s.breath_need - 1) * d * 1.5 + i * d * 3, h * .14, d, d, i < G.good ? G.c("#6E6E6E", "#5C7FA8") : "rgba(92,110,140,.25)");
      G.caption(p, rest > 0 ? tl("{0} śpi. Pięknie oddychasz.", pet[1]) : res === "loud" && stir > .2 ? tl("Ciii… spokojnie, cichutko.") : f[0] === "in" ? tl("Wdech nosem…") : nose ? tl("Długi, powolny wydech nosem…") : tl("Długi wydech ustami… fffff"));
    };
    return G;
  };

  // ---------------------------------------------------------------- ekran gry
  // o: { child, cfg, mic (bool), out, help, expired, timeUp }
  function Screen(key, o) {
    var c = o.child, low = !!(c.low_stim || c.grey), S = {}, root = el("div", "screen"), head = el("div", "head"), t = el("div", "t"), badge = el("div", "mic"), stage = el("div", "stage"), cv = el("canvas"), ban = el("div", "banner"), foot = el("div", "foot");
    var g, an = null, raf = 0, last = 0, t0 = Date.now(), paused = false, dead = false, before = 0, lost = 0, mute = 0;
    t.textContent = C.voice.games[key][0]; t.appendChild(badge); head.appendChild(t); head.appendChild(o.help); head.appendChild(closeBtn(o.out));
    stage.appendChild(cv); ban.textContent = tl("👏 😊 👏 Udało się!"); ban.style.display = "none"; stage.appendChild(ban);
    foot.appendChild(btn("", tl("↺ Od nowa"), function () { before += g.rewards; DB.log(c.id, "restart", { track: "voice", mode: key }); make(); }));
    root.appendChild(head); root.appendChild(stage); if (key !== "sleep") root.appendChild(foot);
    function make() {
      Voice.stopPlay(); g = K[key](o.cfg, low, !!c.animations); S.game = g; g.mic = an; g.guide = !an; g.cards = C.vocab.cards.filter(function (x) { return x[0] <= (c.word_level || 1) && x[4] !== undefined && x[1] !== "Dźwięki"; });
      g.say = function (w) { Say.say(w); }; g.onReward = function () {
        if (key !== "parrot" && key !== "sleep" && key !== "fog") { ban.style.display = ""; clearTimeout(S.bt); S.bt = setTimeout(function () { ban.style.display = "none"; }, 2400); }
        if (c.praise && g.praise) Say.say(tl("Brawo!"));
      };
      if (an) an.clearCapture(); if (g.setup) g.setup();
    }
    function status(st) { badge.textContent = !an ? "" : st.calibrating ? tl("Chwila ciszy… słucham tła") : tl("🎤 Mikrofon działa"); }
    function frame(now) {
      if (dead) return; raf = requestAnimationFrame(frame);
      if (now - last < 30) return; var dt = Math.min(.1, (now - last) / 1000); last = now;
      var st = Voice.silent();
      if (an) {
        var fr = Voice.pull(); if (fr.length) lost = 0; else lost += dt;
        if (Say.busy()) mute = .3; else mute = Math.max(0, mute - dt);      // telefon słyszy własnego lektora: tego nie liczymy
        if (!mute) fr.forEach(function (x) { an.process(x); });
        st = an.snapshot(); if (mute) st = Voice.silent();
        status(st); if (lost > 3) { badge.textContent = tl("Mikrofon nie odpowiada. Zamknij inne aplikacje, które go używają."); }
      }
      if (paused || st.calibrating) { if (!paused) paint(); return; }
      g.tick(st, dt); paint();
    }
    function paint() {
      var w = stage.clientWidth, h = stage.clientHeight, d = Math.min(2, window.devicePixelRatio || 1), W = Math.round(w * d), H = Math.round(h * d), x = cv.getContext("2d"), s = Math.min(1, w / 640, h / 420);
      if (!w || !h) return; if (cv.width !== W || cv.height !== H) { cv.width = W; cv.height = H; }
      x.setTransform(d * s, 0, 0, d * s, 0, 0); g.W = w / s; g.H = h / s; g.font = 19 / s; g.draw(Paint(x), g.W, g.H);
    }
    S.root = root; S.begin = function () {
      if (o.mic && window.VoxaAndroid && window.VoxaAndroid.micStart && window.VoxaAndroid.micStart()) { an = Voice.Analyzer(o.cfg.sens, o.cfg.pitch_low_hz, o.cfg.pitch_high_hz); an.calibrate(1.5); }
      else if (o.mic && key !== "sleep") badge.textContent = tl("Nie udało się włączyć mikrofonu.");
      make(); if (!an && !o.mic) badge.textContent = tl("Bez mikrofonu: oddychajcie razem z kołem"); last = performance.now(); raf = requestAnimationFrame(frame);
    };
    S.pause = function (on) { paused = on; if (an) { an.clearCapture(); } };
    S.sleep = function () { if (an) window.VoxaAndroid.micStop(); };
    S.wake = function () { if (an && window.VoxaAndroid.micStart()) an.calibrate(1); };
    S.close = function () {
      dead = true; cancelAnimationFrame(raf); Voice.stopPlay(); if (an) { window.VoxaAndroid.micStop(); an.stopCapture(); }
      var sec = Math.round((Date.now() - t0) / 1000), st = an ? an.stats : null;
      if (sec >= 5) DB.log(c.id, "game", { game: key, s: sec, rewards: before + g.rewards, voiced: st ? Math.round(st.voiced_s) : 0, longest: st ? Math.round(st.longest_s * 10) / 10 : 0 }); DB.save();
    };
    S.expiredCheck = setInterval(function () { if (dead) clearInterval(S.expiredCheck); else if (o.expired() && !paused) { clearInterval(S.expiredCheck); o.timeUp(); } }, 1000);
    return S;
  }
  return { DEF: DEF, kinds: K, Screen: Screen, cfg: function (id) { var o = DB.data(id).settings.voice || {}, r = {}, k; for (k in DEF) r[k] = o[k] === undefined ? DEF[k] : o[k]; return r; } };
})();
if (typeof module !== "undefined") module.exports = Games;
