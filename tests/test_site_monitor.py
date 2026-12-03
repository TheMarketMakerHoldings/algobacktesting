"""The website's edge monitor must draw its lines where the mathematics puts them.

``docs/index.html`` sets live trades against the lines an old record implies. This test runs the
page's code (between ``/* monitor:start */`` and ``/* monitor:end */``) in Node.js and checks it:

1. Against numbers printed in the source of the quantile lines: Bailey and Lopez de Prado,
   "Stop-outs under serial correlation and 'the triple penance rule'" (SSRN 2201302), page 9.
2. Against exact answers for the "ever" line: R of one-point bets, and the gambler's-ruin
   probability solved as a linear system that never uses R.
3. Against a separate Python version on random trades.
4. By simulation: strategies that have not changed are called faded at most 5% of the time, and
   one that has reversed is noticed.

Skipped without Node.js.
"""

from __future__ import annotations

import json
import math
import re
import shutil
import subprocess
import tempfile
from pathlib import Path
from statistics import NormalDist
from typing import Any

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
PAGE = ROOT / "docs" / "index.html"
HARNESS = ROOT / "tests" / "site_monitor_harness.js"
NODE = shutil.which("node")
Z = NormalDist()

RNG = np.random.default_rng(2201302)
REPS = 600
LIVE = 1500

LOSSES = [
    [0.1, 1.0, 68, 0.05],
    [0.1, 1.0, 5000, 0.05],
    [12.5, 340.0, 31, 0.1],
    [-2.0, 9.0, 7, 0.01],
]
# PM1 and PM2 of the paper, monthly: $10m and $15m a year, $10m standard deviation.
LARGEST = [[10e6 / 12, 10e6 / math.sqrt(12), 0.05], [15e6 / 12, 10e6 / math.sqrt(12), 0.05]]
WINS = [51, 55, 60, 75, 90]
RATES: list[list[float]] = [
    *([1.0] * w + [-1.0] * (100 - w) for w in WINS),
    *((RNG.standard_t(4, 80) * s + 0.3 * s).round(6).tolist() for s in (1e-3, 1.0, 250.0, 1e5)),
    [1.0, -1.0],  # no edge
    [1.0, -0.9999999999999999],  # an edge that is only rounding error
    [1.0, -2.0],
    [1.0, 2.0],  # never loses
    [5.0],
]
OLD = [2.0, -1.0, 2.0, -1.0, -1.0] * 100
HAND: list[list[Any]] = [
    [OLD, [-1.0, -1.0, 2.0, -1.0], 0.05],
    [OLD, [], 0.05],
    [OLD, [1000.0, -990.0], 0.05],
    [[1.0, -0.5] * 14, [1.0], 0.05],
    [[1.0] * 40, [1.0], 0.05],
    [[-2.0, 1.0] * 20, [-5.0], 0.05],
    [[1.0, -0.9] * 20, [-100.0], 0.05],
    [[1.0, 2.0] * 20, [-5.0], 0.05],
]
RANDOM: list[list[Any]] = [
    [
        (RNG.normal(0.25, 1, int(RNG.integers(30, 300))) * s).tolist(),
        (RNG.normal(-0.1, 1, int(RNG.integers(1, 200))) * s).tolist(),
        float(RNG.choice([0.01, 0.05, 0.2])),
    ]
    for s in (1.0, 1.0, 130.0, 130.0, 1e-4, 1e6) * 10
]
SAME: list[list[Any]] = [
    [RNG.normal(sr, 1, n).tolist(), RNG.normal(sr, 1, LIVE).tolist(), 0.05]
    for sr, n in ((0.1, 100), (0.2, 50), (0.2, 200), (0.3, 500))
    for _ in range(REPS)
]
REVERSED: list[list[Any]] = [
    [RNG.normal(0.2, 1, 200).tolist(), RNG.normal(-0.2, 1, 300).tolist(), 0.05] for _ in range(REPS)
]
ORDER: list[list[Any]] = [
    [[1, 2, 2, 5], 4],
    [[1, 3, 2], 3],
    [[1, None, 3], 3],
    [[1, 2], 3],
    [[], 0],
    [None, 2],
]


def fade_rate(x: np.ndarray) -> float | None:
    """R by Newton's method from above, not the page's bisection."""
    if x.mean() <= 1e-12 * np.abs(x).max() or x.min() >= 0:
        return None
    scale = float(np.abs(x).max())
    y = x / scale
    r = 1.0
    while np.exp(-r * y).mean() < 1:
        r *= 2
    for _ in range(200):
        e = np.exp(-r * y)
        step = (e.mean() - 1) / (-y * e).mean()
        r -= step
        if abs(step) < 1e-14 * r:
            break
    return r / scale


