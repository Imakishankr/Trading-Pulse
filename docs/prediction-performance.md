# Prediction performance · Paper only

The [adaptive filter](adaptive-filter.md) keeps scoring withheld setups. Totals include these raw forecasts. Expand **Shown vs withheld** for separate forward results since filter activation. Older records remain in the baseline only.

Open **Scanner → Prediction performance**. Choose **Both sides**, **BUY** or **SELL**. The totals cover the full local history. Expand **Recent signals** for the latest 100 across both sides, then select a row to see the original reference, stop, target, simulated entry, exit and the start of the outcome candle in IST.

This is a shared [Fast movers](fast-movers.md) record available to users with scanner permission. It has no broker connection, places no orders and reads no user positions. It does not measure the research shortlist, manual tickets or real account returns.

## What gets recorded

- The service reuses one NIFTY 50 batch across browsers and the background observer. It starts checking at 09:36 IST on configured trading days. The cooldown is 30 seconds after each batch. This is sampled public data, not continuous tick coverage.
- Each observed BUY or SELL with a current-minute quote aged 0–30 seconds is written before display. Symbol, direction and IST minute identify one forecast. Retries and page refreshes cannot add another copy. A new signal in another minute is an independent observation, even when it overlaps an earlier one.
- The tracker starts empty. It does not reconstruct earlier forecasts, fill in downtime or assume missing quotes were profitable. WAIT and fallback quotes cannot open records. If a write fails, the affected setup is withheld.
- The local SQLite ledger survives service restarts. Only summary counts and the latest records travel through the authenticated scanner. Keep this database and backups private.

## How outcomes are scored

The original entry is a reference only. Use the next minute's open for one simulated share. If the open is at or outside either level, mark **No fill**. Signals from 15:28 IST onward are **Too late**. Neither state contributes to returns.

Read completed one-minute bars in order for up to 15 minutes, ending by 15:30 IST. BUY gains when the exit exceeds entry. SELL uses the opposite sign. A stop gap uses the worse opening price. A favorable gap is capped at the target. If the open settles neither level and the candle reaches both, mark **Ambiguous**. Never guess the order. A **Timed** exit uses the final eligible close.

A missing or invalid bar blocks later bars. The tracker retries while **Pending** and marks unresolved gaps **Missing** after the observation window plus a grace period (46 minutes from the signal minute at most, or the 16:00 IST cutoff, checked on the next update). No trade carries into the next session. Settled bars are not revised retrospectively.

| Metric | Calculation |
| --- | --- |
| Priced | Target + Stop + Timed |
| Target rate | Targets divided by priced outcomes |
| Net win rate | Positive net outcomes divided by priced outcomes |
| Gross | Sum of signed one-share price changes |
| Costs | 5 basis points per side on entry and exit value, rounded together to the nearest paise per signal |
| Net P&L | Gross less modeled costs |

With no priced outcomes the rates and P&L show a dash. A BUY entered at ₹100 and closed at ₹102 earns ₹2 gross, costs ₹0.10 and nets ₹1.90. A SELL entered at ₹100 and stopped at ₹101 loses ₹1.10 including costs. Together they show 50% target rate, 50% net wins and ₹0.80 net.

The fixed cost assumption is illustrative and independent of the separate research panel. Overlapping signals, unknown intrabar order, slippage, liquidity, short-sale constraints and feed gaps can make real results materially different. Review unpriced counts and sample size with every rate. Neither rate predicts future accuracy.

## Reproducible checks

Run `python test_tracker.py` for deterministic synthetic cases including duplicate observations, both directions, price gaps, ambiguous candles, late signals, missing bars, timed exits, restart recovery and costs. Run `python test_scanner.py` for the signal rules and `python test_panel_ui.py` for browser checks with the project test dependencies.

## Deployment verification

Commit `9fff77c` passed 17 local suites, an isolated login and quotes preflight, and eight staged Ubuntu suites. The guarded installation verified the application and state archive, both pre-existing SQLite backups and the deployed runtime files. The new ledger passed ownership, private access, schema and SQLite integrity checks. A separate process tested the installed tracker using a temporary database. The service was active and enabled. Both production routes served sign-in and blocked anonymous access to the scanner and account endpoints.

The deployment was outside the regular trading session. Synthetic tests verify accounting behavior, not signal quality. Actual coverage, hit rates and profitability require forward observations during market hours.
