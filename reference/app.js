/* 云岭天文台 · 十二夜星野 — 交互、连续变形过渡、导出与无障碍
 *
 * 设计要点：
 *   - 96 枚「变星 × 观测夜」标记是唯一的图元；五种视图只改变它们的目标几何
 *     （圆点 / 相位点 / 气泡 / 误差点 / 曝光条）。
 *   - 切换视图（620ms）、换夜（480ms）从当前插值帧连续过渡到目标布局（easeOutCubic）；
 *     中途再次切换会从当前帧重入，不跳回起点、不重播。
 *   - 线条的 d 每帧由当前标记中心按目标视图顺序重算（光变 = 夜序，相位 = 相位序）。
 *   - prefers-reduced-motion: reduce 时切换瞬时完成（0ms），播放仍每 1200ms 推进一夜。
 */
(function () {
  'use strict';

  var E = window.StoryEngine;
  var SVGNS = 'http://www.w3.org/2000/svg';
  var $ = function (sel, root) { return (root || document).querySelector(sel); };
  var $$ = function (sel, root) { return Array.prototype.slice.call((root || document).querySelectorAll(sel)); };

  var C = {
    bg: '#070b1a',
    text: '#eef2ff',
    text2: '#d7def5',
    muted: '#93a0c4',
    faint: '#66739a',
    gold: '#f6c56b',
    teal: '#63d2c8',
    band: 'rgba(246,197,107,0.075)',
    bandStroke: 'rgba(246,197,107,0.30)'
  };
  var FONT_BODY = "'Noto Sans SC','PingFang SC','Microsoft YaHei','Hiragino Sans GB','Segoe UI',sans-serif";
  var FONT_DISPLAY = "'Noto Serif SC','Source Han Serif SC','Songti SC','STSong','SimSun',serif";
  var FONT_MONO = "'Cascadia Mono','Cascadia Code','Consolas','SFMono-Regular','Menlo',monospace";

  var model = null;
  var state = { view: 'light', night: 1, star: '' };
  var reduced = false;
  var playing = false;
  var speed = 1;
  var timer = null;
  var W = 880;
  var H = 440;
  var compact = false;
  var layoutsByView = {};
  var cur = null;
  var anim = null;
  var animating = false;
  var toastTimer = null;
  var markEls = {};
  var lineEls = {};
  var legendEls = {};
  var tabEls = {};
  var nightEls = {};
  var dom = {};

  function n2(x) { return String(Math.round(x * 100) / 100); }

  /* ------------------------------ 静态层 ------------------------------ */

  function staticMarkup(view, axes, opts) {
    var compact = !!opts.compact;
    var exp = !!opts.exportMode;
    var p = axes.plot;
    var MUTED = C.muted, FAINT = C.faint, TEXT2 = C.text2, GOLD = C.gold;
    var GRID = 'rgba(190,205,255,0.08)';
    var REF = 'rgba(246,197,107,0.55)';
    var QUAD = 'rgba(147,160,196,0.78)';
    var fsTick = exp ? 12 : (compact ? 10 : 11);
    var fsAxis = exp ? 13 : (compact ? 10 : 11);
    var fsQuad = exp ? 11.5 : (compact ? 9.5 : 10);
    var fsRef = exp ? 12 : (compact ? 9.5 : 10.5);
    var fsRow = exp ? 13 : (compact ? 10.5 : 11.5);
    var fsMoon = exp ? 11 : 9.5;
    var out = [];
    function line(x1, y1, x2, y2, stroke, dash, width) {
      out.push('<line x1="' + n2(x1) + '" y1="' + n2(y1) + '" x2="' + n2(x2) + '" y2="' + n2(y2) + '" stroke="' + (stroke || GRID) + '"' +
        (width ? ' stroke-width="' + width + '"' : '') + (dash ? ' stroke-dasharray="' + dash + '"' : '') + '/>');
    }
    function text(x, y, s, o) {
      o = o || {};
      out.push('<text x="' + n2(x) + '" y="' + n2(y) + '" fill="' + (o.fill || MUTED) + '" font-size="' + (o.size || fsTick) + '"' +
        (o.anchor ? ' text-anchor="' + o.anchor + '"' : '') + (o.weight ? ' font-weight="' + o.weight + '"' : '') +
        (o.opacity ? ' opacity="' + o.opacity + '"' : '') + (o.mono ? ' font-family="' + FONT_MONO + '"' : '') + '>' + E.esc(s) + '</text>');
    }
    function yAxisAndGrid() {
      axes.magTicks.forEach(function (t) {
        line(p.x0, t.y, p.x1, t.y);
        text(p.x0 - 10, t.y + 3.5, t.label, { anchor: 'end', mono: true });
      });
      text(p.x0, p.y0 - (compact ? 12 : 14), '视星等（等，向上更亮）', { fill: MUTED, size: fsAxis });
    }
    function xTitle(s) {
      text((p.x0 + p.x1) / 2, p.y1 + (compact ? 36 : 38), s, { anchor: 'middle', fill: MUTED, size: fsAxis });
    }
    if (view === 'light' || view === 'phase') {
      yAxisAndGrid();
      if (view === 'light') {
        axes.nights.forEach(function (n) {
          line(n.x, p.y0, n.x, p.y1);
          text(n.x, p.y1 + (compact ? 16 : 18), String(n.night), { anchor: 'middle', mono: true });
        });
        xTitle('观测夜（第 1–12 夜）');
      } else {
        axes.phaseTicks.forEach(function (t) {
          line(t.x, p.y0, t.x, p.y1);
          text(t.x, p.y1 + (compact ? 16 : 18), t.label, { anchor: 'middle', mono: true });
        });
        xTitle('相位（周期折叠 0–1）');
      }
      return out.join('');
    }
    if (view === 'cmd') {
      yAxisAndGrid();
      axes.bvTicks.forEach(function (t) {
        line(t.x, p.y0, t.x, p.y1);
        text(t.x, p.y1 + (compact ? 16 : 18), t.label, { anchor: 'middle', mono: true });
      });
      line(axes.refs.bvX, p.y0, axes.refs.bvX, p.y1, REF, '5 5');
      line(p.x0, axes.refs.magY, p.x1, axes.refs.magY, REF, '5 5');
      text(axes.refs.bvX + 6, p.y0 + 14, '均值 B−V ' + E.fmt2(axes.refs.bv), { fill: GOLD, size: fsRef, mono: true });
      text(p.x0 + 8, axes.refs.magY - 7, '均值星等 ' + E.fmt2(axes.refs.mag) + ' 等', { fill: GOLD, size: fsRef, mono: true });
      text(p.x0 + 8, p.y0 + 14, '蓝而亮', { fill: QUAD, size: fsQuad });
      text(p.x1 - 8, p.y0 + 14, '红而亮', { anchor: 'end', fill: QUAD, size: fsQuad });
      text(p.x0 + 8, p.y1 - 8, '蓝而暗', { fill: QUAD, size: fsQuad });
      text(p.x1 - 8, p.y1 - 8, '红而暗', { anchor: 'end', fill: QUAD, size: fsQuad });
      xTitle('色指数 B−V（越右越红）');
      return out.join('');
    }
    if (view === 'seeing') {
      axes.errTicks.forEach(function (t) {
        line(p.x0, t.y, p.x1, t.y);
        text(p.x0 - 10, t.y + 3.5, t.label, { anchor: 'end', mono: true });
      });
      axes.seeingTicks.forEach(function (t) {
        line(t.x, p.y0, t.x, p.y1);
        text(t.x, p.y1 + (compact ? 16 : 18), t.label, { anchor: 'middle', mono: true });
      });
      text(p.x0, p.y0 - (compact ? 12 : 14), '测光误差（等，向上越大）', { fill: MUTED, size: fsAxis });
      line(axes.refs.seeX, p.y0, axes.refs.seeX, p.y1, REF, '5 5');
      line(p.x0, axes.refs.errY, p.x1, axes.refs.errY, REF, '5 5');
      text(axes.refs.seeX + 6, p.y0 + 14, '均值视宁 ' + E.fmt2(axes.refs.seeing) + '″', { fill: GOLD, size: fsRef, mono: true });
      text(p.x0 + 8, axes.refs.errY - 7, '均值误差 ' + E.fmt2(axes.refs.err) + ' 等', { fill: GOLD, size: fsRef, mono: true });
      text(p.x0 + 8, p.y0 + 14, '视宁优·误差大', { fill: QUAD, size: fsQuad });
      text(p.x1 - 8, p.y0 + 14, '视宁差·误差大', { anchor: 'end', fill: QUAD, size: fsQuad });
      text(p.x0 + 8, p.y1 - 8, '视宁优·误差小', { fill: QUAD, size: fsQuad });
      text(p.x1 - 8, p.y1 - 8, '视宁差·误差小', { anchor: 'end', fill: QUAD, size: fsQuad });
      xTitle('视宁度（角秒，越右越差）');
      return out.join('');
    }
    /* log：观测历 */
    var rowH = p.h / axes.rows.length;
    for (var k = 0; k <= axes.rows.length; k += 1) {
      line(p.x0, p.y0 + k * rowH, p.x1, p.y0 + k * rowH);
    }
    axes.rows.forEach(function (r) {
      text(p.x0 - (compact ? 10 : 24), r.y + 4, r.label, { anchor: 'end', fill: TEXT2, size: fsRow });
    });
    axes.nights.forEach(function (n) {
      text(n.x, p.y1 + (compact ? 16 : 18), n.dateLabel, { anchor: 'middle', mono: true });
      if (!compact) {
        text(n.x, p.y0 - 12, '月相 ' + n.moon + '%', { anchor: 'middle', fill: FAINT, size: fsMoon, mono: true });
      }
    });
    xTitle('观测夜（2026-10-16 至 11-07）');
    return out.join('');
  }

  function buildStaticLayers() {
    dom.staticHost.innerHTML = '';
    dom.staticLayers = {};
    E.VIEWS.forEach(function (v) {
      var g = document.createElementNS(SVGNS, 'g');
      g.setAttribute('class', 'static-layer');
      g.setAttribute('data-view', v);
      g.setAttribute('data-testid', 'static-' + v);
      g.innerHTML = staticMarkup(v, layoutsByView[v].axes, { compact: compact, exportMode: false });
      dom.staticHost.appendChild(g);
      dom.staticLayers[v] = g;
    });
  }

  /* ------------------------------ DOM 构建 ------------------------------ */

  function cacheDom() {
    dom.wrap = $('[data-testid="chart-wrap"]');
    dom.svg = $('#chart');
    dom.staticHost = $('#static-layers');
    dom.bandLayer = $('#band-layer');
    dom.lineLayer = $('#line-layer');
    dom.markLayer = $('#mark-layer');
    dom.tooltip = $('[data-testid="tooltip"]');
    dom.title = $('[data-testid="chart-title"]');
    dom.eyebrow = $('[data-testid="view-eyebrow"]');
    dom.subtitle = $('[data-testid="view-subtitle"]');
    dom.hint = $('[data-testid="view-hint"]');
    dom.insight = $('[data-testid="insight"]');
    dom.live = $('[data-testid="live-status"]');
    dom.legend = $('[data-testid="legend"]');
    dom.nightGroup = $('[data-testid="night-group"]');
    dom.starDetail = $('[data-testid="star-detail"]');
    dom.starChip = $('[data-testid="star-chip"]');
    dom.play = $('[data-testid="play-toggle"]');
    dom.speed = $('[data-testid="speed-select"]');
    dom.linkStatus = $('[data-testid="link-status"]');
    dom.toast = $('[data-testid="toast"]');
    dom.tableToggle = $('[data-testid="table-toggle"]');
    dom.tableWrap = $('[data-testid="data-table-wrap"]');
    dom.tableBody = $('[data-testid="table-body"]');
    dom.chartDesc = $('#chart-desc');
    dom.staticLayers = {};
    $$('[data-testid="view-tab"]').forEach(function (el) { tabEls[el.dataset.view] = el; });
    nightEls = {};
  }

  function buildNights() {
    dom.nightGroup.innerHTML = '';
    model.nights.forEach(function (n) {
      var btn = document.createElement('button');
      btn.type = 'button';
      btn.setAttribute('role', 'radio');
      btn.setAttribute('data-testid', 'night-btn');
      btn.setAttribute('data-night', String(n.night));
      btn.setAttribute('aria-checked', 'false');
      btn.setAttribute('aria-label', n.label + '（' + n.date + '）');
      btn.setAttribute('tabindex', '-1');
      btn.innerHTML = '<b>' + (n.night < 10 ? '0' : '') + n.night + '</b><span>' + n.short + '</span>';
      btn.addEventListener('click', function () { setNight(n.night); });
      dom.nightGroup.appendChild(btn);
      nightEls[n.night] = btn;
    });
  }

  function buildMarks() {
    dom.markLayer.innerHTML = '';
    markEls = {};
    model.rows.forEach(function (row) {
      var star = model.starById[row.star_id];
      var el = document.createElementNS(SVGNS, 'path');
      el.setAttribute('class', 'mark');
      el.setAttribute('data-testid', 'mark');
      el.setAttribute('data-star', row.star_id);
      el.setAttribute('data-night', String(row.night));
      el.setAttribute('data-key', row.key);
      el.setAttribute('fill', star.color);
      el.setAttribute('stroke', 'none');
      el.setAttribute('stroke-width', '0');
      el.setAttribute('aria-hidden', 'true');
      el.addEventListener('pointerenter', onMarkEnter);
      el.addEventListener('pointermove', onMarkMove);
      el.addEventListener('pointerleave', onMarkLeave);
      el.addEventListener('click', onMarkClick);
      dom.markLayer.appendChild(el);
      markEls[row.key] = el;
    });
  }

  function buildLines() {
    dom.lineLayer.innerHTML = '';
    lineEls = {};
    model.stars.forEach(function (star) {
      var el = document.createElementNS(SVGNS, 'path');
      el.setAttribute('class', 'star-line');
      el.setAttribute('data-testid', 'star-line');
      el.setAttribute('data-star', star.id);
      el.setAttribute('fill', 'none');
      el.setAttribute('stroke', star.color);
      el.setAttribute('stroke-linecap', 'round');
      el.setAttribute('stroke-linejoin', 'round');
      el.setAttribute('aria-hidden', 'true');
      dom.lineLayer.appendChild(el);
      lineEls[star.id] = el;
    });
  }

  function buildBand() {
    dom.bandLayer.innerHTML = '';
    var rect = document.createElementNS(SVGNS, 'rect');
    rect.setAttribute('class', 'night-band');
    rect.setAttribute('data-testid', 'night-band');
    rect.setAttribute('rx', '12');
    rect.setAttribute('fill', C.band);
    rect.setAttribute('stroke', C.bandStroke);
    rect.setAttribute('stroke-width', '1');
    rect.setAttribute('aria-hidden', 'true');
    dom.bandLayer.appendChild(rect);
    dom.band = rect;
  }

  function buildLegend() {
    dom.legend.innerHTML = '';
    legendEls = {};
    model.order.forEach(function (sid) {
      var star = model.starById[sid];
      var sum = model.starSummary[sid];
      var btn = document.createElement('button');
      btn.type = 'button';
      btn.className = 'legend-item';
      btn.setAttribute('data-testid', 'legend-item');
      btn.setAttribute('data-star', sid);
      btn.setAttribute('aria-pressed', 'false');
      btn.innerHTML = '<span class="swatch c-' + sid + '" aria-hidden="true"></span><span class="legend-name">' + E.esc(star.name) + '</span><span class="legend-amp">' + E.fmt1(sum.amp) + ' 等</span>';
      btn.title = '《' + star.name + '》· 变幅 ' + E.fmt1(sum.amp) + ' 等 · 变幅序第 ' + sum.ampRank;
      btn.addEventListener('click', function () { toggleStar(sid); });
      dom.legend.appendChild(btn);
      legendEls[sid] = btn;
    });
  }

  function fillKpis() {
    ['count', 'frames', 'seeing', 'brightest', 'faintest', 'amp'].forEach(function (k) {
      var v = $('[data-testid="kpi-' + k + '"]');
      var s = $('[data-testid="kpi-' + k + '-sub"]');
      if (v) v.textContent = model.kpi[k].value;
      if (s) s.textContent = model.kpi[k].sub;
    });
  }

  function csvCells(r) {
    var star = model.starById[r.star_id];
    var n = model.nightByNum[r.night];
    return [star.name, star.constellation, star.type, String(r.night), n.date, n.weekday,
      E.fmt1(r.mag), E.fmt2(r.mag_err), E.fmt2(r.bv), E.fmt2(r.airmass), E.fmt2(r.seeing),
      String(r.frames), E.fmt2(r.phase), String(n.moon_pct)];
  }

  function buildTable() {
    dom.tableBody.innerHTML = model.rows.map(function (r) {
      var star = model.starById[r.star_id];
      var cells = csvCells(r);
      var tds = cells.map(function (c, i) {
        if (i === 0) return '<td class="td-star"><span class="swatch c-' + r.star_id + '" aria-hidden="true"></span>' + E.esc(c) + '</td>';
        if (i === 2 || i === 4 || i === 5) return '<td>' + E.esc(c) + '</td>';
        return '<td class="num">' + E.esc(c) + '</td>';
      }).join('');
      return '<tr data-star="' + r.star_id + '" data-night="' + r.night + '">' + tds + '</tr>';
    }).join('');
  }

  /* ------------------------------ 布局与动画 ------------------------------ */

  function measureAndRebuild() {
    if (anim && anim.raf) cancelAnimationFrame(anim.raf);
    anim = null;
    animating = false;
    document.body.dataset.animating = 'false';
    var w = Math.round(dom.wrap.clientWidth || 880);
    if (w < 280) w = 280;
    W = w;
    compact = W < E.COMPACT_BREAKPOINT;
    H = compact ? E.CHART_H.compact : E.CHART_H.desktop;
    dom.svg.setAttribute('width', W);
    dom.svg.setAttribute('height', H);
    dom.svg.setAttribute('viewBox', '0 0 ' + W + ' ' + H);
    layoutsByView = {};
    E.VIEWS.forEach(function (v) {
      layoutsByView[v] = E.layout(model, { view: v, night: state.night, star: state.star }, W, H, { compact: compact });
    });
    buildStaticLayers();
    var target = computeLayout();
    cur = cloneAnim(target);
    applyCur();
  }

  function computeLayout() {
    return E.layout(model, state, W, H, { compact: compact });
  }

  function cloneAnim(layout) {
    var out = { marks: {}, band: { opacity: 0 }, lines: {}, viewOpacity: {} };
    Object.keys(layout.marks).forEach(function (k) {
      var m = layout.marks[k];
      out.marks[k] = { x: m.x, y: m.y, w: m.w, h: m.h, r: m.r, opacity: m.opacity };
    });
    ['x', 'y', 'w', 'h', 'opacity'].forEach(function (key) { out.band[key] = layout.band[key]; });
    Object.keys(layout.lines).forEach(function (sid) {
      out.lines[sid] = { opacity: layout.lines[sid].opacity, width: layout.lines[sid].width };
    });
    E.VIEWS.forEach(function (v) { out.viewOpacity[v] = layout.viewOpacity[v]; });
    return out;
  }

  function lerp(a, b, t) { return a + (b - a) * t; }

  function lerpAnim(a, b, t) {
    var out = { marks: {}, band: {}, lines: {}, viewOpacity: {} };
    Object.keys(b.marks).forEach(function (k) {
      var m0 = a.marks[k] || b.marks[k];
      var m1 = b.marks[k];
      out.marks[k] = {
        x: lerp(m0.x, m1.x, t), y: lerp(m0.y, m1.y, t), w: lerp(m0.w, m1.w, t),
        h: lerp(m0.h, m1.h, t), r: lerp(m0.r, m1.r, t), opacity: lerp(m0.opacity, m1.opacity, t)
      };
    });
    ['x', 'y', 'w', 'h', 'opacity'].forEach(function (key) { out.band[key] = lerp(a.band[key], b.band[key], t); });
    Object.keys(b.lines).forEach(function (sid) {
      out.lines[sid] = { opacity: lerp(a.lines[sid].opacity, b.lines[sid].opacity, t), width: lerp(a.lines[sid].width, b.lines[sid].width, t) };
    });
    E.VIEWS.forEach(function (v) { out.viewOpacity[v] = lerp(a.viewOpacity[v], b.viewOpacity[v], t); });
    return out;
  }

  function applyCur() {
    var c = cur;
    if (!c) return;
    E.VIEWS.forEach(function (v) {
      var g = dom.staticLayers[v];
      if (g) g.setAttribute('opacity', n2(c.viewOpacity[v]));
    });
    Object.keys(markEls).forEach(function (key) {
      var el = markEls[key];
      var m = c.marks[key];
      if (!m) return;
      var starId = key.split('-n')[0];
      var sel = state.star === starId;
      el.setAttribute('d', E.markPath(m.x, m.y, m.w, m.h, m.r));
      el.setAttribute('opacity', n2(m.opacity));
      el.setAttribute('data-x', n2(m.x));
      el.setAttribute('data-y', n2(m.y));
      el.setAttribute('data-w', n2(m.w));
      el.setAttribute('data-h', n2(m.h));
      el.setAttribute('data-r', n2(m.r));
      el.setAttribute('data-cx', n2(m.x + m.w / 2));
      el.setAttribute('data-cy', n2(m.y + m.h / 2));
      el.setAttribute('data-opacity', n2(m.opacity));
      el.setAttribute('data-visible', m.opacity > 0.01 ? 'true' : 'false');
      el.setAttribute('data-selected', sel ? 'true' : 'false');
      el.setAttribute('stroke', sel ? '#ffffff' : 'none');
      el.setAttribute('stroke-width', sel ? '1.8' : '0');
    });
    model.stars.forEach(function (star) {
      var el = lineEls[star.id];
      if (!el) return;
      var keys = E.lineKeys(model, star.id, state.view);
      var pts = keys.map(function (k) {
        var m = c.marks[k];
        return { x: m.x + m.w / 2, y: m.y + m.h / 2 };
      });
      el.setAttribute('d', pts.length ? 'M' + pts.map(function (pt) { return n2(pt.x) + ' ' + n2(pt.y); }).join(' L ') : '');
      var ln = c.lines[star.id];
      el.setAttribute('opacity', n2(ln.opacity));
      el.setAttribute('stroke-width', n2(ln.width));
      el.setAttribute('data-visible', ln.opacity > 0.5 ? 'true' : 'false');
      el.setAttribute('data-points', String(keys.length));
    });
    if (dom.band) {
      dom.band.setAttribute('x', n2(c.band.x));
      dom.band.setAttribute('y', n2(c.band.y));
      dom.band.setAttribute('width', n2(c.band.w));
      dom.band.setAttribute('height', n2(c.band.h));
      dom.band.setAttribute('opacity', n2(c.band.opacity));
      dom.band.setAttribute('data-opacity', n2(c.band.opacity));
    }
  }

  function startAnim(from, to, duration) {
    if (anim && anim.raf) cancelAnimationFrame(anim.raf);
    anim = null;
    if (duration <= 0) {
      cur = to;
      animating = false;
      document.body.dataset.animating = 'false';
      applyCur();
      updateLive();
      return;
    }
    animating = true;
    document.body.dataset.animating = 'true';
    var t0 = (window.performance && performance.now) ? performance.now() : Date.now();
    function frame(now) {
      var t = Math.min(1, Math.max(0, (now - t0) / duration));
      var e = 1 - Math.pow(1 - t, 3);
      cur = lerpAnim(from, to, e);
      applyCur();
      if (t < 1) {
        anim.raf = requestAnimationFrame(frame);
      } else {
        cur = to;
        anim = null;
        animating = false;
        document.body.dataset.animating = 'false';
        applyCur();
        updateLive();
      }
    }
    anim = { raf: requestAnimationFrame(frame) };
  }

  function setState(patch, opts) {
    opts = opts || {};
    var prev = state;
    var next = Object.assign({}, state, patch);
    if (next.view === prev.view && next.night === prev.night && next.star === prev.star) return;
    state = next;
    applyStateChrome();
    if (playing && !opts.fromPlay && (next.night !== prev.night || next.view !== prev.view)) rescheduleTick();
    var target = computeLayout();
    var targetAnim = cloneAnim(target);
    var fromAnim = cloneAnim(cur);
    var duration = reduced ? 0 : (opts.duration != null ? opts.duration : E.DURATION.view);
    startAnim(fromAnim, targetAnim, duration);
  }

  /* ------------------------------ 文案与状态 ------------------------------ */

  function applyStateChrome() {
    document.body.dataset.view = state.view;
    document.body.dataset.night = String(state.night);
    document.body.dataset.star = state.star || '';
    E.VIEWS.forEach(function (v) {
      var el = tabEls[v];
      if (!el) return;
      var on = v === state.view;
      el.setAttribute('aria-selected', on ? 'true' : 'false');
      el.setAttribute('tabindex', on ? '0' : '-1');
      el.classList.toggle('is-active', on);
    });
    model.nights.forEach(function (n) {
      var el = nightEls[n.night];
      if (!el) return;
      var on = n.night === state.night;
      el.setAttribute('aria-checked', on ? 'true' : 'false');
      el.setAttribute('tabindex', on ? '0' : '-1');
      el.classList.toggle('is-active', on);
    });
    updateLegend();
    updateReadouts();
    updateHash();
  }

  function updateLegend() {
    model.order.forEach(function (sid) {
      var el = legendEls[sid];
      if (!el) return;
      var on = state.star === sid;
      el.setAttribute('aria-pressed', on ? 'true' : 'false');
      el.classList.toggle('is-active', on);
    });
  }

  function updateReadouts() {
    var d = model.nightByNum[state.night];
    dom.eyebrow.textContent = '视图 ' + (E.VIEWS.indexOf(state.view) + 1) + ' / 5';
    dom.title.textContent = E.VIEW_LABELS[state.view] + ' · ' + d.label + '（' + d.short + '）';
    dom.subtitle.textContent = E.VIEW_SUBTITLES[state.view];
    dom.hint.textContent = E.VIEW_HINTS[state.view];
    var ins = E.insight(model, state);
    dom.insight.textContent = ins;
    if (dom.chartDesc) dom.chartDesc.textContent = '当前：' + E.VIEW_LABELS[state.view] + '，' + d.label + '（' + d.date + '）。' + ins;
    updateProfile();
  }

  function updateProfile() {
    var sid = state.star || model.order[0];
    var p = model.profiles[sid];
    dom.starDetail.dataset.star = sid;
    dom.starChip.textContent = state.star ? '已选中' : '变幅之首';
    dom.starDetail.innerHTML =
      '<div class="profile-head"><span class="swatch c-' + sid + '" aria-hidden="true"></span>' +
      '<div class="profile-id"><b>《' + E.esc(p.name) + '》</b><span class="profile-sub">' + E.esc(p.type) + ' · ' + E.esc(p.constellation) + '</span></div></div>' +
      '<p class="profile-tag">“' + E.esc(p.tagline) + '”</p>' +
      '<dl class="profile-stats">' +
      '<div><dt>变幅序</dt><dd>' + E.esc(p.ampRankText) + '</dd></div>' +
      '<div><dt>变幅</dt><dd>' + p.amp + ' 等</dd></div>' +
      '<div><dt>平均星等</dt><dd>' + p.meanMag + ' 等</dd></div>' +
      '<div><dt>周期</dt><dd>' + p.period + ' 天</dd></div>' +
      '<div><dt>平均 B−V</dt><dd>' + p.meanBv + '</dd></div>' +
      '<div><dt>平均误差</dt><dd>' + p.meanErr + ' 等</dd></div>' +
      '<div><dt>平均曝光</dt><dd>' + p.meanFrames + ' 帧</dd></div>' +
      '<div><dt>合计曝光</dt><dd>' + p.frameSum + ' 帧</dd></div>' +
      '<div class="wide"><dt>最亮</dt><dd>' + p.brightText + '</dd></div>' +
      '<div class="wide"><dt>最暗</dt><dd>' + p.faintText + '</dd></div>' +
      '</dl>' +
      '<p class="profile-note">观察备注：' + E.esc(p.note) + '</p>';
  }

  function updateLive() {
    if (!dom.live) return;
    var d = model.nightByNum[state.night];
    var text = '当前：' + E.VIEW_LABELS[state.view] + ' · ' + d.label + '（' + d.short + '）' + (state.star ? ' · 已选中《' + model.starById[state.star].name + '》' : '');
    dom.live.textContent = text;
  }

  function updateHash() {
    var h = E.buildHash(state);
    if (location.hash !== h) {
      try { history.replaceState(null, '', h); } catch (e) { location.hash = h; }
    }
  }

  function setStatus(msg) {
    if (dom.linkStatus) dom.linkStatus.textContent = msg;
  }

  function showToast(msg) {
    if (!dom.toast) return;
    dom.toast.textContent = msg;
    dom.toast.hidden = false;
    if (toastTimer) clearTimeout(toastTimer);
    toastTimer = setTimeout(function () { dom.toast.hidden = true; toastTimer = null; }, 2200);
  }

  /* ------------------------------ 交互 ------------------------------ */

  function toggleStar(sid) {
    setState({ star: state.star === sid ? '' : sid }, { duration: reduced ? 0 : E.DURATION.select });
  }

  function setNight(night) {
    var total = model.nights.length;
    var n = ((night - 1) % total + total) % total + 1;
    if (n === state.night) return;
    setState({ night: n }, { duration: reduced ? 0 : E.DURATION.night });
  }

  function setView(view) {
    if (view === state.view) return;
    setState({ view: view }, { duration: reduced ? 0 : E.DURATION.view });
  }

  function updatePlayButton() {
    if (!dom.play) return;
    dom.play.textContent = playing ? '⏸ 暂停' : '▶ 播放';
    dom.play.setAttribute('aria-pressed', playing ? 'true' : 'false');
    dom.play.classList.toggle('is-playing', playing);
    document.body.dataset.playing = playing ? 'true' : 'false';
  }

  function clearTick() {
    if (timer) { clearTimeout(timer); timer = null; }
  }

  function scheduleTick() {
    clearTick();
    if (!playing) return;
    var interval = reduced ? E.REDUCED_PLAY_MS : Math.round(1500 / speed);
    timer = setTimeout(function () {
      timer = null;
      if (!playing) return;
      var next = (state.night % model.nights.length) + 1;
      setState({ night: next }, { duration: reduced ? 0 : E.DURATION.night, fromPlay: true });
      scheduleTick();
    }, interval);
  }

  function rescheduleTick() {
    if (playing) scheduleTick();
  }

  function togglePlay() {
    playing = !playing;
    updatePlayButton();
    if (playing) scheduleTick(); else clearTick();
  }

  function tooltipHtml(key) {
    var r = model.rowByKey[key];
    if (!r) return '';
    var star = model.starById[r.star_id];
    var n = model.nightByNum[r.night];
    var sum = model.starSummary[r.star_id];
    return '<b>《' + E.esc(star.name) + '》</b> · 第 ' + r.night + ' 夜（' + n.date + '，' + n.weekday + '）<br>' +
      '视星等 <b>' + E.fmt1(r.mag) + ' 等</b> · 测光误差 ' + E.fmt2(r.mag_err) + ' 等 · 色指数 ' + E.fmt2(r.bv) + '<br>' +
      '大气质量 ' + E.fmt2(r.airmass) + ' · 视宁度 ' + E.fmt2(r.seeing) + '″ · 曝光 ' + r.frames + ' 帧 · 相位 ' + E.fmt2(r.phase) + '<br>' +
      '变幅 ' + E.fmt1(sum.amp) + ' 等 · 平均星等 ' + E.fmt2(sum.meanMag) + ' 等';
  }

  function showTooltip(key, ev) {
    if (!dom.tooltip) return;
    var html = tooltipHtml(key);
    if (!html) return;
    dom.tooltip.innerHTML = html;
    dom.tooltip.hidden = false;
    positionTooltip(ev);
  }

  function positionTooltip(ev) {
    if (!dom.tooltip || dom.tooltip.hidden) return;
    var rect = dom.wrap.getBoundingClientRect();
    var tw = dom.tooltip.offsetWidth || 240;
    var th = dom.tooltip.offsetHeight || 80;
    var x = ev.clientX - rect.left + 14;
    var y = ev.clientY - rect.top + 14;
    x = Math.max(6, Math.min(x, rect.width - tw - 6));
    y = Math.max(6, Math.min(y, rect.height - th - 6));
    dom.tooltip.style.left = x + 'px';
    dom.tooltip.style.top = y + 'px';
  }

  function hideTooltip() {
    if (dom.tooltip) dom.tooltip.hidden = true;
  }

  function onMarkEnter(ev) { showTooltip(ev.currentTarget.dataset.key, ev); }
  function onMarkMove(ev) { positionTooltip(ev); }
  function onMarkLeave() { hideTooltip(); }
  function onMarkClick(ev) {
    ev.stopPropagation();
    var key = ev.currentTarget.dataset.key;
    var row = model.rowByKey[key];
    if (!row) return;
    hideTooltip();
    if (state.star === row.star_id && state.night === row.night) {
      setState({ star: '' }, { duration: reduced ? 0 : E.DURATION.select });
    } else {
      setState({ star: row.star_id, night: row.night }, { duration: reduced ? 0 : E.DURATION.mark });
    }
  }

  function copyLink() {
    var url = location.href;
    function ok() { setStatus('链接已复制：' + url); showToast('链接已复制'); }
    function fail() { setStatus('复制失败，请手动复制地址栏链接'); showToast('复制失败，请手动复制地址栏链接'); }
    function fallback() {
      try {
        var ta = document.createElement('textarea');
        ta.value = url;
        ta.setAttribute('readonly', '');
        ta.style.position = 'fixed';
        ta.style.left = '-9999px';
        ta.style.top = '0';
        document.body.appendChild(ta);
        ta.select();
        var okc = false;
        try { okc = document.execCommand('copy'); } catch (e) { okc = false; }
        document.body.removeChild(ta);
        if (okc) ok(); else fail();
      } catch (e) { fail(); }
    }
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(url).then(ok, fallback);
    } else {
      fallback();
    }
  }

  function download(filename, text, mime) {
    var blob = new Blob([text], { type: mime });
    var url = URL.createObjectURL(blob);
    var a = document.createElement('a');
    a.href = url;
    a.download = filename;
    a.style.display = 'none';
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    setTimeout(function () { URL.revokeObjectURL(url); }, 2000);
  }

  function csvCell(v) {
    return '"' + String(v).replace(/"/g, '""') + '"';
  }

  function buildCsv() {
    var lines = [E.CSV_HEADER.map(csvCell).join(',')];
    model.rows.forEach(function (r) {
      lines.push(csvCells(r).map(csvCell).join(','));
    });
    return '\uFEFF' + lines.join('\r\n') + '\r\n';
  }

  function exportLineD(keys, marks) {
    return 'M' + keys.map(function (k) {
      var m = marks[k];
      return n2(m.x + m.w / 2) + ' ' + n2(m.y + m.h / 2);
    }).join(' L ');
  }

  function buildExportSvg() {
    var EW = E.EXPORT_W;
    var EH = E.EXPORT_H;
    var topPad = 116;
    var bottomPad = 56;
    var lay = E.layout(model, state, EW, EH, { compact: false, topPad: topPad, bottomPad: bottomPad });
    var d = model.nightByNum[state.night];
    var subtitle = E.VIEW_SUBTITLES[state.view];
    var hint = E.VIEW_HINTS[state.view];
    var out = [];
    out.push('<?xml version="1.0" encoding="UTF-8"?>');
    out.push('<svg xmlns="http://www.w3.org/2000/svg" width="' + EW + '" height="' + EH + '" viewBox="0 0 ' + EW + ' ' + EH + '" role="img" aria-labelledby="exp-title exp-desc">');
    out.push('<title id="exp-title">' + E.esc(E.STORY_TITLE + ' · ' + E.VIEW_LABELS[state.view] + ' · ' + d.label + '（' + d.short + '）') + '</title>');
    out.push('<desc id="exp-desc">' + E.esc('云岭天文台 2026 秋季变星监测（虚构合成）：8 颗变星 × 12 夜 = 96 次测光。' + subtitle + E.insight(model, state)) + '</desc>');
    out.push('<rect width="' + EW + '" height="' + EH + '" fill="' + C.bg + '"/>');
    out.push('<g font-family="' + FONT_BODY + '" fill="' + C.text + '">');
    out.push('<text x="48" y="46" fill="' + C.gold + '" font-size="13" letter-spacing="2">' + E.esc(E.STORY_BRAND) + '</text>');
    out.push('<text x="48" y="96" fill="' + C.text + '" font-size="30" font-family="' + FONT_DISPLAY + '" font-weight="700">' + E.esc(E.STORY_TITLE) + '</text>');
    out.push('<text x="48" y="122" fill="' + C.muted + '" font-size="11">' + E.esc(E.VIEW_LABELS[state.view] + ' · ' + d.label + '（' + d.short + '）｜' + subtitle + '｜' + hint) + '</text>');
    out.push('<text x="1152" y="46" fill="' + C.muted + '" font-size="11" text-anchor="end">8 颗变星 × 12 夜 · 96 次测光 · 单位：星等 / 角秒 / 帧</text>');
    out.push('<line x1="48" y1="136" x2="1152" y2="136" stroke="rgba(246,197,107,0.38)"/>');
    if (lay.band.opacity > 0.001) {
      out.push('<rect x="' + n2(lay.band.x) + '" y="' + n2(lay.band.y) + '" width="' + n2(lay.band.w) + '" height="' + n2(lay.band.h) + '" rx="12" fill="' + C.band + '" stroke="' + C.bandStroke + '" stroke-width="1" opacity="' + n2(lay.band.opacity) + '"/>');
    }
    out.push(staticMarkup(state.view, lay.axes, { compact: false, exportMode: true }));
    model.stars.forEach(function (star) {
      var ln = lay.lines[star.id];
      if (ln.opacity <= 0.001) return;
      var keys = E.lineKeys(model, star.id, state.view);
      out.push('<path d="' + exportLineD(keys, lay.marks) + '" fill="none" stroke="' + star.color + '" stroke-width="' + n2(ln.width) + '" stroke-linecap="round" stroke-linejoin="round" opacity="' + n2(ln.opacity) + '" data-testid="star-line" data-star="' + star.id + '" data-points="' + keys.length + '"/>');
    });
    model.rows.forEach(function (r) {
      var m = lay.marks[r.key];
      if (m.opacity <= 0.001) return;
      var star = model.starById[r.star_id];
      var sel = state.star === r.star_id;
      out.push('<path d="' + E.markPath(m.x, m.y, m.w, m.h, m.r) + '" fill="' + star.color + '" opacity="' + n2(m.opacity) + '"' +
        (sel ? ' stroke="#ffffff" stroke-width="1.8"' : '') +
        ' data-testid="mark" data-star="' + r.star_id + '" data-night="' + r.night + '" data-key="' + r.key + '" data-x="' + n2(m.x) + '" data-y="' + n2(m.y) + '" data-w="' + n2(m.w) + '" data-h="' + n2(m.h) + '" data-r="' + n2(m.r) + '" data-opacity="' + n2(m.opacity) + '"/>');
    });
    out.push('<g font-size="12.5">');
    model.order.forEach(function (sid, i) {
      var star = model.starById[sid];
      var sum = model.starSummary[sid];
      var x = 48 + i * 132;
      out.push('<circle cx="' + x + '" cy="797" r="5.5" fill="' + star.color + '"/><text x="' + (x + 13) + '" y="801.5" fill="' + C.text2 + '">' + E.esc(star.name + ' ' + E.fmt1(sum.amp)) + '</text>');
    });
    out.push('</g>');
    out.push('<text x="48" y="828" fill="' + C.muted + '" font-size="10.5">' + E.esc('数据：云岭天文台 2026 秋季变星监测（虚构合成）· 96 次测光 · 仅用于出题与评测，不得作为真实天文数据引用') + '</text>');
    out.push('<text x="1152" y="828" fill="' + C.muted + '" font-size="10.5" text-anchor="end">' + E.esc('MIT · 云岭天文台 YUNLING OBSERVATORY') + '</text>');
    out.push('</g>');
    out.push('</svg>');
    return out.join('\n') + '\n';
  }

  function exportSvg() {
    var name = 'yunling-2026-' + state.view + '-n' + state.night + '.svg';
    download(name, buildExportSvg(), 'image/svg+xml;charset=utf-8');
    setStatus('已导出当前视图：' + name);
    showToast('已导出 ' + name);
  }

  function exportCsv() {
    var name = 'yunling-2026-observations.csv';
    download(name, buildCsv(), 'text/csv;charset=utf-8');
    setStatus('已导出数据表：' + name);
    showToast('已导出 ' + name);
  }

  function bindEvents() {
    Object.keys(tabEls).forEach(function (v) {
      tabEls[v].addEventListener('click', function () { setView(v); });
    });
    var tabsEl = $('[data-testid="view-tabs"]');
    tabsEl.addEventListener('keydown', function (ev) {
      var t = ev.target.closest ? ev.target.closest('[role="tab"]') : null;
      if (!t) return;
      var idx = E.VIEWS.indexOf(t.dataset.view);
      var next = null;
      if (ev.key === 'ArrowRight' || ev.key === 'ArrowDown') next = (idx + 1) % E.VIEWS.length;
      else if (ev.key === 'ArrowLeft' || ev.key === 'ArrowUp') next = (idx - 1 + E.VIEWS.length) % E.VIEWS.length;
      else if (ev.key === 'Home') next = 0;
      else if (ev.key === 'End') next = E.VIEWS.length - 1;
      if (next == null) return;
      ev.preventDefault();
      var v = E.VIEWS[next];
      setView(v);
      if (tabEls[v]) tabEls[v].focus();
    });

    dom.nightGroup.addEventListener('keydown', function (ev) {
      var t = ev.target.closest ? ev.target.closest('[role="radio"]') : null;
      if (!t) return;
      var curNight = Number(t.dataset.night);
      var total = model.nights.length;
      var next = null;
      if (ev.key === 'ArrowRight' || ev.key === 'ArrowDown') next = (curNight % total) + 1;
      else if (ev.key === 'ArrowLeft' || ev.key === 'ArrowUp') next = ((curNight - 2 + total) % total) + 1;
      else if (ev.key === 'Home') next = 1;
      else if (ev.key === 'End') next = total;
      if (next == null) return;
      ev.preventDefault();
      setNight(next);
      if (nightEls[next]) nightEls[next].focus();
    });

    dom.play.addEventListener('click', togglePlay);
    dom.speed.addEventListener('change', function () {
      speed = Number(dom.speed.value) || 1;
      if (playing) scheduleTick();
    });

    dom.tableToggle.addEventListener('click', function () {
      var open = dom.tableWrap.hidden;
      dom.tableWrap.hidden = !open;
      dom.tableToggle.setAttribute('aria-expanded', open ? 'true' : 'false');
      dom.tableToggle.textContent = open ? '收起数据表' : '展开数据表';
    });

    $('[data-testid="export-svg"]').addEventListener('click', exportSvg);
    $('[data-testid="export-csv"]').addEventListener('click', exportCsv);
    $('[data-testid="copy-link"]').addEventListener('click', copyLink);

    document.addEventListener('keydown', onGlobalKey);

    window.addEventListener('hashchange', function () {
      /* 页内锚点（跳过链接 #main）不改变状态：立即写回规范 hash。 */
      if (location.hash === '#main') { updateHash(); return; }
      var parsed = E.parseHash(location.hash, model);
      if (parsed.view !== state.view || parsed.night !== state.night || parsed.star !== state.star) {
        var dur = parsed.view !== state.view ? E.DURATION.view : (parsed.night !== state.night ? E.DURATION.night : E.DURATION.select);
        setState(parsed, { fromHash: true, duration: reduced ? 0 : dur });
      } else {
        updateHash();
      }
    });

    var resizeRaf = null;
    function onResize() {
      if (resizeRaf) cancelAnimationFrame(resizeRaf);
      resizeRaf = requestAnimationFrame(function () {
        resizeRaf = null;
        var w = Math.round(dom.wrap.clientWidth || 880);
        if (w < 280) w = 280;
        var c = w < E.COMPACT_BREAKPOINT;
        if (w === W && c === compact) return;
        measureAndRebuild();
      });
    }
    if (window.ResizeObserver) {
      var ro = new ResizeObserver(onResize);
      ro.observe(dom.wrap);
    }
    window.addEventListener('resize', onResize);

    if (window.matchMedia) {
      var mq = window.matchMedia('(prefers-reduced-motion: reduce)');
      var onChange = function (ev) { reduced = ev.matches; };
      if (mq.addEventListener) mq.addEventListener('change', onChange);
      else if (mq.addListener) mq.addListener(onChange);
    }
  }

  function onGlobalKey(ev) {
    if (ev.defaultPrevented || ev.metaKey || ev.ctrlKey || ev.altKey) return;
    var t = ev.target;
    if (ev.key === 'Escape') {
      hideTooltip();
      if (state.star) setState({ star: '' }, { duration: reduced ? 0 : E.DURATION.select });
      return;
    }
    if (t && t.closest && t.closest('button, a, input, select, textarea, [role="tab"], [role="radio"], [contenteditable="true"]')) return;
    var k = ev.key;
    if (k === ' ' || k === 'Spacebar') {
      ev.preventDefault();
      togglePlay();
      return;
    }
    if (k === 'ArrowLeft') { ev.preventDefault(); setNight(state.night - 1); return; }
    if (k === 'ArrowRight') { ev.preventDefault(); setNight(state.night + 1); return; }
    if (k === 'p' || k === 'P') { ev.preventDefault(); togglePlay(); return; }
    if (k >= '1' && k <= '5') {
      ev.preventDefault();
      setView(E.VIEWS[Number(k) - 1]);
    }
  }

  /* ------------------------------ 启动 ------------------------------ */

  function init() {
    model = E.buildModel(window.STORY_DATA);
    state = E.parseHash(location.hash, model);
    reduced = !!(window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches);
    cacheDom();
    buildNights();
    buildMarks();
    buildLines();
    buildBand();
    buildLegend();
    fillKpis();
    buildTable();
    measureAndRebuild();
    bindEvents();
    applyStateChrome();
    updatePlayButton();
    updateLive();
    document.body.dataset.ready = 'true';
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }
})();
