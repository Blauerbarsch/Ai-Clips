"""Browser-Oberfläche „AI Clips“: python factory.py ui  ->  http://127.0.0.1:8765"""
import glob
import datetime as dt
import json
import os
import queue
import shutil
import threading
import time
import traceback
import urllib.request
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, unquote, urlparse

from . import lang as langs
from . import clips, comfy, jobs, llm, pcstate, presets, reddit, scheduler, setup, skripte, storage, storygen, styles, textapi, textproc, things, thumbs, updater

JOBS, ORDER, Q = {}, [], queue.Queue()
LOCK = threading.RLock()
SAVE_LOCK = threading.Lock()
SAMPLE_LOCKS = {}
BUSY = {"job": None}  # Auftrag, den der Arbeits-Thread gerade wirklich rechnet
KEY_FILE = os.path.join(os.path.expanduser("~"), ".config", "ai-clips", "api_key")
SFX_NAMES = {"pop": "Pop (etwas erscheint)", "slap": "Klatsch", "boing": "Boing",
             "scratch": "Schreck (zwei Töne)", "sizzle": "Zischen", "ding": "Ding", "boom": "Bumm", "wahwah": "Wah-wah (traurig)",
             "tada": "Tada (Jubel)", "laser": "Laser", "alarm": "Alarm", "beep": "Computer-Piepen", "hiss": "Luftschleuse",
             "warp": "Schiff startet", "beam": "Teleporter"}


def _save_jobs(base):
    p = os.path.join(base, "cache", "jobs.json")
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with LOCK:
        data = [{**{k: v for k, v in JOBS[j].items() if k != "cancel"}, "id": j} for j in ORDER[-200:]]
    # Eine Sperre für Schreiben + Umbenennen: Oberfläche und Arbeits-Thread speichern oft gleichzeitig.
    with SAVE_LOCK:
        tmp = f"{p}.{threading.get_ident()}.tmp"
        try:
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(data, f)
            os.replace(tmp, p)
        except OSError as e:
            print(f"Aufträge konnten nicht gespeichert werden: {e}", flush=True)


def _load_jobs(base):
    p = os.path.join(base, "cache", "jobs.json")
    if not os.path.exists(p):
        return
    try:
        for j in json.load(open(p, encoding="utf-8")):
            jid = j.pop("id")
            if j["status"] in ("wartet", "läuft"):
                j["status"] = "abgebrochen"
                j["log"].append("Oberfläche wurde neu gestartet.")
            JOBS[jid] = j
            ORDER.append(jid)
    except Exception:
        pass


class _Making:
    """Fortschritt und Abbruch für rvf/presets.py, dieselben Methoden wie storygen.NullJob."""

    def __init__(self, job, progress):
        self.job, self.progress, self.label, self.part = job, progress, "", 0

    def step(self, label, done=0, total=0):
        """Der Start des Modells zählt bis 4 %, das Schreiben bis 6 %."""
        self.label, self.part = label, done / total if total else 0
        if label.startswith(llm.START):
            self.progress(label, 1 + 3 * llm.start_part())
        else:
            self.progress("Story: " + label, 4 + 2 * self.part)

    def show(self, text):
        self.progress(f"Story: {self.label}, {len(text.split())} Wörter", 4 + 2 * self.part)

    def cancelled(self):
        return bool(self.job.get("cancel"))


def _worker(base, cfg, stories, plan):
    """Arbeitet die Warteschlange ab. Kein Fehler darf diesen Thread beenden."""
    import factory
    from . import tts
    while True:
        jid = Q.get()
        try:
            _run_job(base, cfg, stories, jid, factory)
        except Exception:
            print(f"Interner Fehler bei Auftrag {jid}:\n{traceback.format_exc()}", flush=True)
            j = JOBS.get(jid)
            if j and j["status"] == "läuft":
                j["status"] = "Fehler"
                j["error"] = "Interner Fehler, Details im Protokoll."
                j["log"].append(traceback.format_exc(limit=5))
        finally:
            BUSY["job"] = None
            _save_jobs(base)
            tts.release()      # auch nach Abbruch oder Fehler
            try:
                plan.finished(jid, JOBS.get(jid) or {"status": "abgebrochen"})
            except Exception:
                print(f"Planer: {traceback.format_exc()}", flush=True)


