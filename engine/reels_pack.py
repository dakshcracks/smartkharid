"""Five more Hinglish 18+ explainer reels in the v5 style (outlined cartoon, sunlight, cast
shadows, snap-zoom hook, gaali every line, two subtle jokes, whispered "link bio mein hai").

  python engine/reels_pack.py [--stills] [slug ...]   # -> reels-v2/<nnn>-<slug>/reel.mp4
"""
import math, random, struct, subprocess, sys, wave, asyncio
from multiprocessing import Pool
from pathlib import Path
from PIL import Image, ImageDraw
sys.path.insert(0, str(Path(__file__).parent))
from hindi_reel import ffmpeg, read_wav, glow_text, glow_lines, wavepts, ease, lerp, F
from reel_v4 import _synth, beat, sfx, grad, phone
from reel_v5 import guy, place, sun_beams, sky_metro, soft_whisper, TRIM, INK, OL

ROOT = Path(__file__).resolve().parent.parent
W, H, FPS = 1080, 1920, 30
HANDLE = "@SMARTKHARID.OFFICIAL"
RED, CYAN, YEL, WHITE, GREEN = (255, 50, 70), (0, 220, 255), (255, 200, 0), (255, 255, 255), (60, 235, 120)
from gemini_voice import gemini_segs
VOICES = {"powerbank": "Achernar", "watch": "Despina", "airfryer": "Achernar", "phone120": "Despina", "mixer": "Achernar"}

WHISPER = ("Link... bio mein hai.", "लिंक... बायो में है।", [("whisper", {})])

