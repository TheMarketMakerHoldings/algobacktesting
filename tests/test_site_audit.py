"""The website's strategy audit must report what the trades say, and nothing else.

``docs/index.html`` builds an audit from a list of trades (between ``/* audit:start */`` and
``/* audit:end */``). It adds no statistics of its own, so this test checks that it passes the
right inputs to the page's checked functions, and that each of its findings appears exactly
when the trades call for it. Skipped without Node.js.
"""

from __future__ import annotations

import datetime as dt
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
NODE = shutil.which("node")
RNG = np.random.default_rng(4)

HARNESS = """
const input = JSON.parse(require("fs").readFileSync(process.argv[2], "utf8"));
const plain = x => (typeof x === "number" && !Number.isFinite(x) ? null : x);
if (input.subjects) {
  console.log(JSON.stringify({
    subjects: input.subjects.map(c => auditSubject(c[0], c[1])),
    digits: input.digits.map(c => auditDigits(c[0], c[1])),
  }));
  process.exit(0);
}
if (input.grades) {
  console.log(JSON.stringify(input.grades.map(g => auditGrade(g[0], g[1]))));
  process.exit(0);
}
console.log(JSON.stringify(input.map(function (c) {
  const r = auditReport(c.values, c.times, c.opts);
  const st = statsFromTrades(c.values);
  return {
    report: JSON.parse(JSON.stringify(r, (k, v) => plain(v))),
    direct: r.sensitivity.map(s => [
      plain(edgeProbability(st, c.values.length, s.tries)),
      plain(tradesNeeded(st, s.tries, 0.95)),
    ]),
    monitor: c.opts.liveFrom >= 30
      ? edgeMonitor(c.values.slice(0, c.opts.liveFrom), c.values.slice(c.opts.liveFrom), 0.05)
          .verdict
      : null
  };
})));
"""


def stamps(n: int, start: str = "2024-01-02", step_days: float = 1.0) -> list[float]:
    t0 = dt.datetime.fromisoformat(start).replace(tzinfo=dt.UTC).timestamp() * 1000
    return [t0 + i * step_days * 86_400_000 + 15 * 3_600_000 for i in range(n)]


def edge(n: int, mean: float, sd: float = 100.0) -> list[float]:
    return [float(x) for x in np.round(RNG.normal(mean, sd, n), 2)]


CASES: dict[str, dict[str, Any]] = {
    "plain": {"values": edge(300, 20), "times": stamps(300), "opts": {"tries": 0, "liveFrom": -1}},
    "stated": {
        "values": edge(300, 20),
        "times": stamps(300),
        "opts": {"tries": 12, "liveFrom": -1},
    },
    "losing": {
        "values": edge(150, -15),
        "times": stamps(150),
        "opts": {"tries": 3, "liveFrom": -1},
    },
    # Steady small losses and a few huge wins: the profit rests on the top 5%.
    "outliers": {
        "values": [-10.0] * 190 + [400.0] * 10,
        "times": stamps(200),
        "opts": {"tries": 1, "liveFrom": -1},
    },
    # Three years: 2024 wins big, the others lose more together than 2024 made overall.
    "one year": {
        "values": [60.0] * 250 + [-20.0] * 250 + [-25.0] * 250,
        "times": stamps(750, "2024-01-01", 365 / 250),
        "opts": {"tries": 1, "liveFrom": -1},
    },
    "fading": {
        "values": edge(200, 40) + edge(200, -20),
        "times": stamps(400),
        "opts": {"tries": 1, "liveFrom": -1},
    },
    "live faded": {
        "values": edge(300, 30) + edge(200, -60),
        "times": stamps(500),
        "opts": {"tries": 1, "liveFrom": 300},
    },
    # A live date the monitor cannot judge must say so, not drop the section silently.
    "live too early": {
        "values": edge(200, 20),
        "times": stamps(200),
        "opts": {"tries": 1, "liveFrom": 10},
    },
    "live after the end": {
        "values": edge(200, 20),
        "times": stamps(200),
        "opts": {"tries": 1, "liveFrom": 200},
    },
    "live after no losses": {
        "values": [10.0, 30.0] * 50 + edge(100, 20),
        "times": stamps(200),
        "opts": {"tries": 1, "liveFrom": 100},
    },
    "no times": {"values": edge(60, 20), "times": [], "opts": {"tries": 1, "liveFrom": -1}},
    "few": {"values": edge(40, 20), "times": stamps(40), "opts": {"tries": 1, "liveFrom": -1}},
}


