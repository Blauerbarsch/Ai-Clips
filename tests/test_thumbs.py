"""python -m pytest tests"""
import os
import shutil
import subprocess

import pytest

from rvf import thumbs

pytestmark = pytest.mark.skipif(not shutil.which("ffmpeg"), reason="ffmpeg fehlt")


def video(path, seconds):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", f"testsrc=s=108x192:d={seconds}:r=10",
                    "-pix_fmt", "yuv420p", str(path)], check=True)


@pytest.mark.parametrize("seconds", [2, 0.5])          # auch kürzer als der Zeitpunkt des Standbilds
def test_bild_entsteht_einmal(tmp_path, monkeypatch, seconds):
    out = tmp_path / "output"
    f = out / "eigene" / "ä b.mp4"
    video(f, seconds)
    jpg = thumbs.for_file(str(tmp_path), str(out), str(f))
    assert open(jpg, "rb").read(2) == b"\xff\xd8"
    st = os.stat(f)
    assert jpg == thumbs.path(str(tmp_path), "eigene/ä b.mp4", st.st_size, st.st_mtime_ns)   # so findet es die Kopie auf dem NAS
    monkeypatch.setattr(thumbs.subprocess, "run", lambda *a, **k: pytest.fail("neu erzeugt"))
    assert thumbs.for_file(str(tmp_path), str(out), str(f)) == jpg
    assert os.listdir(os.path.dirname(jpg)) == [os.path.basename(jpg)]


def test_kaputtes_video_macht_pause(tmp_path, monkeypatch):
    f = tmp_path / "output" / "a.mp4"
    f.parent.mkdir()
    f.write_bytes(b"kein Video")
    assert thumbs.for_file(str(tmp_path), str(f.parent), str(f)) is None
    monkeypatch.setattr(thumbs.subprocess, "run", lambda *a, **k: pytest.fail("sofort erneut versucht"))
    assert thumbs.for_file(str(tmp_path), str(f.parent), str(f)) is None