def monitor(old: list[float], live: list[float], alpha: float) -> dict[str, Any]:
    x = np.array(old)
    mean, sd, n = x.mean(), x.std(ddof=1), len(x)
    run = np.cumsum([0.0, *live])
    out: dict[str, Any] = {"total": run[-1], "lowest": run.min(), "nOld": n, "nLive": len(live)}
    rate = fade_rate(x)
    low = fade_rate(x - Z.inv_cdf(1 - alpha / 2) * sd / math.sqrt(n))
    out["limit"] = None if rate is None else math.log(1 / alpha) / rate
    out["doubtLimit"] = None if rate is None or low is None else math.log(2 / alpha) / low
    out["probability"] = None if rate is None else math.exp(rate * run.min())
    if live and mean > 1e-12 * np.abs(x).max():
        out["floor"] = mean * len(live) + Z.inv_cdf(alpha) * sd * math.sqrt(len(live))
    d = x - mean
    out["correlation"] = (d[1:] * d[:-1]).sum() / (d * d).sum()
    if rate is None and mean <= 1e-12 * np.abs(x).max():
        out["verdict"] = "noedge"
    elif rate is None:
        out["verdict"] = "unclear" if (x < 0).any() else "nolosses"
    elif low is None:
        out["verdict"] = "unclear"
    elif run.min() <= -out["doubtLimit"]:
        out["verdict"] = "faded"
    else:
        out["verdict"] = "strained" if run.min() <= -out["limit"] else "within"
    return out


@pytest.fixture(scope="module")
def page() -> dict[str, Any]:
    if NODE is None:
        pytest.skip("Node.js is not installed")
    text = PAGE.read_text(encoding="utf-8")
    code = "".join(
        text[text.index(f"/* {name}:start */") : text.index(f"/* {name}:end */")]
        for name in ("stats", "monitor")
    )
    with tempfile.TemporaryDirectory() as folder:
        script, data = Path(folder) / "run.js", Path(folder) / "in.json"
        script.write_text(code + HARNESS.read_text(encoding="utf-8"), encoding="utf-8")
        data.write_text(
            json.dumps(
                {
                    "losses": LOSSES,
                    "largest": LARGEST,
                    "rates": RATES,
                    "cases": HAND + RANDOM + SAME + REVERSED,
                    "order": ORDER,
                }
            ),
            encoding="utf-8",
        )
        done = subprocess.run(
            [NODE, str(script), str(data)], capture_output=True, encoding="utf-8", check=True
        )
    result: dict[str, Any] = json.loads(done.stdout)
    return result


def test_paper_numbers(page: dict[str, Any]) -> None:
    # Page 9 prints US$6,763,858.64 and US$4,509,239.09. The page's Normal quantile is good to
    # about 15 digits, so they hold to the cent.
    assert [round(v, 2) for v in page["largest"]] == [6_763_858.64, 4_509_239.09]


def test_quantile_loss_is_equations_3_and_4(page: dict[str, Any]) -> None:
    for (mean, sd, n, alpha), got in zip(LOSSES, page["losses"], strict=True):
        want = max(0.0, -(mean * n + Z.inv_cdf(alpha) * sd * math.sqrt(n)))
        assert got == pytest.approx(want, rel=1e-12)
    assert page["losses"][1] == 0


def test_largest_loss_is_the_top_of_the_curve() -> None:
    # Equation 5 against equations 3 and 4 over a fine grid of n.
    mean, sd, z = 0.1, 1.0, Z.inv_cdf(0.05)
    grid = np.linspace(1, 400, 400_001)
    top = float(np.max(-(mean * grid + z * sd * np.sqrt(grid))))
    assert (z * sd) ** 2 / (4 * mean) == pytest.approx(top, rel=1e-9)


def test_rate_of_one_point_bets_is_exact(page: dict[str, Any]) -> None:
    for w, got in zip(WINS, page["rates"], strict=False):
        assert got == pytest.approx(math.log(w / (100 - w)), rel=1e-11)


def test_rate_of_random_trades_and_of_none(page: dict[str, Any]) -> None:
    for values, got in zip(RATES, page["rates"], strict=True):
        want = fade_rate(np.array(values)) if len(values) > 1 else None
        assert got == (None if want is None else pytest.approx(want, rel=1e-9))
    assert page["rates"][-5:] == [None] * 5