# Each reel: title, cuss words, product card (from data/catalog.json), lines (roman, devanagari, [(shot, params)]).
REELS = {
"powerbank": dict(n="006", title="Power bank ka ASLI mAh kitna?",
    cuss={"chutiye", "behenchod", "saali", "gadhe", "bhosdike", "madarchod", "lavde", "gaandu"},
    card=("Ambrane Stylo", "20000 mAh · 20W", "₹1,199"), prop="powerbank",
    lines=[
        ("Abe chutiye, bees hazaar mAh ka power bank phone sirf teen baar charge kyun karta hai?",
         "अबे चूतिये, बीस हज़ार एम ए एच का पावर बैंक फ़ोन सिर्फ़ तीन बार चार्ज क्यों करता है?", [("hook", dict(bg="metro", label="20000 mAh"))]),
        ("Behenchod, andar ki cells teen point saat volt pe chalti hain.",
         "बहनचोद, अंदर की सेल्स तीन पॉइंट सात वोल्ट पे चलती हैं।", [("cells", {})]),
        ("Phone ko paanch volt chahiye, toh chip voltage badhati hai aur bijli garmi mein udd jaati hai, saali.",
         "फ़ोन को पाँच वोल्ट चाहिए, तो चिप वोल्टेज बढ़ाती है और बिजली गर्मी में उड़ जाती है, साली।", [("boost", {})]),
        ("Hisaab laga, gadhe. Bees hazaar se asli mein milta hai lagbhag saadhe barah hazaar.",
         "हिसाब लगा, गधे। बीस हज़ार से असली में मिलता है लगभग साढ़े बारह हज़ार।", [("math", dict(a="20000 mAh", b="≈ 12,500 mAh"))]),
        ("Dabbe pe bees, haath mein barah. Bilkul tere bas paanch minute mein aa raha hoon jaisa, bhosdike.",
         "डब्बे पे बीस, हाथ में बारह। बिल्कुल तेरे बस पाँच मिनट में आ रहा हूँ जैसा, भोसड़ीके।", [("chat", dict(msgs=[("kahan hai?", .1), ("bas 5 min", .6)], stamp="1 ghanta baad..."))]),
        ("Isliye phone ki battery ka kam se kam teen guna le, madarchod.",
         "इसलिए फ़ोन की बैटरी का कम से कम तीन गुना ले, मादरचोद।", [("bars", dict(items=[("PHONE", "5000", .25), ("BANK", "20000", .95)]))]),
        ("Aur bees watt se kam liya, toh phone kal subah tak charge hoga, lavde.",
         "और बीस वाट से कम लिया, तो फ़ोन कल सुबह तक चार्ज होगा, लवड़े।", [("bars", dict(items=[("10W", "3 ghante", .9), ("20W", "1.5 ghante", .45)]))]),
        ("Dabbe ke number pe bharosa mat kar, ye bhi tere resume jaisa badha chadha ke likhte hain, gaandu.",
         "डब्बे के नंबर पे भरोसा मत कर, ये भी तेरे रिज़्यूमे जैसा बढ़ा चढ़ा के लिखते हैं, गांडू।", [("resume", {})]),
        ("Pandrah sau ke andar sabse tagde power banks ki list bana di hai, gadhe.",
         "पंद्रह सौ के अंदर सबसे तगड़े पावर बैंक्स की लिस्ट बना दी है, गधे।", [("product", {})]),
        WHISPER]),
"watch": dict(n="007", title="Watch DHADKAN kaise naapti hai?",
    cuss={"bhosdike", "chutiye", "saala", "behenchod", "gaandu", "madarchod", "lavde", "gadhe"},
    card=("CMF Watch Pro", "AMOLED · 13 din battery", "₹2,999"), prop="watch",
    lines=[
        ("Abe bhosdike, ye watch tere dil ki dhadkan kaise gin leti hai? Bataati hoon.",
         "अबे भोसड़ीके, ये वॉच तेरे दिल की धड़कन कैसे गिन लेती है? बताती हूँ।", [("hook", dict(bg="room", label="72 BPM"))]),
        ("Watch ke peeche ye hari light dekhi hai, chutiye? Ye teri skin ke andar jaati hai.",
         "वॉच के पीछे ये हरी लाइट देखी है, चूतिये? ये तेरी स्किन के अंदर जाती है।", [("skin", dict(pulse=False))]),
        ("Khoon hari light kha jaata hai, saala. Jitna zyada khoon, utni kam light wapas aati hai.",
         "खून हरी लाइट खा जाता है, साला। जितना ज़्यादा खून, उतनी कम लाइट वापस आती है।", [("skin", dict(pulse=True))]),
        ("Har dhadkan pe nas mein khoon badhta hai, toh light upar neeche hoti hai, behenchod.",
         "हर धड़कन पे नस में खून बढ़ता है, तो लाइट ऊपर नीचे होती है, बहनचोद।", [("pulse", {})]),
        ("Teri dhadkan bhi aise hi badhti hai, jab woh typing dikhaati hai aur phir kuch nahi bhejti, gaandu.",
         "तेरी धड़कन भी ऐसे ही बढ़ती है, जब वो टाइपिंग दिखाती है और फिर कुछ नहीं भेजती, गांडू।", [("chat", dict(msgs=[("hey", .1)], typing=True))]),
        ("Ek minute ki lehrein gin ke watch bolti hai, bahattar BPM, madarchod.",
         "एक मिनट की लहरें गिन के वॉच बोलती है, बहत्तर बी पी एम, मादरचोद।", [("bigtext", dict(text="72 BPM", sub="1 minute = 72 dhadkan", col=RED))]),
        ("Chaubees ghante tera dil sunti hai. Itna dhyaan toh tujhpe kabhi kisi ne nahi diya, lavde.",
         "चौबीस घंटे तेरा दिल सुनती है। इतना ध्यान तो तुझपे कभी किसी ने नहीं दिया, लवड़े।", [("lonely", {})]),
        ("AMOLED aur lambi battery wali le, warna roz charger dhoondhega, gadhe.",
         "एमोलेड और लंबी बैटरी वाली ले, वरना रोज़ चार्जर ढूँढेगा, गधे।", [("bars", dict(items=[("LCD", "5 din", .35), ("AMOLED", "13 din", .9)]))]),
        ("Teen hazaar ke andar sabse tagdi watches ki list bana di hai, chutiye.",
         "तीन हज़ार के अंदर सबसे तगड़ी वॉचेस की लिस्ट बना दी है, चूतिये।", [("product", {})]),
        WHISPER]),
"airfryer": dict(n="008", title="Bina TEL ke FRY kaise?",
    cuss={"madarchod", "behenchod", "chutiye", "gaandu", "lavde", "bhosdike", "saale", "gadhe"},
    card=("Faber Digital 6L", "1500W · 6 litre", "₹4,999"), prop="fryer",
    lines=[
        ("Abe madarchod, bina tel ke air fryer crispy aloo kaise bana deta hai? Sun ab.",
         "अबे मादरचोद, बिना तेल के एयर फ्रायर क्रिस्पी आलू कैसे बना देता है? सुन अब।", [("hook", dict(bg="kitchen", label="0 TEL?"))]),
        ("Andar ek heater hai jo hawa ko do sau degree tak garam karta hai, behenchod.",
         "अंदर एक हीटर है जो हवा को दो सौ डिग्री तक गरम करता है, बहनचोद।", [("heater", {})]),
        ("Upar ek pankha us garam hawa ko tez gol gol ghumaata hai, chutiye.",
         "ऊपर एक पंखा उस गरम हवा को तेज़ गोल गोल घुमाता है, चूतिये।", [("swirl", {})]),
        ("Ye hawa aloo ke upar ka paani uda deti hai, aur bahar ki parat sookh ke crispy ban jaati hai, gaandu.",
         "ये हवा आलू के ऊपर का पानी उड़ा देती है, और बाहर की परत सूख के क्रिस्पी बन जाती है, गांडू।", [("crisp", {})]),
        ("Ek chammach tel mein kadhai jaisa swaad. Mehnat zero, result poora. Tere sapno jaisa, lavde.",
         "एक चम्मच तेल में कढ़ाई जैसा स्वाद। मेहनत ज़ीरो, रिज़ल्ट पूरा। तेरे सपनों जैसा, लवड़े।", [("dream", {})]),
        ("Bas basket mat thoons, warna hawa ghoomegi nahi aur aloo geele reh jaayenge, bhosdike.",
         "बस बास्केट मत ठूँस, वरना हवा घूमेगी नहीं और आलू गीले रह जाएँगे, भोसड़ीके।", [("overfill", {})]),
        ("Teri gym membership se zyada calories toh ye bacha deta hai, saale.",
         "तेरी जिम मेंबरशिप से ज़्यादा कैलोरीज़ तो ये बचा देता है, साले।", [("gym", {})]),
        ("Akele ke liye chaar litre kaafi, ghar ke liye chhe litre le, gadhe.",
         "अकेले के लिए चार लीटर काफ़ी, घर के लिए छह लीटर ले, गधे।", [("bars", dict(items=[("AKELA", "4 L", .55), ("GHAR", "6 L", .9)]))]),
        ("Paanch hazaar ke andar best air fryers ki list bana di hai, chutiye.",
         "पाँच हज़ार के अंदर बेस्ट एयर फ्रायर्स की लिस्ट बना दी है, चूतिये।", [("product", {})]),
        WHISPER]),
"phone120": dict(n="009", title="120Hz ka CHAKKAR kya hai?",
    cuss={"chutiye", "behenchod", "madarchod", "gaandu", "lavde", "bhosdike", "gadhe"},
    card=("vivo T4x 5G", "120Hz · 6500 mAh", "₹14,999"), prop="phone",
    lines=[
        ("Abe chutiye, har phone pe likha hota hai ek sau bees hertz, iska matlab kya hai? Bataati hoon.",
         "अबे चूतिये, हर फ़ोन पे लिखा होता है एक सौ बीस हर्ट्ज़, इसका मतलब क्या है? बताती हूँ।", [("hook", dict(bg="room", label="120Hz"))]),
        ("Screen ek second mein kai baar nayi photo banati hai, behenchod. Isko refresh rate kehte hain.",
         "स्क्रीन एक सेकंड में कई बार नई फ़ोटो बनाती है, बहनचोद। इसको रिफ़्रेश रेट कहते हैं।", [("frames", {})]),
        ("Saath hertz matlab ek second mein saath photo. Ek sau bees matlab dugni, madarchod.",
         "साठ हर्ट्ज़ मतलब एक सेकंड में साठ फ़ोटो। एक सौ बीस मतलब दुगनी, मादरचोद।", [("bars", dict(items=[("60Hz", "60 / sec", .45), ("120Hz", "120 / sec", .9)]))]),
        ("Isliye scroll karte waqt sab makkhan jaisa smooth lagta hai, gaandu.",
         "इसलिए स्क्रॉल करते वक़्त सब मक्खन जैसा स्मूथ लगता है, गांडू।", [("scroll", {})]),
        ("Ek second mein ek sau bees baar refresh. Utni baar toh tu din mein uski DP refresh karta hai, lavde.",
         "एक सेकंड में एक सौ बीस बार रिफ़्रेश। उतनी बार तो तू दिन में उसकी डीपी रिफ़्रेश करता है, लवड़े।", [("dp", {})]),
        ("Par ek sau bees hertz battery zyada khaata hai, toh badi battery wala le, bhosdike.",
         "पर एक सौ बीस हर्ट्ज़ बैटरी ज़्यादा खाता है, तो बड़ी बैटरी वाला ले, भोसड़ीके।", [("bars", dict(items=[("5000", "mAh", .6), ("6500", "mAh", .9)]))]),
        ("Kam se kam teri life mein kuch toh smooth chalega, chutiye.",
         "कम से कम तेरी लाइफ़ में कुछ तो स्मूथ चलेगा, चूतिये।", [("smooth", {})]),
        ("Pandrah hazaar ke andar ek sau bees hertz aur badi battery wale phones ki list bana di hai, gadhe.",
         "पंद्रह हज़ार के अंदर एक सौ बीस हर्ट्ज़ और बड़ी बैटरी वाले फ़ोन्स की लिस्ट बना दी है, गधे।", [("product", {})]),
        WHISPER]),
"mixer": dict(n="010", title="Mixer mein WATT ka matlab?",
    cuss={"bhosdike", "chutiye", "behenchod", "madarchod", "lavde", "gaandu", "gadhe"},
    card=("Butterfly Smart", "750W · 4 jars", "₹3,189"), prop="mixer",
    lines=[
        ("Abe bhosdike, mixer pe saat sau pachaas watt likha hai, iska matlab kya hota hai? Chal sun.",
         "अबे भोसड़ीके, मिक्सर पे सात सौ पचास वाट लिखा है, इसका मतलब क्या होता है? चल सुन।", [("hook", dict(bg="kitchen", label="750W"))]),
        ("Watt matlab motor ki taakat, chutiye. Jitna zyada watt, utna zyada zor.",
         "वाट मतलब मोटर की ताक़त, चूतिये। जितना ज़्यादा वाट, उतना ज़्यादा ज़ोर।", [("motor", dict(rpm=1))]),
        ("Jab tu sookha masala ya adrak daalta hai, toh blade pe load aata hai aur motor dheemi padti hai, behenchod.",
         "जब तू सूखा मसाला या अदरक डालता है, तो ब्लेड पे लोड आता है और मोटर धीमी पड़ती है, बहनचोद।", [("motor", dict(rpm=.4, chunks=True))]),
        ("Kam watt wali motor wahin haanf jaati hai aur garam hoke jal jaati hai, madarchod.",
         "कम वाट वाली मोटर वहीं हाँफ जाती है और गरम होके जल जाती है, मादरचोद।", [("smoke", {})]),
        ("Bilkul tere jaisa, do seedhi chadh ke haanfne lagta hai, lavde.",
         "बिल्कुल तेरे जैसा, दो सीढ़ी चढ़ के हाँफने लगता है, लवड़े।", [("stairs", {})]),
        ("Saat sau pachaas watt wali motor load mein bhi speed nahi chhodti, isliye masala ekdum mehin pisata hai, gaandu.",
         "सात सौ पचास वाट वाली मोटर लोड में भी स्पीड नहीं छोड़ती, इसलिए मसाला एकदम महीन पिसता है, गांडू।", [("bars", dict(items=[("500W", "atka", .4), ("750W", "full speed", .9)]))]),
        ("Aur teen chaar jar milte hain, tere group chats jaise, har ek mein wahi bakwaas, chutiye.",
         "और तीन चार जार मिलते हैं, तेरे ग्रुप चैट्स जैसे, हर एक में वही बकवास, चूतिये।", [("jars", {})]),
        ("Chaar hazaar ke andar best mixers ki list bana di hai, gadhe.",
         "चार हज़ार के अंदर बेस्ट मिक्सर्स की लिस्ट बना दी है, गधे।", [("product", {})]),
        WHISPER]),
}

