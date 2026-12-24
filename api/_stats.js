// Reads the saved view counts and totals them for the dashboard.
const { pipeline } = require("./_redis");

const ZONE = "America/Los_Angeles";

function day(time) {
  return new Intl.DateTimeFormat("en-CA", { timeZone: ZONE }).format(new Date(time));
}

function lastDays(n) {
  // Step back from noon UTC on today's Pacific date, so clock changes can't skip or repeat a day.
  const noon = Date.parse(day(Date.now()) + "T12:00:00Z");
  const out = [];
  for (let i = n - 1; i >= 0; i--) out.push(new Date(noon - i * 86400000).toISOString().slice(0, 10));
  return out;
}

async function collect(days) {
  const dates = lastDays(days);
  const results = await pipeline(dates.flatMap((d) => [
    ["GET", "ro:pv:" + d], ["PFCOUNT", "ro:uv:" + d], ["HGETALL", "ro:geo:" + d], ["HGETALL", "ro:pg:" + d]
  ]));
  const series = [], places = {}, countries = {}, pages = {};
  let views = 0, visitors = 0;
  dates.forEach((date, i) => {
    const v = parseInt(results[i * 4], 10) || 0;
    const u = parseInt(results[i * 4 + 1], 10) || 0;
    const g = results[i * 4 + 2] || [];
    const p = results[i * 4 + 3] || [];
    views += v; visitors += u;
    series.push({ date, views: v, visitors: u });
    for (let k = 0; k + 1 < g.length; k += 2) {
      const [cc, city] = g[k].split("|");
      const n = parseInt(g[k + 1], 10) || 0;
      countries[cc] = (countries[cc] || 0) + n;
      const key = city ? city + ", " + cc : cc;
      places[key] = (places[key] || 0) + n;
    }
    for (let k = 0; k + 1 < p.length; k += 2) pages[p[k]] = (pages[p[k]] || 0) + (parseInt(p[k + 1], 10) || 0);
  });
  const top = (o, n) => Object.entries(o).sort((a, b) => b[1] - a[1]).slice(0, n);
  return {
    days, views, visitors, series,
    pages: top(pages, 10).map(([path, views]) => ({ path, views })),
    countries: top(countries, 8).map(([code, views]) => ({ code, views })),
    places: top(places, 10).map(([name, views]) => ({ name, views }))
  };
}

module.exports = { collect, day };
