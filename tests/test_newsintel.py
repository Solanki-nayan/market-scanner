"""News intelligence: keyword classification, parsing, roll-up, cache, fail-soft fetching, and the news pillar / veto."""
import json
from datetime import date, datetime, timezone

import pytest

from scanner import conviction as cv
from scanner import demo
from scanner import indicators as ind
from scanner import newsintel as ni
from scanner.config import Config
from scanner.strategies import Signal

_REAL_NSE_GET = ni.NseClient._get        # conftest blocks the real network method; one test needs the real one with a fake session
NOW = datetime(2026, 12, 18, 14, 0, tzinfo=timezone.utc)
NOW_TS = NOW.timestamp()
CFG = Config()


@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    def blocked(*a, **k):
        raise RuntimeError("network disabled in tests")
    monkeypatch.setattr("requests.Session.get", blocked)
    monkeypatch.setattr("requests.get", blocked)
    ni._ET_CACHE.clear()


def raw(title, hours_ago=5.0, source="Economic Times", via="google", text=""):
    return {"title": title, "source": source, "link": "http://x/1", "t": NOW_TS - hours_ago * 3600, "via": via, "text": text}


# ---------------------------------------------------------------- classification
@pytest.mark.parametrize("title,mcap,expected", [
    ("Acme bags Rs 1,200 crore order from NHAI", 5000, "strong_positive"),      # 24% of market cap
    ("Acme bags Rs 100 crore order", 20000, "mild_positive"),                    # 0.5% of market cap: small
    ("Acme bags Rs 1,200 crore order from NHAI", None, "mild_positive"),         # size vs market cap unknown: only a mild clue
    ("Acme shares jump after profit jumps 58% in Q3", None, "strong_positive"),
    ("Acme Q3 profit rises 8%", None, "mild_positive"),
    ("Acme gets USFDA approval for generic drug", None, "strong_positive"),
    ("Acme board approves buyback at a premium", None, "strong_positive"),
    ("Brokerage raises target price on Acme", None, "mild_positive"),
    ("Acme to acquire rival in EPS accretive deal", None, "strong_positive"),
    ("Acme Q3 profit falls 12%, misses estimates", None, "negative"),
    ("Acme CFO resigns", None, "negative"),
    ("SEBI probe into Acme promoter entity", None, "severe_negative"),
    ("ED raids Acme offices", None, "severe_negative"),
    ("Acme promoter sells 4% stake via block deal", None, "severe_negative"),
    ("CRISIL downgrades Acme to BBB", None, "severe_negative"),
    ("Acme auditor resigns citing lack of information", None, "severe_negative"),
    ("Acme defaults on loan repayment", None, "severe_negative"),
    ("Acme surges despite SEBI probe", None, "severe_negative"),                  # red flags win over positive words
    ("Notice of Annual General Meeting", None, "neutral"),                       # routine filings are not red flags
    ("Receipt of GST demand order of Rs 2 lakh", None, "neutral"),
    ("Market ends flat; Nifty at 24,000", None, "neutral"),
])
def test_classify(title, mcap, expected):
    assert ni.classify(title, "", mcap_cr=mcap)["impact"] == expected


def test_order_size_against_market_cap_is_reported():
    c = ni.classify("Acme wins Rs 1,200 crore order", "", mcap_cr=5000)
    assert c["order_cr"] == 1200 and c["order_pct_mcap"] == 24.0 and "order worth 24% of market cap" in c["labels"]


def test_amount_parsing_units():
    assert ni.amount_cr("order worth Rs 1,200 crore") == 1200
    assert ni.amount_cr("Rs 2 lakh crore project") == 200000
    assert ni.amount_cr("INR 500 million contract") == 50
    assert ni.amount_cr("contract of $100 million") == 850
    assert ni.amount_cr("Rs 500 order") is None                                  # no unit, no size


def test_filing_text_is_used_for_classification():
    c = ni.classify("Bagging/Receiving of orders/contracts", "The Company has received an order worth Rs. 900 crore", mcap_cr=3000)
    assert c["impact"] == "strong_positive"


def test_credibility_and_specificity():
    assert ni.is_credible("The Economic Times") and ni.is_credible("Livemint") and ni.is_credible("NSE announcement")
    assert not ni.is_credible("Random Stock Blog") and not ni.is_credible("")
    assert ni.is_specific("Infosys bags big deal", "Infosys Limited", "INFY")
    assert ni.is_specific("Reliance Retail raises funds", "Reliance Industries Limited", "RELIANCE")     # distinctive first word
    assert not ni.is_specific("Tata group expands", "Tata Motors Limited", "TATAMOTORS")                 # generic first word, other company
    assert not ni.is_specific("Markets rally", "Infosys Limited", "INFY")


