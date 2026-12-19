"""Free market-intelligence data refresh.

Builds a daily NSE EQ universe ranked by 20-session average traded value and
fetches daily FII/DII cash-market flows from the free FII Markets API.
Intraday quotes are requested by the dashboard through the Cloudflare Worker.
"""
from __future__ import annotations

import argparse
import io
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


def _flatten_row(row: dict, prefix: str = "") -> dict:
    """Flatten nested dicts, keeping the path in the key (fii.net -> fii_net) so fii and dii never collide."""
    out = {}
    for key, value in row.items():
        name = f"{prefix}_{key}" if prefix else str(key)
        if isinstance(value, dict):
            out.update(_flatten_row(value, name))
        else:
            out[name] = value
    return out


def _nk(text: Any) -> str:
    return re.sub(r"[^a-z0-9]", "", str(text).lower())


def _to_float(value: Any) -> float | None:
    if value is None or isinstance(value, (bool, dict, list)) or value == "":
        return None
    try:
        return float(str(value).replace(",", "").replace("₹", "").strip())
    except (TypeError, ValueError):
        return None


def _number(row: dict, aliases: tuple[str, ...]) -> float | None:
    normalized = {_nk(k): v for k, v in _flatten_row(row).items()}
    for alias in aliases:
        n = _to_float(normalized.get(_nk(alias)))
        if n is not None:
            return n
    return None


def _date_value(row: dict) -> str:
    normalized = {_nk(k): v for k, v in _flatten_row(row).items()}
    for key in ("date", "trading_date", "trade_date", "business_date", "as_of", "day", "timestamp"):
        value = normalized.get(_nk(key))
        if value:
            text = str(value).strip()
            parsed = pd.to_datetime(text, errors="coerce", dayfirst=not bool(re.match(r"^\d{4}-\d{2}-\d{2}", text)))
            if not pd.isna(parsed):
                return parsed.date().isoformat()
    return ""


_FII_NET = ("fii_net", "fpi_net", "fii_net_cr", "fpi_net_cr", "fii_net_value", "fpi_net_value", "fpi_equity_net",
            "fpi_net_equity", "fii_net_equity", "fii_net_purchase_sale", "fpi_exchange_net", "net_fii", "net_fpi",
            "fii_fpi_net", "fii_fpi_net_value", "fii_equity_net", "fii_cash_net")
_DII_NET = ("dii_net", "dii_net_cr", "dii_net_value", "dii_net_equity", "dii_net_purchase_sale", "dii_exchange_net",
            "net_dii", "dii_equity_net", "dii_cash_net")


def _heuristic(row: dict, who: tuple[str, ...]) -> float | None:
    """Any key that mentions the investor group and 'net'; else buy minus sell."""
    flat = {_nk(k): _to_float(v) for k, v in _flatten_row(row).items()}
    mine = {k: v for k, v in flat.items() if any(w in k for w in who) and v is not None}
    for k, v in mine.items():
        if "net" in k and "percent" not in k and "pct" not in k:
            return v
    buy = next((v for k, v in mine.items() if "buy" in k or "purchase" in k), None)
    sell = next((v for k, v in mine.items() if "sell" in k or "sale" in k), None)
    return buy - sell if buy is not None and sell is not None else None


def _normalise_flow(row: dict) -> dict | None:
    """Wide format: one row per date holding both FII and DII figures."""
    date_value = _date_value(row)
    if not date_value:
        return None
    fii_net = _number(row, _FII_NET)
    dii_net = _number(row, _DII_NET)
    if fii_net is None:
        buy = _number(row, ("fii_buy", "fpi_buy", "fii_purchase", "fpi_purchase", "fpi_equity_buy", "fpi_buy_equity", "fii_gross_buy"))
        sell = _number(row, ("fii_sell", "fpi_sell", "fii_sales", "fpi_sales", "fpi_equity_sell", "fpi_sell_equity", "fii_gross_sell"))
        if buy is not None and sell is not None:
            fii_net = buy - sell
    if dii_net is None:
        buy = _number(row, ("dii_buy", "dii_purchase", "dii_gross_buy", "dii_equity_buy"))
        sell = _number(row, ("dii_sell", "dii_sales", "dii_gross_sell", "dii_equity_sell"))
        if buy is not None and sell is not None:
            dii_net = buy - sell
    if fii_net is None:
        fii_net = _heuristic(row, ("fii", "fpi"))
    if dii_net is None:
        dii_net = _heuristic(row, ("dii",))
    if fii_net is None and dii_net is None:
        return None
    return {
        "date": date_value, "fii_net_cr": round(fii_net, 2) if fii_net is not None else None,
        "dii_net_cr": round(dii_net, 2) if dii_net is not None else None,
        "status": str(row.get("status") or row.get("data_status") or "reported"),
    }


