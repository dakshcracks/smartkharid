"""Hindi/Hinglish 18+ explainer reel in a soft-3D look: one object, red title box,
2-3 word Hinglish captions, female Hindi AI voice, product plug only at the end.

  python engine/hindi_reel.py [--stills]   # -> reels-v2/002-anc-kaise/reel.mp4

Voice: hi-IN-SwaraNeural via edge-tts (free). Each line is written twice: Devanagari
for the voice (correct pronunciation) and Roman Hinglish for the captions.
"""
import asyncio, math, random, struct, subprocess, sys, wave
from multiprocessing import Pool
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageChops

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "reels-v2" / "002-anc-kaise"
W, H, FPS = 1080, 1920, 30
FD = Path("C:/Windows/Fonts")
VOICE = ("hi-IN-SwaraNeural", "+6%", "+0Hz")
TITLE = "Earbuds mein SHANTI kaise?"
HANDLE = "@SMARTKHARID"

LINES = [
    ("metro",   "Behenchod, metro mein ek chutiya full volume pe reel dekh raha hai.",
                "बहनचोद, मेट्रो में एक चूतिया फुल वॉल्यूम पे रील देख रहा है।"),
    ("buds",    "Par jaise hi tune earbuds lagaye, saala sab shor gayab.",
                "पर जैसे ही तूने ईयरबड्स लगाए, साला सब शोर गायब।"),
    ("physics", "Ye koi jaadu nahi hai madarchod, ye physics hai.",
                "ये कोई जादू नहीं है मादरचोद, ये फिज़िक्स है।"),
    ("wave",    "Har awaaz ek lehar hoti hai, behen ke laude, upar neeche, upar neeche.",
                "हर आवाज़ एक लहर होती है, बहन के लौड़े, ऊपर नीचे, ऊपर नीचे।"),
    ("mic",     "Earbud ke bahar ek chhota sa mic hota hai, jo bahar ka saara bakchod shor pakadta hai.",
                "ईयरबड के बाहर एक छोटा सा माइक होता है, जो बाहर का सारा बकचोद शोर पकड़ता है।"),
    ("anti",    "Phir andar ki chip uski ulti lehar banati hai. Bilkul ulti, jaise tera baap tujhe dekh ke muh banata hai.",
                "फिर अंदर की चिप उसकी उल्टी लहर बनाती है। बिल्कुल उल्टी, जैसे तेरा बाप तुझे देख के मुँह बनाता है।"),
    ("clash",   "Dono lehrein takraati hain, aur ek doosre ki gaand maar deti hain.",
                "दोनों लहरें टकराती हैं, और एक दूसरे की गांड मार देती हैं।"),
    ("anc",     "Result? Shor zero. Ekdum gaand-faad shaanti. Isko kehte hain ANC.",
                "रिज़ल्ट? शोर ज़ीरो। एकदम गांड फाड़ शांति। इसको कहते हैं ए एन सी।"),
    ("meter",   "Aur jitne zyada decibel ka ANC, utna zyada shor ka bhosda banta hai.",
                "और जितने ज़्यादा डेसिबल का ए एन सी, उतना ज़्यादा शोर का भोसड़ा बनता है।"),
    ("sasta",   "Bina ANC ka sasta maal liya na, toh chutiye, metro mein hi pagal ho jaayega.",
                "बिना ए एन सी का सस्ता माल लिया ना, तो चूतिये, मेट्रो में ही पागल हो जाएगा।"),
    ("plug",    "Do hazaar ke andar sabse tagda ANC kismein hai, uski list bio mein hai.",
                "दो हज़ार के अंदर सबसे तगड़ा ए एन सी किसमें है, उसकी लिस्ट बायो में है।"),
    ("end",     "Chal ab like kar aur nikal, ghonchu.",
                "चल अब लाइक कर और निकल, घोंचू।"),
]

# ------------------------------------------------------------------ audio
def ffmpeg():
    import imageio_ffmpeg
    return imageio_ffmpeg.get_ffmpeg_exe()

async def _synth(text, path):
    import edge_tts
    v, rate, pitch = VOICE
    c = edge_tts.Communicate(text, v, rate=rate, pitch=pitch, boundary="WordBoundary")
    words = []
    with open(path, "wb") as f:
        async for ch in c.stream():
            if ch["type"] == "audio": f.write(ch["data"])
            elif ch["type"] == "WordBoundary": words.append((ch["offset"] / 1e7, (ch["offset"] + ch["duration"]) / 1e7))
    return words

