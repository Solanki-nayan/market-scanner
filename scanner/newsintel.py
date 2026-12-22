"""News intelligence for the high-conviction layer: fetch fresh headlines + NSE announcements for a SHORT list of candidate
stocks, classify each with keyword rules into an impact class, and roll them up into one result per stock.

Impact classes: strong_positive | mild_positive | neutral | negative | severe_negative.

Free and rule-based only (no LLM, no paid API). Runs inside the Python scan (GitHub Actions), never in the Cloudflare Worker
(Google answers 503 there). Sources, each FAIL-SOFT (a failure is logged and shown as "source unavailable", never raised):
Google News RSS, Bing News RSS, Yahoo Finance search, Economic Times markets RSS (filtered by company name) and NSE
corporate announcements. Results are cached on disk (data/news_cache.json) so the retry triggers and the morning run do
not hammer the sources.

News is a CLUE, not proof: keyword rules read headlines crudely. A headline only counts as strongly positive when it is
fresh, specific to the company, from a credible source and (for orders) large against the market cap. Negative and severe
negative headlines are counted conservatively because a missed red flag costs more than a missed opportunity.
"""
from __future__ import annotations

import json
import re
import time
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path
from typing import Callable, Optional
from urllib.parse import quote

from . import news as legacy
from .config import Config

UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36"
GOOGLE = "https://news.google.com/rss/search?q={q}&hl=en-IN&gl=IN&ceid=IN:en"
BING = "https://www.bing.com/news/search?q={q}&format=rss&mkt=en-IN&setlang=en-IN"
YAHOO = "https://query2.finance.yahoo.com/v1/finance/search?q={q}&quotesCount=0&newsCount=10"
ET_MARKETS = legacy.ET_MARKETS
NSE_HOME = "https://www.nseindia.com/"
NSE_ANN = "https://www.nseindia.com/api/corporate-announcements?index=equities&symbol={s}"
NSE_CAL = "https://www.nseindia.com/api/event-calendar?index=equities&symbol={s}"
NSE_HEADERS = {
    "User-Agent": UA, "Accept": "application/json, text/plain, */*", "Accept-Language": "en-US,en;q=0.9",
    "Referer": "https://www.nseindia.com/companies-listing/corporate-filings-announcements",
}
USD_INR = 85.0                      # rough conversion, only used to size "order vs market cap"
CACHE_KEEP_DAYS = 4
CACHE_MAX_SYMBOLS = 200
CACHE_MAX_ITEMS = 12

RANK = {"severe_negative": 0, "negative": 1, "strong_positive": 2, "mild_positive": 3, "neutral": 4}     # display / roll-up order

CREDIBLE = ("nse", "bse", "economic times", "et markets", "et now", "business standard", "livemint", "mint", "moneycontrol",
            "reuters", "bloomberg", "businessline", "financial express", "cnbc", "ndtv profit", "business today",
            "press trust of india", "pti", "zee business", "times of india", "hindustan times", "india today", "bq prime")


# ------------------------------------------------------------------ classification
def _rx(p: str) -> re.Pattern:
    return re.compile(p, re.I)


