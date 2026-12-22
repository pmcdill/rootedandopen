#!/usr/bin/env python3
"""Convert the Rooted&Open design-canvas artboards (.dc.html) into a static site.

Usage: python3 tools/build.py <canvas-project-dir> <blob-dir>
Writes the finished site into ./site
"""
import datetime, html, json, re, shutil, sys
from pathlib import Path
from PIL import Image

SRC = Path(sys.argv[1])
BLOBS = Path(sys.argv[2])
ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "site"
# Blog posts migrated from the old Squarespace site (see README). Newest first.
POSTS = sorted(json.loads((ROOT / "content" / "posts.json").read_text()), key=lambda p: p["date"], reverse=True)
TOPICS = ["All"] + sorted({p["topic"] for p in POSTS})
FEATURED_IMG = ("c28950775323235a83f9b813dd50bf4b", "Two people at a white table, one holding a mug in both hands")
ROWS_SHOWN = 15

def fmt_date(d):
    dt = datetime.date.fromisoformat(d)
    return f"{dt:%B} {dt.day}, {dt.year}"

EMAIL = "rootedandopen@gmail.com"
MAIL_SESSION = f"mailto:{EMAIL}?subject=Session%20request"
MAIL_WAITLIST = f"mailto:{EMAIL}?subject=Rooted%20in%20Love%20waitlist"
MAIL_LETTERS = f"mailto:{EMAIL}?subject=Add%20me%20to%20the%20Rooted%26Open%20letters"
SITE = "https://rootedandopen.com"

PAGES = {
    "Home-D-Tidewater.dc.html": ("index.html", "/", "Rooted&Open · Counseling, intuitive healing and ceremony in Bend, Oregon",
        "Shanti O'Connor, MS, NCC offers trauma-informed counseling, intuitive healing and community ceremony for individuals, couples and groups in Bend, Oregon and online."),
    "About.dc.html": ("about.html", "/about", "About Shanti O'Connor · Rooted&Open",
        "Shanti O'Connor is a therapist, intuitive healer and grief tender who has guided people in Bend, Oregon and online for nearly two decades."),
    "Offerings.dc.html": ("offerings.html", "/offerings", "Offerings · Rooted&Open",
        "Counseling, intuitive work, and circles and ceremony with Shanti O'Connor. Sessions in Bend, Oregon or remotely by video or phone."),
    "Journal.dc.html": ("library.html", "/library", "Library · Rooted&Open",
        "Writing, videos and conversations on the body, grief, relationships and the unseen from Shanti O'Connor."),
    "GriefCeremony.dc.html": ("grief-ceremony.html", "/grief-ceremony", "Community Grief Ceremony · Feb 25–27, 2027 · Bend, Oregon",
        "A three-day community grief ceremony in Bend, Oregon, inspired by the teachings of Sobonfu Somé. Feb 25–27, 2027 at Unity Community of Central Oregon."),
}
LINKS = {f: url for f, (_, url, _, _) in PAGES.items()}

OG_IMAGE = {"index.html": "39b75abd46e8b7ecf96478112eb14f28", "about.html": "fe505e4440a746c5080dd22179b04ff8",
            "offerings.html": "ce195c06ddfebdf6e9eb740718a89e41", "library.html": "bee08d5e43378f2142c763e3f7c12a2a",
            "grief-ceremony.html": "e040d1beec2e22b5b4aeecfa0210721f"}

# ---------------------------------------------------------------- assets
def build_assets():
    if OUT.exists():
        shutil.rmtree(OUT)
    (OUT / "assets/fonts").mkdir(parents=True)
    (OUT / "images").mkdir()
    ds = SRC / "ds/rootedopen"
    for f in (ds / "fonts").glob("*.ttf"):
        shutil.copy(f, OUT / "assets/fonts" / f.name)
    tokens = (ds / "tokens.css").read_text().replace('url("fonts/', 'url("/assets/fonts/')
    bundle = (ds / "components/bundle.css").read_text()
    bundle = re.sub(r'@import url\([^)]*\);\n?', '', bundle)          # Newsreader is linked in <head>
    bundle = re.sub(r'\.ro-card[^{]*\{[^}]*\}\n?', '', bundle)       # unused component styles that collide
    bundle = re.sub(r'\.ro-row \{[^}]*\}\n?', '', bundle)
    (OUT / "assets/tokens.css").write_text(tokens)
    (OUT / "assets/components.css").write_text(bundle)
    for b in BLOBS.glob("*.webp"):
        im = Image.open(b)
        if im.width > 2000:
            im = im.resize((2000, round(im.height * 2000 / im.width)), Image.LANCZOS)
        im.save(OUT / "images" / b.name, "WEBP", quality=80, method=6)
        og = im.convert("RGB")
        og.thumbnail((1200, 1200))
        og.save(OUT / "images" / (b.stem + ".jpg"), "JPEG", quality=82)

