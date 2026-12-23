"""ComfyUI-Nodes für die Reddit Story Video Factory.

Wird von install.sh eingerichtet (Link nach ~/ComfyUI/custom_nodes/ai_clips). Gerendert wird im eigenen
Python der Pipeline (.venv), ComfyUI braucht deshalb keine zusätzlichen Pakete.
"""
import os
import shutil
import sys

FACTORY_DIR = os.environ.get("RVF_HOME") or os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
if FACTORY_DIR not in sys.path:
    sys.path.insert(0, FACTORY_DIR)

import json  # noqa: E402
import subprocess  # noqa: E402

from rvf import jobs, llm, storygen  # noqa: E402
from rvf import lang as langs  # noqa: E402

VENV_PY = os.path.join(FACTORY_DIR, ".venv", "Scripts", "python.exe") if os.name == "nt" else \
    os.path.join(FACTORY_DIR, ".venv", "bin", "python")
if os.path.exists(os.path.join(FACTORY_DIR, "python", "python.exe")):     # Windows-Setup
    VENV_PY = os.path.join(FACTORY_DIR, "python", "python.exe")


def _call(fn, **kwargs):
    """Läuft im Python der Pipeline (.venv), falls vorhanden; sonst direkt hier."""
    if not os.path.exists(VENV_PY):
        if fn == "write_story":
            try:
                return storygen.write_story(**kwargs)
            finally:
                llm.unload()
        return jobs.make_video(FACTORY_DIR, _cfg(), **kwargs)
    env = dict(os.environ)
    envsh = os.path.join(FACTORY_DIR, ".tools", "env.json")
    if os.path.exists(envsh):
        with open(envsh) as f:
            extra = json.load(f)
        env["PATH"] = extra.get("path", "") + os.pathsep + env.get("PATH", "")
        env.update({k: v for k, v in extra.items() if k != "path"})
    p = subprocess.run([VENV_PY, "-m", "rvf.call"], cwd=FACTORY_DIR, input=json.dumps({"fn": fn, "kwargs": kwargs}),
                       capture_output=True, text=True, env=env)
    for line in p.stdout.splitlines():
        if line.startswith("RVF_RESULT "):
            return json.loads(line[11:])
        print("[story-video]", line)
    raise RuntimeError((p.stderr or p.stdout)[-2000:] or "Rendern fehlgeschlagen")

try:
    import folder_paths  # ComfyUI
except ImportError:  # außerhalb von ComfyUI (Tests)
    folder_paths = None


def _cfg():
    import factory
    return factory.load_cfg(os.path.join(FACTORY_DIR, "config.yaml"))


def _profile_cfg():
    """Nur die Profile lesen (braucht nur PyYAML, das ComfyUI ohnehin hat)."""
    import yaml
    with open(os.path.join(FACTORY_DIR, "config.yaml"), encoding="utf-8") as f:
        cfg = yaml.safe_load(f)
    local = os.path.join(FACTORY_DIR, "config.local.yaml")
    if os.path.exists(local):
        with open(local, encoding="utf-8") as f:
            cfg.setdefault("profiles", {}).update((yaml.safe_load(f) or {}).get("profiles", {}) or {})
    return cfg


def _profiles():
    try:
        return [p for p, v in _profile_cfg()["profiles"].items() if v.get("enabled", True) is not False]
    except Exception:
        return ["hfy"]


LANGUAGES = ["automatisch"] + list(langs.LANGS.values())
PARTS = ["auto", "1", "2", "3", "4", "5", "6", "8", "10"]


