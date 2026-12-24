/* Bereich „Text bearbeiten“ und Einstellungen zum Sprachmodell. Wird nach dem Hauptskript in webui.html geladen.

   Schnittstelle für andere Bereiche (zum Beispiel Reddit):
     window.editText({title, body, source}, opts)
       source  null oder {kind, id, url, subreddit, author}; bleibt bei jeder Bearbeitung unverändert
       opts    weglassen: Text nur öffnen. {start: true}: sofort bearbeiten, ohne weiteren Klick.
               op            "retell" (Standard bei fremden Beiträgen), "rephrase", "shorten", "lengthen", "translate", "custom"
               language      Kürzel aus rvf/lang.py, z. B. "de", "en", "fr" (sonst wie der Text)
               target_words  gewünschte Länge, style = "" | casual | funny | dramatic | creepy | simple, wish = eigener Wunsch
               use           true: das fertige Ergebnis direkt in „Erstellen“ übernehmen
       Rückgabe true, oder false, wenn gerade noch ein Text bearbeitet wird.
   Das Ergebnis geht mit window.useStory({title, body, source, language}) zurück zu „Erstellen“. */
async function textTask(req,onTick,onId){const {id}=await api("/api/text/start",req);onId?.(id);
 for(;;){await new Promise(r=>setTimeout(r,700));const t=await api("/api/text/status",{id});
  if(t.status==="läuft"){onTick?.(t);continue}if(t.status==="fertig")return t.result;if(t.status==="abgebrochen")return null;throw new Error(t.error)}}
