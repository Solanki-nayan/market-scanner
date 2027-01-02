// Cloudflare Worker: tiny free relay so the dashboard (a web page) can read delayed Yahoo Finance quotes.
// GET https://<your-worker>.workers.dev/?symbols=RELIANCE.NS,^NSEI,TCS.NS
// -> {"asof": "...", "quotes": {"RELIANCE.NS": {"price":..,"prev":..,"high":..,"low":..,"t":epochSeconds,"state":".."}}, "errors": [...]}
// GET ?fii=1 -> {"results":[{"url":...,"status":200,"json":{...}}]}  (FII/DII daily flows relayed from fii.markets, cached 10 min)
// GET ?intraday=RELIANCE.NS -> {"symbol":..., "prev":..., "points": [[epochSeconds, close, volume], ...]} (today's 5-minute bars, cached 2 min)
// GET ?news=RELIANCE&name=Reliance%20Industries -> {"items":[{title,link,source,t}]} (free Google News headlines of the last 3 days, cached 15 min)
// GET ?history=RELIANCE.NS[&range=6mo|1y|2y] -> {"symbol":..., "candles": [[date,o,h,l,c,v], ...]} (6 months of daily candles, cached 15 min)
// Only NSE symbols (ABC.NS) and index symbols (^ABC) are allowed, at most 40 per request; answers are cached 60 s.

const ALLOWED = /^(\^[A-Z0-9]{2,15}|[A-Z0-9&_-]{1,20}\.NS|[A-Z]{1,6}=[FX])$/;   // =F futures (GC=F gold, SI=F silver), =X currency (USDINR=X)
const MAX_SYMBOLS = 40;
const CORS = {
  "Access-Control-Allow-Origin": "*",
  "Access-Control-Allow-Methods": "GET, POST, OPTIONS",
  "Access-Control-Allow-Headers": "Content-Type",
  "Content-Type": "application/json; charset=utf-8",
};

// Previous close = the last daily close BEFORE today's session, read from the daily bars (range=5d). Yahoo's meta.chartPreviousClose
// is unreliable: with range=5d it is the close before the whole window, and for several NSE indices even with range=1d it can be a
// day or more stale (Nifty showed -0.33% when Google showed +0.46%). Falls back to the meta fields if the bars are missing.
const istDay = (sec) => new Date((sec + 19800) * 1000).toISOString().slice(0, 10);
function parseChart(json) {
  const r = json && json.chart && json.chart.result && json.chart.result[0];
  const m = r && r.meta;
  if (!m || typeof m.regularMarketPrice !== "number") return null;
  let prev = null;
  try {
    const ts = r.timestamp || [], cl = (r.indicators && r.indicators.quote && r.indicators.quote[0] && r.indicators.quote[0].close) || [];
    const today = m.regularMarketTime ? istDay(m.regularMarketTime) : null;
    for (let i = ts.length - 1; i >= 0 && today; i--) {
      if (typeof cl[i] === "number" && istDay(ts[i]) < today) { prev = cl[i]; break; }
    }
  } catch (e) { prev = null; }
  if (prev === null) prev = typeof m.chartPreviousClose === "number" ? m.chartPreviousClose
    : typeof m.previousClose === "number" ? m.previousClose : null;
  return {
    price: m.regularMarketPrice, prev,
    high: typeof m.regularMarketDayHigh === "number" ? m.regularMarketDayHigh : null,
    low: typeof m.regularMarketDayLow === "number" ? m.regularMarketDayLow : null,
    t: m.regularMarketTime || null, state: m.marketState || null,
  };
}

