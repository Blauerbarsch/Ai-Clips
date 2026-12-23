/* Speicherort: Karte in den Einstellungen, Ordner-Auswahl und Hinweis, wenn Videos noch nicht kopiert sind. */
(() => {
  const post = (a, b = {}) => api("/api/storage/" + a, b);
  let S = null, CUR = null, PW = "", NOTE = "";

  window.storageTag = x => x.pending ? '<span class="tiny" style="color:var(--warn)">Noch nicht am Speicherort, liegt im Programmordner</span>'
    : x.at ? `<span class="tiny">Liegt auf ${esc(x.at)}</span>` : x.also ? `<span class="tiny">Auch auf ${esc(x.also)}</span>` : "";

  const banner = document.createElement("div");
  banner.className = "li"; banner.hidden = true; banner.style.marginBottom = "18px"; banner.style.display = "none";
  document.querySelector(".content").prepend(banner);

  const dlg = document.createElement("dialog");
  dlg.setAttribute("aria-label", "Speicherort wählen");
  document.body.append(dlg);

  function draw() {
    const k = S.location.kind, n = S.pending.length;
    $("storage").innerHTML = `<div class="li" style="align-items:flex-start"><div class="tile">${ICON("dl")}</div><div class="tx">
      <b style="white-space:normal;word-break:break-all">${k === "local" ? "Im Programmordner" : esc(S.label)}</b>
      <span class="hint" style="display:block">${k === "local" ? esc(S.local) : (k === "smb" ? "Netzwerk-Freigabe" : "Eigener Ordner") + ". Videos werden hier fertig gerendert und danach dorthin kopiert."}</span>
      <div class="hint" id="stmsg" role="status" style="display:block;margin-top:6px">${esc(NOTE)}</div>
      <div class="actions" style="margin-top:10px"><button class="btn" data-st="folder">Ordner wählen</button><button class="btn" data-st="smb">Netzwerk-Freigabe (SMB)</button>
      ${k === "local" ? "" : '<button class="btn" data-st="check">Testen</button><button class="btn" data-st="local">Nur im Programmordner</button>'}</div>
      ${k === "local" ? "" : `<div style="display:flex;align-items:center;gap:14px;margin-top:14px"><button class="toggle ${S.keep_local ? "on" : ""}" data-st="keep" role="switch" aria-checked="${S.keep_local}" aria-label="Zusätzlich auf diesem PC behalten"></button><span>Zusätzlich auf diesem PC behalten<br><span class="tiny">Aus: Nach geprüfter Kopie wird das Video hier gelöscht.</span></span></div>`}
      </div></div><p class="hint">Schon vorhandene Videos bleiben, wo sie sind, und stehen weiter in der Bibliothek.</p>`;
    const act = { folder: () => openFolder(), smb: () => openSmb(), check, local: () => save({ kind: "local" }), keep: () => run(() => post("keep_local", { on: !S.keep_local })) };
    $("storage").querySelectorAll("[data-st]").forEach(b => b.onclick = act[b.dataset.st]);
    banner.style.display = n ? "flex" : "none"; banner.hidden = !n;
    if (n) {
      banner.innerHTML = `<span class="dot warn"></span><div class="tx"><b style="white-space:normal">${n === 1 ? "1 Video ist" : n + " Videos sind"} noch nicht am Speicherort</b>
        <span class="hint" style="display:block">${esc(S.pending[0].error)} ${n === 1 ? "Es liegt" : "Sie liegen"} sicher im Programmordner. AI Clips versucht es alle paar Minuten neu.</span></div><button class="btn">Jetzt versuchen</button>`;
      banner.querySelector("button").onclick = async e => { e.target.disabled = true; e.target.textContent = "Kopiere …"; await post("retry").catch(() => {}); load(); };
    }
  }
  async function load() { try { const n = await api("/api/storage"); if (JSON.stringify(n) !== JSON.stringify(S)) { S = n; draw(); } } catch (e) { /* Server startet neu */ } }
  async function run(fn) { try { S = await fn(); draw(); } catch (e) { NOTE = e.message; draw(); } }
  async function check() { $("stmsg").textContent = "Teste …"; await run(async () => { const r = await post("check"); NOTE = `Schreiben klappt, ${r.free_gb} GB frei.`; return r; }); }
  async function save(b) { await run(async () => { const r = await post("set", b); NOTE = b.kind === "local" ? "" : `Gespeichert. Schreiben klappt, ${r.free_gb} GB frei.`; return r; }); }

  const head = t => `<div style="display:flex;align-items:center;margin-bottom:10px"><b>${t}</b><span class="sp"></span><button class="ib" data-close aria-label="Schließen">${ICON("x")}</button></div>`;
  const show = html => { dlg.innerHTML = html; dlg.querySelector("[data-close]").onclick = () => dlg.close(); if (!dlg.open) dlg.showModal(); };
  dlg.addEventListener("close", () => { PW = ""; dlg.innerHTML = ""; });

  function openSmb() {
    const l = S.location.kind === "smb" ? S.location : {};
    show(head("Netzwerk-Freigabe (SMB)") + `<form><div class="row"><div><label for="sm-server">Gerät (Name oder IP-Adresse)</label><input type="text" id="sm-server" placeholder="192.168.178.20" value="${esc(l.server)}" autocomplete="off"></div>
      <div><label for="sm-share">Freigabe</label><input type="text" id="sm-share" placeholder="Videos" value="${esc(l.share)}" autocomplete="off"></div>
      <div><label for="sm-user">Benutzername</label><input type="text" id="sm-user" placeholder="leer = ohne Anmeldung" value="${esc(l.user)}" autocomplete="off"></div>
      <div><label for="sm-pw">Passwort</label><input type="password" id="sm-pw" placeholder="${S.has_password ? "gespeichert" : ""}" autocomplete="new-password"></div></div>
      <p class="tiny">Das Passwort wird nur auf diesem PC gespeichert, in einer Datei, die nur dein Benutzer lesen kann.</p>
      <div class="err"></div><div class="actions"><button class="btn pri">Verbinden</button></div></form>`);
    dlg.querySelector("form").onsubmit = e => { e.preventDefault(); PW = $("sm-pw").value;
      browse({ kind: "smb", server: $("sm-server").value, share: $("sm-share").value, user: $("sm-user").value, port: l.port }); };
  }
  const openFolder = () => { show(head("Ordner wählen") + '<p class="hint">Lade …</p><div class="err"></div>'); browse(S.location.kind === "folder" ? S.location : { kind: "folder" }, true); };

  async function browse(loc, fallback) {
    const btns = dlg.querySelectorAll("button:not([data-close])"), err = dlg.querySelector(".err");
    btns.forEach(b => b.disabled = true); if (err) err.textContent = "";
    try { CUR = await post("browse", { ...loc, password: PW }); if (dlg.open) picker(); }
    catch (e) { if (fallback && loc.path) return browse({ kind: "folder" });
      btns.forEach(b => b.disabled = false); if (err) err.textContent = e.message; }
  }
  function picker() {
    const c = CUR, l = c.location, smb = l.kind === "smb";
    const at = p => smb ? { ...l, folder: p } : { kind: "folder", path: p };
    const join = d => smb ? (l.folder ? l.folder + "/" : "") + d : l.path.replace(/[\\/]$/, "") + c.sep + d;
    show(head("Ordner wählen") + (smb ? "" : `<div class="chips">${c.shortcuts.map((s, i) => `<button data-sc="${i}">${esc(s.name)}</button>`).join("")}</div>`) +
      `<div style="display:flex;gap:8px;align-items:center;margin-bottom:10px"><button class="btn" data-up ${c.parent === null ? "disabled" : ""}>Zurück</button><b style="word-break:break-all">${esc(c.label)}</b></div>
      <div style="max-height:44vh;overflow:auto;border:1px solid var(--line);border-radius:9px;padding:6px;display:flex;flex-direction:column;gap:4px">${c.dirs.map((d, i) => `<button class="btn" style="justify-content:flex-start;text-align:left;word-break:break-all" data-d="${i}">${esc(d)}</button>`).join("") || '<span class="hint">Keine Unterordner.</span>'}</div>
      <form style="display:flex;gap:8px;margin-top:10px"><input type="text" placeholder="Neuer Ordner" aria-label="Name für neuen Ordner"><button class="btn">Anlegen</button></form>
      <div class="err" role="alert"></div><div class="actions"><button class="btn pri" data-take>Diesen Ordner nehmen</button></div>`);
    dlg.querySelectorAll("[data-sc]").forEach(b => b.onclick = () => browse(at(c.shortcuts[+b.dataset.sc].path)));
    dlg.querySelectorAll("[data-d]").forEach(b => b.onclick = () => browse(at(join(c.dirs[+b.dataset.d]))));
    dlg.querySelector("[data-up]").onclick = () => browse(at(c.parent));
    dlg.querySelector("form").onsubmit = e => { e.preventDefault(); const n = e.target.querySelector("input").value.trim(); if (n) browse({ ...l, mkdir: n }); };
    dlg.querySelector("[data-take]").onclick = async e => { const b = e.target, err = dlg.querySelector(".err"); b.disabled = true; b.textContent = "Teste …"; err.textContent = "";
      try { const r = await post("set", { ...l, password: PW }); NOTE = `Gespeichert. Schreiben klappt, ${r.free_gb} GB frei.`; S = r; draw(); dlg.close(); }
      catch (x) { err.textContent = x.message; b.disabled = false; b.textContent = "Diesen Ordner nehmen"; } };
  }
  load(); setInterval(load, 30000);
  if (location.hash === "#library") loadLib();
})();