def read_wav(p):
    with wave.open(str(p)) as w:
        n = w.getnframes(); return list(struct.unpack(f"<{n}h", w.readframes(n)))

def sfx(kind, sr=24000):
    rnd = random.Random(kind)
    if kind == "whoosh": n = int(sr * .3); return [int(2600 * math.sin(math.pi * i / n) * rnd.uniform(-1, 1)) for i in range(n)]
    if kind == "pop": n = int(sr * .12); return [int(7000 * math.exp(-i / (sr * .025)) * math.sin(i / sr * 2 * math.pi * 520)) for i in range(n)]
    if kind == "hum":
        n = int(sr * 2.2); return [int(1400 * (rnd.uniform(-1, 1) * .7 + math.sin(i / sr * 2 * math.pi * 90))) for i in range(n)]
    return []

def build_audio(tmp):
    sr, gap, t = 24000, 0.18, 0.25
    track, scenes, words, fx = [0] * int(sr * t), [], [], []
    for i, (name, roman, dev) in enumerate(LINES):
        mp3, wav = tmp / f"l{i}.mp3", tmp / f"l{i}.wav"
        ws = asyncio.run(_synth(dev, mp3))
        subprocess.run([ffmpeg(), "-y", "-loglevel", "error", "-i", str(mp3), "-ac", "1", "-ar", str(sr), str(wav)], check=True)
        pcm = read_wav(wav); dur = len(pcm) / sr
        toks = roman.split()
        for j, tok in enumerate(toks):  # map caption tokens onto the voice's word timings
            k = min(len(ws) - 1, int(j * len(ws) / len(toks)))
            k2 = min(len(ws) - 1, int((j + 1) * len(ws) / len(toks)) - 1) if j + 1 < len(toks) else len(ws) - 1
            words.append((t + ws[k][0], t + ws[max(k, k2)][1], tok))
        scenes.append((name, t, t + dur + gap, roman))
        fx.append(("whoosh", max(0, t - .1)))
        if name == "metro": fx.append(("hum", t))
        if name in ("buds", "anc", "plug"): fx.append(("pop", t + .5))
        track += pcm + [0] * int(sr * gap); t += dur + gap
    track += [0] * int(sr * 1.2)
    for kind, at in fx:
        o = int(at * sr)
        for k, v in enumerate(sfx(kind)):
            if o + k < len(track): track[o + k] = max(-32767, min(32767, track[o + k] + v))
    out = tmp / "voice.wav"
    with wave.open(str(out), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes(struct.pack(f"<{len(track)}h", *track))
    return out, scenes, words, len(track) / sr

# ------------------------------------------------------------------ soft-3D primitives
_FC = {}
def F(size, name="ariblk.ttf"):
    key = (int(size), name)
    if key not in _FC:
        try: _FC[key] = ImageFont.truetype(str(FD / name), int(size))
        except OSError: _FC[key] = ImageFont.truetype(str(FD / "seguibl.ttf"), int(size))
    return _FC[key]

def ease(x): x = max(0.0, min(1.0, x)); return 1 - (1 - x) ** 3
def lerp(a, b, k): return tuple(int(a[i] + (b[i] - a[i]) * k) for i in range(len(a)))

def sphere(r, base, spec=True):
    """Clay-like shaded ball: light from upper-left, soft rim, specular dot."""
    S = 2 * r + 8; im = Image.new("RGBA", (S, S), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    dark, light = lerp(base, (0, 0, 0), .45), lerp(base, (255, 255, 255), .28)
    steps = 40
    for i in range(steps):
        k = i / steps; rr = r * (1 - k * .92)
        cx, cy = S / 2 - r * .32 * k, S / 2 - r * .36 * k
        d.ellipse((cx - rr, cy - rr, cx + rr, cy + rr), fill=lerp(dark, light, k ** .8) + (255,))
    im = im.filter(ImageFilter.GaussianBlur(max(1, r / 22)))
    mask = Image.new("L", (S, S), 0); ImageDraw.Draw(mask).ellipse((4, 4, S - 4, S - 4), fill=255)
    im.putalpha(ImageChops.multiply(im.getchannel("A"), mask))
    if spec:
        sp = Image.new("RGBA", (S, S), (0, 0, 0, 0)); sd = ImageDraw.Draw(sp)
        sx, sy, sr_ = S / 2 - r * .42, S / 2 - r * .46, r * .16
        sd.ellipse((sx - sr_, sy - sr_ * .7, sx + sr_, sy + sr_ * .7), fill=(255, 255, 255, 150))
        im.alpha_composite(sp.filter(ImageFilter.GaussianBlur(r / 14)))
    return im

def shadow(img, cx, cy, w, h, a=120):
    lay = Image.new("RGBA", (int(w * 2), int(h * 4)), (0, 0, 0, 0))
    ImageDraw.Draw(lay).ellipse((w * .5, h * 1.5, w * 1.5, h * 2.5), fill=(20, 10, 0, a))
    lay = lay.filter(ImageFilter.GaussianBlur(h * .6))
    img.alpha_composite(lay, (int(cx - w), int(cy - h * 2)))

def paste(img, spr, cx, cy, scale=1.0, rot=0):
    if scale != 1.0: spr = spr.resize((max(1, int(spr.width * scale)), max(1, int(spr.height * scale))), Image.LANCZOS)
    if rot: spr = spr.rotate(rot, expand=True, resample=Image.BICUBIC)
    x, y = int(cx - spr.width / 2), int(cy - spr.height / 2)
    if x < 0 or y < 0:  # alpha_composite needs a non-negative offset
        spr = spr.crop((max(0, -x), max(0, -y), spr.width, spr.height)); x, y = max(0, x), max(0, y)
    if spr.width and spr.height: img.alpha_composite(spr, (x, y))

def glow_text(img, text, cx, cy, size, color, glow=None, stroke=0):
    f = F(size); lay = Image.new("RGBA", img.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    d.text((cx, cy), text, font=f, fill=color + (255,), anchor="mm", stroke_width=stroke, stroke_fill=(20, 10, 10, 255))
    g = lay.resize((W // 4, H // 4)).filter(ImageFilter.GaussianBlur(6)).resize((W, H))
    if glow: g = Image.composite(Image.new("RGBA", (W, H), glow + (255,)), Image.new("RGBA", (W, H), (0, 0, 0, 0)), g.getchannel("A"))
    img.alpha_composite(g); img.alpha_composite(g); img.alpha_composite(lay)

def glow_lines(img, polylines, width=14):
    lay = Image.new("RGBA", img.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    for pts, col in polylines: d.line(pts, fill=col + (255,), width=width, joint="curve")
    g = lay.resize((W // 4, H // 4)).filter(ImageFilter.GaussianBlur(5)).resize((W, H))
    img.alpha_composite(g); img.alpha_composite(g); img.alpha_composite(lay)

def glow_x(img, cx, cy, r, a=1.0):
    lay = Image.new("RGBA", img.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    col = (255, 150, 160, int(230 * a))
    d.line((cx - r, cy - r, cx + r, cy + r), fill=col, width=int(r * .32)); d.line((cx - r, cy + r, cx + r, cy - r), fill=col, width=int(r * .32))
    g = lay.resize((W // 4, H // 4)).filter(ImageFilter.GaussianBlur(8)).resize((W, H))
    img.alpha_composite(g); img.alpha_composite(lay)

def wavepts(x0, x1, cy, amp, freq, phase, n=90):
    return [(x0 + (x1 - x0) * i / n, cy + amp * math.sin(freq * i / n * 2 * math.pi + phase)) for i in range(n + 1)]

# ------------------------------------------------------------------ sprites
def make_sprites():
    S = {}
    bg = Image.new("RGBA", (W, H), (196, 150, 98, 255)); d = ImageDraw.Draw(bg); rnd = random.Random(7)
    for _ in range(70):
        x, y, r = rnd.randrange(W), rnd.randrange(int(H * .62)), rnd.randrange(14, 40)
        d.ellipse((x - r, y - r * .8, x + r, y + r * .8), fill=(120, 80, 44, rnd.randrange(50, 110)))
    for _ in range(900):
        x, y = rnd.randrange(W), rnd.randrange(int(H * .62)); d.point((x, y), fill=(170, 124, 80, 255))
    for y in range(int(H * .62), H):
        k = (y - H * .62) / (H * .38); d.line((0, y, W, y), fill=lerp((120, 72, 42), (70, 38, 20), k) + (255,))
    for i in range(14):
        y = H * .62 + i * 55 + rnd.randrange(10); d.line((0, y, W, y + rnd.randrange(-6, 6)), fill=(60, 32, 16, 120), width=3)
    d.rectangle((0, int(H * .62) - 10, W, int(H * .62) + 6), fill=(150, 96, 58, 255))
    S["bg"] = bg.filter(ImageFilter.GaussianBlur(14))
    v = Image.new("L", (W, H), 0); ImageDraw.Draw(v).ellipse((-W * .3, -H * .1, W * 1.3, H * 1.1), fill=255)
    v = v.filter(ImageFilter.GaussianBlur(170)); S["vig"] = Image.new("RGBA", (W, H), (20, 8, 0, 0)); S["vig"].putalpha(Image.eval(v, lambda p: 170 - int(p * .66)))
    S["head"] = sphere(170, (222, 160, 130)); S["body"] = sphere(330, (238, 236, 232)); S["neck"] = sphere(60, (205, 145, 115), spec=False)
    hair = sphere(176, (28, 26, 30)); m = Image.new("L", hair.size, 0); ImageDraw.Draw(m).rectangle((0, 0, hair.width, hair.height * .46), fill=255)
    hair.putalpha(ImageChops.multiply(hair.getchannel("A"), m)); S["hair"] = hair
    S["eye"] = sphere(17, (15, 15, 18)); S["drop"] = sphere(14, (120, 190, 255))
    bud = Image.new("RGBA", (420, 520), (0, 0, 0, 0))
    stem = Image.new("RGBA", (110, 300), (0, 0, 0, 0)); sd = ImageDraw.Draw(stem)
    for i in range(55): sd.rounded_rectangle((i, 0, 109 - i, 299), 50, fill=lerp((170, 170, 176), (252, 252, 252), i / 55) + (255,))
    bud.alpha_composite(stem, (190, 200)); bud.alpha_composite(sphere(150, (244, 244, 246)), (40, 40))
    ImageDraw.Draw(bud).ellipse((214, 210, 250, 246), fill=(30, 30, 36, 255))  # mic port
    S["bud"] = bud
    ph = Image.new("RGBA", (300, 560), (0, 0, 0, 0)); pd = ImageDraw.Draw(ph)
    pd.rounded_rectangle((0, 0, 299, 559), 46, fill=(30, 30, 36, 255)); pd.rounded_rectangle((16, 16, 283, 543), 34, fill=(255, 60, 120, 255))
    pd.polygon([(120, 220), (120, 340), (210, 280)], fill=(255, 255, 255, 230))
    S["phone"] = ph
    return S

def person(img, cx, cy, s, t, sweat=0.0, mouth="flat", bud=False):
    paste(img, G["S"]["body"], cx, cy + 470 * s, s * .82)
    paste(img, G["S"]["neck"], cx, cy + 190 * s, s * 1.1)
    paste(img, G["S"]["head"], cx, cy, s)
    paste(img, G["S"]["hair"], cx, cy - 4 * s, s)
    for sx in (-1, 1): paste(img, G["S"]["eye"], cx + sx * 50 * s, cy + 10 * s, s * 1.1)
    d = ImageDraw.Draw(img)
    if mouth == "open": oh = (14 + 22 * abs(math.sin(t * 14))) * s; d.ellipse((cx - 22 * s, cy + 80 * s, cx + 22 * s, cy + 80 * s + oh), fill=(60, 20, 20))
    elif mouth == "smile": d.arc((cx - 40 * s, cy + 50 * s, cx + 40 * s, cy + 100 * s), 20, 160, fill=(40, 20, 20), width=int(8 * s))
    else: d.line((cx - 26 * s, cy + 86 * s, cx + 26 * s, cy + 86 * s), fill=(40, 20, 20), width=int(8 * s))
    if bud: paste(img, G["S"]["bud"], cx + 175 * s, cy + 40 * s, s * .32)
    rnd = random.Random(3)
    for i in range(int(14 * sweat)):
        a = rnd.uniform(0, math.tau); r = rnd.uniform(.3, 1) * 150 * s
        y = cy + math.sin(a) * r * .8 + (t * 60 + i * 30) % 60 * s
        paste(img, G["S"]["drop"], cx + math.cos(a) * r, y, s * rnd.uniform(.5, 1.1))

# ------------------------------------------------------------------ scenes
RED, BLUE, WHITE = (255, 70, 80), (90, 190, 255), (255, 255, 255)

def draw_scene(img, name, lt, gt, dur):
    S = G["S"]; k = ease(lt / .4)
    if name == "metro":
        shadow(img, 640, 1150, 300, 46)
        person(img, 640, 560, 1.0, gt, sweat=min(1, lt / 2))
        paste(img, S["phone"], 180, 800, .55, rot=8 + 4 * math.sin(gt * 3))
        lines = []
        for i in range(4):
            p = (gt * .9 + i / 4) % 1; r = 80 + p * 420
            lines.append(([(180 + r * math.cos(math.radians(a)), 760 + r * math.sin(math.radians(a))) for a in range(-40, 41, 4)], lerp(RED, (255, 200, 200), p)))
        glow_lines(img, lines, 10)
    elif name == "buds":
        shadow(img, 540, 1150, 300, 46)
        fly = ease((lt - .2) / .7)
        person(img, 540, 560, 1.0, gt, sweat=max(0, 1 - lt), mouth="smile" if fly >= 1 else "flat", bud=fly >= 1)
        if fly < 1: paste(img, S["bud"], 540 + 175 + (1 - fly) * 380, 600 - (1 - fly) * 600, .32 + (1 - fly) * .5)
        if lt > 1.0: glow_text(img, "SHANTI", 540, 380, 150 * (0.8 + .2 * ease((lt - 1) / .3)), (220, 245, 255), glow=BLUE)
    elif name == "physics":
        if lt < dur * .55:
            glow_text(img, "JAADU?", 540, 640, 170, (255, 230, 120), glow=(255, 170, 40))
            if lt > .9: glow_x(img, 540, 640, 230, ease((lt - .9) / .2))
        else:
            glow_text(img, "PHYSICS", 540, 640, 170 * (0.85 + .15 * ease((lt - dur * .55) / .3)), (210, 240, 255), glow=BLUE)
            for i in range(10):
                a = gt * .8 + i * .63; paste(img, S["drop"], 540 + math.cos(a) * 380, 640 + math.sin(a) * 240, .9)
    elif name == "wave":
        x1 = 60 + 960 * ease(lt / 1.2)
        glow_lines(img, [(wavepts(60, x1, 760, 160, 3, -gt * 6), WHITE)], 16)
        if math.sin(gt * 3) > 0: glow_text(img, "UPAR", 280, 480, 80, WHITE)
        else: glow_text(img, "NEECHE", 800, 1040, 80, WHITE)
        glow_text(img, "AWAAZ = LEHAR", 540, 1160, 74, (255, 236, 190), glow=(255, 160, 60))
    elif name == "mic":
        shadow(img, 540, 1190, 250, 46)
        sc = 1.25 + .05 * k; paste(img, S["bud"], 540, 820, sc)
        mx, my = 540 + (232 - 210) * sc, 820 + (228 - 260) * sc
        lay = Image.new("RGBA", img.size, (0, 0, 0, 0)); ImageDraw.Draw(lay).ellipse((mx - 80, my - 80, mx + 80, my + 80), outline=(30, 30, 36, 255), width=18)
        img.alpha_composite(lay)
        if lt > .8: glow_text(img, "MIC", mx + 200, my - 60, 90, (255, 220, 220), glow=RED)
        lines = []
        for i in range(3):
            p = (gt * .8 + i / 3) % 1; x = 60 + p * (mx - 160)
            lines.append((wavepts(x - 160, x, my - 40 + (i - 1) * 60, 26, 2, gt * 8), lerp(RED, (255, 210, 210), p)))
        glow_lines(img, lines, 10)
    elif name == "anti":
        a = ease(lt / .6); b = ease((lt - 1.2) / .8)
        glow_lines(img, [(wavepts(60, 60 + 960 * a, 620, 130, 3, -gt * 5), RED)] + ([(wavepts(60, 60 + 960 * b, 1020, 130, 3, -gt * 5 + math.pi), BLUE)] if b > 0 else []), 16)
        glow_text(img, "SHOR", 540, 440, 84, (255, 220, 220), glow=RED)
        if b > 0: glow_text(img, "ULTI LEHAR", 540, 1200, 84, (220, 240, 255), glow=BLUE)
    elif name == "clash":
        m = ease(lt / 1.6)
        ya, yb = 620 + (820 - 620) * m, 1020 - (1020 - 820) * m
        if lt < 1.8:
            amp = 130 * (1 - ease((lt - 1.2) / .6))
            glow_lines(img, [(wavepts(60, 1020, ya, amp, 3, -gt * 5), RED), (wavepts(60, 1020, yb, amp, 3, -gt * 5 + math.pi), BLUE)], 16)
        else:
            glow_lines(img, [([(60, 820), (1020, 820)], WHITE)], 12)
            glow_text(img, "BOOM", 540, 560, 140 * (1 + .2 * math.exp(-(lt - 1.8) * 6)), (255, 240, 200), glow=(255, 170, 60))
    elif name == "anc":
        glow_lines(img, [([(60, 900), (1020, 900)], WHITE)], 10)
        glow_text(img, "0 dB", 540, 620, 200 * (0.85 + .15 * k), (210, 240, 255), glow=BLUE)
        if lt > dur * .6: glow_text(img, "A.N.C.", 540, 1120, 150, (255, 236, 190), glow=(255, 160, 60))
    elif name == "meter":
        vals = [("25 dB", .45), ("35 dB", .65), ("46 dB", .95)]
        for i, (lab, h) in enumerate(vals):
            x = 260 + i * 280; top, bot = 480, 1160
            lay = Image.new("RGBA", img.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
            d.rounded_rectangle((x - 70, top, x + 70, bot), 70, fill=(255, 255, 255, 60), outline=(255, 255, 255, 170), width=6)
            fh = (bot - top - 20) * h * ease((lt - i * .35) / .8)
            if fh > 4: d.rounded_rectangle((x - 56, bot - 10 - fh, x + 56, bot - 10), min(56, fh / 2), fill=lerp((120, 200, 255), (60, 120, 255), h) + (230,))
            img.alpha_composite(lay)
            glow_text(img, lab, x, 410, 62, WHITE, glow=BLUE if i == 2 else None)
    elif name == "sasta":
        shadow(img, 540, 1150, 300, 46)
        person(img, 540, 560, 1.0, gt, sweat=1, mouth="open")
        lines = []
        for i in range(5):
            p = (gt * 1.2 + i / 5) % 1; r = 200 + p * 500
            lines.append(([(540 + r * math.cos(math.radians(a)), 640 + r * math.sin(math.radians(a))) for a in range(150, 211, 4)], RED))
            lines.append(([(540 + r * math.cos(math.radians(a)), 640 + r * math.sin(math.radians(a))) for a in range(-30, 31, 4)], RED))
        glow_lines(img, lines, 8)
        if lt > .6: glow_text(img, "NO ANC", 540, 380, 120, (255, 220, 220), glow=RED)
    elif name == "plug":
        shadow(img, 330, 1180, 220, 40)
        paste(img, S["bud"], 330, 860, .95, rot=-8)
        y = 560 + 40 * (1 - k)
        lay = Image.new("RGBA", img.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
        d.rounded_rectangle((540, y, 1010, y + 330), 30, fill=(255, 255, 255, 220), outline=(255, 255, 255, 255), width=4)
        img.alpha_composite(lay)
        dd = ImageDraw.Draw(img)
        dd.text((775, y + 90), "46 dB", font=F(96), fill=(228, 0, 43), anchor="mm")
        dd.text((775, y + 190), "₹1,999", font=F(84, "seguibl.ttf"), fill=(20, 20, 24), anchor="mm")
        dd.text((775, y + 272), "realme Buds T310", font=F(34, "segoeuib.ttf"), fill=(70, 70, 80), anchor="mm")
        if lt > 1.0: glow_text(img, "LINK IN BIO", 540, 1120, 92, (255, 236, 190), glow=(255, 160, 60))
    elif name == "end":
        img.alpha_composite(Image.new("RGBA", img.size, (0, 0, 0, int(190 * ease(lt / .5)))))
        lay = Image.new("RGBA", img.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
        d.rounded_rectangle((470, 700, 610, 840), 38, outline=(255, 255, 255, 255), width=12)
        d.ellipse((505, 735, 575, 805), outline=(255, 255, 255, 255), width=12); d.ellipse((573, 718, 589, 734), fill=(255, 255, 255, 255))
        img.alpha_composite(lay)
        ImageDraw.Draw(img).text((540, 900), HANDLE, font=F(54, "seguibl.ttf"), fill=WHITE, anchor="mm")

# ------------------------------------------------------------------ captions + chrome
def title_box(img):
    d = ImageDraw.Draw(img); f = F(46, "arialbd.ttf"); w = d.textlength(TITLE, font=f)
    x0 = (W - w) / 2 - 28
    d.rectangle((x0, 168, x0 + w + 56, 248), fill=(214, 22, 56), outline=(255, 255, 255), width=4)
    d.text((W / 2, 208), TITLE, font=f, fill=WHITE, anchor="mm")
    d.text((W - 70, 300), HANDLE, font=F(24, "segoeuib.ttf"), fill=(255, 255, 255, 220), anchor="rm")

def captions(img, words, gt):
    cur = [i for i, w in enumerate(words) if w[0] <= gt < w[1] + .1]
    if not cur: return
    i = cur[-1]; g0 = i - i % 3
    txt = " ".join(w[2] for w in words[g0:g0 + 3]).upper().replace(",", "").replace(".", "")
    d = ImageDraw.Draw(img); size = 84
    while d.textlength(txt, font=F(size)) > W - 90: size -= 4
    d.text((W / 2, 1330), txt, font=F(size), fill=WHITE, anchor="mm", stroke_width=10, stroke_fill=(10, 10, 10))

# ------------------------------------------------------------------ frames
G = {}
def init(scenes, words):
    G["scenes"], G["words"], G["S"] = scenes, words, make_sprites()

def frame(fi):
    gt = fi / FPS
    sc = next((s for s in G["scenes"] if s[1] <= gt < s[2]), G["scenes"][-1] if gt >= G["scenes"][-1][1] else G["scenes"][0])
    name, t0, t1, _ = sc; lt = max(0.0, gt - t0)
    img = G["S"]["bg"].copy()
    draw_scene(img, name, lt, gt, t1 - t0)
    z = 1.0 + .05 * lt / max(1, t1 - t0) + .05 * (1 - ease(lt / .25))  # slow push-in, punch on cut
    cw, ch = W / z, H / z
    img = img.crop((int((W - cw) / 2), int((H - ch) / 2), int((W + cw) / 2), int((H + ch) / 2))).resize((W, H), Image.BILINEAR)
    img.alpha_composite(G["S"]["vig"])
    if name != "end": title_box(img)
    captions(img, G["words"], gt)
    return img.convert("RGB").tobytes()

def main():
    tmp = OUT / "tmp"; tmp.mkdir(parents=True, exist_ok=True)
    audio, scenes, words, total = build_audio(tmp)
    (OUT / "script.txt").write_text("\n".join(s[3] for s in scenes), encoding="utf-8")
    if "--stills" in sys.argv:
        init(scenes, words)
        for name, t0, t1, _ in scenes:
            Image.frombytes("RGB", (W, H), frame(int((t0 + (t1 - t0) * .7) * FPS))).save(tmp / f"still-{name}.jpg", quality=80)
        print("stills in", tmp); return
    n = int(total * FPS)
    proc = subprocess.Popen([ffmpeg(), "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                             "-i", str(audio), "-c:v", "libx264", "-preset", "medium", "-crf", "24", "-pix_fmt", "yuv420p",
                             "-c:a", "aac", "-b:a", "160k", "-ar", "48000", "-shortest", "-movflags", "+faststart", str(OUT / "reel.mp4")], stdin=subprocess.PIPE)
    with Pool(initializer=init, initargs=(scenes, words)) as pool:
        for buf in pool.imap(frame, range(n), chunksize=6): proc.stdin.write(buf)
    proc.stdin.close(); proc.wait()
    print(f"reel: {OUT / 'reel.mp4'} ({total:.1f}s, {n} frames)")

if __name__ == "__main__":
    main()
