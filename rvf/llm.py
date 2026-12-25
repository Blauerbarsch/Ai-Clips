"""Sprachmodell für Storys, Szenenpläne und Textbearbeitung.

Standard ist ein lokales Modell über Ollama (http://127.0.0.1:11434). Andere lokale Programme mit
OpenAI-kompatibler Schnittstelle (LM Studio, llama.cpp, vLLM) gehen auch. Claude ist freiwillig und wird nur
benutzt, wenn es in den Einstellungen ausdrücklich gewählt ist; es gibt keinen stillen Wechsel zu Claude.

Ist Ollama aus, startet require() den vorhandenen Dienst und stoppt ihn später wieder (rvf/ollama_service.py).
Vor dem Rendern gibt unload() den Grafikspeicher frei.
"""
import base64
import contextlib
import http.client
import json
import os
import re
import threading
import time
import urllib.error
import urllib.request

from . import ollama_service as service

SETTINGS_FILE = os.path.join(os.path.expanduser("~"), ".config", "ai-clips", "llm.json")
DEFAULTS = {
    "provider": "local",                 # local | claude
    "url": "http://127.0.0.1:11434",     # Adresse des lokalen Dienstes
    "model": "gemma4:12b",
    "num_ctx": 16384,                    # passt mit einem 12B-Modell gut in 16 GB
    "claude_model": "claude-opus-5-5",
}


START = "Sprachmodell startet"          # so beginnt jede Anzeige aus start_label()


class LLMError(RuntimeError):
    """Meldung, die so in der Oberfläche stehen darf."""


class Unavailable(LLMError):
    """Kein Modell erreichbar (Dienst aus, Modell fehlt, kein Schlüssel)."""


class BadAnswer(LLMError):
    """Das Modell hat geantwortet, aber unbrauchbar."""


class Cancelled(LLMError):
    pass


# ---------------------------------------------------------------- Einstellungen
_HERE = threading.local()        # gilt nur im eigenen Thread, siehe use()
# Dollar je Million Token (Eingabe, Ausgabe), Stand Dezember 2026. Unbekannte Modelle: keine Kostenangabe.
PRICES = {"claude-opus-5-5": (4, 20), "claude-opus-5-6": (4, 20), "claude-sonnet-5-5": (2, 10), "claude-sonnet-5-6": (2, 10),
          "claude-haiku-5-5": (0.1, 0.5)}


@contextlib.contextmanager
def use(provider):
    """In diesem Thread gilt diese KI statt der aus den Einstellungen. Liefert eine Liste, in der sich der Verbrauch von
    Claude als (Modell, Eingabe, Ausgabe) sammelt, siehe cost()."""
    before = getattr(_HERE, "provider", None), getattr(_HERE, "spent", None)
    _HERE.provider, _HERE.spent = provider, []
    try:
        yield _HERE.spent
    finally:
        _HERE.provider, _HERE.spent = before


def cost(spent):
    """Ungefähre Kosten in Dollar."""
    return sum((PRICES[m][0] * i + PRICES[m][1] * o) / 1e6 for m, i, o in spent if m in PRICES)


def settings():
    s = dict(DEFAULTS)
    with contextlib.suppress(OSError, ValueError):
        with open(SETTINGS_FILE, encoding="utf-8") as f:
            s.update({k: v for k, v in json.load(f).items() if k in DEFAULTS and v})
    if os.environ.get("AICLIPS_LLM_URL"):
        s["url"] = os.environ["AICLIPS_LLM_URL"]
    if os.environ.get("AICLIPS_LLM_MODEL"):
        s["model"] = os.environ["AICLIPS_LLM_MODEL"]
    s["provider"] = getattr(_HERE, "provider", None) or s["provider"]
    s["url"] = s["url"].rstrip("/").removesuffix("/v1")
    return s


def save_settings(data):
    s = {**settings(), **{k: v for k, v in data.items() if k in DEFAULTS and v not in (None, "")}}
    if s["provider"] not in ("local", "claude"):
        raise LLMError("Unbekannte Auswahl beim Sprachmodell.")
    if not re.match(r"https?://[^\s/]+", s["url"]):
        raise LLMError("Die Adresse muss mit http:// beginnen, zum Beispiel http://127.0.0.1:11434")
    os.makedirs(os.path.dirname(SETTINGS_FILE), exist_ok=True)
    with open(SETTINGS_FILE + ".tmp", "w", encoding="utf-8") as f:
        json.dump(s, f, indent=1)
    os.replace(SETTINGS_FILE + ".tmp", SETTINGS_FILE)
    return settings()