_REG = r"(?:sebi|(?-i:ED)|enforcement directorate|cbi|sfio|nclt)"
_ACT = r"(?:probe\w*|raid\w*|search(?:es|ed)?|bans?|banned|barred|debar\w*|attach\w*|freez\w+|penal\w+|fine[sd]?|show[- ]cause|arrest\w*|notice|order[sed]*|summon\w*|prosecut\w+)"
_TAX = r"(?:income[- ]tax|gst|dri|customs)"
SEVERE_RULES = [
    ("fraud", _rx(r"\b(fraud(?:ulent)?|scam|ponzi|misappropriat\w+|embezzl\w+|siphon\w+|forgery|cheating)\b")),
    ("probe", _rx(r"\b(probe|probing)\b")),
    ("regulator action", _rx(rf"\b{_REG}\b[^.]{{0,80}}\b{_ACT}\b|\b{_ACT}\b[^.]{{0,60}}\b{_REG}\b"
                             rf"|\b{_TAX}\b[^.]{{0,60}}\b(?:raids?|search\w*|survey|attach\w*|freez\w+)\b|\b(?:raids?|search\w*|survey)\b[^.]{{0,60}}\b{_TAX}\b"
                             r"|\brbi\b[^.]{0,60}\b(?:bars?|barred|restricts?|restrictions?|cancels?|cancelled|supersed\w+)\b")),
    ("default / insolvency", _rx(r"\b(defaults?|defaulted|defaulting|payment default|insolvency|bankruptcy|bankrupt|winding[- ]up|liquidation)\b")),
    ("auditor resignation", _rx(r"\bauditors?\b[^.]{0,40}\bresign\w*|\bresign\w*[^.]{0,40}\bauditors?\b")),
    ("promoter selling", _rx(r"\bpromoters?\b[^.]{0,50}\b(sells?|sold|selling|offload\w*|stake sale|dilut\w+|exits?|pledg\w+)\b|\b(stake sale|offloads?)\b[^.]{0,40}\bpromoters?\b")),
    ("rating downgrade", _rx(r"\b(crisil|icra|care ratings|india ratings|ind-ra|moody'?s|fitch|s&p|brickwork|acuite)\b[^.]{0,60}\bdowngrad\w+|\bdowngrad\w+[^.]{0,60}\b(crisil|icra|care ratings|india ratings|moody'?s|fitch|s&p)\b|\bcredit rating\b[^.]{0,30}\bdowngrad\w+")),
    ("short seller / going concern", _rx(r"\b(short[- ]seller|hindenburg|going concern|qualified opinion|adverse opinion|forensic audit)\b")),
]
NEGATIVE_RULES = [
    ("downgrade / target cut", _rx(r"\bdowngrad\w+|\bcuts? (?:target|rating)|target price (?:cut|slashed|lowered|reduced)|\bsell rating\b|\bunderperform\b")),
    ("weak results", _rx(r"\bnet loss\b|\bloss widens\b|\bprofit (?:falls|drops|declines|slumps|plunges|dips)\b|\bweak (?:results|numbers|earnings|quarter)\b|\bmisses? (?:estimates|expectations)\b|\bdisappoint\w+|\bmargin (?:pressure|contraction)\b|\b(?:cuts?|lowers?) guidance\b")),
    ("management exit", _rx(r"\b(?:ceo|cfo|md|chairman|director|chief)\b[^.]{0,30}\bresign\w*|\bresign\w*[^.]{0,30}\b(?:ceo|cfo|md|chairman|director)\b|\bresigns?\b")),
    ("operational / legal", _rx(r"\bshutdown\b|\bplant (?:fire|closure)\b|\brecall\w*|\bpenalt\w+|\bshow[- ]cause\b|\blawsuit\b|\blitigation\b|\btax demand\b|\b(?:legal|tax|demand|recovery) notice\b")),
]
STRONG_RULES = [
    ("buyback", _rx(r"\b(?:approv\w+|announc\w+|launch\w+|opens?)\b[^.]{0,40}\bbuy-?back\b|\bbuy-?back\b[^.]{0,40}\b(?:approv\w+|at a premium|offer opens?)\b")),
    ("upgrade", _rx(r"\bupgrad\w+\b[^.]{0,60}\b(?:to )?(?:buy|overweight|outperform|accumulate|add)\b|\b(?:crisil|icra|care ratings|india ratings|moody'?s|fitch)\b[^.]{0,60}\bupgrad\w+")),
    ("regulatory approval", _rx(r"\b(?:approval|approves?|approved|nod|clearance|clears?|cleared|green signal)\b[^.]{0,80}\b(?:usfda|fda|dcgi|cdsco|rbi|sebi|cci|dgca|cabinet|nhai|ema)\b|\b(?:usfda|fda|dcgi|cdsco|rbi|cci|dgca|cabinet|nhai|ema)\b[^.]{0,80}\b(?:approval|approves?|approved|nod|clearance|clears?|cleared)\b")),
    ("accretive deal", _rx(r"\b(?:acquir\w+|acquisition|merger|takeover|buys? stake|stake buy)\b[^.]{0,80}\b(?:accretive|at a premium|synerg\w+|earnings[- ]accretive)\b|\b(?:accretive|synerg\w+)\b[^.]{0,80}\b(?:acquir\w+|acquisition|merger|takeover)\b")),
    ("record / doubling profit", _rx(r"\brecord (?:quarterly )?(?:profit|revenue|earnings|sales)\b|\b(?:profit|net profit|pat|earnings|revenue)\b[^.]{0,20}\b(?:doubles?|triples?|more than doubles?)\b")),
    ("beats estimates", _rx(r"\bbeats? (?:estimates|expectations|street|forecasts?)\b")),
]
ORDER_RX = _rx(r"\b(?:bags?|bagged|bagging|wins?|won|winning|secures?|secured|securing|receives?|received|receiving|receipt of|awarded|lands?|landed|gets?|got|clinches|inks?|signed)\b[^.]{0,60}\b(?:orders?|contracts?|deals?|projects?|mandates?|loa|letter of award|work order)\b")
NOT_ORDER = _rx(r"\b(?:gst|tax|demand|penalt\w+|show[- ]cause|refund|recovery)\b")


