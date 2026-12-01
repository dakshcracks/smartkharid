"""Ten more Hinglish 18+ explainer reels (#7-#16) in the reels_pack style.

Adds props (laptop, speaker, headphones, camera, earbuds) and explainer shots on top of
reels_pack, then reuses its renderer.

  python engine/reels_pack2.py [--stills] [slug ...]   # -> reels-v2/<nnn>-<slug>/reel.mp4
  SK_DRYRUN=1 python engine/reels_pack2.py --stills     # visuals only, silent timing, no voice quota
"""
import math, os, sys
from pathlib import Path
from PIL import ImageDraw
sys.path.insert(0, str(Path(__file__).parent))
import reels_pack as rp
from reels_pack import _o, prop as base_prop, room_bg, screen_panel, heart_pts, WHISPER, RED, CYAN, YEL, WHITE, GREEN, W, H
from hindi_reel import glow_text, glow_lines, wavepts, ease, lerp, F
from reel_v4 import grad, phone
from reel_v5 import guy, place, sun_beams, sky_metro, INK

ORANGE, PINK = (255, 140, 40), (255, 80, 150)

def L(roman, dev, *shots): return (roman, dev, list(shots))

REELS2 = {
"laptopram": dict(n="011", voice="Despina", title="Laptop mein RAM ka KAAM?", prop="laptop", prop_label="16GB",
    cuss={"chutiye", "behenchod", "saala", "madarchod", "gaandu", "bhosdike", "lavde", "gadhe"},
    card=("Acer Aspire Lite", "Ryzen 5 · 16GB · SSD", "₹34,990"), page="best-laptops-under-40000",
    lines=[
        L("Abe chutiye, laptop mein aath GB aur solah GB RAM ka asli farak kya hai? Bataati hoon.",
          "अबे चूतिये, लैपटॉप में आठ जी बी और सोलह जी बी रैम का असली फ़र्क़ क्या है? बताती हूँ।", ("hook", dict(bg="room", label="8GB vs 16GB"))),
        L("RAM teri table hai, behenchod. Jo kaam abhi chal raha hai, woh table pe rakha hota hai.",
          "रैम तेरी टेबल है, बहनचोद। जो काम अभी चल रहा है, वो टेबल पे रखा होता है।", ("desk", dict(size=.9, text="RAM = TABLE"))),
        L("SSD teri almirah hai, saala. Saara saamaan wahan, par nikaalne mein time lagta hai.",
          "एस एस डी तेरी अलमारी है, साला। सारा सामान वहाँ, पर निकालने में टाइम लगता है।", ("compare2", dict(a="RAM", sa="TABLE: TURANT", b="SSD", sb="ALMIRAH: DHEERE"))),
        L("Table chhoti ho toh baar baar almirah se cheez laani padti hai, aur laptop atak jaata hai, madarchod.",
          "टेबल छोटी हो तो बार बार अलमारी से चीज़ लानी पड़ती है, और लैपटॉप अटक जाता है, मादरचोद।", ("desk", dict(size=.45, text="HANG!", fall=True))),
        L("Chrome ke pachaas tab khol ke baitha hai, jaise uski purani chats padh raha ho, gaandu.",
          "क्रोम के पचास टैब खोल के बैठा है, जैसे उसकी पुरानी चैट्स पढ़ रहा हो, गांडू।", ("scene", dict(mood="sad", text="50 TABS", prop="laptop", plabel="2019"))),
        L("Solah GB matlab badi table. Pachaas tab, coding, sab ek saath, bina atke, bhosdike.",
          "सोलह जी बी मतलब बड़ी टेबल। पचास टैब, कोडिंग, सब एक साथ, बिना अटके, भोसड़ीके।", ("bars", dict(items=[("8GB", "atakta", .45), ("16GB", "smooth", .92)]))),
        L("Aur haan, RAM badhane se dimaag nahi badhta, woh tujhe khud lagaana padega, lavde.",
          "और हाँ, रैम बढ़ाने से दिमाग़ नहीं बढ़ता, वो तुझे ख़ुद लगाना पड़ेगा, लवड़े।", ("scene", dict(mood="shock", text="DIMAAG: 0 GB"))),
        L("Ryzen paanch ya i paanch, solah GB aur SSD wala le, gadhe.",
          "राइज़ेन पाँच या आई पाँच, सोलह जी बी और एस एस डी वाला ले, गधे।", ("compare2", dict(a="RYZEN 5", sa="ya i5", b="16GB", sb="+ SSD"))),
        L("Chaalis hazaar ke andar best laptops ki list bana di hai, chutiye.",
          "चालीस हज़ार के अंदर बेस्ट लैपटॉप्स की लिस्ट बना दी है, चूतिये।", ("product", {})),
        WHISPER]),
"speakerip": dict(n="012", voice="Achernar", title="IP67 ka MATLAB kya?", prop="speaker", prop_label="IP67",
    cuss={"bhosdike", "chutiye", "behenchod", "madarchod", "gaandu", "lavde", "saale", "gadhe"},
    card=("Mivi Roam 2", "5W · IP67 · 24 ghante", "₹1,199"), page="best-bluetooth-speakers-under-1500",
    lines=[
        L("Abe bhosdike, speaker pe IP saadsath likha hota hai, iska matlab kya hai? Sun.",
          "अबे भोसड़ीके, स्पीकर पे आई पी सड़सठ लिखा होता है, इसका मतलब क्या है? सुन।", ("hook", dict(bg="room", label="IP67"))),
        L("IP matlab bahar ki cheezon se bachav, chutiye. Pehla number dhool ka, doosra paani ka.",
          "आई पी मतलब बाहर की चीज़ों से बचाव, चूतिये। पहला नंबर धूल का, दूसरा पानी का।", ("compare2", dict(a="6", sa="DHOOL", b="7", sb="PAANI"))),
        L("Chhe matlab dhool ka ek bhi kann andar nahi jaayega, behenchod.",
          "छह मतलब धूल का एक भी कण अंदर नहीं जाएगा, बहनचोद।", ("dust", {})),
        L("Saat matlab ek meter paani mein aadha ghanta pada rahe, phir bhi bajega, madarchod.",
          "सात मतलब एक मीटर पानी में आधा घंटा पड़ा रहे, फिर भी बजेगा, मादरचोद।", ("water", dict(text="1m · 30 MIN"))),
        L("Tu bhi baarish mein usse milne gaya tha. Tu bheeg gaya, woh aayi hi nahi, gaandu.",
          "तू भी बारिश में उससे मिलने गया था। तू भीग गया, वो आई ही नहीं, गांडू।", ("scene", dict(mood="sad", text="NO SHOW", rain=True))),
        L("IPX5 wala sirf chheente jhel sakta hai, pool mein mat daalna, lavde.",
          "आई पी एक्स पाँच वाला सिर्फ़ छींटे झेल सकता है, पूल में मत डालना, लवड़े।", ("bars", dict(items=[("IPX5", "chheente", .45), ("IP67", "dubki", .92)]))),
        L("Paanch watt chhote kamre ke liye kaafi hai, aur chaubees ghante battery, saale.",
          "पाँच वाट छोटे कमरे के लिए काफ़ी है, और चौबीस घंटे बैटरी, साले।", ("compare2", dict(a="5W", sa="KAMRA", b="24H", sb="BATTERY"))),
        L("Chaubees ghante bajega. Itni der toh tujhse kisi ne baat bhi nahi ki, bhosdike.",
          "चौबीस घंटे बजेगा। इतनी देर तो तुझसे किसी ने बात भी नहीं की, भोसड़ीके।", ("scene", dict(mood="sad", text="CALLS: 0", prop="speaker"))),
        L("Pandrah sau ke andar best speakers ki list bana di hai, chutiye.",
          "पंद्रह सौ के अंदर बेस्ट स्पीकर्स की लिस्ट बना दी है, चूतिये।", ("product", {})),
        WHISPER]),
"driver": dict(n="013", voice="Despina", title="Headphone mein AWAAZ kaise?", prop="headphones", prop_label="40mm",
    cuss={"chutiye", "behenchod", "saala", "madarchod", "gaandu", "lavde", "bhosdike", "gadhe"},
    card=("boAt Nirvana 751", "40mm · ANC · 65 ghante", "₹3,999"), page="best-headphones-under-4000",
    lines=[
        L("Abe chutiye, headphone ke andar awaaz banti kaise hai? Chaalis mm driver ka matlab kya? Bataati hoon.",
          "अबे चूतिये, हेडफ़ोन के अंदर आवाज़ बनती कैसे है? चालीस एम एम ड्राइवर का मतलब क्या? बताती हूँ।", ("hook", dict(bg="metro", label="40mm"))),
        L("Andar ek chumbak hai aur uske paas taar ka gola, behenchod.",
          "अंदर एक चुंबक है और उसके पास तार का गोला, बहनचोद।", ("coil", dict(stage=0))),
        L("Gaane ka current taar mein jaata hai, toh gola chumbak se aage peeche dhakka khaata hai, saala.",
          "गाने का करंट तार में जाता है, तो गोला चुंबक से आगे पीछे धक्का खाता है, साला।", ("coil", dict(stage=1))),
        L("Gole se chipka patla parda hawa ko dhakelta hai. Wahi hawa tere kaan tak awaaz banti hai, madarchod.",
          "गोले से चिपका पतला पर्दा हवा को धकेलता है। वही हवा तेरे कान तक आवाज़ बनती है, मादरचोद।", ("coil", dict(stage=2))),
        L("Itne dhakke khaake bhi kaam karta hai. Tujhe ek baar seen pe chhoda toh tu hafte bhar band, gaandu.",
          "इतने धक्के खाके भी काम करता है। तुझे एक बार सीन पे छोड़ा तो तू हफ़्ते भर बंद, गांडू।", ("chat", dict(msgs=[("hi :)", .1)], stamp="Seen 2:14 AM"))),
        L("Chaalis mm matlab bada parda, zyada hawa, zyada bass, lavde.",
          "चालीस एम एम मतलब बड़ा पर्दा, ज़्यादा हवा, ज़्यादा बेस, लवड़े।", ("bars", dict(items=[("30mm", "kam bass", .5), ("40mm", "zyada bass", .92)]))),
        L("ANC ho toh metro ka shor bhi gayab, aur painsath ghante battery, bhosdike.",
          "ए एन सी हो तो मेट्रो का शोर भी ग़ायब, और पैंसठ घंटे बैटरी, भोसड़ीके।", ("compare2", dict(a="ANC", sa="SHOR GAYAB", b="65H", sb="BATTERY"))),
        L("Kaan pe headphone, aankh band. Ab koi nahi poochega tu akela kyun baitha hai, chutiye.",
          "कान पे हेडफ़ोन, आँख बंद। अब कोई नहीं पूछेगा तू अकेला क्यों बैठा है, चूतिये।", ("scene", dict(mood="happy", text="DO NOT DISTURB", bud=True))),
        L("Chaar hazaar ke andar best headphones ki list bana di hai, gadhe.",
          "चार हज़ार के अंदर बेस्ट हेडफ़ोन्स की लिस्ट बना दी है, गधे।", ("product", {})),
        WHISPER]),
"gyro": dict(n="014", voice="Achernar", title="Camera HILTA kyun nahi?", prop="camera", prop_label="4K",
    cuss={"bhosdike", "chutiye", "behenchod", "madarchod", "gaandu", "lavde", "saale"},
    card=("DJI Osmo Action 3", "4K 120fps · 16m paani", "₹22,990"), page="best-action-cameras-under-25000",
    lines=[
        L("Abe bhosdike, cycle pe bhaagte hue bhi action camera ka video makkhan jaisa kaise aata hai? Sun.",
          "अबे भोसड़ीके, साइकिल पे भागते हुए भी एक्शन कैमरा का वीडियो मक्खन जैसा कैसे आता है? सुन।", ("hook", dict(bg="metro", label="NO SHAKE"))),
        L("Andar ek chhota gyro sensor hai, chutiye. Ye har second hazaar baar naapta hai camera kidhar hila.",
          "अंदर एक छोटा जायरो सेंसर है, चूतिये। ये हर सेकंड हज़ार बार नापता है कैमरा किधर हिला।", ("gyrosense", {})),
        L("Camera thoda bada area record karta hai, aur hilne ki ulti taraf frame khisaka deta hai, behenchod.",
          "कैमरा थोड़ा बड़ा एरिया रिकॉर्ड करता है, और हिलने की उल्टी तरफ़ फ़्रेम खिसका देता है, बहनचोद।", ("stab", dict(show="frame"))),
        L("Isko EIS kehte hain. Tu hilta reh, video apni jagah, madarchod.",
          "इसको ई आई एस कहते हैं। तू हिलता रह, वीडियो अपनी जगह, मादरचोद।", ("stab", dict(show="split"))),
        L("Camera hilke bhi seedha ho jaata hai. Tu teen saal baad bhi uski story pe atka hai, gaandu.",
          "कैमरा हिलके भी सीधा हो जाता है। तू तीन साल बाद भी उसकी स्टोरी पे अटका है, गांडू।", ("scene", dict(mood="sad", text="3 SAAL", prop="phone", plabel="STORY"))),
        L("Chaar K matlab zyada detail, aur ek sau bees fps matlab slow motion, lavde.",
          "चार के मतलब ज़्यादा डिटेल, और एक सौ बीस एफ़ पी एस मतलब स्लो मोशन, लवड़े।", ("bars", dict(items=[("30fps", "normal", .35), ("120fps", "slow-mo", .92)]))),
        L("Aur bina cover ke solah meter paani mein utaar sakta hai, saale.",
          "और बिना कवर के सोलह मीटर पानी में उतार सकता है, साले।", ("water", dict(text="16 METER"))),
        L("Itna adventure record karega. Bas Goa wala plan pehle group chat se bahar nikalna chahiye, bhosdike.",
          "इतना एडवेंचर रिकॉर्ड करेगा। बस गोवा वाला प्लान पहले ग्रुप चैट से बाहर निकलना चाहिए, भोसड़ीके।", ("chat", dict(msgs=[("Goa chalein?", .1), ("haan pakka", .6)], stamp="2021 se..."))),
        L("Pachchees hazaar ke andar best action cameras ki list bana di hai, chutiye.",
          "पच्चीस हज़ार के अंदर बेस्ट एक्शन कैमरा की लिस्ट बना दी है, चूतिये।", ("product", {})),
        WHISPER]),
"budsbattery": dict(n="015", voice="Despina", title="60 GHANTE battery ka SACH", prop="earbuds", prop_label="60H",
    cuss={"chutiye", "behenchod", "saala", "madarchod", "gaandu", "lavde", "bhosdike", "gadhe"},
    card=("Boult Z40", "60 ghante · BT 5.3 · IPX5", "₹999"), page="best-earbuds-battery-life",
    lines=[
        L("Abe chutiye, earbuds pe saath ghante battery likha hai, sach mein itna chalta hai? Bataati hoon.",
          "अबे चूतिये, ईयरबड्स पे साठ घंटे बैटरी लिखा है, सच में इतना चलता है? बताती हूँ।", ("hook", dict(bg="metro", label="60 HRS?"))),
        L("Buds ke andar battery chhoti hai, behenchod. Ek baar mein sirf chhe se aath ghante.",
          "बड्स के अंदर बैटरी छोटी है, बहनचोद। एक बार में सिर्फ़ छह से आठ घंटे।", ("case", dict(stage=0))),
        L("Baaki battery case mein hai. Case buds ko baar baar charge karta hai, saala.",
          "बाक़ी बैटरी केस में है। केस बड्स को बार बार चार्ज करता है, साला।", ("case", dict(stage=1))),
        L("Toh saath ghante matlab buds aur case ke saare chakkar mila ke, madarchod.",
          "तो साठ घंटे मतलब बड्स और केस के सारे चक्कर मिला के, मादरचोद।", ("eq", dict(a="8H x 7 CHAKKAR", b="≈ 60 GHANTE"))),
        L("Aath ghante kaam, phir case mein jaake aaraam. Bilkul tere jaisa, gaandu.",
          "आठ घंटे काम, फिर केस में जाके आराम। बिल्कुल तेरे जैसा, गांडू।", ("scene", dict(mood="happy", text="AARAAM MODE"))),
        L("Aur volume full rakhega toh battery jaldi khatam, lavde.",
          "और वॉल्यूम फ़ुल रखेगा तो बैटरी जल्दी ख़त्म, लवड़े।", ("bars", dict(items=[("50%", "8 ghante", .9), ("100%", "5 ghante", .55)]))),
        L("Bluetooth paanch point teen aur IPX5 dekh ke le, paseene mein bhi chalega, bhosdike.",
          "ब्लूटूथ पाँच पॉइंट तीन और आई पी एक्स पाँच देख के ले, पसीने में भी चलेगा, भोसड़ीके।", ("compare2", dict(a="BT 5.3", sa="KAM LAG", b="IPX5", sb="PASEENA OK"))),
        L("Saath ghante gaana. Itna lamba toh tera koi relationship bhi nahi chala, chutiye.",
          "साठ घंटे गाना। इतना लंबा तो तेरा कोई रिलेशनशिप भी नहीं चला, चूतिये।", ("scene", dict(mood="sad", text="RECORD: 3 DIN", bud=True))),
        L("Lambi battery wale best earbuds ki list bana di hai, gadhe.",
          "लंबी बैटरी वाले बेस्ट ईयरबड्स की लिस्ट बना दी है, गधे।", ("product", {})),
        WHISPER]),
"fastcharge": dict(n="016", voice="Achernar", title="FAST charging ka JAADU?", prop="phone", prop_label="80W",
    cuss={"bhosdike", "chutiye", "behenchod", "madarchod", "gaandu", "lavde", "gadhe"},
    card=("OnePlus Nord CE4 Lite", "80W · 5500 mAh", "₹16,999"), page="best-smartphones-fast-charging",
    lines=[
        L("Abe bhosdike, assi watt charger phone ko aadhe ghante mein kaise bhar deta hai? Sun.",
          "अबे भोसड़ीके, अस्सी वाट चार्जर फ़ोन को आधे घंटे में कैसे भर देता है? सुन।", ("hook", dict(bg="room", label="80W"))),
        L("Watt matlab volt guna current, chutiye. Zyada watt matlab ek saath zyada bijli.",
          "वाट मतलब वोल्ट गुणा करंट, चूतिये। ज़्यादा वाट मतलब एक साथ ज़्यादा बिजली।", ("eq", dict(a="WATT = VOLT x AMP", b="ZYADA BIJLI"))),
        L("Phone ki battery ke andar do hisse hote hain, behenchod, taaki dono saath mein jaldi bharein.",
          "फ़ोन की बैटरी के अंदर दो हिस्से होते हैं, बहनचोद, ताकि दोनों साथ में जल्दी भरें।", ("volts", dict(stage=0))),
        L("Pehle assi percent bahut tez bharta hai, phir aakhri bees dheere, taaki battery na phoole, madarchod.",
          "पहले अस्सी परसेंट बहुत तेज़ भरता है, फिर आख़िरी बीस धीरे, ताकि बैटरी न फूले, मादरचोद।", ("volts", dict(stage=1))),
        L("Shuruaat mein full josh, end mein dheere. Bilkul teri New Year resolution jaisa, gaandu.",
          "शुरुआत में फ़ुल जोश, एंड में धीरे। बिल्कुल तेरी न्यू ईयर रेज़ोल्यूशन जैसा, गांडू।", ("scene", dict(mood="sad", text="JOSH: 5 DIN"))),
        L("Isliye wahi charger use kar jo phone ke saath aaya, warna speed aadhi, lavde.",
          "इसलिए वही चार्जर यूज़ कर जो फ़ोन के साथ आया, वरना स्पीड आधी, लवड़े।", ("bars", dict(items=[("SASTA", "aadhi speed", .42), ("ORIGINAL", "full speed", .92)]))),
        L("Garmi battery ki dushman hai, charging pe game mat khel, bhosdike.",
          "गर्मी बैटरी की दुश्मन है, चार्जिंग पे गेम मत खेल, भोसड़ीके।", ("zoom", dict(text="GARAM = KHARAB", col=RED, plabel="HOT"))),
        L("Phone pachchees minute mein full. Tera reply aane mein usse zyada lagta hai, chutiye.",
          "फ़ोन पच्चीस मिनट में फ़ुल। तेरा रिप्लाई आने में उससे ज़्यादा लगता है, चूतिये।", ("chat", dict(msgs=[("hi", .1)], stamp="reply: kal..."))),
        L("Fast charging wale best phones ki list bana di hai, gadhe.",
          "फ़ास्ट चार्जिंग वाले बेस्ट फ़ोन्स की लिस्ट बना दी है, गधे।", ("product", {})),
        WHISPER]),
"gps": dict(n="017", voice="Despina", title="Watch ko RASTA kaise pata?", prop="watch", prop_label="5.2",
    cuss={"chutiye", "behenchod", "saala", "madarchod", "gaandu", "lavde", "bhosdike", "gadhe"},
    card=("Redmi Watch 5 Lite", "GPS · AMOLED · 18 din", "₹3,999"), page="best-smartwatches-running-gps",
    lines=[
        L("Abe chutiye, bina phone ke watch kaise jaanti hai tu kitna bhaaga? Bataati hoon.",
          "अबे चूतिये, बिना फ़ोन के वॉच कैसे जानती है तू कितना भागा? बताती हूँ।", ("hook", dict(bg="metro", label="5.2 KM"))),
        L("Aasmaan mein bees se zyada GPS satellite ghoom rahe hain, behenchod.",
          "आसमान में बीस से ज़्यादा जी पी एस सैटेलाइट घूम रहे हैं, बहनचोद।", ("sats", dict(stage=0))),
        L("Har satellite time bhejta hai. Signal aane mein kitni der lagi, usse doori pata chalti hai, saala.",
          "हर सैटेलाइट टाइम भेजता है। सिग्नल आने में कितनी देर लगी, उससे दूरी पता चलती है, साला।", ("sats", dict(stage=1))),
        L("Chaar satellite ki doori mila ke watch teri jagah pakad leti hai, madarchod.",
          "चार सैटेलाइट की दूरी मिला के वॉच तेरी जगह पकड़ लेती है, मादरचोद।", ("sats", dict(stage=2))),
        L("Satellite tujhe har second dhoondh leta hai. Woh tujhe ek baar bhi nahi dhoondhti, gaandu.",
          "सैटेलाइट तुझे हर सेकंड ढूँढ लेता है। वो तुझे एक बार भी नहीं ढूँढती, गांडू।", ("scene", dict(mood="sad", text="LOCATION: AKELA"))),
        L("Phone ghar pe chhod, phir bhi run ka poora naksha watch mein, lavde.",
          "फ़ोन घर पे छोड़, फिर भी रन का पूरा नक्शा वॉच में, लवड़े।", ("route", {})),
        L("Aur atharah din battery, paanch ATM paani mein bhi chalegi, bhosdike.",
          "और अठारह दिन बैटरी, पाँच ए टी एम पानी में भी चलेगी, भोसड़ीके।", ("compare2", dict(a="18 DIN", sa="BATTERY", b="5 ATM", sb="PAANI OK"))),
        L("Watch roz bolti hai das hazaar kadam. Tu toh fridge tak hi jaata hai, chutiye.",
          "वॉच रोज़ बोलती है दस हज़ार क़दम। तू तो फ़्रिज तक ही जाता है, चूतिये।", ("scene", dict(mood="neutral", text="KADAM: 212", kitchen=True))),
        L("GPS wali best running watches ki list bana di hai, gadhe.",
          "जी पी एस वाली बेस्ट रनिंग वॉचेस की लिस्ट बना दी है, गधे।", ("product", {})),
        WHISPER]),
"pd": dict(n="018", voice="Achernar", title="Power bank LAPTOP kaise chalaye?", prop="powerbank", prop_label=None,
    cuss={"bhosdike", "chutiye", "behenchod", "madarchod", "gaandu", "lavde", "gadhe"},
    card=("Xiaomi 5i 67W", "20000 mAh · laptop bhi", "₹3,499"), page="best-power-banks-fast-charging",
    lines=[
        L("Abe bhosdike, chhota sa power bank laptop kaise charge kar deta hai? Sun.",
          "अबे भोसड़ीके, छोटा सा पावर बैंक लैपटॉप कैसे चार्ज कर देता है? सुन।", ("hook", dict(bg="metro", label="67W"))),
        L("Normal USB sirf paanch volt deta hai, chutiye. Laptop ke liye ye kuch bhi nahi.",
          "नॉर्मल यू एस बी सिर्फ़ पाँच वोल्ट देता है, चूतिये। लैपटॉप के लिए ये कुछ भी नहीं।", ("bars", dict(items=[("USB", "5V", .22), ("LAPTOP", "20V", .92)]))),
        L("Fast charging mein power bank aur device pehle baat karte hain, behenchod. Isko PD kehte hain.",
          "फ़ास्ट चार्जिंग में पावर बैंक और डिवाइस पहले बात करते हैं, बहनचोद। इसको पी डी कहते हैं।", ("talk", dict(stage=0))),
        L("Laptop bolta hai mujhe bees volt chahiye, power bank bolta hai le, madarchod.",
          "लैपटॉप बोलता है मुझे बीस वोल्ट चाहिए, पावर बैंक बोलता है ले, मादरचोद।", ("talk", dict(stage=1))),
        L("Do machine ek second mein deal kar leti hain. Tu teen mahine se hi bhejne ka soch raha hai, gaandu.",
          "दो मशीन एक सेकंड में डील कर लेती हैं। तू तीन महीने से हाय भेजने का सोच रहा है, गांडू।", ("chat", dict(msgs=[], typing=True, stamp="DRAFT: hi"))),
        L("Isliye laptop ke liye kam se kam pachpan saath watt wala le, lavde.",
          "इसलिए लैपटॉप के लिए कम से कम पचपन साठ वाट वाला ले, लवड़े।", ("bars", dict(items=[("20W", "phone", .3), ("67W", "laptop", .92)]))),
        L("Built-in cable ho toh alag taar ki jhanjhat khatam, bhosdike.",
          "बिल्ट इन केबल हो तो अलग तार की झंझट ख़त्म, भोसड़ीके।", ("zoom", dict(text="CABLE ANDAR", col=GREEN))),
        L("Itni taakat ki laptop chala de. Tujhse toh subah alarm bhi band nahi hota, chutiye.",
          "इतनी ताक़त कि लैपटॉप चला दे। तुझसे तो सुबह अलार्म भी बंद नहीं होता, चूतिये।", ("scene", dict(mood="sad", text="SNOOZE x9", prop="phone", plabel="7:30"))),
        L("Fast charging power banks ki list bana di hai, gadhe.",
          "फ़ास्ट चार्जिंग पावर बैंक्स की लिस्ट बना दी है, गधे।", ("product", {})),
        WHISPER]),
"amoled": dict(n="019", voice="Despina", title="AMOLED aur LCD ka FARAK?", prop="phone", prop_label="AMOLED",
    cuss={"chutiye", "behenchod", "saala", "madarchod", "gaandu", "lavde", "bhosdike", "gadhe"},
    card=("realme P3 5G", "AMOLED · 120Hz · 6000 mAh", "₹15,999"), page="best-smartphones-amoled-display",
    lines=[
        L("Abe chutiye, AMOLED screen LCD se itni sundar kyun dikhti hai? Bataati hoon.",
          "अबे चूतिये, एमोलेड स्क्रीन एल सी डी से इतनी सुंदर क्यों दिखती है? बताती हूँ।", ("hook", dict(bg="room", label="AMOLED"))),
        L("LCD ke peeche ek badi light hamesha jalti rehti hai, behenchod.",
          "एल सी डी के पीछे एक बड़ी लाइट हमेशा जलती रहती है, बहनचोद।", ("pixels", dict(mode="lcd"))),
        L("AMOLED mein har pixel khud jalta hai, aur kaala dikhana ho toh bilkul band, saala.",
          "एमोलेड में हर पिक्सेल ख़ुद जलता है, और काला दिखाना हो तो बिल्कुल बंद, साला।", ("pixels", dict(mode="amoled"))),
        L("Isliye kaala ekdum kaala, aur dark mode mein battery bhi bachti hai, madarchod.",
          "इसलिए काला एकदम काला, और डार्क मोड में बैटरी भी बचती है, मादरचोद।", ("compare2", dict(a="KAALA", sa="ASLI KAALA", b="DARK", sb="BATTERY BACHAT"))),
        L("Pixel band hoke bhi chamakta hai. Tu online hoke bhi kisi ko nahi dikhta, gaandu.",
          "पिक्सेल बंद होके भी चमकता है। तू ऑनलाइन होके भी किसी को नहीं दिखता, गांडू।", ("scene", dict(mood="sad", text="ONLINE · 0 MSG", prop="phone", plabel="0"))),
        L("Dhoop mein bhi saaf dikhti hai, aur colors ekdum chatak, lavde.",
          "धूप में भी साफ़ दिखती है, और कलर्स एकदम चटक, लवड़े।", ("bars", dict(items=[("LCD", "dhundla", .5), ("AMOLED", "chatak", .92)]))),
        L("Ek sau bees hertz aur chhe hazaar mAh bhi mile toh seedha le le, bhosdike.",
          "एक सौ बीस हर्ट्ज़ और छह हज़ार एम ए एच भी मिले तो सीधा ले ले, भोसड़ीके।", ("compare2", dict(a="120Hz", sa="SMOOTH", b="6000", sb="mAh"))),
        L("Itni sundar screen. Bas front camera mat kholna, sach dikh jaayega, chutiye.",
          "इतनी सुंदर स्क्रीन। बस फ़्रंट कैमरा मत खोलना, सच दिख जाएगा, चूतिये।", ("scene", dict(mood="shock", text="FRONT CAMERA", prop="phone", plabel="!"))),
        L("AMOLED wale best phones ki list bana di hai, gadhe.",
          "एमोलेड वाले बेस्ट फ़ोन्स की लिस्ट बना दी है, गधे।", ("product", {})),
        WHISPER]),
"wetgrind": dict(n="020", voice="Achernar", title="Idli ka BATTER kaise pise?", prop="mixer", prop_label=None,
    cuss={"bhosdike", "chutiye", "behenchod", "madarchod", "gaandu", "lavde", "gadhe"},
    card=("Sujata Dynamix", "900W · 3 jars", "₹6,199"), page="best-mixer-grinders-wet-grinding",
    lines=[
        L("Abe bhosdike, idli dosa ka batter pisne mein mixer garam kyun ho jaata hai? Sun.",
          "अबे भोसड़ीके, इडली डोसा का बैटर पिसने में मिक्सर गरम क्यों हो जाता है? सुन।", ("hook", dict(bg="kitchen", label="BATTER"))),
        L("Geela pisna sabse bhaari kaam hai, chutiye. Bhige chawal aur daal blade ko jakad lete hain.",
          "गीला पिसना सबसे भारी काम है, चूतिये। भीगे चावल और दाल ब्लेड को जकड़ लेते हैं।", ("motor", dict(rpm=.45, chunks=True))),
        L("Isliye kam watt wala mixer yahan haanf jaata hai aur garam ho jaata hai, behenchod.",
          "इसलिए कम वाट वाला मिक्सर यहाँ हाँफ जाता है और गरम हो जाता है, बहनचोद।", ("smoke", {})),
        L("Nau sau watt wali motor bina ruke ghoomti hai, aur batter ekdum smooth, madarchod.",
          "नौ सौ वाट वाली मोटर बिना रुके घूमती है, और बैटर एकदम स्मूथ, मादरचोद।", ("motor", dict(rpm=1))),
        L("Batter ko raat bhar khameer uthne de. Woh bhi tujhe aise hi soch ke bataati hoon pe chhodti hai, gaandu.",
          "बैटर को रात भर ख़मीर उठने दे। वो भी तुझे ऐसे ही सोच के बताती हूँ पे छोड़ती है, गांडू।", ("chat", dict(msgs=[("movie chalein?", .1), ("soch ke batati hu", .6)], stamp="3 hafte baad..."))),
        L("Jar mein paani thoda thoda daal, ek saath daalega toh sab bahar, lavde.",
          "जार में पानी थोड़ा थोड़ा डाल, एक साथ डालेगा तो सब बाहर, लवड़े।", ("zoom", dict(text="THODA THODA", col=CYAN))),
        L("Motor ko beech beech mein saans lene de, warna jal jaayegi, bhosdike.",
          "मोटर को बीच बीच में साँस लेने दे, वरना जल जाएगी, भोसड़ीके।", ("compare2", dict(a="30 SEC", sa="CHALA", b="10 SEC", sb="RUK"))),
        L("Motor ko bhi aaraam chahiye. Tu toh bina kaam ke hi thaka hua hai, chutiye.",
          "मोटर को भी आराम चाहिए। तू तो बिना काम के ही थका हुआ है, चूतिये।", ("scene", dict(mood="sad", text="THAKA HUA", kitchen=True))),
        L("Batter ke liye best mixers ki list bana di hai, gadhe.",
          "बैटर के लिए बेस्ट मिक्सर्स की लिस्ट बना दी है, गधे।", ("product", {})),
        WHISPER]),
}