def is_local():
    return settings()["provider"] == "local"


# ---------------------------------------------------------------- Verbindung zum lokalen Dienst
def _open(url, data=None, timeout=5):
    req = urllib.request.Request(url, headers={"Content-Type": "application/json"},
                                 data=None if data is None else json.dumps(data).encode())
    # Lokaler Dienst: nie über einen Proxy gehen
    return urllib.request.build_opener(urllib.request.ProxyHandler({})).open(req, timeout=timeout)


def get_json(url, timeout=1.5):
    with _open(url, timeout=timeout) as r:
        return json.load(r)


def _probe(s):
    """-> ("ollama"|"openai", [Modelle]) oder None, wenn nichts antwortet."""
    with contextlib.suppress(OSError, ValueError, http.client.HTTPException, AttributeError):
        return "ollama", [m["name"] for m in get_json(s["url"] + "/api/tags").get("models") or []]
    with contextlib.suppress(OSError, ValueError, http.client.HTTPException, AttributeError):
        return "openai", [m["id"] for m in get_json(s["url"] + "/v1/models").get("data") or []]
    return None


def _has(models, name):
    return name in models or f"{name}:latest" in models


def status():
    """Zustand für die Oberfläche: state = ready | standby (aus, startet bei Bedarf) | offline | no_model | no_key"""
    s = settings()
    out = {**s, "models": [], "api": None}
    if s["provider"] == "claude":
        ok = bool(os.environ.get("ANTHROPIC_API_KEY") or os.environ.get("ANTHROPIC_AUTH_TOKEN"))
        return {**out, "state": "ready" if ok else "no_key",
                "message": "Claude ist gewählt. Jede Anfrage kostet etwas Geld." if ok else
                "Claude ist gewählt, aber der Schlüssel fehlt. Trage ihn in den Einstellungen ein oder wähle das "
                "lokale Modell."}
    probe = _probe(s)
    if not probe:
        if service.can_start(s["url"]):
            if service.game_mode():
                return {**out, "state": "standby", "message": service.GAME_TEXT}
            return {**out, "state": "standby", "message": "Das Sprachmodell ist gerade aus. AI Clips startet es "
                    "automatisch, sobald du es brauchst, und schaltet es danach wieder aus."}
        return {**out, "state": "offline", "message": _offline_help(s)}
    out["api"], out["models"] = probe
    if not _has(out["models"], s["model"]):
        return {**out, "state": "no_model",
                "message": f"Der Modell-Dienst läuft, aber das Modell „{s['model']}“ fehlt dort. Richte es auf "
                           f"der Seite „Einrichtung“ ein oder wähle in den Einstellungen ein anderes."}
    return {**out, "state": "ready", "message": f"Bereit: {s['model']} läuft lokal und kostenlos."}


def _offline_help(s):
    rest = " Eigene Texte und die Story-Sammlung gehen auch ohne."
    if s["url"] != DEFAULTS["url"]:
        return "Das Sprachmodell antwortet nicht. Starte das Programm, in dem es läuft, oder prüfe die Adresse in den " \
               "Einstellungen." + rest
    return "Das Sprachmodell ist noch nicht eingerichtet. Das geht auf der Seite „Einrichtung“ mit einem Klick und kostet " \
           "nichts." + rest


def require(on_start=None, cancelled=None):
    """Sorgt dafür, dass das Modell bereit ist. Ist nur der Dienst aus, wird er gestartet (on_start meldet das)."""
    st = status()
    if st["state"] == "standby":
        why = service.blocked()
        if why:
            raise Unavailable(why)
        _START["since"] = None
        ticker = _Starting(on_start or (lambda: None), "cold")

        def check():
            if cancelled and cancelled():
                raise Cancelled("Abgebrochen.")
        try:
            up = service.start(lambda: _probe(st) is not None, check)
        finally:
            ticker.stop()
        if not up:
            raise Unavailable("Das Sprachmodell ließ sich nicht starten. Starte „Ollama“ von Hand und klick dann noch "
                              "einmal.")
        st = status()
    if st["state"] != "ready":
        raise Unavailable(st["message"])
    return st


# ---------------------------------------------------------------- Anzeige, während das Modell startet
_START = {"since": None, "expect": 0}
_EXPECT = {"cold": 130, "warm": 12}      # Sekunden bis zum ersten Wort: Dienst war aus / nur das Modell war entladen


