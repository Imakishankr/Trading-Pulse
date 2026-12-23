# Day 7 · Market intelligence

23 December 2026 · [v1.0.0](https://github.com/Imakishankr/Trading-Pulse/releases/tag/v1.0.0) · [Journal](README.md)

## Where to look

| Feature | Screen | Interpretation |
| --- | --- | --- |
| Candle patterns | Stock charts → Candle patterns & levels | Latest completed daily bar and matches in the last ten sessions |
| Support and resistance | Stock charts | Lowest low and highest high in the 20 sessions preceding the latest completed bar |
| Market sentiment | Dashboard | Percentage of recent sampled stocks advancing minus percentage declining |
| Sector strength | Dashboard | Sector daily return less NIFTY 50 daily return in percentage points |
| Strategy rankings | Strategy lab | Sort by net profit, smallest drawdown or win rate and select a row to inspect it |
| Personal alerts | Market alerts | One notification on the first qualifying server sample |
| Activity | Users & permissions → User activity | Owner-only valid session counts and the latest 200 recorded actions |

## Reading the analysis

Daily chart analysis excludes today in IST and uses the loaded history. A doji has a body at most 10% of its high-low range. Hammer and shooting-star shapes require a non-doji body, one wick at least twice the body and the opposite wick at most half the body. Engulfing requires opposite candle directions and full coverage of the preceding body. An inside bar has a strictly lower high and higher low. Flat bars are ignored. Shapes alone give no trend confirmation.

Sentiment uses the dashboard’s 20-stock NSE sample. The denominator includes unchanged stocks. At least ten quotes must be available. Scores at or above +20 are positive and at or below −20 are negative. Other scores are mixed. The score excludes news and social media. Relative strength compares IT, Auto, Pharma, Metal, FMCG and Bank with NIFTY 50. Failed quotes and observations older than 180 seconds at scan time are excluded. Without a recent benchmark the ranking stays empty.

Strategy rankings use the same historical window and cost inputs as the [Day 4 lab](day-04.md). Zero-trade rows appear last without a rank. Ties retain the strategy list order. Review the number of exits, drawdown and costs before comparing results. The ranking is historical and cannot establish future performance.

## Alerts

1. Sign in, select **Market alerts**, select NSE or BSE and enter the exchange ticker without a suffix.
2. Choose price, RSI 14, EMA 9 minus EMA 21, MACD histogram or VWAP. Choose an inclusive upper or lower condition and enter a threshold.
3. The server checks during regular weekday hours from 09:15 to before 15:30 IST. A new pass starts about 30 seconds after the prior pass finishes. Network delays can lengthen that interval. Matching symbols share one request per pass. Data must be recent within 30 seconds and indicators must have a current completed one-minute candle.
4. A rule can trigger on its first check. No crossing from the other side is required. The notice appears on the portal and survives logout and service restarts. In-memory check timestamps reset after restart. Remove fired rules to dismiss or create a new rule to rearm. The limit is 20 rules including triggered entries. Disabling an account clears its rules.

Public data can be missing or delayed. No holiday calendar, SMS, email or device push is included. Alerts do not create or modify orders.

## Owner visibility

The searchable activity history records successful sign-ins and explicit sign-outs, user changes, shared list edits, risk limit changes, alert edits and paper submissions or halt requests. It excludes passwords, tokens, balances, alert thresholds and trade details. Session counts represent valid sessions, including browsers that closed without signing out. The history summarizes portal activity. It does not track broker execution.

## Deployment and verification

Update the VM package with the guarded installer. Update the Windows checkout and restart wifi.py so the relay allows authenticated POST requests to /alerts. Keep the existing TLS key and certificate. Verify both entry points and confirm signed-out access to alerts is rejected.

Run the [CI workflow](../../.github/workflows/check.yml). test_intelligence.py covers coverage thresholds, sector ordering, validation, cached quotes, shared fetches, restart and concurrent removal. test_portal.py checks account isolation and relay authorization. test_ui.py exercises candle shapes, prior-only levels and ranked strategy selection. test_panel_ui.py exercises dashboard context, owner activity and alert forms at four widths.

## Verification and release

All 13 local suites and seven Ubuntu staging suites passed. GitHub checks passed on the [branch](https://github.com/Imakishankr/Trading-Pulse/actions/runs/51253030574), main and the v1.0.0 tag for commit be12e36. The release includes the archive and SHA-256 checksum. A public data check returned eligible observations for all 20 sample stocks and six sector indices.

The guard initially blocked installation because paper trades were active. After the user managed those positions, the guard passed. A private state backup and application backup were made before the service upgrade. Ubuntu reported v1.0.0 active and enabled. Ten installed application files matched the staged package.

The Windows HTTPS relay was restarted with the new alert route. Both login pages responded. Anonymous account, portfolio and alert requests returned HTTP 401 on desktop and Wi-Fi. The desktop chart contained the candle study and ranking controls. The Wi-Fi chart required sign-in.

Browser tests used mocked data at phone and desktop widths. Signed-in testing on a physical phone and a real market-triggered alert in a production account remain unverified. Broker execution remains mock-tested only.
