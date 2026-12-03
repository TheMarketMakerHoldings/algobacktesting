# Explainer 5: Is the edge still there?

Page: `docs/index.html` (the Edge monitor tool)
Test: `tests/test_site_monitor.py`

> ⚠️ **What comes from where.** The moment-by-moment loss curve is from Bailey and López de Prado,
> "Stop-outs under serial correlation and 'the triple penance rule'" (SSRN 2201302), equations
> 3 to 5, and reproduces its printed example. The "ever" line is **not** from that paper. It is a
> standard result, proved below, and checked against exact answers and by simulation.

## The question it answers

"My strategy made money before I went live. Since then it has lost. Is that a normal bad stretch,
or has the edge gone?"

## The idea, in words

**A line for one moment.** If trades average m with standard deviation s, the total after n trades
is about Normal with average m × n and spread s × √n. So 95% of the time it is above
m × n − 1.645 × s × √n. That curve first dips, then rises for good. Its deepest point is
(1.645 × s)² ÷ (4 × m). The paper calls it the maximum quantile loss.

**Why that is not a stopping rule.** The 95% holds at one moment you picked in advance. A trader
looks after every trade, so there are many chances to be below. With small steps, a strategy that
still works *ever* falls to the deepest point with probability e^(−1.645²/2) = **26%**. A rule that
quits there drops one working strategy in four.

**A line for every moment.** The early line answers "how far down does an unchanged strategy *ever*
go, however long I watch?" It is exceeded at most 5% of the time, in total.

## The proof of the "ever" line

Let X be the result of one trade. Trades are independent, make money on average, and can lose.

1. There is exactly one R > 0 with **average of e^(−R·X) = 1**. At R = 0 the average is 1, it starts
   by falling (the average trade is positive), and it grows without limit once R is large (a loss
   makes e^(−R·X) explode). The curve bends one way only, so it comes back to 1 once.
2. Let S be the running total and M = e^(−R·S). A new trade multiplies M by e^(−R·X), which is 1
   on average. So M starts at 1 and is never expected to grow.
3. Something that is never negative and never expected to grow reaches 20 at any time with
   probability at most 1 in 20. (Ville's inequality. The reason: stop the moment it reaches 20.
   Its average is still at most 1, so it can't be there more than 1/20 of the time.)
4. M reaches 20 exactly when S falls to **−ln(20) ÷ R**. So S ever falls that far with probability
   at most 5%.

No shape is assumed for the trades. For Normal trades R = 2m ÷ s². R measures how safe an edge is:
the bigger it is, the less a losing streak should ever cost.

## The old record is only an estimate

The early line takes the old trades' average as exact. It isn't. So there is a second line:

- **Faded line.** Half of the 5% is spent on the old record being flattering: every old trade is
  lowered by 1.96 standard errors, and the line for *those* trades is drawn at ln(40) ÷ R. The two
  halves add up to at most 5%.
- If the lowered average is not above zero, the old record doesn't show an edge clearly enough, and
  the page says so instead of drawing a line.

| Verdict | Meaning |
| --- | --- |
| Within range | Never below the early line |
| Early warning | Below the early line, not below the faded line |
| Faded | Below both |
| Old record not clear enough | The faded line can't be drawn |
| No edge to lose | The old trades lose money on average |
| Old record never lost | No old trade lost, so there is no losing run to measure against (R does not exist) |

## How good is it? (measured)

Normal trades, 1,500 simulated strategies a row, old record of 200 trades at 0.2 standard deviations
a trade, only records clear enough for a faded line:

| The live edge is | Early line crossed by 100 / 300 / 1,000 trades | Faded line crossed |
| --- | --- | --- |
| unchanged | 6% / 6% / 6% | 0.3% / 0.3% / 0.3% |
| halved | 19% / 23% / 24% | 1% / 3% / 3% |
| gone | 45% / 67% / 81% | 7% / 20% / 39% |
| reversed | 95% / 99.9% / 100% | 42% / 82% / 95% |

What this says:
- **The early line** is right about as often as it claims when the old record is strong. With a weak
  one (50 trades at 0.1) it was crossed by 11% of unchanged strategies, because the old average was
  too kind. That is why it is called a warning.
- **The faded line** is very rarely wrong: under 1.5% in all 36 settings tried, and at most about 3%
  among records that looked good enough to draw it. The price is patience.
- **A halved edge is mostly invisible** to both. "Within range" is not proof.

## Worked example

Old record: 500 trades, +2 on 40% and −1 on 60%. Average 0.2, swing 1.47.

- R solves 0.4 × e^(−2R) + 0.6 × e^R = 1. With y = e^R that becomes 0.6y² − 0.4y − 0.4 = 0, so
  y = 1.215 and R = 0.195.
- **Early line:** ln(20) ÷ 0.195 = **−15.4**. Simulated, 4.5% of unchanged strategies ever get there.
- **Faded line:** every old trade lowered by 1.96 × 1.47 ÷ √500 = 0.129, which leaves an average of
  0.071. Line: **−55.2**.
- **The paper's deepest point:** (1.645 × 1.47)² ÷ 0.8 = **−7.3**. Simulated, 21% of unchanged
  strategies ever get there.

Suppose the live total has been as low as −2. A strategy like this one ever does that with probability
e^(−0.195 × 2) = 68%. Nothing to see.

## When it misleads

- **Trades that affect each other.** Everything assumes independence. The page warns when an old
  trade is clearly correlated with the one before it. The paper has the version for that; this
  tool does not.
- **It starts at zero on the day you pick.** A fall from a live profit counts only below that start.
  Picking the day after seeing the results is a search, and makes a crossing mean less.
- **A record chosen from many.** The best of several setups looks better than it is, so some fall
  after going live is expected. The page says so when more than one setup is counted.
- **A changed size.** Trading double the contracts doubles every loss. Compare like with like.
- **Losses bigger than any before.** R comes from the old trades. If they held no large loss, the
  line doesn't know one can happen. (Crossing it then is still news.)

## How to say it in an interview

> "A drawdown limit set at 95% for one date gets hit about a quarter of the time by a strategy that
> still works, because you look every day. So I used the martingale e^(−R·S), with R chosen so each
> trade multiplies it by one on average. Ville's inequality bounds how often it ever gets large, which
> gives a loss line that is valid however long you watch, with no Normal assumption. Because the old
> edge is estimated, I spend half the error budget on it. I checked the line against the exact
> gambler's-ruin answer, the paper's printed numbers, and simulated error rates."

---

## Self-check questions

1. Why is the paper's 95% loss not a 95% stopping rule?
2. What does R do, and what is it for a bet of ±1 that wins 60% of the time?
3. Why does M = e^(−R·S) never grow on average?
4. Why are there two lines?
5. Live results are within range. What can't you conclude?

### Answers

1. It holds at one moment. Looking after every trade gives many chances to be below it, so a working
   strategy is below it at some time about one time in four or five.
2. It makes e^(−R × trade) average exactly 1. Here 0.6e^(−R) + 0.4e^R = 1, so R = ln(0.6 ÷ 0.4) = 0.405.
   The chance of ever falling k points is (0.4 ÷ 0.6)^k, the classic gambler's-ruin answer.
3. Each new trade multiplies it by e^(−R × trade), whose average is 1 by the choice of R, whatever
   happened before.
4. The first takes the old average as exact and reacts sooner. The second allows for the old average
   being too high, and is wrong far less often.
5. That the edge is intact. An edge cut in half stays inside both lines most of the time.
