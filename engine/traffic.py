"""Extra traffic channels.

Built into the site by build.py:
  - Web Stories (AMP) for every list page -> Google Search / Discover story cards
  - IndexNow key file (Bing, Yandex, Seznam, Naver pick up new pages within minutes)

Run by GitHub Actions after each deploy (each one skips itself if its secrets are missing):
  python engine/traffic.py indexnow    # ping IndexNow with today's new URLs
  python engine/traffic.py bluesky     # BLUESKY_HANDLE, BLUESKY_APP_PASSWORD
  python engine/traffic.py mastodon    # MASTODON_INSTANCE, MASTODON_TOKEN
  python engine/traffic.py threads     # THREADS_TOKEN
  python engine/traffic.py reels       # META_PAGE_TOKEN + IG_USER_ID and/or META_PAGE_ID
"""
import sys, os, csv, json, time, uuid, html, datetime as dt, urllib.request, urllib.parse, urllib.error
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import content
from content import e, inr

ROOT = content.ROOT
OUT = ROOT / "public"
GRAPH = "https://graph.facebook.com/v25.0"
PER_DAY = 3  # social posts per platform per day: enough to stay visible, few enough not to look like spam
KIND_ORDER = {"guide": 0, "list": 1, "usecase": 2, "vs": 3, "brand": 4, "product": 5, "alternatives": 6}

# ---------------------------------------------------------------- helpers

def http(url, data=None, headers=None, method=None):
    """POST/GET with JSON response. data: dict -> form-encoded, bytes -> raw."""
    if isinstance(data, dict): data = urllib.parse.urlencode(data).encode()
    req = urllib.request.Request(url, data=data, headers=headers or {}, method=method)
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            body = r.read().decode() or "{}"
            return r.status, json.loads(body) if body.strip().startswith(("{", "[")) else body
    except urllib.error.HTTPError as err:
        raise RuntimeError(f"{url.split('?')[0]} -> HTTP {err.code}: {err.read().decode()[:400]}") from None

def today_items(limit=None):
    items = json.loads((OUT / "today.json").read_text(encoding="utf-8"))
    items.sort(key=lambda it: KIND_ORDER.get(it["kind"], 9))
    return items[:limit] if limit else items

def need(*names):
    vals = [os.environ.get(n) for n in names]
    if not all(vals):
        print(f"{sys.argv[1]}: {', '.join(names)} not set, skipping"); return None
    return vals

def is_placeholder(cfg): return "example.github.io" in cfg["site_url"]

LEAD = {"vs": "Can't decide? Spec-by-spec:", "list": "Shortlist, ranked:", "usecase": "Shortlist, ranked:", "guide": "Read this before you buy:",
        "product": "Specs, price, pros & cons:", "alternatives": "Cheaper or better options:", "brand": "Every model compared:"}

def post_text(it, with_url):
    t = f"{LEAD.get(it['kind'], '')} {it['title']}"
    return f"{t}\n\n{it['url']}\n\n#ad" if with_url else f"{t}\n\n#ad"

# ---------------------------------------------------------------- built into the site

def indexnow_key(cfg):
    if not cfg.get("indexnow_key"):
        p = ROOT / "config.json"; raw = json.loads(p.read_text(encoding="utf-8"))
        raw["indexnow_key"] = cfg["indexnow_key"] = uuid.uuid4().hex
        p.write_text(json.dumps(raw, indent=1, ensure_ascii=False), encoding="utf-8")
    return cfg["indexnow_key"]

def write_logo():
    from PIL import Image, ImageDraw, ImageFont
    im = Image.new("RGB", (192, 192), (11, 110, 79)); d = ImageDraw.Draw(im)
    try: f = ImageFont.truetype("C:/Windows/Fonts/seguibl.ttf", 120)
    except OSError:
        try: f = ImageFont.truetype("DejaVuSans-Bold.ttf", 110)
        except OSError: f = ImageFont.load_default()
    d.text((96, 92), "S", font=f, fill=(255, 183, 3), anchor="mm")
    im.save(OUT / "logo.png")