// GIFT Nifty is not on Yahoo. Read the public quote pages of brokers instead (no API key). The pages are plain HTML text like
// "GIFT NIFTY 26,087.00 +87.00 (0.33%)": price = first number in the index range after the heading, previous close = price - change.
// Several sources are tried in order; if none parses, the dashboard simply hides the tile.
const GIFT_SOURCES = ["https://groww.in/indices/global-indices/sgx-nifty", "https://www.angelone.in/indices/gift-nifty", "https://upstox.com/gift-nifty/"];
function parseGiftText(html) {
  const text = html.replace(/<script[\s\S]*?<\/script>|<style[\s\S]*?<\/style>/gi, " ").replace(/<[^>]+>/g, " ").replace(/&nbsp;|&#160;/g, " ").replace(/&minus;|\u2212/g, "-").replace(/\s+/g, " ");
  const re = /GIFT\s*NIFTY/gi; let m;
  while ((m = re.exec(text))) {
    const w = text.slice(m.index, m.index + 500);
    const pm = /(\d{2},\d{3}(?:\.\d+)?|\d{5}(?:\.\d+)?)\s*([+-])\s*(\d[\d,]*(?:\.\d+)?)\s*\(\s*([+-]?\d+(?:\.\d+)?)\s*%/.exec(w);
    if (!pm) continue;
    const price = parseFloat(pm[1].replace(/,/g, "")), chg = (pm[2] === "-" ? -1 : 1) * parseFloat(pm[3].replace(/,/g, ""));
    if (!(price > 10000 && price < 80000)) continue;
    const prev = price - chg, pctGiven = Math.abs(parseFloat(pm[4]));
    if (!(prev > 0) || Math.abs(Math.abs(chg / prev * 100) - pctGiven) > 0.15) continue;   // the change and the % must agree, otherwise this is not the quote block
    return { price, prev: Math.round(prev * 100) / 100 };
  }
  return null;
}
async function giftNifty(ctx) {
  const cache = typeof caches !== "undefined" ? caches.default : null, key = new Request("https://gift.cache/v1");
  if (cache) { const hit = await cache.match(key); if (hit) return new Response(hit.body, { status: 200, headers: CORS }); }
  for (const src of GIFT_SOURCES) {
    try {
      const ac = new AbortController(), tm = setTimeout(() => ac.abort(), 8000);
      const r = await fetch(src, { signal: ac.signal, headers: { "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124 Safari/537.36", Accept: "text/html" } });
      clearTimeout(tm); if (!r.ok) continue;
      const q = parseGiftText(await r.text());
      if (q) {
        const resp = new Response(JSON.stringify({ quote: { ...q, t: Math.floor(Date.now() / 1000), state: "GIFT", source: new URL(src).hostname } }), { status: 200, headers: { ...CORS, "Cache-Control": "public, max-age=60" } });
        if (cache && ctx && ctx.waitUntil) ctx.waitUntil(cache.put(key, resp.clone()));
        return resp;
      }
    } catch (e) { /* try the next source */ }
  }
  return new Response(JSON.stringify({ error: "GIFT Nifty not available from any source" }), { status: 502, headers: CORS });
}

async function fetchOne(sym) {
  const url = "https://query1.finance.yahoo.com/v8/finance/chart/" + encodeURIComponent(sym) + "?interval=1d&range=5d";
  const res = await fetch(url, { headers: { "User-Agent": "Mozilla/5.0 (compatible; scanner-dashboard)", Accept: "application/json" } });
  if (!res.ok) throw new Error("HTTP " + res.status);
  const q = parseChart(await res.json());
  if (!q) throw new Error("no data");
  return q;
}

function parseHistory(json) {
  const r = json && json.chart && json.chart.result && json.chart.result[0];
  const q = r && r.indicators && r.indicators.quote && r.indicators.quote[0];
  if (!r || !q || !r.timestamp) return null;
  const out = [];
  r.timestamp.forEach((t, i) => {
    if ([q.open[i], q.high[i], q.low[i], q.close[i]].some((v) => typeof v !== "number")) return;
    const d = new Date((t + 19800) * 1000).toISOString().slice(0, 10);       // IST trading date
    out.push([d, +q.open[i].toFixed(2), +q.high[i].toFixed(2), +q.low[i].toFixed(2), +q.close[i].toFixed(2), q.volume[i] || 0]);
  });
  return out;
}

async function intraday(sym, ctx) {
  if (!ALLOWED.test(sym)) return new Response(JSON.stringify({ error: "symbol not allowed" }), { status: 400, headers: CORS });
  const cache = typeof caches !== "undefined" ? caches.default : null;
  const key = new Request("https://intraday.local/" + sym);
  if (cache) { const hit = await cache.match(key); if (hit) return new Response(hit.body, { status: 200, headers: CORS }); }
  const url = "https://query1.finance.yahoo.com/v8/finance/chart/" + encodeURIComponent(sym) + "?interval=5m&range=1d";
  const res = await fetch(url, { headers: { "User-Agent": "Mozilla/5.0 (compatible; scanner-dashboard)", Accept: "application/json" } });
  const json = res.ok ? await res.json() : null;
  const r = json && json.chart && json.chart.result && json.chart.result[0];
  const q = r && r.indicators && r.indicators.quote && r.indicators.quote[0];
  if (!r || !q || !r.timestamp) return new Response(JSON.stringify({ error: "no data" }), { status: 502, headers: CORS });
  const points = [];
  r.timestamp.forEach((t, i) => { if (typeof q.close[i] === "number") points.push([t, q.close[i], q.volume[i] || 0]); });
  const prev = r.meta && typeof r.meta.chartPreviousClose === "number" ? r.meta.chartPreviousClose : null;
  const resp = new Response(JSON.stringify({ symbol: sym, prev, points }), { status: 200, headers: { ...CORS, "Cache-Control": "public, max-age=120" } });
  if (cache && ctx && ctx.waitUntil) ctx.waitUntil(cache.put(key, resp.clone()));
  return resp;
}

async function history(sym, ctx, range) {
  range = /^(6mo|1y|2y|5y)$/.test(range || "") ? range : "6mo";
  if (!ALLOWED.test(sym)) return new Response(JSON.stringify({ error: "symbol not allowed" }), { status: 400, headers: CORS });
  const cache = typeof caches !== "undefined" ? caches.default : null;
  const key = new Request("https://history.local/" + sym + "/" + range);
  if (cache) { const hit = await cache.match(key); if (hit) return new Response(hit.body, { status: 200, headers: CORS }); }
  const url = "https://query1.finance.yahoo.com/v8/finance/chart/" + encodeURIComponent(sym) + "?interval=1d&range=" + range;
  const res = await fetch(url, { headers: { "User-Agent": "Mozilla/5.0 (compatible; scanner-dashboard)", Accept: "application/json" } });
  const candles = res.ok ? parseHistory(await res.json()) : null;
  if (!candles || !candles.length) return new Response(JSON.stringify({ error: "no data" }), { status: 502, headers: CORS });
  const resp = new Response(JSON.stringify({ symbol: sym, candles }), { status: 200, headers: { ...CORS, "Cache-Control": "public, max-age=900" } });
  if (cache && ctx && ctx.waitUntil) ctx.waitUntil(cache.put(key, resp.clone()));
  return resp;
}


// Headlines for one stock (free Google News RSS), used by the stock sheet to explain a move. Cached 15 min.
const decodeXml = (t) => String(t || "").replace(/<!\[CDATA\[([\s\S]*?)\]\]>/g, "$1").replace(/&lt;/g, "<").replace(/&gt;/g, ">").replace(/&quot;/g, '"').replace(/&#39;|&apos;/g, "'").replace(/&amp;/g, "&").replace(/<[^>]+>/g, "").trim();
function parseNewsRss(xml, max) {
  const items = [], re = /<item>([\s\S]*?)<\/item>/g; let m;
  const tag = (s, n) => { const r = new RegExp("<" + n + "(?:\\s[^>]*)?>([\\s\\S]*?)</" + n + ">").exec(s); return r ? decodeXml(r[1]) : ""; };
  while ((m = re.exec(xml)) && items.length < 40) {
    const s = m[1], source = tag(s, "source") || tag(s, "News:Source"); let title = tag(s, "title");
    if (source && title.endsWith(" - " + source)) title = title.slice(0, -(source.length + 3));
    const t = Date.parse(tag(s, "pubDate"));
    if (title && Number.isFinite(t)) items.push({ title, link: tag(s, "link"), source, t: Math.floor(t / 1000) });
  }
  const seen = new Set();
  return items.sort((a, b) => b.t - a.t).filter((x) => { const k = x.title.toLowerCase().slice(0, 60); if (seen.has(k)) return false; seen.add(k); return true; }).slice(0, max);
}
const NEWS_UA = { "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36", Accept: "application/rss+xml, application/xml, application/json, text/xml, */*" };
async function newsFromRss(url) {
  const res = await fetch(url, { headers: NEWS_UA });
  if (!res.ok) throw new Error("HTTP " + res.status);
  return parseNewsRss(await res.text(), 20);
}
async function newsFromYahoo(sym, words) {
  const res = await fetch("https://query2.finance.yahoo.com/v1/finance/search?q=" + encodeURIComponent(sym + ".NS") + "&quotesCount=0&newsCount=10", { headers: NEWS_UA });
  if (!res.ok) throw new Error("HTTP " + res.status);
  const j = await res.json(), out = [];
  (j.news || []).forEach((n) => {
    const t = Number(n.providerPublishTime); if (!n.title || !Number.isFinite(t)) return;
    const rel = (n.relatedTickers || []).map(String), title = n.title.toLowerCase();
    if (rel.length && !rel.includes(sym + ".NS") && !words.some((w) => title.includes(w))) return;
    out.push({ title: n.title, link: n.link || "", source: n.publisher || "Yahoo Finance", t });
  });
  return out;
}
async function stockNews(sym, name, ctx) {
  if (!/^[A-Z0-9&-]{1,20}$/.test(sym)) return new Response(JSON.stringify({ error: "symbol not allowed" }), { status: 400, headers: CORS });
  const clean = String(name || "").replace(/\b(limited|ltd\.?|corporation|corp\.?|pvt\.?|private)\b/gi, "").replace(/[^A-Za-z0-9&.\- ]/g, " ").replace(/\s+/g, " ").trim().slice(0, 60);
  const words = clean.toLowerCase().split(" ").filter((x) => x.length > 3).slice(0, 2);
  const qBase = clean ? '"' + clean + '" (stock OR shares OR NSE)' : sym + " share NSE";
  const cache = typeof caches !== "undefined" ? caches.default : null;
  const key = new Request("https://news.local/v2/" + encodeURIComponent(sym + "|" + clean));
  if (cache) { const hit = await cache.match(key); if (hit) return new Response(hit.body, { status: 200, headers: CORS }); }
  // Several free sources in parallel: any one of them being blocked or rate limited does not matter.
  const jobs = [
    ["yahoo", newsFromYahoo(sym, words)],
    ["bing", newsFromRss("https://www.bing.com/news/search?q=" + encodeURIComponent(qBase) + "&format=rss&mkt=en-IN&setlang=en-IN")],
    ["google", newsFromRss("https://news.google.com/rss/search?q=" + encodeURIComponent(qBase + " when:3d") + "&hl=en-IN&gl=IN&ceid=IN:en")],
  ];
  const settled = await Promise.allSettled(jobs.map((j) => j[1]));
  const status = {}, all = [];
  settled.forEach((r, i) => { if (r.status === "fulfilled") { status[jobs[i][0]] = r.value.length; all.push(...r.value); } else status[jobs[i][0]] = String(r.reason && r.reason.message || r.reason); });
  const okCount = Object.values(status).filter((v) => typeof v === "number").length;
  if (!okCount) return new Response(JSON.stringify({ error: "news unavailable", detail: Object.entries(status).map(([k, v]) => k + ": " + v).join(" · "), items: [] }), { status: 502, headers: CORS });
  const since = Date.now() / 1000 - 3 * 86400, seen = new Set();
  const items = all.filter((x) => x.t >= since).sort((a, b) => b.t - a.t).filter((x) => { const k = x.title.toLowerCase().replace(/[^a-z0-9]/g, "").slice(0, 50); if (seen.has(k)) return false; seen.add(k); return true; }).slice(0, 6);
  const resp = new Response(JSON.stringify({ symbol: sym, asof: new Date().toISOString(), sources: status, items }), { status: 200, headers: { ...CORS, "Cache-Control": "public, max-age=900" } });
  if (items.length && cache && ctx && ctx.waitUntil) ctx.waitUntil(cache.put(key, resp.clone()));
  return resp;
}

// Bulk market-intelligence quotes through NSE's official CM Market MCP endpoint.
// NSE documents these quotes as delayed 1-3 minutes and informational/learning use only.
const NSE_MCP_ENDPOINT = "https://mcp.nseindia.in/cmmkt/mcp";
const MARKET_MAX_SYMBOLS = 2000;
const MARKET_BATCH_SIZE = 50; // NSE get_bulk_quote supports up to 50 symbols per tool call.

function parseMcpBody(body) {
  const text = String(body || "").replace(/^\uFEFF/, "").trim();
  if (!text) return null;                                          // e.g. 202 Accepted for a notification
  try { return JSON.parse(text); } catch (e) {}
  // Server-sent events: events are separated by a blank line; one event may spread its JSON over several "data:" lines.
  const found = [];
  for (const block of text.split(/\r?\n\r?\n/)) {
    const data = block.split(/\r?\n/).filter((l) => l.startsWith("data:")).map((l) => l.slice(5).replace(/^ /, "")).join("\n").trim();
    if (!data) continue;
    try { found.push(JSON.parse(data)); continue; } catch (e) {}
    for (const line of data.split("\n")) { try { found.push(JSON.parse(line)); } catch (e) {} }
  }
  // prefer the JSON-RPC response (has result/error) over progress or log notifications
  return found.reverse().find((x) => x && (x.result !== undefined || x.error !== undefined)) || found[0] || null;
}

async function mcpPayload(response) {
  const body = await response.text();
  if (!response.ok) throw new Error("NSE MCP HTTP " + response.status + ": " + body.slice(0, 180));
  const parsed = parseMcpBody(body);
  if (parsed === null && !body.trim()) return null;
  if (parsed === null) throw new Error("NSE MCP reply not understood (" + (response.headers.get("content-type") || "no content-type") + "): " + body.slice(0, 160).replace(/\s+/g, " "));
  return parsed;
}

async function mcpPost(body, sessionId) {
  const headers = { "Content-Type": "application/json", Accept: "application/json, text/event-stream" };
  if (sessionId) {
    headers["MCP-Protocol-Version"] = "2025-03-26";
    headers["Mcp-Session-Id"] = sessionId;
  }
  const response = await fetch(NSE_MCP_ENDPOINT, { method: "POST", headers, body: JSON.stringify(body) });
  return { payload: await mcpPayload(response), sessionId: response.headers.get("mcp-session-id") || sessionId };
}

function resultObjects(value, out = []) {
  if (Array.isArray(value)) {
    for (const item of value) resultObjects(item, out);
  } else if (value && typeof value === "object") {
    const keys = Object.keys(value).map((k) => k.toLowerCase().replace(/[^a-z0-9]/g, ""));
    if (keys.some((k) => ["symbol", "tradingsymbol", "ticker", "symbolname"].includes(k))) out.push(value);
    for (const [key, child] of Object.entries(value)) {
      if (child && typeof child === "object") {
        if (/^[A-Z0-9&-]{1,20}$/.test(key.toUpperCase())) out.push({ ...child, symbol: child.symbol || child.tradingSymbol || key });
        resultObjects(child, out);
      }
      else if (typeof child === "string" && (child.trim().startsWith("{") || child.trim().startsWith("["))) {
        try { resultObjects(JSON.parse(child), out); } catch (e) {}
      }
    }
  }
  return out;
}

function flattenFields(value, out = {}) {
  if (value && typeof value === "object" && !Array.isArray(value)) {
    for (const [key, child] of Object.entries(value)) {
      if (child && typeof child === "object" && !Array.isArray(child)) flattenFields(child, out);
      else out[key] = child;
    }
  }
  return out;
}

function fieldString(row, aliases) {
  const map = new Map(Object.entries(flattenFields(row || {})).map(([k, v]) => [k.toLowerCase().replace(/[^a-z0-9]/g, ""), v]));
  for (const alias of aliases) {
    const value = map.get(alias.toLowerCase().replace(/[^a-z0-9]/g, ""));
    if (value !== undefined && value !== null && value !== "") return String(value);
  }
  return null;
}

function field(row, aliases) {
  const map = new Map(Object.entries(flattenFields(row || {})).map(([k, v]) => [k.toLowerCase().replace(/[^a-z0-9]/g, ""), v]));
  for (const alias of aliases) {
    const value = map.get(alias.toLowerCase().replace(/[^a-z0-9]/g, ""));
    if (value !== undefined && value !== null && value !== "") {
      const n = typeof value === "number" ? value : Number(String(value).replace(/[₹,% ,]/g, ""));
      if (Number.isFinite(n)) return n;
    }
  }
  return null;
}

function normalizeMarketRows(toolResult, requested) {
  let value = toolResult && (toolResult.structuredContent || toolResult);
  if (value && Array.isArray(value.content)) {
    for (const part of value.content) {
      if (part && typeof part.text === "string") {
        try { value = JSON.parse(part.text); break; } catch (e) {}
      }
    }
  }
  const rows = resultObjects(value);
  const wanted = new Set(requested);
  const out = new Map();
  for (const row of rows) {
    const rawSymbol = fieldString(row, ["symbol", "tradingSymbol", "symbolName", "ticker", "identifier"]);
    if (!rawSymbol) continue;
    const symbol = String(rawSymbol).toUpperCase().replace(/-EQ$/, "").replace(/\.NS$/, "");
    if (!wanted.has(symbol)) continue;
    const price = field(row, ["lastPrice", "last_price", "ltp", "lastTradedPrice", "last_traded_price", "price"]);
    if (price === null || price <= 0) continue;
    out.set(symbol, {
      symbol,
      price,
      prev: field(row, ["previousClose", "previous_close", "previousClosePrice", "prevClose", "prev_close", "closePrice"]),
      high: field(row, ["dayHigh", "day_high", "dayHighPrice", "highPrice", "high"]),
      low: field(row, ["dayLow", "day_low", "dayLowPrice", "lowPrice", "low"]),
      volume: field(row, ["totalTradedVolume", "total_traded_volume", "totalTradedQuantity", "tradedVolume", "volume", "totalTradedQty"]),
      turnover: field(row, ["totalTradedValue", "total_traded_value", "turnover"]),
      sector: fieldString(row, ["sector", "industry", "industryName", "sectorName"]),
      updatedAt: fieldString(row, ["lastUpdateTime", "last_update_time", "timestamp", "updatedAt"]),
    });
  }
  return [...out.values()];
}

async function fetchNseMarket(symbols) {
  const init = await mcpPost({
    jsonrpc: "2.0", id: 1, method: "initialize",
    params: { protocolVersion: "2025-03-26", capabilities: {}, clientInfo: { name: "market-scanner", version: "2.0.0" } },
  });
  const sessionId = init.sessionId;
  if (!init.payload || init.payload.error) throw new Error("NSE MCP initialization failed");
  // MCP notification; some hosts respond 202 with an empty body, which is expected.
  try {
    await fetch(NSE_MCP_ENDPOINT, {
      method: "POST", headers: { "Content-Type": "application/json", Accept: "application/json, text/event-stream", ...(sessionId ? { "Mcp-Session-Id": sessionId, "MCP-Protocol-Version": "2025-03-26" } : {}) },
      body: JSON.stringify({ jsonrpc: "2.0", method: "notifications/initialized" }),
    });
  } catch (e) {}
  const listed = await mcpPost({ jsonrpc: "2.0", id: 2, method: "tools/list", params: {} }, sessionId);
  const tools = listed.payload && listed.payload.result && listed.payload.result.tools || [];
  const tool = tools.find((t) => String(t.name).toLowerCase() === "get_bulk_quote");
  if (!tool) throw new Error("NSE MCP get_bulk_quote tool was not advertised");
  const schema = tool.inputSchema || {}, props = schema.properties || {};
  const symbolProp = Object.entries(props).find(([key]) => /symbols?/i.test(key));
  if (!symbolProp) throw new Error("NSE MCP get_bulk_quote schema has no symbols input");
  const [symbolKey, symbolSchema] = symbolProp;
  const all = [];
  let requestId = 3;
  for (let i = 0; i < symbols.length; i += MARKET_BATCH_SIZE) {
    const chunk = symbols.slice(i, i + MARKET_BATCH_SIZE);
    const args = {};
    args[symbolKey] = symbolSchema.type === "array" ? chunk : chunk.join(",");
    if (props.exchange) args.exchange = "NSE";
    if (props.segment) args.segment = "CM";
    const required = schema.required || [];
    for (const key of required) {
      if (args[key] !== undefined) continue;
      if (/exchange/i.test(key)) args[key] = "NSE";
      else if (/segment/i.test(key)) args[key] = "CM";
      else throw new Error("Unsupported required NSE MCP input: " + key);
    }
    const called = await mcpPost({ jsonrpc: "2.0", id: requestId++, method: "tools/call", params: { name: tool.name, arguments: args } }, sessionId);
    if (called.payload && called.payload.error) throw new Error(called.payload.error.message || "NSE MCP quote call failed");
    const result = called.payload && called.payload.result;
    if (result && result.isError) throw new Error("NSE MCP quote tool returned an error");
    all.push(...normalizeMarketRows(result, chunk));
  }
  return all;
}

async function marketIntelligence(request, ctx) {
  let symbols = [];
  if (request.method === "POST") {
    try { const body = await request.json(); symbols = Array.isArray(body.symbols) ? body.symbols : []; }
    catch (e) { return new Response(JSON.stringify({ error: "invalid JSON body" }), { status: 400, headers: CORS }); }
  } else {
    symbols = (new URL(request.url).searchParams.get("symbols") || "").split(",");
  }
  symbols = [...new Set(symbols.map((s) => String(s).trim().toUpperCase().replace(/\.NS$/, "")).filter((s) => /^[A-Z0-9&-]{1,20}$/.test(s)))];
  if (!symbols.length || symbols.length > MARKET_MAX_SYMBOLS) {
    return new Response(JSON.stringify({ error: "provide 1-2000 valid NSE equity symbols", requested: symbols.length }), { status: 400, headers: CORS });
  }
  const cache = typeof caches !== "undefined" ? caches.default : null;
  const digest = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(symbols.join(",")));
  const fingerprint = [...new Uint8Array(digest)].map((b) => b.toString(16).padStart(2, "0")).join("");
  const key = new Request("https://market-intel.local/?key=" + fingerprint);
  if (cache) { const hit = await cache.match(key); if (hit) return new Response(hit.body, { status: 200, headers: CORS }); }
  try {
    const quotes = await fetchNseMarket(symbols);
    const body = JSON.stringify({
      asof: new Date().toISOString(), source: "NSE CM Market MCP",
      delay: "Approximately 1-3 minutes delayed; informational/learning use only.",
      requested: symbols.length, received: quotes.length,
      coverage_pct: Math.round(quotes.length / symbols.length * 1000) / 10, quotes,
    });
    const response = new Response(body, { status: 200, headers: { ...CORS, "Cache-Control": "public, max-age=60" } });
    if (cache && ctx && ctx.waitUntil) ctx.waitUntil(cache.put(key, response.clone()));
    return response;
  } catch (error) {
    return new Response(JSON.stringify({ error: "NSE market feed unavailable", detail: String(error.message || error), requested: symbols.length, received: 0 }), { status: 502, headers: CORS });
  }
}

// FII/DII relay: the page reads fii.markets through this Worker (browsers are blocked by CORS, GitHub Actions was returning nothing).
async function fiiProxy(ctx) {
  const cache = typeof caches !== "undefined" ? caches.default : null;
  const key = new Request("https://fii.local/v1");
  if (cache) { const hit = await cache.match(key); if (hit) return new Response(hit.body, { status: 200, headers: CORS }); }
  const urls = ["https://fii.markets/api/v1/fii-dii/daily?limit=60", "https://fii.markets/api/v1/latest"];
  const results = [];
  for (const u of urls) {
    try {
      const r = await fetch(u, { headers: { "User-Agent": "MarketScanner/2.0 (personal research dashboard)", Accept: "application/json" } });
      const text = await r.text();
      let json = null; try { json = JSON.parse(text); } catch (e) {}
      results.push({ url: u, status: r.status, json, snippet: json ? null : text.slice(0, 200) });
      if (r.ok && json) break;
    } catch (e) { results.push({ url: u, error: String(e.message || e) }); }
  }
  const resp = new Response(JSON.stringify({ asof: new Date().toISOString(), results }), { status: 200, headers: { ...CORS, "Cache-Control": "public, max-age=600" } });
  if (cache && ctx && ctx.waitUntil && results.some((x) => x.json)) ctx.waitUntil(cache.put(key, resp.clone()));
  return resp;
}

async function handle(request, ctx) {
  if (request.method === "OPTIONS") return new Response(null, { status: 204, headers: CORS });
  const url = new URL(request.url);
  if (url.searchParams.has("fii")) return fiiProxy(ctx);
  if (url.searchParams.has("market")) return marketIntelligence(request, ctx);
  if (url.searchParams.get("gift")) return giftNifty(ctx);
  if (url.searchParams.get("intraday")) return intraday(url.searchParams.get("intraday").trim().toUpperCase(), ctx);
  if (url.searchParams.get("news")) return stockNews(url.searchParams.get("news").trim().toUpperCase(), url.searchParams.get("name") || "", ctx);
  if (url.searchParams.get("history")) return history(url.searchParams.get("history").trim().toUpperCase(), ctx, url.searchParams.get("range"));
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

// ---------------------------------------------------------------------------------------------------------------
// OPTIONAL price alerts (Cloudflare "Cron Trigger"). Needs: a KV namespace bound as STATE, secrets TELEGRAM_BOT_TOKEN
// and TELEGRAM_CHAT_ID, and a variable DATA_URL = https://<you>.github.io/<repo>/data.json . Without them this does nothing.
// Alerts use ~15-minute delayed quotes, are sent once per event, and cover open positions from the last scan.
function evaluate(p, price) {
  const ev = [];
  const fill = typeof p.fill_price === "number" ? p.fill_price : null;
  if (p.status === "OPEN") {
    if (p.style !== "MID" && price <= p.stop) ev.push(["STOP", "🛑 STOP level hit"]);       // MID uses a trailing stop that is not published
    else if (p.style !== "MID" && price <= p.stop * 1.01) ev.push(["NEARSTOP", "⚠️ within 1% of the stop"]);
    if (price >= p.target) ev.push(["TARGET", "🎯 TARGET reached"]);
    else if (price >= p.target * 0.99) ev.push(["NEARTARGET", "📈 within 1% of the target, consider booking"]);
  } else if (p.status === "PENDING") {
    if (price > p.chase_limit) ev.push(["CHASE", "⛔ trading above the skip level, do not chase this entry"]);
  }
  return { events: ev, fill };
}

function istMinutes(now) { const t = new Date(now.getTime() + 330 * 60000); return { m: t.getUTCHours() * 60 + t.getUTCMinutes(), d: t.getUTCDay() }; }

async function sendTelegram(env, text) {
  const r = await fetch("https://api.telegram.org/bot" + env.TELEGRAM_BOT_TOKEN + "/sendMessage",
    { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ chat_id: env.TELEGRAM_CHAT_ID, text }) });
  if (!r.ok) throw new Error("telegram " + r.status);
}

async function runAlerts(env, now = new Date()) {
  if (!env || !env.STATE || !env.DATA_URL || !env.TELEGRAM_BOT_TOKEN || !env.TELEGRAM_CHAT_ID) return { skipped: "not configured" };
  const { m, d } = istMinutes(now);
  if (d < 1 || d > 5 || m < 9 * 60 + 15 || m > 15 * 60 + 35) return { skipped: "market closed" };
  const res = await fetch(env.DATA_URL + "?t=" + now.getTime(), { headers: { "Cache-Control": "no-cache" } });
  if (!res.ok) return { skipped: "no data.json" };
  const data = await res.json();
  const pos = (data.positions || []).filter((p) => p.symbol && ["OPEN", "PENDING"].includes(p.status));
  if (!pos.length) return { sent: 0 };
  const syms = [...new Set(pos.map((p) => p.symbol + ".NS"))].slice(0, MAX_SYMBOLS);
  const quotes = {};
  await Promise.all(syms.map(async (s) => { try { quotes[s] = await fetchOne(s); } catch (e) {} }));
  let sent = 0;
  for (const p of pos) {
    const q = quotes[p.symbol + ".NS"];
    if (!q) continue;
    for (const [code, label] of evaluate(p, q.price).events) {
      const key = p.signal_id + ":" + code;
      if (await env.STATE.get(key)) continue;
      await sendTelegram(env, label + "\n" + p.symbol + " (" + p.style + ") now ₹" + q.price.toFixed(2) +
        "\nstop ₹" + p.stop + " · target ₹" + p.target + (p.status === "PENDING" ? " · skip above ₹" + p.chase_limit : "") + "\n(delayed quote, check your broker)");
      await env.STATE.put(key, "1", { expirationTtl: 7 * 86400 });
      sent++;
    }
  }
  return { sent };
}

export default {
  fetch: (request, env, ctx) => handle(request, ctx),
  scheduled: (event, env, ctx) => { ctx.waitUntil(runAlerts(env).catch((e) => console.log("alerts failed: " + e.message))); },
};
