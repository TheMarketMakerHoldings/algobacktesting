"""The whole page script must parse.

The other site tests run the page's marked blocks one at a time. The rest of the script (the
part that fills the page in) is not run by any of them, so one stray quote there would leave
every visitor with an empty page while the suite stayed green. Node.js reads the full script
here without running it. Skipped without Node.js.
"""

from __future__ import annotations

import re
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
NODE = shutil.which("node")


@pytest.mark.parametrize("name", ["index.html", "404.html"])
def test_page_scripts_parse(name: str, tmp_path: Path) -> None:
    if NODE is None:
        pytest.skip("Node.js is not installed")
    html = (ROOT / "docs" / name).read_text(encoding="utf-8")
    scripts = re.findall(r"<script>(.*?)</script>", html, re.DOTALL)
    assert scripts or name != "index.html", "index.html must carry its script"
    for number, code in enumerate(scripts):
        path = tmp_path / f"script{number}.js"
        path.write_text(code, encoding="utf-8")
        done = subprocess.run([NODE, "--check", str(path)], capture_output=True, encoding="utf-8")
        assert done.returncode == 0, f"{name}, script {number}: {done.stderr[:600]}"


def test_every_id_the_script_uses_exists() -> None:
    html = (ROOT / "docs" / "index.html").read_text(encoding="utf-8")
    used = set(re.findall(r"\$\(\"([a-z][\w-]*)\"\)", html))
    present = set(re.findall(r"\bid=\"([^\"]+)\"", html))
    assert used, "the script looks elements up by id"
    assert used <= present, f"missing from the page: {sorted(used - present)}"


def test_no_quoted_string_looks_like_a_page_address() -> None:
    # Google reads quoted strings in a page's script that start with a slash as links, and reports
    # the ones that are not pages (it found "/MESU26:XCME" in a comment and called it a 404).
    html = (ROOT / "docs" / "index.html").read_text(encoding="utf-8")
    script = html[html.index("<script>") :]
    found = re.findall(r"[\"'](/[A-Za-z0-9][^\"'\s<>]*)[\"']", script)
    assert found == [], f"quoted strings that look like addresses: {found}"


def test_only_dollars_are_rounded_to_whole_units() -> None:
    # A pasted record in R that made +2.4 once read "+2" under the main image, and an edge monitor
    # line at -5.6 R read "-6": totals were always shown whole. Only dollars may be (the lab's
    # `unit` is dollars too); every other unit goes through moneyTotal, whose rule (auditDigits,
    # tested in test_site_audit.py) keeps the decimals of R and points and rounds only money.
    html = (ROOT / "docs" / "index.html").read_text(encoding="utf-8")
    script = html[html.index("<script>") :]
    units = re.findall(r"\bmoney\([^;]*?,\s*([\w.\"$]+)\s*,\s*0\s*[,)]", script)
    assert units, "some amounts are dollars shown whole"
    assert 'var unit = "$"' in script
    assert [u for u in units if u not in ('"$"', "unit")] == []
    helper = "function moneyTotal(v, unit, digits, signed) { return money(v, unit, auditDigits("
    assert helper + "unit, digits), signed); }" in script
    # The net result in the bar across the top picks its decimals by its own rule (R gets one).
    assert "moneyTotal(s.stats.mean * s.trades, s.unit, s.digits, true)" in script