(()=>{
 const OPS=[["retell","Frei nacherzählen","neue Namen, Orte und Details","Nimmt nur die Grundidee und schreibt eine neue Geschichte daraus. Für fremde Beiträge ist das die Voreinstellung, weil der Originaltext dem Autor gehört. Eine rechtliche Garantie ist es nicht."],
  ["rephrase","Umformulieren","gleiche Handlung, neue Worte","Jeder Satz wird neu formuliert, Handlung und Namen bleiben. Bei fremden Beiträgen ist „Frei nacherzählen“ die sicherere Wahl."],
  ["shorten","Kürzen","auf eine Wunschlänge","Das Wichtigste und das Ende bleiben erhalten."],["lengthen","Verlängern","mehr Details und Dialoge","Die Handlung bleibt gleich, sie wird nur ausführlicher erzählt."],
  ["translate","Übersetzen","in jede angebotene Sprache","Vollständig übersetzt, in natürlicher Sprache. Am besten kann das lokale Modell Deutsch, Englisch und andere große Sprachen. Bei kleinen Sprachen macht es mehr Fehler, dort bitte jemanden gegenlesen lassen, der die Sprache spricht."],["split","In Parts teilen","für mehrere Videos","Der Text bleibt unverändert. Das Sprachmodell sucht spannende Schnittstellen, ohne Modell wird gleichmäßig geteilt."],
  ["custom","Eigener Wunsch","sag, was sich ändern soll","Beschreibe unten, was anders werden soll. Der Rest bleibt, wie er ist."]];
 let OP="rephrase",SRC=null,LANG="",HIST=[],TASK=null,BUSY=false,PARTS=[];
 const words=()=>countWords($("tx-body").value);
 const de=()=>{const t=" "+$("tx-body").value.slice(0,3000).toLowerCase()+" ";const c=r=>(t.match(r)||[]).length;return c(/\b(und|der|die|das|ich|nicht|ist|war|ein|eine)\b/g)>c(/\b(and|the|i|not|is|was|a|my|to|of)\b/g)};
 $("tx-ops").innerHTML=OPS.map(o=>`<button data-op="${o[0]}"><b>${o[1]}</b><span>${o[2]}</span></button>`).join("");
 $("tx-parts").innerHTML+=Array.from({length:19},(_,i)=>`<option>${i+2}</option>`).join("");
 function setOp(op){OP=op;document.querySelectorAll("#tx-ops button").forEach(b=>b.classList.toggle("on",b.dataset.op===op));$("tx-hint").textContent=OPS.find(o=>o[0]===op)[3];
  const show=(id,l)=>$(id).hidden=!l.includes(op);show("tx-o-len",["retell","shorten","lengthen"]);show("tx-o-split",["split"]);show("tx-o-lang",["retell","rephrase","translate"]);show("tx-o-style",["retell","rephrase","lengthen","custom"]);$("tx-o-wish").hidden=["split","translate"].includes(op);
  $("tx-o-split").style.display=op==="split"?"":"none";
  if(op==="translate")$("tx-lang").value=de()?"en":"de";suggest()}
 function suggest(){const n=words();$("tx-words").value=n?Math.max(20,Math.round(n*({shorten:.5,lengthen:1.6}[OP]||1)/10)*10):""}
 function info(){const n=words();$("tx-info").textContent=`${n} Wörter, etwa ${Math.round(n/wps(LANG||(de()?"de":"")))} Sekunden gesprochen`;try{localStorage.setItem("aiclips_text",JSON.stringify({title:$("tx-title").value,body:$("tx-body").value,source:SRC,language:LANG}))}catch(e){}}
 function source(){const foreign=SRC&&SRC.kind!=="preset";$("tx-src").hidden=!foreign;if(!foreign)return;const u=/^https:\/\//.test(SRC.url||"")?SRC.url:"";$("tx-src").innerHTML=`Fremder Beitrag${SRC.author?" von u/"+esc(SRC.author):""}${SRC.subreddit?" aus r/"+esc(SRC.subreddit):""}${u?` · <a href="${esc(u)}" target="_blank" rel="noopener">Original ansehen</a>`:""}<br>Der Text gehört dem Autor. Bitte nicht wörtlich verwenden.`}
 function put(d){$("tx-title").value=d.title||"";$("tx-body").value=d.body||"";SRC=d.source||null;LANG=d.language||"";source();info();suggest();parts([])}
 const cur=()=>({title:$("tx-title").value.trim(),body:$("tx-body").value.trim(),source:SRC,language:LANG});
 function push(){HIST.push(cur());HIST=HIST.slice(-30);$("tx-undo").disabled=false}
 function parts(p){PARTS=p;$("tx-partsbox").hidden=!p.length;$("tx-partlist").innerHTML=p.map((x,i)=>`<div class="card"><div style="display:flex;gap:10px;align-items:center;margin-bottom:8px"><b style="flex:1">${esc(x.title)}</b><span class="tiny">${x.words} Wörter · etwa ${Math.round(x.words/wps(LANG||(de()?"de":"")))} s</span><button class="btn" data-tp="${i}">In „Erstellen“ übernehmen</button></div><textarea rows="7" data-tb="${i}">${esc(x.body)}</textarea></div>`).join("");
  document.querySelectorAll("[data-tb]").forEach(t=>t.oninput=()=>PARTS[+t.dataset.tb].body=t.value);
  document.querySelectorAll("[data-tp]").forEach(b=>b.onclick=()=>use({...cur(),title:PARTS[+b.dataset.tp].title,body:PARTS[+b.dataset.tp].body}))}
 function use(s){if(!s.body){$("tx-err").textContent="Der Text ist noch leer.";return}if(typeof window.useStory==="function")return window.useStory(s);$("story").value=s.title+"\n"+s.body;STORY_ID=null;est();go("create")}
 function busy(on){BUSY=on;$("tx-go").disabled=on;$("tx-use").disabled=on;$("tx-clear").disabled=on;$("tx-undo").disabled=on||!HIST.length;$("tx-stop").hidden=!on;$("tx-prog").hidden=!on;$("tx-body").readOnly=on;$("tx-title").readOnly=on;if(!on){$("tx-label").textContent="";TASK=null}else $("tx-prog").firstElementChild.style.width="0"}
 window.editText=(item,opts={})=>{go("text");if(BUSY){$("tx-err").textContent="Es wird gerade noch ein Text bearbeitet. Bitte kurz warten oder abbrechen.";return false}
  if($("tx-body").value.trim())push();put(item);$("tx-lang").value="";$("tx-style").value=opts.style||"";$("tx-wish").value=opts.wish||"";setOp(opts.op||(item.source&&item.source.kind!=="preset"?"retell":"rephrase"));
  if(opts.language)$("tx-lang").value=opts.language;if(opts.target_words)$("tx-words").value=opts.target_words;$("tx-err").textContent="";if(opts.start)run(opts.use);return true};
 $("tx-ops").onclick=e=>{const b=e.target.closest("[data-op]");if(b&&!BUSY)setOp(b.dataset.op)};
 // Ganzen Reddit-Beitrag eingefügt: Titel, Text und Autor heraussuchen
 $("tx-body").onpaste=e=>{const t=e.clipboardData.getData("text");if($("tx-body").value.trim()||!/^\s*(back|go to \w+|r\/\w+)\s*$|\bago\s*$/im.test(t.slice(0,600)))return;e.preventDefault();
  api("/api/reddit/parse",{text:t}).then(p=>{put({title:p.title,body:p.body||t,source:{kind:"reddit",id:null,url:null,subreddit:p.subreddit||null,author:p.author||null}});setOp("retell")},()=>{$("tx-body").value=t;$("tx-body").oninput()})};
 $("tx-body").oninput=()=>{LANG="";info();suggest()};$("tx-title").oninput=info;
 $("tx-use").onclick=()=>use(cur());
 $("tx-undo").onclick=()=>{const h=HIST.pop();if(h)put(h);$("tx-undo").disabled=!HIST.length};
 $("tx-clear").onclick=()=>{if($("tx-body").value.trim())push();put({})};
 $("tx-stop").onclick=()=>{if(TASK){api("/api/text/cancel",{id:TASK}).catch(()=>{});$("tx-label").textContent="Breche ab …"}};
 $("tx-go").onclick=()=>run();
 async function run(thenUse){$("tx-err").textContent="";const before=cur();busy(true);$("tx-label").textContent="Starte …";
  const back=()=>{$("tx-title").value=before.title;$("tx-body").value=before.body};
  try{const r=await textTask({op:OP,...before,language:["retell","rephrase","translate"].includes(OP)?$("tx-lang").value:"",style:$("tx-o-style").hidden?"":$("tx-style").value,wish:$("tx-o-wish").hidden?"":$("tx-wish").value,target_words:$("tx-o-len").hidden?0:+$("tx-words").value||0,parts:$("tx-parts").value,part_seconds:$("tx-secs").value},
    t=>{$("tx-label").textContent=t.label+" …";$("tx-prog").firstElementChild.style.width=(t.total?Math.max(4,100*t.done/t.total):4)+"%";if(t.text)$("tx-body").value=t.text},id=>TASK=id);
   if(!r)back();else if(r.parts){back();parts(r.parts)}else{HIST.push(before);HIST=HIST.slice(-30);put(r);if(thenUse)use(cur())}}
  catch(e){back();$("tx-err").textContent=e.message}busy(false);info()}
 $("toedit").onclick=()=>{const [t,...b]=$("story").value.trim().split("\n");window.editText({title:t||"",body:b.join("\n").trim(),source:SOURCE})};
 try{put(JSON.parse(localStorage.getItem("aiclips_text"))||{})}catch(e){}
 setOp(SRC&&SRC.kind!=="preset"?"retell":"rephrase");

 /* Einstellungen: Sprachmodell */
 let PROV="local",TOUCHED=false;
 const prov=v=>{PROV=v;document.querySelectorAll("#lm-prov button").forEach(b=>b.classList.toggle("on",b.dataset.v===v));$("lm-local").style.display=v==="local"?"":"none";$("lm-unload").hidden=v!=="local"};
 window.showLlm=m=>{const ok=m.state==="ready"||m.state==="standby";$("d-llm").className="dot "+(m.state==="ready"?"ok":ok?"":"warn");$("n-llm").textContent=m.provider==="claude"?"Claude":"Lokales Sprachmodell";$("n-llm").title=m.message;
  $("tx-off").hidden=$("ai-off").hidden=$("ps-off").hidden=ok;$("tx-msg").textContent=$("ai-msg").textContent=$("ps-offmsg").textContent=ok?"":m.message;
  document.querySelectorAll("[data-llm]").forEach(e=>window.offerLlm?.(e));
  $("lm-msg").textContent=m.message;$("lm-list").innerHTML=m.models.map(x=>`<option value="${esc(x)}">`).join("");
  if(!TOUCHED){prov(m.provider);$("lm-url").value=m.url;$("lm-model").value=m.model}};
 document.querySelectorAll("#lm-prov button").forEach(b=>b.onclick=()=>{TOUCHED=true;prov(b.dataset.v)});
 $("lm-url").oninput=$("lm-model").oninput=()=>TOUCHED=true;
 $("lm-save").onclick=async()=>{$("lm-msg").textContent="Prüfe …";try{const m=await api("/api/llm",{set:{provider:PROV,url:$("lm-url").value.trim(),model:$("lm-model").value.trim()}});TOUCHED=false;window.showLlm(m)}catch(e){$("lm-msg").textContent=e.message}};
 $("lm-unload").onclick=async()=>{$("lm-msg").textContent="Entlade …";try{await api("/api/llm",{unload:true});$("lm-msg").textContent="Das Modell ist entladen."}catch(e){$("lm-msg").textContent=e.message}};
 if(ST.llm)window.showLlm(ST.llm);
 $("redit").hidden=false;drawPosts();   // „Bearbeiten“ auf der Reddit-Seite einschalten, falls sie schon gezeichnet ist
})();
