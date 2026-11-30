import pandas as pd

from scanner import data, main, news, report, telegram
from scanner.config import Config


def test_demo_scan_end_to_end(tmp_path, capsys, monkeypatch):
    monkeypatch.delenv("TELEGRAM_BOT_TOKEN", raising=False)  # never send real messages from tests
    monkeypatch.delenv("TELEGRAM_CHAT_ID", raising=False)
    log = tmp_path / "log.csv"
    assert main.main(["scan", "--demo", "--log", str(log)]) == 0
    out = capsys.readouterr().out
    assert "Evening scan" in out and "Track record" in out and "Entry ≈" in out
    assert "<b>" not in out  # HTML tags stripped when printing
    logged = pd.read_csv(log)
    assert len(logged) > 0 and set(logged["status"]) == {"PENDING"}

    # second run on the same candle: already issued, nothing new gets logged
    assert main.main(["scan", "--demo", "--log", str(log)]) == 0
    assert len(pd.read_csv(log)) == len(logged)
    capsys.readouterr()

    assert main.main(["morning", "--demo", "--log", str(log)]) == 0
    assert "Morning brief" in capsys.readouterr().out
    assert main.main(["stats", "--log", str(log)]) == 0


def test_dry_run_writes_nothing(tmp_path):
    log = tmp_path / "log.csv"
    assert main.main(["scan", "--demo", "--dry-run", "--log", str(log)]) == 0
    assert not log.exists()


def test_messages_fit_telegram_limit():
    cfg = Config()
    from scanner import demo, strategies

    uni = demo.universe()
    prices, bench = demo.load_market(uni)
    regime = strategies.market_regime(bench)
    sigs, _, _, n = strategies.scan_universe(prices, dict(zip(uni.symbol, uni.name)), bench, regime, cfg)
    from scanner.tracker import Tracker
    run = report.ScanRun("2026-01-02", regime, strategies.pick_top(sigs, cfg), 0,
                         Tracker("/nonexistent/x.csv").stats(), "test", n, len(uni))
    msgs = report.build_scan_messages(run, cfg)
    assert msgs and all(len(m) <= 4096 for m in msgs)


def test_news_scoring_and_flags():
    score, flags = news.score_titles([
        "Stock surges after company bags order worth Rs 500 crore",
        "Brokerage upgrades the stock, raises target",
        "SEBI probe into promoter entity weighs on shares",
    ])
    assert score >= 2 and flags == ["sebi probe"]
    assert news.tone(score) == "positive"
    assert news.tone(-3) == "negative" and news.tone(0) == "neutral"
    assert news.clean_name("Infosys Limited") == "Infosys"


def test_news_rss_parsing():
    xml = b"""<rss><channel>
      <item><title>Nifty ends higher - Example Times</title><source>Example Times</source><link>http://x/1</link></item>
      <item><title>Banks drag Sensex - Other News</title><link>http://x/2</link></item>
    </channel></rss>"""
    items = news._parse_items(xml, 5)
    assert items[0]["title"] == "Nifty ends higher" and items[0]["source"] == "Example Times"
    assert items[1]["title"] == "Banks drag Sensex" and items[1]["source"] == "Other News"


def test_yfinance_frame_normalization():
    idx = pd.bdate_range("2026-01-01", periods=5, tz="Asia/Kolkata")
    cols = pd.MultiIndex.from_product([["AAA.NS", "BBB.NS"], ["Open", "High", "Low", "Close", "Volume"]])
    raw = pd.DataFrame(1.0, index=idx, columns=cols)
    raw[("BBB.NS", "Close")] = float("nan")  # one ticker with no data
    raw.loc[:, ("BBB.NS", "Open")] = float("nan")
    out = data._normalize(raw, ["AAA.NS", "BBB.NS"])
    assert list(out) == ["AAA.NS"] and out["AAA.NS"].index.tz is None
    # other level ordering (Price, Ticker) also works
    swapped = raw.swaplevel(axis=1)
    assert list(data._normalize(swapped, ["AAA.NS", "BBB.NS"])) == ["AAA.NS"]


def test_partial_bar_dropped_before_close():
    from datetime import datetime
    df = pd.DataFrame({"Open": 1.0, "High": 1.0, "Low": 1.0, "Close": 1.0, "Volume": 1.0},
                      index=pd.to_datetime(["2026-01-01", "2026-01-02"]))
    during = datetime(2026, 1, 2, 12, 0, tzinfo=data.IST)
    after = datetime(2026, 1, 2, 16, 30, tzinfo=data.IST)
    assert len(data.drop_partial_bar(df, during)) == 1
    assert len(data.drop_partial_bar(df, after)) == 2


def test_telegram_prints_when_unconfigured(capsys, monkeypatch):
    monkeypatch.delenv("TELEGRAM_BOT_TOKEN", raising=False)
    monkeypatch.delenv("TELEGRAM_CHAT_ID", raising=False)
    telegram.send_messages(["<b>hello</b> &amp; bye"], Config())
    out = capsys.readouterr().out
    assert "hello & bye" in out and "not set" in out