class _OrderRule:
    """A business order/contract win, not a tax 'demand order' or a penalty order."""

    @staticmethod
    def search(text: str):
        return None if NOT_ORDER.search(text) else ORDER_RX.search(text)


ORDER_RULE = _OrderRule()
RESULTS_UP_RX = _rx(r"\b(?:net )?profit\b[^.]{0,25}\b(?:jumps?|surges?|soars?|rises?|up|grows?)\b|\b(?:jumps?|surges?|soars?)\b[^.]{0,30}\b(?:profit|earnings|pat)\b")
PCT_RX = re.compile(r"(\d{1,4}(?:\.\d+)?)\s*(?:%|per ?cent)", re.I)
MILD_RULES = [
    ("profit up", RESULTS_UP_RX),
    ("target raised / buy call", _rx(r"\b(?:target price (?:raised|hiked|increased)|hikes? target|raises? (?:target|price target)|price target (?:raised|hiked)|initiates? (?:coverage )?(?:with )?(?:a )?buy|buy rating|outperform|upgrad\w+)\b")),
    ("order / contract", ORDER_RULE),
    ("buyback / dividend / bonus", _rx(r"\b(?:buy-?back|dividend|bonus issue)\b")),
    ("expansion / partnership", _rx(r"\b(?:expansion|capacity addition|capex|launch\w*|partnership|tie-?up|mou|joint venture)\b")),
    ("deal / stake buy", _rx(r"\b(?:acquir\w+|acquisition|merger|takeover|buys? stake|stake buy)\b")),
]
AMT_INR = re.compile(r"(?:rs\.?|inr|₹)\s*([\d,]+(?:\.\d+)?)\s*(lakh crore|crores?|cr|bn|billion|mn|million|lakh)?\b", re.I)
AMT_USD = re.compile(r"(?:\$|usd\s*)\s*([\d,]+(?:\.\d+)?)\s*(billion|bn|million|mn)\b", re.I)


def amount_cr(text: str) -> Optional[float]:
    """Largest rupee amount in the text, in Rs crore (USD converted at a rough constant). None when no sized amount."""
    best = None
    for m in AMT_INR.finditer(text):
        unit = (m.group(2) or "").lower()
        if not unit:
            continue
        v = float(m.group(1).replace(",", ""))
        cr = v * {"lakh crore": 1e5, "crore": 1.0, "crores": 1.0, "cr": 1.0, "bn": 100.0, "billion": 100.0, "mn": 0.1,
                  "million": 0.1, "lakh": 0.01}[unit]
        best = cr if best is None else max(best, cr)
    for m in AMT_USD.finditer(text):
        v = float(m.group(1).replace(",", ""))
        cr = v * (850.0 if m.group(2).lower() in ("billion", "bn") else 8.5) * (USD_INR / 85.0)
        best = cr if best is None else max(best, cr)
    return best


