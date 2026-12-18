// Live flight view: two trajectories drawn in (slowed) real time, rocket with moving airbrakes, readouts.
// Clock must match link.run_flight(): sim time = (wall - countdown) * speed.

let LOC = "en";
const fmt = (v, d = 0) => {       // en: 3,048.5   mk: 3.048,5 (done by hand: not every browser ships mk-MK)
  const s = v.toLocaleString("en-US", { minimumFractionDigits: d, maximumFractionDigits: d });
  return LOC === "mk" ? s.replace(/[,.]/g, (c) => (c === "," ? "." : ",")) : s;
};

const TXT = {
  en: { realtime: "REAL TIME", slowmo: "SLOW-MO ", hwlive: "● AIRBRAKE HARDWARE LIVE", simonly: "○ SIMULATION ONLY",
    target: "TARGET", liftoff: "LIFTOFF", engineoff: "ENGINE OFF", torn: "FLAPS TORN OFF", limit: "limit",
    brakesAt: (p, a) => `AIRBRAKES ${p}% @ ${a} m`, autoAt: (t) => `🤖 AUTOPILOT TAKES OVER @ T+${t} s`,
    noBrakes: "NO AIRBRAKES", withBrakes: "WITH AIRBRAKES", topView: "TOP VIEW", cam: "spiral cam", flapsLost: "FLAPS LOST",
    flapsOut: "flaps out", flaps: "SLIDING AIRBRAKE FLAPS", onRail: "ON THE LAUNCH RAIL", ready: "READY FOR LAUNCH",
    countdown: "COUNTDOWN", ignition: "IGNITION", boost: "BOOST · MOTOR BURNING", apLost: "APOGEE · AIRBRAKES LOST",
    apDrogue: "APOGEE · DROGUE DEPLOY", unstable: "⚠ AIRBRAKES TORN OFF · UNSTABLE", deployed: "AIRBRAKES DEPLOYED",
    autoFly: "🤖 AUTOPILOT FLYING THE AIRBRAKES", coast: "COAST",
    alt: "ALTITUDE", vel: "VELOCITY", mach: "MACH", sos: "speed of sound", gf: "G-FORCE", onRocket: "on the rocket",
    brakes: "AIRBRAKES", closed: "closed", pred: "PREDICTED APOGEE", failed: "FAILED", gone: "flaps gone at",
    stress: "stress", locked: "locked until burnout", vsTarget: "vs target",
    setUp: "Set the airbrakes above and press <b>LAUNCH</b>", lift: "LIFTOFF!", apWith: "APOGEE WITH AIRBRAKES",
    missTxt: (m, above, t) => `${m} m ${above ? "above" : "below"} the ${t} m target`, without: "Without airbrakes:",
    tookOff: "airbrakes took off",
    failTxt: (mat, t, v, q) => `⚠ ${mat} flaps tore off at T+${t} s (${v} m/s, ${q} kPa air pressure). The rocket lost its brakes, wobbled unstable and flew higher than planned.`,
    material: "Material:", flapsCam: "flaps + cam", autoCard: "🤖 The flight computer flew the airbrakes by itself.",
    proj: "Projector mode (full screen)" },
  mk: { realtime: "РЕАЛНО ВРЕМЕ", slowmo: "ЗАБАВЕНО ", hwlive: "● КОЧНИЦИТЕ СЕ ПОВРЗАНИ", simonly: "○ САМО СИМУЛАЦИЈА",
    target: "ЦЕЛ", liftoff: "ПОЛЕТУВАЊЕ", engineoff: "МОТОРОТ ИСКЛУЧЕН", torn: "КЛАПНИТЕ СЕ ОТКИНАА", limit: "граница",
    brakesAt: (p, a) => `КОЧНИЦИ ${p}% @ ${a} m`, autoAt: (t) => `🤖 АВТОПИЛОТОТ ПРЕЗЕМА @ T+${t} s`,
    noBrakes: "БЕЗ КОЧНИЦИ", withBrakes: "СО КОЧНИЦИ", topView: "ПОГЛЕД ОДОЗГОРА", cam: "спирален диск", flapsLost: "КЛАПНИТЕ ИЗГУБЕНИ",
    flapsOut: "клапни надвор", flaps: "ЛИЗГАЧКИ КЛАПНИ", onRail: "НА ЛАНСИРНАТА ШИНА", ready: "ПОДГОТВЕНА ЗА ЛАНСИРАЊЕ",
    countdown: "ОДБРОЈУВАЊЕ", ignition: "ПАЛЕЊЕ", boost: "ЗАБРЗУВАЊЕ · МОТОРОТ ГОРИ", apLost: "АПОГЕЈ · КОЧНИЦИТЕ ИЗГУБЕНИ",
    apDrogue: "АПОГЕЈ · ПАДОБРАН", unstable: "⚠ КЛАПНИТЕ ОТКИНАТИ · НЕСТАБИЛНА", deployed: "КОЧНИЦИТЕ ОТВОРЕНИ",
    autoFly: "🤖 АВТОПИЛОТОТ ГИ УПРАВУВА КОЧНИЦИТЕ", coast: "ЛЕТ ПО ИНЕРЦИЈА",
    alt: "ВИСИНА", vel: "БРЗИНА", mach: "МАХ", sos: "брзина на звукот", gf: "G-СИЛА", onRocket: "на ракетата",
    brakes: "КОЧНИЦИ", closed: "затворени", pred: "ПРЕДВИДЕН АПОГЕЈ", failed: "ОТКАЖАА", gone: "клапните изгубени при",
    stress: "напрегање", locked: "заклучени до гаснење на моторот", vsTarget: "од целта",
    setUp: "Поставете ги кочниците горе и притиснете <b>ЛАНСИРАЈ</b>", lift: "ПОЛЕТУВАЊЕ!", apWith: "АПОГЕЈ СО КОЧНИЦИ",
    missTxt: (m, above, t) => `${m} m ${above ? "над" : "под"} целта од ${t} m`, without: "Без кочници:",
    tookOff: "кочниците одзедоа",
    failTxt: (mat, t, v, q) => `⚠ Клапните од ${mat} се откинаа на T+${t} s (${v} m/s, ${q} kPa притисок на воздухот). Ракетата ги изгуби кочниците, стана нестабилна и полета повисоко од планираното.`,
    material: "Материјал:", flapsCam: "клапни + диск", autoCard: "🤖 Компјутерот за лет сам ги управуваше кочниците.",
    proj: "Режим за проектор (цел екран)" },
};
let tr = TXT.en;

