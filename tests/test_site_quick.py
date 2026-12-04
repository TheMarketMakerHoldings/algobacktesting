"""Every quick check the page shows must give a share link that opens again.

The quick check's form once accepted any win/loss ratio above zero and any number of trades
from 10 up, while a link's reader only took ratios from 0.1 to 20 and up to 100,000 trades.
A visitor who typed a ratio of 50 got a verdict and a Share button whose link the next person
saw as "damaged". Both now use the page's ``quickError`` (in the ``share`` block). This test
runs it, ``encodeShare`` and ``decodeShare`` in Node.js, and checks the form uses the same
function and the same limits. Skipped without Node.js.
"""

from __future__ import annotations

import json
import re
import shutil
import subprocess
from pathlib import Path
from typing import Any

import pytest

ROOT = Path(__file__).resolve().parents[1]
PAGE = ROOT / "docs" / "index.html"
NODE = shutil.which("node")

# (win rate %, win / loss, trades, accepted?)
CASES: list[tuple[float, float, float, bool]] = [
    (45, 1.5, 120, True),
    (1, 0.1, 10, True),  # every lower limit
    (99, 20, 100000, True),  # every upper limit
    (33.3, 2.25, 57, True),
    (45, 50, 120, False),  # the ratio that once gave a broken link
    (45, 20.5, 120, False),
    (45, 0.05, 120, False),
    (45, 0, 120, False),
    (45, 1.5, 100001, False),
    (45, 1.5, 1000000, False),
    (45, 1.5, 9, False),
    (45, 1.5, 10.5, False),
    (0.5, 1.5, 120, False),
    (99.5, 1.5, 120, False),
]


@pytest.fixture(scope="module")
def results(tmp_path_factory: pytest.TempPathFactory) -> list[dict[str, Any]]:
    if NODE is None:
        pytest.skip("Node.js is not installed")
    text = PAGE.read_text(encoding="utf-8")
    code = text[text.index("/* share:start */") : text.index("/* share:end */")]
    cases = json.dumps([list(c[:3]) for c in CASES])
    each = (
        "function (c) { var r = { kind: 'quick', winRatePct: c[0], rr: c[1],"
        " trades: c[2], setups: 5 }; return { error: quickError(c[0], c[1], c[2]),"
        " back: decodeShare('#' + encodeShare(r)) }; }"
    )
    script = tmp_path_factory.mktemp("quick") / "quick.js"
    script.write_text(code + f"console.log(JSON.stringify({cases}.map({each})));", encoding="utf-8")
    done = subprocess.run(
        [NODE, str(script)], capture_output=True, encoding="utf-8", check=True, timeout=120
    )
    out: list[dict[str, Any]] = json.loads(done.stdout)
    return out


@pytest.mark.parametrize("case", range(len(CASES)), ids=[str(c) for c in CASES])
def test_a_quick_check_is_shown_only_if_its_link_opens(
    results: list[dict[str, Any]], case: int
) -> None:
    w, rr, n, accepted = CASES[case]
    got = results[case]
    assert (got["error"] == "") is accepted
    if accepted:
        assert got["back"] == {"kind": "quick", "winRatePct": w, "rr": rr, "trades": n, "setups": 5}
    else:
        assert "error" in got["back"]  # the link reader refuses what the form refuses


def test_the_form_uses_the_same_check() -> None:
    text = PAGE.read_text(encoding="utf-8")
    body = text[text.index("function quickInput()") :]
    body = body[: body.index("\n  }\n")]
    assert "quickError(w, rr, n)" in body
    assert body.count("return { error") == 1


@pytest.mark.parametrize(
    ("field", "low", "high"),
    [("in-winrate", "1", "99"), ("in-rr", "0.1", "20"), ("in-trades", "10", "100000")],
)
def test_the_fields_show_the_same_limits(field: str, low: str, high: str) -> None:
    text = PAGE.read_text(encoding="utf-8")
    tag = re.search(rf'<input [^>]*id="{field}"[^>]*>', text)
    assert tag is not None
    assert f'min="{low}"' in tag.group(0)
    assert f'max="{high}"' in tag.group(0)
