#!/usr/bin/env python3
"""content/*.json থেকে docs/ ফোল্ডারে পুরো সাইট বানায়।  চালান: python3 build.py
--preview দিলে preview/ ফোল্ডারে এক পাতার নমুনা বানায়।"""
import json, re, shutil, sys
from datetime import date
from html import escape as e
from pathlib import Path

ROOT = Path(__file__).parent
PREVIEW = "--preview" in sys.argv
OUT = ROOT / ("preview" if PREVIEW else "docs")
SITE = json.loads((ROOT / "site.json").read_text("utf-8"))
CATS = SITE["categories"]
DIST = SITE["districts"]
MAIN = 10  # প্রথম পাতার উপরের অংশে এতগুলি খবর, বাকিগুলি "জেলার খবর"-এ
BASE = f"https://{SITE['domain']}/" if SITE["domain"] else SITE.get("base_url", "")
MONTHS = "জানুয়ারি ফেব্রুয়ারি মার্চ এপ্রিল মে জুন জুলাই অগস্ট সেপ্টেম্বর অক্টোবর নভেম্বর ডিসেম্বর".split()
WEEK = "সোমবার মঙ্গলবার বুধবার বৃহস্পতিবার শুক্রবার শনিবার রবিবার".split()


SEARCH = '<meta name="claude:search" content="Bengali daily news front page for West Bengal and India: red masthead over the Howrah Bridge, lead story, photo cards, then full short articles with sources and photo credits.">' if PREVIEW else ""


def bn(n):
    return str(n).translate(str.maketrans("0123456789", "০১২৩৪৫৬৭৮৯"))


def bndate(s):
    d = date.fromisoformat(s)
    return f"{WEEK[d.weekday()]}, {bn(d.day)} {MONTHS[d.month - 1]} {bn(d.year)}"


def load():
    """সব খবর পড়ে, ভুল থাকলে থামে। ভুল খবর যেন সাইটে না ওঠে।"""
    days, seen, errors = [], set(), []
    for f in sorted((ROOT / "content").glob("*.json"), reverse=True):
        day = json.loads(f.read_text("utf-8"))
        if day["date"] != f.stem:
            errors.append(f"{f.name}: date মিলছে না")
        for s in day["stories"]:
            key = f"{day['date']}-{s['slug']}"
            s.update(date=day["date"], id=key)
            if not re.fullmatch(r"[a-z0-9-]+", s["slug"]) or key in seen:
                errors.append(f"{key}: slug ভুল বা দু'বার আছে")
            seen.add(key)
            if s["category"] not in CATS:
                errors.append(f"{key}: অচেনা বিভাগ {s['category']}")
            for x in s.setdefault("districts", []):
                if x not in DIST:
                    errors.append(f"{key}: অচেনা জেলা {x}")
            if not s["sources"] or not all(x["url"].startswith("https://") for x in s["sources"]):
                errors.append(f"{key}: সোর্স লিংক নেই")
            p = s["photo"]
            if not (ROOT / "assets/photos" / p["file"]).is_file():
                errors.append(f"{key}: ছবি নেই {p['file']}")
            if not all(p.get(k) for k in ("alt", "caption", "author", "license", "page")):
                errors.append(f"{key}: ছবির ক্রেডিট অসম্পূর্ণ")
        days.append(day)
    if errors or not days:
        sys.exit("বিল্ড থামল:\n" + "\n".join(errors or ["কোনও খবর নেই"]))
    return days


def href(s, up=""):
    return f"#{s['id']}" if PREVIEW else f"{up}news/{s['id']}.html"


def tag(s):
    """কার্ডে জেলার নাম, জেলা না থাকলে বিভাগ"""
    d = s["districts"]
    return e(d[0] + (" ও অন্যান্য" if len(d) > 1 else "") if d else s["category"])


def district_links(up=""):
    out = ""
    for name, slug in DIST.items():
        n = sum(name in s["districts"] for s in ALL)
        out += f'<a href="{up}district-{slug}.html">{e(name)} <small>{bn(n)}</small></a>' if n else f"<span>{e(name)}</span>"
    return f'<div class="dist">{out}</div>'


