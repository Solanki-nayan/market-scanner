"""High-conviction layer: pillars, vetoes, evidence object, selection (max 3, zero allowed), fail-soft inputs, logging."""
import json
from datetime import date

import pandas as pd
import pytest

from scanner import conviction as cv
from scanner import demo, export, financials, surveillance
from scanner import indicators as ind
from scanner.config import Config
from scanner.strategies import Signal
from scanner.tracker import Tracker

ASOF = "2026-12-18"
GOOD_FIN = {"q_revenue_yoy": 24.0, "q_profit_yoy": 31.0, "profitMargins": 0.14, "returnOnEquity": 0.18, "debtToEquity": 30.0,
            "pledge_pct": 0.0, "promoter_pct": 52.0, "next_results": "2027-02-05", "sector": "Industrials"}
BULL = {"state": "BULL", "level": "STRONG_BULL", "breadth": {"pct50": 62.0}}
BUY_DEAL = [{"kind": "bulk", "date": "17-DEC-2026", "symbol": "AAA", "client": "XYZ MUTUAL FUND", "side": "BUY", "qty": 10, "price": 5.0, "value_cr": 40.0}]


@pytest.fixture(scope="module")
def frame():
    return ind.add_indicators(demo.breakout_series(1))


@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    """financials.build tries NSE for promoter data: tests must never touch the network."""
    def blocked(*a, **k):
        raise RuntimeError("network disabled in tests")
    monkeypatch.setattr("requests.Session.get", blocked)
    monkeypatch.setattr("requests.get", blocked)


@pytest.fixture(autouse=True)
def open_sky(monkeypatch):
    """No overhead swing high unless a test says otherwise (the demo frame has one 0.5R away)."""
    monkeypatch.setattr(cv.ind, "nearest_resistance", lambda d, p, *a, **k: None)


def make_sig(d, symbol="AAA", style="SWING", score=82.0, rs=90.0, vol=2.0, rr=2.0, sector="Industrials", **feat):
    entry = round(float(d["Close"].iloc[-1]), 2)
    atr = float(d["atr"].iloc[-1])
    stop = round(entry - 1.5 * atr, 2)
    target = round(entry + 1.5 * atr * rr, 2)
    s = Signal(symbol=symbol, name=symbol, style=style, setup="20-day breakout", issue_date=ASOF, entry=entry, stop=stop,
               target=target, chase_limit=round(entry + 0.5 * atr, 2), max_hold=15, score=score, sector=sector)
    s.feat = {"rs_rank": rs, "vol_ratio": vol, "adx": 28.0, "sector_rank": 75.0, "beats_sector": 1.0, **feat}
    return s


def good_inputs(symbol="AAA", **over):
    kw = dict(asof=ASOF, regime=BULL, fin={symbol: dict(GOOD_FIN)}, deals=[dict(r, symbol=symbol) for r in BUY_DEAL],
              delivery={symbol: 61.0}, surveillance={"ASM": set(), "GSM": set(), "all": set()}, news={})
    kw.update(over)
    return cv.Inputs(**kw)


# ------------------------------------------------------------------ generic pillar rule
def mk(*verdicts):
    return [cv.chk(f"c{i}", "x", v) for i, v in enumerate(verdicts)]


def test_pillar_status_rules():
    S, A, N, U = cv.SUPPORT, cv.AGAINST, cv.NEUTRAL, cv.UNKNOWN
    assert cv.pillar(mk(S, S, S, S, S, S), 4)["status"] == cv.GREEN
    assert cv.pillar(mk(S, S, S, S, N, N), 4)["status"] == cv.GREEN          # 4 supports (60%+ of 6 known), nothing against
    assert cv.pillar(mk(S, S, S, N, N, N), 4)["status"] == cv.AMBER          # only 3 supports: mixed
    assert cv.pillar(mk(S, S, S, S, A, N), 4)["status"] == cv.AMBER          # one against: never green
    assert cv.pillar(mk(S, A, A, N, N, N), 4)["status"] == cv.RED            # two against
    assert cv.pillar(mk(U, U, U, S, S, S), 4)["status"] == cv.GREY           # too little data: unknown is not support
    assert cv.pillar(mk(U, U, U, U, U, U), 4)["supports"] == 0


