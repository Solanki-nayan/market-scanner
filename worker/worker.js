// Cloudflare Worker: tiny free relay so the dashboard (a web page) can read delayed Yahoo Finance quotes.
// GET https://<your-worker>.workers.dev/?symbols=RELIANCE.NS,^NSEI,TCS.NS
// -> {"asof": "...", "quotes": {"RELIANCE.NS": {"price":..,"prev":..,"high":..,"low":..,"t":epochSeconds,"state":".."}}, "errors": [...]}
// Only NSE symbols (ABC.NS) and index symbols (^ABC) are allowed, at most 40 per request; answers are cached 60 s.

const ALLOWED = /^(\^[A-Z0-9]{2,15}|[A-Z0-9&-]{1,20}\.NS)$/;
const MAX_SYMBOLS = 40;
const CORS = {
  "Access-Control-Allow-Origin": "*",
  "Access-Control-Allow-Methods": "GET, OPTIONS",
  "Content-Type": "application/json; charset=utf-8",
};

export function parseChart(json) {
  const r = json && json.chart && json.chart.result && json.chart.result[0];
  const m = r && r.meta;
  if (!m || typeof m.regularMarketPrice !== "number") return null;
  const prev = typeof m.chartPreviousClose === "number" ? m.chartPreviousClose
    : typeof m.previousClose === "number" ? m.previousClose : null;
  return {
    price: m.regularMarketPrice, prev,
    high: typeof m.regularMarketDayHigh === "number" ? m.regularMarketDayHigh : null,
    low: typeof m.regularMarketDayLow === "number" ? m.regularMarketDayLow : null,
    t: m.regularMarketTime || null, state: m.marketState || null,
  };
}

async function fetchOne(sym) {
  const url = "https://query1.finance.yahoo.com/v8/finance/chart/" + encodeURIComponent(sym) + "?interval=1d&range=5d";
  const res = await fetch(url, { headers: { "User-Agent": "Mozilla/5.0 (compatible; scanner-dashboard)", Accept: "application/json" } });
  if (!res.ok) throw new Error("HTTP " + res.status);
  const q = parseChart(await res.json());
  if (!q) throw new Error("no data");
  return q;
}

export async function handle(request, ctx) {
  if (request.method === "OPTIONS") return new Response(null, { status: 204, headers: CORS });
  const url = new URL(request.url);
  const symbols = [...new Set((url.searchParams.get("symbols") || "").split(",").map((s) => s.trim().toUpperCase()).filter(Boolean))];
  if (!symbols.length) return new Response(JSON.stringify({ error: "pass ?symbols=A.NS,B.NS" }), { status: 400, headers: CORS });
  if (symbols.length > MAX_SYMBOLS) return new Response(JSON.stringify({ error: "too many symbols" }), { status: 400, headers: CORS });
  const bad = symbols.filter((s) => !ALLOWED.test(s));
  if (bad.length) return new Response(JSON.stringify({ error: "symbol not allowed", symbols: bad }), { status: 400, headers: CORS });

  const cache = typeof caches !== "undefined" ? caches.default : null;
  const key = new Request(url.origin + "/?symbols=" + symbols.slice().sort().join(","));
  if (cache) {
    const hit = await cache.match(key);
    if (hit) return new Response(hit.body, { status: 200, headers: CORS });
  }
  const quotes = {}, errors = [];
  await Promise.all(symbols.map(async (s) => {
    try { quotes[s] = await fetchOne(s); } catch (e) { errors.push(s + ": " + e.message); }
  }));
  const body = JSON.stringify({ asof: new Date().toISOString(), quotes, errors });
  const resp = new Response(body, { status: 200, headers: { ...CORS, "Cache-Control": "public, max-age=60" } });
  if (cache && Object.keys(quotes).length && ctx && ctx.waitUntil) ctx.waitUntil(cache.put(key, resp.clone()));
  return resp;
}

export default { fetch: (request, env, ctx) => handle(request, ctx) };