def page(path, title, desc, body, up="", image="", current=""):
    st = SITE.get("stats")
    count = (f'<script src="{up}assets/visit.js" data-url="{e(st["url"])}" data-key="{e(st["key"])}" data-page="{path[:-5]}" defer></script>'
             if st and not PREVIEW else "")
    links = "" if PREVIEW else "".join(
        f'<a href="{up}{slug}.html"{" aria-current=page" if slug == current else ""}>{e(name)}</a>'
        for name, slug in [("জেলা", "districts"), *CATS.items()] if slug in USED or slug == "districts")
    og = f'<meta property="og:image" content="{BASE}assets/photos/{e(image)}">' if image and BASE else ""
    canon = f'<link rel="canonical" href="{BASE}{path}">' if BASE else ""
    mail = SITE["contact_email"]
    contact = f' ভুল চোখে পড়লে জানান: <a href="mailto:{e(mail)}">{e(mail)}</a>' if mail else ""
    nav = f'<nav aria-label="বিভাগ"><div class="wrap"><a href="{up}index.html">প্রথম পাতা</a>{links}</div></nav>' if links else ""
    (OUT / path).parent.mkdir(parents=True, exist_ok=True)
    (OUT / path).write_text(f"""<!DOCTYPE html>
<html lang="bn"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(title)}</title><meta name="description" content="{e(desc)}">
<meta property="og:title" content="{e(title)}"><meta property="og:description" content="{e(desc)}">{og}{canon}
{SEARCH}<link rel="stylesheet" href="{up}assets/style.css"></head><body>
<header><div class="top"><div class="wrap"><a class="name" href="{'#' if PREVIEW else up+'index.html'}"><img src="{up}assets/logo.svg" alt="{e(SITE['name'])}"></a><p>{e(SITE['tagline'])}</p></div></div></header>
{nav}<main>{body}</main>
<footer><div class="wrap"><p>এই সাইটের খবর এআই-এর সাহায্যে প্রকাশিত সংবাদ থেকে সংক্ষেপে লেখা হয় এবং স্বয়ংক্রিয় ভাবে প্রকাশিত হয়। প্রতিটি খবরের নীচে মূল সূত্রের লিংক আছে।{contact}</p>
<p>ছবি: উইকিমিডিয়া কমন্স, ছবির নীচে দেওয়া লাইসেন্স অনুযায়ী। আকার ছাঁটা হয়েছে। হেডারে হাওড়া ব্রিজ: <a href="https://commons.wikimedia.org/wiki/File:Howrah_bridge_or_Rabindra_Setu_05.jpg">Pinakpani</a>, <a href="https://creativecommons.org/licenses/by-sa/4.0">CC BY-SA 4.0</a>, রং উজ্জ্বল করা।</p>
<p>কত জন সাইট দেখছেন তা গুনতে আপনার ব্রাউজারে একটি এলোমেলো নম্বর রাখা হয়। নাম, ফোন নম্বর বা ঠিকানা নেওয়া হয় না।</p></div></footer>{count}</body></html>
""", "utf-8")


def img(s, up="", lazy=True):
    return f'<img src="{up}assets/photos/{e(s["photo"]["file"])}" alt="{e(s["photo"]["alt"])}"{" loading=lazy" if lazy else ""}>'


def cards(stories, up=""):
    return '<div class="list">' + "".join(
        f'<a class="item" href="{href(s, up)}">{img(s, up)}<div><span class="tag">{tag(s)}</span>'
        f'<h3>{e(s["title"])}</h3><p>{e(s["summary"])}</p></div></a>' for s in stories) + "</div>"


def home(stories, up=""):
    out = front(stories[:MAIN], up)
    if stories[MAIN:]:
        out += f'<div class="wrap"><h2 class="sec">জেলার খবর</h2>{cards(stories[MAIN:], up)}</div>'
    return out + ("" if PREVIEW else f'<div class="wrap"><h2 class="sec">আপনার জেলা বাছুন</h2>{district_links(up)}</div>')


def front(stories, up=""):
    a, rest = stories[0], stories[1:]
    out = (f'<div class="wrap"><a class="lead" href="{href(a, up)}">{img(a, up, False)}<div><span class="tag">{tag(a)}</span>'
           f'<h2>{e(a["title"])}</h2><p>{e(a["summary"])}</p></div></a>')
    if rest:
        out += cards(rest, up)
    return out + "</div>"


