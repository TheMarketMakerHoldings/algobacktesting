"""The setups box must show the number of setups the check counted.

The check counts a whole number of setups from 1 to 10,000, but the box once kept showing
what was typed: "0" or "-5" next to results worked out for 1 setup, "2.5" next to results for
3. This test runs the page's ``countedSetups`` (between ``/* setups:start */`` and
``/* setups:end */``) in Node.js, and checks the page counts with it and writes the counted
number back into the box when the visitor leaves it. Skipped without Node.js.
"""

from __future__ import annotations

import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
PAGE = ROOT / "docs" / "index.html"
NODE = shutil.which("node")

# (what is in the box, setups counted)
CASES: list[tuple[str, int]] = [
    ("5", 5),
    ("1", 1),
    ("10000", 10000),
    ("", 1),  # an emptied box
    ("0", 1),
    ("-5", 1),
    ("0.4", 1),
    ("2.5", 3),
    ("2.4", 2),
    ("10001", 10000),
    ("1e9", 10000),
    ("abc", 1),
]


@pytest.fixture(scope="module")
def counted(tmp_path_factory: pytest.TempPathFactory) -> list[int]:
    if NODE is None:
        pytest.skip("Node.js is not installed")
    text = PAGE.read_text(encoding="utf-8")
    code = text[text.index("/* setups:start */") : text.index("/* setups:end */")]
    raws = json.dumps([c[0] for c in CASES])
    script = tmp_path_factory.mktemp("setups") / "setups.js"
    script.write_text(
        code + f"console.log(JSON.stringify({raws}.map(countedSetups)));", encoding="utf-8"
    )
    done = subprocess.run(
        [NODE, str(script)], capture_output=True, encoding="utf-8", check=True, timeout=120
    )
    out: list[int] = json.loads(done.stdout)
    return out


@pytest.mark.parametrize("case", range(len(CASES)), ids=[repr(c[0]) for c in CASES])
def test_setups_counted_from_the_box(counted: list[int], case: int) -> None:
    assert counted[case] == CASES[case][1]


def test_the_page_counts_with_it_and_shows_what_it_counted() -> None:
    text = PAGE.read_text(encoding="utf-8")
    assert 'function setups() { return countedSetups($("in-setups").value); }' in text
    listener = re.search(
        r'\$\("in-setups"\)\.addEventListener\("change", function \(\) \{(.*?)\}\);', text, re.S
    )
    assert listener is not None
    assert "this.value = n" in listener.group(1)
    assert "String(setups())" in listener.group(1)
