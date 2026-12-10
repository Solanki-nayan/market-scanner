"""Free market-intelligence data refresh.

Builds a daily NSE EQ universe ranked by 20-session average traded value and
fetches daily FII/DII cash-market flows from the free FII Markets API.
Intraday quotes are requested by the dashboard through the Cloudflare Worker.
"""
from __future__ import annotations

import argparse
import json
import re
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pandas as pd
import requests

from .config import DATA_DIR, ROOT
from .data import _normalize
from .universe import HEADERS, NSE_URL

EQUITY_MASTER_URLS = (
    "https://nsearchives.nseindia.com/content/equities/EQUITY_L.csv",
    "https://archives.nseindia.com/content/equities/EQUITY_L.csv",
)
FII_DII_URL = "https://fii.markets/api/v1/fii-dii/daily?limit=60"
FII_LATEST_URL = "https://fii.markets/api/v1/latest"
TARGET_STOCKS = 2000
BATCH_SIZE = 80


def _now_utc() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def _read_equity_master(session: requests.Session | None = None) -> pd.DataFrame:
    session = session or requests.Session()
    last_error: Exception | None = None
    for url in EQUITY_MASTER_URLS:
        try:
            response = session.get(url, headers=HEADERS, timeout=25)
            response.raise_for_status()
            raw = pd.read_csv(pd.io.common.StringIO(response.content.decode("utf-8-sig", errors="replace")))
            raw.columns = [str(c).strip().upper() for c in raw.columns]
            symbol_col = next((c for c in ("SYMBOL", "TCKR SYM", "TICKER") if c in raw.columns), None)
            series_col = next((c for c in ("SERIES", "SERIES TYPE") if c in raw.columns), None)
            name_col = next((c for c in ("NAME OF COMPANY", "COMPANY NAME", "NAME") if c in raw.columns), None)
            if not symbol_col:
                raise ValueError("NSE equity master has no symbol column")
            if series_col:
                raw = raw[raw[series_col].astype(str).str.upper().str.strip().eq("EQ")]
            out = pd.DataFrame({
                "symbol": raw[symbol_col].astype(str).str.strip().str.upper(),
                "name": raw[name_col].astype(str).str.strip() if name_col else raw[symbol_col].astype(str).str.strip(),
            })
            out = out[out.symbol.str.fullmatch(r"[A-Z0-9&-]{1,20}", na=False)]
            out = out[~out.name.str.contains(r"\b(ETF|EXCHANGE TRADED FUND|INDEX FUND)\b", case=False, na=False)]
            out = out.drop_duplicates("symbol").reset_index(drop=True)
            if len(out) < TARGET_STOCKS:
                raise ValueError(f"NSE equity master returned only {len(out)} eligible EQ stocks")
            return out
        except Exception as exc:  # try the alternate archive host
            last_error = exc
    raise RuntimeError(f"could not load NSE EQ security master: {last_error}")


def _sector_map(session: requests.Session | None = None) -> dict[str, str]:
    session = session or requests.Session()
    try:
        r = session.get(NSE_URL, headers=HEADERS, timeout=20)
        r.raise_for_status()
        df = pd.read_csv(pd.io.common.StringIO(r.text))
        df.columns = [str(c).strip() for c in df.columns]
        if "Symbol" not in df or "Industry" not in df:
            return {}
        return dict(zip(df.Symbol.astype(str).str.strip().str.upper(), df.Industry.astype(str).str.strip()))
    except Exception as exc:
        print(f"[market-intel] sector map unavailable: {exc}")
        return {}


def _fetch_liquidity(tickers: list[str], batch_size: int = BATCH_SIZE) -> dict[str, dict[str, float]]:
    """Use 20 recent daily candles to estimate traded-value and volume liquidity."""
    import yfinance as yf

    ranked: dict[str, dict[str, float]] = {}
    for offset in range(0, len(tickers), batch_size):
        chunk = tickers[offset:offset + batch_size]
        frame = None
        for attempt in range(3):
            try:
                frame = yf.download(
                    chunk, period="1mo", interval="1d", group_by="ticker", auto_adjust=False,
                    threads=True, progress=False, timeout=30,
                )
                if frame is not None and not frame.empty:
                    break
            except Exception as exc:
                print(f"[market-intel] Yahoo batch {offset // batch_size + 1} attempt {attempt + 1}: {exc}")
            time.sleep(2 * (attempt + 1))
        parsed = _normalize(frame, chunk)
        for ticker, df in parsed.items():
            if df.empty:
                continue
            recent = df.tail(20)
            close = pd.to_numeric(recent.Close, errors="coerce")
            volume = pd.to_numeric(recent.Volume, errors="coerce").fillna(0)
            traded = (close * volume).dropna()
            traded = traded[traded > 0]
            valid_volume = volume[volume > 0]
            if len(traded) < 5 or len(valid_volume) < 5:
                continue
            ranked[ticker] = {
                "avg_turnover_cr": float(traded.mean() / 10_000_000),
                "avg_volume": float(valid_volume.mean()),
            }
        print(f"[market-intel] liquidity batch {offset // batch_size + 1}: {len(parsed)}/{len(chunk)} downloaded")
        time.sleep(0.7)
    return ranked


