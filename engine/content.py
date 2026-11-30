"""Turns the product catalog into page objects (title, slug, body HTML, metadata)."""
import json, random, itertools, html
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

def load():
    cat = json.loads((ROOT / "data/catalog.json").read_text(encoding="utf-8"))
    cfg = json.loads((ROOT / "config.json").read_text(encoding="utf-8"))
    import os
    cfg["site_url"] = (os.environ.get("SITE_URL") or cfg["site_url"]).rstrip("/")
    cfg["amazon_tag"] = os.environ.get("AMAZON_TAG") or cfg.get("amazon_tag", "")
    return cat, cfg

def inr(n):
    s = str(int(n)); last3, rest = s[-3:], s[:-3]
    parts = []
    while len(rest) > 2:
        parts.insert(0, rest[-2:]); rest = rest[:-2]
    if rest: parts.insert(0, rest)
    return "₹" + ",".join(parts + [last3]) if parts else "₹" + last3

def e(s): return html.escape(str(s))

def andjoin(xs):
    xs = list(xs)
    return xs[0] if len(xs) == 1 else ", ".join(xs[:-1]) + " and " + xs[-1]

def num(v):
    if v is None: return None
    if isinstance(v, (int, float)): return float(v)
    if v == "Yes": return 1.0
    if v == "No": return 0.0
    return None

def fmt(spec, v):
    if v is None: return "Not listed"
    if isinstance(v, float) and v.is_integer(): v = int(v)
    if spec["key"] == "anc_db" and v == 0: return "No ANC"
    if spec["key"] == "capacity_mah" or spec["key"] == "battery_mah": return f"{v:,} mAh"
    u = spec["unit"]
    return f"{v} {u}".strip() if u and u != "inch" else (f'{v}"' if u == "inch" else str(v))

class Category:
    def __init__(self, d):
        self.__dict__.update(d)
        self.by_id = {p["id"]: p for p in self.products}
        self.lname = self.name.lower().replace("tws", "TWS")
        self.spec_by_key = {s["key"]: s for s in self.specs}
        prices = [p["price"] for p in self.products]
        self.pmin, self.pmax = min(prices), max(prices)
        self.ranges = {}
        for s in self.specs:
            vals = [num(p["specs"].get(s["key"])) for p in self.products]
            vals = [v for v in vals if v is not None]
            if vals: self.ranges[s["key"]] = (min(vals), max(vals))
        for p in self.products:
            p["score"] = self.score(p, self.weights)

    def norm(self, p, key):
        if key == "price":
            span = self.pmax - self.pmin or 1
            return 1 - (p["price"] - self.pmin) / span
        s = self.spec_by_key[key]
        v = num(p["specs"].get(key))
        if v is None: return 0.35
        lo, hi = self.ranges.get(key, (0, 1)); span = (hi - lo) or 1
        n = (v - lo) / span
        return 1 - n if s["better"] == "low" else n

    def score(self, p, weights):
        tot = sum(weights.values())
        return sum(w * self.norm(p, k) for k, w in weights.items()) / tot

    def ranked(self, items=None, weights=None):
        items = items if items is not None else self.products
        w = weights or self.weights
        return sorted(items, key=lambda p: -self.score(p, w))

    def winner(self, key, a, b):
        s = self.spec_by_key[key]
        va, vb = num(a["specs"].get(key)), num(b["specs"].get(key))
        if s["better"] in ("none",) or va is None or vb is None or va == vb: return None
        if s["better"] == "low": return a if va < vb else b
        return a if va > vb else b

    def position(self, p, s):
        """1-based rank of p on spec s among products that list it (ties share a rank)."""
        vals = [num(x["specs"].get(s["key"])) for x in self.products]
        vals = [v for v in vals if v is not None]
        v = num(p["specs"].get(s["key"]))
        better = sum(1 for x in vals if (x < v if s["better"] == "low" else x > v))
        return better + 1, len(vals)

    def strengths(self, p):
        pros, cons = [], []
        for s in self.specs:
            if s["better"] == "none" or s["key"] not in self.ranges: continue
            v = num(p["specs"].get(s["key"]))
            if v is None: continue
            n = self.norm(p, s["key"])
            pos, tot = self.position(p, s)
            val = fmt(s, p['specs'][s['key']])
            if n >= 0.75: pros.append(f"{s['label']}: {val} ({'best' if pos == 1 else ordinal(pos)})")
            elif n <= 0.2: cons.append(f"{s['label']}: {val} ({'weakest' if pos == tot else ordinal(pos)})")
        pn = self.norm(p, "price")
        if pn >= 0.7: pros.append(f"Among the most affordable at around {inr(p['price'])}")
        elif pn <= 0.2: cons.append(f"Pricier than most alternatives (around {inr(p['price'])})")
        missing = [s["label"] for s in self.specs if p["specs"].get(s["key"]) is None]
        if missing: cons.append("The brand doesn't clearly list: " + ", ".join(missing))
        if not pros: pros.append(f"Balanced specs for {p['best_for']}")
        if not cons: cons.append("No major spec weakness against this group. Check reviews for build and sound/feel")
        return pros, cons

