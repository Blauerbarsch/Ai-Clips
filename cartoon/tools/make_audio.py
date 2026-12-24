"""Erzeugt die Sprecher-Spur (Kokoro) fürs Cartoon-Beispiel. Geräusche und Musik macht make_sounds.py."""
import json, sys, os
import soundfile as sf
BASE = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, BASE)
from rvf.tts import narrate, SR
from rvf.subs import word_times

OUT = os.path.join(BASE, "cartoon", "public")
lines = [
    "My coworker kept stealing my lunch from the office fridge.",
    "So I labeled it: extremely spicy, do not eat.",
    "He laughed. And ate it anyway.",
    "It was ghost pepper curry.",
    "He cried through the entire meeting.",
    "HR told me I can't weaponize food.",
    "Now he brings his own lunch.",
    "Worth it.",
]
voice = {"engine": "kokoro", "voice": "af_heart", "speed": 1.35}
audio, tl = narrate(lines, voice, os.path.join(BASE, "models"), [0.25, 0.35, 0.35, 0.7, 0.45, 0.4, 0.3, 1.4])
sf.write(f"{OUT}/voice.wav", audio, SR)
words = [dict(s=round(a, 3), e=round(b, 3), w=w) for a, b, w, _ in word_times(tl)]
json.dump({"lines": [dict(s=round(a, 3), e=round(b, 3), t=t) for a, b, t in tl], "words": words,
           "dur": len(audio) / SR}, open(f"{OUT}/timeline.json", "w"), indent=1)
print("dur", len(audio) / SR)
