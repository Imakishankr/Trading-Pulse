# Trading Pulse to-do list | Days 11–20

**Next up — Day 11.** Measure the current feed before changing providers. Start with a read-only quote recorder and a replayable test fixture. The licensed feed depends on data access for both exchanges. Work on fixtures and failure handling can begin without credentials.

[README](README.md) · [Completed work](docs/journal/README.md) · [Day 10 evidence](docs/journal/day-10.md) · [User guide](docs/Trading-Pulse-User-Guide.pdf)

## Starting point

The v1.3.1 product review rated Pulse **6.5/10 overall**, **8.5/10 for paper trading**, **9.5/10 for customization**, **4/10 for stock recommendations** and **4/10 for live readiness**. These are subjective planning estimates. The 9.5/10 ambition is a design goal. We will judge progress by measurements, user testing and recovery drills.

The review used TradingView for charting, Dhan for screening, Zerodha Kite for execution, FYERS for chart workflows, Upstox for strategy tools, Angel One for research and Groww for accessibility as reference points. The comparison covered selected products and did not test every Indian broker.

**Evidence gap.** In the [initial replay](docs/journal/day-10-results.json), R1 produced 3 net wins from 7 observations across four sessions with 5 basis points of assumed costs per side. Mean return was −0.067%. The earlier screen recorded 57 wins from 157 observations under the same cost assumption. Neither sample establishes an improvement or 90% accuracy. Keep R1 observation-only. Track prospective results separately from historical tests.

## How to use this plan

Days are work milestones. Data collection may span many trading sessions. Check a task only when its test passes. Record what is blocked and link evidence in the [daily journal](docs/journal/README.md). The scores below preserve the original ambitions and do not count as acceptance criteria.