# Price-move reports and market wraps are not news about the business: "shares tumble 5%", "top gainers and losers",
# "stocks to watch", "buzzing in trade", index / sector moves. They never count, unless the headline also carries a real event.
_MOVE = r"(?:jump\w*|surg\w*|soar\w*|rall\w*|climb\w*|gain\w*|ris(?:e|es|en|ing)|rose|fall\w*|fell|drop\w*|slip\w*|slid\w*|slump\w*|tumbl\w*|plung\w*|crash\w*|sink\w*|sank|dip\w*|zoom\w*|tank\w*|rebound\w*|trade[sd]?|trading|settle[sd]?|hit|hits|spike\w*|skid\w*|extend\w*|decline\w*|advance\w*)"
NOISE_RX = _rx(r"\b(?:top (?:gainers|losers)|gainers (?:and|&) losers|stocks? to (?:watch|buy|sell|bet on)|stocks? (?:in|on) (?:focus|radar|news)|in focus|in the news|buzz\w*|market (?:wrap|today|update|live|outlook)|closing bell|opening bell|stock market|sensex|nifty(?: \w+)?|indices|index|midcaps?|smallcaps?|largecaps?|bulls?|bears?|technical (?:view|analysis|outlook|pick)|breakout|support and resistance|52-?week (?:high|low)|all-?time (?:high|low)|record high|intraday|f&o|options?)\b"
               rf"|\b(?:shares?|stocks?|scrips?)\b[^.;:]{{0,45}}\b{_MOVE}\b|\b{_MOVE}\b[^.;:]{{0,25}}\b\d{{1,3}}(?:\.\d+)?\s*(?:%|per ?cent)")


def is_noise(title: str) -> bool:
    return bool(NOISE_RX.search(title or ""))


def classify(title: str, text: str = "", mcap_cr: Optional[float] = None) -> dict:
    """Keyword-rule impact of one headline (+ optional filing text). Severe and negative rules win over positive ones.
    -> {'impact', 'labels', 'order_cr', 'order_pct_mcap'}"""
    full = f"{title}. {text}".strip(". ") if text else title
    out = {"impact": "neutral", "labels": [], "order_cr": None, "order_pct_mcap": None}
    for impact, rules in (("severe_negative", SEVERE_RULES), ("negative", NEGATIVE_RULES)):
        hit = [lab for lab, rx in rules if rx.search(full)]
        if hit:
            out.update(impact=impact, labels=hit)
            return out
    strong = [lab for lab, rx in STRONG_RULES if rx.search(full)]
    pct = max((float(x) for x in PCT_RX.findall(title)), default=None)
    if RESULTS_UP_RX.search(full) and pct is not None and pct >= 30:
        strong.append(f"profit up {pct:.0f}%")
    if ORDER_RULE.search(full):
        amt = amount_cr(full)
        out["order_cr"] = amt
        if amt is not None and mcap_cr and mcap_cr > 0:
            out["order_pct_mcap"] = round(amt / mcap_cr * 100, 1)
            if amt / mcap_cr >= 0.10:
                strong.append(f"order worth {out['order_pct_mcap']:.0f}% of market cap")
    if strong:
        out.update(impact="strong_positive", labels=strong)
        return out
    mild = [lab for lab, rx in MILD_RULES if rx.search(full)]
    if mild:
        out.update(impact="mild_positive", labels=mild)
    return out


def is_credible(source: str) -> bool:
    s = (source or "").lower()
    return any(re.search(rf"(?<![a-z]){re.escape(c)}(?![a-z])", s) for c in CREDIBLE)


def is_specific(text: str, name: str, symbol: str) -> bool:
    """The headline is plausibly about THIS company: full cleaned name, a distinctive first word, or the NSE symbol."""
    t = text.lower()
    nm = legacy.clean_name(name or "").lower()
    if nm and nm in t:
        return True
    first = nm.split(" ")[0] if nm else ""
    if len(first) >= 6 and re.search(rf"\b{re.escape(first)}\b", t):
        return True
    return len(symbol) >= 4 and re.search(rf"\b{re.escape(symbol.lower())}\b", t) is not None


