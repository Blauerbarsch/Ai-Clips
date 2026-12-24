"""Vorschaubilder für die Bibliothek: ein Standbild je Video, erzeugt beim ersten Ansehen, danach aus cache/thumbs."""
import glob
import hashlib
import os
import shutil
import subprocess
import threading
import time

AT = 1.2                # Sekunde des Standbilds: Die Titelkarte ist eingeflogen, man erkennt die Story
PAUSE = 60              # so lange nach einem Fehler nicht erneut versuchen (NAS aus, Video noch nicht fertig)
_slots = threading.Semaphore(2)
_failed = {}


def ffmpeg(base):
    """-> (Programm, Umgebung). Der Renderer bringt ein ffmpeg mit, ein eigenes im System ist nur Ersatz."""
    exe = "ffmpeg.exe" if os.name == "nt" else "ffmpeg"
    for f in sorted(glob.glob(os.path.join(base, "cartoon", "node_modules", "@remotion", "compositor-*", exe))):
        folder = os.path.dirname(f)
        return f, {**os.environ, "LD_LIBRARY_PATH": folder, "DYLD_LIBRARY_PATH": folder}
    return shutil.which("ffmpeg"), dict(os.environ)


def path(base, rel, size, mtime_ns):
    """Gleicher Name für das lokale Video und seine Kopie am Speicherort."""
    key = f"{rel.replace(os.sep, '/')}|{size}|{mtime_ns}"
    return os.path.join(base, "cache", "thumbs", hashlib.sha1(key.encode("utf-8", "surrogatepass")).hexdigest() + ".jpg")


def make(base, src, dest, group=None):
    """Bild aus src (Datei oder http-Adresse) nach dest. -> dest oder None, wirft nie.
    Alle Videos einer group gelten nach einem Fehler kurz als nicht erreichbar."""
    group = group or dest
    if os.path.isfile(dest):
        return dest
    with _slots:
        if os.path.isfile(dest):
            return dest
        if time.time() - _failed.get(group, 0) < PAUSE:
            return None
        exe, env = ffmpeg(base)
        if not exe:
            return None
        env["no_proxy"] = "127.0.0.1,localhost"
        tmp = f"{dest}.{threading.get_ident()}.tmp"
        kw = {"creationflags": subprocess.CREATE_NO_WINDOW} if os.name == "nt" else {}
        try:
            os.makedirs(os.path.dirname(dest), exist_ok=True)
            for at in (AT, 0):              # sehr kurze Videos haben bei AT kein Bild mehr
                subprocess.run([exe, "-y", "-loglevel", "error", "-ss", str(at), "-i", src, "-frames:v", "1",
                                "-vf", "scale=540:-2", "-q:v", "4", "-f", "image2", "-c:v", "mjpeg", tmp],
                               env=env, stdin=subprocess.DEVNULL, capture_output=True, timeout=40, **kw)
                if os.path.isfile(tmp) and os.path.getsize(tmp):
                    os.replace(tmp, dest)
                    _failed.pop(group, None)
                    return dest
        except (OSError, subprocess.SubprocessError):
            pass
        finally:
            if os.path.exists(tmp):
                os.remove(tmp)
        _failed[group] = time.time()
        return None


def for_file(base, out_root, f):
    """Vorschaubild für ein Video im Ausgabeordner."""
    try:
        st = os.stat(f)
        rel = os.path.relpath(os.path.realpath(f), os.path.realpath(out_root))
    except (OSError, ValueError):
        return None
    return make(base, f, path(base, rel, st.st_size, st.st_mtime_ns))
