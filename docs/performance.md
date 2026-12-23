# Pulse v1.0.1 · Performance checks

## What changed

Chart tabs previously requested every seeded stock’s daily history at startup and every five minutes. The chart now refreshes the selected listing. The watchlist continues to request current intraday quotes while visible. Its daily sparklines can show the original snapshot until selected. Hover over a row for the sparkline date. Prices can still be delayed.

Hidden pages stop scheduling routine browser requests. In-flight requests can finish. Returning to the page resumes checks. Dashboard and system feeds run only in their views, and the trading desk only requests its quotes while visible. Monitoring and order processing on Ubuntu are independent of tab visibility.

The scanner still checks every three seconds when visible. A new batch, completed row or change in freshness invalidates the browser’s result version. Unchanged responses contain status instead of all rows. Access is checked on every request.

The VM compresses eligible market data and assets for clients accepting gzip. Private account state, journals and login responses remain outside this compression path. Restart the Windows relay after the VM upgrade to forward compression negotiation and scanner versions.

## Measurement and regression tests

Run python test_efficiency.py in the Playwright environment described in the README. It uses a deterministic 22-symbol fixture. The initial daily-history request count was 22 on v1.0.0 and 1 on v1.0.1. This measures history requests only. It does not measure total page load time. The same test verifies a simulated hidden interval, refresh on return, indicator reuse and eight concurrent requests sharing one provider download.

Run test_portal.py for byte-for-byte gzip round trips, explicit gzip opt-out, protected state and unchanged scanner responses through the relay. Run test_scanner.py to verify stale rows lose eligibility even if no new batch has arrived. Run test_preflight.py separately to check the public feed with an isolated login. No broker loop is started by the preflight.

## Ubuntu deployment verification for v1.0.1

The [release checks](https://github.com/Imakishankr/Trading-Pulse/actions/runs/51254809702) passed. The Ubuntu service was active and enabled after the guarded upgrade. The desktop and Wi-Fi HTTPS routes served sign-in and rejected anonymous state, scanner and portfolio requests with HTTP 401. The Wi-Fi check ran from the host PC.

| Response | Original bytes | Gzip bytes |
| --- | ---: | ---: |
| Charts | 25,628 | 10,944 |
| Snapshot | 312,867 | 114,173 |
| Prices | 10,363 | 4,659 |
| Sample NSE quote | 14,498 | 5,315 |

Each decompressed body matched the original. These measurements cover response bodies during one check. Market data sizes vary. No live orders were submitted.
