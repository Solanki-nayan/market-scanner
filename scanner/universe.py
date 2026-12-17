"""Stock universe: NSE Nifty 500 list (free CSV) with cache + built-in fallback + your own watchlist."""
from __future__ import annotations

import io
from pathlib import Path

import pandas as pd
import requests

from .config import Config

NSE_URL = "https://nsearchives.nseindia.com/content/indices/ind_nifty500list.csv"
HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0 Safari/537.36"
    ),
    "Accept": "text/csv,*/*",
}


def _parse_nse_csv(text: str) -> pd.DataFrame:
    df = pd.read_csv(io.StringIO(text))
    df.columns = [str(c).strip() for c in df.columns]
    if "Symbol" not in df.columns:
        raise ValueError("unexpected NSE csv format (no Symbol column)")
    name_col = "Company Name" if "Company Name" in df.columns else "Symbol"
    sector = df["Industry"].astype(str).str.strip() if "Industry" in df.columns else ""
    out = pd.DataFrame(
        {"symbol": df["Symbol"].astype(str).str.strip(), "name": df[name_col].astype(str).str.strip(),
         "sector": sector}
    )
    return out[out["symbol"] != ""].drop_duplicates("symbol").reset_index(drop=True)


def _read_watchlist(path: Path) -> pd.DataFrame:
    rows = []
    if path.exists():
        for line in path.read_text(encoding="utf-8").splitlines():
            sym = line.split("#", 1)[0].strip().upper()
            if sym.endswith(".NS"):
                sym = sym[:-3]
            if sym:
                rows.append({"symbol": sym, "name": sym})
    return pd.DataFrame(rows, columns=["symbol", "name"])


def load_universe(cfg: Config) -> tuple[pd.DataFrame, str]:
    """Returns (DataFrame[symbol, name, ticker], human-readable source description)."""
    uni, source = None, ""
    try:
        r = requests.get(NSE_URL, headers=HEADERS, timeout=20)
        r.raise_for_status()
        uni = _parse_nse_csv(r.text)
        if len(uni) < 300:
            raise ValueError(f"only {len(uni)} rows returned")
        cfg.universe_cache.parent.mkdir(parents=True, exist_ok=True)
        uni.to_csv(cfg.universe_cache, index=False)
        source = f"NSE Nifty 500 ({len(uni)} stocks)"
    except Exception as exc:  # network blocks, format changes, etc.
        print(f"[universe] NSE download failed: {exc}")
        uni = None

    if uni is None and cfg.universe_cache.exists():
        uni = pd.read_csv(cfg.universe_cache)
        if "sector" not in uni.columns:
            uni["sector"] = ""
        source = f"cached Nifty 500 list ({len(uni)} stocks; live download failed)"
    if uni is None:
        uni = pd.read_csv(cfg.universe_fallback)
        if "sector" not in uni.columns:
            uni["sector"] = ""
        source = f"built-in fallback list ({len(uni)} large caps; Nifty 500 download failed)"

    watch = _read_watchlist(cfg.watchlist)
    if not watch.empty:
        uni = pd.concat([uni[["symbol", "name", "sector"]], watch.assign(sector="")], ignore_index=True)
        source += f" + {len(watch)} from watchlist"

    # Extra index lists: drop any NSE constituents CSV (with a "Symbol" column) into data/ named extra_*.csv
    before = len(uni[["symbol"]].drop_duplicates())
    frames = [uni[["symbol", "name", "sector"]]]
    for path in sorted(cfg.universe_cache.parent.glob("extra_*.csv")):
        try:
            frames.append(_parse_nse_csv(path.read_text(encoding="utf-8-sig")))
        except Exception as exc:
            print(f"[universe] ignoring {path.name}: {exc}")
    if len(frames) > 1:
        uni = pd.concat(frames, ignore_index=True)
        added = len(uni.drop_duplicates("symbol")) - before
        source += f" + {added} from extra_*.csv"

    uni = uni[["symbol", "name", "sector"]].drop_duplicates("symbol").reset_index(drop=True)
    uni["sector"] = uni["sector"].fillna("").astype(str).replace("nan", "")
    uni["ticker"] = uni["symbol"] + ".NS"
    return uni, source


def load_scan_universe(cfg: Config, base_loader=None) -> tuple[pd.DataFrame, str]:
    """Universe for the daily scan.

    Wide mode (default): the liquidity-ranked NSE universe from data/market-universe.csv (up to cfg.scan_universe_size
    stocks, rebuilt every morning by the market-intelligence workflow) PLUS the Nifty 500 and the watchlist, so the
    strategy universe is never smaller than before. Sectors come from the Nifty 500 industry list where it has them;
    the rest are left blank (blank sector = no sector filter, as before).
    Falls back to the plain Nifty 500 loader if the file is missing or too small. Returns the same shape as load_universe.
    """
    base_loader = base_loader or load_universe
    base, base_source = base_loader(cfg)
    if not getattr(cfg, "wide_universe", True):
        return base, base_source
    try:
        path = Path(cfg.market_universe)
        wide = pd.read_csv(path)
        if "symbol" not in wide.columns:
            raise ValueError("no symbol column")
        if "liquidity_rank" in wide.columns:
            wide = wide.sort_values("liquidity_rank")
        wide = wide.head(int(cfg.scan_universe_size)).copy()
        if len(wide) < 600:
            raise ValueError(f"only {len(wide)} rows")
    except Exception as exc:
        print(f"[universe] wide universe unavailable ({exc}); scanning {len(base)} stocks")
        return base, base_source + " (wide universe unavailable)"

    wide["symbol"] = wide["symbol"].astype(str).str.strip().str.upper()
    if "name" not in wide.columns:
        wide["name"] = wide["symbol"]
    sec_base = dict(zip(base["symbol"], base["sector"])) if "sector" in base.columns else {}
    wide_sec = wide["sector"].fillna("").astype(str).replace({"nan": "", "Unclassified": ""}) if "sector" in wide.columns \
        else pd.Series("", index=wide.index)
    wide["sector"] = [sec_base.get(s) or w for s, w in zip(wide["symbol"], wide_sec)]
    keep = [c for c in ("symbol", "name", "sector", "avg_turnover_cr", "liquidity_rank") if c in wide.columns]
    n_wide = len(wide)
    extra_cols = [c for c in keep if c not in ("symbol", "name", "sector")]
    merged = pd.concat([wide[keep], base[["symbol", "name", "sector"]]], ignore_index=True).drop_duplicates("symbol")
    for c in extra_cols:
        if c not in merged:
            merged[c] = pd.NA
    merged["sector"] = merged["sector"].fillna("").astype(str).replace("nan", "")
    merged["ticker"] = merged["symbol"] + ".NS"
    merged = merged.reset_index(drop=True)
    added = len(merged) - n_wide
    source = (f"liquidity-ranked NSE universe ({n_wide} stocks)" + (f" + {added} more from Nifty 500 / watchlist" if added > 0 else ""))
    return merged, source
