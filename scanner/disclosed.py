"""DISCLOSED data (published by the exchange), kept apart from the technical INTERPRETATIONS in indicators.py.

Delivery percentage comes from NSE's daily security-wise bhavcopy. It is logged and shown, never scored: it enters
the score only if the backtest/track record shows it helps. Every call is fail-soft (None on any problem) because
NSE can block cloud IPs or publish late; the scan never depends on it.
"""
from __future__ import annotations

import io
from datetime import date
from typing import Optional

import pandas as pd

URL = "https://nsearchives.nseindia.com/products/content/sec_bhavdata_full_{d:%d%m%Y}.csv"
HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; market-scanner)", "Accept": "text/csv,*/*"}


def parse_delivery(text: str) -> dict:
    """CSV text -> {SYMBOL: delivery %} for the EQ series only."""
    df = pd.read_csv(io.StringIO(text), skipinitialspace=True)
    df.columns = [c.strip().upper() for c in df.columns]
    if not {"SYMBOL", "SERIES", "DELIV_PER"}.issubset(df.columns):
        return {}
    df = df[df["SERIES"].astype(str).str.strip() == "EQ"]
    vals = pd.to_numeric(df["DELIV_PER"], errors="coerce")
    return {str(s).strip(): float(v) for s, v in zip(df["SYMBOL"], vals) if pd.notna(v)}


def fetch_delivery(day: date, getter=None) -> Optional[dict]:
    """Delivery % per symbol for `day`, or None when unavailable."""
    try:
        if getter is None:
            import requests

            def getter(url):
                r = requests.get(url, headers=HEADERS, timeout=20)
                return r.text if r.status_code == 200 else None
        text = getter(URL.format(d=day))
        if not text:
            return None
        out = parse_delivery(text)
        return out or None
    except Exception as exc:
        print(f"[disclosed] delivery data unavailable: {exc}")
        return None
