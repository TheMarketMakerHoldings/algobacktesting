"""Unusual but real input the website must read correctly: each case was once read wrongly.

``docs/index.html`` is run in Node.js (statistics, importer, stop lab and saved strategies) on
trade files, bar files and pasted text written the way other platforms and countries write
them, and the results are compared with values worked out by hand. Skipped without Node.js.
"""

from __future__ import annotations

import calendar
import json
import os
import shutil
import subprocess
from pathlib import Path
from typing import Any

import pytest

ROOT = Path(__file__).resolve().parents[1]
PAGE = ROOT / "docs" / "index.html"
HARNESS = ROOT / "tests" / "site_inputs_harness.js"
NODE = shutil.which("node")


def _ms(*parts: int) -> int:
    return calendar.timegm((*parts, *([0] * (9 - len(parts))))) * 1000


# Trade files, and what must be read from them.
FILES: list[tuple[str, str, dict[str, Any]]] = [
    (
        "day first with slashes: 25/06 settles that 01/06 is 1 June",
        "Entry time,Exit time,Profit\n01/06/2026 09:31,01/06/2026 09:40,10\n"
        "25/06/2026 14:00,25/06/2026 14:05,-5\n",
        {
            "dayFirst": True,
            "times": [_ms(2026, 6, 1, 9, 40), _ms(2026, 6, 25, 14, 5)],
            "entries": [_ms(2026, 6, 1, 9, 31), _ms(2026, 6, 25, 14, 0)],
        },
    ),
    (
        "month first stays month first",
        "Exit time,Profit\n06/01/2026 09:40,10\n06/25/2026 14:05,-5\n",
        {"dayFirst": False, "times": [_ms(2026, 6, 1, 9, 40), _ms(2026, 6, 25, 14, 5)]},
    ),
    (
        "German export: dots, decimal commas, euros",
        "Exit time;Profit\n01.06.2026 09:40:00;1.234,50 \N{EURO SIGN}\n"
        "25.06.2026 14:05:00;-12,25 \N{EURO SIGN}\n",
        {
            "values": [1234.5, -12.25],
            "unit": "\N{EURO SIGN}",
            "times": [_ms(2026, 6, 1, 9, 40), _ms(2026, 6, 25, 14, 5)],
        },
    ),
    (
        "a price column named Exit is not a time",
        "Entry,Exit,Date,P&L\n5000,5005,6/1/2026 9:31,10\n5001,5000,6/2/2026 9:31,-5\n",
        {"time": "Date", "times": [_ms(2026, 6, 1, 9, 31), _ms(2026, 6, 2, 9, 31)]},
    ),
    (
        "date and time in two columns",
        "Entry date,Entry time,Exit date,Exit time,P&L\n"
        "6/1/2026,9:31:05,6/1/2026,9:40:00,10\n6/2/2026,10:00:00,6/2/2026,10:05:00,-5\n",
        {
            "times": [_ms(2026, 6, 1, 9, 40), _ms(2026, 6, 2, 10, 5)],
            "entries": [_ms(2026, 6, 1, 9, 31, 5), _ms(2026, 6, 2, 10, 0)],
        },
    ),
    (
        "German export: a whole-euro 1.250 is 1,250 when the file writes decimals with commas",
        "Exit time;Profit\n01.06.2026 09:40:00;1.250 \N{EURO SIGN}\n"
        "25.06.2026 14:05:00;-12,25 \N{EURO SIGN}\n",
        {"values": [1250, -12.25]},
    ),
    (
        "comma decimals: 1,085 is one and 85 thousandths, not 1,085",
        "Symbol;Profit\n6E;1,085\n6E;-0,50\n",
        {"values": [1.085, -0.5]},
    ),
    (
        "dot decimals with semicolons: 1.250 stays one and a quarter",
        "Symbol;Profit\nES;1.250\nES;-12.50\n",
        {"values": [1.25, -12.5]},
    ),
    (
        "every line ended with two carriage returns",
        "Exit time,P&L\r\r\n6/1/2026 9:31,10\r\r\n6/2/2026 9:31,-5\r\r\n",
        {"values": [10, -5]},
    ),
]