if (!window.__abProjector) {      // leaving full screen (Esc) also leaves projector mode
  window.__abProjector = true;
  document.addEventListener("fullscreenchange", () => { if (!document.fullscreenElement) document.body.classList.remove("ab-projector"); });
}

function sample(f, key, ts) {
  const dt = f.t[1] - f.t[0], n = f.t.length;
  const x = Math.max(0, ts / dt), i = Math.min(Math.floor(x), n - 1), j = Math.min(i + 1, n - 1);
  const a = Math.min(x - i, 1);
  return f[key][i] + (f[key][j] - f[key][i]) * a;
}

// Rocket drawn nose-up with its base at (0, 0): white body, long ogive nose, swept fins (team CAD model).
// o: { flame, name, plates: px stick-out, plateCol, edge: true for thin outline at small sizes }
function rocketShape(ctx, L, o = {}) {
  const d = L / 15 * (o.fat || 1), r = d / 2, nose = L * 0.25, finR = L * 0.15, span = d * 1.5, bodyTop = -(L - nose);
  if (o.flame) {
    const fl = ctx.createLinearGradient(0, 0, 0, L * 0.4);
    fl.addColorStop(0, "#fff7c2"); fl.addColorStop(0.35, "#ff9a3c"); fl.addColorStop(1, "rgba(255,60,60,0)");
    ctx.fillStyle = fl; ctx.beginPath(); ctx.moveTo(-r * 0.5, 0);
    ctx.quadraticCurveTo(0, L * (0.3 + Math.random() * 0.12), r * 0.5, 0); ctx.fill();
  }
  ctx.fillStyle = "#5b6270"; ctx.fillRect(-r * 0.45, -1, r * 0.9, Math.max(2, d * 0.18));   // nozzle
  // back fin, seen edge-on behind the body
  ctx.fillStyle = "#aeb5c2"; ctx.fillRect(-Math.max(1, d * 0.06), -finR, Math.max(2, d * 0.12), finR + d * 0.1);
  // side fins: swept trapezoids
  for (const s of [-1, 1]) {
    const fg = ctx.createLinearGradient(s * r, 0, s * (r + span), 0);
    fg.addColorStop(0, "#e4e8ef"); fg.addColorStop(1, "#b9c0cc");
    ctx.fillStyle = fg; ctx.beginPath();
    ctx.moveTo(s * r, -finR); ctx.lineTo(s * (r + span), -finR * 0.32); ctx.lineTo(s * (r + span), d * 0.18);
    ctx.lineTo(s * r, 0); ctx.closePath(); ctx.fill();
    if (o.edge) { ctx.strokeStyle = "rgba(40,50,70,0.5)"; ctx.lineWidth = 0.6; ctx.stroke(); }
  }
  if (o.logo && o.logo.complete && o.logo.naturalWidth) {      // sponsor logo, biggest upright box inside each fin
    const ar = o.logo.naturalWidth / o.logo.naturalHeight, m = 0.06;
    const top = (u) => -finR * (1 - 0.68 * u), bot = (u) => u * d * 0.18;   // fin edges at fraction u of span
    let best = null;
    for (let u0 = m; u0 < 0.6; u0 += 0.02)
      for (let w = span * (1 - m - u0); w > 2; w -= span * 0.02) {
        const u1 = u0 + w / span, h = w / ar, room = bot(u0) - top(u1) - finR * 2 * m;
        if (h <= room) { if (!best || w > best.w) best = { u0, w, h, y: (bot(u0) + top(u1) - h) / 2 }; break; }
      }
    if (best) {
      ctx.save(); ctx.imageSmoothingQuality = "high";
      for (const s of [-1, 1]) {
        const x0 = r + best.u0 * span;
        ctx.drawImage(o.logo, s > 0 ? x0 : -x0 - best.w, best.y, best.w, best.h);
      }
      ctx.restore();
    }
  }
  // body tube, cylinder shading
  const bg = ctx.createLinearGradient(-r, 0, r, 0);
  bg.addColorStop(0, "#8d96a6"); bg.addColorStop(0.32, "#ffffff"); bg.addColorStop(0.7, "#dce1e9"); bg.addColorStop(1, "#7f889a");
  ctx.fillStyle = bg; ctx.fillRect(-r, bodyTop, d, -bodyTop);
  // ogive nose
  ctx.beginPath(); ctx.moveTo(-r, bodyTop);
  ctx.bezierCurveTo(-r, bodyTop - nose * 0.45, -r * 0.35, bodyTop - nose * 0.85, 0, -L);
  ctx.bezierCurveTo(r * 0.35, bodyTop - nose * 0.85, r, bodyTop - nose * 0.45, r, bodyTop); ctx.fill();
  ctx.strokeStyle = "rgba(60,70,90,0.45)"; ctx.lineWidth = Math.max(0.5, d * 0.04);       // nose seam
  ctx.beginPath(); ctx.moveTo(-r, bodyTop); ctx.lineTo(r, bodyTop); ctx.stroke();
  if (o.edge) {
    ctx.strokeStyle = "rgba(40,50,70,0.5)"; ctx.lineWidth = 0.6;
    ctx.strokeRect(-r, bodyTop, d, -bodyTop);
  }
  if (o.plates !== undefined) {           // airbrake bay with sliding plates (stacked like CDs)
    const py = -L * 0.5;
    ctx.fillStyle = "rgba(40,48,66,0.55)"; ctx.fillRect(-r, py, d, Math.max(2, d * 0.14));   // flap slot
    if (o.plates > 0.5) {                 // flaps lie flat and slide straight out, all at one height
      const th = Math.max(3, d * 0.16);
      ctx.fillStyle = o.plateCol;
      ctx.fillRect(-r - o.plates, py - th * 0.3, o.plates + 2, th);
      ctx.fillRect(r - 2, py - th * 0.3, o.plates + 2, th);
      ctx.globalAlpha *= 0.55; ctx.fillRect(-r * 0.6, py - th * 0.3, r * 1.2, th); ctx.globalAlpha /= 0.55;   // front flap
    }
  }
  const bodyText = o.slogan || o.name;
  if (bodyText) {
    const top = bodyTop + d * 0.5, bot = -d * 0.35, len = bot - top;   // whole body tube, nose seam to tail
    const lines = [bodyText.toUpperCase()];
    ctx.save(); ctx.translate(0, (top + bot) / 2); ctx.rotate(-Math.PI / 2);
    let fs = Math.round(d * 0.66);
    const setFont = () => (ctx.font = `900 ${fs}px Inter, system-ui, sans-serif`);
    setFont();
    const tw = Math.max(...lines.map((l) => ctx.measureText(l).width));
    if (tw > len * 0.96) { fs = Math.floor(fs * len * 0.96 / tw); setFont(); }
    ctx.textAlign = "center"; ctx.textBaseline = "middle"; ctx.lineJoin = "round";
    lines.forEach((l, k) => {
      const y = (k - (lines.length - 1) / 2) * fs * 1.05;
      if (o.slogan) { ctx.strokeStyle = "#000"; ctx.lineWidth = Math.max(1, fs * 0.14); ctx.strokeText(l, 0, y); ctx.fillStyle = "#e3001b"; }
      else ctx.fillStyle = "#1b2440";
      ctx.fillText(l, 0, y);
    });
    ctx.restore();
  }
}

