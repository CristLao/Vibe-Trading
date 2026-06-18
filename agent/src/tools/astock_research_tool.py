"""A-stock research tool: analyst consensus EPS forecast.

Backed by the vendored ``astock_data`` layer (同花顺 direct HTTP).
Provides institutional consensus EPS forecasts (盈利预测) + forward valuation
— free, no Tushare token required.

Dual-source note
----------------
This tool coexists with ``tushare_fundamentals`` and does NOT conflict with it.
The primary source here is 同花顺's analyst-consensus table (parsed via pandas
+ lxml). For stocks with no analyst coverage, an iwencai NL-search fallback is
the documented upgrade path — it activates only when the ``IWENCAI_API_KEY``
environment variable is set (not currently wired in the vendored layer).
"""

from __future__ import annotations

import json
import logging
from typing import Any

from src.agent.tools import BaseTool
from src.astock_data._utils import safe_ticker_component
from src.astock_data.vendor import get_profit_forecast

logger = logging.getLogger(__name__)


class AstockResearchTool(BaseTool):
    """A-stock analyst research: consensus EPS forecast (同花顺)."""

    name = "astock_research"
    description = (
        "A 股研究数据：机构一致预期 EPS（盈利预测）。"
        "获取同花顺分析师一致预期 EPS / 前瞻 PE / PEG，无 Tushare token 需求。"
        "失败时（如无机构覆盖）可尝试 iwencai NL 搜索（需 IWENCAI_API_KEY 环境变量）。"
        "A-stock research data: institutional consensus EPS forecast (盈利预测) "
        "via 同花顺 direct HTTP — no Tushare token required. Returns forward PE/PEG "
        "derived from consensus EPS. For stocks lacking analyst coverage, an iwencai "
        "NL-search fallback is the documented path (requires IWENCAI_API_KEY)."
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
        },
        "required": ["symbol"],
    }

    def execute(self, symbol: str, **_: Any) -> str:
        """Return a JSON string with the consensus EPS forecast for ``symbol``.

        On any failure (bad symbol, missing lxml dep, network error, no data)
        returns ``{"ok": false, "error": ...}`` instead of raising.
        """
        # --- normalize symbol (raises ValueError on bad input) ---
        try:
            code = safe_ticker_component(symbol)
        except ValueError as exc:
            return json.dumps(
                {"ok": False, "error": f"invalid symbol: {exc}"},
                ensure_ascii=False,
            )

        # --- fetch consensus EPS forecast (同花顺 direct HTTP) ---
        try:
            text = get_profit_forecast(code)
        except ModuleNotFoundError:
            # pandas.read_html needs lxml to parse the 同花顺 consensus table.
            return json.dumps(
                {
                    "ok": False,
                    "symbol": code,
                    "error": "缺少依赖 lxml，请运行 `pip install lxml`",
                },
                ensure_ascii=False,
            )
        except Exception as exc:  # network / parse errors
            logger.warning("astock_research forecast failed for %s: %s", code, exc)
            return json.dumps(
                {"ok": False, "symbol": code, "error": f"盈利预测获取失败: {exc}"},
                ensure_ascii=False,
            )

        # The vendor swallows most failures (e.g. missing lxml) into a leading
        # "Error ..." string; surface those as ``ok:false`` with the raw cause.
        if isinstance(text, str) and text.startswith("Error "):
            return json.dumps(
                {"ok": False, "symbol": code, "error": text},
                ensure_ascii=False,
            )

        return json.dumps(
            {
                "ok": True,
                "symbol": code,
                "source": "同花顺",
                "format": "text",
                "data": text,
            },
            ensure_ascii=False,
        )
