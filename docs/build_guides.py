"""Write the website's guides, ``docs/guides/*.html``, from the text below.

Run ``python docs/build_guides.py`` after changing a guide. ``tests/test_site_guides.py`` checks
that the files on disk are up to date and that every number in them is right.
"""

from __future__ import annotations

from pathlib import Path

TARGET = Path(__file__).resolve().parent / "guides"
SITE = "https://algobacktesting.com/"

STYLE = """\
:root { color-scheme: dark; --ink: #f2f5fa; --ink-2: #a6b0c0; --line: #1f2530; --card: #0b0e14; --accent: #3d66ff; --link: #8fa9ff; --sans: system-ui, -apple-system, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif; --display: "Segoe UI Variable Display", "SF Pro Display", "Segoe UI", system-ui, sans-serif; }
* { box-sizing: border-box; }
body { margin: 0; background: #000; color: var(--ink-2); font: 400 17px/1.62 var(--sans); overflow-wrap: break-word; }
header { border-bottom: 1px solid var(--line); padding: 16px max(20px, env(safe-area-inset-left, 0px)); font: 700 18px/1.2 var(--display); }
header a { color: #fff; text-decoration: none; }
main { max-width: 760px; margin: 0 auto; padding: 44px 20px 72px; }
h1 { margin: 0 0 14px; color: var(--ink); font: 700 clamp(2rem, 6vw, 2.9rem)/1.1 var(--display); letter-spacing: -0.03em; }
h2 { margin: 40px 0 10px; color: var(--ink); font: 650 1.35rem/1.25 var(--display); letter-spacing: -0.01em; }
p, ul, ol { margin: 0 0 16px; }
strong { color: var(--ink); }
a { color: var(--link); }
a:hover { color: #fff; }
a:focus-visible { outline: 3px solid var(--accent); outline-offset: 2px; }
pre { margin: 0 0 18px; padding: 16px 18px; overflow-x: auto; border: 1px solid var(--line); border-radius: 12px; background: var(--card); color: var(--ink); font: 400 14.5px/1.6 ui-monospace, "Cascadia Mono", Consolas, monospace; }
.wide { overflow-x: auto; margin: 0 0 18px; }
table { width: 100%; border-collapse: collapse; font-variant-numeric: tabular-nums; }
th, td { padding: 9px 12px; border-bottom: 1px solid var(--line); text-align: right; white-space: nowrap; }
th:first-child, td:first-child { text-align: left; white-space: normal; }
thead th { color: var(--ink-2); font: 600 14px/1.4 var(--sans); }
tbody th, td { color: var(--ink); font-weight: 400; }
.go { display: inline-block; margin: 8px 0 4px; padding: 12px 24px; border-radius: 10px; background: var(--accent); color: #fff; font: 600 16px/1.2 var(--sans); text-decoration: none; }
.go:hover { background: #4a70ff; }
footer { border-top: 1px solid var(--line); padding: 22px 20px 40px; text-align: center; font-size: 15px; }
footer a { margin: 0 8px; }
@media (max-width: 600px) {
  th, td { padding: 9px 6px; font-size: 15px; line-height: 1.4; white-space: normal; }
  th:first-child, td:first-child { padding-left: 0; }
  th:last-child, td:last-child { padding-right: 0; }
}
@media print {
  @page { margin: 16mm; }
  :root { color-scheme: light; --ink: #111; --ink-2: #333; --line: #ccc; --card: #fff; --link: #111; }
  body { background: #fff; }
  header a { color: #111; }
  main { padding: 18px 0 0; max-width: none; }
  .go, footer { display: none; }
  tr { break-inside: avoid; }
}
"""