def _normalise_long(rows: list[dict]) -> list[dict]:
    """Long format (NSE style): one row per category per date, e.g. {category:'FII/FPI *', date, buyValue, sellValue, netValue}."""
    by_date: dict[str, dict] = {}
    for row in rows:
        date_value = _date_value(row)
        flat = _flatten_row(row)
        label = " ".join(str(v) for k, v in flat.items() if _nk(k) in {"category", "client", "clienttype", "type", "participant", "name", "investor", "investortype", "segment"} and isinstance(v, str)).lower()
        if not date_value or not label:
            continue
        who = "fii" if ("fii" in label or "fpi" in label or "foreign" in label) else "dii" if ("dii" in label or "domestic" in label) else ""
        if not who:
            continue
        net = _number(row, ("netValue", "net_value", "net", "net_purchase_sale", "net_cr", "netPurchaseSales", "net_amount"))
        if net is None:
            buy = _number(row, ("buyValue", "buy_value", "buy", "gross_purchase", "purchase", "grossBuy"))
            sell = _number(row, ("sellValue", "sell_value", "sell", "gross_sales", "sales", "grossSell"))
            if buy is not None and sell is not None:
                net = buy - sell
        if net is None:
            continue
        by_date.setdefault(date_value, {"date": date_value, "fii_net_cr": None, "dii_net_cr": None, "status": "reported"})[f"{who}_net_cr"] = round(net, 2)
    return list(by_date.values())


def normalise_rows(rows: list[dict]) -> list[dict]:
    """Try wide, then long format; returns one entry per date (sorted)."""
    wide = [x for x in (_normalise_flow(r) for r in rows) if x]
    both = [r for r in wide if r["fii_net_cr"] is not None and r["dii_net_cr"] is not None]
    long_rows = _normalise_long(rows)
    use = both or (long_rows if long_rows else wide)
    return sorted({r["date"]: r for r in use}.values(), key=lambda r: r["date"])


def _describe(raw: Any) -> str:
    """Short, safe description of an unrecognised response so the schema can be learned from the error."""
    rows = _find_records(raw)
    keys = list(_flatten_row(rows[0]).keys())[:14] if rows else (list(raw.keys())[:14] if isinstance(raw, dict) else [])
    sample = json.dumps(rows[0] if rows else raw, ensure_ascii=False)[:300]
    return f"keys={keys} sample={sample}"


def _fetch_nse_latest() -> list[dict]:
    """Secondary free source: NSE's own FII/DII table (latest session only; needs a cookie warm-up)."""
    s = requests.Session()
    h = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/120 Safari/537.36",
         "Accept": "application/json,text/plain,*/*", "Accept-Language": "en-US,en;q=0.9", "Referer": "https://www.nseindia.com/reports/fii-dii"}
    s.get("https://www.nseindia.com/", headers=h, timeout=15)
    r = s.get("https://www.nseindia.com/api/fiidiiTradeReact", headers=h, timeout=15)
    r.raise_for_status()
    return normalise_rows(_find_records(r.json()))


def _flows_current() -> bool:
    """True when docs/fii-dii.json already has today's (IST) row, so scheduled retries can stop early."""
    try:
        from datetime import datetime, timedelta, timezone
        today = (datetime.now(timezone.utc) + timedelta(hours=5, minutes=30)).strftime("%Y-%m-%d")
        data = json.loads((ROOT / "docs" / "fii-dii.json").read_text(encoding="utf-8"))
        return bool(data.get("available")) and str((data.get("latest") or {}).get("date", ""))[:10] == today
    except Exception:
        return False


def fetch_fii_dii() -> dict[str, Any]:
    """Fetch the free FII/DII daily series; fail-soft and preserve provider diagnostics."""
    headers = {"User-Agent": "MarketScanner/2.0 (personal research dashboard)", "Accept": "application/json"}
    errors = []
    existing = ROOT / "docs" / "fii-dii.json"
    old_rows: list[dict] = []
    if existing.exists():
        try:
            old = json.loads(existing.read_text(encoding="utf-8"))
            old_rows = old.get("rows") or [] if old.get("available") else []
        except Exception:
            old_rows = []
    found: list[dict] = []
    source = "NSDL / SEBI / NSE, compiled by FII Markets (fii.markets)"
    for url in (FII_DII_URL, FII_LATEST_URL):
        try:
            response = requests.get(url, headers=headers, timeout=20)
            response.raise_for_status()
            raw = response.json()
            found = normalise_rows(_find_records(raw))
            if found:
                break
            errors.append(f"{url}: unrecognised response, {_describe(raw)}")
        except Exception as exc:
            errors.append(f"{url}: {exc}")
    if not found:
        try:
            found = _fetch_nse_latest()
            source = "NSE India (fiidiiTradeReact)"
            if not found:
                errors.append("NSE: unrecognised response")
        except Exception as exc:
            errors.append(f"NSE: {exc}")
    if found:
        merged = {r["date"]: r for r in old_rows}
        merged.update({r["date"]: r for r in found})
        rows = sorted(merged.values(), key=lambda r: r["date"])[-60:]
        last5 = rows[-5:]
        payload = {
            "schema": 1, "generated_at": _now_utc(), "available": True, "source": source,
            "source_url": "https://fii.markets/api", "unit": "₹ crore",
            "latest": rows[-1], "rows": rows,
            "fii_net_5d_cr": round(sum(r["fii_net_cr"] or 0 for r in last5), 2),
            "dii_net_5d_cr": round(sum(r["dii_net_cr"] or 0 for r in last5), 2),
            "note": "Daily cash-market flows. Figures may be provisional and can be revised.",
        }
        _write_json(existing, payload)
        print(f"[market-intel] FII/DII refreshed through {payload['latest']['date']} ({source})")
        return payload
    payload = {
        "schema": 1, "generated_at": _now_utc(), "available": False,
        "source": "FII Markets API (NSDL / SEBI / NSE compiled data)",
        "error": "; ".join(errors)[:1500],
        "note": "No new flow data was accepted. The dashboard will show unavailable rather than estimate institutional activity.",
    }
    if old_rows:
        return {"available": True, "rows": old_rows}  # keep the last verified snapshot untouched during an outage
    _write_json(existing, payload)
    print(f"[market-intel] FII/DII unavailable: {payload['error']}")
    return payload


