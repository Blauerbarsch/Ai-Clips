/* Seite „Planer“: Kalender (Tag oder Woche), Dialog zum Einplanen, Zeitfenster und Prüfungen. Server: rvf/scheduler.py
   window.planVideo(quelle) öffnet den Dialog, zum Beispiel mit {kind:"own", params:renderParams()} oder {kind:"preset", preset:id}.
   Alle Zeiten kommen und gehen als Ortszeit des PCs ("2026-12-24T02:00"). */
(() => {
  const HOUR = 42, DAYS = ["Mo", "Di", "Mi", "Do", "Fr", "Sa", "So"], EVERY = [0, 1, 2, 3, 4, 5, 6];
  const STATUS = { planned: ["Geplant", ""], waiting: ["Wartet", "warn"], running: ["Läuft gerade", "warn"], done: ["Fertig", "ok"], failed: ["Fertig, mit Fehlern", "bad"],
    cancelled: ["Abgebrochen", "off"], halted: ["Angehalten", "bad"], missed: ["Verpasst", "bad"], skipped: ["Übersprungen", "off"], paused: ["Pausiert", "off"] };
  const post = (a, b = {}) => api("/api/plan/" + a, b);
  const pad = n => String(n).padStart(2, "0");
  const day = d => `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;
  const date = s => { const [y, m, d] = s.slice(0, 10).split("-").map(Number); return new Date(y, m - 1, d); };   // Mitternacht hier, ohne Zeitzonen-Fehler
  const plus = (d, n) => new Date(d.getFullYear(), d.getMonth(), d.getDate() + n);
  const mins = s => +s.slice(11, 13) * 60 + +s.slice(14, 16);
  const hm = m => pad(Math.floor(m / 60)) + ":" + pad(m % 60);
  const weekday = d => (d.getDay() + 6) % 7;
  const nice = s => date(s).toLocaleDateString("de-DE", { weekday: "short", day: "numeric", month: "numeric" }) + " " + s.slice(11, 16);
  const long = m => m < 90 ? `${m} Min.` : `${(m / 60).toFixed(1).replace(".", ",").replace(",0", "")} Std.`;
  const toggle = (id, on, name) => `<button type="button" class="toggle ${on ? "on" : ""}" id="${id}" role="switch" aria-checked="${!!on}" aria-label="${esc(name)}"></button>`;

  document.head.append(Object.assign(document.createElement("style"), { textContent: `
.pl-bar{display:flex;align-items:center;gap:8px;margin:20px 0 12px;flex-wrap:wrap}.pl-bar h2{margin:0 6px;text-transform:none;letter-spacing:0;font-size:16px;color:var(--ink)}
.pl-cal{border:1px solid var(--line);border-radius:14px;background:var(--pan);overflow:auto;height:min(62vh,640px);scrollbar-width:thin;scrollbar-color:var(--hov) transparent}
.pl-in{min-width:var(--w)}.pl-head{display:grid;grid-template-columns:50px repeat(var(--n),1fr);position:sticky;top:0;z-index:4;background:var(--pan);border-bottom:1px solid var(--line)}
.pl-head div{padding:8px 4px;text-align:center;font-size:13px;color:var(--mut)}.pl-head b{color:var(--ink);font-weight:600}.pl-head .now b{color:var(--acc)}
.pl-body{display:grid;grid-template-columns:50px repeat(var(--n),1fr);position:relative;height:${24 * HOUR}px}
.pl-h{position:absolute;left:0;width:44px;text-align:right;font-size:11px;color:var(--mut);transform:translateY(-50%)}
.pl-col{position:relative;grid-row:1;border-left:1px solid var(--line);cursor:pointer;background:repeating-linear-gradient(var(--line) 0 1px,transparent 1px ${HOUR}px)}
.pl-shut{position:absolute;left:0;right:0;background:repeating-linear-gradient(135deg,rgba(0,0,0,.34) 0 6px,rgba(0,0,0,.2) 6px 12px);pointer-events:none}
.pl-now{position:absolute;left:0;right:0;height:2px;background:var(--bad);z-index:3;pointer-events:none}
.pl-ev{all:unset;box-sizing:border-box;position:absolute;overflow:hidden;border-radius:7px;padding:2px 6px;font-size:12px;line-height:1.35;cursor:pointer;color:var(--ink);background:var(--tileo);border:1px solid var(--acc);border-left-width:4px;z-index:2;touch-action:pan-x pan-y}
.pl-ev:hover{filter:brightness(1.25)}.pl-ev:focus-visible{outline:2px solid var(--acc);outline-offset:1px}
.pl-ev.one{white-space:nowrap;text-overflow:ellipsis}.pl-ev b{font-weight:650;margin-right:4px}.pl-ev.ok{border-color:var(--ok);background:#12281d}.pl-ev.warn{border-color:var(--warn);background:#2b2512}.pl-ev.bad{border-color:var(--bad);background:#301816}.pl-ev.off{border-color:var(--hov);background:var(--pan2);color:var(--mut)}
.pl-ev.later{border-style:dashed;opacity:.8}.pl-ev.drag{opacity:.85;z-index:9;pointer-events:none}
.pl-win{display:flex;align-items:center;gap:10px;flex-wrap:wrap;padding:10px 0;border-bottom:1px solid var(--line)}
.pl-days{display:flex;gap:4px;flex-wrap:wrap}.pl-days button{all:unset;box-sizing:border-box;cursor:pointer;min-width:34px;height:34px;display:flex;align-items:center;justify-content:center;border:1px solid var(--line);border-radius:9px;font-size:13px;color:var(--mut)}
.pl-days button:hover{border-color:var(--hov)}.pl-days button.on{border-color:var(--acc);color:var(--ink);background:var(--tileo)}.pl-days button:focus-visible,.pl-m button:focus-visible{outline:2px solid var(--acc)}
.pl-t{width:128px}.pl-t input{all:unset;flex:1;width:0;text-align:center;font:inherit}
.pl-opt{display:flex;align-items:center;gap:14px;padding:12px 0;border-bottom:1px solid var(--line)}.pl-opt:last-child{border:0;padding-bottom:0}.pl-opt .tx{flex:1;min-width:0}.pl-opt .hint{display:block}
.pl-m{display:grid;grid-template-columns:repeat(7,1fr);gap:2px;text-align:center;font-size:13px}.pl-m span{color:var(--dim);font-size:11px;padding:4px 0}
.pl-m button{all:unset;cursor:pointer;height:30px;border-radius:8px}.pl-m button:hover{background:var(--pan2)}.pl-m button.on{background:var(--acc);color:#17110b;font-weight:700}.pl-m button:disabled{color:var(--dim);opacity:.5;cursor:default;background:none}.pl-m button.today:not(.on){box-shadow:inset 0 0 0 1px var(--hov)}
.pl-dlg{max-width:680px;max-height:96vh;overflow:auto}.pl-dlg.wide{max-width:900px;width:calc(100vw - 32px)}.pl-cols{display:grid;grid-template-columns:minmax(0,1fr) 270px;gap:26px;margin-top:14px}.pl-cols label{margin-top:10px}.pl-when{display:grid;gap:14px;align-content:start}
.pl-warn{color:var(--warn);font-size:13px;margin:4px 0 0}
@media (max-width:760px){.pl-cols{grid-template-columns:minmax(0,1fr)}}` }));

  const page = $("pg-planer");
  page.innerHTML = `<div class="li" id="pl-top"><span class="dot" id="pl-dot"></span><div class="tx"><b id="pl-state" style="white-space:normal" role="status">Lade …</b><span class="hint" id="pl-sub" style="display:block"></span></div><button class="btn" id="pl-pause"></button></div>
   <div class="list" id="pl-missed" style="margin-top:12px" hidden></div>
   <div class="pl-bar"><button class="ib" id="pl-prev" aria-label="Zurück">‹</button><button class="btn" id="pl-today">Heute</button><button class="ib" id="pl-next" aria-label="Weiter">›</button><h2 id="pl-title"></h2><span class="sp"></span>
    <div class="seg" id="pl-mode" style="width:150px"><button data-n="1">Tag</button><button data-n="7">Woche</button></div><button class="btn pri" id="pl-new">${ICON("plus")}Neu planen</button></div>
   <div class="pl-cal" id="pl-cal" tabindex="-1"></div>
   <p class="hint">Freie Stelle anklicken: neu planen. Termin anklicken: ändern. Termin ziehen: verschieben.</p>
   <div class="folds" style="margin-top:20px"><div class="fold"><button class="fh" aria-expanded="false"><b>Wann darf gerendert werden?</b><em id="pl-s-win"></em></button><div class="fb" id="pl-wins"></div></div>
   <div class="fold"><button class="fh" aria-expanded="false"><b>Vor jedem Video prüfen</b><em id="pl-s-gpu"></em></button><div class="fb" id="pl-gpu"></div></div>
   <div class="fold"><button class="fh" aria-expanded="false"><b>Wenn der PC aus ist</b><em id="pl-s-off"></em></button><div class="fb" id="pl-off"></div></div></div>`;
  const dlg = document.createElement("dialog"); dlg.className = "pl-dlg"; document.body.append(dlg);
  const head = t => `<div style="display:flex;align-items:center;margin-bottom:10px"><b style="font-size:17px">${esc(t)}</b><span class="sp"></span><button type="button" class="ib" data-x aria-label="Schließen">${ICON("x")}</button></div>`;
  const show = (t, html) => { dlg.setAttribute("aria-label", t); dlg.innerHTML = head(t) + html; dlg.classList.toggle("wide", !!dlg.querySelector(".pl-form")); dlg.querySelector("[data-x]").onclick = () => dlg.close(); if (!dlg.open) dlg.showModal(); window.dressFields?.(dlg); };
  const act = async (a, b) => { try { await post(a, b); await load(); return true; } catch (e) { toast("Das ging nicht", e.message, "bad"); return false; } };

  let P = null, SEEN = "", SET = "", N = +localStorage.planDays || (innerWidth < 760 ? 1 : 7), FROM = null, DRAG = null, scrolled = false;
  const today = () => date(P ? P.now : day(new Date()));
  const begin = d => N === 7 ? plus(d, -weekday(d)) : d;

  /* ---------- Laden und Zeichnen */
  async function load() {
    FROM ??= begin(new Date()); const from = day(FROM), n = N;
    let p; try { p = await api(`/api/plan?from=${from}&days=${n}`); } catch (e) { return; }
    if (from !== day(FROM) || n !== N) return;             // inzwischen weitergeblättert
    P = p; drawTop();
    const s = JSON.stringify([p, from, n]);
    if (s !== SEEN && !DRAG) { SEEN = s; drawCal(); }
    const set = JSON.stringify([p.settings, p.autostart, p.wake_error]);
    if (set !== SET) { SET = set; drawSettings(); }
  }
  window.loadPlan = load;

  function drawTop() {
    const k = P.state.kind;
    if (k === "running" && !JOBS.some(j => j.status === "läuft")) poll();      // Fortschritt unten und in „Aufträge“ zeigen
    $("pl-dot").className = "dot " + ({ running: "warn", waiting: "warn", paused: "", idle: "ok" }[k] || "");
    $("pl-state").textContent = k === "waiting" ? "Wartet: " + P.state.text : P.state.text || "Nichts geplant.";
    $("pl-sub").textContent = "Geplante Videos entstehen auch, wenn das Fenster zu ist" + (P.windows_os ? " (AI Clips läuft dann unsichtbar weiter)" : "") + ". Der PC muss dafür an und wach sein.";
    $("pl-pause").textContent = P.settings.paused ? "Fortsetzen" : "Planer pausieren";
    $("pl-pause").onclick = () => act("set", { paused: !P.settings.paused });
    $("pl-missed").hidden = !P.missed.length;
    $("pl-missed").innerHTML = P.missed.map(i => `<div class="li"><span class="dot bad"></span><div class="tx"><b style="white-space:normal">${STATUS[i.status][0]}: ${esc(i.name)}, ${nice(i.at)}</b><span class="hint">${i.count > 1 ? `${i.done} von ${i.count} Videos fertig. ` : ""}${esc(i.error)}</span></div>
      <button class="btn" data-r="${i.key}">${i.status === "missed" ? "Nachholen" : "Weiter versuchen"}</button><button class="btn" data-s="${i.key}">Überspringen</button></div>`).join("");
    $("pl-missed").querySelectorAll("[data-r]").forEach(b => b.onclick = () => act("resume", { key: b.dataset.r }));
    $("pl-missed").querySelectorAll("[data-s]").forEach(b => b.onclick = () => act("skip", { key: b.dataset.s }));
  }

  /* Termine eines Tages nebeneinander legen, wenn sie sich überschneiden */
  function lanes(list) {
    list.sort((a, b) => a.top - b.top); let group = [], end = -1;
    const close = () => { const n = Math.max(0, ...group.map(g => g.lane + 1)); group.forEach(g => g.of = n); group = []; };
    for (const e of list) {
      if (e.top >= end) close();
      let l = 0; while (group.some(g => g.lane === l && g.top + g.h > e.top)) l++;
      e.lane = l; group.push(e); end = Math.max(group.length > 1 ? end : -1, e.top + e.h);
    }
    close(); return list;
  }

  function drawCal() {
    const cal = $("pl-cal"), days = Array.from({ length: N }, (_, i) => plus(FROM, i)), last = days[N - 1], nowDay = P.now.slice(0, 10);
    const focus = document.activeElement?.dataset?.key, pos = cal.scrollTop, cut = 24 * 60;
    $("pl-title").textContent = N === 1 ? FROM.toLocaleDateString("de-DE", { weekday: "long", day: "numeric", month: "long", year: "numeric" })
      : `${FROM.toLocaleDateString("de-DE", { day: "numeric", month: "short" })} bis ${last.toLocaleDateString("de-DE", { day: "numeric", month: "short", year: "numeric" })}`;
    document.querySelectorAll("#pl-mode button").forEach(b => b.classList.toggle("on", +b.dataset.n === N));
    // Block im Kalender: beginnt an seiner Uhrzeit und ist so lang wie die geschätzte Dauer. Über Mitternacht geht er am nächsten Tag weiter.
    const cols = Object.fromEntries(days.map(d => [day(d), []]));
    const put = (i, at, len, later) => {
      let d = date(at), m = mins(at), rest = Math.max(len, 1), first = true;
      while (rest > 0 && (first || rest > 5)) {
        const part = Math.min(rest, cut - m), top = Math.min(m * HOUR / 60, 24 * HOUR - 22);
        cols[day(d)]?.push({ i, later, first, top, h: Math.max(22, part * HOUR / 60) });
        rest -= part; m = 0; d = plus(d, 1); first = false;
      }
    };
    P.items.forEach(i => {
      const moved = i.start && i.start.slice(0, 16) > i.at && Math.abs(mins(i.start) - mins(i.at)) + (i.start.slice(0, 10) !== i.at.slice(0, 10) ? 999 : 0) > 2;
      put(i, i.at, moved ? 1 : i.block || 1, false);
      if (moved && i.status !== "running") put(i, i.start, i.block || 1, true);
    });
    const shut = d => {
      if (!P.open) return "";
      const a = day(d) + "T00:00", b = day(plus(d, 1)) + "T00:00", at = s => s <= a ? 0 : s >= b ? cut : mins(s); let from = 0, html = "";
      const bar = (x, y) => y > x ? `<div class="pl-shut" style="top:${x * HOUR / 60}px;height:${(y - x) * HOUR / 60}px"></div>` : "";
      for (const [x, y] of P.open) { if (y <= a || x >= b) continue; html += bar(from, at(x)); from = Math.max(from, at(y)); }
      return html + bar(from, cut);
    };
    const ev = e => { const i = e.i, [st, c] = STATUS[i.status], n = i.count > 1 ? `<span>${i.done ? i.done + "/" : ""}${i.count}×</span> ` : "", w = 100 / e.of;
      return `<button class="pl-ev ${c} ${e.later ? "later" : ""} ${e.h < 38 ? "one" : ""}" data-key="${i.key}" ${["done", "failed", "running", "cancelled"].includes(i.status) || e.later || !e.first ? "" : "data-drag"} style="top:${e.top}px;height:${e.h}px;left:calc(${e.lane * w}% + 2px);width:calc(${w}% - 4px)" title="${esc([i.name, st, ...i.warnings].join("\n"))}" aria-label="${esc(`${nice(e.later ? i.start : i.at)}, ${i.name}, ${i.count} Videos, ${st}`)}"><b>${(e.later ? "ab " + i.start.slice(11) : i.at.slice(11))}</b>${n}${esc(i.name)}</button>`; };
    cal.innerHTML = `<div class="pl-in" style="--n:${N};--w:${N === 7 ? 760 : 0}px"><div class="pl-head"><div></div>${days.map(d => `<div class="${day(d) === nowDay ? "now" : ""}">${DAYS[weekday(d)]} <b>${d.getDate()}.${d.getMonth() + 1}.</b></div>`).join("")}</div>
      <div class="pl-body">${Array.from({ length: 23 }, (_, h) => `<div class="pl-h" style="top:${(h + 1) * HOUR}px">${pad(h + 1)}:00</div>`).join("")}
      ${days.map((d, k) => `<div class="pl-col" data-d="${day(d)}" style="grid-column:${k + 2}">${shut(d)}${day(d) === nowDay ? `<div class="pl-now" style="top:${mins(P.now) * HOUR / 60}px"></div>` : ""}${lanes(cols[day(d)]).map(ev).join("")}</div>`).join("")}</div></div>`;
    if (!scrolled && page.classList.contains("on")) { scrolled = true; cal.scrollTop = Math.max(0, Math.min(...P.items.filter(i => cols[i.at.slice(0, 10)]).map(i => mins(i.at)), mins(P.now)) * HOUR / 60 - 60); } else cal.scrollTop = pos;
    if (focus) cal.querySelector(`[data-key="${focus}"]`)?.focus({ preventScroll: true });
  }

  /* ---------- Bedienen: Klick und Ziehen */
  const cal = $("pl-cal");
  const spot = (e, off = 0) => {
    const col = [...cal.querySelectorAll(".pl-col")].find(c => { const r = c.getBoundingClientRect(); return e.clientX >= r.left && e.clientX < r.right; }); if (!col) return null;
    const m = Math.round((e.clientY - off - col.getBoundingClientRect().top) / HOUR * 4) * 15;
    return { col, d: col.dataset.d, m: Math.max(0, Math.min(1425, m)) };
  };
  let swallow = false;
  cal.addEventListener("click", e => {
    if (swallow) { swallow = false; return; }
    const b = e.target.closest(".pl-ev"); if (b) return detail(P.items.find(i => i.key === b.dataset.key));
    if (!e.target.closest(".pl-col")) return;
    const s = spot(e); if (!s) return;
    let at = `${s.d}T${hm(s.m - s.m % 30)}`; if (at < P.now) { if (s.d !== P.now.slice(0, 10)) return toast("Dieser Tag ist schon vorbei", "Bitte eine Stelle ab jetzt anklicken."); at = soon(); }
    edit({ at });
  });
  cal.addEventListener("pointerdown", e => {
    swallow = false; const b = e.target.closest("[data-drag]"); if (!b || e.button || e.pointerType !== "mouse") return;
    DRAG = { b, key: b.dataset.key, x: e.clientX, y: e.clientY, off: e.clientY - b.getBoundingClientRect().top, on: false, to: null };
  });
  addEventListener("pointermove", e => {
    if (!DRAG) return;
    if (!DRAG.on) { if (Math.hypot(e.clientX - DRAG.x, e.clientY - DRAG.y) < 6) return; DRAG.on = true; DRAG.b.classList.add("drag"); }
    e.preventDefault(); const r = cal.getBoundingClientRect(); if (e.clientY > r.bottom - 30) cal.scrollTop += 14; else if (e.clientY < r.top + 60) cal.scrollTop -= 14;
    const s = spot(e, DRAG.off); if (!s) return;
    DRAG.to = `${s.d}T${hm(s.m)}`; s.col.append(DRAG.b); Object.assign(DRAG.b.style, { top: s.m * HOUR / 60 + "px", left: "2px", width: "calc(100% - 4px)" }); DRAG.b.querySelector("b").textContent = hm(s.m);
  });
  const drop = async keep => {
    if (!DRAG) return; const d = DRAG, i = P.items.find(x => x.key === d.key); DRAG = null; if (!d.on) return;
    swallow = true; setTimeout(() => swallow = false, 0); SEEN = "";
    if (keep && d.to && d.to !== i.at && await act("move", { key: d.key, at: d.to })) { if (i.repeat !== "once") toast("Verschoben", "Nur dieser eine Termin der Serie."); } else load();
  };
  addEventListener("pointerup", () => drop(true)); addEventListener("pointercancel", () => drop(false));
  addEventListener("keydown", e => { if (e.key === "Escape" && DRAG) drop(false); });

  const turn = n => { FROM = n ? plus(FROM, n * N) : begin(today()); if (!n) scrolled = false; load(); };
  $("pl-prev").onclick = () => turn(-1); $("pl-next").onclick = () => turn(1); $("pl-today").onclick = () => turn(0);
  document.querySelectorAll("#pl-mode button").forEach(b => b.onclick = () => { const wasNow = today() >= FROM && today() < plus(FROM, N); N = +b.dataset.n; localStorage.planDays = N; FROM = begin(wasNow ? today() : FROM); load(); });
  $("pl-new").onclick = () => edit({});

  /* ---------- Felder: Uhrzeit, Tage, kleiner Monatskalender */
  function readTime(t) { const m = String(t).trim().match(/^(\d{1,2})(?:[:.h ]?(\d{2}))?(?: ?uhr)?$/i); if (!m) return null; const h = +m[1], n = +(m[2] || 0); return h < 24 && n < 60 ? h * 60 + n : h === 24 && !n ? 0 : null; }
  function timeField(box, value, change, name) {
    box.className = "num pl-t"; box.innerHTML = `<button type="button" tabindex="-1" aria-label="${name}: 15 Minuten früher">−</button><input type="text" value="${value}" aria-label="${name}" autocomplete="off" maxlength="9"><button type="button" tabindex="-1" aria-label="${name}: 15 Minuten später">+</button>`;
    const [a, inp, b] = box.children; let cur = readTime(value);
    const set = m => { cur = (m + 1440) % 1440; inp.value = hm(cur); change(inp.value); };
    inp.onchange = () => { const m = readTime(inp.value); m === null ? inp.value = hm(cur) : set(m); };
    inp.onkeydown = e => { const s = { ArrowUp: 15, ArrowDown: -15 }[e.key]; if (s) { e.preventDefault(); set(cur + s); } };
    a.onclick = () => set(cur - 15); b.onclick = () => set(cur + 15);
  }
  function dayField(box, on, change) {
    box.className = "pl-days"; box.innerHTML = DAYS.map((d, i) => `<button type="button" aria-pressed="${on.includes(i)}" class="${on.includes(i) ? "on" : ""}" data-i="${i}">${d}</button>`).join("");
    box.querySelectorAll("button").forEach(b => b.onclick = () => { const i = +b.dataset.i, n = on.includes(i) ? on.filter(x => x !== i) : [...on, i].sort(); if (change(n) === false) return; on = n; b.classList.toggle("on", on.includes(i)); b.setAttribute("aria-pressed", on.includes(i)); });
  }
  function monthField(box, value, change, min) {
    let m = date(value || day(today()));
    const draw = () => {
      const first = new Date(m.getFullYear(), m.getMonth(), 1), n = new Date(m.getFullYear(), m.getMonth() + 1, 0).getDate();
      box.innerHTML = `<div style="display:flex;align-items:center;margin-bottom:4px"><button type="button" class="ib" aria-label="Voriger Monat">‹</button><span class="sp"></span><b style="font-size:14px">${first.toLocaleDateString("de-DE", { month: "long", year: "numeric" })}</b><span class="sp"></span><button type="button" class="ib" aria-label="Nächster Monat">›</button></div>
       <div class="pl-m">${DAYS.map(d => `<span>${d}</span>`).join("")}${"<i></i>".repeat(weekday(first))}${Array.from({ length: n }, (_, k) => { const d = day(plus(first, k)); return `<button type="button" data-d="${d}" class="${d === value ? "on" : ""} ${d === day(today()) ? "today" : ""}" ${d < min ? "disabled" : ""}>${k + 1}</button>`; }).join("")}</div>`;
      const [a, b] = box.querySelectorAll(".ib"); a.onclick = () => { m = new Date(m.getFullYear(), m.getMonth() - 1, 1); draw(); }; b.onclick = () => { m = new Date(m.getFullYear(), m.getMonth() + 1, 1); draw(); };
      box.querySelectorAll("[data-d]").forEach(x => x.onclick = () => { value = x.dataset.d; draw(); box.querySelector(".on")?.focus(); change(value); });
    };
    draw();
  }

  /* ---------- Dialog: planen und ändern */
  const soon = () => { const m = Math.ceil((mins(P.now) + 5) / 15) * 15; return m >= 1440 ? day(plus(today(), 1)) + "T00:00" : `${P.now.slice(0, 10)}T${hm(m)}`; };
  const night = () => { const d = mins(P.now) < 115 ? today() : plus(today(), 1); return day(d) + "T02:00"; };
  const options = (list, v) => list.map(([k, t]) => `<option value="${esc(k)}" ${k === v ? "selected" : ""}>${esc(t)}</option>`).join("");

  /* Linke Hälfte des Dialogs: was für ein Video. S hält alle Werte, draw() baut die Felder für die gewählte Quelle neu. */
  function videoFields(source, kind, changed) {
    const own = source?.kind === "own" ? source.params : null, given = own || source?.settings || {}, preset = id => P.presets.find(p => p.id === id);
    const first = preset(source?.preset) || P.presets[0];
    const S = { visual: "cartoon", parts: "auto", part_seconds: 60, format: OPT.formats[0], quality: "1080p", captions: true, motion: "figures", clips: 3, voice: "", speed: "",
      language: source?.language || own?.language || first?.lang || localStorage.lang || "de", preset: first?.id, topic: source?.topic || "", story: own?.story || "",
      profile: given.profile || source?.profile || (source?.kind === "library" ? "" : first?.profile || Object.keys(OPT.profiles)[0]) };
    /* Stil und Länge folgen dem Vorschlag des Presets, bis man selbst etwas wählt. Eine selbst gewählte Stimme bleibt beim Wechsel. */
    let look = !!(given.visual || given.parts), mine = !!given.voice;
    const suggest = p => { for (const k of ["visual", "parts", "part_seconds", "format", "quality", "captions", "motion", "clips"]) if (p[k] !== undefined && p[k] !== "") S[k] = p[k]; };
    const voice = p => { const v = OPT.profiles[S.profile]?.voices[S.language], fits = p?.voice && voicesFor(S.language).includes(p.voice);
      S.voice = fits ? p.voice : v?.voice || ""; S.speed = (fits && p.speed) || v?.speed || ""; };
    if (first && kind() === "preset") suggest(first);
    for (const [k, v] of Object.entries(given)) if (k in S && v !== "" && v != null) S[k] = v;
    if (!mine) voice(kind() === "preset" ? first : null);

    const pick = (id, label, items, value) => `<div><label for="${id}">${label}</label><select id="${id}">${options(items, value)}</select></div>`;
    const num = (id, label, a, v) => `<div><label for="${id}">${label}</label><input id="${id}" type="number" ${a} value="${v}"></div>`;
    const top = {
      preset: () => `<label for="pe-pre" style="margin-top:0">Preset</label><select id="pe-pre">${options(P.presets.map(p => [p.id, p.name]), S.preset)}</select>
        <label for="pe-topic">Thema</label><div style="display:flex;gap:6px"><input id="pe-topic" type="text" maxlength="300" style="flex:1;min-width:0" value="${esc(S.topic)}" placeholder="Leer lassen: jedes Video bekommt ein anderes"><button type="button" class="btn" id="pe-dice">Vorschlag</button></div>`,
      library: () => '<p class="hint" style="margin:0">Nimmt jedes Mal eine Story, aus der noch kein Video entstanden ist.</p>',
      own: () => `<label for="pe-story" style="margin-top:0">Story (erste Zeile = Titel)</label><textarea id="pe-story" rows="5" style="min-height:0;height:120px">${esc(S.story)}</textarea>`,
    };
    function draw() {
      const k = kind(), langs = k === "library" ? [["de", langName("de")], ["en", langName("en")]] : langItems(), box = $("pe-video");
      if (!langs.some(l => l[0] === S.language)) { S.language = "de"; mine = false; voice(); }
      if (k !== "library" && !S.profile) { S.profile = (k === "preset" && preset(S.preset)?.profile) || Object.keys(OPT.profiles)[0]; if (!mine) voice(); }
      const voices = voicesFor(S.language).map(v => [v, OPT.voice_info[v].name]), auto = !S.voice || (k === "library" && !S.profile);
      const parts = [...new Set(["auto", 1, 2, 3, 4, 5, 6, 7, 8, 9, 10].map(String))];
      box.innerHTML = top[k]() + `<div class="row3">${pick("pe-look", "Stil", OPT.looks.map(l => [l.id, l.name]), S.visual)}${pick("pe-parts", "Parts", parts.map(n => [n, n === "auto" ? "Automatisch" : n]), String(S.parts))}${num("pe-secs", "Sek. pro Part", 'min="15" max="180" step="5"', S.part_seconds)}</div>
       <div class="row">${pick("pe-lang", "Sprache", langs, S.language)}${pick("pe-prof", k === "library" ? "Thema" : "Kanal / Profil", [...(k === "library" ? [["", "Alle"]] : []), ...Object.entries(OPT.profiles).map(([id, v]) => [id, v.name])], S.profile)}</div>
       <div class="row"><div><label for="pe-voice">Stimme</label><div style="display:flex;gap:6px;align-items:center"><select id="pe-voice">${options([...(auto ? [["", "Passend zum Thema"]] : []), ...voices], S.voice)}</select><button type="button" class="ib" id="pe-play" title="Hörprobe" aria-label="Hörprobe">${ICON("play")}</button></div></div>${num("pe-speed", "Tempo", 'min="0.6" max="2" step="0.05"', S.speed)}</div>
       <div id="pe-pkg" class="hint" style="margin:8px 0 0" hidden></div>
       <div class="row">${pick("pe-format", "Format", OPT.formats.map(f => [f, f.replace(/ \((.*?)[,)].*$/, " $1")]), S.format)}${pick("pe-quality", "Auflösung", OPT.quality.map(q => [q, q]), S.quality)}</div>
       <div class="row">${pick("pe-motion", "Bewegung", [["figures", "Figuren (schnell)"], ["mixed", "Gemischt mit KI-Clips"], ["clips", "Alles KI-Clips"]], S.motion)}${S.motion === "mixed" ? num("pe-clips", "KI-Clips pro Part", 'min="1" max="10" step="1"', S.clips) : ""}</div>
       <div style="display:flex;align-items:center;justify-content:space-between;margin-top:12px"><span>Untertitel</span>${toggle("pe-cap", S.captions, "Untertitel")}</div>`;
      window.dressFields?.(box);
      const on = (id, key, after) => { $(id).onchange = () => { S[key] = $(id).value; after?.(); changed(); }; };
      const chosen = () => { look = true; }, again = () => { mine = false; voice(k === "preset" ? preset(S.preset) : null); if (k === "library" && !S.profile) S.voice = S.speed = ""; draw(); };
      on("pe-look", "visual", chosen); on("pe-parts", "parts", chosen); on("pe-secs", "part_seconds", chosen); on("pe-format", "format"); on("pe-quality", "quality"); on("pe-motion", "motion", draw); if (S.motion === "mixed") on("pe-clips", "clips"); on("pe-speed", "speed");
      on("pe-lang", "language", again); on("pe-prof", "profile", () => { if (!mine) again(); });
      on("pe-voice", "voice", () => { mine = !!S.voice; if (!S.voice) S.speed = ""; else if (!S.speed) S.speed = 1.1; $("pe-speed").value = S.speed; pkg(); });
      $("pe-cap").onclick = () => { S.captions = !S.captions; $("pe-cap").classList.toggle("on", S.captions); $("pe-cap").setAttribute("aria-checked", S.captions); };
      $("pe-play").onclick = () => play(`/api/voice_sample?voice=${S.voice}&lang=${S.language}&speed=${(+S.speed || 1).toFixed(2)}`, $("pe-play"));
      if (k === "own") $("pe-story").oninput = () => { S.story = $("pe-story").value; changed(); };
      if (k === "preset") {
        $("pe-topic").oninput = () => { S.topic = $("pe-topic").value; };
        $("pe-dice").onclick = async () => { try { S.topic = $("pe-topic").value = (await api("/api/presets/topic", { id: S.preset })).topic; } catch (x) { $("pe-err").textContent = x.message; } };
        on("pe-pre", "preset", () => { const p = preset(S.preset); S.topic = ""; S.profile = p.profile;
          if (p.own) { S.language = p.lang; mine = false; } if (p.own || !look) suggest(p); if (!mine) voice(p); draw(); });
      }
      pkg();
    }
    /* Fehlende Stimme gleich hier laden, damit niemand dafür die Seite wechseln muss */
    function pkg() {
      const p = packageOf(S.voice), miss = !!p && !p.installed, box = $("pe-pkg"); if (!box) return;
      $("pe-speed").disabled = !S.voice; $("pe-play").disabled = !p || miss; box.hidden = !miss;
      if (!miss) return;
      box.innerHTML = `Diese Stimme ist noch nicht geladen. <button type="button" class="btn" id="pe-load">Laden, etwa ${p.mb} MB</button>`;
      $("pe-load").onclick = async () => { $("pe-load").disabled = true; $("pe-load").textContent = "Lädt …"; await loadPackage(p.id); if (dlg.open && $("pe-pkg")) { pkg(); changed(); } };
    }
    const settings = () => ({ visual: S.visual, parts: String(S.parts), part_seconds: S.part_seconds, format: S.format, quality: S.quality, captions: S.captions, motion: S.motion, clips: S.clips, voice: S.voice, speed: S.speed });
    /* Andere Quelle: die Länge eines Presets passt nicht zu einer fertigen Story, dort teilt „Automatisch“ richtig auf */
    const change = () => { if (!look) suggest(kind() === "preset" ? preset(S.preset) : { parts: "auto", part_seconds: 60 }); draw(); };
    return { draw, change, empty: () => kind() === "own" && !S.story.trim(),
      source: () => kind() === "own" ? { kind: "own", params: { source: null, story_id: null, ...own, ...settings(), story: S.story, language: S.language, profile: S.profile } }
        : kind() === "preset" ? { kind: "preset", preset: S.preset, topic: S.topic.trim(), language: S.language, settings: { ...settings(), profile: S.profile } }
          : { kind: "library", language: S.language, profile: S.profile, settings: settings() } };
  }
  /* Zeile im Preset-Menü (menu_ui.js): nach Themen gruppiert, mit Kurzbeschreibung */
  window.planPresetRow = id => { const p = P?.presets.find(x => x.id === id); return p && { label: p.name, sub: p.text, group: p.group }; };

  async function edit(d) {
    if (!P) await load(); if (!P || !OPT) return toast("Einen Moment bitte", "AI Clips lädt noch.");
    const kinds = [...(P.presets.length ? [["preset", "Preset"]] : []), ["library", "Aus der Sammlung"], ["own", "Eigener Text"]];
    const e = { at: night(), count: 1, repeat: "once", days: [], until: "", ...structuredClone(d) };
    let kind = e.source?.kind || kinds[0][0], timer, nr = 0;
    const V = videoFields(e.source, () => kind, () => info());
    show(e.id ? "Termin ändern" : "Videos einplanen", `<form class="pl-form"><div class="seg" id="pe-kind">${kinds.map(([k, t]) => `<button type="button" data-k="${k}">${t}</button>`).join("")}</div>
      <div class="pl-cols"><div id="pe-video"></div>
      <div class="pl-when"><div id="pe-month"></div><div>
        <div style="display:flex;gap:16px;flex-wrap:wrap"><div><label style="margin-top:0">Beginn</label><div id="pe-time"></div></div><div id="pe-cbox" style="width:128px"><label for="pe-count" style="margin-top:0">Wie viele Videos?</label><input id="pe-count" type="number" min="1" max="50" value="${e.count}"></div></div>
        <div id="pe-rep"><label>Wiederholen</label><div class="seg" id="pe-repeat"><button type="button" data-r="once">Nein</button><button type="button" data-r="daily">Täglich</button><button type="button" data-r="weekly">An Tagen</button></div><div id="pe-days" style="margin-top:8px"></div>
         <div id="pe-ubox" style="margin-top:10px"><label style="display:flex;align-items:center;gap:8px;margin:0;color:var(--ink)"><input type="checkbox" id="pe-uon" ${e.until ? "checked" : ""}> Endet an einem Tag</label><div id="pe-until" style="margin-top:8px;max-width:260px"></div></div></div>
      </div></div></div><div id="pe-info" role="status" style="min-height:38px;margin-top:12px"></div>
      <div class="err" id="pe-err" role="alert"></div><div class="actions" style="justify-content:flex-end;margin-top:6px"><button type="button" class="btn" id="pe-no">Abbrechen</button><button class="btn pri" id="pe-ok">${e.id ? "Speichern" : "Einplanen"}</button></div></form>`);
    const body = () => ({ id: e.id, at: e.at, count: kind === "own" ? 1 : +$("pe-count").value, repeat: kind === "own" ? "once" : e.repeat, days: e.days, until: $("pe-uon").checked ? e.until : "", paused: e.paused,
      source: V.source() });
    const info = () => { clearTimeout(timer); const me = ++nr; if (V.empty()) { $("pe-info").innerHTML = $("pe-err").textContent = ""; $("pe-ok").disabled = true; return; } timer = setTimeout(async () => { let html, bad = "";
      try { const p = await post("preview", body()); html = `<span class="hint">${p.minutes ? `Dauert etwa ${long(p.minutes)}${p.ends ? `, fertig ${p.ends}` : ""}.${p.known ? "" : " Grobe Schätzung, sie wird mit jedem fertigen Video besser."}` : ""}</span>` + p.warnings.map(w => `<p class="pl-warn">${esc(w)}</p>`).join(""); }
      catch (x) { html = ""; bad = x.message; } if (me === nr && $("pe-info")) { $("pe-info").innerHTML = html; $("pe-err").textContent = bad; $("pe-ok").disabled = !!bad; } }, 200); };
    const sync = () => {
      dlg.querySelectorAll("#pe-kind button").forEach(b => b.classList.toggle("on", b.dataset.k === kind)); dlg.querySelectorAll("#pe-repeat button").forEach(b => b.classList.toggle("on", b.dataset.r === e.repeat));
      $("pe-cbox").hidden = $("pe-rep").hidden = kind === "own";
      $("pe-days").hidden = e.repeat !== "weekly"; $("pe-ubox").hidden = e.repeat === "once"; $("pe-until").hidden = !$("pe-uon").checked; $("pe-err").textContent = ""; info();
    };
    const month = () => monthField($("pe-month"), e.at.slice(0, 10), v => { e.at = v + e.at.slice(10); info(); }, e.id ? e.at.slice(0, 10) < day(today()) ? e.at.slice(0, 10) : day(today()) : day(today()));
    const until = () => monthField($("pe-until"), e.until || (e.until = day(plus(date(e.at), 7))), v => { e.until = v; info(); }, e.at.slice(0, 10));
    month(); until(); timeField($("pe-time"), e.at.slice(11), v => { e.at = e.at.slice(0, 11) + v; info(); }, "Beginn"); $("pe-days").innerHTML = "";
    const days = () => dayField($("pe-days"), e.days, n => { e.days = n; info(); }); days();
    dlg.querySelectorAll("#pe-kind button").forEach(b => b.onclick = () => { kind = b.dataset.k; V.change(); sync(); });
    dlg.querySelectorAll("#pe-repeat button").forEach(b => b.onclick = () => { e.repeat = b.dataset.r; if (e.repeat === "weekly" && !e.days.length) { e.days = [weekday(date(e.at))]; days(); } sync(); });
    $("pe-count").addEventListener("change", info); $("pe-count").addEventListener("input", info); $("pe-uon").onchange = sync;
    $("pe-no").onclick = () => dlg.close();
    dlg.querySelector("form").onsubmit = async ev => { ev.preventDefault(); $("pe-ok").disabled = true;
      try { await post("save", body()); dlg.close(); if (location.hash !== "#planer") go("planer"); FROM = begin(date(e.at)); scrolled = false; await load(); toast(e.id ? "Gespeichert" : "Eingeplant", "", "ok"); }
      catch (x) { $("pe-err").textContent = x.message; $("pe-ok").disabled = false; } };
    V.draw(); sync();
  }
  window.planVideo = source => edit({ source });

  /* ---------- Dialog: ein Termin */
  function detail(i) {
    if (!i) return; const e = P.entries.find(x => x.id === i.entry), series = i.repeat !== "once", open = !["done", "failed", "running", "cancelled"].includes(i.status);
    const rep = i.repeat === "daily" ? "täglich" : e.days.map(d => DAYS[d]).join(", ");
    const lines = [nice(i.at) + " Uhr" + (series ? `, Serie: ${rep}${e.until ? " bis " + date(e.until).toLocaleDateString("de-DE") : ""}` : ""),
      i.count > 1 || i.done || i.failed ? `${i.done} von ${i.count} Videos fertig${i.failed ? `, ${i.failed} mit Fehler` : ""}${i.cancelled ? `, ${i.cancelled} abgebrochen` : ""}` : "",
      i.minutes && i.end ? `Noch etwa ${long(i.minutes)}, fertig voraussichtlich ${nice(i.end)} Uhr` : ""].filter(Boolean);
    show(i.name, `<p style="margin:0 0 8px"><span class="tag">${STATUS[i.status][0]}</span></p>${lines.map(l => `<div class="hint">${esc(l)}</div>`).join("")}${i.status === "waiting" && P.state.kind === "waiting" ? `<p class="pl-warn">${esc(P.state.text)}</p>` : ""}${i.warnings.map(w => `<p class="pl-warn">${esc(w)}</p>`).join("")}${i.error ? `<div class="errbox">${esc(i.error)}</div>` : ""}
     <div class="actions">${open || series ? `<button class="btn" data-a="edit">${series ? "Serie ändern" : "Ändern"}</button>` : ""}${open && series ? '<button class="btn" data-a="move">Nur diesen verschieben</button>' : ""}
      ${["planned", "waiting", "missed", "halted"].includes(i.status) ? '<button class="btn" data-a="skip">Überspringen</button>' : ""}${["missed", "halted", "skipped", "failed", "cancelled"].includes(i.status) ? `<button class="btn" data-a="resume">${i.status === "missed" ? "Nachholen" : i.status === "skipped" ? "Doch machen" : "Noch einmal versuchen"}</button>` : ""}
      ${open || series ? `<button class="btn" data-a="pause">${e.paused ? "Fortsetzen" : series ? "Serie pausieren" : "Pausieren"}</button>` : ""}${i.done || i.failed || i.status === "running" ? '<button class="btn" data-a="jobs">Aufträge ansehen</button>' : ""}
      <button class="btn" data-a="delete">${series ? "Serie löschen" : "Löschen"}</button></div>`);
    const todo = { edit: () => edit(e), move: () => moveOne(i), skip: () => act("skip", { key: i.key }), resume: () => act("resume", { key: i.key }), pause: () => act("pause", { id: e.id, on: !e.paused }), jobs: () => go("jobs"),
      delete: async () => { if (await ask(series ? "Ganze Serie löschen?" : "Termin löschen?", "Fertige Videos bleiben erhalten." + (i.status === "running" ? " Das laufende Video wird noch fertig." : ""), "Löschen")) act("delete", { id: e.id }); } };
    dlg.querySelectorAll("[data-a]").forEach(b => b.onclick = () => { if (!["edit", "move"].includes(b.dataset.a)) dlg.close(); todo[b.dataset.a](); });
  }
  function moveOne(i) {
    let at = i.at;
    show("Nur diesen Termin verschieben", `<div class="pl-when"><div id="pv-month"></div><div><label style="margin-top:0">Beginn</label><div id="pv-time"></div></div></div><div class="actions" style="justify-content:flex-end"><button class="btn pri" id="pv-ok">Verschieben</button></div>`);
    monthField($("pv-month"), at.slice(0, 10), v => at = v + at.slice(10), day(today())); timeField($("pv-time"), at.slice(11), v => at = at.slice(0, 11) + v, "Beginn");
    $("pv-ok").onclick = async () => { if (await act("move", { key: i.key, at })) dlg.close(); };
  }

  /* ---------- Einstellungen */
  function drawSettings() {
    const s = P.settings, set = x => act("set", x), wins = s.windows;
    $("pl-wins").innerHTML = `<p class="hint" style="margin:0">${wins.length ? "Außerhalb dieser Zeiten beginnt kein geplantes Video. Ein laufendes wird noch fertig, der Rest wartet auf das nächste Zeitfenster." : "Jederzeit. Mit einem Zeitfenster legst du fest, wann dein PC für Videos frei ist, zum Beispiel nachts."}</p>
      ${wins.map((w, k) => `<div class="pl-win"><div data-wd="${k}"></div><div data-ws="${k}"></div><span class="hint">bis</span><div data-we="${k}"></div>${w.end <= w.start ? '<span class="hint">am nächsten Tag</span>' : ""}<span class="sp"></span><button class="ib" data-wx="${k}" aria-label="Zeitfenster entfernen">${ICON("x")}</button></div>`).join("")}
      <div class="actions" style="margin-top:12px"><button class="btn" id="pl-addwin">${ICON("plus")}Zeitfenster hinzufügen</button></div>`;
    const save = (k, x) => set({ windows: wins.map((w, j) => j === k ? { ...w, ...x } : w) });
    wins.forEach((w, k) => { const f = a => $("pl-wins").querySelector(`[data-${a}="${k}"]`);
      dayField(f("wd"), w.days, d => { if (!d.length) { toast("Mindestens ein Tag", "Zum Entfernen das Kreuz rechts benutzen."); return false; } save(k, { days: d }); });
      timeField(f("ws"), w.start, v => save(k, { start: v }), "Von"); timeField(f("we"), w.end, v => save(k, { end: v }), "Bis"); f("wx").onclick = () => set({ windows: wins.filter((_, j) => j !== k) }); });
    $("pl-addwin").onclick = () => set({ windows: [...wins, { days: EVERY, start: "01:00", end: "07:00" }] });

    $("pl-s-win").textContent = !wins.length ? "Jederzeit" : wins.length === 1 ? `${wins[0].start} bis ${wins[0].end}` : `${wins.length} Zeitfenster`;
    $("pl-s-gpu").textContent = [s.gpu && "Grafikkarte", s.game && "Spielmodus"].filter(Boolean).join(", ") || "Nichts";
    $("pl-s-off").textContent = { ask: "Bei verpassten Terminen fragen", run: "Verpasste Termine nachholen", skip: "Verpasste Termine überspringen" }[s.missed] || "";
    const row = (t, h, x) => `<div class="pl-opt"><div class="tx"><b style="font-weight:600">${t}</b><span class="hint">${h}</span></div>${x}</div>`;
    $("pl-gpu").innerHTML = row("Ist die Grafikkarte frei?", "Sonst wartet das Video. Andere Programme werden nie beendet.", toggle("pl-g", s.gpu, "Grafikkarte prüfen"))
      + `<div class="row" ${s.gpu ? "" : "hidden"} style="max-width:460px"><div><label for="pl-util">Höchstens ausgelastet (%)</label><input type="number" id="pl-util" min="5" max="100" step="5" value="${s.max_util}"></div><div><label for="pl-free">Mindestens frei (GB)</label><input type="number" id="pl-free" min="0" max="64" value="${s.min_free}"></div></div>`
      + row("Ist der Spielmodus aus?", "Fragt die Spielwache auf diesem PC. Gibt es keine, zählt das nicht.", toggle("pl-game", s.game, "Spielmodus prüfen"));
    $("pl-g").onclick = () => set({ gpu: !s.gpu }); $("pl-game").onclick = () => set({ game: !s.game });
    $("pl-util").onchange = e => set({ max_util: e.target.value }); $("pl-free").onchange = e => set({ min_free: e.target.value });

    $("pl-off").innerHTML = row("Verpasste Termine", "Zum Beispiel, weil der PC aus war oder geschlafen hat.", `<div class="seg" id="pl-miss" style="min-width:300px"><button data-v="ask">Fragen</button><button data-v="run">Nachholen</button><button data-v="skip">Überspringen</button></div>`)
      + row("PC aus dem Ruhezustand wecken", `Kurz vor dem nächsten Termin. Nicht jeder PC lässt das zu.${P.wake_error ? ` <span style="color:var(--bad)">${esc(P.wake_error)}</span>` : ""}`, toggle("pl-wake", s.wake, "PC wecken"))
      + row("Nach dem Anmelden mitstarten", "Unsichtbar im Hintergrund. Sonst geht es nach einem Neustart erst weiter, wenn du AI Clips öffnest.", toggle("pl-auto", P.autostart, "Mitstarten"));
    document.querySelectorAll("#pl-miss button").forEach(b => { b.classList.toggle("on", b.dataset.v === s.missed); b.onclick = () => set({ missed: b.dataset.v }); });
    $("pl-wake").onclick = () => set({ wake: !s.wake }); $("pl-auto").onclick = () => act("autostart", { on: !P.autostart });
    window.dressFields?.(page);
  }

  $("plan").onclick = () => { if (MODE === "preset") return window.planPreset(); if (!$("story").value.trim()) { $("err").textContent = "Die Story ist leer. Erste Zeile = Titel, darunter der Text."; return; } $("err").textContent = ""; edit({ source: { kind: "own", params: renderParams() } }); };
  setInterval(() => { if (page.classList.contains("on") && !document.hidden) load(); }, 5000);
  if (location.hash === "#planer") go("planer");
})();