def test_unknown_never_counts_as_support():
    p = cv.fundamentals_pillar(None, Config())
    assert p["status"] == cv.GREY and p["supports"] == 0
    p = cv.fundamentals_pillar({"sector": "Industrials"}, Config())
    assert p["status"] == cv.GREY and p["known"] == 0


# ------------------------------------------------------------------- fundamentals
def test_fundamentals_green_red_and_units():
    cfg = Config()
    g = cv.fundamentals_pillar(GOOD_FIN, cfg)
    assert g["status"] == cv.GREEN and g["supports"] == 6
    byid = {c["id"]: c for c in g["checks"]}
    assert byid["debt"]["value"] == 0.3                       # Yahoo reports 30.0 (percent); shown as 0.30x
    bad = dict(GOOD_FIN, q_revenue_yoy=-8.0, q_profit_yoy=-20.0, profitMargins=-0.02, returnOnEquity=0.01, debtToEquity=350.0)
    assert cv.fundamentals_pillar(bad, cfg)["status"] == cv.RED
    assert cv.fundamentals_pillar(dict(GOOD_FIN, pledge_pct=35.0), cfg)["status"] != cv.GREEN   # heavy pledge blocks green


def test_fundamentals_lender_skips_debt_and_falls_back_to_yahoo_growth():
    fin = {"sector": "Financial Services", "debtToEquity": 900.0, "revenueGrowth": 0.2, "earningsGrowth": 0.3,
           "profitMargins": 0.2, "returnOnEquity": 0.15, "pledge_pct": 0.0}
    p = cv.fundamentals_pillar(fin, Config())
    ids = {c["id"]: c for c in p["checks"]}
    assert ids["debt"]["verdict"] == cv.UNKNOWN
    assert ids["q_revenue"]["value"] == 20.0 and p["status"] == cv.GREEN


# --------------------------------------------------------------------- money flow
def test_deals_summary_dedupes_block_rows_and_flags_institutions():
    rows = [
        {"kind": "bulk", "date": "17-DEC-2026", "symbol": "AAA", "client": "ABC MUTUAL FUND", "side": "BUY", "qty": 5, "price": 10, "value_cr": 30.0},
        {"kind": "block", "date": "17-DEC-2026", "symbol": "AAA", "client": "ABC MUTUAL FUND", "side": "BUY", "qty": 5, "price": 10, "value_cr": 30.0},
        {"kind": "bulk", "date": "17-DEC-2026", "symbol": "AAA", "client": "SOME TRADER LLP", "side": "SELL", "qty": 2, "price": 10, "value_cr": 5.0},
        {"kind": "bulk", "date": "01-NOV-2026", "symbol": "AAA", "client": "OLD", "side": "SELL", "qty": 2, "price": 10, "value_cr": 999.0},
        {"kind": "bulk", "date": "17-DEC-2026", "symbol": "ZZZ", "client": "OTHER", "side": "SELL", "qty": 2, "price": 10, "value_cr": 50.0},
    ]
    s = cv.deals_summary(rows, "AAA", date(2026, 12, 18))
    assert s == {"n": 2, "buy_cr": 30.0, "sell_cr": 5.0, "net_cr": 25.0, "inst_buy_cr": 30.0}
    assert cv.deals_summary(None, "AAA", date(2026, 12, 18)) is None
    assert cv.deals_summary(rows, "NONE", date(2026, 12, 18))["n"] == 0


