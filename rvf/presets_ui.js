/* Presets in „Erstellen“: anklicken, „Video erstellen“, fertig. Die Story schreibt der Auftrag selbst (rvf/presets.py).
   Ein eingebautes Preset bestimmt nur, worum es geht (dazu Kanal und passende Stimme). Stil, Länge und der Rest bleiben, wie
   sie rechts stehen, das Preset macht dafür nur einen Vorschlag. Ein eigenes Preset stellt alles so ein, wie es gespeichert wurde. */
(() => {
  let LIST = [], CUR = null, TASK = null, EDIT = null, KIND = "reddit";
  const say = t => { $("ps-msg").textContent = t || ""; }, fail = t => { $("err").textContent = t || ""; if (t) $("err").scrollIntoView({ block: "center" }); };
  const styleName = id => (OPT.looks.find(l => l.id === id) || {}).name || id;
  const minutes = p => { const s = p.parts * p.part_seconds; return s < 100 ? s + " s" : (Math.round(s / 30) / 2).toLocaleString("de-DE") + " min"; };

  const length = p => `${p.parts} Part${p.parts > 1 ? "s" : ""}, ${minutes(p)}`;

  function draw() {
    const card = p => `<button data-ps="${esc(p.id)}" class="${CUR && CUR.id === p.id ? "on" : ""}" aria-pressed="${!!CUR && CUR.id === p.id}"><b>${esc(p.name)}</b><span>${esc(p.text)}</span>${p.own ? `<small>${esc(length(p))}, ${esc(styleName(p.visual))}</small>` : ""}</button>`;
    $("ps-list").innerHTML = [...new Set(LIST.map(p => p.group))].map(g => `<h3>${esc(g)}</h3>` + LIST.filter(p => p.group === g).map(card).join("")).join("");
    $("ps-list").querySelectorAll("[data-ps]").forEach(b => b.onclick = () => choose(LIST.find(p => p.id === b.dataset.ps)));
    $("ps-box").hidden = $("ps-edit").hidden = !CUR;
    $("ps-del").hidden = !CUR || !CUR.own;
    $("ps-tip").hidden = !CUR || CUR.own;
    if (CUR) $("ps-tiptext").textContent = `Vorschlag: ${styleName(CUR.visual)}, ${length(CUR)}`;
  }

  function setLength(parts, secs) {
    if (![...$("parts").options].some(o => o.value === String(parts))) $("parts").add(new Option(parts, parts));
    $("parts").value = String(parts); $("secs").value = secs; est();
  }

  /* Eine selbst gewählte Stimme bleibt beim Wechsel zu einem anderen Preset. */
  let VOICE = false;
  $("voice").addEventListener("change", () => { VOICE = true; });
  $("lang").addEventListener("change", () => { VOICE = false; });

  function choose(p) {
    const voice = $("voice").value, speed = $("speed").value;
    CUR = p; fail(""); say(""); $("ps-topic").value = "";
    if (OPT.profiles[p.profile]) $("profile").value = p.profile;
    const use = (v, s) => { if (v && [...$("voice").options].some(o => o.value === v)) { $("voice").value = v; if (s) $("speed").value = s; voiceHint(); } };
    if (p.own) {
      setLang(p.lang); use(p.voice, p.speed); VOICE_SET = !!p.voice; setLook(p.visual); setLength(p.parts, p.part_seconds);
      $("format").value = p.format; $("quality").value = p.quality; $("captions").classList.toggle("on", p.captions); setMotion(p.motion, p.clips);
    } else { VOICE_SET = VOICE; syncProfile(); if (VOICE) use(voice, speed); }
    draw(); est();
  }
  window.enterPresets = () => { if (CUR) choose(CUR); };      // zurück aus „Eigener Text“: Kanal und Stimme wieder passend
  $("ps-take").onclick = () => { setLook(CUR.visual); setLength(CUR.parts, CUR.part_seconds); };

  /* Die zuletzt benutzten Einstellungen gelten auch nach einem Neustart. */
  function remember(s) { localStorage.look = JSON.stringify({ visual: s.visual, parts: s.parts, part_seconds: s.part_seconds, format: s.format, quality: s.quality, captions: s.captions, motion: s.motion, clips: s.clips }); }
  function recall() {
    let s; try { s = JSON.parse(localStorage.look); } catch (e) { return; }
    if (OPT.looks.some(l => l.id === s.visual)) setLook(s.visual);
    if (s.parts && s.part_seconds) setLength(s.parts, s.part_seconds);
    if (OPT.formats.includes(s.format)) $("format").value = s.format;
    if (OPT.quality.includes(s.quality)) $("quality").value = s.quality;
    $("captions").classList.toggle("on", s.captions !== false);
    setMotion(s.motion, s.clips);
  }

  /* Angabe neben „Video erstellen“ */
  window.presetSeconds = () => { const s = +$("secs").value, n = $("parts").value; return CUR && s ? (n === "auto" ? CUR.parts * CUR.part_seconds : n * s) : 0; };
  window.presetLength = () => { const s = +$("secs").value, n = $("parts").value; if (!CUR || !s) return "";
    const all = n === "auto" ? CUR.parts * CUR.part_seconds : n * s; return `Länge etwa ${minutes({ parts: 1, part_seconds: all })}`; };
  for (const id of ["parts", "secs"]) for (const ev of ["change", "input"]) $(id).addEventListener(ev, () => est());

  async function load(keep) {
    const d = await api("/api/presets"); LIST = d.presets;
    CUR = LIST.find(p => p.id === (keep || (CUR && CUR.id))) || null;
    if (CUR) draw(); else choose(LIST[0]);      // es ist immer eins gewählt
  }

  /* Während eine Story für „Erst Text ansehen“ entsteht, ist nur dieser Knopf gesperrt. Wählen und starten geht weiter. */
  function writing(id) { TASK = id; $("ps-write").disabled = $("gen").disabled = !!id; $("ps-stop").hidden = !id; }

  /* Was gerade eingestellt ist. Rechts geänderte Werte gelten vor denen des Presets. */
  function chosen() {
    const { profile, visual, format, quality, parts, part_seconds, captions, motion, clips, voice, speed } = renderParams();
    return { preset: CUR.id, topic: $("ps-topic").value.trim(), language: $("lang").value, settings: { profile, visual, format, quality, parts, part_seconds, captions, motion, clips, voice, speed } };
  }

  /* Fehlt die gewählte Stimme noch, wird sie gleich mitgeladen: ein Klick soll reichen. */
  async function ready() {
    if (!CUR) { fail("Bitte klick zuerst ein Preset an."); return false; }
    const pkg = () => packageOf($("voice").value);
    if (!pkg() || pkg().installed) return true;
    say(`Lade zuerst die Stimme, etwa ${pkg().mb} MB …`);
    await loadPackage(pkg().id);
    say("");
    if (!pkg().installed) fail("Die Stimme wurde nicht geladen. Versuch es noch einmal oder nimm unter „Stimme“ eine andere.");
    return pkg().installed;
  }

  /* Führt etwas mit gesperrten Knöpfen aus, damit ein Doppelklick nichts zweimal startet */
  const once = f => async () => {
    const keys = ["render", "plan"].map($);
    if (keys[0].disabled) return;
    fail(""); keys.forEach(k => { k.disabled = true; });
    try { const c = CUR && chosen(), name = CUR && CUR.name; if (await ready()) await f(c, name); } catch (e) { say(""); fail(e.message); } finally { keys.forEach(k => { k.disabled = false; }); }
  };

  /* Bleibt auf der Seite: so lässt sich gleich das nächste Preset starten. Unten zeigt die Leiste den Fortschritt. */
  window.makePreset = once(async (c, name) => {
    await api("/api/render", { make: c }); remember(c.settings);
    if ($("ps-topic").value.trim() === c.topic) $("ps-topic").value = "";
    await poll();
    const n = JOBS.filter(j => j.status === "wartet").length;
    $("est").textContent = `„${name}“ ${JOBS.some(j => j.status === "läuft") && n ? `ist eingereiht (${n > 1 ? n + " warten" : "1 wartet"})` : "läuft"}. Du kannst gleich das nächste wählen.`;
  });
  window.planPreset = once(async c => window.planVideo({ kind: "preset", ...c }));

  /* Nur die Story: sie landet unter „Eigener Text“ und lässt sich dort ändern und rendern. */
  $("ps-write").onclick = async () => {
    if (TASK) return;
    const from = CUR, c = chosen(); fail(""); writing("start"); say("Starte …");
    try {
      const r = await textTask({ op: "preset", ...c }, t => { if (CUR === from) say(t.label + " …"); }, writing);
      if (!r) return say("Abgebrochen.");
      say("");
      const here = MODE === "preset" && CUR === from && location.hash === "#create";
      if (!here && !await ask("Deine Story ist fertig", `„${r.story.split("\n")[0]}“ jetzt unter „Eigener Text“ öffnen?`, "Öffnen", "Verwerfen")) return;
      $("story").value = LTEXT = r.story; setLang(r.language); STORY_ID = null; SOURCE = r.source; showSource();
      $("profile").value = r.profile; syncProfile(); $("voice").value = r.voice; $("speed").value = r.speed; VOICE_SET = true; voiceHint();
      setLook(r.visual); setLength(r.parts, r.part_seconds); setMode("own"); go("create");
    } catch (e) { say(""); fail(e.message); } finally { writing(null); }
  };
  $("ps-stop").onclick = () => { if (TASK && TASK !== "start") { api("/api/text/cancel", { id: TASK }).catch(() => {}); say("Breche ab …"); } };
  $("ps-dice").onclick = async () => { try { $("ps-topic").value = (await api("/api/presets/topic", { id: CUR.id })).topic; } catch (e) { fail(e.message); } };

  /* Eigene Presets */
  const kind = k => { KIND = k; document.querySelectorAll("#psd-kind button").forEach(b => b.classList.toggle("on", b.dataset.k === k)); };
  document.querySelectorAll("#psd-kind button").forEach(b => b.onclick = () => kind(b.dataset.k));
  function open(p) {
    EDIT = p; $("psd-err").textContent = "";
    $("psd-h").textContent = !p ? "Neues Preset" : p.own ? "Preset ändern" : "Eigene Kopie speichern";
    $("psd-name").value = p ? p.name + (p.own ? "" : " (eigene)") : ""; $("psd-text").value = p ? p.text : "";
    $("psd-topics").value = p ? p.topics.join("\n") : $("prompt").value.trim(); $("psd-shape").value = p ? p.shape : ""; kind(p ? p.kind : "reddit");
    const parts = $("parts").value === "auto" ? 1 : +$("parts").value;
    $("psd-sum").textContent = `Dazu merkt sich das Preset, was gerade rechts eingestellt ist: ${OPT.profiles[$("profile").value].name}, ${styleName(LOOK)}, ${langName($("lang").value)}, ${parts} Part${parts > 1 ? "s" : ""} zu ${$("secs").value} Sekunden, ${(OPT.voice_info[$("voice").value] || {}).name || "Stimme des Profils"}, Format, Untertitel und Bewegung.`;
    $("psd").showModal();
  }
  $("ps-new").onclick = () => open(null);
  $("ps-edit").onclick = () => open(CUR);
  $("psd-no").onclick = () => $("psd").close();
  $("psd-yes").onclick = async () => {
    const r = renderParams();
    try {
      const p = await api("/api/presets/save", { id: EDIT ? EDIT.id : null, name: $("psd-name").value, text: $("psd-text").value, topics: $("psd-topics").value, shape: $("psd-shape").value, kind: KIND,
        subreddit: EDIT ? EDIT.subreddit : "", profile: r.profile, visual: r.visual, lang: r.language, format: r.format, quality: r.quality,
        parts: r.parts === "auto" ? 1 : r.parts, part_seconds: r.part_seconds, captions: r.captions, motion: r.motion, clips: r.clips, voice: r.voice, speed: r.speed });
      $("psd").close(); await load(p.id); toast("Preset gespeichert", p.name, "ok");
    } catch (e) { $("psd-err").textContent = e.message; }
  };
  $("ps-del").onclick = async () => {
    if (!await ask("Preset löschen?", `„${CUR.name}“ wird entfernt. Fertige Videos bleiben erhalten.`, "Löschen")) return;
    try { await api("/api/presets/delete", { id: CUR.id }); CUR = null; await load(); } catch (e) { fail(e.message); }
  };

  (async () => { while (!OPT) await new Promise(r => setTimeout(r, 50)); recall(); await load(); })().catch(e => fail(e.message));
})();
