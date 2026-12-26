"""python -m pytest tests/test_setup.py – ohne Internet, Downloads kommen von einem kleinen lokalen Server."""
import hashlib
import http.server
import json
import os
import shutil
import subprocess
import threading
import time
import types

import pytest

from rvf import comfy, setup

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NO_GPU = {"ok": False, "total_gb": None, "used_gb": None, "free_gb": None, "users": []}
GPU = {"ok": True, "total_gb": 16, "used_gb": 1, "free_gb": 15, "users": []}


@pytest.fixture
def env(tmp_path, monkeypatch):
    home = tmp_path / "home"
    home.mkdir()
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("USERPROFILE", str(home))
    monkeypatch.delenv("COMFY_URL", raising=False)
    monkeypatch.setattr(setup, "STATE_FILE", str(home / "conf" / "setup.json"))
    monkeypatch.setattr(setup, "TASK", None)
    monkeypatch.setattr(comfy, "running", lambda *a, **k: False)
    monkeypatch.setattr(comfy, "gpu", lambda: dict(GPU))
    cfg = {"global": {"models_dir": str(tmp_path / "models"), "output_dir": str(tmp_path),
                      "comfy": {"dir": str(home / "ComfyUI"), "url": "http://127.0.0.1:1"}}, "profiles": {}}
    return home, cfg


def fake_comfy(d, start=None, python=False):
    (d / "custom_nodes").mkdir(parents=True)
    (d / "main.py").write_text("")
    if start:
        (d / start).write_text("echo hi")
    if python:
        (d / "venv" / "bin").mkdir(parents=True)
        (d / "venv" / "bin" / "python").write_text("")
    return d


def ids(item):
    return [a["id"] for a in item["actions"]]


def snapshot(d):
    return sorted(str(p.relative_to(d)) for p in d.rglob("*"))


def test_existing_comfy_is_used_and_nodes_are_linked(env):
    home, cfg = env
    d = fake_comfy(home / "ComfyUI", "start.sh")
    item = setup.check_comfy(BASE, cfg)
    assert ids(item)[0] == "nodes" and not item["need"]
    setup.do_nodes(setup.Task(["nodes"]), BASE, cfg)
    assert os.path.realpath(d / "custom_nodes" / "ai_clips") == os.path.realpath(os.path.join(BASE, "comfyui_nodes"))
    wf = d / "user" / "default" / "workflows" / "AI Clips Story.json"
    wf.write_text("eigene Änderung")
    os.unlink(d / "custom_nodes" / "ai_clips")
    os.symlink("/gibt/es/nicht", d / "custom_nodes" / "ai_clips")      # alter, toter Verweis
    setup.do_nodes(setup.Task(["nodes"]), BASE, cfg)
    assert wf.read_text() == "eigene Änderung"
    assert setup.check_comfy(BASE, cfg)["state"] == "ok"


def test_foreign_nodes_folder_is_never_touched(env):
    home, cfg = env
    d = fake_comfy(home / "ComfyUI", "start.sh")
    (d / "custom_nodes" / "ai_clips").mkdir()
    assert "nodes" not in ids(setup.check_comfy(BASE, cfg))
    with pytest.raises(setup.SetupError):
        setup.do_nodes(setup.Task(["nodes"]), BASE, cfg)


def test_other_comfy_is_found_and_only_gets_the_link(env, tmp_path):
    home, cfg = env
    d = fake_comfy(home / "ai" / "ComfyUI", python=True)
    act = setup.check_comfy(BASE, cfg)["actions"][0]
    assert act["id"] == f"comfy-use:{d}"
    before = snapshot(d)
    base = tmp_path / "prog"
    shutil.copytree(os.path.join(BASE, "workflows"), base / "workflows")
    (base / "comfyui_nodes").mkdir()
    setup.do_comfy_use(setup.Task([act["id"]]), str(base), cfg, str(d))
    new = [p for p in snapshot(d) if p not in before]
    assert all(p.startswith(("custom_nodes/ai_clips", "user")) for p in new)
    s = comfy.settings(cfg)
    script = os.path.join(s["dir"], s["start"])
    assert s["dir"] == str(d) and script.startswith(str(base))
    assert "main.py --listen 127.0.0.1 --port 8188" in open(script).read()
    assert setup.config_defaults()["global"]["comfy"]["dir"] == str(d)      # bleibt nach dem Neustart
    with pytest.raises(setup.SetupError):
        setup.do_comfy_use(setup.Task(["x"]), str(base), cfg, "/etc")