DEAL_URLS = (("bulk", "https://nsearchives.nseindia.com/content/equities/bulk.csv"),
             ("block", "https://nsearchives.nseindia.com/content/equities/block.csv"))


def parse_deals(text: str, kind: str) -> list[dict]:
    """NSE bulk/block deal CSV -> rows. Column names are matched loosely because NSE changes spacing."""
    df = pd.read_csv(io.StringIO(text), skipinitialspace=True)
    cols = {_nk(c): c for c in df.columns}

    def pick(*names):
        for n in names:
            if _nk(n) in cols:
                return cols[_nk(n)]
        for k, c in cols.items():
            if any(_nk(n) in k for n in names):
                return c
        return None
    c_date, c_sym, c_cli, c_bs = pick("Date"), pick("Symbol"), pick("Client Name"), pick("Buy/Sell", "BuySell")
    c_qty, c_px = pick("Quantity Traded", "Quantity"), pick("Trade Price", "Wght. Avg. Price", "Price")
    if not (c_sym and c_qty and c_px):
        return []
    out = []
    for _, r in df.iterrows():
        qty, px = _to_float(r[c_qty]), _to_float(r[c_px])
        if qty is None or px is None:
            continue
        out.append({"kind": kind, "date": str(r[c_date]).strip() if c_date else "", "symbol": str(r[c_sym]).strip(),
                    "client": str(r[c_cli]).strip() if c_cli else "", "side": str(r[c_bs]).strip().upper()[:4] if c_bs else "",
                    "qty": int(qty), "price": round(px, 2), "value_cr": round(qty * px / 1e7, 2)})
    return out


def fetch_deals() -> dict[str, Any]:
    """Latest bulk and block deals from NSE's free archive. Fail-soft: keeps the previous file on failure."""
    headers = {"User-Agent": "Mozilla/5.0 (compatible; market-scanner)", "Accept": "text/csv,*/*"}
    rows, errors = [], []
    for kind, url in DEAL_URLS:
        try:
            r = requests.get(url, headers=headers, timeout=20)
            r.raise_for_status()
            rows += parse_deals(r.text, kind)
        except Exception as exc:
            errors.append(f"{kind}: {exc}")
    path = ROOT / "docs" / "deals.json"
    if rows:
        rows.sort(key=lambda x: -x["value_cr"])
        payload = {"schema": 1, "generated_at": _now_utc(), "available": True, "source": "NSE India (bulk.csv / block.csv)",
                   "rows": rows[:150], "note": "Disclosed after the close. A large deal is not a recommendation; sellers can be as informed as buyers."}
        _write_json(path, payload)
        print(f"[market-intel] deals refreshed: {len(rows)} rows")
        return payload
    print("[market-intel] deals unavailable: " + "; ".join(errors))
    if not path.exists():
        _write_json(path, {"schema": 1, "generated_at": _now_utc(), "available": False, "error": "; ".join(errors)[:600], "rows": []})
    return {"available": False}



def _write_json(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(payload, ensure_ascii=False, separators=(",", ":"), allow_nan=False), encoding="utf-8")
    tmp.replace(path)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("universe", "flows", "refresh", "financials"), nargs="?", default="refresh")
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
    if args.mode in ("financials", "universe", "refresh"):
        try:
            from . import financials
            financials.build(financials.tracked_symbols(ROOT / "docs" / "data.json"), ROOT / "data" / "financials_cache.json",
                             ROOT / "docs" / "financials.json")
        except Exception as exc:          # never let this stop the other refreshes
            print(f"[market-intel] financials skipped: {exc}")
    if args.mode == "flows" and _flows_current():
        print("[market-intel] flows already hold today's figures, nothing to do")
        return 1 if failed else 0
    if args.mode in ("flows", "refresh"):
        result = fetch_fii_dii()
        if not result.get("available"):
            print("[market-intel] FII/DII source has not returned a parseable update")
        try:
            fetch_deals()
        except Exception as exc:
            print(f"[market-intel] deals failed: {exc}")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