@pytest.fixture(scope="module")
def page() -> dict[str, Any]:
    if NODE is None:
        pytest.skip("Node.js is not installed")
    text = PAGE.read_text(encoding="utf-8")
    code = "".join(
        text[text.index(f"/* {name}:start */") : text.index(f"/* {name}:end */")]
        for name in ("stats", "csv", "compare", "monitor", "audit")
    )
    with tempfile.TemporaryDirectory() as folder:
        script, data = Path(folder) / "run.js", Path(folder) / "in.json"
        script.write_text(code + HARNESS, encoding="utf-8")
        data.write_text(json.dumps(list(CASES.values())), encoding="utf-8")
        done = subprocess.run(
            [NODE, str(script), str(data)],
            capture_output=True,
            encoding="utf-8",
            check=True,
            timeout=120,
        )
    return dict(zip(CASES, json.loads(done.stdout), strict=True))


def flags(result: dict[str, Any]) -> list[str]:
    return [f["level"] + ": " + f["text"] for f in result["report"]["flags"]]


def test_the_table_is_the_checked_functions(page: dict[str, Any]) -> None:
    for name, got in page.items():
        rows = got["report"]["sensitivity"]
        assert [[r["probability"], r["needed"]] for r in rows] == got["direct"], name
    tries = [r["tries"] for r in page["stated"]["report"]["sensitivity"]]
    assert tries == [1, 5, 12, 20, 100]
    probs = [r["probability"] for r in page["plain"]["report"]["sensitivity"]]
    assert probs == sorted(probs, reverse=True)


def test_the_record(page: dict[str, Any]) -> None:
    case, report = CASES["outliers"], page["outliers"]["report"]
    v = case["values"]
    assert report["n"] == 200
    assert report["summary"]["total"] == pytest.approx(sum(v))
    best = sorted(v, reverse=True)[:10]
    assert report["top"] == {
        "count": 10,
        "sum": pytest.approx(sum(best)),
        "without": pytest.approx(sum(v) - sum(best)),
    }


def test_years_are_counted(page: dict[str, Any]) -> None:
    case, report = CASES["one year"], page["one year"]["report"]
    want: dict[int, list[float]] = {}
    for t, v in zip(case["times"], case["values"], strict=True):
        want.setdefault(dt.datetime.fromtimestamp(t / 1000, dt.UTC).year, []).append(v)
    got = {y["year"]: (y["n"], y["total"]) for y in report["years"]}
    assert got == {y: (len(v), pytest.approx(sum(v))) for y, v in want.items()}


def test_each_finding_appears_when_it_should(page: dict[str, Any]) -> None:
    assert any("lose money on average" in f for f in flags(page["losing"]))
    assert any(f.startswith("warn: Without its best 10 trades") for f in flags(page["outliers"]))
    one_year = flags(page["one year"])
    assert sum(CASES["one year"]["values"]) > 0
    assert any(f.startswith("warn: 2024 made more than the whole record") for f in one_year)
    assert any(f.startswith("warn: The newer half") for f in flags(page["fading"]))
    assert any("faded line" in f for f in flags(page["live faded"]))
    assert any("Fewer than 100 trades" in f for f in flags(page["few"]))
    assert any("unknown" in f for f in flags(page["plain"]))
    assert not any("unknown" in f for f in flags(page["stated"]))
    # A steady record raises only the note about unknown tries.
    assert flags(page["plain"]) == [
        "note: The number of versions tried is unknown, so the table shows several."
    ]


def test_the_live_part_is_the_edge_monitor(page: dict[str, Any]) -> None:
    got = page["live faded"]
    assert got["report"]["monitor"]["verdict"] == got["monitor"] == "faded"
    assert page["plain"]["report"]["monitor"] is None


def test_without_times_there_are_no_years_or_halves(page: dict[str, Any]) -> None:
    report = page["no times"]["report"]
    assert (report["dated"], report["years"], report["halves"]) == (False, [], None)