# ---------------------------------------------------------------- shared transforms
BTN_RE = re.compile(r'<x-import component-from-global-scope="RootedOpen\.Button" variant="(\w+)" href="([^"]*)">(.*?)</x-import>', re.S)
TAG_RE = re.compile(r'<x-import component-from-global-scope="RootedOpen\.Tag" tone="(\w+)">(.*?)</x-import>', re.S)

def fix_href(h, label=""):
    if h in LINKS:
        return LINKS[h]
    if h == "#contact" and "waitlist" in label.lower():
        return MAIL_WAITLIST
    if h == "#contact" and label:
        return MAIL_SESSION
    return h

def transform(markup):
    markup = BTN_RE.sub(lambda m: f'<a class="ro-btn ro-btn-{m[1]}" href="{fix_href(m[2], m[3])}">{m[3]}</a>', markup)
    markup = TAG_RE.sub(lambda m: f'<span class="ro-tag ro-tag-{m[1]}">{m[2]}</span>', markup)
    markup = re.sub(r'href="([A-Za-z-]+\.dc\.html)(#[\w-]+)?"', lambda m: f'href="{LINKS[m[1]]}{m[2] or ""}"', markup)
    markup = re.sub(r'/_blob/([0-9a-f]{32})', r'/images/\1.webp', markup)
    # canvas-only fixed widths -> fluid
    markup = re.sub(r'(?<![-\w])width: (\d{3,4})px', lambda m: f'width: 100%; max-width: {m[1]}px' if int(m[1]) >= 400 else m[0], markup)
    markup = re.sub(r'(?<![-\w])height: (\d{3,4})px;? ?', lambda m: '' if int(m[1]) >= 400 else m[0], markup)
    # editor-only attributes
    markup = re.sub(r'\s(?:data-orn|hint-[\w-]+)="[^"]*"', '', markup)
    # images: lazy-load everything below the hero
    markup = re.sub(r'<img (?![^>]*class="ro-drift")', '<img loading="lazy" decoding="async" ', markup)
    return markup

def head(file, title, desc, url, styles, og=None, kind="website"):
    og = og or OG_IMAGE[file]
    return f'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)}</title>
