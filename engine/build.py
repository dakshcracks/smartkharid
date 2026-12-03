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
.mast{border-top:4px solid var(--red);border-bottom:2px solid var(--rule)}
.mast .wrap{display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:4px 16px;min-height:56px;padding-top:8px;padding-bottom:8px}
.wm{font:900 clamp(16px,4.8vw,19px)/1 var(--f);letter-spacing:.06em;text-decoration:none;color:var(--ink)}
.wm b{color:var(--red);font-weight:900}
.mast nav{display:flex;gap:16px}.mast nav a{font-weight:600;font-size:15px;text-decoration:none}
/* opener: the construction grid, the figure, the title */
.opener{background-color:var(--ground);background-image:linear-gradient(var(--grid) 1px,transparent 1px),linear-gradient(90deg,var(--grid) 1px,transparent 1px);background-size:var(--g) var(--g);background-position:calc(max(0px,(100vw - var(--w)) / 2) + 16px) 0;border-bottom:2px solid var(--rule)}
.opener .wrap{padding-top:24px;padding-bottom:24px;position:relative}
.opener{overflow:hidden}.opener .wrap>*:not(.shapes){position:relative;z-index:1}
/* opener geometry: phone = a corner emblem beside the breadcrumb; desktop = a full composition right of the figure */
.shapes{position:absolute;top:0;right:0;width:104px;height:60px;pointer-events:none}
.shapes i{position:absolute;display:block}
.s1{width:60px;height:60px;right:0;top:0;border-radius:0 0 0 100%;background:var(--red)}
.s2{width:30px;height:30px;right:68px;top:14px;border-radius:50%;border:2px solid var(--ink)}
.s3,.s4{display:none}
@media(max-width:899px){.opener.home .s2{display:none}.opener.home .s1{width:40px;height:40px}}
@media(min-width:900px){
.shapes{top:24px;right:16px;bottom:24px;width:320px;height:auto}
.s1{width:auto;height:min(224px,100%);aspect-ratio:1;border-radius:50%}
.s2{width:148px;height:148px;right:164px;top:6px}
.s3{display:block;width:188px;height:94px;right:112px;bottom:0;border-radius:94px 94px 0 0;background:var(--ink)}
.s4{display:block;width:26px;height:26px;right:0;bottom:0;background:var(--red)}
.opener.home .budgets{max-width:calc(100% - 340px);font-size:48px}}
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
h2{font:900 clamp(23px,4.6vw,30px)/1.15 var(--f);letter-spacing:-.015em;margin:44px 0 12px;padding-top:12px;border-top:2px solid var(--rule);position:relative}
h2::before{content:"";position:absolute;left:0;top:-7px;width:12px;height:12px;border-radius:50%;background:var(--red)}
h3{font:800 20px/1.25 var(--f);margin:28px 0 6px}
ul{padding-left:20px}li{margin:4px 0}li::marker{color:var(--red)}
/* #1 verdict slab */
.verdict{display:grid;grid-template-columns:auto 1fr;gap:0 22px;background:var(--slab);color:var(--slab-ink);padding:22px 22px 24px;margin:20px 0 8px;position:relative;overflow:hidden;
outline:1px solid color-mix(in srgb,var(--slab-ink) 20%,transparent);outline-offset:-9px;box-shadow:0 24px 48px -26px rgba(11,11,13,.6)}
.verdict::after{content:"";position:absolute;width:260px;height:260px;right:-110px;bottom:-140px;border-radius:50%;border:2px solid color-mix(in srgb,var(--slab-red) 70%,transparent);pointer-events:none}
.verdict>*{position:relative;z-index:1}
.v-rank{display:grid;place-items:center;width:1.5em;height:1.5em;border-radius:50%;background:var(--slab-red);color:#fff;font:900 clamp(34px,8vw,62px)/1 var(--f);letter-spacing:-.03em}
.v-name{font:900 clamp(22px,5vw,30px)/1.12 var(--f);margin:0;padding:0;border:0;color:var(--slab-ink)}.v-name::before{display:none}
.v-price{font:900 24px/1 var(--f);margin:8px 0 0}.v-price span{font:600 12px var(--f);color:var(--slab-mut);margin-left:6px;letter-spacing:.04em}
.v-why{font-size:15.5px;line-height:1.5;color:var(--slab-mut);margin:10px 0 0}
.verdict .buy{margin-top:16px}@media(max-width:620px){.verdict{grid-template-columns:1fr;padding:20px 18px}.verdict .v-rank{position:absolute;top:18px;right:18px;font-size:24px}.v-name{padding-right:52px}.verdict .buy{display:flex;width:100%;margin-right:0}}
/* buttons */
.buy{display:inline-flex;align-items:center;justify-content:space-between;gap:16px;background:var(--btn);color:#fff;font:800 16px/1 var(--f);letter-spacing:.01em;padding:9px 9px 9px 18px;text-decoration:none;min-height:50px;margin:6px 8px 6px 0;transition:background .15s ease-out}
.buy:hover{background:var(--btn-h);color:#fff}
.buy svg{flex:none;width:32px;height:32px;padding:7px;border-radius:50%;background:#fff;color:var(--btn);transition:transform .2s cubic-bezier(.16,1,.3,1)}
.buy:hover svg{transform:translateX(3px)}
.ctas{display:flex;flex-wrap:wrap}
.ranks{list-style:none;padding:0;margin:0 0 8px;max-width:none!important}.ranks li{max-width:none!important;margin:0;border-bottom:1px solid var(--hair)}
.ranks a{display:grid;grid-template-columns:34px 1fr auto;gap:14px;align-items:center;padding:10px 0;text-decoration:none}
.r-n{display:grid;place-items:center;width:34px;height:34px;border-radius:50%;border:2px solid var(--red);font:900 16px/1 var(--f);color:var(--red)}.r-name{font-weight:600}.r-p{font-weight:900;white-space:nowrap}
.ranks a:hover .r-n{background:var(--btn);border-color:var(--btn);color:#fff}
.budgets{list-style:none;padding:0;margin:0 0 12px;display:grid;font-size:clamp(34px,9vw,56px);grid-template-columns:repeat(auto-fill,minmax(4.4em,1fr));gap:0 24px}
.budgets li{margin:0;line-height:1}.budgets a{display:block;text-decoration:none;padding:6px 0 12px}
.budgets .b-fig{display:block;font:900 1em/1 var(--f);letter-spacing:-.03em;color:var(--red)}
.budgets .b-cat{display:inline-flex;align-items:center;gap:8px;font-weight:600;font-size:15px;line-height:24px;margin-top:6px;background:var(--ground);padding-right:6px}
.budgets .b-cat::before{content:"";flex:none;width:12px;height:12px;border-radius:50%;background:var(--red)}
.budgets li:nth-child(4n+2) .b-cat::before{background:var(--ink);height:6px;border-radius:12px 12px 0 0;margin-top:6px}
.budgets li:nth-child(4n+3) .b-cat::before{border-radius:0}
.budgets li:nth-child(4n+4) .b-cat::before{background:none;border:2px solid var(--ink)}
.budgets a:hover .b-cat{color:var(--red)}
/* vs quick verdict */
.say{border-top:6px solid var(--red);padding:14px 0 2px;margin:20px 0 0}.say p{margin:0 0 10px}
/* ranked picks */
.pick{border-top:2px solid var(--rule);padding:14px 0 18px;margin:0}
.pk-head{display:grid;grid-template-columns:auto 1fr auto;gap:14px;align-items:baseline}
.pk-head{align-items:center}.pk-n{display:grid;place-items:center;width:48px;height:48px;border-radius:50%;border:2px solid var(--red);font:900 22px/1 var(--f);color:var(--red);letter-spacing:-.02em}
.pick:first-of-type .pk-n{background:var(--btn);border-color:var(--btn);color:#fff}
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
footer{background:var(--slab);color:var(--slab-mut);font-size:14px;position:relative;overflow:hidden}
footer::before{content:"";position:absolute;right:-56px;bottom:-96px;width:180px;height:180px;border-radius:50%;background:var(--slab-red)}
footer::after{content:"";position:absolute;right:96px;bottom:-44px;width:88px;height:88px;border-radius:50%;border:2px solid color-mix(in srgb,var(--slab-ink) 35%,transparent)}
footer .wrap{padding-top:26px;padding-bottom:64px;display:flex;flex-wrap:wrap;gap:8px 20px;align-items:baseline;position:relative;z-index:1}
.iab{margin:0;padding:10px 16px;background:var(--ink);color:var(--ground);font-size:14px;line-height:1.45;font-weight:600}
/* link-in-bio */
.rl{list-style:none;padding:0;margin:18px 0 8px;max-width:none!important}
.rl li{margin:0;border-top:1px solid var(--hair);max-width:none!important}.rl li:last-child{border-bottom:1px solid var(--hair)}
.rl .rl-l{display:grid;grid-template-columns:60px 1fr 34px;gap:16px;align-items:center;padding:14px 0;text-decoration:none}
.rl-n{display:grid;place-items:center;width:60px;height:60px;border-radius:50%;background:var(--btn);color:#fff;font:900 26px/1 var(--f);letter-spacing:-.02em}
.rl li:nth-child(even) .rl-n{background:var(--ink);color:var(--ground)}
.rl-t{display:flex;flex-direction:column;gap:2px;font-weight:600;font-size:15px;line-height:1.35;color:var(--mut)}.rl-t b{font:900 20px/1.2 var(--f);color:var(--ink)}
.rl .rl-l::after{content:"";width:34px;height:34px;border-radius:50%;border:2px solid var(--red);background:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 18 18'%3E%3Cpath d='M3 9h11M10 4.5 14.5 9 10 13.5' fill='none' stroke='%23e4002b' stroke-width='2.4'/%3E%3C/svg%3E") center/16px no-repeat;transition:transform .2s cubic-bezier(.16,1,.3,1)}
.rl .rl-l:hover .rl-t b{color:var(--red)}.rl .rl-l:hover::after{transform:translateX(3px)}
.rl .buy{display:flex;margin:0 0 16px}
footer a{color:var(--slab-ink)}footer .wm{color:var(--slab-ink);margin-right:auto}footer .wm b{color:var(--slab-red)}
"""

# Inside Instagram/Facebook's in-app browser nobody is logged in to Amazon, so buy buttons hand off
# to the Amazon app (Android) or Safari (iOS 17+), with a hint banner on iOS as the fallback.
IAB_SCRIPT = """<script>(function(){var u=navigator.userAgent||"";if(!/Instagram|FBAN|FBAV|FB_IAB/i.test(u))return;
var A=/Android/i.test(u),I=/iPhone|iPad|iPod/i.test(u);
document.querySelectorAll('a[href^="https://www.amazon.in/"]').forEach(function(a){var h=a.href;
if(A)a.href="intent://"+h.slice(8)+"#Intent;scheme=https;package=in.amazon.mShop.android.shopping;S.browser_fallback_url="+encodeURIComponent(h)+";end";
else if(I)a.href="x-safari-"+h;a.removeAttribute("target")});
if(I){var b=document.createElement("p");b.className="iab";b.textContent="Instagram ke andar Amazon login nahi hota. Button se Amazon na khule toh upar \\u2022\\u2022\\u2022 dabao \\u2192 \\"Open in external browser\\".";document.body.insertBefore(b,document.body.firstChild)}})();</script>"""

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
<main><section class="opener{" home" if board else ""}"><div class="wrap"><div class="shapes" aria-hidden="true"><i class="s1"></i><i class="s2"></i><i class="s3"></i><i class="s4"></i></div>{crumbs}{figh}{board}<h1>{e(h1 or title)}</h1>
{f'<p class=meta>Updated {e(dt.date.fromisoformat(date).strftime("%d %b %Y").lstrip("0"))} · Specs checked {e(cfg["month_label"])}</p>' if date else (f'<p class=meta>{e(meta)}</p>' if meta else '')}<p class="disc">We may earn a commission when you buy through our links, at no extra cost to you. Rankings never change for it. <a href="{root}disclosure/">How we compare</a></p></div></section>
<div class="wrap col">{body}
<p class="note">*Prices are approximate street prices from our last check and change often. Specs are as listed by the brand. Always confirm on the product page before buying.</p></div></main>
<footer><div class="wrap"><span class="wm">{wm.upper().replace("<B>", "<b>").replace("</B>", "</b>")}</span><span>{e(cfg['tagline'])} · © {cfg['year']}</span><a href="{root}disclosure/">Affiliate disclosure</a><a href="{root}privacy/">Privacy</a><a href="{root}rss.xml">RSS</a></div></footer>{IAB_SCRIPT}</body></html>"""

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
    # link-in-bio page: one row per reel, newest first, pointing at the first of its pages that is live
    rl_file = ROOT / "data/reel_links.json"
    if rl_file.exists():
        by_slug = {p["slug"]: p for p in live}; rows = []
        for r in sorted(json.loads(rl_file.read_text(encoding="utf-8")), key=lambda r: -r["n"]):
            p = next((by_slug[s] for s in r["pages"] if s in by_slug), None)
            if not p: continue
            top = next(c for c in cats if c.slug == p["category"]).by_id[p["products"][0]]  # #1 pick, one tap to Amazon
            rows.append(f'<li><a class=rl-l href="../{p["slug"]}/"><span class=rl-n>{r["n"]}</span><span class=rl-t><b>{e(r["name"])}</b>{e(p["title"])}</span></a>'
                        + content.btn(cfg, top, f'#1: {top["name"]}, ~{content.inr(top["price"])} on Amazon') + '</li>')
        d = OUT / "links"; d.mkdir()
        body = ('<p>Saw a reel? Tap its number. Each list ranks the products on official specs and price, and links to the live Amazon price.</p>'
                f'<ul class=rl aria-label="Reels, newest first">{"".join(rows)}</ul>')
        (d / "index.html").write_text(layout(cfg, "Links from our reels", "Every product list from SmartKharid reels, by reel number.", body, f"{cfg['site_url']}/links/", 1,
            fig="Reels", h1="Tap your reel's number.", crumbs='<p class=crumb><a href="../">Home</a></p>'), encoding="utf-8")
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
