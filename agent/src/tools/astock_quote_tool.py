"""A-stock real-time valuation & order-book snapshot tool.

Backed by Tencent Finance (qt.gtimg.cn) through the vendored ``astock_data``
layer. Returns PE/PB/market-cap/limit-up-down/latest price/change/turnover —
i.e. **real-time valuation & quote data only**.

This tool intentionally does NOT fetch historical OHLCV K-line bars; that is the
job of the ``get_market_data`` tool (repository loader layer). Keeping the two
separate avoids duplicating loader duties and prevents source conflicts.
"""

from __future__ import annotations

import json
import logging
from typing import Any

from src.agent.tools import BaseTool
from src.astock_data._utils import safe_ticker_component
from src.astock_data.vendor import _tencent_quote

logger = logging.getLogger(__name__)

# Human-readable, whitelisted valuation/quote fields exposed to the agent.
# Mirrors the keys produced by ``vendor._tencent_quote``.
_QUOTE_FIELDS = [
    "name",
    "price",
    "last_close",
    "open",
    "high",
    "low",
    "change_pct",
    "turnover_pct",
    "pe_ttm",
    "pe_static",
    "pb",
    "mcap_yi",
    "float_mcap_yi",
    "limit_up",
    "limit_down",
]


class AstockQuoteTool(BaseTool):
    """Real-time A-stock valuation & quote snapshot (Tencent Finance)."""

    name = "astock_quote"
    description = (
        "获取 A 股实时估值与盘口快照（PE/PB/总市值/流通市值/涨跌停/最新价/涨跌幅/换手率），"
        "数据来自腾讯财经。"
        "Fetch real-time A-stock valuation & quote snapshot "
        "(PE/PB/market cap/limit up-down/price/change/turnover) via Tencent Finance. "
        "This is a REAL-TIME valuation tool — for historical OHLCV K-line bars, "
        "use the `get_market_data` tool instead."
    )
    parameters = {
        "type": "object",
        "properties": {
            "symbol": {
                "type": "string",
                "description": (
                    'A-stock code, e.g. "600519", "SH688017", "000001.SZ". '
                    "Chinese names are auto-resolved to 6-digit codes."
                ),
            },
            "fields": {
                "type": "array",
                "items": {"type": "string"},
                "description": (
                    "Optional field whitelist to limit returned keys. "
                    "Defaults to all valuation/quote fields."
                ),
            },
        },
        "required": ["symbol"],
    }

    def execute(
        self,
        symbol: str,
        fields: list[str] | None = None,
        **_: Any,
    ) -> str:
        """Return a JSON string with the real-time quote for ``symbol``.

        On any failure (bad symbol, network error, no data) returns
        ``{"ok": false, "error": ...}`` instead of raising.
        """
        # --- normalize symbol (raises ValueError on bad input) ---
        try:
            code = safe_ticker_component(symbol)
        except ValueError as exc:
            return json.dumps(
                {"ok": False, "error": f"invalid symbol: {exc}"},
                ensure_ascii=False,
            )

        # --- fetch real-time quote (network) ---
        try:
            quotes = _tencent_quote([code])
        except Exception as exc:  # network / timeout / parse errors
            logger.warning("astock_quote: tencent quote failed for %s: %s", code, exc)
            return json.dumps(
                {"ok": False, "symbol": code, "error": f"行情获取失败: {exc}"},
                ensure_ascii=False,
            )

        if code not in quotes:
            return json.dumps(
                {
                    "ok": False,
                    "symbol": code,
                    "error": "未取到行情数据（代码可能无效或处于非交易时段）",
                },
                ensure_ascii=False,
            )

        raw = quotes[code]
        if fields:
            wanted = [f for f in fields if f in _QUOTE_FIELDS]
            payload = {k: raw.get(k) for k in wanted}
        else:
            payload = {k: raw.get(k) for k in _QUOTE_FIELDS}

        return json.dumps(
            {"ok": True, "symbol": code, "source": "tencent", "quote": payload},
            ensure_ascii=False,
        )