def build_liquidity_universe(limit: int = TARGET_STOCKS) -> dict[str, Any]:
    """Build the top-N NSE EQ list by 20-session average traded value."""
    master = _read_equity_master()
    sectors = _sector_map()
    master["sector"] = master.symbol.map(sectors).fillna("")
    master["ticker"] = master.symbol + ".NS"
    metrics = _fetch_liquidity(master.ticker.tolist())
    master["avg_turnover_cr"] = master.ticker.map(lambda t: metrics.get(t, {}).get("avg_turnover_cr"))
    master["avg_volume"] = master.ticker.map(lambda t: metrics.get(t, {}).get("avg_volume"))
    master = master.dropna(subset=["avg_turnover_cr", "avg_volume"])
    master = master[master.avg_turnover_cr > 0].sort_values("avg_turnover_cr", ascending=False).head(limit).copy()
    master["liquidity_rank"] = range(1, len(master) + 1)
    if master.empty:
        raise RuntimeError("Yahoo Finance returned no usable turnover data; previous universe was not replaced")

    records = []
    for row in master.itertuples(index=False):
        records.append({
            "symbol": str(row.symbol), "name": str(row.name), "sector": str(row.sector or "Unclassified"),
            "avg_turnover_cr": round(float(row.avg_turnover_cr), 3),
            "avg_volume": int(float(row.avg_volume)), "liquidity_rank": int(row.liquidity_rank),
        })
    output_path = ROOT / "docs" / "market-universe.json"
    if len(records) < limit and output_path.exists():
        try:
            previous = json.loads(output_path.read_text(encoding="utf-8"))
            if len(previous.get("stocks", [])) >= limit:
                previous["last_check"] = _now_utc()
                previous["last_check_warning"] = (
                    f"Today's refresh returned only {len(records)} ranked stocks; preserved the previous "
                    f"{len(previous.get('stocks', []))}-stock universe instead."
                )
                _write_json(output_path, previous)
                print("[market-intel] partial refresh; kept previous complete universe")
                return previous
        except Exception:
            pass
    payload = {
        "schema": 1, "generated_at": _now_utc(), "asof": datetime.now().date().isoformat(),
        "source": "NSE EQ security master + Yahoo Finance 20-session daily OHLCV",
        "ranking": "20-session average traded value (close × volume)",
        "target": limit, "count": len(records), "status": "ready" if len(records) >= limit else "partial",
        "stocks": records,
    }
    _write_json(output_path, payload)
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    master[["symbol", "name", "sector", "ticker", "avg_turnover_cr", "avg_volume", "liquidity_rank"]].to_csv(
        DATA_DIR / "market-universe.csv", index=False
    )
    print(f"[market-intel] wrote {len(records)}/{limit} liquidity-ranked NSE stocks")
    return payload


def _walk_dicts(value: Any):
    if isinstance(value, dict):
        yield value
        for child in value.values():
            yield from _walk_dicts(child)
    elif isinstance(value, list):
        for child in value:
            yield from _walk_dicts(child)


def _find_records(payload: Any) -> list[dict]:
    candidates = []
    if isinstance(payload, list):
        candidates.append(payload)
    for obj in _walk_dicts(payload):
        for key, value in obj.items():
            if str(key).lower() in {"data", "rows", "records", "results", "daily", "items"} and isinstance(value, list):
                candidates.append(value)
    for candidate in candidates:
        rows = [x for x in candidate if isinstance(x, dict)]
        if rows:
            return rows
    return []


def _flatten_row(row: dict) -> dict:
    out = {}
    for key, value in row.items():
        if isinstance(value, dict):
            nested = _flatten_row(value)
            for nested_key, nested_value in nested.items():
                out.setdefault(nested_key, nested_value)
        else:
            out[key] = value
    return out


def _number(row: dict, aliases: tuple[str, ...]) -> float | None:
    normalized = {re.sub(r"[^a-z0-9]", "", str(k).lower()): v for k, v in _flatten_row(row).items()}
    for alias in aliases:
        value = normalized.get(re.sub(r"[^a-z0-9]", "", alias.lower()))
        if value is None or value == "":
            continue
        try:
            return float(str(value).replace(",", "").replace("₹", "").strip())
        except (TypeError, ValueError):
            continue
    return None


def _date_value(row: dict) -> str:
    normalized = {re.sub(r"[^a-z0-9]", "", str(k).lower()): v for k, v in _flatten_row(row).items()}
    for key in ("date", "trading_date", "trade_date", "business_date", "as_of"):
        value = normalized.get(re.sub(r"[^a-z0-9]", "", key.lower()))
        if value:
            text = str(value).strip()
            parsed = pd.to_datetime(text, errors="coerce", dayfirst=not bool(re.match(r"^\d{4}-\d{2}-\d{2}", text)))
            if not pd.isna(parsed):
                return parsed.date().isoformat()
    return ""


