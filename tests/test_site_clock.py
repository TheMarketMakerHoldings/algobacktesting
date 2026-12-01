"""The website's strategy builder must put a rule's times on the right clock.

A bar file in Chicago time has the US stock open at 8:30. When the file says its UTC offset, the
page (``docs/index.html``) converts every bar to New York time, so that "9:30" in a rule means the
open. This test runs the page's code in Node.js and checks it against:

1. the US daylight saving rules, worked out separately from a calendar, and Python's own time
   zone database where the machine has one;
2. the Python version of every rule in ``test_site_build.py``, trade by trade, on one market
   written as a Chicago file, as a UTC file and as a New York file;
3. made-up bars whose opening minute is known.

Skipped without Node.js.
"""

from __future__ import annotations

import calendar
import importlib.util
import json
import shutil
import subprocess
import tempfile
import zoneinfo
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from typing import Any

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
PAGE = ROOT / "docs" / "index.html"
HARNESS = ROOT / "tests" / "site_clock_harness.js"
NODE = shutil.which("node")
HOUR = 3_600_000
EPOCH = datetime(1970, 1, 1)

Bar = dict[str, float]


def _build_tests() -> Any:
    """The builder's own tests: their market, their rules and their Python version of each rule."""
    spec = importlib.util.spec_from_file_location(
        "site_build_tests", ROOT / "tests" / "test_site_build.py"
    )
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


_BUILD = _build_tests()
BARS: list[Bar] = _BUILD.BARS
RULES: list[dict[str, Any]] = _BUILD.RULES


def reference_trades(bars: list[Bar], rule: dict[str, Any]) -> list[tuple[Any, ...]]:
    trades: list[tuple[Any, ...]] = _BUILD.reference_trades(bars, rule)
    return trades


def _ms(t: datetime) -> int:
    return int((t - EPOCH) / timedelta(milliseconds=1))


def _sunday(year: int, month: int, which: int) -> date:
    """The n-th Sunday of a month (-1 for the last), read off the calendar."""
    days = [week[6] for week in calendar.monthcalendar(year, month) if week[6]]
    return date(year, month, days[which - 1 if which > 0 else which])


def _changes(year: int) -> tuple[int, int]:
    """The UTC moments New York goes on and off daylight saving: 2:00 on its own clock."""
    if year >= 2007:
        on, off = _sunday(year, 3, 2), _sunday(year, 11, 1)
    else:
        on, off = _sunday(year, 4, 1), _sunday(year, 10, -1)
    first = _ms(datetime(on.year, on.month, on.day, 7))  # 2:00 standard time
    last = _ms(datetime(off.year, off.month, off.day, 6))  # 2:00 daylight time
    return first, last


def _new_york(utc: int) -> int:
    first, last = _changes((EPOCH + timedelta(milliseconds=utc)).year)
    return utc - (4 if first <= utc < last else 5) * HOUR


def _utc_times() -> list[int]:
    rng = np.random.default_rng(1966)
    low, high = _ms(datetime(1987, 1, 2)), _ms(datetime(2045, 1, 1))
    times = [int(t) for t in rng.integers(low, high, 4000)]
    for year in range(1987, 2046):
        for moment in _changes(year):
            times += [moment - 1, moment, moment + 1]
    return times


UTC_TIMES = _utc_times()


def _stamp(clock: int) -> str:
    return (EPOCH + timedelta(milliseconds=clock)).strftime("%m/%d/%Y %I:%M:%S %p")


def _to_utc(new_york: int) -> int:
    """UTC of a New York clock time away from the hours of a change."""
    return new_york + (4 if _new_york(new_york + 4 * HOUR) == new_york else 5) * HOUR


def _chicago_file() -> str:
    rows = ["DateTime,UTC,Open,High,Low,Close"]
    for b in BARS:
        clock = int(b["clock"]) - HOUR
        offset = "-05:00" if _to_utc(int(b["clock"])) - clock == 5 * HOUR else "-06:00"
        rows.append(f"{_stamp(clock)},{offset},{b['o']},{b['h']},{b['l']},{b['c']}")
    return "\n".join(rows)


