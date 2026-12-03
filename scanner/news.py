"""Free news layer: Google News RSS + Economic Times RSS, scored with a simple finance keyword list.

This is a crude headline-tone check, NOT understanding. It exists to flag obvious red flags
(probe, fraud, default...) next to a technical signal, and to show the market's headline mood.
"""
from __future__ import annotations

import re
import time
import xml.etree.ElementTree as ET
from urllib.parse import quote

import requests

from .config import Config

HEADERS = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/124.0 Safari/537.36"}
GOOGLE_NEWS = "https://news.google.com/rss/search?q={q}&hl=en-IN&gl=IN&ceid=IN:en"
ET_MARKETS = "https://economictimes.indiatimes.com/markets/rssfeeds/1977021501.cms"

POSITIVE = [
    "surge", "surges", "rally", "rallies", "jumps", "soars", "record high", "upgrade", "upgrades", "upgraded",
    "beats estimates", "beats", "strong results", "profit rises", "profit jumps", "net profit up", "order win",
    "bags order", "wins order", "secures order", "buyback", "bonus issue", "raises guidance", "outperform",
    "buy rating", "target price raised", "stake buy", "expansion", "gains",
]
NEGATIVE = [
    "plunge", "plunges", "falls", "slumps", "tumbles", "downgrade", "downgrades", "downgraded", "misses",
    "weak results", "profit falls", "net loss", "loss widens", "cuts guidance", "sell rating",
    "target price cut", "resigns", "resignation", "penalty", "slides", "selloff", "sell-off",
]
RED_FLAGS = [
    "fraud", "sebi order", "sebi probe", "probe", "raid", "insolvency", "default", "auditor resigns",
    "pledge", "scam", "arrest", "bankruptcy", "delisting", "forensic audit", "short seller", "short-seller",
]


def _rx(words: list) -> re.Pattern:
    return re.compile(r"\b(?:" + "|".join(re.escape(w) for w in words) + r")\b", re.I)


EVENT_WORDS = [
    "stock split", "bonus issue", "bonus shares", "ex-bonus", "ex-split", "record date", "ex-date", "ex date",
    "demerger", "rights issue", "merger", "amalgamation", "buyback", "delisting",
]

_POS, _NEG, _RED, _EVT = _rx(POSITIVE), _rx(NEGATIVE), _rx(RED_FLAGS), _rx(EVENT_WORDS)


def find_events(titles: list) -> list:
    """Corporate-event words (split, bonus, record date...) that make price levels unreliable."""
    out = []
    for t in titles:
        for m in _EVT.findall(t):
            m = m.lower()
            if m not in out:
                out.append(m)
    return out


def score_titles(titles: list) -> tuple[int, list]:
    """Each headline counts once: +1 if it has a positive phrase, -1 if negative. Red flags listed separately."""
    score, flags = 0, []
    for t in titles:
        score += (1 if _POS.search(t) else 0) - (1 if _NEG.search(t) else 0)
        for m in _RED.findall(t):
            if m.lower() not in flags:
                flags.append(m.lower())
    return score, flags


def tone(score: int) -> str:
    return "positive" if score >= 2 else "negative" if score <= -2 else "neutral"


def clean_name(name: str) -> str:
    return re.sub(r"\b(Limited|Ltd\.?)\b", "", name, flags=re.I).strip(" .,")


def _parse_items(xml_bytes: bytes, max_items: int) -> list:
    root = ET.fromstring(xml_bytes)
    items = []
    for it in root.iter("item"):
        title = (it.findtext("title") or "").strip()
        if not title:
            continue
        src = (it.findtext("source") or "").strip()
        if src and title.endswith(" - " + src):
            title = title[: -len(src) - 3]
        elif not src and " - " in title:
            title, src = title.rsplit(" - ", 1)
        items.append({"title": title, "source": src, "link": (it.findtext("link") or "").strip()})
        if len(items) >= max_items:
            break
    return items


def _dedupe(items: list) -> list:
    seen, out = set(), []
    for it in items:
        key = re.sub(r"\W+", "", it["title"].lower())[:60]
        if key not in seen:
            seen.add(key)
            out.append(it)
    return out


def fetch_feed(url: str, max_items: int = 10) -> list:
    r = requests.get(url, headers=HEADERS, timeout=15)
    r.raise_for_status()
    return _parse_items(r.content, max_items)


def google_news(query: str, max_items: int = 8) -> list:
    return fetch_feed(GOOGLE_NEWS.format(q=quote(query)), max_items)


def tag_signals(signals: list, cfg: Config) -> None:
    """Attach headline tone, red-flag words and corporate-event words to each signal in place.

    Deliberately WARNING ONLY: the score is not changed, because there is no evidence yet that this crude
    keyword tone predicts anything. The tone is logged with each signal so that can be checked later."""
    for s in signals:
        try:
            items = _dedupe(google_news(f'"{clean_name(s.name)}" stock when:{cfg.news_lookback}', 8))
        except Exception as exc:
            print(f"[news] {s.symbol}: {exc}")
            continue
        titles = [i["title"] for i in items]
        score, flags = score_titles(titles)
        s.news_tag = tone(score) if titles else "no recent headlines"
        s.news_flags = flags
        s.news_events = find_events(titles)
        s.headlines = items[:2]
        s.feat["news_score"] = score
        time.sleep(0.6)


def market_headlines(n: int = 6) -> dict:
    items = []
    for fetch in (lambda: google_news("Indian stock market Nifty Sensex when:1d", 8),
                  lambda: fetch_feed(ET_MARKETS, 8)):
        try:
            items += fetch()
        except Exception as exc:
            print(f"[news] market headlines: {exc}")
    items = _dedupe(items)[:n]
    score, flags = score_titles([i["title"] for i in items])
    return {"items": items, "tone": tone(score), "score": score, "flags": flags}