class StoryPrompt:
    """Prompt-Fenster: entweder Idee für die KI oder fertiger eigener Text (1. Zeile = Titel)."""
    CATEGORY = "Reddit Story Video"
    RETURN_TYPES = ("STORY", "STRING")
    RETURN_NAMES = ("story", "story_text")
    FUNCTION = "run"

    @classmethod
    def INPUT_TYPES(cls):
        return {"required": {
            "prompt": ("STRING", {"multiline": True, "default":
                                  "A night-shift security guard notices the mannequins in the mall move one step closer every night."}),
            "mode": (["KI schreibt Story aus Prompt", "Prompt ist fertige Story (1. Zeile = Titel)"],),
            "seconds_per_part": ("INT", {"default": 60, "min": 15, "max": 180, "step": 5}),
            "parts": (PARTS, {"default": "1"}),
        }, "optional": {"language": (LANGUAGES, {"tooltip": "Sprache, in der die KI schreibt und das Video spricht"})}}

    def run(self, prompt, mode, seconds_per_part, parts, language="automatisch"):
        lang = next((k for k, v in langs.LANGS.items() if v == language), None)
        n = int(parts) if parts.isdigit() else 1
        if mode.startswith("KI"):
            title, body = _call("write_story", prompt=prompt, seconds_total=seconds_per_part * n, parts=n,
                                language=lang or langs.detect(prompt))
        else:
            title, body = storygen.parse_own_text(prompt)
        story = {"title": title, "body": body, "parts": parts, "seconds_per_part": seconds_per_part, "language": lang}
        return (story, f"{title}\n\n{body}")


class VideoSettings:
    CATEGORY = "Reddit Story Video"
    RETURN_TYPES = ("RVF_SETTINGS",)
    RETURN_NAMES = ("settings",)
    FUNCTION = "run"

    @classmethod
    def INPUT_TYPES(cls):
        return {"required": {
            "profile": (_profiles(),),
            "look": (list(jobs.LOOKS),),
            "format": (list(jobs.FORMATS),),
            "quality": (list(jobs.QUALITY), {"default": "1080p"}),
            "voice": (["vom Profil"] + jobs.VOICES,),
            "speed": ("FLOAT", {"default": 0.0, "min": 0.0, "max": 2.0, "step": 0.05,
                                "tooltip": "0 = Tempo vom Profil"}),
            "captions": ("BOOLEAN", {"default": True}),
        }}

    def run(self, profile, look, format, quality, voice, speed, captions):
        return ({"profile": profile, "visual": jobs.LOOKS.get(look, "cartoon"), "fmt": format, "quality": quality,
                 "voice": None if voice == "vom Profil" else voice, "speed": speed or None, "captions": captions},)


class RenderStoryVideo:
    """Stimme, Animation (2D-Comic), Untertitel, Schnitt. Speichert in ComfyUI/output/story_videos."""
    CATEGORY = "Reddit Story Video"
    RETURN_TYPES = ("STRING",)
    RETURN_NAMES = ("video_paths",)
    FUNCTION = "run"
    OUTPUT_NODE = True

    @classmethod
    def INPUT_TYPES(cls):
        return {"required": {"story": ("STORY",), "settings": ("RVF_SETTINGS",),
                             "story_override": ("STRING", {"multiline": True, "default": "",
                                                           "tooltip": "Optional: Story hier von Hand korrigieren (1. Zeile = Titel)"})}}

    def run(self, story, settings, story_override=""):
        title, body = (storygen.parse_own_text(story_override) if story_override.strip()
                       else (story["title"], story["body"]))
        outs = _call("make_video", title=title, body=body, profile=settings["profile"], fmt=settings["fmt"],
                     quality=settings["quality"], parts=story["parts"], part_seconds=story["seconds_per_part"] + 5,
                     voice=settings["voice"], speed=settings["speed"], captions=settings["captions"],
                     visual=settings.get("visual", "cartoon"), language=story.get("language"))
        ui = []
        if folder_paths:
            dest = os.path.join(folder_paths.get_output_directory(), "story_videos")
            os.makedirs(dest, exist_ok=True)
            for o in outs:
                shutil.copy2(o, dest)
                ui.append({"filename": os.path.basename(o), "subfolder": "story_videos", "type": "output"})
        return {"ui": {"images": ui, "animated": (True,)}, "result": ("\n".join(outs),)}


NODE_CLASS_MAPPINGS = {"RVF_StoryPrompt": StoryPrompt, "RVF_VideoSettings": VideoSettings,
                       "RVF_RenderStoryVideo": RenderStoryVideo}
NODE_DISPLAY_NAME_MAPPINGS = {"RVF_StoryPrompt": "📝 Story Prompt", "RVF_VideoSettings": "⚙️ Video-Einstellungen",
                              "RVF_RenderStoryVideo": "🎬 Story-Video rendern"}
