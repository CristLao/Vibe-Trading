# -*- coding: utf-8 -*-
"""A 股数据源本地配置（缓存路径、限流参数等）。

该模块为 ``vendor.py`` 提供运行时配置，避免 ``vendor.py`` 硬编码缓存目录。
Phase 1 移植 ``a_stock.py`` 时遗漏了本文件，导致 ``_northbound_cache_path`` 与
``_load_ohlcv_astock`` 内的 ``from .config import get_config`` 导入失败
（北向资金 / OHLCV 缓存路径无法解析）。本文件补齐该缺口，零侵入 ``vendor.py``。

关键约定：``get_config()`` 返回的 dict 必须含 ``data_cache_dir`` 键
（``vendor.py`` 第 363 / 1394 行通过 ``config.get("data_cache_dir", ...)`` 取用）。
"""
from __future__ import annotations

import os
from typing import Any


def get_config() -> dict[str, Any]:
    """返回 a-stock-data 用的运行时配置。

    所有配置项均可通过环境变量覆盖：

    - ``ASTOCK_CACHE_DIR``：数据缓存目录（北向资金快照、OHLCV CSV）。
      默认 ``~/.cache/astock_data``。
    - ``em_min_interval``：东财请求最小间隔（秒）。注意 ``vendor.py`` 的实际限流
      由模块级常量 ``_EM_MIN_INTERVAL``（读取环境变量 ``EM_MIN_INTERVAL``，默认
      ``1.0``）在导入时决定，因此要调整限流请直接设置 ``EM_MIN_INTERVAL``。
      此处的 ``em_min_interval`` 仅作配置镜像/文档用途。
    """
    return {
        "data_cache_dir": os.environ.get(
            "ASTOCK_CACHE_DIR",
            os.path.expanduser("~/.cache/astock_data"),
        ),
        "em_min_interval": float(os.environ.get("ASTOCK_EM_MIN_INTERVAL", "1.0")),
    }
