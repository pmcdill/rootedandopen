// Counts one page view. Called by /track.js with navigator.sendBeacon.
// Stores only daily totals: views, a hashed unique-visitor marker, pages, and country/city.
// Pages and places are totalled separately, so they can't be matched to each other.
// IP addresses are used to make the marker and are never stored.
const crypto = require("crypto");
const { creds, pipeline } = require("./_redis");
const { day } = require("./_stats");

const BOT = /bot|crawl|spider|slurp|preview|facebookexternalhit|headless|lighthouse|monitor|curl|wget|python|node-fetch/i;
const PATH = /^\/[a-z0-9_\-\/]{0,100}$/i;
const KEEP_SECONDS = 400 * 24 * 3600;

module.exports = async function handler(req, res) {
  res.setHeader("Cache-Control", "no-store");
  if (req.method !== "POST") { res.statusCode = 405; return res.end(); }

  try {
    const ua = String(req.headers["user-agent"] || "");
    const prod = process.env.VERCEL_ENV ? process.env.VERCEL_ENV === "production" : true;
    if (!prod || !ua || BOT.test(ua) || !creds()) { res.statusCode = 204; return res.end(); }

    // Same-site only, so other sites can't inflate the numbers.
    const host = req.headers["x-forwarded-host"] || req.headers.host || "";
    const origin = req.headers.origin;
    if (origin) { try { if (new URL(origin).host !== host) { res.statusCode = 204; return res.end(); } } catch (e) { res.statusCode = 204; return res.end(); } }

    const today = day(Date.now());
    const ip = String(req.headers["x-forwarded-for"] || "").split(",")[0].trim() || "unknown";
    const secret = process.env.KV_REST_API_TOKEN || process.env.UPSTASH_REDIS_REST_TOKEN;
    // The marker changes every day, so it can't be used to follow anyone across days.
    const visitor = crypto.createHash("sha256").update(today + "|" + secret + "|" + ip + "|" + ua).digest("hex").slice(0, 32);

    const country = String(req.headers["x-vercel-ip-country"] || "??").toUpperCase().slice(0, 2);
    let city = "";
    try { city = decodeURIComponent(String(req.headers["x-vercel-ip-city"] || "")); } catch (e) { city = ""; }
    city = city.replace(/[|\r\n]/g, " ").slice(0, 60);

    const keys = ["ro:pv:" + today, "ro:uv:" + today, "ro:geo:" + today, "ro:pg:" + today];
    const commands = [
      ["INCR", keys[0]],
      ["PFADD", keys[1], visitor],
      ["HINCRBY", keys[2], country + "|" + city, 1]
    ];
    const path = typeof req.body === "string" ? req.body : "";
    if (PATH.test(path)) commands.push(["HINCRBY", keys[3], path, 1]);
    keys.forEach((k) => commands.push(["EXPIRE", k, KEEP_SECONDS]));
    await pipeline(commands);
  } catch (e) {
    console.error("track failed: " + e.message);
  }
  res.statusCode = 204;
  res.end();
};