def article(s, up=""):
    p = s["photo"]
    places = ", ".join(e(x) if PREVIEW else f'<a href="{up}district-{DIST[x]}.html">{e(x)}</a>' for x in s["districts"]) or e(s["category"])
    lic = f'<a href="{e(p["license_url"])}">{e(p["license"])}</a>' if p.get("license_url") else e(p["license"])
    h = 'h2 class="t"' if PREVIEW else "h1"
    return (f'<article id="{s["id"]}"><span class="tag">{places}</span><{h}>{e(s["title"])}</{h[:2]}>'
            f'<p class="sum">{e(s["summary"])}</p><time datetime="{s["date"]}">{bndate(s["date"])}</time>'
            f'<figure>{img(s, up, PREVIEW)}<figcaption>{e(p["caption"])}। ছবি: <a href="{e(p["page"])}">{e(p["author"])}</a>, {lic}</figcaption></figure>'
            f'<div class="body">{"".join(f"<p>{e(x)}</p>" for x in s["body"])}</div>'
            f'<div class="src"><strong>সূত্র</strong><br>{"".join(f"""<a href="{e(x["url"])}" rel="noopener">{e(x["name"])}</a>""" for x in s["sources"])}</div></article>')


days = load()
ALL = [s for d in days for s in d["stories"]]
USED = {CATS[s["category"]] for s in ALL}
shutil.rmtree(OUT, ignore_errors=True)
shutil.copytree(ROOT / "assets", OUT / "assets")
heading = lambda t: f'<div class="wrap"><h1 style="font-size:26px;padding-top:24px">{e(t)}</h1></div>'

today = days[0]
if PREVIEW:
    page("index.html", SITE["name"], SITE["tagline"],
         heading(bndate(today["date"])) + home(today["stories"]) + "".join(map(article, today["stories"])))
    sys.exit(0)

archive = "".join(f'<a href="day/{d["date"]}.html">{bndate(d["date"])}</a>' for d in days[1:15])
page("index.html", f'{SITE["name"]} | {SITE["tagline"]}', SITE["tagline"],
     heading(bndate(today["date"])) + home(today["stories"]) +
     (f'<div class="wrap days"><h2>আগের দিনের খবর</h2>{archive}</div>' if archive else ""),
     image=today["stories"][0]["photo"]["file"])
for d in days:
    page(f'day/{d["date"]}.html', f'{bndate(d["date"])} | {SITE["name"]}', SITE["tagline"],
         heading(bndate(d["date"])) + home(d["stories"], "../"), "../")
for name, slug in CATS.items():
    group = [s for s in ALL if s["category"] == name][:40]
    if group:
        page(f"{slug}.html", f"{name} | {SITE['name']}", f"{name}: সাম্প্রতিক খবর", heading(name) + front(group), current=slug)
for name, slug in DIST.items():
    group = [s for s in ALL if name in s["districts"]][:40]
    if group:
        page(f"district-{slug}.html", f"{name} জেলার খবর | {SITE['name']}", f"{name} জেলার সাম্প্রতিক খবর",
             heading(f"{name} জেলার খবর") + front(group), current="districts")
page("districts.html", f"জেলার খবর | {SITE['name']}", "পশ্চিমবঙ্গের ২৩টি জেলার খবর",
     heading("জেলার খবর") + f'<div class="wrap">{district_links()}</div>', current="districts")
for s in ALL:
    page(f'news/{s["id"]}.html', f'{s["title"]} | {SITE["name"]}', s["summary"], article(s, "../"), "../",
         s["photo"]["file"], CATS[s["category"]])

if SITE.get("stats"):  # মালিকের জন্য ভিজিটরের হিসাব, অ্যাপের দ্বিতীয় ট্যাব
    names = json.dumps({f'news/{s["id"]}': s["title"] for s in ALL}, ensure_ascii=False).replace("<", "\\u003c")
    (OUT / "visitors.html").write_text((ROOT / "visitors.html").read_text("utf-8")
        .replace("{{URL}}", SITE["stats"]["url"]).replace("{{KEY}}", SITE["stats"]["key"]).replace("{{NAMES}}", names), "utf-8")

(OUT / ".nojekyll").touch()
if BASE:
    if SITE["domain"]:
        (OUT / "CNAME").write_text(SITE["domain"] + "\n")
    urls = [""] + [f'news/{s["id"]}.html' for s in ALL]
    (OUT / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
                                     + "".join(f"<url><loc>{BASE}{u}</loc></url>" for u in urls) + "</urlset>", "utf-8")
print(f"তৈরি: {len(days)} দিন, {len(ALL)} খবর")
