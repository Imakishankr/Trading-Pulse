# Market Wire and event risk

Open the signed-in **Dashboard**. Market Wire shows the leading headline, source, publication time in IST and related notices. Open a headline to read the publisher's original item. Expand **More headlines & feed status** to check the last successful refresh. The calendar below the wire shows scheduled openings, holidays and upcoming policy meetings. It does not announce unscheduled trading halts.

## Stock news sentiment

In **Scanner**, choose Positive, Negative, Neutral or No coverage. Expand a symbol for a representative source, headline and IST publication time. Market Wire also shows individual story labels. Holiday notices show the weekday, for example **Next holiday · Tuesday, 2027-01-26 · Republic Day**.

The scanner uses explicit language in matched exchange descriptions and unambiguous company-led media headlines. It reads up to 500 characters of filing description and 180 characters of title. It does not read linked PDFs. Each item is classified on ingestion. The combined label uses the last six hours of matched reports from successful checks at most ten minutes old.

| Label | Interpretation | Fast Movers behavior |
| --- | --- | --- |
| Positive | Recognized phrases such as profit rose or wins a contract | Can pause SELL if an exchange filing supports the label |
| Negative | Recognized phrases such as profit fell or credit rating downgraded | Can pause BUY if an exchange filing supports the label |
| Neutral | No clear directional wording, or conflicting positive and negative evidence | No sentiment hold |
| No coverage | No recent usable match | No sentiment hold. Check source health. |

Speculation and negation cues make an item neutral. Neutral items do not cancel other directional evidence. Multiple reports do not increase conviction. Opposing directions cancel each other, including opposing media coverage. A media headline alone cannot impose a hold. RBI notices are market events without per-company sentiment. A neutral label describes language, not the risk of price movement.

The 30-minute event guard and existing adaptive filter still apply first. A conflicting sentiment label can withhold a setup while the evidence qualifies. It cannot turn WAIT into BUY or SELL, reverse a signal or adjust a stop. Once held, a forecast stays withheld for its original minute. Later evidence can pause an active setup without changing the original record.

**Scanner → Adaptive filter → Shown vs withheld** lists **Sentiment hold** results separately. The tracker preserves the initial label and exchange support for new forecasts, including withheld ones, and does not backfill legacy observations. Compare future priced results, missed winners and costs before drawing conclusions. Phrase matching can miss context or misread the subject and is not a probability model.

One shared index serves all stocks and connected dashboards without additional news requests. It refreshes when the feed data changes or a freshness or event boundary passes. A local 40-trial synthetic test over 50 symbols and 2,000 cached items measured median lookup times of 5.10 ms for the prior repeated search, 1.00 ms to rebuild the index and 0.007 ms to reuse it. This excludes downloads, classification at ingestion and the rest of the scan.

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

### Sentiment update

Build `3beb1bb` passed 18 local suites, an isolated sign-in and quote preflight, and ten staged Ubuntu suites. The deployment verified checksums for the application and state archive and all three database backups. The installed runtime files matched the release. The ledger passed integrity and access checks, and both portal routes required authentication for private endpoints.

An isolated check of the installed code retrieved all four feeds and confirmed the weekday in the holiday notice. The weekend sample had no qualifying stock-specific coverage. Directional classifications, stale feeds, conflicting reports, cached lookups, signal suppression and restart persistence were tested using synthetic fixtures. Predictive performance still requires forward observations.