def test_money_flow_needs_a_stock_specific_supporter(frame):
    cfg = Config()
    d = frame.copy()
    d.loc[d.index[-5:], "Volume"] = float(d["vol_avg20"].iloc[-1])            # 5-day volume == 20-day average: neutral
    sig = make_sig(d)
    weak = cv.money_flow_pillar(sig, d, None, None, BULL, cfg)                # deals + delivery unavailable
    assert {c["id"]: c for c in weak["checks"]}["volume_trend"]["verdict"] == cv.NEUTRAL
    assert weak["status"] == cv.AMBER                                         # sector + market alone never make it green
    strong = cv.money_flow_pillar(sig, d, {"n": 1, "buy_cr": 40, "sell_cr": 0, "net_cr": 40, "inst_buy_cr": 40}, {"AAA": 62.0}, BULL, cfg)
    assert strong["status"] == cv.GREEN
    sell = cv.money_flow_pillar(sig, d, {"n": 2, "buy_cr": 5, "sell_cr": 60, "net_cr": -55, "inst_buy_cr": 0}, {"AAA": 22.0}, BULL, cfg)
    assert sell["status"] == cv.RED
    unknown_all = cv.money_flow_pillar(make_sig(d, sector_rank=None), d, None, None, {"state": "UNKNOWN"}, cfg)
    assert unknown_all["status"] == cv.GREY                                   # nothing known: grey, never support


# ------------------------------------------------------------------------ vetoes
def veto_of(frame, vid, sig=None, fin=None, inputs=None, d=None):
    cfg = Config()
    sig = sig or make_sig(frame)
    out = cv.vetoes(sig, frame if d is None else d, GOOD_FIN if fin is None else fin, inputs or good_inputs(), cfg)
    return {v["id"]: v for v in out}[vid]


def test_veto_results_within_five_sessions(frame):
    assert veto_of(frame, "results", fin=dict(GOOD_FIN, next_results="2026-12-24"))["triggered"]       # 4 sessions
    assert not veto_of(frame, "results", fin=dict(GOOD_FIN, next_results="2027-01-22"))["triggered"]
    unknown = veto_of(frame, "results", fin={})
    assert not unknown["triggered"] and not unknown["checked"]                                          # honest: not checked
    assert not veto_of(frame, "results", fin=dict(GOOD_FIN, next_results="2026-11-01"))["checked"]      # stale date


def test_veto_pledge_news_surveillance(frame):
    assert veto_of(frame, "pledge", fin=dict(GOOD_FIN, pledge_pct=45.0))["triggered"]
    assert not veto_of(frame, "pledge", fin={})["checked"]
    bad = {"AAA": {"checked": True, "impact": "severe_negative", "flags": ["fraud"], "items": []}}
    assert veto_of(frame, "news", inputs=good_inputs(news=bad))["triggered"]
    flagged = make_sig(frame)
    flagged.news_flags = ["probe"]
    assert veto_of(frame, "news", sig=flagged)["triggered"]
    assert veto_of(frame, "surveillance", inputs=good_inputs(surveillance={"ASM": {"AAA"}, "GSM": set(), "all": {"AAA"}}))["triggered"]
    nolist = veto_of(frame, "surveillance", inputs=good_inputs(surveillance=None))
    assert not nolist["triggered"] and not nolist["checked"]


def test_veto_price_based_rules(frame):
    d = frame.copy()
    prev = float(d["Close"].iloc[-2])
    d.loc[d.index[-1], ["Open", "Close", "High", "Low"]] = [prev * 1.07, prev * 1.10, prev * 1.10, prev * 1.06]
    assert veto_of(frame, "gap", d=d)["triggered"]
    assert veto_of(frame, "circuit", d=d)["triggered"]                       # closed at the high after +10%
    assert not veto_of(frame, "gap")["triggered"] and not veto_of(frame, "circuit")["triggered"]
    thin = frame.copy()
    thin.loc[thin.index[-1], "turnover20"] = 5e7                             # Rs 5 crore
    assert veto_of(frame, "illiquid", d=thin)["triggered"]
    wide = make_sig(frame)
    wide.stop = round(wide.entry * 0.85, 2)
    assert veto_of(frame, "stop", sig=wide)["triggered"]
    assert not veto_of(frame, "stop")["triggered"]


