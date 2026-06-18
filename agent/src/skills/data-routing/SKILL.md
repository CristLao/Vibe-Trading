---
name: data-routing
category: data-source
description: Data source selection decision tree. Load this skill BEFORE any backtest or data-fetching task to choose the best available data source.
---

## Data Source Overview

| Source   | Markets                                 | Auth Required         | Network                    | Skill      |
| -------- | --------------------------------------- | --------------------- | -------------------------- | ---------- |
| tushare  | A-shares, funds, futures, macro         | Yes (`TUSHARE_TOKEN`) | China network              | tushare    |
| akshare  | A-shares, US, HK, futures, macro, forex | No                    | Unrestricted               | akshare    |
| yfinance | US stocks, HK stocks, ETFs              | No                    | Needs Yahoo Finance access | yfinance   |
| okx      | Crypto (OKX exchange)                   | No                    | Needs okx.com access       | okx-market |
| ccxt     | Crypto (100+ exchanges)                 | No                    | Needs exchange access      | ccxt       |

## Decision Tree

### Backtest Scenario (writing config.json)

Use `source: "auto"` — the runner automatically routes by symbol pattern and falls back to alternative sources if the primary one is unavailable.

You do NOT need to specify a concrete data source in config.json unless the user explicitly asks for one.

### Analysis / Research Scenario (writing Python scripts)

1. Identify the market type from the user's request
2. Pick the source by priority:

**A-shares**: tushare (if TUSHARE_TOKEN is set) > akshare (free fallback)
**US stocks**: yfinance > akshare
**HK stocks**: yfinance > akshare
**Crypto**: okx (single exchange) > ccxt (multi-exchange)
**Futures**: tushare > akshare
**Macro / economics**: akshare > tushare
**Forex**: akshare > yfinance

3. Load the corresponding skill for API details: `load_skill("akshare")`

### Availability Check

- **tushare**: check if `TUSHARE_TOKEN` environment variable exists
- **yfinance / okx / ccxt / akshare**: free but may have network restrictions
- If the user reports "connection timeout" or "cannot access", switch to the same-market fallback

## Symbol Format Reference

| Market    | Format            | Examples             |
| --------- | ----------------- | -------------------- |
| A-shares  | `NNNNNN.SZ/SH/BJ` | 000001.SZ, 600000.SH |
| US stocks | `TICKER.US`       | AAPL.US, MSFT.US     |
| HK stocks | `NNN(N).HK`       | 700.HK, 9988.HK      |
| Crypto    | `SYMBOL-USDT`     | BTC-USDT, ETH-USDT   |
| Futures   | `XXNNNN.EXCHANGE` | CU2406.SHFE          |
| Forex     | `XXX/YYY`         | USD/CNY, EUR/USD     |

## Fallback Chain (Runner Layer)

The backtest runner implements automatic fallback at the market level:

```
User requests 000001.SZ (A-share)
  -> detect market: a_share
  -> try tushare: TUSHARE_TOKEN missing -> skip
  -> try akshare: available -> use akshare
  -> success (zero config required)
```

This is transparent to the user — they just see results.

## A-Share Extended Data (Non-OHLCV)

The decision tree above covers **K-line / OHLCV** sourcing. For A-share **research / news / filings / capital-flow signals** (data the loader layer does NOT provide), use the `a-share-research` skill — 6 tools, free, zero Tushare token:

- **Realtime valuation / quote** (PE·PB·market cap) → `astock_quote` (Tencent)
- **Fundamentals / financial statements** (free, no token) → `astock_fundamentals` (Sina 三表 + mootdx snapshot)
- **Research / consensus EPS** → `astock_research`
- **Stock & global news** → `astock_news`
- **Official announcements / insider transactions** → `astock_filings` (cninfo + Eastmoney)
- **Signals / capital flow** (dragon-tiger, lockup, fund-flow, northbound, concept, hot, industry) → `astock_signals`

> When the user needs A-share data **other than historical K-line**, load `a-share-research`. Historical OHLCV still goes through `get_market_data` (loader layer) per the priority list above. Fundamentals have **dual sources**: `tushare_fundamentals` (strict PIT for backtest) and `astock_fundamentals` (free, for research display) — both coexist.
