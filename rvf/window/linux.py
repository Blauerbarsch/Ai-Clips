"""Programmfenster für Linux (GTK 3 + WebKitGTK)."""
import os
import shutil
import subprocess
import sys

# WebKitGTK zeigt mit dem NVIDIA-Treiber sonst oft ein leeres Fenster
if os.path.exists("/proc/driver/nvidia") or os.path.exists("/dev/nvidiactl"):
    os.environ.setdefault("WEBKIT_DISABLE_DMABUF_RENDERER", "1")

import gi

gi.require_version("Gtk", "3.0")
gi.require_version("WebKit2", "4.1")
from gi.repository import Gio, GLib, Gtk, WebKit2  # noqa: E402

from . import BASE, EXTRACT_JS, REDDIT_HOME, data_dir, finish_post, is_post, is_reddit, take_js  # noqa: E402

BRIDGE_JS = """if (location.origin === "%s") window.aiclipsShell = {openReddit: url => window.webkit.messageHandlers.aiclips.postMessage(String(url || ""))};"""


def open_external(url):
    if not url.startswith(("http://", "https://")):
        return
    cmd = ["xdg-open", url]
    if os.path.exists("/run/.containerenv") and shutil.which("distrobox-host-exec"):
        cmd.insert(0, "distrobox-host-exec")
    subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)


