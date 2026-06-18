---
name: a-share-research
category: data-source
description: A 股扩展数据源（行情估值、研报、新闻、公告、基础数据、信号/资金面）。基于 a-stock-data（移植自 TradingAgents-astock），无 Tushare token 需求。当用户需要 A 股个股/市场维度的非 K 线数据时使用。
---

## 能力概览

本 skill 暴露 **6 个 agent tool**，覆盖 Vibe-Trading loader 层（历史 K 线）与 `tushare_fundamentals`（Tushare PIT 财报）之外的 A 股「投研面」数据。全部免费、零 token，底层为移植自 `TradingAgents-astock` 的 `agent/src/astock_data/vendor.py`（20 个公开函数）。

| Tool | 用途 | 主要数据源 |
|------|------|-----------|
| `astock_quote` | 实时估值 / 盘口：PE(TTM) / PB / 总市值（亿）/ 涨跌停 / 现价 | 腾讯 HTTP（无 Key） |
| `astock_fundamentals` | 基础数据：财务快照（37 字段）/ 利润表 / 资产负债表 / 现金流量表 | mootdx TCP（快照）+ 新浪 HTTP（三表） |
| `astock_research` | 研报：同花顺一致预期 EPS / 东财机构研报列表 | 同花顺 HTTP（需 `lxml`）+ 东财 reportapi |
| `astock_news` | 新闻：个股新闻 + 全球财经资讯 | 东财 push2 HTTP |
| `astock_filings` | 公告：巨潮官方公告列表 + 内部交易/增减持 | 巨潮 cninfo HTTP + 东财 datacenter |
| `astock_signals` | 信号 / 资金面：龙虎榜 / 解禁 / 资金流 / 北向 / 概念板块 / 热点 / 行业排名（按 `category` 分发，共 7 类） | 东财 datacenter / 东财 push2 / 同花顺 / 百度 |

> 历史 K 线（OHLCV）**不走本 skill**，请用 `get_market_data`（loader 层，5 源 fallback）。

## 数据源

| 数据源 | 协议 | 是否需要 Key | 封 IP 风险 |
|--------|------|-------------|-----------|
| mootdx | TCP 7709 | 否 | 最低（直连通达信服务器） |
| 腾讯财经 | HTTP | 否 | 低 |
| 东财 datacenter | HTTP | 否 | 中（需走 `em_get` 串行限流） |
| 东财 push2 | HTTP | 否 | 中-高（限流更严，偶发 HTTP 000） |
| 新浪财经 | HTTP | 否 | 低（财务三表） |
| 同花顺 | HTTP | 否 | 中（一致预期需 `lxml` 解析） |
| 巨潮 cninfo | HTTP | 否 | 低（官方公告平台） |

## 使用决策树

按数据类型选 tool：

- **历史 K 线 / OHLCV** → `get_market_data`（loader 层，**不走本 skill**）
- **实时估值 / 盘口 / PE·PB·市值** → `astock_quote`（腾讯，秒级）
- **财务三表（免费，无 token）** → `astock_fundamentals`（新浪三表 + mootdx 快照）
- **财务三表（Tushare 严格 PIT 口径，回测用）** → `tushare_fundamentals`（保持原样，**双源不互斥**）
- **研报 / 机构一致预期 EPS** → `astock_research`
- **个股新闻 / 全球财经资讯** → `astock_news`
- **官方公告 / 内部交易 / 增减持** → `astock_filings`
- **龙虎榜 / 解禁 / 资金流 / 北向 / 概念板块 / 热点 / 行业排名** → `astock_signals`（按 `category` 分发）

`astock_signals` 的 `category` 合法值与所需参数（以 `vendor.py` 真实签名为准）：

