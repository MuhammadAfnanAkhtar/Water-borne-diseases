/* EWPCharts – dependency-free SVG/HTML charts for the Early Warnings dashboard (window.EWPCharts). */
(function (global) {
  'use strict';
  var NS = 'http://www.w3.org/2000/svg';
  var uidN = 0;
  var uid = function (p) { return (p || 'ewp') + (++uidN); };

  function esc(s) {
    return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c];
    });
  }
  var FALLBACK = {
    ink: '#1d1b2e', ink2: '#4a4860', muted: '#8c8aa0', line: 'rgba(120,110,160,.16)', accent: '#7a5ad8',
    accent600: '#6544c4', accent300: '#b7a3f0', accent100: '#ece6fc', ok: '#3fa56b', warn: '#f0903a',
    danger: '#e5483d', info: '#4b8de0', sevLow: '#58b883', sevMedium: '#e9b43c', sevHigh: '#f0803a',
    sevCritical: '#e5483d', glass: 'rgba(255,255,255,.55)'
  };
  var VARS = { ink: '--ink', ink2: '--ink-2', muted: '--muted', line: '--line', accent: '--accent', accent600: '--accent-600',
    accent300: '--accent-300', accent100: '--accent-100', ok: '--ok', warn: '--warn', danger: '--danger', info: '--info',
    sevLow: '--sev-low', sevMedium: '--sev-medium', sevHigh: '--sev-high', sevCritical: '--sev-critical', glass: '--glass' };
  function colors(el) {
    var cs = getComputedStyle(el), out = {};
    Object.keys(VARS).forEach(function (k) {
      var v = cs.getPropertyValue(VARS[k]).trim();
      out[k] = v || FALLBACK[k];
    });
    return out;
  }
  function fmtOf(cfg){ if (cfg.format) return cfg.format; var suf = cfg.suffix || '', pre = cfg.prefix || ''; return function (v) { return v == null ? '–' : pre + Number(v).toLocaleString('en-US', { maximumFractionDigits: 1 }) + suf; }; }
  var fmtDefault = function (v) { return v == null ? '–' : Number(v).toLocaleString('en-US', { maximumFractionDigits: 1 }); };

  function niceMax(max, ticks) {
    if (!(max > 0)) return { max: ticks, step: 1 };
    var raw = max / ticks, mag = Math.pow(10, Math.floor(Math.log10(raw))), n = raw / mag;
    var step = (n <= 1 ? 1 : n <= 2 ? 2 : n <= 2.5 ? 2.5 : n <= 5 ? 5 : 10) * mag;
    return { max: step * ticks, step: step };
  }
  function shortNum(v) {
    var a = Math.abs(v);
    if (a >= 1e6) return +(v / 1e6).toFixed(1) + 'M';
    if (a >= 1e3) return +(v / 1e3).toFixed(1) + 'k';
    return String(+v.toFixed(1));
  }

  /* ---------- tooltip ---------- */
  function makeTip(root) {
    var tip = document.createElement('div');
    tip.className = 'ewp-tip'; tip.setAttribute('role', 'tooltip'); tip.hidden = true;
    root.appendChild(tip);
    return {
      el: tip,
      show: function (html, x, y, below) {
        tip.innerHTML = html; tip.hidden = false;
        var w = tip.offsetWidth, h = tip.offsetHeight, rw = root.clientWidth;
        var left = Math.max(4, Math.min(rw - w - 4, x - w / 2));
        var top = below ? y + 14 : y - h - 12;
        if (top < 2) top = y + 14;
        tip.style.left = left + 'px'; tip.style.top = top + 'px';
      },
      hide: function () { tip.hidden = true; }
    };
  }

  /* ---------- mount helper ---------- */
  function mount(el, cfg, render) {
    el.classList.add('ewp-chart');
    var state = { cfg: cfg || {}, w: 0, destroyed: false, raf: 0 };
    state.redraw = function () { draw(); };
    function draw() {
      if (state.destroyed) return;
      var w = Math.floor(el.clientWidth);
      if (!w) return;
      state.w = w;
      if (state.cleanup) { state.cleanup(); state.cleanup = null; }
      el.innerHTML = '';
      state.cleanup = render(el, state.cfg, w, state) || null;
    }
    var ro = null;
    if (global.ResizeObserver) {
      ro = new ResizeObserver(function () {
        if (Math.floor(el.clientWidth) === state.w) return;
        cancelAnimationFrame(state.raf); state.raf = requestAnimationFrame(draw);
      });
      ro.observe(el);
    }
    draw();
    return {
      update: function (c) { state.cfg = Object.assign({}, state.cfg, c || {}); state.w = 0; draw(); },
      destroy: function () {
        state.destroyed = true; if (ro) ro.disconnect();
        if (state.cleanup) state.cleanup(); el.innerHTML = '';
      }
    };
  }
  function aria(cfg, fallback) { return 'role="img" aria-label="' + esc(cfg.title || fallback) + '"'; }

  /* ---------- stacked bars ---------- */
  function stackedBars(el, cfg) {
    return mount(el, cfg, function (root, cfg, W, st) {
      var C = colors(root), fmt = fmtOf(cfg), id = uid('sb');
      var labels = cfg.labels || [], series = cfg.series || [], n = labels.length, H = cfg.height || 300;
      var ticks = cfg.yTicks || 5;
      var totals = labels.map(function (_, i) { return series.reduce(function (a, s) { return a + (+s.values[i] || 0); }, 0); });
      var nm = niceMax(Math.max.apply(null, totals.concat([0])), ticks);
      var m = { l: 48, r: 6, t: 14, b: 30 }, iw = W - m.l - m.r, ih = H - m.t - m.b;
      var band = iw / Math.max(n, 1), bw = Math.min(band * 0.8, 64), gap = 3;
      var y = function (v) { return m.t + ih - (v / nm.max) * ih; };
      var active = st.active;
      if (active == null) active = cfg.highlight === 'max' || cfg.highlight === undefined ? totals.indexOf(Math.max.apply(null, totals)) : cfg.highlight;
      var h = '<svg width="' + W + '" height="' + H + '" viewBox="0 0 ' + W + ' ' + H + '" ' + aria(cfg, 'Stacked bar chart') + '>';
      h += '<defs><pattern id="' + id + 'h" width="7" height="7" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">' +
        '<rect width="7" height="7" fill="' + C.accent300 + '"/><rect width="3" height="7" fill="' + C.accent + '" opacity=".55"/></pattern></defs>';
      for (var t = 0; t <= ticks; t++) {
        var v = nm.step * t, yy = y(v);
        h += '<line class="ewp-grid" x1="' + m.l + '" x2="' + (W - m.r) + '" y1="' + yy + '" y2="' + yy + '"/>' +
          '<text class="ewp-axis" x="' + (m.l - 10) + '" y="' + (yy + 4) + '" text-anchor="end">' + esc(shortNum(v)) + '</text>';
      }
      var rr = function (x, y0, w, hh, r) { // rounded rect path
        r = Math.min(r, w / 2, hh / 2);
        return '<rect x="' + x + '" y="' + y0 + '" width="' + w + '" height="' + hh + '" rx="' + r + '"';
      };
      var marker = '';
      for (var i = 0; i < n; i++) {
        var cx = m.l + band * i + band / 2, x0 = cx - bw / 2, base = 0, on = i === active;
        h += '<g data-i="' + i + '">';
        series.forEach(function (s, si) {
          var val = +s.values[i] || 0; if (!val) return;
          var yTop = y(base + val), yBot = y(base) - (si > 0 ? gap : 0), hh = Math.max(yBot - yTop, 0);
          if (hh > 0) {
            var fill = on ? (si === 0 ? 'url(#' + id + 'h)' : C.accent600) : C.accent;
            var op = on ? 1 : (si === 0 ? 0.16 : 0.09);
            h += rr(x0, yTop, bw, hh, 10) + ' fill="' + fill + '" fill-opacity="' + op + '" class="ewp-bar"/>';
          }
          base += val;
        });
        if (on && totals[i] > 0) marker = '<circle cx="' + cx + '" cy="' + (y(totals[i]) - 6) + '" r="3.5" fill="#fff" stroke="' + C.accent + '" stroke-width="2"/>';
        h += marker && on ? marker : '';
        h += '<text class="ewp-axis' + (on ? ' is-active' : '') + '" x="' + cx + '" y="' + (H - 8) + '" text-anchor="middle"' +
          (on ? ' fill="' + C.accent600 + '"' : '') + '>' + esc(labels[i]) + '</text>';
        h += '<rect class="ewp-hit" x="' + (m.l + band * i) + '" y="' + m.t + '" width="' + band + '" height="' + (ih + m.b) + '" tabindex="0" ' +
          'aria-label="' + esc(labels[i] + ': ' + series.map(function (s) { return s.name + ' ' + fmt(s.values[i]); }).join(', ')) + '" fill="transparent"/>';
        h += '</g>';
      }
      h += '</svg>';
      root.innerHTML = h;
      var tip = makeTip(root);
      function showTip(i) {
        var cx = m.l + band * i + band / 2, top = y(totals[i]);
        var rows = series.map(function (s, si) {
          var col = si === 0 ? C.accent : C.accent600;
          return '<div class="ewp-tip-row"><i style="background:' + col + '"></i><b>' + esc(fmt(s.values[i])) + '</b><span>' + esc(s.name) + '</span></div>';
        }).join('');
        tip.show('<div class="ewp-tip-head">' + esc(labels[i]) + '</div>' + rows, cx, top - 12);
      }
      var hits = root.querySelectorAll('.ewp-hit');
      Array.prototype.forEach.call(hits, function (r, i) {
        function act() { if (st.active !== i) { st.active = i; st.redraw(); } }
        r.addEventListener('mouseenter', act);
        r.addEventListener('focus', act);
        r.addEventListener('click', function () { if (st.cfg.onSelect) st.cfg.onSelect(i); });
      });
      showTip(active);
      return null;
    });
  }

  /* ---------- lines ---------- */
  function monotonePath(pts) { // pts: [[x,y]...] continuous run
    var n = pts.length; if (n < 2) return n ? 'M' + pts[0][0] + ',' + pts[0][1] : '';
    var dx = [], dy = [], mk = [], t = [], i;
    for (i = 0; i < n - 1; i++) { dx[i] = pts[i + 1][0] - pts[i][0]; dy[i] = pts[i + 1][1] - pts[i][1]; mk[i] = dy[i] / dx[i]; }
    t[0] = mk[0]; t[n - 1] = mk[n - 2];
    for (i = 1; i < n - 1; i++) t[i] = mk[i - 1] * mk[i] <= 0 ? 0 : (mk[i - 1] + mk[i]) / 2;
    for (i = 0; i < n - 1; i++) {
      if (mk[i] === 0) { t[i] = 0; t[i + 1] = 0; continue; }
      var a = t[i] / mk[i], b = t[i + 1] / mk[i], s = a * a + b * b;
      if (s > 9) { var k = 3 / Math.sqrt(s); t[i] = k * a * mk[i]; t[i + 1] = k * b * mk[i]; }
    }
    var d = 'M' + pts[0][0] + ',' + pts[0][1];
    for (i = 0; i < n - 1; i++) {
      var h = dx[i] / 3;
      d += 'C' + (pts[i][0] + h) + ',' + (pts[i][1] + h * t[i]) + ' ' + (pts[i + 1][0] - h) + ',' + (pts[i + 1][1] - h * t[i + 1]) + ' ' + pts[i + 1][0] + ',' + pts[i + 1][1];
    }
    return d;
  }
  function runs(vals, x, y) {
    var out = [], cur = [];
    vals.forEach(function (v, i) {
      if (v == null || isNaN(v)) { if (cur.length) out.push(cur); cur = []; } else cur.push([x(i), y(v)]);
    });
    if (cur.length) out.push(cur);
    return out;
  }
  function lines(el, cfg) {
    return mount(el, cfg, function (root, cfg, W) {
      var C = colors(root), fmt = fmtOf(cfg), id = uid('ln'), H = cfg.height || 280;
      var labels = cfg.labels || [], series = cfg.series || [], n = labels.length, ticks = cfg.yTicks || 5;
      var palette = [C.accent, C.info, C.warn, C.ok, C.danger];
      series.forEach(function (s, i) { s._c = s.color || palette[i % palette.length]; });
      var maxV = 0; series.forEach(function (s) { s.values.forEach(function (v) { if (v != null && v > maxV) maxV = v; }); });
      var nm = cfg.yMax ? { max: cfg.yMax, step: cfg.yMax / ticks } : niceMax(maxV, ticks), m = { l: 48, r: 14, t: 14, b: 30 };
      var iw = W - m.l - m.r, ih = H - m.t - m.b;
      var x = function (i) { return m.l + (n > 1 ? iw * i / (n - 1) : iw / 2); };
      var y = function (v) { return m.t + ih - (v / nm.max) * ih; };
      var legend = '<div class="ewp-legend">' + series.map(function (s) {
        return '<span><i class="' + (s.dashed ? 'is-dash' : '') + '" style="background:' + s._c + ';color:' + s._c + '"></i>' + esc(s.name) + '</span>';
      }).join('') + '</div>';
      var h = legend + '<svg width="' + W + '" height="' + H + '" viewBox="0 0 ' + W + ' ' + H + '" ' + aria(cfg, 'Line chart') + '><defs>';
      series.forEach(function (s, si) {
        h += '<linearGradient id="' + id + 'g' + si + '" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="' + s._c + '" stop-opacity=".28"/><stop offset="1" stop-color="' + s._c + '" stop-opacity="0"/></linearGradient>';
      });
      h += '</defs>';
      for (var t = 0; t <= ticks; t++) {
        var yy = y(nm.step * t);
        h += '<line class="ewp-grid" x1="' + m.l + '" x2="' + (W - m.r) + '" y1="' + yy + '" y2="' + yy + '"/><text class="ewp-axis" x="' + (m.l - 10) + '" y="' + (yy + 4) + '" text-anchor="end">' + esc(shortNum(nm.step * t)) + '</text>';
      }
      var every = Math.ceil(n / Math.max(2, Math.floor(iw / 46)));
      labels.forEach(function (l, i) { if (i % every === 0 || i === n - 1) h += '<text class="ewp-axis" x="' + x(i) + '" y="' + (H - 8) + '" text-anchor="middle">' + esc(l) + '</text>'; });
      (cfg.markers || []).forEach(function (mk) {
        if (mk.index == null || mk.index < 0 || mk.index >= n) return;
        h += '<line class="ewp-marker" x1="' + x(mk.index) + '" x2="' + x(mk.index) + '" y1="' + m.t + '" y2="' + (m.t + ih) + '"/><text class="ewp-axis" x="' + (x(mk.index) + 5) + '" y="' + (m.t + 11) + '" fill="' + C.accent600 + '">' + esc(mk.label || '') + '</text>';
      });
      series.forEach(function (s, si) {
        var rs = runs(s.values, x, y);
        if (s.area) rs.forEach(function (r) {
          if (r.length < 2) return;
          h += '<path d="' + monotonePath(r) + 'L' + r[r.length - 1][0] + ',' + (m.t + ih) + 'L' + r[0][0] + ',' + (m.t + ih) + 'Z" fill="url(#' + id + 'g' + si + ')"/>';
        });
        rs.forEach(function (r) {
          if (r.length === 1) h += '<circle cx="' + r[0][0] + '" cy="' + r[0][1] + '" r="3" fill="' + s._c + '"/>';
          else h += '<path d="' + monotonePath(r) + '" fill="none" stroke="' + s._c + '" stroke-width="' + (s.dashed ? 2 : 2.6) + '" stroke-linecap="round" stroke-linejoin="round"' + (s.dashed ? ' stroke-dasharray="2 7"' : '') + '/>';
        });
      });
      h += '<g class="ewp-cross" style="display:none"><line y1="' + m.t + '" y2="' + (m.t + ih) + '"/></g>';
      series.forEach(function (s, si) { h += '<circle class="ewp-dot" data-s="' + si + '" r="4.5" fill="#fff" stroke="' + s._c + '" stroke-width="2.4" style="display:none"/>'; });
      h += '<rect class="ewp-hit" x="' + m.l + '" y="' + m.t + '" width="' + iw + '" height="' + ih + '" fill="transparent" tabindex="0"/></svg>';
      root.innerHTML = h;
      var tip = makeTip(root), svg = root.querySelector('svg'), cross = root.querySelector('.ewp-cross'), dots = root.querySelectorAll('.ewp-dot');
      var legH = root.querySelector('.ewp-legend').offsetHeight;
      function at(i) {
        i = Math.max(0, Math.min(n - 1, i)); var cx = x(i);
        cross.style.display = ''; cross.firstChild.setAttribute('x1', cx); cross.firstChild.setAttribute('x2', cx);
        var rows = '', ty = H;
        series.forEach(function (s, si) {
          var v = s.values[i], d = dots[si];
          if (v == null) { d.style.display = 'none'; } else { d.style.display = ''; d.setAttribute('cx', cx); d.setAttribute('cy', y(v)); ty = Math.min(ty, y(v)); }
          rows += '<div class="ewp-tip-row"><i style="background:' + s._c + '"></i><b>' + (v == null ? 'No report' : esc(fmt(v))) + '</b><span>' + esc(s.name) + '</span></div>';
        });
        tip.show('<div class="ewp-tip-head">' + esc(labels[i]) + '</div>' + rows, cx, ty + legH - 8);
        return i;
      }
      var hit = root.querySelector('.ewp-hit'), cur = -1;
      hit.addEventListener('mousemove', function (e) {
        var r = svg.getBoundingClientRect(); var i = Math.round(((e.clientX - r.left) - m.l) / (iw / Math.max(n - 1, 1)));
        cur = at(i);
      });
      hit.addEventListener('click', function () { if (cfg.onSelect && cur >= 0) cfg.onSelect(cur); });
      hit.addEventListener('mouseleave', function () { tip.hide(); cross.style.display = 'none'; Array.prototype.forEach.call(dots, function (d) { d.style.display = 'none'; }); });
      hit.addEventListener('keydown', function (e) {
        if (e.key === 'ArrowRight') { cur = at((cur < 0 ? -1 : cur) + 1); e.preventDefault(); }
        if (e.key === 'ArrowLeft') { cur = at((cur < 0 ? n : cur) - 1); e.preventDefault(); }
      });
    });
  }

  /* ---------- horizontal bars ---------- */
  function hbars(el, cfg) {
    return mount(el, cfg, function (root, cfg) {
      var C = colors(root), fmt = fmtOf(cfg), items = cfg.items || [];
      var max = Math.max.apply(null, items.map(function (i) { return i.max != null ? i.max : i.value; }).concat([1]));
      var h = '<ol class="ewp-hbars" ' + aria(cfg, 'Ranked bars') + '>';
      items.forEach(function (it, idx) {
        var pct = Math.max(0, Math.min(100, (it.value / (it.max != null ? it.max : max)) * 100));
        var col = it.color || C.accent, tag = it.href ? 'a' : 'div';
        h += '<li><' + tag + ' class="ewp-hrow"' + (it.href ? ' href="' + esc(it.href) + '"' : '') + '>' +
          '<span class="ewp-hlabel"><em>' + (idx + 1) + '</em><span><b>' + esc(it.label) + '</b>' + (it.sublabel ? '<small>' + esc(it.sublabel) + '</small>' : '') + '</span></span>' +
          '<span class="ewp-htrack"><span class="ewp-hfill" style="width:' + pct.toFixed(1) + '%;--c:' + col + '"></span></span>' +
          '<span class="ewp-hval">' + esc(fmt(it.value)) + (it.badge ? '<u>' + esc(it.badge) + '</u>' : '') + '</span></' + tag + '></li>';
      });
      root.innerHTML = h + '</ol>';
    });
  }

  var PROV_NAMES = { PB: 'Punjab', SD: 'Sindh', KP: 'Khyber Pakhtunkhwa', BA: 'Balochistan', IC: 'Islamabad Capital Territory', AJ: 'Azad Jammu & Kashmir', GB: 'Gilgit-Baltistan' };

  /* ---------- gauge ---------- */
  function gauge(el, cfg) {
    return mount(el, cfg, function (root, cfg, W) {
      var C = colors(root), fmt = cfg.format || function (v) { return (+v).toFixed(1).replace(/\.0$/, ''); };
      var min = cfg.min == null ? 0 : cfg.min, max = cfg.max == null ? 100 : cfg.max;
      var S = Math.min(cfg.size || 280, W), cx = S / 2, cy = S / 2 + 6, R = S / 2 - 16;
      var frac = Math.max(0, Math.min(1, ((cfg.value || 0) - min) / (max - min || 1)));
      var N = 40, sweep = 240, a0 = -sweep / 2;
      var h = '<svg width="' + S + '" height="' + Math.round(S * 0.86) + '" viewBox="0 0 ' + S + ' ' + Math.round(S * 0.86) + '" ' + aria(cfg, 'Gauge') + '>';
      var lastFilled = Math.max(0, Math.round(frac * N) - 1), tipPos = null;
      for (var i = 0; i < N; i++) {
        var f = i / (N - 1), ang = (a0 + sweep * f) * Math.PI / 180;
        var len = 8 + 14 * Math.pow(Math.sin(Math.PI * (0.12 + 0.76 * f)), 1.4);
        var r1 = R, r2 = R - len, sx = Math.sin(ang), sy = -Math.cos(ang);
        var on = i <= lastFilled && frac > 0;
        var op = on ? (0.4 + 0.6 * (i / Math.max(lastFilled, 1))) : 1;
        h += '<line x1="' + (cx + r1 * sx).toFixed(2) + '" y1="' + (cy + r1 * sy).toFixed(2) + '" x2="' + (cx + r2 * sx).toFixed(2) + '" y2="' + (cy + r2 * sy).toFixed(2) + '" ' +
          'stroke="' + (on ? C.accent : '#fff') + '" stroke-opacity="' + (on ? op.toFixed(2) : 0.85) + '" stroke-width="' + (on ? 7.5 : 7.5) + '" stroke-linecap="round"/>';
        if (i === lastFilled && on) tipPos = [cx + (R + 6) * sx, cy + (R + 6) * sy];
      }
      h += '<text class="ewp-gauge-val" x="' + cx + '" y="' + (cy + 12) + '" text-anchor="middle">' + esc(fmt(cfg.value)) + '<tspan class="ewp-gauge-unit">' + esc(cfg.unit == null ? '%' : cfg.unit) + '</tspan></text>';
      var dtxt = cfg.delta == null ? '' : String(cfg.delta).trim();
      if (dtxt) {
        var first = dtxt.charAt(0), dir = (first === '-' || first === '\u2212') ? 'down' : (first === '+' ? 'up' : '');
        h += '<text class="ewp-gauge-delta" x="' + cx + '" y="' + (cy + 44) + '" text-anchor="middle">' +
          (dir ? '<tspan class="ewp-delta-' + dir + '">' + (dir === 'up' ? '\u25B2' : '\u25BC') + '</tspan> ' : '') + esc(dtxt.replace(/^[+\-\u2212]/, '')) + '</text>';
      }
      h += '</svg>';
      root.innerHTML = h;
      root.style.position = 'relative'; root.style.maxWidth = S + 'px'; root.style.margin = '0 auto';
      if (cfg.label || cfg.caption) {
        var cap = document.createElement('div'); cap.className = 'ewp-gauge-cap';
        cap.innerHTML = (cfg.label ? '<b>' + esc(cfg.label) + '</b>' : '') + (cfg.caption ? '<span>' + esc(cfg.caption) + '</span>' : '');
        root.appendChild(cap);
      }
    });
  }

  /* ---------- sparkline ---------- */
  function sparkline(el, cfg) {
    return mount(el, cfg, function (root, cfg, W) {
      var C = colors(root), H = cfg.height || 36, col = cfg.color || C.accent, id = uid('sp');
      var v = cfg.values || [], nums = v.filter(function (a) { return a != null; });
      var lo = Math.min.apply(null, nums), hi = Math.max.apply(null, nums); if (hi === lo) { hi += 1; lo -= 1; }
      var x = function (i) { return 2 + (W - 4) * i / Math.max(v.length - 1, 1); }, y = function (a) { return H - 4 - (H - 8) * (a - lo) / (hi - lo); };
      var rs = runs(v, x, y), h = '<svg width="' + W + '" height="' + H + '" ' + aria(cfg, 'Trend') + '><defs><linearGradient id="' + id + '" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="' + col + '" stop-opacity=".3"/><stop offset="1" stop-color="' + col + '" stop-opacity="0"/></linearGradient></defs>';
      rs.forEach(function (r) {
        if (r.length < 2) return;
        h += '<path d="' + monotonePath(r) + 'L' + r[r.length - 1][0] + ',' + H + 'L' + r[0][0] + ',' + H + 'Z" fill="url(#' + id + ')"/><path d="' + monotonePath(r) + '" fill="none" stroke="' + col + '" stroke-width="2" stroke-linecap="round"/>';
      });
      var last = rs.length ? rs[rs.length - 1][rs[rs.length - 1].length - 1] : null;
      if (last) h += '<circle cx="' + last[0] + '" cy="' + last[1] + '" r="3" fill="#fff" stroke="' + col + '" stroke-width="2"/>';
      root.innerHTML = h + '</svg>';
    });
  }

  /* ---------- donut ---------- */
  function donut(el, cfg) {
    return mount(el, cfg, function (root, cfg, W) {
      var C = colors(root), items = cfg.items || [], palette = [C.accent, C.info, C.warn, C.ok, C.danger, C.accent300];
      var S = Math.min(cfg.size || 180, W), r = S / 2 - 14, c = 2 * Math.PI * r, tot = items.reduce(function (a, i) { return a + i.value; }, 0) || 1;
      var off = 0, h = '<div class="ewp-donut"><svg width="' + S + '" height="' + S + '" viewBox="0 0 ' + S + ' ' + S + '" ' + aria(cfg, 'Donut chart') + '><circle cx="' + S / 2 + '" cy="' + S / 2 + '" r="' + r + '" fill="none" stroke="' + C.accent100 + '" stroke-width="16"/>';
      items.forEach(function (it, i) {
        var len = it.value / tot * c, gap = items.length > 1 ? 4 : 0;
        h += '<circle cx="' + S / 2 + '" cy="' + S / 2 + '" r="' + r + '" fill="none" stroke="' + (it.color || palette[i % palette.length]) + '" stroke-width="16" stroke-linecap="round" stroke-dasharray="' + Math.max(len - gap, 0.1) + ' ' + (c - Math.max(len - gap, 0.1)) + '" stroke-dashoffset="' + (-off) + '" transform="rotate(-90 ' + S / 2 + ' ' + S / 2 + ')"/>';
        off += len;
      });
      h += '<text class="ewp-gauge-val" style="font-size:' + S * 0.17 + 'px" x="' + S / 2 + '" y="' + (S / 2 + 4) + '" text-anchor="middle">' + esc(fmtDefault(tot)) + '</text><text class="ewp-axis" x="' + S / 2 + '" y="' + (S / 2 + 22) + '" text-anchor="middle">' + esc(cfg.centerLabel || 'Total') + '</text></svg><ul class="ewp-legend is-col">';
      items.forEach(function (it, i) { h += '<li><i style="background:' + (it.color || palette[i % palette.length]) + '"></i>' + esc(it.label) + '<b>' + esc(fmtDefault(it.value)) + '</b></li>'; });
      root.innerHTML = h + '</ul></div>';
    });
  }

  /* ---------- heatmap ---------- */
  function heatmap(el, cfg) {
    return mount(el, cfg, function (root, cfg, W) {
      var C = colors(root), fmt = fmtOf(cfg), id = uid('hm'), rows = cfg.rows || [], cols = cfg.cols || [];
      var lw = Math.min(130, Math.max(80, W * 0.22)), cw = (W - lw - 4) / Math.max(cols.length, 1), rh = Math.min(30, Math.max(22, cw * 0.8)), top = 26;
      var H = top + rows.length * rh + 4, max = 0;
      rows.forEach(function (r) { r.values.forEach(function (v) { if (v != null && v > max) max = v; }); });
      var base = cfg.scale === 'danger' ? C.danger : C.accent;
      var h = '<svg width="' + W + '" height="' + H + '" ' + aria(cfg, 'Heatmap') + '><defs><pattern id="' + id + '" width="6" height="6" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><rect width="6" height="6" fill="rgba(140,138,160,.08)"/><rect width="1.6" height="6" fill="rgba(140,138,160,.4)"/></pattern></defs>';
      cols.forEach(function (c, i) { if (cw > 26 || i % 2 === 0) h += '<text class="ewp-axis" x="' + (lw + cw * i + cw / 2) + '" y="16" text-anchor="middle">' + esc(c) + '</text>'; });
      rows.forEach(function (r, ri) {
        var y = top + ri * rh;
        h += '<text class="ewp-axis ewp-rowlabel" x="0" y="' + (y + rh / 2 + 4) + '">' + esc(r.label) + '</text>';
        r.values.forEach(function (v, ci) {
          var x = lw + cw * ci, w = cw - 3, hh = rh - 3, tx = '';
          if (v == null) h += '<rect class="ewp-cell" x="' + (x + 1) + '" y="' + (y + 1) + '" width="' + w + '" height="' + hh + '" rx="6" fill="url(#' + id + ')" data-t="' + esc(r.label + ' · ' + cols[ci] + ': no report') + '"/>';
          else {
            var a = max ? 0.1 + 0.9 * Math.pow(v / max, 0.8) : 0.1;
            h += '<rect class="ewp-cell" x="' + (x + 1) + '" y="' + (y + 1) + '" width="' + w + '" height="' + hh + '" rx="6" fill="' + base + '" fill-opacity="' + a.toFixed(2) + '" data-t="' + esc(r.label + ' · ' + cols[ci] + ': ' + fmt(v)) + '"/>';
            if (w > 30 && a > 0.55) h += '<text class="ewp-cell-t" x="' + (x + 1 + w / 2) + '" y="' + (y + 1 + hh / 2 + 4) + '" text-anchor="middle">' + esc(fmt(v)) + '</text>';
          }
        });
      });
      root.innerHTML = h + '</svg>';
      var tip = makeTip(root);
      Array.prototype.forEach.call(root.querySelectorAll('.ewp-cell'), function (c) {
        c.addEventListener('mouseenter', function () { var b = c.getBoundingClientRect(), rb = root.getBoundingClientRect(); tip.show('<div class="ewp-tip-head">' + c.getAttribute('data-t') + '</div>', b.left - rb.left + b.width / 2, b.top - rb.top - 4); });
        c.addEventListener('mouseleave', function () { tip.hide(); });
      });
    });
  }

  /* ---------- Pakistan map ---------- */
  function map(el, cfg) {
    return mount(el, cfg, function (root, cfg, W, st) {
      var G = global.EWP_PK_GEO, C = colors(root), fmt = fmtOf(cfg), id = uid('mp');
      if (!G) { root.textContent = 'Map geometry not loaded.'; return; }
      var vb = G.viewBox, H = cfg.height || Math.round(W * vb[3] / vb[2]);
      var sevCol = { LOW: C.sevLow, MEDIUM: C.sevMedium, HIGH: C.sevHigh, CRITICAL: C.sevCritical };
      var h = '<svg class="ewp-map-svg" viewBox="' + vb.join(' ') + '" width="' + W + '" height="' + H + '" preserveAspectRatio="xMidYMid meet" ' + aria(cfg, 'Map of Pakistan') + '>' +
        '<defs><filter id="' + id + 's" x="-10%" y="-10%" width="125%" height="125%"><feDropShadow dx="0" dy="6" stdDeviation="7" flood-color="#6a55b0" flood-opacity=".25"/></filter></defs>';
      h += '<path d="' + G.path(G.outline) + '" fill="#fff" filter="url(#' + id + 's)"/>';
      G.zones.forEach(function (z) {
        h += '<path class="ewp-prov" d="' + G.path(z.polygon) + '" fill="' + z.color + '" fill-opacity=".62"><title>' + esc(z.name + ' (' + z.provName + ')') + '</title></path>';
      });
      h += '<path d="' + G.path(G.outline) + '" fill="none" stroke="#fff" stroke-width="2.4" stroke-linejoin="round" pointer-events="none"/>';
      var tiny = { BA_NW: 1, SD_S: 1, PB_E: 1, PB_NE: 1, KP_E: 1, KP_C: 1 };
      G.zones.forEach(function (z) {
        var short = z.id === 'AJ' ? 'AJ&K' : z.id === 'GB' ? 'Gilgit-Baltistan' : z.name.replace('North-Western ', 'NW ').replace('North-Eastern ', 'NE ').replace('South-Central ', 'S-C ').replace('Northern ', 'N. ').replace('Southern ', 'S. ').replace('Central ', 'C. ').replace('Eastern ', 'E. ').replace('Western ', 'W. ');
        h += '<text class="ewp-prov-label' + (tiny[z.id] ? ' is-tiny' : '') + '" x="' + z.label[0] + '" y="' + z.label[1] + '" text-anchor="middle">' + esc(short) + '</text>';
      });
      var ic = G.ict;
      h += '<g class="ewp-ict"><circle cx="' + ic[0] + '" cy="' + ic[1] + '" r="4.2" fill="#fff" stroke="#6a55b0" stroke-width="1.6"/><title>Islamabad Capital Territory</title></g>';
      var ds = (cfg.districts || []).filter(function (d) { return d.lat != null && d.lon != null; });
      var maxV = Math.max.apply(null, ds.map(function (d) { return +d.value || 0; }).concat([1]));
      var sorted = ds.slice().sort(function (a, b) { return (b.value || 0) - (a.value || 0); });
      var pts = ds.map(function (d) {
        var q = G.project(d.lon, d.lat);
        return { d: d, x: q[0], y: q[1], r: 3.4 + 8.2 * Math.sqrt(Math.max(+d.value || 0, 0) / maxV), c: sevCol[d.severity] || C.accent300 };
      });
      var selected = st.sel != null ? st.sel : cfg.selectedId;
      pts.slice().sort(function (a, b) { return b.r - a.r; }).forEach(function (p) {
        var hot = p.d.severity === 'CRITICAL' || p.d.severity === 'HIGH';
        h += '<g class="ewp-dist' + (String(p.d.id) === String(selected) ? ' is-sel' : '') + '" data-id="' + esc(p.d.id) + '" tabindex="0" role="button" aria-label="' + esc(p.d.name + ', ' + (p.d.severity || 'no alert') + ', ' + fmt(p.d.value)) + '">';
        if (hot) h += '<circle class="ewp-halo" cx="' + p.x.toFixed(1) + '" cy="' + p.y.toFixed(1) + '" r="' + p.r.toFixed(1) + '" fill="' + p.c + '"/>';
        h += '<circle class="ewp-ring" cx="' + p.x.toFixed(1) + '" cy="' + p.y.toFixed(1) + '" r="' + (p.r + 4).toFixed(1) + '"/>' +
          '<circle class="ewp-bubble" cx="' + p.x.toFixed(1) + '" cy="' + p.y.toFixed(1) + '" r="' + p.r.toFixed(1) + '" fill="' + p.c + '" fill-opacity="' + (p.d.severity ? 0.88 : 0.7) + '"/></g>';
      });
      // labels: largest few + selected, skipping collisions
      var placed = [], labelSet = sorted.slice(0, 7).map(function (d) { return String(d.id); });
      if (selected != null) labelSet.push(String(selected));
      pts.slice().sort(function (a, b) { return (b.d.value || 0) - (a.d.value || 0); }).forEach(function (p) {
        if (labelSet.indexOf(String(p.d.id)) < 0) return;
        var w = p.d.name.length * 4.4 + 5, bx = { x: p.x + p.r + 3, y: p.y - 5, w: w, h: 10 };
        var clash = placed.some(function (b) { return bx.x < b.x + b.w && bx.x + bx.w > b.x && bx.y < b.y + b.h && bx.y + bx.h > b.y; });
        if (clash && String(p.d.id) !== String(selected)) return;
        placed.push(bx);
        h += '<text class="ewp-dlabel" x="' + (p.x + p.r + 4) + '" y="' + (p.y + 2.8) + '">' + esc(p.d.name) + '</text>';
      });
      h += '</svg>';
      if (cfg.legend !== false) {
        h += '<div class="ewp-maplegend"><b>' + esc(cfg.valueLabel || 'Cases') + '</b>' +
          [['', 'No alert', C.accent300], ['LOW', 'Low', C.sevLow], ['MEDIUM', 'Medium', C.sevMedium], ['HIGH', 'High', C.sevHigh], ['CRITICAL', 'Critical', C.sevCritical]]
            .map(function (l) { return '<span><i style="background:' + l[2] + '"></i>' + l[1] + '</span>'; }).join('') + '<small>Bubble size = number of cases</small></div>';
      }
      root.innerHTML = h;
      var tip = makeTip(root), byId = {};
      ds.forEach(function (d) { byId[String(d.id)] = d; });
      Array.prototype.forEach.call(root.querySelectorAll('.ewp-dist'), function (g) {
        var d = byId[g.getAttribute('data-id')];
        function show() {
          var b = g.getBoundingClientRect(), rb = root.getBoundingClientRect();
          tip.show('<div class="ewp-tip-head">' + esc(d.name) + '</div><div class="ewp-tip-sub">' + esc(PROV_NAMES[d.province] || d.province || '') + (d.subtitle ? ' · ' + esc(d.subtitle) : '') + '</div>' +
            '<div class="ewp-tip-row"><i style="background:' + (sevCol[d.severity] || C.accent300) + '"></i><b>' + esc(fmt(d.value)) + '</b><span>' + esc(cfg.valueLabel || 'cases') + (d.severity ? ' · ' + esc(d.severity.toLowerCase()) : '') + '</span></div>',
            b.left - rb.left + b.width / 2, b.top - rb.top - 2);
        }
        g.addEventListener('mouseenter', show); g.addEventListener('focus', show);
        g.addEventListener('mouseleave', function () { tip.hide(); }); g.addEventListener('blur', function () { tip.hide(); });
        function pick() {
          if (cfg.onSelect) { st.sel = d.id; cfg.onSelect(d); Array.prototype.forEach.call(root.querySelectorAll('.ewp-dist'), function (o) { o.classList.toggle('is-sel', o === g); }); }
          else if (d.href) global.location.href = d.href;
        }
        g.addEventListener('click', pick);
        g.addEventListener('keydown', function (e) { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); pick(); } });
      });
    });
  }

  /* ---------- auto init ---------- */
  var REG = { stackedBars: stackedBars, lines: lines, hbars: hbars, gauge: gauge, sparkline: sparkline, donut: donut, heatmap: heatmap, map: map };
  function initAll(root) {
    var out = [];
    Array.prototype.forEach.call((root || document).querySelectorAll('[data-ewp-chart]'), function (el) {
      if (el.__ewp) return;
      var kind = el.getAttribute('data-ewp-chart'), fn = REG[kind], src = document.getElementById(el.getAttribute('data-config') || '');
      if (!fn || !src) return;
      try { el.__ewp = fn(el, JSON.parse(src.textContent)); out.push(el.__ewp); } catch (e) { if (global.console) console.error('EWPCharts', kind, e); }
    });
    return out;
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', function () { initAll(); }); else initAll();

  global.EWPCharts = { stackedBars: stackedBars, lines: lines, hbars: hbars, gauge: gauge, sparkline: sparkline, donut: donut, heatmap: heatmap, map: map, initAll: initAll };
})(window);
