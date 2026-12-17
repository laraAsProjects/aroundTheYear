// Around the Year(s): the year as a circle (design D2).
// Year view: 12 months, a small dot per day on the outer edge (photo days bigger).
// Tap a month: it opens straight to all its days, as a wide segment around the small year ring.
// Tap a tinted day: its photo grows out of the day into a gold frame (several photos: swipe).
// Geometry and colours come from design/gen-drafts.py and design/gen-photoview.py.
(function () {
  "use strict";
  const NS = "http://www.w3.org/2000/svg";
  const MN = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"];
  const MA = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
  const C = 300, RAD = Math.PI / 180;
  const LINE = "#b8975a", FINE = "#d4c092", INK = "#7a5d2a", NUM = "#9c772f";
  // one colour rule on every level: white = no photo, light cream = has a photo, deeper cream + gold outline = open
  const EMPTY = "#fffefb", HAS = "#faedcf", SEL = "#f5e2b3", SELLINE = "#a5803d";
  const SERIF = "'Cormorant Garamond', serif", SCRIPT = "'Italianno', cursive";
  const LV = {
    year: { yr: [150, 248], hs: 1.25, yfs: 40 },
    month: { yr: [78, 142], hs: 0.62, yfs: 25, ds: [172, 292], dcell: 8, dfs: 26, dlr: 266, dsr: 238 },
  };
  const OWNER = document.body.dataset.owner || "";
  const TELL = OWNER ? "Please tell " + OWNER : "Please tell the person who runs this page";

  const svg = document.getElementById("circle");
  const crumbEl = document.getElementById("crumb");
  const backBtn = document.getElementById("back");
  const noteEl = document.getElementById("note");
  const tabsEl = document.getElementById("tabs");
  // where the view icons sit: a quiet row at the bottom (chosen 17.12.), or under the title with data-tabs="top"
  if (document.body.dataset.tabs !== "top") {
    tabsEl.classList.add("bottom");
    document.querySelector(".app").classList.add("tabs-bottom");
    document.querySelector(".app").appendChild(tabsEl);
  }
  const reduced = () => window.matchMedia && matchMedia("(prefers-reduced-motion: reduce)").matches;

  // ---------- problems: friendly text for the user, details logged on the server under the same code ----------
  const newRef = () => Array.from(crypto.getRandomValues(new Uint8Array(3)), (b) => b.toString(16).padStart(2, "0")).join("").toUpperCase();
  function report(what, detail) {
    const ref = newRef();
    try {
      fetch("/api/report", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ ref, what, detail: String(detail || "") }) }).catch(() => {});
    } catch {}
    return ref;
  }
  function note(text, retry) {
    noteEl.textContent = text || "";
    noteEl.hidden = !text;
    if (retry) {
      const b = document.createElement("button");
      b.className = "btn"; b.type = "button"; b.textContent = "Try again";
      b.addEventListener("click", () => load(true));
      noteEl.append(document.createElement("br"), b);
    }
  }

  // ---------- the photos ----------
  let photos = new Map(); // "m-d" (m 0-based) -> [{file, year}]
  let hasLeap = false, loaded = false;
  let ML = [31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31];
  let YD = 365, MS = [];
  function setPhotos(list) {
    photos = new Map();
    for (const p of list) {
      const k = p.month - 1 + "-" + p.day;
      if (!photos.has(k)) photos.set(k, []);
      photos.get(k).push({ file: p.file, year: p.year });
    }
    // 29 February gets its own slot only when there is a photo for it (otherwise 365 days)
    hasLeap = photos.has("1-29");
    ML = [31, hasLeap ? 29 : 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31];
    YD = ML.reduce((a, b) => a + b, 0);
    MS = []; ML.reduce((a, b, i) => ((MS[i] = a), a + b), 0);
  }
  setPhotos([]);
  const pics = (m, d) => photos.get(m + "-" + d) || null;
  const monthHas = (m) => { for (let d = 1; d <= ML[m]; d++) if (photos.has(m + "-" + d)) return true; return false; };

  async function load(showErrors) {
    let r;
    try {
      r = await fetch("/api/photos", { cache: "no-store" });
    } catch {
      if (showErrors || !loaded) note("No connection right now. Please check the internet and try again.", true);
      return;
    }
    if (r.status === 401) return location.reload(); // logged out (e.g. new password): show the login page
    if (!r.ok) {
      let ref = "";
      try { ref = (await r.json()).ref || ""; } catch {}
      if (!ref) ref = report("photo list failed", "status " + r.status);
      note("The photos could not be loaded. " + TELL + " (code " + ref + ").", true);
      return;
    }
    const data = await r.json();
    views = Array.isArray(data.views) ? data.views : [];
    loaded = true;
    // which view: the one shown already, else the link (#Fenster), else the last one on this device, else the first
    if (!findView(view)) view = (findView(hashView()) || findView(storedView()) || views[0] || {}).name || null;
    applyView();
  }

  // ---------- views (one per spot the photo is taken from; tabs under the title) ----------
  let views = [], view = null, pendingView = null;
  const findView = (name) => (name ? views.find((v) => v.name === String(name).normalize("NFC")) : null);
  function hashView() {
    try { return decodeURIComponent(location.hash.slice(1)); } catch { return ""; }
  }
  function storedView() {
    try { return localStorage.getItem("aty-view"); } catch { return null; }
  }
  function applyView() {
    const v = findView(view);
    setPhotos(v ? v.photos : []);
    if (views.length > 1 && v) {
      try { localStorage.setItem("aty-view", v.name); } catch {}
      if (hashView().normalize("NFC") !== v.name) history.replaceState(history.state, "", "#" + encodeURIComponent(v.name));
    }
    renderTabs();
    if (photos.size) note("");
    else if (views.length > 1 && views.some((x) => x.photos.length)) note("No photos from " + v.name + " yet.");
    else note("No photos yet. They will appear here as soon as they are added.");
    render(false);
  }
  // Small pencil sketches for the views, in the house's style (generic drawings, not of the real house).
  // Each line is drawn twice, slightly apart, like pencil strokes. Unknown view: a frame + its name.
  const ICONS = {
    Treppe: ["M5 34 L5 28 L12 28 L12 22 L19 22 L19 16 L26 16 L26 10 L35 10", "M5 34 L35 34 L35 10"],
    Balkon: ["M9 4 L9 36", "M9 20 L34 20 L34 24 L9 24", "M3 36 L37 36"],
    Fenster: ["M8 5 L32 5 L32 33 L8 33 Z", "M20 5 L20 33 M8 18 L32 18"],
    Bett: ["M5 34 L5 12 M35 34 L35 20", "M5 26 L35 26 M5 31 L35 31", "M8 26 Q8 20 13 20 L17 20 Q19 20 19 23 L19 26",
      "M19 23 L32 23 Q35 23 35 26"],
  };
  const FRAME = ["M8 8 L32 8 L32 30 L8 30 Z", "M11 26 L17 18 L21 23 L25 19 L29 26"];
  function viewIcon(name) {
    const lines = ICONS[name] || FRAME;
    const wob = (d, k) => d.replace(/-?\d+(\.\d+)?/g, (n, _, i) => (Number(n) + (((i * 7 + k * 3) % 5) - 2) * 0.3).toFixed(2));
    const paths = lines.map((d) =>
      `<path d="${d}" stroke-width="1.5" opacity=".9"/><path d="${wob(d, 1)}" stroke-width="1" opacity=".5"/>`).join("");
    const svg = `<svg viewBox="0 0 40 40" width="30" height="30" aria-hidden="true" fill="none" stroke="#a5803d" stroke-linecap="round" stroke-linejoin="round">${paths}</svg>`;
    return ICONS[name] ? svg : svg + `<span class="vname">${name.replace(/[&<>"]/g, "")}</span>`;
  }
  function renderTabs() {
    tabsEl.textContent = "";
    tabsEl.hidden = views.length < 2;
    for (const v of views) {
      const b = document.createElement("button");
      b.type = "button";
      b.setAttribute("role", "tab");
      b.setAttribute("aria-selected", v.name === view ? "true" : "false");
      b.setAttribute("aria-label", v.name);
      b.title = v.name;
      b.innerHTML = viewIcon(v.name);
      b.addEventListener("click", () => switchView(v.name));
      tabsEl.appendChild(b);
    }
  }
  // a new view keeps the open month; an open photo closes first
  function switchView(name) {
    const v = findView(name);
    if (!v || v.name === view) return;
    if (photoOpen) { pendingView = v.name; return closePhoto(); }
    view = v.name;
    applyView();
  }
  window.addEventListener("hashchange", () => switchView(hashView()));

  // ---------- geometry ----------
  const P = (r, a) => [C + r * Math.sin(a * RAD), C - r * Math.cos(a * RAD)];
  const F = (n) => n.toFixed(1);
  function sec(r0, r1, a0, a1) {
    if (a1 - a0 > 359.8) a1 = a0 + 359.8;
    const L = a1 - a0 > 180 ? 1 : 0;
    const [x0, y0] = P(r1, a0), [x1, y1] = P(r1, a1), [x2, y2] = P(r0, a1), [x3, y3] = P(r0, a0);
    return `M${F(x0)} ${F(y0)}A${r1} ${r1} 0 ${L} 1 ${F(x1)} ${F(y1)}L${F(x2)} ${F(y2)}A${r0} ${r0} 0 ${L} 0 ${F(x3)} ${F(y3)}Z`;
  }
  const mA = (m) => [(MS[m] / YD) * 360, ((MS[m] + ML[m]) / YD) * 360];
  function el(name, attrs, parent) {
    const e = document.createElementNS(NS, name);
    for (const k in attrs) e.setAttribute(k, attrs[k]);
    if (parent) parent.appendChild(e);
    return e;
  }
  function text(parent, x, y, t, fs, font, fill) {
    const e = el("text", { x: F(x), y: F(y), "font-size": fs, "font-family": font, fill, "text-anchor": "middle", "dominant-baseline": "central" }, parent);
    e.textContent = t;
    return e;
  }

  // ---------- state + history (so the phone's back gesture works too) ----------
  let state = { lvl: "year", m: 0 };
  let photoOpen = null;
  history.replaceState({ lvl: "year" }, "");

  function goMonth(m) {
    const fan = state.lvl !== "month" || state.m !== m;
    if (state.lvl === "year") history.pushState({ lvl: "month", m }, "");
    else history.replaceState({ lvl: "month", m }, "");
    state = { lvl: "month", m };
    render(fan);
  }
  let wantYear = false;
  function goYear() {
    if (history.state && history.state.lvl === "month") { wantYear = true; return history.back(); }
    state = { lvl: "year", m: state.m };
    render(false);
  }
  window.addEventListener("popstate", (e) => {
    if (e.state === null) {
      // a typed or tapped link (#Fenster): switch the view, stay where we are
      wantYear = false;
      history.replaceState(state.lvl === "month" ? { lvl: "month", m: state.m } : { lvl: "year" }, "");
      if (photoOpen) closePhoto(true);
      return switchView(hashView());
    }
    // going back/forward: the view stays as it is (older entries may carry another #view);
    // fixed here, before the hashchange event looks at it
    if (view && views.length > 1 && hashView().normalize("NFC") !== view) history.replaceState(e.state, "", "#" + encodeURIComponent(view));
    // Back to the year: skip older month/photo entries (e.g. left by a #view link)
    if (wantYear && e.state.lvl !== "year") return history.back();
    wantYear = false;
    const s = e.state;
    if (photoOpen && s.lvl !== "photo") closePhoto(true);
    if (s.lvl === "photo") { history.replaceState({ lvl: "month", m: s.m }, ""); }
    const lvl = s.lvl === "year" ? "year" : "month";
    const fan = lvl === "month" && (state.lvl !== "month" || state.m !== s.m);
    state = { lvl, m: lvl === "month" ? s.m : state.m };
    if (pendingView) { view = pendingView; pendingView = null; applyView(); return; }
    render(fan);
  });
  backBtn.addEventListener("click", goYear);

  // ---------- year view: tapping a photo dot ----------
  // Only when it is clear which dot is meant: within ~22 px of a finger tap (~10 px with a mouse or pen)
  // exactly one photo day -> its photo opens right away (from the dot); two or more -> their month opens,
  // where the days are big. Nothing near -> the tap goes on as usual (month slice -> month).
  let yearDots = [], lastPointer = "mouse";
  svg.addEventListener("pointerdown", (e) => { lastPointer = e.pointerType || "mouse"; }, true);
  svg.addEventListener("click", (e) => {
    if (state.lvl !== "year" || photoOpen || !yearDots.length) return;
    const ctm = svg.getScreenCTM();
    if (!ctm) return;
    const type = e.pointerType || lastPointer;
    const radius = (type === "touch" ? 22 : 10) / ctm.a; // CSS px -> circle units
    const x = (e.clientX - ctm.e) / ctm.a, y = (e.clientY - ctm.f) / ctm.d;
    const near = yearDots.filter((p) => Math.hypot(p.x - x, p.y - y) <= radius);
    if (!near.length) return;
    e.stopPropagation();
    e.preventDefault();
    if (near.length === 1) openPhoto(near[0].m, near[0].d, [near[0].x, near[0].y]);
    else goMonth(near.sort((p, q) => Math.hypot(p.x - x, p.y - y) - Math.hypot(q.x - x, q.y - y))[0].m);
  }, true);

  // ---------- the circle ----------
  let houseG = null;
  function render(fan) {
    const L = LV[state.lvl];
    const keep = houseG;
    svg.textContent = "";
    el("rect", { x: 0, y: 0, width: 600, height: 600, fill: "transparent" }, svg).addEventListener("click", () => { if (state.lvl === "month") goYear(); });
    const yearG = el("g", {}, svg);
    // items spread over A0..A1 in proportion to n; labels upright
    const ring = (parent, items, r0, r1, A0, A1, o) => {
      const tot = items.reduce((a, b) => a + b.n, 0);
      let acc = 0;
      items.forEach((it) => {
        const a0 = A0 + (acc / tot) * (A1 - A0); acc += it.n;
        const a1 = A0 + (acc / tot) * (A1 - A0), mid = (a0 + a1) / 2;
        const seg = el("path", {
          d: sec(r0, r1, a0, a1), fill: it.sel ? SEL : it.photo ? HAS : EMPTY,
          stroke: it.sel ? SELLINE : LINE, "stroke-width": it.sel ? 3 : 1.4, "stroke-linejoin": "round",
        }, parent);
        if (it.pick) {
          seg.classList.add("tap");
          seg.addEventListener("click", (e) => { e.stopPropagation(); it.pick(P((r0 + r1) / 2, mid)); });
          if (it.label2) seg.setAttribute("aria-label", it.label2);
        }
        const [x, y] = P(o.lr || (r0 + r1) / 2, mid);
        text(parent, x, y, it.label, o.fs, o.script ? SCRIPT : SERIF, it.sel || it.photo ? INK : NUM);
        (it.subs || []).forEach((t, j) => { const [sx, sy] = P(o.sr - j * 16, mid); text(parent, sx, sy, t, 12, SERIF, INK); });
      });
    };
    const sel = state.lvl === "year" ? -1 : state.m;
    const months = MA.map((n, i) => ({
      n: ML[i], label: n, sel: sel === i, photo: monthHas(i), label2: MN[i],
      pick: () => (sel === i ? goYear() : goMonth(i)),
    }));
    ring(yearG, months, L.yr[0], L.yr[1], 0, 360, { fs: L.yfs, script: true });

    if (state.lvl === "year") {
      // a dot on the outer edge for each day with a photo (no dots for the other days: a plain line).
      // Tapping near a dot is handled in yearTap() below.
      let n = 0;
      const dots = el("g", { "pointer-events": "none" }, yearG);
      yearDots = [];
      for (let m = 0; m < 12; m++) for (let d = 1; d <= ML[m]; d++) {
        const a = ((n + 0.5) / YD) * 360; n++;
        if (!pics(m, d)) continue;
        const [cx, cy] = P(L.yr[1], a);
        el("circle", { cx: F(cx), cy: F(cy), r: 4.4, fill: LINE, stroke: "#fffefb", "stroke-width": 1.4 }, dots);
        yearDots.push({ m, d, x: cx, y: cy });
      }
      crumbEl.textContent = "The year";
      backBtn.hidden = true;
    } else {
      const m = state.m, [ma0, ma1] = mA(m), mid = (ma0 + ma1) / 2, span = L.dcell * ML[m];
      const g = el("g", fan && !reduced() ? { class: "fan" } : {}, svg);
      const cells = [];
      for (let d = 1; d <= ML[m]; d++) {
        const ps = pics(m, d);
        const years = ps ? [...new Set(ps.map((p) => p.year))] : [];
        const subs = years.length > 3 ? [String(years[0]), String(years[1]), "+" + (years.length - 2)] : years.map(String);
        cells.push({ n: 1, label: String(d), subs, photo: !!ps, label2: ps ? d + " " + MN[m] : null, pick: ps ? (pt) => openPhoto(m, d, pt) : null });
      }
      ring(g, cells, L.ds[0], L.ds[1], mid - span / 2, mid + span / 2, { fs: L.dfs, lr: L.dlr, sr: L.dsr });
      crumbEl.textContent = "The year  ›  " + MN[m];
      backBtn.hidden = false;
    }
    // the house in the middle, the same element kept, so its size change glides
    if (keep) svg.appendChild(keep);
    setHouse(L.hs);
  }

  // The pencil house at circle size (house_small() in the generators): no faint construction lines,
  // darker gold, wider and less transparent strokes.
  async function loadHouse() {
    let r;
    try { r = await fetch("/house.svg"); } catch { return; }
    if (!r.ok) { report("house drawing missing", "status " + r.status); return; }
    const doc = new DOMParser().parseFromString(await r.text(), "image/svg+xml");
    const g = document.createElementNS(NS, "g");
    g.setAttribute("class", "house");
    g.setAttribute("fill", "none"); g.setAttribute("stroke-linejoin", "round"); g.setAttribute("stroke-linecap", "round");
    g.setAttribute("pointer-events", "none");
    for (const p of doc.querySelectorAll("path")) {
      const stroke = p.getAttribute("stroke") || "";
      if (stroke.toLowerCase() === "#d4c092") continue;
      const q = document.createElementNS(NS, "path");
      q.setAttribute("d", p.getAttribute("d") || "");
      q.setAttribute("stroke", stroke.toLowerCase() === "#b8975a" ? "#a5803d" : stroke || "#a5803d");
      q.setAttribute("stroke-width", Math.max(1.2, parseFloat(p.getAttribute("stroke-width") || "1") * 1.5).toFixed(2));
      if (p.hasAttribute("opacity")) q.setAttribute("opacity", Math.min(1, parseFloat(p.getAttribute("opacity")) + 0.3).toFixed(2));
      q.setAttribute("vector-effect", "non-scaling-stroke");
      g.appendChild(q);
    }
    houseG = g;
    svg.appendChild(g);
    setHouse(LV[state.lvl].hs, true);
  }
  function setHouse(hs, now) {
    if (!houseG) return;
    if (now) houseG.style.transition = "none";
    houseG.style.transform = `translate(300px, 300px) scale(${hs})`;
    if (now) { void houseG.getBoundingClientRect(); houseG.style.transition = ""; }
  }

  // ---------- the photo view ----------
  const CHEV = (d) => `<svg viewBox="0 0 24 24" width="22" height="22" aria-hidden="true" fill="none" stroke="#7a5d2a" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="${d}"/></svg>`;
  function preload(src) {
    return new Promise((resolve) => {
      const img = new Image();
      let done = false;
      const fin = (ok) => { if (!done) { done = true; resolve(ok ? img : null); } };
      img.onload = () => fin(true);
      img.onerror = () => fin(false);
      setTimeout(() => fin(img.complete && img.naturalWidth > 0), 4000);
      img.src = src;
    });
  }
  const src = (file) => "/photos/" + encodeURIComponent(view || "") + "/" + encodeURIComponent(file);

  async function openPhoto(m, d, pt) {
    const list = pics(m, d);
    if (!list || photoOpen) return;
    const ctm = svg.getScreenCTM();
    const sx = ctm ? ctm.a * pt[0] + ctm.c * pt[1] + ctm.e : innerWidth / 2;
    const sy = ctm ? ctm.b * pt[0] + ctm.d * pt[1] + ctm.f : innerHeight / 2;
    photoOpen = { m, d, i: 0, list };
    const first = await preload(src(list[0].file));
    if (!photoOpen || photoOpen.m !== m || photoOpen.d !== d) return;
    const aspect = first ? Math.min(2.2, Math.max(0.5, first.naturalWidth / first.naturalHeight)) : 4 / 3;
    history.pushState({ lvl: "photo", m, d }, "");
    buildPhoto(sx - innerWidth / 2, sy - innerHeight / 2, aspect);
  }

  function buildPhoto(dx, dy, aspect) {
    const o = photoOpen, many = o.list.length > 1;
    const ov = document.createElement("div");
    ov.className = "pv";
    ov.setAttribute("role", "dialog");
    ov.setAttribute("aria-modal", "true");
    ov.setAttribute("aria-label", "Photo of " + o.d + " " + MN[o.m]);
    // frame size: as large as fits, in the photo's own proportions
    const room = many ? 300 : 230;
    const maxW = Math.min(innerWidth - 40, 1100), maxH = Math.max(180, innerHeight - room);
    const w = Math.round(Math.min(maxW, maxH * aspect)), h = Math.round(w / aspect);
    ov.innerHTML = `
      <button class="pv-veil" type="button" aria-label="Close photo"></button>
      <div class="pv-col" style="--dx:${dx.toFixed(0)}px; --dy:${dy.toFixed(0)}px">
        <div class="frame" style="width:${w}px; height:${h}px">
          <div class="strip">${o.list.map((p, j) => `<div class="slide" data-j="${j}"><img alt="Photo of ${o.d} ${MN[o.m]} ${p.year}" draggable="false"></div>`).join("")}</div>
          ${many ? `<button class="arrow prev" type="button" aria-label="Earlier photo">${CHEV("M15 5 L8 12 L15 19")}</button><button class="arrow next" type="button" aria-label="Later photo">${CHEV("M9 5 L16 12 L9 19")}</button>` : ""}
        </div>
        <div class="cap"><div class="date">${o.d} ${MN[o.m]}</div><div class="year"></div></div>
        ${many ? `<div class="many"><div class="dots" role="group" aria-label="${o.list.length} photos of this day">${o.list.map((p, j) => `<button type="button" data-j="${j}" aria-label="Photo from ${p.year}"><span></span></button>`).join("")}</div><span class="hint">${o.list.length} photos of this day · swipe, or tap the arrow or a dot</span></div>` : ""}
        <button class="btn close" type="button">Close</button>
      </div>`;
    if (reduced()) ov.querySelector(".pv-col").style.animation = "none";
    document.body.appendChild(ov);
    o.el = ov;
    const strip = ov.querySelector(".strip");
    ov.querySelectorAll(".slide img").forEach((img, j) => {
      img.addEventListener("error", () => {
        const ref = report("photo could not be loaded", o.list[j].file);
        const box = document.createElement("div");
        box.className = "err";
        box.textContent = "This photo could not be loaded. " + TELL + " (code " + ref + ").";
        img.replaceWith(box);
      });
      img.src = src(o.list[j].file);
    });
    ov.querySelector(".pv-veil").addEventListener("click", () => closePhoto());
    ov.querySelector(".close").addEventListener("click", () => closePhoto());
    if (many) {
      ov.querySelector(".prev").addEventListener("click", () => showPhoto(o.i - 1));
      ov.querySelector(".next").addEventListener("click", () => showPhoto(o.i + 1));
      ov.querySelectorAll(".dots button").forEach((b) => b.addEventListener("click", () => showPhoto(Number(b.dataset.j))));
      strip.addEventListener("scroll", () => {
        const j = Math.round(strip.scrollLeft / strip.clientWidth);
        if (j !== o.i && j >= 0 && j < o.list.length) { o.i = j; updatePhoto(); }
      }, { passive: true });
    }
    updatePhoto();
    ov.querySelector(".close").focus({ preventScroll: true });
  }
  function showPhoto(j) {
    const o = photoOpen;
    if (!o || !o.el || j < 0 || j >= o.list.length) return;
    o.i = j;
    const strip = o.el.querySelector(".strip");
    strip.scrollTo({ left: j * strip.clientWidth, behavior: reduced() ? "auto" : "smooth" });
    updatePhoto();
  }
  function updatePhoto() {
    const o = photoOpen, ov = o.el, many = o.list.length > 1;
    ov.querySelector(".year").textContent = String(o.list[o.i].year);
    if (many) {
      ov.querySelector(".prev").hidden = o.i === 0;
      ov.querySelector(".next").hidden = o.i === o.list.length - 1;
      ov.querySelectorAll(".dots button").forEach((b, j) => b.setAttribute("aria-pressed", j === o.i ? "true" : "false"));
    }
  }
  // fromHistory: the back gesture already left the photo entry
  function closePhoto(fromHistory) {
    const o = photoOpen;
    if (!o) return;
    if (!fromHistory && history.state && history.state.lvl === "photo") return history.back(); // popstate comes back here
    photoOpen = null;
    if (!o.el) return;
    const ov = o.el;
    if (reduced()) return ov.remove();
    ov.classList.add("out");
    setTimeout(() => ov.remove(), 230);
  }

  document.addEventListener("keydown", (e) => {
    if (photoOpen && photoOpen.el) {
      if (e.key === "Escape") closePhoto();
      else if (e.key === "ArrowLeft") showPhoto(photoOpen.i - 1);
      else if (e.key === "ArrowRight") showPhoto(photoOpen.i + 1);
    } else if (e.key === "Escape" && state.lvl === "month") goYear();
  });
  // new photos (uploaded meanwhile) show up when the page comes back to the front
  document.addEventListener("visibilitychange", () => { if (document.visibilityState === "visible" && !photoOpen) load(false); });
  window.addEventListener("resize", () => { if (photoOpen && photoOpen.el) showPhoto(photoOpen.i); });

  render(false);
  loadHouse();
  load(false);
})();
