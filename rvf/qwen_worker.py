"""Spricht Texte mit Qwen3-TTS. Läuft als eigener Prozess in models/qwen-env, weil PyTorch dort getrennt vom Rest liegt.
Aufruf: python qwen_worker.py <Modell-Ordner>. Danach je Zeile ein Auftrag als JSON:
{"text", "language", "ref", "ref_text", "out"} -> {"ok": true} oder {"error": "..."}"""
import json
import os
import sys

FRAMES = 12.5      # so viele Tonstücke erzeugt das Modell pro Sekunde
TRIES = 3


def limit(text):
    """Höchste sinnvolle Länge in Sekunden, falls das Modell einmal kein Ende findet (sonst wären es über zehn Minuten)."""
    return len(text) / 9 + 3


def main():
    out = os.fdopen(os.dup(1), "w", encoding="utf-8")
    os.dup2(2, 1)      # Meldungen der Bibliotheken sollen nicht zwischen die Antworten geraten
    sys.stdin.reconfigure(encoding="utf-8")

    def answer(**kw):
        out.write(json.dumps(kw) + "\n")
        out.flush()

    try:
        import soundfile as sf
        import torch
        from qwen_tts import Qwen3TTSModel
        gpu = torch.cuda.is_available()
        model = Qwen3TTSModel.from_pretrained(sys.argv[1], device_map="cuda:0" if gpu else "cpu", dtype=torch.bfloat16)
    except Exception as e:
        return answer(error=f"{type(e).__name__}: {e}")
    answer(ok=True, gpu=gpu)
    prompts = {}
    for line in sys.stdin:
        job = json.loads(line)
        try:
            ref = job["ref"]
            if ref not in prompts:
                prompts[ref] = model.create_voice_clone_prompt(ref_audio=ref, ref_text=job["ref_text"])
            top = limit(job["text"])
            for seed in range(TRIES):
                torch.manual_seed(seed + 7)
                wavs, sr = model.generate_voice_clone(text=job["text"], language=job["language"],
                                                      voice_clone_prompt=prompts[ref], max_new_tokens=int(top * FRAMES))
                if len(wavs[0]) / sr < top - 0.5:
                    break
            else:
                raise RuntimeError("Die Stimme hat bei diesem Satz kein Ende gefunden.")
            sf.write(job["out"], wavs[0], sr)
            answer(ok=True)
        except Exception as e:
            answer(error=f"{type(e).__name__}: {e}")


if __name__ == "__main__":
    main()
