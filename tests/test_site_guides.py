"""The website's guides must be up to date, private, findable, and right in every number.

``docs/build_guides.py`` writes ``docs/guides/*.html``. Each number in their tables is worked out
again here: from the library, from the README's demonstration (itself checked in
``test_examples.py``), or from an exact formula and the page's own simulator.
"""

from __future__ import annotations

import importlib.util
import json
import math
import re
import shutil
import struct
import subprocess
import tempfile
from pathlib import Path
from typing import Any

import numpy as np
import pytest

from algobacktesting import (
    annualize_sharpe,
    deannualize_sharpe,
    deflated_sharpe_ratio,
    expected_max_sharpe,
)

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"
SITE = "https://algobacktesting.com/"
NODE = shutil.which("node")


def _builder() -> Any:
    spec = importlib.util.spec_from_file_location("build_guides", DOCS / "build_guides.py")
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


BUILDER = _builder()
SLUGS: list[str] = list(BUILDER.GUIDES)
PAGES = {slug: (DOCS / "guides" / f"{slug}.html").read_text(encoding="utf-8") for slug in SLUGS}


def _rows(slug: str) -> list[list[str]]:
    body = re.findall(r"<tbody>(.*?)</tbody>", PAGES[slug], re.DOTALL)[0]
    rows = re.findall(r"<tr>(.*?)</tr>", body, re.DOTALL)
    return [re.findall(r"<t[hd][^>]*>(.*?)</t[hd]>", row) for row in rows]


@pytest.mark.parametrize("slug", SLUGS)
def test_up_to_date(slug: str) -> None:
    assert BUILDER.page(slug) == PAGES[slug], "run: python docs/build_guides.py"


@pytest.mark.parametrize("slug", SLUGS)
def test_private_and_findable(slug: str) -> None:
    html, url = PAGES[slug], f"{SITE}guides/{slug}.html"
    assert "default-src 'none'" in html
    assert "<script" not in html
    # Nothing loads from anywhere else; links out are plain links.
    assert re.findall(r'(?:src|srcset)="', html) == []
    assert all(
        not h.startswith("http") for h in re.findall(r'<link rel="icon" href="([^"]+)', html)
    )
    assert f'<link rel="canonical" href="{url}">' in html
    assert f"<loc>{url}</loc>" in (DOCS / "sitemap.xml").read_text(encoding="utf-8")
    assert html.count("<h1>") == 1
    title = re.search(r"<title>(.+)</title>", html)
    description = re.search(r'<meta name="description" content="([^"]+)"', html)
    assert title
    assert description
    assert 70 <= len(description.group(1)) <= 200
    assert "luck" not in html.lower()
    # The front page links to it, and every local link leads somewhere.
    front = (DOCS / "index.html").read_text(encoding="utf-8")
    assert f'href="guides/{slug}.html"' in front
    for link in re.findall(r'href="([^"]+)"', html):
        if link.startswith("http"):
            continue
        path, _, anchor = link.partition("#")
        target = (DOCS / "guides" / path).resolve()
        target = target / "index.html" if target.is_dir() else target
        assert target.exists(), link
        if anchor:
            assert f'id="{anchor}"' in target.read_text(encoding="utf-8"), link


def test_icons() -> None:
    for name, size in (
        ("favicon-96.png", 96),
        ("icon-192.png", 192),
        ("apple-touch-icon.png", 180),
    ):
        data = (DOCS / name).read_bytes()
        assert data[:8] == b"\x89PNG\r\n\x1a\n"
        assert struct.unpack(">II", data[16:24]) == (size, size)
    front = (DOCS / "index.html").read_text(encoding="utf-8")
    for name in ("favicon.svg", "favicon-96.png", "apple-touch-icon.png"):
        assert f'href="{name}"' in front
        assert (DOCS / name).exists()


def test_deflated_sharpe_numbers() -> None:
    rows = _rows("deflated-sharpe-ratio")
    assert len(rows) == 4
    for tried, bar, chance in rows:
        n, variance = int(tried.replace(",", "")), 0.5 / 250
        best = annualize_sharpe(expected_max_sharpe(n, variance), 250)
        dsr = deflated_sharpe_ratio(
            deannualize_sharpe(2.5, 250),
            1250,
            n_trials=n,
            sharpe_variance=variance,
            skew=-3,
            kurtosis=10,
        )
        assert bar == f"{best:.2f}"
        assert chance == f"{dsr * 100:.1f}%"


def test_overfitting_numbers() -> None:
    rows = _rows("backtest-overfitting")
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    table = re.findall(r"^\| (?:200|plus) [^|]+\| ([\d.]+) \| [\d.]+ \| ([\d.]+) \|$", readme, re.M)
    assert len(table) == len(rows) == 3
    for (_, sharpe, pbo), (want_sharpe, want_pbo) in zip(rows, table, strict=True):
        assert sharpe == want_sharpe
        assert pbo == f"{float(want_pbo) * 100:.1f}%"
    assert f"{math.comb(16, 8):,}" in PAGES["backtest-overfitting"]


