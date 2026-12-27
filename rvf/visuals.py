"""Erzeugt Szenenbilder und -clips.

Anbieter:
  comfy – dein lokaler ComfyUI-Server (empfohlen mit RTX-GPU): gratis, schnell, eigene Workflows/LoRAs
  fal   – Cloud (FAL_KEY): Bild (Flux) + echte KI-Bewegung (Kling image-to-video)
  local – Bild lokal mit SDXL-Turbo (kostenlos, langsamer, etwas schwächere Qualität)
Bewegungsmodus:
  ai_video  – jede Szene wird per Kling zu einem echten animierten Clip (~0,25–0,50 $ pro Szene)
  camera    – 3D-Standbild + animierte Kamerafahrt (kostenlos lokal, ca. 0,3 Cent/Bild in der Cloud)
"""
import base64
import hashlib
import http.client
import json
import os
import time
import urllib.parse
import urllib.request

FAL_IMAGE_MODEL = "fal-ai/flux/schnell"
FAL_VIDEO_MODEL = "fal-ai/kling-video/v2.1/standard/image-to-video"


def _fal(model, payload, timeout=900):
    key = os.environ["FAL_KEY"]
    hdr = {"Authorization": f"Key {key}", "Content-Type": "application/json"}
    req = urllib.request.Request(f"https://queue.fal.run/{model}", data=json.dumps(payload).encode(), headers=hdr)
    with urllib.request.urlopen(req, timeout=60) as r:
        job = json.load(r)
    t0 = time.time()
    while time.time() - t0 < timeout:
        with urllib.request.urlopen(urllib.request.Request(job["status_url"], headers=hdr), timeout=60) as r:
            st = json.load(r)
        if st.get("status") == "COMPLETED":
            break
        if st.get("status") in ("FAILED", "ERROR"):
            raise RuntimeError(f"fal-Job fehlgeschlagen: {st}")
        time.sleep(4)
    with urllib.request.urlopen(urllib.request.Request(job["response_url"], headers=hdr), timeout=60) as r:
        return json.load(r)


def _download(url, path):
    with urllib.request.urlopen(url, timeout=300) as r, open(path, "wb") as f:
        f.write(r.read())
    return path


_local_pipe = {}


def _local_image(prompt, path, seed):
    import torch
    from diffusers import AutoPipelineForText2Image
    if "p" not in _local_pipe:
        dev = "cuda" if torch.cuda.is_available() else "cpu"
        _local_pipe["p"] = AutoPipelineForText2Image.from_pretrained(
            "stabilityai/sdxl-turbo", variant="fp16",
            torch_dtype=torch.float16 if dev == "cuda" else torch.bfloat16).to(dev)
        torch.set_num_threads(os.cpu_count() or 4)
    img = _local_pipe["p"](prompt=prompt[:600], num_inference_steps=3, guidance_scale=0.0, width=576, height=1024,
                           generator=torch.Generator().manual_seed(seed)).images[0]
    img.save(path)
    return path


def scene_image(prompt, cache_dir, provider="fal", seed=0, model=None, cfg=None):
    os.makedirs(cache_dir, exist_ok=True)
    h = hashlib.sha1(f"{provider}|{prompt}|{seed}".encode()).hexdigest()[:16]
    path = os.path.join(cache_dir, f"img_{h}.png")
    if os.path.exists(path):
        return path
    if provider == "local":
        return _local_image(prompt, path, seed)
    if provider == "comfy":
        return comfy_image(prompt, path, seed, cfg or {})
    res = _fal(model or FAL_IMAGE_MODEL, {"prompt": prompt, "image_size": {"width": 768, "height": 1344},
                                          "num_images": 1, "seed": seed, "enable_safety_checker": True})
    return _download(res["images"][0]["url"], path)


def scene_clip(image_path, motion_prompt, cache_dir, model=None, duration="5", provider="fal", cfg=None):
    h = hashlib.sha1(f"{image_path}|{motion_prompt}".encode()).hexdigest()[:16]
    path = os.path.join(cache_dir, f"clip_{h}.mp4")
    if os.path.exists(path):
        return path
    if provider == "comfy":
        return comfy_clip(image_path, motion_prompt, path, cfg or {})
    with open(image_path, "rb") as f:
        data_uri = "data:image/png;base64," + base64.b64encode(f.read()).decode()
    res = _fal(model or FAL_VIDEO_MODEL, {"prompt": motion_prompt, "image_url": data_uri, "duration": duration,
                                          "aspect_ratio": "9:16"})
    return _download(res["video"]["url"], path)