def start_part():
    """Geschätzter Fortschritt des Starts, 0 bis 1."""
    t = _START["since"]
    return min(0.97, (time.monotonic() - t) / _START["expect"]) if t else 0.0


def start_label():
    left = _START["expect"] * (1 - start_part()) if _START["since"] else 0
    if left <= _START["expect"] * 0.04:
        return START + ", gleich geht es los"
    return f"{START}, noch etwa {max(5, -int(-left // 5) * 5)} Sekunden"


class _Starting:
    """Ruft on_start() jede Sekunde auf, damit die Anzeige weiterläuft, obwohl der Dienst noch nicht antwortet."""

    def __init__(self, on_start, kind):
        self.on_start, self.kind, self.lock, self.done = on_start, kind, threading.Lock(), threading.Event()
        if _START["since"] is None:
            _START.update(since=time.monotonic(), expect=_EXPECT[kind], kind=kind)
        on_start()
        threading.Thread(target=self._loop, daemon=True).start()

    def _loop(self):
        while not self.done.wait(1):
            with self.lock, contextlib.suppress(Exception):      # ein Abbruch wirkt im Hauptablauf, nicht hier
                if not self.done.is_set():
                    self.on_start()

    def stop(self):
        """Danach kommt garantiert kein on_start() mehr."""
        with self.lock:
            self.done.set()

    def ready(self):
        """Das erste Wort ist da. Merkt sich die Dauer für die nächste Schätzung."""
        self.stop()
        if _START["since"]:
            _EXPECT[_START["kind"]] = max(5, time.monotonic() - _START["since"])
        _START["since"] = None


# ---------------------------------------------------------------- Grafikkarte: immer nur einer
_CALL = threading.Lock()         # eine Anfrage gleichzeitig
_GPU = {"owner": None}           # Thread, der die Grafikkarte zum Rendern braucht
_USED = set()                    # (Adresse, Modell), die dieser Prozess geladen hat


@contextlib.contextmanager
def gpu_reserved(active=True):
    """Während eines Renders, der die Grafikkarte braucht (Diorama/ComfyUI), wartet die Textbearbeitung."""
    if active:
        _GPU["owner"] = threading.get_ident()
    try:
        yield
    finally:
        if active:
            _GPU["owner"] = None


def _wait_for_gpu(cancelled, on_wait):
    told = False
    while _GPU["owner"] not in (None, threading.get_ident()):
        if cancelled and cancelled():
            raise Cancelled("Abgebrochen.")
        if on_wait and not told:
            on_wait()
            told = True
        time.sleep(0.5)


def stop_service():
    """Stoppt Ollama, wenn AI Clips es gestartet hat und es niemand mehr braucht."""
    if not _CALL.acquire(blocking=False):
        return False                 # es läuft gerade eine Anfrage
    try:
        return service.stop_if_ours(settings()["model"])
    finally:
        _CALL.release()


def unload(log=None, wait=20):
    """Entlädt das eingestellte lokale Modell aus dem Grafikspeicher. Fehler sind nie schlimm.
    Andere Modelle im selben Dienst bleiben unberührt."""
    s = settings()
    targets = _USED | ({(s["url"], s["model"])} if s["provider"] == "local" else set())
    with _CALL:   # laufende Anfrage erst zu Ende bringen
        for url, model in list(targets):
            _USED.discard((url, model))
            try:
                def loaded():
                    return _has([m["name"] for m in get_json(url + "/api/ps").get("models") or []], model)
                if not loaded():
                    continue
                with _open(url + "/api/generate", {"model": model, "keep_alive": 0}, timeout=30) as r:
                    r.read()
                end = time.time() + wait
                while loaded() and time.time() < end:
                    time.sleep(0.3)
                if log:
                    log("    Sprachmodell noch geladen, mache trotzdem weiter" if loaded() else
                        "    Sprachmodell entladen, Grafikspeicher ist frei")
            except (OSError, ValueError, http.client.HTTPException):
                continue   # Dienst aus oder keine Ollama-Schnittstelle: nichts zu entladen


