"""The website's main image must be what its caption says.

``docs/index.html`` draws simulated traders with no edge (between ``/* montecarlo:start */`` and
``/* montecarlo:end */``): each draws trades at random, with replacement, from the loaded results
after their average is taken off. This test runs the page's code in Node.js and checks the
strands, the count in the caption, and that many strands have the mean and spread that theory
gives a sum of independent draws. Skipped without Node.js.
"""

from __future__ import annotations

import itertools
import json
import math
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Any

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
PAGE = ROOT / "docs" / "index.html"
HARNESS = ROOT / "tests" / "site_montecarlo_harness.js"
NODE = shutil.which("node")

# Skewed, fat-tailed results with a small edge, like real trades: many small losses, some big wins.
RNG = np.random.default_rng(20261130)
VALUES = [round(float(x), 2) for x in RNG.gamma(0.6, 200, 120) - 105]


@pytest.fixture(scope="module")
def js() -> dict[str, Any]:
    if NODE is None:
        pytest.skip("Node.js is not installed")
    text = PAGE.read_text(encoding="utf-8")
    code = "".join(
        text[text.index(f"/* {name}:start */") : text.index(f"/* {name}:end */")]
        for name in ("prop", "montecarlo")
    )
    with tempfile.TemporaryDirectory() as tmp:
        script, data = Path(tmp) / "montecarlo.js", Path(tmp) / "input.json"
        script.write_text(code + HARNESS.read_text(encoding="utf-8"), encoding="utf-8")
        data.write_text(json.dumps({"values": VALUES}), encoding="utf-8")
        done = subprocess.run(
            [NODE, str(script), str(data)],
            capture_output=True,
            encoding="utf-8",
            check=True,
            timeout=120,
        )
    out: dict[str, Any] = json.loads(done.stdout)
    return out


def test_every_step_is_one_of_the_trades_less_their_average(js: dict[str, Any]) -> None:
    steps = np.array(VALUES) - np.mean(VALUES)
    for path in js["paths"]:
        assert path[0] == 0
        assert len(path) == len(VALUES) + 1
        for a, b in itertools.pairwise(path):
            # Adding up 120 steps of a few hundred loses at most about 1e-10.
            assert float(np.min(np.abs(steps - (b - a)))) < 1e-9


def test_the_caption_counts_the_strands_it_beat(js: dict[str, Any]) -> None:
    assert js["total"] == pytest.approx(sum(VALUES), abs=1e-9)
    assert js["beaten"] == sum(end < js["total"] for end in js["ends"])


def test_a_seed_always_draws_the_same_strands(js: dict[str, Any]) -> None:
    assert js["same"]
    assert js["other"]


def test_many_strands_have_no_edge_and_the_trades_own_spread(js: dict[str, Any]) -> None:
    # A strand is a sum of n independent draws from the centred trades: mean 0, standard deviation
    # sd * sqrt(n) with sd taken over the n trades themselves (ddof = 0).
    ends = np.array(js["manyEnds"])
    spread = float(np.std(VALUES)) * math.sqrt(len(VALUES))
    # 20,000 strands: the mean's standard error is spread / sqrt(20000); five of those.
    assert abs(float(ends.mean())) < 5 * spread / math.sqrt(len(ends))
    # The standard deviation's is about 0.5%; 2.5% allows five of those.
    assert float(ends.std()) == pytest.approx(spread, rel=0.025)


def test_share_beaten_agrees_with_an_independent_bootstrap(js: dict[str, Any]) -> None:
    centred = np.array(VALUES) - np.mean(VALUES)
    draws = RNG.choice(centred, size=(20000, len(VALUES))).sum(axis=1)
    want = float(np.mean(draws < sum(VALUES)))
    # Two estimates from 20,000 strands each differ by a standard error of at most 0.5 points;
    # 2 points allows four of those.
    assert js["manyBeaten"] / 20000 == pytest.approx(want, abs=0.02)
