/* Liest den Beitrag, der gerade im Reddit-Fenster offen ist. Läuft nur nach einem Klick auf „Beitrag übernehmen“.
   Es wird nichts nachgeladen und nichts angeklickt. Ergebnis: JSON-Text. */
(function () {
  const m = location.pathname.match(/^(?:\/(?:r|user|u)\/([A-Za-z0-9_-]+))?\/comments\/([a-z0-9]+)/i);
  if (!m) return JSON.stringify({ error: "Öffne zuerst einen einzelnen Beitrag." });
  const id = "t3_" + m[2].toLowerCase(), txt = e => (e ? e.innerText || e.textContent || "" : "").trim();
  const out = { url: location.origin + location.pathname, title: "", body: "", author: "", subreddit: "", text: "" };
  const post = document.getElementById(id) || document.querySelector("shreddit-post");
  const old = document.getElementById("thing_" + id) || document.querySelector("#siteTable .thing.link");
  if (post && post.matches("shreddit-post")) {              // aktuelles Reddit
    const at = n => post.getAttribute(n) || "";
    out.title = txt(post.querySelector('[slot="title"]')) || at("post-title");
    out.author = at("author");
    out.subreddit = (at("subreddit-prefixed-name") || at("subreddit-name")).replace(/^r\//i, "");
    const b = post.querySelector('[slot="text-body"]');
    out.body = txt(b && (b.querySelector(".md") || b));
  } else if (old) {                                        // altes Reddit
    out.title = txt(old.querySelector("a.title"));
    out.author = old.getAttribute("data-author") || "";
    out.subreddit = old.getAttribute("data-subreddit") || "";
    out.body = txt(old.querySelector(".usertext-body .md"));
  }
  if (!out.title) out.text = txt(document.querySelector("main") || document.body).slice(0, 190000);
  if (/^\[deleted\]$|^\[removed\]$/.test(out.author)) out.author = "";
  return JSON.stringify(out);
})()