def _simulate(cases: list[dict[str, Any]]) -> list[float]:
    if NODE is None:
        pytest.skip("Node.js is not installed")
    text = (DOCS / "index.html").read_text(encoding="utf-8")
    code = text[text.index("/* prop:start */") : text.index("/* prop:end */")]
    code += """
const cases = JSON.parse(require("fs").readFileSync(process.argv[2], "utf8"));
console.log(JSON.stringify(cases.map(function (c) {
  return simulateEvaluation(c.values,
    { target: 3000, maxLoss: 2000, drawdown: c.drawdown, dailyLoss: 0, maxDays: 0 },
    { runs: 20000, perDay: [4], seed: 11, maxTrades: 200000 }).pass;
})));
"""
    with tempfile.TemporaryDirectory() as tmp:
        script, data = Path(tmp) / "prop.js", Path(tmp) / "cases.json"
        script.write_text(code, encoding="utf-8")
        data.write_text(json.dumps(cases), encoding="utf-8")
        done = subprocess.run(
            [NODE, str(script), str(data)],
            capture_output=True,
            encoding="utf-8",
            check=True,
            timeout=180,
        )
    out: list[float] = json.loads(done.stdout)
    return out


def _exact_pass(win: int, loss: int, target: int = 3000, limit: int = 2000) -> float:
    """Chance a balance starting at 0 reaches ``target`` before falling to ``-limit``.

    Each trade wins ``win`` or loses ``loss`` dollars with equal chance, as in the page's
    simulator: it passes at or above the target and fails at or below the floor. All amounts
    are multiples of $5, so balances sit on a $5 grid and the chances solve P = A P + b.
    """
    unit = 5
    up, down, top, bottom = win // unit, loss // unit, target // unit, -limit // unit
    size = top - bottom + 1
    a = np.eye(size)
    b = np.zeros(size)
    for row in range(size):
        x = row + bottom
        if x >= top:
            b[row] = 1.0
            continue
        if x <= bottom:
            continue
        for step in (up, -down):
            a[row, min(max(x + step, bottom), top) - bottom] -= 0.5
    return float(np.linalg.solve(a, b)[-bottom])


def test_exact_pass_matches_gamblers_ruin() -> None:
    # Without a drift, the exact answer is the classic limit / (limit + target).
    assert _exact_pass(100, 100) == pytest.approx(0.4, abs=1e-12)
    assert _exact_pass(25, 25, 300, 200) == pytest.approx(0.4, abs=1e-12)


def test_evaluation_odds() -> None:
    fixed = 2000 / (2000 + 3000)
    locked = math.exp(-1) * 2000 / 3000
    trailing = math.exp(-3000 / 2000)
    assert [row[1] for row in _rows("prop-firm-evaluation-odds")] == [
        f"{odds * 100:.1f}%" for odds in (fixed, locked, trailing)
    ]
    html = PAGES["prop-firm-evaluation-odds"]
    assert f"pass at least once {round((1 - (1 - locked) ** 3) * 100)}% of the time" in html

    # With a drift: $100 swings, minus or plus $5 a trade. Exact, not the continuous
    # approximation: every balance is a multiple of $5, so the chance of passing from each
    # balance between the floor and the target solves one linear system.
    assert "from 40% to about 4%" in html
    assert round(_exact_pass(95, 105) * 100) == 4
    assert "about 88% of the time" in html
    assert round(_exact_pass(105, 95) * 100) == 88

    # The continuous (Brownian) answer is a second, independent check. It is not exact for
    # $100 steps: it lands within a point of the exact one.
    def diffusion(drift: float) -> float:
        rate = 2 * drift / 100**2
        return (1 - math.exp(-rate * 2000)) / (1 - math.exp(-rate * 5000))

    assert diffusion(-5) == pytest.approx(_exact_pass(95, 105), abs=0.01)
    assert diffusion(5) == pytest.approx(_exact_pass(105, 95), abs=0.01)

    got = _simulate(
        [
            {"values": [25, -25], "drawdown": "static"},
            {"values": [25, -25], "drawdown": "intraday"},
            {"values": [95, -105], "drawdown": "static"},
            {"values": [105, -95], "drawdown": "static"},
        ]
    )
    # 20,000 runs: a standard error of 0.0035 at 40%. Steps of $25 and $100 are not infinitely
    # small, which moves the odds by a point or so more.
    assert got[0] == pytest.approx(fixed, abs=0.015)
    assert got[1] == pytest.approx(locked, abs=0.02)
    # Equal-chance steps, so the simulator should give the exact answers: 20,000 runs have a
    # standard error of 0.0014 at 4% and 0.0023 at 88%; the tolerances are about 5 of those.
    assert got[2] == pytest.approx(_exact_pass(95, 105), abs=0.007)
    assert got[3] == pytest.approx(_exact_pass(105, 95), abs=0.012)