# ---------------------------------------------------------------------- parsing
def _local(tag: str) -> str:
    return tag.rsplit("}", 1)[-1].lower()


def _epoch(s: str) -> Optional[float]:
    try:
        return parsedate_to_datetime(s).timestamp()
    except Exception:
        return None


def parse_rss(xml_bytes: bytes, via: str, max_items: int = 30) -> list:
    """RSS -> [{'title','source','link','t','via'}] (t = unix seconds, None when the feed gave no date)."""
    items = []
    for it in ET.fromstring(xml_bytes).iter("item"):
        kids = {}
        for ch in it:
            kids.setdefault(_local(ch.tag), (ch.text or "").strip())
        title = kids.get("title", "")
        if not title:
            continue
        src = kids.get("source", "")
        if src and title.endswith(" - " + src):
            title = title[: -len(src) - 3]
        elif not src and " - " in title:
            title, src = title.rsplit(" - ", 1)
        items.append({"title": title, "source": src, "link": kids.get("link", ""), "t": _epoch(kids.get("pubdate", "")), "via": via})
        if len(items) >= max_items:
            break
    return items


def parse_yahoo(js: dict, symbol: str, name: str) -> list:
    out = []
    for n in (js or {}).get("news", []) or []:
        title, t = n.get("title"), n.get("providerPublishTime")
        if not title or not isinstance(t, (int, float)):
            continue
        rel = [str(x) for x in n.get("relatedTickers") or []]
        related = f"{symbol}.NS" in rel
        if rel and not related and not is_specific(title, name, symbol):
            continue
        out.append({"title": title, "source": n.get("publisher") or "Yahoo Finance", "link": n.get("link", ""), "t": float(t),
                    "via": "yahoo_related" if related else "yahoo"})
    return out


def _nse_time(s: str) -> Optional[float]:
    for fmt in ("%d-%b-%Y %H:%M:%S", "%d-%b-%Y", "%Y-%m-%d %H:%M:%S", "%Y-%m-%dT%H:%M:%S"):
        try:
            return datetime.strptime(str(s)[:19], fmt).replace(tzinfo=timezone.utc).timestamp() - 5.5 * 3600   # IST -> UTC
        except ValueError:
            continue
    return None


def parse_nse_announcements(js, symbol: str) -> list:
    rows = js if isinstance(js, list) else (js or {}).get("data", []) if isinstance(js, dict) else []
    out = []
    for r in rows:
        if not isinstance(r, dict):
            continue
        desc = str(r.get("desc") or r.get("subject") or "").strip()
        text = str(r.get("attchmntText") or r.get("details") or "").strip()
        t = _nse_time(r.get("an_dt") or r.get("sort_date") or r.get("dt") or "")
        if not desc or t is None:
            continue
        out.append({"title": desc, "text": text[:400], "source": "NSE announcement", "link": str(r.get("attchmntFile") or ""),
                    "t": t, "via": "nse"})
    return out


def parse_nse_results_date(js, today: date) -> Optional[date]:
    """Earliest board meeting about financial results on/after today from NSE's event calendar (None if none listed)."""
    rows = js if isinstance(js, list) else (js or {}).get("data", []) if isinstance(js, dict) else []
    best = None
    for r in rows:
        if not isinstance(r, dict):
            continue
        blob = " ".join(str(r.get(k, "")) for k in ("purpose", "bm_desc", "desc", "subject")).lower()
        if "result" not in blob:
            continue
        for k in ("date", "bm_date", "eventDate", "start"):
            if r.get(k):
                for fmt in ("%d-%b-%Y", "%Y-%m-%d", "%d-%m-%Y"):
                    try:
                        d = datetime.strptime(str(r[k])[:11 if fmt == "%d-%b-%Y" else 10], fmt).date()
                    except ValueError:
                        continue
                    if d >= today and (best is None or d < best):
                        best = d
                    break
    return best