# ---------------------------------------------------------------- Anfragen
def chat(system, user, schema=None, max_tokens=4000, temperature=1.0, on_text=None, cancelled=None, on_wait=None,
         on_start=None, on_ready=None, images=()):
    """Eine Anfrage -> Text. images = PNG-Dateien (bytes), die das Modell ansehen soll, siehe can_see(). on_text(bisheriger Text) für die Live-Anzeige, cancelled() bricht ab.
    on_start() meldet, dass das Modell erst geladen werden muss, on_ready() danach das erste Wort."""
    s = settings()
    _wait_for_gpu(cancelled, on_wait)
    if s["provider"] == "claude":
        require()
        return _claude(s, system, user, schema, max_tokens, images)
    with _CALL:
        api, ticker = require(on_start, cancelled)["api"], None
        service.touch()
        if on_start and api == "ollama" and not _loaded(s):
            ticker = _Starting(on_start, "warm")
            on_text = _first(lambda: (ticker.ready(), on_ready and on_ready()), on_text)
        try:
            fn = _ollama if api == "ollama" else _openai
            text, reason = fn(s, system, user, schema, max_tokens, temperature, on_text, cancelled, *([images] if images else []))
        except urllib.error.HTTPError as e:
            detail = e.read().decode("utf-8", "replace")[:300]
            raise LLMError(f"Das lokale Modell meldet einen Fehler: {detail}") from e
        except (OSError, http.client.HTTPException) as e:
            if service.game_mode():
                raise Unavailable("Ein Spiel wurde gestartet, dabei hat der Spielmodus das Sprachmodell beendet. "
                                  "Klick nach dem Spielen noch einmal.") from e
            raise Unavailable(f"Die Verbindung zum lokalen Modell ist abgebrochen ({e}).") from e
        finally:
            if ticker:
                ticker.stop()
                _START["since"] = None
            service.touch()
    text = _strip_thinking(text)
    if not text:
        raise LLMError("Das Modell hat keinen Text geliefert. Bitte noch einmal versuchen.")
    if reason == "length" and schema:
        raise LLMError("Die Antwort des Modells war zu lang und wurde abgeschnitten.")
    if reason == "length":   # abgeschnittener Fließtext: am letzten ganzen Satz enden
        m = re.search(r"\A.*[.!?…][\"”“’»)]?(?=\s|\Z)", text, re.S)
        text = m.group(0) if m else text
    return text


def _loaded(s):
    """Liegt das Modell schon im Speicher? Im Zweifel ja."""
    try:
        return _has([m["name"] for m in get_json(s["url"] + "/api/ps").get("models") or []], s["model"])
    except (OSError, ValueError, http.client.HTTPException):
        return True


def slow_hint():
    """Satz fürs Protokoll, wenn das geladene Modell nicht ganz auf die Grafikkarte passt, sonst ""."""
    s = settings()
    if s["provider"] != "local":
        return ""
    try:
        m = next(m for m in get_json(s["url"] + "/api/ps").get("models") or [] if m["name"] in (s["model"], s["model"] + ":latest"))
        part = m["size_vram"] / m["size"]
    except (OSError, ValueError, TypeError, KeyError, ZeroDivisionError, StopIteration, http.client.HTTPException):
        return ""
    if not 0 < part < 0.97:              # 0: Rechner ohne passende Grafikkarte, da hilft der Hinweis nicht
        return ""
    from . import comfy
    g = comfy.gpu()
    if not g["total_gb"]:
        return ""
    who = ", ".join(u["name"] for u in g["users"] if not u["name"].startswith("Ollama"))
    return f"Die Grafikkarte ist zu voll, {100 - 100 * part:.0f} % des Sprachmodells rechnen langsamer auf dem Prozessor." + \
        (f" Belegt durch: {who}." if who else "")


def _first(on_ready, on_text):
    told = []

    def show(text):
        if on_ready and not told:
            told.append(1)
            on_ready()
        if on_text:
            on_text(text)
    return show


def _strip_thinking(t):
    t = re.sub(r"<think>.*?</think>", "", t, flags=re.S)
    return t.strip()


def can_see():
    """Kann das eingestellte Modell Bilder ansehen? Im Zweifel nein."""
    s = settings()
    if s["provider"] == "claude":
        return True
    try:
        with _open(s["url"] + "/api/show", {"model": s["model"]}) as r:
            return "vision" in (json.load(r).get("capabilities") or [])
    except (OSError, ValueError, http.client.HTTPException):
        return False


