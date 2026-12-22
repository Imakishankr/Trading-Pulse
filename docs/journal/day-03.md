# Day 3 · Stock scanner

22 December 2026 · [v0.5.0](https://github.com/Imakishankr/Trading-Pulse/tree/v0.5.0) · [Journal](README.md)

## Universe and refresh

The authenticated scanner checks NSE tickers from the [NIFTY 50 constituent file](https://archives.nseindia.com/content/indices/ind_nifty50list.csv) downloaded on 22 December 2026. Review the list in scanner.py after index changes. BSE listings remain available on the trading desk.

Opening the tab requests a shared batch of public Yahoo Finance snapshots with three workers. While visible, the browser checks progress every three seconds. The next batch can start 30 seconds after completion. Existing rows remain visible until replaced. Missing or delayed feeds can leave no ranked results. Session checks use weekdays and regular IST hours without a holiday calendar.

## Reading a result

- A completed 1m close above the preceding 20 highs marks a breakout. A close below the preceding 20 lows marks a breakdown. A volume ratio of at least 2 against those 20 bars is flagged separately.
- The 5m series combines complete five-minute groups. The latest 34 bars on each timeframe must be consecutive. The earliest alignment is 12:05 IST. EMA 9 versus 21, RSI 14 above 55 or below 45, MACD 12/26/9 histogram and price versus session VWAP each contribute +1, 0 or −1.
- Both timeframes must reach +2 or higher, or both must reach −2 or lower. The score counts the matching votes out of eight. Equal scores sort alphabetically. Only quotes within 30 seconds during regular hours qualify. Cached fallback data is excluded. Scores have no calibrated win probability.
- Expand a result for individual values and candle start times. Historical labels remain available on delayed rows. A bearish reading offers no short order.
- Choose a list in Watchlists before saving a result. Paper review selects a ranked bullish stock and opens the existing 1m Trend + RSI panel in public paper mode. The ticket does not enforce the scanner’s 5m votes. Applying levels and starting a strategy remain separate decisions.

## Verification and installation

Local tests cover rising and falling prices, incomplete candles, quote failures, staleness, zero volume, restricted routes and paper review at four widths. Run the tests in the [README](../../README.md). The package includes scanner.py and scanner.js. VM installation is a separate step. Confirm VERSION and the active service after running upgrade.sh.

An earlier upgrade exited without a useful message. The script now identifies the failing line and accepts a disabled Waiting paper strategy with no fill, pending exit or parent order. Enabled, armed and open states still block installation.

## Initial deployment · v0.5.0

The actual blocker was an enabled paper entry waiting for a fill. With owner approval, the installer wrapper rechecked the unfilled paper state, backed it up, disabled that entry and ran the guarded upgrade. The service moved from 0.4.0 to 0.5.0 and is active and enabled. The installed scanner and dashboard files matched the tested archive.

The staged Ubuntu batch returned 50 recent public quotes before 12:05 IST. No stock had the full 5m history yet. Ranking behavior was verified with synthetic candles. GitHub Actions passed for the feature branch, main and release tag. The desktop and shared dashboard returned HTTP 200. Anonymous scanner requests returned 401 on the desk and 404 on the relay.

## Scanner follow-up · v0.5.1

At 11:55 IST all 50 quotes were recent but none had enough completed candles. Added a warm-up explanation, quote counts and a reset for empty filters. The ranking rules remain unchanged.

## Team access · v0.6.0

Added the same login and permission-aware interface for PC and Wi-Fi, replacing the public HTTP launcher. Tested delegated account changes, paper versus live restrictions, revoked sessions and relay origin checks. See the README for certificate setup and shared account boundaries.

## Deployment checklist

- [x] Published [v0.6.0](https://github.com/Imakishankr/Trading-Pulse/releases/tag/v0.6.0) with its archive and SHA-256 checksum. All nine local suites and the [GitHub checks](https://github.com/Imakishankr/Trading-Pulse/commit/580b68eaa886dbf58ee7d952a0062b18fdaa0325/checks) passed.
- [x] Verified Ubuntu service startup, installed files and boot enablement.
- [x] Replaced the Wi-Fi HTTP viewer with HTTPS. Verified the sign-in page using the local certificate. Anonymous requests to protected data returned 401 and the former Wi-Fi data route returned 404.
- [x] Checked the five permission controls and tested access restrictions, user disabling and session revocation with temporary accounts. Only the owner can manage accounts or control real orders. Paper traders share a single strategy slot.
- [ ] Confirm certificate trust and a delegated login on a physical phone. Check that the visible sections match the granted permissions.
- [ ] Verify rankings against public quotes after the 12:05 IST warm-up. Earlier tests used synthetic candles for ranking logic.

See [Wi-Fi setup](../../README.md#wi-fi-and-local-pc) and [permission details](../../README.md#users-and-permissions).
