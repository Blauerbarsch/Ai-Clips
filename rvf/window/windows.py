"""Programmfenster für Windows (pywebview + Edge WebView2). Start und Schließen prüft packaging/windows/test.ps1."""
import ctypes
import json
import os
import threading
import time

import webview

# pywebview zählt Umlaute teils falsch, deshalb gehen Skripte nur als ASCII (\xfc, \u201e) hinüber
from . import BASE, EXTRACT_JS, REDDIT_HOME, data_dir, finish_post, is_reddit, take_js

# Leiste im Reddit-Fenster. Wird regelmäßig eingesetzt, weil Reddit die Seite ohne Neuladen umbaut.
# Der Rückgabewert sagt, ob der Knopf seit dem letzten Mal vom Nutzer gedrückt wurde.
BAR_JS = """(function(){
 var post=/\\/comments\\//.test(location.pathname), h=document.getElementById("aiclips-bar");
 if(!h&&document.body){h=document.createElement("div");h.id="aiclips-bar";
  h.style.cssText="position:fixed;right:20px;bottom:20px;z-index:2147483647;display:flex;gap:8px;font:15px system-ui";
  function add(t,css,fn){var b=document.createElement("button");b.textContent=t;
   b.style.cssText="border:0;border-radius:10px;padding:11px 16px;font:inherit;font-weight:600;cursor:pointer;box-shadow:0 3px 14px rgba(0,0,0,.4);"+css;
   b.addEventListener("click",function(e){if(e.isTrusted)fn()});h.appendChild(b);return b}
  add("\\u2190","background:#262b35;color:#fff",function(){history.back()});
  h._take=add("","background:#e8742a;color:#17110b",function(){h._hit=true});
  document.body.appendChild(h)}
 if(!h)return "";
 h._take.textContent=%s||(post?"Beitrag übernehmen":"Beitrag öffnen, dann übernehmen");
 h._take.disabled=!post;h._take.style.opacity=post?"1":".6";
 var hit=h._hit;h._hit=false;return hit&&post?"take":""})()"""
BRIDGE_JS = 'window.aiclipsShell={openReddit:function(u){window.pywebview.api.open_reddit(String(u||""))}};'


def ascii_js(script):
    return script.encode("ascii", "backslashreplace").decode()


class Api:
    """Nur für das Hauptfenster. Das Reddit-Fenster bekommt keine Schnittstelle."""

    def __init__(self, shell):
        self._shell = shell

    def open_reddit(self, url):
        self._shell.open_reddit(url)


class Shell:
    def __init__(self, url):
        self.url = url.rstrip("/")
        self.reddit = None
        # Auf kleinen Bildschirmen (Laptops) würde das Fenster sonst über den Rand ragen
        small = os.name == "nt" and (ctypes.windll.user32.GetSystemMetrics(0) < 1400 or
                                     ctypes.windll.user32.GetSystemMetrics(1) < 960)
        self.main = webview.create_window("AI Clips", self.url + "/", js_api=Api(self), width=1000 if small else 1320,
                                          height=640 if small else 880, maximized=small, background_color="#15120f")
        self.main.events.loaded += self.add_bridge
        self.main.events.closed += self.close_reddit

    def add_bridge(self):
        self.main.run_js(BRIDGE_JS)

    def close_reddit(self):
        if self.reddit:
            self.reddit.destroy()

    def open_reddit(self, url):
        url = url if is_reddit(url) else REDDIT_HOME
        if self.reddit:
            self.reddit.load_url(url)
            self.reddit.restore()
            return
        win = self.reddit = webview.create_window("Reddit – AI Clips", url, width=1100, height=860)
        win.events.closed += lambda: setattr(self, "reddit", None)
        threading.Thread(target=self.watch, args=(win,), daemon=True).start()

    def watch(self, win):
        win.events.loaded.wait()
        note, until = "", 0
        while self.reddit is win:
            try:
                if time.time() > until:
                    note = ""
                if win.run_js(ascii_js(BAR_JS % json.dumps(note))) == "take":
                    try:
                        post = finish_post(win.run_js(ascii_js(EXTRACT_JS)), self.url)
                        self.main.run_js(take_js(post))
                        self.main.restore()
                        note = "Übernommen"
                    except ValueError as e:
                        note = str(e)
                    until = time.time() + 5
            except Exception:  # Seite wechselt gerade
                pass
            time.sleep(0.4)


def run(url):
    if os.name == "nt":
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("Blauerbarsch.AIClips")
        # Schon offen? Dann vorhandenes Fenster nach vorn holen.
        run.mutex = ctypes.windll.kernel32.CreateMutexW(None, False, "AIClipsWindow")
        if ctypes.windll.kernel32.GetLastError() == 183:
            hwnd = ctypes.windll.user32.FindWindowW(None, "AI Clips")
            if hwnd:
                ctypes.windll.user32.ShowWindow(hwnd, 9)
                ctypes.windll.user32.SetForegroundWindow(hwnd)
                return 0
    webview.settings["ALLOW_DOWNLOADS"] = True
    Shell(url)
    webview.start(gui="edgechromium" if os.name == "nt" else None, private_mode=False, storage_path=data_dir(),
                  icon=os.path.join(BASE, "assets", "icon.ico" if os.name == "nt" else "icon.png"))
    return 0
