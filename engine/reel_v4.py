"""50-second Hinglish 18+ explainer reel: gaali hook that states the question, ANC science,
exactly two roast jokes, product plug and a whispered "link bio mein hai" at the end.
Vivid flat-illustration style with normal-looking people, shot-by-shot b-roll cuts,
zoom-ins and shakes.

  python engine/reel_v4.py [--stills]   # -> reels-v2/004-anc-v4/reel.mp4
"""
import asyncio, math, random, struct, subprocess, sys, wave
from multiprocessing import Pool
from pathlib import Path
from PIL import Image, ImageDraw
sys.path.insert(0, str(Path(__file__).parent))
from hindi_reel import ffmpeg, read_wav, glow_text, glow_lines, wavepts, ease, lerp, F

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "reels-v2" / "004-anc-v4"
W, H, FPS = 1080, 1920, 30
TARGET = 50.0
VOICE, PITCH = "hi-IN-SwaraNeural", "+3Hz"   # natural adult register, a touch brighter
TITLE = "Earphone SHOR kaise khatam karta hai?"
HANDLE = "@SMARTKHARID"
INK = (22, 18, 28)

# (roman caption, devanagari for the voice, shots [(shot, start fraction)])
LINES = [
    ("Abe, ye gaand-faad shor ko earphone kaise maa chod deta hai? Chal, samjhaati hoon.",
     "अबे, ये गांड फाड़ शोर को ईयरफोन कैसे माँ चोद देता है? चल, समझाती हूँ।", [("metro", 0), ("ear", .62)]),
    ("Har awaaz ek lehar hai. Upar neeche, upar neeche.",
     "हर आवाज़ एक लहर है। ऊपर नीचे, ऊपर नीचे।", [("wave", 0)]),
    ("Earbud ke bahar ek mic hai, jo saara bakchod shor sunta hai.",
     "ईयरबड के बाहर एक माइक है, जो सारा बकचोद शोर सुनता है।", [("budwide", 0), ("mic", .4)]),
    ("Chip turant uski ulti lehar banati hai. Shor upar, toh ye neeche.",
     "चिप तुरंत उसकी उल्टी लहर बनाती है। शोर ऊपर, तो ये नीचे।", [("chip", 0), ("anti", .45)]),
    ("Dono takraake ek doosre ki band baja deti hain. Shor khatam.",
     "दोनों टकराके एक दूसरे की बैंड बजा देती हैं। शोर खत्म।", [("cancel", 0), ("calm", .72)]),
    ("Jaise tere hii ka reply. Isiliye woh chali gayi.",
     "जैसे तेरे हाय का रिप्लाई। इसीलिए वो चली गई।", [("chat", 0), ("leaves", .5)]),
    ("Isko kehte hain ANC. Chalees decibel se upar le, kanjoos.",
     "इसको कहते हैं ए एन सी। चालीस डेसिबल से ऊपर ले, कंजूस।", [("meter", 0)]),
    ("Sasta bina ANC liya, toh pagal bhi hoga aur akela bhi marega, chutiye.",
     "सस्ता बिना ए एन सी लिया, तो पागल भी होगा और अकेला भी मरेगा, चूतिये।", [("alone", 0)]),
    ("Do hazaar mein sabse tagda ANC kismein hai, list ready hai.",
     "दो हज़ार में सबसे तगड़ा ए एन सी किसमें है, लिस्ट रेडी है।", [("product", 0)]),
    ("Link... bio mein hai.", "लिंक... बायो में है।", [("whisper", 0)]),
]
CUSS = {"gaand-faad", "maa", "chod", "bakchod", "kanjoos", "chutiye", "band", "baja"}

# ------------------------------------------------------------------ audio
async def _synth(text, rate, path, pitch=PITCH):
    import edge_tts
    c = edge_tts.Communicate(text, VOICE, rate=rate, pitch=pitch, boundary="WordBoundary")
    ws = []
    with open(path, "wb") as f:
        async for ch in c.stream():
            if ch["type"] == "audio": f.write(ch["data"])
            elif ch["type"] == "WordBoundary": ws.append((ch["offset"] / 1e7, (ch["offset"] + ch["duration"]) / 1e7))
    return ws

WHISPER = ("aresample=24000,afftfilt=real='hypot(re\\,im)*cos((random(0)*2-1)*PI)':imag='hypot(re\\,im)*sin((random(1)*2-1)*PI)'"
           ":win_size=256:overlap=0.75,highpass=f=250,lowpass=f=7000,volume=2.4,aecho=0.8:0.5:60:0.25")

