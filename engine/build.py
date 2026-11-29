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

# Archivo (variable, 400-900) is self-hosted from assets/fonts; files from Google Fonts, SIL Open Font License
FONT_FILES = ["archivo-latin.woff2", "archivo-latin-ext.woff2"]

CSS = r"""
@font-face{font-family:Archivo;font-style:normal;font-weight:400 900;font-display:swap;src:url(fonts/archivo-latin.woff2) format("woff2");unicode-range:U+0000-00FF,U+0131,U+0152-0153,U+02BB-02BC,U+02C6,U+02DA,U+02DC,U+0304,U+0308,U+0329,U+2000-206F,U+20AC,U+2122,U+2191,U+2193,U+2212,U+2215,U+FEFF,U+FFFD}
@font-face{font-family:Archivo;font-style:normal;font-weight:400 900;font-display:swap;src:url(fonts/archivo-latin-ext.woff2) format("woff2");unicode-range:U+0100-02BA,U+02BD-02C5,U+02C7-02CC,U+02CE-02D7,U+02DD-02FF,U+1E00-1E9F,U+20A0-20AB,U+20AD-20C4,U+2113,U+A720-A7FF}
@font-face{font-family:"Archivo Fallback";src:local("Arial");size-adjust:104%;ascent-override:88%;descent-override:21%}
:root{--ground:#fff;--ink:#111;--mut:#4a4d55;--red:#e4002b;--grid:#c9d3e6;--rule:#111;--hair:#d9dce3;--slab:#111;--slab-ink:#fff;--slab-mut:#b9bcc4;--slab-red:#e4002b;--btn:#e4002b;--btn-h:#b80023;
--f:Archivo,"Archivo Fallback","Helvetica Neue",Arial,sans-serif;--w:1080px;--g:24px;--plus:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 16 16'%3E%3Cpath d='M8 2v12M2 8h12' stroke='%23000' stroke-width='2.4'/%3E%3C/svg%3E");--minus:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 16 16'%3E%3Cpath d='M2 8h12' stroke='%23000' stroke-width='2.4'/%3E%3C/svg%3E")}
@media (prefers-color-scheme:dark){:root{--ground:#0d0e10;--ink:#f1f1f3;--mut:#a6a9b1;--red:#ff2d4f;--grid:#1f2633;--rule:#f1f1f3;--hair:#2a2d34;--slab:#f1f1f3;--slab-ink:#0d0e10;--slab-mut:#4a4d55;--slab-red:#c8002a;--btn:#c8002a;--btn-h:#a30022}}
*{box-sizing:border-box}
html{-webkit-text-size-adjust:100%;scrollbar-color:var(--ink) var(--ground)}
body{margin:0;background:var(--ground);color:var(--ink);font:400 17px/1.6 var(--f);font-feature-settings:"tnum" 1,"lnum" 1}
::selection{background:var(--red);color:#fff}
a{color:var(--ink);text-decoration-color:var(--red);text-decoration-thickness:2px;text-underline-offset:3px}
a:hover{color:var(--red)}
:focus-visible{outline:3px solid var(--red);outline-offset:2px}
.wrap{max-width:var(--w);margin:0 auto;padding:0 16px}
/* masthead */
.mast{border-bottom:2px solid var(--rule)}
.mast .wrap{display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:4px 16px;min-height:56px;padding-top:8px;padding-bottom:8px}
.wm{font:900 clamp(16px,4.8vw,19px)/1 var(--f);letter-spacing:.06em;text-decoration:none;color:var(--ink)}
.wm b{color:var(--red);font-weight:900}
.mast nav{display:flex;gap:16px}.mast nav a{font-weight:600;font-size:15px;text-decoration:none}
/* opener: the construction grid, the figure, the title */
.opener{background-color:var(--ground);background-image:linear-gradient(var(--grid) 1px,transparent 1px),linear-gradient(90deg,var(--grid) 1px,transparent 1px);background-size:var(--g) var(--g);background-position:calc(max(0px,(100vw - var(--w)) / 2) + 16px) 0;border-bottom:2px solid var(--rule)}
.opener .wrap{padding-top:24px;padding-bottom:24px}
.crumb{font-size:14px;line-height:24px;font-weight:600;margin:0 0 12px;color:var(--mut)}.crumb a{color:var(--mut);text-decoration:none}.crumb a:hover{color:var(--red)}
.fig{display:block;font:900 clamp(64px,23vw,168px)/.86 var(--f);letter-spacing:-.04em;color:var(--red);margin:0 0 12px;white-space:nowrap}
.fig.long{font-size:clamp(44px,13vw,104px);white-space:normal;line-height:.9}
h1{font:900 clamp(27px,6.4vw,46px)/1.08 var(--f);letter-spacing:-.02em;margin:0;max-width:24ch;text-wrap:balance}
.opener h1{background:var(--ground);display:inline;box-decoration-break:clone;-webkit-box-decoration-break:clone;padding:0 6px 0 0}
.meta{font-size:14px;line-height:24px;color:var(--mut);margin:12px 0 0}
.disc{font-size:13.5px;line-height:24px;color:var(--mut);margin:12px 0 0;max-width:68ch}
.opener .meta,.opener .disc{background:var(--ground);display:table;padding-right:6px}
/* reading column */
main .col{padding-top:8px;padding-bottom:40px}
.col>p,.col>ul,.col>ol,.col li,.say p{max-width:68ch}
h2{font:900 clamp(23px,4.6vw,30px)/1.15 var(--f);letter-spacing:-.015em;margin:44px 0 12px;padding-top:12px;border-top:2px solid var(--rule)}
h3{font:800 20px/1.25 var(--f);margin:28px 0 6px}
ul{padding-left:20px}li{margin:4px 0}li::marker{color:var(--red)}
/* #1 verdict slab */
.verdict{display:grid;grid-template-columns:auto 1fr;gap:0 18px;background:var(--slab);color:var(--slab-ink);padding:18px 18px 20px;margin:20px 0 8px}
.v-rank{font:900 clamp(64px,18vw,112px)/.8 var(--f);color:var(--slab-red);letter-spacing:-.04em}
.v-name{font:900 clamp(22px,5vw,30px)/1.12 var(--f);margin:0;padding:0;border:0;color:var(--slab-ink)}
.v-price{font:900 24px/1 var(--f);margin:8px 0 0}.v-price span{font:600 12px var(--f);color:var(--slab-mut);margin-left:6px;letter-spacing:.04em}
.v-why{font-size:15.5px;line-height:1.5;color:var(--slab-mut);margin:10px 0 0}
.verdict .buy{margin-top:14px}@media(max-width:620px){.verdict{grid-template-columns:1fr;gap:6px}.verdict .buy{display:flex;width:100%;margin-right:0}}
/* buttons */
.buy{display:inline-flex;align-items:center;justify-content:space-between;gap:14px;background:var(--btn);color:#fff;font:800 16px/1 var(--f);padding:14px 16px;text-decoration:none;min-height:48px;margin:6px 8px 6px 0;transition:background .15s ease-out}
.buy:hover{background:var(--btn-h);color:#fff}.buy svg{flex:none}
.ctas{display:flex;flex-wrap:wrap}
.ranks{list-style:none;padding:0;margin:0 0 8px;max-width:none!important}.ranks li{max-width:none!important;margin:0;border-bottom:1px solid var(--hair)}
.ranks a{display:grid;grid-template-columns:2.2ch 1fr auto;gap:12px;align-items:baseline;padding:10px 0;text-decoration:none}
.r-n{font:900 22px/1 var(--f);color:var(--red)}.r-name{font-weight:600}.r-p{font-weight:900;white-space:nowrap}
.budgets{list-style:none;padding:0;margin:0 0 12px;display:grid;font-size:clamp(34px,9vw,56px);grid-template-columns:repeat(auto-fill,minmax(4.4em,1fr));gap:0 24px}
.budgets li{margin:0;line-height:1}.budgets a{display:block;text-decoration:none;padding:6px 0 12px}
.budgets .b-fig{display:block;font:900 1em/1 var(--f);letter-spacing:-.03em;color:var(--red)}
.budgets .b-cat{display:inline-block;font-weight:600;font-size:15px;line-height:24px;margin-top:4px;background:var(--ground);padding-right:6px}
.budgets a:hover .b-cat{color:var(--red)}
/* vs quick verdict */
.say{border-top:6px solid var(--red);padding:14px 0 2px;margin:20px 0 0}.say p{margin:0 0 10px}
/* ranked picks */
.pick{border-top:2px solid var(--rule);padding:14px 0 18px;margin:0}
.pk-head{display:grid;grid-template-columns:auto 1fr auto;gap:14px;align-items:baseline}
.pk-n{font:900 44px/.8 var(--f);color:var(--red);letter-spacing:-.04em;min-width:1.1ch}
.pk-head h3{margin:0}.price{font:900 19px var(--f);white-space:nowrap}
.pc{display:grid;grid-template-columns:1fr 1fr;gap:0 28px}.pc b{display:block;font-size:13px;letter-spacing:.08em;text-transform:uppercase;margin-top:10px}
.pc ul{margin:4px 0 0}
.more{font-weight:600;font-size:15px}
@media(max-width:620px){.pc{grid-template-columns:1fr}}@media(max-width:400px){.pk-head{grid-template-columns:auto 1fr}.pk-head .price{grid-column:2}}
/* tables: ruled, tabular, winner marked */
.tbl{overflow-x:auto;margin:14px 0 6px;-webkit-overflow-scrolling:touch;border-top:2px solid var(--rule);border-bottom:2px solid var(--rule);padding:4px 0}
table{border-collapse:collapse;width:100%;font-size:15px;min-width:480px}
th,td{padding:10px 14px 10px 0;text-align:left;vertical-align:top;border-bottom:1px solid var(--hair)}td{white-space:nowrap}thead th{min-width:7.5em}
thead th{font-weight:900;font-size:14px;border-bottom:2px solid var(--rule)}
tbody td:first-child{font-weight:600;color:var(--mut);white-space:nowrap;position:sticky;left:0;background:var(--ground)}
td.win{font-weight:900}td.win::before{content:"";display:inline-block;width:.62em;height:.62em;background:var(--red);margin-right:6px;vertical-align:.02em}
tbody tr:last-child td{border-bottom:0}
/* faq */
details{border-top:1px solid var(--hair);padding:12px 0}details:last-of-type{border-bottom:1px solid var(--hair)}
summary{font-weight:800;cursor:pointer;list-style:none;display:flex;justify-content:space-between;gap:12px}
summary::-webkit-details-marker{display:none}summary::after{content:"";flex:none;width:16px;height:16px;margin-top:4px;background:var(--red);-webkit-mask:var(--plus) center/contain no-repeat;mask:var(--plus) center/contain no-repeat}
details[open] summary::after{-webkit-mask-image:var(--minus);mask-image:var(--minus)}details p{margin:8px 0 0;max-width:68ch}
/* index lists (home, hub) */
.idx{list-style:none;padding:0;margin:0;display:grid;grid-template-columns:repeat(auto-fill,minmax(300px,1fr));column-gap:28px}
.idx li{margin:0;border-top:1px solid var(--hair)}
.idx a{display:flex;justify-content:space-between;gap:12px;padding:12px 0;text-decoration:none;font-weight:600;line-height:1.35}
.idx a::after{content:"";flex:none;width:16px;height:16px;margin-top:3px;background:var(--red);-webkit-mask:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 18 18'%3E%3Cpath d='M3 9h11M10 4.5 14.5 9 10 13.5' fill='none' stroke='%23000' stroke-width='2.4'/%3E%3C/svg%3E") center/contain no-repeat;mask:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 18 18'%3E%3Cpath d='M3 9h11M10 4.5 14.5 9 10 13.5' fill='none' stroke='%23000' stroke-width='2.4'/%3E%3C/svg%3E") center/contain no-repeat}
.cat-n{color:var(--red);margin-right:10px}
.note{font-size:13.5px;color:var(--mut);margin-top:36px;max-width:68ch}
/* footer */
footer{background:var(--slab);color:var(--slab-mut);font-size:14px}
footer .wrap{padding-top:22px;padding-bottom:40px;display:flex;flex-wrap:wrap;gap:8px 20px;align-items:baseline}
footer a{color:var(--slab-ink)}footer .wm{color:var(--slab-ink);margin-right:auto}footer .wm b{color:var(--slab-red)}
"""

