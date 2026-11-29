"""Build the static site into ./public.

  python engine/build.py            # build only pages whose scheduled date <= today
  python engine/build.py --all      # preview everything
  BUILD_DATE=2027-01-15 python engine/build.py   # simulate a future day
"""
import os, sys, json, shutil, datetime as dt, html, itertools
from pathlib import Path
from email.utils import format_datetime
import markdown
sys.path.insert(0, str(Path(__file__).parent))
import content, traffic
from content import e

ROOT = content.ROOT
OUT = ROOT / "public"

def load_guides(cats):
    out = []
    for f in sorted((ROOT / "guides").glob("*.md")):
        head, body = f.read_text(encoding="utf-8").split("\n\n", 1)
        meta = dict(l.split(": ", 1) for l in head.splitlines())
        cat = next(c for c in cats if c.slug == meta["category"])
        htmlbody = markdown.markdown(body, extensions=["extra"])
        out.append(content.page("guide", f"{cat.slug}-buying-guide", meta["title"], meta["desc"], htmlbody, cat, 0,
                                [meta["title"].split(" (")[0], "Buying guide"], []))
    return out

def make_schedule(pages, cfg):
    path = ROOT / "data/schedule.json"
    sched = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    start = dt.date.fromisoformat(cfg["start_date"])
    per = cfg["posts_per_day"]
    new = [p for p in pages if p["slug"] not in sched]
    # order new pages: guides & lists first, then interleave categories so each day is varied
    new.sort(key=lambda p: p["priority"])
    buckets = {}
    for p in new: buckets.setdefault((p["priority"] if p["priority"] < 3 else 3, p["category"]), []).append(p)
    ordered = []
    for pr in sorted({k[0] for k in buckets}):
        lists = [v for k, v in sorted(buckets.items()) if k[0] == pr]
        for group in itertools.zip_longest(*lists):
            ordered += [g for g in group if g]
    used = sorted(sched.values())
    counts = {}
    for d in sched.values(): counts[d] = counts.get(d, 0) + 1
    day = start if not used else max(start, dt.date.fromisoformat(used[-1]))
    for p in ordered:
        while counts.get(day.isoformat(), 0) >= per: day += dt.timedelta(days=1)
        sched[p["slug"]] = day.isoformat(); counts[day.isoformat()] = counts.get(day.isoformat(), 0) + 1
    path.write_text(json.dumps(sched, indent=0), encoding="utf-8")
    for p in pages: p["date"] = sched[p["slug"]]
    return sched

CSS = """
:root{--bg:#fbfaf7;--fg:#1b1b1f;--mut:#5d5f66;--card:#fff;--line:#e6e3dc;--acc:#0b6e4f;--acc2:#ffb703;--win:#e6f4ee}
@media (prefers-color-scheme:dark){:root{--bg:#121214;--fg:#ececf0;--mut:#a3a6ad;--card:#1b1b1f;--line:#2c2c31;--acc:#3ccf91;--acc2:#ffc94d;--win:#163a2c}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--fg);font:17px/1.65 system-ui,-apple-system,Segoe UI,Roboto,sans-serif}
a{color:var(--acc)}header,main,footer{max-width:860px;margin:auto;padding:0 16px}
header{display:flex;flex-wrap:wrap;gap:6px;justify-content:space-between;align-items:center;padding-top:14px;padding-bottom:14px;border-bottom:1px solid var(--line)}
.logo{font-weight:800;font-size:20px;text-decoration:none;color:var(--fg)}.logo span{color:var(--acc)}
nav a{margin-left:12px;font-size:15px;color:var(--mut);text-decoration:none}
h1{font-size:clamp(26px,5vw,36px);line-height:1.2;margin:28px 0 8px}h2{margin-top:36px}
.meta,.disc{color:var(--mut);font-size:14px}.disc{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:10px 14px;margin:14px 0}
.tbl{overflow-x:auto;margin:12px 0}table{border-collapse:collapse;width:100%;font-size:15px;background:var(--card)}
th,td{border:1px solid var(--line);padding:8px 10px;text-align:left;vertical-align:top}th{background:var(--bg)}td.win{background:var(--win);font-weight:600}
.buy{display:inline-block;background:var(--acc2);color:#111;font-weight:700;padding:10px 16px;border-radius:10px;text-decoration:none;margin:6px 8px 6px 0}
.ctas{margin:12px 0}.pick{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:6px 18px 14px;margin:16px 0}
.price{color:var(--mut);font-weight:500;font-size:16px}.pc{display:grid;grid-template-columns:1fr 1fr;gap:12px}@media(max-width:600px){.pc{grid-template-columns:1fr}}
details{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:10px 14px;margin:8px 0}summary{font-weight:600;cursor:pointer}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(240px,1fr));gap:12px;padding:0;list-style:none}
.grid li{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:12px 14px}.grid a{text-decoration:none;font-weight:600}
footer{border-top:1px solid var(--line);margin-top:48px;padding-top:16px;padding-bottom:40px;color:var(--mut);font-size:14px}
"""