# ------------------------------------------------------------------------ fetchers
def _http(url: str, headers: Optional[dict] = None, timeout: int = 15):
    import requests

    r = requests.get(url, headers=headers or {"User-Agent": UA, "Accept": "application/rss+xml, application/xml, application/json, */*"}, timeout=timeout)
    r.raise_for_status()
    return r


def _query(name: str, symbol: str) -> str:
    nm = legacy.clean_name(name or "")
    return f'"{nm}" (stock OR shares OR NSE)' if nm else f"{symbol} share NSE"


def fetch_google(symbol: str, name: str, days: int = 3) -> list:
    return parse_rss(_http(GOOGLE.format(q=quote(_query(name, symbol) + f" when:{days}d"))).content, "google")


def fetch_bing(symbol: str, name: str, days: int = 3) -> list:
    return parse_rss(_http(BING.format(q=quote(_query(name, symbol)))).content, "bing")


def fetch_yahoo(symbol: str, name: str, days: int = 3) -> list:
    return parse_yahoo(_http(YAHOO.format(q=quote(symbol + ".NS"))).json(), symbol, name)


_ET_CACHE: dict = {}


def fetch_et_all() -> list:
    """The ET markets feed, fetched once per scan; each stock then filters it by company name."""
    if "items" not in _ET_CACHE:
        _ET_CACHE["items"] = parse_rss(_http(ET_MARKETS).content, "et", 60)
    return _ET_CACHE["items"]


def fetch_et(symbol: str, name: str, days: int = 3) -> list:
    return [i for i in fetch_et_all() if is_specific(i["title"], name, symbol)]


class NseClient:
    """NSE's website API (announcements, board-meeting calendar). Needs a cookie and browser-like headers and often blocks cloud
    IPs, so it gives up after `max_fail` failures in a row and every method returns None/[] instead of raising."""

    def __init__(self, session=None, max_fail: int = 3):
        self.sess, self.max_fail, self.fails = session, max_fail, 0

    @property
    def ok(self) -> bool:
        return self.fails < self.max_fail

    def _get(self, url: str):
        import requests

        if self.sess is None:
            self.sess = requests.Session()
            self.sess.headers.update(NSE_HEADERS)
            self.sess.get(NSE_HOME, timeout=15)
        r = self.sess.get(url, headers=NSE_HEADERS, timeout=20)
        r.raise_for_status()
        return r.json()

    def _safe(self, url: str):
        if not self.ok:
            return None
        try:
            js = self._get(url)
            self.fails = 0
            return js
        except Exception as exc:
            self.fails += 1
            print(f"[news] NSE request failed ({exc.__class__.__name__}: {str(exc)[:80]})" + ("; giving up on NSE for this scan" if not self.ok else ""))
            return None

    def announcements(self, symbol: str) -> Optional[list]:
        js = self._safe(NSE_ANN.format(s=quote(symbol)))
        return None if js is None else parse_nse_announcements(js, symbol)

    def results_date(self, symbol: str, today: date) -> Optional[date]:
        js = self._safe(NSE_CAL.format(s=quote(symbol)))
        return None if js is None else parse_nse_results_date(js, today)


def enrich_results_dates(fin: dict, symbols: list, nse, today: date) -> int:
    """Use NSE's board-meeting calendar to improve the 'results soon' veto: the earliest of Yahoo's date and NSE's date wins.
    Returns how many stocks got an NSE date."""
    n = 0
    for sym in symbols:
        if nse is None or not getattr(nse, "ok", True):
            break
        try:
            d = nse.results_date(sym, today)
        except Exception as exc:
            print(f"[news] NSE calendar {sym}: {exc}")
            continue
        if d is None:
            continue
        cur = legacy_date(fin.get(sym, {}).get("next_results"))
        if cur is None or cur < today or d < cur:
            fin.setdefault(sym, {})["next_results"] = d.isoformat()
            fin[sym]["results_source"] = "NSE board-meeting calendar"
        n += 1
        time.sleep(0.3)
    return n


def legacy_date(x) -> Optional[date]:
    try:
        return datetime.fromisoformat(str(x)[:10]).date()
    except Exception:
        return None