def _utc_file() -> str:
    rows = ["time,open,high,low,close"]
    for b in BARS:
        t = (EPOCH + timedelta(milliseconds=_to_utc(int(b["clock"])))).isoformat() + "Z"
        rows.append(f"{t},{b['o']},{b['h']},{b['l']},{b['c']}")
    return "\n".join(rows)


def _new_york_file() -> str:
    rows = ["DateTime,UTC,Open,High,Low,Close"]
    for b in BARS:
        clock = int(b["clock"])
        offset = "-04:00" if _to_utc(clock) - clock == 4 * HOUR else "-05:00"
        rows.append(f"{_stamp(clock)},{offset},{b['o']},{b['h']},{b['l']},{b['c']}")
    return "\n".join(rows)


def _no_offset_file() -> str:
    rows = ["DateTime,Open,High,Low,Close"]
    rows += [f"{_stamp(int(b['clock']))},{b['o']},{b['h']},{b['l']},{b['c']}" for b in BARS]
    return "\n".join(rows)


FILES = [_chicago_file(), _utc_file(), _new_york_file(), _no_offset_file()]


def _quiet_then_open(open_minute: int, days: int, step: int = 1, first: int = 0) -> list[Bar]:
    """Bars 4 points tall, 12 in the half hour from ``open_minute``, 6 for the rest of that day."""
    rng = np.random.default_rng(930)
    bars: list[Bar] = []
    for d in range(days):
        day = _ms(datetime(2026, 5, 4) + timedelta(days=d))
        for m in range(first, 1440, step):
            size = 12.0 if open_minute <= m < open_minute + 30 else 6.0 if m > open_minute else 4.0
            size *= float(rng.uniform(0.7, 1.3))
            bars.append(
                {"clock": day + m * 60000, "o": 100, "h": 100 + size, "l": 100, "c": 100 + size / 2}
            )
    return bars


OPENING: list[tuple[list[Bar], int, int | None]] = [
    (_quiet_then_open(510, 12), 60000, 510),
    (_quiet_then_open(570, 12), 60000, 570),
    (_quiet_then_open(810, 12, 5), 300000, 810),
    (_quiet_then_open(510, 12, 15), 900000, 510),
    (_quiet_then_open(510, 9), 60000, None),  # too few days to say
    (_quiet_then_open(510, 12, 30), 1800000, None),  # bars too long to say
    (_quiet_then_open(2000, 12), 60000, None),  # nothing stands out
    (_quiet_then_open(570, 12, 1, 570), 60000, None),  # no bars before the open to compare with
    ([], 60000, None),
]


# Trades that say no time zone, stamped in New York or in UTC, on bar files that say theirs. The
# entries are every 37th bar's open, so each belongs to one known bar. Over the change to daylight
# saving, no fixed shift lines New York stamps up with UTC bars, or UTC stamps with Chicago bars.
ENTRIES = [(int(b["clock"]), b["o"]) for b in BARS[::37]]
UTC_ENTRIES = [(_to_utc(clock), price) for clock, price in ENTRIES]
CHICAGO_ENTRIES = [(clock - HOUR, price) for clock, price in ENTRIES]
ALIGNED = [(f, e) for f in (0, 1, 2) for e in (ENTRIES, UTC_ENTRIES, CHICAGO_ENTRIES)]


@pytest.fixture(scope="module")
def js() -> dict[str, Any]:
    if NODE is None:
        pytest.skip("Node.js is not installed")
    text = PAGE.read_text(encoding="utf-8")
    code = "".join(
        text[text.index(f"/* {name}:start */") : text.index(f"/* {name}:end */")]
        for name in ("stats", "csv", "lab", "build")
    )
    payload = {
        "utc": [*UTC_TIMES, _ms(datetime(1986, 6, 1))],
        "files": FILES,
        "rules": RULES,
        "opening": [{"bars": c[0], "barMs": c[1]} for c in OPENING],
        "aligned": [{"file": f, "entries": entries} for f, entries in ALIGNED],
    }
    with tempfile.TemporaryDirectory() as tmp:
        script, data = Path(tmp) / "clock.js", Path(tmp) / "input.json"
        script.write_text(code + HARNESS.read_text(encoding="utf-8"), encoding="utf-8")
        data.write_text(json.dumps(payload), encoding="utf-8")
        done = subprocess.run(
            [NODE, str(script), str(data)],
            capture_output=True,
            encoding="utf-8",
            check=True,
            timeout=120,
        )
    out: dict[str, Any] = json.loads(done.stdout)
    return out


