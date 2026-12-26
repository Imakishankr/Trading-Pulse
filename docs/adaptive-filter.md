# Adaptive paper filter and market notices

[Market Wire](market-wire.md) adds a separate news hold for recent official releases. News holds are scored separately from the adaptive filter. The calendar remains informational.

Open **Scanner → Adaptive filter**. Each card shows the decision, priced samples, sessions, net wins and mean net return in basis points for one group. BUY and SELL are evaluated separately, before 12:05 IST and from 12:05 onward. Only the Fast Movers paper screen uses this filter. No model can place orders, reverse a direction or change a stop or target.

## How it learns

The service uses the preceding 90 calendar days in India, excluding today. It selects the first raw signal per symbol, group and day, including previously withheld predictions. This limits repeated observations of one move. Unknown outcomes remain in the coverage denominator. Legacy signals contribute to learning but are never retroactively classified as shown or withheld.

| Decision | Meaning |
| --- | --- |
| Learning | Fewer than 60 priced observations, fewer than 10 distinct priced days or less than 80% priced coverage. The original paper rules still apply. |
| Pass | Enough history, without persistent evidence of weakness. The original rules still apply. |
| Withheld | The upper endpoint of a 95% Wilson interval for the positive-net fraction is below 50%, and mean net return is negative in both chronological halves of the priced days. The screen displays WAIT. |

Net return uses the [tracker's simulated costs and fills](prediction-performance.md), divided by entry value. Each half contains whole trading dates. The Wilson threshold is a screening heuristic. Market moves are correlated and the interval is not a probability of the next trade. The filter can miss winners. It can recover automatically when losses cease to meet the conditions or old evidence expires.

## Audit the results

Expand **Shown vs withheld**. Compare priced counts, net win rates and one-share net P&L for each direction. These are forward observations since activation. Shown includes Learning and Pass. Raw tracker totals include withheld forecasts and earlier history. A setup is counted once per side, symbol and minute. Its first recorded decision is preserved on refresh or restart.

For example, if a BUY is withheld and later reaches its target, it counts as a missed winner. If the filtered group performs better than the shown group, investigate before treating the filter as useful. Evaluate on future sessions with costs and coverage, including the number of opportunities removed. The stored history and decisions stay in the private SQLite database.

## Dashboard notices

The dashboard uses the server's IST clock and the regular NSE cash calendar. It shows the scheduled close or next opening, the next listed holiday, and scheduled events within 45 days through their final date. These notices do not affect the signal model. They are calendar entries, not live exchange status, breaking news or emergency halt alerts.

The [2027 NSE circular](https://nsearchives.nseindia.com/content/circulars/CMTR78111.pdf) lists the holiday dates and a separate Muhurat session. Confirm special hours directly with the exchange. The [RBI schedule](https://www.rbi.org.in/Scripts/FS_PressRelease.aspx?prid=62422) supplies the February 2027 policy meeting. Maintain the holiday dates in `market.py`, labels and verified event ranges in `dashboard.py`, and update the calendar before 2028.

Run `python test_tracker.py`, `python test_dashboard.py` and `python test_panel_ui.py` with the project test dependencies. These use synthetic observations, calendar boundaries and browser fixtures.

## Deployment verification

Build `75856ec` passed 17 local suites, an isolated login and quote preflight and nine staged Ubuntu suites. The guarded deployment verified checksums for the application archive and three SQLite backups. The installed runtime files matched the staged build. The private ledger passed schema, permission and integrity checks. Separate processes exercised the installed learning and calendar code with synthetic data. Desktop and HTTPS routes required authentication for private endpoints.

The deployment check took place outside regular hours. The banner returned a market closure, next scheduled opening, holiday and forthcoming policy meeting. No live order was placed. Performance improvements have not been established on future sessions.