def ordinal(n):
    return f"{n}{'th' if 10 <= n % 100 <= 20 else {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th')}"

def aff(cfg, p):
    from urllib.parse import quote_plus
    import re
    # plain words only: brackets, commas and slashes become %28/%2C/%2F, which break the Android
    # Amazon-app handoff from Instagram's in-app browser; Amazon search ignores them anyway
    q = " ".join(re.sub(r"[^\w.+\- ]+", " ", p["name"]).split())
    url = "https://www.amazon.in/s?k=" + quote_plus(q)
    if cfg.get("amazon_tag"): url += "&tag=" + cfg["amazon_tag"]
    return url

ARROW = '<svg aria-hidden="true" width="18" height="18" viewBox="0 0 18 18"><path d="M3 9h11M10 4.5 14.5 9 10 13.5" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="square"/></svg>'

def btn(cfg, p, label=None):
    return (f'<a class="buy" rel="sponsored nofollow noopener" target="_blank" href="{e(aff(cfg,p))}">'
            f'<span>{e(label or "Check price on Amazon")}</span>{ARROW}</a>')

def verdict(cfg, p, why, rank="1"):
    """The #1 slab that sits right under the page opener."""
    return (f'<section class="verdict"><div class="v-rank" aria-label="Rank {e(rank)}">{e(rank)}</div>'
            f'<div class="v-body"><h2 class="v-name">{e(p["name"])}</h2><p class="v-price">~{inr(p["price"])}<span>approx.</span></p>'
            f'<p class="v-why">{why}</p>{btn(cfg, p)}</div></section>')

def spec_table(cat, prods, highlight=True):
    h = ['<div class="tbl"><table><thead><tr><th>Spec</th>' + "".join(f"<th>{e(p['name'])}</th>" for p in prods) + "</tr></thead><tbody>"]
    h.append("<tr><td>Approx. price*</td>" + "".join(f"<td>{inr(p['price'])}</td>" for p in prods) + "</tr>")
    for s in cat.specs:
        best = None
        if highlight and s["better"] != "none":
            vals = [(num(p["specs"].get(s["key"])), p["id"]) for p in prods]
            vals = [v for v in vals if v[0] is not None]
            if len(vals) >= 2 and len({v[0] for v in vals}) > 1:
                best = (min if s["better"] == "low" else max)(vals)[1]
        h.append(f"<tr><td>{e(s['label'])}</td>" + "".join(
            f"<td{' class=win' if best == p['id'] else ''}>{e(fmt(s, p['specs'].get(s['key'])))}</td>" for p in prods) + "</tr>")
    h.append("</tbody></table></div>")
    return "".join(h)

