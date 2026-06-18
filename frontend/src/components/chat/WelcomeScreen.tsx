import { useTranslation } from "react-i18next";
import {
  Bot,
  TrendingUp,
  Globe,
  Sparkles,
  Users,
  UserCircle2,
  NotebookPen,
  Landmark,
} from "lucide-react";

interface Example {
  title: string;
  desc: string;
  prompt: string;
}

interface Category {
  label: string;
  icon: React.ReactNode;
  color: string;
  examples: Example[];
}

interface Props {
  onExample: (s: string) => void;
}

/**
 * Example prompts are intentionally hardcoded in Chinese (NOT i18n-translated)
 * so that regardless of the UI language the user picks, the message that gets
 * sent to the LLM agent is always Chinese. Combined with the
 * `CHINESE_SYSTEM_INSTRUCTION` prepended on the Agent side, this guarantees a
 * consistent Chinese conversation: the user's "input" prompt, the agent's
 * response, and the system directives are all in Simplified Chinese.
 *
 * If the user is in English UI mode and clicks a Chinese example, the chat
 * transcript will show the Chinese prompt as a "user" message — that is the
 * intended behavior (the user is, in effect, "typing" the Chinese prompt to
 * the agent). The agent's reply will be in Chinese too.
 */
const EXAMPLE_PROMPTS_ZH = {
  crossMarketPortfolio:
    "对 000001.SZ、BTC-USDT 和 AAPL 做风险平价投资组合的 2024 全年回测,并与等权基准对比",
  btcMacd:
    "回测 BTC-USDT 5 分钟 MACD 策略,fast=12、slow=26、signal=9,最近 30 天",
  usTechMaxDiv:
    "用 max_diversification 投资组合优化器回测 AAPL、MSFT、GOOGL、AMZN、NVDA,2024 全年",
  multiFactorAlpha:
    "在沪深 300 成分股上用动量、反转、波动率、换手率构建多因子 Alpha 模型,IC 加权因子合成,回测 2023-2024 年",
  optionsGreeks:
    "用 Black-Scholes 计算期权希腊字母:现货=100、行权=105、无风险利率=3%、波动率=25%、到期=90 天,分析 Delta/Gamma/Theta/Vega",
  investmentCommittee:
    "[群体团队模式] 使用 investment_committee 预设,评估在当前市场条件下应该做多还是做空 NVDA",
  quantStrategyDesk:
    "[群体团队模式] 使用 quant_strategy_desk 预设,在沪深 300 成分股上发现并回测最优动量策略",
  earningsReport: "总结已上传财报中的关键财务指标、风险因素与未来展望",
  macroResearch:
    "阅读最新的美联储会议纪要,并总结对股市和加密货币市场的关键要点",
  analyzeBrokerExport:
    "分析我刚上传的交易日志 —— 完整画像,包括持仓统计、胜率、热门标的和小时分布",
  diagnoseBehavior:
    "对我的交易日志运行 4 项行为诊断(处置效应、过度交易、追涨、锚定),并告诉我哪种偏差最伤害我的盈亏",
  checkConnector:
    "列出我的交易连接器配置,显示当前选中的是哪一个,然后检查该连接器。如果未就绪,准确告诉我缺少哪个配置步骤。不要下单或修改订单。",
  analyzePortfolio:
    "使用当前选中的交易连接器配置,总结我的账户、持仓、集中度、现金和投资组合风险。不要下单或修改订单。",
  quoteTrend:
    "使用当前选中的交易连接器获取 AAPL 报价和 30 根日线数据,然后总结当前报价相对于近期趋势的情况。保持只读。",
  trainShadow:
    "从我刚上传的交易日志训练我的影子账户 —— 展示提取出的规则并确认它们看起来符合我的行为",
  shadowDelta:
    "对美国市场最近 90 天做影子回测,并拆解我的盈亏与影子在哪里产生了偏离(规则违反、提前平仓、错过信号)",
  shadowReport: "渲染影子报告并给我 URL —— 以「你 vs 影子」的差值开头",
} as const;

