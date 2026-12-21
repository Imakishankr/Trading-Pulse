# Day 1 — From a chart viewer to a working Ubuntu service

**21 December 2026** · [Baseline commit 83fa435](https://github.com/Imakishankr/Trading-Pulse/commit/83fa4355c7d4b94dafdec1bc2f3913351bc9202d) · [v0.1.0 prerelease](https://github.com/Imakishankr/Trading-Pulse/releases/tag/v0.1.0)

## Goal

Follow Indian equities from a desktop or phone and test buy and sell rules on a server that keeps running when the browser closes.

## What we built

1. **Desktop dashboard.** Started with a 22-stock watchlist across NSE and BSE. Added candlesticks, volume, EMA 9 and 21, RSI 14 and MACD. The daily backtest uses the following session's opening price after a signal.
2. **Strategy desk.** Added a long-only breakout strategy with a buy range, quantity, stop and target. The service records events and position state on disk. It runs one strategy at a time.
3. **VM deployment.** Installed Pulse on Ubuntu Server 24.04 LTS in VMware Workstation. Enabled startup through systemd and verified SSH key access and desktop forwarding.
4. **Public intraday prices.** Added one-minute candles and side-by-side exchange quotes. The selected stock refreshes about every 15 seconds. Each quote displays its own reported trade time.
5. **Phone access.** The phone and VM were on different subnets. We used the Windows host to relay public charts to the local network. The owner confirmed the phone could open them. Strategy controls stayed private.
6. **Version control.** Created the private repository, added automated checks and published the tagged source archive with a SHA-256 checksum. We tested a clean extraction separately from the running installation.

## Decisions and evidence

| Decision | Reason |
| --- | --- |
| Show price age on each exchange | In one check, Reliance and TCS quotes were 10–13 seconds old on NSE and roughly 15 minutes old on BSE. These were observations during testing, not guaranteed delays. |
| Pause public paper fills on stale data | A visible price may be too old to simulate an entry or exit. A displayed BSE quote can therefore coexist with a paused paper strategy. |
| Keep the broker path locked | We had no authenticated live broker session. The private MCP bridge was tested with simulated responses. No real orders were placed. |
| Separate mobile charts from the strategy desk | The phone uses DHCP. A subnet rule permits public chart access without making the strategy or account state available to other devices. |

## What passed

- Rendered all 22 starter charts in Edge and checked next-session backtest timing.
- Tested stop and target exits, stale quotes, cached quotes, duplicate submission prevention and disarmed order rejection.
- Confirmed the service was active and enabled on Ubuntu. Checked NSE and BSE responses through the SSH tunnel.
- Verified that the mobile relay served chart data and blocked private state and strategy requests.
- Verified the package checksum, generated starter data on Ubuntu and passed the [first GitHub Actions run](https://github.com/Imakishankr/Trading-Pulse/actions/runs/50732273949).

## Follow-up on the same day · v0.2.0

Added the [strategy panel](../../README.md#strategy-panel). The desk can now use an indicator combination to filter paper entries and exit long paper positions. Mobile users can compare signals without starting a strategy. Tested stale quotes, incomplete candles, mixed votes, stop and target exits, and changes to the selected exchange. No live orders were submitted.

## Follow-up · v0.3.0

Added an owner login and saved watchlists, a trend-confirmed breakout preset, session comparisons and a trade journal. A simulated gap through a stop confirmed that the journal records the sampled loss even when it exceeds the planned risk. Tested private endpoint permissions, logout and login throttling with a temporary account. The screenshots and credentials of the real owner remain outside Git.

## Configuration checkpoint

Confirmed the single administrator login works. Compared 17 deployment files with Git and recorded the [Windows and VMware setup](../../deployment/README.md). Machine-specific addresses remain in a separate local profile. No broker or trading settings were changed.

## What remains open

Paper results omit fees, spread, slippage and available liquidity. The schedule does not include exchange holidays or special sessions. Live broker execution, partial fills and recovery after a real outage remain unverified.

**Suggested next task** — Add a repeatable paper-trade replay for a delayed quote followed by a gap through the stop. Check that the strategy waits for a fresh quote, records the sampled exit price and never submits a broker order.

[Journal index](README.md) · [Project overview](../../README.md)
