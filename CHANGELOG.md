# Changelog

All notable changes are listed here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and versions follow
[Semantic Versioning](https://semver.org/).

## [Unreleased]

### Added

- Website: a strategy audit. One fixed, printable report on a list of trades: the probability the edge
  is real for 1, 5, 20 and 100 versions tried (and the number stated), the record without its best 5% of
  trades, year by year, older half against newer half, the live part against the edge monitor's lines,
  and plain findings. It adds no statistics of its own; `tests/test_site_audit.py` checks it uses the
  checked functions and raises each finding exactly when the trades call for it. The report carries
  the file's SHA-256 fingerprint.
- Website: an edge monitor. It sets the trades since going live against two loss lines the old record
  implies, one taking it as exact and one allowing for its uncertainty, both valid however long
  they are watched, next to the one-moment curve of Bailey and Lopez de Prado (SSRN 2201302).
  `tests/test_site_monitor.py` checks it against the paper's printed numbers, the exact
  gambler's-ruin answer, a separate Python version and simulated error rates.
  `docs/explainers/05-edge-monitor.md` has the proof.

### Changed

- Website: the page title starts with the name, so a browser tab shows it.
- Website: the description search engines read (structured data) names all eight tools; it left out
  compare, best hours, the strategy builder and the strategy audit. A test keeps it in step with the menu.

### Fixed

- Website: the strategy builder now reads "Opening range breakout at 10:00" as a range starting at
  10:00 (it kept 09:30), and reads exits written in several words or as noon, such as "close all
  positions at 11:00" or "out by noon". Before, those were dropped and every trade was held to the end
  of the day. In each case the page had listed the default it used, but not the time written.
- Guide on prop-firm evaluation odds: a $5-a-trade edge on $100 swings passes a $3,000 target before a
  $2,000 fixed loss limit about 88% of the time, not "roughly 85%". The test now works out the exact
  answer for $5 steps and holds the page's simulator to it within about five standard errors.
- Website: totals, loss lines and drawdowns were always rounded to whole units, so trades in R or
  points lost their meaning: a record that made +2.4 R read "+2" under the main image, and an edge
  monitor line at -5.6 R read "-6". Only money (dollars, euros, pounds, yen) is shown whole now; R,
  points and unlabelled numbers keep the check's decimals (main image, top bar, chart hover, edge
  monitor, Compare, best hours, saved strategies). The strategy audit used the same rule but showed
  euro, pound and yen files with cents; they are whole now too. `tests/test_site_script.py`,
  `tests/test_site_audit.py`.
- Website, prop challenge: with no day limit set, evaluations the simulator stopped at its 20,000-trade
  cap were reported as "still going when the days ran out". The page now says which happened: the day
  limit ran out, or the run reached 20,000 trades with neither the target nor a loss limit reached
  (common when the trades are in points or R and the rules are in dollars). `tests/test_site_prop.py`.
- `purged_kfold` and `combinatorial_purged_cv` ran 2.5 folds (or groups) as 2 without a word. A count
  with a fractional part now raises `ValueError`, and a boolean or a non-number raises `TypeError`.
  Whole floats such as `4.0` still work, and `probability_of_backtest_overfitting` now accepts them
  too instead of failing with an unclear `TypeError`.
- Website: the "How many setups did you try?" box kept showing "0", "-5" or "2.5" while the check
  counted 1 or 3 setups. Leaving the box now shows the number counted. `tests/test_site_setups.py`.
- Website, strategy audit: pasted or built trades were titled and fingerprinted as the file still
  loaded; points and returns were rounded to whole units (a 0.4 loss showed as 0); an old report
  stayed on screen after the trades stopped being usable; a live date it could not judge was dropped
  without a word; the versions field now says it counts this version too.
- Website: the quick check accepted a win ÷ loss ratio above 20 or more than 100,000 trades,
  the limits its fields show, and then offered a share link that opened as "damaged". The form
  and the link reader now use one check, so the form refuses those numbers with a clear message
  and every quick check it shows can be shared. `tests/test_site_quick.py`.
- Website: in files that write decimals with a comma (semicolon-separated European exports), a
  whole amount like "1.250" was read as 1.25 and a price like "1,085" as 1085. The file's other
  numbers now decide which mark is the decimal one, for trade files and bar files alike.
- Website: the line under the check's headline said "Synthetic example loaded" after a visitor
  loaded their own file, pasted trades or used the quick estimate. It now says what is loaded.
- Website: when every old trade won, the edge monitor said the old record didn't show an edge
  clearly enough. It now says no old trade lost, counts the live losses, and notes that a record
  without losses can hide a large one.
