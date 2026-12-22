#!/usr/bin/env python3
"""Build the site: src/ templates + content/ data -> dist/.

Usage: python3 tools/build.py   (standard library only; Vercel runs this on every deploy)
"""
import datetime, html, json, re, shutil, sys, urllib.parse
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC, CONTENT, OUT = ROOT / "src", ROOT / "content", ROOT / "dist"
SITE = "https://rootedandopen.com"
ROWS_SHOWN = 15
DEFAULT_FEATURED = ("/images/c28950775323235a83f9b813dd50bf4b.webp", "Two people at a white table, one holding a mug in both hands")
DEFAULT_FEATURED_OG = "/images/c28950775323235a83f9b813dd50bf4b.jpg"
DEFAULT_OG = "/images/bee08d5e43378f2142c763e3f7c12a2a.jpg"
SLUG = re.compile(r"^[\w-]+$")
# US Pacific, ignoring daylight saving: close enough to decide whether an event has passed
TODAY = (datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(hours=8)).date()


def load(name):
    return json.loads((CONTENT / name).read_text())


def text(value):
    return html.escape(str(value or ""))


def link(value):
    """Allow only web, email and same-site links."""
    value = (value or "").strip()
    if value and not re.match(r"(https?://|mailto:|/)", value):
        raise SystemExit(f"content: link must start with https://, mailto: or /: {value!r}")
    return html.escape(value)


def date(value):
    return datetime.date.fromisoformat(value[:10])


def fmt_date(value):
    d = date(value)
    return f"{d:%B} {d.day}, {d.year}"


SETTINGS = load("settings.json")
CONTACT = {k: text(SETTINGS[k]) for k in ("email", "phone", "location")}


def render(template, **values):
    """Fill {{name}} slots in one pass, so inserted content is never re-read as a slot."""
    values = {**CONTACT, **values}
    return re.sub(r"\{\{(\w+)\}\}", lambda m: str(values[m[1]]), template)


def part(part_name, **values):
    return render((SRC / "partials" / f"{part_name}.html").read_text(), **values)


def page(name):
    return (SRC / "pages" / name).read_text()


def write(path, content):
    target = OUT / path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(content)


def load_posts():
    posts = []
    for f in sorted((CONTENT / "posts").glob("*.json")):
        p = json.loads(f.read_text())
        if p.get("draft"):
            continue
        missing = [k for k in ("title", "date", "topic", "body") if not p.get(k)]
        if missing or not SLUG.match(f.stem):
            # leave one unfinished post out instead of blocking every other change
            print(f"warning: skipped {f.name} (missing {missing or 'a valid filename'})", file=sys.stderr)
            continue
        p["slug"] = f.stem
        p.setdefault("excerpt", "")
        posts.append(p)
    return sorted(posts, key=lambda p: p["date"], reverse=True)


def offerings():
    data = load("offerings.json")
    groups, n = {}, 0
    for key in ("counseling", "intuitive"):
        items = []
        for item in data[key]:
            items.append(part(f"accordion-{key}", n=n, expanded="true" if n == 0 else "false",
                              hidden="" if n == 0 else " hidden", title=text(item["title"]),
                              tag=text(item.get("tag")), description=text(item.get("description"))))
            n += 1
        groups[key] = "\n".join(items)

    events = []
    for e in load("events.json"):
        ends = e.get("end") or e.get("start") or ""
        if e.get("draft") or (ends and date(ends) < TODAY):
            continue
        events.append(e)
    events.sort(key=lambda e: e.get("start") or "9999")
    cards = []
    for e in events:
        # cards alternate between the dark and light designs
        dark = len(cards) % 2 == 0
        href, style = link(e.get("link")), "secondary" if dark else "quiet"
        if not href:
            href = f"mailto:{CONTACT['email']}?subject={urllib.parse.quote(e['title'] + ' waitlist')}"
        details = e.get("details") or " · ".join(
            x for x in (fmt_date(e["start"]) if e.get("start") else "Dates coming soon", e.get("location")) if x)
        cards.append(part("event" if dark else "event-light", ends=(e.get("end") or e.get("start") or "")[:10], details=text(details),
                          title=text(e["title"]), description=text(e.get("description")),
                          image=link(e.get("image") or DEFAULT_FEATURED[0]), image_alt=text(e.get("image_alt")),
                          style=style, link=href, button=text(e.get("button") or "Learn more")))
    events_html = "\n".join(cards) or '<p style="margin: 0; font: var(--text-body);">New dates are coming soon.</p>'

    fees = load("fees.json")
    rows = [part("fee-row", session=text(r["session"]), length=text(r.get("length")), fee=text(r.get("fee")),
                 last=" border-bottom: 1px solid var(--water-300);" if i == len(fees["rows"]) - 1 else "")
            for i, r in enumerate(fees["rows"])]
    write("offerings.html", render(page("offerings.html"), events=events_html, fees="\n            ".join(rows),
                                   fee_note=text(fees.get("note")), **groups))


