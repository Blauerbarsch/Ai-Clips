/* Einrichtung: Übersicht mit Ampel, Knöpfe je Punkt und „Alles einrichten“. Schnittstelle: rvf/setup.py */
(() => {
  const post = (a, b = {}) => api("/api/setup/" + a, b);
  const page = $("pg-setup");
  let S = null, T = null, timer = null;
  const GERMAN = "voice:de_DE-thorsten-medium";

  page.innerHTML = `
    <div class="card" id="su-head" style="display:flex;gap:16px;align-items:center;flex-wrap:wrap">
      <span class="dot" id="su-dot" style="width:14px;height:14px;margin:0"></span>
      <div style="flex:1;min-width:240px"><b id="su-title" style="font-size:17px">Prüfe …</b><div class="hint" id="su-sub" role="status"></div></div>
      <button class="btn" id="su-check">${ICON("refresh")}Neu prüfen</button><button class="btn pri" id="su-all">${ICON("zap")}Alles einrichten</button></div>
    <div class="card" id="su-run" hidden style="margin-top:14px">
      <div style="display:flex;gap:12px;align-items:center"><div class="spin" id="su-spin"></div><b id="su-label" style="flex:1"></b><button class="btn" id="su-cancel">Abbrechen</button></div>
      <div class="prog" id="su-prog"><i></i></div><div class="err" id="su-err" style="white-space:pre-line"></div>
      <details id="su-logbox" style="margin-top:6px"><summary class="hint" style="cursor:pointer">Protokoll</summary><pre id="su-log"></pre></details></div>
    <h2>Das braucht AI Clips</h2><div class="list" id="su-need"></div>
    <h2>Freiwillig</h2><div class="list" id="su-opt"></div>
    <h2>Probelauf</h2>
    <div class="li"><div class="tile b">${ICON("play")}</div><div class="tx"><b>Geht wirklich alles?</b><span class="hint" id="su-test" style="display:block"></span></div>
      <img id="su-img" alt="Bild aus dem Probelauf" hidden style="height:110px;border-radius:8px"><button class="btn" id="su-try">Probelauf starten</button></div>`;

  const dlg = document.createElement("dialog");
  dlg.setAttribute("aria-label", "Einrichten bestätigen");
  document.body.append(dlg);

  const size = mb => mb >= 1000 ? (mb / 1000).toLocaleString("de", { maximumFractionDigits: 1 }) + " GB" : mb + " MB";
  const color = { ok: "ok", warn: "warn", bad: "bad" }, word = { ok: "Grün", warn: "Gelb", bad: "Rot" };
  const running = () => T && T.status === "läuft";
  const actions = () => S.items.flatMap(i => i.actions);

  function row(i) {
    const btns = i.actions.map(a => `<button class="btn" data-act="${esc(a.id)}"${running() ? " disabled" : ""}>${esc(a.label)}</button>`).join("");
    return `<div class="li"><span class="dot ${color[i.state]}" role="img" aria-label="${word[i.state]}" style="flex:none;margin:0"></span>
      <div class="tx"><b>${esc(i.name)}</b><span class="hint" style="display:block">${esc(i.text)}</span>
      ${i.detail ? `<details><summary class="tiny" style="cursor:pointer">Details</summary><pre>${esc(i.detail)}</pre></details>` : ""}</div>${btns}</div>`;
  }

  function draw() {
    if (!S) return;
    const todo = actions().filter(a => a.missing);
    $("su-dot").className = "dot " + (S.ready ? "ok" : "bad");
    $("su-title").textContent = S.ready ? "Alles bereit, du kannst Videos rendern" : S.bad === 1 ? "1 Punkt fehlt noch" : S.bad + " Punkte fehlen noch";
    $("su-sub").textContent = S.ready ? (todo.length ? "Es gibt nur noch freiwillige Extras." : "Es gibt nichts zu tun.") : running() ? "Fehlende Teile werden gerade geladen. Das dauert ein paar Minuten." : "Klick auf „Alles einrichten“. Du siehst vorher, was geladen wird.";
    $("su-all").disabled = running() || !todo.length; $("su-check").disabled = running();
    $("su-need").innerHTML = S.items.filter(i => i.need).map(row).join("");
    $("su-opt").innerHTML = S.items.filter(i => !i.need).map(row).join("");
    page.querySelectorAll("[data-act]").forEach(b => b.onclick = () => ask([actions().find(a => a.id === b.dataset.act)], false));
    $("scnt").hidden = S.ready; $("scnt").textContent = S.bad;
    const t = S.test;
    $("su-test").textContent = !t ? "Spricht einen Satz und zeichnet ein Bild, dauert etwa eine Minute. Es entsteht kein Video." :
      (t.ok ? "Hat geklappt" : "Ist fehlgeschlagen") + " am " + new Date(t.at * 1000).toLocaleString("de", { dateStyle: "short", timeStyle: "short" }) + (t.ok ? "." : ": " + t.error);
    $("su-img").hidden = !(t && t.ok); if (t && t.ok) { const u = "/api/setup/test.png?" + t.at; if (!$("su-img").src.endsWith(u)) $("su-img").src = u; }
    $("su-try").disabled = running() || !S.ready;
  }

  /* Vor jedem Download: was, wie groß, wohin, welche Lizenz */
  function ask(list, all) {
    const box = (a, n) => `<label style="display:flex;gap:10px;align-items:flex-start;margin:0;padding:10px 0;border-top:1px solid var(--line);color:var(--ink)">
      ${all ? `<input type="checkbox" data-n="${n}" ${a.auto ? "checked" : ""} style="margin-top:4px">` : ""}<span style="flex:1;min-width:0"><b>${esc(a.what)}</b>
      <span class="hint" style="display:block">${a.download_mb ? `Download etwa ${size(a.download_mb)}, belegt etwa ${size(a.disk_mb)}` : "Kein Download"}. ${esc(a.note)}</span>
      <span class="hint" style="display:block;word-break:break-all">Ziel: ${esc(a.target)}</span>
      <span class="hint" style="display:block">Lizenz: ${a.license_url ? `<a href="${esc(a.license_url)}" target="_blank" rel="noopener">${esc(a.license)}</a>` : esc(a.license)}</span></span></label>`;
    dlg.innerHTML = `<h2 style="margin-top:0">${all ? "Alles einrichten" : esc(list[0].label)}</h2><div style="max-height:58vh;overflow:auto">${list.map(box).join("")}</div>
      <p class="hint" id="su-sum" role="status"></p><div class="actions"><button class="btn pri" id="su-go">Los geht’s</button><button class="btn" id="su-no">Abbrechen</button></div>`;
    const picked = () => all ? [...dlg.querySelectorAll("[data-n]:checked")].map(c => list[c.dataset.n]) : list;
    const sum = () => { const p = picked(), mb = p.reduce((s, a) => s + a.download_mb, 0), disk = p.reduce((s, a) => s + a.disk_mb, 0), low = disk / 1000 + 1 > S.free_gb;
      $("su-sum").textContent = `Zusammen etwa ${size(mb)} Download, ${size(disk)} Platz. Frei sind ${S.free_gb} GB.` + (low ? " Das reicht nicht." : ""); $("su-go").disabled = !p.length || low; };
    dlg.querySelectorAll("[data-n]").forEach(c => c.onchange = sum); sum();
    $("su-no").onclick = () => dlg.close();
    $("su-go").onclick = () => { const ids = picked().map(a => a.id); dlg.close(); run(ids); };
    dlg.showModal();
  }

  async function run(ids) {
    try { T = await post("run", { ids }); } catch (e) { T = { status: "Fehler", error: e.message, log: "" }; }
    show(); draw(); watch();
  }
  function show() {
    const on = T && T.status;
    $("su-run").hidden = !on; if (!on) return;
    const r = running();
    $("su-spin").hidden = !r; $("su-cancel").hidden = !r; $("su-prog").hidden = !r;
    $("su-label").textContent = r ? `Schritt ${T.step || 1} von ${T.steps}: ${T.label}${T.pct != null ? ` (${Math.floor(T.pct)} %)` : ""}`
      : { fertig: "Fertig eingerichtet", abgebrochen: "Abgebrochen. Beim nächsten Mal geht es dort weiter.", Fehler: "Nicht alles hat geklappt" }[T.status];
    $("su-prog").firstElementChild.style.width = (r ? 100 * (Math.max(0, (T.step || 1) - 1) + (T.pct || 0) / 100) / T.steps : 100) + "%";
    $("su-err").textContent = T.error || "";
    const l = $("su-log"), end = l.scrollTop + l.clientHeight > l.scrollHeight - 30; l.textContent = T.log || ""; if (end) l.scrollTop = l.scrollHeight;
  }
  function watch() {
    clearTimeout(timer); if (!running()) return;
    timer = setTimeout(async () => { try { T = await post("status"); } catch (e) { /* gleich noch einmal */ } show(); if (running()) watch(); else { await load(); loadStatus(); } }, 700);
  }
  async function load() {
    $("su-check").disabled = true;
    try { S = await post("check"); if (S.task) T = S.task; show(); draw(); watch(); }
    catch (e) { $("su-title").textContent = "Prüfung nicht möglich"; $("su-sub").textContent = e.message; $("su-check").disabled = false; }
  }
  window.loadSetup = load;
  $("su-check").onclick = () => { $("su-title").textContent = "Prüfe …"; load(); };
  $("su-all").onclick = () => ask(actions().filter(a => a.missing), true);
  $("su-cancel").onclick = async () => { $("su-cancel").disabled = true; await post("cancel").catch(() => {}); $("su-cancel").disabled = false; };
  $("su-try").onclick = () => run(["test"]);

  /* Beim allerersten Start von selbst öffnen, danach nur noch die Zahl in der Seitenleiste */
  load().then(() => {
    // Windows-Setup: Nötiges ohne Nachfrage laden, Umfang und Lizenzen standen schon im Setup. Nach einem Fehler entscheidet der Nutzer.
    if (S && S.release && !S.ready && !S.task) {
      const ids = S.items.filter(i => i.need && i.state === "bad").flatMap(i => i.actions).filter(a => a.missing).map(a => a.id);
      if (actions().some(a => a.id === GERMAN && a.missing)) ids.push(GERMAN);
      go("setup"); if (ids.length) run(ids);
    }
    if (S && !S.seen) { post("seen").catch(() => {}); go("setup"); } });
})();
