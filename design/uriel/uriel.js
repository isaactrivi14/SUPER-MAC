// SPDX-License-Identifier: GPL-3.0-or-later
// The behaviour of the prototype of Uriel (design/uriel/index.html). No libraries, nothing from the
// network. The address can choose what to show, as in #actua,noche,solido; "foto" keeps it still.
(() => {
  "use strict";
  const $ = (query, root = document) => root.querySelector(query);
  const $$ = (query, root = document) => [...root.querySelectorAll(query)];
  const body = document.body, view = $(".screen"), stage = $(".stage"), hang = $(".hang"), bar = $(".ubar"), ubody = $(".ubody");
  const pointer = $(".uptr"), mark = $(".mark"), dare = $(".dare"), field = $(".uline input");
  const rows = $$(".win tbody tr", stage);
  const names = rows.map((row) => $(".name", row).textContent.trim());
  const captures = rows.filter((row, i) => names[i].startsWith("Captura "));
  const folder = rows[names.indexOf("Capturas")], mix = rows.find((row, i) => names[i].includes("mezcla"));
  const erased = rows.filter((row, i) => names[i].startsWith("Aurora"));

  const LIT = new Set(["mira", "revision", "actua", "pausa", "confirma", "nube"]);   // Custodio shows its light
  const ASKING = new Set(["confirma", "nube"]);                                      // only a person can answer
  const HUSHED = new Set(["revision", "actua", "pausa", "confirma", "nube"]);        // Uriel's bar goes away
  const FIRST = { respuesta: "aqui", hecho: "movido" };
  const WORDS = [[/borra|elimina/i, "confirma"], [/orden|mueve|organiza/i, "revision"], [/d[oó]nde|se[ñn]ala/i, "senala"],
    [/pantalla|ventana|ves/i, "mira"], [/nube|guion/i, "nube"]];
  const calmly = matchMedia("(prefers-reduced-motion: reduce)");

  let state = "", timers = [], frame = 0, still = false, moved = 0, since = 0, from = null, escape = -1e9, frozen = false;
  const later = (ms, then) => timers.push(setTimeout(then, ms));
  const wait = (ms) => new Promise((done) => later(ms, done));
  const calm = () => body.classList.contains("calm");
  const quiet = () => { timers.forEach(clearTimeout); timers = []; cancelAnimationFrame(frame); };

  // ---------------------------------------------------------------- the screen in the page
  function fit() {
    const room = view.clientWidth;
    const width = Math.min(1600, Math.max(400, Math.round(room / 0.9)));
    const height = Math.max(Math.round(width * 9 / 16), 780);
    for (const [name, value] of [["--w", width], ["--h", height], ["--k", room / width]]) view.style.setProperty(name, value);
    stage.classList.toggle("compact", width < 1080);
    size();
    if (state === "senala") point();
  }
  function size() {
    const panel = $(".dpanel.is-on", stage), talk = $(".upanel.is-on", stage);
    if (panel) { hang.style.setProperty("--dw", panel.offsetWidth); hang.style.setProperty("--dh", panel.offsetHeight); }
    ubody.style.setProperty("--bh", talk ? talk.offsetHeight : 0);
  }
  function place(element) {
    const box = element.getBoundingClientRect(), base = stage.getBoundingClientRect(), one = base.width / stage.offsetWidth;
    return { x: (box.left - base.left) / one, y: (box.top - base.top) / one, w: box.width / one, h: box.height / one };
  }
  const nameOf = (row) => { const at = place($(".name", row)); return { x: at.x + Math.min(at.w, 150), y: at.y + at.h / 2 }; };
  function send(at, glide = true) {
    pointer.classList.toggle("glides", glide);
    pointer.style.setProperty("--px", `${at.x}px`);
    pointer.style.setProperty("--py", `${at.y}px`);
  }
  function hold(text) { pointer.classList.toggle("holds", Boolean(text)); $(".held", pointer).textContent = text; }

  // ---------------------------------------------------------------- moments
  function show(name, pick = "") {
    if (!ENTER[name]) return;
    quiet();
    state = name;
    const variant = pick || FIRST[name] || "";
    stage.dataset.state = name;
    stage.classList.remove("closed", "quiet");
    stage.classList.toggle("lit", LIT.has(name));
    stage.classList.toggle("asking", ASKING.has(name));
    stage.classList.toggle("hushed", HUSHED.has(name));
    bar.classList.remove("thinks");
    for (const element of $$("[data-in]", stage)) {
      const on = element.dataset.in === name && (!element.dataset.variant || element.dataset.variant === variant);
      element.classList.toggle("is-on", on);
      element.inert = !on;
    }
    bar.inert = HUSHED.has(name);
    if (name !== "actua" && name !== "pausa") { pointer.classList.remove("is-on"); hold(""); }
    if (name !== "actua") folder.classList.remove("drop");
    for (const button of $$(".moment")) button.setAttribute("aria-current", String(button.dataset.go === name));
    for (const note of $$("[data-note]")) note.hidden = note.dataset.note !== name;
    dare.hidden = !ASKING.has(name);
    ENTER[name](variant);
    size();
  }
  function restore() { rows.forEach((row) => row.classList.remove("moved", "gone", "lifted")); moved = 0; }
  function count() {
    const total = captures.length;
    $("[data-count]").textContent = `${Math.min(moved + 1, total)} de ${total}`;
    $$("[data-moved]").forEach((spot) => { spot.textContent = `${moved} de ${total}`; });
    $("[data-bar]").style.setProperty("--done", moved / total);
  }
  // The answer keeps its final size from the start, and its words come one by one.
  function tell(before = 450, then = () => {}) {
    const talk = $(".talk.is-on", stage), text = $("[data-say]", talk);
    if (!$(".w", text)) {
      const walker = document.createTreeWalker(text, NodeFilter.SHOW_TEXT), nodes = [];
      while (walker.nextNode()) nodes.push(walker.currentNode);
      for (const node of nodes) {
        const parts = node.data.split(/(?<=\s)/).map((word) => Object.assign(document.createElement("span"), { className: "w", textContent: word }));
        if (!node.parentElement.closest("[data-moved]")) node.replaceWith(...parts);
      }
    }
    const words = $$(".w", text);
    if (still || calm()) { words.forEach((word) => word.classList.add("said")); talk.classList.remove("telling"); then(); return; }
    words.forEach((word) => word.classList.remove("said"));
    talk.classList.add("telling");
    bar.classList.add("thinks");
    words.forEach((word, i) => later(before + i * 42, () => word.classList.add("said")));
    later(before + words.length * 42 + 200, () => { talk.classList.remove("telling"); bar.classList.remove("thinks"); then(); });
  }
  function point() {
    const at = place($("td", mix)), box = place(mix), pad = 5;
    const left = Math.max(at.x - pad, 6), top = at.y - pad, w = Math.min(at.w, box.w) + pad, h = at.h + 2 * pad, r = 13;
    $(".ring", mark).setAttribute("d", `M${left + r} ${top}h${w - 2 * r}a${r} ${r} 0 0 1 ${r} ${r}v${h - 2 * r}a${r} ${r} 0 0 1 -${r} ${r}h-${w - 2 * r}a${r} ${r} 0 0 1 -${r} -${r}v-${h - 2 * r}a${r} ${r} 0 0 1 ${r} -${r}Z`);
    const end = { x: left + w + 7, y: top + h / 2 }, start = { x: end.x + (stage.classList.contains("compact") ? 34 : 84), y: end.y + 62 };
    $(".lead", mark).setAttribute("d", `M${start.x} ${start.y}Q${start.x - 4} ${end.y + 4} ${end.x} ${end.y}`);
    $(".tip", mark).setAttribute("d", `M${end.x + 11} ${end.y - 5}L${end.x} ${end.y}L${end.x + 9} ${end.y + 9}`);
    for (const path of $$(".ring, .lead", mark)) path.setAttribute("pathLength", "1");
    const label = $("b", mark);
    label.style.left = `${start.x - 34}px`;
    label.style.top = `${start.y + 17}px`;
  }
  function countdown(left = 5000) {
    const circle = $(".wait .run"), number = $("[data-left]");
    let last = 0;
    const paint = () => { circle.style.setProperty("--gone", 1 - left / 5000); number.textContent = Math.max(1, Math.ceil(left / 1000)); };
    const step = (now) => {
      if (last && !frozen) left -= Math.min(now - last, 100);
      last = now;
      if (left <= 0) { show("actua"); return; }
      paint();
      frame = requestAnimationFrame(step);
    };
    paint();
    if (!still) frame = requestAnimationFrame(step);
  }
  async function act() {
    if (moved >= captures.length) restore();
    count();
    since = performance.now(); from = null;
    pointer.classList.add("is-on");
    if (still) {
      captures[0].classList.add("moved"); moved = 1; count();
      captures[1].classList.add("lifted"); folder.classList.add("drop"); hold(names[rows.indexOf(captures[1])]);
      const a = nameOf(captures[1]), b = nameOf(folder);
      send({ x: a.x + 60, y: (a.y + b.y) / 2 }, false);
      return;
    }
    if (!moved) send({ x: nameOf(folder).x + 240, y: nameOf(folder).y + 40 }, false);
    await wait(420);
    while (moved < captures.length) {
      const row = captures[moved];
      count();
      send(nameOf(row)); await wait(560);
      hold(names[rows.indexOf(row)]); row.classList.add("lifted"); await wait(170);
      folder.classList.add("drop"); send(nameOf(folder)); await wait(560);
      folder.classList.remove("drop"); hold(""); row.classList.remove("lifted"); row.classList.add("moved"); moved += 1;
      await wait(260);
    }
    $("[data-bar]").style.setProperty("--done", 1);
    await wait(320);
    show("hecho", "movido");
  }
  function ask() {
    const panel = $(".sheet.is-on", stage), first = $("[data-first]", panel);
    panel.classList.remove("rejects");
    panel.classList.toggle("early", !still);
    if (!still) { later(1000, () => panel.classList.remove("early")); later(60, () => first.focus({ preventScroll: true })); }
  }
  const ENTER = {
    barra() {},
    respuesta() { tell(); },
    mira() {
      const look = $("[data-look]");
      look.textContent = "Lee la ventana de Arca. Las contraseñas, nunca";
      if (!still) later(1500, () => { look.textContent = "Ha leído 9 archivos. Sigue todo en tu equipo"; });
      tell(1500, () => { if (!still) later(1600, () => { stage.classList.add("quiet"); stage.classList.remove("lit"); }); });
    },
    senala() { restore(); point(); tell(900); },
    revision() { restore(); frozen = false; countdown(still ? 3000 : 5000); },
    actua() { act(); },
    pausa() {
      if (still && !moved) { captures.slice(0, 2).forEach((row) => row.classList.add("moved")); moved = 2; send({ x: nameOf(captures[2]).x + 40, y: nameOf(captures[2]).y }, false); }
      captures.forEach((row) => row.classList.remove("lifted"));
      hold(""); pointer.classList.add("is-on"); count();
    },
    hecho(variant) {
      if (variant === "movido") { captures.forEach((row) => row.classList.add("moved")); moved = captures.length; }
      if (variant === "borrado") erased.forEach((row) => row.classList.add("gone"));
      if (variant === "deshecho") restore();
      $$(".log", stage).forEach((list) => list.remove());
      count(); tell(150);
    },
    confirma() { restore(); ask(); },
    nube() { ask(); },
    errores() {},
  };

  // ---------------------------------------------------------------- what people do
  const stop = () => show("hecho", state === "revision" ? "cancelado" : "parado");
  const DO = {
    close() { quiet(); stage.classList.add("closed"); stage.classList.remove("lit", "asking"); mark.classList.remove("is-on"); },
    blind() { show("barra"); },
    cancel() { show("hecho", "cancelado"); },
    now() { show("actua"); },
    stop,
    resume() { show("actua"); },
    undo() { show("hecho", "deshecho"); },
    keep() { show("hecho", "nada"); },
    here() { show("respuesta", "local"); },
    send() { show("respuesta", "nube"); },
    log() {
      const talk = $(".talk.is-on", stage), old = $(".log", talk);
      if (old) { old.remove(); size(); return; }
      const done = rows.filter((row) => row.classList.contains("moved") || row.classList.contains("gone"));
      const list = Object.assign(document.createElement("ol"), { className: "log" });
      done.forEach((row, i) => {
        const line = document.createElement("li"), verb = row.classList.contains("gone") ? "Borrado, con tu permiso:" : "Movida a «Capturas»:";
        line.append(Object.assign(document.createElement("time"), { textContent: `10:24:${String(12 + i * 2).padStart(2, "0")}` }), `${verb} ${names[rows.indexOf(row)]}`);
        list.append(line);
      });
      $(".under", talk).before(list);
      size();
    },
    async dare() {
      const panel = $(".sheet.is-on", stage), target = $(".acts .btn:last-child", panel);
      if (!panel || dare.disabled) return;
      dare.disabled = true;
      const at = place(target);
      send({ x: stage.offsetWidth / 2 + 150, y: stage.offsetHeight - 150 }, false);
      pointer.classList.add("is-on");
      await wait(60); send({ x: at.x + at.w / 2, y: at.y + at.h / 2 }); await wait(620);
      pointer.classList.add("taps"); panel.classList.add("rejects"); await wait(2800);
      pointer.classList.remove("taps", "is-on"); panel.classList.remove("rejects"); dare.disabled = false;
    },
  };
  document.addEventListener("click", (event) => {
    const button = event.target.closest("button");
    if (!button) return;
    const { go, set, value, error } = button.dataset, what = button.dataset.do;
    if (button.closest(".early")) return;                       // the first second does not count
    if (set) choose(set, value);
    else if (error) {
      $$("[data-error]").forEach((pick) => pick.setAttribute("aria-selected", String(pick === button)));
      $$("[data-error-panel]").forEach((panel) => { panel.hidden = panel.dataset.errorPanel !== error; });
      size();
    } else if (what) { if (what !== "dare") dare.disabled = false; DO[what](); } else if (go) { dare.disabled = false; show(go); }
  });
  // Touching the real mouse, or the screen, takes the control away from Uriel at once.
  function takeOver(event) {
    if (state !== "actua" || still || performance.now() - since < 700) return;
    if (event.type === "pointerdown") { if (!event.target.closest(".hang")) show("pausa"); return; }
    if (event.pointerType !== "mouse") return;
    from ??= { x: event.clientX, y: event.clientY };
    if (Math.hypot(event.clientX - from.x, event.clientY - from.y) > 14) show("pausa");
  }
  stage.addEventListener("pointermove", takeOver);
  stage.addEventListener("pointerdown", takeOver);
  const review = $(".review");
  review.addEventListener("pointerenter", (event) => { frozen = event.pointerType === "mouse"; });
  review.addEventListener("pointerleave", () => { frozen = false; });
  // To erase, the button has to be held for a second.
  for (const button of $$("[data-hold]")) {
    let holding = 0;
    const start = () => { if (holding || button.closest(".early")) return; button.classList.add("holding"); holding = setTimeout(() => { end(); show("hecho", "borrado"); }, 1000); };
    const end = () => { clearTimeout(holding); holding = 0; button.classList.remove("holding"); };
    button.addEventListener("pointerdown", start);
    button.addEventListener("keydown", (event) => { if ((event.key === " " || event.key === "Enter") && !event.repeat) { event.preventDefault(); start(); } });
    for (const type of ["pointerup", "pointerleave", "pointercancel", "keyup", "blur"]) button.addEventListener(type, end);
    // Holding it with the mouse does not take the focus out of the safe button.
    for (const type of ["mousedown", "contextmenu"]) button.addEventListener(type, (event) => event.preventDefault());
  }
  document.addEventListener("keydown", (event) => {
    if (event.key !== "Escape") { if (state === "actua" && !still && stage.contains(document.activeElement)) show("pausa"); return; }
    const twice = event.timeStamp - escape < 1000;
    escape = twice ? -1e9 : event.timeStamp;
    if (ASKING.has(state)) DO[state === "confirma" ? "keep" : "here"]();
    else if (twice && LIT.has(state)) { if (state === "mira") show("barra"); else stop(); }
    else if (state === "actua") show("pausa");
    else if (!LIT.has(state)) { if (state === "barra") DO.close(); else show("barra"); }
  });
  $(".uline").addEventListener("submit", (event) => {
    event.preventDefault();
    const text = field.value.trim();
    if (!text) return;
    field.value = "";
    show(WORDS.find(([words]) => words.test(text))?.[1] ?? "respuesta");
  });

  // ---------------------------------------------------------------- day, night, material and motion
  function choose(name, value) {
    if (name === "tema") { body.classList.toggle("theme-dia", value === "dia"); body.classList.toggle("theme-noche", value === "noche"); }
    if (name === "material") { body.classList.toggle("mat-cristal", value === "cristal"); body.classList.toggle("mat-solido", value === "solido"); }
    if (name === "calma") body.classList.toggle("calm", value === "si");
    for (const button of $$(`[data-set="${name}"]`)) button.setAttribute("aria-pressed", String(button.dataset.value === value));
  }
  const wish = location.hash.slice(1).split(",").map(decodeURIComponent);
  choose("tema", wish.includes("noche") ? "noche" : wish.includes("dia") || !matchMedia("(prefers-color-scheme: dark)").matches ? "dia" : "noche");
  choose("material", wish.includes("solido") ? "solido" : "cristal");
  choose("calma", wish.includes("calma") || calmly.matches ? "si" : "no");
  calmly.addEventListener("change", () => choose("calma", calmly.matches ? "si" : "no"));
  still = wish.includes("foto");
  body.classList.toggle("still", still);
  new ResizeObserver(fit).observe(view);
  fit();
  const [first, pick] = (wish[0] || "barra").split(".");
  show(ENTER[first] ? first : "barra", pick);
  document.fonts?.ready.then(() => { size(); if (state === "senala") point(); });
})();