BARS: list[tuple[str, str, list[list[Any]]]] = [
    (
        "Sierra Chart: date and time columns, closing price named Last",
        "Date, Time, Open, High, Low, Last, Volume\n"
        "2026/6/1, 09:30:00, 100, 101, 99, 100.5, 12\n"
        "2026/6/1, 09:31:00, 100.5, 102, 100, 101, 9\n",
        [[_ms(2026, 6, 1, 9, 30), None, 100, 100.5], [_ms(2026, 6, 1, 9, 31), None, 100.5, 101]],
    ),
    (
        "TradingView chart export: Unix timestamps",
        "time,open,high,low,close\n1780320600,100,101,99,100.5\n",
        [[_ms(2026, 6, 1, 13, 30), _ms(2026, 6, 1, 13, 30), 100, 100.5]],
    ),
    (
        "day-first bars",
        "Date,Time,Open,High,Low,Close\n01/06/2026,09:30,1,2,1,2\n25/06/2026,09:30,2,3,2,3\n",
        [[_ms(2026, 6, 1, 9, 30), None, 1, 2], [_ms(2026, 6, 25, 9, 30), None, 2, 3]],
    ),
    (
        "euro FX bars with comma decimals: a price of 1,085 is not 1085",
        "Date;Time;Open;High;Low;Close\n01.06.2026;09:30;1,085;1,0855;1,0845;1,085\n"
        "01.06.2026;09:31;1,085;1,086;1,085;1,0855\n",
        [
            [_ms(2026, 6, 1, 9, 30), None, 1.085, 1.085],
            [_ms(2026, 6, 1, 9, 31), None, 1.085, 1.0855],
        ],
    ),
    (
        "a UTC offset of whole hours",
        "ts_event,open,high,low,close\n2026-06-01 13:30:00+00,1,2,1,2\n",
        [[_ms(2026, 6, 1, 13, 30), _ms(2026, 6, 1, 13, 30), 1, 2]],
    ),
]

TIMES: list[tuple[str, int | None]] = [
    ("2026-06-01 9:31:05 PM", _ms(2026, 6, 1, 21, 31, 5)),
    ("2026-06-01 09:31:05 pm", _ms(2026, 6, 1, 21, 31, 5)),
    ("2026-06-01T09:31:05.123Z", _ms(2026, 6, 1, 9, 31, 5)),
    ("25.06.2026 09:31", _ms(2026, 6, 25, 9, 31)),
    ("01.06.2026", _ms(2026, 6, 1)),
    ("25/06/2026 09:31", _ms(2026, 6, 25, 9, 31)),
    ("20260601 093105", _ms(2026, 6, 1, 9, 31, 5)),
    ("Jun 1, 2026 9:31 AM", _ms(2026, 6, 1, 9, 31)),
    ("1 Jun 2026 09:31:05", _ms(2026, 6, 1, 9, 31, 5)),
    ("Mon, 01 Jun 2026 09:31:05 GMT", _ms(2026, 6, 1, 9, 31, 5)),
    ("Mon Jun 01 2026 09:31:05 GMT-0400 (EDT)", _ms(2026, 6, 1, 9, 31, 5)),
    ("6/1/2026, 9:31:00 AM", _ms(2026, 6, 1, 9, 31)),
    ("1780320600", _ms(2026, 6, 1, 13, 30)),
    ("1780320600000", _ms(2026, 6, 1, 13, 30)),
    ("6100.25", None),
    ("5000", None),
    ("ES 09-26", None),
    ("13/13/2026", None),
]
NUMBERS: list[tuple[str, str, float | None]] = [
    ("0,125", ";", 0.125),
    ("0,125", ",", None),
    ("1.234.567", ";", 1234567),
    ("1'234.50", ",", 1234.5),
    ("CHF 12.50", ",", 12.5),
    ("1,234", ",", 1234),
]
PASTED: list[tuple[str, list[float], int]] = [
    ("100,200,300", [100, 200, 300], 0),
    ("1.5,-1,2R,-1R", [1.5, -1, 2, -1], 0),
    ("312.50\n-141.62\n1,234.50", [312.5, -141.62, 1234.5], 0),
    ("12,5; -3,25", [12.5, -3.25], 0),
    ("+1.2R, -1R, 0.5R", [1.2, -1, 0.5], 0),
    ("$1,234,567.50", [1234567.5], 0),
    ("100,win,-50", [100, -50], 1),
    ("hello 5", [5], 1),
]
# Trades' symbols, the bars' contract, the trader's own pick; then the contract the lab names,
# how many trades are left out, and each kept trade's dollars per point (0: the lab's contract).
BELONG: list[tuple[list[str], str, str, list[Any]]] = [
    (["MNQU6", "NQU6"], "NQ", "", ["MNQ", 0, [2, 20]]),
    (["ESU6", "NQU6", "MNQU6"], "NQ", "", ["NQ", 1, [20, 2]]),
    (["ESU6", "NQU6", "NQU6"], "", "", ["NQ", 1, [20, 20]]),
    (["", ""], "ES", "", ["ES", 0, [0, 0]]),
    (["ESU6"], "NQ", "", ["ES", 0, [50]]),
    (["MNQU6", "NQU6"], "NQ", "NQ", ["NQ", 0, [0, 0]]),
]