# ---------------------------------------------------------------- evidence / select
def test_good_candidate_qualifies_with_full_evidence(frame):
    cfg, sig = Config(), make_sig(frame)
    ev = cv.evaluate(sig, frame, good_inputs(), cfg)
    assert ev["qualifies"], ev["blocked_by"]
    assert ev["pillars"]["technical"]["status"] == cv.GREEN and ev["pillars"]["fundamentals"]["status"] == cv.GREEN
    assert set(ev["pillars"]) == set(cv.PILLARS) and ev["pillars"]["news"]["status"] == cv.GREY   # news arrives in phase 2
    assert ev["veto_hit"] == [] and ev["agree"] >= 3 and ev["pillar_str"].startswith("T=g F=g")
    nar = ev["narrative"]
    assert nar["why_this"] and nar["why_now"] and nar["what_could_go_wrong"]
    assert any("not a prediction" in w for w in nar["what_could_go_wrong"])
    json.dumps(export._clean(ev), allow_nan=False)                             # JSON-safe


def test_each_requirement_blocks(frame):
    cfg = Config()
    cases = {
        "veto": good_inputs(fin={"AAA": dict(GOOD_FIN, pledge_pct=40.0)}),
        "fundamentals only": good_inputs(deals=[], delivery={}),     # money flow still has sector/market but no stock-specific support
    }
    sig = make_sig(frame)
    assert not cv.evaluate(sig, frame, cases["veto"], cfg)["qualifies"]
    ev = cv.evaluate(sig, frame, cases["fundamentals only"], cfg)
    assert ev["pillars"]["fundamentals"]["status"] == cv.GREEN
    weak_tech = make_sig(frame, vol=1.0)                                      # volume fails the technical pillar
    ev = cv.evaluate(weak_tech, frame, good_inputs(), cfg)
    assert not ev["qualifies"] and any("technical" in b for b in ev["blocked_by"])
    low_rr = make_sig(frame, rr=1.8)
    assert not cv.evaluate(low_rr, frame, good_inputs(), cfg)["qualifies"]
    no_data = cv.evaluate(sig, frame, cv.Inputs(asof=ASOF, regime=BULL), cfg)
    assert not no_data["qualifies"] and no_data["pillars"]["fundamentals"]["status"] == cv.GREY


def _ev(sym, agree, strength, score=80.0, sector="S", qualifies=True):
    sig = Signal(symbol=sym, name=sym, style="SWING", setup="t", issue_date=ASOF, entry=100.0, stop=95.0, target=110.0,
                 chase_limit=102.0, max_hold=15, score=score, sector=sector)
    ev = {"qualifies": qualifies, "agree": agree, "strength": strength, "blocked_by": [], "veto_hit": [], "pillar_str": "T=g F=g M=g N=-",
          "pillars": {"technical": {"status": cv.GREEN}}}
    return sig, ev


def test_select_caps_at_three_and_two_per_sector():
    import dataclasses
    cfg = dataclasses.replace(Config(), hc_max_per_day=3, hc_max_per_sector=2)          # the caps still work when set; the default is no cap
    ev = [_ev("A", 4, 3.0, sector="X"), _ev("B", 3, 2.5, sector="X"), _ev("C", 3, 2.0, sector="X"),
          _ev("D", 3, 1.5, sector="Y"), _ev("E", 3, 1.0, sector="Z")]
    ideas, blocked = cv.select(ev, cfg)
    assert [s.symbol for s in ideas] == ["A", "B", "D"]                        # C: sector cap; E: daily cap of 3
    assert {b["symbol"] for b in blocked} == {"C", "E"}
    assert any("sector cap" in r for b in blocked if b["symbol"] == "C" for r in b["reasons"])
    assert any("daily cap" in r for b in blocked if b["symbol"] == "E" for r in b["reasons"])


def test_select_allows_zero_and_ranks_by_agreement_then_strength():
    cfg = Config()
    ideas, blocked = cv.select([_ev("A", 3, 2.0, qualifies=False), _ev("B", 2, 1.0, qualifies=False)], cfg)
    assert ideas == [] and len(blocked) == 2
    ideas, _ = cv.select([_ev("A", 3, 2.0, sector="X"), _ev("B", 4, 1.0, sector="Y"), _ev("C", 3, 2.5, sector="Z")], cfg)
    assert [s.symbol for s in ideas] == ["B", "C", "A"]


