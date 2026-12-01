"""Gemini TTS helper: speak(text, voice, style, path) -> writes 24 kHz mono WAV."""
import base64, json, pathlib, time, urllib.request, urllib.error, wave

MODEL = "gemini-3.8-flash-lite-tts"
ENV = pathlib.Path(__file__).resolve().parent.parent / ".env"

def _key():
    for l in ENV.read_text(encoding="utf-8").splitlines():
        if l.startswith("GEMINI_API_KEY="):
            return l.split("=", 1)[1].strip()
    raise SystemExit("GEMINI_API_KEY missing from .env")

def pcm(text, voice, style, model=MODEL, tries=4):
    prompt = ("## DIRECTOR'S NOTES (do not read aloud)\n" + style +
              "\n\n## TRANSCRIPT (read only this)\n" + text)
    body = {"contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {"responseModalities": ["AUDIO"],
                "speechConfig": {"voiceConfig": {"prebuiltVoiceConfig": {"voiceName": voice}}}}}
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    for i in range(tries):
        req = urllib.request.Request(url, json.dumps(body).encode(),
              {"Content-Type": "application/json", "x-goog-api-key": _key()})
        try:
            r = json.load(urllib.request.urlopen(req, timeout=120))
            return base64.b64decode(r["candidates"][0]["content"]["parts"][0]["inlineData"]["data"])
        except urllib.error.HTTPError as e:
            msg = e.read().decode()[:400]
            if e.code in (429, 500, 503) and i < tries - 1:
                time.sleep(20 * (i + 1)); continue
            raise SystemExit(f"Gemini TTS {e.code}: {msg}")
        except (KeyError, IndexError):
            raise SystemExit(f"No audio returned: {json.dumps(r)[:400]}")

def write_wav(path, data, rate=24000):
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(rate); w.writeframes(data)

def speak(text, voice, style, path):
    write_wav(path, pcm(text, voice, style))
