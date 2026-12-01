"""v5 of the Hinglish 18+ ANC explainer: gaali in every line, two setup->punchline jokes built
on the science, outlined Indian-cartoon characters in sunlight with 2D cast shadows, snap
zoom-ins on the hook, and a soft breathy (not filtered) "link bio mein hai" at the end.

  python engine/reel_v5.py [--stills]   # -> reels-v2/005-anc-v5/reel.mp4
"""
import asyncio, math, random, struct, subprocess, sys, wave
from multiprocessing import Pool
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter
sys.path.insert(0, str(Path(__file__).parent))
from hindi_reel import ffmpeg, read_wav, glow_text, glow_lines, wavepts, ease, lerp, F
from reel_v4 import _synth, beat, sfx, grad, earbud, screen, phone

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "reels-v2" / "005-anc-v5"
W, H, FPS = 1080, 1920, 30
TARGET = 50.0
VOICE = "Despina"
TITLE = "Earphone SHOR kaise khatam karta hai?"
HANDLE = "@SMARTKHARID.OFFICIAL"
INK = (20, 16, 22)
OL = 7  # outline width

LINES = [
    ("Abe, ye gaand-faad shor ko earphone kaise maa chod deta hai? Chal, samjhaati hoon, chutiye.",
     "अबे, ये गांड फाड़ शोर को ईयरफोन कैसे माँ चोद देता है? चल, समझाती हूँ, चूतिये।", [("hook", 0), ("ear", .78)]),
    ("Behenchod, har awaaz ek lehar hai. Upar neeche, upar neeche.",
     "बहनचोद, हर आवाज़ एक लहर है। ऊपर नीचे, ऊपर नीचे।", [("wave", 0)]),
    ("Earbud ke bahar ek mic hai, jo bahar ka chutiyapa sunta hai. Matlab tujhse zyada sunta hai.",
     "ईयरबड के बाहर एक माइक है, जो बाहर का चूतियापा सुनता है। मतलब तुझसे ज़्यादा सुनता है।", [("mic", 0), ("girl", .62)]),
    ("Haan, woh bhi yahi bolti thi, bhosdike.",
     "हाँ, वो भी यही बोलती थी, भोसड़ीके।", [("girl", 0)]),
    ("Phir chip, madarchod, uski ulti lehar banati hai. Shor upar, toh ye neeche.",
     "फिर चिप, मादरचोद, उसकी उल्टी लहर बनाती है। शोर ऊपर, तो ये नीचे।", [("chip", 0), ("anti", .45)]),
    ("Shor plus ulta shor, barabar zero, lavde.",
     "शोर प्लस उल्टा शोर, बराबर ज़ीरो, लवड़े।", [("cancel", 0)]),
    ("Yahi formula uske papa ne lagaya tha. Tu plus meri beti, barabar zero.",
     "यही फ़ॉर्मूला उसके पापा ने लगाया था। तू प्लस मेरी बेटी, बराबर ज़ीरो।", [("dad", 0)]),
    ("Isko kehte hain ANC. Chalees dB se kam liya, toh paise gaand mein daal.",
     "इसको कहते हैं ए एन सी। चालीस डी बी से कम लिया, तो पैसे गांड में डाल।", [("meter", 0)]),
    ("Do hazaar mein sabse tagde ANC ki list bana di hai, gadhe.",
     "दो हज़ार में सबसे तगड़े ए एन सी की लिस्ट बना दी है, गधे।", [("product", 0)]),
    ("Link... bio mein hai.", "लिंक... बायो में है।", [("whisper", 0)]),
]
CUSS = {"gaand-faad", "maa", "chod", "chutiye", "behenchod", "chutiyapa", "bhosdike", "madarchod", "lavde", "gaand", "gadhe"}

# ------------------------------------------------------------------ audio
TRIM = "aresample=24000,areverse,silenceremove=start_periods=1:start_threshold=-45dB,areverse"