def test_run_layer_zero_ideas_is_shown_honestly(frame):
    cfg = Config()
    sig = make_sig(frame)
    out = cv.run_layer(cfg, ASOF, [sig], {"AAA": demo.breakout_series(1)}, cv.Inputs(asof=ASOF, regime=BULL))
    assert out["headline"] == "No high-conviction idea today" and out["ideas"] == [] and out["selected"] == 0
    assert out["blocked"] and out["blocked"][0]["reasons"] and sig.hc_tag == "" and sig.evidence["tier"] == "STANDARD"
    assert out["data_used"]["financials"] == 0 and "prediction" in out["honesty"]
    json.dumps(export._clean(out), allow_nan=False)


def test_run_layer_tags_selected_idea(frame):
    cfg = Config()
    sig = make_sig(frame)
    out = cv.run_layer(cfg, ASOF, [sig], {"AAA": demo.breakout_series(1)}, good_inputs())
    assert out["ideas"] == ["AAA"] and sig.hc_tag == "HC" and sig.evidence["tier"] == "HC"
    assert out["headline"] == "1 high-conviction idea today"


def test_best_per_symbol_prefers_the_picked_signal(frame):
    a = make_sig(frame, symbol="AAA", style="SWING", score=70)
    b = make_sig(frame, symbol="AAA", style="SHORT", score=90)
    c = make_sig(frame, symbol="BBB", style="LONG", score=99)
    assert cv.best_per_symbol([a, b, c]) == [b]                                 # highest score, LONG excluded
    assert cv.best_per_symbol([a, b, c], preferred=[a]) == [a]


# -------------------------------------------------------- inputs fail soft
def test_load_deals_fail_soft(tmp_path):
    assert cv.load_deals(tmp_path / "missing.json") is None
    p = tmp_path / "deals.json"
    p.write_text(json.dumps({"rows": BUY_DEAL}), encoding="utf-8")
    assert len(cv.load_deals(p)) == 1


def test_fetch_inputs_demo_and_failures(tmp_path):
    cfg = Config()
    assert cv.fetch_inputs(cfg, ASOF, BULL, ["AAA"], tmp_path / "c.json", demo=True).fin == {}

    def boom(sym, today):
        raise RuntimeError("yahoo down")

    def nse_down():
        raise RuntimeError("nse blocked")

    inp = cv.fetch_inputs(cfg, ASOF, BULL, ["AAA"], tmp_path / "c.json", fin_fetch=boom, deals_path=tmp_path / "none.json",
                          surveillance_fetch=nse_down, delivery=None)
    assert inp.fin == {} and inp.deals is None and inp.surveillance is None and inp.delivery is None


def test_fetch_inputs_uses_financials_without_touching_the_dashboard_file(tmp_path, monkeypatch):
    monkeypatch.setattr(financials, "ROOT", tmp_path)
    seen = {}
    inp = cv.fetch_inputs(Config(), ASOF, BULL, ["AAA"], tmp_path / "cache.json", fin_fetch=lambda s, t: {"q_revenue_yoy": 12.0},
                          deals_path=tmp_path / "x.json", surveillance_fetch=lambda: {"ASM": set(), "GSM": set(), "all": set()})
    assert inp.fin["AAA"]["q_revenue_yoy"] == 12.0 and inp.surveillance["all"] == set()
    assert not list(tmp_path.glob("financials.json")) and (tmp_path / "cache.json").exists() and not seen


def test_financials_build_out_path_none_writes_no_output(tmp_path):
    pay = financials.build(["AAA"], tmp_path / "c.json", None, date(2026, 12, 18), fetch=lambda s, t: {"q_revenue_yoy": 1.0}, nse=False)
    assert pay["stocks"]["AAA"]["q_revenue_yoy"] == 1.0
    assert [p.name for p in tmp_path.iterdir()] == ["c.json"]


