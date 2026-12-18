import pytest

from scanner import telegram


@pytest.fixture
def fake_telegram(monkeypatch):
    """Dummy credentials + a stand-in for the network call, so tests never message anyone. Returns the sent texts."""
    sent = []
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "test-token")
    monkeypatch.setenv("TELEGRAM_CHAT_ID", "1")
    monkeypatch.delenv("TELEGRAM_CHANNEL_ID", raising=False)
    for k in ("SCAN_FINAL", "SCAN_MANUAL"):
        monkeypatch.delenv(k, raising=False)

    def fake_post(cfg, text, parse_html=True, chat_id=None):
        sent.append(telegram.strip_html(text) if parse_html else text)

    monkeypatch.setattr(telegram, "_post", fake_post)
    monkeypatch.setattr(telegram.time, "sleep", lambda s: None)
    return sent


@pytest.fixture(autouse=True)
def isolate_project_files(tmp_path, monkeypatch):
    """No test may write into the real data/ or reports/ folders (they would be shipped or overwrite real files)."""
    from scanner import config, main

    monkeypatch.setattr(main, "DATA_DIR", tmp_path / "data")
    monkeypatch.setattr(main, "REPORTS_DIR", tmp_path / "reports")
    original = config.Config

    def make():
        c = original()
        c.fund_cache = tmp_path / "data" / "fundamentals_cache.json"
        c.state_file = tmp_path / "data" / "state.json"
        c.signals_log = tmp_path / "data" / "signals_log.csv"
        c.market_universe = tmp_path / "data" / "market-universe.csv"     # absent: tests use their own small universe
        c.segments_cache = tmp_path / "data" / "segments_cache.csv"
        return c

    monkeypatch.setattr(main, "Config", make)


@pytest.fixture(autouse=True)
def no_network_for_segments(monkeypatch):
    """The NSE index lists are never downloaded in tests (segments fall back to the liquidity-rank proxy)."""
    from scanner import segments

    def blocked(url):
        raise RuntimeError("network disabled in tests")

    monkeypatch.setattr(segments, "fetch_index_list", blocked)


@pytest.fixture(autouse=True)
def no_network_for_conviction(monkeypatch):
    """The high-conviction layer's fetchers (Yahoo financials, NSE, news sources, ASM/GSM lists) must never touch the network in
    tests: they fail soft, so the paths are still exercised, just without waiting on real hosts."""
    from scanner import financials, newsintel, surveillance

    def blocked(*a, **k):
        raise RuntimeError("network disabled in tests")

    monkeypatch.setattr(financials, "fetch_yahoo", blocked)
    monkeypatch.setattr(newsintel, "_http", blocked)
    monkeypatch.setattr(newsintel.NseClient, "_get", lambda self, url: blocked())
    monkeypatch.setattr(surveillance, "_default_getter", blocked)
    monkeypatch.setattr("requests.Session.get", blocked)       # financials.build's NSE cookie warm-up
