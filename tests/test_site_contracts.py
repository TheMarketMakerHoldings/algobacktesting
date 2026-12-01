"""A bar file that holds several contracts must become one honest run of prices.

A raw history download has every listed contract of a market, spreads between them, and sometimes
more than one market. ``docs/index.html`` keeps the market with the most bars and, on each date in
New York, the contract that traded most on the date before, so no date's choice uses that date's
own trading. This test runs the page's code in Node.js and checks it against a separate Python
version on a made-up download, and on small cases worked by hand.

Skipped without Node.js.
"""

from __future__ import annotations

import json
import shutil
import subprocess
import tempfile
from collections import defaultdict
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
PAGE = ROOT / "docs" / "index.html"
HARNESS = ROOT / "tests" / "site_contracts_harness.js"
NODE = shutil.which("node")
EPOCH = datetime(1970, 1, 1)
Row = tuple[datetime, str, float, float, int]  # UTC time, symbol, open, close, volume


def _ms(t: datetime) -> int:
    return int((t - EPOCH) / timedelta(milliseconds=1))


def _csv(rows: list[Row], volume: bool = True) -> str:
    lines = ["ts_event,open,high,low,close" + (",volume" if volume else "") + ",symbol"]
    for t, symbol, o, c, v in rows:
        cells = [t.isoformat() + ".000000000Z", o, max(o, c) + 1, min(o, c) - 1, c]
        lines.append(",".join(str(x) for x in [*cells, *([v] if volume else []), symbol]))
    return "\n".join(lines)


def _download() -> list[Row]:
    """Ten weeks (all summer time) across two rolls, with spreads and a second market."""
    rng = np.random.default_rng(826)
    rows: list[Row] = []
    start = datetime(2026, 5, 18)
    for d in range(70):
        for hour in range(0, 24, 2):
            t = start + timedelta(days=d, hours=hour)
            # Each contract's share of trading: one hands over near day 25, the next near 55.
            shares = {"NQM6": max(0.0, 25.5 - d), "NQU6": 12.0 if d < 55 else 3.0, "NQZ6": d / 6}
            for k, (symbol, share) in enumerate(shares.items()):
                if share <= 0 or (
                    symbol == "NQU6" and d == 33
                ):  # a day the front contract is missing
                    continue
                o = 20000 + 200 * k + float(rng.integers(-40, 40)) * 0.25
                c = o + float(rng.integers(-20, 20)) * 0.25
                rows.append((t, symbol, o, c, int(share * rng.integers(80, 120))))
            rows.append((t, "NQM6-NQU6", -200, -199, 9_000_000))
            if hour % 4 == 0:
                rows.append((t, "ESM6", 6000, 6001, 8_000_000))
    return rows


def _front(rows: list[Row], market: str, volume: bool = True) -> list[list[Any]]:
    """The separate version: the choice for a date is made from the date before it."""
    mine = [r for r in rows if r[1].startswith(market) and "-" not in r[1]]

    def new_york_date(t: datetime) -> Any:
        return (t - timedelta(hours=4)).date()  # daylight time for all of this file

    traded: dict[Any, dict[str, int]] = defaultdict(lambda: defaultdict(int))
    for t, symbol, _, _, v in mine:
        traded[new_york_date(t)][symbol] += v if volume else 1
    dates = sorted(traded)
    front: dict[Any, str] = {}
    for k, day in enumerate(dates):
        basis = traded[dates[k - 1]] if k else traded[day]
        kept = front[dates[k - 1]] if k else ""
        front[day] = max(traded[day], key=lambda s: (basis.get(s, 0), s == kept, traded[day][s]))
    return [
        [_ms(t), symbol, o, c] for t, symbol, o, c, _ in mine if front[new_york_date(t)] == symbol
    ]


DAY = datetime(2026, 6, 8, 14)  # 10:00 in New York


def _days(*days: dict[str, int]) -> list[Row]:
    return [
        (DAY + timedelta(days=d), symbol, 100.0, 101.0, volume)
        for d, day in enumerate(days)
        for symbol, volume in day.items()
    ]


