"""Render Pinterest/OG pin images and animated vertical reels.

  python engine/media.py pins            # 1000x1500 JPG per page -> social/images/
  python engine/media.py reels [N]       # N reels (default 150) -> reels/
"""
import sys, os, json, csv, random, subprocess, datetime as dt, textwrap, itertools
from pathlib import Path
from multiprocessing import Pool
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, str(Path(__file__).parent))
import content, build

ROOT = content.ROOT
FD = Path(os.environ.get("FONT_DIR", "C:/Windows/Fonts"))
def F(size, w="b"):
    name = {"b": "seguibl.ttf", "s": "segoeuib.ttf", "r": "segoeui.ttf"}[w]
    try: return ImageFont.truetype(str(FD / name), size)
    except OSError: return ImageFont.truetype("DejaVuSans-Bold.ttf", size)

PALETTES = [((11, 110, 79), (6, 48, 36), (255, 183, 3)), ((33, 37, 92), (12, 14, 40), (255, 107, 107)),
            ((120, 34, 66), (45, 10, 25), (255, 209, 102)), ((20, 20, 24), (40, 40, 48), (60, 207, 145)),
            ((14, 76, 117), (5, 30, 50), (255, 183, 3))]

def gradient(w, h, top, bot):
    g = Image.new("RGB", (1, h))
    for y in range(h):
        t = y / h
        g.putpixel((0, y), tuple(int(top[i] * (1 - t) + bot[i] * t) for i in range(3)))
    return g.resize((w, h))

def wrap(draw, text, font, maxw):
    words, lines, cur = text.split(), [], ""
    for wd in words:
        t = (cur + " " + wd).strip()
        if draw.textlength(t, font=font) <= maxw: cur = t
        else:
            if cur: lines.append(cur)
            cur = wd
    if cur: lines.append(cur)
    return lines