- Website: the sitemap's dates were older than the pages; a test now keeps them current.
- `return_stats` and the Sharpe ratios inside `probability_of_backtest_overfitting` and
  `column_sharpe_ratios` gave wrong answers at extreme magnitudes: returns near 1e200 overflowed
  when squared (a Sharpe ratio of 0 and NaN moments, or a PBO of 1.0 instead of 0.19, with no
  error), and returns near 1e-200 underflowed and were refused as having zero variance. Each series
  is now divided by a power of two near its largest value first, which is exact and leaves
  ordinary results unchanged. Checked against exact rational arithmetic.

## [0.1.1] - 2026-12-01

### Added

- Overfitting check in the strategy builder: once two or more versions have been tested on
  the same bars, the page reports the probability that the best version is overfit, using a
  port of the library's `probability_of_backtest_overfitting` (CSCV, Bailey et al. 2017) on
  each version's daily profit and loss, next to what versions with no real difference would
  give. `tests/test_site_pbo.py` checks the port against the library on five shapes of data.
- Stop lab: profit targets can be tested as well as stops, with the stop held. Sizes tried of one
  kind count against the other, because trying targets after stops is one longer search. The lab
  also says how far ahead losing trades were before they closed. Checked against a separate
  Python replay.
- Website importer: Tradovate's Performance report (one row per trade, with its buy and its sell;
  column names assumed, not confirmed against a real file), and a box for what a contract costs
  when a file leaves fees out, as Tradovate's and thinkorswim's do.
- Strategy builder: slippage in ticks, charged on the entry and on stop and time exits, not on targets.
- Compare: the older half of the loaded trades against the newer half, with the probability that the
  edge has weakened rather than varied.
- Website guides on the Deflated Sharpe Ratio, the Probability of Backtest Overfitting and the odds
  of passing a prop evaluation, written by `docs/build_guides.py`. `tests/test_site_guides.py`
  works out every number in their tables again. The site also has icon files that search
  engines and phones can fetch.

### Changed

- The website's developer section installs from PyPI: `pip install algobacktesting`.
- Website motion: charts draw from the first trade to the last when their data changes, and the
  verdict, simulator and builder numbers count to their value (screen readers are given the final
  value only). All of it is off when the visitor's system asks for less motion.
- Website rebuilt as an app: a menu on the left (along the bottom on a phone), one tool at a time,
  and a bar that keeps the loaded trades and their result in view on every tool. Back and Forward
  move between tools, and a printed report still holds only the check.
- Website main image: a Monte Carlo of 200 simulated traders with no edge, each strand in its own
  color, drawn from the loaded trades with their average taken off. The page is black.
  `tests/test_site_montecarlo.py` checks the strands against theory and an independent bootstrap,
  and `tests/test_site_script.py` that the whole page script parses and every element it uses
  exists.
- Website charts drawn as OHLC bars: running profit, and in the strategy builder and stop lab a price
  chart of every trade on its bars with its entry, exit, stop and target, to step through one by
  one. `tests/test_site_ohlc.py` checks each bar against the trades and prices it stands for.
- Strategy builder: a bar file may hold several contracts, as a raw history download does. Each date
  uses the contract that traded most on the date before; spreads and other markets are left out,
  and a rule on the previous day's high or low skips the day the contract changes.
  `tests/test_site_contracts.py` checks it against a separate Python version.
- Website link-preview image redrawn from the new main image; the not-found page matches.
- Website text rewritten to read as help rather than instructions, in the language of
  probability. The numbers, the caveats and the privacy statements are the same; no message now
  tells a trader what to trade.

### Fixed

- Website importer: an amount such as `$(30.00)`, a loss with the currency sign outside the
  brackets, was not read, so the trade was left out and results looked better than they were. An
  amount in brackets with a minus inside was read as a gain.
- Website importer: a blank line inside a table ended it, so the trades on one side of it were left
  out without a word. 3,000 random files in many formats now read back exactly.
- Website importer: futures fills whose symbol has no slash (`MNQU6`, as most platforms write it) were
  valued at $1 a point. They use the contract's own value now.
- Stop lab: sizes up to 2,000 ticks can be tested (400 is only 100 NQ points).
- Stop lab: trades stamped in New York time did not line up with bars stamped in UTC on both sides
  of a daylight saving change, so part of the file was left out. Trades without a time zone are
  now tried against the bars on the file's clock, in New York time and in UTC. On one real export
  42 of 59 trades lined up before, and all 59 do now.