def _run_job(base, cfg, stories, jid, factory):
    j = JOBS.get(jid)
    if not j or j["status"] != "wartet":
        return
    BUSY["job"] = jid
    j.update(status="läuft", started=time.time(), step="startet", pct=0, error="")
    _save_jobs(base)

    def log(msg):
        j["log"].append(str(msg))
        if j.get("cancel"):
            raise factory.Cancelled()

    def progress(step, pct):
        j["step"], j["pct"] = step, round(max(j.get("pct", 0), min(100.0, pct)), 1)
        if j.get("cancel"):
            raise factory.Cancelled()

    try:
        p = j["params"]
        if p.get("make"):       # Preset: die Story entsteht erst jetzt
            from . import presets
            m = p["make"]
            made = presets.job(base, cfg, m["preset"], language=m["language"] or None, topic=m["topic"],
                               settings=m.get("settings"), log=log, task=_Making(j, progress))
            title, body = storygen.parse_own_text(made["story"])
            p = j["params"] = {**p, **made, "title": title, "body": body}
            _save_jobs(base)
        st = stories.get(p.get("story_id") or "")
        plan = st["plan"] if st and (st["title"], st["body"]) == (p["title"].strip(), p["body"].strip()) else None
        src = p.get("source") or {}  # Quelle, z. B. von der Reddit-Seite
        outs = jobs.make_video(base, cfg, p["title"], p["body"], p["profile"], p["format"], p["quality"],
                               p["parts"], float(p["part_seconds"]) + 5, p.get("voice") or None,
                               float(p["speed"]) if p.get("speed") else None, bool(p.get("captions", True)),
                               p.get("visual", "cartoon"), motion=p.get("motion"), clips=p.get("clips"), author=src.get("author"),
                               subreddit=src.get("subreddit") or (st or {}).get("subreddit"), plan=plan,
                               log=log, progress=progress, language=p.get("language"),
                               fiction=bool(src.get("fiction") or p.get("fiction") or plan and st["profile"] != "whatif"))
        j["outputs"] = [os.path.relpath(o, cfg["global"]["output_dir"]) for o in outs]
        # Eigener Schritt nach dem Rendern: Fehler hier ändern nichts daran, dass das Video fertig ist.
        j["step"] = "kopiert an den Speicherort"
        for f in outs:          # vor dem Kopieren: Danach liegt das Video vielleicht nur noch auf dem NAS
            thumbs.for_file(base, cfg["global"]["output_dir"], f)
        storage.Store(base, cfg["global"]["output_dir"]).deliver(outs, log=j["log"].append)
        j.update(status="fertig", step="fertig", pct=100)
    except (factory.Cancelled, llm.Cancelled):
        j.update(status="abgebrochen", step="abgebrochen")
        j["log"].append("Vom Nutzer abgebrochen.")
    except Exception as e:
        j.update(status="Fehler", step="Fehler", error=str(e).split("\n")[0][:300])
        j["log"].append(f"FEHLER: {e}\n\n{traceback.format_exc(limit=4)}")
    j["finished"] = time.time()


def _comfy_ok():
    url = os.environ.get("COMFY_URL", "http://127.0.0.1:8188")
    try:
        urllib.request.urlopen(url + "/system_stats", timeout=0.6)
        return True
    except Exception:
        return False