# ------------------------------------------------------------------ ComfyUI
COMFY_URL = os.environ.get("COMFY_URL", "http://127.0.0.1:8188")


def _fill(obj, values):
    """Ersetzt Platzhalter wie "%PROMPT%" in einem API-Workflow (Zahlen bleiben Zahlen)."""
    if isinstance(obj, dict):
        return {k: _fill(v, values) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_fill(v, values) for v in obj]
    if isinstance(obj, str):
        if obj in values:
            return values[obj]
        for k, v in values.items():
            if isinstance(v, str):
                obj = obj.replace(k, v)
        return obj
    return obj


def _comfy_json(path, payload=None, timeout=60):
    data = json.dumps(payload).encode() if payload is not None else None
    req = urllib.request.Request(COMFY_URL + path, data=data, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.load(r)


def _comfy_upload(image_path, name=None):
    """name = eigener Dateiname in ComfyUI, sonst der des Bildes"""
    import uuid
    boundary = uuid.uuid4().hex
    with open(image_path, "rb") as f:
        img = f.read()
    name = name or os.path.basename(image_path)
    body = (f"--{boundary}\r\nContent-Disposition: form-data; name=\"image\"; filename=\"{name}\"\r\n"
            f"Content-Type: image/png\r\n\r\n").encode() + img + f"\r\n--{boundary}--\r\n".encode()
    req = urllib.request.Request(COMFY_URL + "/upload/image", data=body,
                                 headers={"Content-Type": f"multipart/form-data; boundary={boundary}"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.load(r)["name"]


def comfy_run(workflow_path, values, out_path, timeout=1800, tick=None):
    """tick() wird beim Warten ständig aufgerufen (Anzeige, Abbrechen)."""
    with open(workflow_path, encoding="utf-8") as f:
        wf = _fill(json.load(f), values)
    pid = _comfy_json("/prompt", {"prompt": wf})["prompt_id"]
    try:
        return _comfy_wait(pid, out_path, timeout, tick)
    except RuntimeError:        # schon fertig, nur ohne Ergebnis
        raise
    except BaseException:       # abgebrochen: Ein ComfyUI, das weiterläuft, soll nicht umsonst zu Ende rechnen
        for path, data in (("/queue", {"delete": [pid]}), ("/interrupt", {"prompt_id": pid})):
            try:
                _comfy_json(path, data, timeout=5)
            except (OSError, ValueError, http.client.HTTPException):
                pass
        raise


def _comfy_wait(pid, out_path, timeout, tick):
    t0 = time.time()
    while time.time() - t0 < timeout:
        hist = _comfy_json(f"/history/{pid}")
        if pid in hist:
            outputs = hist[pid].get("outputs", {})
            for node in outputs.values():
                for key in ("videos", "gifs", "images", "latents"):
                    for item in node.get(key, []):
                        q = urllib.parse.urlencode({"filename": item["filename"], "subfolder": item.get("subfolder", ""),
                                                    "type": item.get("type", "output")})
                        return _download(f"{COMFY_URL}/view?{q}", out_path)
            raise RuntimeError(f"ComfyUI lieferte keine Ausgabe: {hist[pid].get('status')}")
        if tick:
            tick()
        time.sleep(0.4)
    raise TimeoutError("ComfyUI hat nicht rechtzeitig geantwortet")


def comfy_image(prompt, path, seed, cfg):
    return comfy_run(cfg.get("comfy_image_workflow", "workflows/flux_schnell_image.json"),
                     {"%PROMPT%": prompt, "%SEED%": int(seed), "%WIDTH%": 832, "%HEIGHT%": 1472,
                      "%CKPT%": cfg.get("comfy_checkpoint", "flux1-schnell-fp8.safetensors")}, path)


def comfy_clip(image_path, motion_prompt, path, cfg):
    name = _comfy_upload(image_path)
    return comfy_run(cfg["comfy_video_workflow"], {
        "%IMAGE%": name, "%PROMPT%": motion_prompt, "%SEED%": 42,
        "%WIDTH%": int(cfg.get("video_width", 544)), "%HEIGHT%": int(cfg.get("video_height", 960)),
        "%LENGTH%": int(cfg.get("video_frames", 97)), "%STEPS%": int(cfg.get("video_steps", 20))}, path)