def layout(cfg, title, desc, body, url, depth, image=None, date=None, crumbs=""):
    root = "../" * depth
    og = f'<meta property="og:image" content="{e(cfg["site_url"])}/img/{e(image)}.jpg">' if image else ""
    return f"""<!doctype html><html lang="en-IN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(title)}</title><meta name="description" content="{e(desc)}"><link rel="canonical" href="{e(url)}"><meta name="robots" content="max-image-preview:large">
<link rel="icon" href="{root}logo.png"><meta property="og:url" content="{e(url)}"><meta property="og:site_name" content="{e(cfg["site_name"])}"><meta property="og:title" content="{e(title)}"><meta property="og:description" content="{e(desc)}"><meta property="og:type" content="article">{og}
<meta name="twitter:card" content="summary_large_image"><link rel="alternate" type="application/rss+xml" href="{root}rss.xml">
<link rel="stylesheet" href="{root}style.css"></head><body>
<header><a class="logo" href="{root}">Smart<span>Kharid</span></a><nav><a href="{root}categories/">Categories</a><a href="{root}about/">About</a></nav></header>
<main>{crumbs}<h1>{e(title)}</h1>{f'<p class=meta>Updated {e(date)} · Specs checked {e(cfg["month_label"])}</p>' if date else ''}
<p class="disc">We may earn a commission when you buy through links on this page, at no extra cost to you. As an Amazon Associate we earn from qualifying purchases. <a href="{root}disclosure/">How we compare</a>.</p>
{body}
<p class=meta>*Prices are approximate street prices at the time of our last check and change often. Specs are as listed by the brand. Always confirm on the product page before buying.</p>
</main><footer>© {cfg['year']} {e(cfg['site_name'])} · {e(cfg['tagline'])} · <a href="{root}disclosure/">Affiliate disclosure</a> · <a href="{root}privacy/">Privacy</a> · <a href="{root}rss.xml">RSS</a></footer></body></html>"""

STATIC = {
 "about": ("About SmartKharid", "<p>SmartKharid helps Indian shoppers compare gadgets and home appliances on their <b>official specifications</b>, side by side, without the hype. Every comparison shows the exact spec values we used, so you can check our reasoning.</p><p>We don't claim hands-on testing of every product. Our rankings weigh the listed specs against price, and our buying guides explain which specs actually matter. Always read user reviews for build quality and real-world experience.</p>"),
 "disclosure": ("Affiliate Disclosure & How We Compare", "<p>SmartKharid is reader-supported. Some links are affiliate links: if you buy through them, we may earn a small commission at no extra cost to you. As an Amazon Associate we earn from qualifying purchases.</p><h2>How rankings work</h2><p>For each category we collect the brand-listed specs, normalise each spec across all products we track, weight the ones that matter most for that category (for example ANC and battery for earbuds), and include price as a value factor. Missing specs are counted as below average. Rankings are generated the same way for every product, and commissions never affect the order.</p><p>Prices are approximate and change daily, so always check the live price.</p>"),
 "privacy": ("Privacy Policy", "<p>This site does not use accounts or collect personal data directly. Affiliate partners such as Amazon may set cookies when you click an outbound link, to attribute purchases. See their privacy policies for details.</p>"),
}