function render({ model, el }) {
  const base = model.get("base"), brk = model.get("brk"), meta = model.get("meta");
  const speed = model.get("speed"), C = meta.countdown, BURN = meta.burn;
  tr = TXT[meta.lang] || TXT.en; LOC = meta.lang === "mk" ? "mk" : "en";
  const root = document.createElement("div");
  root.className = "ab-root";
  root.innerHTML = `
    <div class="ab-top">
      <div class="ab-left">${meta.brand_logo ? `<img class="ab-logo" src="${meta.brand_logo}">` : ""}
        <div><div class="ab-phase">COUNTDOWN</div>${meta.slogan ? `<div class="ab-slogan"></div>` : ""}</div></div>
      <div class="ab-right"><span class="ab-badge ${meta.hw ? "live" : ""}">${meta.hw ? tr.hwlive : tr.simonly}</span>
      <span class="ab-speed">${speed === 1 ? tr.realtime : tr.slowmo + speed + "×"}</span><span class="ab-clock">T-3.0</span>
      <button class="ab-proj" title="${tr.proj}">⛶</button></div>
    </div>
    <div class="ab-main">
      <div class="ab-chartbox"><canvas class="ab-chart"></canvas><div class="ab-overlay"></div></div>
      <div class="ab-side"><canvas class="ab-rocket"></canvas></div>
    </div>
        <div class="ab-stats">
          <div class="ab-stat wide"><label>${tr.alt}</label><b data-k="alt">0 m</b><small data-k="km">0.00 km</small></div>
          <div class="ab-stat"><label>${tr.vel}</label><b data-k="v">0</b><small data-k="kmh">0 km/h</small></div>
          <div class="ab-stat"><label>${tr.mach}</label><b data-k="mach">0.00</b><small>${tr.sos}</small></div>
          <div class="ab-stat"><label>${tr.gf}</label><b data-k="g">1.0 g</b><small>${tr.onRocket}</small></div>
          <div class="ab-stat"><label>${tr.brakes}</label><b data-k="brake">0 %</b><small data-k="deg">${tr.closed}</small></div>
          <div class="ab-stat wide"><label>${tr.pred}</label><b data-k="pred">—</b><small data-k="miss"></small></div>
        </div>`;
  el.appendChild(root);
  const q = (s) => root.querySelector(s);
  if (meta.slogan) q(".ab-slogan").textContent = meta.slogan;
  const logo = meta.brand_logo ? Object.assign(new Image(), { src: meta.brand_logo }) : null;
  const chart = q(".ab-chart"), rocket = q(".ab-rocket"), overlay = q(".ab-overlay");
  const kick = () => {               // the draw loop stops after the flight: run it again to fit a new size
    root.classList.toggle("proj", document.body.classList.contains("ab-projector"));
    cancelAnimationFrame(raf); raf = requestAnimationFrame(frame);
  };
  const onResize = () => setTimeout(kick, 50);
  window.addEventListener("resize", onResize);
  q(".ab-proj").onclick = () => {        // projector: page full screen, extras hidden, flight view fills the screen
    const on = !document.body.classList.contains("ab-projector");
    document.body.classList.toggle("ab-projector", on);
    if (on) { document.documentElement.requestFullscreen?.().catch(() => {}); setTimeout(() => root.scrollIntoView({ block: "start" }), 300); }
    else if (document.fullscreenElement) document.exitFullscreen();
    kick();
  };
  const stat = {};
  root.querySelectorAll("[data-k]").forEach((e) => (stat[e.dataset.k] = e));

  const tMax = Math.max(base.apogee_t, brk.apogee_t) + 2;
  const zMax = Math.ceil((Math.max(base.apogee, meta.target) * 1.12) / 500) * 500;
  const F = brk.fail;                                    // null, or {t, alt, speed, q_kpa, stress, strength}
  const failed = (ts) => F && ts >= F.t;
  const wobble = (ts) => failed(ts) ? 0.45 * Math.min((ts - F.t) / 0.4, 1) * Math.sin(2 * Math.PI * 1.3 * (ts - F.t)) : 0;
  const debris = Array.from({ length: 4 }, (_, k) => [k % 2 ? 1 : -1, 0.6 + Math.random() * 0.8, Math.random() * 6]);
  const stars = Array.from({ length: 90 }, () => [Math.random(), Math.random() * 0.65, Math.random()]);

  function fit(c) {
    const r = window.devicePixelRatio || 1, w = c.clientWidth, h = c.clientHeight;
    if (c.width !== Math.round(w * r) || c.height !== Math.round(h * r)) { c.width = Math.round(w * r); c.height = Math.round(h * r); }
    const ctx = c.getContext("2d");
    ctx.setTransform(r, 0, 0, r, 0, 0);
    return [ctx, w, h];
  }

  function drawChart(ts) {
    const [ctx, W, H] = fit(chart);
    const L = 64, R = 24, T = 24, B = 40, pw = W - L - R, ph = H - T - B;
    const X = (t) => L + (t / tMax) * pw, Y = (z) => T + ph - (z / zMax) * ph;
    const sky = ctx.createLinearGradient(0, 0, 0, H);
    sky.addColorStop(0, "#02040c"); sky.addColorStop(0.7, "#0d1a38"); sky.addColorStop(1, "#1d3561");
    ctx.fillStyle = sky; ctx.fillRect(0, 0, W, H);
    for (const [sx, sy, sa] of stars) {
      ctx.fillStyle = `rgba(255,255,255,${0.15 + 0.5 * sa})`;
      ctx.fillRect(L + sx * pw, T + sy * ph, 1.4, 1.4);
    }
    ctx.font = "12px Inter, system-ui, sans-serif"; ctx.lineWidth = 1;
    for (let z = 0; z <= zMax; z += 500) {
      ctx.strokeStyle = "rgba(140,170,220,0.10)"; ctx.beginPath(); ctx.moveTo(L, Y(z)); ctx.lineTo(W - R, Y(z)); ctx.stroke();
      ctx.fillStyle = "rgba(180,200,235,0.6)"; ctx.textAlign = "right"; ctx.fillText(`${fmt(z)} m`, L - 8, Y(z) + 4);
    }
    ctx.textAlign = "center";
    for (let t = 0; t <= tMax; t += 5) ctx.fillText(`${t} s`, X(t), H - B + 20);
    ctx.fillStyle = "#14301f"; ctx.fillRect(L, Y(0), pw, 3);

    // target line
    ctx.setLineDash([10, 8]); ctx.strokeStyle = "#38e1c5"; ctx.lineWidth = 1.5;
    ctx.beginPath(); ctx.moveTo(L, Y(meta.target)); ctx.lineTo(W - R, Y(meta.target)); ctx.stroke(); ctx.setLineDash([]);
    ctx.fillStyle = "#38e1c5"; ctx.textAlign = "left"; ctx.font = "600 12px Inter, system-ui, sans-serif";
    ctx.fillText(`${tr.target} ${fmt(meta.target)} m`, L + 8, Y(meta.target) - 8);

    const path = (f, until) => {
      const n = Math.min(Math.floor(Math.max(until, 0) / (f.t[1] - f.t[0])), f.t.length - 1);
      ctx.beginPath(); ctx.moveTo(X(0), Y(0));
      for (let i = 0; i <= n; i++) ctx.lineTo(X(f.t[i]), Y(f.z[i]));
      if (until < f.apogee_t) ctx.lineTo(X(until), Y(sample(f, "z", until)));
      ctx.stroke();
    };
    if (ts > 0) {
      ctx.setLineDash([7, 7]); ctx.lineWidth = 2.5; ctx.strokeStyle = "rgba(200,212,235,0.55)";
      path(base, Math.min(ts, base.apogee_t)); ctx.setLineDash([]);
      ctx.shadowColor = "#ff8a3d"; ctx.shadowBlur = 14; ctx.lineWidth = 3.5;
      const grad = ctx.createLinearGradient(0, Y(0), 0, Y(zMax)); grad.addColorStop(0, "#ffb347"); grad.addColorStop(1, "#ff4d6d");
      ctx.strokeStyle = grad; path(brk, Math.min(ts, brk.apogee_t)); ctx.shadowBlur = 0;
    }
    // stage markers on the flight line: liftoff, engine off
    for (const [st, name] of [[0.05, tr.liftoff], [BURN, tr.engineoff]]) {
      if (ts < st) continue;
      const sx = X(st), sy = Y(sample(brk, "z", st));
      ctx.fillStyle = "#fff3b0"; ctx.beginPath(); ctx.arc(sx, sy, 4, 0, 7); ctx.fill();
      ctx.font = "700 11px Inter, system-ui, sans-serif"; ctx.textAlign = "left";
      ctx.fillText(`${name} · T+${fmt(st, 1)} s · ${fmt(sample(brk, "z", st))} m`, sx + 8, sy - 6);
    }
    if (failed(ts)) {
      const fx = X(F.t), fy = Y(F.alt);
      ctx.strokeStyle = "#ff3b5c"; ctx.lineWidth = 3;
      ctx.beginPath(); ctx.moveTo(fx - 7, fy - 7); ctx.lineTo(fx + 7, fy + 7); ctx.moveTo(fx + 7, fy - 7); ctx.lineTo(fx - 7, fy + 7); ctx.stroke();
      tag(ctx, fx + 12, fy + 62, `${tr.torn} · ${fmt(F.stress, 1)} MPa > ${fmt(F.strength)} MPa ${tr.limit}`, "#ff3b5c");
    }
    if (brk.deploy_t !== null && ts >= brk.deploy_t) {
      const dx = X(brk.deploy_t), dy = Y(sample(brk, "z", brk.deploy_t));
      ctx.setLineDash([3, 5]); ctx.strokeStyle = "rgba(255,138,61,0.6)"; ctx.lineWidth = 1;
      ctx.beginPath(); ctx.moveTo(dx, Y(0)); ctx.lineTo(dx, dy); ctx.stroke(); ctx.setLineDash([]);
      tag(ctx, dx + 10, dy + 32, (meta.auto ? tr.autoAt(fmt(brk.deploy_t, 1)) : tr.brakesAt(Math.round(meta.amount * 100), fmt(meta.deploy_alt))), "#ff8a3d");
    }
    for (const [f, col, name] of [[base, "rgba(220,228,245,0.9)", tr.noBrakes], [brk, "#ffb347", tr.withBrakes]]) {
      if (ts >= f.apogee_t) {
        ctx.fillStyle = col; ctx.beginPath(); ctx.arc(X(f.apogee_t), Y(f.apogee), 5, 0, 7); ctx.fill();
        const close = f === brk && Math.abs(Y(brk.apogee) - Y(base.apogee)) < 24;   // labels would overlap
        tag(ctx, X(f.apogee_t) - 8, Y(f.apogee) + (close ? 26 : -14), `${name}  ${fmt(f.apogee)} m`, col, "right");
      }
    }
    // rocket glyphs: faded ghost on the no-brake line, bright one on the braked line
    glyph(ctx, base, ts, X, Y, 0.35);
    glyph(ctx, brk, ts, X, Y, 1);
  }

  function glyph(ctx, f, ts, X, Y, alpha) {
    const tt = Math.min(Math.max(ts, 0), f.apogee_t), t2 = Math.max(tt - 0.3, 0);
    const px = X(tt), py = Y(sample(f, "z", tt));
    const ang = tt > 0.05 ? Math.atan2(py - Y(sample(f, "z", t2)), px - X(t2) + 1e-6) : -Math.PI / 2;
    ctx.save(); ctx.globalAlpha = alpha; ctx.translate(px, py);
    ctx.rotate((tt > 0.05 ? ang * 0.6 : ang) + Math.PI / 2 + (f === brk ? wobble(ts) : 0));   // flattened heading; wobbles once unstable
    rocketShape(ctx, 38, { flame: ts > 0 && ts < BURN, edge: true });
    ctx.restore();
  }

  function tag(ctx, x, y, text, col, align = "left") {
    ctx.font = "700 12px Inter, system-ui, sans-serif"; ctx.textAlign = align;
    const w = ctx.measureText(text).width + 14, x0 = align === "right" ? x - w + 7 : x - 7;
    ctx.fillStyle = "rgba(5,9,20,0.75)"; ctx.fillRect(x0, y - 15, w, 22);
    ctx.fillStyle = col; ctx.fillText(text, x, y);
  }

  const smoke = Array.from({ length: 18 }, () => [Math.random() * 2 - 1, Math.random(), 0.6 + Math.random() * 0.8]);
  let padGone = null;

  function drawPad(ctx, W, H, ts) {
    const cx = W * 0.5, by = H * 0.86, rx = W * 0.4, ry = rx * 0.3, tilt = 6 * Math.PI / 180;
    // base plate: dark disc with thickness, team name engraved
    ctx.fillStyle = "#12151c"; ctx.beginPath(); ctx.ellipse(cx, by + 10, rx, ry, 0, 0, 7); ctx.fill();
    ctx.fillRect(cx - rx, by, 2 * rx, 10);
    const pg = ctx.createRadialGradient(cx - rx * 0.3, by - ry * 0.4, 5, cx, by, rx);
    pg.addColorStop(0, "#3a404d"); pg.addColorStop(1, "#22262f");
    ctx.fillStyle = pg; ctx.beginPath(); ctx.ellipse(cx, by, rx, ry, 0, 0, 7); ctx.fill();
    ctx.strokeStyle = "rgba(255,255,255,0.12)"; ctx.lineWidth = 1; ctx.stroke();
    ctx.save(); ctx.translate(cx - rx * 0.25, by + ry * 0.55); ctx.scale(1, 0.42); ctx.rotate(-0.18);
    ctx.font = `900 ${Math.round(rx * 0.22)}px Inter, system-ui, sans-serif`; ctx.textAlign = "center";
    ctx.fillStyle = "rgba(255,255,255,0.10)"; ctx.fillText(meta.team.toUpperCase(), 1, 1.5);
    ctx.fillStyle = "#0d0f14"; ctx.fillText(meta.team.toUpperCase(), 0, 0); ctx.restore();
    // rail foot plate
    const fx = cx + rx * 0.12, fy = by - ry * 0.05;
    ctx.fillStyle = "#9aa1ad"; ctx.beginPath();
    ctx.moveTo(fx - 16, fy); ctx.lineTo(fx, fy - 6); ctx.lineTo(fx + 16, fy); ctx.lineTo(fx, fy + 6); ctx.closePath(); ctx.fill();
    // smoke after ignition
    if (ts > 0) for (const [sx, sy, sr] of smoke) {
      const g = Math.min(ts * 2.5, 1) * sr;
      ctx.fillStyle = `rgba(210,214,222,${0.2 * (1 - Math.min(ts / 3, 0.9))})`;
      ctx.beginPath(); ctx.arc(fx - 30 + sx * rx * 0.9 * g, fy - 6 - sy * 26 * g, 10 + 22 * g, 0, 7); ctx.fill();
    }
    // rail + brace, tilted 6 deg, rocket rides along it
    const railH = H * 0.66, L = H * 0.78, rise = Math.max(0, sample(brk, "z", Math.max(ts, 0))) * (H / 45);
    ctx.save(); ctx.translate(fx, fy); ctx.rotate(tilt);
    const rg = ctx.createLinearGradient(-4, 0, 4, 0); rg.addColorStop(0, "#c9ced8"); rg.addColorStop(1, "#7d8594");
    ctx.fillStyle = rg; ctx.fillRect(-4, -railH, 8, railH);
    ctx.fillStyle = "#a3aab6"; ctx.save(); ctx.rotate(0.05); ctx.fillRect(7, -railH * 0.78, 3, railH * 0.78); ctx.restore();
    const rocketX = -4 - L / 30 * 1.35 - 3, rocketY = -10 - rise;
    ctx.save(); ctx.translate(rocketX, rocketY);
    rocketShape(ctx, L, { flame: ts > 0 && ts < BURN, name: meta.team, plates: 0, plateCol: "#56627d", logo, slogan: meta.slogan, fat: 1.35 });
    ctx.restore();
    for (const gy of [-railH * 0.93, -railH * 0.22]) {        // rail guides hugging the rocket
      ctx.fillStyle = "#b8bec9"; ctx.fillRect(rocketX - 2, gy, 16, 9);
      ctx.fillStyle = "#8a92a0"; ctx.fillRect(rocketX + 8, gy - 4, 10, 4);
    }
    ctx.restore();
    return rocketY + L * 1.4 < -H;          // true once the rocket has left the top of the panel
  }

  function drawFlight(ctx, W, H, ts, b) {
    const cx = W * 0.3, L = H * 0.82, base = H * 0.88, ext = b * (L / 15) * 1.2;
    const col = b > 0.01 ? "#ff8a3d" : "#56627d";
    ctx.save(); ctx.translate(cx, base);
    if (failed(ts)) { ctx.translate(0, -L * 0.5); ctx.rotate(wobble(ts) * 0.35); ctx.translate(0, L * 0.5); }
    rocketShape(ctx, L, { flame: ts > 0 && ts < BURN, name: meta.team, plates: failed(ts) ? undefined : ext, plateCol: col, logo, slogan: meta.slogan, fat: 1.35 });
    if (failed(ts) && ts - F.t < 2.5) {                    // torn-off plates tumbling away
      const dt = ts - F.t;
      ctx.fillStyle = `rgba(255,59,92,${1 - dt / 2.5})`;
      for (const [sgn, sp, rot] of debris) {
        ctx.save(); ctx.translate(sgn * (L / 30 + 60 * sp * dt), -L * 0.5 + 140 * dt * dt * sp);
        ctx.rotate(rot + dt * 9 * sgn); ctx.fillRect(-9, -3, 18, 6); ctx.restore();
      }
    }
    ctx.restore();
    if (b > 0.01) {          // airflow streaks off the plate edges
      const py = base - L * 0.5, r = L / 30 * 1.35;
      ctx.strokeStyle = "rgba(255,180,120,0.4)"; ctx.lineWidth = 1.5;
      for (let k = 0; k < 3; k++) for (const s of [-1, 1]) {
        const y0 = py + 10 + k * 9 + ((ts * 60) % 9), x = cx + s * (r + ext + 4);
        ctx.beginPath(); ctx.moveTo(x, y0); ctx.lineTo(x + s * 8, y0 + 16); ctx.stroke();
      }
    }
    // top view (from the CAD): tube ring, cam plate with 3 spiral slots, pins driving 3 curved flaps out
    const tx = W * 0.72, ty = H * 0.24, R = Math.min(W * 0.15, H * 0.1), pe = failed(ts) ? 0 : b * R * 0.4;
    const cam = b * meta.servo_deg * Math.PI / 180, n = meta.plates, arc = Math.PI / 2;
    ctx.fillStyle = "#3b414d"; ctx.beginPath(); ctx.arc(tx, ty, R * 0.9, 0, 7); ctx.fill();        // cam plate
    ctx.strokeStyle = "#1a1e26"; ctx.lineWidth = Math.max(3, R * 0.09); ctx.lineCap = "round";
    for (let k = 0; k < n; k++) {                          // spiral slots turn with the cam
      ctx.beginPath();
      for (let u = 0; u <= 1.001; u += 0.05) {
        const a = k * 2 * Math.PI / n + cam + u * 1.9, rr = R * (0.28 + 0.42 * u);
        ctx.lineTo(tx + rr * Math.cos(a), ty + rr * Math.sin(a));
      }
      ctx.stroke();
    }
    ctx.lineCap = "butt";
    for (let k = 0; k < (failed(ts) ? 0 : n); k++) {     // curved flaps (ring sectors) + their pins
      const mid = k * 2 * Math.PI / n - Math.PI / 2;
      ctx.fillStyle = col; ctx.beginPath();
      ctx.arc(tx, ty, R + pe, mid - arc / 2, mid + arc / 2);
      ctx.arc(tx, ty, R * 0.72 + pe, mid + arc / 2, mid - arc / 2, true); ctx.closePath(); ctx.fill();
      const pr = R * 0.7 * (0.55 + 0.45 * b);
      ctx.fillStyle = "#e9eef8"; ctx.beginPath(); ctx.arc(tx + pr * Math.cos(mid), ty + pr * Math.sin(mid), Math.max(2, R * 0.06), 0, 7); ctx.fill();
    }
    ctx.strokeStyle = "#c9d3e8"; ctx.lineWidth = Math.max(2, R * 0.07);                   // tube wall
    ctx.beginPath(); ctx.arc(tx, ty, R, 0, 7); ctx.stroke();
    ctx.fillStyle = "#1a1e26"; ctx.beginPath(); ctx.arc(tx, ty, R * 0.14, 0, 7); ctx.fill();      // servo hub
    ctx.fillStyle = "#38e1c5"; ctx.beginPath(); ctx.arc(tx, ty, 3, 0, 7); ctx.fill();
    ctx.fillStyle = "rgba(200,212,235,0.85)"; ctx.font = "700 10.5px Inter, system-ui, sans-serif"; ctx.textAlign = "center";
    ctx.fillText(tr.topView, tx, ty - R - pe - 12);
    ctx.fillStyle = "#38e1c5"; ctx.fillText(`${tr.cam} ${fmt(b * meta.servo_deg)}°`, tx, ty + R + pe + 18);
    ctx.fillStyle = failed(ts) ? "#ff3b5c" : col;
    ctx.fillText(failed(ts) ? tr.flapsLost : `${tr.flapsOut} ${fmt(b * meta.max_ext_mm)} mm`, tx, ty + R + pe + 32);
    ctx.fillStyle = "rgba(200,212,235,0.7)"; ctx.fillText(meta.material, tx, ty + R + pe + 46);
    ctx.fillStyle = "rgba(200,212,235,0.8)"; ctx.font = "600 11px Inter, system-ui, sans-serif";
    ctx.fillText(`${meta.plates} ${tr.flaps}`, W / 2, H - 4);
  }

  function drawRocket(ts, b, now) {
    const [ctx, W, H] = fit(rocket);
    ctx.clearRect(0, 0, W, H);
    if (padGone === null) {
      ctx.save(); ctx.globalAlpha = 1;
      if (drawPad(ctx, W, H, ts)) padGone = now;
      ctx.restore();
      ctx.fillStyle = "rgba(200,212,235,0.8)"; ctx.font = "600 11px Inter, system-ui, sans-serif"; ctx.textAlign = "center";
      ctx.fillText(ts < 0 ? tr.onRail : tr.liftoff, W / 2, H - 4);
      return;
    }
    ctx.save(); ctx.globalAlpha = Math.min((now - padGone) / 500, 1);     // fade in the flight view
    drawFlight(ctx, W, H, ts, b);
    ctx.restore();
  }

  function phaseText(ts, b) {
    if (meta.idle) return [tr.ready, "#38e1c5"];
    if (ts < 0) return [tr.countdown, "#8fa3c8"];
    if (ts < 0.1) return [tr.ignition, "#ffb347"];
    if (ts < BURN) return [tr.boost, "#ff8a3d"];
    if (ts >= brk.apogee_t) return [F ? tr.apLost : tr.apDrogue, "#38e1c5"];
    if (failed(ts)) return [tr.unstable, Math.floor(ts * 4) % 2 ? "#ff3b5c" : "#ffd166"];
    if (b > 0.01) return [meta.auto ? tr.autoFly : tr.deployed, "#ff4d6d"];
    return [tr.coast, "#9fb6ff"];
  }

  let raf, endShown = false;
  const t0 = performance.now();
  function frame(now) {
    const ts = meta.idle ? -C * speed : ((now - t0) / 1000 - C) * speed, te = Math.min(Math.max(ts, 0), brk.apogee_t);
    const b = ts >= brk.apogee_t ? 0 : sample(brk, "brake", te);
    root.classList.toggle("proj", document.body.classList.contains("ab-projector"));
    drawChart(ts); drawRocket(ts, b, now);
    const [ph, pc] = phaseText(ts, b);
    const pe = q(".ab-phase"); pe.textContent = ph; pe.style.color = pc;
    q(".ab-clock").textContent = meta.idle ? "T-00.0" : ts < 0 ? `T-${fmt(-ts / speed, 1)}` : `T+${fmt(te, 1)} s`;
    const alt = sample(brk, "z", te), v = ts >= brk.apogee_t ? 0 : sample(brk, "v", te);
    stat.alt.textContent = `${fmt(alt)} m`; stat.km.textContent = `${fmt(alt / 1000, 2)} km`;
    stat.v.textContent = `${fmt(v)} m/s`; stat.kmh.textContent = `${fmt(v * 3.6)} km/h`;
    stat.mach.textContent = fmt(ts > 0 ? sample(brk, "mach", te) : 0, 2);
    stat.g.textContent = `${fmt(ts > 0 && ts < brk.apogee_t ? sample(brk, "g", te) : 1, 1)} g`;
    stat.brake.textContent = failed(ts) ? tr.failed : `${fmt(b * 100)} %`;
    stat.deg.textContent = failed(ts) ? `${tr.gone} ${fmt(F.speed)} m/s`
      : b > 0.01 ? `${tr.stress} ${fmt(sample(brk, "stress", te), 1)} / ${fmt(meta.strength)} MPa`
      : ts > 0 && ts < BURN ? tr.locked : tr.closed;
    stat.brake.style.color = failed(ts) ? "#ff3b5c" : "";
    const pred = ts > 0 ? sample(brk, "pred", te) : null;
    stat.pred.textContent = pred === null ? "—" : `${fmt(pred)} m`;
    if (pred !== null) {
      const d = pred - meta.target;
      stat.miss.textContent = `${d >= 0 ? "+" : "−"}${fmt(Math.abs(d))} m ${tr.vsTarget}`;
      stat.miss.style.color = Math.abs(d) < 30 ? "#38e1c5" : Math.abs(d) < 120 ? "#ffd166" : "#ff6b81";
    }
    if (meta.idle) overlay.innerHTML = `<div class="ab-ready">${tr.setUp}</div>`;
    else if (!endShown) overlay.innerHTML = ts < 0 ? `<div class="ab-count">${Math.ceil(-ts / speed)}</div>`
      : ts < 1.0 * speed ? `<div class="ab-count lift">${tr.lift}</div>` : "";
    if (ts > Math.max(base.apogee_t, brk.apogee_t) + 0.5 * speed && !endShown) {
      endShown = true;
      overlay.classList.add("end");
      const d = brk.apogee - meta.target, good = Math.abs(d) < 30, ok = Math.abs(d) < 120;
      overlay.innerHTML = `<div class="ab-card">
        <label>${tr.apWith}</label><div class="big">${fmt(brk.apogee)} m</div>
        <div class="miss ${good ? "good" : ok ? "ok" : "bad"}">${good ? "🎯 " : ""}${tr.missTxt(fmt(Math.abs(d)), d >= 0, fmt(meta.target))}</div>
        <div class="cmp">${tr.without} <b>${fmt(base.apogee)} m</b> (${base.apogee >= meta.target ? "+" : "−"}${fmt(Math.abs(base.apogee - meta.target))} m)
        · ${tr.tookOff} <b>${fmt(base.apogee - brk.apogee)} m</b></div>
        ${F ? `<div class="fail">${tr.failTxt(meta.material, fmt(F.t, 1), fmt(F.speed), fmt(F.q_kpa, 1))}</div>` : ""}
        ${meta.auto ? `<div class="cmp auto">${tr.autoCard}</div>` : ""}
        <div class="cmp">${tr.material} <b>${meta.material}</b> · ${tr.flapsCam} ${fmt(brk.module_mass * 1000)} g</div></div>`;
    }
    if (!endShown || ts < tMax) raf = requestAnimationFrame(frame);
  }
  raf = requestAnimationFrame(frame);
  if (!meta.idle) setTimeout(() => root.scrollIntoView({ behavior: "smooth", block: "start" }), 100);
  return () => { cancelAnimationFrame(raf); window.removeEventListener("resize", onResize); };
}

export default { render };