def test_ever_probability_is_the_gamblers_ruin(page: dict[str, Any]) -> None:
    # h(k), the chance of ever losing k points at 60% wins:
    # h(k) = 0.6 h(k+1) + 0.4 h(k-1), with h(0) = 1.
    top = 1200
    a = np.eye(top)
    for k in range(top):
        if k + 1 < top:
            a[k, k + 1] -= 0.6
        if k:
            a[k, k - 1] -= 0.4
    b = np.zeros(top)
    b[0] = 0.4
    h = np.linalg.solve(a, b)
    rate = page["rates"][WINS.index(60)]
    for k in (1, 2, 5, 20):
        assert math.exp(-rate * k) == pytest.approx(h[k - 1], rel=1e-9)


def test_hand_worked_cases(page: dict[str, Any]) -> None:
    by = page["cases"]
    assert [c["verdict"] for c in by[: len(HAND)]] == [
        "within",
        "within",
        "within",  # a fall from a profit counts only below the start
        "few",
        "same",
        "noedge",
        "unclear",
        "nolosses",  # every old trade won: no losing run to measure against
    ]
    # exp(-2R) 0.4 + exp(R) 0.6 = 1. With y = exp(R): 0.6 y^2 - 0.4 y - 0.4 = 0.
    y = (0.4 + math.sqrt(0.16 + 0.96)) / 1.2
    assert by[0]["limit"] == pytest.approx(math.log(20) / math.log(y), rel=1e-9)
    assert by[0]["probability"] == pytest.approx(y**-2, rel=1e-9)
    assert (by[0]["total"], by[0]["lowest"], by[0]["nOld"], by[0]["nLive"]) == (-1, -2, 500, 4)


def test_random_cases_match_a_separate_version(page: dict[str, Any]) -> None:
    seen = set()
    for case, got in zip(RANDOM, page["cases"][len(HAND) :], strict=False):
        want = monitor(*case)
        seen.add(got["verdict"])
        for key, value in want.items():
            if isinstance(value, str) or value is None:
                assert got[key] == value, key
            else:
                assert got[key] == pytest.approx(value, rel=1e-7, abs=1e-12), key
    assert seen >= {"within", "strained", "unclear"}


def test_an_unchanged_strategy_is_rarely_called_faded(page: dict[str, Any]) -> None:
    start = len(HAND) + len(RANDOM)
    for group in range(4):
        found = page["cases"][start + group * REPS : start + (group + 1) * REPS]
        faded = sum(c["verdict"] == "faded" for c in found)
        lined = sum(c["doubtLimit"] is not None for c in found)
        assert faded / REPS <= 0.05
        # And among the records that looked good enough to draw the line at all.
        assert faded <= 0.05 * lined + 4 * math.sqrt(0.05 * 0.95 * lined)


def test_the_early_line_alarms_about_one_time_in_twenty(page: dict[str, Any]) -> None:
    # 200 old trades at 0.2 and 500 at 0.3: the old record is good enough that taking it as exact
    # costs little. Between 2% and 8% of 600, against 5.2% and 4.2% measured on 1,500.
    start = len(HAND) + len(RANDOM)
    for group in (2, 3):
        found = page["cases"][start + group * REPS : start + (group + 1) * REPS]
        crossed = sum(c["limit"] is not None and c["lowest"] <= -c["limit"] for c in found)
        assert 0.02 < crossed / REPS < 0.08


def test_a_reversed_edge_is_noticed(page: dict[str, Any]) -> None:
    found = [c for c in page["cases"][-REPS:] if c["doubtLimit"] is not None]
    assert len(found) > 0.7 * REPS
    assert sum(c["verdict"] in ("strained", "faded") for c in found) > 0.97 * len(found)
    assert sum(c["verdict"] == "faded" for c in found) > 0.7 * len(found)


def test_dates_split_only_when_every_time_is_known_and_in_order(page: dict[str, Any]) -> None:
    assert page["order"] == [True, False, False, False, True, False]


def test_names_are_never_written_as_html() -> None:
    # File and strategy names appear in the first part. The second draws the chart and writes
    # markup, from numbers only.
    text = PAGE.read_text(encoding="utf-8")
    start = text.index("/* ---------- edge monitor ---------- */")
    chart = text.index("  function drawMonitor() {", start)
    end = text.index("/* ---------- strategy comparison ---------- */", chart)
    assert "innerHTML" not in text[start:chart]
    assert not re.search(r"(label|name|currentLabel|textContent)", text[chart:end])
