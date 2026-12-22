/* 云岭天文台 · 十二夜星野 — 纯函数口径与布局（无 DOM、无副作用）
 *
 * 输入：window.STORY_DATA（stars / nights / meta / rows，全部为原始字段）。
 * 输出：model（相位、变幅、最亮/最暗、均值、变幅序、看点文案、档案、KPI）
 *       + layout（五视图的标记目标几何、夜带、线条、静态坐标轴）
 *       + hash 解析/构造、圆角矩形路径、格式化。
 *
 * 全部派生值在浏览器端由原始字段实时计算，不写回数据；口径见 brief.md §4。
 */
(function (global) {
  'use strict';

  var VIEWS = ['light', 'phase', 'cmd', 'seeing', 'log'];
  var VIEW_LABELS = { light: '光变', phase: '相位', cmd: '色等', seeing: '视宁', log: '观测历' };
  var VIEW_SUBTITLES = {
    light: '十二夜里的明暗起伏：同一颗星的 12 次测光连成一条光变曲线。',
    phase: '按各自周期折叠到 0–1 相位：把十二夜摊平成一个周期。',
    cmd: '色指数与星等：蓝而亮，还是红而暗？每夜测光各落一方。',
    seeing: '视宁度与测光误差：夜空越抖，测光越毛糙。',
    log: '观测历：十二夜 × 八颗星，每格一次测光；曝光条越长，叠的帧越多。'
  };
  var VIEW_HINTS = {
    light: '横轴 = 观测夜（第 1–12 夜）；纵轴 = 视星等（反向，越上越亮）；8 条线 = 8 颗变星；当前夜圆点放大。',
    phase: '横轴 = 相位（0–1）；纵轴 = 视星等（反向）；每条折线按相位升序连接 12 次测光，不跨 0/1 接缝。',
    cmd: '横轴 = 色指数 B−V（越右越红）；纵轴 = 视星等（越上越亮）；气泡面积 ∝ 曝光帧数；虚线 = 全场均值。',
    seeing: '横轴 = 视宁度（角秒，越右越差）；纵轴 = 测光误差（越上越大）；虚线 = 全场均值；当前夜满透明。',
    log: '横轴 = 观测夜（12 夜），顶部注记月相；纵轴 = 变星（按变幅降序）；曝光条宽度 ∝ 曝光帧数；当前夜满透明。'
  };

  var STORY_TITLE = '十二夜星野 · 2026 云岭天文台变星监测手记';
  var STORY_BRAND = '云岭天文台 YUNLING OBSERVATORY';
  var DISCLAIMER = '全部恒星、星座、周期、观测值与文案均为虚构合成，仅用于出题与评测，不得作为真实天文数据引用。';

  var STAR_COLORS = {
    s1: '#F6C56B', s2: '#7FD3E6', s3: '#F08E7E', s4: '#B7A4F5',
    s5: '#86DDA6', s6: '#F2A6C8', s7: '#FF9F5A', s8: '#8FB8F5'
  };

  // 动效 / 导出 / 布局契约（与 tokens.json、brief.md §4 一致）
  var DURATION = { view: 620, night: 480, select: 240, mark: 280 };
  var PLAY_MS = { 0.5: 3000, 1: 1500, 2: 750 };
  var REDUCED_PLAY_MS = 1200;
  var COMPACT_BREAKPOINT = 700;
  var EXPORT_W = 1200;
  var EXPORT_H = 840;

  var MAG_TOP = 8.0;
  var MAG_BOT = 14.5;
  var BV_MIN = 0.15;
  var BV_MAX = 1.10;
  var SEEING_MIN = 0.95;
  var SEEING_MAX = 3.25;
  var ERR_MIN = 0.0;
  var ERR_MAX = 0.13;

  var MARGIN = { desktop: { L: 112, R: 28, T: 46, B: 56 }, compact: { L: 44, R: 14, T: 36, B: 48 } };
  var CHART_H = { desktop: 420, compact: 380 };
  var COL_INSET = 10;
  var BUBBLE_R = { desktop: 2.0, compact: 1.5 };
  var DOT_R = { desktop: { selected: 7.0, normal: 4.6 }, compact: { selected: 5.5, normal: 3.6 } };
  var LOG_H = { desktop: 16.0, compact: 10.0 };
  var LOG_W = { desktop: { base: 12.0, span: 46.0 }, compact: { base: 5.0, span: 15.0 } };
  var LOG_FRAME_MIN = 8.0;
  var LOG_FRAME_SPAN = 20.0;
  var BAND_HALF = 0.36;
  var BAND_INSET_Y = 6.0;
  var LINE_W = { desktop: { selected: 3.2, normal: 2.0 }, compact: { selected: 2.6, normal: 1.7 } };

  var CSV_HEADER = ['星名', '星座', '类型', '观测夜', '日期', '星期', '视星等(等)', '测光误差(等)', '色指数(B−V)', '大气质量', '视宁度(″)', '曝光帧数', '相位', '月相(%)'];

  /* ------------------------------ 数值与格式 ------------------------------ */

  function clamp(v, lo, hi) { return Math.max(lo, Math.min(hi, v)); }
  function r1(x) { return Math.floor(x * 10 + 0.5) / 10; }
  function r2(x) { return Math.floor(x * 100 + 0.5) / 100; }
  function r3(x) { return Math.floor(x * 1000 + 0.5) / 1000; }
  function fmt1(x) { return r1(x).toFixed(1); }
  function fmt2(x) { return r2(x).toFixed(2); }
  function fmtInt(n) { return String(Math.round(n)).replace(/\B(?=(\d{3})+(?!\d))/g, ','); }
  function fmtSigned1(x) { return (x >= 0 ? '+' : '') + fmt1(x); }
  function posMod(x, p) { return ((x % p) + p) % p; }
  function esc(s) {
    return String(s == null ? '' : s)
      .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;').replace(/'/g, '&#39;');
  }
  function shortDate(date) { return date.slice(5, 7) + '/' + date.slice(8, 10); }
  function dayOfMonth(date) { return date.slice(8, 10); }

  /* ------------------------------ 模型 ------------------------------ */

  function buildModel(data) {
    var meta = data.meta || {};
    var starOrder = (data.stars || []).map(function (s) { return s.id; });
    var stars = (data.stars || []).map(function (s) {
      return {
        id: s.id, name: s.name, constellation: s.constellation, type: s.type,
        period_days: Number(s.period_days), epoch_mjd: Number(s.epoch_mjd),
        tagline: s.tagline || '', note: s.note || '',
        color: STAR_COLORS[s.id] || '#F6C56B'
      };
    });
    var starById = {};
    stars.forEach(function (s) { starById[s.id] = s; });
    var nights = (data.nights || []).slice().sort(function (a, b) { return a.night - b.night; }).map(function (n) {
      return {
        night: Number(n.night), date: n.date, weekday: n.weekday, moon_pct: Number(n.moon_pct),
        short: shortDate(n.date), day: dayOfMonth(n.date),
        label: '第 ' + Number(n.night) + ' 夜'
      };
    });
    var nightByNum = {};
    nights.forEach(function (n) { nightByNum[n.night] = n; });
    var mjd0 = Number(meta.mjd_night1);
    var step = Number(meta.night_step_days);

    function phaseOf(star, night) {
      var mjd = mjd0 + step * (night - 1);
      return posMod(mjd - star.epoch_mjd, star.period_days) / star.period_days;
    }

    var rows = (data.rows || []).map(function (r) {
      var star = starById[r.star_id];
      var night = Number(r.night);
      return {
        star_id: r.star_id, night: night,
        mag: Number(r.mag), mag_err: Number(r.mag_err), bv: Number(r.bv),
        airmass: Number(r.airmass), seeing: Number(r.seeing), frames: Number(r.frames),
        phase: phaseOf(star, night),
        key: r.star_id + '-n' + night
      };
    });
    rows.sort(function (a, b) {
      return a.night - b.night || starOrder.indexOf(a.star_id) - starOrder.indexOf(b.star_id);
    });
    var rowByKey = {};
    var rowsByStar = {};
    var rowsByNight = {};
    stars.forEach(function (s) { rowsByStar[s.id] = []; });
    nights.forEach(function (n) { rowsByNight[n.night] = []; });
    rows.forEach(function (r) {
      rowByKey[r.key] = r;
      rowsByStar[r.star_id].push(r);
      rowsByNight[r.night].push(r);
    });
    stars.forEach(function (s) {
      rowsByStar[s.id].sort(function (a, b) { return a.night - b.night; });
    });
    nights.forEach(function (n) {
      rowsByNight[n.night].sort(function (a, b) { return starOrder.indexOf(a.star_id) - starOrder.indexOf(b.star_id); });
    });

    /* 每颗星：变幅（星等十分位整数运算）、最亮/最暗（并列取较早夜）、均值、变幅序（竞争排名）。 */
    var starSummary = {};
    stars.forEach(function (s) {
      var list = rowsByStar[s.id];
      var magsT = list.map(function (r) { return Math.round(r.mag * 10); });
      var bvC = list.map(function (r) { return Math.round(r.bv * 100); });
      var errC = list.map(function (r) { return Math.round(r.mag_err * 100); });
      var mn = Math.min.apply(null, magsT);
      var mx = Math.max.apply(null, magsT);
      var brightNights = list.filter(function (r) { return Math.round(r.mag * 10) === mn; }).map(function (r) { return r.night; }).sort(function (a, b) { return a - b; });
      var faintNights = list.filter(function (r) { return Math.round(r.mag * 10) === mx; }).map(function (r) { return r.night; }).sort(function (a, b) { return a - b; });
      var frames = list.reduce(function (s2, r) { return s2 + r.frames; }, 0);
      starSummary[s.id] = {
        id: s.id,
        ampT: mx - mn,
        amp: (mx - mn) / 10,
        meanMag: r2(magsT.reduce(function (a, b) { return a + b; }, 0) / 10 / list.length),
        meanBv: r2(bvC.reduce(function (a, b) { return a + b; }, 0) / 100 / list.length),
        meanErr: r2(errC.reduce(function (a, b) { return a + b; }, 0) / 100 / list.length),
        meanFrames: r1(frames / list.length),
        frameSum: frames,
        bright: { mag: mn / 10, magT: mn, night: brightNights[0], nights: brightNights, ties: brightNights.length },
        faint: { mag: mx / 10, magT: mx, night: faintNights[0], nights: faintNights, ties: faintNights.length }
      };
    });
    stars.forEach(function (s) {
      var ampT = starSummary[s.id].ampT;
      starSummary[s.id].ampRank = 1 + stars.filter(function (o) { return starSummary[o.id].ampT > ampT; }).length;
      starSummary[s.id].ampTieCount = stars.filter(function (o) { return starSummary[o.id].ampT === ampT; }).length;
      starSummary[s.id].period = s.period_days;
    });
    /* 变幅序：变幅降序，并列按星表编号升序（legend / 观测历行序 / 档案默认）。 */
    var order = stars.map(function (s) { return s.id; }).sort(function (a, b) {
      return starSummary[b].ampT - starSummary[a].ampT || starOrder.indexOf(a) - starOrder.indexOf(b);
    });

    /* 全场聚合。 */
    var magsAllT = rows.map(function (r) { return Math.round(r.mag * 10); });
    var totalFrames = rows.reduce(function (s, r) { return s + r.frames; }, 0);
    var meanSeeing = r2(rows.reduce(function (s, r) { return s + Math.round(r.seeing * 100); }, 0) / 100 / rows.length);
    var meanErr = r2(rows.reduce(function (s, r) { return s + Math.round(r.mag_err * 100); }, 0) / 100 / rows.length);
    var meanBv = r2(rows.reduce(function (s, r) { return s + Math.round(r.bv * 100); }, 0) / 100 / rows.length);
    var meanMag = r2(magsAllT.reduce(function (a, b) { return a + b; }, 0) / 10 / rows.length);

    function globalExtreme(pickMin) {
      var target = pickMin ? Math.min.apply(null, magsAllT) : Math.max.apply(null, magsAllT);
      var cands = rows.filter(function (r) { return Math.round(r.mag * 10) === target; });
      var ids = cands.map(function (r) { return r.star_id; }).filter(function (v, i, a) { return a.indexOf(v) === i; })
        .sort(function (a, b) { return starOrder.indexOf(a) - starOrder.indexOf(b); });
      var sid = ids[0];
      var nights = cands.filter(function (r) { return r.star_id === sid; }).map(function (r) { return r.night; }).sort(function (a, b) { return a - b; });
      return { star_id: sid, night: nights[0], nights: nights, ties: nights.length, magT: target };
    }
    var brightest = globalExtreme(true);
    var faintest = globalExtreme(false);
    var ampLeader = order[0];

    var totals = {
      count: rows.length, starCount: stars.length, nightCount: nights.length,
      totalFrames: totalFrames, meanFrames: r1(totalFrames / rows.length),
      meanSeeing: meanSeeing, seeingMin: Math.min.apply(null, rows.map(function (r) { return r.seeing; })),
      seeingMax: Math.max.apply(null, rows.map(function (r) { return r.seeing; })),
      meanErr: meanErr, meanBv: meanBv, meanMag: meanMag,
      ampMax: starSummary[ampLeader].amp, ampLeader: ampLeader,
      brightest: brightest, faintest: faintest
    };

    /* 逐夜聚合与象限计数（阈值 = 全场均值保留 2 位；严格小于才计入）。 */
    var refs = { bv: meanBv, mag: meanMag, seeing: meanSeeing, err: meanErr };
    function quadrantCount(list) {
      return {
        cmdBlueBright: list.filter(function (r) { return r.bv < refs.bv && r.mag < refs.mag; }).length,
        cmdRedFaint: list.filter(function (r) { return r.bv > refs.bv && r.mag > refs.mag; }).length,
        seeGoodSmall: list.filter(function (r) { return r.seeing < refs.seeing && r.mag_err < refs.err; }).length
      };
    }
    function pickExtreme(list, key, pickMin) {
      var best = null;
      list.forEach(function (r) {
        if (!best) { best = r; return; }
        var a = r[key], b = best[key];
        var better = pickMin ? a < b : a > b;
        if (better || (a === b && starOrder.indexOf(r.star_id) < starOrder.indexOf(best.star_id))) best = r;
      });
      return best;
    }
    var nightStats = {};
    nights.forEach(function (n) {
      var list = rowsByNight[n.night];
      var mt = list.map(function (r) { return Math.round(r.mag * 10); });
      nightStats[n.night] = {
        night: n.night, meanMag: r2(mt.reduce(function (a, b) { return a + b; }, 0) / 10 / list.length),
        meanBv: r2(list.reduce(function (s, r) { return s + Math.round(r.bv * 100); }, 0) / 100 / list.length),
        meanErr: r2(list.reduce(function (s, r) { return s + Math.round(r.mag_err * 100); }, 0) / 100 / list.length),
        meanSeeing: r2(list.reduce(function (s, r) { return s + Math.round(r.seeing * 100); }, 0) / 100 / list.length),
        framesSum: list.reduce(function (s, r) { return s + r.frames; }, 0),
        brightest: pickExtreme(list, 'mag', true),
        faintest: pickExtreme(list, 'mag', false),
        bluest: pickExtreme(list, 'bv', true),
        reddest: pickExtreme(list, 'bv', false),
        maxFrames: pickExtreme(list, 'frames', false),
        quadrants: quadrantCount(list)
      };
    });
    var quadrants = { all: quadrantCount(rows), byNight: {} };
    nights.forEach(function (n) { quadrants.byNight[n.night] = nightStats[n.night].quadrants; });

    var model = {
      meta: meta, stars: stars, starById: starById, starOrder: starOrder,
      nights: nights, nightByNum: nightByNum, rows: rows, rowByKey: rowByKey,
      rowsByStar: rowsByStar, rowsByNight: rowsByNight,
      starSummary: starSummary, order: order,
      totals: totals, refs: refs, nightStats: nightStats, quadrants: quadrants,
      nightsByNum: nightByNum
    };
    model.kpi = buildKpi(model);
    model.profiles = {};
    stars.forEach(function (s) { model.profiles[s.id] = buildProfile(model, s.id); });
    return model;
  }

  function buildKpi(model) {
    var t = model.totals;
    var bStar = model.starById[t.brightest.star_id];
    var fStar = model.starById[t.faintest.star_id];
    var aStar = model.starById[t.ampLeader];
    var brightSub = '《' + bStar.name + '》· 第 ' + t.brightest.night + ' 夜' + (t.brightest.ties > 1 ? '（并列 ' + t.brightest.ties + ' 夜）' : '');
    var faintSub = '《' + fStar.name + '》· 第 ' + t.faintest.night + ' 夜' + (t.faintest.ties > 1 ? '（并列 ' + t.faintest.ties + ' 夜）' : '');
    return {
      count: { label: '测光总数', value: t.count + ' 次', sub: t.starCount + ' 颗变星 × ' + t.nightCount + ' 夜' },
      frames: { label: '累计曝光', value: fmtInt(t.totalFrames) + ' 帧', sub: '平均 ' + fmt1(t.meanFrames) + ' 帧/次' },
      seeing: { label: '平均视宁', value: fmt2(t.meanSeeing) + '″', sub: fmt2(t.seeingMin) + '–' + fmt2(t.seeingMax) + '″' },
      brightest: { label: '最亮一测', value: fmt1(t.brightest.magT / 10) + ' 等', sub: brightSub },
      faintest: { label: '最暗一测', value: fmt1(t.faintest.magT / 10) + ' 等', sub: faintSub },
      amp: { label: '最大变幅', value: fmt1(t.ampMax) + ' 等', sub: '《' + aStar.name + '》· 变幅第 1' }
    };
  }

  function buildProfile(model, sid) {
    var s = model.starById[sid];
    var sum = model.starSummary[sid];
    var tie = function (k) { return k > 1 ? '（并列 ' + k + ' 夜）' : ''; };
    return {
      id: sid, name: s.name, constellation: s.constellation, type: s.type,
      tagline: s.tagline, note: s.note,
      period: s.period_days.toFixed(2),
      amp: fmt1(sum.amp),
      ampRankText: '第 ' + sum.ampRank + ' / ' + model.stars.length,
      meanMag: fmt2(sum.meanMag),
      meanBv: fmt2(sum.meanBv),
      meanErr: fmt2(sum.meanErr),
      meanFrames: fmt1(sum.meanFrames),
      frameSum: String(sum.frameSum),
      brightText: fmt1(sum.bright.mag) + ' 等 · 第 ' + sum.bright.night + ' 夜' + tie(sum.bright.ties),
      faintText: fmt1(sum.faint.mag) + ' 等 · 第 ' + sum.faint.night + ' 夜' + tie(sum.faint.ties)
    };
  }

  /* ------------------------------ 看点文案（逐字契约） ------------------------------ */

  function insight(model, state) {
    var view = state.view;
    var night = state.night;
    var n = model.nightByNum[night];
    var st = model.nightStats[night];
    var short = n.short;
    var name = function (id) { return model.starById[id].name; };
    if (view === 'light') {
      var b = st.brightest, f = st.faintest;
      var delta;
      if (night === 1) {
        delta = '观测季首夜';
      } else {
        var prev = model.nightStats[night - 1].meanMag;
        var d = r2(st.meanMag - prev);
        if (d > 0) delta = '较上一夜变暗 ' + fmt2(d) + ' 等';
        else if (d < 0) delta = '较上一夜变亮 ' + fmt2(-d) + ' 等';
        else delta = '较上一夜持平';
      }
      return '第 ' + night + ' 夜（' + short + '）最亮《' + name(b.star_id) + '》' + fmt1(b.mag) + ' 等，最暗《' + name(f.star_id) + '》' + fmt1(f.mag) + ' 等；当夜平均星等 ' + fmt2(st.meanMag) + ' 等，' + delta + '。';
    }
    if (view === 'phase') {
      var list = model.rowsByNight[night];
      var smin = list.slice().sort(function (a, b2) { return a.phase - b2.phase || model.starOrder.indexOf(a.star_id) - model.starOrder.indexOf(b2.star_id); })[0];
      var smax = list.slice().sort(function (a, b2) { return b2.phase - a.phase || model.starOrder.indexOf(a.star_id) - model.starOrder.indexOf(b2.star_id); })[0];
      var k = list.filter(function (r) { return r.phase >= 0.75; }).length;
      var leadId = model.totals.ampLeader;
      return '第 ' + night + ' 夜（' + short + '）8 颗星的折叠相位介于 ' + fmt2(smin.phase) + '（《' + name(smin.star_id) + '》）与 ' + fmt2(smax.phase) + '（《' + name(smax.star_id) + '》）之间，其中 ' + k + ' 颗落在 0.75–1.00 区间；全场变幅之首《' + name(leadId) + '》' + fmt1(model.starSummary[leadId].amp) + ' 等。';
    }
    if (view === 'cmd') {
      var bl = st.bluest, rd = st.reddest;
      var kc = st.quadrants.cmdBlueBright;
      return '第 ' + night + ' 夜（' + short + '）《' + name(bl.star_id) + '》最蓝（B−V ' + fmt2(bl.bv) + '），《' + name(rd.star_id) + '》最红（' + fmt2(rd.bv) + '）；当夜均值 B−V ' + fmt2(st.meanBv) + '、星等 ' + fmt2(st.meanMag) + ' 等，' + kc + ' 次落在「蓝而亮」象限。';
    }
    if (view === 'seeing') {
      var l2 = model.rowsByNight[night];
      var pick = function (key, pickMin) {
        return l2.slice().sort(function (a, b2) {
          var d2 = pickMin ? a[key] - b2[key] : b2[key] - a[key];
          return Math.abs(d2) > 1e-12 ? d2 : model.starOrder.indexOf(a.star_id) - model.starOrder.indexOf(b2.star_id);
        })[0];
      };
      var smin2 = pick('seeing', true), smax2 = pick('seeing', false);
      var emin = pick('mag_err', true), emax = pick('mag_err', false);
      var ks = st.quadrants.seeGoodSmall;
      return '第 ' + night + ' 夜（' + short + '）视宁度 ' + fmt2(smin2.seeing) + '–' + fmt2(smax2.seeing) + '″、测光误差 ' + fmt2(emin.mag_err) + '–' + fmt2(emax.mag_err) + ' 等；全场均值视宁 ' + fmt2(model.refs.seeing) + '″、误差 ' + fmt2(model.refs.err) + ' 等，当夜 ' + ks + ' 次落在「视宁优·误差小」象限。';
    }
    var mf = st.maxFrames;
    return '第 ' + night + ' 夜（' + short + '）月相 ' + n.moon_pct + '%，8 颗星均有测光：当夜合计曝光 ' + st.framesSum + ' 帧（《' + name(mf.star_id) + '》最多 ' + mf.frames + ' 帧）；全场累计 ' + fmtInt(model.totals.totalFrames) + ' 帧、平均视宁 ' + fmt2(model.refs.seeing) + '″。';
  }

  /* ------------------------------ 路径与 key 排序 ------------------------------ */

  function n2(x) {
    var v = Math.round(x * 100) / 100;
    return String(v);
  }

  function markPath(x, y, w, h, r) {
    r = Math.max(0, Math.min(r, w / 2, h / 2));
    if (r <= 0.01) return 'M' + n2(x) + ' ' + n2(y) + ' H' + n2(x + w) + ' V' + n2(y + h) + ' H' + n2(x) + ' Z';
    var x1 = x + r, x2 = x + w - r, y1 = y + r, y2 = y + h - r;
    return 'M' + n2(x1) + ' ' + n2(y) +
      ' H' + n2(x2) +
      ' A' + n2(r) + ' ' + n2(r) + ' 0 0 1 ' + n2(x + w) + ' ' + n2(y1) +
      ' V' + n2(y2) +
      ' A' + n2(r) + ' ' + n2(r) + ' 0 0 1 ' + n2(x2) + ' ' + n2(y + h) +
      ' H' + n2(x1) +
      ' A' + n2(r) + ' ' + n2(r) + ' 0 0 1 ' + n2(x) + ' ' + n2(y2) +
      ' V' + n2(y1) +
      ' A' + n2(r) + ' ' + n2(r) + ' 0 0 1 ' + n2(x1) + ' ' + n2(y) + ' Z';
  }

  /* 线条连接顺序：光变 = 夜序；相位 = 相位升序（并列按夜序）；其余视图不显示线条。 */
  function lineKeys(model, starId, view) {
    var list = model.rowsByStar[starId].slice();
    if (view === 'phase') {
      list.sort(function (a, b) { return a.phase - b.phase || a.night - b.night; });
    } else {
      list.sort(function (a, b) { return a.night - b.night; });
    }
    return list.map(function (r) { return r.key; });
  }

  /* ------------------------------ 深链 ------------------------------ */

  function parseHash(hash, model) {
    var raw = String(hash || '').replace(/^#/, '');
    var params = {};
    raw.split('&').forEach(function (part) {
      if (!part) return;
      var i = part.indexOf('=');
      var k = i < 0 ? part : part.slice(0, i);
      var v = i < 0 ? '' : part.slice(i + 1);
      try { params[decodeURIComponent(k)] = decodeURIComponent(v); } catch (e) { params[k] = v; }
    });
    var view = VIEWS.indexOf(params.view) >= 0 ? params.view : 'light';
    var night = Number(params.night);
    if (!isFinite(night) || Math.floor(night) !== night || night < 1 || night > model.nights.length) night = 1;
    var star = params.star && model.starById[params.star] ? params.star : '';
    return { view: view, night: night, star: star };
  }

  function buildHash(state) {
    return '#view=' + state.view + '&night=' + state.night + (state.star ? '&star=' + state.star : '');
  }

  /* ------------------------------ 布局 ------------------------------ */

  function layout(model, state, W, H, opts) {
    opts = opts || {};
    var compact = !!opts.compact;
    var topPad = Number(opts.topPad || 0);
    var bottomPad = Number(opts.bottomPad || 0);
    var m = compact ? MARGIN.compact : MARGIN.desktop;
    var x0 = m.L, x1 = W - m.R;
    var y0 = topPad + m.T, y1 = H - bottomPad - m.B;
    var plotW = x1 - x0, plotH = y1 - y0;
    var colStep = (plotW - 2 * COL_INSET) / (model.nights.length - 1);
    var rowH = plotH / model.stars.length;

    function nx(night) { return x0 + COL_INSET + (night - 1) * colStep; }
    function phaseX(p) { return x0 + COL_INSET + p * (plotW - 2 * COL_INSET); }
    function magY(mag) { return y0 + (mag - MAG_TOP) / (MAG_BOT - MAG_TOP) * plotH; }
    function bvX(v) { return x0 + (v - BV_MIN) / (BV_MAX - BV_MIN) * plotW; }
    function seeX(v) { return x0 + (v - SEEING_MIN) / (SEEING_MAX - SEEING_MIN) * plotW; }
    function errY(v) { return y1 - (v - ERR_MIN) / (ERR_MAX - ERR_MIN) * plotH; }
    function rowY(k) { return y0 + (k + 0.5) * rowH; }

    var rowIndex = {};
    model.order.forEach(function (sid, k) { rowIndex[sid] = k; });

    var axes = {
      compact: compact,
      plot: { x0: x0, x1: x1, y0: y0, y1: y1, w: plotW, h: plotH },
      magTicks: [8.5, 9.5, 10.5, 11.5, 12.5, 13.5].map(function (v) { return { v: v, y: magY(v), label: v.toFixed(1) }; }),
      bvTicks: [0.2, 0.4, 0.6, 0.8, 1.0].map(function (v) { return { v: v, x: bvX(v), label: v.toFixed(1) }; }),
      seeingTicks: [1.0, 1.5, 2.0, 2.5, 3.0].map(function (v) { return { v: v, x: seeX(v), label: v.toFixed(1) }; }),
      errTicks: [0.02, 0.04, 0.06, 0.08, 0.10].map(function (v) { return { v: v, y: errY(v), label: v.toFixed(2) }; }),
      phaseTicks: [0, 0.25, 0.5, 0.75, 1.0].map(function (v) { return { v: v, x: phaseX(v), label: v.toFixed(2) }; }),
      nights: model.nights.map(function (n) {
        return { night: n.night, x: nx(n.night), short: n.short, day: n.day, moon: n.moon_pct, dateLabel: compact ? n.day : n.short };
      }),
      rows: model.order.map(function (sid, k) {
        var s = model.starById[sid];
        return {
          id: sid, index: k, y: rowY(k), name: s.name, amp: model.starSummary[sid].amp,
          label: compact ? s.name : s.name + ' ' + fmt1(model.starSummary[sid].amp) + ' 等'
        };
      }),
      refs: {
        bv: model.refs.bv, mag: model.refs.mag, seeing: model.refs.seeing, err: model.refs.err,
        bvX: bvX(model.refs.bv), magY: magY(model.refs.mag), seeX: seeX(model.refs.seeing), errY: errY(model.refs.err)
      }
    };

    var view = state.view;
    var nightSel = state.night;
    var starSel = state.star || '';
    var rSel = compact ? DOT_R.compact.selected : DOT_R.desktop.selected;
    var rNorm = compact ? DOT_R.compact.normal : DOT_R.desktop.normal;
    var marks = {};
    model.rows.forEach(function (r) {
      var cx, cy, w, h, rr, op;
      if (view === 'light') {
        cx = nx(r.night); cy = magY(r.mag);
        rr = r.night === nightSel ? rSel : rNorm;
        w = h = 2 * rr; op = 1;
      } else if (view === 'phase') {
        cx = phaseX(r.phase); cy = magY(r.mag);
        rr = r.night === nightSel ? rSel : rNorm;
        w = h = 2 * rr; op = 1;
      } else if (view === 'cmd') {
        cx = bvX(r.bv); cy = magY(r.mag);
        rr = (compact ? BUBBLE_R.compact : BUBBLE_R.desktop) * Math.sqrt(r.frames);
        w = h = 2 * rr; op = r.night === nightSel ? 1 : 0.22;
      } else if (view === 'seeing') {
        cx = seeX(r.seeing); cy = errY(r.mag_err);
        rr = r.night === nightSel ? rSel : rNorm;
        w = h = 2 * rr; op = r.night === nightSel ? 1 : 0.26;
      } else {
        var t = clamp((r.frames - LOG_FRAME_MIN) / LOG_FRAME_SPAN, 0, 1);
        w = compact ? LOG_W.compact.base + LOG_W.compact.span * t : LOG_W.desktop.base + LOG_W.desktop.span * t;
        h = compact ? LOG_H.compact : LOG_H.desktop;
        rr = h / 2;
        cx = nx(r.night); cy = rowY(rowIndex[r.star_id]);
        op = r.night === nightSel ? 1 : 0.62;
      }
      marks[r.key] = { x: cx - w / 2, y: cy - h / 2, w: w, h: h, r: rr, opacity: op };
    });

    var band = {
      x: nx(nightSel) - BAND_HALF * colStep,
      y: y0 - BAND_INSET_Y,
      w: 2 * BAND_HALF * colStep,
      h: plotH + 2 * BAND_INSET_Y,
      opacity: (view === 'light' || view === 'log') ? 1 : 0
    };

    var lw = compact ? LINE_W.compact : LINE_W.desktop;
    var lines = {};
    model.stars.forEach(function (s) {
      lines[s.id] = {
        opacity: (view === 'light' || view === 'phase') ? 1 : 0,
        width: starSel === s.id ? lw.selected : lw.normal
      };
    });

    var viewOpacity = {};
    VIEWS.forEach(function (v) { viewOpacity[v] = v === view ? 1 : 0; });

    return {
      view: view, night: nightSel, star: starSel, W: W, H: H, compact: compact,
      axes: axes, marks: marks, band: band, lines: lines, viewOpacity: viewOpacity
    };
  }

  global.StoryEngine = {
    VIEWS: VIEWS, VIEW_LABELS: VIEW_LABELS, VIEW_SUBTITLES: VIEW_SUBTITLES, VIEW_HINTS: VIEW_HINTS,
    STORY_TITLE: STORY_TITLE, STORY_BRAND: STORY_BRAND, DISCLAIMER: DISCLAIMER,
    STAR_COLORS: STAR_COLORS,
    DURATION: DURATION, PLAY_MS: PLAY_MS, REDUCED_PLAY_MS: REDUCED_PLAY_MS,
    COMPACT_BREAKPOINT: COMPACT_BREAKPOINT, EXPORT_W: EXPORT_W, EXPORT_H: EXPORT_H,
    MARGIN: MARGIN, CHART_H: CHART_H, CSV_HEADER: CSV_HEADER,
    buildModel: buildModel, insight: insight, lineKeys: lineKeys,
    markPath: markPath, layout: layout, parseHash: parseHash, buildHash: buildHash,
    r1: r1, r2: r2, fmt1: fmt1, fmt2: fmt2, fmtInt: fmtInt, fmtSigned1: fmtSigned1,
    clamp: clamp, esc: esc
  };
})(window);