def build(include_all=False):
    cats, cfg, data, pages = content.build_all()
    pages = load_guides(cats) + pages
    make_schedule(pages, cfg)
    today = dt.date.fromisoformat(os.environ["BUILD_DATE"]) if os.environ.get("BUILD_DATE") else dt.date.today()
    live = [p for p in pages if include_all or dt.date.fromisoformat(p["date"]) <= today]
    if OUT.exists(): shutil.rmtree(OUT)
    OUT.mkdir()
    (OUT / "style.css").write_text(CSS, encoding="utf-8")
    (OUT / ".nojekyll").write_text("")
    key = traffic.indexnow_key(cfg)
    (OUT / f"{key}.txt").write_text(key, encoding="utf-8")
    traffic.write_logo()
    img_src = ROOT / "social/images"
    if img_src.exists():
        (OUT / "img").mkdir()
        for p in live:
            f = img_src / f"{p['slug']}.jpg"
            if f.exists(): shutil.copy(f, OUT / "img" / f.name)
    live_slugs = {p["slug"] for p in live}
    import re
    def prune_links(body):
        # links to pages not yet published become plain text (no 404s while the schedule rolls out)
        return re.sub(r'<a href="\.\./([a-z0-9\-]+)/">(.*?)</a>', lambda m: m.group(0) if m.group(1) in live_slugs else m.group(2), body)
    for p in live:
        d = OUT / p["slug"]; d.mkdir()
        url = f"{cfg['site_url']}/{p['slug']}/"
        crumbs = f'<p class=meta><a href="../">Home</a> › <a href="../categories/#{p["category"]}">{e(p["category_name"])}</a></p>'
        has_img = (img_src / f"{p['slug']}.jpg").exists()
        story = f'<p class=meta>Short on time? <a href="../stories/{p["slug"]}/">See the top picks as a Web Story</a>.</p>' if p["kind"] in ("list", "usecase") and has_img and len(p["products"]) >= 3 else ""
        (d / "index.html").write_text(layout(cfg, p["title"], p["desc"], story + prune_links(p["body"]), url, 1, p["slug"] if has_img else None, p["date"], crumbs), encoding="utf-8")
    stories = traffic.write_stories(cfg, cats, live)
    # reels are served from the site so Instagram / Facebook can fetch them (only those already due)
    if (ROOT / "reels/schedule.csv").exists():
        import csv
        with open(ROOT / "reels/schedule.csv", encoding="utf-8") as f:
            due = [r["folder"] for r in csv.DictReader(f) if r["post_date"] <= today.isoformat()]
        for folder in due:
            src = ROOT / "reels" / folder / "reel.mp4"
            if src.exists(): (OUT / "reels").mkdir(exist_ok=True); shutil.copy(src, OUT / "reels" / f"{folder}.mp4")
    for slug, (t, b) in STATIC.items():
        d = OUT / slug; d.mkdir()
        (d / "index.html").write_text(layout(cfg, t, t, b, f"{cfg['site_url']}/{slug}/", 1), encoding="utf-8")
    # categories hub
    hub = []
    for c in cats:
        items = [p for p in live if p["category"] == c.slug]
        if not items: continue
        order = {"guide": 0, "list": 1, "usecase": 2, "brand": 3, "product": 4, "alternatives": 5, "vs": 6}
        items.sort(key=lambda p: (order[p["kind"]], p["title"]))
        hub.append(f'<h2 id="{c.slug}">{e(c.name)}</h2><ul class=grid>' + "".join(f'<li><a href="../{p["slug"]}/">{e(p["title"])}</a></li>' for p in items) + "</ul>")
    d = OUT / "categories"; d.mkdir()
    (d / "index.html").write_text(layout(cfg, "All categories", "Browse every comparison and buying guide.", "".join(hub), f"{cfg['site_url']}/categories/", 1), encoding="utf-8")
    # home
    latest = sorted(live, key=lambda p: (p["date"], -p["priority"]), reverse=True)[:30]
    featured = [p for p in live if p["kind"] in ("guide", "list")][:20]
    home = (f"<p>{e(cfg['tagline'])}. We line up official specs and prices so you can pick the right gadget in two minutes.</p>"
            "<h2>Top buying guides & lists</h2><ul class=grid>" + "".join(f'<li><a href="{p["slug"]}/">{e(p["title"])}</a></li>' for p in featured) + "</ul>"
            "<h2>Latest</h2><ul class=grid>" + "".join(f'<li><a href="{p["slug"]}/">{e(p["title"])}</a></li>' for p in latest) + "</ul>")
    (OUT / "index.html").write_text(layout(cfg, f"{cfg['site_name']}: Compare gadgets by specs & price", cfg["tagline"], home, cfg["site_url"] + "/", 0).replace('href="../', 'href="'), encoding="utf-8")
    # sitemap, robots, rss
    sm = "".join(f"<url><loc>{cfg['site_url']}/{p['slug']}/</loc><lastmod>{p['date']}</lastmod></url>" for p in live)
    dates = {p["slug"]: p["date"] for p in live}
    sm += "".join(f"<url><loc>{cfg['site_url']}/stories/{s}/</loc><lastmod>{dates[s]}</lastmod></url>" for s in stories)
    (OUT / "sitemap.xml").write_text(f'<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"><url><loc>{cfg["site_url"]}/</loc></url>{sm}</urlset>', encoding="utf-8")
    (OUT / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {cfg['site_url']}/sitemap.xml\n")
    items = []
    for p in latest[:50]:
        pub = format_datetime(dt.datetime.fromisoformat(p["date"] + "T06:00:00+05:30"))
        enc = f'<enclosure url="{cfg["site_url"]}/img/{p["slug"]}.jpg" type="image/jpeg" length="0"/>' if (img_src / f"{p['slug']}.jpg").exists() else ""
        items.append(f"<item><title>{e(p['title'])}</title><link>{cfg['site_url']}/{p['slug']}/</link><guid>{cfg['site_url']}/{p['slug']}/</guid><pubDate>{pub}</pubDate><description>{e(p['desc'])}</description>{enc}</item>")
    (OUT / "rss.xml").write_text(f'<?xml version="1.0" encoding="UTF-8"?><rss version="2.0"><channel><title>{e(cfg["site_name"])}</title><link>{cfg["site_url"]}/</link><description>{e(cfg["tagline"])}</description>{"".join(items)}</channel></rss>', encoding="utf-8")
    (OUT / "today.json").write_text(json.dumps([{"title": p["title"], "url": f"{cfg['site_url']}/{p['slug']}/", "kind": p["kind"], "date": p["date"], "slug": p["slug"], "desc": p["desc"]} for p in live if p["date"] == today.isoformat()], ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"built {len(live)}/{len(pages)} pages + {len(stories)} web stories (today={today}) -> {OUT}")
    return pages, live

if __name__ == "__main__":
    build("--all" in sys.argv)
