"""Generate distribution queues: Medium drafts, daily social posts, Telegram auto-post.

  python engine/social.py queues      # medium/ drafts + social/posts.csv
  python engine/social.py telegram    # post today's new pages to Telegram (used by GitHub Actions)
"""
import sys, os, csv, json, re, html, datetime as dt, urllib.request, urllib.parse
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import content, build

ROOT = content.ROOT

def html_to_md(h):
    h = re.sub(r"<script.*?</script>", "", h, flags=re.S)
    h = re.sub(r'<a class="buy"[^>]*href="([^"]+)"[^>]*>(.*?)</a>', r"[\2](\1)", h)
    h = re.sub(r'<a [^>]*href="\.\./([^"]+)"[^>]*>(.*?)</a>', r"\2", h)  # internal links -> text (canonical link covers it)
    h = re.sub(r'<a [^>]*href="([^"]+)"[^>]*>(.*?)</a>', r"[\2](\1)", h)
    h = re.sub(r"<h2[^>]*>(.*?)</h2>", r"\n\n## \1\n\n", h); h = re.sub(r"<h3[^>]*>(.*?)</h3>", r"\n\n### \1\n\n", h)
    h = re.sub(r"<li>(.*?)</li>", r"\n- \1", h); h = re.sub(r"<(b|strong)>(.*?)</\1>", r"**\2**", h)
    h = re.sub(r"<summary>(.*?)</summary>", r"\n\n**\1**\n\n", h)
    h = re.sub(r"<tr>(.*?)</tr>", lambda m: "\n" + " | ".join(re.sub(r"<[^>]+>", "", c) for c in re.findall(r"<t[hd][^>]*>(.*?)</t[hd]>", m.group(1))), h)
    h = re.sub(r"</?(p|div|ul|section|details|table|thead|tbody)[^>]*>", "\n", h)
    h = re.sub(r"<[^>]+>", "", h)
    return re.sub(r"\n{3,}", "\n\n", html.unescape(h)).strip()

def queues():
    cats, cfg, data, pages = content.build_all()
    pages = build.load_guides(cats) + pages
    build.make_schedule(pages, cfg)
    md = ROOT / "medium"; md.mkdir(exist_ok=True)
    # Medium: only the highest-value pages (guides + best-under lists), 1 per day, after they are live on the site
    picks = sorted([p for p in pages if p["kind"] in ("guide", "list")], key=lambda p: p["date"])
    start = dt.date.fromisoformat(cfg["start_date"]); day = start
    with open(md / "queue.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(["publish_on", "title", "canonical_url", "draft_file"])
        for i, p in enumerate(picks, 1):
            day = max(day + dt.timedelta(days=1) if i > 1 else day, dt.date.fromisoformat(p["date"]))
            url = f"{cfg['site_url']}/{p['slug']}/"
            body = (f"# {p['title']}\n\n*{p['desc']}*\n\n"
                    f"> Disclosure: this post contains affiliate links; I may earn a commission at no extra cost to you. "
                    f"It was drafted with AI assistance. Specs are as listed by brands. Prices are approximate as of {cfg['month_label']}.\n\n"
                    f"{html_to_md(p['body'])}\n\n---\n\n*Originally published at [{cfg['site_name']}]({url}), where the comparison tables stay updated.*\n")
            fn = f"{i:03d}-{p['slug']}.md"; (md / fn).write_text(body, encoding="utf-8")
            w.writerow([day.isoformat(), p["title"], url, fn])
    # generic social posts (X / Threads / Facebook / LinkedIn) – one per published page, dated with the page
    with open(ROOT / "social/posts.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(["date", "platforms", "text", "link", "image"])
        for p in sorted(pages, key=lambda p: p["date"]):
            url = f"{cfg['site_url']}/{p['slug']}/"
            lead = {"vs": "Can't decide? Spec-by-spec:", "list": "Shortlist sorted:", "usecase": "Shortlist sorted:", "guide": "Read this before you buy:",
                    "product": "Specs, price, pros & cons:", "alternatives": "Cheaper or better options:", "brand": "Every model compared:"}[p["kind"]]
            w.writerow([p["date"], "x,threads,facebook", f"{lead} {p['title']}\n\n#ad", url, f"social/images/{p['slug']}.jpg"])
    print("medium drafts:", len(picks), "| social posts:", len(pages))

def telegram():
    tok, chat = os.environ.get("TELEGRAM_BOT_TOKEN"), os.environ.get("TELEGRAM_CHAT_ID")
    if not tok or not chat: print("telegram: secrets not set, skipping"); return
    items = json.loads((ROOT / "public/today.json").read_text(encoding="utf-8"))
    emoji = {"vs": "⚔️", "list": "🏆", "usecase": "🎯", "guide": "📘", "product": "📦", "alternatives": "🔁", "brand": "🏷️"}
    for it in items:
        text = f"{emoji.get(it['kind'], '🛒')} <b>{html.escape(it['title'])}</b>\n\n{it['url']}\n\n<i>Affiliate links. Prices change daily.</i>"
        data = urllib.parse.urlencode({"chat_id": chat, "text": text, "parse_mode": "HTML"}).encode()
        urllib.request.urlopen(f"https://api.telegram.org/bot{tok}/sendMessage", data, timeout=20)
    print("telegram: posted", len(items))

if __name__ == "__main__":
    {"queues": queues, "telegram": telegram}[sys.argv[1]]()
