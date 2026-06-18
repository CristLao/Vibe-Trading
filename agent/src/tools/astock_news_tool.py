"""A-stock news tool: per-stock news + global financial wire.

Backed by the vendored ``astock_data`` layer (东方财富 / 新浪 / 财联社).
Provides **free** A-stock news — no Tushare token required.

Rate-limit note
---------------
The Eastmoney source is reached through ``_em_get``, which enforces a
client-side min-interval AND is throttled server-side. High-frequency calls
trigger 风控 (risk control) and start returning empty/error responses. Keep
``limit`` modest and avoid hammering this tool in tight loops.
"""

from __future__ import annotations

import json
import logging
from datetime import datetime, timedelta
from typing import Any

from src.agent.tools import BaseTool
from src.astock_data._utils import safe_ticker_component
from src.astock_data.vendor import get_global_news, get_news

logger = logging.getLogger(__name__)


class AstockNewsTool(BaseTool):
    """A-stock news: per-stock articles (东财/新浪) + global wire (CLS/东财)."""

    name = "astock_news"
    description = (
        "A 股新闻：个股新闻（东财个股快讯，新浪兜底）+ 全球财经资讯（东财全球/财联社）。"
        "获取免费 A 股新闻，无需 Tushare token。"
        "A-stock news: per-stock articles (Eastmoney/Sina) + global financial "
        "wire (CLS/Eastmoney) — no Tushare token needed. "
        "注意：东财源走 em_get 限流，高频调用会触发风控，请适度调用。"
    )
    parameters = {
        "type": "object",
        "properties": {
            "scope": {
                "type": "string",
                "enum": ["symbol", "global"],
                "description": (
                    '"symbol" = per-stock news (requires symbol); '
                    '"global" = China/global financial wire.'
                ),
                "default": "symbol",
            },
            "symbol": {
                "type": "string",
                "description": (
                    'A-stock code, e.g. "600519", "SH688017", "000001.SZ". '
                    "Required when scope=symbol; ignored for global."
                ),
            },
            "limit": {
                "type": "integer",
                "description": (
                    "scope=symbol: look-back window in DAYS (default 20). "
                    "scope=global: max articles returned (default 20)."
                ),
                "default": 20,
            },
        },
        "required": [],
    }

    def execute(
        self,
        symbol: str | None = None,
        scope: str = "symbol",
        limit: int = 20,
        **_: Any,
    ) -> str:
        """Return a JSON string with news for the given scope.

        ``symbol`` leads the signature for positional-call ergonomics and
        consistency with the other astock tools; the tool framework always
        dispatches via ``**params`` (see ``src/agent/tools.py``), so this
        ordering is invisible to the agent.

        On any failure (bad symbol, network error, 东财风控) returns
        ``{"ok": false, "error": ...}`` instead of raising.
        """
        try:
            n = max(1, int(limit))
        except (TypeError, ValueError):
            n = 20

        if scope == "global":
            return self._global_news(n)

        # --- default: per-stock news ---
        if not symbol:
            return json.dumps(
                {"ok": False, "error": "scope=symbol 时必须提供 symbol 参数"},
                ensure_ascii=False,
            )

        try:
            code = safe_ticker_component(symbol)
        except ValueError as exc:
            return json.dumps(
                {"ok": False, "error": f"invalid symbol: {exc}"},
                ensure_ascii=False,
            )

        # --- fetch per-stock news (东财 → 新浪 fallback) ---
        end_date = datetime.now().strftime("%Y-%m-%d")
        start_date = (datetime.now() - timedelta(days=n)).strftime("%Y-%m-%d")
        try:
            text = get_news(code, start_date, end_date)
        except Exception as exc:  # network / parse / 东财风控
            logger.warning("astock_news symbol failed for %s: %s", code, exc)
            return json.dumps(
                {"ok": False, "symbol": code, "error": f"个股新闻获取失败: {exc}"},
                ensure_ascii=False,
            )

        # The vendor swallows most failures into a leading "Error ..." string;
        # surface those as ``ok:false`` rather than masking them.
        if isinstance(text, str) and text.startswith("Error "):
            return json.dumps(
                {"ok": False, "symbol": code, "error": text},
                ensure_ascii=False,
            )

        return json.dumps(
            {
                "ok": True,
                "symbol": code,
                "scope": "symbol",
                "window": f"{start_date} ~ {end_date}",
                "format": "text",
                "data": text,
            },
            ensure_ascii=False,
        )

    def _global_news(self, limit: int) -> str:
        """China/global financial wire (CLS + Eastmoney)."""
        curr_date = datetime.now().strftime("%Y-%m-%d")
        try:
            text = get_global_news(
                curr_date, look_back_days=min(limit, 30), limit=limit
            )
        except Exception as exc:  # network / parse / 东财风控
            logger.warning("astock_news global failed: %s", exc)
            return json.dumps(
                {"ok": False, "scope": "global", "error": f"全球资讯获取失败: {exc}"},
                ensure_ascii=False,
            )

        # The vendor swallows most failures into a leading "Error ..." string;
        # surface those as ``ok:false`` rather than masking them.
        if isinstance(text, str) and text.startswith("Error "):
            return json.dumps(
                {"ok": False, "scope": "global", "error": text},
                ensure_ascii=False,
            )

        return json.dumps(
            {
                "ok": True,
                "scope": "global",
                "date": curr_date,
                "format": "text",
                "data": text,
            },
            ensure_ascii=False,
        )
