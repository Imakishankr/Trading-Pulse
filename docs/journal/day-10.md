# Day 10 · Measuring NSE setups

24 December 2026 · [Release 1.3.0](https://github.com/Imakishankr/Trading-Pulse/releases/tag/v1.3.0) · [Aggregate test results](day-10-results.json)

## Decision

Keep R1 in observation mode. No trade signal has a verified 90% win probability. The first historical test produced a negative mean after illustrative costs. The older Shortlist remains available separately. Its vote count measures agreement, and its paper review opens a draft only. The new monitor cannot create a draft or submit an order.

## Use the panel

Sign in with scanner permission and open Stock scanner → Signal research. The time shown belongs to the last completed sample and may be from a prior session. Expand a match to inspect the reference close, peer lead, volume, timeframes and prior-hour levels. Check skipped counts if there are no matches. An empty panel before the first checkpoint is expected.

In Forward record, change brokerage, taxes and fees, or slippage to inspect the effect on recorded observations. They are symmetric estimates in basis points per side. Defaults of 2, 1 and 2 total 5 bps per side. These are illustrative inputs, not a broker invoice. They exclude actual order caps and asymmetric charges. Refer to the [broker schedule](https://zerodha.com/charges/) when setting assumptions. Changes affect browser calculations only.

## Frozen R1 screen

- The background worker uses the 50-symbol NSE scanner sample. BSE is outside this screen. It starts daily history collection from 11:50 IST, checks weekdays every five minutes from 12:05 through 14:30, and does not need an open browser. It uses public market data. Market holidays and stale or unavailable feeds can leave the panel empty.
- The worker starts sampling 20–44 seconds after a checkpoint. It requires a quote timestamp at or after that checkpoint, no more than 30 seconds old and no more than two seconds ahead. It discards late batches that reach the next minute. All completed session minutes since 09:15 must be present with valid OHLC and volume. Scanner indicators must be ready. No partially formed candle enters the observations.
- At least 20 stocks must qualify for breadth. Rising means at least 60% above their session opens. Falling means at most 40%. Mixed, falling and insufficient coverage fail closed.
- A candidate must have positive rolling 5-, 15- and 60-minute returns and a positive 20-session close-to-close return ending before today. The latest daily candle must be within five calendar days. A missing daily history blocks the ticker.
- Research groups in research.py are fixed peer baskets, not official sector index memberships. The mean session return of available peers excluding the candidate must exceed the sample mean. A missing peer group blocks the candidate.
- The scanner needs bullish agreement across the existing one- and five-minute indicators, with at least six bullish votes out of eight. Last-minute volume must be at least 1.5 times the previous 20-minute mean. The close must exceed the highest high in the preceding 60 minutes. The lowest low is displayed as support. Volume does not identify institutional orders.
- Rejections count the first failed rule per stock. Every screen stores the qualified matches. Only the first match per symbol per IST day enters the scored cohort. A later match is marked as already tracked.

## Outcomes and limitations

For a checkpoint at 12:05, use the published 12:06 open and 12:36 open as reference prices. Start checking when the exit minute has finished. Retry missing prices until the one-hour checkpoint deadline. Unavailable outcomes stay visible as unpriced and never count as losses or wins. Gaps in server uptime cannot recreate missed opportunities. Outcomes are hypothetical, with no position sizing, leverage, target, stop, fill guarantee or live portfolio effects.

Net return is 100 × (exit × (1 − cost) / (entry × (1 + cost)) − 1). A positive result counts as a win. Flat trades stay in the denominator. Profit factor divides summed positive returns by absolute summed negative returns and is unavailable without losses. Daily drawdown uses a compounded sequence of equally weighted daily mean returns starting at one. It excludes intraday open losses. Check the worst daily win rate and counts alongside the average. Shared market days make observations correlated. Even 1,000 observations alone would not establish statistical independence or future accuracy.

## Historical evidence

Run `python validate_research.py` manually from the project root. It reads only public price history and prints aggregate JSON. The rolling provider windows and missing bars can change the results. The monitor never imports validation outcomes into the prospective record.

The initial run covered 18, 21, 22 and 23 December 2026. All 50 symbols returned data. All 120 checkpoints had at least 20 complete stocks. Seven first matches occurred across two days. All seven had reference prices. Historical testing assumed ideal quote availability and excluded today. These results cannot establish live accuracy.

| Cost per side | Net wins | Win rate | Mean per observation |
|---|---:|---:|---:|
| 0 bps | 4/7 | 57.1% | +0.033% |
| 5 bps | 3/7 | 42.9% | −0.067% |
| 10 bps | 2/7 | 28.6% | −0.167% |

A separate 365-day daily diagnostic uses the prior close above both its five- and twenty-session reference closes, then measures the next open to close. This tests only a daily trend idea. The baseline includes all eligible symbol-days. Both use past information at entry and exclude the current day. They use today's fixed universe and can suffer survivorship bias.

| Daily study at 5 bps per side | Observations | Win rate | Mean return | Daily drawdown |
|---|---:|---:|---:|---:|
| Trend filter | 4,029 | 43.5% | −0.124% | 37.1% |
| Baseline | 12,296 | 44.8% | −0.110% | 27.3% |

The available one-minute window did not cover 12 months or 1,000 independent setups. Daily observations cannot replace that evidence. A longer intraday history and a prospective holdout are still needed. Do not tune thresholds on these results and present the same dates as unseen. The separate daily Strategy lab retains its 42/21 rolling walk-forward evaluation.

## Operations and testing

The worker uses a versioned SQLite file in the systemd state directory, separate from account data. Back up research.sqlite3 with the SQLite backup API for a consistent copy. Keep it out of Git. Rows persist across restarts. The worker has no order permissions of its own and uses no broker API. Its exceptions are logged separately and the panel reports an unavailable observer. A new methodology needs a new research version.

The 15-suite workflow includes synthetic cutoff, missing candle, stale feed, peer, volume, cost, settlement, restart, scanner authorization, compact response, desktop and mobile layout tests. Run `python test_research.py` for offline worker checks. Use the existing guarded Ubuntu upgrade. No new Windows relay routes or credentials are needed.

## Deployment record

Commit c35dbe7 passed all 15 local suites and [GitHub checks](https://github.com/Imakishankr/Trading-Pulse/actions/runs/51518757640). Isolated preflight covered sign-in, quotes, navigation and logout. Five staged suites passed on Ubuntu. The installer backed up the existing application and state after checksum verification. Version 1.3.0 was active and enabled with zero service restarts reported, a new research database and matching release files.

Host checks verified both sign-in pages and anonymous denial for private APIs. The sampled NSE quote was 7 seconds old and the sampled BSE quote was 917 seconds old. The research universe is NSE only. This check ran before the first scheduled checkpoint. Synthetic tests verified worker restart, settlement and deduplication. Production checkpoint outcomes, a physical phone and live broker execution were not tested.
