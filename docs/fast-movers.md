# Fast movers · NIFTY 50 paper scanner

Open **Scanner → Fastest first**. This sorts fresh moves of at least 1.5 ATR, including those marked WAIT. Use **Buy setups** or **Sell setups** to see only confirmed scenarios. Search by NSE symbol to narrow the table. Select a symbol to see the reason, price levels and risk per share. **All stocks** restores the vote ranking.

The three leaders are drawn from the entire batch, independent of table filters. The existing shortlist, research results and Trend + RSI paper ticket use different rules. They do not validate or execute fast-mover signals.

## Example

Suppose the previous 20-minute high was ₹100, the latest completed close was ₹100.20 and ATR was ₹0.40. A close of ₹99.40 three minutes earlier gives a move of 2 ATR. If the other checks pass, the BUY reference is ₹100.20, the stop is ₹99.80 and the target is ₹101.00. At ₹0.40 per share, 100 shares would have ₹40 of nominal stop risk before fees, gaps or slippage. A SELL setup reverses the arithmetic. It describes bearish movement and does not check whether you hold shares.

## Signal rules

- Use completed 1-minute bars only. Require 21 consecutive minutes with positive volume and consistent high/low values. Earliest possible setup is 09:36 IST.
- Divide the absolute three-minute close change by Wilder ATR(14). Require at least 1.5 ATR, a close beyond the prior 20 highs or lows, and last-minute volume at least twice the prior 20-minute mean.
- At least two of the last three close-to-close moves must support the signal. Require EMA 9/21 and session VWAP votes in the same direction. From 12:05 IST the slower scanner must be complete and its 1-minute and 5-minute direction must agree.
- Reject a quote back inside the range or more than 0.5 ATR from the close. Keep the stop at least 1 ATR from the close and at least 0.25 ATR beyond the broken level. Reject risk above 2 ATR. Round the reference prices to paise and project a target two risk units away.
- Withhold levels outside market hours, on unavailable or fallback quotes, after 30 seconds or at the next minute boundary. Refreshing the page cannot make a delayed feed current.

## Validation limits

This is a rules-based screen, with no calibrated win probability. The public feed can miss short-lived moves. The browser checks for updates every three seconds. A new batch starts on demand after a 30-second cooldown. Calculations reuse the scanner's bars without additional quote calls. Instruments are from the existing NSE list.

## Deployment verification

The paper scanner was deployed from commit `a3828e5` on the v1.4.0 base. The upgrade guard passed. The application and state backup passed archive and checksum checks, and both database copies passed SQLite integrity checks. The four changed runtime files matched the staged build. The service was active and enabled with zero automatic restarts reported after deployment.

All 16 local suites, the isolated sign-in and public quote preflight, and seven staged Ubuntu suites passed. Browser checks covered desktop and narrow screens. A separate process tested the installed scanner with synthetic BUY and SELL moves, isolated spikes, low volume, reversals, missing data, fallback quotes and expiry. Both production routes served sign-in and denied anonymous access to the scanner, state, overview and portfolio. No production account, live order or real-money position was used for these tests.

In 30 timed trials per build, median local compute time for 50 analyses of the same synthetic 175-minute series fell from 43.8 ms to 33.4 ms compared with the initial preview. This excludes quote retrieval, network time and rendering. The benchmark does not measure trading performance.

## Forward validation

The [prediction performance tracker](prediction-performance.md) now records each observed signal in the background and measures subsequent completed bars. The scanner also runs without a browser during the observation window.

Before relying on the signals, record timestamped setups prospectively over multiple sessions. Measure the next executable price, target-before-stop rate, net result after costs, maximum drawdown and missed quotes. Count ambiguous stop/target bars conservatively and separate BUY and SELL results. Freeze parameters before testing on later sessions. No broker connection or trade is required.
