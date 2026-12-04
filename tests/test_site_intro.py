"""The line under the check's headline must say what the numbers below are about.

It once said "Synthetic example loaded" after a visitor had loaded their own file. This test
runs the page's ``checkIntro`` (between ``/* intro:start */`` and ``/* intro:end */``) in
Node.js for each input mode. Skipped without Node.js.
"""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path
from typing import Any

import pytest

ROOT = Path(__file__).resolve().parents[1]
PAGE = ROOT / "docs" / "index.html"
NODE = shutil.which("node")

CASES: list[tuple[str, dict[str, Any] | None, str]] = [
    ("import", None, "Synthetic example loaded"),
    ("import", {"name": "Example", "example": True, "table": {}}, "Synthetic example loaded"),
    ("import", {"name": "mine.csv", "example": False, "table": {}}, "Your file is loaded"),
    ("import", {"name": "mine.csv", "example": False, "table": None}, "could not be used"),
    ("import", {"name": "big.csv", "error": "too big"}, "could not be used"),
    ("paste", None, "Paste the profit or loss"),
    ("quick", None, "quick estimate"),
    ("shared", None, "shared this result"),
    ("built", None, "strategy builder"),
]


@pytest.fixture(scope="module")
def intros(tmp_path_factory: pytest.TempPathFactory) -> list[str]:
    if NODE is None:
        pytest.skip("Node.js is not installed")
    text = PAGE.read_text(encoding="utf-8")
    code = text[text.index("/* intro:start */") : text.index("/* intro:end */")]
    cases = json.dumps([[mode, source] for mode, source, _ in CASES])
    script = tmp_path_factory.mktemp("intro") / "intro.js"
    each = "function (c) { return checkIntro(c[0], c[1]); }"
    run = f"console.log(JSON.stringify({cases}.map({each})));"
    script.write_text(code + run, encoding="utf-8")
    done = subprocess.run(
        [NODE, str(script)], capture_output=True, encoding="utf-8", check=True, timeout=120
    )
    out: list[str] = json.loads(done.stdout)
    return out


@pytest.mark.parametrize("case", range(len(CASES)), ids=[f"{c[0]}-{c[2]}" for c in CASES])
def test_intro_matches_what_is_loaded(intros: list[str], case: int) -> None:
    assert CASES[case][2] in intros[case]


def test_only_the_example_is_called_an_example(intros: list[str]) -> None:
    for (mode, source, _), line in zip(CASES, intros, strict=True):
        is_example = mode == "import" and (source is None or source.get("example"))
        assert ("example loaded" in line) == bool(is_example), (mode, source)
