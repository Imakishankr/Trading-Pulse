# Trading Pulse

[Stock news sentiment](docs/market-wire.md#stock-news-sentiment) · Filter NIFTY 50 symbols by news tone and review conflicting paper setups. Holiday notices include the weekday.

[Market Wire](docs/market-wire.md) · Follow exchange filings, RBI releases and financial headlines. Inspect temporary news holds in the paper scanner.

[Adaptive paper filter and market notices](docs/adaptive-filter.md) · See how prior results can turn weak Fast Movers into WAIT, compare withheld outcomes and read scheduled NSE notices.

[Prediction performance](docs/prediction-performance.md) · Audit fast-mover BUY and SELL signals, target and stop hits, net win rate and simulated profit after costs.

[Fast movers guide](docs/fast-movers.md) · Screen NIFTY 50 moves, inspect BUY, SELL or WAIT reasons, and review paper entry, stop and target levels.

[![Pulse checks](https://github.com/Imakishankr/Trading-Pulse/actions/workflows/check.yml/badge.svg?branch=main)](https://github.com/Imakishankr/Trading-Pulse/actions/workflows/check.yml)
[![Latest release](https://img.shields.io/github/v/release/Imakishankr/Trading-Pulse)](https://github.com/Imakishankr/Trading-Pulse/releases/latest)

Self-hosted NSE and BSE stock research and paper trading for a local PC and trusted Wi-Fi devices. Scan stocks, compare strategies and review simulated trades in separate user portfolios.

**Start here** · [Illustrated guide](docs/Trading-Pulse-User-Guide.pdf) · [Releases](https://github.com/Imakishankr/Trading-Pulse/releases) · [Changelog](CHANGELOG.md) · [Roadmap](TODO.md) · [Project journal](docs/journal/README.md)

**Project policies** · [Security](SECURITY.md) · [Contributing](CONTRIBUTING.md) · [Community guidelines](CODE_OF_CONDUCT.md)

See the [Day 11 security deployment report](docs/journal/day-11.md#security-update) for the Ubuntu and Windows relay fixes, backup checks and test results.

> **For research and simulation.** Public quotes may be delayed. Historical results do not establish future performance. Keep broker trading disarmed during testing. The code is public, but the portal is intended for a private network. Never forward it directly to the internet.

The six-page guide uses fictional prices. Replace YOUR-HOST with your own trusted relay address. Use the current guide above rather than deployment examples in older archives.

**Copyright** — All rights reserved by the respective copyright holders. No open-source license is granted. See the [GitHub licensing guide](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/licensing-a-repository).

## Project status

**Day 11 · v1.4.0** — Open **System health → Market data quality** to compare TCS quote freshness, missing minutes, failed requests and historical coverage for NSE and BSE. The recorder is read-only. Kite monitoring is opt-in and requires a licensed session. See the [initial coverage report and operating notes](docs/journal/day-11.md).

**Day 3 deployed · v0.6.0** — The NIFTY 50 scanner and paper review are available on PC and trusted Wi-Fi devices. The owner manages [users and permissions](#users-and-permissions). See the [Day 3 checklist](docs/journal/day-03.md#deployment-checklist) for verification and remaining device checks.

**Day 4 deployed · Strategy lab** — Open [Strategy lab](http://127.0.0.1:8771/charts#lab) from the portal on PC or use the same menu on Wi-Fi. Choose the stock and exchange above the chart. Compare three long-only rules against buy and hold, change costs and export simulated trades. See the [method and limitations](docs/journal/day-04.md).

**Day 5 · Paper risk controls** — Open [Trade ticket](http://127.0.0.1:8771/#ticketBox) with paper permission. Set a daily cap as owner, choose automatic share sizing or enter a quantity, and optionally set a trailing distance. See the [risk rules and test cases](docs/journal/day-05.md).

**Day 6 deployed · Independent paper portfolios** — Open [My portfolio](http://127.0.0.1:8771/#positions) or select it on the Wi-Fi portal. Each paper user starts with ₹1,00,000 in simulated cash. View equity, available cash, reservations and individual positions. See the [Day 6 guide](docs/journal/day-06.md) for settlement, migration and tests.

**Day 7 deployed · Market intelligence** — The dashboard measures sample breadth and ranks six sectors against NIFTY 50. Stock charts identify daily candle patterns and support and resistance. Strategy lab ranks historical simulations. Create private [Market alerts](http://127.0.0.1:8771/#alerts) or open **Users & permissions → User activity** as the owner. Read the [Day 7 guide](docs/journal/day-07.md) for thresholds, data limits and tests.

**v1.0.1 · Performance** — Chart history loads on selection. Hidden tabs pause routine polling. When you return, refreshes resume. Ubuntu continues running paper strategies and alerts independently of the browser. See [performance checks](docs/performance.md).

**Day 8 · v1.1.0** — Select an NSE or BSE symbol in the trade ticket and open **Compare strategies**. Review momentum across three intervals and inspect indicator votes. Set estimated fees and slippage to re-rank the session replay. The personal journal now shows realized drawdown and losing streaks. See the [methods and limitations](docs/journal/day-08.md).

**Day 9 · v1.2.0** — Open Stock scanner for the automatic shortlist and breadth regime. In the paper ticket, choose Automatic for risk shortcuts. My portfolio shows open capital by ticker and Journal groups results by entry rules. Open Charts → Strategy lab for rolling walk-forward tests and simulated percentage trailing stops. Read [Day 9 methods and examples](docs/journal/day-09.md).

**v1.2.1 · Watchlist search** — In Charts choose NSE or BSE and type three characters of a ticker or company name. Try TAT, HDF or Tata Con. Tap a result or use the arrow keys and Enter. Escape closes suggestions. Exact tickers still work with the + button. Selection opens the chart in the current browser watchlist. Shared lists and order tickets are unchanged.

The VM caches the [NSE equity list](https://archives.nseindia.com/content/equities/EQUITY_L.csv) and [Kite BSE instruments](https://kite.trade/docs/connect/v3/market-quotes/) for six hours. Automatic matches use the browser's local list. Reload the page for a fresh directory request. If the directory cannot load, saved tickers remain searchable. Some symbols lack sufficient chart history.

**Search NSE MCP** sends the typed query to the official [NSE Bhavcopy MCP](https://www.nseindia.in/nse-mcp) only when clicked. Pulse displays only symbols also found in the NSE directory. This optional lookup is for informational use. MCP prices do not enter the trading engine. Update Ubuntu and restart the updated Windows Wi-Fi relay for the new search routes.

**Day 10 · v1.3.0** — Open Stock scanner → Signal research. The NSE research observer screens five-minute checkpoints, records the first qualifying setup per stock per day and scores a 30-minute hold. It cannot place trades. The four-session replay found three net wins in seven signals at 5 basis points per side. No 90% accuracy claim is supported. See [methods, results and operations](docs/journal/day-10.md).

## What you can do

| Screen | What it shows | Where to open it |
| --- | --- | --- |
| Dashboard | Benchmark charts, sector heatmap, sample movers, breadth and paper exposure | [Private overview](http://127.0.0.1:8771/#overview) |
| Stock scanner | Ranked NSE signals, volume and watchlist shortcuts | [Private scanner](http://127.0.0.1:8771/#scanner) |
| My portfolio | Personal cash, equity, win rate, active entries and individual exits | [Positions](http://127.0.0.1:8771/#positions) |
| System health | Service uptime, strategy heartbeat and index feed checks | [Health monitor](http://127.0.0.1:8771/#system) |
| Strategy desk | Entry band, share quantity, stop, target, position and event history | [Desktop](http://127.0.0.1:8771/) through the SSH tunnel |
| Market charts | NSE and BSE prices with separate timestamps, volume, candles, EMA, RSI and MACD | [Desktop charts](http://127.0.0.1:8771/charts) or the authenticated Wi-Fi portal |
| Daily backtest | Historical simulated trades, profit and loss, and win rate using daily signals | Below the chart |

**Start in public paper mode.** No broker login is needed. Public prices come from Yahoo Finance and can be delayed. If a quote is cached or more than 30 seconds old, the public strategy pauses simulated fills. The daily backtest never sends orders.

Live trading is locked by default. We tested the Kite Connect order path with simulated broker responses only. See [the operating limits](#live-mode) before considering any broker connection.

See [Dashboard guide and test plan](docs/dashboard.md) for quote timing, P&L definitions, controls and failure handling.

## How the pieces fit together

1. The Ubuntu service runs the strategy loop and serves the private dashboard on the VM's loopback port 8770. Its state survives a service restart.
2. The Windows host forwards local port 8771 to the VM over SSH. The desktop browser uses this tunnel.
3. Windows serves the signed-in portal over HTTPS on the configured LAN address. The SSH tunnel must stay running.
4. The optional private Model Context Protocol (MCP) bridge connects the strategy service to Kite Connect. Public paper mode skips broker calls.

| If you want to change… | Start with |
| --- | --- |
| Price sources, candle history or freshness checks | [market.py](market.py) and [app.py](app.py) |
| Charts and quote display | [index.html](index.html) and [prices.js](prices.js) |
| Strategy form, execution rules or saved state | [desk.html](desk.html) and [server.py](server.py) |
| Broker login and order handling | [login.py](login.py) and [bridge.py](bridge.py) |
| Mobile access restrictions | [wifi.py](wifi.py) |
| Installation, upgrades or release archives | [install.sh](install.sh), [upgrade.sh](upgrade.sh) and [release.py](release.py) |

## Where to start

- **Restore the Windows connection** - Use the [deployment record and Windows profile](deployment/README.md).

- **First installation** — Follow [VMware deployment](#vmware-deployment), then [practice with a paper strategy](#practice-first).
- **Phone access** — Follow [Wi-Fi setup](#wi-fi-and-local-pc).
- **Development** — Run the [tests and package build](#development-and-packaging). Record each working day's results in the [project journal](docs/journal/README.md). Use the [changelog](CHANGELOG.md) for shipped versions.

## VMware deployment

Create an Ubuntu Server 24.04 LTS x86-64 guest in Workstation with OpenSSH enabled, network access, 2 vCPUs, 4 GB RAM and 25 GB disk. Keep the host awake, disable automatic suspend and enable time sync. NAT works for outbound requests. Check the public egress IP with your network provider. A static guest IP alone does not meet the broker requirement. Do not expose port 8770 publicly.

From PowerShell in the project directory, substitute the Ubuntu username and VM address.

    scp pulse-1.4.0.tar.gz user@VM_IP:
    ssh user@VM_IP

Inside Ubuntu run

    mkdir -p ~/pulse
    tar -xzf ~/pulse-1.4.0.tar.gz -C ~/pulse
    cd ~/pulse
    sudo bash install.sh
    sudo systemctl status pulse
    timedatectl status
    /opt/pulse/env/bin/python test_server.py

On first installation the installer generates snapshot.js from public data. If quotes are unavailable, retry before starting the service. The installer installs Python venv, downloads dependencies and starts a systemd service at boot. Run only on a trusted, single-user VM. The dashboard relies on localhost and SSH for access. Other accounts on that VM can also access it.

From Windows keep this tunnel open and browse http://127.0.0.1:8771. Closing SSH leaves the server running.

    ssh -N -L 8771:127.0.0.1:8770 user@VM_IP

## Users and permissions

The original console owner is the only administrator. Open **Users & permissions**, select **New user**, enter a unique lowercase username and a 15–128 character passphrase, choose permissions and save. Select an existing account to change permissions, reset its password or disable it. Saving invalidates its sessions. User records are stored in users.json beside owner.json, outside the release archive.

| Permission | Access |
| --- | --- |
| Dashboard | Market overview and system health |
| Scanner | Ranked NSE results |
| Watchlists | Read and modify shared lists |
| Journal | Read and export your own paper journal |
| Paper | View your paper portfolio and manage your own public-price simulations |

Every signed-in account has stock charts. Only the owner can manage users, use Kite or control live orders. The owner retains the original live lock. Balances, risk usage, trades and alerts are private to the signed-in account. Disabling an account or removing Paper cancels its waiting orders and requests simulated exits for its open positions. The owner sets a common cap amount. Each account consumes that cap independently.

## Wi-Fi and local PC

Keep the loopback SSH tunnel open and use http://127.0.0.1:8771 on the host. On Windows, set mobile.local.json to the host address and trusted subnet, for example `{"host":"192.0.2.10","subnet":"192.0.2.0/24"}`. Allow TCP 8780 only for this program and subnet. Never forward it to the internet.

For v1.0.1 update both Ubuntu and Windows. Restart the Windows wifi.py relay after updating to enable compressed transfers and scanner updates. Keep an existing valid certificate. For a new installation run python wifi_cert.py with cryptography installed once, then python wifi.py. Use https://192.0.2.10:8780 with your own IP. The self-signed server certificate lasts 180 days. Verify the SHA-256 fingerprint against the host and configure device trust before signing in. Share only the public portal.crt from the Windows LocalAppData PulseTLS folder. Never share portal.key. If a device cannot trust a self-signed leaf, use a trusted LAN certificate with the correct IP and matching key. Retire the old HTTP relay before starting HTTPS.

## Scanner list · v1.3.1

Sort by ticker, price, daily percentage change, votes, relative volume or quote time. Select a desktop column heading or use the sort controls on any device. Recent quotes come first and missing values sort last within each group. Day % uses the previous close. Relative volume compares the most recent complete minute with the average of its previous 20 minutes. Day volume is a separate figure.

Select a ticker or **Show all details** for the previous close, session high and low, total volume, completed minute close, prior 20-minute low and high, exact timestamp, and 1m and 5m EMA, RSI, MACD histogram and VWAP readings. The arrows above the RSI pair represent the net votes for each timeframe. Expand **Signal research** to see the separate observation record.

**High agreement** filters for at least seven aligned votes with relative volume of at least 1.5×. This includes both bullish and bearish alignment. It does not estimate the chance of a profitable trade. Delayed, cached and unavailable rows remain inspectable and are excluded from current signal filters. No changes were made to the research rules or order execution.

## Day 3 scanner

Sign in on PC or Wi-Fi with Scanner permission and open **Stock scanner**. Search for a symbol or select a filter. Expand a result for individual votes and candle times. **+ Watchlist** saves to the list selected in Watchlists. **Paper review** opens a fresh Trend + RSI review for a ranked bullish stock. Review the levels before applying a plan and starting a paper strategy.

The scanner shows quote coverage and warm-up progress. Rankings require 34 complete five-minute candles, available from 12:05 IST at the earliest. Read the [method and limitations](docs/journal/day-03.md) before interpreting a score. The Wi-Fi portal follows the same account permissions as the desktop.

## Development and packaging

Use Git and Python 3.12. Create a virtual environment and install requirements.txt. Run these tests without broker credentials.

    python test_server.py
    python test_risk.py
    python test_accounts.py
    python test_intelligence.py
    python test_dashboard.py
    python test_scanner.py
    python test_portal.py
    python test_market.py
    python test_indicators.py
    python test_mobile.py

For a local dashboard run python app.py --snapshot followed by python server.py. Open http://127.0.0.1:8770. Run python test_ui.py for the offline strategy lab tests. For Chromium interaction tests follow [browser test setup](docs/dashboard.md#verification).

Run python release.py from a clean checkout. It packages HEAD in dist with a SHA-256 checksum. Verify on Ubuntu with sha256sum -c pulse-1.4.0.tar.gz.sha256 in the download directory before extraction. Read CHANGELOG.md for the branching and release process.

For code-only upgrades extract the new package in a fresh directory, stop strategies, reconcile broker positions and disarm the server. Run sudo bash upgrade.sh. It checks the service state and copies replaced code to a backup under /opt. If recovery is needed, stop the service, restore those files, verify state and restart. Keep credentials and state outside the repository and backups of source code.

## Connect Kite

Use a Kite Connect application with quotes and order permissions and a redirect URL you control. For a loopback redirect use http://127.0.0.1:8781/ if accepted by your developer console. The browser can show a connection error there. Copy the full resulting URL to the hidden terminal prompt. Never send credentials in chat. Use only trusted redirect URLs.

    sudo /opt/pulse/env/bin/python /opt/pulse/login.py
    sudo systemctl restart pulse

This verifies the user ID, saves the token in /etc/pulse.env and clears live arming. The API secret is not saved. Repeat after session expiry, normally 06:00 IST the next day. Avoid restarting with open positions. Use sudo journalctl -u pulse for service diagnostics. Persistent state is /var/lib/pulse/pulse.json. Never restore an old snapshot or run two copies against the same account.

## Owner login and watchlists

The Ubuntu installer asks you to create a portal username (default pulse) and a separate 15–128 character passphrase. Use the private desk through SSH. The public mobile charts still show public data only. Sessions last eight hours at most and end on service restart. Signing out does not stop a strategy.

For local development run python owner.py before starting the service. The Ubuntu owner record lives in /var/lib/pulse/owner.json and contains a salted password hash. To reset it, first ensure trading is idle and disarmed. Run these commands from the VM and choose a new passphrase at the hidden prompt.

    sudo -u pulse env STATE_DIRECTORY=/var/lib/pulse /opt/pulse/env/bin/python /opt/pulse/owner.py
    sudo systemctl restart pulse

Create up to eight watchlists with 20 distinct symbols each. Choose an exchange, enter the ticker and select **Save selected stock**. Select a tile to open that stock. Shared lists and up to 500 completed paper trades per account persist in the VM state file and are excluded from source control.

## Entry and exit analysis

**Compare strategies** replays the selected stock's available completed one-minute bars. It compares Breakout + trend, Trend + RSI and MACD + VWAP. Breakout + trend requires a close above the preceding 20 highs, EMA 9 above EMA 21 and a close above session VWAP. A close below the preceding 10 lows or a bearish EMA trend gives an exit vote. This is a custom simulation preset, with no established performance advantage.

Each replay uses one share, the next available open after a qualifying signal, a 1.5 ATR stop and a 2R target. A gap through the stop uses the opening price. If both levels occur in the same candle and the open is between them, the stop takes precedence. Open positions are excluded. Replays bypass the paper ticket's entry band and may use delayed data. One session cannot establish expected returns.

The journal records new simulated fills only. Expand a trade to see its entry and exit conditions, timestamps, duration, planned stop and target, gross return, profit or loss and risk multiple. R equals initial risk measured from the actual simulated entry to the stop times quantity. Unpriced exits do not count toward performance metrics. Fees, slippage and liquidity are excluded. No trades are placed by watchlists or replay.

## Strategy panel

Choose an exchange and stock at the top of the desk. Select one or more of the following rules. The panel reads completed one-minute candles from the current reported session. Its intraday signals are independent of the charts' daily backtest.

| Rule | Buy vote | Sell vote | Minimum history |
| --- | --- | --- | --- |
| EMA 9 / 21 | EMA 9 above EMA 21 | EMA 9 below EMA 21 | 21 bars |
| RSI 14 | Above 55 | Below 45 | 15 bars |
| MACD 12 / 26 / 9 | Positive histogram | Negative histogram | 34 bars |
| Session VWAP | Close above VWAP | Close below VWAP | Positive volume |

All selected votes must agree. Neutral, missing or conflicting votes give Wait. So do cached quotes, quotes older than 30 seconds and missing prior-minute candles. A sell signal exits a long paper position. No short position is opened.

1. Compare the example price levels. The reference entry uses the last price, rounded to paise. The buy limit adds 0.1% rounded up. Stop options are 1.5 times Wilder ATR(14) below entry, the last five completed bars' low, or 1% below entry. These are simulation assumptions.
2. Pick a target at 1, 1.5, 2 or 3 times the distance between the limit and stop, added to the limit. For example, a ₹100 entry, ₹100.10 limit and ₹99 stop give a ₹102.30 target at 2 times risk.
3. Choose **Apply to paper ticket**, review or edit the fixed prices and quantity, then choose **Start strategy**. The engine checks the selected rules again on every eligible sample. A buy also requires a price inside the band. A stop, target or time exit still works without a sell vote when a fresh sample is available.
4. Changing the preview does not modify a running strategy. Review the position card for its saved rules. Clear the indicator plan for manual price-band mode. Mobile controls follow the signed-in account permissions.

The EMA, RSI and MACD calculations start with the session's available bars. Quotes may have gaps. VWAP uses typical candle price times volume. Indicator values can differ from a broker chart that carries previous sessions forward. See [indicator calculations](indicators.py) and [paper tests](test_indicators.py).

## Practice first

Choose NSE:SYMBOL or BSE:SYMBOL using the exact Kite tradingsymbol. Enter quantity and prices in rupees on the correct tick grid. Start in paper mode. Public paper mode uses Yahoo Finance prices up to 30 seconds old, with no broker login. Older or cached quotes pause simulated fills. Kite paper and live modes require Kite quotes. Each user can run ten simultaneous paper strategies, including multiple entries on the same symbol. Live trading retains one owner-only slot. Entries run on weekdays from 09:16 until 15:00 IST for the selected day. A trade within the configured band triggers a buy even if the first sample is already inside. No entry if price jumps over the limit. The sample must be at most 30 seconds old. No exchange holiday or special-session calendar is included.

Paper fills use sampled prices without fees, liquidity or slippage. The target and stop are evaluated at each poll. Exits are requested from 15:10. Select the individual trade in My portfolio to cancel a waiting entry or request a simulated exit. For live orders use the owner’s live controls and verify status directly in Kite. A paper position awaiting quotes can remain open.

## Live mode

Do not use with real funds until you independently validate order permissions, CO eligibility, broker responses, partial fills, stop behavior, reconnection and square-off. Live integration has only been mock tested. Confirm compliance with current broker rules and register the static public IP. No other trader or app should handle the same symbol concurrently.

For an explicitly authorized live session only, use sudoedit /etc/pulse.env to set ARM_DATE to today's IST date in YYYY-MM-DD format, then sudo systemctl restart pulse. Select Live and confirm the exact strategy. Clear ARM_DATE and restart after closing all trades. This lock controls new entries. Existing live strategies can still attempt exits.

Only eligible NSE cash intraday cover orders are supported. Maximum one live submission per IST day, 100 shares, ₹10,000 entry value and ₹200 planned risk. These are software limits, not guarantees. A limit buy includes a mandatory stop trigger. Target and time exits require the server and broker connection. The broker may reject an order or fail to fill a stop. Actual losses can exceed planned risk. No unattended operation is recommended.

If any confirmation is missing, a partial fill occurs, a stop is absent or the dashboard disconnects, immediately inspect and manage orders and positions in Kite. Ambiguous submissions are not automatically repeated. For unresolved state, stop the service after verifying broker positions and orders, preserve the state file and reconcile manually before restarting. Stopping the service does not cancel or flatten anything.

## References

- https://kite.trade/docs/connect/v3/user/
- https://kite.trade/docs/connect/v3/orders/
- https://support.zerodha.com/category/trading-and-markets/general-kite/kite-api/articles/static-ip
- https://support.zerodha.com/category/trading-and-markets/charts-and-orders/order/articles/what-are-cover-orders-and-how-to-use-them
