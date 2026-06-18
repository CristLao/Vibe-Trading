"""Vendored A-stock (China mainland) data module.

Ported from ``TradingAgents-astock/tradingagents/dataflows/a_stock.py`` — the
engineering-grade twin of the ``a-stock-data`` skill (which itself is a Skill
file and cannot be imported). Provides zero-token A-share data via mootdx
(TCP 7709) / Tencent / Eastmoney / Sina / 同花顺 / cninfo.

- ``vendor``: all public data functions (K-line, fundamentals, news, research,
  insider activity, dragon-tiger, fund flow, industry comparison, ...) plus the
  ``cninfo_announcements`` filing helper back-filled from SKILL.md §7.1.
- ``_utils``: shared helpers (``safe_ticker_component`` and friends).

All Eastmoney requests route through the throttled ``_em_get`` entry point to
avoid IP bans — see ``_EM_MIN_INTERVAL`` / ``_EM_SESSION`` / ``_em_last_call``.

Note: ``mootdx`` and ``stockstats`` are imported lazily inside the functions that
need them, so the module imports cleanly even when those packages are absent;
they are only required at call-time for K-line / indicator / F10 paths.
"""