STORY_CSS = """amp-story{font-family:system-ui,-apple-system,Segoe UI,Roboto,sans-serif;color:#fff}
.bg{background:linear-gradient(160deg,#0b6e4f,#06281d)}.bg2{background:linear-gradient(160deg,#1b1b1f,#3a2a00)}
.pad{padding:48px 28px 64px}h1{font-size:34px;line-height:1.15;margin:0 0 14px;font-weight:800}h2{font-size:30px;line-height:1.2;margin:0 0 10px;font-weight:800}
.rank{font-size:64px;font-weight:900;color:#ffb703;line-height:1}.price{font-size:22px;color:#ffb703;font-weight:700;margin:6px 0 14px}
p,li{font-size:19px;line-height:1.45}ul{padding-left:20px;margin:8px 0}.tag{display:inline-block;background:#ffb703;color:#111;font-weight:800;padding:4px 10px;border-radius:6px;font-size:15px}
.shade{background:linear-gradient(180deg,rgba(0,0,0,0) 35%,rgba(0,0,0,.85))}.small{font-size:14px;opacity:.85}"""

AMP_BOILER = ('<style amp-boilerplate>body{-webkit-animation:-amp-start 8s steps(1,end) 0s 1 normal both;-moz-animation:-amp-start 8s steps(1,end) 0s 1 normal both;'
              '-ms-animation:-amp-start 8s steps(1,end) 0s 1 normal both;animation:-amp-start 8s steps(1,end) 0s 1 normal both}@-webkit-keyframes -amp-start{from{visibility:hidden}to{visibility:visible}}'
              '@-moz-keyframes -amp-start{from{visibility:hidden}to{visibility:visible}}@-ms-keyframes -amp-start{from{visibility:hidden}to{visibility:visible}}'
              '@-o-keyframes -amp-start{from{visibility:hidden}to{visibility:visible}}@keyframes -amp-start{from{visibility:hidden}to{visibility:visible}}</style>'
              '<noscript><style amp-boilerplate>body{-webkit-animation:none;-moz-animation:none;-ms-animation:none;animation:none}</style></noscript>')

def story_html(cfg, cat, p):
    site = cfg["site_url"]; art = f"{site}/{p['slug']}/"; me = f"{site}/stories/{p['slug']}/"
    poster = f"{site}/img/{p['slug']}.jpg"
    items = [cat.by_id[i] for i in p["products"][:5]]
    pages = [f'<amp-story-page id="cover"><amp-story-grid-layer template="fill"><div class="bg"></div></amp-story-grid-layer><amp-story-grid-layer template="fill"><amp-img object-fit="contain" src="{e(poster)}" layout="fill" alt="{e(p["title"])}"></amp-img></amp-story-grid-layer></amp-story-page>']
    for i, it in enumerate(items, 1):
        pros, _ = cat.strengths(it)
        pages.append(f'<amp-story-page id="p{i}"><amp-story-grid-layer template="vertical" class="{"bg" if i % 2 else "bg2"} pad">'
                     f'<div class="rank">#{i}</div><h2>{e(it["name"])}</h2>'
                     f'<div class="price">around {inr(it["price"])}*</div>'
                     f'<p><b>Best for:</b> {e(it["best_for"])}</p>'
                     f'<ul>{"".join("<li>" + e(x) + "</li>" for x in pros[:3])}</ul>'
                     f'<p class="small">*Approx. price, changes daily.</p></amp-story-grid-layer></amp-story-page>')
    pages.append(f'<amp-story-page id="end"><amp-story-grid-layer template="vertical" class="bg pad" style="align-content:center">'
                 f'<h2>Full comparison table, pros &amp; cons and live prices</h2>'
                 f'<p>Swipe up or tap below to read the full list on {e(cfg["site_name"])}.</p>'
                 f'<p class="small">Contains affiliate links. As an Amazon Associate we earn from qualifying purchases.</p></amp-story-grid-layer>'
                 f'<amp-story-page-outlink layout="nodisplay"><a href="{e(art)}">Read the full list</a></amp-story-page-outlink></amp-story-page>')
    return (f'<!doctype html><html amp lang="en-IN"><head><meta charset="utf-8"><title>{e(p["title"])}</title>'
            f'<meta name="viewport" content="width=device-width"><link rel="canonical" href="{e(me)}"><meta name="description" content="{e(p["desc"])}">'
            f'<meta name="robots" content="max-image-preview:large">'
            f'<script async src="https://cdn.ampproject.org/v0.js"></script><script async custom-element="amp-story" src="https://cdn.ampproject.org/v0/amp-story-1.0.js"></script>'
            f'{AMP_BOILER}<style amp-custom>{STORY_CSS}</style></head><body>'
            f'<amp-story standalone title="{e(p["title"])}" publisher="{e(cfg["site_name"])}" publisher-logo-src="{e(site)}/logo.png" poster-portrait-src="{e(poster)}">'
            f'{"".join(pages)}</amp-story></body></html>')