# ------------------------------------------------------------------ new props
def prop(img, kind, cx, cy, s=1.0, t=0.0, label=None):
    d = ImageDraw.Draw(img, "RGBA")
    if kind == "laptop":
        _o(d, "rounded_rectangle", (cx - 230 * s, cy - 230 * s, cx + 230 * s, cy + 60 * s), (40, 44, 56), radius=24 * s)
        d.rounded_rectangle((cx - 205 * s, cy - 205 * s, cx + 205 * s, cy + 35 * s), 12 * s, fill=(70, 120, 255))
        for i in range(4): d.rounded_rectangle((cx - 180 * s, cy - 180 * s + i * 52 * s, cx + (60 + 50 * math.sin(t * 2 + i)) * s, cy - 150 * s + i * 52 * s), 8 * s, fill=(255, 255, 255, 190))
        _o(d, "polygon", [(cx - 270 * s, cy + 60 * s), (cx + 270 * s, cy + 60 * s), (cx + 300 * s, cy + 110 * s), (cx - 300 * s, cy + 110 * s)], (190, 194, 206))
        if label: d.text((cx, cy - 85 * s), label, font=F(70 * s), fill=WHITE, anchor="mm", stroke_width=max(2, int(6 * s)), stroke_fill=INK)
    elif kind == "speaker":
        _o(d, "rounded_rectangle", (cx - 230 * s, cy - 130 * s, cx + 230 * s, cy + 130 * s), (230, 60, 70), radius=110 * s)
        for x in (-110, 110):
            r = 80 * s * (1 + .06 * max(0, math.sin(t * 9 + x)) ** 4)
            _o(d, "ellipse", (cx + x * s - r, cy - r, cx + x * s + r, cy + r), (40, 40, 50))
            d.ellipse((cx + x * s - r * .4, cy - r * .4, cx + x * s + r * .4, cy + r * .4), fill=(90, 90, 104))
        if label: d.text((cx, cy - 175 * s), label, font=F(64 * s), fill=WHITE, anchor="mm", stroke_width=max(2, int(6 * s)), stroke_fill=INK)
    elif kind == "headphones":
        d.arc((cx - 210 * s, cy - 300 * s, cx + 210 * s, cy + 120 * s), 180, 360, fill=INK, width=int(56 * s))
        d.arc((cx - 196 * s, cy - 286 * s, cx + 196 * s, cy + 106 * s), 180, 360, fill=(40, 40, 52), width=int(30 * s))
        for x in (-210, 210):
            _o(d, "rounded_rectangle", (cx + x * s - 80 * s, cy - 120 * s, cx + x * s + 80 * s, cy + 120 * s), (30, 30, 40), radius=60 * s)
            d.rounded_rectangle((cx + x * s - 52 * s, cy - 90 * s, cx + x * s + 52 * s, cy + 90 * s), 40 * s, fill=(230, 60, 70))
        if label: d.text((cx, cy + 20 * s), label, font=F(60 * s), fill=WHITE, anchor="mm", stroke_width=max(2, int(6 * s)), stroke_fill=INK)
    elif kind == "camera":
        _o(d, "rounded_rectangle", (cx - 200 * s, cy - 150 * s, cx + 200 * s, cy + 150 * s), (36, 38, 46), radius=40 * s)
        _o(d, "ellipse", (cx - 20 * s, cy - 110 * s, cx + 180 * s, cy + 90 * s), (20, 20, 26))
        d.ellipse((cx + 30 * s, cy - 60 * s, cx + 130 * s, cy + 40 * s), fill=(40, 90, 200))
        d.ellipse((cx + 60 * s, cy - 40 * s, cx + 90 * s, cy - 10 * s), fill=(220, 240, 255))
        _o(d, "rounded_rectangle", (cx - 170 * s, cy - 110 * s, cx - 50 * s, cy - 40 * s), (255, 60, 60) if int(t * 2) % 2 else (90, 30, 30), radius=12 * s)
        if label: d.text((cx - 110 * s, cy + 60 * s), label, font=F(60 * s), fill=WHITE, anchor="mm", stroke_width=max(2, int(5 * s)), stroke_fill=INK)
    elif kind == "earbuds":
        _o(d, "rounded_rectangle", (cx - 200 * s, cy - 60 * s, cx + 200 * s, cy + 200 * s), (245, 245, 250), radius=110 * s)
        d.line((cx - 190 * s, cy + 40 * s, cx + 190 * s, cy + 40 * s), fill=INK, width=max(2, int(5 * s)))
        for i in range(3): d.ellipse((cx - 50 * s + i * 40 * s, cy + 120 * s, cx - 30 * s + i * 40 * s, cy + 140 * s), fill=GREEN)
        for x in (-110, 110):
            _o(d, "ellipse", (cx + x * s - 60 * s, cy - 230 * s, cx + x * s + 60 * s, cy - 110 * s), (245, 245, 250))
            _o(d, "rounded_rectangle", (cx + x * s - 22 * s, cy - 140 * s, cx + x * s + 22 * s, cy - 40 * s), (245, 245, 250), radius=18 * s)
        if label: d.text((cx, cy + 300 * s), label, font=F(64 * s), fill=WHITE, anchor="mm", stroke_width=max(2, int(6 * s)), stroke_fill=INK)
    else:
        base_prop(img, kind, cx, cy, s, t, label)
        if kind == "powerbank" and label: glow_text(img, label, cx, cy - 330 * s, 70 * s, WHITE, glow=RED)