# ------------------------------------------------------------------- parsing
GOOGLE_XML = b"""<rss><channel>
<item><title>Acme bags big order - Economic Times</title><source url="x">Economic Times</source><link>http://g/1</link>
<pubDate>Fri, 18 Dec 2026 12:00:00 GMT</pubDate></item>
<item><title>No date here - Blog</title><source>Blog</source><link>http://g/2</link></item>
</channel></rss>"""
BING_XML = b"""<rss xmlns:News="https://www.bing.com/news/search"><channel>
<item><title>Acme shares jump</title><link>http://b/1</link><pubDate>Thu, 17 Dec 2026 10:00:00 GMT</pubDate><News:Source>Moneycontrol</News:Source></item>
</channel></rss>"""


def test_parse_rss_google_and_bing_namespace():
    g = ni.parse_rss(GOOGLE_XML, "google")
    assert g[0]["title"] == "Acme bags big order" and g[0]["source"] == "Economic Times" and g[0]["t"] == pytest.approx(
        datetime(2026, 12, 18, 12, tzinfo=timezone.utc).timestamp()) and g[1]["t"] is None
    b = ni.parse_rss(BING_XML, "bing")
    assert b[0]["source"] == "Moneycontrol" and b[0]["via"] == "bing" and b[0]["t"] is not None


def test_parse_yahoo_filters_unrelated_tickers():
    js = {"news": [
        {"title": "Acme Industries wins order", "publisher": "Reuters", "link": "u1", "providerPublishTime": 1766000000, "relatedTickers": ["ACME.NS"]},
        {"title": "Other company news", "publisher": "X", "link": "u2", "providerPublishTime": 1766000000, "relatedTickers": ["OTHER.NS"]},
        {"title": "No time", "publisher": "X", "link": "u3", "relatedTickers": []},
    ]}
    out = ni.parse_yahoo(js, "ACME", "Acme Industries Limited")
    assert [o["title"] for o in out] == ["Acme Industries wins order"] and out[0]["via"] == "yahoo_related"


def test_parse_nse_announcements_and_results_date():
    js = [{"symbol": "ACME", "desc": "Bagging/Receiving of orders/contracts", "attchmntText": "order worth Rs. 900 crore",
           "an_dt": "18-Dec-2026 18:30:00", "attchmntFile": "http://nse/f.pdf"}, {"desc": "", "an_dt": "x"}]
    out = ni.parse_nse_announcements(js, "ACME")
    assert len(out) == 1 and out[0]["via"] == "nse" and "900 crore" in out[0]["text"]
    assert out[0]["t"] == pytest.approx(datetime(2026, 12, 18, 13, 0, tzinfo=timezone.utc).timestamp())   # IST -> UTC
    cal = [{"symbol": "ACME", "purpose": "Financial Results", "date": "21-Jan-2027"},
           {"symbol": "ACME", "purpose": "Financial Results", "date": "02-Jan-2027"},
           {"symbol": "ACME", "purpose": "AGM", "date": "05-Jan-2027"}]
    assert ni.parse_nse_results_date(cal, date(2026, 12, 18)) == date(2027, 1, 2)
    assert ni.parse_nse_results_date([{"purpose": "Financial Results", "date": "01-Dec-2026"}], date(2026, 12, 18)) is None
    assert ni.parse_nse_results_date({"data": []}, date(2026, 12, 18)) is None


# -------------------------------------------------------------------- roll-up
def test_build_item_age_dedupe_and_undated():
    rows = [raw("Acme wins Rs 1,200 crore order", 5), raw("Acme wins Rs 1,200 crore order", 6, source="Mint"),          # duplicate
            raw("Acme old news about a probe", 24 * 5), {"title": "Undated", "t": None, "source": "x", "via": "google"}]
    it = ni.build_item(rows, "ACME", "Acme Limited", 5000, NOW_TS, 3.0)
    assert len(it["items"]) == 1 and it["undated"] == 1 and it["impact"] == "strong_positive" and it["items"][0]["age_days"] < 1