def test_the_daylight_saving_dates_used_here() -> None:
    # Dates as published, so the calendar arithmetic above is itself checked.
    assert (_sunday(2026, 3, 2), _sunday(2026, 11, 1)) == (date(2026, 3, 8), date(2026, 11, 1))
    assert (_sunday(2007, 3, 2), _sunday(2007, 11, 1)) == (date(2007, 3, 11), date(2007, 11, 4))
    assert (_sunday(2006, 4, 1), _sunday(2006, 10, -1)) == (date(2006, 4, 2), date(2006, 10, 29))
    assert (_sunday(1987, 4, 1), _sunday(1987, 10, -1)) == (date(1987, 4, 5), date(1987, 10, 25))


def test_new_york_clock_follows_the_calendar(js: dict[str, Any]) -> None:
    assert js["clocks"][:-1] == [_new_york(t) for t in UTC_TIMES]
    assert js["clocks"][-1] is None  # before 1987 the rule was another one: not converted


def test_new_york_clock_matches_the_time_zone_database(js: dict[str, Any]) -> None:
    try:
        zone = zoneinfo.ZoneInfo("America/New_York")
    except zoneinfo.ZoneInfoNotFoundError:
        pytest.skip("this machine has no time zone database")
    # The last three values per change straddle it by a millisecond, so every change is tested.
    for utc, got in zip(UTC_TIMES, js["clocks"][:-1], strict=True):
        local = (EPOCH + timedelta(milliseconds=utc)).replace(tzinfo=UTC).astimezone(zone)
        assert got == _ms(local.replace(tzinfo=None)), utc


def test_says_how_far_the_files_clock_is_from_new_york(js: dict[str, Any]) -> None:
    # The market runs from March 2 to April 10, 2026, across the change on March 8.
    assert js["ahead"] == [[-1, -1], [4, 5], [0, 0], None]


@pytest.mark.parametrize("which", [0, 1, 2], ids=["Chicago", "UTC", "New York"])
def test_rules_in_new_york_time_trade_the_same_on_every_file(
    js: dict[str, Any], which: int
) -> None:
    total = 0
    for rule, got in zip(RULES, js["newYork"][which], strict=True):
        assert [tuple(t) for t in got] == reference_trades(BARS, rule), rule
        total += len(got)
    assert total > 400


def test_rules_on_the_files_own_clock(js: dict[str, Any]) -> None:
    chicago: list[Bar] = [{**b, "clock": b["clock"] - HOUR} for b in BARS]
    for rule, got in zip(RULES, js["own"][0], strict=True):
        assert [tuple(t) for t in got] == reference_trades(chicago, rule), rule
    # On a file already in New York time, and on one that does not say, nothing changes.
    assert js["own"][2] == js["own"][3] == js["newYork"][2]
    # On the Chicago file the two clocks really do trade differently.
    assert js["own"][0] != js["newYork"][0]


def test_finds_the_opening_minute(js: dict[str, Any]) -> None:
    assert js["opening"] == [c[2] for c in OPENING]


def test_another_clock_is_another_version(js: dict[str, Any]) -> None:
    assert js["keys"][0] != js["keys"][1]
    assert js["sentences"][1] == js["sentences"][0][:-1] + "; New York time."


def test_lines_trades_up_on_whichever_clock_they_are_on(js: dict[str, Any]) -> None:
    want = [utc for utc, _ in UTC_ENTRIES]
    assert len(want) > 100
    for (file, entries), got in zip(ALIGNED, js["aligned"], strict=True):
        assert got["at"] == want, (file, entries[0], got["shift"])
        assert not got["adjusted"]
