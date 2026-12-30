# RTC course on rootedandopen.com

## Read first: where the plan differs from the repo (checked 2026-12-28)

The plan below describes an older layout. As of `main` at 3d6cde2:

- There is no `site/`, `tools/booking.py` or canvas build. Pages are in `src/pages/`, content in `content/`, and `tools/build.py` builds `dist/`, which Vercel deploys. Build the RTC pages inside that system.
- The header is repeated in every file in `src/pages/` and in `src/post.html`.
- `api/` already holds serverless functions, and `api/_redis.js` talks to Upstash.
- Upstash is already connected, for **Production only** (`KV_REST_API_URL`, `KV_REST_API_TOKEN`). Previews need their own connection before course testing can work.
- **The GitHub repository is public.** A `content/rtc-lessons.json` committed here would be readable by anyone, so it would not be locked.
- "Request a session" and the `/book` heading are already on `main`.
- The home page button "Try the first practice free" also links to the ChatGPT site.

## Plan as given

We're adding the RTC (Relational Transparent Communication) course to rootedandopen.com.
It replaces Shanti's current ChatGPT-built site
(https://rtc-rooted-and-open.familiarolm3.chatgpt.site/), which requires a ChatGPT login that's a barrier for her clients. Shanti has approved the approach below. Before writing code, save this plan as docs/rtc-plan.md, then ask me the open questions at the bottom.

### How the repo works (read first)
- site/ is the deployed static site (Vercel project "rootedandopen", auto-deploys from main).
- tools/build.py generates site/ from canvas design files that are NOT in the repo, so
  don't rely on re-running it. Follow the pattern in tools/booking.py instead: a module
  that patches site/ in place and builds new pages by reusing the header and footer from
  site/index.html. build.py imports booking.py, so add the new module the same way.
- Match the existing design (CSS variables, .ro-btn styles, type scale). Look at
  site/book.html for a simple page built this way.
- Check how Vercel serves site/ (vercel.json / project output settings) before adding
  serverless functions.

### What to build
1. A /rtc landing page: what the course is, the nine practices (Revealing 1–4,
   Receiving 1–5), price, how to buy (Venmo, then Shanti sends an access code), and a
   field to enter a code. Point the header's "RTC Method" link at /rtc instead of the
   chatgpt.site URL, and remove its external-link arrow.
2. Nine lesson pages. Each has three steps: Get ready, Practice together, Reflect.
   Reflect ends with "Mark lesson complete" and a check-in where you rate how doable
   each skill felt Before and After, from 1 to 5 (1 very hard, 3 doable with effort,
   5 easy today), with N/A allowed. Default: separate ratings for Partner 1 and
   Partner 2. Optional partner names are stored only in the browser, never on the server.
   Add a simple progress overview showing which lessons are done and how ratings changed.
3. Access codes, one per couple:
   - Codes look like CEDAR-4821 and aren't case-sensitive.
   - Entering a valid code once per device unlocks the course and loads that couple's
     progress.
   - Session: a signed, HttpOnly, Secure cookie (HMAC with an RTC_SECRET env var),
     lasting about a year. Add a "Sign out" option on the device.
   - Rate-limit code attempts.
4. Content must really be locked. Lesson text must not appear in public static HTML or
   JS. Keep it in something like content/rtc-lessons.json outside site/, and serve it
   from a serverless function only to valid sessions. The pages can be static shells
   that fetch it.
5. Storage: Upstash Redis through the Vercel Marketplace (free tier). I'll create the
   integration in the Vercel dashboard. Tell me exactly what to click, and which env
   vars you expect.
   - Store only a hash of each code, whether it's active, and progress:
     {completed: [...], checkins: {lessonId: {p1: {...}, p2: {...}}}, updatedAt}.
   - No names, emails or free text on the server.
6. Admin script tools/rtc_codes.py:
   - generate N codes: adds their hashes to Redis and prints a CSV for Shanti's tracking
     sheet;
   - revoke a code;
   - list active codes and the date each was last used.
   Document how to use it in docs/rtc-plan.md.
7. Accessibility: keyboard and screen-reader friendly selects and buttons, works with
   reduced motion, good on phones (couples will often use one phone together).
8. A one-line privacy note on /rtc: progress is saved under your code, and nothing
   identifying is stored.

### Content
Get the nine lessons (all three steps, the skills rated in each check-in, and the safety
note "Either partner can pause, pass, or choose a different topic…") from the ChatGPT
site. If you can't reach it, ask me and I'll paste the text. Don't invent or paraphrase
Shanti's lesson content.

### Workflow
Work on a branch and push it so Vercel builds a preview, and send me the preview link.
I'll merge to main after Shanti reviews. Test the code entry, progress saving across two
browsers with the same code, a revoked code, and that lesson content can't be fetched
without a session.

### Open questions to ask me before building
- Separate check-in ratings for each partner, or one shared rating per couple?
- Current price (it was $69, rising to $89; confirm) and Shanti's Venmo business
  handle. Don't guess the handle.
- Whether the "Request a session" label change and the /book page heading update
  ("Request a session." / "Book online") are already on main. If not, do those first.

## What the current course site shows (checked 2026-12-28)

No lesson text is copied here, because this repository is public.

- The site opens without a login. The landing page and practice 1 are free; saving progress uses ChatGPT sign-in.
- There are ten practice pages: Revealing 1–4, a repeatable "Ten-minute home practice", and Receiving 1–5. The nine-lesson count excludes the home practice.
- Each lesson has a title, duration, intro, numbered steps, a speaker example, a listener example and a reflection prompt.
- Check-in skills, Revealing and home practice: Naming feelings and needs; Checking an assumption; Listening and feeling heard.
- Check-in skills, Receiving: Staying present in my body; Listening without defending; Receiving and feeling heard.
- Price shown: $69 per couple for the first 10 couples, then $89, one-time.
- Check-ins are currently private to each partner's account.
- The page also has a "Your privacy" note and an "Is this right for you?" section (abuse and safety guidance with hotline numbers). Carry the safety guidance over to /rtc.
- Lesson text retrieved: practice 1 only (free). The others are behind the course's access gate and still needed.

## Decisions (2026-12-30)

- Separate check-in ratings for each partner.
- Price stays as shown on the current site: $69 per couple for the first 10 couples, then $89.
- No Venmo handle on the site. Buyers email Shanti.
- Practice 1 stays free.
- The ten-minute home practice is included, alongside the nine practices.