def beat(n, sr=24000):
    """Light 100-bpm lo-fi beat: soft kick, hats, bass note; quiet under the voice."""
    out = [0.0] * n; spb = 60 / 100; rnd = random.Random(5); bass = [55.0, 55.0, 65.4, 49.0]; i = 0
    while True:
        t0 = int(i * spb / 2 * sr)
        if t0 >= n: break
        if i % 2 == 0:
            for k in range(int(sr * .18)):
                if t0 + k >= n: break
                f = 110 * math.exp(-k / (sr * .03)) + 45
                out[t0 + k] += 2600 * math.exp(-k / (sr * .07)) * math.sin(2 * math.pi * f * k / sr)
            b = bass[(i // 8) % 4]
            for k in range(int(sr * .5)):
                if t0 + k >= n: break
                out[t0 + k] += 700 * math.exp(-k / (sr * .35)) * math.sin(2 * math.pi * b * k / sr)
        for k in range(int(sr * .04)):
            if t0 + k >= n: break
            out[t0 + k] += 500 * math.exp(-k / (sr * .008)) * rnd.uniform(-1, 1)
        i += 1
    return out

def sfx(kind, sr=24000):
    rnd = random.Random(kind)
    if kind == "whoosh": n = int(sr * .28); return [int(2200 * math.sin(math.pi * i / n) * rnd.uniform(-1, 1)) for i in range(n)]
    if kind == "pop": n = int(sr * .1); return [int(6000 * math.exp(-i / (sr * .02)) * math.sin(i / sr * 2 * math.pi * 660)) for i in range(n)]
    return []

def build_audio(tmp):
    sr = 24000
    for rate in (6, 10, 14, 18):
        segs = []
        for i, (roman, dev, shots) in enumerate(LINES):
            mp3, wav = tmp / f"l{i}.mp3", tmp / f"l{i}.wav"
            last = i == len(LINES) - 1
            ws = asyncio.run(_synth(dev, "-12%" if last else f"+{rate}%", mp3, "-2Hz" if last else PITCH))
            af = WHISPER if last else "aresample=24000,areverse,silenceremove=start_periods=1:start_threshold=-45dB,areverse"
            subprocess.run([ffmpeg(), "-y", "-loglevel", "error", "-i", str(mp3), "-af", af, "-ac", "1", "-ar", str(sr), str(wav)], check=True)
            segs.append((read_wav(wav), ws))
        total = .2 + sum(len(p) / sr + .12 for p, _ in segs) + .8
        print(f"voice rate +{rate}% -> {total:.1f}s")
        if total <= TARGET + 1.5: break
    voice, scenes, words, t = [0] * int(sr * .2), [], [], .2
    for (pcm, ws), (roman, dev, shots) in zip(segs, LINES):
        dur = len(pcm) / sr; toks = roman.split()
        for j, tok in enumerate(toks):
            k = min(len(ws) - 1, int(j * len(ws) / len(toks)))
            k2 = min(len(ws) - 1, int((j + 1) * len(ws) / len(toks)) - 1) if j + 1 < len(toks) else len(ws) - 1
            words.append((t + ws[k][0], t + ws[max(k, k2)][1], tok))
        for si, (shot, fr) in enumerate(shots):
            end = t + dur * shots[si + 1][1] if si + 1 < len(shots) else t + dur + .12
            scenes.append((shot, t + dur * fr, end))
        voice += pcm + [0] * int(sr * .12); t += dur + .12
    voice += [0] * int(sr * .8)
    bg = beat(len(voice)); wt = scenes[-1][1]
    mix = [v + (0 if k / sr >= wt else bg[k]) for k, v in enumerate(voice)]
    for s, t0, _ in scenes:
        hits = [("whoosh", t0 - .08)] + ([("pop", t0 + .35)] if s in ("ear", "mic", "anti", "calm", "meter", "product") else [])
        for kind, at in hits:
            o = max(0, int(at * sr))
            for k, v in enumerate(sfx(kind)):
                if o + k < len(mix): mix[o + k] += v
    mix = [max(-32767, min(32767, int(v))) for v in mix]
    out = tmp / "mix.wav"
    with wave.open(str(out), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes(struct.pack(f"<{len(mix)}h", *mix))
    return out, scenes, words, len(mix) / sr

# ------------------------------------------------------------------ vivid flat world
SKIN, SKIN_D, HAIR = (198, 136, 94), (166, 106, 70), (24, 20, 22)
SHIRT, SHIRT_D = (36, 110, 240), (24, 78, 190)
RED, CYAN, YEL, WHITE = (255, 50, 70), (0, 220, 255), (255, 200, 0), (255, 255, 255)
_GC = {}
def grad(c1, c2):
    if (c1, c2) not in _GC:
        g = Image.new("RGB", (1, H))
        for y in range(H): g.putpixel((0, y), lerp(c1, c2, y / H))
        _GC[(c1, c2)] = g.resize((W, H)).convert("RGBA")
    return _GC[(c1, c2)].copy()

def metro_bg(t, night=False):
    img = grad((14, 32, 64), (10, 18, 40)) if night else grad((236, 244, 248), (206, 220, 230)); d = ImageDraw.Draw(img, "RGBA")
    for wx in (40, 560):
        d.rounded_rectangle((wx, 300, wx + 480, 900), 40, fill=(20, 40, 80) if not night else (8, 14, 30))
        rnd = random.Random(wx)
        for i in range(16):
            x = wx + ((rnd.randrange(480) - t * 900 * rnd.uniform(.6, 1.4)) % 480); y = 330 + rnd.randrange(540)
            col = (255, 210, 120, 200) if night or i % 3 else (120, 190, 255, 160)
            d.line((x, y, min(wx + 470, x + 120), y), fill=col, width=rnd.randrange(3, 10))
        if night:
            for i in range(24):
                x = wx + 20 + (i * 53) % 440; y = 320 + ((t * 300 + i * 70) % 560); d.line((x, y, x - 6, y + 24), fill=(160, 200, 255, 160), width=3)
        d.rounded_rectangle((wx, 300, wx + 480, 900), 40, outline=(70, 80, 96), width=14)
    d.rectangle((0, 1180, W, H), fill=(120, 128, 140) if not night else (40, 44, 56))
    for x in (300, 780): d.rounded_rectangle((x - 16, 0, x + 16, 1200), 16, fill=YEL if not night else (150, 120, 20))
    d.rounded_rectangle((-40, 1100, W + 40, 1260), 40, fill=(242, 120, 30) if not night else (120, 60, 20))
    return img

def man(img, cx, cy, s, mood="neutral", t=0.0, bud=False, tear=False):
    d = ImageDraw.Draw(img, "RGBA")
    d.rounded_rectangle((cx - 240 * s, cy + 200 * s, cx + 240 * s, cy + 760 * s), 130 * s, fill=SHIRT)
    d.rounded_rectangle((cx + 20 * s, cy + 200 * s, cx + 240 * s, cy + 760 * s), 130 * s, fill=SHIRT_D)
    d.rectangle((cx - 58 * s, cy + 110 * s, cx + 58 * s, cy + 230 * s), fill=SKIN_D)
    d.polygon([(cx - 70 * s, cy + 205 * s), (cx, cy + 290 * s), (cx + 70 * s, cy + 205 * s)], fill=SKIN_D)
    for sx in (-1, 1):
        d.ellipse((cx + sx * 140 * s - 30 * s, cy - 25 * s, cx + sx * 140 * s + 30 * s, cy + 70 * s), fill=SKIN if sx < 0 else SKIN_D)
    d.ellipse((cx - 135 * s, cy - 170 * s, cx + 135 * s, cy + 175 * s), fill=SKIN)
    d.chord((cx - 135 * s, cy - 170 * s, cx + 135 * s, cy + 175 * s), 300, 80, fill=SKIN_D)
    d.chord((cx - 110 * s, cy + 40 * s, cx + 110 * s, cy + 178 * s), 0, 180, fill=(90, 60, 40, 55))
    d.chord((cx - 145 * s, cy - 200 * s, cx + 145 * s, cy + 40 * s), 180, 360, fill=HAIR)
    d.polygon([(cx - 120 * s, cy - 120 * s), (cx + 30 * s, cy - 215 * s), (cx + 140 * s, cy - 110 * s), (cx + 60 * s, cy - 120 * s)], fill=HAIR)
    for sx in (-1, 1): d.rectangle((cx + sx * 132 * s - 10 * s, cy - 80 * s, cx + sx * 132 * s + 10 * s, cy + 10 * s), fill=HAIR)
    tilt = {"angry": 12, "sad": -12}.get(mood, 0) * s
    for sx in (-1, 1):
        ex, ey = cx + sx * 55 * s, cy + 10 * s
        inner, outer = ey - 44 * s + tilt, ey - 44 * s - tilt   # angry: inner end low; sad: inner end high
        d.line((ex - sx * 34 * s, inner, ex + sx * 34 * s, outer), fill=HAIR, width=int(12 * s))
        if mood == "happy": d.arc((ex - 24 * s, ey - 10 * s, ex + 24 * s, ey + 18 * s), 200, 340, fill=INK, width=int(7 * s)); continue
        d.ellipse((ex - 24 * s, ey - 13 * s, ex + 24 * s, ey + 13 * s), fill=WHITE)
        d.ellipse((ex - 9 * s, ey - 12 * s, ex + 15 * s, ey + 12 * s), fill=(60, 34, 20))
        d.ellipse((ex - 2 * s, ey - 5 * s, ex + 8 * s, ey + 5 * s), fill=INK)
        d.ellipse((ex + 4 * s, ey - 8 * s, ex + 9 * s, ey - 3 * s), fill=WHITE)
    d.line((cx + 6 * s, cy + 20 * s, cx + 16 * s, cy + 72 * s, cx - 4 * s, cy + 78 * s), fill=SKIN_D, width=int(7 * s), joint="curve")
    my = cy + 112 * s
    if mood == "angry": oh = (14 + 16 * abs(math.sin(t * 12))) * s; d.ellipse((cx - 30 * s, my - oh / 2, cx + 30 * s, my + oh / 2), fill=(90, 30, 30))
    elif mood == "happy":
        d.chord((cx - 34 * s, my - 14 * s, cx + 34 * s, my + 26 * s), 0, 180, fill=(120, 40, 40)); d.chord((cx - 28 * s, my - 12 * s, cx + 28 * s, my + 6 * s), 0, 180, fill=WHITE)
    elif mood == "sad": d.arc((cx - 30 * s, my, cx + 30 * s, my + 30 * s), 200, 340, fill=(90, 40, 30), width=int(7 * s))
    else: d.line((cx - 24 * s, my + 4 * s, cx + 24 * s, my), fill=(110, 50, 40), width=int(7 * s))
    if tear:
        ty = cy + 25 * s + (t * 160 * s) % (90 * s); d.ellipse((cx - 62 * s, ty, cx - 48 * s, ty + 22 * s), fill=(120, 200, 255))
    if bud:
        bx, by = cx + 140 * s, cy + 20 * s
        d.ellipse((bx - 22 * s, by - 22 * s, bx + 22 * s, by + 22 * s), fill=WHITE); d.rounded_rectangle((bx - 8 * s, by + 10 * s, bx + 8 * s, by + 70 * s), 8 * s, fill=WHITE)

def woman_back(img, cx, cy, s, t):
    d = ImageDraw.Draw(img, "RGBA"); step = math.sin(t * 7)
    for sx, ph in ((-1, step), (1, -step)):
        d.line((cx + sx * 40 * s, cy + 520 * s, cx + sx * 40 * s + ph * 40 * s, cy + 760 * s), fill=(30, 60, 140), width=int(56 * s))
        d.ellipse((cx + sx * 40 * s + ph * 40 * s - 34 * s, cy + 740 * s, cx + sx * 40 * s + ph * 40 * s + 40 * s, cy + 780 * s), fill=INK)
    d.rounded_rectangle((cx - 130 * s, cy + 160 * s, cx + 130 * s, cy + 540 * s), 70 * s, fill=(230, 40, 80))
    d.ellipse((cx - 100 * s, cy - 120 * s, cx + 100 * s, cy + 110 * s), fill=(60, 34, 24))
    d.rounded_rectangle((cx - 95 * s, cy - 20 * s, cx + 95 * s, cy + 380 * s), 80 * s, fill=(60, 34, 24))
    d.line((cx + 100 * s, cy + 180 * s, cx + 150 * s, cy + 430 * s), fill=(250, 210, 80), width=int(14 * s))
    d.rounded_rectangle((cx + 120 * s, cy + 400 * s, cx + 250 * s, cy + 520 * s), 20 * s, fill=(250, 210, 80))

def earbud(img, cx, cy, s, glow_mic=0.0):
    d = ImageDraw.Draw(img, "RGBA")
    d.rounded_rectangle((cx - 48 * s, cy + 60 * s, cx + 48 * s, cy + 400 * s), 48 * s, fill=(238, 240, 244))
    d.rounded_rectangle((cx + 4 * s, cy + 60 * s, cx + 48 * s, cy + 400 * s), 44 * s, fill=(210, 214, 222))
    d.ellipse((cx - 150 * s, cy - 150 * s, cx + 150 * s, cy + 150 * s), fill=(246, 247, 250))
    d.chord((cx - 150 * s, cy - 150 * s, cx + 150 * s, cy + 150 * s), 300, 120, fill=(220, 224, 232))
    d.ellipse((cx - 110 * s, cy - 115 * s, cx - 40 * s, cy - 70 * s), fill=(255, 255, 255))
    mx, my = cx + 52 * s, cy - 10 * s
    if glow_mic: d.ellipse((mx - 60 * s, my - 60 * s, mx + 60 * s, my + 60 * s), fill=(255, 60, 90, int(90 * glow_mic)))
    d.ellipse((mx - 34 * s, my - 34 * s, mx + 34 * s, my + 34 * s), fill=(40, 42, 50))
    for i in range(-2, 3):
        for j in range(-2, 3):
            if i * i + j * j <= 5: d.ellipse((mx + i * 11 * s - 3 * s, my + j * 11 * s - 3 * s, mx + i * 11 * s + 3 * s, my + j * 11 * s + 3 * s), fill=(110, 112, 124))
    return mx, my

def ear_close(img, k):
    img.alpha_composite(grad((250, 200, 160), (236, 170, 130)))
    d = ImageDraw.Draw(img, "RGBA")
    d.ellipse((-300, -200, 1500, 2200), fill=SKIN); d.chord((-300, -200, 1500, 2200), 300, 60, fill=SKIN_D)
    d.polygon([(0, 0), (1080, 0), (1080, 380), (600, 300), (0, 460)], fill=HAIR)
    ex, ey = 540, 860
    d.ellipse((ex - 230, ey - 330, ex + 230, ey + 330), fill=SKIN_D)
    d.ellipse((ex - 190, ey - 290, ex + 190, ey + 290), fill=(214, 150, 108))
    d.ellipse((ex - 120, ey - 170, ex + 120, ey + 190), fill=(180, 112, 76))
    d.ellipse((ex - 60, ey - 40, ex + 60, ey + 80), fill=(110, 60, 40))
    fly = ease(k); earbud(img, ex + 40 + (1 - fly) * 600, ey + 10 - (1 - fly) * 500, .9)

def screen(img, title=None):
    d = ImageDraw.Draw(img, "RGBA")
    d.rounded_rectangle((50, 380, 1030, 1220), 50, fill=(12, 18, 36))
    for x in range(100, 1000, 60): d.line((x, 420, x, 1180), fill=(40, 60, 100, 120), width=2)
    for y in range(420, 1180, 60): d.line((90, y, 990, y), fill=(40, 60, 100, 120), width=2)
    d.rounded_rectangle((50, 380, 1030, 1220), 50, outline=(70, 90, 140), width=8)
    if title: d.text((100, 440), title, font=F(46, "seguibl.ttf"), fill=(140, 170, 230))

def phone(img, cx, cy, s, t, lines):
    d = ImageDraw.Draw(img, "RGBA")
    d.rounded_rectangle((cx - 260 * s, cy - 500 * s, cx + 260 * s, cy + 500 * s), 70 * s, fill=INK)
    d.rounded_rectangle((cx - 236 * s, cy - 476 * s, cx + 236 * s, cy + 476 * s), 54 * s, fill=(240, 242, 246))
    d.rectangle((cx - 236 * s, cy - 476 * s, cx + 236 * s, cy - 360 * s), fill=(18, 140, 126))
    d.ellipse((cx - 210 * s, cy - 450 * s, cx - 140 * s, cy - 380 * s), fill=(250, 180, 200))
    d.text((cx - 120 * s, cy - 415 * s), "Riya", font=F(44 * s, "seguibl.ttf"), fill=WHITE, anchor="lm")
    y = cy - 320 * s
    for txt, show_at in lines:
        if t < show_at: continue
        w = d.textlength(txt, font=F(42 * s, "segoeuib.ttf")) + 60 * s
        d.rounded_rectangle((cx + 210 * s - w, y, cx + 210 * s, y + 90 * s), 30 * s, fill=(220, 248, 198))
        d.text((cx + 210 * s - w + 30 * s, y + 45 * s), txt, font=F(42 * s, "segoeuib.ttf"), fill=INK, anchor="lm")
        y += 120 * s
    if lines and t > lines[-1][1] + .4: d.text((cx + 210 * s, y), "Seen  11:58 PM", font=F(32 * s, "segoeuib.ttf"), fill=(120, 124, 136), anchor="ra")

# ------------------------------------------------------------------ shots
def draw_shot(img, shot, lt, gt, dur):
    k = ease(lt / .5)
    if shot == "metro":
        img.alpha_composite(metro_bg(gt)); man(img, 640, 700, 1.0, "angry", gt)
        d = ImageDraw.Draw(img, "RGBA")
        d.rounded_rectangle((60, 760, 250, 1100), 30, fill=INK); d.rounded_rectangle((72, 772, 238, 1088), 22, fill=(255, 40, 110))
        d.ellipse((40, 1040, 270, 1220), fill=(150, 96, 64))
        glow_lines(img, [([(160 + r * math.cos(math.radians(a)), 920 + r * math.sin(math.radians(a))) for a in range(-50, 51, 5)], RED)
                         for r in [110 + ((gt * 240 + i * 120) % 360) for i in range(3)]], 10)
        if lt > .3: glow_text(img, "90 dB", 230, 600, 96, WHITE, glow=RED)
    elif shot == "ear":
        ear_close(img, lt / .7)
        if lt > .8: glow_text(img, "SHANTI?", 540, 470, 120, WHITE, glow=CYAN)
    elif shot == "wave":
        img.alpha_composite(grad((255, 214, 64), (255, 150, 40)))
        glow_lines(img, [(wavepts(40, 40 + 1000 * ease(lt / 1.0), 820, 190, 2.5, -gt * 7), WHITE)], 22)
        up = math.sin(gt * 3) > 0
        glow_text(img, "UPAR" if up else "NEECHE", 540, 470 if up else 1150, 110, (60, 20, 0), glow=WHITE)
    elif shot == "budwide":
        img.alpha_composite(grad((40, 200, 180), (20, 120, 160)))
        earbud(img, 540, 760, 1.4 * (1 + .06 * k)); glow_text(img, "EARBUD", 540, 430, 100, WHITE, glow=(0, 80, 80))
    elif shot == "mic":
        img.alpha_composite(grad((30, 30, 46), (16, 16, 26)))
        earbud(img, 300, 700, 3.2, glow_mic=.5 + .5 * math.sin(gt * 8))
        glow_lines(img, [(wavepts(1080 - ((gt * 260 + i * 200) % 600), 1080 - ((gt * 260 + i * 200) % 600) + 220, 560 + i * 90, 26, 2, gt * 9), RED) for i in range(3)], 10)
        glow_text(img, "MIC", 800, 1060, 130, WHITE, glow=RED)
    elif shot == "chip":
        img.alpha_composite(grad((20, 60, 40), (10, 30, 20))); d = ImageDraw.Draw(img, "RGBA")
        d.rounded_rectangle((300, 520, 780, 1000), 30, fill=(30, 34, 40)); d.rounded_rectangle((300, 520, 780, 1000), 30, outline=(200, 170, 60), width=10)
        for i in range(8):
            for x0, y0, x1, y1 in ((330 + i * 58, 470, 330 + i * 58, 520), (330 + i * 58, 1000, 330 + i * 58, 1050), (250, 550 + i * 58, 300, 550 + i * 58), (780, 550 + i * 58, 830, 550 + i * 58)):
                d.line((x0, y0, x1, y1), fill=(230, 200, 90), width=12)
        for i in range(6):
            p = (gt * 1.5 + i / 6) % 1; px, py = 540 + math.cos(i) * 420 * p, 760 + math.sin(i) * 420 * p
            d.ellipse((px - 10, py - 10, px + 10, py + 10), fill=(60, 255, 120, int(255 * (1 - p))))
        glow_text(img, "CHIP", 540, 760, 130, (220, 255, 220), glow=(60, 255, 120))
    elif shot == "anti":
        img.alpha_composite(grad((24, 28, 60), (10, 12, 30))); screen(img, "SHOR vs ULTI LEHAR")
        a, b = ease(lt / .5), ease((lt - .6) / .6)
        glow_lines(img, [(wavepts(90, 90 + 900 * a, 640, 120, 2.5, -gt * 6), RED)] + ([(wavepts(90, 90 + 900 * b, 960, 120, 2.5, -gt * 6 + math.pi), CYAN)] if b > 0 else []), 16)
    elif shot == "cancel":
        img.alpha_composite(grad((24, 28, 60), (10, 12, 30))); screen(img, "SHOR + ULTI LEHAR =")
        m = ease(lt / 1.0); amp = 120 * (1 - ease((lt - .9) / .5))
        glow_lines(img, [(wavepts(90, 990, 640 + 160 * m, amp, 2.5, -gt * 6), RED), (wavepts(90, 990, 960 - 160 * m, amp, 2.5, -gt * 6 + math.pi), CYAN)] if amp > 2 else [([(90, 800), (990, 800)], WHITE)], 16)
        if lt > 1.3: glow_text(img, "0", 540, 620, 220 * (1 + .25 * math.exp(-(lt - 1.3) * 6)), WHITE, glow=CYAN)
    elif shot == "calm":
        img.alpha_composite(metro_bg(gt * .3)); man(img, 540, 700, 1.0, "happy", gt, bud=True)
        glow_text(img, "SHANTI", 540, 390, 130, WHITE, glow=CYAN)
    elif shot == "chat":
        img.alpha_composite(grad((255, 90, 130), (200, 40, 90))); phone(img, 540, 820, 1.0, lt, [("hii", .1), ("hello?", .6), ("??", 1.0)])
    elif shot == "leaves":
        img.alpha_composite(metro_bg(gt)); man(img, 330, 760, .8, "sad", gt, tear=True)
        woman_back(img, 780 + lt * 80, 600, .9, gt); glow_text(img, "BYE", 820, 420, 120, WHITE, glow=RED)
    elif shot == "meter":
        img.alpha_composite(grad((24, 28, 60), (10, 12, 30))); d = ImageDraw.Draw(img, "RGBA")
        for i, (lab, h, col) in enumerate([("20 dB", .35, (255, 90, 90)), ("30 dB", .55, (255, 180, 40)), ("46 dB", .95, (40, 230, 140))]):
            x = 260 + i * 280; top, bot = 480, 1180
            d.rounded_rectangle((x - 80, top, x + 80, bot), 30, fill=(40, 46, 80))
            fh = (bot - top - 20) * h * ease((lt - i * .3) / .7)
            if fh > 4: d.rounded_rectangle((x - 64, bot - 10 - fh, x + 64, bot - 10), 22, fill=col)
            d.text((x, 420), lab, font=F(64), fill=WHITE, anchor="mm")
        y40 = 1180 - 700 * (40 / 48); d.line((150, y40, 930, y40), fill=YEL, width=8)
        glow_text(img, "40+ LE", 540, y40 - 60, 70, YEL, glow=(255, 160, 0))
    elif shot == "alone":
        img.alpha_composite(metro_bg(gt, night=True)); man(img, 540, 720, 1.0, "sad", gt, tear=True)
        glow_lines(img, [([(540 + r * math.cos(math.radians(a)), 720 + r * math.sin(math.radians(a))) for a in rng], RED)
                         for r in [260 + ((gt * 200 + i * 130) % 400) for i in range(3)] for rng in (range(150, 211, 5), range(-30, 31, 5))], 8)
        if lt > .5: glow_text(img, "AKELA", 540, 380, 120, WHITE, glow=(80, 120, 255))
    elif shot == "product":
        img.alpha_composite(grad((255, 230, 60), (255, 170, 30))); earbud(img, 320, 760, 1.0)
        d = ImageDraw.Draw(img, "RGBA"); y = 560 + 60 * (1 - k)
        d.rounded_rectangle((520, y, 1030, y + 380), 40, fill=WHITE)
        d.text((775, y + 90), "46 dB ANC", font=F(70), fill=(230, 0, 50), anchor="mm")
        d.text((775, y + 200), "₹1,999", font=F(100, "seguibl.ttf"), fill=INK, anchor="mm")
        d.text((775, y + 300), "realme Buds T310", font=F(40, "segoeuib.ttf"), fill=(90, 90, 100), anchor="mm")
    elif shot == "whisper":
        img.alpha_composite(grad((60, 10, 40), (20, 4, 16))); phone(img, 540, 820, .9, 0, [])
        d = ImageDraw.Draw(img, "RGBA")
        d.rounded_rectangle((330, 760, 750, 880), 60, fill=(255, 40, 110)); d.text((540, 820), "LINK IN BIO", font=F(52), fill=WHITE, anchor="mm")
        if lt > .8: p = ease((lt - .8) / .4); d.ellipse((560 - 30 * p, 840 - 30 * p, 560 + 30 * p, 840 + 30 * p), outline=WHITE, width=6)
        glow_text(img, "link bio mein hai...", 540, 1230, 64, (255, 200, 225), glow=(255, 60, 140))

def title_box(img):
    d = ImageDraw.Draw(img); f = F(42, "arialbd.ttf"); w = d.textlength(TITLE, font=f); x0 = (W - w) / 2 - 26
    d.rectangle((x0, 170, x0 + w + 52, 246), fill=(225, 25, 55), outline=WHITE, width=4)
    d.text((W / 2, 208), TITLE, font=f, fill=WHITE, anchor="mm")
    d.text((W - 70, 290), HANDLE, font=F(26, "segoeuib.ttf"), fill=WHITE, anchor="rm", stroke_width=3, stroke_fill=INK)

def captions(img, words, gt):
    cur = [i for i, w in enumerate(words) if w[0] <= gt < w[1] + .1]
    if not cur: return
    i = cur[-1]; g0 = i - i % 3; grp = words[g0:g0 + 3]
    d = ImageDraw.Draw(img); size = 88
    parts = [w[2].upper().strip(",.?") for w in grp]
    def width(sz): return sum(d.textlength(p, font=F(sz)) for p in parts) + 28 * (len(parts) - 1)
    while width(size) > W - 90: size -= 4
    x = (W - width(size)) / 2
    for p, w in zip(parts, grp):
        d.text((x, 1400), p, font=F(size), fill=YEL if w[2].lower().strip(",.?") in CUSS else WHITE, anchor="lm", stroke_width=12, stroke_fill=INK)
        x += d.textlength(p, font=F(size)) + 28

G = {}
def init(scenes, words): G["scenes"], G["words"] = scenes, words

def frame(fi):
    gt = fi / FPS
    sc = next((s for s in G["scenes"] if s[1] <= gt < s[2]), G["scenes"][-1] if gt >= G["scenes"][-1][1] else G["scenes"][0])
    shot, t0, t1 = sc; lt = max(0.0, gt - t0); dur = t1 - t0
    img = Image.new("RGBA", (W, H), (0, 0, 0, 255))
    draw_shot(img, shot, lt, gt, dur)
    cur = [w for w in G["words"] if w[0] <= gt < w[1]]
    cuss_now = bool(cur) and cur[-1][2].lower().strip(",.?") in CUSS
    z = 1.0 + .10 * ease(lt / max(.5, dur)) + .10 * (1 - ease(lt / .3))   # push-in + punch on each cut
    sx = sy = 0
    if cuss_now: z += .04; sx, sy = random.Random(fi).randint(-14, 14), random.Random(fi + 7).randint(-14, 14)
    cw, ch = W / z, H / z; x0, y0 = (W - cw) / 2 + sx, (H - ch) / 2 + sy
    img = img.crop((int(x0), int(y0), int(x0 + cw), int(y0 + ch))).resize((W, H), Image.BILINEAR)
    if lt < .12: img.alpha_composite(Image.new("RGBA", (W, H), (255, 255, 255, int(140 * (1 - lt / .12)))))
    title_box(img)
    if shot != "whisper": captions(img, G["words"], gt)
    return img.convert("RGB").tobytes()

def main():
    tmp = OUT / "tmp"; tmp.mkdir(parents=True, exist_ok=True)
    audio, scenes, words, total = build_audio(tmp)
    (OUT / "script.txt").write_text("\n".join(l[0] for l in LINES), encoding="utf-8")
    if "--stills" in sys.argv:
        init(scenes, words)
        for shot, t0, t1 in scenes:
            Image.frombytes("RGB", (W, H), frame(int((t0 + (t1 - t0) * .7) * FPS))).save(tmp / f"still-{shot}.jpg", quality=80)
        print(f"stills in {tmp} | total {total:.1f}s"); return
    n = int(total * FPS)
    proc = subprocess.Popen([ffmpeg(), "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                             "-i", str(audio), "-c:v", "libx264", "-preset", "medium", "-crf", "23", "-pix_fmt", "yuv420p",
                             "-c:a", "aac", "-b:a", "160k", "-ar", "48000", "-shortest", "-movflags", "+faststart", str(OUT / "reel.mp4")], stdin=subprocess.PIPE)
    with Pool(initializer=init, initargs=(scenes, words)) as pool:
        for buf in pool.imap(frame, range(n), chunksize=6): proc.stdin.write(buf)
    proc.stdin.close(); proc.wait()
    print(f"reel: {OUT / 'reel.mp4'} ({total:.1f}s, {n} frames)")

if __name__ == "__main__":
    main()
