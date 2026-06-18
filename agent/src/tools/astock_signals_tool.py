"""A-stock signals & money-flow aggregation tool.

Backed by the vendored ``astock_data`` layer (同花顺 / 东财 / 百度股市通).
Provides **free** A-share investment signals — no Tushare token required.

Seven categories dispatched by ``category``
-------------------------------------------
* ``hot``            — 同花顺 limit-up stocks with human-curated reason tags
* ``dragon_tiger``   — 龙虎榜 (dragon-tiger board) appearances & seats (东财)
* ``lockup``         — 限售解禁 calendar, history + upcoming (东财 datacenter)
* ``fund_flow``      — 个股资金流 主力/超大/大/中/小单 (东财 push2)
* ``northbound``     — 沪深股通 northbound capital flow (同花顺 hsgtApi)
* ``concept``        — concept/sector/region blocks a stock belongs to (百度股市通)
* ``industry``       — 行业横向对比 ranking across 90 industries (东财 push2)

Rate-limit note
---------------
Several categories reach the Eastmoney source through ``_em_get`` (and
``_eastmoney_datacenter``, which itself calls ``_em_get``). ``_em_get`` enforces
a client-side min-interval AND is throttled server-side. High-frequency calls
trigger 风控 (risk control) and start returning empty/error responses. Spread
calls out; avoid tight loops over dragon_tiger / lockup / fund_flow / industry.
"""

from __future__ import annotations

import json
import logging
from datetime import datetime
from typing import Any

from src.agent.tools import BaseTool
from src.astock_data.vendor import (
    get_concept_blocks,
    get_dragon_tiger_board,
    get_fund_flow,
    get_hot_stocks,
    get_industry_comparison,
    get_lockup_expiry,
    get_northbound_flow,
)

logger = logging.getLogger(__name__)

# The vendor layer swallows most source failures into a leading error marker
# rather than raising; surface those as ``ok:false`` instead of masking them.
_ERROR_PREFIXES = ("Error ", "同花顺 API error", "Baidu PAE error")


def _is_error_text(text: Any) -> bool:
    return isinstance(text, str) and text.startswith(_ERROR_PREFIXES)