<meta name="description" content="{html.escape(desc)}">
<link rel="canonical" href="{SITE}{url}">
<meta property="og:type" content="{kind}">
<meta property="og:site_name" content="Rooted&amp;Open">
<meta property="og:title" content="{html.escape(title)}">
<meta property="og:description" content="{html.escape(desc)}">
<meta property="og:url" content="{SITE}{url}">
<meta property="og:image" content="{SITE}/images/{og}.jpg">
<meta name="twitter:card" content="summary_large_image">
<meta name="theme-color" content="#142e37">
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Newsreader:ital,opsz,wght@0,6..72,300;0,6..72,400;1,6..72,300;1,6..72,400&amp;display=swap">
<link rel="preload" href="/assets/fonts/ProzaLibre-Regular.ttf" as="font" type="font/ttf" crossorigin>
<link rel="stylesheet" href="/assets/tokens.css">
<link rel="stylesheet" href="/assets/components.css">
<style>
{styles}
.ro-skip{{position:absolute;left:16px;top:-60px;z-index:100;padding:10px 16px;border-radius:9999px;background:#142e37;color:#faf8f5;font-family:var(--font-display);font-size:14px;font-weight:600;text-decoration:none}}
.ro-skip:focus{{top:16px;color:#faf8f5}}
img{{max-width:100%}}
[hidden]{{display:none!important}}
/* the scroll-driven header tint is off for reduced motion, so keep the bar readable */
@media (prefers-reduced-motion: reduce){{.ro-bar{{background:rgba(250,248,245,.95)!important;color:#142e37!important}}}}
/* canvas sections set 0 side padding at 1200px; give them a gutter on smaller screens */
@media (max-width: 1260px){{main section#work,main [style*="padding-left: 0px"],main [style*="padding-right: 0px"]{{padding-left:24px!important;padding-right:24px!important;box-sizing:border-box}}main section,main section > div{{box-sizing:border-box}}}}
/* mobile menu */
.ro-menu-btn{{display:none;align-items:center;gap:8px;min-height:40px;padding:0 4px;border:0;background:transparent;color:inherit;font-family:var(--font-display);font-size:13px;font-weight:600;letter-spacing:.12em;text-transform:uppercase;cursor:pointer}}
.ro-menu-btn svg{{display:block}}
.ro-menu-btn:focus-visible{{outline:2px solid currentColor;outline-offset:2px}}
@media (max-width: 860px){{
.ro-menu-btn{{display:inline-flex}}
.ro-bar-in{{flex-wrap:wrap}}
.ro-hdr .ro-nav{{display:none!important;flex-basis:100%;flex-direction:column;align-items:flex-start!important;gap:20px!important;padding:16px 0 24px}}
.ro-hdr.is-open .ro-bar{{background:rgba(20,46,55,.97);color:#f6f2f9}}
.ro-hdr.is-open .ro-nav{{display:flex!important}}
}}
</style>
</head>
<body>
<a class="ro-skip" href="#main">Skip to content</a>
'''

def split(src):
    s = src.read_text()
    styles = re.search(r'<helmet>.*?<style>(.*?)</style>.*?</helmet>', s, re.S)[1].strip()
    body = s[s.index('</helmet>') + len('</helmet>'):s.index('</x-dc>')].strip()
    body = re.sub(r'\s(?:hint-[\w-]+)="[^"]*"', '', body)
    return styles, body

MENU_BTN = ('<button class="ro-menu-btn" type="button" aria-expanded="false" aria-controls="site-nav">Menu'
            '<svg aria-hidden="true" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"><path d="M4 8h16M4 16h16"></path></svg></button>')
MENU_JS = '''<script>
(function () {
  var hdr = document.querySelector('.ro-hdr'), btn = hdr && hdr.querySelector('.ro-menu-btn');
  if (!btn) return;
  btn.addEventListener('click', function () {
    var open = hdr.classList.toggle('is-open');
    btn.setAttribute('aria-expanded', open ? 'true' : 'false');
  });
  hdr.querySelectorAll('.ro-nav a').forEach(function (a) { a.addEventListener('click', function () { hdr.classList.remove('is-open'); btn.setAttribute('aria-expanded', 'false'); }); });
})();
</script>'''

def add_menu(body):
    body, n = re.subn(r'(<a class="ro-logo"[^>]*>.*?</a>)\s*<nav class="ro-nav"', r'\1\n      ' + MENU_BTN.replace('\\', r'\\') + '\n      <nav id="site-nav" class="ro-nav"', body, count=1, flags=re.S)
    if not n:
        raise SystemExit("header markup changed; update add_menu")
    return body

def mark_main(body):
    # header stays outside <main>; everything else inside
    i = body.index('</header>') + len('</header>')
    j = body.index('  <section id="contact"')
    return body[:i] + '\n<main id="main">\n' + body[i:j] + '</main>\n<footer>\n' + body[j:]

def finish(body):
    # close the footer before the page wrapper div closes
    k = body.rstrip().rfind('</div>')
    return body[:k] + '</footer>\n' + body[k:]

# ---------------------------------------------------------------- page specifics
ACC_BTN = re.compile(r'<sc-for list="\{\{(\w+)\}\}" as="it">\s*(.*?)\s*</sc-for>', re.S)

# Session fees shown on /offerings; these replace the canvas table's rows.
FEES = [
    ("Counseling", "60 minutes", "$150"),
    ("Energy healing", "60 minutes", "$150"),
    ("Intuitive/psychic reading", "60 minutes", "$150"),
    ("Astrology/Human Design reading", "60 minutes", "$150"),
    ("Couples therapy", "90 minutes", "$175"),
]

def fee_rows(body):
    def render(m):
        rows = []
        for i, (name, length, fee) in enumerate(FEES):
            last = " border-bottom: 1px solid var(--water-300);" if i == len(FEES) - 1 else ""
            rows.append(f'<tr style="border-top: 1px solid var(--water-300);{last}"><td style="padding: 18px 0;">{name}</td>'
                        f'<td style="padding: 18px 12px; white-space: nowrap;">{length}</td><td style="padding: 18px 0; text-align: right;">{fee}</td></tr>')
        return m[1] + "\n            " + "\n            ".join(rows) + "\n          " + m[2]
    body, n = re.subn(r'(<section id="fees".*?<tbody>).*?(</tbody>)', render, body, count=1, flags=re.S)
    if not n:
        raise SystemExit("offerings: fees table markup changed; update tools/build.py")
    return body

def offerings(body, script):
    data = {}
    for key in ("counseling", "intuitive"):
        m = re.search(key + r": this\.build\('\w', \[(.*?)\]\)", script, re.S)
        data[key] = eval("[" + m[1] + "]")
    n = 0
    def render(m):
        nonlocal n
        tpl, out = m[2], []
        for title, meta, desc in data[m[1]]:
            open_ = n == 0
            item = tpl
            item = item.replace('aria-expanded="{{it.expanded}}" onClick="{{it.toggle}}"',
                                f'aria-expanded="{"true" if open_ else "false"}" aria-controls="acc-{n}" id="acc-btn-{n}"')
            item = item.replace('{{it.title}}', html.escape(title)).replace('{{it.meta}}', html.escape(meta))
            item = item.replace(' transform: {{it.rot}};', '')
            item = re.sub(r'<sc-if value="\{\{it\.open\}\}">\s*(<p class="ro-acc-body")(.*?)>\{\{it\.body\}\}</p>\s*</sc-if>',
                          lambda p: f'{p[1]} id="acc-{n}" role="region" aria-labelledby="acc-btn-{n}"{"" if open_ else " hidden"}{p[2]}>{html.escape(desc)}</p>', item, flags=re.S)
            out.append(item)
            n += 1
        return "\n".join(out)
    body = ACC_BTN.sub(render, body)
    body = body.replace('[NEXT DATES]', 'Next dates coming soon')
    js = '''<script>
document.querySelectorAll('.ro-acc').forEach(function (btn) {
  btn.addEventListener('click', function () {
    var open = btn.getAttribute('aria-expanded') === 'true';
    document.querySelectorAll('.ro-acc').forEach(function (b) {
      b.setAttribute('aria-expanded', 'false');
      document.getElementById(b.getAttribute('aria-controls')).hidden = true;
    });
    if (!open) {
      btn.setAttribute('aria-expanded', 'true');
      document.getElementById(btn.getAttribute('aria-controls')).hidden = false;
    }
  });
});
</script>'''
    css = '.ro-acc[aria-expanded="true"] .ro-acc-icon{transform:rotate(180deg)}'
    return fee_rows(body), js, css

def about(body, script):
    quotes = eval(re.search(r'var data = (\[.*?\]);', script, re.S)[1].replace("{ text:", "{ 'text':").replace(", cite:", ", 'cite':"))
    m = re.search(r'<sc-for list="\{\{quotes\}\}" as="q">\s*<sc-if value="\{\{q\.active\}\}">\s*(.*?)\s*</sc-if>\s*</sc-for>', body, re.S)
    figs = []
    for k, q in enumerate(quotes):
        f = m[1].replace('<figure class="ro-quote"', f'<figure class="ro-quote" data-quote="{k}"{"" if k == 0 else " hidden"}')
        f = f.replace('{{q.text}}', html.escape(q['text'])).replace('{{q.cite}}', html.escape(q['cite']))
        figs.append(f)
    body = body[:m.start()] + '<div aria-live="polite">' + "\n".join(figs) + '</div>' + body[m.end():]
    m = re.search(r'<sc-for list="\{\{quotes\}\}" as="q">\s*(.*?)\s*</sc-for>', body, re.S)
    dots = []
    for k in range(len(quotes)):
        d = m[1].replace('aria-label="{{q.label}}" onClick="{{q.pick}}"', f'aria-label="Show quote {k+1} of {len(quotes)}" data-dot="{k}"{" aria-current=\"true\"" if k == 0 else ""}')
        d = d.replace(' background: {{q.fill}};', '')
        dots.append(d)
    body = body[:m.start()] + "\n".join(dots) + body[m.end():]
    body = body.replace('onClick="{{prev}}"', 'data-step="-1"').replace('onClick="{{next}}"', 'data-step="1"')
    # drop the press placeholder row
    body, n = re.subn(r'\s*<div style="[^"]*">\s*<span style="[^"]*">\[MORE PRESS ITEMS[^<]*</span>\s*</div>', '', body)
    if n:  # the remaining press row becomes the last one, so give it the closing rule
        body = body.replace('padding: 28px 0; border-top: 1px solid var(--water-300);">', 'padding: 28px 0; border-top: 1px solid var(--water-300); border-bottom: 1px solid var(--water-300);">', 1)
    js = '''<script>
(function () {
  var figs = document.querySelectorAll('[data-quote]'), dots = document.querySelectorAll('[data-dot]'), i = 0;
  function show(n) {
    i = (n + figs.length) % figs.length;
    figs.forEach(function (f, k) { f.hidden = k !== i; });
    dots.forEach(function (d, k) { if (k === i) d.setAttribute('aria-current', 'true'); else d.removeAttribute('aria-current'); });
  }
  dots.forEach(function (d) { d.addEventListener('click', function () { show(+d.dataset.dot); }); });
  document.querySelectorAll('[data-step]').forEach(function (b) { b.addEventListener('click', function () { show(i + (+b.dataset.step)); }); });
})();
</script>'''
    css = '.ro-dotbtn{background:transparent}.ro-dotbtn[aria-current="true"]{background:var(--water-700)}'
    return body, js, css

ROW_TITLE = re.compile(r'<span (style="[^"]*?)font-size: 28px; line-height: 36px;([^"]*)">([^<]*)</span>')
ROW_CSS = ('.ro-post{transition:transform .35s ease,background-color .2s ease}'
           '.ro-post:hover,.ro-post:focus-visible{background-color:var(--iris-100)}'
           '.ro-post:hover h3,.ro-post:focus-visible h3{text-decoration:underline;text-decoration-thickness:1px;text-underline-offset:4px}'
           '.ro-post:focus-visible{outline:2px solid var(--water-700);outline-offset:-2px}')

def library(body, script):
    m = re.search(r'<sc-for list="\{\{chips\}\}" as="c">\s*(.*?)\s*</sc-for>', body, re.S)
    chips = []
    for t in TOPICS:
        c = m[1].replace('aria-pressed="{{c.pressed}}" onClick="{{c.pick}}"', f'aria-pressed="{"true" if t == "All" else "false"}" data-topic="{t}"')
        c = c.replace(' border: 1.5px solid {{c.border}}; background: {{c.bg}}; color: {{c.fg}};', ' border: 1.5px solid;')
        chips.append(c.replace('{{c.label}}', t))
    body = body[:m.start()] + "\n".join(chips) + body[m.end():]
    m = re.search(r'<sc-for list="\{\{posts\}\}" as="p">\s*(.*?)\s*</sc-for>', body, re.S)
    if '<a class="ro-hrow ro-in" href="#posts"' not in m[1]:
        raise SystemExit("library: post row markup changed; update tools/build.py")
    rows = []
    for i, p in enumerate(POSTS[1:]):
        more = ' data-more hidden' if i >= ROWS_SHOWN else ''
        r = m[1].replace('<a class="ro-hrow ro-in" href="#posts"', f'<a class="ro-hrow ro-in ro-post" href="/library/{p["slug"]}" data-topic="{p["topic"]}"{more}')
        r = r.replace('padding: 30px 8px;', 'padding: 24px 16px;')
        r = r.replace('{{p.date}}', fmt_date(p["date"])).replace('{{p.title}}', html.escape(p["title"])).replace('{{p.topic}}', p["topic"])
        r, k = ROW_TITLE.subn(r'<h3 \1margin: 0; font-size: 22px; line-height: 30px;\2">\3</h3>', r)
        if not k:
            raise SystemExit("library: post row title markup changed; update tools/build.py")
        rows.append(r)
    body = body[:m.start()] + "\n".join(rows) + body[m.end():]
    body = re.sub(r'<sc-if value="\{\{empty\}\}">\s*(<p )(.*?</p>)\s*</sc-if>',
                  r'\1data-empty hidden \2' + f'\n    <div style="padding-top: 8px;"><button class="ro-btn ro-btn-quiet" type="button" data-show-all>Show all {len(POSTS) - 1} posts</button></div>', body, flags=re.S)
    # newsletter: email link instead of a form until a list provider is chosen
    body = re.sub(r'<sc-if value="\{\{sent\}\}">.*?</sc-if>\s*<sc-if value="\{\{notSent\}\}">.*?</sc-if>',
                  f'<a class="ro-btn ro-btn-primary" href="{MAIL_LETTERS}">Email me to join the list</a>', body, flags=re.S)
    # featured card = newest post
    f = POSTS[0]
    card = f"""<a class="ro-hcard ro-reveal" href="/library/{f['slug']}" style="display: flex; flex-wrap: wrap; align-items: stretch; gap: 40px 64px; color: var(--water-900); text-decoration: none;">
      <span class="ro-imgwrap" style="flex: 0 1 440px; min-width: 0; min-height: 260px; position: relative; border-radius: 28px;"><img src="/_blob/{FEATURED_IMG[0]}" alt="{FEATURED_IMG[1]}" style="position: absolute; top: 0; left: 0; width: 100%; height: 100%; object-fit: cover;"></span>
      <span style="flex: 1 1 400px; min-width: 0; display: flex; flex-direction: column; justify-content: center; gap: 20px;">
        <span style="font-family: var(--font-display); font-size: 13px; line-height: 16px; font-weight: 600; letter-spacing: 0.14em; text-transform: uppercase; color: var(--water-700);">Latest · {fmt_date(f['date'])} · {f['topic']}</span>
        <span style="font-family: var(--font-serif); font-size: 28px; line-height: 36px; font-weight: 300;">{html.escape(f['title'])}</span>
        <span style="font: var(--text-body); color: var(--water-700);">{html.escape(f['excerpt'])}</span>
        <span style="padding-top: 4px;"><span class="ro-btn ro-btn-quiet">Read the post</span></span>
      </span>
    </a>"""
    body, n = re.subn(r'<a class="ro-hcard ro-reveal" href="#posts".*?</a>', lambda _: card, body, count=1, flags=re.S)
    if not n:
        raise SystemExit("library: featured card markup changed; update tools/build.py")
    js = """<script>
(function () {
  var chips = document.querySelectorAll('.ro-chip[data-topic]'), rows = document.querySelectorAll('.ro-post'),
      empty = document.querySelector('[data-empty]'), more = document.querySelector('[data-show-all]'), all = false, topic = 'All';
  function apply() {
    var shown = 0;
    rows.forEach(function (r) {
      var on = (topic === 'All' || r.dataset.topic === topic) && (topic !== 'All' || all || !r.hasAttribute('data-more'));
      r.hidden = !on; if (on) shown++;
    });
    empty.hidden = shown > 0;
    more.parentNode.hidden = all || topic !== 'All';
  }
  chips.forEach(function (c) {
    c.addEventListener('click', function () {
      topic = c.dataset.topic;
      chips.forEach(function (x) { x.setAttribute('aria-pressed', x === c ? 'true' : 'false'); });
      apply();
    });
  });
  more.addEventListener('click', function () { all = true; apply(); });
})();
</script>"""
    css = '.ro-chip{background:transparent;color:var(--water-900);border-color:var(--water-300)}.ro-chip[aria-pressed="true"]{background:var(--water-900);color:#faf8f5;border-color:var(--water-900)}' + ROW_CSS
    return body, js, css

def home(body, script):
    # The approach flower sits beside the statement; on the canvas it was absolutely placed.
    body, n = re.subn(r'<div style="position: relative; width: 847px; max-width: 100%;">',
                      '<div class="ro-approach" style="display: flex; align-items: center; gap: 14px; width: 100%;">', body)
    body, k = re.subn(r'(<img src="/_blob/62766e31bbe3f3e24659b6fc9053d4b3"[^>]*?) style="[^"]*"',
                      r'\1 class="ro-flower" style="flex: 0 0 auto; width: 344px; height: 344px; object-fit: contain;"', body)
    if not (n and k):
        raise SystemExit("home: approach flower markup changed; update tools/build.py")
    # hero: the canvas gives the heading row a fixed height with the heading pinned to the top;
    # keep that as a minimum so the top alignment survives the fixed-height cleanup
    body, n = re.subn(r'(justify-content: space-between; gap: 40px;) height: 437px', r'\1 min-height: 437px', body, count=1)
    if not n:
        raise SystemExit("home: hero markup changed; update tools/build.py")
    # "From the library": the three newest posts
    m = re.search(r'(<section id="journal".*?<div class="ro-reveal"[^>]*>)(.*?)(\s*</div>\s*</section>)', body, re.S)
    tpl = re.search(r'<a class="ro-hrow" href="Journal.dc.html".*?</a>', m[2], re.S)
    if not tpl:
        raise SystemExit("home: library cards markup changed; update tools/build.py")
    cards = []
    for p in POSTS[:3]:
        c = tpl[0].replace('href="Journal.dc.html"', f'href="/library/{p["slug"]}"')
        c = re.sub(r'(<span[^>]*>)[^<]*(</span>)', lambda x, it=iter([fmt_date(p["date"]), html.escape(p["title"])]): x[1] + next(it) + x[2], c, count=2)
        cards.append(c)
    body = body[:m.start(2)] + "\n        " + "\n        ".join(cards) + body[m.end(2):]
    css = '@media (max-width: 1100px){.ro-flower{display:none}}'
    return body, '', css

SPECIFIC = {"Offerings.dc.html": offerings, "About.dc.html": about, "Journal.dc.html": library, "Home-D-Tidewater.dc.html": home}

# ---------------------------------------------------------------- library posts
POST_CSS = """
.ro-bar{background:rgba(250,248,245,.92);color:#142e37}
.ro-post-head{max-width:760px;margin:0 auto;padding:200px 24px 56px;display:flex;flex-direction:column;gap:20px;box-sizing:border-box}
.ro-post-head h1{margin:0;font-family:var(--font-serif);font-size:clamp(2.5rem,5vw,4rem);line-height:1.08;font-weight:300;letter-spacing:-0.02em;color:var(--text-primary);text-wrap:balance}
.ro-eyebrow{margin:0;font-family:var(--font-display);font-size:13px;line-height:16px;font-weight:600;letter-spacing:.14em;text-transform:uppercase;color:var(--water-700)}
.ro-back{align-self:flex-start;font-family:var(--font-display);font-size:13px;line-height:16px;font-weight:600;letter-spacing:.12em;text-transform:uppercase;color:var(--water-700);text-decoration:none}
.ro-back:hover{text-decoration:underline}
.ro-prose{max-width:760px;margin:0 auto;padding:0 24px 120px;box-sizing:border-box;font:var(--text-body);color:var(--text-primary);overflow-wrap:anywhere}
.ro-prose p{margin:0 0 1.15em}
.ro-prose h2,.ro-prose h3,.ro-prose h4{margin:1.8em 0 .6em;font-family:var(--font-serif);font-weight:300;line-height:1.2;color:var(--text-primary)}
.ro-prose h2{font-size:34px}.ro-prose h3{font-size:28px}.ro-prose h4{font-size:24px}
.ro-prose ul,.ro-prose ol{margin:0 0 1.15em;padding-left:1.4em}
.ro-prose li{margin:.35em 0}.ro-prose li p{margin:0}
.ro-prose strong{font-weight:600}
.ro-prose a{color:var(--water-700);text-decoration:underline;text-underline-offset:3px}
.ro-prose blockquote{margin:1.5em 0;padding-left:20px;border-left:2px solid var(--iris-300)}
.ro-related{max-width:1200px;margin:0 auto;padding:96px 24px 160px;border-top:1px solid var(--border-strong);display:flex;flex-direction:column;gap:40px;box-sizing:border-box}
.ro-related h2{margin:0;font-family:var(--font-serif);font-size:clamp(2.25rem,4vw,3.25rem);line-height:1.1;font-weight:300}
.ro-related-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:40px}
.ro-related-grid a{display:flex;flex-direction:column;gap:8px;margin:0 -16px;padding:24px 16px;border-top:1px solid var(--border-strong);border-radius:0 0 16px 16px;text-decoration:none;color:var(--text-primary);transition:background-color .2s ease,border-color .2s ease}
.ro-related-grid a span{font-size:14px;line-height:20px;color:var(--text-muted)}
.ro-related-grid h3{margin:0;font-family:var(--font-serif);font-size:24px;line-height:1.25;font-weight:300}
.ro-related-grid a:hover,.ro-related-grid a:focus-visible{background-color:var(--iris-100);border-top-color:var(--water-900);color:var(--text-primary)}
.ro-related-grid a:hover h3,.ro-related-grid a:focus-visible h3{text-decoration:underline;text-decoration-thickness:1px;text-underline-offset:4px}
.ro-related-grid a:focus-visible{outline:2px solid var(--water-700);outline-offset:2px}
"""

def build_posts(lib_styles, lib_body):
    top = lib_body[:lib_body.index('<main id="main">') + len('<main id="main">')]
    bottom = lib_body[lib_body.index('</main>'):]
    (OUT / "library").mkdir(exist_ok=True)
    for p in POSTS:
        related = [q for q in POSTS if q["topic"] == p["topic"] and q is not p][:3]
        related += [q for q in POSTS if q is not p and q not in related][:3 - len(related)]
        rel = "\n".join(f'      <a href="/library/{q["slug"]}"><span>{fmt_date(q["date"])} · {q["topic"]}</span><h3>{html.escape(q["title"])}</h3></a>' for q in related)
        main = f"""
  <article>
    <header class="ro-post-head">
      <a class="ro-back" href="/library">← Library</a>
      <p class="ro-eyebrow">{fmt_date(p["date"])} · {p["topic"]}</p>
      <h1>{html.escape(p["title"])}</h1>
    </header>
    <div class="ro-prose">
{p["body"]}
    </div>
  </article>
  <section class="ro-related" aria-labelledby="more-h">
    <h2 id="more-h">More from the library</h2>
    <div class="ro-related-grid">
{rel}
    </div>
  </section>
"""
        page = head("library.html", f'{p["title"]} · Rooted&Open', p["excerpt"], f'/library/{p["slug"]}',
                    lib_styles + "\n" + POST_CSS, og=FEATURED_IMG[0] if p is POSTS[0] else None, kind="article")
        (OUT / "library" / f'{p["slug"]}.html').write_text(page + top + main + bottom + "\n" + MENU_JS + "\n</body>\n</html>\n")
    print(f"wrote {len(POSTS)} library posts")

# ---------------------------------------------------------------- build
def build():
    build_assets()
    for src_name, (out_name, url, title, desc) in PAGES.items():
        src = SRC / src_name
        text = src.read_text()
        script = re.search(r'<script type="text/x-dc"[^>]*>(.*?)</script>', text, re.S)[1]
        styles, body = split(src)
        js, css = "", ""
        if src_name in SPECIFIC:
            body, js, css = SPECIFIC[src_name](body, script)
        body = transform(body)
        body = add_menu(body)
        body = mark_main(body)
        body = finish(body)
        # pages are full-bleed: drop the canvas root's fixed height
        body = re.sub(r'^(<div style="[^"]*?); height: \d+px', r'\1', body)
        body = body.replace('[FEE]', 'Inquire').replace('[LENGTH]', 'Varies')
        left = re.findall(r'\{\{[^}]+\}\}|<sc-|<x-import|\.dc\.html|/_blob/', body)
        if left:
            raise SystemExit(f"{src_name}: unconverted template bits: {sorted(set(left))}")
        (OUT / out_name).write_text(head(out_name, title, desc, url, styles + "\n" + css) + body + "\n" + MENU_JS + "\n" + js + "\n</body>\n</html>\n")
        print("wrote", out_name)
        if out_name == "library.html":
            library_shell = (styles, body)
    build_posts(*library_shell)
    for f in (ROOT / "static").iterdir():
        shutil.copy(f, OUT / f.name)
    urls = ["/", "/about", "/offerings", "/grief-ceremony", "/library"] + [f"/library/{p['slug']}" for p in POSTS]
    (OUT / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + "".join(f"  <url><loc>{SITE}{u}</loc></url>\n" for u in urls) + "</urlset>\n")
    idx = (OUT / "index.html").read_text()
    top = idx[:idx.index('<main id="main">') + len('<main id="main">')]
    bottom = idx[idx.index('</main>'):]
    top = top.replace("<title>" + html.escape(PAGES["Home-D-Tidewater.dc.html"][2]) + "</title>", "<title>Page not found · Rooted&amp;Open</title>")
    top = re.sub(r'<link rel="canonical"[^>]*>\n', '', top)
    nf = '''
  <section style="max-width: 1200px; margin: 0 auto; padding: 200px 24px 160px; display: flex; flex-direction: column; gap: 24px;">
    <p style="margin: 0; font-family: var(--font-display); font-size: 13px; line-height: 16px; font-weight: 600; letter-spacing: 0.14em; text-transform: uppercase; color: var(--water-700);">Page not found</p>
    <h1 style="margin: 0; font-family: var(--font-serif); font-size: clamp(3rem, 5.5vw, 4.5rem); line-height: 1; font-weight: 300; letter-spacing: -0.03em; color: var(--text-primary);">This path has <em>wandered off.</em></h1>
    <p style="margin: 0; max-width: 560px; font: var(--text-body); color: var(--text-secondary);">The page you were looking for has moved or no longer exists. Most of the old pages now live on Offerings and About.</p>
    <div style="display: flex; flex-wrap: wrap; gap: 12px; padding-top: 8px;"><a class="ro-btn ro-btn-primary" href="/">Go home</a><a class="ro-btn ro-btn-quiet" href="/offerings">See offerings</a></div>
  </section>
'''
    # the 404 has no photo hero, so keep the header dark from the start
    top = top.replace("</style>", ".ro-bar{background:rgba(250,248,245,.92);color:#142e37}\n</style>", 1)
    (OUT / "404.html").write_text(top + nf + bottom)
    print("wrote 404.html")
    import booking
    booking.apply(OUT)

if __name__ == "__main__":
    build()