# ------------------------------------------------------------------ props (outlined)
def _o(d, shape, box, fill, w=OL, **kw): getattr(d, shape)(box, fill=fill, outline=INK, width=w, **kw)

def heart_pts(hx, hy, r):
    return [(hx + r * math.sin(a) ** 3, hy - r * (13 * math.cos(a) - 5 * math.cos(2 * a) - 2 * math.cos(3 * a) - math.cos(4 * a)) / 16) for a in [i * math.tau / 40 for i in range(40)]]

def prop(img, kind, cx, cy, s=1.0, t=0.0, label=None):
    d = ImageDraw.Draw(img, "RGBA")
    if kind == "powerbank":
        _o(d, "rounded_rectangle", (cx - 150 * s, cy - 260 * s, cx + 150 * s, cy + 260 * s), (30, 90, 200), radius=40 * s)
        d.rounded_rectangle((cx + 20 * s, cy - 250 * s, cx + 140 * s, cy + 250 * s), 34 * s, fill=(22, 70, 160))
        for i in range(4): d.ellipse((cx - 70 * s + i * 40 * s, cy + 180 * s, cx - 50 * s + i * 40 * s, cy + 200 * s), fill=GREEN if i < 3 else (60, 80, 110))
        d.text((cx, cy - 40 * s), "20000", font=F(60 * s), fill=WHITE, anchor="mm"); d.text((cx, cy + 30 * s), "mAh", font=F(44 * s, "segoeuib.ttf"), fill=WHITE, anchor="mm")
    elif kind == "watch":
        _o(d, "rounded_rectangle", (cx - 70 * s, cy - 300 * s, cx + 70 * s, cy + 300 * s), (40, 40, 52), radius=30 * s)
        _o(d, "rounded_rectangle", (cx - 150 * s, cy - 170 * s, cx + 150 * s, cy + 170 * s), (30, 30, 36), radius=60 * s)
        d.rounded_rectangle((cx - 124 * s, cy - 144 * s, cx + 124 * s, cy + 144 * s), 46 * s, fill=(8, 8, 12))
        r = 40 * s * (1 + .12 * max(0, math.sin(t * 7.5)) ** 8)
        d.polygon(heart_pts(cx, cy - 30 * s, r), fill=RED)
        d.text((cx, cy + 70 * s), label or "72", font=F(70 * s), fill=WHITE, anchor="mm")
    elif kind == "fryer":
        _o(d, "rounded_rectangle", (cx - 200 * s, cy - 280 * s, cx + 200 * s, cy + 260 * s), (36, 36, 44), radius=90 * s)
        d.rounded_rectangle((cx + 40 * s, cy - 270 * s, cx + 190 * s, cy + 250 * s), 80 * s, fill=(26, 26, 32))
        _o(d, "rounded_rectangle", (cx - 150 * s, cy - 200 * s, cx + 150 * s, cy - 110 * s), (20, 20, 24), radius=20 * s)
        d.text((cx, cy - 155 * s), "200°C", font=F(44 * s), fill=(255, 120, 40), anchor="mm")
        _o(d, "rounded_rectangle", (cx - 170 * s, cy - 40 * s, cx + 170 * s, cy + 200 * s), (50, 50, 60), radius=40 * s)
        _o(d, "rounded_rectangle", (cx - 60 * s, cy + 60 * s, cx + 60 * s, cy + 110 * s), (90, 90, 100), radius=20 * s)
    elif kind == "phone":
        _o(d, "rounded_rectangle", (cx - 170 * s, cy - 330 * s, cx + 170 * s, cy + 330 * s), (30, 30, 40), radius=50 * s)
        d.rounded_rectangle((cx - 150 * s, cy - 310 * s, cx + 150 * s, cy + 310 * s), 38 * s, fill=(70, 120, 255))
        for i in range(5):
            y = cy - 300 * s + ((i * 120 * s + t * 600 * s) % (520 * s))
            d.rounded_rectangle((cx - 120 * s, y, cx + 120 * s, y + 80 * s), 16 * s, fill=(255, 255, 255, 200))
        if label: d.text((cx, cy), label, font=F(70 * s), fill=WHITE, anchor="mm", stroke_width=max(2, int(6 * s)), stroke_fill=INK)
    elif kind == "mixer":
        _o(d, "polygon", [(cx - 170 * s, cy + 40 * s), (cx + 170 * s, cy + 40 * s), (cx + 210 * s, cy + 300 * s), (cx - 210 * s, cy + 300 * s)], (230, 230, 236))
        d.polygon([(cx + 20 * s, cy + 44 * s), (cx + 166 * s, cy + 44 * s), (cx + 204 * s, cy + 296 * s), (cx + 30 * s, cy + 296 * s)], fill=(200, 200, 210))
        _o(d, "ellipse", (cx - 40 * s, cy + 150 * s, cx + 40 * s, cy + 230 * s), (220, 40, 60))
        _o(d, "polygon", [(cx - 140 * s, cy - 320 * s), (cx + 140 * s, cy - 320 * s), (cx + 110 * s, cy + 40 * s), (cx - 110 * s, cy + 40 * s)], (200, 230, 255, 170))
        _o(d, "rounded_rectangle", (cx - 160 * s, cy - 360 * s, cx + 160 * s, cy - 310 * s), (60, 60, 70), radius=16 * s)
        for i in range(3):
            a = t * 30 + i * 2.1; d.line((cx, cy - 20 * s, cx + 90 * s * math.cos(a), cy - 20 * s + 26 * s * math.sin(a)), fill=(150, 150, 160), width=max(2, int(10 * s)))