| Day | Focus | Target / 10 | Status |
| --- | --- | ---: | --- |
| [11](#day-11) | Market data | 7.0 | Next |
| [12](#day-12) | Scanner and stock research | 7.5 | Planned |
| [13](#day-13) | Interactive charting | 8.0 | Planned |
| [14](#day-14) | Portfolio and risk | 8.3 | Planned |
| [15](#day-15) | Visual strategy builder | 8.5 | Planned |
| [16](#day-16) | Machine learning and validation | 8.7 | Planned |
| [17](#day-17) | Broker execution and reconciliation | 9.0 | Planned |
| [18](#day-18) | Mobile installation and alerts | 9.1 | Planned |
| [19](#day-19) | Security and recovery | 9.3 | Planned |
| [20](#day-20) | Independent readiness review | 9.5 | Planned |

## Day 11

### Market data and reliability

- [ ] Measure NSE and BSE separately over a full session. Record quote age at the median and 95th percentile, missing minutes, stale rejections and disconnects. Include the current public feed as a baseline.
- [ ] Confirm provider coverage, licensing, historical retention and depth availability. Connect a read-only WebSocket feed where entitled. Keep credentials outside Git and label every fallback.
- [ ] Store timestamped intraday history with instrument IDs, exchange calendars and corporate action records. Preserve raw and adjusted series separately. Publish a coverage report against the 12-month goal.
- [ ] Replay dropped, duplicate, late, reordered and wrong-exchange ticks. Disconnect and reconnect during a candle. Verify no duplicate bars, no silent switch to delayed data and no eligible stale signals.

## Day 12

### Scanner and stock research

- [ ] Compare R1 with a separately versioned candidate using sector rotation, relative strength, opening-range breakouts, unusual volume, volatility filters and support/resistance. Show 5m, 15m, 1h and daily evidence.
- [ ] Explain every selection and rejection. Keep a no-trade outcome for missing evidence. Show the sample size, date range and measured results beside any historical confidence estimate.
- [ ] Log all eligible and skipped observations, entry and exit assumptions and quote age. Test that future bars cannot change an earlier signal. Freeze the rules before collecting the holdout.

## Day 13

### Interactive charting

- [ ] Add synchronized timeframes, crosshairs, zoom, saved layouts, drawings and entry, exit and stop overlays.
- [ ] Verify candle boundaries and indicators against fixed NSE and BSE fixtures, including gaps and corporate actions. Show the timestamp of the latest complete bar.
- [ ] Test mouse, keyboard and touch controls. Measure chart load time and interaction latency against v1.3.1 on the same dataset.

## Day 14

### Portfolio intelligence and risk

- [ ] Add account-level equity and drawdown curves, sector exposure, concentration and risk remaining across concurrent positions.
- [ ] Report realized and unrealized P&L separately. Include expectancy, profit factor, maximum drawdown, Sharpe and Sortino with documented return frequency and assumptions.
- [ ] Compare against NIFTY 50 over matching dates and by market regime. Reconcile a known ledger to the paise and test missing quotes, zero volatility and user isolation.

## Day 15

### Visual strategy builder

- [ ] Build a visual editor for entry conditions, timeframes, exits, risk limits and trailing stops. Provide a plain-language preview and save immutable rule versions.
- [ ] Keep drafts private and default to simulation. Reject contradictory rules and invalid sizing before activation.
- [ ] Replay identical candles through the builder and paper engine. Match signals, costs and outcomes. Verify a saved strategy survives restart and can be rolled back.

## Day 16

### Machine learning and independent validation

- [ ] Compare a simple baseline, frozen R1 and candidate models using chronological walk-forward splits. Exclude overlapping labels across splits. Reserve untouched dates for final evaluation.
- [ ] Track progress toward 12 months of intraday history and 1,000 prospective observations. Report distinct sessions, correlation, missing outcomes and regime coverage. Count only genuine intraday observations toward that goal.
- [ ] Publish precision, trade frequency, calibration, uncertainty, average win and loss, net expectancy and drawdown after brokerage, taxes and slippage. Compare matched periods with the baseline.
- [ ] Record a decision to retain, revise or reject each candidate. Keep weak or under-sampled models in research. Any revision needs fresh unseen data.

## Day 17

### Broker execution and reconciliation

- [ ] Use a broker simulator to exercise acknowledgements, partial fills, rejected or cancelled orders, expired sessions and timeouts after submission.
- [ ] Reconcile orders, positions and protective stops after reconnect and restart. Pause on mismatches. Demonstrate zero duplicate submissions when acknowledgements are lost.
- [ ] Verify owner-only permissions, risk caps, emergency shutdown and an independent broker-side recovery procedure. This plan does not authorize real orders.

## Day 18

### Mobile app and notifications

- [ ] Add an installable web app, responsive navigation and opt-in alerts for signals, stale data, paper fills and exits. Include quiet hours and duplicate suppression.
- [ ] Test trusted HTTPS, installation and sign-out on a physical phone and laptop. Verify each account sees only its own alerts.
- [ ] Simulate Wi-Fi loss and recovery. Mark offline data visibly, prevent queued order submissions and clear private cached data on logout.

## Day 19

### Security, backups and recovery

- [ ] Review access controls, sessions, audit logging, secret storage, certificate renewal and the Windows relay firewall scope. Test denied access for every role.
- [ ] Back up application state, user configuration and the research database. Restore to an isolated VM and compare balances, journal counts and pending observations.
- [ ] Rehearse Windows restart, VM outage, network failure and rollback. Record recovery time, data loss and manual steps. Check disk capacity and alerting.

## Day 20

### Independent readiness review

- [ ] Have a second reviewer reproduce installation, permission checks, strategy evaluation, failure recovery and backup restoration using the published instructions.
- [ ] Repeat a fixed set of timed tasks on desktop and mobile, covering stock discovery, risk inspection, paper entry, cancellation, exit and export. Record errors and usability feedback.
- [ ] Publish the release scorecard with baseline comparisons, unresolved issues and explicit go/no-go decisions for research, paper trading and live execution separately. Leave live trading disabled if its checks are incomplete.

## Every milestone

- [ ] Add regression tests for the change and its failure modes. Run the full suite and GitHub Actions.
- [ ] Update the README, changelog, relevant guide and [journal entry](docs/journal/template.md). Include measurements, limitations and links to commits or test runs.
- [ ] For a deployment, verify the package checksum, back up state and respect the active-trade guard. Verify the installed version and both sign-in routes before marking it deployed.
- [ ] Update the status table, identify the next task and carry forward any unresolved dependency.