# ------------------------------------------------------------------- roll-up
def _norm(t: str) -> str:
    return re.sub(r"\W+", "", t.lower())[:60]


def build_item(raw: list, symbol: str, name: str, mcap_cr: Optional[float], now_ts: float, days: float = 3.0) -> dict:
    """Classify the raw headlines of one stock and roll them up. Undated headlines are dropped (freshness cannot be shown)."""
    items, seen, undated = [], set(), 0
    for r in raw:
        if r.get("t") is None:
            undated += 1
            continue
        age = max(0.0, (now_ts - r["t"]) / 86400.0)
        if age > days:
            continue
        key = _norm(r["title"])
        if key in seen:
            continue
        seen.add(key)
        c = classify(r["title"], r.get("text", ""), mcap_cr)
        nse = r.get("via") == "nse"
        specific = nse or r.get("via") == "yahoo_related" or is_specific(f"{r['title']} {r.get('text', '')}", name, symbol)
        if not specific:
            continue                                      # about another company, a sector or the whole market: not evidence for THIS stock
        if not c["labels"] and not nse and is_noise(r["title"]):
            continue                                      # a price-move report / market wrap with no real event in it
        credible = nse or is_credible(r.get("source", ""))
        impact = c["impact"]
        if impact == "strong_positive" and not (specific and credible):
            impact = "mild_positive"                      # an unverifiable big claim is only a mild clue
        if impact == "severe_negative" and not specific:
            impact = "negative"                           # may be about a similarly named company: caution, not a veto
        items.append({"title": r["title"][:180], "source": r.get("source", ""), "link": r.get("link", ""), "via": r.get("via", ""),
                      "age_days": round(age, 1), "t": r["t"], "impact": impact, "labels": c["labels"], "specific": specific,
                      "credible": credible, "order_cr": c["order_cr"], "order_pct_mcap": c["order_pct_mcap"]})
    items.sort(key=lambda i: (RANK[i["impact"]], i["age_days"]))
    impacts = {i["impact"] for i in items}
    overall = "neutral"
    for cand in ("severe_negative", "negative", "strong_positive", "mild_positive"):
        if cand in impacts:
            overall = cand
            break
    flags = sorted({lab for i in items if i["impact"] == "severe_negative" for lab in i["labels"]})
    return {"impact": overall, "items": items, "flags": flags, "undated": undated, "fresh_items": sum(1 for i in items if i["age_days"] <= 2.0)}


def _tone(impact: str) -> str:
    return {"strong_positive": "positive", "mild_positive": "positive", "negative": "negative", "severe_negative": "negative"}.get(impact, "neutral")


# --------------------------------------------------------------------- cache
def _load_cache(path: Optional[Path]) -> dict:
    try:
        return json.loads(Path(path).read_text(encoding="utf-8")) if path and Path(path).exists() else {}
    except Exception:
        return {}


def _save_cache(path: Optional[Path], cache: dict, now_ts: float) -> None:
    if not path:
        return
    keep = {s: v for s, v in cache.items() if now_ts - v.get("at", 0) <= CACHE_KEEP_DAYS * 86400}
    for s in sorted(keep, key=lambda k: keep[k].get("at", 0))[:-CACHE_MAX_SYMBOLS]:
        keep.pop(s, None)
    try:
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        Path(path).write_text(json.dumps(keep, separators=(",", ":")), encoding="utf-8")
    except Exception as exc:
        print(f"[news] could not write the news cache: {exc}")


def default_fetchers() -> dict:
    return {"google": fetch_google, "bing": fetch_bing, "yahoo": fetch_yahoo, "et": fetch_et}


