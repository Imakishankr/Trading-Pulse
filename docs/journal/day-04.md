# Day 4 · Strategy lab

23 December 2026 · [v0.7.0](https://github.com/Imakishankr/Trading-Pulse/releases/tag/v0.7.0) · [Journal](README.md)

## Run a comparison

Open Strategy lab from the portal. Select a stock and NSE or BSE on the charts page. Choose the last 63 or 126 eligible sessions or all available sessions. The lab always uses daily bars independently of the chart zoom. The date line shows actual coverage and whether the history came from a saved snapshot or a refresh.

Inspect a strategy to see its equity curve, gross and net results, average net per trade and trade ledger. Export trades downloads the selected ledger as CSV. Calculations run in the browser. Changing inputs does not change a saved strategy or submit an order.

## Model

- Each strategy starts flat with the same cash and fixed share quantity. The illustrative defaults are ₹100,000, one share, a zero flat fee and five basis points of adverse slippage per side. Enter your own assumptions. No leverage or fractional shares.
- The provider supplies up to 250 daily rows. Discard today and future dates using the browser clock in IST. Reserve 50 observations before the first signal. A shorter history can produce fewer test sessions than requested. Missing sessions are skipped.
- Trend requires EMA 9 above EMA 21, RSI 14 above 50 and MACD 12/26 above signal 9. All three reverse for an exit. EMA only uses the two averages. Breakout requires a close above the previous 20 highs and exits below the previous 10 lows. Buy and hold enters at the first test open.
- Signals fill at the next available open. A positive signal can retry a skipped entry. The last close liquidates remaining shares, including final-day entries. Both fills incur costs. Net equals gross minus two flat fees and slippage on each side. Calculations use full precision before display rounding.
- Equity marks open positions at daily closes. Maximum drawdown is the largest percentage decline from a prior equity peak including initial cash. Returns use starting cash. Win rate counts positive net trades and includes forced exits. An empty trade sample has no win rate.
- These simulations omit dividends, taxes beyond entered fees, market impact, additional corporate action adjustments and intraday execution risks. The comparison is historical and has no out-of-sample validation.

## Verification

Run python test_ui.py with Playwright and Chromium installed. The offline fixtures cover NSE and BSE, two viewport widths, next-open execution, forced exits, zero trades, costs, insufficient funds, range signals, drawdown, CSV and HTTPS refresh. The browser previously treated HTTPS as offline. The test intercepts requests so no broker or live market connection is needed.

## Deployment outcome

All ten local suites and [GitHub Actions](https://github.com/Imakishankr/Trading-Pulse/actions/runs/51247929243) passed. The Ubuntu installer verified the archive checksum and upgraded the service to v0.7.0. The installed chart, desk and navigation files matched the package. The desktop chart served Strategy lab, and the Wi-Fi endpoint rejected a signed-out chart request. Authenticated use on a physical phone remains unverified.

The public provider returned 250 daily rows each for RELIANCE.NS and TCS.BO, including the current day. Excluding that day and reserving 51 rows for indicator history and the initial signal left 198 test sessions for each listing.