GUIDES: dict[str, dict[str, str]] = {
    "deflated-sharpe-ratio": {
        "title": "Deflated Sharpe Ratio: calculator and worked example",
        "short": "Deflated Sharpe Ratio",
        "description": "What the Deflated Sharpe Ratio measures, its formula, a worked example from the 2014 paper, and a free calculator that runs on your own trades in the browser.",
        "body": """
<h1>Deflated Sharpe Ratio</h1>
<p>The Deflated Sharpe Ratio (DSR) is the probability that a strategy's true Sharpe ratio is above what the best of everything you tried would be expected to show with no edge at all. It was published by David Bailey and Marcos L&oacute;pez de Prado in 2014.</p>

<h2>Why a Sharpe ratio alone is not enough</h2>
<p><strong>Selection.</strong> Test 100 ideas with no edge and the best one still looks good, because it was picked for looking good. The more you try, the higher the bar should be.</p>
<p><strong>Short and uneven records.</strong> A Sharpe ratio from 60 trades is far less certain than the same number from 600. Rare large losses (negative skew, fat tails) make it less certain still.</p>

<h2>The formula</h2>
<pre>SR0 = sqrt(V) &times; [ (1 &minus; g) &times; Z&#8315;&sup1;(1 &minus; 1/N) + g &times; Z&#8315;&sup1;(1 &minus; 1/(N e)) ]

DSR = Z[ (SR &minus; SR0) &times; sqrt(T &minus; 1) / sqrt(1 &minus; skew &times; SR + (kurt &minus; 1)/4 &times; SR&sup2;) ]</pre>
<p>SR is the Sharpe ratio per period (per trade or per day, never annualized), T the number of periods, N the number of independent tries, V the variance of the Sharpe ratios across those tries, g the Euler&ndash;Mascheroni constant (0.5772), and Z the Normal distribution. Kurtosis is the raw kind: 3 for a Normal distribution.</p>

<h2>Worked example</h2>
<p>The paper's strategy has an annualized Sharpe ratio of 2.5 over five years of daily returns (1,250 days), with skew &minus;3 and kurtosis 10. The annualized Sharpe ratios of the tries have a variance of 0.5. Nothing about the strategy changes down this table, only how many were tried:</p>
<div class="wide"><table>
<thead><tr><th scope="col">Strategies tried</th><th scope="col">Best expected with no edge (annual Sharpe)</th><th scope="col">Deflated Sharpe Ratio</th></tr></thead>
<tbody>
<tr><th scope="row">10</th><td>1.11</td><td>99.4%</td></tr>
<tr><th scope="row">46</th><td>1.59</td><td>95.1%</td></tr>
<tr><th scope="row">100</th><td>1.79</td><td>90.0%</td></tr>
<tr><th scope="row">1,000</th><td>2.30</td><td>64.0%</td></tr>
</tbody></table></div>
<p>At 46 tries it just reaches the usual 95% line. At 100 it doesn't, and at 1,000 the same record is weak evidence.</p>

<h2>Check your own trades</h2>
<p>The free check on this site works the Deflated Sharpe Ratio out from a trade file, after fees, and shows how many more trades it would take to reach 95%. The file is read in your browser and never uploaded.</p>
<p><a class="go" href="../#check">Check your trades</a></p>
<p>In Python:</p>
<pre>pip install algobacktesting

from algobacktesting import deannualize_sharpe, deflated_sharpe_ratio

deflated_sharpe_ratio(
    deannualize_sharpe(2.5, 250), 1250,
    n_trials=100, sharpe_variance=0.5 / 250, skew=-3, kurtosis=10,
)  # 0.9004</pre>

<h2>What it cannot tell you</h2>
<ul>
<li>It only corrects for the tries you count. Forgotten versions make it too generous.</li>
<li>It treats the tries as independent. Many near-copies of one idea count for fewer, so counting each one is strict.</li>
<li>It can't see look-ahead, unrealistic fills or missing fees in the backtest itself.</li>
<li>It describes the past. A real edge can stop working.</li>
</ul>
<p>Source: Bailey and L&oacute;pez de Prado (2014), <em>The Deflated Sharpe Ratio</em>, <a href="https://papers.ssrn.com/sol3/papers.cfm?abstract_id=2460551">SSRN 2460551</a>.</p>
""",
    },
    "backtest-overfitting": {
        "title": "Probability of Backtest Overfitting (PBO), explained",
        "short": "Probability of Backtest Overfitting",
        "description": "How the Probability of Backtest Overfitting (PBO) is measured with combinatorially symmetric cross-validation, what its numbers mean, and a free way to run it.",
        "body": """
<h1>Probability of Backtest Overfitting</h1>
<p>The Probability of Backtest Overfitting (PBO) asks one question about a search: when you pick the version that did best on the past, how often does it turn out to be no better than the middle of the pack on data it was not picked on? It was published by Bailey, Borwein, L&oacute;pez de Prado and Zhu.</p>

<h2>How it is measured</h2>
<ol>
<li>Put every version you tested in a table: one row per day, one column per version, each cell that day's result.</li>
<li>Cut the days, in order, into an even number of equal blocks, such as 16.</li>
<li>Take every way of choosing half of the blocks. With 16 blocks there are 12,870.</li>
<li>In each, find the best version on the chosen half, then see where it ranks on the other half.</li>
<li>PBO is the share of splits in which that version ranked no better than the middle.</li>
</ol>
<p>The method is called combinatorially symmetric cross-validation (CSCV). Both halves are the same size, and every block is used on both sides.</p>

<h2>What the number means</h2>
<p>Versions with no real difference between them give about 50%. Low is good: near 0%, the version that wins in one half keeps winning in the other. On a small number of versions, or few days, the result swings a lot, so one low number is not proof.</p>
<p>Three searches from this project's own demonstration, each over 200 strategies and about four years of daily returns (1,008 days):</p>
<div class="wide"><table>
<thead><tr><th scope="col">What was in the search</th><th scope="col">Best annual Sharpe</th><th scope="col">PBO</th></tr></thead>
<tbody>
<tr><th scope="row">200 strategies, no edge</th><td>1.69</td><td>27.5%</td></tr>
<tr><th scope="row">one modest real edge added</th><td>1.69</td><td>27.4%</td></tr>
<tr><th scope="row">one strong real edge added</th><td>2.22</td><td>8.2%</td></tr>
</tbody></table></div>
<p>The first two searches gave the same winner: a strategy made of noise, with a Sharpe ratio of 1.69. The modest real edge was in the second search, and the search did not find it.</p>

<h2>Run it on your own versions</h2>
<p>The strategy builder on this site tests a rule you write in plain words on your own price bars. Once you've tested two or more versions it shows their PBO, worked out in your browser.</p>
<p><a class="go" href="../#builder">Open the strategy builder</a></p>
<p>In Python, with one column per version:</p>
<pre>pip install algobacktesting

from algobacktesting import probability_of_backtest_overfitting

result = probability_of_backtest_overfitting(daily_results, n_partitions=16)
result.pbo</pre>

<h2>What it cannot tell you</h2>
<ul>
<li>It judges the act of choosing, not one strategy. A single version has no PBO.</li>
<li>It needs every version you tried, the bad ones too. Leaving them out hides the search.</li>
<li>A low PBO says the choice holds up, not that it makes money: the best of a bad set can be consistently the least bad.</li>
<li>It can't see look-ahead, unrealistic fills or missing fees.</li>
</ul>
<p>Source: Bailey, Borwein, L&oacute;pez de Prado and Zhu, <em>The Probability of Backtest Overfitting</em>, <a href="https://papers.ssrn.com/sol3/papers.cfm?abstract_id=2326253">SSRN 2326253</a>.</p>
""",
    },
    "prop-firm-evaluation-odds": {
        "title": "What are the odds of passing a prop firm evaluation?",
        "short": "Prop evaluation odds",
        "description": "The exact odds of passing a prop firm evaluation with no edge, how a trailing drawdown and fees change them, and a free simulator for your own trades and rules.",
        "body": """
<h1>What are the odds of passing a prop firm evaluation?</h1>
<p>An evaluation ends in one of two ways: the account reaches its profit target, or it hits its loss limit first. For a trader with no edge at all, those odds can be worked out exactly. They are higher than most people expect, and that is why one pass is weak evidence of skill.</p>

<h2>With no edge and no fees</h2>
<p>Take a $3,000 target and a $2,000 loss limit, and small trades that win and lose equally often.</p>
<div class="wide"><table>
<thead><tr><th scope="col">How the loss limit works</th><th scope="col">Odds of passing</th><th scope="col">Where it comes from</th></tr></thead>
<tbody>
<tr><th scope="row">Fixed at $2,000 below the start</th><td>40.0%</td><td>2,000 / (2,000 + 3,000)</td></tr>
<tr><th scope="row">Trails the highest balance, then stops at the starting balance</th><td>24.5%</td><td>e&#8315;&sup1; &times; 2,000 / 3,000</td></tr>
<tr><th scope="row">Trails the highest balance all the way</th><td>22.3%</td><td>e to the power &minus;3,000 / 2,000</td></tr>
</tbody></table></div>
<p>With the second rule, three separate attempts pass at least once 57% of the time. Nothing about the trader changed.</p>

<h2>Fees decide more than most rules</h2>
<p>Now make each trade a $100 win or a $100 loss, half and half, and charge $5 a trade. The odds on the fixed limit fall from 40% to about 4%. Each trade gives up only 5% of its size, but an evaluation takes hundreds of them, and the fee is paid every time.</p>
<p>It works the other way too. An average gain of $5 a trade after fees, on the same $100 swings, passes the fixed limit roughly 85% of the time. Small differences per trade are what an evaluation measures.</p>

<h2>Your own odds</h2>
<p>The simulator on this site takes the trades from your own file, after fees, draws them in random order 5,000 times under the target, loss limit and daily limit you enter, and shows how often you would pass. It also shows the odds for the same trades with the average taken off, so you can see how much of it is edge.</p>
<p><a class="go" href="../#prop">Open the simulator</a></p>

<h2>What this leaves out</h2>
<ul>
<li>Rules differ between firms and change. Enter the ones on your own account.</li>
<li>Random order assumes your trades don't come in streaks beyond chance. If yours do, your real swings are larger than these and the odds differ.</li>
<li>The odds assume you keep trading the way the file shows. Trading smaller near the limit, or larger near the target, changes them.</li>
<li>Passing is not being paid. Payout rules come after it.</li>
</ul>
<p>The fixed-limit odds are the classic gambler's ruin result. The trailing ones use the fact that the highest point a driftless path reaches before falling by D is exponentially distributed with mean D. The simulator is checked against both.</p>
""",
    },
}


