"""python -m pytest tests"""
import os

import pytest

from rvf import storage


@pytest.fixture
def env(tmp_path, monkeypatch):
    monkeypatch.setattr(storage, "CONF_DIR", str(tmp_path / "conf"))
    out, nas = tmp_path / "output", tmp_path / "nas"
    (out / "eigene").mkdir(parents=True)
    nas.mkdir()
    mp4 = out / "eigene" / "a.mp4"
    mp4.write_bytes(os.urandom(3_000_000))
    (out / "eigene" / "a.txt").write_text("Text äöü", encoding="utf-8")
    return storage.Store(str(tmp_path), str(out)), mp4, nas


def lib(st, mp4):
    vids = [{"file": "eigene/a.mp4"}] if mp4.exists() else []
    return st.merge_library(vids)


def test_copy_keeps_local_and_never_overwrites(env):
    st, mp4, nas = env
    (nas / "eigene").mkdir()
    (nas / "eigene" / "a.mp4").write_bytes(b"fremd")
    st.handle("set", {"kind": "folder", "path": str(nas)})
    assert st.deliver([str(mp4)], log=lambda m: None)
    assert (nas / "eigene" / "a.mp4").read_bytes() == b"fremd"
    assert (nas / "eigene" / "a_2.mp4").read_bytes() == mp4.read_bytes()
    assert (nas / "eigene" / "a_2.txt").read_text(encoding="utf-8") == "Text äöü"
    v = lib(st, mp4)
    assert len(v) == 1 and v[0]["also"] == str(nas)


def test_missing_target_stays_local_and_is_retried(env):
    st, mp4, nas = env
    st.handle("set", {"kind": "folder", "path": str(nas)})
    st.handle("keep_local", {"on": False})
    nas.rename(str(nas) + "-weg")
    log = []
    assert not st.deliver([str(mp4)], log=log.append)
    assert mp4.exists() and len(st.pending()) == 1 and "Nicht nach" in log[-1]
    assert lib(st, mp4)[0]["pending"]
    os.rename(str(nas) + "-weg", nas)
    data = mp4.read_bytes()
    assert st.retry() == 1 and not mp4.exists() and not st.pending()
    v = lib(st, mp4)
    assert v[0]["at"] == str(nas) and v[0]["caption"] == "Text äöü"
    fh, size, done = st.open_stored(st.stored_id("eigene/a.mp4"))
    assert fh.read() == data and size == len(data)


def test_unmounted_share_is_not_written_to(env, monkeypatch):
    st, mp4, nas = env
    monkeypatch.setattr(storage, "_mount_of", lambda real: str(nas))
    st.handle("set", {"kind": "folder", "path": str(nas)})
    monkeypatch.setattr(storage, "_mount_of", lambda real: "/")
    assert not st.deliver([str(mp4)], log=lambda m: None)
    assert os.listdir(nas) == [] and "nicht eingebunden" in st.pending()[0]["error"]


def test_hanging_target_gives_up(env, monkeypatch):
    st, mp4, nas = env
    st.handle("set", {"kind": "folder", "path": str(nas)})
    monkeypatch.setattr(storage, "STALL", 0.5)
    monkeypatch.setattr(storage.Folder, "free", lambda self: storage.time.sleep(60))
    assert not st.deliver([str(mp4)], log=lambda m: None)
    assert "antwortet nicht" in st.pending()[0]["error"]


def test_container_prefers_the_real_mount(tmp_path, monkeypatch):
    host = tmp_path / "host"
    inside = tmp_path / "mnt" / "nas"
    inside.mkdir(parents=True)
    (tmp_path / "x").mkdir()
    seen = str(host) + str(inside)
    os.makedirs(seen)
    monkeypatch.setattr(storage, "HOST", str(host))
    monkeypatch.setattr(storage, "in_container", lambda: True)
    monkeypatch.setattr(storage, "_mounts", lambda: {"/": "overlay", seen: "cifs"})
    assert storage._resolve(str(inside)) == (seen, str(inside))


def test_rejects_output_folder_and_network_address(env):
    st, mp4, nas = env
    with pytest.raises(storage.StorageError):
        st.handle("set", {"kind": "folder", "path": str(mp4.parent)})
    with pytest.raises(storage.StorageError):
        st.handle("set", {"kind": "folder", "path": "//nas/Videos"})


def test_parse_smb():
    assert storage.parse_smb("smb://ich@nas/Videos/Clips/neu") == ("nas", "Videos", "Clips/neu")
    assert storage.parse_smb(r"\\nas\Videos") == ("nas", "Videos", "")