- Strategy builder: "trade with the move since 9:30" and "24 ticks target, 12-tick stop" were refused as
  unclear. 15,000 random sentences with a known meaning now read exactly right.
- Prop simulator: a very large number of trades a day could freeze the page. Each evaluation now stops
  at its trade cap within a day as well as between days.
- Website: results above 1e12 broke the page's layout and charts; they are refused with a message.
- Strategy builder: the times in a rule were always read on the bar file's clock, so "9:30" on a file
  in Chicago time meant an hour after the US stock open. When the file gives its UTC offset the times
  are now New York time, daylight saving included, with a choice of the file's own clock and a line
  saying which is in use. A file without an offset keeps its own clock, with a note when its bars
  are busiest from another half hour. `tests/test_site_clock.py` checks the conversion, and every
  rule on Chicago, UTC and New York versions of one market.
- `probability_of_backtest_overfitting`: the fast Sharpe path lost precision when a column held
  an extreme value or a jump in level. A bad tick of 1e12 made a valid strategy refused, and a
  jump of 1e8 could change the in-sample winner. Squares are now split within and between
  blocks, so nothing large cancels; on ordinary data the PBO, ranks and winners are the same.
  The website's port has the same fix. Tests compare the library with exact rational
  arithmetic, and the port with the library.
- `probability_of_backtest_overfitting` and `column_sharpe_ratios`: a strategy that never
  changes within a block selection is now always refused. Rounding could leave such a column
  a variance near 1e-17 and a "Sharpe ratio" of 1e7 or more, which then won in-sample and set
  the PBO. The check compares the smallest and largest value exactly; every other result is
  unchanged. The website's port has the same fix.
- `return_stats`: identical returns such as 21 times 0.3 are now always reported as zero
  variance instead of sometimes giving a Sharpe ratio of 1e15.
- Stop lab and strategy builder: a stop that price jumps past now fills at that bar's open.
  It used to fill at the stop's own price, where nothing had traded, which made results too
  good. In the stop lab, a bar entered part-way through no longer moves the stop to breakeven
  because of prices from before the entry.
- Strategy builder: loading the example bars set the contract to ES, and it stayed ES for the
  user's own bars, so NQ rules were valued in ES dollars. Monday's "previous day" was Sunday
  evening; it is now Friday.
- Stop lab: a file with MNQ and NQ trades (or MES and ES) valued every trade as the first
  one's contract; each now uses its own, and trades in other markets are left out and
  reported. Fees already inside a net P&L column are charged in the replay too. Settings of
  the example no longer carry over to the user's own bars.
