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
