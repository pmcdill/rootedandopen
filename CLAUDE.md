# CLAUDE.md

Static site for rootedandopen.com (Shanti O'Connor, MS, NCC), deployed by Vercel on pushes to `main`. See `README.md` for the layout.

## Where to change things

| Change | Where |
|---|---|
| Posts, events, fees, offerings, kind words, press, contact details | `content/` |
| Which of those the client can edit | `.pages.yml` |
| Page copy, layout, styles | `src/pages/`, `src/post.html`, `src/partials/` |
| Listing, sorting and filtering logic | `tools/build.py` |
| Traffic counting and dashboard | `api/`, `src/static/admin/stats.html`, `src/static/track.js` |
| Fonts, tokens, component CSS, images, favicon, robots.txt | `src/static/` |

- Run `python3 tools/build.py` after any change. It deletes and rebuilds `dist/`, which is not committed. Never edit `dist/`.
- The client edits `content/` through Pages CMS, which commits to `main`. Fetch before editing content.
- A new content field needs an entry in `.pages.yml` and in `tools/build.py`.
- Some styles are inline in `src/` and repeated in `src/post.html` and `src/pages/`.

## URLs

- `vercel.json` sets clean URLs (`/about`, not `/about.html`) and redirects old WordPress and Squarespace paths. Keep a redirect when renaming or removing a page.
- A post's URL is its filename in `content/posts/`.
- A plain local file server does not apply clean URLs or redirects.

## External services

- Booking: Acuity Scheduling embed on `/book`.
- Content editing: hosted Pages CMS (app.pagescms.org).
- Traffic: Vercel Web Analytics (script in each template head). Do not add advertising pixels or Google Analytics without asking: this is a therapy practice.
- Other forms: `mailto:` links.
- Newsreader font: Google Fonts. Other fonts are self-hosted.
