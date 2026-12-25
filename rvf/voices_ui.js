/* Stimmen nach Sprache: laden (mit Größe und Lizenz), anhören, Hinweis zur Qualität. Wird vor dem Hauptskript geladen.
   Das Laden selbst macht rvf/setup.py (Schritt „voice:<Paket>“), damit es nur einen Weg für Downloads gibt. */
let PKG_BUSY = null;      // {id, pct} während ein Paket lädt
const voicesFor = l => OPT.voices.filter(v => OPT.voice_info[v].langs.includes(l));
const packageOf = v => { const x = OPT.voice_info[v]; return x && { id: x.package, ...OPT.packages[x.package] }; };
const langName = l => OPT.languages[l] + (OPT.native[l] && OPT.native[l] !== OPT.languages[l] ? ` (${OPT.native[l]})` : "");
const langReady = l => voicesFor(l).some(v => packageOf(v).installed);

function packageBox(p) {
  const lic = `<a href="${esc(p.url)}" target="_blank" rel="noopener">${esc(p.license)}</a>`;
  if (PKG_BUSY && PKG_BUSY.id === p.id) return `<div style="flex:1;min-width:0"><b>${esc(p.name)} wird geladen</b><span class="tiny" style="display:block" role="status">${PKG_BUSY.pct == null ? "startet …" : Math.round(PKG_BUSY.pct) + " %"}</span></div><button class="btn" data-pkgstop>Abbrechen</button>`;
  return `<div style="flex:1;min-width:0"><b>${esc(p.name)}</b><span class="tiny" style="display:block">${p.installed ? "Geladen" : `Noch nicht geladen, etwa ${p.mb} MB`}. Lizenz: ${lic}</span></div>` +
    (p.installed ? "" : `<button class="btn" data-pkg="${esc(p.id)}"${PKG_BUSY ? " disabled" : ""}>Laden</button>`);
}

function drawVoices() {
  const l = $("vlang").value, note = OPT.quality_notes[l];
  $("vnote").textContent = note || ""; $("vnote").hidden = !note;
  const ids = [...new Set(voicesFor(l).map(v => OPT.voice_info[v].package))];
  $("vlist2").innerHTML = ids.map(id => `<div class="li" style="grid-column:1/-1">${packageBox({ id, ...OPT.packages[id] })}</div>` +
    voicesFor(l).filter(v => OPT.voice_info[v].package === id).map(v => { const x = OPT.voice_info[v]; return `<div class="li" title="Lizenz: ${esc(x.license)}"><div class="tile b">${ICON("mic")}</div><div class="tx"><b>${esc(x.name)}</b><span class="tiny">${x.gender === "f" ? "weiblich" : "männlich"}${x.note ? ", " + esc(x.note) : ""}</span></div><button class="ib" data-voice="${v}" title="${OPT.packages[id].installed ? "Anhören" : "Erst laden"}"${OPT.packages[id].installed ? "" : " disabled"}>${ICON("play")}</button></div>`; }).join("")).join("");
  $("vlist2").querySelectorAll("[data-voice]").forEach(b => b.onclick = () => play(`/api/voice_sample?voice=${b.dataset.voice}&lang=${l}&speed=1.05`, b));
}

/* Hinweis unter der Stimmenauswahl in „Erstellen“ */
function voiceHint() {
  drawSum();
  const p = packageOf($("voice").value), note = OPT.quality_notes[$("lang").value], show = p && !p.installed;
  $("vplay").disabled = show; $("vplay").title = show ? "Erst laden" : "Hörprobe";
  $("vpkg").hidden = !show && !note;
  $("vpkg").innerHTML = (show ? `<div style="display:flex;gap:12px;align-items:center">${packageBox(p)}</div>` : "") + (note ? `<p class="hint" style="margin:${show ? 8 : 0}px 0 0">${esc(note)}</p>` : "");
}

async function loadPackage(id) {
  PKG_BUSY = { id, pct: null }; drawVoices(); voiceHint();
  try {
    let t = await api("/api/setup/run", { ids: ["voice:" + id] });
    while (t.status === "läuft") { await new Promise(r => setTimeout(r, 700)); t = await api("/api/setup/status", {}); PKG_BUSY.pct = t.pct; drawVoices(); voiceHint(); }
    if (t.status === "Fehler") throw new Error(t.error);
  } catch (e) { alert("Die Stimme konnte nicht geladen werden: " + e.message); }
  PKG_BUSY = null; OPT.packages = await api("/api/voices").catch(() => OPT.packages); drawVoices(); voiceHint();
}
document.addEventListener("click", e => {
  const b = e.target.closest("[data-pkg],[data-pkgstop]");
  if (b) b.dataset.pkg ? loadPackage(b.dataset.pkg) : api("/api/setup/cancel", {}).catch(() => {});
});
