#!/usr/bin/env python3
"""Free 15-minute call booking (Acuity Scheduling).

Used by build.py. Can also be run on its own to patch an already-built site:
    python3 tools/booking.py site
It points every "Request a session" button at /book and writes site/book.html.
"""
import html, re, sys
from pathlib import Path

ACUITY = "https://app.acuityscheduling.com/schedule.php?owner=41112299"
HEADER_LABEL = "Book a free call"
BUTTON_LABEL = "Book a free 15-min call"

_SESSION = r'href="mailto:rootedandopen@gmail\.com\?subject=Session%20request">Request a session</a>'

def relink(page):
    """Swap the email "Request a session" buttons for the booking page."""
    page = re.sub(r'(<a class="ro-btn ro-btn-secondary") ' + _SESSION, rf'\1 href="/book">{HEADER_LABEL}</a>', page)
    page = re.sub(r'(<a class="ro-btn ro-btn-primary") ' + _SESSION, rf'\1 href="/book">{BUTTON_LABEL}</a>', page)
    return page

BOOK_CSS = """
.ro-bar{background:rgba(250,248,245,.92);color:#142e37}
.ro-book{max-width:960px;margin:0 auto;padding:180px 24px 120px;box-sizing:border-box;display:flex;flex-direction:column;gap:24px}
.ro-book h1{margin:0;font-family:var(--font-serif);font-size:clamp(3rem,5.5vw,4.5rem);line-height:1.02;font-weight:300;letter-spacing:-0.03em;color:var(--text-primary);text-wrap:balance}
.ro-book .ro-lede{margin:0;max-width:620px;font:var(--text-body);color:var(--text-secondary)}
.ro-book .ro-eyebrow{margin:0;font-family:var(--font-display);font-size:13px;line-height:16px;font-weight:600;letter-spacing:.14em;text-transform:uppercase;color:var(--water-700)}
.ro-book-frame{margin-top:16px;padding:8px;border:1px solid var(--border-subtle);border-radius:28px;background:#fff;overflow:hidden}
.ro-book-frame iframe{display:block;width:100%;min-height:800px;border:0;border-radius:20px}
.ro-book-note{margin:0;font-size:15px;line-height:24px;color:var(--text-secondary)}
"""

def book_page(index_html):
    """Build /book from the homepage's header and footer."""
    top = index_html[:index_html.index('<main id="main">') + len('<main id="main">')]
    bottom = index_html[index_html.index('</main>'):]
    title = "Book a free 15-minute call · Rooted&Open"
    desc = "Book a free 15-minute call with Shanti O'Connor, MS, NCC to talk about what brings you here and whether working together is a good fit."
    top = re.sub(r'<title>.*?</title>', f'<title>{html.escape(title)}</title>', top, count=1)
    top = re.sub(r'(<meta (?:name="description"|property="og:description") content=")[^"]*"', lambda m: m[1] + html.escape(desc) + '"', top)
    top = re.sub(r'(<meta property="og:title" content=")[^"]*"', lambda m: m[1] + html.escape(title) + '"', top)
    top = top.replace('<link rel="canonical" href="https://rootedandopen.com/">', '<link rel="canonical" href="https://rootedandopen.com/book">')
    top = top.replace('<meta property="og:url" content="https://rootedandopen.com/">', '<meta property="og:url" content="https://rootedandopen.com/book">')
    top = top.replace("</style>", BOOK_CSS + "</style>", 1)
    main = f"""
  <section class="ro-book" aria-labelledby="book-h">
    <p class="ro-eyebrow">Free · 15 minutes</p>
    <h1 id="book-h">Book a free <em style="font-style: italic; white-space: nowrap;">15-minute</em> <em style="font-style: italic;">call.</em></h1>
    <p class="ro-lede">A short call to talk about what brings you here, answer your questions, and see whether working together feels like a good fit. There's no cost and no commitment.</p>
    <div class="ro-book-frame">
      <iframe src="{ACUITY}&amp;ref=embedded_csp" title="Book a free 15-minute call with Shanti" loading="lazy"></iframe>
    </div>
    <p class="ro-book-note">Calendar not loading? <a href="{ACUITY}" target="_blank" rel="noopener">Open the booking page in a new tab</a>, or email <a href="mailto:rootedandopen@gmail.com">rootedandopen@gmail.com</a>.</p>
  </section>
<script src="https://embed.acuityscheduling.com/js/embed.js" async></script>
"""
    return top + main + bottom

def apply(out):
    out = Path(out)
    for f in out.rglob("*.html"):
        if f.name == "book.html":
            continue
        s = f.read_text()
        t = relink(s)
        if t != s:
            f.write_text(t)
    (out / "book.html").write_text(book_page((out / "index.html").read_text()))
    sm = out / "sitemap.xml"
    if sm.exists() and "/book<" not in sm.read_text():
        sm.write_text(sm.read_text().replace("<loc>https://rootedandopen.com/about</loc>", "<loc>https://rootedandopen.com/book</loc></url>\n  <url><loc>https://rootedandopen.com/about</loc>", 1))
    left = [str(f) for f in out.rglob("*.html") if "Session%20request" in f.read_text()]
    if left:
        raise SystemExit(f"booking: email session buttons left in {left}")
    print("booking: /book written, session buttons relinked")

if __name__ == "__main__":
    apply(sys.argv[1] if len(sys.argv) > 1 else "site")
