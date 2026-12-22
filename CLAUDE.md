# CLAUDE.md

Static site for rootedandopen.com (Shanti O'Connor, MS, NCC), deployed by Vercel from `site/` on pushes to `main`. See `README.md` for the layout.

## `site/` is generated

`python3 tools/build.py <canvas project dir> <image blob dir>` (needs Pillow) **deletes `site/`** and rebuilds it. Neither input is in this repo: the Claude design canvas export and its `*.webp` image blobs. Ask for them before rebuilding.

- A change made only in `site/` is lost at the next rebuild. Make it in the source too:

  | Change | Source |
  |---|---|
  | Page copy and layout (home, about, offerings, library, grief ceremony) | canvas export (not in repo) |
  | Page titles, meta descriptions, emails, head CSS, inline JS, post template, 404 | `tools/build.py` |
  | Fees table on `/offerings` | `FEES` in `tools/build.py` |
  | `/book` page and "Request a session" links | `tools/booking.py` |
  | Blog posts | `content/posts.json` |
  | Fonts, tokens, component CSS, images | canvas export |
  | Favicon, robots.txt | `static/` |

- Without the canvas export, edit the matching files in `site/` by hand as well as the source, and say that no rebuild was run.
- `python3 tools/booking.py site` can run alone on an already-built site.
- `build.py` calls `eval()` on strings from the canvas export, so run it only on an export you trust.

## Adding or editing a post without a rebuild

A post appears in more than its own page. Update all of:

- `content/posts.json` (fields: `slug`, `old`, `oldslug`, `title`, `date`, `topic`, `excerpt`, `body`)
- `site/library/<slug>.html`
- `site/library.html` (newest post is the featured card; the rest are rows, those past the first 15 hidden; "Show all N posts" count; topic chips)
- `site/index.html` (three newest posts)
- "More from the library" links on other post pages
- `site/sitemap.xml`

## URLs

- `vercel.json` sets clean URLs (`/about`, not `/about.html`) and redirects old WordPress and Squarespace paths. Keep a redirect when renaming or removing a page.
- A plain local file server does not apply clean URLs or redirects.
- `static/sitemap.xml` has no effect: the build overwrites the copy with a generated sitemap. `site/sitemap.xml` is the live one.

## External services

- Booking: Acuity Scheduling embed on `/book`.
- Other forms: `mailto:` links to rootedandopen@gmail.com.
- Newsreader font: Google Fonts. Other fonts are self-hosted.