_ROOM = {}
def room_bg(kitchen=False):
    if kitchen not in _ROOM:
        img = grad((255, 232, 196), (246, 200, 150)) if not kitchen else grad((232, 246, 250), (200, 226, 236)); d = ImageDraw.Draw(img, "RGBA")
        if kitchen:
            for x in range(0, W, 90): d.line((x, 0, x, 1100), fill=(170, 200, 214), width=3)
            for y in range(0, 1100, 90): d.line((0, y, W, y), fill=(170, 200, 214), width=3)
            d.rectangle((0, 1100, W, H), fill=(120, 80, 50)); _o(d, "rectangle", (-10, 1060, W + 10, 1140), (240, 236, 226))
        else:
            d.rectangle((0, 1180, W, H), fill=(190, 140, 96))
        _o(d, "rectangle", (620, 300, 980, 760), (150, 210, 255)); d.line((800, 300, 800, 760), fill=INK, width=OL); d.line((620, 530, 980, 530), fill=INK, width=OL)
        d.ellipse((880, 330, 960, 410), fill=(255, 236, 150))
        d.polygon([(620, 760), (980, 760), (1080, 1300), (720, 1300)], fill=(255, 226, 150, 80))
        _ROOM[kitchen] = img
    return _ROOM[kitchen].copy()

def screen_panel(img, title):
    d = ImageDraw.Draw(img, "RGBA")
    d.rounded_rectangle((50, 380, 1030, 1240), 50, fill=(12, 18, 36), outline=(70, 90, 140), width=8)
    for x in range(100, 1000, 60): d.line((x, 420, x, 1200), fill=(40, 60, 100, 120), width=2)
    for y in range(420, 1200, 60): d.line((90, y, 990, y), fill=(40, 60, 100, 120), width=2)
    if title: d.text((100, 440), title, font=F(46, "seguibl.ttf"), fill=(140, 170, 230))