def _bg(kitchen=False, rain=False):
    img = room_bg(kitchen)
    if rain:
        d = ImageDraw.Draw(img, "RGBA")
        for i in range(70): x = (i * 157) % W; y = (i * 263) % 1300; d.line((x, y, x - 20, y + 60), fill=(120, 160, 220, 160), width=4)
    return img

# ------------------------------------------------------------------ new shots
def draw_shot(img, R, shot, P, lt, gt, dur):
    if "prop_label" not in R and shot not in ("hook", "product"):
        return rp_draw_shot(img, R, shot, P, lt, gt, dur)
    if "prop_label" not in R:
        return rp_draw_shot(img, R, shot, P, lt, gt, dur)
    k = ease(lt / .5); d = ImageDraw.Draw(img, "RGBA")
    if shot == "hook":
        img.alpha_composite(sky_metro(gt) if P["bg"] == "metro" else room_bg(P["bg"] == "kitchen"))
        prop(img, R["prop"], 300, 860, .9, gt, label=R.get("prop_label"))
        place(img, guy("angry" if lt < dur * .5 else "shock", gt), 720, 1360)
        glow_lines(img, [([(300 + r * math.cos(math.radians(a)), 860 + r * math.sin(math.radians(a))) for a in range(0, 361, 10)], YEL)
                         for r in [320 + ((gt * 200 + i * 90) % 200) for i in range(2)]], 7)
        sun_beams(img)
        if lt > .3: glow_text(img, P["label"], 300, 400, 100, WHITE, glow=RED)
    elif shot == "product":
        img.alpha_composite(grad((255, 230, 60), (255, 170, 30))); sun_beams(img, .7)
        prop(img, R["prop"], 300, 820, .8, gt, label=R.get("prop_label"))
        name, spec, price = R["card"]; y = 560 + 60 * (1 - k)
        _o(d, "rounded_rectangle", (520, y, 1030, y + 400), WHITE, radius=40)
        d.text((775, y + 90), spec, font=F(36 if len(spec) > 20 else 44), fill=(230, 0, 50), anchor="mm")
        d.text((775, y + 210), price, font=F(110, "seguibl.ttf"), fill=INK, anchor="mm")
        d.text((775, y + 320), name, font=F(38 if len(name) > 18 else 44, "segoeuib.ttf"), fill=(90, 90, 100), anchor="mm")
    elif shot == "eq":
        img.alpha_composite(grad((255, 214, 64), (255, 150, 40))); sun_beams(img, .7)
        d.text((540, 600), P["a"], font=F(84 if len(P["a"]) > 12 else 110), fill=INK, anchor="mm")
        if lt > .5: glow_lines(img, [([(540, 690), (540, 790)], RED), ([(500, 750), (540, 790), (580, 750)], RED)], 14)
        if lt > .9: glow_text(img, P["b"], 540, 900, 110 * (.9 + .1 * ease((lt - .9) / .3)), WHITE, glow=(220, 60, 0))
    elif shot == "zoom":
        img.alpha_composite(grad((24, 28, 60), (10, 12, 30))); sun_beams(img, .5)
        prop(img, R["prop"], 540, 860, 1.05 + .08 * ease(lt / 1.5), gt, label=P.get("plabel", R.get("prop_label")))
        if lt > .4: glow_text(img, P["text"], 540, 440, 96, WHITE, glow=P.get("col", RED))
    elif shot == "compare2":
        img.alpha_composite(grad((255, 214, 64), (255, 150, 40))); sun_beams(img, .7)
        for i, (big, small, col) in enumerate(((P["a"], P["sa"], (230, 50, 80)), (P["b"], P["sb"], (30, 150, 255)))):
            if lt < .25 + i * .45: continue
            y = 470 + i * 420; p = ease((lt - .25 - i * .45) / .35); x0 = 120 - 400 * (1 - p)
            _o(d, "rounded_rectangle", (x0, y, x0 + 840, y + 330), WHITE, radius=50)
            d.text((x0 + 420, y + 130), big, font=F(120), fill=col, anchor="mm")
            d.text((x0 + 420, y + 255), small, font=F(54, "seguibl.ttf"), fill=INK, anchor="mm")
    elif shot == "scene":
        img.alpha_composite(_bg(P.get("kitchen", False), P.get("rain", False)))
        place(img, guy(P["mood"], gt, bud=P.get("bud", False)), 560 if P.get("prop") else 540, 1380)
        if P.get("prop"): prop(img, P["prop"], 880, 860, .42, gt, label=P.get("plabel"))
        if lt > .35: glow_text(img, P["text"], 540, 420, 92 if len(P["text"]) < 13 else 76, WHITE, glow=RED if P["mood"] in ("sad", "shock") else GREEN)
        sun_beams(img)
    elif shot == "desk":
        img.alpha_composite(room_bg())
        w = 700 * P["size"]; x0 = 540 - w / 2
        _o(d, "rectangle", (x0, 900, x0 + w, 960), (170, 110, 60)); _o(d, "rectangle", (x0 + 30, 960, x0 + 70, 1250), (140, 90, 50)); _o(d, "rectangle", (x0 + w - 70, 960, x0 + w - 30, 1250), (140, 90, 50))
        for i in range(9):
            px = x0 + 40 + (i * 97) % max(60, w - 120); fall = P.get("fall") and i % 3 == 0
            py = 860 - (i % 3) * 26 + (min(320, (lt * 400 - i * 30)) if fall and lt * 400 > i * 30 else 0)
            _o(d, "rectangle", (px, py - 40, px + 80, py), (255, 255, 255) if i % 2 else (255, 230, 160), w=4)
        if lt > .4: glow_text(img, P["text"], 540, 520, 110, WHITE, glow=RED if P.get("fall") else GREEN)
        sun_beams(img)
    elif shot == "dust":
        img.alpha_composite(grad((200, 160, 110), (150, 110, 70)))
        prop(img, "speaker", 540, 900, 1.2, gt)
        for i in range(60):
            p = (gt * .6 + i / 60) % 1; a = i * 2.4; r = 560 - p * 330
            x = 540 + math.cos(a) * r; y = 900 + math.sin(a) * r * .8
            if r > 300: d.ellipse((x - 7, y - 7, x + 7, y + 7), fill=(120, 80, 40, 220))
        d.ellipse((240, 660, 840, 1140), outline=(120, 220, 255), width=10)
        glow_text(img, "DHOOL: 0", 540, 1210, 100, WHITE, glow=CYAN)
    elif shot == "water":
        img.alpha_composite(grad((120, 200, 255), (20, 80, 170)))
        for i in range(8): glow_lines(img, [(wavepts(0, W, 520 + i * 6, 14, 4, gt * 2 + i), (200, 240, 255))], 3)
        prop(img, R["prop"] if R["prop"] in ("speaker", "camera") else "speaker", 540, 950 + 10 * math.sin(gt * 2), 1.0, gt)
        for i in range(10):
            p = (gt * .5 + i / 10) % 1; x = 380 + (i * 61) % 320 + 20 * math.sin(gt + i)
            d.ellipse((x - 14, 1100 - p * 560 - 14, x + 14, 1100 - p * 560 + 14), outline=(230, 250, 255, int(255 * (1 - p))), width=4)
        if lt > .4: glow_text(img, P["text"], 540, 470, 100, WHITE, glow=(0, 120, 255))
    elif shot == "coil":
        img.alpha_composite(grad((24, 28, 60), (10, 12, 30))); st = P["stage"]
        off = 30 * math.sin(gt * 14) if st >= 1 else 0
        _o(d, "rectangle", (180, 720, 400, 1020), (200, 40, 60)); d.text((290, 870), "N S", font=F(60), fill=WHITE, anchor="mm")
        for i in range(7): _o(d, "ellipse", (430 + off + i * 22, 760, 470 + off + i * 22, 980), (230, 150, 50), w=5)
        _o(d, "polygon", [(600 + off, 870), (840 + off, 600), (860 + off, 600), (860 + off, 1140), (840 + off, 1140)], (220, 220, 230, 230))
        if st >= 1: glow_lines(img, [([(120, 1150), (450 + off, 1150), (450 + off, 990)], YEL)], 8)
        if st == 2:
            for i in range(4):
                r = 60 + ((gt * 220 + i * 70) % 280)
                glow_lines(img, [([(880 + r * math.cos(math.radians(a)), 870 + r * math.sin(math.radians(a))) for a in range(-50, 51, 10)], CYAN)], 6)
        glow_text(img, ["CHUMBAK + TAAR", "AAGE PEECHE", "HAWA = AWAAZ"][st], 540, 470, 90, WHITE, glow=[RED, YEL, CYAN][st])
    elif shot == "gyrosense":
        img.alpha_composite(grad((24, 28, 60), (10, 12, 30))); screen_panel(img, "GYRO")
        for j, col in enumerate((RED, GREEN, CYAN)):
            pts = [(90 + i * 5, 640 + j * 190 + 60 * math.sin(i * .21 + gt * (3 + j)) * math.sin(i * .05 + j)) for i in range(181)]
            glow_lines(img, [(pts[:max(2, int(181 * ease(lt / 1)))], col)], 6)
        glow_text(img, "1000x / SEC", 540, 1170, 90, WHITE, glow=GREEN)
    elif shot == "stab":
        img.alpha_composite(grad((90, 170, 255), (40, 110, 210)))
        if P["show"] == "frame":
            sx, sy = 40 * math.sin(gt * 9), 30 * math.cos(gt * 11)
            _o(d, "rectangle", (140 + sx, 520 + sy, 940 + sx, 1220 + sy), (120, 200, 120, 120), w=6)
            d.rectangle((260, 620, 820, 1120), outline=WHITE, width=10)
            place(img, guy("happy", gt), 540, 1120)
            glow_text(img, "CROP + KHISKAO", 540, 420, 86, WHITE, glow=YEL)
        else:
            for x, steady, lab, col in ((290, False, "BINA EIS", RED), (790, True, "EIS ON", GREEN)):
                sx, sy = (0, 0) if steady else (28 * math.sin(gt * 13 + x), 22 * math.cos(gt * 17))
                _o(d, "rounded_rectangle", (x - 210, 560, x + 210, 1160), (30, 30, 40), radius=30)
                d.rectangle((x - 190 + sx, 580 + sy, x + 190 + sx, 1140 + sy), fill=(120, 200, 255))
                d.rectangle((x - 190 + sx, 900 + sy, x + 190 + sx, 1140 + sy), fill=(90, 170, 90))
                _o(d, "ellipse", (x - 40 + sx, 760 + sy, x + 40 + sx, 840 + sy), (255, 220, 100))
                d.text((x, 500), lab, font=F(56), fill=col, anchor="mm", stroke_width=4, stroke_fill=INK)
    elif shot == "case":
        img.alpha_composite(grad((24, 28, 60), (10, 12, 30)))
        prop(img, "earbuds", 540, 860, 1.4, gt)
        if P["stage"] == 1:
            for i in range(5):
                p = (gt * .8 + i / 5) % 1
                glow_lines(img, [([(540 - 154 + 30 * i, 1000 - p * 300), (540 - 144 + 30 * i, 980 - p * 300)], YEL)], 8)
        glow_text(img, "BUDS: 8 GHANTE" if P["stage"] == 0 else "CASE = RECHARGE", 540, 470, 86, WHITE, glow=GREEN if P["stage"] else ORANGE)
    elif shot == "volts":
        img.alpha_composite(grad((24, 28, 60), (10, 12, 30)))
        if P["stage"] == 0:
            for x in (380, 700):
                _o(d, "rounded_rectangle", (x - 130, 560, x + 130, 1140), (40, 46, 80), radius=40)
                f = ease(lt / max(1, dur * .8)); d.rounded_rectangle((x - 110, 1120 - 540 * f, x + 110, 1120), 30, fill=GREEN)
            glow_lines(img, [([(540, 470), (500, 560), (560, 560), (520, 650)], YEL)], 12)
            glow_text(img, "2 HISSE, SAATH MEIN", 540, 1230, 76, WHITE, glow=GREEN)
        else:
            screen_panel(img, "CHARGE %")
            pts = []
            for i in range(101):
                tt = i / 100; v = min(.8, tt * 1.9) + (max(0, tt - .42) * .34 if tt > .42 else 0)
                pts.append((110 + i * 8.6, 1160 - v * 640))
            glow_lines(img, [(pts[:max(2, int(101 * ease(lt / 1.6)))], GREEN)], 10)
            if lt > 1.2: d.text((520, 600), "80% TEZ", font=F(60), fill=GREEN); d.text((760, 470), "DHEERE", font=F(52), fill=ORANGE)
    elif shot == "sats":
        img.alpha_composite(grad((10, 14, 40), (30, 40, 90)))
        for i in range(40): d.ellipse(((i * 211) % W, (i * 97) % 700 + 380, (i * 211) % W + 4, (i * 97) % 700 + 384), fill=(255, 255, 255, 160))
        _o(d, "ellipse", (140, 1180, 940, 1980), (40, 140, 90)); d.ellipse((300, 1260, 560, 1420), fill=(60, 170, 110))
        me = (540, 1200)
        sats = [(180 + 30 * math.sin(gt), 540), (430, 440 + 20 * math.cos(gt)), (680, 470), (900 + 20 * math.sin(gt * .7), 600)]
        for i, (x, y) in enumerate(sats):
            if P["stage"] == 0 and i > 1: continue
            _o(d, "rectangle", (x - 34, y - 22, x + 34, y + 22), (200, 200, 214), w=4); d.rectangle((x - 90, y - 10, x - 40, y + 10), fill=(60, 90, 200)); d.rectangle((x + 40, y - 10, x + 90, y + 10), fill=(60, 90, 200))
            if P["stage"] >= 1:
                p = ((gt * .7 + i * .25) % 1)
                glow_lines(img, [([(x, y), (x + (me[0] - x) * p, y + (me[1] - y) * p)], YEL)], 5)
        if P["stage"] == 2:
            r = 26 + 10 * math.sin(gt * 6); d.ellipse((me[0] - r, me[1] - r, me[0] + r, me[1] + r), fill=RED)
            glow_text(img, "TU YAHAN HAI", 540, 1080, 80, WHITE, glow=RED)
        else: glow_text(img, "20+ SATELLITE" if P["stage"] == 0 else "TIME = DOORI", 540, 1060, 84, WHITE, glow=CYAN)
    elif shot == "route":
        img.alpha_composite(grad((235, 240, 230), (200, 214, 200))); sun_beams(img, .6)
        for x in range(0, W, 120): d.line((x, 380, x, 1300), fill=(255, 255, 255), width=14)
        for y in range(380, 1300, 140): d.line((0, y, W, y), fill=(255, 255, 255), width=14)
        pts = [(160 + i * 7.6 + 60 * math.sin(i * .09), 1180 - i * 6.6 + 80 * math.sin(i * .05)) for i in range(121)]
        glow_lines(img, [(pts[:max(2, int(121 * ease(lt / max(1, dur * .8))))], (255, 60, 90))], 12)
        prop(img, "watch", 870, 560, .45, gt, label="5.2")
        if lt > .8: glow_text(img, "5.2 KM", 360, 470, 100, WHITE, glow=RED)
    elif shot == "talk":
        img.alpha_composite(grad((40, 30, 70), (18, 12, 34)))
        prop(img, "laptop", 300, 900, .6, gt); base_prop(img, "powerbank", 800, 960, .55, gt)
        msgs = [("Mujhe 20V chahiye", 300, 520, CYAN), ("Le! 67W", 800, 640, GREEN)] if P["stage"] else [("Kaun ho tum?", 300, 520, CYAN), ("PD power bank", 800, 640, GREEN)]
        for i, (m, x, y, col) in enumerate([(m, max(260, min(760, x)), y, c) for m, x, y, c in msgs]):
            if lt > .3 + i * .7:
                tw = d.textlength(m, font=F(46)); _o(d, "rounded_rectangle", (x - tw / 2 - 30, y - 50, x + tw / 2 + 30, y + 50), WHITE, radius=40, w=5)
                d.text((x, y), m, font=F(46), fill=INK, anchor="mm")
        glow_lines(img, [([(420, 900), (680, 940)], YEL if int(gt * 4) % 2 else CYAN)], 8)
    elif shot == "pixels":
        img.alpha_composite(grad((24, 28, 60), (10, 12, 30)))
        lcd = P["mode"] == "lcd"
        _o(d, "rounded_rectangle", (190, 500, 890, 1180), (20, 20, 26), radius=40)
        if lcd: d.rounded_rectangle((220, 530, 860, 1150), 24, fill=(255, 250, 220, 120 + int(40 * math.sin(gt * 3))))
        for gy in range(8):
            for gx in range(8):
                x = 250 + gx * 76; y = 560 + gy * 74; on = (gx * 3 + gy * 5) % 7 > 2
                col = ([(255, 60, 70), (60, 230, 120), (60, 120, 255)][(gx + gy) % 3] if on else ((40, 40, 46) if lcd else (0, 0, 0)))
                d.rounded_rectangle((x, y, x + 56, y + 54), 10, fill=col)
        glow_text(img, "BACKLIGHT ON" if lcd else "PIXEL KHUD JALE", 540, 420, 80, WHITE, glow=ORANGE if lcd else GREEN)
    else:
        rp_draw_shot(img, R, shot, P, lt, gt, dur)

rp_draw_shot = rp.draw_shot
rp.draw_shot = draw_shot
rp.prop = prop  # base shots that call prop(R["prop"]) get the new kinds too
for slug, R in REELS2.items():
    rp.REELS[slug] = R; rp.VOICES[slug] = R["voice"]

if os.environ.get("SK_DRYRUN"):
    def _dry(romans, devs, voice, tmp, **kw):
        out = []
        for r in romans:
            n = int(24000 * max(1.2, len(r) * .062)); toks = r.split(); dur = n / 24000
            out.append(([0] * n, [(dur * j / len(toks), dur * (j + 1) / len(toks)) for j in range(len(toks))]))
        return out
    rp.gemini_segs = _dry

if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    for slug in args or list(REELS2):
        rp.render(slug, "--stills" in sys.argv)
