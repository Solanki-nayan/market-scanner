import json
from datetime import date, datetime
from pathlib import Path
from scanner import data

ROOT = Path(__file__).resolve().parent.parent


def test_holiday_file_matches_site_json_and_are_weekdays():
    txt = data.load_holidays(ROOT / "data" / "holidays.txt")
    js = json.loads((ROOT / "docs" / "holidays.json").read_text())
    weekday = {date.fromisoformat(h["date"]) for h in js["holidays"] if not h["weekend"]}
    assert txt == weekday and len(txt) == 10
    assert all(d.weekday() < 5 for d in txt)
    assert all((date.fromisoformat(h["date"]).weekday() >= 5) == h["weekend"] for h in js["holidays"])


def test_expected_session_skips_a_listed_holiday():
    hol = data.load_holidays(ROOT / "data" / "holidays.txt")
    # Wed 27 Jan 2027 evening: Tue 26 Jan is a holiday, so Monday's 25 Jan session is expected for a Tue-evening run
    assert data.expected_session(datetime(2027, 1, 26, 18, 0), hol) == date(2027, 1, 25)
