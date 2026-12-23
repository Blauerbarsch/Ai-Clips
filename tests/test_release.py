"""python -m pytest tests/test_release.py – Aktualisieren beim Windows-Setup, ohne Internet."""
import hashlib
import json

import pytest

from rvf import setup, updater


@pytest.fixture
def rel(tmp_path, monkeypatch):
    app = tmp_path / "app"
    app.mkdir()
    (app / "release.json").write_text(json.dumps({"version": "0.1.0-beta.2", "repo": "a/b", "date": "23.12.2026"}))
    exe = tmp_path / "neu.exe"
    exe.write_bytes(b"setup" * 1000)

    def release(tag, digest="sha256:" + hashlib.sha256(exe.read_bytes()).hexdigest(), **kw):
        return {"tag_name": tag, "body": "Neu: " + tag, "assets": [
            {"name": f"AI-Clips-Setup-{tag[1:]}.exe", "size": 5000, "digest": digest, "browser_download_url": exe.as_uri()}], **kw}

    def publish(*rs):
        (tmp_path / "r.json").write_text(json.dumps(rs))
        monkeypatch.setenv("AICLIPS_UPDATE_URL", (tmp_path / "r.json").as_uri())

    monkeypatch.setattr(updater.tempfile, "gettempdir", lambda: str(tmp_path / "temp"))
    return app, release, publish


def test_order():
    v = ["0.1.0-beta.2", "0.1.0-beta.10", "0.1.0", "0.1.1-beta.1", "0.2.0"]
    assert sorted(v, key=updater._key) == v and updater._key("nightly") is None


def test_only_newer_and_safe_releases(rel):
    app, release, publish = rel
    publish(release("v0.1.0-beta.1"), release("v0.1.0-beta.2"), release("v0.1.0-beta.10"), release("v0.1.0"),
            release("v0.3.0", digest=None), release("v0.4.0", draft=True), {"tag_name": "x", "assets": []})
    c = updater.check(str(app))
    assert c["behind"] == 2 and c["log"][0] == "Version 0.1.0"
    (app / "release.json").write_text(json.dumps({"version": "0.1.0", "repo": "a/b"}))
    publish(release("v0.2.0-beta.1"))
    assert updater.check(str(app))["behind"] == 0       # fertige Version bekommt keine Vorab-Version


def test_update_checks_file_before_starting_it(rel, monkeypatch):
    app, release, publish = rel
    started = []
    monkeypatch.setattr(updater, "run_setup", started.append)
    publish(release("v0.2.0", digest="sha256:" + "0" * 64))
    with pytest.raises(setup.SetupError, match="beschädigt"):
        setup.do_update(setup.Task(["update"]), str(app), {})
    assert not started
    publish(release("v0.2.0"))
    setup.do_update(setup.Task(["update"]), str(app), {})
    assert started == [updater.setup_file({"version": "0.2.0"})]


def test_git_install_stays_on_git(rel):
    app, _, _ = rel
    assert updater.version(str(app))["version"] == "0.1.0-beta.2"
    (app / ".git").mkdir()
    assert updater.release(str(app)) is None