def serve(base, cfg, host="127.0.0.1", port=8765):
    out_root = os.path.realpath(cfg["global"]["output_dir"])

    def packages():
        return {k: {**p, "installed": langs.installed(cfg["global"]["models_dir"], k)} for k, p in langs.PACKAGES.items()}
    html_path = os.path.join(os.path.dirname(__file__), "webui.html")
    if os.path.exists(KEY_FILE) and not os.environ.get("ANTHROPIC_API_KEY"):
        os.environ["ANTHROPIC_API_KEY"] = open(KEY_FILE).read().strip()
    lib_path = os.path.join(base, "library", "stories.json")
    stories = {}
    if os.path.exists(lib_path):
        for i, s in enumerate(json.load(open(lib_path, encoding="utf-8"))):
            stories[s.get("id") or f"s{i}"] = s
    _load_jobs(base)
    store = storage.Store(base, out_root)
    store.start_retry_loop()

    def check_render(data):
        """Prüft die Felder eines Auftrags und trennt Titel und Text."""
        title, body = storygen.parse_own_text(data["story"])
        if not body.strip():
            raise RuntimeError("Die Story ist leer. Erste Zeile = Titel, darunter der Text.")
        pkg = langs.VOICES.get(data.get("voice"), {}).get("package")
        if pkg and not langs.installed(cfg["global"]["models_dir"], pkg):
            raise RuntimeError("Die gewählte Stimme ist noch nicht geladen. Klick unter der Stimme auf „Laden“.")
        return {**data, "title": title, "body": body}

    def submit(params):
        jid = uuid.uuid4().hex[:8]
        with LOCK:
            JOBS[jid] = {"status": "wartet", "log": [], "outputs": [], "created": time.time(), "params": params}
            ORDER.append(jid)
        _save_jobs(base)
        Q.put(jid)
        scripts.used(params)
        return jid

    def rendering():
        with LOCK:
            return any(j["status"] in ("wartet", "läuft") for j in JOBS.values())

    def not_now():
        if setup.blocks_render():
            return "Die Einrichtung lädt gerade noch nötige Teile."
        if shutil.disk_usage(out_root if os.path.isdir(out_root) else base).free < 2e9:
            return "Weniger als 2 GB Speicherplatz frei."
        return ""

    def preset_list():
        try:
            from . import presets
        except ImportError:
            return []
        return presets.catalog(base)

    def check_own(params):
        check_render(params)
        return params

    def has_voice(lang, voice=""):
        return any(langs.installed(cfg["global"]["models_dir"], v["package"]) for k, v in langs.VOICES.items()
                   if lang in v["langs"] and voice in ("", k))

    scripts = skripte.Store(base, cfg, submit)
    plan = scheduler.Scheduler(os.path.join(base, "stories", "planer.json"), stories, preset_list,
                               lambda p: submit(p if p.get("make") else check_render(p)), rendering, not_now, check_own,
                               has_voice)
    threading.Thread(target=_worker, args=(base, cfg, stories, plan), daemon=True).start()
    plan.start(JOBS)

    def video_first():
        """Warum der Skript-Planer mit dem lokalen Modell gerade warten soll."""
        if rendering():
            return "Wartet, bis die Videos fertig sind"
        return "Wartet, weil ein geplantes Video dran ist" if plan.turn() else ""

    scripts.busy = video_first

    def plan_view(first, days):
        v = plan.view(first, days)
        return {**v, "presets": [{k: x for k, x in p.items() if k not in ("shape", "topics")} for p in preset_list()], "windows_os": os.name == "nt",
                "autostart": pcstate.autostart()}
    media_roots = {"previews": os.path.join(base, "assets", "previews"), "sounds": os.path.join(base, "cartoon", "public")}
    sample_dir = os.path.join(base, "cache", "samples")
    reddit_store = reddit.Store(os.path.join(base, "stories", "reddit.json"))
    upd = {"behind": 0, "checked": 0}
    comfy_msg = {"busy": "", "error": ""}

    def check_updates():
        while True:
            upd.update(updater.check(base), checked=time.time())
            time.sleep(1800)

    threading.Thread(target=check_updates, daemon=True).start()

    class H(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def _send(self, code, body, ctype="application/json"):
            b = body if isinstance(body, bytes) else (json.dumps(body) if ctype == "application/json" else body).encode()
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(b)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(b)

        def _stored(self, cid):
            """Video, das nur noch am Speicherort liegt (NAS, anderer Ordner)."""
            try:
                fh, size, done = store.open_stored(cid)
            except storage.StorageError as e:
                return self._send(404, {"error": str(e)})
            try:
                return self._file("video.mp4", fh, size)
            finally:
                try:
                    fh.close()
                finally:
                    done()

        def _stored_thumb(self, cid):
            """Liest über /stored/, ffmpeg holt so nur den Anfang des Videos statt der ganzen Datei."""
            r = store.copy_info(cid)
            if not r:
                return None
            return thumbs.make(base, f"http://127.0.0.1:{self.server.server_port}/stored/{cid}.mp4",
                               thumbs.path(base, r["rel"], r["size"], r["mtime"]), group="stored:" + r["loc"])

        def _storage_allowed(self):
            """Fremde Webseiten im selben Browser dürfen den Speicherort nicht verstellen."""
            origin = self.headers.get("Origin")
            return (self.headers.get("Content-Type", "").startswith("application/json")
                    and (not origin or urlparse(origin).netloc == self.headers.get("Host")))

        def _file(self, f, fh=None, size=None):
            """Datei mit Range-Unterstützung (Spulen in Videos)."""
            ctype = {".mp4": "video/mp4", ".wav": "audio/wav", ".jpg": "image/jpeg", ".png": "image/png",
                     ".txt": "text/plain; charset=utf-8"}.get(os.path.splitext(f)[1].lower(), "application/octet-stream")
            size = os.path.getsize(f) if size is None else size
            rng = self.headers.get("Range")
            start, end = 0, size - 1
            if rng and rng.startswith("bytes="):
                a, _, b = rng[6:].partition("-")
                start = int(a) if a else max(0, size - int(b))
                end = int(b) if a and b else end
                self.send_response(206)
                self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
            else:
                self.send_response(200)
            self.send_header("Content-Type", ctype)
            self.send_header("Accept-Ranges", "bytes")
            self.send_header("Content-Length", str(end - start + 1))
            self.end_headers()
            with fh or open(f, "rb") as fh:
                fh.seek(start)
                left = end - start + 1
                while left > 0:
                    chunk = fh.read(min(1 << 20, left))
                    if not chunk:
                        break
                    try:
                        self.wfile.write(chunk)
                    except (BrokenPipeError, ConnectionResetError):
                        return
                    left -= len(chunk)

        def _safe(self, root, rel):
            root = os.path.realpath(root)
            f = os.path.realpath(os.path.join(root, unquote(rel)))
            return f if f.startswith(root + os.sep) and os.path.isfile(f) else None

        def do_GET(self):
            u = urlparse(self.path)
            path, qs = u.path, parse_qs(u.query)
            if path == "/":
                return self._send(200, open(html_path, encoding="utf-8").read(), "text/html; charset=utf-8")
            if path == "/icon.png":
                return self._file(os.path.join(base, "assets", "icon.png"))
            if path == "/api/options":
                return self._send(200, {
                    "profiles": {k: {"name": v.get("display_name", k), "voice": v["voice"].get("voice"),
                                     "speed": v["voice"].get("speed", 1.0), "visual": jobs.visual_or_default(v.get("visual", "cartoon")),
                                     "voices": {la: {"voice": pv["voice"], "speed": pv.get("speed", 1.0)}
                                                for la in langs.LANGS for pv in [langs.profile_voice(v, la, cfg["global"]["models_dir"])]}}
                                 for k, v in cfg["profiles"].items() if v.get("enabled", True) is not False},
                    "formats": list(jobs.FORMATS), "quality": list(jobs.QUALITY), "voices": jobs.VOICES,
                    "languages": langs.LANGS, "native": langs.NATIVE, "quality_notes": langs.QUALITY,
                    "film_voice": langs.FILM_VOICE, "voice_info": {k: {x: v[x] for x in ("name", "gender", "langs", "license", "note", "package")}
                                   for k, v in langs.VOICES.items()},
                    "packages": packages(),
                    "looks": styles.looks(media_roots["previews"])})
            if path == "/api/version":
                return self._send(200, updater.version(base))
            if path == "/api/status":
                free = shutil.disk_usage(out_root if os.path.isdir(out_root) else base).free
                with LOCK:
                    active = sum(1 for j in JOBS.values() if j["status"] in ("wartet", "läuft"))
                return self._send(200, {**updater.version(base), "comfy": comfy.running(comfy.settings(cfg)["url"], timeout=0.6), "busy": BUSY["job"],
                                        "claude": bool(os.environ.get("ANTHROPIC_API_KEY")),
                                        "llm": llm.status(),
                                        "node": bool(shutil.which("node", path=os.environ.get("PATH"))),
                                        "free_gb": round(free / 1e9, 1), "active": active, "planned": plan.upcoming(), "setup": setup.busy(), "upd_error": upd.get("error", ""),
                                        "behind": upd.get("behind", 0), "upd_log": upd.get("log", []),
                                        "base": base, "output": out_root})
            if path == "/api/jobs":
                with LOCK:
                    return self._send(200, [{k: v for k, v in JOBS[j].items() if k not in ("params", "cancel")} | {
                        "title": JOBS[j]["params"]["title"], "id": j, "profile": JOBS[j]["params"].get("profile")}
                        for j in reversed(ORDER)])
            if path == "/api/library":
                vids = []
                for f in glob.glob(os.path.join(out_root, "**", "*.mp4"), recursive=True):
                    rel = os.path.relpath(f, out_root)
                    txt = os.path.splitext(f)[0] + ".txt"
                    vids.append({"file": rel, "folder": os.path.dirname(rel), "mtime": os.path.getmtime(f),
                                 "mb": round(os.path.getsize(f) / 1e6, 1),
                                 "caption": open(txt, encoding="utf-8").read() if os.path.exists(txt) else ""})
                vids = store.merge_library(vids)
                vids.sort(key=lambda v: -v["mtime"])
                return self._send(200, vids[:300])
            if path == "/api/stories":
                return self._send(200, [{"id": k, "profile": s["profile"], "subreddit": s["subreddit"],
                                         "title": s["title"], "body": s["body"], "lang": s.get("lang", "en"),
                                         "words": textproc.count_words(s["body"])} for k, s in stories.items()])
            if path == "/api/reddit":
                return self._send(200, {**reddit_store.all(), "profiles": {
                    k: v.get("subreddits") or [] for k, v in cfg["profiles"].items() if v.get("enabled", True) is not False}})
            if path == "/api/presets":
                return self._send(200, {"presets": presets.catalog(base), "kinds": presets.KINDS})
            if path == "/presets.js":
                return self._send(200, open(os.path.join(os.path.dirname(__file__), "presets_ui.js"), encoding="utf-8").read(),
                                  "text/javascript; charset=utf-8")
            if path == "/skripte.js":
                return self._send(200, open(os.path.join(os.path.dirname(__file__), "skripte_ui.js"), encoding="utf-8").read(),
                                  "text/javascript; charset=utf-8")
            if path == "/api/skripte":
                rev = (qs.get("rev") or [""])[0]
                return self._send(200, scripts.view(int(rev) if rev.isdigit() else None))
            if path == "/api/skripte/ki":
                return self._send(200, skripte.engines())
            if path == "/api/sounds":
                return self._send(200, {"music": [{"id": "music.wav", "name": "Lockerer Comic-Beat"}],
                                        "sfx": [{"id": f"sfx_{k}.wav", "name": v} for k, v in SFX_NAMES.items()
                                                if os.path.exists(os.path.join(media_roots["sounds"], f"sfx_{k}.wav"))]})
            if path == "/api/voices":      # welche Stimmenpakete sind schon geladen
                return self._send(200, packages())
            if path == "/api/voice_sample":
                voice = (qs.get("voice") or ["am_michael"])[0]
                speed = float((qs.get("speed") or ["1.0"])[0])
                info = langs.VOICES.get(voice)
                if not info:
                    return self._send(400, {"error": "unbekannte Stimme"})
                lang = (qs.get("lang") or [info["langs"][0]])[0]
                if lang not in info["langs"]:
                    return self._send(400, {"error": "Diese Stimme spricht die gewählte Sprache nicht."})
                if not langs.installed(cfg["global"]["models_dir"], info["package"]):
                    return self._send(400, {"error": "Diese Stimme ist noch nicht geladen."})
                os.makedirs(sample_dir, exist_ok=True)
                f = os.path.join(sample_dir, f"{voice}_{lang}_{speed:.2f}.wav")
                # Eine Sperre je Hörprobe und Zwischendatei: ein zweiter Klick bekommt nie eine halbe Datei
                with SAMPLE_LOCKS.setdefault(f, threading.Lock()):
                    if not os.path.exists(f):
                        try:
                            import soundfile as sf
                            from . import tts
                            v = langs.expand({"voice": voice, "speed": speed}, lang)
                            audio = tts.trim_silence(tts.get_engine(v, cfg["global"]["models_dir"]).synth(
                                langs.t(lang, "sample"), v))
                            if not any(j["status"] in ("wartet", "läuft") for j in JOBS.values()):
                                tts.release()
                            tmp = f"{f}.{threading.get_ident()}.tmp.wav"
                            sf.write(tmp, audio, tts.SR)
                            os.replace(tmp, f)
                        except Exception as e:
                            return self._send(500, {"error": f"Hörprobe fehlgeschlagen: {e}"})
                return self._file(f)
            if path == "/text.js":
                return self._send(200, open(os.path.join(os.path.dirname(__file__), "text_ui.js"), encoding="utf-8").read(),
                                  "text/javascript; charset=utf-8")
            if path == "/menu.js":
                return self._send(200, open(os.path.join(os.path.dirname(__file__), "menu_ui.js"), encoding="utf-8").read(),
                                  "text/javascript; charset=utf-8")
            if path == "/voices.js":
                return self._send(200, open(os.path.join(os.path.dirname(__file__), "voices_ui.js"), encoding="utf-8").read(),
                                  "text/javascript; charset=utf-8")
            if path == "/setup.js":
                return self._send(200, open(os.path.join(os.path.dirname(__file__), "setup_ui.js"), encoding="utf-8").read(),
                                  "text/javascript; charset=utf-8")
            if path == "/api/setup/test.png":
                f = os.path.join(base, "cache", "setup-test.png")
                return self._file(f) if os.path.isfile(f) else self._send(404, {"error": "nicht gefunden"})
            if path == "/storage.js":
                return self._send(200, open(os.path.join(os.path.dirname(__file__), "storage_ui.js"), encoding="utf-8").read(),
                                  "text/javascript; charset=utf-8")
            if path == "/api/comfy":
                return self._send(200, {**comfy.status(cfg), "draw_things": bool(cfg["global"].get("draw_things")),
                                        "draw_model": things.model_on_disk(cfg), "error": comfy_msg.get("error", ""),
                                        "busy_action": comfy_msg.get("busy", "")})
            if path == "/api/clips":
                return self._send(200, clips.state(cfg))
            if path == "/planer.js":
                return self._send(200, open(os.path.join(os.path.dirname(__file__), "scheduler_ui.js"), encoding="utf-8").read(),
                                  "text/javascript; charset=utf-8")
            if path == "/api/plan":
                try:
                    first = dt.date.fromisoformat((qs.get("from") or [str(dt.date.today())])[0])
                    days = min(31, max(1, int((qs.get("days") or ["7"])[0])))
                except ValueError:
                    return self._send(400, {"error": "Ungültiges Datum."})
                return self._send(200, plan_view(first, days))
            if path == "/api/storage":
                return self._send(200, store.state())
            if path.startswith("/thumb/files/"):
                f = self._safe(out_root, path[13:])
                f = f and thumbs.for_file(base, out_root, f)
                return self._file(f) if f else self._send(404, {"error": "kein Vorschaubild"})
            if path.startswith("/thumb/stored/") and path[14:].isdigit():
                f = self._stored_thumb(int(path[14:]))
                return self._file(f) if f else self._send(404, {"error": "kein Vorschaubild"})
            if path.startswith("/stored/") and path[8:].removesuffix(".mp4").isdigit():
                return self._stored(int(path[8:].removesuffix(".mp4")))
            if path.startswith("/media/"):
                kind, _, rel = path[7:].partition("/")
                f = self._safe(media_roots.get(kind, "/nonexistent"), rel)
                return self._file(f) if f else self._send(404, {"error": "nicht gefunden"})
            if path.startswith("/files/"):
                f = self._safe(out_root, path[7:])
                cid = None if f else store.stored_id(unquote(path[7:]))
                if cid:
                    return self._stored(cid)
                return self._file(f) if f else self._send(404, {"error": "nicht gefunden"})
            return self._send(404, {"error": "nicht gefunden"})

        def do_POST(self):
            n = int(self.headers.get("Content-Length", 0))
            data = json.loads(self.rfile.read(n) or b"{}")
            path = urlparse(self.path).path
            try:
                res = textapi.handle(path, data, cfg)
                if res is not None:
                    return self._send(200, res)
                if path.startswith("/api/presets/"):
                    if not self._storage_allowed():
                        return self._send(403, {"error": "nicht erlaubt"})
                    res = presets.handle(path, data, base, cfg)
                    return self._send(200 if res else 404, res or {"error": "nicht gefunden"})
                if path.startswith("/api/skripte/"):
                    if not self._storage_allowed():
                        return self._send(403, {"error": "nicht erlaubt"})
                    res = scripts.handle(path[13:], data, check_render)
                    return self._send(200 if res else 404, res or {"error": "nicht gefunden"})
                if path == "/api/comfy/draw":
                    if not self._storage_allowed():
                        return self._send(403, {"error": "nicht erlaubt"})
                    on = bool(data.get("on"))
                    setup.save_state(draw_things=on)
                    cfg["global"]["draw_things"] = on
                    return self._send(200, {"on": on})
                if path in ("/api/comfy/start", "/api/comfy/stop"):
                    if not self._storage_allowed():
                        return self._send(403, {"error": "nicht erlaubt"})
                    if comfy_msg.get("busy"):
                        raise RuntimeError("ComfyUI wird gerade " + comfy_msg["busy"] + ".")
                    act = path.rsplit("/", 1)[1]

                    def run(act=act, force=bool(data.get("force"))):
                        comfy_msg.update(busy="gestartet" if act == "start" else "beendet", error="")
                        try:
                            if act == "start":
                                comfy.start(cfg, base, log=lambda m: print(m, flush=True), force=force)
                            elif not comfy.stop(cfg, log=lambda m: print(m, flush=True)):
                                comfy_msg["error"] = ("ComfyUI wurde nicht von AI Clips gestartet und bleibt an. "
                                                      "Bitte dort beenden, wo es gestartet wurde.")
                        except Exception as e:
                            comfy_msg["error"] = str(e)
                        comfy_msg["busy"] = ""

                    threading.Thread(target=run, daemon=True).start()
                    return self._send(200, {"ok": True})
                if path.startswith("/api/setup/"):
                    if not self._storage_allowed():
                        return self._send(403, {"error": "nicht erlaubt"})
                    with LOCK:
                        active = any(j["status"] in ("wartet", "läuft") for j in JOBS.values())
                    return self._send(200, setup.handle(path[11:], data, base, cfg, rendering=active))
                if path.startswith("/api/storage/"):
                    if not self._storage_allowed():
                        return self._send(403, {"error": "nicht erlaubt"})
                    return self._send(200, store.handle(path[13:], data))
                if path == "/api/story":
                    parts = int(data["parts"]) if str(data.get("parts", "1")).isdigit() else 1
                    title, body = storygen.write_story(data["prompt"], float(data["part_seconds"]) * parts, parts,
                                                       data.get("language") or "en",
                                                       channel=cfg["profiles"][data["profile"]].get("display_name", ""))
                    return self._send(200, {"title": title, "body": body})
                if path == "/api/render" and setup.blocks_render() or path == "/api/update" and setup.busy():
                    raise RuntimeError("Die Einrichtung lädt gerade noch nötige Teile. Bitte kurz warten." if path == "/api/render"
                                       else "Die Einrichtung läuft gerade. Bitte warten, bis sie fertig ist.")
                if path == "/api/render":
                    clips.check(cfg, data["make"].get("settings") if data.get("make") else data)
                    if data.get("make"):        # Preset: Story und Video in einem Auftrag
                        return self._send(200, {"id": submit(presets.order(base, cfg, data["make"]))})
                    return self._send(200, {"id": submit(check_render(data))})
                if path.startswith("/api/plan/"):
                    if not self._storage_allowed():
                        return self._send(403, {"error": "nicht erlaubt"})
                    act = path[10:]
                    if act == "preview":
                        return self._send(200, plan.preview(data))
                    if act == "autostart":
                        pcstate.set_autostart(base, bool(data.get("on")))
                    elif act in ("save", "set"):
                        getattr(plan, act)(data)
                    elif act in ("skip", "resume"):
                        getattr(plan, act)(data.get("key"))
                    elif act == "move":
                        plan.move(data.get("key"), data.get("at"))
                    elif act == "delete":
                        plan.delete(data.get("id"))
                    elif act == "pause":
                        plan.pause(data.get("id"), data.get("on"))
                    else:
                        return self._send(404, {"error": "nicht gefunden"})
                    return self._send(200, {"ok": True})
                if path == "/api/detect":      # Sprache eines Textes erkennen
                    return self._send(200, {"lang": langs.detect(str(data.get("text") or ""))})
                if path == "/api/reddit/parse":
                    link = reddit.parse_url(data.get("url"))
                    post = reddit.parse_paste(data.get("text"))
                    return self._send(200, {**post, "subreddit": link["subreddit"] or post["subreddit"], "url": link["url"]})
                if path == "/api/reddit/save":
                    return self._send(200, reddit_store.save(data))
                if path == "/api/reddit/delete":
                    reddit_store.delete(data.get("id"))
                    return self._send(200, {"ok": True})
                if path == "/api/reddit/sub":
                    return self._send(200, {"subs": reddit_store.set_sub(data.get("name"), bool(data.get("remove")))})
                if path == "/api/cancel":
                    jid = data.get("id")
                    j = JOBS.get(jid)
                    if not j or j["status"] not in ("wartet", "läuft"):
                        raise RuntimeError("Dieser Auftrag läuft nicht mehr.")
                    if j["status"] == "wartet" or BUSY["job"] != jid:
                        j.update(status="abgebrochen", step="abgebrochen")  # wartet oder hängt ohne Arbeits-Thread
                    else:
                        j["cancel"] = True
                        j["step"] = "wird abgebrochen …"
                    _save_jobs(base)
                    return self._send(200, {"ok": True})
                if path == "/api/clear_jobs":
                    with LOCK:
                        for jid in [j for j in ORDER if JOBS[j]["status"] in ("fertig", "Fehler", "abgebrochen")]:
                            ORDER.remove(jid)
                            JOBS.pop(jid)
                    _save_jobs(base)
                    return self._send(200, {"ok": True})
                if path == "/api/apikey":
                    key = (data.get("key") or "").strip()
                    os.makedirs(os.path.dirname(KEY_FILE), exist_ok=True)
                    if key:
                        if not key.startswith("sk-"):
                            raise RuntimeError("Das sieht nicht wie ein Anthropic-Schlüssel aus (beginnt mit sk-).")
                        with open(KEY_FILE, "w") as f:
                            f.write(key)
                        os.chmod(KEY_FILE, 0o600)
                        os.environ["ANTHROPIC_API_KEY"] = key
                    else:
                        if os.path.exists(KEY_FILE):
                            os.remove(KEY_FILE)
                        os.environ.pop("ANTHROPIC_API_KEY", None)
                    return self._send(200, {"ok": True, "claude": bool(key)})
                if path == "/api/update":
                    if BUSY["job"]:
                        return self._send(409, {"error": "Es wird gerade ein Video gerendert. Bitte warten oder den Auftrag abbrechen."})
                    if updater.release(base):      # Windows-Setup: mit Fortschritt im Hintergrund laden
                        return self._send(200, {**setup.start(base, cfg, ["update"]), "background": True})
                    res = updater.update(base)
                    if res.get("restart"):
                        threading.Timer(1.0, lambda: (comfy.stop(cfg), updater.restart())).start()
                    return self._send(200, res)
                if path == "/api/quit":     # Fenster ist zu (launch.py): nur beenden, wenn nichts mehr läuft
                    with LOCK:
                        active = any(j["status"] in ("wartet", "läuft") for j in JOBS.values())
                    if not self._storage_allowed() or active or setup.busy() or plan.upcoming() or scripts.active():
                        return self._send(409, {"error": "Es läuft noch etwas."})
                    threading.Timer(0.3, lambda: (comfy.stop(cfg), os._exit(0))).start()
                    return self._send(200, {"ok": True})
                if path == "/api/update_check":
                    upd.update(updater.check(base), checked=time.time())
                    return self._send(200, upd)
            except Exception as e:
                return self._send(400, {"error": str(e)})
            return self._send(404, {"error": "nicht gefunden"})

    import atexit
    llm.service.adopt()
    atexit.register(llm.stop_service)
    atexit.register(comfy.stop)  # ein von AI Clips gestartetes ComfyUI nicht verwaist zurücklassen
    print(f"AI Clips läuft: http://{host}:{port}  (Strg+C beendet)")
    ThreadingHTTPServer((host, port), H).serve_forever()
