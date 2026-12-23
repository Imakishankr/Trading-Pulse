# Day 2 dashboard guide

Sign in through the [private SSH tunnel](http://127.0.0.1:8771/). The dashboard opens first. Switch themes in the header. The browser stores the theme locally. The Wi-Fi relay now shares the market overview and stock charts with phones and PCs. Paper results and service health stay private.

## Read the market

- **Benchmarks** — Select NIFTY 50, NIFTY Bank or SENSEX. Focus shows index points. Compare shows percentage change against each index's own previous close. Select 30 minutes, one hour or the reported session. Move across the chart to inspect observations. A delayed series can end before the others. Lines connect available points and gaps can occur.
- **Sector map** — Select a tile for its reported price and time. IT, Auto, Pharma, Metal, FMCG and Bank represent six NSE indices. Color intensity reflects the magnitude of change, with red for declines and green for gains.
- **Breadth** — The dashboard counts advancing, flat and declining stocks among a fixed sample of 20 NSE listings. Expand the sample to see the tickers. A quote must have a previous close, have succeeded at last fetch and be no older than 180 seconds at the scan. The count can drop to zero outside trading hours. It does not represent the entire exchange or a trading signal.
- **Movers** — Up to five positive and five negative changes are shown. Select a row to load the NSE symbol in Strategies. Review the price band and apply a paper ticket separately. Clicking a mover does not submit an order.
- **Clock** — The next regular weekday open or close is calculated in IST using 09:15 and 15:30. See [NSE market hours](https://www.nseindia.com/market-data/market-timings). Holidays, special sessions and exchange halts are not detected.

## Paper account

Realized today is the gross sum of priced paper exits dated today in IST from the retained journal. Unpriced exits are counted separately. The journal retains up to 500 closed paper trades. Open value equals the sampled price times quantity. Unrealized P&L equals price minus simulated fill, times quantity. Missing, errored or old position checks show a dash. Open **My portfolio** for personal virtual cash and aggregate equity. Broker holdings are excluded. See the [Day 6 guide](journal/day-06.md). Fees, taxes and slippage are excluded.

## Monitoring and recovery

The private state request runs every four seconds. System health shows the HTTP service, uptime of the Pulse process and time since the last completed strategy cycle. After 45 seconds without a cycle, investigate. A valid heartbeat cannot confirm fills or broker connectivity.

The dashboard requests a shared snapshot every 15 seconds and polls every two seconds while a scan runs. Reload requests the latest snapshot. One worker group with at most four requests at once refreshes 28 distinct symbols at most once per minute while requested. The same Bank quote is reused. Benchmark observations over 30 seconds old are labelled delayed. Failed refreshes retain any last known observation with a cache label. Index data comes from Yahoo Finance. The dashboard does not change trading freshness rules.

| Symptom | Check |
| --- | --- |
| Cannot open the login page | On Ubuntu run sudo systemctl status pulse. On Windows follow the [tunnel recovery steps](../deployment/README.md). |
| No recent movers | Check the coverage count, quote times and scheduled hours. Never infer zero market activity from an empty sample. |
| Missing benchmark | Open System health. Check the last reported timestamp and failed-source count. A provider failure may affect only one index. |
| Cycle delayed or desktop disconnected | Check sudo journalctl -u pulse -n 50. Verify any broker position independently before restarting. |
| Signed out during upgrade | Restarting expires the owner session. Sign in again with the existing account. |

## Verification

Use Python 3.12 and the application requirements. Run the six Python suites listed in the [README](../README.md). For browser checks use a development virtual environment.

    python -m pip install playwright
    python -m playwright install chromium --only-shell
    python test_panel_ui.py
    python test_preflight.py

The first browser check uses a deterministic fixture at 390, 768, 1024 and 1440 pixels. The second calls the public provider with a temporary account on an isolated local HTTP server. It requires a network connection. No broker loop is started. Screenshots are local to dist. CI uses the offline tests only.

After deployment check the login page, unauthorized responses on /overview and /state, a blocked mobile /overview request, and normal mobile chart access. After signing in, verify the version in System health, the quote timestamps and the prior watchlists. Never use a live order as a smoke test.

## Upgrade and rollback

Run the checksum and code-only upgrade procedure in the [README](../README.md). Keep the printed backup directory. An upgrade restarts Pulse. Confirm the strategy is idle and live arming is cleared first. If rollback is needed, stop the idle service, copy the backed-up code into /opt/pulse, and start the service again. Do not overwrite /var/lib/pulse or /etc/pulse.env. This version introduces no state migration.