def about():
    quotes = load("kind-words.json")
    figures = [part("quote", n=i, hidden="" if i == 0 else " hidden", quote=text(q["quote"]), name=text(q["name"]))
               for i, q in enumerate(quotes)]
    dots = [part("quote-dot", n=i, number=i + 1, total=len(quotes), current=' aria-current="true"' if i == 0 else "")
            for i in range(len(quotes))]
    press = load("press.json")
    rows = []
    for i, item in enumerate(press):
        title = text(item["title"])
        if item.get("url"):
            title = f'<a href="{link(item["url"])}" rel="noopener" target="_blank">{title}</a>'
        rows.append(part("press-row", title=title, outlet=text(item.get("outlet")),
                         last="border-bottom: 1px solid var(--water-300);" if i == len(press) - 1 else ""))
    write("about.html", render(page("about.html"), quotes="\n".join(figures), dots="\n".join(dots), press="\n      ".join(rows)))


def library(posts):
    rows = [part("library-row", slug=p["slug"], topic=text(p["topic"]), topic_label=text(p["topic"]),
                 date=fmt_date(p["date"]), title=text(p["title"]),
                 more=" data-more hidden" if i >= ROWS_SHOWN else "")
            for i, p in enumerate(posts[1:])]
    topics = ["All"] + sorted({p["topic"] for p in posts})
    chips = [part("chip", topic=text(t), pressed="true" if t == "All" else "false") for t in topics]
    f = posts[0]
    image, alt = (f["image"], f.get("image_alt", "")) if f.get("image") else DEFAULT_FEATURED
    featured = part("featured", slug=f["slug"], image=link(image), image_alt=text(alt), date=fmt_date(f["date"]),
                    topic=text(f["topic"]), title=text(f["title"]), excerpt=text(f["excerpt"]))
    write("library.html", render(page("library.html"), rows="\n".join(rows), chips="\n".join(chips),
                                 featured=featured, count=len(posts) - 1))

    template = (SRC / "post.html").read_text()
    for i, p in enumerate(posts):
        related = [q for q in posts if q["topic"] == p["topic"] and q is not p][:3]
        related += [q for q in posts if q is not p and q not in related][:3 - len(related)]
        links = "\n".join(part("related", slug=q["slug"], date=fmt_date(q["date"]), topic=text(q["topic"]),
                               title=text(q["title"])) for q in related)
        og = link(p.get("image")) or (DEFAULT_FEATURED_OG if i == 0 else DEFAULT_OG)
        write(f"library/{p['slug']}.html", render(
            template, slug=p["slug"], title=text(p["title"]), excerpt=text(p["excerpt"]), og_image=og,
            eyebrow=f"{fmt_date(p['date'])} · {text(p['topic'])}", body=p["body"], related=links))


def build():
    if OUT.exists():
        shutil.rmtree(OUT)
    shutil.copytree(SRC / "static", OUT)
    posts = load_posts()
    offerings()
    about()
    library(posts)
    latest = [part("home-card", slug=p["slug"], date=fmt_date(p["date"]), title=text(p["title"])) for p in posts[:3]]
    write("index.html", render(page("index.html"), latest="\n        ".join(latest)))
    for name in ("book.html", "grief-ceremony.html", "404.html"):
        write(name, render(page(name)))
    urls = ["/", "/book", "/about", "/offerings", "/grief-ceremony", "/library"] + [f"/library/{p['slug']}" for p in posts]
    write("sitemap.xml", '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
          + "".join(f"  <url><loc>{SITE}{u}</loc></url>\n" for u in urls) + "</urlset>\n")
    print(f"built {len(posts)} posts into {OUT.name}/")


if __name__ == "__main__":
    build()