ROWS = _download()
HAND = [
    # Tuesday's contract is Monday's busiest, M6, although U6 was busier on Tuesday itself.
    _days({"ESM6": 900, "ESU6": 100}, {"ESM6": 300, "ESU6": 700}, {"ESM6": 900, "ESU6": 100}),
    # The front contract has no bars on Tuesday: U6 stands in, and M6 is back on Wednesday only if
    # it was the busiest the day before, which it was not (it did not trade).
    _days({"ESM6": 900, "ESU6": 100}, {"ESU6": 100}, {"ESM6": 900, "ESU6": 100}),
    # One contract and its spreads: the spreads go.
    _days({"ESM6": 5, "ESM6-ESU6": 900}, {"ESM6": 5, "ESM6-ESU6": 900}),
    # Two markets, one contract each: the one with more bars, and the other is named.
    _days({"ESM6": 5, "NQM6": 5}, {"ESM6": 5}),
    # Nothing to choose between.
    _days({"ESM6": 5}, {"ESM6": 5}),
    # Symbols that are not contracts are separate markets, never joined.
    _days({"AAPL": 5, "MSFT": 900}, {"AAPL": 5}),
    # A symbol on the first row only: the other rows are not thrown away.
    _days({"ESM6": 5}, {"": 5}, {"": 5}),
]
FILES = [_csv(ROWS), _csv(ROWS, volume=False), *[_csv(rows) for rows in HAND]]
SYMBOLS = {
    "NQU6": "NQ", "MNQZ25": "MNQ", "/ESH26:XCME": "ES", "ES 09-26": "ES", "M2KH6": "M2K",
    "6EZ6": "6E", "NGH6": "NG", "ZNM6": "ZN", "NQ1!": "NQ1!", "NQ.v.0": "NQ.V.0", "AAPL": "AAPL",
    "NQM6-NQU6": "", "": "",
}  # fmt: skip


def _prior(second_symbol: str) -> dict[str, Any]:
    """Two days; the second day's first close breaks the first day's high of 110."""
    rows = [
        (datetime(2026, 6, 8, 9, 30), 100, 110, 90, 100, "NQM6"),
        (datetime(2026, 6, 9, 9, 30), 105, 112, 104, 111, second_symbol),
        (datetime(2026, 6, 9, 9, 31), 111, 112, 110, 111, second_symbol),
        (datetime(2026, 6, 9, 9, 32), 111, 112, 110, 111, second_symbol),
    ]
    bars = [
        {"clock": _ms(t), "o": o, "h": h, "l": lo, "c": c, "symbol": s}
        for t, o, h, lo, c, s in rows
    ]
    rule = {
        "entry": "prior", "side": "both", "from": 570, "until": 600, "exitAt": 620,
        "stopTicks": 50, "targetTicks": 0, "breakevenTicks": 0, "maxPerDay": 1,
        "tick": 1, "point": 1, "fee": 0, "maBars": 2, "at": 600, "rangeStart": 570,
        "rangeMinutes": 5,
    }  # fmt: skip
    return {"bars": bars, "rule": rule}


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
        "symbols": list(SYMBOLS),
        "files": FILES,
        "cases": [_prior("NQM6"), _prior("NQU6")],
    }
    with tempfile.TemporaryDirectory() as tmp:
        script, data = Path(tmp) / "contracts.js", Path(tmp) / "input.json"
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


def test_reads_the_market_from_a_symbol(js: dict[str, Any]) -> None:
    assert dict(zip(SYMBOLS, js["markets"], strict=True)) == SYMBOLS


@pytest.mark.parametrize("volume", [True, False], ids=["volume", "no volume"])
def test_matches_the_python_version_on_a_download(js: dict[str, Any], volume: bool) -> None:
    got = js["files"][0 if volume else 1]
    assert got["bars"] == _front(ROWS, "NQ", volume)
    assert (got["market"], got["others"]) == ("NQ", ["ES"])
    if volume:
        # Both rolls happened, in order, and no date mixes two contracts.
        assert got["contracts"] == ["NQM6", "NQU6", "NQZ6"]
        by_date = defaultdict(set)
        for utc, symbol, _, _ in got["bars"]:
            by_date[(EPOCH + timedelta(milliseconds=utc) - timedelta(hours=4)).date()].add(symbol)
        assert all(len(symbols) == 1 for symbols in by_date.values())


def test_hand_worked_files(js: dict[str, Any]) -> None:
    files = js["files"][2:]

    def chosen(k: int) -> list[str]:
        return [b[1] for b in files[k]["bars"]]

    assert chosen(0) == ["ESM6", "ESM6", "ESU6"]
    assert chosen(1) == ["ESM6", "ESU6", "ESU6"]
    assert chosen(2) == ["ESM6", "ESM6"]
    assert chosen(3) == ["ESM6", "ESM6"]
    assert files[3]["others"] == ["NQ"]
    assert files[4] is None
    assert chosen(5) == ["AAPL", "AAPL"]
    assert files[6] is None


def test_no_previous_day_across_a_change_of_contract(js: dict[str, Any]) -> None:
    same, changed = js["trades"]
    assert same == [[_ms(datetime(2026, 6, 9, 9, 31)), 1, 111]]
    assert changed == []  # 110 was another contract's price