def _ollama(s, system, user, schema, max_tokens, temperature, on_text, cancelled, images=()):
    body = {"model": s["model"], "stream": True, "think": False, "keep_alive": service.KEEP_ALIVE,
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
            "options": {"num_ctx": int(s["num_ctx"]), "num_predict": int(max_tokens), "temperature": temperature}}
    if images:
        body["messages"][1]["images"] = [base64.b64encode(i).decode() for i in images]
    if schema:
        body["format"] = schema
    _USED.add((s["url"], s["model"]))
    try:
        resp = _open(s["url"] + "/api/chat", body, timeout=600)
    except urllib.error.HTTPError as e:
        detail = e.read().decode("utf-8", "replace")[:300]
        if e.code != 400 or "think" not in detail:   # manche Modelle kennen "think" nicht
            raise LLMError(f"Das lokale Modell meldet einen Fehler: {detail}") from e
        body.pop("think")
        resp = _open(s["url"] + "/api/chat", body, timeout=600)
    out, reason = [], None
    with resp:   # Schließen der Verbindung bricht die Erzeugung in Ollama ab
        for line in resp:
            if cancelled and cancelled():
                raise Cancelled("Abgebrochen.")
            d = json.loads(line)
            if d.get("error"):
                raise LLMError(f"Das lokale Modell meldet einen Fehler: {d['error']}")
            piece = (d.get("message") or {}).get("content") or ""
            if piece:
                out.append(piece)
                if on_text:
                    on_text("".join(out))
            if d.get("done"):
                reason = d.get("done_reason")
    if reason is None:
        raise http.client.IncompleteRead(b"")
    return "".join(out), reason


def _openai(s, system, user, schema, max_tokens, temperature, on_text, cancelled):
    body = {"model": s["model"], "stream": True, "max_tokens": int(max_tokens), "temperature": temperature,
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}]}
    if schema:
        body["response_format"] = {"type": "json_schema",
                                   "json_schema": {"name": "antwort", "strict": True, "schema": schema}}
    out, reason = [], None
    with _open(s["url"] + "/v1/chat/completions", body, timeout=600) as resp:
        for line in resp:
            if cancelled and cancelled():
                raise Cancelled("Abgebrochen.")
            line = line.decode("utf-8").strip()
            if not line.startswith("data:") or line == "data: [DONE]":
                continue
            for c in json.loads(line[5:]).get("choices") or []:
                piece = (c.get("delta") or {}).get("content") or ""
                if piece:
                    out.append(piece)
                    if on_text:
                        on_text("".join(out))
                reason = c.get("finish_reason") or reason
    return "".join(out), reason


def _claude(s, system, user, schema, max_tokens, images=()):
    import anthropic

    cfg = {"effort": "medium"}
    if schema:
        cfg["format"] = {"type": "json_schema", "schema": schema}
    try:
        with anthropic.Anthropic().beta.messages.stream(
                model=s["claude_model"], max_tokens=max(16000, int(max_tokens)),
                betas=["server-side-fallback-2026-07-01"], fallbacks="default", output_config=cfg, system=system,
                messages=[{"role": "user", "content": [{"type": "image", "source": {
                    "type": "base64", "media_type": "image/png", "data": base64.b64encode(i).decode()}} for i in images]
                    + [{"type": "text", "text": user}]}]) as stream:
            resp = stream.get_final_message()
    except anthropic.APIError as e:
        raise LLMError(f"Claude antwortet nicht: {e}") from e
    if getattr(_HERE, "spent", None) is not None:
        _HERE.spent.append((s["claude_model"], resp.usage.input_tokens, resp.usage.output_tokens))
    if resp.stop_reason == "refusal":
        raise LLMError("Claude hat diesen Text abgelehnt.")
    return "".join(b.text for b in resp.content if b.type == "text").strip()


def chat_json(system, user, schema, check=None, tries=2, **kw):
    """Wie chat(), liefert geprüftes JSON. Das Schema steht zusätzlich im Prompt, weil manche
    Ollama-Versionen „format“ bei ausgeschaltetem Nachdenken ignorieren."""
    if is_local():
        system += "\n\nAnswer with ONE JSON object only, no other text, matching this JSON schema:\n" + \
                  json.dumps(schema, ensure_ascii=False, separators=(",", ":"))
    err = None
    for _ in range(tries):
        text = chat(system, user, schema=schema, **kw)
        try:
            data = json.loads(text[text.index("{"):text.rindex("}") + 1])
            missing = [k for k in schema.get("required", []) if k not in data]
            if missing:
                raise ValueError("Felder fehlen: " + ", ".join(missing))
            if check:
                check(data)
            return data
        except (ValueError, KeyError, TypeError) as e:
            err = e
    raise LLMError(f"Das Modell hat kein brauchbares Ergebnis geliefert ({err}).")
