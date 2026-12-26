# Pulse release history

## Unreleased

- Added per-stock news tone, a shared in-memory news index, paper sentiment holds with forward scoring, and weekday labels on holiday notices.

- Added [Market Wire](docs/market-wire.md), source health, larger market notices and time-limited paper holds for selected corporate and policy events.

- Added an [adaptive paper filter](docs/adaptive-filter.md) using prior-session outcomes, plus dashboard notices for regular hours, holidays and scheduled events.

- Added a persistent [paper prediction tracker](docs/prediction-performance.md) with background observation, separate BUY/SELL results, cost estimates and explicit outcomes for incomplete data.

- Added [Fast movers](docs/fast-movers.md) for NIFTY 50 paper screening with BUY, SELL and WAIT reasons, expiry, volatility-based stops and reference targets. The scanner never submits orders.

- Restricted static asset selection and relay response headers. Only expected session cookies from successful login or logout pass through the HTTPS relay.
- Replaced private deployment details in the current user guide and documentation. Pinned CI actions and added repository policies.
- Verified the security update on Ubuntu and the Windows HTTPS relay. See the [deployment report](docs/journal/day-11.md#security-update) for results and limitations.

## 1.4.0 — 25 December 2026

- Added a read-only TCS baseline recorder and separate NSE and BSE coverage reports under System health.
- Added scheduled 2026–27 holiday exclusions and an optional, isolated Kite WebSocket monitor. Live entitlement and full-session latency are pending.
- Stored minute bars, raw and adjusted daily closes, corporate actions and sample history separately. No relay update required.

## 1.3.1 — 24 December 2026

- Replaced the stock card grid with a sortable scanner list, compact mobile rows and expandable indicator details.
- Added daily change, high and low, previous close, total volume and prior 20-minute levels.
- Added fresh-only, delayed and high-agreement filters. Delayed data no longer qualifies for directional, breakout or high-volume searches.
- Refresh the portal after the Ubuntu upgrade. No relay changes are required.

## 1.3.0 — 24 December 2026

- Introduced an observation-only NSE screen for scanner users. The existing shortlist and order engine are unchanged.
- Added a scheduled research worker, separate SQLite evidence store, skipped-stock counts, fee sensitivity, win and loss statistics and daily drawdown.
- Included repeatable historical diagnostics and the initial [research report](docs/journal/day-10.md). The historical replay had negative mean return after example costs.
- Ubuntu uses the existing systemd state directory. No Windows relay or account schema changes.

## 1.2.1 — 24 December 2026

- Watchlist autocomplete for NSE and BSE with local matching, keyboard navigation and touch selection.
- Optional NSE MCP symbol lookup filters historical matches against the NSE directory.
- Restart the Windows relay after upgrade to enable search over HTTPS.

## 1.2.0 — 24 December 2026

- Added a bullish scanner shortlist and a coverage-aware market breadth label.
- Added paper budget shortcuts, open ticker concentration and personal journal performance by entry rules.
- Added rolling holdout comparisons and optional trailing stops to Strategy lab. Trade CSV includes the trailing percentage.
- No changes to execution, account storage, permissions or the Windows relay. Refresh open browser tabs after upgrading.

## 1.1.0 — 24 December 2026

- Compare completed 1, 5 and 15 minute intervals and inspect indicator votes.
- Rank intraday simulations after optional estimated fees and slippage.
- Track filtered personal paper drawdowns and losing streaks.
- No changes to the state format, broker connector, permissions or execution rules.

## 1.0.1 — 23 December 2026

- Load daily history for the selected stock, share simultaneous requests and reuse unchanged chart analysis.
- Pause hidden browser refreshes and skip dashboard and desk requests on unrelated screens.
- Compress eligible public market data and scripts over desktop and HTTPS. Return compact scanner status when neither results nor eligibility changed.
- Added request-count and concurrency checks. Restart the Windows relay after upgrading Ubuntu.

## 1.0.0 — 23 December 2026

- Added daily candlestick patterns, rolling support and resistance, and sortable strategy rankings.
- Added sentiment from a 20-stock NSE sample and relative sector strength against NIFTY 50.
- Added personal, server-evaluated price and indicator alerts with persisted one-shot triggers and in-app notifications.
- Added owner-only session counts and a searchable activity history. Update the Windows HTTPS relay as well as Ubuntu.

## 0.9.0 — 23 December 2026

- Added private paper portfolios, ₹1,00,000 starting capital, ten simultaneous paper trades per user, reserved buying power and risk, and per-position exits.
- Added an account summary, status filters, performance statistics and personal journal CSV exports.
- Restricted historical shared paper records to the owner. Legacy history does not change starting capital. Existing watchlists remain shared.
- Updated the upgrade safety check to detect active positions across accounts.

## 0.8.0 — 23 December 2026

- Added shared paper loss accounting, an owner-managed daily cap and optional risk-based sizing.
- Added persistent simulated trailing stops, public paper fill alerts and initial versus final stop details in the journal.
- Added automated risk lifecycle, permission and responsive ticket checks. Broker order submission remains separate.

## 0.7.0 — 23 December 2026

- Added Strategy lab for NSE and BSE daily histories with common test windows, fees, slippage, drawdown, equity and CSV exports.
- Enabled HTTPS chart refresh and added offline Chromium coverage for simulated fills and HTTPS requests.

## 0.6.0 — 22 December 2026

- Added the shared HTTPS Wi-Fi portal, owner-managed accounts, immediate session revocation and five independent grants. Live trading remains owner-only.

## 0.5.1 — 22 December 2026

- Show scanner coverage, warm-up progress, reasons for empty rankings and a clear filters action. Refresh watchlist destinations after list changes.

## 0.5.0 — 22 December 2026

- Added a private NIFTY 50 scanner with completed 1m and 5m indicators, range and volume filters, rankings, watchlist actions and paper review.
- Added installer diagnostics and support for disabled, unfilled paper strategies in Waiting.

## 0.4.2 - 22 December 2026

- Added Windows relay support for Ubuntu v0.4.0 while keeping the VM service running. An older VM uses a separate public data cache on Windows.

## 0.4.1 — 22 December 2026

- Shared the responsive market overview on port 8780 for PCs, tablets and phones. The VM supplies both views from the same market cache.
- Added stock chart links from public movers. Kept account, watchlist, journal and order routes off the relay.

## 0.4.0 — 22 December 2026

- Added the authenticated desktop overview, navigation, saved light/dark preference and system health.
- Added focus and percentage comparison charts for three benchmarks, six sector tiles, tracked breadth and clickable movers.
- Added IST daily gross results and position exposure. Delayed or missing quotes do not generate placeholder prices.
- Added backend, access-control, browser and public-data preflight checks. No broker rules or account migration changed.

## 0.3.0 — 21 December 2026

- Added a single-owner portal login, sign-out, session expiry and saved NSE/BSE watchlists.
- Added a trend-confirmed 20-bar breakout preset and a three-strategy session replay.
- Added paper trade entry and exit records, stop gaps, gross returns and risk multiples.
- Preserved anonymous read-only mobile charts. Private endpoints require a signed-in session.

## 0.2.0 — 21 December 2026

- Added selectable intraday EMA, RSI, MACD and VWAP rules to the desktop and read-only mobile views.
- Added three stop methods, risk-based targets and an editable public paper ticket.
- Added closed-candle checks and paper-only indicator exits. The broker path rejects indicator strategies.
- Added tests for data age, rule agreement, price bands, protective exits and stock switching.

## 0.1.0

First version-controlled release. Includes the Ubuntu service, NSE/BSE chart viewer,
public paper strategy, private Kite MCP bridge and read-only mobile relay.
Default live trading stays locked. Market snapshots are generated during setup.
No production orders have been validated.

## Development workflow

1. Create a GitHub issue with the expected behavior and a paper-mode acceptance test.
2. Branch from main using git switch -c feature/short-name.
3. Run the tests in README.md and submit a pull request. Check failures and review
   changes to broker access, risk limits and data freshness separately.
4. For a release, update VERSION and add a dated entry here. After merging, tag the
   tested main commit with git tag -a vX.Y.Z -m "Pulse X.Y.Z". Run python release.py
   and retain both files in dist. GitHub Actions also tests and packages each push.
5. Stage approved releases on Ubuntu. Do not automatically deploy on push.

## Suggested backlog

- Verify session holidays and special sessions against exchange calendars.
- Add replay tests for delayed quotes, gaps, partial fills and restart recovery.
- Include explicit fees, spread and slippage assumptions in paper results.
- Rehearse recovery from an interrupted installation on a disposable guest.