def _normalise_flow(row: dict) -> dict | None:
    date_value = _date_value(row)
    if not date_value:
        return None
    fii_net = _number(row, (
        "fii_net", "fpi_net", "fii_net_cr", "fpi_net_cr", "fii_net_value", "fpi_net_value",
        "fpi_equity_net", "fpi_net_equity", "fii_net_equity", "fii_net_purchase_sale", "fpi_exchange_net", "net_fii", "net_fpi",
    ))
    dii_net = _number(row, (
        "dii_net", "dii_net_cr", "dii_net_value", "dii_net_equity", "dii_net_purchase_sale", "dii_exchange_net", "net_dii",
    ))
    if fii_net is None:
        buy = _number(row, ("fii_buy", "fpi_buy", "fii_purchase", "fpi_purchase", "fpi_equity_buy", "fpi_buy_equity"))
        sell = _number(row, ("fii_sell", "fpi_sell", "fii_sales", "fpi_sales", "fpi_equity_sell", "fpi_sell_equity"))
        if buy is not None and sell is not None:
            fii_net = buy - sell
    if dii_net is None:
        buy = _number(row, ("dii_buy", "dii_purchase", "dii_gross_buy", "dii_equity_buy"))
        sell = _number(row, ("dii_sell", "dii_sales", "dii_gross_sell", "dii_equity_sell"))
        if buy is not None and sell is not None:
            dii_net = buy - sell
    if fii_net is None and dii_net is None:
        return None
    return {
        "date": date_value, "fii_net_cr": round(fii_net, 2) if fii_net is not None else None,
        "dii_net_cr": round(dii_net, 2) if dii_net is not None else None,
        "status": str(row.get("status") or row.get("data_status") or "reported"),
    }


def fetch_fii_dii() -> dict[str, Any]:
    """Fetch the free FII/DII daily series; fail-soft and preserve provider diagnostics."""
    headers = {"User-Agent": "MarketScanner/2.0 (personal research dashboard)", "Accept": "application/json"}
    raw: Any = None
    errors = []
    for url in (FII_DII_URL, FII_LATEST_URL):
        try:
            response = requests.get(url, headers=headers, timeout=20)
            response.raise_for_status()
            raw = response.json()
            rows = _find_records(raw)
            normalised = [x for x in (_normalise_flow(r) for r in rows) if x]
            if normalised:
                unique = {r["date"]: r for r in normalised}
                normalised = sorted(unique.values(), key=lambda r: r["date"])[-60:]
                last5 = normalised[-5:]
                payload = {
                    "schema": 1, "generated_at": _now_utc(), "available": True,
                    "source": "NSDL / SEBI / NSE, compiled by FII Markets (fii.markets)",
                    "source_url": "https://fii.markets/api", "unit": "₹ crore",
                    "latest": normalised[-1], "rows": normalised,
                    "fii_net_5d_cr": round(sum(r["fii_net_cr"] or 0 for r in last5), 2),
                    "dii_net_5d_cr": round(sum(r["dii_net_cr"] or 0 for r in last5), 2),
                    "note": "Daily cash-market flows. Figures may be provisional and can be revised.",
                }
                _write_json(ROOT / "docs" / "fii-dii.json", payload)
                print(f"[market-intel] FII/DII refreshed through {payload['latest']['date']}")
                return payload
            errors.append(f"{url}: response did not contain recognized daily FII/DII net-flow fields")
        except Exception as exc:
            errors.append(f"{url}: {exc}")
    payload = {
        "schema": 1, "generated_at": _now_utc(), "available": False,
        "source": "FII Markets API (NSDL / SEBI / NSE compiled data)",
        "error": "; ".join(errors),
        "note": "No new flow data was accepted. The dashboard will show unavailable rather than estimate institutional activity.",
    }
    # Keep any previously verified rows if a transient provider failure occurs.
    existing = ROOT / "docs" / "fii-dii.json"
    if existing.exists():
        try:
            old = json.loads(existing.read_text(encoding="utf-8"))
            # Keep the last published snapshot untouched during provider outages. This avoids
            # committing a new file on every scheduled retry and never replaces valid data.
            if old.get("available"):
                return old
            # only a placeholder/failed file exists: replace it so the real error is visible on the dashboard
        except Exception:
            pass
    _write_json(existing, payload)
    print(f"[market-intel] FII/DII unavailable: {payload['error']}")
    return payload


def _write_json(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(payload, ensure_ascii=False, separators=(",", ":"), allow_nan=False), encoding="utf-8")
    tmp.replace(path)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("universe", "flows", "refresh"), nargs="?", default="refresh")
    parser.add_argument("--limit", type=int, default=TARGET_STOCKS)
    args = parser.parse_args(argv)
    failed = False
    if args.mode in ("universe", "refresh"):
        try:
            result = build_liquidity_universe(max(1, args.limit))
            if result["count"] < args.limit:
                print(f"[market-intel] WARNING: only {result['count']} liquid stocks are currently available")
        except Exception as exc:
            failed = True
            print(f"[market-intel] universe refresh failed: {exc}")
    if args.mode in ("flows", "refresh"):
        result = fetch_fii_dii()
        if not result.get("available"):
            print("[market-intel] FII/DII source has not returned a parseable update")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