| category | 需要的参数 | 说明 |
|----------|-----------|------|
| `hot` | （日期，可空=今天） | 当日热门股 |
| `northbound` | 日期（必填） | 沪深股通净买入（实时分钟级 + 本地缓存历史） |
| `concept` | symbol（必填） | 个股所属概念板块 |
| `fund_flow` | symbol + 日期（都必填） | 个股资金流 |
| `dragon_tiger` | symbol + 日期（都必填，`lookback_days` 可选） | 龙虎榜 |
| `lockup` | symbol + 日期（都必填，`lookback_days` 可选） | 解禁日历 |
| `industry` | symbol + 日期（都必填，`top_n` 可选） | 同行业对比排名 |

## 降级策略

所有 tool 返回 **JSON 字符串**，含 `ok` 字段：

- `ok: true` → 数据在 `data`（文本）或 `quote` / `rows` / `count` 等字段中。
- `ok: false` → **诚实降级**，不静默吞错。错误原因在 `error` 字段。
- **agent 应查看 `error` 字段**判断是「换源 / 重试 / 换网络」还是「确属无覆盖」：
  - 可选依赖缺失（如 `lxml` / `mootdx`）→ `error` 提示 `ModuleNotFoundError`，对应 pip 安装即可恢复。
  - 东财 push2 间歇风控（HTTP 000 / 空结果）→ 非代码 bug，重试或调大 `EM_MIN_INTERVAL`。
  - 标的确实无覆盖（如次新股无研报）→ `error` 明确说明无数据，属正常。

> **失败不是错，吞错才是错**：任何取数失败都会如实暴露 `ok:false`，agent 据此决策。

## 防封注意事项

东财系接口（push2 / datacenter / reportapi）统一走 vendor 内置的 `_em_get()` 串行限流：**两次请求最小间隔 ≥ `EM_MIN_INTERVAL` 秒 + 0.1~0.5s 随机抖动 + requests.Session 复用**。高频批量调用仍可能触发服务端风控（返回空 / HTTP 000）。

| 接口族 | 封 IP 风险 | 建议 |
|--------|-----------|------|
| mootdx（TCP） | 最低 | 优先用于 F10 / 财务快照 |
| 腾讯（HTTP） | 低 | 实时估值首选 |
| 东财 datacenter | 中 | 已限流，单股查询安全 |
| 东财 push2 | 中-高 | 批量场景调大间隔 |

**环境变量调优**：

- `EM_MIN_INTERVAL`：东财请求最小间隔（秒，默认 `1.0`）。**批量 / 多 Agent 场景建议设为 `1.5~2`** 降速防封。
- `ASTOCK_CACHE_DIR`：本地缓存目录（北向资金快照、OHLCV CSV），默认 `~/.cache/astock_data`。

> mootdx（TCP）封 IP 风险最低，腾讯次之；东财系最需注意限流。海外服务器需代理才能连通国内接口。

## 可选依赖

| 依赖 | 用途 | 安装 | 是否已在 pyproject |
|------|------|------|-------------------|
| `stockstats` | 技术指标计算（K 线指标） | `pip install stockstats` | ✅ 已声明 |
| `mootdx` | F10 财务快照 + 内部交易（TCP 行情） | `pip install mootdx` | ⚠️ 可选（缺失时对应 category 降级） |
| `lxml` | 同花顺一致预期 EPS 解析 | `pip install lxml` | ⚠️ 可选（缺失时 `astock_research` 降级） |

> `mootdx` 与 `lxml` 为**懒加载**：缺失不影响模块 import 与其它 tool，仅在调用对应路径时报 `ModuleNotFoundError` 并降级为 `ok:false`。`stockstats` 已在 `pyproject.toml` 声明。

## 与现有能力的边界

- **不替换 loader 层**：历史 K 线仍走 `get_market_data`（tushare / mootdx / baostock / tencent / akshare fallback 链不变）。
- **不替换 `tushare_fundamentals`**：Tushare 走严格 PIT（point-in-time）口径用于回测；`astock_fundamentals` 走免费源用于投研展示。**双源并存**，优先级由 agent / 本决策树决定。
- **纯增量**：本 skill 新增的 6 个 tool 与 `astock_data/` 模块对既有功能零侵入。