def test_the_grade_scale() -> None:
    if NODE is None:
        pytest.skip("Node.js is not installed")
    text = PAGE.read_text(encoding="utf-8")
    code = "".join(
        text[text.index(f"/* {name}:start */") : text.index(f"/* {name}:end */")]
        for name in ("stats", "csv", "compare", "monitor", "audit")
    )
    grades = [
        [0.99, 1],
        [0.95, 1],
        [0.9499, 1],
        [0.8, 1],
        [0.5, 1],
        [0.2, 1],
        [0.1999, 1],
        [0.99, -1],
        [0.99, 0],
    ]
    with tempfile.TemporaryDirectory() as folder:
        script, data = Path(folder) / "run.js", Path(folder) / "in.json"
        script.write_text(code + HARNESS, encoding="utf-8")
        data.write_text(json.dumps({"grades": grades}), encoding="utf-8")
        done = subprocess.run(
            [NODE, str(script), str(data)],
            capture_output=True,
            encoding="utf-8",
            check=True,
            timeout=120,
        )
    got = [g["letter"] for g in json.loads(done.stdout)]
    assert got == ["A", "A", "B", "B", "C", "D", "F", "F", "F"]


def test_a_live_date_it_cannot_judge_is_named(page: dict[str, Any]) -> None:
    def live(name: str) -> list[str]:
        return [f for f in flags(page[name]) if "live part is not judged" in f]

    assert live("live too early") == [
        "note: The live part is not judged: fewer than 30 trades come before the live date."
    ]
    assert live("live after the end") == [
        "note: The live part is not judged: no trades are on or after the live date."
    ]
    assert page["live after no losses"]["monitor"] == "nolosses"
    assert live("live after no losses") == [
        "note: The live part is not judged: the earlier trades never lost,"
        " so they set no loss line."
    ]
    assert live("live faded") == []
    assert live("plain") == []


def run_subjects(subjects: list[Any], digits: list[Any]) -> dict[str, Any]:
    if NODE is None:
        pytest.skip("Node.js is not installed")
    text = PAGE.read_text(encoding="utf-8")
    code = text[text.index("/* audit:start */") : text.index("/* audit:end */")]
    with tempfile.TemporaryDirectory() as folder:
        script, data = Path(folder) / "run.js", Path(folder) / "in.json"
        script.write_text(code + HARNESS, encoding="utf-8")
        data.write_text(json.dumps({"subjects": subjects, "digits": digits}), encoding="utf-8")
        done = subprocess.run(
            [NODE, str(script), str(data)],
            capture_output=True,
            encoding="utf-8",
            check=True,
            timeout=120,
        )
    out: dict[str, Any] = json.loads(done.stdout)
    return out


def test_the_sheet_names_what_it_is_about() -> None:
    # Pasted or built trades once carried the loaded file's name and fingerprint.
    mine = {"name": "mine.csv", "example": False}
    example = {"name": "Example", "example": True}
    got = run_subjects(
        [
            ["import", mine],
            ["import", example],
            ["import", None],
            ["paste", mine],
            ["built", mine],
            ["built", example],
        ],
        [],
    )["subjects"]
    assert got == [
        {"title": "mine.csv", "file": True},
        {"title": "The example file", "file": True},
        {"title": "The example file", "file": False},
        {"title": "Pasted trades", "file": False},
        {"title": "Trades from the strategy builder", "file": False},
        {"title": "Trades from the strategy builder", "file": False},
    ]


def test_small_units_keep_their_decimals() -> None:
    # Pasted points or returns were once rounded to whole units: 0.4 showed as 0.
    # Euros, pounds and yen are money too, shown whole like dollars.
    units = [["$", 2], ["", 2], ["", 0], ["R", 2], ["\u20ac", 2], ["\u00a3", 2], ["\u00a5", 2]]
    got = run_subjects([], units)
    assert got["digits"] == [0, 2, 0, 2, 0, 0, 0]


def test_the_page_wires_the_sheet_to_these_rules() -> None:
    text = PAGE.read_text(encoding="utf-8")
    sheet = text[text.index("function makeAudit()") : text.index("function runCompare()")]
    assert "auditSubject(mode, source)" in sheet
    assert "auditFingerprint(subject.file && source.text" in sheet
    assert "auditDigits(u, view.digits)" in sheet
    assert "d == null ? 0" not in sheet
    # When the trades stop being usable, an old report must not stay on screen.
    update = text[text.index("  function update() {") : text.index("/* ---------- charts")]
    error_branch = update[update.index("if (s.error) {") : update.index("s.setups = n;")]
    assert '$("audit-report").hidden = true;' in error_branch
    assert "Versions tried, this one included" in text
    assert '" trades"],' not in sheet  # "1 trades"