export function WelcomeScreen({ onExample }: Props) {
  const { t } = useTranslation();

  const CATEGORIES: Category[] = [
    {
      label: t("welcome.categories.multiMarketBacktest"),
      icon: <TrendingUp className="h-4 w-4" />,
      color:
        "text-red-400 border-red-500/30 hover:border-red-500/60 hover:bg-red-500/5",
      examples: [
        {
          title: t("welcome.examples.crossMarketPortfolio"),
          desc: t("welcome.examples.crossMarketPortfolioDesc"),
          prompt: EXAMPLE_PROMPTS_ZH.crossMarketPortfolio,
        },
        {
          title: t("welcome.examples.btcMacd"),
          desc: t("welcome.examples.btcMacdDesc"),
          prompt: EXAMPLE_PROMPTS_ZH.btcMacd,
        },
        {
          title: t("welcome.examples.usTechMaxDiv"),
          desc: t("welcome.examples.usTechMaxDivDesc"),
          prompt: EXAMPLE_PROMPTS_ZH.usTechMaxDiv,
        },
      ],
    },
    {
      label: t("welcome.categories.researchAnalysis"),
      icon: <Sparkles className="h-4 w-4" />,
      color:
        "text-amber-400 border-amber-500/30 hover:border-amber-500/60 hover:bg-amber-500/5",
      examples: [
        {
          title: t("welcome.examples.multiFactorAlpha"),
          desc: t("welcome.examples.multiFactorAlphaDesc"),
          prompt: EXAMPLE_PROMPTS_ZH.multiFactorAlpha,
        },
        {
          title: t("welcome.examples.optionsGreeks"),
          desc: t("welcome.examples.optionsGreeksDesc"),
          prompt: EXAMPLE_PROMPTS_ZH.optionsGreeks,
        },
      ],
    },
    {
      label: t("welcome.categories.swarmTeams"),
      icon: <Users className="h-4 w-4" />,
      color:
        "text-violet-400 border-violet-500/30 hover:border-violet-500/60 hover:bg-violet-500/5",
      examples: [
        {
          title: t("welcome.examples.investmentCommittee"),
          desc: t("welcome.examples.investmentCommitteeDesc"),
          prompt: EXAMPLE_PROMPTS_ZH.investmentCommittee,
        },
        {
          title: t("welcome.examples.quantStrategyDesk"),
          desc: t("welcome.examples.quantStrategyDeskDesc"),
          prompt: EXAMPLE_PROMPTS_ZH.quantStrategyDesk,
        },
      ],
    },
    {
      label: t("welcome.categories.docWebResearch"),
      icon: <Globe className="h-4 w-4" />,
      color:
        "text-blue-400 border-blue-500/30 hover:border-blue-500/60 hover:bg-blue-500/5",
      examples: [
        {
          title: t("welcome.examples.earningsReport"),
          desc: t("welcome.examples.earningsReportDesc"),
          prompt: EXAMPLE_PROMPTS_ZH.earningsReport,
        },
        {
          title: t("welcome.examples.macroResearch"),
          desc: t("welcome.examples.macroResearchDesc"),
          prompt: EXAMPLE_PROMPTS_ZH.macroResearch,
        },
      ],
    },
    {
      label: t("welcome.categories.tradeJournal"),
      icon: <NotebookPen className="h-4 w-4" />,
      color:
        "text-orange-400 border-orange-500/30 hover:border-orange-500/60 hover:bg-orange-500/5",
      examples: [
        {
          title: t("welcome.examples.analyzeBrokerExport"),
          desc: t("welcome.examples.analyzeBrokerExportDesc"),
          prompt: EXAMPLE_PROMPTS_ZH.analyzeBrokerExport,
        },
        {
          title: t("welcome.examples.diagnoseBehavior"),
          desc: t("welcome.examples.diagnoseBehaviorDesc"),
          prompt: EXAMPLE_PROMPTS_ZH.diagnoseBehavior,
        },
      ],
    },
    {
      label: t("welcome.categories.tradingConnectors"),
      icon: <Landmark className="h-4 w-4" />,
      color:
        "text-cyan-400 border-cyan-500/30 hover:border-cyan-500/60 hover:bg-cyan-500/5",
      examples: [
        {
          title: t("welcome.examples.checkConnector"),
          desc: t("welcome.examples.checkConnectorDesc"),
          prompt: EXAMPLE_PROMPTS_ZH.checkConnector,
        },
        {
          title: t("welcome.examples.analyzePortfolio"),
          desc: t("welcome.examples.analyzePortfolioDesc"),
          prompt: EXAMPLE_PROMPTS_ZH.analyzePortfolio,
        },
        {
          title: t("welcome.examples.quoteTrend"),
          desc: t("welcome.examples.quoteTrendDesc"),
          prompt: EXAMPLE_PROMPTS_ZH.quoteTrend,
        },
      ],
    },
    {
      label: t("welcome.categories.shadowAccount"),
      icon: <UserCircle2 className="h-4 w-4" />,
      color:
        "text-emerald-400 border-emerald-500/30 hover:border-emerald-500/60 hover:bg-emerald-500/5",
      examples: [
        {
          title: t("welcome.examples.trainShadow"),
          desc: t("welcome.examples.trainShadowDesc"),
          prompt: EXAMPLE_PROMPTS_ZH.trainShadow,
        },
        {
          title: t("welcome.examples.shadowDelta"),
          desc: t("welcome.examples.shadowDeltaDesc"),
          prompt: EXAMPLE_PROMPTS_ZH.shadowDelta,
        },
        {
          title: t("welcome.examples.shadowReport"),
          desc: t("welcome.examples.shadowReportDesc"),
          prompt: EXAMPLE_PROMPTS_ZH.shadowReport,
        },
      ],
    },
  ];

  const CAPABILITY_CHIPS = [
    t("welcome.capabilities.financeSkills"),
    t("welcome.capabilities.swarmTeams"),
    t("welcome.capabilities.autoTools"),
    t("welcome.capabilities.markets"),
    t("welcome.capabilities.connectors"),
    t("welcome.capabilities.timeframes"),
    t("welcome.capabilities.optimizers"),
    t("welcome.capabilities.riskMetrics"),
    t("welcome.capabilities.options"),
    t("welcome.capabilities.pdfWeb"),
    t("welcome.capabilities.factorML"),
    t("welcome.capabilities.journalAnalyzer"),
    t("welcome.capabilities.shadowBacktest"),
    t("welcome.capabilities.memory"),
    t("welcome.capabilities.sessionSearch"),
  ];

  return (
    <div className="flex flex-col items-center justify-center min-h-[60vh] space-y-8 text-center">
      {/* Header */}
      <div className="space-y-3">
        <div className="h-16 w-16 mx-auto rounded-2xl bg-gradient-to-br from-primary/80 to-info/80 flex items-center justify-center shadow-lg">
          <Bot className="h-8 w-8 text-white" />
        </div>
        <div>
          <h2 className="text-2xl font-bold tracking-tight">
            {t("welcome.title")}
          </h2>
          <p className="text-xs text-muted-foreground mt-1 max-w-sm mx-auto leading-relaxed">
            {t("welcome.subtitle")}
          </p>
          <p className="text-sm text-muted-foreground mt-2 max-w-md leading-relaxed mx-auto">
            {t("welcome.describePrompt")}
          </p>
        </div>
      </div>

      {/* Capability chips */}
      <div className="flex flex-wrap justify-center gap-2 max-w-lg">
        {CAPABILITY_CHIPS.map((chip) => (
          <span
            key={chip}
            className="px-2.5 py-1 text-xs rounded-full border border-border/60 text-muted-foreground bg-muted/30"
          >
            {chip}
          </span>
        ))}
      </div>

      {/* Example categories grid */}
      <div className="w-full max-w-2xl text-left space-y-4">
        <p className="text-xs text-muted-foreground px-1">
          {t("welcome.tryExample")}
        </p>
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
          {CATEGORIES.map((cat) => (
            <div key={cat.label} className="space-y-2">
              <div
                className={`flex items-center gap-1.5 text-xs font-medium px-1 ${cat.color
                  .split(" ")
                  .filter((c) => c.startsWith("text-"))
                  .join(" ")}`}
              >
                {cat.icon}
                <span>{cat.label}</span>
              </div>
              <div className="space-y-1.5">
                {cat.examples.map((ex) => (
                  <button
                    key={ex.title}
                    onClick={() => onExample(ex.prompt)}
                    className={`block w-full text-left px-3 py-2.5 rounded-xl border transition-colors ${cat.color}`}
                  >
                    <span className="text-sm font-medium text-foreground leading-snug">
                      {ex.title}
                    </span>
                    <span className="block text-xs text-muted-foreground mt-0.5 leading-snug">
                      {ex.desc}
                    </span>
                  </button>
                ))}
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}

