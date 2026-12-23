/* Presets in „Erstellen“: anklicken, Story schreiben lassen, rendern. Wird nach dem Hauptskript in webui.html geladen.
   Ein Klick auf ein Preset stellt rechts Profil, Stil, Länge, Parts, Sprache und Stimme ein. Alles bleibt danach änderbar. */
(() => {
  let LIST = [], CUR = null, TASK = null, EDIT = null, KIND = "reddit";
  const say = t => { $("ps-msg").textContent = t || ""; }, fail = t => { $("err").textContent = t || ""; };
  const styleName = id => (OPT.looks.find(l => l.id === id) || {}).name || id;
  const minutes = p => { const s = p.parts * p.part_seconds; return s < 100 ? s + " s" : (Math.round(s / 30) / 2).toLocaleString("de-DE") + " min"; };

  function draw() {
    $("ps-list").innerHTML = LIST.map(p => `<button data-ps="${esc(p.id)}" class="${CUR && CUR.id === p.id ? "on" : ""}" aria-pressed="${!!CUR && CUR.id === p.id}"><b>${esc(p.name)}</b><span>${esc(p.text)}</span><small>${p.own ? "Eigenes · " : ""}${p.parts} Part${p.parts > 1 ? "s" : ""} · ${minutes(p)} · ${esc(styleName(p.visual))}</small></button>`).join("");
    $("ps-list").querySelectorAll("[data-ps]").forEach(b => b.onclick = () => { if (!TASK) choose(LIST.find(p => p.id === b.dataset.ps)); });
    $("ps-box").hidden = $("ps-edit").hidden = !CUR;
    $("ps-del").hidden = !CUR || !CUR.own;
    $("ps-plan").hidden = typeof window.planVideo !== "function";
  }

  function choose(p) {
    CUR = p; fail(""); say("");
    $("ps-topic").value = "";
    if (OPT.profiles[p.profile]) $("profile").value = p.profile;
    setLang(p.lang);                      // setzt auch Stimme und Tempo des Profils
    if (p.voice && [...$("voice").options].some(o => o.value === p.voice)) { $("voice").value = p.voice; if (p.speed) $("speed").value = p.speed; voiceHint(); }
    if (![...$("parts").options].some(o => o.value === String(p.parts))) $("parts").add(new Option(p.parts, p.parts));
    $("parts").value = String(p.parts); $("secs").value = p.part_seconds; $("format").value = p.format; $("quality").value = p.quality;
    $("captions").classList.toggle("on", p.captions);
    LOOK = p.visual; document.querySelectorAll(".look").forEach(x => x.classList.toggle("on", x.dataset.l === LOOK));
    draw();
  }

  async function load(keep) {
    const d = await api("/api/presets"); LIST = d.presets;
    CUR = LIST.find(p => p.id === (keep || (CUR && CUR.id))) || null; draw();
  }

  function busy(on) {
    TASK = on ? TASK || "start" : null;
    ["ps-write", "ps-render", "ps-dice", "ps-edit", "ps-del", "ps-plan", "render", "gen"].forEach(id => { $(id).disabled = on; });
    $("ps-stop").hidden = !on; $("story").readOnly = on;
  }

  /* Schreibt die Story ins Textfeld. true = fertig, false = abgebrochen oder Fehler */
  async function write() {
    if (!CUR || TASK) return false;
    fail(""); busy(true); say("Starte …");
    const old = $("story").value, undo = () => { $("story").value = old; };
    try {
      const r = await textTask({ op: "preset", preset: CUR.id, topic: $("ps-topic").value, language: $("lang").value },
        t => { say(t.label + " …"); if (t.text) $("story").value = t.text; }, id => { TASK = id; });
      if (!r) { undo(); say("Abgebrochen."); return false; }
      $("story").value = r.story; STORY_ID = null; SOURCE = r.source; showSource(); est();
      say(r.topic ? "Fertig. Thema: " + r.topic : "Fertig.");
      return true;
    } catch (e) { undo(); say(""); fail(e.message); return false; } finally { busy(false); }
  }

  $("ps-write").onclick = write;
  $("ps-render").onclick = async () => {
    const pkg = packageOf($("voice").value);       // vorher prüfen, das Schreiben dauert ein paar Minuten
    if (pkg && !pkg.installed) return fail("Die gewählte Stimme ist noch nicht geladen. Klick rechts unter der Stimme auf „Laden“ oder nimm eine andere.");
    if (await write()) $("render").click();
  };
  $("ps-stop").onclick = () => { if (TASK && TASK !== "start") { api("/api/text/cancel", { id: TASK }).catch(() => {}); say("Breche ab …"); } };
  $("ps-dice").onclick = async () => { try { $("ps-topic").value = (await api("/api/presets/topic", { id: CUR.id })).topic; } catch (e) { fail(e.message); } };
  $("ps-plan").onclick = () => window.planVideo({ kind: "preset", preset: CUR.id, topic: $("ps-topic").value.trim(), language: $("lang").value });

  /* Eigene Presets */
  const kind = k => { KIND = k; document.querySelectorAll("#psd-kind button").forEach(b => b.classList.toggle("on", b.dataset.k === k)); };
  document.querySelectorAll("#psd-kind button").forEach(b => b.onclick = () => kind(b.dataset.k));
  function open(p) {
    EDIT = p; $("psd-err").textContent = "";
    $("psd-h").textContent = !p ? "Neues Preset" : p.own ? "Preset ändern" : "Eigene Kopie speichern";
    $("psd-name").value = p ? p.name + (p.own ? "" : " (eigene)") : ""; $("psd-text").value = p ? p.text : "";
    $("psd-topics").value = p ? p.topics.join("\n") : $("prompt").value.trim(); $("psd-shape").value = p ? p.shape : ""; kind(p ? p.kind : "reddit");
    const parts = $("parts").value === "auto" ? 1 : +$("parts").value;
    $("psd-sum").textContent = `Dazu merkt sich das Preset, was gerade rechts eingestellt ist: ${OPT.profiles[$("profile").value].name}, ${styleName(LOOK)}, ${langName($("lang").value)}, ${parts} Part${parts > 1 ? "s" : ""} zu ${$("secs").value} Sekunden, ${(OPT.voice_info[$("voice").value] || {}).name || "Stimme des Profils"}, Format und Untertitel.`;
    $("psd").showModal();
  }
  $("ps-new").onclick = () => { if (!TASK) open(null); };
  $("ps-edit").onclick = () => open(CUR);
  $("psd-no").onclick = () => $("psd").close();
  $("psd-yes").onclick = async () => {
    const r = renderParams();
    try {
      const p = await api("/api/presets/save", { id: EDIT ? EDIT.id : null, name: $("psd-name").value, text: $("psd-text").value, topics: $("psd-topics").value, shape: $("psd-shape").value, kind: KIND,
        subreddit: EDIT ? EDIT.subreddit : "", profile: r.profile, visual: r.visual, lang: r.language, format: r.format, quality: r.quality,
        parts: r.parts === "auto" ? 1 : r.parts, part_seconds: r.part_seconds, captions: r.captions, voice: r.voice, speed: r.speed });
      $("psd").close(); await load(p.id); toast("Preset gespeichert", p.name, "ok");
    } catch (e) { $("psd-err").textContent = e.message; }
  };
  $("ps-del").onclick = async () => {
    if (!await ask("Preset löschen?", `„${CUR.name}“ wird entfernt. Fertige Videos bleiben erhalten.`, "Löschen")) return;
    try { await api("/api/presets/delete", { id: CUR.id }); CUR = null; await load(); } catch (e) { fail(e.message); }
  };

  (async () => { while (!OPT) await new Promise(r => setTimeout(r, 50)); await load(); })().catch(e => fail(e.message));
})();
