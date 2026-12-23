/* Einrichtung: oben „Alles“ und ein Knopf, darunter jedes Teil mit eigenem Haken und Pfeil. Schnittstelle: rvf/setup.py */
(() => {
  const post = (a, b = {}) => api("/api/setup/" + a, b);
  const page = $("pg-setup");
  const INFO = ["disk", "gpu", "git"];            // nur Anzeige, nichts zu installieren
  let S = null, T = null, timer = null, sel = null, note = "";
  const open = new Set();

  page.innerHTML = `<style>
    #pg-setup .su{background:var(--pan);border:1px solid var(--line);border-radius:14px;margin-bottom:10px}
    #pg-setup .su-r{display:flex;gap:14px;align-items:center;padding:14px 16px}
    #pg-setup input[type=checkbox]{width:20px;height:20px;flex:none;margin:0;cursor:pointer}
    #pg-setup input:disabled{cursor:default}
    #pg-setup .su-n{flex:1;min-width:0}
    #pg-setup .su-s{color:var(--mut);font-size:13px;text-align:right;flex:none;font-variant-numeric:tabular-nums}
    #pg-setup .su-s.ok{color:var(--ok)}#pg-setup .su-s.bad{color:var(--bad)}
    #pg-setup .su-a{all:unset;cursor:pointer;width:32px;height:32px;border-radius:8px;display:grid;place-items:center;flex:none;color:var(--mut)}
    #pg-setup .su-a:hover{background:var(--pan2);color:var(--ink)}#pg-setup .su-a:focus-visible{outline:2px solid var(--acc)}
    #pg-setup .su-a svg{width:18px;height:18px;transition:transform .15s}#pg-setup .su-a[aria-expanded=true] svg{transform:rotate(180deg)}
    #pg-setup .su-d{padding:0 16px 14px 50px}
    #pg-setup .su-c{display:flex;gap:12px;align-items:flex-start;padding:10px 0;border-top:1px solid var(--line);margin:0;color:var(--ink)}
    #pg-setup dl{display:grid;grid-template-columns:auto 1fr;gap:4px 14px;margin:8px 0 0;font-size:13px}
    #pg-setup dt{color:var(--mut)}#pg-setup dd{margin:0;overflow-wrap:anywhere}
    #pg-setup .tile{flex:none}
    </style>
    <div class="su" id="su-head"><div class="su-r" style="flex-wrap:wrap;padding:18px 16px">
      <input type="checkbox" id="su-all" aria-label="Alles auswählen">
      <label for="su-all" class="su-n" style="min-width:220px;margin:0;color:var(--ink);cursor:pointer"><b style="font-size:17px" id="su-title">Prüfe …</b><span class="hint" id="su-sum" role="status" style="display:block"></span></label>
      <button class="btn" id="su-cancel" hidden>Abbrechen</button><button class="btn pri" id="su-go" style="min-height:44px;padding:8px 20px" disabled>${ICON("zap")}<span>Installieren</span></button></div>
      <div id="su-run" hidden style="padding:0 16px 16px"><div class="prog" style="margin:0"><i id="su-bar"></i></div>
        <div class="hint" id="su-label" role="status" style="margin-top:8px"></div><div class="err" id="su-err" style="white-space:pre-line"></div>
        <div id="su-now" hidden style="margin-top:10px"><button class="btn" id="su-make">Schon das erste Video machen</button></div>
        <details style="margin-top:8px"><summary class="hint" style="cursor:pointer">Protokoll</summary><pre id="su-log"></pre></details></div></div>
    <p class="hint" id="su-note" role="status" hidden></p>
    <div id="su-list"></div>
    <p class="hint" id="su-lic">Mit „Installieren“ stimmst du den Lizenzen der ausgewählten Teile zu. Du findest sie beim Pfeil.</p>
    <h2>Dein Rechner</h2><div class="list" id="su-info"></div>
    <h2>Probelauf</h2>
    <div class="li"><div class="tile b">${ICON("play")}</div><div class="tx"><b>Geht wirklich alles?</b><span class="hint" id="su-test" style="display:block"></span></div>
      <img id="su-img" alt="Bild aus dem Probelauf" hidden style="height:110px;border-radius:8px"><button class="btn" id="su-try">Probelauf starten</button><button class="btn" id="su-check">${ICON("refresh")}Neu prüfen</button></div>`;

  const size = mb => mb >= 1000 ? (mb / 1000).toLocaleString("de", { maximumFractionDigits: 1 }) + " GB" : mb + " MB";
  const running = () => T && T.status === "läuft";
  const items = () => S.items.filter(i => !INFO.includes(i.id));
  const missing = i => i.actions.filter(a => a.missing);
  const all = () => items().flatMap(missing);
  const byId = id => all().find(a => a.id === id);
  const needed = () => items().filter(i => i.need).flatMap(missing).map(a => a.id);
  const sum = (list, k) => list.reduce((s, a) => s + a[k], 0);

  /* Auswahl. Was ein Teil voraussetzt, wird mit ausgewählt. Fällt es weg, fällt auch das Teil weg. */
  function pick(ids, on) {
    note = "";
    const add = id => { const a = byId(id); if (!a || sel.has(id)) return; sel.add(id);
      a.needs.filter(byId).forEach(n => { if (!sel.has(n)) { note = `„${a.what}“ braucht „${byId(n).what}“, das ist jetzt mit ausgewählt.`; add(n); } }); };
    const drop = id => { if (!sel.delete(id)) return; all().filter(a => sel.has(a.id) && a.needs.includes(id)).forEach(a => { note = `„${a.what}“ geht nicht ohne „${byId(id).what}“ und ist auch abgewählt.`; drop(a.id); }); };
    ids.forEach(on ? add : drop); needed().forEach(add);
  }
  function preselect() {
    if (sel) { sel = new Set([...sel].filter(byId)); needed().forEach(i => sel.add(i)); return; }
    sel = new Set(); pick(S.todo.length ? S.todo : all().filter(a => a.auto).map(a => a.id), true);
    if (sum([...sel].map(byId), "disk_mb") / 1000 + 1 > S.free_gb) { sel = new Set(needed()); note = "Wegen wenig Speicherplatz ist nur das Nötige ausgewählt."; }
    else note = "";
  }

  const facts = a => `<dl><dt>Was</dt><dd>${esc(a.what)}${a.note ? ". " + esc(a.note) : ""}</dd><dt>Größe</dt><dd>${a.download_mb ? `${size(a.download_mb)} Download, belegt ${size(a.disk_mb)}` : "kein Download"}</dd>
    <dt>Lizenz</dt><dd>${a.license_url ? `<a href="${esc(a.license_url)}" target="_blank" rel="noopener">${esc(a.license)}</a>` : esc(a.license)}</dd><dt>Ordner</dt><dd>${esc(a.target)}</dd></dl>`;

  function row(i) {
    const m = missing(i), many = i.actions.length > 1, lock = i.need || running(), on = open.has(i.id);
    const fix = i.actions.filter(a => !a.missing && !a.id.startsWith("voice:") && !a.id.startsWith("model:"));
    const child = a => a.missing ? `<label class="su-c"><input type="checkbox" data-one="${esc(a.id)}" ${lock ? "disabled" : ""}><span class="su-n"><b>${esc(a.what)}</b>
        <span class="hint" style="display:block">Lizenz: ${a.license_url ? `<a href="${esc(a.license_url)}" target="_blank" rel="noopener">${esc(a.license)}</a>` : esc(a.license)}${a.note ? ". " + esc(a.note) : ""}</span></span><span class="su-s" data-st="${esc(a.id)}" data-mb="${a.download_mb}"></span></label>`
      : `<div class="su-c"><span style="width:20px"></span><span class="su-n"><b>${esc(a.what)}</b></span><span class="su-s ok">vorhanden</span></div>`;
    return `<div class="su"><div class="su-r">
      ${m.length ? `<input type="checkbox" data-item="${esc(i.id)}" aria-label="${esc(i.name)} auswählen" ${lock ? "disabled" : ""}>`
        : `<span class="dot ${i.state}" style="width:12px;height:12px;margin:0 4px;flex:none"></span>`}
      <div class="su-n"><b>${esc(i.name)}</b>${i.need && m.length ? ' <span class="tag">nötig</span>' : ""}<span class="hint" style="display:block">${esc(i.why || i.text)}</span></div>
      <span class="su-s ${m.length ? "" : i.state === "ok" ? "ok" : ""}" ${m.length ? `data-sum="${esc(i.id)}"` : ""}>${m.length ? "" : i.state === "ok" ? "vorhanden" : i.id === "llm" ? "nicht bereit" : "nicht verfügbar"}</span>
      <button class="su-a" data-open="${esc(i.id)}" aria-expanded="${on}" aria-label="Mehr zu ${esc(i.name)}"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="m6 9 6 6 6-6"/></svg></button></div>
      <div class="su-d" ${on ? "" : "hidden"}><p class="hint" style="margin:0 0 8px">${esc(i.text)}</p>
      ${many ? i.actions.map(child).join("") : i.actions.map(facts).join("")}
      ${i.detail ? `<pre>${esc(i.detail)}</pre>` : ""}
      ${fix.length ? `<div class="actions" style="margin:12px 0 0">${fix.map(a => `<button class="btn" data-fix="${esc(a.id)}" ${running() ? "disabled" : ""}>${esc(a.label)}</button>`).join("")}</div>` : ""}</div></div>`;
  }

  function draw() {
    if (!S) return;
    document.querySelectorAll("[data-llm]").forEach(e => window.offerLlm(e));
    $("su-list").innerHTML = items().map(row).join("");
    $("su-info").innerHTML = S.items.filter(i => INFO.includes(i.id)).map(i => `<div class="li"><span class="dot ${i.state}" style="flex:none;margin:0"></span><div class="tx"><b>${esc(i.name)}</b><span class="hint" style="display:block">${esc(i.text)}</span></div></div>`).join("");
    const q = (s, f) => page.querySelectorAll(s).forEach(f);
    q("[data-item]", c => c.onchange = () => { pick(missing(S.items.find(i => i.id === c.dataset.item)).map(a => a.id), c.checked); marks(); });
    q("[data-one]", c => c.onchange = () => { pick([c.dataset.one], c.checked); marks(); });
    q("[data-open]", b => b.onclick = () => { const id = b.dataset.open, on = !open.has(id); on ? open.add(id) : open.delete(id);
      b.setAttribute("aria-expanded", on); b.closest(".su").querySelector(".su-d").hidden = !on; });
    q("[data-fix]", b => b.onclick = () => run([b.dataset.fix]));
    $("scnt").hidden = S.ready; $("scnt").textContent = S.bad;
    const t = S.test;
    $("su-test").textContent = !t ? "Spricht einen Satz und zeichnet ein Bild, dauert etwa eine Minute. Es entsteht kein Video." :
      (t.ok ? "Hat geklappt" : "Ist fehlgeschlagen") + " am " + new Date(t.at * 1000).toLocaleString("de", { dateStyle: "short", timeStyle: "short" }) + (t.ok ? "." : ": " + t.error);
    $("su-img").hidden = !(t && t.ok); if (t && t.ok) { const u = "/api/setup/test.png?" + t.at; if (!$("su-img").src.endsWith(u)) $("su-img").src = u; }
    marks();
  }

  /* Haken, Größen und Fortschritt, ohne die Liste neu aufzubauen */
  function marks() {
    if (!S) return;
    const r = running(), list = [...sel].map(byId).filter(Boolean), every = all(), st = (T && T.states) || {};
    const part = (c, ids) => { const n = ids.filter(i => sel.has(i)).length; c.checked = n > 0 && n === ids.length; c.indeterminate = n > 0 && n < ids.length; };
    const state = ids => { const s = ids.map(i => st[i]).filter(Boolean);
      return s.includes("läuft") ? "läuft" : s.includes("Fehler") ? "Fehler" : s.includes("wartet") ? "wartet" : s.length ? "fertig" : ""; };
    const show = (el, ids, text) => { const s = state(ids), cur = r && s === "läuft";
      el.textContent = cur ? (T.pct != null ? Math.floor(T.pct) + " %" : "lädt …") : s && (r || s === "Fehler") ? s : text;
      el.className = "su-s" + (s === "fertig" && r ? " ok" : s === "Fehler" ? " bad" : ""); };
    page.querySelectorAll("[data-item]").forEach(c => part(c, missing(S.items.find(i => i.id === c.dataset.item)).map(a => a.id)));
    page.querySelectorAll("[data-one]").forEach(c => c.checked = sel.has(c.dataset.one));
    page.querySelectorAll("[data-st]").forEach(e => show(e, [e.dataset.st], size(+e.dataset.mb)));
    page.querySelectorAll("[data-sum]").forEach(e => { const m = missing(S.items.find(i => i.id === e.dataset.sum)), p = m.filter(a => sel.has(a.id));
      show(e, m.map(a => a.id), p.length ? size(sum(p, "download_mb")) : m.length > 1 ? "nicht gewählt" : size(sum(m, "download_mb"))); });
    const c = $("su-all"); part(c, every.map(a => a.id)); c.disabled = r || !every.length; c.hidden = !every.length;
    const low = sum(list, "disk_mb") / 1000 + 1 > S.free_gb;
    $("su-title").textContent = r ? "Wird eingerichtet" : !every.length ? "Alles ist installiert" : "Alles";
    $("su-sum").textContent = !every.length ? "Es gibt nichts zu tun." : `Ausgewählt: ${size(sum(list, "download_mb"))} Download, belegt ${size(sum(list, "disk_mb"))}. Frei sind ${S.free_gb.toLocaleString("de")} GB.` +
      (low ? " Das reicht nicht, bitte etwas abwählen." : S.ready && !list.length ? " Du kannst schon Videos machen, der Rest ist freiwillig." : "");
    $("su-go").hidden = r || !every.length; $("su-go").disabled = !list.length || low;
    $("su-go").lastElementChild.textContent = S.todo.length && !r ? "Weiter installieren" : "Installieren";
    $("su-lic").hidden = !every.length; $("su-note").hidden = !note; $("su-note").textContent = note;
    $("su-check").disabled = r; $("su-try").disabled = r || !S.ready;
  }

  function show() {
    const on = T && T.status, r = running();
    $("su-run").hidden = !on; $("su-cancel").hidden = !r; if (!on) return;
    $("su-bar").parentElement.hidden = !r; $("su-bar").style.width = T.total_pct + "%";
    $("su-label").textContent = r ? `Teil ${T.step || 1} von ${T.steps}: ${T.label}${T.pct != null ? ` (${Math.floor(T.pct)} %)` : ""}`
      : { fertig: "Fertig eingerichtet.", abgebrochen: "Abgebrochen. Beim nächsten Mal geht es dort weiter.", Fehler: "Nicht alles hat geklappt. Der Rest ist eingerichtet, ein neuer Versuch macht nur das Fehlende." }[T.status] || "";
    $("su-err").textContent = T.error || ""; $("su-now").hidden = !(r && T.base_ready && !(T.ids || []).includes("test"));
    const l = $("su-log"), end = l.scrollTop + l.clientHeight > l.scrollHeight - 30; l.textContent = T.log || ""; if (end) l.scrollTop = l.scrollHeight;
  }
  async function run(ids) {
    try { T = await post("run", { ids }); } catch (e) { T = { status: "Fehler", error: e.message, log: "", states: {} }; }
    note = ""; show(); draw(); watch();
  }
  function watch() {
    clearTimeout(timer); if (!running()) return;
    timer = setTimeout(async () => { try { T = await post("status"); } catch (e) { /* gleich noch einmal */ } show(); marks(); if (running()) watch(); else { await load(); loadStatus(); } }, 700);
  }
  async function load() {
    $("su-check").disabled = true;
    try { S = await post("check"); if (S.task) T = S.task; preselect(); show(); draw(); watch(); }
    catch (e) { $("su-title").textContent = "Prüfung nicht möglich"; $("su-sum").textContent = e.message; $("su-check").disabled = false; }
  }
  window.loadSetup = load;
  /* Knopf „Sprachmodell einrichten“ für andere Seiten. Nennt vorher Größe und Lizenz, der Fortschritt steht dann hier. */
  window.offerLlm = el => {
    const a = S && S.items.find(i => i.id === "llm")?.actions.find(x => x.missing), r = running();
    const html = !a ? "" : `<button class="btn pri">${r ? "Einrichtung läuft, Fortschritt ansehen" : `Sprachmodell einrichten (${size(a.download_mb)})`}</button>
      <span class="hint" style="display:block;margin-top:6px">${esc(a.what)}, kostenlos.${a.note ? " " + esc(a.note) + "." : ""} Lizenz: <a href="${esc(a.license_url)}" target="_blank" rel="noopener">${esc(a.license)}</a>. Belegt ${size(a.disk_mb)}, frei sind ${S.free_gb.toLocaleString("de")} GB.</span>`;
    if (el.dataset.html === html) return;          // nicht unter dem Mauszeiger neu bauen
    el.dataset.html = html; el.innerHTML = html;
    if (a) el.querySelector("button").onclick = () => { go("setup"); if (!running()) run([a.id]); };
  };
  $("su-check").onclick = load;
  $("su-all").onchange = e => { pick(all().map(a => a.id), e.target.checked); note = ""; marks(); };
  $("su-go").onclick = () => run([...sel]);
  $("su-cancel").onclick = async () => { $("su-cancel").disabled = true; await post("cancel").catch(() => {}); $("su-cancel").disabled = false; };
  $("su-make").onclick = () => go("create");
  $("su-try").onclick = () => run(["test"]);

  /* Von selbst öffnen: beim allerersten Start und solange beim Windows-Setup noch Nötiges fehlt */
  load().then(() => { if (S && (!S.seen || S.release && !S.ready)) { post("seen").catch(() => {}); go("setup"); } });
})();