def test_install_refuses_filled_folder_and_needs_gpu(env, monkeypatch):
    home, cfg = env
    d = home / "ComfyUI"
    assert setup.check_comfy(BASE, cfg)["actions"][0]["id"] == "comfy"
    d.mkdir()
    (d / "wichtig.txt").write_text("x")
    assert "nodes" not in ids(setup.check_comfy(BASE, cfg))
    with pytest.raises(setup.SetupError, match="überschreibt nichts"):
        setup.do_comfy(setup.Task(["comfy"]), BASE, cfg)
    assert snapshot(d) == ["wichtig.txt"]
    monkeypatch.setattr(comfy, "gpu", lambda: dict(NO_GPU))
    (d / "wichtig.txt").unlink()
    assert "nodes" not in ids(setup.check_comfy(BASE, cfg))


def test_comfy_install_steps_and_resume(env, monkeypatch):
    home, cfg = env
    d = home / "ComfyUI"
    calls, fail = [], [True]

    def run(task, cmd, cwd=None, env=None):
        cmd = [str(c) for c in cmd]
        calls.append(" ".join(cmd))
        if "checkout" in cmd:
            assert "v0.50.0" in cmd
            (d / "custom_nodes").mkdir()
            (d / "main.py").write_text("")
        if cmd[1:2] == ["venv"]:
            os.makedirs(os.path.join(cmd[-1], "bin"))
            open(os.path.join(cmd[-1], "bin", "python"), "w").close()
        if "torch" in cmd and fail[0]:
            raise setup.SetupError("Internet weg")

    tags = "a\trefs/tags/v0.9.2\nb\trefs/tags/v0.50.0\nc\trefs/tags/v0.49.0\nd\trefs/tags/v0.50.0^{}"
    monkeypatch.setattr(setup, "_run", run)
    monkeypatch.setattr(setup, "_get_uv", lambda t: "uv")
    monkeypatch.setattr(setup, "_quiet", lambda *a, **k: (0, tags))
    with pytest.raises(setup.SetupError):
        setup.do_comfy(setup.Task(["comfy"]), BASE, cfg)
    assert setup.check_comfy(BASE, cfg)["actions"][0]["label"] == "Fortsetzen"
    fail[0], n = False, len(calls)
    setup.do_comfy(setup.Task(["comfy"]), BASE, cfg)
    assert not any("fetch" in c or " venv " in c for c in calls[n:])      # macht dort weiter
    assert os.access(d / "start.sh", os.X_OK) and str(d) in (d / "start.sh").read_text()
    assert setup.check_comfy(BASE, cfg)["state"] == "ok"


def test_windows_portable_and_start_script(env, tmp_path, monkeypatch):
    """Nur die Logik; echtes Windows ist damit nicht getestet."""
    d = tmp_path / "ComfyUI_windows_portable"
    fake_comfy(d / "ComfyUI")
    (d / "run_nvidia_gpu.bat").write_text("")
    (d / "python_embeded").mkdir()
    (d / "python_embeded" / "python.exe").write_text("")
    assert setup.comfy_code(str(d)) == str(d / "ComfyUI")
    assert setup._comfy_python(str(d)).endswith("python.exe")
    monkeypatch.setattr(setup, "NT", True)
    assert setup._start_file(str(d)) == "run_nvidia_gpu.bat"
    f = tmp_path / "s.bat"
    setup._write_start(str(f), r"C:\KI Kram\ComfyUI", r"C:\py\python.exe")
    assert b'cd /d "C:\\KI Kram\\ComfyUI"\r\n' in f.read_bytes()


def test_models_from_other_folders_count(env, tmp_path):
    home, cfg = env
    d = fake_comfy(home / "ComfyUI", "start.sh")
    def flux():
        return next(a for a in setup.check_comfy(BASE, cfg)["actions"] if a["id"] == "model:flux")
    assert flux()["download_mb"] == 17236
    ext = tmp_path / "platte" / "ckpt"
    ext.mkdir(parents=True)
    (ext / "flux1-schnell-fp8.safetensors").write_text("x")
    (d / "extra_model_paths.yaml").write_text(f"meins:\n  base_path: {tmp_path}/platte\n  checkpoints: ckpt\n")
    assert not flux()["missing"]


