# Day 8 · Trading intelligence

24 December 2026 · [v1.1.0](https://github.com/Imakishankr/Trading-Pulse/releases/tag/v1.1.0)

## Read the session

Select the exchange and stock in Trade ticket and click **Compare strategies**. The report is a snapshot. Run it again for a newer quote. Check the date and IST timestamp because public data can lag or reflect a previous session.

The 1, 5 and 15 minute cards compare the first and last closes of five complete candles each. Intervals start at 09:15 IST. At 10:32, the five-minute card ends at 10:30. A missing minute anywhere in that window suppresses the card. The 15 minute card needs at least 75 minutes. Expand indicator votes to see EMA, RSI, MACD, VWAP and breakout readings on the completed minute immediately before the quote minute. Missing votes are excluded. Overlapping signals cannot establish trade quality or a probability of profit.

## Stress test the ranking

Enter a flat rupee estimate per order and adverse slippage per side in basis points. Both start at zero and reset on reload. Editing them recalculates locally. The replay subtracts twice the fee plus (buy + sell) × bps / 10,000 from each closed one-share trade and rounds the result to paise. A ₹100 buy and ₹105 sale with ₹2 per order and 100 bps per side produces a ₹1.05 net loss. Taxes, liquidity and changes to execution timing are outside this model. Check trade counts and expand each preset for fills. Open trades are excluded. For longer historical comparisons use Strategy lab in Charts.

## Review personal risk

Filter the journal by stock or use all saved exits. Starting at zero, add priced gross exits in booking order. Below peak measures the current shortfall from the highest balance. Maximum drawdown is the largest such shortfall. A zero or gain ends a loss streak. Unpriced exits are counted separately and skipped. These figures cover up to 500 retained exits and exclude open risk, charges and slippage. They do not change limits, stops or orders.

## Verification

The portal tests cover interval boundaries, missing minutes and unfinished bars. Browser fixtures exercise a ranking reversal after fees, invalid cost inputs, mixed votes, mobile width and a gross sequence of +7, −2, −3, +4 with ₹5 maximum drawdown and ₹1 below peak.

All 14 local suites and [GitHub checks](https://github.com/Imakishankr/Trading-Pulse/actions/runs/51513529330) passed for 3f4414e. An isolated public-data check covered login, quotes, navigation and logout. Four staged Ubuntu suites passed before backup and guarded installation. The service was active and enabled on v1.1.0 and the three changed application files matched the release. Desktop and Wi-Fi endpoints served sign-in and rejected anonymous replay, state and portfolio access. The Wi-Fi check ran from the host PC. Physical phone and live broker execution remain untested.
