"""A-stock filings & insider-activity tool.

Backed by the vendored ``astock_data`` layer.
Provides **free** A-stock disclosures — no Tushare token required.

Two kinds
---------
* ``announcements`` — official filings from 巨潮资讯网 (cninfo.com.cn), the
  CSRC-designated disclosure platform. orgId is resolved dynamically from the
  official ``szse_stock.json`` map (with a ``gssx0{code}`` fallback rule).
* ``insider`` — shareholder/insider activity via mootdx F10 (高管增减持等),
  the A-stock equivalent of US insider transactions.
"""

from __future__ import annotations

import json
import logging
from typing import Any

from src.agent.tools import BaseTool
from src.astock_data._utils import safe_ticker_component
from src.astock_data.vendor import cninfo_announcements, get_insider_transactions

logger = logging.getLogger(__name__)


class AstockFilingsTool(BaseTool):
    """A-stock filings: cninfo official announcements + insider activity."""

    name = "astock_filings"
    description = (
        "A 股公告与内部交易：巨潮 cninfo 官方公告 + 东财内部交易记录（高管增减持等）。"
        "获取免费 A 股披露信息，无需 Tushare token。"
        "A-stock filings & insider activity: official cninfo announcements + "
        "mootdx F10 shareholder research (高管增减持) — no Tushare token needed."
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
            "kind": {
                "type": "string",
                "enum": ["announcements", "insider"],
                "description": (
                    '"announcements" = official cninfo filings (structured rows); '
                    '"insider" = shareholder/insider activity via mootdx F10 (text).'
                ),
                "default": "announcements",
            },
            "max_num": {
                "type": "integer",
                "description": (
                    "Max announcements to return (only applies to kind=announcements)."
                ),
                "default": 30,
            },
        },
        "required": ["symbol"],
    }

    def execute(
        self,
        symbol: str,
        kind: str = "announcements",
        max_num: int = 30,
        **_: Any,
    ) -> str:
        """Return a JSON string with filings/insider data for ``symbol``.

        On any failure (bad symbol, missing mootdx dep, network error,
        orgId resolution failure) returns ``{"ok": false, "error": ...}``
        instead of raising.
        """
        # --- normalize symbol (raises ValueError on bad input) ---
        try:
            code = safe_ticker_component(symbol)
        except ValueError as exc:
            return json.dumps(
                {"ok": False, "error": f"invalid symbol: {exc}"},
                ensure_ascii=False,
            )

        if kind == "insider":
            return self._insider(code)

        # --- default: announcements ---
        return self._announcements(code, max_num)

    def _announcements(self, code: str, max_num: int) -> str:
        """Official cninfo announcements (structured rows)."""
        try:
            n = max(1, int(max_num))
        except (TypeError, ValueError):
            n = 30

        try:
            rows = cninfo_announcements(code, max_num=n)
        except Exception as exc:  # network / orgId resolution / JSON errors
            logger.warning(
                "astock_filings announcements failed for %s: %s", code, exc
            )
            return json.dumps(
                {
                    "ok": False,
                    "symbol": code,
                    "kind": "announcements",
                    "error": f"巨潮公告获取失败: {exc}",
                },
                ensure_ascii=False,
            )

        return json.dumps(
            {
                "ok": True,
                "symbol": code,
                "kind": "announcements",
                "source": "cninfo",
                "count": len(rows),
                "rows": rows,
            },
            ensure_ascii=False,
        )

    def _insider(self, code: str) -> str:
        """Shareholder/insider activity via mootdx F10 (text)."""
        try:
            text = get_insider_transactions(code)
        except ModuleNotFoundError:
            # mootdx is lazy-imported inside the vendor layer.
            return json.dumps(
                {
                    "ok": False,
                    "symbol": code,
                    "kind": "insider",
                    "error": "缺少依赖 mootdx，请运行 `pip install mootdx`",
                },
                ensure_ascii=False,
            )
        except Exception as exc:  # network / F10 parse errors
            logger.warning("astock_filings insider failed for %s: %s", code, exc)
            return json.dumps(
                {
                    "ok": False,
                    "symbol": code,
                    "kind": "insider",
                    "error": f"内部交易获取失败: {exc}",
                },
                ensure_ascii=False,
            )

        # The vendor swallows mootdx/network failures into a leading
        # "Error ..." string; surface those as ``ok:false``.
        if isinstance(text, str) and text.startswith("Error "):
            return json.dumps(
                {
                    "ok": False,
                    "symbol": code,
                    "kind": "insider",
                    "error": text,
                },
                ensure_ascii=False,
            )

        return json.dumps(
            {
                "ok": True,
                "symbol": code,
                "kind": "insider",
                "source": "mootdx",
                "format": "text",
                "data": text,
            },
            ensure_ascii=False,
        )
