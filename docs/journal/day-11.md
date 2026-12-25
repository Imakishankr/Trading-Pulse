# Day 11 · Market data quality

25 December 2026 · [Pulse v1.4.0](https://github.com/Imakishankr/Trading-Pulse/releases/tag/v1.4.0) · [Work remaining](../../TODO.md#day-11)

## Where to look

Sign in with dashboard permission and open **System health → Market data quality**. The read-only worker follows the same instrument, TCS, on NSE and BSE. This controls for the company when comparing feeds. One stock cannot establish exchange-wide reliability. The worker runs while the Ubuntu service is up, even without a browser. No order, scanner or recommendation consumes the new database.

## Initial coverage on 25 December

The exchanges were closed for Christmas. We queried historical public data in an isolated Ubuntu process. The 365-day report excludes today. The public minute request covers only five recent sessions. Adjusted daily closes and corporate actions are never used to manufacture minute bars.

| TCS | Daily closes | Adjusted closes | Corporate actions | Minute bars | 24 Dec missing / expected |
| --- | ---: | ---: | ---: | ---: | ---: |
| NSE | 246 | 246 | 4 | 1,875 | 0 / 375 |
| BSE | 244 | 244 | 4 | 1,819 | 3 / 375 |

The daily counts are available observations, with no claim that every scheduled date is present. A gap can reflect missing data or no reported trade. A full year of one-minute history and a live full-session measurement remain outstanding. The next scheduled full session is Monday 28 December 2026, 09:15 to 15:30 IST. Keep the VM and Pulse service running for the entire window. If they stop, observed slots remain partial. The dashboard retains the previous session during the next regular session.

## Measurement rules

- Poll Yahoo Finance for TCS.NS and TCS.BO every 30 seconds. Validate the provider symbol, exchange and INR currency. One session spans 750 slots. A recorded failed poll counts as an attempted slot. Fresh samples are counted separately.
- Quote age is measured at receipt against the provider's last trade time. Median and nearest-rank p95 include stale quotes. The accepted interval is −2 to 30 seconds. Allow up to two seconds of clock skew and floor those ages at zero in the distribution. Reject future and regressing timestamps. Keep the VM clock synchronized.
- An outage episode is a consecutive run of unavailable public requests. This differs from a WebSocket disconnect. A powered-off VM leaves unsampled slots. Historical backfill cannot reconstruct quote age.
- Missing minutes compare observed closed bars to elapsed regular minutes. Backfilled bars can repair gaps. The monitor does not interpolate. Same-minute duplicates cannot create extra rows.
- The calendar covers scheduled 2026–27 regular equity closures. It excludes special sessions, including Muhurat trading. Refresh the list when exchanges announce changes. The schedule gates dashboard countdowns, scanner eligibility, alerts, research and waiting entries. It does not block exits.

## Optional read-only Kite stream

The public recorder operates without a broker account. The [Kite API plans](https://zerodha.com/products/api/) distinguish personal access from WebSocket and historical access. [Full-mode WebSocket packets](https://kite.trade/docs/connect/v3/websocket/) support five levels of market depth. The recorder stores sampled prices only. Actual entitlement, instrument availability and historical retention for this account remain unverified.

The connector defaults to disabled. After confirming a licensed session, the administrator can set PULSE_KITE_MONITOR=1 in the protected Ubuntu service environment using existing KITE_KEY, KITE_TOKEN and KITE_USER values. Do not put credentials in Git or chat. Do not change ARM_DATE. Restart only when safe for existing trades. A session renewal or token mapping change requires a safe service restart.

The observer checks the account identity and resolves the exact exchange equity tokens before subscribing. It resubscribes on reconnect. It rejects duplicate trade seconds, so bars are sampled and may miss intervening prices. It does not infer volume or reconstruct ticks lost during a disconnect. Discard and disconnect counters reset on restart. Public and Kite data stay separate. A stream failure never substitutes public quotes for licensed quotes.

## Operations

The worker stores public samples, provider-reported minute OHLCV, separate raw and adjusted daily closes, action payloads and independent stream bars in feed-health.sqlite3 under the service state directory. Instrument IDs include the exchange. Public timestamps are Unix seconds and dates use IST. The database stays outside Git. Back it up via SQLite's backup API. Records currently accumulate without automatic deletion. Review disk usage during maintenance.

The historical refresh runs outside the session and retries failed requests after 30 minutes. Public access can be delayed, incomplete or rate-limited. Before wider use confirm data access and redistribution rights. A complete polling record is not a guarantee of freshness.

## Evidence and sources

Run `python test_feed_health.py` for the offline calendar, missing-minute, sample coverage, malformed exchange, repeated tick, clock skew, ordering and simulated reconnection checks. The panel is exercised at 390, 768, 1024 and 1440 pixels in `test_panel_ui.py`.

Calendar references include the [2026 NSE capital market circular](https://nsearchives.nseindia.com/content/circulars/CMTR71775.pdf), [January amendment](https://nsearchives.nseindia.com/content/circulars/CMTR72260.pdf) and [Zerodha market holiday calendar](https://zerodha.com/marketintel/holiday-calendar/).

## Deployment verification

Commit 57faca6 passed all 16 local regression suites, the isolated sign-in and public-data preflight and [GitHub Actions](https://github.com/Imakishankr/Trading-Pulse/actions/runs/51726836778). Seven staged Ubuntu suites passed. The installer verified the archive, backed up the service and state, and installed v1.4.0. The service was active and enabled, with zero restarts reported. The updated files matched the release. The recorder created its database with owner-only permissions. Desktop and trusted HTTPS routes served sign-in and denied anonymous requests to the private overview, scanner, state and portfolio.

The production check took place on a holiday. No full live session, licensed stream, physical phone or broker order was tested.

## Security update

On 25 December 2026, the Ubuntu service and Windows HTTPS relay received [commit ad60525](https://github.com/Imakishankr/Trading-Pulse/commit/ad60525). The application still reports v1.4.0. Use the commit to distinguish this deployment from the original release tag.

### What changed

- The application and dashboard map static requests to an explicit list of files.
- The HTTPS relay and legacy chart relay select response types locally. Only the HTTPS relay was running during deployment.
- The HTTPS relay forwards a session cookie only when a successful login or logout returns the expected cookie format. It adds `Secure` and preserves `HttpOnly` and `SameSite=Strict`. An unexpected cookie on an otherwise successful login or logout produces HTTP 502.

### Backup and rollout

Before installation, the Ubuntu backup captured the application, service configuration and state. Both SQLite backups passed integrity checks. The archive and database checksums verified successfully. The installer also saved a separate copy of the previous application files and retained the active-trade guard.

The Windows backup included relay source, configuration, the public certificate and a rollback archive. File checksums and the archive integrity test passed. The TLS private key stayed in place and its checksum was unchanged. Backup locations and recovery material remain private.

### Verification results

| Check | Observed result |
| --- | --- |
| Windows regression and isolated preflight | All 16 suites passed. Sign-in, public quotes, navigation and sign-out passed with an isolated account. |
| Staged Ubuntu tests | Portal, mobile, market and account suites all passed. |
| Installation | The uploaded archive matched its SHA-256 digest. Both updated Ubuntu modules matched the staged files. The service was active and enabled with zero automatic restarts reported. |
| Desktop and HTTPS access | Both sign-in pages returned HTTP 200. Anonymous overview, state, scanner and portfolio requests returned HTTP 401 on both routes. |
| Relay restart | HTTPS certificate validation passed. The sampled relay responses included `nosniff` and issued no session cookies. |
| Chart access | The desktop route served chart HTML and price JavaScript with the expected types. The HTTPS relay required authentication for both. |

Production checks ran from Windows without signing in. No orders were placed or cancelled. A physical phone login and a full restore from backup remain untested.
