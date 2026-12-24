# Day 9 · Discovery, portfolio risk and historical validation

24 December 2026 · [v1.2.0 release](https://github.com/Imakishankr/Trading-Pulse/releases/tag/v1.2.0)

## Find candidates

Open Stock scanner. The overview uses the full scanner batch even when a search or filter is active. It counts recent stocks with complete indicator data on both scanner intervals. Cached or delayed rows do not qualify. Below 20 ready stocks the regime is unavailable. At 20 or more, at least 60% bullish or bearish gives that label. All other cases show mixed breadth. For example, 12 bullish out of 20 qualifies. This describes the scanner sample and may change as the scan completes.

Shortlist filters to recent, ready bullish rows with at least six of eight votes across EMA, RSI, MACD and VWAP on both intervals. The first five appear above the list. Candidates can appear before breadth coverage reaches 20. Delayed public prices may leave the list empty. The thresholds are display heuristics. No order is placed or strategy enabled by a ranking.

## Manage a paper account

- In Trade ticket choose Automatic and tap 10%, 25% or 50%. This copies a fraction of the current remaining daily risk into the editable budget once, rounded down to paise and capped at ₹200. For ₹488 remaining, 25% sets ₹122. Account cash, share limits and server checks still apply. A stop can fill beyond the planned price.
- My portfolio groups open positions by ticker across both exchanges and weights them by fill price times quantity. Waiting orders and cash are excluded. ₹300 in one ticker and ₹100 in another produces 75% and 25%. This measures cost concentration only. It cannot measure correlation or sector overlap.
- Journal groups priced exits in the selected stock filter by sorted entry rules. Each row shows wins, sample size, gross result and average. Zero results are included in the count. Fees are excluded. The journal retains up to 500 exits per user.

## Run a walk-forward comparison

In Charts → Strategy lab choose fees, slippage, share count and at least 63 available sessions after warm-up. Expand Walk-forward test. The final complete test block ends on the last available session before today in IST. Extra sessions at the beginning can inform indicators. Each round uses the preceding 42 sessions to rank the three active strategies by net result. Each must have a closed trade to qualify. Ties follow the strategy menu order. With no trades the model holds cash. A losing strategy can still rank first.

The chosen strategy starts flat for the next 21 sessions. Signals use the prior close, entries use the next open and positions close at the final test close if still open. The next round advances by 21 sessions. The baseline buys and holds for the same test dates. Both use the same starting cash per round, fees and slippage. Results sum across rounds without compounding. The CSV covers the selected full-window strategy. The walk-forward table reports separate test rounds.

Set trailing stop to zero to disable it. For a 10% trail on a ₹100 entry, the initial stop is ₹90. If the first session trades down to ₹95 and up to ₹120, the raised ₹108 stop applies from the next session. A ₹105 opening gap exits at ₹105 before costs. A signal exit at the open takes precedence over a later intraday stop. Buy and hold ignores the trail. These daily simulations leave broker orders and paper ticket stops unchanged.

## Test coverage

Browser fixtures check fresh and stale rows, the 60% boundary, insufficient coverage, combined exchange weights, pending order exclusion, risk shortcuts and personal results. Historical fixtures check fold boundaries, future price isolation, insufficient history, no signals, same-day stops, next-day ratchets and gaps. Simulations cannot establish future profitability.

## Deployment verification

All 14 local suites, the isolated sign-in and public quote check and [GitHub checks](https://github.com/Imakishankr/Trading-Pulse/actions/runs/51515016802) passed for 913c4da. Ubuntu verified the archive checksum and passed four staged suites before the guarded upgrade. State and application files were backed up. The service was active and enabled on v1.2.0. All four deployed application files matched the archive.

Desktop and HTTPS sign-in responded. Both routes denied anonymous access to scanner, state and portfolio. HTTPS also required authentication for charts. The local chart simulation with a 3% trailing setting returned seven matching rounds at 390 and 1366 pixels with no browser errors or horizontal page overflow. Wi-Fi checks ran from the host. No physical phone or live broker order was tested.
