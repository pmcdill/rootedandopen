# Rooted & Open — rootedandopen.com

Static site for Shanti O'Connor, MS, NCC. Hosted on Vercel; output lives in `site/`.

## Layout
- `site/` — the built, deployable site (HTML, CSS, fonts, images). Vercel serves this folder.
- `tools/build.py` — regenerates `site/` from the Claude design canvas export.
- `static/` — favicon, robots.txt, sitemap.xml (copied into `site/` on build).
- `vercel.json` — clean URLs, cache headers, and redirects from the old WordPress paths.

## Updating
1. Edit the design canvas, then download its project files.
2. `python3 tools/build.py <canvas project dir> <image blob dir>` (needs Pillow).
3. Commit and push to `main` — Vercel deploys automatically.

Forms are `mailto:` links to rootedandopen@gmail.com for now.
