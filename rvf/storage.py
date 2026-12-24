"""Speicherort für fertige Videos: Programmordner, eigener Ordner (auch eingebundenes NAS) oder SMB-Freigabe.

Gerendert wird immer lokal nach output/. Danach kopiert deliver() das Video samt Beschreibung an den Speicherort.
Klappt das nicht, bleibt es lokal, wird vorgemerkt und später automatisch nachgeholt.

Einstellungen und Zugangsdaten liegen in ~/.config/ai-clips/ (nicht im Programmordner und damit nie im Repo).
Passwörter tauchen weder in Antworten an die Oberfläche noch in Meldungen auf.
"""
import errno
import hashlib
import json
import os
import re
import shutil
import socket
import sqlite3
import subprocess
import threading
import time
import uuid

CONF_DIR = os.path.join(os.path.expanduser("~"), ".config", "ai-clips")
HOST = "/run/host"            # Distrobox: hier liegt das Dateisystem des Rechners
STALL = 45                    # Sekunden ohne Fortschritt, dann gilt die Freigabe als weg
RETRY = 180                   # Abstand der automatischen neuen Versuche
CHUNK = 1 << 20
NET_FS = ("cifs", "smb3", "smbfs", "nfs", "nfs4", "fuse.sshfs", "fuse.rclone")
NO_SHARE = "Diese Freigabe gibt es auf dem Gerät nicht. Bitte den Namen der Freigabe prüfen."
_deliver_lock = threading.Lock()


class StorageError(RuntimeError):
    """Fehler mit einer Meldung, die der Mensch vor dem Bildschirm versteht."""


# ---------------------------------------------------------------- Hilfen
def _with_timeout(fn, seconds=20):
    """Zugriffe auf ein verschwundenes NAS können ewig hängen, deshalb in einem eigenen Thread."""
    box = {}

    def run():
        try:
            box["ok"] = fn()
        except BaseException as e:
            box["err"] = e

    t = threading.Thread(target=run, daemon=True)
    t.start()
    t.join(seconds)
    if t.is_alive():
        raise StorageError("Der Speicherort antwortet nicht. Ist das NAS an und im Netzwerk erreichbar?")
    if "err" in box:
        raise explain(box["err"]) from None
    return box["ok"]


def explain(e):
    """Technischer Fehler -> verständliche Meldung (ohne Zugangsdaten)."""
    if isinstance(e, StorageError):
        return e
    name, status = type(e).__name__, getattr(e, "ntstatus", None)
    if status is not None:
        name += " " + {0xC0000022: "AccessDenied", 0xC00000CC: "BadNetworkName", 0xC000007F: "DiskFull",
                       0xC0000034: "NotFound", 0xC000003A: "NotFound"}.get(status, "")
    if isinstance(e, ImportError):
        return StorageError("Der SMB-Baustein fehlt. Bitte die Installation von AI Clips einmal neu starten.")
    if any(k in name for k in ("LogonFailure", "WrongPassword", "SMBAuthenticationError", "PasswordExpired",
                               "SpnegoError", "BadMechanism")):
        return StorageError("Anmeldung abgelehnt. Bitte Benutzername und Passwort prüfen.")
    if "BadNetworkName" in name:
        return StorageError(NO_SHARE)
    if "AccessDenied" in name or isinstance(e, PermissionError):
        return StorageError("Kein Schreibrecht an diesem Ort. Bitte einen anderen Ordner wählen oder die Rechte ändern.")
    if "DiskFull" in name or getattr(e, "errno", None) == errno.ENOSPC:
        return StorageError("Am Speicherort ist kein Platz mehr frei.")
    if "NotFound" in name or getattr(e, "errno", None) in (errno.ENOENT, errno.ENOTDIR):
        return StorageError("Der Ordner ist nicht da. Ist das Laufwerk oder die Freigabe eingebunden?")
    if isinstance(e, (OSError, ValueError)) or name.startswith("SMB"):
        return StorageError("Der Speicherort ist nicht erreichbar. Ist das NAS an und im Netzwerk?")
    return StorageError(f"Unerwarteter Fehler am Speicherort ({type(e).__name__}).")