def soft_whisper(pcm, sr=24000):
    """Breathy delivery without killing pitch: quieter, darker voice + breath noise that follows the words."""
    rnd = random.Random(9); env, e = [], 0.0
    for v in pcm:
        e = max(abs(v), e * .9985); env.append(e)
    out, lp, hp_prev, hp = [], 0.0, 0.0, 0.0
    for k, v in enumerate(pcm):
        lp += .35 * (v - lp)
        n = rnd.uniform(-1, 1); hp = .92 * (hp + n - hp_prev); hp_prev = n
        out.append(lp * .55 + hp * env[k] * .22)
    breath_in = [int(1800 * math.sin(math.pi * i / (sr * .45)) * rnd.uniform(-1, 1)) for i in range(int(sr * .45))]
    out = breath_in + [int(v) for v in out] + [0] * int(sr * .5)
    d = int(sr * .045)
    return [max(-32767, min(32767, int(v + .22 * (out[k - d] if k >= d else 0)))) for k, v in enumerate(out)]

def build_audio(tmp):
    sr = 24000
    from gemini_voice import gemini_segs
    segs = gemini_segs([l[0] for l in LINES], [l[1] for l in LINES], VOICE, tmp)
    for rate in ():
        segs = []
        for i, (roman, dev, shots) in enumerate(LINES):
            mp3, wav = tmp / f"l{i}.mp3", tmp / f"l{i}.wav"
            last = i == len(LINES) - 1
            ws = asyncio.run(_synth(dev, "-28%" if last else f"+{rate}%", mp3, "-6Hz" if last else "+3Hz"))
            subprocess.run([ffmpeg(), "-y", "-loglevel", "error", "-i", str(mp3), "-af", TRIM, "-ac", "1", "-ar", str(sr), str(wav)], check=True)
            pcm = read_wav(wav)
            if last: pcm = soft_whisper(pcm); ws = [(a + .45, b + .45) for a, b in ws]
            segs.append((pcm, ws))
        total = .15 + sum(len(p) / sr + .1 for p, _ in segs) + .6
        print(f"voice rate +{rate}% -> {total:.1f}s")
        if total <= TARGET + 1.0: break
    voice, scenes, words, t = [0] * int(sr * .15), [], [], .15
    for (pcm, ws), (roman, dev, shots) in zip(segs, LINES):
        dur = len(pcm) / sr; toks = roman.split()
        for j, tok in enumerate(toks):
            k = min(len(ws) - 1, int(j * len(ws) / len(toks)))
            k2 = min(len(ws) - 1, int((j + 1) * len(ws) / len(toks)) - 1) if j + 1 < len(toks) else len(ws) - 1
            words.append((t + ws[k][0], t + ws[max(k, k2)][1], tok))
        for si, (shot, fr) in enumerate(shots):
            end = t + dur * shots[si + 1][1] if si + 1 < len(shots) else t + dur + .1
            if scenes and scenes[-1][0] == shot and si == 0: scenes[-1] = (shot, scenes[-1][1], end)
            else: scenes.append((shot, t + dur * fr, end))
        voice += pcm + [0] * int(sr * .1); t += dur + .1
    voice += [0] * int(sr * .6)
    bg = beat(len(voice)); wt = scenes[-1][1]
    mix = [v + (bg[k] * .9 if k / sr < wt else 0) for k, v in enumerate(voice)]
    hook_end = scenes[0][2]
    hits = [("whoosh", s[1] - .08) for s in scenes] + [("pop", hook_end * f) for f in (.18, .48, .82)]
    for kind, at in hits:
        o = max(0, int(at * sr))
        for k, v in enumerate(sfx(kind)):
            if o + k < len(mix): mix[o + k] += v
    pk = max(abs(v) for v in mix); sc = min(1.0, 31000 / pk)
    mix = [int(v * sc) for v in mix]
    out = tmp / "mix.wav"
    with wave.open(str(out), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes(struct.pack(f"<{len(mix)}h", *mix))
    return out, scenes, words, len(mix) / sr

# ------------------------------------------------------------------ sunlight + shadows
SUN = (255, 214, 120)
_BEAMS = {}
def sun_beams(img, strength=1.0):
    key = round(strength, 2)
    if key not in _BEAMS:
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
        for x0, w in ((-200, 160), (150, 110), (520, 200)):
            d.polygon([(x0, 0), (x0 + w, 0), (x0 + w + 900, H), (x0 + 900, H)], fill=SUN + (int(38 * strength),))
        lay = lay.filter(ImageFilter.GaussianBlur(30))
        g = Image.new("L", (W, H), 0); ImageDraw.Draw(g).ellipse((-700, -700, 900, 900), fill=int(70 * strength))
        warm = Image.new("RGBA", (W, H), (255, 200, 120, 0)); warm.putalpha(g.filter(ImageFilter.GaussianBlur(200)))
        lay.alpha_composite(warm); _BEAMS[key] = lay
    img.alpha_composite(_BEAMS[key])

def place(img, sprite, cx, foot_y, shadow=True, light_dx=.75):
    """Composite a character with a 2D cast shadow thrown to the right (sun on the left)."""
    if shadow:
        a = sprite.getchannel("A"); h = sprite.height
        sh = Image.new("RGBA", sprite.size, (40, 20, 10, 255)); sh.putalpha(a.point(lambda p: 95 if p > 0 else 0))
        sh = sh.resize((sprite.width, max(1, int(h * .28))))
        shear = light_dx * 2.2
        sh = sh.transform((int(sprite.width + sh.height * shear), sh.height), Image.AFFINE, (1, shear, -sh.height * shear, 0, 1, 0), resample=Image.BILINEAR)
        sh = sh.filter(ImageFilter.GaussianBlur(4))
        img.alpha_composite(sh, (max(0, int(cx - sprite.width / 2)), max(0, int(foot_y - sh.height))))
    x, y = int(cx - sprite.width / 2), int(foot_y - sprite.height)
    if x < 0 or y < 0: sprite = sprite.crop((max(0, -x), max(0, -y), sprite.width, sprite.height)); x, y = max(0, x), max(0, y)
    img.alpha_composite(sprite, (x, y))

# ------------------------------------------------------------------ outlined Indian-cartoon characters
SKIN, SKIN_D = (226, 160, 112), (190, 126, 84)

def _o(d, shape, box, fill, **kw):
    getattr(d, shape)(box, fill=fill, outline=INK, width=OL, **kw)

def guy(mood="neutral", t=0.0, bud=False, shirt=(46, 170, 90), hair=(28, 22, 22), phone_up=False):
    S = Image.new("RGBA", (620, 1060), (0, 0, 0, 0)); d = ImageDraw.Draw(S); cx = 310
    _o(d, "rounded_rectangle", (150, 640, 470, 1040), shirt, radius=110)
    d.rounded_rectangle((330, 650, 462, 1032), 100, fill=lerp(shirt, (0, 0, 0), .22))
    _o(d, "rectangle", (275, 560, 345, 660), SKIN_D)
    if phone_up:
        d.line((440, 760, 520, 560), fill=INK, width=60); d.line((440, 760, 520, 560), fill=SKIN, width=46)
        _o(d, "rounded_rectangle", (470, 410, 590, 600), (40, 40, 52), radius=20); d.rectangle((486, 428, 574, 582), fill=(255, 60, 120))
    for sx in (-1, 1): _o(d, "ellipse", (cx + sx * 205 - 40, 330, cx + sx * 205 + 40, 440), SKIN)
    _o(d, "ellipse", (cx - 210, 120, cx + 210, 600), SKIN)
    d.chord((cx - 203, 127, cx + 203, 593), 300, 70, fill=SKIN_D)
    d.ellipse((cx - 160, 200, cx - 100, 250), fill=(245, 196, 150))
    pts = [(cx - 215, 330)]
    for i in range(11):
        x = cx - 215 + i * 43; pts += [(x + 10, 150 - (30 if i % 2 else 0)), (x + 30, 190)]
    pts += [(cx + 215, 330), (cx + 190, 200), (cx - 190, 200)]
    d.polygon(pts, fill=hair); d.line(pts + [pts[0]], fill=INK, width=OL)
    d.chord((cx - 212, 110, cx + 212, 420), 190, 350, fill=hair, outline=INK, width=OL)
    for sx in (-1, 1):
        ex, ey = cx + sx * 78, 360
        if mood == "happy": d.arc((ex - 50, ey - 20, ex + 50, ey + 40), 200, 340, fill=INK, width=12); continue
        r = 56 if mood == "shock" else 46
        _o(d, "ellipse", (ex - r, ey - r * 1.1, ex + r, ey + r * 1.1), (255, 255, 255))
        pr = 12 if mood == "shock" else 18; px = ex + 8 * math.sin(t * 2)
        d.ellipse((px - pr, ey - pr + 6, px + pr, ey + pr + 6), fill=INK)
        if mood == "sad": d.ellipse((ex - 46, ey + 40, ex - 26, ey + 70 + (t * 60) % 50), fill=(110, 190, 255))
    tilt = {"angry": 22, "sad": -20, "shock": -10}.get(mood, 0)
    for sx in (-1, 1):
        ex = cx + sx * 78
        d.line((ex - sx * 55, 290 + tilt, ex + sx * 55, 290 - tilt), fill=INK, width=20)
    _o(d, "chord", (cx - 40, 390, cx + 50, 480), SKIN_D, start=200, end=520)
    my = 515
    if mood == "angry":
        oh = 30 + 20 * abs(math.sin(t * 13)); _o(d, "ellipse", (cx - 55, my - oh / 2, cx + 55, my + oh / 2), (120, 30, 40))
    elif mood == "happy": _o(d, "chord", (cx - 70, my - 40, cx + 70, my + 40), (120, 30, 40), start=0, end=180)
    elif mood == "shock": _o(d, "ellipse", (cx - 30, my - 30, cx + 30, my + 40), (120, 30, 40))
    elif mood == "sad": d.arc((cx - 50, my, cx + 50, my + 50), 200, 340, fill=INK, width=10)
    else: d.line((cx - 40, my + 6, cx + 40, my), fill=INK, width=10)
    if bud:
        _o(d, "ellipse", (cx + 188, 350, cx + 238, 400), (255, 255, 255)); _o(d, "rounded_rectangle", (cx + 203, 385, cx + 223, 450), (255, 255, 255), radius=8)
    return S

def girl(t=0.0, talk=True):
    S = Image.new("RGBA", (640, 1100), (0, 0, 0, 0)); d = ImageDraw.Draw(S); cx = 320
    _o(d, "rounded_rectangle", (cx - 230, 160, cx + 230, 820), (60, 30, 26), radius=160)
    _o(d, "rounded_rectangle", (cx - 170, 640, cx + 170, 1080), (236, 70, 120), radius=100)
    d.rounded_rectangle((cx + 20, 650, cx + 162, 1072), 90, fill=(196, 46, 96))
    _o(d, "rectangle", (cx - 35, 560, cx + 35, 660), SKIN_D)
    for sx in (-1, 1):
        d.line((cx + sx * 150, 720, cx - sx * 90, 860), fill=INK, width=70); d.line((cx + sx * 150, 720, cx - sx * 90, 860), fill=SKIN, width=54)
    _o(d, "ellipse", (cx - 180, 160, cx + 180, 590), SKIN)
    d.chord((cx - 173, 167, cx + 173, 583), 300, 70, fill=SKIN_D)
    _o(d, "chord", (cx - 195, 130, cx + 195, 420), (60, 30, 26), start=180, end=360)
    d.polygon([(cx - 190, 280), (cx - 40, 200), (cx - 150, 360)], fill=(60, 30, 26))
    for sx in (-1, 1):
        ex, ey = cx + sx * 70, 380
        _o(d, "ellipse", (ex - 40, ey - 44, ex + 40, ey + 44), (255, 255, 255))
        d.ellipse((ex - 24, ey - 16, ex + 12, ey + 20), fill=(60, 34, 20)); d.ellipse((ex - 14, ey - 10, ex - 4, ey), fill=(255, 255, 255))
        d.line((ex - sx * 48, 286, ex + sx * 48, 310), fill=INK, width=14)
        d.line((ex + sx * 34, ey - 44, ex + sx * 52, ey - 58), fill=INK, width=8)
        _o(d, "ellipse", (cx + sx * 182 - 12, 450, cx + sx * 182 + 12, 490), (255, 200, 40))
    _o(d, "chord", (cx - 22, 420, cx + 26, 480), SKIN_D, start=200, end=520)
    oh = 14 + 22 * abs(math.sin(t * 13)) if talk else 6
    _o(d, "ellipse", (cx - 40, 510 - oh / 2, cx + 40, 510 + oh / 2), (170, 40, 70))
    return S

def dad(t=0.0):
    S = Image.new("RGBA", (660, 1100), (0, 0, 0, 0)); d = ImageDraw.Draw(S); cx = 330
    _o(d, "rounded_rectangle", (cx - 230, 650, cx + 230, 1090), (246, 244, 236), radius=120)
    d.rounded_rectangle((cx + 30, 660, cx + 222, 1082), 110, fill=(214, 210, 200))
    for i in range(4): d.ellipse((cx - 8, 700 + i * 60, cx + 8, 716 + i * 60), fill=(170, 150, 110))
    _o(d, "rectangle", (cx - 45, 560, cx + 45, 670), SKIN_D)
    for sx in (-1, 1): _o(d, "ellipse", (cx + sx * 220 - 40, 330, cx + sx * 220 + 40, 440), SKIN)
    _o(d, "ellipse", (cx - 225, 110, cx + 225, 610), SKIN)
    d.chord((cx - 218, 117, cx + 218, 603), 300, 70, fill=SKIN_D)
    d.ellipse((cx - 150, 140, cx - 60, 200), fill=(250, 210, 170))
    for sx in (-1, 1): _o(d, "ellipse", (cx + sx * 175 - 50, 240, cx + sx * 175 + 50, 370), (230, 230, 230))
    for sx in (-1, 1):
        ex, ey = cx + sx * 85, 360
        _o(d, "ellipse", (ex - 62, ey - 52, ex + 62, ey + 52), (255, 255, 255))
        d.ellipse((ex - 16, ey - 10, ex + 16, ey + 22), fill=INK)
        d.line((ex - sx * 60, 296, ex + sx * 60, 264), fill=INK, width=24)
    d.line((cx - 23, 360, cx + 23, 360), fill=INK, width=8)
    _o(d, "chord", (cx - 50, 380, cx + 60, 490), SKIN_D, start=200, end=520)
    must = [(cx - 150, 520), (cx - 60, 480), (cx, 500), (cx + 60, 480), (cx + 150, 520), (cx + 80, 530), (cx, 515), (cx - 80, 530)]
    d.polygon(must, fill=(30, 26, 26), outline=INK)
    oh = 20 + 22 * abs(math.sin(t * 12)); _o(d, "ellipse", (cx - 50, 548 - oh / 3, cx + 50, 548 + oh), (120, 30, 40))
    return S

# ------------------------------------------------------------------ sets
def sky_metro(t):
    img = grad((120, 200, 255), (210, 236, 255)); d = ImageDraw.Draw(img, "RGBA")
    d.rectangle((0, 0, W, 300), fill=(230, 236, 240)); d.rectangle((0, 900, W, H), fill=(226, 232, 236))
    for wx in (30, 560):
        rnd = random.Random(wx)
        for i in range(7):
            x = wx + ((i * 110 - t * 500) % 640) - 80; h = rnd.randrange(160, 420)
            d.rectangle((x, 900 - h, x + 90, 900), fill=(150 + i * 10, 170, 200))
            for yy in range(900 - h + 20, 890, 40): d.rectangle((x + 15, yy, x + 35, yy + 20), fill=(255, 240, 180))
    d.rectangle((520, 300, 560, 900), fill=(230, 236, 240))
    for wx in (30, 560): d.rounded_rectangle((wx, 300, wx + 490, 900), 40, outline=(90, 100, 116), width=18)
    d.rectangle((0, 1180, W, H), fill=(150, 156, 166)); d.rounded_rectangle((-40, 1060, W + 40, 1200), 40, fill=(255, 140, 30), outline=INK, width=OL)
    for x in (300, 780): d.rounded_rectangle((x - 18, 0, x + 18, 1100), 18, fill=(255, 205, 0), outline=INK, width=5)
    for x0 in (0, 520): d.polygon([(x0 + 200, 1200), (x0 + 560, 1200), (x0 + 720, H), (x0 + 330, H)], fill=(255, 226, 150, 90))
    return img

def ear_close(img, k):
    img.alpha_composite(grad((255, 214, 170), (240, 170, 120))); d = ImageDraw.Draw(img, "RGBA")
    d.ellipse((-300, -200, 1500, 2200), fill=SKIN, outline=INK, width=OL); d.chord((-300, -200, 1500, 2200), 300, 60, fill=SKIN_D)
    d.polygon([(0, 0), (1080, 0), (1080, 380), (600, 300), (0, 460)], fill=(28, 22, 22), outline=INK)
    ex, ey = 540, 860
    d.ellipse((ex - 230, ey - 330, ex + 230, ey + 330), fill=SKIN_D, outline=INK, width=OL)
    d.ellipse((ex - 180, ey - 280, ex + 180, ey + 280), fill=(214, 146, 102))
    d.ellipse((ex - 110, ey - 160, ex + 110, ey + 180), fill=(180, 110, 74), outline=INK, width=5)
    d.ellipse((ex - 55, ey - 40, ex + 55, ey + 75), fill=(100, 56, 38))
    fly = ease(k); earbud(img, ex + 40 + (1 - fly) * 600, ey + 10 - (1 - fly) * 500, .9)
    sun_beams(img, .8)

def board(img, lt):
    d = ImageDraw.Draw(img, "RGBA")
    d.rounded_rectangle((90, 330, 990, 720), 20, fill=(40, 90, 70), outline=(140, 90, 40), width=26)
    txt = "TU + MERI BETI = 0"; n = int(len(txt) * min(1, lt / 1.4))
    d.text((540, 520), txt[:n], font=F(78, "seguibl.ttf"), fill=(250, 250, 240), anchor="mm")
    if lt > 1.6: d.ellipse((780, 440, 960, 600), outline=(255, 90, 90), width=10)

# ------------------------------------------------------------------ shots
RED, CYAN, YEL, WHITE = (255, 50, 70), (0, 220, 255), (255, 200, 0), (255, 255, 255)

def draw_shot(img, shot, lt, gt, dur):
    k = ease(lt / .5)
    if shot == "hook":
        img.alpha_composite(sky_metro(gt))
        place(img, guy("angry", gt, shirt=(240, 130, 40), hair=(70, 70, 70), phone_up=True).resize((420, 718)), 230, 1230)
        place(img, guy("angry" if lt < dur * .5 else "shock", gt), 690, 1330)
        glow_lines(img, [([(380 + r * math.cos(math.radians(a)), 850 + r * math.sin(math.radians(a))) for a in range(-70, 51, 6)], RED)
                         for r in [60 + ((gt * 260 + i * 110) % 330) for i in range(3)]], 9)
        sun_beams(img)
        if lt > .4: glow_text(img, "90 dB", 330, 330, 92, WHITE, glow=RED)
    elif shot == "ear":
        ear_close(img, lt / .6)
        if lt > .7: glow_text(img, "SHANTI?", 540, 470, 120, WHITE, glow=CYAN)
    elif shot == "wave":
        img.alpha_composite(grad((255, 214, 64), (255, 150, 40))); sun_beams(img, .7)
        glow_lines(img, [(wavepts(40, 40 + 1000 * ease(lt / 1.0), 820, 190, 2.5, -gt * 7), WHITE)], 22)
        up = math.sin(gt * 3) > 0
        glow_text(img, "UPAR" if up else "NEECHE", 540, 470 if up else 1150, 110, (60, 20, 0), glow=WHITE)
    elif shot == "mic":
        img.alpha_composite(grad((40, 200, 180), (20, 120, 160))); sun_beams(img, .6)
        earbud(img, 330, 760, 2.6, glow_mic=.5 + .5 * math.sin(gt * 8))
        glow_lines(img, [(wavepts(1080 - ((gt * 260 + i * 200) % 600), 1080 - ((gt * 260 + i * 200) % 600) + 220, 620 + i * 90, 26, 2, gt * 9), RED) for i in range(3)], 10)
        glow_text(img, "MIC", 820, 1080, 130, WHITE, glow=RED)
    elif shot == "girl":
        img.alpha_composite(grad((255, 228, 190), (255, 196, 150)))
        d = ImageDraw.Draw(img, "RGBA"); d.rectangle((0, 1150, W, H), fill=(214, 160, 110))
        d.rectangle((640, 560, 980, 990), fill=(150, 210, 255), outline=INK, width=OL)
        d.line((810, 560, 810, 990), fill=INK, width=OL); d.line((640, 775, 980, 775), fill=INK, width=OL)
        place(img, girl(gt), 400, 1330)
        sun_beams(img)
        bw = 600; d = ImageDraw.Draw(img, "RGBA")
        d.rounded_rectangle((440, 300, 440 + bw, 470), 40, fill=WHITE, outline=INK, width=OL)
        d.polygon([(520, 466), (470, 560), (600, 466)], fill=WHITE, outline=INK)
        d.text((440 + bw / 2, 385), "TUM SUNTE HI NAHI!", font=F(48, "seguibl.ttf"), fill=INK, anchor="mm")
    elif shot == "chip":
        img.alpha_composite(grad((20, 70, 46), (10, 34, 22))); d = ImageDraw.Draw(img, "RGBA")
        d.rounded_rectangle((300, 520, 780, 1000), 30, fill=(30, 34, 40), outline=(200, 170, 60), width=10)
        for i in range(8):
            for seg in ((330 + i * 58, 470, 330 + i * 58, 520), (330 + i * 58, 1000, 330 + i * 58, 1050), (250, 550 + i * 58, 300, 550 + i * 58), (780, 550 + i * 58, 830, 550 + i * 58)):
                d.line(seg, fill=(230, 200, 90), width=12)
        glow_text(img, "CHIP", 540, 760, 130, (220, 255, 220), glow=(60, 255, 120))
    elif shot == "anti":
        img.alpha_composite(grad((24, 28, 60), (10, 12, 30))); screen(img, "SHOR vs ULTI LEHAR")
        a, b = ease(lt / .5), ease((lt - .6) / .6)
        glow_lines(img, [(wavepts(90, 90 + 900 * a, 640, 120, 2.5, -gt * 6), RED)] + ([(wavepts(90, 90 + 900 * b, 960, 120, 2.5, -gt * 6 + math.pi), CYAN)] if b > 0 else []), 16)
    elif shot == "cancel":
        img.alpha_composite(grad((24, 28, 60), (10, 12, 30))); screen(img, "SHOR + ULTA SHOR =")
        m = ease(lt / 1.0); amp = 120 * (1 - ease((lt - .9) / .5))
        glow_lines(img, [(wavepts(90, 990, 640 + 160 * m, amp, 2.5, -gt * 6), RED), (wavepts(90, 990, 960 - 160 * m, amp, 2.5, -gt * 6 + math.pi), CYAN)] if amp > 2 else [([(90, 800), (990, 800)], WHITE)], 16)
        if lt > 1.3: glow_text(img, "0", 540, 620, 220 * (1 + .25 * math.exp(-(lt - 1.3) * 6)), WHITE, glow=CYAN)
    elif shot == "dad":
        img.alpha_composite(grad((255, 236, 200), (240, 200, 150))); d = ImageDraw.Draw(img, "RGBA"); d.rectangle((0, 1180, W, H), fill=(190, 140, 96))
        board(img, lt)
        place(img, dad(gt).resize((520, 867)), 320, 1560)
        place(img, guy("sad", gt).resize((400, 684)), 840, 1560)
        sun_beams(img)
    elif shot == "meter":
        img.alpha_composite(grad((24, 28, 60), (10, 12, 30))); d = ImageDraw.Draw(img, "RGBA")
        for i, (lab, h, col) in enumerate([("20 dB", .35, (255, 90, 90)), ("30 dB", .55, (255, 180, 40)), ("46 dB", .95, (40, 230, 140))]):
            x = 260 + i * 280; top, bot = 480, 1180
            d.rounded_rectangle((x - 80, top, x + 80, bot), 30, fill=(40, 46, 80), outline=(90, 100, 150), width=5)
            fh = (bot - top - 20) * h * ease((lt - i * .3) / .7)
            if fh > 4: d.rounded_rectangle((x - 64, bot - 10 - fh, x + 64, bot - 10), 22, fill=col)
            d.text((x, 420), lab, font=F(64), fill=WHITE, anchor="mm")
        y40 = 1180 - 700 * (40 / 48); d.line((150, y40, 930, y40), fill=YEL, width=8)
        glow_text(img, "40+ LE", 540, y40 - 60, 70, YEL, glow=(255, 160, 0))
    elif shot == "product":
        img.alpha_composite(grad((255, 230, 60), (255, 170, 30))); sun_beams(img, .7); earbud(img, 320, 760, 1.0)
        d = ImageDraw.Draw(img, "RGBA"); y = 560 + 60 * (1 - k)
        d.rounded_rectangle((520, y, 1030, y + 380), 40, fill=WHITE, outline=INK, width=OL)
        d.text((775, y + 90), "46 dB ANC", font=F(70), fill=(230, 0, 50), anchor="mm")
        d.text((775, y + 200), "₹1,999", font=F(100, "seguibl.ttf"), fill=INK, anchor="mm")
        d.text((775, y + 300), "realme Buds T310", font=F(40, "segoeuib.ttf"), fill=(90, 90, 100), anchor="mm")
    elif shot == "whisper":
        img.alpha_composite(grad((255, 190, 150), (200, 90, 110))); sun_beams(img, 1.2); phone(img, 540, 820, .9, 0, [])
        d = ImageDraw.Draw(img, "RGBA")
        d.rounded_rectangle((330, 760, 750, 880), 60, fill=(255, 40, 110), outline=INK, width=5); d.text((540, 820), "LINK IN BIO", font=F(52), fill=WHITE, anchor="mm")
        if lt > .8: p = ease((lt - .8) / .4); d.ellipse((560 - 30 * p, 840 - 30 * p, 560 + 30 * p, 840 + 30 * p), outline=WHITE, width=6)
        glow_text(img, "link bio mein hai...", 540, 1250, 64, (255, 235, 245), glow=(255, 60, 140))

# hook camera keyframes (time fraction, zoom, focus x, focus y): a snap zoom every ~0.6 s
HOOK_CAM = [(0, 1.0, 540, 960), (.18, 2.1, 360, 820), (.36, 1.0, 540, 960), (.48, 2.3, 690, 900), (.66, 1.4, 600, 720), (.82, 2.6, 690, 980)]

def camera(shot, lt, dur):
    if shot == "hook":
        fr = lt / max(dur, .1); i = max(j for j, kf in enumerate(HOOK_CAM) if kf[0] <= fr)
        prev, before = HOOK_CAM[i], HOOK_CAM[i - 1] if i else HOOK_CAM[i]
        p = ease((fr - prev[0]) * dur / .14)
        return tuple(before[n] + (prev[n] - before[n]) * p for n in (1, 2, 3))
    return 1.0 + .12 * ease(lt / max(.5, dur)) + .1 * (1 - ease(lt / .3)), 540, 900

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
        d.text((x, 1420), p, font=F(size), fill=YEL if w[2].lower().strip(",.?") in CUSS else WHITE, anchor="lm", stroke_width=12, stroke_fill=INK)
        x += d.textlength(p, font=F(size)) + 28

G = {}
def init(scenes, words): G["scenes"], G["words"] = scenes, words

def frame(fi):
    gt = fi / FPS
    sc = next((s for s in G["scenes"] if s[1] <= gt < s[2]), G["scenes"][-1] if gt >= G["scenes"][-1][1] else G["scenes"][0])
    shot, t0, t1 = sc; lt = max(0.0, gt - t0); dur = t1 - t0
    img = Image.new("RGBA", (W, H), (0, 0, 0, 255)); draw_shot(img, shot, lt, gt, dur)
    z, fx, fy = camera(shot, lt, dur)
    cur = [w for w in G["words"] if w[0] <= gt < w[1]]
    if cur and cur[-1][2].lower().strip(",.?") in CUSS and shot != "whisper":
        z += .05; fx += random.Random(fi).randint(-16, 16); fy += random.Random(fi + 7).randint(-16, 16)
    cw, ch = W / z, H / z
    x0 = min(max(0, fx - cw / 2), W - cw); y0 = min(max(0, fy - ch / 2), H - ch)
    img = img.crop((int(x0), int(y0), int(x0 + cw), int(y0 + ch))).resize((W, H), Image.BILINEAR)
    if lt < .1: img.alpha_composite(Image.new("RGBA", (W, H), (255, 255, 255, int(130 * (1 - lt / .1)))))
    title_box(img)
    if shot != "whisper": captions(img, G["words"], gt)
    return img.convert("RGB").tobytes()

def main():
    tmp = OUT / "tmp"; tmp.mkdir(parents=True, exist_ok=True)
    audio, scenes, words, total = build_audio(tmp)
    (OUT / "script.txt").write_text("\n".join(l[0] for l in LINES), encoding="utf-8")
    if "--stills" in sys.argv:
        init(scenes, words)
        for idx, (shot, t0, t1) in enumerate(scenes):
            for fr in ((.1, .3, .55, .9) if shot == "hook" else (.7,)):
                Image.frombytes("RGB", (W, H), frame(int((t0 + (t1 - t0) * fr) * FPS))).save(tmp / f"still-{idx:02d}-{shot}-{int(fr * 100)}.jpg", quality=80)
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
