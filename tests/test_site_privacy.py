"""The website must not be able to send a visitor's data anywhere, and must be findable.

``docs/index.html`` reads trade and bar files in the browser. These checks keep that promise
enforceable: the page carries a Content-Security-Policy that only allows network requests to
the site itself, and it loads no scripts, styles, fonts or images from other sites.
"""

from __future__ import annotations

import json
import re
import shutil
import subprocess
from datetime import date
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
HTML = (ROOT / "docs" / "index.html").read_text(encoding="utf-8")
SITE = "https://algobacktesting.com/"


def _csp() -> dict[str, str]:
    match = re.search(r'http-equiv="Content-Security-Policy" content="([^"]+)"', HTML)
    assert match, "the page must carry a Content-Security-Policy"
    rules = {}
    for part in match.group(1).split(";"):
        name, _, value = part.strip().partition(" ")
        rules[name] = value
    return rules


def test_page_can_only_talk_to_itself() -> None:
    csp = _csp()
    assert csp["default-src"] == "'none'"
    assert csp["connect-src"] == "'self'"  # fetch and XHR: this site only
    assert csp["img-src"] == "'self' data:"  # no tracking pixels or image beacons
    assert csp["form-action"] == "'none'"  # no form can post anywhere
    assert csp["base-uri"] == "'none'"
    assert "http" not in " ".join(csp.values())  # no outside host allowed anywhere


def test_nothing_is_loaded_from_other_sites() -> None:
    loaded = re.findall(r"<(?:script|link|img|iframe|source|video|audio)\b[^>]*>", HTML)
    for tag in loaded:
        if re.search(r'rel="canonical"', tag):
            continue  # names the page's own address; the browser fetches nothing
        assert not re.search(r'(?:src|href)="(?:https?:)?//', tag), tag
    assert "fonts.googleapis" not in HTML
    assert "<iframe" not in HTML


def test_only_saved_strategies_are_kept() -> None:
    # The page keeps nothing about a visitor except the strategies they choose to save, in
    # their own browser under one key: no cookies and no other storage.
    for name in ("document.cookie", "sessionStorage", "indexedDB", "navigator.sendBeacon"):
        assert name not in HTML, name
    uses = set(re.findall(r"localStorage\.(\w+)\(([^,)]*)", HTML))
    assert uses == {("getItem", "SAVED_KEY"), ("setItem", "SAVED_KEY"), ("removeItem", "SAVED_KEY")}


def test_findable_by_search_engines() -> None:
    robots = (ROOT / "docs" / "robots.txt").read_text(encoding="utf-8")
    assert "Disallow: /\n" not in robots
    assert f"Sitemap: {SITE}sitemap.xml" in robots
    sitemap = (ROOT / "docs" / "sitemap.xml").read_text(encoding="utf-8")
    assert f"<loc>{SITE}</loc>" in sitemap
    assert f'<link rel="canonical" href="{SITE}">' in HTML
    description = re.search(r'<meta name="description" content="([^"]+)"', HTML)
    assert description
    assert 70 <= len(description.group(1)) <= 300
    data = re.search(r'<script type="application/ld\+json">(.*?)</script>', HTML, re.DOTALL)
    assert data
    info = json.loads(data.group(1))
    assert info["url"] == SITE
    assert info["author"]["name"] == "Daniel Heidary"
    assert (ROOT / "docs" / "CNAME").read_text(encoding="utf-8").strip() == "algobacktesting.com"


# Words in the structured description that name each tool in the side menu, by its section id.
TOOL_WORDS = {
    "check": "Deflated Sharpe Ratio",
    "prop": "prop-firm evaluation",
    "timing": "hour and weekday",
    "compare": "compares two strategies",
    "monitor": "edge that has faded",
    "audit": "strategy audit",
    "lab": "stop sizes",
    "builder": "entry rules",
}


def test_structured_description_names_every_tool() -> None:
    # Search engines read this description: a tool added to the menu must be named in it too.
    data = re.search(r'<script type="application/ld\+json">(.*?)</script>', HTML, re.DOTALL)
    assert data
    description = json.loads(data.group(1))["description"]
    nav = re.search(r'<nav aria-label="Site">(.*?)</nav>', HTML, re.DOTALL)
    assert nav
    links = re.findall(r'<li><a href="#(\w+)">', nav.group(1))
    tools = links[: links.index("how")]  # the "Tools" group comes before "Learn"
    assert set(tools) == set(TOOL_WORDS), tools
    for tool in tools:
        assert TOOL_WORDS[tool] in description, tool


def _sitemap_entries() -> list[tuple[str, str]]:
    sitemap = (ROOT / "docs" / "sitemap.xml").read_text(encoding="utf-8")
    return re.findall(r"<loc>([^<]+)</loc>\s*<lastmod>([^<]+)</lastmod>", sitemap)


def test_sitemap_dates_are_real_days() -> None:
    entries = _sitemap_entries()
    sitemap = (ROOT / "docs" / "sitemap.xml").read_text(encoding="utf-8")
    assert len(entries) == sitemap.count("<url>")
    for loc, lastmod in entries:
        assert loc.startswith(SITE), loc
        assert date.fromisoformat(lastmod) <= date.today(), (loc, lastmod)


def test_sitemap_dates_are_not_older_than_the_pages() -> None:
    # Search engines use lastmod to decide when to read a page again, so a page committed after
    # its sitemap date is read late. Needs the git history, which a shallow CI checkout lacks.
    git = shutil.which("git")
    if git is None:
        pytest.skip("git is not installed")
    shallow = subprocess.run(
        [git, "rev-parse", "--is-shallow-repository"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    if shallow.returncode != 0 or shallow.stdout.strip() != "false":
        pytest.skip("needs the full git history")
    for loc, lastmod in _sitemap_entries():
        page = loc.removeprefix(SITE) or "index.html"
        changed = subprocess.run(
            [git, "log", "-1", "--format=%cs", "--", f"docs/{page}"],
            cwd=ROOT,
            capture_output=True,
            text=True,
            check=True,
        ).stdout.strip()
        assert changed, f"docs/{page} is not in the repository"
        assert changed <= lastmod, f"{loc} changed on {changed}; its sitemap lastmod says {lastmod}"