def page(slug: str) -> str:
    """Return one guide as a complete HTML page."""
    g = GUIDES[slug]
    url = f"{SITE}guides/{slug}.html"
    others = " ".join(
        f'<a href="{other}.html">{GUIDES[other]["short"]}</a>' for other in GUIDES if other != slug
    )
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; img-src 'self' data:; base-uri 'none'; form-action 'none'">
<meta name="referrer" content="no-referrer">
<title>{g["title"]} · algobacktesting</title>
<meta name="description" content="{g["description"]}">
<link rel="canonical" href="{url}">
<meta name="theme-color" content="#000000">
<meta property="og:type" content="article">
<meta property="og:site_name" content="algobacktesting">
<meta property="og:url" content="{url}">
<meta property="og:title" content="{g["title"]}">
<meta property="og:description" content="{g["description"]}">
<meta property="og:image" content="{SITE}social-card.png">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="../favicon.svg" type="image/svg+xml">
<link rel="icon" href="../favicon-96.png" sizes="96x96" type="image/png">
<link rel="apple-touch-icon" href="../apple-touch-icon.png">
<style>
{STYLE}</style>
</head>
<body>
<header><a href="../">algobacktesting</a></header>
<main>
{g["body"].strip()}
</main>
<footer><a href="../">The free check</a> {others}</footer>
</body>
</html>
"""


def main() -> None:
    """Write every guide."""
    TARGET.mkdir(exist_ok=True)
    for slug in GUIDES:
        (TARGET / f"{slug}.html").write_bytes(page(slug).encode("utf-8"))
        print(f"wrote guides/{slug}.html")


if __name__ == "__main__":
    main()