class App(Gtk.Application):
    def __init__(self, url):
        flags = Gio.ApplicationFlags.FLAGS_NONE
        super().__init__(application_id="io.github.blauerbarsch.aiclips", flags=flags)
        self.url = url.rstrip("/")
        self.main = self.reddit = None

    # ---------- Hauptfenster
    def do_activate(self):
        if self.main:  # zweiter Klick auf das Symbol: vorhandenes Fenster nach vorn holen
            self.main.present()
            return
        icon = os.path.join(BASE, "assets", "icon.png")
        if os.path.exists(icon):
            Gtk.Window.set_default_icon_from_file(icon)
        Gtk.Settings.get_default().set_property("gtk-application-prefer-dark-theme", True)
        d = data_dir()
        self.context = WebKit2.WebContext.new_with_website_data_manager(WebKit2.WebsiteDataManager(
            base_data_directory=d, base_cache_directory=os.path.join(d, "cache")))
        self.context.get_cookie_manager().set_persistent_storage(
            os.path.join(d, "cookies.sqlite"), WebKit2.CookiePersistentStorage.SQLITE)
        self.context.connect("download-started", self.on_download)
        content = WebKit2.UserContentManager()
        content.register_script_message_handler("aiclips")
        content.connect("script-message-received::aiclips",
                        lambda _m, msg: self.open_reddit(msg.get_js_value().to_string()))
        content.add_script(WebKit2.UserScript.new(BRIDGE_JS % self.url, WebKit2.UserContentInjectedFrames.TOP_FRAME,
                                                  WebKit2.UserScriptInjectionTime.START, None, None))
        self.view = WebKit2.WebView(web_context=self.context, user_content_manager=content)
        self.view.connect("decide-policy", self.on_policy, lambda u: u.startswith(self.url + "/"))
        self.main = Gtk.ApplicationWindow(application=self, title="AI Clips")
        self.main.set_default_size(1320, 880)
        self.main.add(self.view)
        self.main.connect("destroy", lambda *_: self.quit())
        self.view.load_uri(self.url + "/")
        self.main.show_all()

    def on_policy(self, view, decision, kind, inside):
        if kind == WebKit2.PolicyDecisionType.RESPONSE:
            if not decision.is_mime_type_supported():
                # Heruntergeladen wird nur aus AI Clips, nicht von Reddit
                decision.download() if view is self.view else decision.ignore()
                return True
            return False
        action = decision.get_navigation_action()
        url = action.get_request().get_uri()
        if kind == WebKit2.PolicyDecisionType.NEW_WINDOW_ACTION:
            decision.ignore()
            if is_reddit(url):
                self.open_reddit(url)
            else:
                open_external(url)
            return True
        # Angeklickte Links nach draußen gehören in den normalen Browser
        if action.get_navigation_type() == WebKit2.NavigationType.LINK_CLICKED and not inside(url):
            decision.ignore()
            if view is self.view and is_reddit(url):
                self.open_reddit(url)
            else:
                open_external(url)
            return True
        return False

    def on_download(self, _ctx, download):
        def choose(dl, name):
            dlg = Gtk.FileChooserNative.new("Speichern unter", self.main, Gtk.FileChooserAction.SAVE, "Speichern", "Abbrechen")
            dlg.set_do_overwrite_confirmation(True)
            folder = GLib.get_user_special_dir(GLib.UserDirectory.DIRECTORY_DOWNLOAD)
            if folder:
                dlg.set_current_folder(folder)
            dlg.set_current_name(name or "download")
            if dlg.run() == Gtk.ResponseType.ACCEPT:
                dl.set_allow_overwrite(True)
                dl.set_destination(dlg.get_uri())
            else:
                dl.cancel()
            return True
        download.connect("decide-destination", choose)

    # ---------- Reddit-Fenster
    def open_reddit(self, url):
        url = url if is_reddit(url) else REDDIT_HOME
        if self.reddit:
            self.rview.load_uri(url)
            self.reddit.present()
            return
        self.rview = WebKit2.WebView(web_context=self.context)
        self.rview.connect("decide-policy", self.on_policy, is_reddit)
        self.rview.connect("notify::uri", lambda *_: self.sync_bar())
        self.rview.connect("load-changed", lambda *_: self.sync_bar())
        bar = Gtk.Box(spacing=6, margin=6)

        def button(icon, tip, fn):
            b = Gtk.Button.new_from_icon_name(icon, Gtk.IconSize.BUTTON)
            b.set_tooltip_text(tip)
            b.get_accessible().set_name(tip)
            b.connect("clicked", lambda *_: fn())
            bar.pack_start(b, False, False, 0)
            return b
        self.b_back = button("go-previous-symbolic", "Zurück", self.rview.go_back)
        self.b_fwd = button("go-next-symbolic", "Vor", self.rview.go_forward)
        button("view-refresh-symbolic", "Neu laden", self.rview.reload)
        button("go-home-symbolic", "Reddit-Startseite", lambda: self.rview.load_uri(REDDIT_HOME))
        self.b_take = Gtk.Button(label="Beitrag übernehmen")
        self.b_take.get_style_context().add_class("suggested-action")
        self.b_take.connect("clicked", lambda *_: self.take())
        bar.pack_end(self.b_take, False, False, 0)
        self.info = Gtk.Label(xalign=1, ellipsize=3)
        bar.pack_end(self.info, True, True, 6)
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        box.pack_start(bar, False, False, 0)
        box.pack_start(self.rview, True, True, 0)
        self.reddit = Gtk.ApplicationWindow(application=self, title="Reddit – AI Clips")
        self.reddit.set_default_size(1100, 860)
        self.reddit.add(box)
        self.reddit.connect("destroy", lambda *_: setattr(self, "reddit", None))
        self.sync_bar()
        self.rview.load_uri(url)
        self.reddit.show_all()

    def sync_bar(self):
        if not self.reddit and not hasattr(self, "info"):
            return
        self.b_back.set_sensitive(self.rview.can_go_back())
        self.b_fwd.set_sensitive(self.rview.can_go_forward())
        ready = is_post(self.rview.get_uri())
        self.b_take.set_sensitive(ready)
        self.info.set_text("" if ready else "Öffne einen Beitrag, um ihn zu übernehmen.")

    def take(self):
        def done(view, result):
            try:
                post = finish_post(view.evaluate_javascript_finish(result).to_string(), self.url)
            except Exception as e:
                self.info.set_text(str(e))
                return
            self.view.evaluate_javascript(take_js(post), -1, None, None, None, None)
            self.info.set_text("Übernommen.")
            self.main.present()
        # eigene JavaScript-Welt: die Reddit-Seite kann das Ergebnis nicht verändern
        self.rview.evaluate_javascript(EXTRACT_JS, -1, "aiclips", None, None, done)


def run(url):
    GLib.set_prgname("ai-clips")  # passt zu ai-clips.desktop, dadurch stimmt das Symbol in der Taskleiste
    GLib.set_application_name("AI Clips")
    if not Gtk.init_check(sys.argv)[0]:
        raise RuntimeError("Kein Bildschirm gefunden")
    app = App(url)
    return app.run(None)