def faq_html(qas):
    body = "".join(f"<details><summary>{e(q)}</summary><p>{a}</p></details>" for q, a in qas)
    ld = {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
        {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": html.unescape(a)}} for q, a in qas]}
    return f'<h2>FAQ</h2>{body}<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>'

def page(kind, slug, title, desc, body, cat=None, priority=5, image_lines=None, products=None):
    return {"kind": kind, "slug": slug, "title": title, "desc": desc, "body": body,
            "category": cat.slug if cat else None, "category_name": cat.name if cat else None,
            "priority": priority, "image_lines": image_lines or [title], "products": products or []}

# ---------------------------------------------------------------- page builders

def vs_page(cfg, cat, a, b):
    rnd = random.Random(a["id"] + b["id"])
    yr = cfg["year"]
    wins = {a["id"]: [], b["id"]: []}
    for s in cat.specs:
        w = cat.winner(s["key"], a, b)
        if w: wins[w["id"]].append(s["label"].lower())
    overall = a if a["score"] >= b["score"] else b
    other = b if overall is a else a
    diff = abs(a["price"] - b["price"])
    cheaper = a if a["price"] < b["price"] else b
    intro = rnd.choice([
        f"Stuck between the <b>{e(a['name'])}</b> and the <b>{e(b['name'])}</b>? Both sell in the same budget, but they're built for different buyers.",
        f"The <b>{e(a['name'])}</b> and <b>{e(b['name'])}</b> show up side by side in almost every {e(cat.singular)} search. Here is how they compare on paper.",
        f"Looking at the <b>{e(a['name'])}</b> vs <b>{e(b['name'])}</b>? We put their official specs head-to-head so you don't have to open ten tabs.",
    ])
    verdict_html = (f"<p><b>Quick verdict:</b> On listed specs, the <b>{e(overall['name'])}</b> comes out ahead overall"
               + (f", winning on {e(andjoin(wins[overall['id']]))}" if wins[overall['id']] else "")
               + f". The <b>{e(other['name'])}</b> still makes sense for {e(other['best_for'])}"
               + (f", and it wins on {e(andjoin(wins[other['id']]))}." if wins[other['id']] else ".") + "</p>")
    if diff:
        verdict_html += f"<p>The price gap is roughly <b>{inr(diff)}</b>, with the {e(cheaper['name'])} being cheaper. Prices change daily, so check before buying.</p>"
    secs = []
    for s in cat.specs:
        va, vb = fmt(s, a["specs"].get(s["key"])), fmt(s, b["specs"].get(s["key"]))
        w = cat.winner(s["key"], a, b)
        line = f"{e(a['name'])}: <b>{e(va)}</b> · {e(b['name'])}: <b>{e(vb)}</b>. "
        line += (f"Winner: <b>{e(w['name'])}</b>. " if w else ("It's a tie. " if s["better"] != "none" else ""))
        secs.append(f"<h3>{e(s['label'])}</h3><p>{line}{e(s['why'])}</p>")
    alts = [p for p in cat.ranked() if p["id"] not in (a["id"], b["id"]) and abs(p["price"] - (a["price"] + b["price"]) / 2) <= 0.35 * max(a["price"], b["price"])][:2]
    alt_html = ""
    if alts:
        alt_html = "<h2>Also consider</h2><ul>" + "".join(
            f'<li><a href="../{cat.slug}-{p["id"]}/">{e(p["name"])}</a> (around {inr(p["price"])}), good for {e(p["best_for"])}.</li>' for p in alts) + "</ul>"
    faqs = [
        (f"Is the {a['name']} better than the {b['name']}?",
         f"On listed specs the {e(overall['name'])} scores higher overall in our comparison, but the {e(other['name'])} is the better pick for {e(other['best_for'])}."),
        (f"Which is cheaper, the {a['name']} or the {b['name']}?",
         f"At the last check the {e(cheaper['name'])} was about {inr(diff)} cheaper. Sale prices on Amazon and Flipkart change often." if diff else "They were priced about the same at the last check."),
    ]
    num_specs = [s for s in cat.specs if s["better"] in ("high", "low")]
    if num_specs:
        s = num_specs[0]; w = cat.winner(s["key"], a, b)
        faqs.append((f"Which has better {s['label'].lower()}?", f"{e(w['name'])} ({e(fmt(s, w['specs'][s['key']]))})." if w else "They're listed the same, or one brand doesn't publish the figure."))
    body = (f"<div class='say'>{verdict_html}</div><p>{intro}</p><h2>Specs side by side</h2>{spec_table(cat, [a, b])}"
            f"<div class=ctas>{btn(cfg, a, 'Check ' + a['name'] + ' price')}{btn(cfg, b, 'Check ' + b['name'] + ' price')}</div>"
            f"<h2>Spec-by-spec breakdown</h2>{''.join(secs)}"
            f"<h2>Who should buy which?</h2><ul><li>Buy the <b>{e(a['name'])}</b> for {e(a['best_for'])}.</li>"
            f"<li>Buy the <b>{e(b['name'])}</b> for {e(b['best_for'])}.</li></ul>{alt_html}{faq_html(faqs)}")
    title = f"{a['name']} vs {b['name']}: Which {cat.singular.title()} to Buy in {yr}?"
    desc = f"{a['name']} vs {b['name']} compared on {', '.join(s['label'].lower() for s in cat.specs[:3])} and price in India. Clear verdict on which to buy."
    return page("vs", f"{a['id']}-vs-{b['id']}", title, desc, body, cat, 3,
                [f"{a['name']}", "VS", f"{b['name']}", f"Winner on specs: {overall['name']}"], [a["id"], b["id"]])

def list_body(cfg, cat, items, lead, weights=None):
    rows = []
    for i, p in enumerate(items, 1):
        pros, cons = cat.strengths(p)
        rows.append(f'<section class=pick id="pick-{i}"><div class=pk-head><span class=pk-n>{i}</span><h3>{e(p["name"])}</h3><span class=price>~{inr(p["price"])}</span></div>'
                    f'<p><b>Best for:</b> {e(p["best_for"])}.</p>'
                    f'<div class=pc><div><b>Pros, ranked of {len(cat.products)}</b><ul>{"".join("<li>"+e(x)+"</li>" for x in pros)}</ul></div>'
                    f'<div><b>Cons, ranked of {len(cat.products)}</b><ul>{"".join("<li>"+e(x)+"</li>" for x in cons)}</ul></div></div>'
                    f'{btn(cfg, p)} <a class=more href="../{cat.slug}-{p["id"]}/">Full specs</a></section>')
    ld = {"@context": "https://schema.org", "@type": "ItemList", "itemListElement": [
        {"@type": "ListItem", "position": i, "name": p["name"]} for i, p in enumerate(items, 1)]}
    pairs = list(itertools.combinations(items[:4], 2))[:4]
    vs_links = "".join(f'<li><a href="../{a["id"]}-vs-{b["id"]}/">{e(a["name"])} vs {e(b["name"])}</a></li>' for a, b in pairs)
    top = items[0]; tp, _ = cat.strengths(top)
    why = f"Best for {e(top['best_for'])}. " + (e(tp[0].replace(")", f" of {len(cat.products)})", 1)) + "." if tp else "")
    ranks = "".join(f'<li><a href="#pick-{i}"><span class=r-n>{i}</span><span class=r-name>{e(p["name"])}</span><span class=r-p>~{inr(p["price"])}</span></a></li>' for i, p in enumerate(items[1:], 2))
    ranks = f'<ol class="ranks" aria-label="The rest of the ranking">{ranks}</ol>' if ranks else ""
    return (verdict(cfg, top, why) + ranks + f"<p>{lead}</p><h2>Quick comparison</h2>{spec_table(cat, items[:6])}<h2>Our picks</h2>{''.join(rows)}"
            f"<h2>Head-to-head comparisons</h2><ul>{vs_links}</ul>"
            f'<p>New to buying {e(cat.lname)}? Read our <a href="../{cat.slug}-buying-guide/">{e(cat.name)} buying guide</a>.</p>'
            f'<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>')

def best_under(cfg, cat, tier):
    items = cat.ranked([p for p in cat.products if p["price"] <= tier])[:10]
    if len(items) < 3: return None
    n = len(items)
    title = f"{n} Best {cat.name} Under {inr(tier)} in India ({cfg['month_label']})"
    lead = (f"We compared {len(cat.products)} popular {e(cat.lname)} on their official specs and shortlisted the {n} that make the most sense "
            f"under {inr(tier)}. Rankings weigh {', '.join(e(cat.spec_by_key[k]['label'].lower()) for k in cat.weights if k != 'price')} against price.")
    faqs = [(f"Which is the best {cat.singular} under {inr(tier)}?", f"On specs-per-rupee, the <b>{e(items[0]['name'])}</b> tops our list. It's ideal for {e(items[0]['best_for'])}."),
            (f"What is the cheapest good {cat.singular} under {inr(tier)}?", f"The <b>{e(min(items, key=lambda p: p['price'])['name'])}</b> was the most affordable pick at the last check.")]
    body = list_body(cfg, cat, items, lead) + faq_html(faqs)
    return page("list", f"best-{cat.slug}-under-{tier}", title, f"Top {n} {cat.lname} under {inr(tier)} in India, ranked by specs and value. Comparison table, pros and cons.",
                body, cat, 1, [f"Best {cat.name}", f"Under {inr(tier)}", f"#1 {items[0]['name']}", f"#2 {items[1]['name']}", f"#3 {items[2]['name']}"], [p["id"] for p in items])

def usecase_list(cfg, cat, uc, tier=None):
    pool = [p for p in cat.products if tier is None or p["price"] <= tier]
    for k, minv in uc.get("require", {}).items():
        pool = [p for p in pool if (num(p["specs"].get(k)) or 0) >= minv]
    for k, sub in uc.get("require_text", {}).items():
        pool = [p for p in pool if sub.lower() in str(p["specs"].get(k, "")).lower()]
    items = cat.ranked(pool, uc["weights"])[:8]
    if len(items) < 3: return None
    t = f" Under {inr(tier)}" if tier else ""
    title = f"Best {cat.name} {uc['title']}{t} ({cfg['year']})"
    slug = f"best-{cat.slug}-{uc['slug']}" + (f"-under-{tier}" if tier else "")
    lead = f"If {e(uc['title'].lower().replace('for ', '').replace('with ', ''))} is your top priority, these are the {len(items)} {e(cat.lname)}{e(t.lower())} that stand out on paper."
    return page("usecase", slug, title, f"{title}: ranked shortlist with specs, pros, cons and prices in India.", list_body(cfg, cat, items, lead, uc["weights"]),
                cat, 2, [f"Best {cat.name}", uc["title"] + t, f"#1 {items[0]['name']}", f"#2 {items[1]['name']}"], [p["id"] for p in items])

def product_page(cfg, cat, p):
    pros, cons = cat.strengths(p)
    rank = [x["id"] for x in cat.ranked()].index(p["id"]) + 1
    rivals = sorted([x for x in cat.products if x["id"] != p["id"]], key=lambda x: abs(x["price"] - p["price"]))[:4]
    vs = "".join(f'<li><a href="../{"-vs-".join(sorted([p["id"], r["id"]], key=lambda i: [x["id"] for x in cat.products].index(i)))}/">{e(p["name"])} vs {e(r["name"])}</a></li>' for r in rivals)
    body = (f"<p>The <b>{e(p['name'])}</b> by {e(p['brand'])} sells for around <b>{inr(p['price'])}</b>. It's best for {e(p['best_for'])}. "
            f"On listed specs it ranks <b>#{rank} of {len(cat.products)}</b> {e(cat.lname)} we track.</p>"
            f"{btn(cfg, p)}<h2>Key specs</h2>{spec_table(cat, [p], False)}"
            f'<div class=pc><div><h2>Pros</h2><ul>{"".join("<li>"+e(x)+"</li>" for x in pros)}</ul></div>'
            f'<div><h2>Cons</h2><ul>{"".join("<li>"+e(x)+"</li>" for x in cons)}</ul></div></div>'
            f"<h2>What the specs mean for you</h2>" + "".join(f"<p><b>{e(s['label'])} ({e(fmt(s, p['specs'].get(s['key'])))}):</b> {e(s['why'])}</p>" for s in cat.specs)
            + f"<h2>Compare with rivals</h2><ul>{vs}</ul>"
            + f'<p>See <a href="../{p["id"]}-alternatives/">cheaper and better alternatives to the {e(p["name"])}</a>.</p>'
            + faq_html([(f"What is the price of the {p['name']} in India?", f"Around {inr(p['price'])} at the last check ({cfg['month_label']}). Sale prices vary."),
                        (f"Is the {p['name']} worth buying?", f"Yes, if you want {e(p['best_for'])}. Compare it with {e(rivals[0]['name'])} before deciding.")]))
    return page("product", f"{cat.slug}-{p['id']}", f"{p['name']}: Price in India, Specs, Pros & Cons ({cfg['year']})",
                f"{p['name']} price in India, full specs, pros, cons and how it compares with rivals.", body, cat, 4,
                [p["name"], f"~{inr(p['price'])}", "Pros, cons & specs"], [p["id"]])

def alternatives_page(cfg, cat, p):
    others = [x for x in cat.products if x["id"] != p["id"]]
    cheaper = cat.ranked([x for x in others if x["price"] <= p["price"]])[:3]
    better = [x for x in cat.ranked(others) if x["score"] > p["score"]][:3]
    items = list(dict.fromkeys([x["id"] for x in cheaper + better]))
    items = [cat.by_id[i] for i in items][:6] or cat.ranked(others)[:4]
    lead = (f"The {e(p['name'])} (~{inr(p['price'])}) is a solid choice for {e(p['best_for'])}, but it isn't the only option. "
            f"Here are alternatives that are either cheaper or stronger on paper.")
    return page("alternatives", f"{p['id']}-alternatives", f"Best {p['name']} Alternatives in {cfg['year']} (Cheaper & Better)",
                f"Looking for an alternative to the {p['name']}? Cheaper and better-spec options compared.",
                list_body(cfg, cat, [p] + items, lead), cat, 4, [f"{p['name']}", "Alternatives", "Cheaper & better picks"], [x["id"] for x in [p] + items])

def brand_page(cfg, cat, brand, items):
    items = cat.ranked(items)
    title = f"Best {brand} {cat.name} in India ({cfg['year']}): All Models Compared"
    lead = f"{brand} has {len(items)} {e(cat.lname)} worth considering right now. Here's how they stack up against each other."
    return page("brand", f"best-{brand.lower().replace(' ', '-')}-{cat.slug}", title, f"Every {brand} {cat.singular} compared: specs, prices and which model to buy.",
                list_body(cfg, cat, items, lead), cat, 3, [f"Best {brand}", cat.name, f"{len(items)} models compared"], [p["id"] for p in items])

def build_all():
    data, cfg = load()
    cats = [Category(c) for c in data["categories"]]
    pages = []
    for cat in cats:
        for t in cat.tiers:
            p = best_under(cfg, cat, t)
            if p: pages.append(p)
        for uc in cat.usecases:
            for t in [None] + cat.tiers:
                p = usecase_list(cfg, cat, uc, t)
                if p: pages.append(p)
        brands = {}
        for p in cat.products: brands.setdefault(p["brand"], []).append(p)
        for b, items in brands.items():
            if len(items) >= 2: pages.append(brand_page(cfg, cat, b, items))
        for p in cat.products:
            pages.append(product_page(cfg, cat, p))
            pages.append(alternatives_page(cfg, cat, p))
        for a, b in itertools.combinations(cat.products, 2):
            pages.append(vs_page(cfg, cat, a, b))
    # de-duplicate usecase lists that end up identical to another (same items)
    seen, out = set(), []
    for p in pages:
        key = (p["kind"] in ("usecase", "list"), tuple(p["products"])) if p["kind"] in ("usecase", "list") else p["slug"]
        if key in seen: continue
        seen.add(key); out.append(p)
    return cats, cfg, data, out
