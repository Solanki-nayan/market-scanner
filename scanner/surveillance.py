"""NSE surveillance lists (ASM = Additional Surveillance Measure, GSM = Graded Surveillance Measure).

A stock on either list has extra margin / trading restrictions and a history of sharp, operator-style moves, so the
high-conviction layer vetoes it. Free source: NSE's own report endpoints. NSE often blocks cloud IPs or needs a
cookie, so everything is FAIL-SOFT: on any problem the answer is None ("could not check") and the evidence card says
"not checked" instead of pretending the stock is clean. The scan never depends on this.
"""
from __future__ import annotations

from typing import Callable, Optional

HEADERS = {
    "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/124.0 Safari/537.36",
    "Accept": "application/json, text/plain, */*",
    "Accept-Language": "en-US,en;q=0.9",
    "Referer": "https://www.nseindia.com/reports/asm",
}
URLS = {"ASM": "https://www.nseindia.com/api/reportASM", "GSM": "https://www.nseindia.com/api/reportGSM"}


def symbols_in(obj) -> set:
    """Every value stored under a 'symbol' key anywhere in a JSON structure (the report layout differs per list/stage)."""
    out: set = set()
    if isinstance(obj, dict):
        for k, v in obj.items():
            if str(k).lower() in ("symbol", "securitysymbol", "scripcode") and isinstance(v, str) and v.strip():
                out.add(v.strip().upper())
            else:
                out |= symbols_in(v)
    elif isinstance(obj, list):
        for v in obj:
            out |= symbols_in(v)
    return out


def _default_getter() -> Callable[[str], object]:
    import requests

    sess = requests.Session()
    sess.headers.update(HEADERS)
    sess.get("https://www.nseindia.com/", timeout=15)          # cookie warm-up

    def get(url: str):
        r = sess.get(url, timeout=20)
        r.raise_for_status()
        return r.json()

    return get


def fetch_lists(getter: Optional[Callable[[str], object]] = None) -> Optional[dict]:
    """{'ASM': set, 'GSM': set, 'all': set} or None when neither list could be read."""
    out, errors = {}, []
    try:
        get = getter or _default_getter()
    except Exception as exc:
        print(f"[surveillance] ASM/GSM lists unavailable: {exc}")
        return None
    for name, url in URLS.items():
        try:
            syms = symbols_in(get(url))
            if syms:
                out[name] = syms
            else:
                errors.append(f"{name}: empty answer")
        except Exception as exc:
            errors.append(f"{name}: {exc}")
    if not out:
        print("[surveillance] ASM/GSM lists unavailable: " + "; ".join(errors))
        return None
    if errors:
        print("[surveillance] partial: " + "; ".join(errors))
    out["all"] = set().union(*out.values())
    out["partial"] = len(out) - 1 < len(URLS)      # one of the two lists is missing
    return out