@pytest.fixture(scope="module", params=["UTC", "America/New_York"])
def js(request: pytest.FixtureRequest, tmp_path_factory: pytest.TempPathFactory) -> dict[str, Any]:
    if NODE is None:
        pytest.skip("Node.js is not installed")
    text = PAGE.read_text(encoding="utf-8")
    code = "".join(
        text[text.index(f"/* {name}:start */") : text.index(f"/* {name}:end */")]
        for name in ("stats", "csv", "lab", "saved")
    )
    tos = ROOT / "tests" / "exports" / "thinkorswim.csv"
    payload = {
        "files": [f[1] for f in FILES],
        "bars": [b[1] for b in BARS],
        "times": [t[0] for t in TIMES],
        "stamps": ["06-01-2026", "06/05/2026 10:09:40 -04:00"],
        "numbers": [n[:2] for n in NUMBERS],
        "pasted": [p[0] for p in PASTED],
        "belong": [{"symbols": b[0], "bars": b[1], "pick": b[2]} for b in BELONG],
        "thinkorswim": tos.read_text(encoding="utf-8"),
    }
    tmp = tmp_path_factory.mktemp("inputs")
    script, data = tmp / "inputs.js", tmp / "input.json"
    script.write_text(code + HARNESS.read_text(encoding="utf-8"), encoding="utf-8")
    data.write_text(json.dumps(payload), encoding="utf-8")
    done = subprocess.run(
        [NODE, str(script), str(data)],
        capture_output=True,
        encoding="utf-8",
        check=True,
        timeout=120,
        # The reader's own time zone must not change any answer.
        env={**os.environ, "TZ": request.param},
    )
    out: dict[str, Any] = json.loads(done.stdout)
    return out


@pytest.mark.parametrize("case", range(len(FILES)), ids=[f[0] for f in FILES])
def test_trade_files(js: dict[str, Any], case: int) -> None:
    got = js["files"][case]
    for key, want in FILES[case][2].items():
        assert got[key] == want, key


@pytest.mark.parametrize("case", range(len(BARS)), ids=[b[0] for b in BARS])
def test_bar_files(js: dict[str, Any], case: int) -> None:
    assert js["bars"][case] == BARS[case][2]


def test_times(js: dict[str, Any]) -> None:
    for (raw, want), got in zip(TIMES, js["times"], strict=True):
        assert got == want, raw
    # A date's year is not a UTC offset; an offset after a time still is.
    assert js["stamps"][0] == {"clock": _ms(2026, 6, 1), "utc": None}
    assert js["stamps"][1]["utc"] == _ms(2026, 6, 5, 14, 9, 40)


def test_numbers(js: dict[str, Any]) -> None:
    for (raw, _, want), got in zip(NUMBERS, js["numbers"], strict=True):
        assert got == want, raw


def test_pasted_text(js: dict[str, Any]) -> None:
    for (text, values, skipped), got in zip(PASTED, js["pasted"], strict=True):
        assert (got["values"], got["skipped"]) == (values, skipped), text


def test_each_trade_keeps_its_own_contract(js: dict[str, Any]) -> None:
    for (symbols, bars, pick, want), got in zip(BELONG, js["belong"], strict=True):
        assert got == want, (symbols, bars, pick)
    # 2 points lost: $4 on the micro and $40 on the full-size contract.
    assert js["scan"] == [-4, -40]


def test_thinkorswim_trades_know_when_they_were_entered(js: dict[str, Any]) -> None:
    assert js["tos"][0] == _ms(2026, 6, 2, 9, 41, 12)


def test_any_name_can_be_saved(js: dict[str, Any]) -> None:
    assert js["saved"] == ["constructor"]
