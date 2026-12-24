// Returns view statistics for /admin/stats. Needs the STATS_PASSWORD environment
// variable, sent by the dashboard as the x-stats-key header.
const crypto = require("crypto");
const { pipeline, creds } = require("./_redis");
const { collect } = require("./_stats");

function sameSecret(a, b) {
  const x = crypto.createHash("sha256").update(String(a)).digest();
  const y = crypto.createHash("sha256").update(String(b)).digest();
  return crypto.timingSafeEqual(x, y);
}

// Allows 20 wrong passwords per hour per visitor.
function guessKey(req) {
  const ip = String(req.headers["x-forwarded-for"] || "").split(",")[0].trim() || "unknown";
  return "ro:rl:" + crypto.createHash("sha256").update(ip).digest("hex").slice(0, 16) + ":" + Math.floor(Date.now() / 3600000);
}

module.exports = async function handler(req, res) {
  res.setHeader("Cache-Control", "no-store");
  res.setHeader("Content-Type", "application/json; charset=utf-8");
  const send = (code, body) => { res.statusCode = code; res.end(JSON.stringify(body)); };

  const password = process.env.STATS_PASSWORD;
  if (!password || !creds()) return send(503, { error: "setup" });
  const key = req.headers["x-stats-key"];
  if (!key) return send(401, { error: "login" });

  try {
    const limit = guessKey(req);
    const [tries] = await pipeline([["GET", limit]]);
    if (parseInt(tries, 10) >= 20) return send(429, { error: "slow-down" });
    if (!sameSecret(key, password)) {
      await pipeline([["INCR", limit], ["EXPIRE", limit, 7200]]);
      return send(401, { error: "login" });
    }
    const days = Math.min(Math.max(parseInt((req.query && req.query.days) || "30", 10) || 30, 1), 90);
    send(200, await collect(days));
  } catch (e) {
    console.error("stats failed: " + e.message);
    send(503, { error: "storage" });
  }
};