# ------------------------------------------------------------------- collect
def collect(entries: list, cfg: Config, cache_path: Optional[Path] = None, *, nse=None, fetchers: Optional[dict] = None,
            now: Optional[datetime] = None, budget_s: Optional[float] = None, sleep: Callable[[float], None] = time.sleep) -> dict:
    """entries = [{'symbol','name','mcap_cr'}] best first. At most cfg.hc_news_max_symbols stocks are fetched (the rest get
    no news result). -> {symbol: {'checked': bool, 'impact', 'items', 'flags', 'sources': {...}, 'asof'}}.
    `checked` is False when no source answered for that stock: the news pillar then stays grey instead of 'no news'."""
    now_ts = (now or datetime.now(timezone.utc)).timestamp()
    fetchers = fetchers if fetchers is not None else default_fetchers()
    days = float(str(cfg.news_lookback).rstrip("dD") or 3)
    ttl = cfg.hc_news_cache_hours * 3600
    budget = budget_s if budget_s is not None else cfg.hc_news_budget_s
    cache = _load_cache(cache_path)
    out, t0, fetched = {}, time.time(), 0
    for e in entries[: cfg.hc_news_max_symbols]:
        sym, name, mcap = e["symbol"], e.get("name") or e["symbol"], e.get("mcap_cr")
        hit = cache.get(sym)
        if hit and now_ts - hit.get("at", 0) < ttl:
            raw, status = hit["raw"], hit["sources"]
        elif time.time() - t0 > budget:
            print(f"[news] time budget used up: {sym} and later stocks have no news result")
            continue
        else:
            raw, status = [], {}
            with ThreadPoolExecutor(max_workers=max(1, len(fetchers))) as ex:
                futs = {k: ex.submit(fn, sym, name) for k, fn in fetchers.items()}
                for k, f in futs.items():
                    try:
                        got = f.result(timeout=30)
                        status[k] = len(got)
                        raw += got
                    except Exception as exc:
                        status[k] = f"unavailable ({exc.__class__.__name__})"
            if nse is not None and getattr(nse, "ok", True):
                try:
                    got = nse.announcements(sym)
                    if got is None:
                        status["nse"] = "unavailable"
                    else:
                        status["nse"] = len(got)
                        raw += got
                except Exception as exc:
                    status["nse"] = f"unavailable ({exc.__class__.__name__})"
            elif nse is not None:
                status["nse"] = "unavailable"
            fetched += 1
            if any(isinstance(v, int) for v in status.values()):
                cache[sym] = {"at": now_ts, "sources": status, "raw": [{k: v for k, v in r.items() if k != "text" or r.get("via") == "nse"} for r in raw][:60]}
            sleep(0.4)
        ok = [k for k, v in status.items() if isinstance(v, int)]
        item = build_item(raw, sym, name, mcap, now_ts, days)
        item.update(checked=bool(ok), sources=status, sources_ok=len(ok), sources_total=len(status), asof=datetime.fromtimestamp(now_ts, timezone.utc).isoformat(timespec="minutes"))
        item["items"] = item["items"][:CACHE_MAX_ITEMS]
        out[sym] = item
    _save_cache(cache_path, cache, now_ts)
    down = [k for k in default_fetchers() if out and all(isinstance(v["sources"].get(k), str) for v in out.values() if k in v["sources"])]
    print(f"[news] {len(out)} stocks, {fetched} fetched (rest cached)" + (f"; sources down for every stock: {', '.join(down)}" if down else ""))
    return out


def tag_from_intel(signals: list, news_by_symbol: dict) -> list:
    """Fill the legacy per-signal news fields (tag, flags, events, headlines) from the richer result. Returns the signals
    that were covered, so the caller can fall back to the old Google-only tagger for the rest. Warning-only: no score change."""
    covered = []
    for s in signals:
        n = news_by_symbol.get(s.symbol)
        if not n or not n.get("checked"):
            continue
        titles = [i["title"] for i in n["items"]]
        s.news_tag = _tone(n["impact"]) if titles else "no recent headlines"
        s.news_flags = list(dict.fromkeys(list(s.news_flags) + list(n.get("flags", []))))
        s.news_events = legacy.find_events(titles)
        s.headlines = [{"title": i["title"], "source": i["source"], "link": i["link"]} for i in n["items"][:2]]
        s.feat["news_score"] = {"strong_positive": 2, "mild_positive": 1, "neutral": 0, "negative": -1, "severe_negative": -2}[n["impact"]]
        covered.append(s)
    return covered