# ------------------------------------------------------------------ shots
def draw_shot(img, R, shot, P, lt, gt, dur):
    k = ease(lt / .5); d = ImageDraw.Draw(img, "RGBA")
    if shot == "hook":
        img.alpha_composite(sky_metro(gt) if P["bg"] == "metro" else room_bg(P["bg"] == "kitchen"))
        prop(img, R["prop"], 300, 860, .9, gt, label="120Hz" if R["prop"] == "phone" else None)
        place(img, guy("angry" if lt < dur * .5 else "shock", gt), 720, 1360)
        glow_lines(img, [([(300 + r * math.cos(math.radians(a)), 860 + r * math.sin(math.radians(a))) for a in range(0, 361, 10)], YEL)
                         for r in [320 + ((gt * 200 + i * 90) % 200) for i in range(2)]], 7)
        sun_beams(img)
        if lt > .3: glow_text(img, P["label"], 300, 400, 100, WHITE, glow=RED)
    elif shot == "cells":
        img.alpha_composite(grad((30, 60, 120), (14, 26, 60)))
        for i in range(3):
            x = 220 + i * 320; _o(d, "rounded_rectangle", (x - 90, 520, x + 90, 1080), (40, 200, 120), radius=40)
            d.rounded_rectangle((x - 40, 490, x + 40, 530), 10, fill=(200, 200, 210)); d.text((x, 800), "3.7V", font=F(64), fill=WHITE, anchor="mm", stroke_width=5, stroke_fill=INK)
        sun_beams(img, .5); glow_text(img, "CELLS", 540, 1190, 110, WHITE, glow=GREEN)
    elif shot == "boost":
        img.alpha_composite(grad((40, 30, 60), (18, 12, 30)))
        _o(d, "rounded_rectangle", (90, 640, 390, 900), (40, 200, 120), radius=30); d.text((240, 770), "3.7V", font=F(80), fill=WHITE, anchor="mm")
        _o(d, "rounded_rectangle", (690, 640, 990, 900), (255, 180, 40), radius=30); d.text((840, 770), "5V", font=F(90), fill=INK, anchor="mm")
        glow_lines(img, [([(400, 770), (680, 770)], CYAN), ([(640, 730), (680, 770), (640, 810)], CYAN)], 14)
        for i in range(4):
            p = (gt * .8 + i / 4) % 1; x = 470 + i * 50; y = 640 - p * 340
            glow_lines(img, [(wavepts(x, x + 20, y, 10, 1.5, gt * 6), (255, 120, 40))], 6)
        if lt > .8: glow_text(img, "GARMI = LOSS", 540, 1120, 90, WHITE, glow=(255, 120, 40))
    elif shot == "math":
        img.alpha_composite(grad((255, 214, 64), (255, 150, 40))); sun_beams(img, .7)
        d.text((540, 560), P["a"], font=F(110), fill=INK, anchor="mm")
        if lt > .5: d.line((200, 600, 880, 520), fill=RED, width=22)
        if lt > 1.0: glow_text(img, P["b"], 540, 880, 110 * (.9 + .1 * ease((lt - 1) / .3)), WHITE, glow=(220, 60, 0))
    elif shot == "chat":
        img.alpha_composite(grad((255, 90, 130), (200, 40, 90)))
        phone(img, 540, 820, 1.0, lt, P["msgs"])
        if P.get("typing") and .8 < lt < dur * .75: d.text((310, 545), "typing" + "." * (int(lt * 3) % 4), font=F(40, "segoeuib.ttf"), fill=WHITE)
        if P.get("stamp") and lt > 1.2: glow_text(img, P["stamp"], 540, 1180, 70, WHITE, glow=RED)
    elif shot == "bars":
        img.alpha_composite(grad((24, 28, 60), (10, 12, 30)))
        items = P["items"]; n = len(items)
        for i, (lab, val, h) in enumerate(items):
            x = 540 + (i - (n - 1) / 2) * 340; top, bot = 520, 1150
            _o(d, "rounded_rectangle", (x - 100, top, x + 100, bot), (40, 46, 80), radius=30, w=5)
            fh = (bot - top - 20) * h * ease((lt - i * .35) / .7)
            if fh > 4: d.rounded_rectangle((x - 82, bot - 10 - fh, x + 82, bot - 10), 22, fill=[(255, 90, 90), (40, 230, 140), (255, 180, 40)][i % 3])
            d.text((x, 450), lab, font=F(66), fill=WHITE, anchor="mm")
            if lt > .9 + i * .3: d.text((x, bot + 56), val, font=F(46, "seguibl.ttf"), fill=WHITE, anchor="mm")
    elif shot == "resume":
        img.alpha_composite(grad((240, 244, 248), (214, 224, 236))); sun_beams(img, .8)
        _o(d, "rectangle", (180, 420, 900, 1200), WHITE)
        d.text((540, 500), "RESUME", font=F(70), fill=INK, anchor="mm")
        for i, (a, b) in enumerate([("Excel", "EXPERT"), ("English", "FLUENT"), ("Teamwork", "LEADER")]):
            y = 640 + i * 150; d.text((240, y), a, font=F(48, "segoeuib.ttf"), fill=(80, 80, 90))
            if lt > .3 + i * .3: d.text((860, y), b, font=F(52), fill=RED, anchor="ra")
        if lt > 1.2: glow_text(img, "20000 mAh*", 540, 1250, 90, WHITE, glow=RED)
    elif shot == "skin":
        img.alpha_composite(grad((255, 214, 170), (240, 170, 120)))
        d.rectangle((0, 380, W, 1240), fill=(238, 176, 130)); d.rectangle((0, 760, W, 1240), fill=(214, 140, 100))
        r = 70 + (18 * max(0, math.sin(gt * 7.5)) ** 6 if P["pulse"] else 0)
        _o(d, "ellipse", (300, 980 - r, 780, 980 + r), (200, 30, 50))
        _o(d, "rounded_rectangle", (380, 230, 700, 390), (30, 30, 36), radius=30)
        for x in (470, 610):
            sx = 1 if x > 500 else -1
            glow_lines(img, [([(x, 390), (x + 40 * sx, 900)], GREEN)], 12)
            if P["pulse"]: glow_lines(img, [([(x + 40 * sx, 900), (x + 80 * sx, 420 + 200 * (r - 70) / 18)], (140, 255, 170))], 6)
        glow_text(img, "KHOON" if P["pulse"] else "HARI LIGHT", 540, 1240, 90, WHITE, glow=RED if P["pulse"] else GREEN)
    elif shot == "pulse":
        img.alpha_composite(grad((24, 28, 60), (10, 12, 30))); screen_panel(img, "PULSE")
        pts = []
        for i in range(181):
            ph = (i / 30 - gt * 1.2) % 1
            pts.append((90 + i * 5, 820 - (260 if ph < .04 else -60 if ph < .08 else 0) - 30 * math.sin(ph * math.tau)))
        glow_lines(img, [(pts[:max(2, int(len(pts) * ease(lt / 1.2)))], RED)], 10)
    elif shot == "bigtext":
        img.alpha_composite(grad((40, 10, 20), (16, 4, 8))); sun_beams(img, .5)
        prop(img, "watch", 540, 700, 1.3, gt, label=P["text"].split()[0])
        glow_text(img, P["text"], 540, 1180, 120, WHITE, glow=P["col"]); d.text((540, 1280), P["sub"], font=F(50, "segoeuib.ttf"), fill=(255, 200, 200), anchor="mm")
    elif shot == "lonely":
        img.alpha_composite(room_bg()); place(img, guy("sad", gt), 520, 1380)
        prop(img, "watch", 860, 760, .45, gt)
        for i in range(5):
            p = (gt * .4 + i / 5) % 1
            d.polygon(heart_pts(860 + math.sin(i * 2 + gt) * 60, 600 - p * 300, 24), fill=(255, 80, 120, int(255 * (1 - p))))
        sun_beams(img)
    elif shot == "heater":
        img.alpha_composite(grad((60, 16, 10), (24, 6, 4)))
        for i in range(7): glow_lines(img, [(wavepts(140, 940, 600 + i * 70, 18, 6, gt * 3 + i), (255, 90 + i * 15, 30))], 10)
        glow_text(img, "200°C", 540, 1170, 140, WHITE, glow=(255, 100, 20))
    elif shot == "swirl":
        img.alpha_composite(grad((40, 40, 60), (16, 16, 26)))
        prop(img, "fryer", 540, 900, 1.6, gt)
        lines = []
        for i in range(10):
            a = gt * 4 + i * .63; r = 220 + 40 * math.sin(i)
            lines.append(([(540 + math.cos(a) * r, 860 + math.sin(a) * r * .5), (540 + math.cos(a + .35) * r, 860 + math.sin(a + .35) * r * .5)], (255, 140, 60)))
        glow_lines(img, lines, 10)
        glow_text(img, "GARAM HAWA", 540, 420, 100, WHITE, glow=(255, 120, 40))
    elif shot == "crisp":
        img.alpha_composite(grad((255, 236, 180), (240, 200, 120))); sun_beams(img, .8)
        c = ease(lt / max(1, dur * .8))
        for i in range(9):
            x = 220 + (i % 5) * 150; y = 640 + (i // 5) * 280
            _o(d, "rounded_rectangle", (x - 34, y - 140, x + 34, y + 140), lerp((250, 226, 140), (220, 150, 40), c), radius=20, w=6)
        for i in range(6):
            p = (gt * .9 + i / 6) % 1; x = 260 + i * 120; y = 560 - p * 300
            d.ellipse((x - 20, y - 20, x + 20, y + 20), fill=(220, 240, 255, int(200 * (1 - c) * (1 - p))))
        if lt > dur * .5: glow_text(img, "CRISPY", 540, 1200, 120, WHITE, glow=(255, 150, 20))
    elif shot == "dream":
        img.alpha_composite(room_bg(kitchen=True)); place(img, guy("happy", gt), 600, 1380)
        _o(d, "ellipse", (90, 840, 330, 1000), (250, 250, 250))
        for i in range(6): _o(d, "rounded_rectangle", (130 + i * 30, 800 - (i % 2) * 20, 152 + i * 30, 920), (240, 190, 70), radius=8, w=4)
        if lt > .4: glow_text(img, "MEHNAT 0", 290, 560, 84, WHITE, glow=GREEN)
        if lt > 1.2: glow_text(img, "RESULT 100", 760, 420, 84, WHITE, glow=YEL)
        sun_beams(img)
    elif shot == "overfill":
        img.alpha_composite(grad((255, 236, 180), (240, 200, 120)))
        _o(d, "rounded_rectangle", (230, 700, 850, 1160), (50, 50, 60), radius=50)
        for i in range(22):
            x = 280 + (i * 97) % 520; y = 520 + (i * 53) % 260; _o(d, "rounded_rectangle", (x - 26, y - 90, x + 26, y + 90), (250, 226, 140), radius=14, w=5)
        if lt > .6: glow_lines(img, [([(260, 480), (820, 1100)], RED), ([(820, 480), (260, 1100)], RED)], 26)
    elif shot == "gym":
        img.alpha_composite(room_bg()); place(img, guy("neutral", gt), 720, 1380)
        _o(d, "rounded_rectangle", (100, 760, 460, 980), (255, 120, 40), radius=24)
        d.text((280, 840), "GYM", font=F(70), fill=WHITE, anchor="mm"); d.text((280, 920), "MEMBER", font=F(40, "seguibl.ttf"), fill=WHITE, anchor="mm")
        for i in range(30): x = 110 + (i * 37) % 350; y = 760 + (i * 61) % 220; d.ellipse((x, y, x + 6, y + 6), fill=(120, 100, 90, 180))
        if lt > .6: glow_text(img, "DAYS USED: 2", 290, 600, 64, WHITE, glow=RED)
        sun_beams(img)
    elif shot == "frames":
        img.alpha_composite(grad((24, 28, 60), (10, 12, 30)))
        for i in range(5):
            x = 160 + i * 190; fl = (int(gt * 10) + i) % 5 == 0
            _o(d, "rounded_rectangle", (x - 80, 640 - i * 20, x + 80, 960 - i * 20), (255, 200, 60) if fl else (70, 120, 255), radius=20, w=5)
            d.ellipse((x - 26, 760 - 10 * i, x + 26, 812 - 10 * i), fill=WHITE)
        glow_text(img, "FRAME 1, 2, 3...", 540, 1150, 80, WHITE, glow=CYAN)
    elif shot == "scroll":
        img.alpha_composite(grad((70, 40, 140), (30, 16, 70)))
        for col, hz, x in (((255, 90, 90), 60, 290), (GREEN, 120, 790)):
            _o(d, "rounded_rectangle", (x - 190, 440, x + 190, 1180), (30, 30, 40), radius=40)
            tt = math.floor(gt * 8) / 8 if hz == 60 else gt   # the 60Hz side visibly stutters
            for i in range(6):
                y = 470 + ((i * 130 + tt * 500) % 650); d.rounded_rectangle((x - 160, y, x + 160, y + 100), 16, fill=(255, 255, 255, 210))
            d.text((x, 390), f"{hz}Hz", font=F(70), fill=col, anchor="mm")
        if lt > .8: glow_text(img, "SMOOTH", 790, 1250, 90, WHITE, glow=GREEN)
    elif shot == "dp":
        img.alpha_composite(grad((255, 90, 130), (200, 40, 90)))
        _o(d, "rounded_rectangle", (240, 360, 840, 1240), (30, 30, 40), radius=60); d.rounded_rectangle((264, 384, 816, 1216), 44, fill=(240, 242, 246))
        _o(d, "ellipse", (390, 480, 690, 780), (250, 180, 200)); d.text((540, 840), "Riya", font=F(60), fill=INK, anchor="mm")
        d.text((540, 920), "last seen recently", font=F(36, "segoeuib.ttf"), fill=(120, 120, 130), anchor="mm")
        a = gt * 8; glow_lines(img, [([(540 + 70 * math.cos(a + i * .3), 1060 + 70 * math.sin(a + i * .3)) for i in range(18)], (30, 160, 120))], 12)
        if lt > .8: glow_text(img, "REFRESH x120", 540, 1260, 76, WHITE, glow=RED)
    elif shot == "smooth":
        img.alpha_composite(room_bg()); place(img, guy("happy", gt), 500, 1380)
        prop(img, "phone", 870, 820, .55, gt)
        if lt > .5: glow_text(img, "SMOOTH", 500, 420, 110, WHITE, glow=GREEN)
        sun_beams(img)
    elif shot == "motor":
        img.alpha_composite(grad((24, 28, 60), (10, 12, 30)))
        sp = P["rpm"]; a0 = gt * 40 * sp
        _o(d, "ellipse", (290, 520, 790, 1020), (60, 64, 80))
        for i in range(3):
            a = a0 + i * 2.09; d.line((540, 770, 540 + 220 * math.cos(a), 770 + 220 * math.sin(a)), fill=(200, 200, 214), width=26)
        _o(d, "ellipse", (500, 730, 580, 810), (220, 40, 60))
        if P.get("chunks"):
            for i in range(8): x = 340 + (i * 83) % 400; y = 600 + (i * 71) % 330; _o(d, "polygon", [(x, y), (x + 50, y + 10), (x + 30, y + 50)], (200, 150, 60), w=4)
        glow_text(img, f"{int(18000 * sp):,} RPM", 540, 1200, 96, WHITE, glow=GREEN if sp > .6 else RED)
    elif shot == "smoke":
        img.alpha_composite(grad((60, 60, 70), (20, 20, 26)))
        prop(img, "mixer", 540, 900, 1.3, gt * .1)
        for i in range(8):
            p = (gt * .5 + i / 8) % 1; r = 40 + 120 * p; ox = math.sin(i + gt) * 60
            d.ellipse((540 - r + ox, 1200 - p * 900 - r, 540 + r + ox, 1200 - p * 900 + r), fill=(120, 120, 130, int(200 * (1 - p))))
        glow_text(img, "JAL GAYI", 540, 420, 110, WHITE, glow=RED)
    elif shot == "stairs":
        img.alpha_composite(room_bg())
        for i in range(6): _o(d, "rectangle", (80 + i * 160, 1380 - i * 90, 1080, 1470 - i * 90), (200, 170, 140), w=5)
        place(img, guy("sad", gt), 430, 1300)
        for i in range(3):
            p = (gt * 1.5 + i / 3) % 1; d.ellipse((620 + p * 120, 700 - p * 60, 660 + p * 120, 730 - p * 60), fill=(255, 255, 255, int(220 * (1 - p))))
        if lt > .5: glow_text(img, "SEEDHI #2", 540, 420, 100, WHITE, glow=RED)
        sun_beams(img)
    elif shot == "jars":
        img.alpha_composite(grad((255, 214, 64), (255, 150, 40))); sun_beams(img, .7)
        for i, txt in enumerate(["memes", "memes", "good morning"]):
            x = 230 + i * 310
            _o(d, "polygon", [(x - 110, 560), (x + 110, 560), (x + 85, 1000), (x - 85, 1000)], (200, 230, 255, 200))
            _o(d, "rounded_rectangle", (x - 130, 1000, x + 130, 1100), (220, 220, 230), radius=20)
            if lt > .3 + i * .3:
                _o(d, "rounded_rectangle", (x - 145, 400, x + 145, 490), WHITE, radius=30, w=5)
                d.text((x, 445), txt, font=F(34, "seguibl.ttf"), fill=INK, anchor="mm")
    elif shot == "product":
        img.alpha_composite(grad((255, 230, 60), (255, 170, 30))); sun_beams(img, .7)
        prop(img, R["prop"], 300, 820, .85, gt, label="120Hz" if R["prop"] == "phone" else ("72" if R["prop"] == "watch" else None))
        name, spec, price = R["card"]; y = 560 + 60 * (1 - k)
        _o(d, "rounded_rectangle", (520, y, 1030, y + 400), WHITE, radius=40)
        d.text((775, y + 90), spec, font=F(44), fill=(230, 0, 50), anchor="mm")
        d.text((775, y + 210), price, font=F(110, "seguibl.ttf"), fill=INK, anchor="mm")
        d.text((775, y + 320), name, font=F(44, "segoeuib.ttf"), fill=(90, 90, 100), anchor="mm")
    elif shot == "whisper":
        img.alpha_composite(grad((255, 190, 150), (200, 90, 110))); sun_beams(img, 1.2); phone(img, 540, 820, .9, 0, [])
        _o(d, "rounded_rectangle", (330, 760, 750, 880), (255, 40, 110), radius=60, w=5); d.text((540, 820), "LINK IN BIO", font=F(52), fill=WHITE, anchor="mm")
        if lt > .8: p = ease((lt - .8) / .4); d.ellipse((560 - 30 * p, 840 - 30 * p, 560 + 30 * p, 840 + 30 * p), outline=WHITE, width=6)
        glow_text(img, "link bio mein hai...", 540, 1250, 64, (255, 235, 245), glow=(255, 60, 140))

HOOK_CAM = [(0, 1.0, 540, 960), (.18, 2.1, 300, 860), (.36, 1.0, 540, 960), (.5, 2.3, 720, 900), (.68, 1.4, 560, 760), (.84, 2.6, 720, 980)]

def camera(shot, lt, dur):
    if shot == "hook":
        fr = lt / max(dur, .1); i = max(j for j, kf in enumerate(HOOK_CAM) if kf[0] <= fr)
        prev, before = HOOK_CAM[i], HOOK_CAM[i - 1] if i else HOOK_CAM[i]
        p = ease((fr - prev[0]) * dur / .14)
        return tuple(before[n] + (prev[n] - before[n]) * p for n in (1, 2, 3))
    return 1.0 + .12 * ease(lt / max(.5, dur)) + .1 * (1 - ease(lt / .3)), 540, 900

# ------------------------------------------------------------------ audio
def build_audio(R, tmp, target=50.0):
    sr = 24000; lines = R["lines"]
    voice_name = VOICES.get(R["slug"]) if "slug" in R else None
    if voice_name:
        segs = gemini_segs([l[0] for l in lines], [l[1] for l in lines], voice_name, tmp)
    for rate in (() if voice_name else (10, 14, 18, 22)):
        segs = []
        for i, (roman, dev, shots) in enumerate(lines):
            mp3, wav = tmp / f"l{i}.mp3", tmp / f"l{i}.wav"
            last = i == len(lines) - 1
            ws = asyncio.run(_synth(dev, "-28%" if last else f"+{rate}%", mp3, "-6Hz" if last else "+3Hz"))
            subprocess.run([ffmpeg(), "-y", "-loglevel", "error", "-i", str(mp3), "-af", TRIM, "-ac", "1", "-ar", str(sr), str(wav)], check=True)
            pcm = read_wav(wav)
            if last: pcm = soft_whisper(pcm); ws = [(a + .45, b + .45) for a, b in ws]
            segs.append((pcm, ws))
        total = .15 + sum(len(p) / sr + .1 for p, _ in segs) + .6
        print(f"  {R['n']} rate +{rate}% -> {total:.1f}s")
        if total <= target + 2.5: break
    voice, scenes, words, t = [0] * int(sr * .15), [], [], .15
    for (pcm, ws), (roman, dev, shots) in zip(segs, lines):
        dur = len(pcm) / sr; toks = roman.split()
        for j, tok in enumerate(toks):
            k = min(len(ws) - 1, int(j * len(ws) / len(toks)))
            k2 = min(len(ws) - 1, int((j + 1) * len(ws) / len(toks)) - 1) if j + 1 < len(toks) else len(ws) - 1
            words.append((t + ws[k][0], t + ws[max(k, k2)][1], tok))
        for shot, P in shots: scenes.append((shot, P, t, t + dur + .1))
        voice += pcm + [0] * int(sr * .1); t += dur + .1
    voice += [0] * int(sr * .6)
    bg = beat(len(voice)); wt = scenes[-1][2]
    mix = [v + (bg[k] * .9 if k / sr < wt else 0) for k, v in enumerate(voice)]
    he = scenes[0][3]
    for kind, at in [("whoosh", s[2] - .08) for s in scenes] + [("pop", he * f) for f in (.18, .5, .84)]:
        o = max(0, int(at * sr))
        for k, v in enumerate(sfx(kind)):
            if o + k < len(mix): mix[o + k] += v
    pk = max(abs(v) for v in mix); sc = min(1.0, 31000 / pk)
    mix = [int(v * sc) for v in mix]
    out = tmp / "mix.wav"
    with wave.open(str(out), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes(struct.pack(f"<{len(mix)}h", *mix))
    return out, scenes, words, len(mix) / sr

# ------------------------------------------------------------------ frames
G = {}
def init(slug, scenes, words): G.update(R=REELS[slug], scenes=scenes, words=words)

def title_box(img, title):
    d = ImageDraw.Draw(img); f = F(44, "arialbd.ttf"); w = d.textlength(title, font=f); x0 = (W - w) / 2 - 26
    d.rectangle((x0, 170, x0 + w + 52, 248), fill=(225, 25, 55), outline=WHITE, width=4)
    d.text((W / 2, 209), title, font=f, fill=WHITE, anchor="mm")
    d.text((W - 70, 292), HANDLE, font=F(26, "segoeuib.ttf"), fill=WHITE, anchor="rm", stroke_width=3, stroke_fill=INK)

def captions(img, words, gt, cuss):
    cur = [i for i, w in enumerate(words) if w[0] <= gt < w[1] + .1]
    if not cur: return
    i = cur[-1]; g0 = i - i % 3; grp = words[g0:g0 + 3]
    d = ImageDraw.Draw(img); size = 88
    parts = [w[2].upper().strip(",.?") for w in grp]
    def width(sz): return sum(d.textlength(p, font=F(sz)) for p in parts) + 28 * (len(parts) - 1)
    while width(size) > W - 90: size -= 4
    x = (W - width(size)) / 2
    for p, w in zip(parts, grp):
        d.text((x, 1420), p, font=F(size), fill=YEL if w[2].lower().strip(",.?") in cuss else WHITE, anchor="lm", stroke_width=12, stroke_fill=INK)
        x += d.textlength(p, font=F(size)) + 28

def frame(fi):
    R = G["R"]; gt = fi / FPS
    sc = next((s for s in G["scenes"] if s[2] <= gt < s[3]), G["scenes"][-1] if gt >= G["scenes"][-1][2] else G["scenes"][0])
    shot, P, t0, t1 = sc; lt = max(0.0, gt - t0); dur = t1 - t0
    img = Image.new("RGBA", (W, H), (0, 0, 0, 255)); draw_shot(img, R, shot, P, lt, gt, dur)
    z, fx, fy = camera(shot, lt, dur)
    cur = [w for w in G["words"] if w[0] <= gt < w[1]]
    if cur and cur[-1][2].lower().strip(",.?") in R["cuss"] and shot != "whisper":
        z += .05; fx += random.Random(fi).randint(-16, 16); fy += random.Random(fi + 7).randint(-16, 16)
    cw, ch = W / z, H / z
    x0 = min(max(0, fx - cw / 2), W - cw); y0 = min(max(0, fy - ch / 2), H - ch)
    img = img.crop((int(x0), int(y0), int(x0 + cw), int(y0 + ch))).resize((W, H), Image.BILINEAR)
    if lt < .1: img.alpha_composite(Image.new("RGBA", (W, H), (255, 255, 255, int(130 * (1 - lt / .1)))))
    title_box(img, R["title"])
    if shot != "whisper": captions(img, G["words"], gt, R["cuss"])
    return img.convert("RGB").tobytes()

def render(slug, stills=False):
    R = REELS[slug]; R["slug"] = slug; out = ROOT / "reels-v2" / f"{R['n']}-{slug}"; tmp = out / "tmp"; tmp.mkdir(parents=True, exist_ok=True)
    audio, scenes, words, total = build_audio(R, tmp)
    (out / "script.txt").write_text("\n".join(l[0] for l in R["lines"]), encoding="utf-8")
    if stills:
        init(slug, scenes, words)
        for idx, (shot, P, t0, t1) in enumerate(scenes):
            Image.frombytes("RGB", (W, H), frame(int((t0 + (t1 - t0) * (.35 if shot == "hook" else .7)) * FPS))).save(tmp / f"still-{idx:02d}-{shot}.jpg", quality=80)
        print(f"{slug}: stills | {total:.1f}s"); return
    n = int(total * FPS)
    proc = subprocess.Popen([ffmpeg(), "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                             "-i", str(audio), "-c:v", "libx264", "-preset", "medium", "-crf", "23", "-pix_fmt", "yuv420p",
                             "-c:a", "aac", "-b:a", "160k", "-ar", "48000", "-shortest", "-movflags", "+faststart", str(out / "reel.mp4")], stdin=subprocess.PIPE)
    with Pool(initializer=init, initargs=(slug, scenes, words)) as pool:
        for buf in pool.imap(frame, range(n), chunksize=6): proc.stdin.write(buf)
    proc.stdin.close(); proc.wait()
    print(f"{slug}: {out / 'reel.mp4'} ({total:.1f}s)")

if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    for slug in args or list(REELS):
        render(slug, "--stills" in sys.argv)
