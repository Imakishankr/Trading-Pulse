# Day 6 · Independent paper portfolios

23 December 2026 · [v0.9.0](https://github.com/Imakishankr/Trading-Pulse/releases/tag/v0.9.0) · [Journal](README.md)

## Start and manage trades

1. Sign in from the PC or the trusted Wi-Fi portal. The owner grants **Paper** for personal trading and **Journal** for the trade history and CSV report. Watchlists remain shared.
2. Open **My portfolio** to check available funds. Every user starts with ₹1,00,000 in virtual capital. Select **New paper trade**, choose an NSE or BSE listing and review the ticket. Manual or automatic sizing, signal conditions and optional trailing stops still apply.
3. Submit another ticket to run a second simulation. Each user can have ten active entries and positions combined. Multiple trades in the same stock have separate IDs, quantities, targets, stops and high prices.
4. Filter by **Waiting** or **Open**. Confirm the symbol, quantity and short trade ID. **Cancel entry** releases a waiting order immediately. **Exit position** marks only that trade for exit at the next available sampled price. A missing price can delay settlement. Signing out leaves simulations running.
5. In **Trade journal**, select a symbol to filter the stats and **Export CSV**. The report includes the selected account’s retained journal rows, including timestamps, fill prices, quantity, stops, exit reason and gross P&L.

## Accounting

- Waiting entries reserve quantity times the limit. Open trades use actual simulated entry cost. Available cash equals starting capital plus realized gross P&L minus waiting reservations and open cost. A reservation for 10 shares at a ₹100 limit uses ₹1,000. Filling at ₹99 releases ₹10. Selling at ₹102 realizes ₹30.
- Equity equals starting cash plus realized and unrealized P&L. The return is relative to starting cash. A missing or stale open quote suppresses aggregate unrealized P&L and equity. The performance win rate counts profitable priced exits divided by all priced exits since portfolio launch. Unpriced exits are flagged and excluded. Their reserved capital is released without inventing a fill.
- Waiting and open trades reserve their original planned risk, even when the stop rises. Each user has an independent daily loss allowance. The owner sets the same cap amount across users only when all accounts are idle. Realized gross losses consume it until midnight IST. A price gap can exceed the cap. New entries are checked again before filling.
- Orders are simulations based on sampled prices. No fees, slippage, depth or dividends are modeled. Public quotes and processing may lag. The live broker path remains owner-only and separate from virtual balances. No paper action targets a live order.

## Isolation and upgrades

The server selects the portfolio from the authenticated session. The API accepts trade IDs only inside that account. Removing Paper permission or disabling a user cancels that account’s pending paper entries and requests exits for open simulations. Saving permissions revokes existing sessions.

The Ubuntu state file holds separate account records and retains the latest 500 journal rows per account. Realized totals and win counts persist independently of this limit. Historical shared trades have no reliable owner attribution. They remain accessible only in the owner journal. Existing same-day losses still count toward the owner’s daily budget. Legacy results are excluded from starting equity and lifetime portfolio counters.

The upgrade guard refuses an active strategy, any waiting or open portfolio position, or an armed broker. Preserve the state file before rollback. Older versions cannot manage these new positions. Never downgrade while trades are active.

## Test plan

Run the commands in the [README](../../README.md) and [CI workflow](../../.github/workflows/check.yml) using temporary test accounts.

| Test | Expected behavior |
| --- | --- |
| test_accounts.py | Separate balances, concurrent submissions within limits, same-symbol targets, independent exits, restart recovery, stale quotes, late fills and cancellation during a quote request |
| test_portal.py | Session ownership, denied cross-account actions, private journal, permission revocation and live order restrictions |
| test_panel_ui.py | Four screen widths, portfolio cards, status filters, ID-specific actions and journal export |
| test_scanner.py | An active portfolio blocks upgrades |
| test_risk.py and test_server.py | Loss limits, gaps, trailing stops and simulated broker lifecycle |

## Deployment results

All 12 local suites and the [Day 6 GitHub checks](https://github.com/Imakishankr/Trading-Pulse/actions/runs/51251588549) passed on commit 7bf638d. The Ubuntu staging directory passed the checksum and five suites covering accounts, risk, authenticated endpoints, order lifecycle and upgrade guards. Automated browser tests used simulated data at 390, 768, 1024 and 1440 pixels. The concurrency test submitted 16 competing requests against a ₹500 allowance and accepted only the two ₹200 reservations that fit.

The installer backed up the previous state and application files. Ubuntu reported v0.9.0 active and enabled. Six updated application files matched the tested archive. Both desktop and HTTPS Wi-Fi login pages returned HTTP 200. Signed-out requests for state, portfolio and strategy actions returned HTTP 401.

- [x] Published the prerelease archive and SHA-256 checksum.
- [x] Verified account isolation, cancellation races, individual exits and restart recovery in temporary test accounts.
- [ ] Verify a signed-in session on a physical phone. No real broker orders were used in testing.