def write_stories(cfg, cats, live):
    """One Web Story per live list/use-case page. Returns the story slugs (for the sitemap)."""
    by_slug = {c.slug: c for c in cats}
    done = []
    for p in live:
        if p["kind"] not in ("list", "usecase") or len(p["products"]) < 3: continue
        if not (ROOT / "social/images" / f"{p['slug']}.jpg").exists(): continue
        d = OUT / "stories" / p["slug"]; d.mkdir(parents=True)
        (d / "index.html").write_text(story_html(cfg, by_slug[p["category"]], p), encoding="utf-8")
        done.append(p["slug"])
    return done

# ---------------------------------------------------------------- run after deploy

def indexnow():
    _, cfg = content.load()
    if is_placeholder(cfg): print("indexnow: site_url is still the placeholder, skipping"); return
    key = cfg.get("indexnow_key")
    if not key: print("indexnow: no key in config.json (run a build first), skipping"); return
    items = today_items()
    urls = [it["url"] for it in items] + [it["url"].replace(cfg["site_url"], cfg["site_url"] + "/stories") for it in items if it["kind"] in ("list", "usecase")]
    urls = [u for u in urls if (OUT / u.replace(cfg["site_url"] + "/", "").rstrip("/") / "index.html").exists()]
    if not urls: print("indexnow: nothing new today"); return
    urls += [cfg["site_url"] + "/", cfg["site_url"] + "/categories/"]
    body = json.dumps({"host": urllib.parse.urlparse(cfg["site_url"]).netloc, "key": key,
                       "keyLocation": f"{cfg['site_url']}/{key}.txt", "urlList": urls}).encode()
    status, _ = http("https://api.indexnow.org/indexnow", body, {"Content-Type": "application/json; charset=utf-8"})
    print(f"indexnow: submitted {len(urls)} urls -> HTTP {status}")

def bluesky():
    v = need("BLUESKY_HANDLE", "BLUESKY_APP_PASSWORD")
    if not v: return
    pds = "https://bsky.social/xrpc"
    _, s = http(f"{pds}/com.atproto.server.createSession", json.dumps({"identifier": v[0], "password": v[1]}).encode(), {"Content-Type": "application/json"})
    auth = {"Authorization": f"Bearer {s['accessJwt']}"}
    n = 0
    for it in today_items(PER_DAY):
        ext = {"uri": it["url"], "title": it["title"], "description": it.get("desc", "")[:300]}
        img = ROOT / "social/images" / f"{it.get('slug', '')}.jpg"
        if img.exists() and img.stat().st_size < 950_000:
            _, b = http(f"{pds}/com.atproto.repo.uploadBlob", img.read_bytes(), {**auth, "Content-Type": "image/jpeg"})
            ext["thumb"] = b["blob"]
        rec = {"$type": "app.bsky.feed.post", "text": post_text(it, False)[:290], "langs": ["en"],
               "createdAt": dt.datetime.now(dt.timezone.utc).isoformat().replace("+00:00", "Z"),
               "embed": {"$type": "app.bsky.embed.external", "external": ext}}
        http(f"{pds}/com.atproto.repo.createRecord", json.dumps({"repo": s["did"], "collection": "app.bsky.feed.post", "record": rec}).encode(),
             {**auth, "Content-Type": "application/json"})
        n += 1
    print("bluesky: posted", n)

