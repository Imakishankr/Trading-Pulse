# Market Wire and event risk

Open the signed-in **Dashboard**. Market Wire shows the leading headline, source, publication time in IST and related notices. Open a headline to read the publisher's original item. Expand **More headlines & feed status** to check the last successful refresh. The calendar below the wire shows scheduled openings, holidays and upcoming policy meetings. It does not announce unscheduled trading halts.

## Sources and freshness

| Feed | Poll interval after each request | Use |
| --- | --- | --- |
| [NSE corporate filings](https://nsearchives.nseindia.com/content/RSS/Online_announcements.xml) | 2 minutes | Company events |
| [BSE corporate filings](https://www.bseindia.com/data/xml/announcements.xml) | 2 minutes | Company events |
| [RBI releases](https://www.rbi.org.in/pressreleases_rss.xml) | 5 minutes | Policy announcements |
| [Economic Times markets](https://economictimes.indiatimes.com/markets/stocks/rssfeeds/2146842.cms) | 5 minutes | Reading only |

Feeds are polled in separate background workers. Opening more dashboards does not increase requests. There is no article scraping or broker connection. Publication times without a zone use IST. The server rejects future or undated items, unapproved link hosts and items over 72 hours old. It retains a bounded in-memory cache, with up to six stories per source on the dashboard. Restarting the service clears this cache.

**Breaking** means a rule-matched official event published within the past 30 minutes from a recently refreshed feed. It does not mean the event will move a stock. A current feed check is not a guarantee of current reporting. A failed refresh marks the feed delayed. A known event can keep its hold for up to ten minutes from the last successful feed check, always within the 30-minute publication window. When coverage is missing, the original price and learning rules continue without new news holds. Check the publisher before acting.

## What changes in Fast Movers

- An exact normalized issuer name from the [NIFTY 50 list](https://archives.nseindia.com/content/indices/ind_nifty50list.csv) is required for a company hold. Partial brand matches and other companies mentioned in the filing body are ignored.
- Categories include results, corporate actions, deals, credit risk, regulatory action and orders. Patterns skip common routine trading-window, presentation and meeting notices. RBI policy statement or resolution matches affect the whole scanner. A scheduled meeting by itself does not pause setups.
- A matching event changes either a BUY or SELL candidate to **WAIT** and removes the paper review shortcut for that setup. A fresh release can also hide an active setup at the next scanner refresh. No headline opens a trade, changes a stop or closes a position.
- Example: a matched results release at 10:00 IST can suppress a 10:08 candidate until 10:30, subject to feed health. A new setup then needs to pass the original price, volume and adaptive checks again.
- Under **Scanner → Adaptive filter → Shown vs withheld**, **News hold** tracks forecasts held at first evaluation. The original forecast is simulated to measure missed winners and avoided losses. A later headline does not rewrite the earlier decision. The raw totals include held setups.

These are heuristic event tags, not a sentiment model or a prediction of direction. Wording, publication delays and feed omissions can cause false matches or missed news. Compare future priced counts, win rates and net results before judging impact. The news panel is limited to the authenticated dashboard. Private account data is never sent to publishers by the feed workers.

Run `python test_news.py`, `python test_tracker.py` and `python test_panel_ui.py` with the project dependencies for synthetic event, accounting and display checks.

## Deployment verification

Build `0e55827` passed 18 local suites, an isolated portal preflight and ten staged Ubuntu suites. The upgrade verified the application archive, three SQLite backups and installed runtime files. An isolated process using the installed module fetched dated items from all four feeds and exercised the event rules. The service was active and enabled. Desktop and HTTPS access checks confirmed anonymous requests to private endpoints were denied.

This check took place outside regular trading hours. It verified connectivity and simulation behavior. It cannot establish feed completeness, market impact or improved trading results.