# ------------------------------------------------------------------ pins
def pin(job):
    slug, lines, kind, seed = job
    out = ROOT / "social/images" / f"{slug}.jpg"
    if out.exists(): return
    top, bot, acc = PALETTES[seed % len(PALETTES)]
    W, H = 1000, 1500
    im = gradient(W, H, top, bot); d = ImageDraw.Draw(im)
    d.text((60, 60), "SmartKharid", font=F(42, "s"), fill=acc)
    d.text((60, 112), {"vs": "SPEC SHOWDOWN", "list": "BUYING LIST", "usecase": "BUYING LIST", "guide": "BUYING GUIDE",
                       "product": "SPECS & PRICE", "alternatives": "ALTERNATIVES", "brand": "BRAND GUIDE"}.get(kind, ""), font=F(30, "s"), fill=(220, 220, 220))
    y = 260
    for i, ln in enumerate(lines[:6]):
        size = 92 if i == 0 else (120 if ln == "VS" else 58)
        f = F(size, "b" if i == 0 or ln == "VS" else "s")
        for wl in wrap(d, ln, f, W - 120)[:3]:
            d.text((60, y), wl, font=f, fill=acc if ln == "VS" or ln.startswith("#1") else (255, 255, 255))
            y += int(size * 1.15)
        y += 26
    d.rounded_rectangle((60, H - 200, W - 60, H - 90), 28, fill=acc)
    d.text((W // 2, H - 145), "Full comparison: link in bio", font=F(40, "s"), fill=(17, 17, 17), anchor="mm")
    im = im.resize((1200, 1800), Image.LANCZOS)  # Google Discover needs images >= 1200px wide for large previews
    im.save(out, quality=82, optimize=True)

def make_pins():
    cats, cfg, data, pages = content.build_all()
    pages = build.load_guides(cats) + pages
    (ROOT / "social/images").mkdir(parents=True, exist_ok=True)
    jobs = [(p["slug"], p["image_lines"], p["kind"], i) for i, p in enumerate(pages)]
    with Pool(max(2, os.cpu_count() - 1)) as pool: pool.map(pin, jobs, chunksize=8)
    print("pins:", len(list((ROOT / "social/images").glob("*.jpg"))))

# ------------------------------------------------------------------ reels
W, H, FPS = 1080, 1920, 24
def ease(t): t = max(0.0, min(1.0, t)); return 1 - (1 - t) ** 3

def render_reel(job):
    idx, r = job
    folder = ROOT / "reels" / f"{idx:03d}-{r['slug']}"
    folder.mkdir(parents=True, exist_ok=True)
    out = folder / "reel.mp4"
    (folder / "caption.txt").write_text(r["caption"], encoding="utf-8")
    (folder / "script.txt").write_text(r["script"], encoding="utf-8")
    if out.exists(): return str(out)
    top, bot, acc = PALETTES[idx % len(PALETTES)]
    bg = gradient(W, H, top, bot)
    scenes = r["scenes"]; durs = [s.get("dur", 3.0) for s in scenes]; total = sum(durs)
    nframes = int(total * FPS)
    import imageio_ffmpeg
    ff = imageio_ffmpeg.get_ffmpeg_exe()
    proc = subprocess.Popen([ff, "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                             "-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo", "-shortest",
                             "-c:v", "libx264", "-preset", "veryfast", "-crf", "24", "-pix_fmt", "yuv420p", "-c:a", "aac", "-movflags", "+faststart", str(out)],
                            stdin=subprocess.PIPE)
    big, mid, small, tiny = F(104), F(70, "s"), F(52, "s"), F(40, "r")
    # pre-render each scene's text layer (RGBA) once
    layers = []
    probe = ImageDraw.Draw(Image.new("RGB", (1, 1)))
    for s in scenes:
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
        if s["type"] == "hook":
            y = 620
            for ln in wrap(probe, s["text"], big, W - 140):
                d.text((W // 2, y), ln, font=big, fill=(255, 255, 255), anchor="mm"); y += 124
            if s.get("sub"): d.text((W // 2, y + 40), s["sub"], font=small, fill=acc, anchor="mm")
        elif s["type"] == "item":
            d.rounded_rectangle((70, 520, W - 70, 1420), 48, fill=(255, 255, 255, 240))
            d.text((130, 580), s["rank"], font=F(150), fill=acc + (255,))
            y = 790
            for ln in wrap(probe, s["name"], mid, W - 260)[:3]:
                d.text((130, y), ln, font=mid, fill=(20, 20, 24)); y += 86
            y += 20
            d.text((130, y), s["price"], font=small, fill=(90, 90, 96)); y += 90
            for b in s["bullets"][:3]:
                for ln in wrap(probe, "• " + b, tiny, W - 260)[:2]:
                    d.text((130, y), ln, font=tiny, fill=(40, 40, 46)); y += 54
                y += 8
        elif s["type"] == "vsrow":
            d.text((W // 2, 470), s["label"].upper(), font=small, fill=acc, anchor="mm")
            for j, (nm, val, win) in enumerate(s["cells"]):
                x0 = 70 if j == 0 else W // 2 + 10
                d.rounded_rectangle((x0, 560, x0 + W // 2 - 80, 1240), 40, fill=(255, 255, 255, 245) if win else (255, 255, 255, 120))
                yy = 620
                for ln in wrap(probe, nm, F(44, "s"), W // 2 - 140)[:3]:
                    d.text((x0 + 30, yy), ln, font=F(44, "s"), fill=(30, 30, 34)); yy += 56
                d.text((x0 + (W // 2 - 80) // 2, 1010), val, font=F(84), fill=(20, 20, 24), anchor="mm")
                if win: d.text((x0 + (W // 2 - 80) // 2, 1150), "WINNER", font=F(44, "s"), fill=top, anchor="mm")
        elif s["type"] == "cta":
            y = 700
            for ln in wrap(probe, s["text"], mid, W - 160):
                d.text((W // 2, y), ln, font=mid, fill=(255, 255, 255), anchor="mm"); y += 92
            d.rounded_rectangle((140, y + 60, W - 140, y + 200), 70, fill=acc)
            d.text((W // 2, y + 130), s["button"], font=small, fill=(17, 17, 17), anchor="mm")
        layers.append(lay)
    header = Image.new("RGBA", (W, H), (0, 0, 0, 0)); hd = ImageDraw.Draw(header)
    hd.text((W // 2, 200), "SmartKharid", font=F(54, "s"), fill=acc, anchor="mm")
    hd.text((W // 2, 1720), r["footer"], font=tiny, fill=(230, 230, 230), anchor="mm")
    starts = list(itertools.accumulate([0] + durs[:-1]))
    for f in range(nframes):
        t = f / FPS
        si = max(i for i, st in enumerate(starts) if st <= t)
        lt = t - starts[si]
        frame = bg.copy()
        # slow drifting accent circle for motion
        cx = int(W * 0.8 + 140 * __import__("math").sin(t * 0.9)); cy = int(H * 0.15 + 90 * __import__("math").cos(t * 0.7))
        ImageDraw.Draw(frame).ellipse((cx - 260, cy - 260, cx + 260, cy + 260), fill=tuple(min(255, c + 18) for c in top))
        frame.paste(header, (0, 0), header)
        lay = layers[si]; s = scenes[si]
        p = ease(lt / 0.45)
        if s["type"] == "hook":
            sc = 0.8 + 0.2 * p
            l2 = lay.resize((int(W * sc), int(H * sc)))
            frame.paste(l2, ((W - l2.width) // 2, (H - l2.height) // 2), l2)
        else:
            dx = int((1 - p) * W * 0.9)
            frame.paste(lay, (dx, 0), lay)
        # progress bar
        ImageDraw.Draw(frame).rectangle((0, 0, int(W * (t / total)), 14), fill=acc)
        proc.stdin.write(frame.tobytes())
    proc.stdin.close(); proc.wait()
    return str(out)

HOOKS_LIST = ["Don't buy {cat} under {tier} before watching this", "Top 3 {cat} under {tier}, ranked by specs",
              "Best {cat} under {tier} right now ({month})", "{tier} budget? These are the only 3 {cat} I'd shortlist",
              "Stop overpaying: 3 {cat} under {tier}"]
HOOKS_UC = ["Best {cat} {uc}{tierx}: top 3", "Want {cat} {uc}? Watch this first", "3 {cat} {uc}{tierx} that make sense on paper"]
HOOKS_VS = ["{a} vs {b}: which one should you buy?", "{a} or {b}? The specs decide in 15 seconds", "Don't pick between {a} and {b} until you see this"]

def tags(cat):
    base = {"earbuds": "#earbuds #tws #anc", "smartwatches": "#smartwatch #fitnesstracker", "smartphones": "#smartphone #budgetphone #5gphone",
            "power-banks": "#powerbank #fastcharging", "laptops": "#laptop #studentlaptop #collegelife", "bluetooth-speakers": "#bluetoothspeaker #speaker",
            "air-fryers": "#airfryer #kitchengadgets #healthycooking", "mixer-grinders": "#mixergrinder #kitchenappliances", "action-cameras": "#actioncamera #vlogging #motovlog",
            "headphones": "#headphones #noisecancelling"}[cat]
    return base + " #techindia #gadgetsindia #budgetbuys #amazonfinds #techtips"

def plan_reels(n=150):
    cats, cfg, data, pages = content.build_all()
    pages = build.load_guides(cats) + pages
    build.make_schedule(pages, cfg)
    C = {c.slug: c for c in cats}
    reels = []
    def bullets(cat, p):
        pros, _ = cat.strengths(p)
        specs = [f"{s['label']}: {content.fmt(s, p['specs'].get(s['key']))}" for s in cat.specs if p["specs"].get(s["key"]) is not None][:2]
        return specs + [f"Best for {p['best_for']}"]
    for k, p in enumerate([p for p in pages if p["kind"] in ("list", "usecase")]):
        cat = C[p["category"]]
        items = [cat.by_id[i] for i in p["products"][:3]]
        tier = p["slug"].split("-under-")[-1] if "-under-" in p["slug"] else None
        tierx = f" under {content.inr(int(tier))}" if tier else ""
        if p["kind"] == "list":
            hook = HOOKS_LIST[k % len(HOOKS_LIST)].format(cat=cat.lname, tier=content.inr(int(tier)), month=cfg["month_label"])
        else:
            uc = p["title"].replace(f"Best {cat.name} ", "").split(" Under")[0].split(" (")[0]
            hook = HOOKS_UC[k % len(HOOKS_UC)].format(cat=cat.lname, uc=uc.lower(), tierx=tierx)
        scenes = [{"type": "hook", "text": hook, "sub": "Specs compared, no hype", "dur": 2.6}]
        for rank, it in zip(["#3", "#2", "#1"], list(reversed(items))):
            scenes.append({"type": "item", "rank": rank, "name": it["name"], "price": f"Around {content.inr(it['price'])}", "bullets": bullets(cat, it), "dur": 3.0})
        scenes.append({"type": "cta", "text": "Full ranked list with prices and comparison table", "button": "Link in bio", "dur": 2.6})
        cap = (f"{hook}\n\n" + "\n".join(f"{r} {it['name']} (~{content.inr(it['price'])}): {it['best_for']}" for r, it in zip(["🥇", "🥈", "🥉"], items))
               + f"\n\nFull list + comparison table → link in bio ({p['title']})\nPrices change daily, so check the live price before buying.\n#ad Affiliate links in bio.\n\n" + tags(cat.slug))
        script = f"HOOK: {hook}\n" + "\n".join(f"{r}: {it['name']}, around {content.inr(it['price'])}. {it['best_for']}." for r, it in zip(["Number 3", "Number 2", "Number 1"], list(reversed(items)))) + "\nCTA: Full list with all specs is linked in my bio."
        reels.append({"slug": p["slug"], "page_date": p["date"], "scenes": scenes, "caption": cap, "script": script, "footer": "Prices approx. Check live price before buying"})
    # head-to-head reels from the most relevant pairs: close in price, both well ranked
    vs = [p for p in pages if p["kind"] == "vs"]
    def pair_score(p):
        cat = C[p["category"]]; a, b = (cat.by_id[i] for i in p["products"])
        return (a["score"] + b["score"]) - abs(a["price"] - b["price"]) / max(a["price"], b["price"])
    vs.sort(key=pair_score, reverse=True)
    per_cat = {}
    for k, p in enumerate(vs):
        if len(reels) >= n: break
        if per_cat.get(p["category"], 0) >= 9: continue
        per_cat[p["category"]] = per_cat.get(p["category"], 0) + 1
        cat = C[p["category"]]; a, b = (cat.by_id[i] for i in p["products"])
        hook = HOOKS_VS[k % len(HOOKS_VS)].format(a=a["name"], b=b["name"])
        scenes = [{"type": "hook", "text": hook, "dur": 2.6},
                  {"type": "vsrow", "label": "Price (approx.)", "cells": [(a["name"], content.inr(a["price"]), a["price"] < b["price"]), (b["name"], content.inr(b["price"]), b["price"] < a["price"])], "dur": 2.4}]
        for s in [s for s in cat.specs if s["better"] in ("high", "low", "yes")][:3]:
            w = cat.winner(s["key"], a, b)
            scenes.append({"type": "vsrow", "label": s["label"], "cells": [(a["name"], content.fmt(s, a["specs"].get(s["key"])), w is a), (b["name"], content.fmt(s, b["specs"].get(s["key"])), w is b)], "dur": 2.4})
        win = a if a["score"] >= b["score"] else b; lose = b if win is a else a
        scenes.append({"type": "cta", "text": f"Specs favour {win['name']}. Pick {lose['name']} for {lose['best_for']}.", "button": "Full comparison in bio", "dur": 3.2})
        cap = (f"{hook}\n\n✅ {win['name']}: wins on specs overall\n👉 {lose['name']}: better for {lose['best_for']}\n\nFull spec-by-spec breakdown → link in bio\n"
               f"Specs as listed by brands. Prices approx., so check before buying.\n#ad Affiliate links in bio.\n\n{tags(cat.slug)}")
        script = f"HOOK: {hook}\nPrice: {a['name']} around {content.inr(a['price'])}, {b['name']} around {content.inr(b['price'])}.\nVerdict: on specs {win['name']} wins; {lose['name']} is better for {lose['best_for']}.\nCTA: Full comparison linked in bio."
        reels.append({"slug": p["slug"], "page_date": p["date"], "scenes": scenes, "caption": cap, "script": script, "footer": "Specs as listed by brands"})
    reels = reels[:n]
    # schedule: 2 reels/day, never before the linked article is live
    start = dt.date.fromisoformat(cfg["start_date"]); counts = {}
    reels.sort(key=lambda r: r["page_date"])
    for r in reels:
        d = max(start, dt.date.fromisoformat(r["page_date"]))
        while counts.get(d, 0) >= 2: d += dt.timedelta(days=1)
        counts[d] = counts.get(d, 0) + 1; r["post_date"] = d.isoformat()
    return reels, cfg

def make_reels(n=150):
    reels, cfg = plan_reels(n)
    (ROOT / "reels").mkdir(exist_ok=True)
    with open(ROOT / "reels/schedule.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(["post_date", "folder", "article_url", "caption"])
        for i, r in enumerate(reels, 1):
            w.writerow([r["post_date"], f"{i:03d}-{r['slug']}", f"{cfg['site_url']}/{r['slug']}/", r["caption"]])
    with Pool(max(2, (os.cpu_count() or 4) - 1)) as pool:
        for k, out in enumerate(pool.imap_unordered(render_reel, list(enumerate(reels, 1))), 1):
            if k % 10 == 0: print("rendered", k, flush=True)
    print("reels done:", len(reels))

if __name__ == "__main__":
    if sys.argv[1] == "pins": make_pins()
    elif sys.argv[1] == "reels": make_reels(int(sys.argv[2]) if len(sys.argv) > 2 else 150)
    elif sys.argv[1] == "one":
        reels, _ = plan_reels(); print(render_reel((int(sys.argv[2]), reels[int(sys.argv[2]) - 1])))
