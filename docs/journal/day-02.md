# Day 2 — Market overview and system health

**22 December 2026** · [v0.4.0](https://github.com/Imakishankr/Trading-Pulse/releases/tag/v0.4.0) · [Dashboard guide](../dashboard.md)

## What changed

Ubuntu started the service automatically after VM startup. The Windows tunnel and mobile relay were absent. We restarted them, checked the private login boundary and retained the [connection recovery instructions](../../deployment/README.md).

Added the authenticated overview, three benchmark charts, a six-sector map, 20-stock breadth and movers, a paper exposure summary, a schedule countdown and service monitoring. The desktop navigation links only to working pages. The read-only relay keeps its existing access restrictions.

## Decisions

The provider returned older SENSEX prices than NSE prices during testing. Each series keeps its own timestamp. Failed or stale stocks are excluded from breadth. The overview uses a fixed sample and does not claim exchange-wide coverage. The clock is a weekday schedule, not an exchange calendar. Trading rules, broker permissions, saved lists and account data remain separate from the overview.

## Verification record

| Check | Result |
| --- | --- |
| Clock, feed identity, bad observations, cache fallback and paper totals | Passed offline |
| Login, journal, trade rules, broker mocks and mobile blocks | Passed with isolated state |
| Navigation, chart comparison, themes, mover selection and paper ticket | Passed at four browser widths |
| Public-data preflight | Login, overview, individual pages and sign-out passed with a disposable account. All 20 stocks reported during the observed session. |

Headless Edge returned no HTML on this machine. Switched the dashboard test to Playwright Chromium and kept browser dependencies separate from the Ubuntu service. No production broker order was used.

## Wi-Fi follow-up · v0.4.1

Unified market viewing for phones and PCs. The shared homepage uses the same dashboard components and quote cache as the desktop. A separate public response omits service and account details. The relay only permits explicitly listed read-only paths. See [connection instructions](../../README.md#shared-viewing-on-wi-fi-and-pc).

## Compatibility follow-up - v0.4.2

The VM upgrade exited before changing Ubuntu v0.4.0. The updated Windows relay serves the dashboard with its own public feed when the VM lacks the shared endpoint. Chromium checks at 390 and 1366 pixels confirmed 3 benchmarks, 6 sectors, a 20-stock sample, mover navigation and return to the overview. Private routes remained blocked.

## Next work

Build a scanner on the same timestamp and failure rules. Test halted symbols, holiday sessions, coverage loss and reconnection before expanding beyond the current sample.

[Project journal](README.md) · [Project overview](../../README.md)