class AstockSignalsTool(BaseTool):
    """A-share signals & money-flow aggregator (7 categories)."""

    name = "astock_signals"
    description = (
        "A 股信号/资金面聚合工具：龙虎榜、解禁日历、个股/北向资金流、概念板块、"
        "热点股票、行业排名。共 7 类数据，按 `category` 参数分发。"
        "A-share signals & money-flow aggregator (hot stocks / dragon-tiger board / "
        "lockup expiry / fund flow / northbound / concept blocks / industry ranking). "
        "注意：东财系接口走 em_get 限流，高频调用会触发风控。"
    )
    parameters = {
        "type": "object",
        "properties": {
            "category": {
                "type": "string",
                "enum": [
                    "hot",
                    "dragon_tiger",
                    "lockup",
                    "fund_flow",
                    "northbound",
                    "concept",
                    "industry",
                ],
                "description": (
                    "信号类别：hot=同花顺涨停热点；dragon_tiger=龙虎榜；"
                    "lockup=限售解禁；fund_flow=个股资金流；northbound=北向资金；"
                    "concept=概念板块；industry=行业排名。"
                ),
            },
            "symbol": {
                "type": "string",
                "description": (
                    'A 股代码，e.g. "600519", "SH688017", "000001.SZ"。'
                    "dragon_tiger / lockup / fund_flow / concept / industry 必填；"
                    "hot / northbound 忽略。"
                ),
            },
            "date_str": {
                "type": "string",
                "description": (
                    "交易日 YYYY-MM-DD，默认今天。"
                    "dragon_tiger / lockup / fund_flow / industry / northbound 需要；"
                    "hot 可选（默认今天）；concept 忽略。"
                ),
            },
            "lookback_days": {
                "type": "integer",
                "description": (
                    "dragon_tiger=回看天数(look_back_days)；"
                    "lockup=前看待解禁天数(forward_days)。"
                    "仅 dragon_tiger / lockup 使用，其他 category 忽略。"
                ),
                "default": 30,
            },
            "top_n": {
                "type": "integer",
                "description": "行业排名展示条数。仅 industry 使用。",
                "default": 20,
            },
        },
        "required": ["category"],
    }

    def execute(
        self,
        category: str,
        symbol: str | None = None,
        date_str: str | None = None,
        lookback_days: int = 30,
        top_n: int = 20,
        **_: Any,
    ) -> str:
        """Return a JSON string with the requested signal category.

        Dispatches to one of seven vendor functions based on ``category``.
        Each branch is independently guarded so a failure in one source does
        not affect the others. On any failure (missing required arg, network
        error, 东财风控) returns ``{"ok": false, "error": ...}`` instead of
        raising.

        ``category`` leads the signature for keyword dispatch ergonomics; the
        tool framework always calls via ``**params`` (see
        ``src/agent/tools.py``), so parameter order is invisible to the agent.
        """
        today = datetime.now().strftime("%Y-%m-%d")
        trade_date = date_str or today

        if category == "hot":
            return self._hot(date_str)
        if category == "northbound":
            return self._northbound(trade_date)
        if category == "concept":
            return self._concept(symbol)
        if category == "fund_flow":
            return self._fund_flow(symbol, trade_date)
        if category == "dragon_tiger":
            return self._dragon_tiger(symbol, trade_date, lookback_days)
        if category == "lockup":
            return self._lockup(symbol, trade_date, lookback_days)
        if category == "industry":
            return self._industry(symbol, trade_date, top_n)

        return json.dumps(
            {"ok": False, "category": category,
             "error": f"未知 category: {category}（合法值见 enum）"},
            ensure_ascii=False,
        )

    # --- individual category handlers (each independently guarded) ---

    def _hot(self, date_str: str | None) -> str:
        """同花顺 limit-up stocks with reason tags. date_str=None ⇒ today."""
        curr_date = date_str or ""  # vendor treats "" as today
        try:
            text = get_hot_stocks(curr_date)
        except Exception as exc:  # network / parse
            logger.warning("astock_signals hot failed: %s", exc)
            return json.dumps(
                {"ok": False, "category": "hot",
                 "error": f"热点股票获取失败: {exc}"},
                ensure_ascii=False,
            )
        if _is_error_text(text):
            return json.dumps(
                {"ok": False, "category": "hot", "error": text},
                ensure_ascii=False,
            )
        return json.dumps(
            {"ok": True, "category": "hot", "format": "text",
             "source": "同花顺", "data": text,
             "meta": {"date": curr_date or "today"}},
            ensure_ascii=False,
        )

    def _northbound(self, trade_date: str) -> str:
        """沪深股通 northbound flow (同花顺 hsgtApi). No symbol needed."""
        try:
            # include_history=True yields the cached 20-day daily trend — more
            # useful than realtime-only for northbound flow analysis.
            text = get_northbound_flow(trade_date, include_history=True)
        except Exception as exc:
            logger.warning("astock_signals northbound failed: %s", exc)
            return json.dumps(
                {"ok": False, "category": "northbound",
                 "error": f"北向资金获取失败: {exc}"},
                ensure_ascii=False,
            )
        if _is_error_text(text):
            return json.dumps(
                {"ok": False, "category": "northbound", "error": text},
                ensure_ascii=False,
            )
        return json.dumps(
            {"ok": True, "category": "northbound", "format": "text",
             "source": "同花顺 hsgtApi", "data": text,
             "meta": {"date": trade_date, "include_history": True}},
            ensure_ascii=False,
        )

    def _concept(self, symbol: str | None) -> str:
        """Concept/sector/region blocks for a stock (百度股市通). Requires symbol."""
        if not symbol:
            return json.dumps(
                {"ok": False, "category": "concept",
                 "error": "concept 需要提供 symbol 参数"},
                ensure_ascii=False,
            )
        try:
            text = get_concept_blocks(symbol)
        except Exception as exc:
            logger.warning("astock_signals concept failed for %s: %s", symbol, exc)
            return json.dumps(
                {"ok": False, "category": "concept", "symbol": symbol,
                 "error": f"概念板块获取失败: {exc}"},
                ensure_ascii=False,
            )
        if _is_error_text(text):
            return json.dumps(
                {"ok": False, "category": "concept", "symbol": symbol,
                 "error": text},
                ensure_ascii=False,
            )
        return json.dumps(
            {"ok": True, "category": "concept", "format": "text",
             "symbol": symbol, "source": "百度股市通 (Baidu PAE)",
             "data": text, "meta": {"symbol": symbol}},
            ensure_ascii=False,
        )

    def _fund_flow(self, symbol: str | None, trade_date: str) -> str:
        """Individual stock fund flow (东财 push2). Requires symbol + date."""
        if not symbol:
            return json.dumps(
                {"ok": False, "category": "fund_flow",
                 "error": "fund_flow 需要提供 symbol 参数"},
                ensure_ascii=False,
            )
        try:
            text = get_fund_flow(symbol, trade_date, include_history=True)
        except Exception as exc:  # network / parse / 东财风控
            logger.warning("astock_signals fund_flow failed for %s: %s", symbol, exc)
            return json.dumps(
                {"ok": False, "category": "fund_flow", "symbol": symbol,
                 "error": f"个股资金流获取失败: {exc}"},
                ensure_ascii=False,
            )
        if _is_error_text(text):
            return json.dumps(
                {"ok": False, "category": "fund_flow", "symbol": symbol,
                 "error": text},
                ensure_ascii=False,
            )
        return json.dumps(
            {"ok": True, "category": "fund_flow", "format": "text",
             "symbol": symbol, "source": "东财 push2", "data": text,
             "meta": {"symbol": symbol, "date": trade_date,
                      "include_history": True}},
            ensure_ascii=False,
        )

    def _dragon_tiger(self, symbol: str | None, trade_date: str,
                      lookback_days: int) -> str:
        """龙虎榜 (东财 datacenter). Requires symbol + date."""
        if not symbol:
            return json.dumps(
                {"ok": False, "category": "dragon_tiger",
                 "error": "dragon_tiger 需要提供 symbol 参数"},
                ensure_ascii=False,
            )
        n = self._safe_int(lookback_days, 30)
        try:
            text = get_dragon_tiger_board(symbol, trade_date, n)
        except Exception as exc:  # network / parse / 东财风控
            logger.warning("astock_signals dragon_tiger failed for %s: %s", symbol, exc)
            return json.dumps(
                {"ok": False, "category": "dragon_tiger", "symbol": symbol,
                 "error": f"龙虎榜获取失败: {exc}"},
                ensure_ascii=False,
            )
        if _is_error_text(text):
            return json.dumps(
                {"ok": False, "category": "dragon_tiger", "symbol": symbol,
                 "error": text},
                ensure_ascii=False,
            )
        return json.dumps(
            {"ok": True, "category": "dragon_tiger", "format": "text",
             "symbol": symbol, "source": "东财 datacenter", "data": text,
             "meta": {"symbol": symbol, "date": trade_date,
                      "look_back_days": n}},
            ensure_ascii=False,
        )

    def _lockup(self, symbol: str | None, trade_date: str,
                lookback_days: int) -> str:
        """限售解禁 calendar (东财 datacenter). Requires symbol + date."""
        if not symbol:
            return json.dumps(
                {"ok": False, "category": "lockup",
                 "error": "lockup 需要提供 symbol 参数"},
                ensure_ascii=False,
            )
        # vendor param is ``forward_days`` (how far ahead to scan for upcoming
        # unlocks); expose it through the shared ``lookback_days`` knob.
        n = self._safe_int(lookback_days, 90)
        try:
            text = get_lockup_expiry(symbol, trade_date, n)
        except Exception as exc:  # network / parse / 东财风控
            logger.warning("astock_signals lockup failed for %s: %s", symbol, exc)
            return json.dumps(
                {"ok": False, "category": "lockup", "symbol": symbol,
                 "error": f"限售解禁获取失败: {exc}"},
                ensure_ascii=False,
            )
        if _is_error_text(text):
            return json.dumps(
                {"ok": False, "category": "lockup", "symbol": symbol,
                 "error": text},
                ensure_ascii=False,
            )
        return json.dumps(
            {"ok": True, "category": "lockup", "format": "text",
             "symbol": symbol, "source": "东财 datacenter", "data": text,
             "meta": {"symbol": symbol, "date": trade_date,
                      "forward_days": n}},
            ensure_ascii=False,
        )

    def _industry(self, symbol: str | None, trade_date: str, top_n: int) -> str:
        """行业横向对比 (东财 push2). Requires symbol + date."""
        if not symbol:
            return json.dumps(
                {"ok": False, "category": "industry",
                 "error": "industry 需要提供 symbol 参数"},
                ensure_ascii=False,
            )
        n = self._safe_int(top_n, 20)
        try:
            text = get_industry_comparison(symbol, trade_date, n)
        except Exception as exc:  # network / parse / 东财风控
            logger.warning("astock_signals industry failed for %s: %s", symbol, exc)
            return json.dumps(
                {"ok": False, "category": "industry", "symbol": symbol,
                 "error": f"行业排名获取失败: {exc}"},
                ensure_ascii=False,
            )
        if _is_error_text(text):
            return json.dumps(
                {"ok": False, "category": "industry", "symbol": symbol,
                 "error": text},
                ensure_ascii=False,
            )
        return json.dumps(
            {"ok": True, "category": "industry", "format": "text",
             "symbol": symbol, "source": "东财 push2", "data": text,
             "meta": {"symbol": symbol, "date": trade_date, "top_n": n}},
            ensure_ascii=False,
        )

    @staticmethod
    def _safe_int(value: Any, default: int) -> int:
        try:
            return max(1, int(value))
        except (TypeError, ValueError):
            return default