def mastodon():
    v = need("MASTODON_INSTANCE", "MASTODON_TOKEN")
    if not v: return
    base = v[0].rstrip("/")
    if not base.startswith("http"): base = "https://" + base
    n = 0
    for it in today_items(PER_DAY):
        http(f"{base}/api/v1/statuses", {"status": post_text(it, True), "visibility": "public", "language": "en"},
             {"Authorization": f"Bearer {v[1]}", "Idempotency-Key": it["url"] + it["date"]})
        n += 1
    print("mastodon: posted", n)

def threads():
    v = need("THREADS_TOKEN")
    if not v: return
    base = "https://graph.threads.net/v1.0"
    n = 0
    for it in today_items(PER_DAY):
        _, c = http(f"{base}/me/threads", {"media_type": "TEXT", "text": post_text(it, False), "link_attachment": it["url"], "access_token": v[0]})
        time.sleep(5)  # Meta recommends a short wait before publishing a container
        http(f"{base}/me/threads_publish", {"creation_id": c["id"], "access_token": v[0]})
        n += 1
    print("threads: posted", n)

def due_reels(day):
    with open(ROOT / "reels/schedule.csv", encoding="utf-8") as f:
        return [r for r in csv.DictReader(f) if r["post_date"] == day]

def reels():
    """Publish today's reels (from reels/schedule.csv) to Instagram and/or a Facebook Page.
    The MP4s are served from the site itself (build.py copies due reels into public/reels/)."""
    token = os.environ.get("META_PAGE_TOKEN"); ig = os.environ.get("IG_USER_ID"); page = os.environ.get("META_PAGE_ID")
    if not token or not (ig or page): print("reels: META_PAGE_TOKEN plus IG_USER_ID and/or META_PAGE_ID not set, skipping"); return
    _, cfg = content.load()
    if is_placeholder(cfg): print("reels: site_url is still the placeholder, skipping"); return
    day = os.environ.get("BUILD_DATE") or dt.date.today().isoformat()
    for r in due_reels(day):
        video = f"{cfg['site_url']}/reels/{r['folder']}.mp4"
        slug = r["folder"].split("-", 1)[1]
        cap = r["caption"]
        if ig:
            _, c = http(f"{GRAPH}/{ig}/media", {"media_type": "REELS", "video_url": video, "caption": cap, "share_to_feed": "true", "access_token": token})
            for _ in range(40):  # Instagram downloads and processes the video first
                time.sleep(15)
                _, st = http(f"{GRAPH}/{c['id']}?fields=status_code&access_token={urllib.parse.quote(token)}")
                if st.get("status_code") in ("FINISHED", "ERROR", "EXPIRED"): break
            if st.get("status_code") != "FINISHED": print(f"reels: instagram processing failed for {r['folder']}: {st}"); continue
            http(f"{GRAPH}/{ig}/media_publish", {"creation_id": c["id"], "access_token": token})
            print("reels: instagram posted", r["folder"])
        if page:
            _, s = http(f"{GRAPH}/{page}/video_reels", {"upload_phase": "start", "access_token": token})
            http(f"https://rupload.facebook.com/video-upload/v25.0/{s['video_id']}", b"", {"Authorization": f"OAuth {token}", "file_url": video}, "POST")
            desc = cap.replace("link in bio", "link below") + f"\n\n{cfg['site_url']}/{slug}/"
            http(f"{GRAPH}/{page}/video_reels", {"upload_phase": "finish", "video_id": s["video_id"], "video_state": "PUBLISHED", "description": desc, "access_token": token})
            print("reels: facebook posted", r["folder"])

if __name__ == "__main__":
    {"indexnow": indexnow, "bluesky": bluesky, "mastodon": mastodon, "threads": threads, "reels": reels}[sys.argv[1]]()