def test_unverifiable_big_claims_are_only_mild():
    blog = ni.build_item([raw("Acme wins Rs 1,200 crore order", source="Random Blog")], "ACME", "Acme Limited", 5000, NOW_TS)
    assert blog["impact"] == "mild_positive"                                                       # not credible
    other = ni.build_item([raw("Rival wins Rs 1,200 crore order")], "ACME", "Acme Limited", 5000, NOW_TS)
    assert other["impact"] == "neutral" and other["items"] == []                                   # not about this company: ignored


def test_severe_needs_to_be_about_the_company_but_negative_still_counts():
    unrelated = ni.build_item([raw("SEBI probe into Sector Peer Ltd")], "ACME", "Acme Limited", 5000, NOW_TS)
    assert unrelated["impact"] == "neutral" and unrelated["flags"] == [] and unrelated["items"] == []   # another company: ignored
    own = ni.build_item([raw("SEBI probe into Acme Limited promoters")], "ACME", "Acme Limited", 5000, NOW_TS)
    assert own["impact"] == "severe_negative" and "probe" in own["flags"]


def test_negative_beats_positive_in_the_rollup():
    it = ni.build_item([raw("Acme wins Rs 1,200 crore order"), raw("Acme Q3 profit falls 12%, misses estimates", 2)], "ACME", "Acme Limited", 5000, NOW_TS)
    assert it["impact"] == "negative" and it["items"][0]["impact"] == "negative"                  # worst first


# ------------------------------------------------------------------- collect
def entries(*syms):
    return [{"symbol": s, "name": f"{s.title()} Limited", "mcap_cr": 5000.0} for s in syms]


def good_fetcher(sym, name):
    return [raw(f"{name} wins Rs 1,200 crore order")]


def test_collect_fail_soft_per_source_and_cache(tmp_path):
    calls = []

    def ok(sym, name):
        calls.append(sym)
        return [raw(f"{name} wins Rs 1,200 crore order")]

    def down(sym, name):
        raise RuntimeError("503")

    cache = tmp_path / "news.json"
    out = ni.collect(entries("ACME"), CFG, cache, fetchers={"google": ok, "bing": down}, now=NOW, sleep=lambda s: None)
    r = out["ACME"]
    assert r["checked"] and r["impact"] == "strong_positive" and r["sources_ok"] == 1 and r["sources_total"] == 2
    assert r["sources"]["bing"].startswith("unavailable") and calls == ["ACME"]
    out2 = ni.collect(entries("ACME"), CFG, cache, fetchers={"google": ok, "bing": down}, now=NOW, sleep=lambda s: None)
    assert calls == ["ACME"] and out2["ACME"]["impact"] == "strong_positive"                     # served from the cache
    later = datetime(2026, 12, 19, 6, 0, tzinfo=timezone.utc)                                     # 16h later: cache expired, item aged
    ni.collect(entries("ACME"), CFG, cache, fetchers={"google": ok, "bing": down}, now=later, sleep=lambda s: None)
    assert calls == ["ACME", "ACME"]
    assert json.loads(cache.read_text())["ACME"]["raw"]


def test_all_sources_down_is_unchecked_not_quiet_news(tmp_path):
    def down(sym, name):
        raise RuntimeError("blocked")

    out = ni.collect(entries("ACME"), CFG, tmp_path / "c.json", fetchers={"google": down, "bing": down}, now=NOW, sleep=lambda s: None)
    assert out["ACME"]["checked"] is False and out["ACME"]["items"] == []
    assert not (tmp_path / "c.json").exists() or "ACME" not in json.loads((tmp_path / "c.json").read_text())   # failures are not cached
    assert cv.news_pillar(out["ACME"])["status"] == cv.GREY


def test_collect_limits_symbols_and_respects_budget(tmp_path):
    cfg = Config()
    cfg.hc_news_max_symbols = 2
    out = ni.collect(entries("A1", "B1", "C1"), cfg, None, fetchers={"google": good_fetcher}, now=NOW, sleep=lambda s: None)
    assert set(out) == {"A1", "B1"}
    out = ni.collect(entries("A1", "B1"), CFG, None, fetchers={"google": good_fetcher}, now=NOW, budget_s=-1, sleep=lambda s: None)
    assert out == {}                                                                              # budget gone: nothing fetched, nothing invented


