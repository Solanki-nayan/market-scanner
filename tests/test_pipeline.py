import pandas as pd

from scanner import data, main, news, report, telegram
from scanner.config import Config


def _fake_telegram(monkeypatch):
    """Dummy credentials + a stand-in for the network call, so tests never message anyone."""
    sent = []
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "test-token")
    monkeypatch.setenv("TELEGRAM_CHAT_ID", "1")

    def fake_post(cfg, text, parse_html=True, chat_id=None):
        sent.append(text)
        print(telegram.strip_html(text) if parse_html else text)

    monkeypatch.setattr(telegram, "_post", fake_post)
    monkeypatch.setattr(telegram.time, "sleep", lambda s: None)
    return sent


def test_missing_credentials_fail_loudly(tmp_path, monkeypatch, capsys):
    monkeypatch.delenv("TELEGRAM_BOT_TOKEN", raising=False)
    monkeypatch.delenv("TELEGRAM_CHAT_ID", raising=False)
    log = tmp_path / "log.csv"
    assert main.main(["scan", "--demo", "--log", str(log)]) == 1
    assert "not configured" in capsys.readouterr().out
    assert not log.exists()
    assert main.main(["scan", "--demo", "--dry-run", "--log", str(log)]) == 0  # dry-run still works


def test_resend_sends_saved_report(tmp_path, monkeypatch):
    sent = _fake_telegram(monkeypatch)
    monkeypatch.setattr(main, "REPORTS_DIR", tmp_path)
    assert main.main(["resend"]) == 1  # no saved report yet
    (tmp_path / "latest.md").write_text(("block one\n\n" + "x" * 3000 + "\n\n" + "y" * 3000 + "\n"), encoding="utf-8")
    assert main.main(["resend"]) == 0
    assert len(sent) == 2 and all(len(m) <= 3800 for m in sent)
    assert sum(m.count("x") for m in sent) == 3000 and sum(m.count("y") for m in sent) == 3000  # nothing lost


def test_demo_scan_end_to_end(tmp_path, capsys, monkeypatch):
    _fake_telegram(monkeypatch)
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
    assert "already issued" in capsys.readouterr().out  # scheduled retries stay quiet in Telegram...
    monkeypatch.setenv("SCAN_MANUAL", "1")             # ...but a manual run is told why nothing new arrived
    assert main.main(["scan", "--demo", "--log", str(log)]) == 0
    assert "already sent" in capsys.readouterr().out
    monkeypatch.delenv("SCAN_MANUAL")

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


def test_channel_gets_same_message_and_one_failure_does_not_block(monkeypatch):
    import pytest

    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "t")
    monkeypatch.setenv("TELEGRAM_CHAT_ID", "111")
    monkeypatch.setenv("TELEGRAM_CHANNEL_ID", "-100222")
    monkeypatch.setattr(telegram.time, "sleep", lambda s: None)
    cfg = Config()
    assert cfg.telegram_targets == ["111", "-100222"]

    got = []
    monkeypatch.setattr(telegram, "_post", lambda c, text, parse_html=True, chat_id=None: got.append((chat_id, text)))
    telegram.send_messages(["<b>hi</b>"], cfg)
    assert got == [("111", "<b>hi</b>"), ("-100222", "<b>hi</b>")]

    got.clear()

    def flaky(c, text, parse_html=True, chat_id=None):
        if chat_id == "111":
            raise RuntimeError("boom")
        got.append(chat_id)

    monkeypatch.setattr(telegram, "_post", flaky)
    with pytest.raises(RuntimeError, match="111"):
        telegram.send_messages(["x"], cfg)
    assert got == ["-100222"]  # channel still received it

    monkeypatch.setenv("TELEGRAM_CHANNEL_ID", "111")  # same id twice is only used once
    assert Config().telegram_targets == ["111"]
    monkeypatch.delenv("TELEGRAM_CHAT_ID")
    monkeypatch.setenv("TELEGRAM_CHANNEL_ID", "@mychannel")  # channel only, public @username form
    assert Config().telegram_targets == ["@mychannel"] and telegram.is_configured(Config())


def test_extra_index_csv_is_added_to_universe(tmp_path, monkeypatch):
    from scanner import universe

    def no_network(*a, **k):
        raise RuntimeError("offline")

    monkeypatch.setattr(universe.requests, "get", no_network)
    (tmp_path / "fb.csv").write_text("symbol,name\nAAA,Alpha\nBBB,Beta\n", encoding="utf-8")
    (tmp_path / "extra_microcap.csv").write_text(
        "Company Name,Industry,Symbol,Series,ISIN Code\nBeta Ltd,X,BBB,EQ,1\nGamma Ltd,Y,GGG,EQ,2\nDelta Ltd,Z,DDD,EQ,3\n",
        encoding="utf-8-sig")
    (tmp_path / "extra_broken.csv").write_text("nothing,useful\n1,2\n", encoding="utf-8")
    cfg = Config()
    cfg.universe_cache = tmp_path / "cache.csv"
    cfg.universe_fallback = tmp_path / "fb.csv"
    cfg.watchlist = tmp_path / "none.txt"
    uni, source = universe.load_universe(cfg)
    assert sorted(uni["symbol"]) == ["AAA", "BBB", "DDD", "GGG"]  # BBB not duplicated, broken file ignored
    assert "2 from extra_*.csv" in source
    assert uni.loc[uni.symbol == "GGG", "ticker"].iloc[0] == "GGG.NS"
