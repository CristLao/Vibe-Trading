"""A-stock fundamentals tool: financial snapshot + three statements.

Backed by the vendored ``astock_data`` layer (mootdx / Tencent / Sina / 同花顺).
Provides **free** A-stock fundamental data — no Tushare token required.

Dual-source note
----------------
This tool coexists with ``tushare_fundamentals`` and does NOT conflict with it:
the two draw from independent data sources and may be selected per use case.
Tushare users who need strict point-in-time (PIT) accounting should prefer
``tushare_fundamentals``; this tool is the free fallback / cross-check source.
"""

from __future__ import annotations

import json
import logging
from typing import Any

from src.agent.tools import BaseTool
from src.astock_data._utils import safe_ticker_component
from src.astock_data.vendor import _get_financial_report_sina, get_fundamentals

logger = logging.getLogger(__name__)

# Sina report-type keys consumed by the shared statement helper.
_STATEMENT_REPORT_TYPE = {
    "balance_sheet": "资产负债表",
    "cashflow": "现金流量表",
    "income_statement": "利润表",
}


class AstockFundamentalsTool(BaseTool):
    """Free A-stock fundamentals: snapshot + balance/cashflow/income statements."""

    name = "astock_fundamentals"
    description = (
        "获取免费 A 股基础数据（财务快照 + 资产负债表/现金流量表/利润表），"
        "无需 Tushare token，数据来自 mootdx/腾讯/新浪。"
        "Free A-stock fundamentals (financial snapshot + balance sheet / cash flow / "
        "income statement) via mootdx/Tencent/Sina — no Tushare token needed. "
        "与 tushare_fundamentals 数据源不互斥，按需选用；"
        "Tushare 用户如需严格 PIT 口径请用 `tushare_fundamentals`。"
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
            "statement": {
                "type": "string",
                "enum": ["snapshot", "balance_sheet", "cashflow", "income_statement"],
                "description": (
                    '"snapshot" = aggregated valuation + financials (multi-source text); '
                    "the other three return structured statement rows from Sina."
                ),
                "default": "snapshot",
            },
            "limit": {
                "type": "integer",
                "description": (
                    "Max reporting periods to return for the three statements "
                    "(ignored for snapshot)."
                ),
                "default": 5,
            },
        },
        "required": ["symbol"],
    }

    def execute(
        self,
        symbol: str,
        statement: str = "snapshot",
        limit: int = 5,
        **_: Any,
    ) -> str:
        """Return a JSON string with fundamentals for ``symbol``.

        On any failure (bad symbol, missing dep, network error, no data)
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

        if statement == "snapshot":
            return self._snapshot(code)
        if statement in _STATEMENT_REPORT_TYPE:
            return self._statement(code, statement, limit)

        return json.dumps(
            {
                "ok": False,
                "symbol": code,
                "error": (
                    f"unknown statement type: {statement!r}; "
                    f"choose from {list(_STATEMENT_REPORT_TYPE) + ['snapshot']}"
                ),
            },
            ensure_ascii=False,
        )

    # ------------------------------------------------------------------
    # statement == "snapshot"
    # ------------------------------------------------------------------
    def _snapshot(self, code: str) -> str:
        """Aggregated valuation + financials (Tencent + mootdx + 同花顺)."""
        try:
            text = get_fundamentals(code)
        except ModuleNotFoundError:
            # mootdx lazy-import may fail if the package is absent.
            return json.dumps(
                {
                    "ok": False,
                    "symbol": code,
                    "error": "缺少依赖 mootdx，请运行 `pip install mootdx`",
                },
                ensure_ascii=False,
            )
        except Exception as exc:  # network / parse errors
            logger.warning("astock_fundamentals snapshot failed for %s: %s", code, exc)
            return json.dumps(
                {"ok": False, "symbol": code, "error": f"财务快照获取失败: {exc}"},
                ensure_ascii=False,
            )

        return json.dumps(
            {
                "ok": True,
                "symbol": code,
                "statement": "snapshot",
                "format": "text",
                "data": text,
            },
            ensure_ascii=False,
        )

    # ------------------------------------------------------------------
    # statement in {balance_sheet, cashflow, income_statement}
    # ------------------------------------------------------------------
    def _statement(self, code: str, statement: str, limit: int) -> str:
        """Structured statement rows from Sina (honors ``limit``)."""
        report_type = _STATEMENT_REPORT_TYPE[statement]
        try:
            df = _get_financial_report_sina(code, report_type, "quarterly")
        except Exception as exc:  # network / parse errors
            logger.warning(
                "astock_fundamentals %s failed for %s: %s", statement, code, exc
            )
            return json.dumps(
                {
                    "ok": False,
                    "symbol": code,
                    "statement": statement,
                    "error": f"{statement} 获取失败: {exc}",
                },
                ensure_ascii=False,
            )

        if df is None or getattr(df, "empty", True):
            return json.dumps(
                {
                    "ok": False,
                    "symbol": code,
                    "statement": statement,
                    "error": f"未取到 {statement} 数据",
                },
                ensure_ascii=False,
            )

        try:
            n = max(1, int(limit))
        except (TypeError, ValueError):
            n = 5

        # to_json normalizes Timestamps -> ISO strings and NaN -> null natively,
        # avoiding manual JSON-safety scrubbing of pandas dtypes.
        rows = json.loads(
            df.head(n).to_json(orient="records", force_ascii=False, date_format="iso")
        )

        return json.dumps(
            {
                "ok": True,
                "symbol": code,
                "statement": statement,
                "source": "sina",
                "count": len(rows),
                "rows": rows,
            },
            ensure_ascii=False,
        )