def test_collect_uses_nse_announcements_and_survives_nse_failure():
    class FakeNse:
        ok = True

        def announcements(self, sym):
            return [{"title": "Bagging/Receiving of orders/contracts", "text": "order worth Rs. 900 crore", "source": "NSE announcement",
                     "link": "f", "t": NOW_TS - 3600, "via": "nse"}]

    out = ni.collect(entries("ACME"), CFG, None, nse=FakeNse(), fetchers={}, now=NOW, sleep=lambda s: None)
    assert out["ACME"]["impact"] == "strong_positive" and out["ACME"]["items"][0]["credible"] and out["ACME"]["sources"]["nse"] == 1

    class BrokenNse:
        ok = True

        def announcements(self, sym):
            raise RuntimeError("403")

    out = ni.collect(entries("ACME"), CFG, None, nse=BrokenNse(), fetchers={"google": good_fetcher}, now=NOW, sleep=lambda s: None)
    assert out["ACME"]["checked"] and out["ACME"]["sources"]["nse"].startswith("unavailable")


def test_nse_client_gives_up_after_repeated_failures(monkeypatch):
    monkeypatch.setattr(ni.NseClient, "_get", _REAL_NSE_GET)
    class Sess:
        n = 0
        headers = {}

        def get(self, url, **k):
            Sess.n += 1
            raise RuntimeError("403")

    c = ni.NseClient(session=Sess(), max_fail=3)
    for _ in range(6):
        assert c.announcements("ACME") is None
    assert Sess.n == 3 and not c.ok                                                               # stopped hammering NSE


def test_enrich_results_dates_takes_the_earliest():
    class Cal:
        ok = True

        def results_date(self, sym, today):
            return {"A": date(2026, 12, 24), "B": date(2027, 3, 1)}.get(sym)

    fin = {"A": {"next_results": "2027-02-05"}, "B": {"next_results": "2027-01-20"}, "C": {}}
    n = ni.enrich_results_dates(fin, ["A", "B", "C"], Cal(), date(2026, 12, 18))
    assert n == 2 and fin["A"]["next_results"] == "2026-12-24" and fin["B"]["next_results"] == "2027-01-20"
    assert ni.enrich_results_dates(fin, ["A"], None, date(2026, 12, 18)) == 0


def test_tag_from_intel_fills_legacy_fields_and_leaves_the_rest():
    a = Signal(symbol="ACME", name="Acme", style="SWING", setup="t", issue_date="2026-12-18", entry=100.0, stop=95.0, target=110.0,
               chase_limit=102.0, max_hold=15, score=80.0)
    b = Signal(symbol="OTHER", name="Other", style="SWING", setup="t", issue_date="2026-12-18", entry=100.0, stop=95.0, target=110.0,
               chase_limit=102.0, max_hold=15, score=80.0)
    n = {"ACME": ni.build_item([raw("Acme announces stock split; record date fixed"), raw("Acme wins Rs 1,200 crore order")],
                               "ACME", "Acme Limited", 5000, NOW_TS) | {"checked": True}}
    assert ni.tag_from_intel([a, b], n) == [a]
    assert a.news_tag == "positive" and a.headlines and "stock split" in a.news_events and a.score == 80.0   # score never changes
    assert b.news_tag == ""


# ------------------------------------------- the news pillar and veto in the layer
ASOF = "2026-12-18"
FIN = {"q_revenue_yoy": 24.0, "q_profit_yoy": 31.0, "profitMargins": 0.14, "returnOnEquity": 0.18, "debtToEquity": 30.0,
       "pledge_pct": 0.0, "promoter_pct": 52.0, "next_results": "2027-02-05", "sector": "Industrials"}
BULL = {"state": "BULL", "level": "STRONG_BULL", "breadth": {"pct50": 62.0}}


def _sig(d):
    entry = round(float(d["Close"].iloc[-1]), 2)
    atr = float(d["atr"].iloc[-1])
    s = Signal(symbol="ACME", name="Acme Limited", style="SWING", setup="20-day breakout", issue_date=ASOF, entry=entry,
               stop=round(entry - 1.5 * atr, 2), target=round(entry + 3 * atr, 2), chase_limit=entry + 0.5 * atr, max_hold=15,
               score=82.0, sector="Industrials")
    s.feat = {"rs_rank": 90.0, "vol_ratio": 2.0, "adx": 28.0, "sector_rank": 75.0, "beats_sector": 1.0}
    return s


def _news(impact_rows):
    return {"ACME": ni.build_item(impact_rows, "ACME", "Acme Limited", 5000, NOW_TS) | {"checked": True, "sources_ok": 3, "sources_total": 4}}


@pytest.fixture
def frame(monkeypatch):
    monkeypatch.setattr(cv.ind, "nearest_resistance", lambda d, p, *a, **k: None)
    return ind.add_indicators(demo.breakout_series(1))


