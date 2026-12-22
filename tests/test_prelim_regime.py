import json
from pathlib import Path
from scanner import main


def test_prelim_regime_written_then_cleared(tmp_path, monkeypatch):
    (tmp_path / "data").mkdir(); (tmp_path / "docs").mkdir()
    monkeypatch.setattr(main, "DATA_DIR", tmp_path / "data")
    f = tmp_path / "docs" / "data.json"
    f.write_text(json.dumps({"data_date": "2026-12-18", "regime": {"state": "BULL"}}))
    main._publish_prelim_regime({"state": "NEUTRAL", "level": "NEUTRAL"}, "2026-12-21")
    d = json.loads(f.read_text())
    assert d["regime"]["state"] == "BULL" and d["regime_prelim"]["state"] == "NEUTRAL" and d["regime_prelim"]["as_of"] == "2026-12-21"
    main._publish_prelim_regime({"state": "NEUTRAL"}, "2026-12-18")   # a full scan has caught up
    assert "regime_prelim" not in json.loads(f.read_text())
