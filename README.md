# Rooted & Open — rootedandopen.com

Static site for Shanti O'Connor, MS, NCC, hosted on Vercel.

## Editing content

Go to <https://rootedandopen.com/admin> (it forwards to Pages CMS) and sign in. You can edit library posts, events, fees, offerings, "Kind words", "In the press" and contact details. Saving commits to the branch you have open; a save to `main` publishes the site within a few minutes. Turn on **Draft** to keep a post or event off the website. This repository is public, so drafts are still visible on GitHub.

Session types and availability for booking are managed in Acuity, not here.

## Layout

- `content/` — everything editable in Pages CMS (configured in `.pages.yml`).
- `src/` — page templates, the post template, repeated snippets (`partials/`) and static files.
- `tools/build.py` — builds `dist/` from `src/` and `content/`. Vercel runs it on every deploy.
- `vercel.json` — build command, clean URLs, cache headers and redirects from the old sites.

## Building locally

```bash
python3 tools/build.py
```

Only the Python standard library is needed. `dist/` is not committed.

The design canvas is no longer the source of the site. Changes made there have to be copied into `src/`.

Forms are `mailto:` links for now.
