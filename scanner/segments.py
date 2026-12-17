"""Market-cap segments (LARGE / MID / SMALL) used for the segment-wise market breadth.

Preferred source: NSE's own constituent lists (Nifty 100 = large, Nifty Midcap 150 = mid, Nifty Smallcap 250 = small).
They are cached in data/segments_cache.csv, so a blocked download on a later day still uses the last good lists.
Anything not in those lists (the rest of the 2,000-stock universe) counts as SMALL.

Fallback when the lists were never downloaded: a proxy from the liquidity rank in data/market-universe.csv
(top 100 = LARGE, 101-250 = MID, the rest SMALL), mirroring AMFI's rank-based market-cap buckets. The report says
which source was used, because a turnover rank is only an approximation of market capitalisation.
"""
from __future__ import annotations

import io

import pandas as pd
import requests

from .config import Config

BASE = "https://nsearchives.nseindia.com/content/indices/"
INDEX_LISTS = {
    "LARGE": BASE + "ind_nifty100list.csv",
    "MID": BASE + "ind_niftymidcap150list.csv",
    "SMALL": BASE + "ind_niftysmallcap250list.csv",
}
MIN_ROWS = {"LARGE": 80, "MID": 100, "SMALL": 150}      # sanity check on a downloaded list
SEGMENTS = ("LARGE", "MID", "SMALL")
LABEL = {"LARGE": "Large", "MID": "Mid", "SMALL": "Small"}


def fetch_index_list(url: str) -> list:
    """Symbols of one NSE index constituent CSV. Raises on any problem (the caller treats that as 'not available')."""
    from .universe import HEADERS
    r = requests.get(url, headers=HEADERS, timeout=20)
    r.raise_for_status()
    df = pd.read_csv(io.StringIO(r.text))
    df.columns = [str(c).strip() for c in df.columns]
    if "Symbol" not in df.columns:
        raise ValueError("no Symbol column")
    return [str(s).strip().upper() for s in df["Symbol"].dropna() if str(s).strip()]


def _from_lists(lists: dict, symbols) -> dict:
    out = {}
    for seg in ("SMALL", "MID", "LARGE"):          # later assignment wins: LARGE > MID > SMALL if a symbol is in two lists
        for s in lists.get(seg, []):
            out[s] = seg
    return {s: out.get(s, "SMALL") for s in symbols}


def _proxy(universe: pd.DataFrame, cfg: Config) -> dict:
    if "liquidity_rank" in universe.columns and universe["liquidity_rank"].notna().any():
        rank = universe["liquidity_rank"].astype(float)
    elif "avg_turnover_cr" in universe.columns and universe["avg_turnover_cr"].notna().any():
        rank = universe["avg_turnover_cr"].astype(float).rank(ascending=False)
    else:
        return {}
    seg = pd.Series("SMALL", index=universe.index)
    seg[rank <= cfg.segment_proxy_mid] = "MID"
    seg[rank <= cfg.segment_proxy_large] = "LARGE"
    return dict(zip(universe["symbol"], seg))


def load_segments(universe: pd.DataFrame, cfg: Config) -> tuple:
    """Returns ({symbol: LARGE|MID|SMALL}, description). Never raises; {} means 'no segment information'."""
    symbols = list(universe["symbol"])
    lists, err = {}, None
    try:
        for seg, url in INDEX_LISTS.items():
            syms = fetch_index_list(url)
            if len(syms) < MIN_ROWS[seg]:
                raise ValueError(f"{seg} list has only {len(syms)} rows")
            lists[seg] = syms
        rows = [(s, seg) for seg, syms in lists.items() for s in syms]
        try:
            cfg.segments_cache.parent.mkdir(parents=True, exist_ok=True)
            pd.DataFrame(rows, columns=["symbol", "segment"]).to_csv(cfg.segments_cache, index=False)
        except OSError:
            pass
        return _from_lists(lists, symbols), "NSE Nifty 100 / Midcap 150 / Smallcap 250 lists"
    except Exception as exc:
        err = exc
    try:
        if cfg.segments_cache.exists():
            c = pd.read_csv(cfg.segments_cache)
            if {"symbol", "segment"} <= set(c.columns) and len(c) >= 300:
                lists = {seg: list(c.loc[c["segment"] == seg, "symbol"]) for seg in SEGMENTS}
                return _from_lists(lists, symbols), "cached NSE index lists (download failed)"
    except Exception:
        pass
    proxy = _proxy(universe, cfg)
    if proxy:
        return proxy, f"liquidity-rank proxy (NSE index lists unavailable: {err})"
    return {}, "unavailable"