- Importer: day-first dates (25/06/2026 was read as a date in 2028), dotted dates, "9:31 PM"
  in ISO dates, separate date and time columns in trades and bars, Unix timestamps
  (TradingView's bar export), "0,125" (was 125), euro and pound results (were shown in
  dollars), doubled carriage returns, a price column named Exit or Close (was read as a time),
  and month-name dates (shifted by the reader's time zone).
- Pasted results separated by commas without spaces are read as a list ("100,200,300" was
  one trade of 100,200,300).
- Timing: thinkorswim trades are grouped by entry; a file without times of day says so instead
  of calling midnight the best hour. Chances just under 95% or 50% no longer round up to a
  number the verdict next to them denies. Chart axis labels show quarter steps (12.5k was
  13k). A saved strategy named "constructor" no longer vanishes. Dropping a file beside a drop
  area no longer replaces the page.
- Numbers that count up could stay on a half-counted value, such as 9% for 41%, while the browser
  had animation paused. They now always settle on the true value within about a second.
- A link to a section below the stop lab (such as `#builder`) landed several hundred pixels
  too high, because the lab grew above it once its example bars loaded. The page now returns
  to the linked section until the visitor scrolls, and in-page links glide only after the
  page has opened.

## [0.1.0] - 2026-11-24

### Added

- `algobacktesting.sharpe`, verified against Bailey & López de Prado (2012, 2014):
  - `probabilistic_sharpe_ratio` (PSR)
  - `deflated_sharpe_ratio` (DSR)
  - `expected_max_sharpe` (SR0)
  - `min_track_record_length` (MinTRL)
  - `return_stats`, `sharpe_ratio`, `annualize_sharpe`, `deannualize_sharpe`
- `algobacktesting.pbo`, verified against Bailey, Borwein, López de Prado & Zhu (2017):
  - `probability_of_backtest_overfitting` (CSCV), with logits, performance degradation
    and the probability of out-of-sample loss
- `algobacktesting.cv`, built from the standard definitions in López de Prado (2018).
  **Pending review against the book.**
  - `purged_kfold` (purging and embargo)
  - `combinatorial_purged_cv` (CPCV, with backtest paths)
- Plain-English explainers in `docs/explainers/` and a runnable demo in
  `examples/overfit_demo.py`.
- `examples/leakage_demo.py`: a no-skill model scores +0.82 under shuffled k-fold,
  +0.05 under unpurged contiguous k-fold and 0.00 under purged k-fold.

- `docs/index.html`: a one-page site that asks "are you actually profitable, or just
  lucky?". Enter a win rate, reward-to-risk ratio and number of trades, or paste trade
  results, and it reports the chance the edge is real and the trades needed to prove it.
  `tests/test_site.py` runs the page's JavaScript with Node.js and checks it against the
  library on more than 500 cases.

- `tests/test_luck_calibration.py` and report section 5.6: with no edge, the site's check gives
  a false "proven" about 5% of the time for one setup and about 1% or less for five or more.
- `docs/explainers/04-profitable-or-lucky.md`: how the website's number is computed.

- API reference (`docs/api.md`), generated from the docstrings and checked by a test.
- `CONTRIBUTING.md` with the verification standard, `CITATION.cff`, `SECURITY.md`, and
  issue and pull-request templates.
- CI also runs on Windows and macOS, and on NumPy 1.26, the oldest version supported.
  Actions are pinned to exact commits, and the secret scan runs a pinned,
  checksum-verified scanner.
- `tests/test_docs.py`: the README's code is run, its tables are compared with the
  demos' output, and links into the repository must resolve.
- Website: screen-reader support (slider values, announced result, described chart),
  text contrast that meets WCAG AA in both themes, a link-preview image and a
  not-found page.
- Website redesigned as a trading terminal, with a trade importer: drop a CSV exported
  from TopstepX, Quantower, NinjaTrader or thinkorswim (or any file with a P&L column),
  pick one strategy, and get the verdict, an equity curve against what luck alone would
  have made, and a full breakdown: win rate with and without breakevens, what breakevens
  cost in fees, payoff, profit factor, largest win and loss, longest losing streak and
  maximum drawdown. Fees are subtracted unless the P&L column is already net.
  `tests/test_site_import.py` checks the importer on sample exports from all four
  platforms and on the built-in example.
- Stop lab on the website: replays each imported trade's entry on the trader's own price bars
  (CSV, such as a Quantower history export) with a range of stop sizes, a target and an
  optional move to breakeven. Each stop size counts as a trial, so a stop that only looks
  better by luck is reported as luck. `docs/build_example.py` generates the example: a
  synthetic random-walk market (`docs/example-bars.csv`) and two strategies traded on it.
  `tests/test_site_lab.py` checks the replay against a separate Python implementation.
- The website moved to https://algobacktesting.com/.
- Compare two strategies on the website: any two groups in a trade file (strategies, long
  against short, contracts) side by side, with the chance the better one is really better
  (Welch's two-sample comparison). `tests/test_site_compare.py` checks the formula and that
  groups with no real difference are called different about 5% of the time.
- TradingView Strategy Tester exports ("List of trades") are read correctly: each trade's
  Entry and Exit rows count once, the "Date and time" column is used, and the stop lab
  pairs entries with exits. Before this, every trade was counted twice.
- Timing breakdown on the website: results by hour of day or by weekday, with each slice's
  chance of being real scored as one of all the slices looked at (times the setups tried),
  for gains and for losses. `tests/test_site_when.py` checks it against the library.
- Fix: with an empty paste box or an error in the check, the stop lab, simulator and timing
  sections kept showing the previous trades' results; they now clear.
- Prop-firm challenge simulator on the website: replays the trader's own results in random
  order 5,000 times under an evaluation's rules (profit target; a loss limit that trails the
  end-of-day balance, trails every trade or stays fixed; an optional daily limit; a day
  limit) and reports the chance to pass, the chance to fail and the median days to pass,
  plus the pass rate with the edge set to zero. `tests/test_site_prop.py` checks it against
  the gambler's ruin formulas and hand-worked cases.
- "Save as PDF" on the website: a one-page report of the verdict and breakdown, with the
  equity chart, the data used and the date.
- Stop lab replays thinkorswim trades: pairing buys and sells first in, first out now keeps
  each round trip's opening fill (time, price, side, size) and closing fill. Checked by
  writing the example's 151 trades as a thinkorswim statement: all 151 line up, and at every
  stop size the result differs from the original file's by exactly the $4.12 fee that the
  statement leaves out.
- Strategy builder reads a strategy written in plain words ("go long when price breaks the
  first 15 minutes after 9:30, stop 12 ticks, target 24, out by 11:30"), shows how it read
  them with every default marked as assumed, and says plainly what it could not understand.
  The result card shows the trades, net after fees, win rate, the chance the edge is real, a
  running-profit line and the last trades, and a list of every version tested, each judged
  against all of them. The detailed fields stay available under "Edit the details". The
  reader runs in the page: no AI service, nothing sent anywhere. `tests/test_site_build.py`
  checks twelve phrasings, including stop and target written either way round.
- Stop lab lines up TradingView trades from continuous contracts (such as `NQ1!`): their
  prices are adjusted at each roll, so they sit a fixed gap away from real contract prices,
  and each trade can be stamped a chart bar before it filled. The lab searches minute shifts
  and finds the gap for each stretch between rolls, then replays the trades on real prices;
  every move, and so every result, is unchanged. It says what it corrected, and says plainly
  when the trades and the bars cover different dates. `tests/test_site_lab.py` disguises the
  example's 151 trades this way and checks that the shift and both gaps are recovered and
  the replay is identical, and that unrelated trades are never forced to line up.
- Website made easier to read, after a review by its first user:
  - Stop lab: the contract is read from the file names (TradingView's `MNQ1!`, a bar file
    called `ES.csv`); the stops tried, the target and the hold time start from the trader's
    own trades; the settings sit under "Adjust the test"; and the result starts with one
    plain answer (keep the stop, or which one to use).
  - Timing groups trades by when they were entered (TradingView entry rows, TopstepX
    EnteredAt, a position's first fill), says the hours are in the file's own time zone, and
    explains its "Chance it's real" column.
  - The prop-firm simulator takes trades per day from the file whenever it has dates.
  - The setups question, the profit-versus-luck chart and the trades-to-prove-it chart say
    in plain words what they mean; the proof chart marks where 95% is reached.
  - Filter menus for TradingView files read "Entry signal" and "Long trades / Short trades".
- Strategy builder on the website: write a rule as a sentence with blanks (opening-range
  breakout, a set time with or against the morning's move, a moving-average cross, or a break
  of the previous day's high or low; stop, target, move to breakeven, exit time, trades a
  day) and test it on your own bars. Every version tested counts as a setup. The trades open
  in the check with all its tools. `tests/test_site_build.py` checks every rule against a
  separate Python version, on hand-worked cases, and by reproducing the example file's two
  strategies trade for trade.
- Shareable result links on the website: "Share" under the verdict gives a link to copy or
  post on X. It holds summary numbers only (the quick check's inputs, or for a list of
  trades the statistics the verdict uses and a few counts), after the "#" so no server sees
  them. The page that opens it works the verdict out again and checks every number.
  `tests/test_site_share.py` checks that a link reproduces the sender's verdict and that
  damaged links are refused.
- Save and name strategies on the website: type a name and save the trades in the check;
  they are kept in the browser's own storage on that device, never uploaded. Compare lists
  saved strategies, so one export can be compared with another, and each can be deleted.
  `tests/test_site_saved.py` checks names, limits, reading back damaged storage, and that a
  saved strategy gives the same statistics and comparison as its original trades.
- Fix: for TradingView exports, "Strategy / filter" listed both entry and exit signals, and
  the exit ones matched no trade. It now lists each trade's entry signal (its setup), in the
  check, the stop lab and Compare.
- Fix: Compare no longer offers pairs that share trades, such as a strategy against long
  trades from the same file.
- Fix: "Save as PDF" no longer prints the simulator, timing and compare sections.
- Website redesigned as a light, corporate product page. It now loads nothing from other
  sites (system fonts, no third-party scripts) and carries a Content-Security-Policy that
  only allows network requests to the site itself, so a visitor's files cannot be sent
  anywhere. Added robots.txt, a sitemap and structured data for search engines.
  `tests/test_site_privacy.py` guards both.
- `RELEASING.md` (release checklist), `CODE_OF_CONDUCT.md`, and an issue template for
  suggesting a new check. The release workflow validates the package description and
  opens a GitHub release.

### Safety

These inputs raise clear errors instead of returning plausible wrong numbers:
- NaN or infinite inputs
- impossible moments (kurtosis < 1 + skew², which usually means excess kurtosis was
  passed)
- an effective number of trials between 1 and 2
- a matrix passed where a single return series is expected
- more than one million CSCV splits