def figure(p, cats):
    """The opener's defining figure: the budget, the price, VS."""
    import re as _re
    from content import inr
    m = _re.search(r"-under-(\d+)$", p["slug"])
    if p["kind"] in ("list", "usecase") and m: return inr(int(m.group(1))), False
    cat = next((c for c in cats if c.slug == p["category"]), None)
    if p["kind"] == "vs": return "VS", False
    if p["kind"] == "product" and cat: return "~" + inr(cat.by_id[p["products"][0]]["price"]), False
    if p["kind"] == "usecase": return f"Top {len(p['products'])}", False
    if p["kind"] == "brand": return p["title"].split(" ")[1], True
    if p["kind"] == "alternatives": return f"{len(p['products']) - 1} options", True
    if p["kind"] == "guide": return "How to choose", True
    return None, False

def layout(cfg, title, desc, body, url, depth, image=None, date=None, crumbs="", fig=None, long=False, h1=None, board="", meta=None):
    root = "../" * depth
    og = f'<meta property="og:image" content="{e(cfg["site_url"])}/img/{e(image)}.jpg">' if image else ""
    figh = f'<span class="fig{" long" if long else ""}" aria-hidden="true">{e(fig)}</span>' if fig else ""
    name = e(cfg["site_name"]); wm = name.replace("Kharid", "<b>Kharid</b>") if "Kharid" in name else name
    return f"""<!doctype html><html lang="en-IN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(title)}</title><meta name="description" content="{e(desc)}"><link rel="canonical" href="{e(url)}"><meta name="robots" content="max-image-preview:large">
<meta name="theme-color" content="#111111"><link rel="icon" href="{root}logo.png"><meta property="og:url" content="{e(url)}"><meta property="og:site_name" content="{name}"><meta property="og:title" content="{e(title)}"><meta property="og:description" content="{e(desc)}"><meta property="og:type" content="article">{og}
<meta name="twitter:card" content="summary_large_image"><link rel="alternate" type="application/rss+xml" href="{root}rss.xml">
<link rel="preload" href="{root}fonts/archivo-latin.woff2" as="font" type="font/woff2" crossorigin><link rel="preload" href="{root}fonts/archivo-latin-ext.woff2" as="font" type="font/woff2" crossorigin><link rel="stylesheet" href="{root}style.css"></head><body>
<header class="mast"><div class="wrap"><a class="wm" href="{root}">{wm.upper().replace("<B>", "<b>").replace("</B>", "</b>")}</a><nav><a href="{root}categories/">Categories</a><a href="{root}about/">About</a></nav></div></header>
<main><section class="opener"><div class="wrap">{crumbs}{figh}{board}<h1>{e(h1 or title)}</h1>
{f'<p class=meta>Updated {e(dt.date.fromisoformat(date).strftime("%d %b %Y").lstrip("0"))} · Specs checked {e(cfg["month_label"])}</p>' if date else (f'<p class=meta>{e(meta)}</p>' if meta else '')}<p class="disc">We may earn a commission when you buy through our links, at no extra cost to you. Rankings never change for it. <a href="{root}disclosure/">How we compare</a></p></div></section>
<div class="wrap col">{body}
<p class="note">*Prices are approximate street prices from our last check and change often. Specs are as listed by the brand. Always confirm on the product page before buying.</p></div></main>
<footer><div class="wrap"><span class="wm">{wm.upper().replace("<B>", "<b>").replace("</B>", "</b>")}</span><span>{e(cfg['tagline'])} · © {cfg['year']}</span><a href="{root}disclosure/">Affiliate disclosure</a><a href="{root}privacy/">Privacy</a><a href="{root}rss.xml">RSS</a></div></footer></body></html>"""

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
    (OUT / "fonts").mkdir()
    for f in FONT_FILES: shutil.copy(ROOT / "assets/fonts" / f, OUT / "fonts" / f)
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
        crumbs = f'<p class=crumb><a href="../">Home</a> / <a href="../categories/#{p["category"]}">{e(p["category_name"])}</a></p>'
        has_img = (img_src / f"{p['slug']}.jpg").exists()
        story = f'<p class=meta>Short on time? <a href="../stories/{p["slug"]}/">Tap through the top picks as a Web Story</a>.</p>' if p["kind"] in ("list", "usecase") and has_img and len(p["products"]) >= 3 else ""
        fig, long = figure(p, cats)
        (d / "index.html").write_text(layout(cfg, p["title"], p["desc"], prune_links(p["body"]) + story, url, 1, p["slug"] if has_img else None, p["date"], crumbs, fig, long), encoding="utf-8")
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
        hub.append(f'<h2 id="{c.slug}">{e(c.name)} <span class=cat-n>{len(items)}</span></h2><ul class=idx>' + "".join(f'<li><a href="../{p["slug"]}/">{e(p["title"])}</a></li>' for p in items) + "</ul>")
    d = OUT / "categories"; d.mkdir()
    (d / "index.html").write_text(layout(cfg, "All comparisons and buying guides by category", "Browse every comparison and buying guide.", "".join(hub), f"{cfg['site_url']}/categories/", 1, fig=str(len(live)), h1="comparisons and buying guides, by category", crumbs='<p class=crumb><a href="../">Home</a></p>'), encoding="utf-8")
    # home
    latest = sorted(live, key=lambda p: (p["date"], -p["priority"]), reverse=True)[:30]
    nprod = sum(len(c.products) for c in cats)
    blocks = []
    for c in cats:
        top = [p for p in live if p["category"] == c.slug and p["kind"] in ("guide", "list")]
        top.sort(key=lambda p: (p["kind"] != "guide", p["slug"]))
        if top: blocks.append(f'<h2>{e(c.name)}</h2><ul class=idx>' + "".join(f'<li><a href="{p["slug"]}/">{e(p["title"])}</a></li>' for p in top[:6]) + "</ul>")
    home = (f"<p>Every ranking is worked out the same way from official specs and price across {nprod} products, and every number we used is in the tables.</p>"
            + "".join(blocks)
            + "<h2>Latest</h2><ul class=idx>" + "".join(f'<li><a href="{p["slug"]}/">{e(p["title"])}</a></li>' for p in latest[:12]) + "</ul>"
            + '<p><a href="categories/">See every comparison by category</a></p>')
    cells = []
    for c in cats:
        tiers = sorted((int(p["slug"].rsplit("-", 1)[1]), p["slug"]) for p in live if p["category"] == c.slug and p["kind"] == "list")
        if not tiers: continue
        t, slug = tiers[len(tiers) // 2]
        cells.append(f'<li><a href="{slug}/"><span class=b-fig>{content.inr(t)}</span><span class=b-cat>{e(c.name)}</span></a></li>')
    board = f'<ul class="budgets" aria-label="Best picks by budget">{"".join(cells)}</ul>' if cells else ""
    (OUT / "index.html").write_text(layout(cfg, f"{cfg['site_name']}: Gadget comparisons by specs and price", cfg["tagline"], home, cfg["site_url"] + "/", 0,
        meta=f"{nprod} products compared on official specs and price", board=board, h1="Pick your budget. See the winner.").replace('href="../', 'href="'), encoding="utf-8")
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
