/* Eigene Auswahlmenüs und Zahlenfelder statt der grauen Listen des Systems. Wird direkt nach dem Hauptskript geladen.

   Jedes <select> bleibt unsichtbar bestehen und hält weiter den Wert: $("voice").value lesen und setzen, onchange und
   fill() gehen wie gewohnt. Davor steht ein Knopf, der das Menü öffnet. Ein neues <select> im HTML braucht nichts weiter.
   Für Zusätze (Beschreibung, Gruppen, Suche, Anhören) gibt es unten in MENUS einen Eintrag mit der Id. */
(() => {
  /* row(wert, text) -> {label, sub, tag, icon, group, find, play}; alles freiwillig
       label  Text im Feld und im Menü      sub   kurze Beschreibung daneben    tag   kleiner Hinweis rechts
       short  kürzerer Text nur im Feld     find  zusätzliche Suchwörter        play  Adresse einer Hörprobe, null = noch nicht ladbar */
  const plain = (subs, short = {}) => ({ row: (v, t) => ({ label: t, sub: subs[v], short: short[v] }) });
  const language = {
    search: "Sprache suchen", groups: ["", "Stimme geladen", "Stimme noch nicht geladen"],
    row: (v, t) => {
      if (!v || !OPT) return { label: t, group: "" };
      const name = OPT.languages[v], native = OPT.native[v];
      return { label: name, sub: native && native !== name ? native : "", find: v === "en" ? "en Englisch" : v, group: langReady(v) ? "Stimme geladen" : "Stimme noch nicht geladen" };
    },
  };
  const voiceMenu = (lang, speed) => ({
    groups: ["Frauen", "Männer"], foot: "Pfeil rechts: Stimme anhören",
    row: (v, t) => {
        const x = OPT && OPT.voice_info[v];
        if (!x) return { label: t };
        const p = packageOf(v), sample = `/api/voice_sample?voice=${v}&lang=${$(lang).value}&speed=${(+$(speed).value || 1).toFixed(2)}`;
        return { label: x.name, sub: x.note, group: x.gender === "f" ? "Frauen" : "Männer",
          tag: p.installed ? "geladen" : `nicht geladen, ${p.mb} MB`, ok: p.installed, play: p.installed ? sample : null };
      },
  });
  const MENUS = {
    lang: language, vlang: language, "tx-lang": language,
    profile: { row: (v, t) => ({ label: OPT?.profiles[v]?.name || t, tag: v }) },
    format: { row: (v, t) => {
      const [ratio, rest = ""] = v.split(" ("), [w, h] = ratio.split(":").map(Number), k = 15 / Math.max(w, h);
      return { label: ratio, sub: rest.replace(")", ""), short: t,
        icon: `<svg class="i" viewBox="0 0 20 20"><rect x="${10 - w * k / 2}" y="${10 - h * k / 2}" width="${w * k}" height="${h * k}" rx="1.5"/></svg>` };
    } },
    quality: plain({ "720p": "kleinere Datei", "1080p": "Standard", "1440p": "schärfer, größere Datei" }, { "720p": "720p", "1080p": "1080p", "1440p": "1440p" }),
    parts: { row: (v, t) => v === "auto" ? { label: "Automatisch", sub: "passend zur Länge", short: "Auto" } : { label: t } },
    voice: voiceMenu("lang", "speed"),
  };

  /* Dieselben Menüs im Dialog des Planers (scheduler_ui.js) */
  Object.assign(MENUS, { "pe-lang": language, "pe-format": MENUS.format, "pe-quality": MENUS.quality, "pe-parts": MENUS.parts, "pe-prof": MENUS.profile,
    "pe-voice": voiceMenu("pe-lang", "pe-speed"), "sk-lang": language, "pe-pre": { row: (v, t) => window.planPresetRow?.(v) || { label: t } } });

  const css = document.createElement("style");
  css.textContent = `
.sel{position:relative;display:block;width:100%;min-width:0}.sel>select,.sel>datalist{display:none}
.selb{width:100%;min-height:36px;display:flex;align-items:center;gap:8px;padding:7px 10px;background:var(--bg);color:var(--ink);border:1px solid var(--line);border-radius:9px;font:inherit;text-align:left;cursor:pointer}
.selb:hover{border-color:var(--hov)}.selb[aria-expanded=true]{border-color:var(--acc)}.selb:disabled{opacity:.5;cursor:default}
.selb .t{flex:1;min-width:0;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}.selb .t i{font-style:normal;color:var(--mut);margin-left:7px}
.selb .c{width:12px;height:12px;color:var(--mut);transition:transform .15s}.selb[aria-expanded=true] .c{transform:rotate(180deg);color:var(--acc)}
.selb svg.i{color:var(--mut)}
.menu{position:fixed;z-index:40;display:flex;flex-direction:column;background:var(--pan2);border:1px solid var(--hov);border-radius:12px;box-shadow:0 14px 36px rgba(0,0,0,.55);overflow:hidden;font-size:15px}
.menu .q{display:flex;align-items:center;gap:8px;padding:9px 12px;border-bottom:1px solid var(--line);color:var(--mut);flex:none}
.menu .q input{all:unset;flex:1;min-width:0;color:var(--ink);font:inherit}.menu .q input::placeholder{color:var(--dim)}
.menu .l{overflow-y:auto;overscroll-behavior:contain;padding:5px;min-height:0;flex:1;scrollbar-width:thin;scrollbar-color:var(--hov) transparent}
.menu .g{font-size:11px;font-weight:600;letter-spacing:.06em;text-transform:uppercase;color:var(--mut);padding:9px 9px 4px;position:sticky;top:-5px;background:var(--pan2);z-index:1}
.menu .o{display:flex;align-items:center;gap:9px;min-height:36px;padding:4px 9px;border-radius:8px;cursor:pointer}
.menu .o.at{background:var(--line)}.menu .o[aria-selected=true]{color:var(--acc)}
.menu .o .n{white-space:nowrap}.menu .o .s{flex:1;min-width:0;font-size:13px;color:var(--mut);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.menu .o .k{font-size:12px;color:var(--mut);white-space:nowrap}.menu .o .k.ok{color:var(--ok)}
.menu .o .h{width:16px;height:16px;visibility:hidden}.menu .o[aria-selected=true] .h{visibility:visible}
.menu .o .p{all:unset;width:28px;height:28px;flex:none;display:flex;align-items:center;justify-content:center;border-radius:50%;border:1px solid var(--hov);color:var(--ink);cursor:pointer}
.menu .o .p svg{width:13px;height:13px}.menu .o button.p:hover,.menu .o .p.on{border-color:var(--acc);color:var(--acc)}.menu .o span.p{opacity:.35;cursor:inherit}
.menu .e,.menu .f{padding:9px 12px;font-size:12px;color:var(--mut)}.menu .f{border-top:1px solid var(--line);flex:none}
.num{display:flex;align-items:stretch;background:var(--bg);border:1px solid var(--line);border-radius:9px;min-height:36px;overflow:hidden}
.num:hover{border-color:var(--hov)}.num:focus-within{border-color:var(--acc)}
.num input[type=number]{flex:1;width:0;min-width:0;min-height:0;border:0;border-radius:0;background:none;text-align:center;padding:7px 2px;outline:0;-moz-appearance:textfield;appearance:textfield}
.num input::-webkit-inner-spin-button,.num input::-webkit-outer-spin-button{-webkit-appearance:none;margin:0}
.num button{all:unset;width:32px;flex:none;display:flex;align-items:center;justify-content:center;color:var(--mut);cursor:pointer;touch-action:manipulation}
.num button:hover{background:var(--pan2);color:var(--ink)}.num button:active{color:var(--acc)}.num svg{width:14px;height:14px}
.pick{position:relative}.pick input{padding-right:38px}.pick button{all:unset;position:absolute;right:1px;top:1px;bottom:1px;width:34px;display:flex;align-items:center;justify-content:center;color:var(--mut);cursor:pointer}.pick button:hover{color:var(--ink)}.pick svg{width:12px;height:12px}
@media (prefers-reduced-motion:reduce){.selb .c{transition:none}}`;
  document.head.append(css);

  const icon = (d, c = "") => `<svg class="i ${c}" viewBox="0 0 12 12" aria-hidden="true"><path d="${d}"/></svg>`;
  const DOWN = icon("M2.5 4.5 6 8l3.5-3.5", "c"), CHECK = icon("M2 6.5 4.8 9 10 3", "h");
  const PLAY = icon("M3.5 2 10 6l-6.5 4z"), PAUSE = icon("M4 2.5v7M8 2.5v7");
  const fold = s => String(s || "").normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase();
  let M = null, uid = 0;          // das offene Menü

  function close(focus) {
    if (!M) return;
    const m = M; M = null;
    m.box.remove(); m.btn.setAttribute("aria-expanded", "false"); m.btn.removeAttribute("aria-activedescendant"); m.btn.removeAttribute("aria-controls");
    if (focus) m.btn.focus({ preventScroll: true });
  }

  /* anchor: Feld, an dem das Menü hängt. conf: Eintrag aus MENUS. items: [{value, ...row}] */
  function open(btn, anchor, conf, items, value, pick) {
    close();
    const id = "menu" + ++uid, box = document.createElement("div");
    box.className = "menu"; box.dir = "ltr";
    box.innerHTML = (conf.search ? `<div class="q">${ICON("search")}<input type="text" placeholder="${esc(conf.search)}" aria-label="${esc(conf.search)}" role="combobox" aria-expanded="true" aria-autocomplete="list" aria-controls="${id}" autocomplete="off" spellcheck="false"></div>` : "") +
      `<div class="l" id="${id}" role="listbox"></div>` + (conf.foot && items.some(i => i.play) ? `<div class="f">${esc(conf.foot)}</div>` : "");
    M = { id, btn, anchor, box, conf, items, value, pick, shown: [], at: -1, list: box.querySelector(".l"), q: box.querySelector("input"), typed: "", typedAt: 0 };
    M.list.setAttribute("aria-label", btn.dataset.name || "Auswahl");
    btn.setAttribute("aria-expanded", "true"); btn.setAttribute("aria-controls", id);
    (btn.closest("dialog") || document.body).append(box);
    draw(); place(true);
    const cur = M.shown.findIndex(i => i.value === value);
    move(cur < 0 ? 0 : cur, "center");
    if (M.q) { M.q.oninput = () => { draw(); M.list.scrollTop = 0; move(0); }; M.q.onkeydown = keys; M.q.focus({ preventScroll: true }); }

    // Der Fokus bleibt im Feld, auch wenn man ins Menü klickt
    box.onmousedown = e => { if (e.target !== M?.q) e.preventDefault(); };
    box.onmousemove = e => { const o = e.target.closest(".o"); if (o && +o.dataset.i !== M.at) move(+o.dataset.i, null); };
    box.onclick = e => {
      const o = e.target.closest(".o"); if (!o) return;
      const b = e.target.closest("button.p"); b ? sample(+o.dataset.i) : choose(+o.dataset.i);
    };
  }

  function draw() {
    const words = fold(M.q && M.q.value).split(/\s+/).filter(Boolean), names = M.conf.groups || [""];
    const hit = M.items.filter(i => { const t = fold([i.label, i.sub, i.find].join(" ")); return words.every(w => t.includes(w)); });
    // Was mit dem Suchwort anfängt, steht vorn: „en“ findet zuerst Englisch und nicht Armenisch
    if (words.length) hit.sort((a, b) => fold(b.label).startsWith(words[0]) - fold(a.label).startsWith(words[0]));
    const groups = names.concat([...new Set(hit.map(i => i.group || ""))].filter(g => !names.includes(g)));
    M.shown = groups.flatMap(g => hit.filter(i => (i.group || "") === g));
    let n = 0;
    M.list.innerHTML = groups.map(g => {
      const part = hit.filter(i => (i.group || "") === g); if (!part.length) return "";
      return `<div role="group"${g ? ` aria-label="${esc(g)}"><div class="g" aria-hidden="true">${esc(g)}</div>` : ">"}` + part.map(i => {
        const k = n++;
        return `<div class="o" role="option" id="${M.id}-${k}" data-i="${k}" aria-selected="${i.value === M.value}">` +
          (i.play ? `<button class="p" tabindex="-1" data-src="${esc(i.play)}" title="Anhören" aria-label="${esc(i.label)} anhören">${PLAY}</button>` : i.play === null ? `<span class="p" title="Erst laden">${PLAY}</span>` : "") +
          `${i.icon || ""}<span class="n">${esc(i.label)}</span><span class="s">${esc(i.sub)}</span>` +
          (i.tag ? `<span class="k${i.ok ? " ok" : ""}">${esc(i.tag)}</span>` : "") + `${CHECK}</div>`;
      }).join("") + "</div>";
    }).join("") || '<div class="e" role="status">Nichts gefunden.</div>';
    marks();
  }

  function place(first) {
    const r = M.anchor.getBoundingClientRect(), gap = 6, edge = 10, W = document.documentElement.clientWidth, H = window.innerHeight, s = M.box.style;
    if (!first && (r.bottom < 0 || r.top > H || !r.width)) return close();
    if (first) {
      s.left = s.top = "0"; s.width = "max-content";
      M.w = Math.min(Math.max(r.width, Math.min(M.box.offsetWidth + 14, 400)), W - 2 * edge);
      s.width = M.w + "px"; M.h = Math.min(M.box.offsetHeight, 400);
    }
    const below = H - r.bottom - gap - edge, above = r.top - gap - edge;
    if (first) M.up = below < Math.min(M.h, 260) && above > below;
    // Feste Höhe, damit das Suchfeld beim Tippen nicht springt
    s.height = Math.max(90, Math.min(M.h, M.up ? above : below)) + "px";
    s.left = Math.max(edge, Math.min(r.left, W - edge - M.w)) + "px";
    s.top = M.up ? "auto" : r.bottom + gap + "px"; s.bottom = M.up ? H - r.top + gap + "px" : "auto";
  }

  function move(i, scroll = "nearest") {
    if (!M.shown.length) { M.at = -1; (M.q || M.btn).removeAttribute("aria-activedescendant"); return; }
    M.at = Math.max(0, Math.min(M.shown.length - 1, i));
    M.list.querySelectorAll(".o").forEach((o, k) => o.classList.toggle("at", k === M.at));
    const o = $(`${M.id}-${M.at}`);
    (M.q || M.btn).setAttribute("aria-activedescendant", o.id);
    if (!scroll) return;
    const l = M.list, a = o.getBoundingClientRect(), b = l.getBoundingClientRect();
    if (scroll === "center") {
      l.scrollTop += a.top - b.top - (l.clientHeight - a.height) / 2;
      const g = o.parentElement.getBoundingClientRect().top - b.top;   // knapp darunter beginnende Gruppe ganz nach oben, nichts halb abschneiden
      if (g > 0 && g < 70) l.scrollTop += g;
    }
    else if (M.at === 0) l.scrollTop = 0;
    else if (a.top < b.top + 32) l.scrollTop -= b.top + 32 - a.top;   // Platz für die Gruppenzeile, die oben stehen bleibt
    else if (a.bottom > b.bottom - 5) l.scrollTop += a.bottom - b.bottom + 5;
  }

  function choose(i) { const it = M.shown[i], pick = M.pick; if (!it) return; close(true); pick(it.value); }
  function sample(i) { const it = M.shown[i], o = $(`${M.id}-${i}`); if (it && it.play) play(it.play, o.querySelector("button.p")); }
  function marks() {
    if (!M) return;
    const on = !$("aud").paused && PLAYING;
    M.list.querySelectorAll("button.p").forEach(b => { const y = b.dataset.src === on; if (y !== b.classList.contains("on")) { b.classList.toggle("on", y); b.innerHTML = y ? PAUSE : PLAY; } });
  }
  ["play", "pause", "ended"].forEach(n => $("aud").addEventListener(n, marks));

  /* Tasten im offenen Menü, gleich ob der Fokus im Feld oder in der Suche steht */
  function keys(e) {
    if (!M || e.isComposing) return;
    const page = 8, k = e.key;
    if (k === "Escape") { e.stopPropagation(); close(true); }
    else if (k === "Tab") { close(true); return; }
    else if (k === "ArrowDown") move(M.at + 1);
    else if (k === "ArrowUp") e.altKey ? close(true) : move(M.at - 1);
    else if (k === "PageDown") move(M.at + page);
    else if (k === "PageUp") move(M.at - page);
    else if (k === "Enter" || (k === " " && !M.q)) choose(M.at);
    else if (M.q) return;
    else if (k === "Home") move(0);
    else if (k === "End") move(M.shown.length - 1);
    else if (k === "ArrowRight") sample(M.at);
    else if (k.length === 1 && !e.ctrlKey && !e.metaKey && !e.altKey) type(k);
    else return;
    e.preventDefault();
  }
  function type(c) {
    const now = Date.now(); M.typed = now - M.typedAt > 800 ? c : M.typed + c; M.typedAt = now;
    const t = fold(M.typed), n = M.shown.length, from = M.at + (t.length === 1 ? 1 : 0);
    for (let j = 0; j < n; j++) { const i = (from + j) % n; if (fold(M.shown[i].label).startsWith(t)) return move(i); }
  }

  document.addEventListener("pointerdown", e => { if (M && !M.box.contains(e.target) && !M.anchor.contains(e.target)) close(); }, true);
  document.addEventListener("scroll", e => { if (M && !M.box.contains(e.target)) place(); }, true);
  window.addEventListener("resize", () => M && place());
  window.addEventListener("hashchange", () => close());

  function labelOf(el) {
    const l = document.querySelector(`label[for="${el.id}"]`) || (el.closest("div") && [...el.closest("div").parentElement.querySelectorAll("label")].find(x => x.parentElement.contains(el)));
    if (l && !l.id) l.id = "lb-" + el.id;
    return l;
  }

  function dress(sel) {
    const conf = MENUS[sel.id] || {}, wrap = document.createElement("div"), btn = document.createElement("button"), label = labelOf(sel);
    const row = o => ({ label: o.text, ...(conf.row ? conf.row(o.value, o.text) : {}), value: o.value });
    wrap.className = "sel"; if (sel.style.width === "auto") wrap.style.width = "210px";
    sel.replaceWith(wrap); wrap.append(btn, sel);
    btn.type = "button"; btn.className = "selb"; btn.id = "sb-" + sel.id;
    btn.setAttribute("role", "combobox"); btn.setAttribute("aria-haspopup", "listbox"); btn.setAttribute("aria-expanded", "false");
    if (label) { btn.setAttribute("aria-labelledby", label.id); btn.dataset.name = label.textContent; label.addEventListener("click", e => { e.preventDefault(); btn.focus(); }); }

    let shown = null;
    const show = () => {
      const o = sel.selectedOptions[0], r = o ? row(o) : { label: "" };
      const html = `${r.icon || ""}<span class="t">${esc(r.short || r.label)}${conf.row && !r.short && r.sub ? `<i>${esc(r.sub)}</i>` : ""}</span>${DOWN}`;
      if (html !== shown) { btn.innerHTML = shown = html; btn.title = [r.label, r.sub].filter(Boolean).join(", "); }
      btn.disabled = sel.disabled;
    };
    // Setzt ein Skript den Wert (sel.value = …), zieht das Feld sofort mit
    const own = Object.getOwnPropertyDescriptor(HTMLSelectElement.prototype, "value");
    Object.defineProperty(sel, "value", { configurable: true, get() { return own.get.call(this); }, set(v) { own.set.call(this, v); show(); } });
    new MutationObserver(() => { if (M && M.btn === btn) close(true); show(); }).observe(sel, { childList: true, subtree: true, characterData: true, attributes: true, attributeFilter: ["disabled"] });
    sel.addEventListener("change", show);

    const toggle = () => M && M.btn === btn ? close(true) : open(btn, btn, conf, [...sel.options].map(row), sel.value, v => {
      if (v === sel.value) return;
      sel.value = v; sel.dispatchEvent(new Event("input", { bubbles: true })); sel.dispatchEvent(new Event("change", { bubbles: true }));
    });
    btn.onclick = toggle;
    btn.onkeydown = e => {
      if (M && M.btn === btn) return keys(e);
      if (["ArrowDown", "ArrowUp"].includes(e.key)) { e.preventDefault(); toggle(); }
      else if (e.key.length === 1 && e.key !== " " && !e.ctrlKey && !e.metaKey && !e.altKey) { e.preventDefault(); toggle(); if (M.q) { M.q.value = e.key; M.q.oninput(); } else type(e.key); }
    };
    show();
  }

  /* Zahlenfeld mit Minus und Plus. Gedrückt halten zählt weiter. */
  function number(inp) {
    const box = document.createElement("div"), name = labelOf(inp)?.textContent || "Wert";
    box.className = "num"; inp.replaceWith(box);
    const step = up => {
      if (inp.disabled) return;
      const before = inp.value; up ? inp.stepUp() : inp.stepDown();
      if (inp.value !== before) { inp.dispatchEvent(new Event("input", { bubbles: true })); inp.dispatchEvent(new Event("change", { bubbles: true })); }
    };
    const make = (up, d) => {
      const b = document.createElement("button"); let t;
      b.type = "button"; b.tabIndex = -1; b.innerHTML = icon(d); b.setAttribute("aria-label", `${name} ${up ? "erhöhen" : "verringern"}`);
      const stop = () => clearTimeout(t), run = ms => { t = setTimeout(() => { step(up); run(70); }, ms); };
      b.onpointerdown = e => { if (e.button) return; e.preventDefault(); stop(); step(up); run(450); };
      b.onpointerup = b.onpointerleave = b.onpointercancel = stop;
      b.onclick = e => { if (!e.detail) step(up); };      // Klick ohne Maus, zum Beispiel vom Screenreader
      return b;
    };
    box.append(make(false, "M2.5 6h7"), inp, make(true, "M6 2.5v7M2.5 6h7"));
    inp.addEventListener("change", () => {               // von Hand getippt: in den erlaubten Bereich holen
      if (inp.value === "") return;
      const v = Math.min(+inp.max || Infinity, Math.max(+inp.min || -Infinity, +inp.value));
      if (v !== +inp.value) { inp.value = v; inp.dispatchEvent(new Event("input", { bubbles: true })); }
    });
  }

  /* Textfeld mit Vorschlägen (<input list>): Tippen bleibt frei, der Pfeil öffnet die Vorschläge im selben Menü */
  function suggest(inp) {
    const data = $(inp.getAttribute("list")), box = document.createElement("div"), btn = document.createElement("button");
    inp.removeAttribute("list"); box.className = "pick"; inp.replaceWith(box); box.append(inp, btn);
    btn.type = "button"; btn.innerHTML = DOWN; btn.dataset.name = labelOf(inp)?.textContent || "Vorschläge";
    btn.setAttribute("aria-label", btn.dataset.name + ": Vorschläge"); btn.setAttribute("aria-haspopup", "listbox"); btn.setAttribute("aria-expanded", "false");
    const show = () => { btn.hidden = !data.options.length; if (M && M.btn === btn) close(true); };
    new MutationObserver(show).observe(data, { childList: true }); show();
    btn.onclick = () => M && M.btn === btn ? close(true) : open(btn, box, {}, [...data.options].map(o => ({ value: o.value, label: o.value })), inp.value, v => { inp.value = v; inp.dispatchEvent(new Event("input", { bubbles: true })); });
    btn.onkeydown = e => { if (M && M.btn === btn) keys(e); };
  }

  /* Felder, die ein Skript später einfügt: danach window.dressFields(bereich) aufrufen. Schon umgebaute bleiben, wie sie sind. */
  window.dressFields = root => {
    root.querySelectorAll("select").forEach(x => x.closest(".sel") || dress(x));
    root.querySelectorAll("input[type=number]").forEach(x => x.closest(".num") || number(x));
    root.querySelectorAll("input[list]").forEach(suggest);
  };
  window.dressFields(document);
})();
