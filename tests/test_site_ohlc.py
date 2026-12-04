"""The website's bars must be what the trades and prices were.

``docs/index.html`` draws running profit and price as open-high-low-close bars (between
``/* ohlc:start */`` and ``/* ohlc:end */``). This test runs the page's code in Node.js on random
data and checks every bar against a plain reading of the same numbers. Skipped without Node.js.
"""

from __future__ import annotations

import bisect
import itertools
import json
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Any

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
PAGE = ROOT / "docs" / "index.html"
HARNESS = ROOT / "tests" / "site_ohlc_harness.js"
NODE = shutil.which("node")

RNG = np.random.default_rng(414)
PROFIT: list[dict[str, Any]] = [
    {"values": [round(float(v), 2) for v in RNG.normal(5, 150, n)], "most": most}
    for n, most in ((10, 64), (64, 64), (65, 64), (151, 64), (151, 34), (2604, 64))
]
CLOSES = np.round(20000 + np.cumsum(RNG.normal(0, 4, 400)) * 4) / 4
BARS = [
    {
        "o": float(o),
        "h": float(max(o, c) + RNG.integers(0, 9) / 4),
        "l": float(min(o, c) - RNG.integers(0, 9) / 4),
        "c": float(c),
        "clock": k * 60000,
    }
    for k, (o, c) in enumerate(itertools.pairwise(CLOSES))
]
JOINED = [
    {"from": a, "to": b, "most": m}
    for a, b, m in ((0, 398, 104), (5, 40, 104), (7, 7, 10), (100, 399 - 1, 48), (3, 106, 52))
]
TIMES = [bar["clock"] for bar in BARS]
AT = [-1, 0, 1, 59999, 60000, 3600001, TIMES[-1], TIMES[-1] + 10**9]


@pytest.fixture(scope="module")
def js() -> dict[str, Any]:
    if NODE is None:
        pytest.skip("Node.js is not installed")
    text = PAGE.read_text(encoding="utf-8")
    code = text[text.index("/* ohlc:start */") : text.index("/* ohlc:end */")]
    payload = {"profit": PROFIT, "joined": JOINED, "bars": BARS, "times": TIMES, "at": AT}
    with tempfile.TemporaryDirectory() as tmp:
        script, data = Path(tmp) / "ohlc.js", Path(tmp) / "input.json"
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


def test_profit_bars_hold_the_running_profit(js: dict[str, Any]) -> None:
    for case, bars in zip(PROFIT, js["profit"], strict=True):
        equity = np.concatenate([[0.0], np.cumsum(case["values"])])
        assert len(bars) <= case["most"]
        assert bars[0]["from"] == 1
        assert bars[-1]["to"] == len(case["values"])
        for a, b in itertools.pairwise(bars):
            assert b["from"] == a["to"] + 1  # no trade is skipped or counted twice
            assert b["o"] == a["c"]
        for bar in bars:
            # Sums of cents in another order differ by far less than a millionth of a dollar.
            part = equity[bar["from"] - 1 : bar["to"] + 1]
            assert bar["o"] == pytest.approx(part[0], abs=1e-6)
            assert bar["h"] == pytest.approx(part.max(), abs=1e-6)
            assert bar["l"] == pytest.approx(part.min(), abs=1e-6)
            assert bar["c"] == pytest.approx(part[-1], abs=1e-6)


def test_joined_price_bars_keep_every_open_high_low_and_close(js: dict[str, Any]) -> None:
    for case, joined in zip(JOINED, js["joined"], strict=True):
        assert len(joined) <= case["most"]
        assert joined[0]["from"] == case["from"]
        assert joined[-1]["to"] == case["to"]
        for a, b in itertools.pairwise(joined):
            assert b["from"] == a["to"] + 1
        for bar in joined:
            part = BARS[bar["from"] : bar["to"] + 1]
            assert bar["o"] == part[0]["o"]
            assert bar["h"] == max(p["h"] for p in part)
            assert bar["l"] == min(p["l"] for p in part)
            assert bar["c"] == part[-1]["c"]
            assert bar["clock"] == part[0]["clock"]


def test_last_bar_at_a_time(js: dict[str, Any]) -> None:
    assert js["at"] == [bisect.bisect_right(TIMES, t) - 1 for t in AT]