def test_strong_credible_news_makes_the_news_pillar_green_and_can_qualify(frame):
    inp = cv.Inputs(asof=ASOF, regime=BULL, fin={"ACME": dict(FIN)}, deals=[], delivery={"ACME": 40.0},
                    surveillance={"ASM": set(), "GSM": set(), "all": set()}, news=_news([raw("Acme wins Rs 1,200 crore order from NHAI")]))
    sig = _sig(frame)
    ev = cv.evaluate(sig, frame, inp, CFG)
    p = ev["pillars"]["news"]
    assert p["status"] == cv.GREEN and p["headlines"][0]["age_days"] < 1 and "3 of 4" in p["note"]
    assert ev["qualifies"], ev["blocked_by"]
    assert any("News:" in w for w in [ev["narrative"]["why_this"]])


def test_severe_news_vetoes_even_a_perfect_candidate(frame):
    inp = cv.Inputs(asof=ASOF, regime=BULL, fin={"ACME": dict(FIN)}, deals=[], delivery={"ACME": 61.0},
                    surveillance={"ASM": set(), "GSM": set(), "all": set()},
                    news=_news([raw("SEBI probe into Acme Limited promoters", 3), raw("Acme wins Rs 1,200 crore order")]))
    ev = cv.evaluate(_sig(frame), frame, inp, CFG)
    assert "news" in ev["veto_hit"] and not ev["qualifies"] and ev["pillars"]["news"]["status"] == cv.RED
    assert any("severe negative news" in b for b in ev["blocked_by"])


def test_no_news_checked_stays_grey_and_flagged_unchecked(frame):
    inp = cv.Inputs(asof=ASOF, regime=BULL, fin={"ACME": dict(FIN)}, news={"ACME": {"checked": False, "items": [], "impact": "neutral"}})
    ev = cv.evaluate(_sig(frame), frame, inp, CFG)
    assert ev["pillars"]["news"]["status"] == cv.GREY and "news" in ev["unchecked"]


def test_fetch_inputs_collects_news_and_nse_results_date(tmp_path):
    class Nse:
        ok = True

        def results_date(self, sym, today):
            return date(2026, 12, 22)

    seen = {}

    def collect(entries, cfg, cache_path, nse=None):
        seen["entries"], seen["cache"] = entries, cache_path
        return {"ACME": {"checked": True, "impact": "neutral", "items": []}}

    inp = cv.fetch_inputs(CFG, ASOF, BULL, ["ACME"], tmp_path / "fin.json", fin_fetch=lambda s, t: {"marketCap": 5e10},
                          deals_path=tmp_path / "none.json", surveillance_fetch=lambda: None, names={"ACME": "Acme Limited"},
                          use_news=True, news_cache_path=tmp_path / "news.json", news_collect=collect, nse=Nse())
    assert seen["entries"] == [{"symbol": "ACME", "name": "Acme Limited", "mcap_cr": 5000.0}]
    assert inp.news["ACME"]["checked"] and inp.fin["ACME"]["next_results"] == "2026-12-22"      # NSE date used for the veto
    off = cv.fetch_inputs(CFG, ASOF, BULL, ["ACME"], tmp_path / "fin.json", fin_fetch=lambda s, t: {}, deals_path=tmp_path / "none.json",
                          surveillance_fetch=lambda: None, use_news=False, nse=Nse(), news_collect=collect)
    assert off.news == {}                                                                         # --no-news means no news fetch


def test_price_move_reports_and_market_wraps_are_ignored_but_real_events_stay():
    noise = ["Top gainers and losers: Acme Limited shares tumble 5%", "Nifty Bank plunges 1,000 points, Acme Limited among losers",
             "Acme Limited shares jump 6% in trade", "Acme Limited stock buzzing today", "Acme Limited hits 52-week low"]
    for t in noise:
        assert ni.build_item([raw(t)], "ACME", "Acme Limited", 5000, NOW_TS)["items"] == [], t
    ev = ni.build_item([raw("Acme Limited shares jump 8% after bagging Rs 1,200 crore order")], "ACME", "Acme Limited", 5000, NOW_TS)
    assert len(ev["items"]) == 1 and ev["impact"] == "strong_positive"
    res = ni.build_item([raw("Acme Limited Q3 profit rises 8%")], "ACME", "Acme Limited", 5000, NOW_TS)
    assert len(res["items"]) == 1