@pytest.fixture
def server():
    data = os.urandom(3_000_000)
    ranges = []

    class H(http.server.BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def do_GET(self):
            r = self.headers.get("Range")
            start = int(r[6:-1]) if r else 0
            ranges.append(start)
            self.send_response(206 if r else 200)
            self.send_header("Content-Length", str(len(data) - start))
            self.end_headers()
            self.wfile.write(data[start:])

    s = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{s.server_port}/x", data, ranges
    s.shutdown()


def test_download_resumes_and_checks(server, tmp_path, monkeypatch):
    monkeypatch.setenv("NO_PROXY", "127.0.0.1")
    url, data, ranges = server
    sha, dest = hashlib.sha256(data).hexdigest(), tmp_path / "m" / "f.bin"
    dest.parent.mkdir()
    (tmp_path / "m" / "f.bin.part").write_bytes(data[:1_000_000])
    setup._download(setup.Task([]), url, str(dest), len(data), sha)
    assert dest.read_bytes() == data and ranges == [1_000_000]
    dest.unlink()
    with pytest.raises(setup.SetupError, match="beschädigt"):
        setup._download(setup.Task([]), url, str(dest), len(data), "0" * 64)
    assert os.listdir(dest.parent) == []


def test_task_cancel_errors_and_guards(env, monkeypatch):
    home, cfg = env
    monkeypatch.setattr(setup, "check", lambda *a: {"items": []})
    sleep = lambda task, base, cfg: setup._run(task, ["sleep", "30"])      # noqa: E731

    def broken(task, base, cfg):
        raise setup.SetupError("kaputt")

    monkeypatch.setitem(setup.STEPS, "node", (broken, "Node.js"))
    monkeypatch.setitem(setup.STEPS, "voices", (sleep, "Stimmen"))
    for bad in ([], ["quatsch"], ["model"], ["node:x"]):
        with pytest.raises(setup.SetupError):
            setup.start(BASE, cfg, bad)
    with pytest.raises(setup.SetupError, match="gerendert"):
        setup.handle("run", {"ids": ["node"]}, BASE, cfg, rendering=True)
    setup.handle("run", {"ids": ["voices", "node"]}, BASE, cfg)
    t0 = time.time()
    while not (setup.TASK.step == 2 and setup.TASK.proc) and time.time() - t0 < 5:
        time.sleep(0.02)
    assert setup.TASK.ids == ["node", "voices"]          # richtige Reihenfolge, Fehler hält den Rest nicht auf
    with pytest.raises(setup.SetupError, match="läuft schon"):
        setup.start(BASE, cfg, ["node"])
    setup.handle("cancel", {}, BASE, cfg)
    while setup.busy() and time.time() - t0 < 10:
        time.sleep(0.02)
    assert setup.TASK.status == "abgebrochen" and "kaputt" in setup.TASK.view()["log"]


def test_missing_browser_libs_are_explained(env, tmp_path, monkeypatch):
    exe = tmp_path / "chrome"
    exe.write_text("")
    monkeypatch.setattr(setup, "find_browser", lambda b: str(exe))
    monkeypatch.setattr(setup, "_quiet", lambda cmd, *a, **k: (0, "\tlibnss3.so => not found") if cmd[0] == "ldd" else (127, "err"))
    monkeypatch.setattr(setup, "_sudo", lambda: ["sudo", "-n"])
    i = setup.check_browser(BASE)
    assert i["state"] == "bad" and i["actions"][0]["id"] == "syslibs" and "libnss3.so" in i["detail"]
    monkeypatch.setattr(setup, "_sudo", lambda: None)
    assert setup.check_browser(BASE)["actions"] == []


def test_every_action_has_a_step_and_a_license(env):
    home, cfg = env
    for i in setup.check(BASE, cfg)["items"]:
        assert i["state"] in ("ok", "warn", "bad") and i["id"] != "error", i
        for a in i["actions"]:
            assert a["id"].partition(":")[0] in setup.steps() and a["license"] and a["target"]


def test_parts_register_themselves_and_failures_do_not_stop_others(env, monkeypatch):
    home, cfg = env
    seen = []

    def bad(task, base, cfg, arg=None):
        raise setup.SetupError("geht nicht")

    part = types.SimpleNamespace(
        check=lambda base, cfg: setup._item("llm", "Modell", "warn", "Fehlt.", need=False, why="Schreibt.", actions=[
            setup._action("llm", "Laden", "Ollama", 100), setup._action("llm:klein", "Laden", "Kleines Modell", 900, needs=["llm"])]),
        STEPS={"llm": (lambda task, base, cfg, arg="": seen.append((arg, setup.blocks_render())), "Sprachmodell")})
    monkeypatch.setattr(setup, "_parts", lambda: [part])
    monkeypatch.setitem(setup.STEPS, "voices", (bad, "Stimmen"))
    llm = [i for i in setup.check(BASE, cfg)["items"] if i["id"] == "llm"]
    assert len(llm) == 1 and llm[0]["why"] == "Schreibt." and llm[0]["actions"][1]["needs"] == ["llm"]
    setup.start(BASE, cfg, ["llm:klein", "llm", "voices"])
    while setup.busy():
        time.sleep(0.05)
    v = setup.TASK.view()
    assert v["ids"][0] == "voices" and seen == [("", False), ("klein", False)]     # Nötiges zuerst, danach geht Rendern
    assert v["states"] == {"voices": "Fehler", "llm:klein": "fertig", "llm": "fertig"} and v["status"] == "Fehler"
    assert setup.load_state()["todo"] == ["voices"]
