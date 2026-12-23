# Day 5 · Paper risk management

23 December 2026 · [v0.8.0](https://github.com/Imakishankr/Trading-Pulse/releases/tag/v0.8.0) · [Project journal](README.md)

## Using the trade ticket

1. Sign in on PC or Wi-Fi with Paper permission. Open **Trade ticket**. Review the shared daily budget. The owner can change the daily cap from ₹1 to ₹10,000 in whole rupees while no strategy is active. The default is ₹500.
2. Select a public paper strategy or enter a manual range, stop and target. Select **Automatic** under Share sizing to enter a per-trade risk amount. Manual sizing remains the default.
3. Optionally set **Trailing distance** in rupees per share. Leave it blank for a fixed stop. Check the quantity and risk before starting. A draft does not start a simulation.
4. Follow the high price and active stop in the portal. **Public paper alerts** retains the most recent 12 public paper fills and exits. The journal shows the original and final stop. Alerts are in-app only and update on the next state refresh.

## How the controls work

- The shared budget counts gross losses on closed public and Kite paper trades by exit date in IST. Profits do not replenish it. Available risk resets at midnight IST. The first calculation uses available journal history. Subsequent exits persist a daily total even if the 500-row journal rolls over. An unpriced exit blocks new paper entries for that exit day.
- The server checks planned risk at submission and before filling. A trade cannot exceed 100 shares, ₹10,000 at the limit, ₹200 planned risk or the remaining budget. Automatic sizing takes the smallest whole-share quantity allowed by those limits and the requested risk. With a ₹101 limit, ₹98 stop and ₹30 available, the maximum is 10 shares. A stale automatic quantity is rejected when the server gets a different result.
- The simulated stop starts at the higher of the initial stop and fill minus the trailing distance. It rises with the highest sampled price and never falls. For a ₹100 fill with ₹98 initial stop and ₹2 trail, a sample of ₹108 raises it to ₹106. A later ₹105 sample exits at ₹105. The journal uses the original stop to calculate the initial risk multiple.
- Only sampled prices are observed. A stale public quote pauses simulated fills. Gaps, outages and missing prices can cause losses beyond the cap. The cap restricts new entries. It cannot guarantee an exit price. Gross paper results exclude fees and slippage.
- These controls do not adjust live orders or the separate Strategy lab backtest. Only the owner can access live trading. A user with Paper permission can stop another user’s public paper position.

## Verification

Run the suites in the [README](../../README.md) and the browser tests from the [workflow](../../.github/workflows/check.yml). Tests use temporary state and synthetic or mocked prices.

| Suite | Coverage |
| --- | --- |
| test_risk.py | Sizing boundaries, invalid inputs, raised stops, price gaps, restart recovery, stale prices, unpriced exits, loss carry-forward and IST rollover |
| test_portal.py | Owner settings, active strategy rejection, unauthorized cap changes, hidden risk data, simulated orders and live restrictions |
| test_panel_ui.py | Automatic quantity, remaining budget, alerts and submission payload at four widths |
| test_server.py | Paper stops and targets, mock live lifecycle, duplicate prevention and disarmed rejection |

## Deployment results

The [Day 5 GitHub checks](https://github.com/Imakishankr/Trading-Pulse/actions/runs/51249576063) and all eleven local suites passed on commit 795ec3a. The Ubuntu staging directory passed the archive checksum, service compatibility, risk, portal and mock broker checks.

The guarded upgrade backed up the prior files and installed v0.8.0. The service reported active and enabled. The installed server, desk and journal scripts matched the release. Desktop and HTTPS Wi-Fi sign-in pages returned HTTP 200. Anonymous requests for state and portfolio returned HTTP 401 on both.

The ticket was exercised in Chromium at 390, 768, 1024 and 1440 pixels with mocked submissions. No account trade was started during verification. A signed-in physical phone test remains open.
