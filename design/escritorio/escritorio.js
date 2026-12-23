// SPDX-License-Identifier: GPL-3.0-or-later
// The behaviour of the prototype of the desktop (design/escritorio/index.html). No libraries, nothing
// from the network. The address can choose what to show, as in #lux,noche,velo; "foto" keeps it still.
(() => {
  "use strict";
  const $ = (query, root = document) => root.querySelector(query);
  const $$ = (query, root = document) => [...root.querySelectorAll(query)];
  const make = (tag, cls = "", text = "") => Object.assign(document.createElement(tag), { className: cls, textContent: text });
  const clamp = (value, low = 0, high = 1) => Math.min(Math.max(value, low), high);
  const mix = (from, to, part) => from + (to - from) * part;
  const plain = (text) => text.normalize("NFD").replace(/\p{M}/gu, "").toLowerCase().trim();
  const body = document.body, view = $(".screen"), stage = $(".stage"), dock = $(".dockbar"), data = JSON.parse($("#data").textContent);
  const tokens = getComputedStyle(body), motion = (name) => parseFloat(tokens.getPropertyValue(`--motion-${name}`));
  const state = { tema: "dia", material: "cristal", calma: "no", wifi: "si", bluetooth: "si", enlace: "si", enfoque: "no", energia: "equilibrado", calida: "no", juego: "no", grabar: "no", duplicar: "no" };
  let W = 1600, H = 900, k = 1, still = false, profile = "mac";
  const calm = () => state.calma === "si";

  // ---------------------------------------------------------------- Éter: every movement starts from where things are, with the speed they have
  const SPRINGS = Object.fromEntries(["suave", "agil", "rebote"].map((name) => [name, [motion(`spring-${name}-stiffness`), motion(`spring-${name}-damping`)]]));
  const running = new Set();
  let before = 0, rate = 1;
  function tick(now) {
    const dt = clamp((now - before) / 1000, 0, 0.1) * rate;   // a slow computer shows fewer steps, not a slower movement
    before = now;
    for (const item of [...running]) item.step(dt);
    if (running.size) requestAnimationFrame(tick);
  }
  function run(item) {
    if (!running.size) { before = performance.now(); requestAnimationFrame(tick); }
    running.add(item);
  }
  class Move {
    constructor(paint, values, kind = "suave") {
      Object.assign(this, { paint, kind, at: { ...values }, to: { ...values }, speed: Object.fromEntries(Object.keys(values).map((key) => [key, 0])), then: null, late: 0 });
    }
    go(to, { kind = this.kind, now = false, speed = {}, then = null } = {}) {
      clearTimeout(this.late);
      Object.assign(this.to, to);
      Object.assign(this.speed, speed);
      Object.assign(this, { kind, then });
      if (!now && !still && !calm()) { run(this); return this; }
      Object.assign(this.at, this.to);
      for (const key of Object.keys(this.speed)) this.speed[key] = 0;
      running.delete(this);
      this.paint(this.at);
      if (now || still) this.end(); else this.late = setTimeout(() => this.end(), motion("duration-crossfade"));   // the style fades it meanwhile
      return this;
    }
    end() { const then = this.then; this.then = null; if (then) then(); }
    step(dt) {
      const [stiffness, damping] = SPRINGS[this.kind];
      let rest = true;
      for (const key of Object.keys(this.to)) {
        const goal = this.to[key], fine = Math.abs(goal) > 4 || Math.abs(this.at[key]) > 4 ? 0.1 : 0.002;
        for (let left = dt; left > 0; left -= 1 / 240) {
          const slice = Math.min(left, 1 / 240);
          this.speed[key] += (stiffness * (goal - this.at[key]) - damping * this.speed[key]) * slice;
          this.at[key] += this.speed[key] * slice;
        }
        if (Math.abs(this.at[key] - goal) < fine && Math.abs(this.speed[key]) < fine * 30) { this.at[key] = goal; this.speed[key] = 0; } else rest = false;
      }
      this.paint(this.at);
      if (rest) { running.delete(this); this.end(); }
    }
  }
  function bezier([x1, y1, x2, y2]) {
    return (time) => {
      let low = 0, high = 1, t = 0.5;
      for (let i = 0; i < 24; i++) { t = (low + high) / 2; if (3 * (1 - t) ** 2 * t * x1 + 3 * (1 - t) * t ** 2 * x2 + t ** 3 < time) low = t; else high = t; }
      return 3 * (1 - t) ** 2 * t * y1 + 3 * (1 - t) * t ** 2 * y2 + t ** 3;
    };
  }
  const RAY = { time: motion("signature-rayo-duration"), ease: bezier(tokens.getPropertyValue("--motion-signature-rayo-easing").match(/[\d.]+/g).map(Number)) };
  const RISE = { y: motion("signature-ascension-offset-y"), from: motion("signature-ascension-scale-from") };
  const FEATHER = { y: motion("signature-pluma-offset-y"), sway: motion("signature-pluma-sway-angle") };

  // The window narrows into a beam of light that flows to its icon. It can turn back half way.
  class Ray {
    constructor(win) { Object.assign(this, { win, part: 0, way: 1, then: null, path: null }); }
    play(way, then) {
      Object.assign(this, { way, then });
      if (still || calm()) {
        this.part = way > 0 ? 1 : 0;
        this.win.paint();
        setTimeout(() => this.end(), still ? 0 : motion("duration-crossfade"));
      } else run(this);
    }
    end() { if (this.path) this.path.remove(); this.path = null; const then = this.then; this.then = null; if (then) then(); }
    step(dt) {
      this.part = clamp(this.part + this.way * dt * 1000 / RAY.time);
      this.win.paint();
      this.draw(RAY.ease(this.part));
      if (this.part === (this.way > 0 ? 1 : 0)) { running.delete(this); this.end(); }
    }
    draw(p) {
      if (!this.path) $(".rays").append(this.path = document.createElementNS("http://www.w3.org/2000/svg", "path"));
      const { x, y, w, h } = this.win.move.at, icon = spot(this.win.key), middle = x + w / 2;
      const narrow = w / 2 * (1 - clamp(p / 0.45)) ** 1.5, top = mix(y, icon.y, clamp((p - 0.4) / 0.6) ** 1.4), bottom = mix(y + h, icon.y, clamp(p / 0.62));
      const up = Math.max(narrow, 2.4 * (1 - clamp((p - 0.7) / 0.3))), down = Math.max(mix(narrow, 5, clamp(p / 0.6)), 3), half = (top + bottom) / 2;
      this.path.setAttribute("d", `M${middle - up} ${top}C${middle - up} ${half} ${icon.x - down} ${half} ${icon.x - down} ${bottom}H${icon.x + down}C${icon.x + down} ${half} ${middle + up} ${half} ${middle + up} ${top}Z`);
      this.path.style.opacity = clamp((p - 0.06) / 0.2) * (1 - clamp((p - 0.9) / 0.1) * 0.6);
    }
  }

  // ---------------------------------------------------------------- the screen in the page
  const at = (event) => { const box = stage.getBoundingClientRect(); return { x: (event.clientX - box.left) / k, y: (event.clientY - box.top) / k }; };
  const place = (element) => { const box = element.getBoundingClientRect(), base = stage.getBoundingClientRect(); return { x: (box.left - base.left) / k, y: (box.top - base.top) / k, w: box.width / k, h: box.height / k }; };
  function fit() {
    const room = view.clientWidth, small = room < 820, was = { w: W, h: H };
    W = small ? 1120 : Math.round(clamp(room / 0.92, 1280, 1600));
    H = Math.max(Math.round(W * 0.5625), 780);
    k = Math.max(room / W, small ? 0.72 : 0);
    for (const [name, value] of [["--w", W], ["--h", H], ["--k", k], ["--room", Math.floor(room / k)]]) view.style.setProperty(name, value);
    if (!dockBases.length) measureDock();
    for (const win of windows.values()) {
      if (win.zone) win.rect = zoneBox(win.zone);
      else if (win.rect && (was.w !== W || was.h !== H)) win.rect = inside({ ...win.rect, x: win.rect.x * W / was.w, y: win.rect.y * H / was.h });
      if (win.rect) win.move.go({ ...win.rect, s: 1 }, { now: true });
    }
    placeWidgets();
    settleDock();
    if (general) overview(true);
  }
  const inside = ({ x, y, w, h }) => { const width = Math.min(w, W - 20), height = Math.min(h, H - 50); return { x: clamp(x, 60 - width, W - 60), y: clamp(y, 34, H - 60), w: width, h: height }; };

  // ---------------------------------------------------------------- windows
  const windows = new Map();
  let order = [], space = 0, general = false, active = null, extra = 0;
  const slide = new Move(() => windows.forEach((win) => win.paint()), { n: 0 });
  const START = {
    arca: () => ({ x: 30, y: 56, w: Math.min(880, W - 480), h: Math.min(600, H - 240) }),
    navegador: () => ({ x: Math.round(W * 0.16), y: 104, w: Math.min(800, W - 400 - Math.round(W * 0.16)), h: Math.min(600, H - 230) }),
    notas: () => ({ x: W - 428, y: 430, w: 400, h: H - 534 }),
    foto: () => ({ x: Math.round(W * 0.16), y: 76, w: Math.round(W * 0.68), h: H - 230 }),
  };
  class Win {
    constructor(key, el) {
      Object.assign(this, { key, el, name: data.apps.find((app) => app.key === key).name, space: 0, open: false, min: false, zone: null, pinned: false, rect: null, free: null });
      this.move = new Move(() => this.paint(), { x: 0, y: 40, w: 600, h: 400, s: 1, r: 0 });
      this.ray = new Ray(this);
    }
    get title() { return this.el.dataset.title || this.name; }
    paint() {
      const { x, y, w, h, s, r } = this.move.at, p = this.ray.part ? RAY.ease(this.ray.part) : 0, grow = RISE.from + (1 - RISE.from) * r;
      const narrow = calm() ? 1 : Math.max((1 - clamp(p / 0.45)) ** 1.5, 0.004), left = x + (this.space - slide.at.n) * (W + 60), quiet = !running.has(this.move) && !running.has(slide) && s === 1;
      const tx = left + w * s * (1 - grow * narrow) / 2, ty = y + ((1 - r) * RISE.y + h * (1 - grow) / 2) * s;
      Object.assign(this.el.style, { width: `${quiet ? Math.round(w) : w}px`, height: `${quiet ? Math.round(h) : h}px`, opacity: calm() && p ? 0 : clamp(r * 1.8) * (1 - clamp((p - 0.22) / 0.24)),
        transform: `translate(${quiet && !p ? Math.round(tx) : tx}px, ${quiet && !p ? Math.round(ty) : ty}px) scale(${s * grow * narrow}, ${s * grow})`, visibility: Math.abs(this.space - slide.at.n) > 0.99 ? "hidden" : "" });
      this.el.classList.toggle("small", w < 700);
      this.el.classList.toggle("wide", this.zone === FULL && s === 1);
    }
  }
  const element = (key) => {
    const own = $(`.windows > [data-win="${key}"]`);
    if (own) return own;
    const el = $("#sample").content.firstElementChild.cloneNode(true), name = data.apps.find((app) => app.key === key).name;
    Object.assign(el.dataset, { win: key, title: name });
    el.setAttribute("aria-label", name);
    $("[data-name]", el).textContent = name;
    $(".ic", el).replaceWith(picture(key, 88));
    $(".windows").append(el);
    return el;
  };
  function picture(key, size) { const copy = $(`[data-pic="${key}"] .ic`).cloneNode(true); copy.style.setProperty("--s", `${size}px`); return copy; }
  function get(key) { if (!windows.has(key)) windows.set(key, new Win(key, element(key))); return windows.get(key); }
  const shown = (n = space) => order.filter((win) => win.open && !win.min && win.space === n);
  function raise(win) { order = [win, ...order.filter((item) => item !== win)]; arrange(); }
  function arrange() {
    active = shown()[0] || null;
    [...order].reverse().forEach((win, i) => {
      win.el.style.zIndex = 10 + i + (win.pinned ? 14 : 0);
      win.el.classList.toggle("inactive", win !== active);
      win.el.inert = win.min || win.space !== space;
    });
    for (const app of $$(".dapp", dock)) {
      const on = Boolean(windows.get(app.dataset.app)?.open);
      app.classList.toggle("is-open", on);
      if (on) app.setAttribute("aria-description", "Abierta"); else app.removeAttribute("aria-description");
    }
    menusOf(active ? active.key : "arca");
    settleDock();
  }
  function open(key, { n = space, now = false, rect = null } = {}) {
    const win = get(key);
    if (win.open) {
      if (win.space !== space) goSpace(win.space);
      if (win.min) restore(win);
      raise(win);
      return win;
    }
    const start = START[key] || (() => { extra = (extra + 1) % 6; return { x: W * 0.2 + extra * 34, y: 90 + extra * 30, w: 640, h: 440 }; });
    Object.assign(win, { open: true, min: false, zone: null, space: n, rect: rect || start() });
    win.ray.part = 0;
    win.el.hidden = false;
    win.move.go({ ...win.rect, s: 1, r: 0 }, { now: true });
    raise(win);
    if (now) { win.move.go({ r: 1 }, { now: true }); return win; }
    void win.el.offsetWidth;
    win.el.classList.remove("rises"); void win.el.offsetWidth; win.el.classList.add("rises");
    win.move.go({ r: 1 }, { kind: "suave" });
    jump(key);
    return win;
  }
  function close(win, { now = false } = {}) {
    if (!win?.open) return;
    Object.assign(win, { open: false, zone: null, pinned: false });
    order = order.filter((item) => item !== win);
    win.move.go({ r: 0 }, { kind: "agil", now, then: () => { win.el.hidden = true; } });
    arrange();
  }
  function minimise(win) {
    if (!win || win.min) return;
    win.min = true;
    hidePeek();
    win.ray.play(1, () => { if (!win.min) return; win.el.hidden = true; light(win.key); });
    arrange();
  }
  function restore(win) { win.min = false; win.el.hidden = false; if (win.ray.part === 0) win.ray.part = 1; win.ray.play(-1, () => win.paint()); }
  function enlarge(win) { if (win) (win.zone === FULL ? unplace(win) : tile(win, FULL)); }

  // ---------------------------------------------------------------- Mosaicos: a place is a part of the free screen (left, top, width, height)
  const FULL = [0, 0, 1, 1], HALVES = { izquierda: [0, 0, 0.5, 1], derecha: [0.5, 0, 0.5, 1] };
  function zoneBox(zone) {
    if (zone === FULL) return { x: 0, y: 30, w: W, h: H - 30 };
    const [left, top, width, height] = zone, gap = 8, x = gap + left * (W - gap), y = 30 + gap + top * (H - 30 - gap);
    return { x, y, w: width * (W - gap) - gap, h: height * (H - 30 - gap) - gap };
  }
  function tile(win, zone, options = {}) {
    if (!win) return;
    if (!win.zone) win.free = { ...win.rect };
    Object.assign(win, { zone, rect: zoneBox(zone) });
    win.move.go({ ...win.rect, s: 1 }, { kind: "suave", ...options });
    raise(win);
  }
  function unplace(win) { Object.assign(win, { zone: null, rect: inside(win.free || START.arca()) }); win.move.go({ ...win.rect, s: 1 }, { kind: "suave" }); arrange(); }
  function centre(win) { if (!win) return; const w = Math.round(W * 0.62), h = Math.round(H * 0.72); Object.assign(win, { zone: null, rect: { x: (W - w) / 2, y: 30 + (H - 122 - h) / 2, w, h } }); win.move.go(win.rect); arrange(); }
  const target = $(".target"), ghost = new Move(({ x, y, w, h, o }) => Object.assign(target.style, { transform: `translate(${x}px, ${y}px)`, width: `${w}px`, height: `${h}px`, opacity: clamp(o) }), { x: 0, y: 0, w: 10, h: 10, o: 0 }, "agil");
  let aimed = null;
  function aim(zone, win) {
    if (zone === aimed) return;
    const fresh = target.hidden;
    aimed = zone;
    if (!zone) { ghost.go({ o: 0 }, { then: () => { target.hidden = true; } }); return; }
    target.hidden = false;
    target.style.zIndex = Number(win.el.style.zIndex) - 1;
    const box = zone === FULL ? { x: 8, y: 38, w: W - 16, h: H - 46 } : zoneBox(zone);
    if (fresh) ghost.go({ x: box.x + box.w * 0.06, y: box.y + box.h * 0.06, w: box.w * 0.88, h: box.h * 0.88, o: 0 }, { now: true });
    ghost.go({ ...box, o: 1 });
  }
  const EDGES = [[0, 0, 0.5, 0.5], [0, 0.5, 0.5, 0.5], [0.5, 0, 0.5, 0.5], [0.5, 0.5, 0.5, 0.5]];
  function edge({ x, y }) {
    const side = x < 14 ? 0 : x > W - 14 ? 2 : -1;
    if (side >= 0) return y < 150 ? EDGES[side] : y > H - 150 ? EDGES[side + 1] : side ? HALVES.derecha : HALVES.izquierda;
    return y < 32 ? FULL : null;
  }
  function placesFor(win) {
    if (!win) return;
    raise(win);
    const spot = place($(".tl.max", win.el));
    show("places");
    $(".pinrow").setAttribute("aria-pressed", String(win.pinned));
    Object.assign(panels.places.style, { left: `${clamp(spot.x - 34, 8, W - 374)}px`, top: `${Math.min(spot.y + 24, H - 300)}px` });
  }
  // After placing a window, the free places of the layout ask for another one.
  function fill(zones, taken) {
    const rest = zones.filter((zone) => !taken.some((win) => win.zone === zone)), choices = shown().filter((win) => !taken.includes(win));
    panels.fillers.replaceChildren();
    if (!rest.length || !choices.length) { if (shownPanel === "fillers") hide(); return; }
    const box = zoneBox(rest[0]), section = make("section", "glass");
    Object.assign(section.style, { left: `${box.x}px`, top: `${box.y}px`, width: `${box.w}px`, height: `${box.h}px` });
    section.append(make("h4", "", "¿Qué va aquí?"), ...choices.map((win) => {
      const button = make("button");
      button.type = "button";
      button.append(thumb(win, Math.min(220, box.w - 60), Math.min(150, box.h / 3)), make("span", "cap", win.name));
      button.addEventListener("click", () => { tile(win, rest[0]); fill(zones, [...taken, win]); });
      return button;
    }));
    panels.fillers.append(section);
    show("fillers");
    $("button", section).focus({ preventScroll: true });
  }

  // ---------------------------------------------------------------- dragging with the pointer
  function follow(event, { move, end }) {
    // The pointer is held once it moves, not before: a click would then belong to the whole screen.
    const hold = (next) => { if (!stage.hasPointerCapture(event.pointerId) && Math.hypot(next.clientX - event.clientX, next.clientY - event.clientY) > 3) stage.setPointerCapture(event.pointerId); };
    const listen = { pointermove: (next) => { hold(next); move(at(next), next); }, pointerup: (next) => stop(at(next), true), pointercancel: () => stop(null, false) };
    function stop(point, kept) { for (const [name, handler] of Object.entries(listen)) stage.removeEventListener(name, handler); end(point, kept); }
    for (const [name, handler] of Object.entries(listen)) stage.addEventListener(name, handler);
  }
  function dragWindow(event, win) {
    const start = at(event), from = { ...win.move.at }, trail = [];
    let grab = null;
    follow(event, {
      move(point, next) {
        if (!grab) {
          if (Math.hypot(point.x - start.x, point.y - start.y) < 5) return;
          hide();
          grab = { x: start.x - from.x, y: start.y - from.y };
          if (win.zone) {                     // it comes off its place and gets back its size, still under the pointer
            const free = win.free || START.arca();
            grab.x = free.w * grab.x / from.w;
            win.zone = null;
            win.move.go({ w: free.w, h: free.h }, { kind: "agil" });
          }
        }
        for (const key of ["x", "y"]) { win.move.at[key] = win.move.to[key] = Math.max(point[key] - grab[key], key === "y" ? 31 : -1e4); win.move.speed[key] = 0; }
        win.paint();
        trail.push({ ...point, time: next.timeStamp });
        while (trail.length > 2 && next.timeStamp - trail[0].time > 90) trail.shift();
        aim(edge(point), win);
      },
      end(point) {
        if (!grab) return;
        const zone = aimed;
        aim(null, win);
        win.rect = { x: win.move.at.x, y: win.move.at.y, w: win.move.to.w, h: win.move.to.h };
        if (zone) { tile(win, zone); return; }
        // It keeps the speed of the hand and settles a little further on.
        const first = trail[0], last = trail.at(-1), time = first && last ? Math.max((last.time - first.time) / 1000, 0.016) : 1;
        const speed = first && last ? { x: clamp((last.x - first.x) / time, -2400, 2400), y: clamp((last.y - first.y) / time, -2400, 2400) } : { x: 0, y: 0 };
        win.rect = inside({ ...win.rect, x: win.rect.x + speed.x * 0.045, y: win.rect.y + speed.y * 0.045 });
        win.move.go(win.rect, { kind: "suave", speed });
        settleDock();
      },
    });
  }
  function resizeWindow(event, win, sides) {
    const start = at(event), from = { ...win.move.at };
    follow(event, {
      move(point) {
        const w = Math.max(from.w + (point.x - start.x) * sides.x, 320), h = Math.max(from.h + (point.y - start.y) * sides.y, 220);
        const next = { w, h, x: sides.x < 0 ? from.x + from.w - w : from.x, y: sides.y < 0 ? Math.max(from.y + from.h - h, 31) : from.y };
        Object.assign(win.move.at, next); Object.assign(win.move.to, next);
        win.zone = null;
        win.paint();
      },
      end() { win.rect = { x: win.move.at.x, y: win.move.at.y, w: win.move.at.w, h: win.move.at.h }; settleDock(); },
    });
  }
  // The edge under the pointer: 5 px inside the round outline and 6 px outside of it. Any side, like a real window.
  function edgeAt({ x, y }) {
    const round = 20;
    for (const win of shown()) {
      const { x: left, y: top, w, h } = win.move.at, right = left + w, bottom = top + h;
      if (x < left - 6 || x > right + 6 || y < top - 6 || y > bottom + 6) continue;
      const sx = x < left + round ? -1 : x > right - round ? 1 : 0, sy = y < top + round ? -1 : y > bottom - round ? 1 : 0;
      const dx = sx < 0 ? left + round - x : sx ? x - right + round : 0, dy = sy < 0 ? top + round - y : sy ? y - bottom + round : 0;
      if (win.zone === FULL || Math.hypot(dx, dy) < round - 5) return null;
      return { win, x: sx, y: sy };
    }
    return null;
  }

  // ---------------------------------------------------------------- overview, spaces and switcher
  function thumb(win, width, height) {
    const { w, h } = win.rect, scale = Math.min(width / w, height / h), box = make("span", "thumb"), copy = win.el.cloneNode(true);
    copy.classList.remove("inactive", "rises", "wide");
    for (const name of ["data-win", "tabindex", "aria-label"]) copy.removeAttribute(name);
    copy.setAttribute("aria-hidden", "true");
    copy.inert = true; copy.hidden = false;
    copy.style.cssText = `width:${w}px;height:${h}px;transform:scale(${scale});z-index:0`;
    box.style.cssText = `width:${Math.round(w * scale)}px;height:${Math.round(h * scale)}px`;
    box.append(copy);
    return box;
  }
  function overview(on, pick = null) {
    general = on;
    stage.classList.toggle("overview", on);
    const names = $(".names"), list = shown().sort((a, b) => a.rect.x - b.rect.x || a.rect.y - b.rect.y);
    names.replaceChildren();
    if (on) {
      const columns = list.length <= 3 ? list.length : Math.ceil(list.length / 2), rows = Math.ceil(list.length / Math.max(columns, 1)), cell = { w: (W - 90) / columns, h: (H - 290) / rows };
      list.forEach((win, i) => {
        const inRow = i >= columns * (rows - 1) ? list.length - columns * (rows - 1) : columns, s = Math.min((cell.w - 44) / win.rect.w, (cell.h - 64) / win.rect.h, 0.9);
        const middle = W / 2 + (i % columns - (inRow - 1) / 2) * cell.w, top = 162 + Math.floor(i / columns) * cell.h + (cell.h - 34 - win.rect.h * s) / 2;
        win.move.go({ ...win.rect, x: middle - win.rect.w * s / 2, y: top, s }, { kind: "suave" });
        const label = make("span");
        label.append(picture(win.key, 16), win.title);
        label.style.transform = `translate(calc(${middle}px - 50%), ${top + win.rect.h * s + 12}px)`;
        names.append(label);
      });
      drawSpaces();
      if (shownPanel !== "general") show("general");
    } else {
      for (const win of windows.values()) if (win.open) win.move.go({ ...win.rect, s: 1 }, { kind: "suave" });
      if (shownPanel === "general") hide();
      if (pick) raise(pick);
    }
    settleDock();
  }
  function drawSpaces() {
    panels.general.replaceChildren(...[0, 1].map((n) => {
      const button = make("button", "space"), small = make("span"), sky = make("img");
      button.type = "button";
      button.setAttribute("aria-current", String(n === space));
      sky.src = $(`.cielo[data-sky="${skyNow}"]`).src; sky.alt = "";
      small.append(sky, ...shown(n).reverse().map((win) => { const box = make("i"), { x, y, w, h } = win.rect; box.style.cssText = `left:${x / W * 100}%;top:${y / H * 100}%;width:${w / W * 100}%;height:${h / H * 100}%`; return box; }));
      button.append(small, make("span", "", `Escritorio ${n + 1}`));
      button.addEventListener("click", () => { if (n === space) overview(false); else goSpace(n); });
      return button;
    }));
  }
  function goSpace(n) {
    space = n;
    slide.go({ n }, { kind: "suave" });
    arrange();
    if (general) overview(true);
  }
  let picked = 0, cards = [];
  function switcher(step = 1) {
    if (shownPanel !== "cambiar") {
      cards = order.filter((win) => win.open);
      if (!cards.length) { say("No hay ninguna ventana abierta"); return; }
      picked = 0;
      panels.cambiar.replaceChildren(...cards.map((win, i) => {
        const button = make("button"), label = make("span", "cap");
        button.type = "button";
        button.setAttribute("role", "option");
        label.append(picture(win.key, 18), win.title);
        button.append(thumb(win, 210, 132), label);
        button.addEventListener("click", () => { picked = i; land(); });
        return button;
      }));
      show("cambiar");
    }
    picked = (picked + step + cards.length) % cards.length;
    [...panels.cambiar.children].forEach((button, i) => { button.setAttribute("aria-selected", String(i === picked)); if (i === picked) button.focus({ preventScroll: true }); });
  }
  function land() { const win = cards[picked]; hide(); if (win) open(win.key); }

  // ---------------------------------------------------------------- Nimbo
  const apps = $$(".dapp", dock), GAP = 7, BIG = 0.42, REACH = 150;
  let dockBases = [], lensAt = 0, nearest = -1, near = false, waiting = 0, peeked = "";
  function measureDock() { const width = dock.offsetWidth; dockBases = apps.map((app) => app.offsetLeft + app.offsetWidth / 2 - width / 2); }
  function dockAt(centre, p) {
    const most = calm() ? 0 : BIG;     // growing is moving, too
    const sizes = dockBases.map((base) => { const d = Math.abs(base - centre) / REACH; return 1 + (d < 1 ? most * Math.cos(d * Math.PI / 2) ** 2 * p : 0); });
    const grown = sizes.reduce((sum, size) => sum + (size - 1) * 56, 0);
    let shift = -grown / 2;
    const places = dockBases.map((base, i) => { const extraWidth = (sizes[i] - 1) * 56, spot = base + shift + extraWidth / 2; shift += extraWidth; return spot; });
    return { sizes, places };
  }
  const lens = new Move(({ p }) => {
    // Which point of the dock at rest is under the pointer, now that the icons have moved aside.
    let low = dockBases[0], high = dockBases.at(-1);
    for (let i = 0; i < 12; i++) {
      const centre = (low + high) / 2, { places } = dockAt(centre, p), j = clamp(dockBases.findIndex((base) => base >= centre), 1, dockBases.length - 1);
      const part = (centre - dockBases[j - 1]) / (dockBases[j] - dockBases[j - 1]);
      if (mix(places[j - 1], places[j], part) < lensAt) low = centre; else high = centre;
    }
    const centre = (low + high) / 2, { sizes } = dockAt(centre, p);
    apps.forEach((app, i) => app.style.setProperty("--g", sizes[i].toFixed(4)));
    nearest = dockBases.reduce((best, base, i) => (Math.abs(base - centre) < Math.abs(dockBases[best] - centre) ? i : best), 0);
    apps.forEach((app, i) => app.classList.toggle("is-near", lens.to.p > 0 && i === nearest));
  }, { p: 0 }, "agil");
  function overDock(point) {
    lensAt = point.x - W / 2;
    const was = nearest;
    if (!lens.to.p) lens.go({ p: 1 });
    lens.paint(lens.at);
    if (was === nearest && waiting) return;
    clearTimeout(waiting);
    if (peeked && apps[nearest].dataset.app !== peeked) hidePeek();
    waiting = setTimeout(() => peek(apps[nearest].dataset.app), 550);
  }
  function leaveDock() { clearTimeout(waiting); waiting = 0; if (lens.to.p) lens.go({ p: 0 }); apps.forEach((app) => app.classList.remove("is-near")); }
  function peek(key) {
    const win = windows.get(key);
    if (!win?.open || shownPanel) return;
    peeked = key;
    const button = make("button");
    button.type = "button"; button.tabIndex = -1;
    button.append(thumb(win, 230, 150), make("span", "cap", win.title));
    button.addEventListener("click", () => { hidePeek(); open(key); });
    panels.peek.replaceChildren(button);
    panels.peek.hidden = false;
    dock.classList.add("quiet");
    const middle = spot(key).x;
    panels.peek.style.left = `${clamp(middle - panels.peek.offsetWidth / 2, 8, W - panels.peek.offsetWidth - 8)}px`;
    painter.peek.go({ p: 1 });
  }
  function hidePeek() { if (!peeked) return; peeked = ""; dock.classList.remove("quiet"); painter.peek.go({ p: 0 }, { kind: "agil", then: () => { panels.peek.hidden = true; } }); }
  function spot(key) { const app = apps.find((item) => item.dataset.app === key), box = app ? place(app) : null; return box ? { x: box.x + box.w / 2, y: Math.min(box.y + box.h / 2, H - 14) } : { x: W / 2, y: H - 30 }; }
  const hops = new Map();
  function jump(key) {
    const app = apps.find((item) => item.dataset.app === key);
    if (!app || calm() || still) return;
    if (!hops.has(key)) hops.set(key, new Move(({ y }) => app.style.setProperty("--hop", y.toFixed(2)), { y: 0 }, "rebote"));
    hops.get(key).go({ y: 0 }, { speed: { y: 420 } });
  }
  function light(key) { const app = apps.find((item) => item.dataset.app === key); if (!app) return; app.classList.remove("lit"); void app.offsetWidth; app.classList.add("lit"); }
  const aside = new Move(({ y }) => { dock.style.transform = `translateY(${y}px)`; }, { y: 0 });
  function settleDock() {
    const half = dock.offsetWidth / 2, covered = !general && shown().some(({ rect }) => rect.y + rect.h > H - 92 && rect.x < W / 2 + half && rect.x + rect.w > W / 2 - half);
    const away = stage.dataset.new === "si" || (covered && !near && shownPanel !== "pile");
    stage.dataset.dock = away ? "away" : "";
    if (aside.to.y !== (away ? 100 : 0)) aside.go({ y: away ? 100 : 0 });
  }

  // ---------------------------------------------------------------- panels: one at a time
  const panels = Object.fromEntries($$("[data-panel]", stage).map((el) => [el.dataset.panel, el]));
  const rise = (el, y = -8) => ({ p }) => { el.style.opacity = clamp(p * 1.8); el.style.transform = `translateY(${(1 - p) * y}px) scale(${mix(RISE.from, 1, p)})`; };
  const PAINT = {
    avisos: ({ p }) => { panels.avisos.style.transform = `translateX(${(1 - p) * 400}px)`; },
    general: ({ p }) => { panels.general.style.transform = `translateY(${(p - 1) * 150}px)`; },
    uriel: ({ p }) => { panels.uriel.style.transform = `translateY(${(1 - p) * 260}px)`; },
    fillers: () => {},
    pile: ({ p }) => $$("li", panels.pile).forEach((item, n) => {
      const part = clamp(p * 1.45 - n * 0.09, 0, 1.2);
      item.style.transform = `translate(${n * n * 5 * part}px, ${-n * 60 * part}px) rotate(${n * 2.1 * part}deg)`;
      item.style.opacity = clamp(part * 3 - 0.4);
      $(".glass", item).style.opacity = clamp(part * 2 - 0.9);
    }),
    bienvenida: rise($(".wcard"), 14), lux: rise(panels.lux, -14), peek: rise(panels.peek, 10), cambiar: rise(panels.cambiar, 0),
  };
  const painter = Object.fromEntries(Object.entries(panels).map(([name, el]) => [name, new Move(PAINT[name] || rise(el), { p: 0 })]));
  let shownPanel = "", opener = null;
  function show(name) {
    if (shownPanel === name) return;
    hide();
    closeMenu();
    hidePeek();
    leaveDock();
    stage.dataset.shown = shownPanel = name;
    opener = document.activeElement;
    panels[name].hidden = false;
    painter[name].go({ p: 1 }, { kind: "suave" });
    mark(name, true);
    settleDock();
  }
  function hide() {
    const name = shownPanel, el = panels[name];
    if (!name) return;
    stage.dataset.shown = shownPanel = "";
    if (el.contains(document.activeElement)) {
      if (opener?.isConnected && opener !== body && !opener.closest("[data-panel]")) opener.focus({ preventScroll: true });
      else document.activeElement.blur();
    }
    painter[name].go({ p: 0 }, { kind: "agil", then: () => { el.hidden = true; } });
    mark(name, false);
    if (name === "general" && general) overview(false);
    settleDock();
  }
  function mark(name, on) { $(`.status [data-st="${name}"]`)?.setAttribute("aria-expanded", String(on)); }
  const toast = $(".toast"), bubble = new Move(rise(toast, 10), { p: 0 });
  let gone = 0;
  function say(text) {
    clearTimeout(gone);
    toast.textContent = text;
    toast.hidden = false;
    bubble.go({ p: 1 });
    if (!still) gone = setTimeout(() => bubble.go({ p: 0 }, { kind: "agil", then: () => { toast.hidden = true; } }), 2800);
  }

  // ---------------------------------------------------------------- Cénit
  const bar = $(".cenit");
  let menu = null;
  function menusOf(key) {
    const own = $(`.appmenus[data-menus="${key}"]`), group = own || $('.appmenus[data-menus="otra"]');
    if (!own) { const name = data.apps.find((app) => app.key === key).name; $(".mi.app", group).textContent = name; $(".it", group).textContent = `Acerca de ${name}`; }
    if (menu && !menu.closest('[data-of="LUCIUS"]') && group.hidden) closeMenu();
    for (const item of $$(".appmenus", bar)) item.hidden = item !== group;
  }
  const hosts = () => $$(".mhost", bar).filter((host) => host.offsetParent);
  function openMenu(host, focusFirst = false) {
    closeMenu();
    hide();
    menu = $(".menu", host);
    menu.hidden = false;
    menu.style.transform = "";
    $(".mi", host).setAttribute("aria-expanded", "true");
    if (focusFirst) lines(menu)[0].focus({ preventScroll: true });
  }
  function closeMenu(back = false) {
    if (!menu) return;
    const button = $(".mi", menu.closest(".mhost"));
    for (const item of $$('[aria-expanded="true"]', menu)) item.setAttribute("aria-expanded", "false");
    for (const item of $$(".sub", menu)) item.hidden = true;
    menu.hidden = true; menu = null;
    button.setAttribute("aria-expanded", "false");
    if (back) button.focus({ preventScroll: true });
  }
  const lines = (root) => [...root.children].map((child) => (child.matches(".nest") ? child.firstElementChild : child)).filter((child) => child.matches(".it"));
  function nest(button, on) {
    for (const other of $$(".nest", button.closest(".menu"))) if (other !== button.parentElement) { $(".sub", other).hidden = true; $(".it", other).setAttribute("aria-expanded", "false"); }
    if (!button.matches("[aria-haspopup]")) return;
    button.setAttribute("aria-expanded", String(on));
    button.nextElementSibling.hidden = !on;
  }
  function menuKey(event) {
    const line = event.target.closest(".menu .it"), host = event.target.closest(".mhost"), all = hosts(), i = all.indexOf(host);
    const list = line ? lines(line.closest(".menu")) : [], j = list.indexOf(line), sub = line?.closest(".sub");
    const turn = (step) => { const next = all[(i + step + all.length) % all.length]; if (menu) openMenu(next, true); else $(".mi", next).focus(); };
    const keys = {
      ArrowDown: () => (line ? list[(j + 1) % list.length].focus() : openMenu(host, true)),
      ArrowUp: () => (line ? list[(j - 1 + list.length) % list.length].focus() : openMenu(host, true)),
      ArrowRight: () => { if (line?.matches("[aria-haspopup]")) { nest(line, true); lines(line.nextElementSibling)[0].focus(); } else turn(1); },
      ArrowLeft: () => { if (sub) { const parent = sub.previousElementSibling; nest(parent, false); parent.focus(); } else turn(-1); },
      Home: () => list[0]?.focus(), End: () => list.at(-1)?.focus(),
    };
    if (!keys[event.key]) return false;
    keys[event.key]();
    return true;
  }
  // The shortcuts of the person: Super is the main key for who comes from a Mac, and Ctrl for the rest.
  function writeKeys() {
    for (const mark of $$("[data-keys]")) {
      const [mac, win = mac] = mark.dataset.keys.split("|"), names = (profile === "mac" ? mac : win).replace(/^M /, profile === "mac" ? "Super " : "Ctrl ").split(" ").filter(Boolean);
      if (mark.closest(".menu")) mark.textContent = names.join(" + ");
      else mark.replaceChildren(...names.flatMap((name, i) => [...(i ? [" + "] : []), make("kbd", "", name)]));
    }
  }

  // ---------------------------------------------------------------- Lux
  const field = $(".luxbox input"), found = $(".found");
  let hits = [], chosen = 0;
  const SETTINGS = [
    ["Aspecto: Día", "claro tema modo luz", () => set("tema", "dia")], ["Aspecto: Noche", "oscuro tema modo", () => set("tema", "noche")], ["Aspecto: Aurora", "cambia con la hora automatico tema", () => set("tema", "aurora")],
    ["Material: Cristal", "transparencia translucido", () => set("material", "cristal")], ["Material: Velo", "transparencia", () => set("material", "velo")], ["Material: Sólido", "opaco sin transparencia", () => set("material", "solido")],
    ["Enfoque", "no molestar silencio avisos", () => set("enfoque", "toggle")], ["Wi-Fi", "red internet inalambrica", () => set("wifi", "toggle")], ["Bluetooth", "auriculares", () => set("bluetooth", "toggle")],
    ["Luz cálida", "noche azul descanso ojos", () => set("calida", "toggle")], ["Rendimiento: Ahorro", "bateria energia", () => set("energia", "ahorro")], ["Rendimiento: Equilibrado", "bateria energia", () => set("energia", "equilibrado")],
    ["Rendimiento: Máximo", "potencia energia", () => set("energia", "maximo")], ["Movimiento reducido", "animaciones accesibilidad", () => set("calma", state.calma === "si" ? "no" : "si")],
    ["Atajos: como en un Mac", "teclado perfil botones ventanas", () => person("mac")], ["Atajos: como en Windows", "teclado perfil botones ventanas", () => person("win")]];
  const OPENS = { video: "video", musica: "musica", foto: "foto", juegos: "juegos", codigo: "codigo", carpeta: "arca" };
  function known() {
    const list = data.apps.map(({ key, name, words }) => ({ group: "Aplicaciones", title: name, words, meta: "Aplicación", icon: key, weight: 0.4, run: () => open(key) }));
    for (const [title, words, action] of SETTINGS) list.push({ group: "Ajustes", title, words, meta: "Ajuste", glyph: "controls", weight: 0.3, run: action });
    for (const win of order) {
      const seen = new Set();
      for (const item of $$(`.appmenus[data-menus="${win.key}"] .it[data-do]`)) {
        const title = item.firstChild.nodeType === 3 ? item.firstChild.data : item.childNodes[1].data, over = item.closest(".mhost").querySelector(".mi").textContent;
        if (!title || seen.has(title)) continue;
        seen.add(title);
        list.push({ group: "Menús de lo que tienes abierto", title, words: over, meta: `${win.name} › ${over}`, icon: win.key, weight: 0.15, run: () => { open(win.key); item.click(); } });
      }
      for (const title of data.hidden[win.key] || []) list.push({ group: "Menús de lo que tienes abierto", title, words: "", meta: `${win.name}, menú de la ventana`, icon: win.key, weight: 0.15, run: () => { open(win.key); say(`«${title}», en ${win.name}`); } });
    }
    for (const { icon, name, where } of data.files) list.push({ group: "Archivos", title: name, words: "", meta: where, icon, weight: 0, run: () => (OPENS[icon] ? open(OPENS[icon]) : say(`Se abriría «${name}»`)) });
    return list;
  }
  function score(entry, terms) {
    const title = plain(entry.title), words = plain(entry.words), parts = `${title} ${words}`.split(/[^\p{L}\p{N}]+/u);
    let worst = 9;
    for (const term of terms) worst = Math.min(worst, title.startsWith(term) ? 4 : title.split(/[^\p{L}\p{N}]+/u).some((part) => part.startsWith(term)) ? 3 : parts.some((part) => part.startsWith(term)) ? 2 : title.includes(term) ? 1 : 0);
    return worst ? worst + entry.weight : 0;
  }
  // A small calculator of its own: nothing of what is written is run as code.
  function sum(text) {
    const source = text.replace(/\s+/g, "").replace(/[×]/g, "*").replace(/[÷:]/g, "/").replace(/(\d)x(?=[\d(])/gi, "$1*").replace(/%de/i, "%*");
    if (!/\d.*[-+*/^%]|^-?\(/.test(source) || /[^\d.,()+\-*/^%]/.test(source)) return null;
    let i = 0, wrong = false;
    const expression = () => { let value = term(); while (/[-+]/.test(source[i] || "")) value = source[i++] === "+" ? value + term() : value - term(); return value; };
    const term = () => { let value = power(); while (/[*/]/.test(source[i] || "")) value = source[i++] === "*" ? value * power() : value / power(); return value; };
    const power = () => { const value = atom(); if (source[i] !== "^") return value; i++; return value ** power(); };
    const atom = () => {
      if (source[i] === "-") { i++; return -power(); }
      let value;
      if (source[i] === "(") { i++; value = expression(); if (source[i++] !== ")") wrong = true; }
      else { const digits = /^\d[\d.,]*/.exec(source.slice(i))?.[0]; if (!digits) { wrong = true; return 0; } i += digits.length; value = number(digits); }
      while (source[i] === "%") { i++; value /= 100; }
      return value;
    };
    const value = expression();
    return wrong || i < source.length || !Number.isFinite(value) ? null : value;
  }
  const number = (text) => Number(/^\d{1,3}(\.\d{3})+(,\d+)?$/.test(text) ? text.replace(/\./g, "").replace(",", ".") : text.replace(",", "."));
  const write = (value) => value.toLocaleString("es-ES", { maximumFractionDigits: Math.abs(value) < 1 ? 5 : 3 });
  const UNITS = [["longitud", { km: 1000, m: 1, cm: 0.01, mm: 0.001, "milla|millas|mi": 1609.344, "pie|pies|ft": 0.3048, "pulgada|pulgadas|in": 0.0254 }], ["peso", { "kg|kilo|kilos": 1, "g|gramos": 0.001, "libra|libras|lb": 0.45359237, "onza|onzas|oz": 0.028349523125 }],
    ["volumen", { "l|litro|litros": 1, ml: 0.001, "galon|galones": 3.785411784 }], ["datos", { mb: 1e6, gb: 1e9, tb: 1e12, mib: 2 ** 20, gib: 2 ** 30, tib: 2 ** 40 }], ["tiempo", { "s|segundos": 1, "min|minutos": 60, "h|hora|horas": 3600, "dia|dias": 86400 }]];
  function convert(text) {
    const parts = /^(-?[\d.,]+)\s*([a-z°]+)\s+(?:en|a)\s+([a-z°]+)$/.exec(plain(text));
    if (!parts) return null;
    const [, digits, from, to] = parts, value = digits[0] === "-" ? -number(digits.slice(1)) : number(digits), warm = { c: "c", "°c": "c", celsius: "c", f: "f", "°f": "f", fahrenheit: "f" };
    if (warm[from] && warm[to]) return warm[from] === warm[to] ? value : warm[from] === "c" ? value * 9 / 5 + 32 : (value - 32) * 5 / 9;
    for (const [, units] of UNITS) {
      const size = (name) => Object.entries(units).find(([names]) => names.split("|").includes(name))?.[1];
      if (size(from) && size(to)) return value * size(from) / size(to);
    }
    return null;
  }
  function search() {
    const text = field.value.trim(), asked = plain(text), groups = new Map();
    const add = (entry) => { if (!groups.has(entry.group)) groups.set(entry.group, []); groups.get(entry.group).push(entry); };
    if (!asked) for (const { key, name } of data.apps) add({ group: "", title: name, icon: key, big: true, run: () => open(key) });
    else {
      const value = sum(text), turned = convert(text), level = /^(brillo|volumen)\s+(\d{1,3})\s*%?$/.exec(asked);
      if (value !== null || turned !== null) {
        const result = write(turned ?? value) + (turned !== null ? ` ${text.split(/\s+/).at(-1)}` : "");
        add({ group: "", title: result, meta: "Intro lo copia", sum: true, run: () => say(`Copiado: ${result}`) });
      }
      if (level) { const percent = clamp(Number(level[2]), 0, 100), name = level[1]; add({ group: "Ajustes", title: `${name === "brillo" ? "Brillo" : "Volumen"} al ${percent} %`, meta: "Ajuste", glyph: name === "brillo" ? "sun" : "volume", run: () => slider(name, percent) }); }
      known().map((entry) => ({ entry, points: score(entry, asked.split(/\s+/)) })).filter(({ points }) => points).sort((a, b) => b.points - a.points).slice(0, 7).forEach(({ entry }) => add(entry));
      add({ group: "Uriel", title: `Pregúntaselo a Uriel: «${text}»`, meta: "Tab", icon: "uriel", run: () => ask(text) });
    }
    hits = [...groups.values()].flat();
    const nodes = hits.map((entry, i) => {
      const line = make("div", `hit${entry.sum ? " sum" : ""}`);
      Object.assign(line, { id: `hit-${i}` });
      line.setAttribute("role", "option");
      if (entry.icon) line.append(picture(entry.icon, entry.big ? 48 : 24));
      if (entry.glyph) line.insertAdjacentHTML("beforeend", `<svg class="i s18" aria-hidden="true"><use href="#g-${entry.glyph}"/></svg>`);
      line.append(make("span", entry.big ? "" : "fill", entry.title));
      if (entry.meta) line.append(make("span", "cap sec", entry.meta));
      line.addEventListener("pointermove", () => choose(i));
      line.addEventListener("click", () => { choose(i); launch(); });
      return line;
    });
    found.replaceChildren(...[...groups].flatMap(([title, entries]) => {
      const own = entries.map((entry) => nodes[hits.indexOf(entry)]);
      if (entries[0].big) { const grid = make("div", "appgrid"); grid.append(...own); return [grid]; }
      return title ? [make("h4", "", title), ...own] : own;
    }));
    choose(0);
    found.scrollTop = 0;
  }
  function choose(i) {
    chosen = clamp(i, 0, hits.length - 1);
    $$(".hit", found).forEach((line) => line.setAttribute("aria-selected", String(line.id === `hit-${chosen}`)));
    field.setAttribute("aria-activedescendant", `hit-${chosen}`);
  }
  function launch() { const entry = hits[chosen]; hide(); if (entry) entry.run(); }
  function luxKey(event) {
    const wide = hits[chosen]?.big, row = wide ? getComputedStyle($(".appgrid", found)).gridTemplateColumns.split(" ").length : 1;
    const step = { ArrowDown: row, ArrowUp: -row, ArrowRight: wide ? 1 : 0, ArrowLeft: wide ? -1 : 0 }[event.key];
    if (step) { choose(chosen + step); $(`#hit-${chosen}`).scrollIntoView({ block: "nearest" }); return true; }
    if (event.key === "Enter") { launch(); return true; }
    if (event.key === "Tab" && !event.shiftKey) { ask(field.value.trim()); return true; }
    return false;
  }
  function openLux(text = "") {
    field.value = text;
    search();
    show("lux");
    if (!still && matchMedia("(pointer: fine)").matches) field.focus({ preventScroll: true });
  }
  function ask(text) {
    show("uriel");
    $("[data-asked]").textContent = text || "Pregunta lo que quieras";
    $("[data-answer]").textContent = text ? "Aquí contesta Uriel, en tu equipo y sin internet. Qué dice, qué puede tocar y cuándo te pide permiso está en su propio prototipo: «Uriel, de cerca»."
      : "La barra de Uriel sale desde cualquier sitio. Cómo contesta y cuándo te pide permiso está en su propio prototipo: «Uriel, de cerca».";
    $("button", panels.uriel).focus({ preventScroll: true });
  }

  // ---------------------------------------------------------------- settings that act
  const DAY = [[0, "noche"], [450, "noche"], [515, "alba"], [600, "alba"], [720, "dia"], [930, "dia"], [1060, "ocaso"], [1100, "ocaso"], [1170, "noche"], [1440, "noche"]];
  const SKIES = ["alba", "dia", "ocaso", "noche"], hours = $(".hours"), clockTime = (minutes) => `${Math.floor(minutes / 60)}:${String(minutes % 60).padStart(2, "0")}`;
  let skyNow = "alba", saving = false;
  function paintSky() {
    const minutes = Number($("input", hours).value), aurora = state.tema === "aurora", night = aurora ? minutes < 515 || minutes >= 1070 : state.tema === "noche";
    let from = night ? "noche" : "alba", to = from, part = 0;
    if (aurora) { const i = DAY.findIndex(([start]) => start > minutes), [start, a] = DAY[i - 1], [end, b] = DAY[i]; from = a; to = b; part = (minutes - start) / (end - start); }
    const low = SKIES.indexOf(from) <= SKIES.indexOf(to) ? from : to, high = low === from ? to : from, share = high === to ? part : 1 - part;
    for (const image of $$(".cielo")) image.style.setProperty("--see", image.dataset.sky === low ? 1 : image.dataset.sky === high ? share : 0);
    skyNow = part > 0.5 ? to : from;
    body.classList.toggle("theme-noche", night);
    body.classList.toggle("theme-dia", !night);
    hours.hidden = !aurora;
    $("output", hours).textContent = clockTime(minutes);
    $("[data-hour]").textContent = aurora ? clockTime(minutes) : "10:24";
    glassNeeds();
    if (general) drawSpaces();
  }
  const APPLY = {
    tema: paintSky,
    material(value) { for (const name of ["cristal", "velo", "solido"]) body.classList.toggle(`mat-${name}`, name === value); saving = false; glassNeeds(); },
    calma(value) { body.classList.toggle("calm", value === "si"); rate = value === "lento" ? 0.2 : 1; body.style.setProperty("--rate", rate); },
    energia(value) {
      if (value === "ahorro" && state.material === "cristal") { set("material", "velo"); saving = true; } else if (value !== "ahorro" && saving) set("material", "cristal");
      $("[data-battery]").textContent = `82 %, unas ${{ ahorro: 7, equilibrado: 5, maximo: 3 }[value]} h`;
    },
    juego(value) { if (value === "si") { set("enfoque", "si"); say("Modo Juego: avisos callados y toda la potencia para el juego"); } },
    grabar(value) { if (value === "si") say("Grabaría la pantalla. Se para en este mismo botón"); },
  };
  function set(name, wanted) {
    const value = wanted === "toggle" ? (state[name] === "si" ? "no" : "si") : wanted;
    state[name] = value;
    stage.dataset[name] = value;
    for (const button of $$(`[data-set="${name}"]`)) {
      const on = button.dataset.value === "toggle" ? value === "si" : button.dataset.value === value;
      button.setAttribute("aria-pressed", String(on));
      if (button.dataset.on) $("[data-says]", button).textContent = on ? button.dataset.on : button.dataset.off;
    }
    APPLY[name]?.(value);
  }
  function slider(name, value) {
    const input = $(`[data-slide="${name}"]`);
    input.value = value;
    input.parentElement.style.setProperty("--v", `${value}%`);
    if (name === "brillo") $(".night").style.opacity = (100 - value) * 0.0062; else stage.dataset.mute = Number(value) ? "no" : "si";
  }
  function person(which) {
    profile = which;
    body.classList.toggle("from-win", which === "win");
    writeKeys();
    for (const button of $$('[data-pick="perfil"]')) button.setAttribute("aria-checked", String(button.dataset.value === which));
  }

  // ---------------------------------------------------------------- notices
  const drawer = panels.avisos, list = $(".notes-list"), saved = list.innerHTML, first = $$(".note", drawer).map((note) => note.cloneNode(true)), swipes = new WeakMap();
  let arrived = 0;
  const swipe = (note) => { if (!swipes.has(note)) swipes.set(note, new Move(({ x }) => { note.style.transform = x ? `translateX(${x}px)` : ""; note.style.opacity = 1 - clamp(x / 380); }, { x: 0 }, "agil")); return swipes.get(note); };
  function dismiss(note, speed = 0) {
    swipe(note).go({ x: 400 }, { speed: { x: speed }, then: () => {
      const group = note.closest(".group");
      note.remove();
      if (!group) return;
      const left = $$(".note", group).length, more = $(".more", group);
      if (!left) group.remove(); else if (more) { if (left === 1) more.remove(); else $("span", more).textContent = `${left - 1} más de ${$("header b", group).textContent}`; group.classList.toggle("folded", left > 1 && group.classList.contains("folded")); }
      drawer.classList.toggle("is-empty", !$(".note", list));
    } });
  }
  function arrive() {
    const note = first[arrived++ % first.length].cloneNode(true);
    stage.dataset.unread = "si";
    if (state.enfoque === "si") { say("Enfoque lo ha guardado en Avisos, sin molestar"); return; }
    if (shownPanel === "avisos") hide();
    $(".arrivals").prepend(note);
    const fall = new Move(({ y, a, o }) => { note.style.transform = `translateY(${y}px) rotate(${a}deg)`; note.style.opacity = clamp(o); }, { y: FEATHER.y, a: FEATHER.sway, o: 0 }, "rebote");
    fall.paint(fall.at);
    fall.go({ y: 0, a: 0, o: 1 }, { speed: { a: -26 } });
    if (!still) setTimeout(() => { if (note.isConnected) dismiss(note); }, 6500);
  }
  function dragNote(event, note) {
    const start = at(event), move = swipe(note), from = move.at.x;
    let far = 0, last = { x: start.x, time: event.timeStamp }, speed = 0;
    follow(event, {
      move(point, next) { far = from + point.x - start.x; const x = far > 0 ? far : far * 0.2; speed = (point.x - last.x) / Math.max(next.timeStamp - last.time, 1) * 1000; last = { x: point.x, time: next.timeStamp }; move.at.x = move.to.x = x; move.speed.x = 0; move.paint(move.at); },
      end(_, kept) {
        const pile = note.closest(".group.folded");
        if (kept && pile && Math.abs(far) < 5) DO.unfold("", $(".more", pile));
        if (far > 130 || (far > 30 && speed > 500)) dismiss(note, speed); else move.go({ x: 0 });
      },
    });
  }

  // ---------------------------------------------------------------- widgets
  const widgets = Object.fromEntries($$("[data-widget]").map((el) => [el.dataset.widget, { el, move: new Move(({ x, y }) => { el.style.transform = `translate(${x}px, ${y}px)`; }, { x: 0, y: 0 }, "agil"), touched: false }]));
  function placeWidgets() {
    const spots = { calendario: [W - 372, 58], uriel: [W - 372, 246], musica: [W - 192, 246] };
    for (const [name, widget] of Object.entries(widgets)) if (!widget.touched) widget.move.go({ x: spots[name][0], y: spots[name][1] }, { now: true });
  }
  function dragWidget(event, widget) {
    const start = at(event), from = { ...widget.move.at };
    let moved = false;
    follow(event, {
      move(point) {
        if (!moved && Math.hypot(point.x - start.x, point.y - start.y) < 5) return;
        moved = widget.touched = true;
        widget.el.classList.add("held");
        for (const key of ["x", "y"]) { widget.move.at[key] = widget.move.to[key] = from[key] + point[key] - start[key]; widget.move.speed[key] = 0; }
        widget.move.paint(widget.move.at);
      },
      end() {
        widget.el.classList.remove("held");
        const { offsetWidth: w, offsetHeight: h } = widget.el, snap = (value, base) => Math.round((value - base) / 18) * 18 + base;
        if (moved) widget.move.go({ x: snap(clamp(widget.move.at.x, 28, W - w - 28), W - 372), y: snap(clamp(widget.move.at.y, 58, H - h - 100), 58) });
        else if (widget.el.dataset.widget === "uriel") ask("");
      },
    });
  }

  // ---------------------------------------------------------------- the welcome of a new computer
  const steps = $$(".step"), dots = $$(".dots i");
  let step = 0;
  function goStep(to) {
    const way = Math.sign(to - step) || 1, next = steps[to];
    step = to;
    steps.forEach((section) => { section.hidden = section !== next; });
    dots.forEach((dot, i) => dot.classList.toggle("now", i === to));
    $('[data-do="back"]').disabled = to === 0;
    $('[data-do="next"]').textContent = to === steps.length - 1 ? "Empezar" : "Seguir";
    const enter = new Move(({ x, o }) => { next.style.transform = `translateX(${x}px)`; next.style.opacity = clamp(o); }, { x: 26 * way, o: 0 });
    enter.paint(enter.at);
    enter.go({ x: 0, o: 1 });
  }
  function begin() { hide(); setTimeout(() => reset(false), still ? 0 : 120); say("Todo listo"); }

  // ---------------------------------------------------------------- the moments of the page
  function clear() { closeMenu(); if (general) overview(false); hide(); hidePeek(); leaveDock(); }
  // A new computer has nothing yet: the bars and the widgets wait outside, where the keyboard cannot reach them either.
  function fresh(on) { stage.dataset.new = on ? "si" : "no"; for (const piece of [bar, dock, $(".widgets"), $(".handle")]) piece.inert = on; }
  function reset(now = true) {
    fresh(false);
    clear();
    for (const win of windows.values()) if (win.open) close(win, { now: true });
    order = []; space = 0; near = false;
    slide.go({ n: 0 }, { now: true });
    for (const widget of Object.values(widgets)) widget.touched = false;
    placeWidgets();
    list.innerHTML = saved;
    drawer.classList.remove("is-empty");
    open("foto", { n: 1, now: true });
    ["navegador", "notas", "arca"].forEach((key, i) => { if (now) open(key, { now }); else setTimeout(() => open(key), i * 70); });
  }
  const MOMENTS = {
    escritorio() { reset(); },
    cenit() { clear(); if (!active || active.key !== "arca") open("arca"); const host = $('.appmenus[data-menus="arca"] .menu[data-of]:not([aria-label="Arca"])').parentElement; openMenu(host); nest(lines(menu)[4], true); },
    nimbo() { clear(); near = true; settleDock(); lensAt = dockBases[6]; lens.go({ p: 1 }); if (!still) waiting = setTimeout(leaveDock, 4000); },
    lux() { clear(); openLux(still ? "au" : ""); },
    mosaicos() { clear(); if (!active) open("arca"); placesFor(active); },
    cambiar() { clear(); switcher(); },
    general() { clear(); overview(true); },
    control() { clear(); show("control"); },
    avisos() { clear(); show("avisos"); stage.dataset.unread = "no"; },
    bienvenida() {
      clear();
      for (const win of [...order]) close(win, { now: true });
      fresh(true);
      show("bienvenida");
      goStep(0);
    },
  };
  const LOOK = { cenit: 0, mosaicos: 0, escritorio: 0, control: 1, avisos: 1 };
  function go(name, toggle = false) {
    if (!MOMENTS[name]) return;
    if (toggle && shownPanel === name) { hide(); return; }
    if (stage.dataset.new === "si" && name !== "bienvenida") reset();
    MOMENTS[name]();
    const row = $(".moments");
    for (const button of $$(".moment")) {
      button.setAttribute("aria-current", String(button.dataset.go === name));
      if (button.dataset.go === name) row.scrollLeft = button.offsetLeft - row.offsetLeft - (row.clientWidth - button.offsetWidth) / 2;     // on a phone the row is longer than the screen
    }
    for (const note of $$("[data-note]")) note.hidden = note.dataset.note !== name;
    $(".extra").hidden = name !== "avisos";
    const spare = view.scrollWidth - view.clientWidth;
    if (spare > 0) view.scrollTo({ left: spare * (LOOK[name] ?? 0.5), behavior: still || calm() ? "auto" : "smooth" });
  }
  // The row of moments is under the screen: after choosing one, the screen comes back into view, and the row too if both fit.
  const LOW = ["nimbo", "cambiar", "bienvenida"];     // what they show is not at the top
  function face(name) {
    const top = view.getBoundingClientRect().top - 8, bottom = $(".moments").getBoundingClientRect().bottom + 12 - innerHeight;
    const by = bottom <= top ? clamp(0, bottom, top) : LOW.includes(name) ? bottom : top;
    if (by) scrollBy({ top: by, behavior: still || calm() ? "auto" : "smooth" });
  }
  const DO = {
    go: (value) => go(value, true), app: (key) => { hide(); open(key); }, ask: (text) => { if (shownPanel === "uriel" && !text) hide(); else ask(text || ""); }, say: (text) => say(text),
    sample: (_, button) => say(`«${(button.getAttribute("aria-label") || button.firstChild?.data || button.textContent).trim()}» no hace nada en el prototipo`),
    min: () => minimise(active), max: () => enlarge(active), close: () => close(active), space: () => { const win = active; if (!win) return; win.space = 1 - win.space; win.paint(); arrange(); say(`Está en el Escritorio ${win.space + 1}`); },
    zone: (name) => (name === "todo" ? tile(active, FULL) : name === "centro" ? centre(active) : tile(active, HALVES[name])),
    pin: (_, button) => { if (!active) return; active.pinned = !active.pinned; for (const item of $$('[data-do="pin"]')) item.setAttribute(item.matches(".it") ? "aria-checked" : "aria-pressed", String(active.pinned)); arrange(); if (button.matches(".it")) say(active.pinned ? "Se queda siempre encima" : "Ya no está siempre encima"); },
    dock: () => { near = true; settleDock(); }, trash: () => say("La papelera está vacía"),
    pile: () => { if (shownPanel === "pile") { hide(); return; } show("pile"); panels.pile.style.left = `${spot("descargas").x}px`; },
    tab: () => ask(field.value.trim()), hush: () => hide(), dismiss: (_, button) => dismiss(button.closest(".note")), clear: () => $$(".note", list).forEach((note, i) => setTimeout(() => dismiss(note), i * 40)),
    unfold: (_, button) => { const group = button.parentElement, folded = group.classList.toggle("folded"); button.setAttribute("aria-expanded", String(!folded)); $("span", button).textContent = folded ? `${$$(".note", group).length - 1} más de ${$("header b", group).textContent}` : "Juntar"; },
    play: (_, button) => { const [pause, start] = button.children; [pause.hidden, start.hidden] = [start.hidden, pause.hidden]; button.setAttribute("aria-label", pause.hidden ? "Reproducir" : "Pausar"); },
    photo: () => { for (const input of $$("[data-photo]")) { input.value = 0; photo(input); } }, arrive, back: () => goStep(Math.max(step - 1, 0)), next: () => (step === steps.length - 1 ? begin() : goStep(step + 1)),
    switch: (_, button) => button.setAttribute("aria-checked", String(button.getAttribute("aria-checked") !== "true")), gesture: (key) => play(key),
  };
  function photo(input) { input.closest(".win").style.setProperty(`--photo-${input.dataset.photo}`, 1 + Number(input.value) / 100); input.closest(".adjust").querySelector("output").textContent = input.value > 0 ? `+${input.value}` : input.value; }

  // ---------------------------------------------------------------- what the person does
  document.addEventListener("click", (event) => {
    const button = event.target.closest("button");
    if (!button || button.closest(".thumb")) return;
    const { do: action, arg = "", set: name, value, go: moment, light: which, pick, layout, zone } = button.dataset;
    if (moment) { go(moment); face(moment); return; }
    if (name) set(name, value);
    if (pick) {
      for (const other of $$(`[data-pick="${pick}"]`)) other.setAttribute("aria-checked", String(other === button));
      if (pick === "perfil") person(value); else if (pick === "aspecto") set("tema", value);
    }
    if (which) { const win = windows.get(button.closest(".win").dataset.win); raise(win); if (which === "close") close(win); else if (which === "min") minimise(win); else { hide(); enlarge(win); } return; }
    if (layout) { const zones = data.layouts[layout], win = active; hide(); tile(win, zones[zone]); fill(zones, [win]); return; }
    if (button.matches(".mi")) { if (button.getAttribute("aria-expanded") === "true") closeMenu(); else openMenu(button.parentElement, event.detail === 0); return; }
    if (button.matches(".menu .it")) { if (button.matches("[aria-haspopup]")) { nest(button, true); return; } closeMenu(); }
    if (button.matches(".dapp")) { clearTimeout(waiting); hidePeek(); }     // its preview waits for the next visit
    if (action) DO[action](arg, button);
  });
  stage.addEventListener("pointerdown", (event) => {
    if (event.button) return;
    const { target: hit } = event, el = hit.closest(".windows > .win"), win = el && windows.get(el.dataset.win), panel = panels[shownPanel];
    if (menu && !hit.closest(".cenit")) closeMenu();
    if (general && win) { event.preventDefault(); overview(false, win); return; }
    if (general && !hit.closest(".spaces, .cenit")) { overview(false); return; }
    const answers = panel?.contains(hit) && !(shownPanel === "bienvenida" && !hit.closest(".wcard"));
    if (shownPanel && !answers && shownPanel !== "bienvenida" && !hit.closest(".status, .dockbar, .toast")) hide();
    const note = hit.closest(".note"), widget = hit.closest("[data-widget]");
    if (note && !hit.closest("button")) { dragNote(event, note); return; }
    const side = general || hit.closest("[data-panel], .cenit, .dockbar, .arrivals") ? null : edgeAt(at(event));
    if (side) { event.preventDefault(); if (side.win !== active) raise(side.win); resizeWindow(event, side.win, side); return; }
    if (widget) { dragWidget(event, widgets[widget.dataset.widget]); return; }
    if (!win || panel?.contains(hit)) return;
    if (win !== active) raise(win);
    if (hit.closest("button, input, .paper")) return;
    if (hit.closest(".grip, .toolbar, .side")) { event.preventDefault(); dragWindow(event, win); }
  });
  stage.addEventListener("dblclick", (event) => { const el = event.target.closest(".windows > .win"); if (el && event.target.closest(".grip, .toolbar") && !event.target.closest("button")) enlarge(windows.get(el.dataset.win)); });
  let resting = 0;
  stage.addEventListener("pointermove", (event) => {
    if (event.pointerType === "touch") return;
    const point = at(event), hit = event.target, over = hit.closest(".dockbar");
    if (event.buttons) return;
    if (over && !shownPanel) overDock(point); else if (lens.to.p) leaveDock();
    if (point.y > H - 6 && !near) { near = true; settleDock(); }
    if (near && point.y < H - 112 && !hit.closest(".peek")) { near = false; settleDock(); }
    if (peeked && !over && !hit.closest(".peek") && point.y < H - 260) hidePeek();
    const el = hit.closest(".windows > .win"), win = el && windows.get(el.dataset.win);
    const side = general || hit.closest("[data-panel], .cenit, .dockbar, .arrivals") ? null : edgeAt(point);
    stage.style.cursor = !side ? "" : side.x && side.y ? (side.x === side.y ? "nwse-resize" : "nesw-resize") : side.x ? "ew-resize" : "ns-resize";
    // Resting on the blue light offers the places; going elsewhere puts them away.
    const blue = hit.closest(".tl.max");
    if (blue && !resting && shownPanel !== "places") resting = setTimeout(() => { resting = 0; placesFor(win); }, 380);
    if (!blue && resting) { clearTimeout(resting); resting = 0; }
    const line = hit.closest(".menu .it"), title = hit.closest(".mi");
    if (menu && line && line !== document.activeElement) { line.focus({ preventScroll: true }); nest(line, true); }
    if (menu && title && title.getAttribute("aria-expanded") !== "true") openMenu(title.parentElement);
  });
  stage.addEventListener("pointerleave", () => { leaveDock(); clearTimeout(resting); resting = 0; });
  let held = 0;
  stage.addEventListener("touchstart", (event) => { const blue = event.target.closest(".tl.max"); if (blue) held = setTimeout(() => placesFor(windows.get(blue.closest(".win").dataset.win)), 420); }, { passive: true });
  for (const name of ["touchend", "touchcancel"]) stage.addEventListener(name, () => clearTimeout(held), { passive: true });
  document.addEventListener("input", (event) => {
    const { target: input } = event;
    if (input === field) search();
    else if (input.dataset.slide) slider(input.dataset.slide, input.value);
    else if (input.dataset.photo) photo(input);
    else if (input.matches("[data-who]")) $("[data-initial]").textContent = (input.value.trim()[0] || "A").toUpperCase();
    else if (input.closest(".hours")) paintSky();
  });
  const KEYS = { l: "lux", t: "cambiar", o: "general", c: "control", n: "avisos" };
  document.addEventListener("keydown", (event) => {
    const { key, target: hit } = event, writing = hit.closest?.("input:not([type=range]), [contenteditable]");
    const done = () => { event.preventDefault(); event.stopPropagation(); };
    if (key === "Escape") { if (menu) closeMenu(true); else if (general) overview(false); else if (shownPanel === "bienvenida") begin(); else hide(); return; }
    if (hit === field && luxKey(event)) { done(); return; }
    if (hit.closest?.(".mhost") && menuKey(event)) { done(); return; }
    if (shownPanel === "cambiar") {
      const move = { ArrowRight: 1, ArrowLeft: -1, Tab: event.shiftKey ? -1 : 1, t: 1 }[key];
      if (move) { switcher(move); done(); return; }
      if (key === "Enter") { land(); done(); return; }
    }
    if (hit.matches?.('[role="radio"]') && /^Arrow/.test(key)) {
      const all = $$(`[data-pick="${hit.dataset.pick}"]`), next = all[(all.indexOf(hit) + (/Right|Down/.test(key) ? 1 : -1) + all.length) % all.length];
      next.focus(); next.click(); done(); return;
    }
    if (hit.matches?.(".slab") && /^Arrow/.test(key)) { nudge(/Right|Down/.test(key) ? 0.04 : -0.04, /Up|Down/.test(key)); done(); return; }
    if (writing || event.ctrlKey || event.metaKey || event.altKey || shownPanel === "bienvenida") return;
    if (KEYS[key.toLowerCase()]) { done(); go(KEYS[key.toLowerCase()], true); }
  });

  // ---------------------------------------------------------------- Éter, in the page: the gestures and the glass that adapts
  const demo = (key) => $(`[data-gesture="${key}"]`), playing = new Map();
  function play(key) {
    const card = demo(key), piece = (query) => $(query, card), cancel = playing.get(key);
    if (cancel) cancel();
    let stopped = false;
    playing.set(key, () => { stopped = true; });
    const later = (ms, then) => setTimeout(() => { if (!stopped) then(); }, ms / rate);
    const fade = (el) => { el.style.transition = "none"; el.style.opacity = 0; void el.offsetWidth; el.style.transition = "opacity 150ms"; el.style.opacity = 1; };
    if (key === "ascension") {
      if (calm()) { fade(piece(".dwin")); return; }
      const move = new Move(({ r }) => { piece(".dwin").style.cssText = `opacity:${clamp(r * 1.8)};transform:translateY(${(1 - r) * RISE.y}px) scale(${mix(RISE.from, 1, r)})`; }, { r: 0 });
      move.paint(move.at); later(180, () => move.go({ r: 1 }));
    }
    if (key === "pluma") {
      if (calm()) { fade(piece(".dnote")); return; }
      const move = new Move(({ y, a, o }) => { piece(".dnote").style.cssText = `opacity:${clamp(o)};transform:translateY(${y}px) rotate(${a}deg)`; }, { y: FEATHER.y, a: FEATHER.sway, o: 0 }, "rebote");
      move.paint(move.at); later(180, () => move.go({ y: 0, a: 0, o: 1 }, { speed: { a: -26 } }));
    }
    if (key === "halo") { card.classList.remove("plays"); later(180, () => card.classList.add("plays")); later(1500, () => card.classList.remove("plays")); }
    if (key === "respiracion") {
      const period = motion("signature-respiracion-period"), most = motion("signature-respiracion-scale-max"), orb = piece(".dorb");
      let time = 0;
      const breath = { step(dt) { time += dt * 1000; const part = 0.5 - 0.5 * Math.cos(2 * Math.PI * time / period); orb.style.transform = `scale(${1 + (most - 1) * part})`; orb.style.filter = `brightness(${1 + part * 0.35})`; if (stopped || time >= period * 2) { running.delete(breath); orb.style.cssText = ""; } } };
      run(breath);
    }
    if (key === "rayo") {
      const small = piece(".dwin"), ray = piece(".dray"), icon = piece(".ic");
      if (calm()) { small.style.transition = "opacity 150ms"; small.style.opacity = 0; later(900, () => { small.style.opacity = 1; }); return; }
      let part = 0, way = 1;
      const beam = { step(dt) {
        part = clamp(part + way * dt * 1000 / RAY.time);
        const p = RAY.ease(part), top = mix(26, 126, clamp((p - 0.4) / 0.6) ** 1.4), bottom = mix(114, 142, clamp(p / 0.62));
        small.style.cssText = `transform:scaleX(${Math.max((1 - clamp(p / 0.45)) ** 1.5, 0.004)});opacity:${1 - clamp((p - 0.22) / 0.24)}`;
        ray.style.cssText = `top:${top}px;height:${Math.max(bottom - top, 2)}px;opacity:${clamp((p - 0.06) / 0.2) * (1 - clamp((p - 0.88) / 0.12))}`;
        icon.style.filter = `brightness(${1 + clamp((p - 0.8) / 0.2) * 0.6})`;
        if (stopped) running.delete(beam);
        else if (part === 1 && way > 0) { way = -1; running.delete(beam); later(700, () => run(beam)); } else if (part === 0 && way < 0) { running.delete(beam); small.style.cssText = ray.style.cssText = icon.style.filter = ""; icon.style.cssText = "--s:34px"; }
      } };
      run(beam);
    }
  }
  const pane = $(".pane"), slab = $(".slab"), slabAt = { x: 0.16, y: 0.42 };
  const linear = (value) => (value <= 0.04045 ? value / 12.92 : ((value + 0.055) / 1.055) ** 2.4), bright = (rgb) => 0.2126 * linear(rgb[0] / 255) + 0.7152 * linear(rgb[1] / 255) + 0.0722 * linear(rgb[2] / 255);
  const contrast = (a, b) => { const [high, low] = [bright(a), bright(b)].sort((one, two) => two - one); return (high + 0.05) / (low + 0.05); };
  // How much tint this glass needs so that its text reads at 4.5 to 1 over the worst part of what is behind it.
  function glassNeeds() {
    const night = body.classList.contains("theme-noche"), { columns, rows, dia, noche } = data.light, grid = night ? noche : dia, room = { w: pane.clientWidth, h: pane.clientHeight };
    if (!room.w) return;
    const left = slabAt.x * (room.w - slab.offsetWidth), top = slabAt.y * (room.h - slab.offsetHeight), cover = Math.max(room.w / 16, room.h / 9), off = { x: (cover * 16 - room.w) / 2, y: (cover * 9 - room.h) / 2 };
    slab.style.transform = `translate(${left}px, ${top}px)`;
    slab.setAttribute("aria-valuenow", Math.round(slabAt.x * 100));
    const paper = night ? [16, 18, 40] : [250, 248, 244], ink = night ? [244, 242, 250] : [22, 24, 31], cells = [], cell = { w: cover * 16 / columns, h: cover * 9 / rows };
    for (let row = Math.floor((top + off.y) / cell.h); row <= Math.floor((top + off.y + slab.offsetHeight - 1) / cell.h); row++) {
      for (let column = Math.floor((left + off.x) / cell.w); column <= Math.floor((left + off.x + slab.offsetWidth - 1) / cell.w); column++) {
        const start = (clamp(row, 0, rows - 1) * columns + clamp(column, 0, columns - 1)) * 6;
        cells.push([0, 2, 4].map((shift) => parseInt(grid.slice(start + shift, start + shift + 2), 16)));
      }
    }
    const worst = (tint) => Math.min(...cells.map((back) => contrast(ink, back.map((value, i) => value * (1 - tint) + paper[i] * tint))));
    let tint = { cristal: 0.14, velo: 0.86, solido: 1 }[state.material];
    while (tint < 1 && worst(tint) < 4.6) tint = Math.min(tint + 0.01, 1);
    slab.style.background = `rgb(${paper.join(" ")} / ${tint.toFixed(2)})`;
    $("[data-tint]").textContent = `${Math.round(tint * 100)} %`;
    $("[data-contrast]").textContent = `${(Math.floor(worst(tint) * 10) / 10).toLocaleString("es-ES")} a 1`;
  }
  function nudge(by, vertical) { const key = vertical ? "y" : "x"; slabAt[key] = clamp(slabAt[key] + by); glassNeeds(); }
  slab.addEventListener("pointerdown", (event) => {
    const start = { x: event.clientX, y: event.clientY }, from = { ...slabAt };
    slab.setPointerCapture(event.pointerId);
    slab.onpointermove = (next) => { slabAt.x = clamp(from.x + (next.clientX - start.x) / Math.max(pane.clientWidth - slab.offsetWidth, 1)); slabAt.y = clamp(from.y + (next.clientY - start.y) / Math.max(pane.clientHeight - slab.offsetHeight, 1)); glassNeeds(); };
    slab.onpointerup = slab.onpointercancel = () => { slab.onpointermove = null; };
  });

  // ---------------------------------------------------------------- start
  const asked = decodeURIComponent(location.hash.slice(1)).split(",").filter(Boolean);
  still = asked.includes("foto");
  body.classList.toggle("still", still);
  if (asked.includes("calma") || matchMedia("(prefers-reduced-motion: reduce)").matches) state.calma = "si";
  if (asked.includes("lento")) state.calma = "lento";
  if (matchMedia("(prefers-reduced-transparency: reduce)").matches) state.material = "solido";
  for (const name of ["noche", "aurora"]) if (asked.includes(name)) state.tema = name;
  for (const name of ["velo", "solido"]) if (asked.includes(name)) state.material = name;
  const minutes = asked.map((word) => /^(\d{1,2})[.:](\d{2})$/.exec(word)).find(Boolean);
  if (minutes) $("input", hours).value = Number(minutes[1]) * 60 + Number(minutes[2]);
  for (const [name, value] of Object.entries(state)) set(name, value);
  slider("brillo", 100); slider("volumen", 48);
  person(asked.includes("windows") ? "win" : "mac");
  stage.dataset.unread = "si";
  fit();
  reset();
  new ResizeObserver(() => { fit(); glassNeeds(); }).observe(view);
  go(asked.find((word) => MOMENTS[word]) || "escritorio");
  const seen = new IntersectionObserver((entries) => entries.forEach(({ isIntersecting, target: card }) => { if (isIntersecting) { seen.unobserve(card); if (!still && !calm()) play(card.dataset.gesture); } }), { threshold: 0.6 });
  $$("[data-gesture]:not(.wide)").forEach((card) => seen.observe(card));
  document.fonts?.ready.then(() => { dockBases = []; measureDock(); });
})();