def test_surveillance_parsing_and_fail_soft():
    js = {"longterm": {"data": [{"symbol": "AAA", "asmStage": "I"}]}, "shortterm": {"data": [{"Symbol": "bbb"}]}}
    assert surveillance.symbols_in(js) == {"AAA", "BBB"}
    out = surveillance.fetch_lists(lambda url: js if "ASM" in url else {"data": [{"symbol": "CCC"}]})
    assert out["ASM"] == {"AAA", "BBB"} and out["GSM"] == {"CCC"} and out["all"] == {"AAA", "BBB", "CCC"} and out["partial"] is False
    one = surveillance.fetch_lists(lambda url: js if "ASM" in url else (_ for _ in ()).throw(RuntimeError("403")))
    assert one["all"] == {"AAA", "BBB"} and one["partial"] is True
    assert surveillance.fetch_lists(lambda url: (_ for _ in ()).throw(RuntimeError("403"))) is None
    assert surveillance.fetch_lists(lambda url: {"data": []}) is None


# -------------------------------------------------------------- logging / export
def test_tracker_logs_pillars_and_tag(tmp_path, frame):
    sig = make_sig(frame)
    cv.run_layer(Config(), ASOF, [sig], {"AAA": demo.breakout_series(1)}, good_inputs())
    other = make_sig(frame, symbol="BBB")
    t = Tracker(tmp_path / "log.csv")
    t.add([sig, other])
    t.save()
    df = pd.read_csv(tmp_path / "log.csv")
    row = df[df["symbol"] == "AAA"].iloc[0]
    assert row["hc_tag"] == "HC" and row["pillars"].startswith("T=g F=g") and row["hc_agree"] >= 3
    assert pd.isna(df[df["symbol"] == "BBB"].iloc[0]["hc_tag"])                 # not evaluated: blank, never a fake value
    assert len(Tracker(tmp_path / "log.csv").df) == 2


def test_old_log_without_new_columns_still_loads(tmp_path):
    (tmp_path / "old.csv").write_text("signal_id,issue_date,symbol,name,style,setup,status,entry,stop,target,chase_limit,max_hold,score\n"
                                      "2026-12-01-AAA-SWING,2026-12-01,AAA,AAA,SWING,x,PENDING,100,95,110,102,15,80\n", encoding="utf-8")
    t = Tracker(tmp_path / "old.csv")
    assert len(t.df) == 1 and "hc_tag" in t.df.columns


def test_export_signal_carries_evidence(frame):
    sig = make_sig(frame)
    cv.run_layer(Config(), ASOF, [sig], {"AAA": demo.breakout_series(1)}, good_inputs())
    out = export._signal(sig)
    assert out["hc_tag"] == "HC" and out["evidence"]["pillars"]["technical"]["status"] == cv.GREEN
    assert export._signal(make_sig(frame, symbol="ZZZ"))["evidence"] == {}


def test_scan_survives_a_broken_layer(tmp_path, monkeypatch, capsys):
    from scanner import main
    from scanner import telegram

    monkeypatch.setattr(telegram, "send_messages", lambda *a, **k: None)

    def boom(*a, **k):
        raise RuntimeError("layer exploded")

    monkeypatch.setattr(cv, "run_layer", boom)
    assert main.main(["scan", "--demo", "--dry-run", "--log", str(tmp_path / "log.csv")]) == 0
    assert "[hc] layer skipped" in capsys.readouterr().out


def test_no_cap_by_default_every_passing_idea_is_shown():
    cfg = Config()
    ev = [_ev("A", 4, 3.0, sector="X"), _ev("B", 3, 2.5, sector="X"), _ev("C", 3, 2.0, sector="X"),
          _ev("D", 3, 1.5, sector="Y"), _ev("E", 3, 1.0, sector="Z")]
    ideas, blocked = cv.select(ev, cfg)
    assert [s.symbol for s in ideas] == ["A", "B", "C", "D", "E"] and not blocked


def test_mid_and_long_are_paused_by_default():
    assert Config().enabled_styles == ("SWING", "SHORT")