def _read_json(name, default):
    try:
        with open(os.path.join(CONF_DIR, name), encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def _write_json(name, data):
    os.makedirs(CONF_DIR, exist_ok=True)
    p = os.path.join(CONF_DIR, name)
    tmp = f"{p}.{uuid.uuid4().hex[:6]}.tmp"
    # Von Anfang an nur für den eigenen Benutzer lesbar.
    with os.fdopen(os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w", encoding="utf-8") as f:
        json.dump(data, f, indent=1, ensure_ascii=False)
    os.replace(tmp, p)


# ---------------------------------------------------------------- Ordner auf diesem Rechner
def in_container():
    return os.path.exists("/run/.containerenv") and os.path.isdir(HOST)


def _host_realpath(p):
    """realpath, das bei absoluten Verknüpfungen im Dateisystem des Rechners bleibt."""
    for _ in range(8):
        r = os.path.realpath(p)
        if p.startswith(HOST) and not r.startswith(HOST):
            p = HOST + r
            continue
        return r
    return p


def _plain(p):
    """Pfad so, wie er auf dem Rechner heißt (ohne /run/host)."""
    return (p[len(HOST):] or "/") if p == HOST or p.startswith(HOST + "/") else p


def _mounts():
    out = {}
    try:
        with open("/proc/self/mountinfo", encoding="utf-8") as f:
            for line in f:
                a, _, b = line.partition(" - ")
                mp = re.sub(r"\\([0-7]{3})", lambda m: chr(int(m[1], 8)), a.split()[4])
                out[mp] = b.split()[0]
    except OSError:
        pass
    return out


def _mount_of(real):
    best = "/"
    for mp in _mounts():
        if (real == mp or real.startswith(mp.rstrip("/") + "/")) and len(mp) > len(best):
            best = mp
    return _plain(best)


def _norm_mount(mp):
    """Bazzite: /mnt ist dasselbe wie /var/mnt."""
    return mp[4:] if mp.startswith("/var/") else mp


def _resolve(path):
    """Gewählter Pfad -> (Pfad, unter dem dieses Programm ihn sieht, Einbindepunkt)."""
    if os.name == "nt":
        if not os.path.isdir(path):
            raise FileNotFoundError(path)
        return path, ""
    path = _plain(os.path.abspath(path))
    cands = [path]
    if in_container():
        home = os.path.expanduser("~")
        cands = [path, HOST + path] if path == home or path.startswith(home + "/") else [HOST + path, path]
    found, denied = [], None
    for c in cands:
        r = _host_realpath(c)
        try:
            os.listdir(r)         # weckt automatisch eingebundene Freigaben auf
        except PermissionError as e:
            denied = e
            continue
        except OSError:
            continue
        found.append((r, _mount_of(r)))
    if not found:
        raise denied or FileNotFoundError(path)
    # Liegt an einer der Stellen eine Freigabe, zählt diese und nicht der leere Ordner darunter.
    return max(found, key=lambda f: len(_norm_mount(f[1])))


def _external(mount):
    """Einbindepunkt merken, wenn er nicht einfach die Systemplatte oder das Benutzerverzeichnis ist."""
    if not mount or mount == "/":
        return ""
    home = _norm_mount(os.path.realpath(os.path.expanduser("~")))
    m = _norm_mount(mount)
    return "" if home == m or home.startswith(m + "/") else m


class Folder:
    def __init__(self, loc):
        self.root, mount = _resolve(loc["path"])
        # Ohne diese Prüfung landen Videos bei fehlender Freigabe unbemerkt im leeren Ordner auf der Systemplatte.
        if loc.get("mount") and _norm_mount(mount) != loc["mount"]:
            raise StorageError("Die Freigabe oder das Laufwerk ist gerade nicht eingebunden.")
        self.mount = _external(mount)

    def _p(self, rel):
        return os.path.join(self.root, *[x for x in rel.split("/") if x])

    def dirs(self, rel=""):
        out = []
        with os.scandir(self._p(rel)) as it:
            for e in it:
                try:
                    if e.is_dir() and not e.name.startswith((".", "$")):
                        out.append(e.name)
                except OSError:
                    pass
        return sorted(out, key=str.lower)

    def makedirs(self, rel):
        os.makedirs(self._p(rel), exist_ok=True)

    def open(self, rel, mode):
        return open(self._p(rel), mode)

    def size(self, rel):
        try:
            return os.stat(self._p(rel)).st_size
        except FileNotFoundError:
            return None

    def rename(self, a, b):
        os.rename(self._p(a), self._p(b))

    def remove(self, rel):
        os.remove(self._p(rel))

    def free(self):
        return shutil.disk_usage(self.root).free

    def close(self):
        pass


# ---------------------------------------------------------------- SMB direkt (ohne Einbinden)
def _clean_part(s):
    return [x for x in re.split(r"[\\/]+", s or "") if x and x != "."]


def parse_smb(text):
    """smb://nas/Videos/Clips oder \\\\nas\\Videos\\Clips -> (Server, Freigabe, Ordner)"""
    t = re.sub(r"^smb:", "", text.strip(), flags=re.I)
    parts = _clean_part(t)
    if parts and "@" in parts[0]:
        parts[0] = parts[0].rsplit("@", 1)[1]
    return (parts + ["", ""])[0], (parts + ["", ""])[1], "/".join(parts[2:])


def _address(server):
    """Namen wie „nas.local“ kennt oft nur der Rechner selbst, nicht die Distrobox."""
    try:
        socket.getaddrinfo(server, 445)
        return server
    except OSError:
        if in_container() and shutil.which("distrobox-host-exec"):
            try:
                r = subprocess.run(["distrobox-host-exec", "getent", "ahostsv4", server], capture_output=True,
                                   text=True, timeout=8)
                if r.returncode == 0 and r.stdout.split():
                    return r.stdout.split()[0]
            except (OSError, subprocess.SubprocessError):
                pass
        raise StorageError(f"Das Gerät „{server}“ wurde im Netzwerk nicht gefunden. "
                           "Tipp: statt des Namens die IP-Adresse eintragen, z. B. 192.168.178.20.") from None


class Smb:
    def __init__(self, loc, password=None):
        import smbclient
        self.c = smbclient
        if password is None:
            password = _password(loc)
        user = loc.get("user") or ""
        self.server, self.port = _address(loc["server"]), int(loc.get("port") or 445)
        self.kw = {"connection_cache": {}, "port": self.port}
        try:
            session = smbclient.register_session(self.server, username=user or "guest", password=password or "",
                                                 connection_timeout=10, auth_protocol="ntlm", require_signing=bool(user),
                                                 **self.kw)
            self.root = f"\\\\{self.server}\\{loc['share']}"
            if not user:
                # Gast-Sitzungen haben keinen Schlüssel, die Zusatzprüfung beim Verbinden geht nur mit Anmeldung.
                from smbprotocol.tree import TreeConnect
                TreeConnect(session, self.root).connect(require_secure_negotiate=False)
            try:
                self.c.stat(self.root, **self.kw)
            except OSError as e:
                if e.errno == errno.ENOENT:
                    raise StorageError(NO_SHARE) from None
                raise
            sub = _clean_part(loc.get("folder"))
            if sub:
                self.root += "\\" + "\\".join(sub)
            self.c.stat(self.root, **self.kw)
        except BaseException:
            self.close()
            raise

    def _p(self, rel):
        return "\\".join([self.root] + _clean_part(rel))

    def dirs(self, rel=""):
        return sorted((e.name for e in self.c.scandir(self._p(rel), **self.kw)
                       if e.name not in (".", "..") and not e.name.startswith((".", "$")) and e.is_dir()),
                      key=str.lower)

    def makedirs(self, rel):
        self.c.makedirs(self._p(rel), exist_ok=True, **self.kw)

    def open(self, rel, mode):
        return self.c.open_file(self._p(rel), mode=mode, **({"share_access": "r"} if "r" in mode else {}), **self.kw)

    def size(self, rel):
        try:
            return self.c.stat(self._p(rel), **self.kw).st_size
        except OSError as e:
            if e.errno == errno.ENOENT:
                return None
            raise

    def rename(self, a, b):
        self.c.rename(self._p(a), self._p(b), **self.kw)

    def remove(self, rel):
        self.c.remove(self._p(rel), **self.kw)

    def free(self):
        return self.c.stat_volume(self.root, **self.kw).caller_available_size

    def close(self):
        try:
            self.c.reset_connection_cache(fail_on_error=False, connection_cache=self.kw["connection_cache"])
        except Exception:
            pass


def _cred_key(loc):
    return f"{loc['server'].lower()}:{loc.get('port') or 445}|{loc.get('user') or ''}"


def _password(loc):
    return _read_json("smb.json", {}).get(_cred_key(loc), "")


def _connect(loc, password=None):
    return Smb(loc, password) if loc["kind"] == "smb" else Folder(loc)


# ---------------------------------------------------------------- Einstellungen
def settings():
    s = _read_json("storage.json", {})
    return {"location": s.get("location") or {"kind": "local"}, "keep_local": s.get("keep_local", True)}


def label(loc):
    if loc["kind"] == "smb":
        return "/".join(["//" + loc["server"], loc["share"]] + _clean_part(loc.get("folder")))
    return loc.get("path") or "Programmordner"


def _location(data):
    """Eingaben der Oberfläche prüfen."""
    if data.get("kind") == "smb":
        server, share, folder = (data.get("server") or "").strip(), (data.get("share") or "").strip(), data.get("folder") or ""
        if re.match(r"^(smb:|[\\/]{2})", server, re.I):       # ganze Adresse ins erste Feld kopiert
            server, share2, folder2 = parse_smb(server)
            share, folder = share or share2, folder or folder2
        if not re.fullmatch(r"[A-Za-z0-9_]([A-Za-z0-9_.-]*[A-Za-z0-9_])?", server):
            raise StorageError("Bitte den Namen oder die IP-Adresse des Geräts eintragen, z. B. 192.168.178.20.")
        sh = _clean_part(share)
        if not sh:
            raise StorageError("Bitte den Namen der Freigabe eintragen, z. B. Videos.")
        parts = sh[1:] + _clean_part(folder)
        if ".." in parts:
            raise StorageError("Ungültiger Ordner.")
        return {"kind": "smb", "server": server, "share": sh[0], "folder": "/".join(parts),
                "user": (data.get("user") or "").strip(), "port": int(data.get("port") or 445)}
    path = os.path.expanduser((data.get("path") or "").strip())
    if os.name != "nt" and re.match(r"^(smb:|\\\\|//)", path, re.I):
        raise StorageError("Das ist eine Netzwerk-Adresse. Bitte „Netzwerk-Freigabe (SMB)“ benutzen.")
    if not path or not os.path.isabs(path):
        raise StorageError("Bitte einen vollständigen Ordnerpfad angeben.")
    return {"kind": "folder", "path": _plain(os.path.abspath(path))}


def _probe(fs):
    """Schreibtest: kleine Datei anlegen, zurücklesen, löschen. Gibt den freien Platz zurück."""
    name, data = f".ai-clips-test-{uuid.uuid4().hex[:8]}", os.urandom(64)
    with fs.open(name, "wb") as f:
        f.write(data)
    try:
        with fs.open(name, "rb") as f:
            if f.read() != data:
                raise StorageError("Der Schreibtest ist fehlgeschlagen: Die Testdatei kam verändert zurück.")
    finally:
        fs.remove(name)
    return fs.free()


def test(loc, password=None):
    def run():
        fs = _connect(loc, password)
        try:
            return _probe(fs), getattr(fs, "mount", "")
        finally:
            fs.close()
    return _with_timeout(run, 30)


def _shortcuts():
    if os.name == "nt":
        drives = os.listdrives() if hasattr(os, "listdrives") else ["C:\\"]
        return [{"name": "Benutzerordner", "path": os.path.expanduser("~")}] + [{"name": d, "path": d} for d in drives]
    out = [{"name": "Persönlicher Ordner", "path": os.path.expanduser("~")}]
    seen = set()
    for mp, fs in sorted(_mounts().items()):
        p = _plain(mp)
        net = fs in NET_FS
        if _norm_mount(p) in seen or not (net or _norm_mount(p).startswith(("/mnt/", "/media/", "/run/media/"))):
            continue
        if fs == "autofs" or " " in fs:
            net = True
        seen.add(_norm_mount(p))
        out.append({"name": (os.path.basename(p) or p) + (" (Netzwerk)" if net else ""), "path": p})
    gvfs = f"/run/user/{os.getuid()}/gvfs"
    try:
        for n in sorted(os.listdir(gvfs)):
            if n.startswith("smb-share:"):
                out.append({"name": n[10:].replace("server=", "").replace(",share=", "/") + " (Netzwerk)",
                            "path": f"{gvfs}/{n}"})
    except OSError:
        pass
    return out + [{"name": "Ganzer Rechner", "path": "/"}]


def _browse(data):
    if data.get("kind") != "smb" and not data.get("path"):
        data = {**data, "path": os.path.expanduser("~")}
    loc, pw = _location(data), data.get("password") or None

    def run():
        fs = _connect(loc, pw)
        try:
            if data.get("mkdir"):
                name = data["mkdir"].strip()
                if not name or name.startswith(".") or re.search(r'[\\/:*?"<>|]', name):
                    raise StorageError("Dieser Ordnername geht nicht.")
                fs.makedirs(name)
            return fs.dirs()
        finally:
            fs.close()

    dirs = _with_timeout(run)
    if loc["kind"] == "smb":
        parts = _clean_part(loc["folder"])
        return {"location": loc, "label": label(loc), "dirs": dirs,
                "parent": "/".join(parts[:-1]) if parts else None}
    parent = os.path.dirname(loc["path"])
    return {"location": loc, "label": loc["path"], "parent": parent if parent != loc["path"] else None,
            "dirs": dirs, "shortcuts": _with_timeout(_shortcuts), "sep": os.sep}


# ---------------------------------------------------------------- Kopieren und Verzeichnis der Kopien
class Store:
    def __init__(self, base, out_root):
        self.base, self.out = base, os.path.realpath(out_root)
        self.db = os.path.join(base, "storage.db")
        self._sql("""CREATE TABLE IF NOT EXISTS copies (id INTEGER PRIMARY KEY, rel TEXT, size INTEGER, mtime INTEGER,
                     loc TEXT, dest TEXT, caption TEXT, copied_at REAL)""")
        self._sql("CREATE TABLE IF NOT EXISTS pending (rel TEXT PRIMARY KEY, error TEXT, since REAL)")

    def _sql(self, q, args=()):
        con = sqlite3.connect(self.db, timeout=20)
        con.row_factory = sqlite3.Row
        try:
            with con:
                return con.execute(q, args).fetchall()
        finally:
            con.close()

    # -- nach dem Rendern
    def deliver(self, outputs, log=print, keep_local=None):
        """Fertige Videos an den Speicherort kopieren. Wirft nie: Das Video ist ja schon fertig."""
        try:
            s = settings()
            if s["location"]["kind"] == "local":
                return True
            if keep_local is None:
                keep_local = s["keep_local"]
            where = label(s["location"])
            log(f"Kopiere nach {where} ...")
            with _deliver_lock:
                for k, mp4 in enumerate(outputs):
                    try:
                        dest = self._copy_guarded(mp4, s["location"], keep_local)
                        log(f"    -> gespeichert: {where}/{dest}")
                    except Exception as e:
                        msg = str(explain(e))
                        for m in outputs[k:]:
                            self._sql("INSERT OR REPLACE INTO pending VALUES (?,?,?)", (self._rel(m), msg, time.time()))
                        log(f"Nicht nach {where} kopiert: {msg}\n"
                            "Das Video ist fertig und liegt im Programmordner. AI Clips versucht es automatisch weiter.")
                        return False
            return True
        except Exception as e:
            log(f"Speicherort: {explain(e)} Das Video liegt im Programmordner.")
            return False

    def _rel(self, f):
        return os.path.relpath(os.path.realpath(f), self.out).replace(os.sep, "/")

    def _copy_guarded(self, mp4, loc, keep_local):
        st = {"beat": time.monotonic(), "stop": False}
        box = {}

        def run():
            try:
                box["ok"] = self._copy(mp4, loc, keep_local, st)
            except BaseException as e:
                box["err"] = e

        t = threading.Thread(target=run, daemon=True)
        t.start()
        while t.is_alive():
            t.join(0.3)
            if time.monotonic() - st["beat"] > STALL:
                st["stop"] = True      # hängender Thread darf später nichts mehr umbenennen oder löschen
                raise StorageError("Der Speicherort antwortet nicht mehr.")
        if "err" in box:
            raise box["err"]
        return box["ok"]

    def _copy(self, mp4, loc, keep_local, st):
        def beat():
            if st["stop"]:
                raise StorageError("abgebrochen")
            st["beat"] = time.monotonic()

        rel, info = self._rel(mp4), os.stat(mp4)
        txt = os.path.splitext(mp4)[0] + ".txt"
        caption = ""
        if os.path.exists(txt):
            with open(txt, encoding="utf-8") as f:
                caption = f.read()
        fs = _connect(loc)
        tmp = None
        try:
            beat()
            free = fs.free()
            if free < info.st_size + 20e6:
                raise StorageError(f"Am Speicherort ist zu wenig Platz ({free / 1e9:.1f} GB frei).")
            folder, name = os.path.split(rel)
            fs.makedirs(folder)
            stem, ext = os.path.splitext(name)
            pre = folder + "/" if folder else ""
            dest, n = f"{pre}{stem}{ext}", 1
            while (fs.size(dest) is not None      # vorhandene Dateien nie überschreiben
                   or caption and fs.size(os.path.splitext(dest)[0] + ".txt") is not None):
                n += 1
                dest = f"{pre}{stem}_{n}{ext}"
            tmp = f"{pre}.{stem}.{uuid.uuid4().hex[:6]}.part"
            sha = hashlib.sha256()
            with open(mp4, "rb") as src, fs.open(tmp, "wb") as dst:
                while chunk := src.read(CHUNK):
                    dst.write(chunk)
                    sha.update(chunk)
                    beat()
            if fs.size(tmp) != info.st_size:
                raise StorageError("Die Kopie ist unvollständig.")
            if not keep_local:                    # erst zurücklesen und vergleichen, dann lokal löschen
                back = hashlib.sha256()
                with fs.open(tmp, "rb") as f:
                    while chunk := f.read(CHUNK):
                        back.update(chunk)
                        beat()
                if back.digest() != sha.digest():
                    raise StorageError("Die Kopie ist beschädigt angekommen.")
            if caption:
                with fs.open(os.path.splitext(dest)[0] + ".txt", "wb") as f:
                    f.write(caption.encode("utf-8"))
            beat()
            fs.rename(tmp, dest)
            tmp = None
            beat()
            self._sql("INSERT INTO copies (rel,size,mtime,loc,dest,caption,copied_at) VALUES (?,?,?,?,?,?,?)",
                      (rel, info.st_size, info.st_mtime_ns, json.dumps(loc), dest, caption, time.time()))
            self._sql("DELETE FROM pending WHERE rel=?", (rel,))
            if not keep_local:
                for f in (mp4, txt):
                    try:
                        os.remove(f)
                    except OSError:
                        pass
            return dest
        finally:
            if tmp and not st["stop"]:
                try:
                    fs.remove(tmp)
                except Exception:
                    pass
            fs.close()

    # -- nachholen
    def pending(self):
        return [dict(r) for r in self._sql("SELECT * FROM pending ORDER BY since")]

    def retry(self):
        s = settings()
        if s["location"]["kind"] == "local":
            self._sql("DELETE FROM pending")
            return 0
        done = 0
        for p in self.pending():
            f = os.path.join(self.out, *p["rel"].split("/"))
            if not os.path.isfile(f):
                self._sql("DELETE FROM pending WHERE rel=?", (p["rel"],))
                continue
            with _deliver_lock:
                if not self._sql("SELECT 1 FROM pending WHERE rel=?", (p["rel"],)):
                    continue                      # inzwischen erledigt
                try:
                    self._copy_guarded(f, s["location"], s["keep_local"])
                    done += 1
                except Exception as e:
                    self._sql("UPDATE pending SET error=? WHERE rel=?", (str(explain(e)), p["rel"]))
                    raise explain(e) from None
        return done

    def start_retry_loop(self):
        def loop():
            while True:
                time.sleep(RETRY)
                try:
                    if self.pending():
                        self.retry()
                except Exception:
                    pass                          # Grund steht in der Liste, nächster Versuch folgt
        threading.Thread(target=loop, daemon=True).start()

    # -- Bibliothek
    def merge_library(self, vids):
        """Lokale Videos kennzeichnen und die ergänzen, die nur am Speicherort liegen (ohne Zugriff aufs NAS)."""
        waiting = {p["rel"] for p in self.pending()}
        rows = {}
        for r in self._sql("SELECT * FROM copies ORDER BY id"):
            rows[(r["rel"], r["size"], r["mtime"])] = r
        for v in vids:
            rel = v["file"].replace(os.sep, "/")
            v["pending"] = rel in waiting
            try:
                st = os.stat(os.path.join(self.out, v["file"]))
            except OSError:
                continue
            r = rows.pop((rel, st.st_size, st.st_mtime_ns), None)
            if r:
                v["also"] = label(json.loads(r["loc"]))
        for r in rows.values():
            vids.append({"file": r["dest"], "folder": os.path.dirname(r["rel"]), "mtime": r["mtime"] / 1e9,
                         "mb": round(r["size"] / 1e6, 1), "caption": r["caption"], "pending": False,
                         "at": label(json.loads(r["loc"])), "url": f"/stored/{r['id']}.mp4",
                         "thumb": f"/thumb/stored/{r['id']}"})
        return vids

    def stored_id(self, rel):
        r = self._sql("SELECT id FROM copies WHERE rel=? ORDER BY id DESC LIMIT 1", (rel.replace(os.sep, "/"),))
        return r[0]["id"] if r else None

    def copy_info(self, cid):
        r = self._sql("SELECT * FROM copies WHERE id=?", (cid,))
        return r[0] if r else None

    def open_stored(self, cid):
        """-> (Datei, Größe, Aufräumfunktion)"""
        r = self._sql("SELECT * FROM copies WHERE id=?", (cid,))
        if not r:
            raise StorageError("nicht gefunden")

        def run():
            fs = _connect(json.loads(r[0]["loc"]))
            try:
                size = fs.size(r[0]["dest"])
                if size is None:
                    raise StorageError("Das Video liegt nicht mehr am Speicherort.")
                return fs.open(r[0]["dest"], "rb"), size, fs.close
            except BaseException:
                fs.close()
                raise
        return _with_timeout(run)

    # -- Anfragen der Oberfläche
    def state(self):
        s = settings()
        loc = s["location"]
        return {**s, "label": label(loc), "pending": self.pending(), "local": self.out,
                "has_password": loc["kind"] == "smb" and bool(_password(loc))}

    def handle(self, action, data):
        if action == "browse":
            return _browse(data)
        if action == "retry":
            return {"done": self.retry(), **self.state()}
        if action == "keep_local":
            _write_json("storage.json", {**settings(), "keep_local": bool(data.get("on"))})
            return self.state()
        if action == "check":
            loc = settings()["location"]
            free = shutil.disk_usage(self.out).free if loc["kind"] == "local" else test(loc)[0]
            return {**self.state(), "free_gb": round(free / 1e9, 1)}
        if action == "set":
            if data.get("kind") == "local":
                loc, free = {"kind": "local"}, shutil.disk_usage(self.out).free
            else:
                loc, pw = _location(data), data.get("password") or None
                free, mount = test(loc, pw)
                if loc["kind"] == "folder":
                    real = os.path.realpath(_with_timeout(lambda: _resolve(loc["path"])[0]))
                    if real == self.out or real.startswith(self.out + os.sep):
                        raise StorageError("Das ist schon der Ausgabeordner des Programms. Bitte einen anderen Ordner wählen.")
                    if mount:
                        loc["mount"] = mount
                elif pw:
                    creds = _read_json("smb.json", {})
                    creds[_cred_key(loc)] = pw
                    _write_json("smb.json", creds)
            _write_json("storage.json", {**settings(), "location": loc})
            if loc["kind"] == "local":
                self._sql("DELETE FROM pending")
            return {**self.state(), "free_gb": round(free / 1e9, 1)}
        raise StorageError("nicht gefunden")
