/* Seite „Skripte“: auf Knopfdruck viele Texte auf Vorrat schreiben, lesen, ändern und Videos daraus machen. Server: rvf/skripte.py */
(() => {
  const post = (act, b = {}) => api("/api/skripte/" + act, b);
  const LENGTHS = [["", "Passend zur Art"], ["1x30", "30 Sekunden"], ["1x60", "1 Minute"], ["1x90", "1½ Minuten"], ["2x60", "2 Parts zu 1 Minute"], ["3x60", "3 Parts zu 1 Minute"]];
  const FILTERS = [["new", "Neu"], ["used", "Schon ein Video"], ["bad", "Fehler"], ["all", "Alle"]];
  const long = s => s < 90 ? `${Math.max(1, Math.round(s))} Sekunden` : s < 5400 ? `${Math.round(s / 60)} Minuten` : `${(s / 3600).toLocaleString("de-DE", { maximumFractionDigits: 1 })} Stunden`;
  const money = d => d < 0.01 ? "unter 0,01 $" : d.toLocaleString("de-DE", { minimumFractionDigits: 2, maximumFractionDigits: 2 }) + " $";
  const texts = n => n === 1 ? "1 Text" : n + " Texte";
  const store = (k, v) => { try { localStorage[k] = v; } catch (e) {} };

  let KINDS = [], PICK = new Set(), AI = null, ENGINE = null, V = null, ITEMS = [], FILTER = "new", MARK = new Set(), OPEN = null, TIMER = null, WROTE = false, BUSY = false;

  document.head.append(Object.assign(document.createElement("style"), { textContent: `
.sk-top{display:grid;grid-template-columns:120px minmax(0,1.3fr) minmax(0,1fr) minmax(0,1fr);gap:12px;align-items:end}
.sk-kinds{margin:0}.sk-kinds button:focus-visible{outline:2px solid var(--acc)}
.sk-live{max-height:96px;overflow:hidden;display:flex;flex-direction:column;justify-content:flex-end;margin-top:10px;font-size:13px;color:var(--mut);white-space:pre-wrap}
.sk-tools{display:flex;align-items:center;gap:10px;flex-wrap:wrap;margin-bottom:12px}.sk-tools .chips{margin:0}
.sk-row{cursor:pointer}.sk-row:hover{border-color:var(--hov)}.sk-row input[type=checkbox],.sk-tools input[type=checkbox]{width:18px;height:18px;flex:none;margin:0;cursor:pointer}
@media (max-width:980px){.sk-top{grid-template-columns:1fr 1fr}}@media (max-width:760px){.sk-top{grid-template-columns:1fr}.sk-row{flex-wrap:wrap}.sk-row .tx{flex:1 0 calc(100% - 60px)}}` }));

  const page = $("pg-skripte");
  page.innerHTML = `<div class="card">
    <h2>Texte auf Vorrat schreiben</h2>
    <p class="hint" style="margin-top:0">Ein Klick, und die KI denkt sich Themen aus und schreibt die Texte nacheinander. Videos entstehen erst, wenn du es willst.</p>
    <div class="sk-top">
     <div><label for="sk-count">Wie viele?</label><input type="number" id="sk-count" min="1" max="50" value="10"></div>
     <div><label>KI</label><div class="seg" id="sk-ai"><button type="button" data-v="local">Lokal (kostenlos)</button><button type="button" data-v="claude">Claude (kostet Geld)</button></div></div>
     <div><label for="sk-lang">Sprache</label><select id="sk-lang"></select></div>
     <div><label for="sk-len">Länge</label><select id="sk-len">${LENGTHS.map(([v, t]) => `<option value="${v}">${t}</option>`).join("")}</select></div>
    </div>
    <label>Welche Storys? Mehrere sind möglich.</label><div class="chips sk-kinds" id="sk-kinds"></div>
    <label for="sk-wish">Eigener Wunsch (freiwillig)</label><input type="text" id="sk-wish" maxlength="300" placeholder="z. B. alles rund um Weihnachten">
    <div class="note" id="sk-off" style="margin:14px 0 0" hidden></div>
    <div class="actions"><button class="btn pri" id="sk-go">${ICON("zap")}<span></span></button><span class="hint" id="sk-est" style="flex:1;min-width:200px"></span></div>
    <div class="err" id="sk-err" role="alert"></div></div>
   <div class="card" id="sk-run" style="margin-top:14px" hidden><div style="display:flex;align-items:center;gap:12px;flex-wrap:wrap"><div class="spin" id="sk-spin"></div><div style="flex:1;min-width:200px"><b id="sk-state" role="status"></b><span class="hint" id="sk-what" style="display:block"></span></div>
     <button class="btn" id="sk-halt">Anhalten</button><button class="btn pri" id="sk-resume">Weiter schreiben</button><button class="btn" id="sk-drop">Rest verwerfen</button></div>
     <div class="prog" id="sk-prog"><i></i></div><div class="sk-live" id="sk-live" aria-hidden="true"></div></div>
   <h2>Deine Texte</h2>
   <div class="sk-tools"><input type="checkbox" id="sk-all" aria-label="Alle auswählen"><div class="chips" id="sk-filter"></div><span class="sp"></span>
     <label for="sk-look" style="margin:0">Stil der Videos</label><div style="width:210px"><select id="sk-look"></select></div>
     <button class="btn" id="sk-del" disabled>Löschen</button><button class="btn pri" id="sk-make" disabled>${ICON("film")}<span>Videos erstellen</span></button></div>
   <div class="list" id="sk-list"></div>`;

  const dlg = document.createElement("dialog");
  dlg.setAttribute("aria-label", "Text ansehen");
  dlg.innerHTML = `<div style="display:flex;align-items:center;margin-bottom:6px"><span class="hint" id="sk-meta" style="flex:1"></span><button type="button" class="ib" id="sk-x" aria-label="Schließen">${ICON("x")}</button></div>
   <label for="sk-title">Titel</label><input type="text" id="sk-title"><label for="sk-body">Text</label><textarea id="sk-body" rows="16"></textarea>
   <div class="tiny" id="sk-info" style="margin-top:6px"></div><div class="err" id="sk-derr" role="alert"></div>
   <div class="actions"><button type="button" class="btn pri" id="sk-dmake">${ICON("film")}Video erstellen</button><button type="button" class="btn" id="sk-dplan">${ICON("cal")}Einplanen</button><button type="button" class="btn" id="sk-dopen">${ICON("plus")}In „Erstellen“ öffnen</button><span class="sp"></span><button type="button" class="btn" id="sk-ddel">Löschen</button></div>
   <p class="hint" style="margin:10px 0 0">Änderungen werden beim Schließen gespeichert.</p>`;
  document.body.append(dlg);

  const fail = t => { $("sk-err").textContent = t || ""; };
  const count = () => Math.min(50, Math.max(1, Math.round(+$("sk-count").value) || 1));

  /* ---------- Bestellen */
  function drawOrder() {
    $("sk-kinds").innerHTML = `<button type="button" data-k="" aria-pressed="${!PICK.size}" class="${PICK.size ? "" : "on"}">Bunt gemischt</button>` + KINDS.map(k => `<button type="button" data-k="${esc(k.id)}" title="${esc(k.text)}" aria-pressed="${PICK.has(k.id)}" class="${PICK.has(k.id) ? "on" : ""}">${esc(k.name)}</button>`).join("");
    document.querySelectorAll("#sk-ai button").forEach(b => { b.classList.toggle("on", b.dataset.v === ENGINE); b.setAttribute("aria-pressed", b.dataset.v === ENGINE); });
    const state = AI && AI[ENGINE], n = count(), avg = V && V.average[ENGINE];
    $("sk-off").hidden = !state || state.ok;
    if (state && !state.ok) $("sk-off").innerHTML = `${esc(state.message)} <a href="#" data-go="${ENGINE === "claude" ? "settings" : "setup"}">${ENGINE === "claude" ? "Einstellungen" : "Einrichtung"}</a>`;
    $("sk-go").disabled = BUSY || !state || !state.ok;
    $("sk-go").querySelector("span").textContent = texts(n) + " schreiben";
    const took = avg && avg.took ? `Dauert etwa ${long(avg.took * n)}` : "";
    $("sk-est").textContent = ENGINE === "claude"
      ? [took, avg && avg.cost ? `kostet etwa ${money(avg.cost * n)}` : "Kostet grob geschätzt 0,10 bis 0,30 $ pro Text"].filter(Boolean).join(", ") + "."
      : took ? took + ". Du kannst währenddessen weiterarbeiten." : "Du kannst währenddessen weiterarbeiten.";
  }
  $("sk-kinds").onclick = e => {
    const b = e.target.closest("[data-k]"); if (!b) return; const k = b.dataset.k;
    if (!k) PICK.clear(); else if (!PICK.delete(k)) PICK.add(k);
    store("skKinds", JSON.stringify([...PICK])); drawOrder(); $("sk-kinds").querySelector(`[data-k="${CSS.escape(k)}"]`)?.focus();
  };
  document.querySelectorAll("#sk-ai button").forEach(b => b.onclick = () => { ENGINE = b.dataset.v; fail(""); drawOrder(); });
  for (const ev of ["input", "change"]) $("sk-count").addEventListener(ev, () => { if (V) drawOrder(); });
  $("sk-count").addEventListener("change", () => store("skCount", count()));
  $("sk-len").onchange = () => store("skLen", $("sk-len").value);
  $("sk-lang").onchange = () => store("skLang", $("sk-lang").value);

  $("sk-go").onclick = async () => {
    if (BUSY) return;
    const n = count(), avg = V.average.claude.cost; fail("");
    if (ENGINE === "claude" && !await ask(`${texts(n)} mit Claude schreiben?`, `Das kostet ${avg ? `etwa ${money(avg * n)}` : `grob geschätzt ${money(0.1 * n)} bis ${money(0.3 * n)}`} über deinen Claude-Schlüssel. Mit dem lokalen Modell ist es kostenlos.`, "Schreiben")) return;
    BUSY = true; drawOrder();
    try { await post("start", { count: n, presets: [...PICK], language: $("sk-lang").value, length: $("sk-len").value, provider: ENGINE, wish: $("sk-wish").value }); await load(); }
    catch (e) { fail(e.message); }
    BUSY = false; drawOrder();
  };

  /* ---------- Fortschritt */
  function drawRun() {
    const r = V.running, left = V.waiting + (r ? 1 : 0), show = left > 0;
    $("sk-run").hidden = !show; $("skcnt").hidden = !show; $("skcnt").textContent = left;
    if (!show) return;
    const held = !!V.halted;
    $("sk-spin").hidden = held; $("sk-halt").hidden = held; $("sk-resume").hidden = !held;
    $("sk-state").textContent = held ? `Pause: ${left === 1 ? "1 Text fehlt" : left + " Texte fehlen"} noch` : left === 1 ? "Schreibt den letzten Text" : `Schreibt, noch ${texts(left)}`;
    $("sk-what").textContent = held ? V.halted : r ? [r.name + (r.topic ? ": " + r.topic : ""), r.label + " …"].join(" · ") : "Gleich geht es los …";
    $("sk-prog").hidden = held; $("sk-prog").firstElementChild.style.width = (r && r.total ? Math.max(4, 100 * r.done / r.total) : 4) + "%";
    $("sk-live").hidden = held || !r || !r.text; $("sk-live").innerHTML = r ? `<div>${esc(r.text)}</div>` : "";
  }
  const act = async (a, b) => { try { const r = await post(a, b); await load(); return r; } catch (e) { toast("Das ging nicht", e.message, "bad"); return null; } };
  $("sk-halt").onclick = () => act("halt");
  $("sk-resume").onclick = () => act("resume");
  $("sk-drop").onclick = async () => { if (await ask("Rest verwerfen?", "Die noch nicht geschriebenen Texte entfallen. Fertige Texte bleiben.", "Verwerfen")) act("drop"); };

  /* ---------- Liste */
  const fits = (i, f = FILTER) => f === "all" || (i.status === "Fehler" ? f === "bad" : f === (i.videos ? "used" : "new"));
  const shown = () => ITEMS.filter(i => fits(i));
  function drawList() {
    if (FILTER === "bad" && !ITEMS.some(i => fits(i, "bad"))) FILTER = "new";
    $("sk-filter").innerHTML = FILTERS.map(([f, t]) => [f, t, ITEMS.filter(i => fits(i, f)).length]).filter(([f, , n]) => f !== "bad" || n)
      .map(([f, t, n]) => `<button type="button" data-f="${f}" aria-pressed="${f === FILTER}" class="${f === FILTER ? "on" : ""}">${t} (${n})</button>`).join("");
    const list = shown(), row = i => {
      if (i.status === "Fehler") return `<div class="li" data-id="${i.id}"><input type="checkbox" ${MARK.has(i.id) ? "checked" : ""} aria-label="Auswählen"><div class="tx"><b>${esc(i.name + (i.topic ? ": " + i.topic : ""))}</b><div class="errbox">${esc(i.error)}</div></div><button class="btn" data-a="retry">Noch einmal</button></div>`;
      const p = i.params, about = [i.name, p.parts > 1 ? p.parts + " Parts" : "", `etwa ${i.seconds} s`, OPT.languages[i.language], i.provider === "claude" ? "Claude" + (i.cost ? ", " + money(i.cost) : "") : ""].filter(Boolean).join(" · ");
      return `<div class="li sk-row" data-id="${i.id}"><input type="checkbox" ${MARK.has(i.id) ? "checked" : ""} aria-label="„${esc(i.title)}“ auswählen"><div class="tx"><b>${esc(i.title)}</b><span class="hint">${esc(i.body)}</span><span class="tiny">${esc(about)}</span></div>${i.videos ? `<span class="tag">Video${i.videos > 1 ? "s: " + i.videos : " erstellt"}</span>` : ""}<button class="btn" data-a="open">Lesen</button><button class="btn" data-a="make">Video erstellen</button></div>`;
    };
    $("sk-list").innerHTML = list.map(row).join("") || `<p class="hint">${ITEMS.length ? "Hier ist gerade nichts." : "Noch keine Texte. Klick oben auf den Knopf, dann füllt sich die Liste."}</p>`;
    drawMark();
  }
  function drawMark() {
    const list = shown(), on = list.filter(i => MARK.has(i.id)), ready = on.filter(i => i.status === "fertig").length;
    $("sk-all").checked = !!on.length && on.length === list.length; $("sk-all").indeterminate = !!on.length && on.length < list.length; $("sk-all").disabled = !list.length;
    $("sk-del").disabled = !on.length; $("sk-make").disabled = !ready;
    $("sk-make").querySelector("span").textContent = ready ? `${ready} ${ready === 1 ? "Video" : "Videos"} erstellen` : "Videos erstellen";
  }
  const marked = () => shown().filter(i => MARK.has(i.id));
  $("sk-filter").onclick = e => { const b = e.target.closest("[data-f]"); if (b) { FILTER = b.dataset.f; MARK.clear(); drawList(); } };
  $("sk-all").onchange = e => { for (const i of shown()) e.target.checked ? MARK.add(i.id) : MARK.delete(i.id); drawList(); };
  $("sk-list").onclick = e => {
    const r = e.target.closest("[data-id]"); if (!r) return; const id = r.dataset.id, a = e.target.closest("[data-a]")?.dataset.a, i = ITEMS.find(x => x.id === id);
    if (e.target.type === "checkbox") { e.target.checked ? MARK.add(id) : MARK.delete(id); drawMark(); }
    else if (a === "make") make([i], e.target.closest("button"));
    else if (a === "retry") act("retry", { id });
    else if (i.status === "fertig") show(i);
  };

  /* Fehlt eine Stimme noch, wird sie gleich mitgeladen: ein Klick soll reichen. */
  async function voices(items) {
    for (const v of new Set(items.map(i => i.params.voice))) {
      if (packageOf(v) && !packageOf(v).installed) { toast("Lade zuerst die Stimme", `etwa ${packageOf(v).mb} MB`); await loadPackage(packageOf(v).id); }
      if (packageOf(v) && !packageOf(v).installed) return false;
    }
    return true;
  }
  async function make(items, button) {
    if (button.disabled) return false;
    button.disabled = true;
    try {
      if (!await voices(items)) return false;
      const r = await post("videos", { ids: items.map(i => i.id), visual: $("sk-look").value });
      toast(r.count === 1 ? "Video ist eingereiht" : `${r.count} Videos sind eingereiht`, "Den Fortschritt siehst du unten und in „Aufträge“.", "ok");
      items.forEach(i => MARK.delete(i.id)); poll(); await load(); return true;
    } catch (e) { toast("Das ging nicht", e.message, "bad"); return false; }
    finally { button.disabled = false; drawMark(); }
  }
  $("sk-make").onclick = () => make(marked().filter(i => i.status === "fertig"), $("sk-make"));
  async function remove(ids) {
    if (!await ask(ids.length === 1 ? "Text löschen?" : `${ids.length} Texte löschen?`, "Fertige Videos bleiben erhalten.", "Löschen")) return false;
    ids.forEach(i => MARK.delete(i)); return !!await act("delete", { ids });
  }
  $("sk-del").onclick = () => remove(marked().map(i => i.id));

  /* ---------- Ein Text */
  function info() { const w = countWords($("sk-body").value), p = OPEN.params; $("sk-info").textContent = `${w} Wörter, etwa ${Math.round(w / wps(OPEN.language, +p.speed, p.voice))} Sekunden gesprochen`; }
  function show(i) {
    OPEN = i; $("sk-title").value = i.title; $("sk-body").value = i.body; $("sk-derr").textContent = "";
    $("sk-meta").textContent = [i.name, i.topic].filter(Boolean).join(": "); info(); dlg.showModal(); $("sk-body").scrollTop = 0;
  }
  $("sk-body").oninput = info;
  /* Speichert Änderungen. false = ging nicht, der Dialog bleibt offen und nichts geht verloren. */
  async function keep() {
    const title = $("sk-title").value.trim(), body = $("sk-body").value.trim(); $("sk-derr").textContent = "";
    if (title === OPEN.title && body === OPEN.body) return true;
    try { await post("save", { id: OPEN.id, title, body }); await load(); OPEN = ITEMS.find(i => i.id === OPEN.id) || OPEN; return true; } catch (e) { $("sk-derr").textContent = e.message; return false; }
  }
  const leave = async () => { if (await keep()) dlg.close(); };
  $("sk-x").onclick = leave; dlg.oncancel = e => { e.preventDefault(); leave(); };
  $("sk-dmake").onclick = async () => { if (await keep() && await make([OPEN], $("sk-dmake"))) dlg.close(); };
  $("sk-ddel").onclick = async () => { if (await remove([OPEN.id])) dlg.close(); };
  const params = async () => { const p = await post("params", { id: OPEN.id }); if ($("sk-look").value) p.visual = $("sk-look").value; return p; };
  $("sk-dplan").onclick = async () => { if (!await keep()) return; try { const p = await params(); dlg.close(); window.planVideo({ kind: "own", params: p }); } catch (e) { $("sk-derr").textContent = e.message; } };
  $("sk-dopen").onclick = async () => {
    if (!await keep()) return;
    try {
      const p = await params(); dlg.close(); setMode("own");
      $("story").value = LTEXT = p.story; STORY_ID = null; SOURCE = p.source; showSource(); setLang(p.language);
      if (OPT.profiles[p.profile]) { $("profile").value = p.profile; syncProfile(); }
      if ([...$("voice").options].some(o => o.value === p.voice)) { $("voice").value = p.voice; $("speed").value = p.speed; voiceHint(); }
      if (![...$("parts").options].some(o => o.value === String(p.parts))) $("parts").add(new Option(p.parts, p.parts));
      $("parts").value = String(p.parts); $("secs").value = p.part_seconds;
      LOOK = p.visual; document.querySelectorAll(".look").forEach(x => x.classList.toggle("on", x.dataset.l === LOOK));
      go("create"); showLook(); est();
    } catch (e) { toast("Das ging nicht", e.message, "bad"); }
  };

  /* ---------- Laden */
  async function load() {
    clearTimeout(TIMER);
    let v; try { v = await api("/api/skripte" + (V ? "?rev=" + V.rev : "")); } catch (e) { TIMER = setTimeout(load, 5000); return; }
    V = v;
    if (v.items) { ITEMS = v.items.sort((a, b) => (b.written || b.created) - (a.written || a.created)); const ids = new Set(ITEMS.map(i => i.id)); MARK = new Set([...MARK].filter(i => ids.has(i))); drawList(); }
    const writing = !v.halted && (v.running || v.waiting);
    if (WROTE && !v.running && !v.waiting) toast("Alle Texte sind geschrieben", "Du findest sie unter „Skripte“.", "ok");
    WROTE = !!writing; drawRun(); drawOrder();
    const here = page.classList.contains("on") && !document.hidden;
    TIMER = setTimeout(load, writing ? (here ? 1200 : 5000) : here ? 5000 : 30000);
  }
  window.loadSkripte = async () => {
    const [p, ai] = await Promise.all([api("/api/presets"), api("/api/skripte/ki")]).catch(() => []);
    if (p) { KINDS = p.presets; PICK = new Set([...PICK].filter(k => KINDS.some(x => x.id === k))); }
    if (ai) { AI = ai; ENGINE ??= ai.chosen; }
    await load();
  };
  (async () => {
    while (!OPT) await new Promise(r => setTimeout(r, 50));
    fill($("sk-lang"), langItems(), localStorage.skLang in OPT.languages ? localStorage.skLang : $("lang").value || "de");
    fill($("sk-look"), [["", "Passend zum Thema"], ...OPT.looks.map(l => [l.id, l.name])]);
    if (LENGTHS.some(l => l[0] === localStorage.skLen)) $("sk-len").value = localStorage.skLen;
    if (+localStorage.skCount) $("sk-count").value = localStorage.skCount;
    try { PICK = new Set(JSON.parse(localStorage.skKinds || "[]")); } catch (e) {}
    window.dressFields?.(page);
    if (location.hash === "#skripte") go("skripte"); else load();
  })();
})();
