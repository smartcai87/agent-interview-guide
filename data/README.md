# 📊 面经样本命中表数据集（脱敏版）

> [🏠 返回总目录](../README.md) ｜ [📋 完整题单与统计方法](../00-question-bank.md)

本目录收录了撰写各篇详解时人工逐篇复核整理的 **30 张面经样本命中表**（共 **1,751 条**命中记录），用于支撑每篇开头的「追问方向考频表」与文末「出处」。

## 字段与隐私合规说明

每张 CSV 包含以下 5 列：

| 字段 | 说明 |
|---|---|
| `发帖日期` | 牛客原帖发布日期（第 01～29 题：2026-08-18 至 2026-10-18 秋招季；第 30～33 题：2026-10-19 至 2026-12-20） |
| `标题` | 原帖标题（用于识别公司、岗位方向与面试轮次） |
| `链接` | 牛客网原帖 URL（可点击回溯核对上下文） |
| `作者（哈希）` | 发帖人标识经单向哈希截断后的匿名串，仅用于「同一作者发多帖只计一次独立作者数」去重 |
| `问法分类` | 该场面试中的追问归入对应详解的哪一个子方向 |

- **不搬运原文**：数据集仅记录元数据、分类标签与原帖链接，不存储面经正文内容。
- **两套统计底数说明**：「题单」数字是在筛选后的 332 场 Agent/AI 应用相关面经中按关键词归类并按独立作者去重；撰写各篇详解时，在保留链接的样本池（231 场～516 篇，其中第 02、09、10 题做过不限岗位的全量重扫）中进行了人工重读，补入了不带显式关键词的问法并剔除了后端同名八股噪声，因此两套数字分列展示、不直接相加。
- **新增题用的是另一段样本**：第 30～33 题取自 2026-10-19 至 12-20 的牛客一手面经（444 场、225 位作者，其中核心 Agent 与 AI 岗 284 场、149 位作者），发帖时间在题单样本之后，数字不和前 29 题的两套底数混排。
- 第 01 题（RAG 链路）与第 15 题（RAG 排查）成稿最早，出处已列于对应文章末尾，未单独导出命中表 CSV。

## 文件清单

| 题号 | 题目 | 数据文件 | 命中记录行数 | 对应详解 |
|---|---|---|---:|---|
| 02 | 平时用哪些 AI Coding 工具，怎么用（不限岗重扫） | [`hits/02-ai-coding-rescan.csv`](./hits/02-ai-coding-rescan.csv) | 332 | [查看详解](../questions/02-ai-coding.md) |
| 03 | 为什么要多 Agent：怎么拆、怎么通信、结果谁汇总 | [`hits/03-multi-agent.csv`](./hits/03-multi-agent.csv) | 59 | [查看详解](../questions/03-multi-agent.md) |
| 04 | Agent 效果怎么评测 | [`hits/04-agent-eval.csv`](./hits/04-agent-eval.csv) | 88 | [查看详解](../questions/04-agent-eval.md) |
| 05 | 上下文太长怎么办：压缩策略、上下文管理 | [`hits/05-long-context.csv`](./hits/05-long-context.csv) | 78 | [查看详解](../questions/05-long-context.md) |
| 06 | 记忆怎么设计：分几层、记什么、怎么取、怎么忘 | [`hits/06-memory-design.csv`](./hits/06-memory-design.csv) | 62 | [查看详解](../questions/06-memory-design.md) |
| 07 | Skill、MCP、Function Calling 的边界 | [`hits/07-skill-mcp-fc-boundary.csv`](./hits/07-skill-mcp-fc-boundary.csv) | 77 | [查看详解](../questions/07-skill-mcp-fc-boundary.md) |
| 08 | Skill 怎么设计：由什么组成、怎么按需加载 | [`hits/08-skill-design.csv`](./hits/08-skill-design.csv) | 27 | [查看详解](../questions/08-skill-design.md) |
| 09 | Harness、Agent Loop、Runtime 是什么，怎么搭 | [`hits/09-harness-and-agent-loop.csv`](./hits/09-harness-and-agent-loop.csv) | 98 | [查看详解](../questions/09-harness-and-agent-loop.md) |
| 10 | LangGraph、LangChain：为什么用，为什么不用 | [`hits/10-langgraph-and-langchain.csv`](./hits/10-langgraph-and-langchain.csv) | 97 | [查看详解](../questions/10-langgraph-and-langchain.md) |
| 11 | 工具调用失败、超时、参数出错怎么处理 | [`hits/11-tool-call-failures.csv`](./hits/11-tool-call-failures.csv) | 39 | [查看详解](../questions/11-tool-call-failures.md) |
| 12 | Token 成本怎么控，缓存命中率为什么不同 | [`hits/12-token-cost-and-cache.csv`](./hits/12-token-cost-and-cache.csv) | 59 | [查看详解](../questions/12-token-cost-and-cache.md) |
| 13 | bad case 怎么定位、怎么回流 | [`hits/13-bad-case-and-flywheel.csv`](./hits/13-bad-case-and-flywheel.csv) | 76 | [查看详解](../questions/13-bad-case-and-flywheel.md) |
| 14 | ReAct 和 Plan-and-Execute：原理、缺点、怎么选 | [`hits/14-react-and-plan-execute.csv`](./hits/14-react-and-plan-execute.csv) | 62 | [查看详解](../questions/14-react-and-plan-execute.md) |
| 16 | 流式输出、延迟、并发：怎么流、慢在哪、并发怎么控 | [`hits/16-streaming-latency-concurrency.csv`](./hits/16-streaming-latency-concurrency.csv) | 72 | [查看详解](../questions/16-streaming-latency-concurrency.md) |
| 17 | 意图识别和路由：怎么分、交给谁、分错了怎么办 | [`hits/17-intent-and-routing.csv`](./hits/17-intent-and-routing.csv) | 57 | [查看详解](../questions/17-intent-and-routing.md) |
| 18 | MCP 原理和传输协议：一次工具调用是怎么走的 | [`hits/18-mcp-protocol.csv`](./hits/18-mcp-protocol.csv) | 38 | [查看详解](../questions/18-mcp-protocol.md) |
| 19 | 幻觉怎么减少：给依据、定流程、核结果 | [`hits/19-hallucination-mitigation.csv`](./hits/19-hallucination-mitigation.csv) | 39 | [查看详解](../questions/19-hallucination-mitigation.md) |
| 20 | Agent 安全：注入、越权和沙箱，防线放在哪一层 | [`hits/20-agent-security.csv`](./hits/20-agent-security.csv) | 58 | [查看详解](../questions/20-agent-security.md) |
| 21 | 怎么理解 Agent：它和一次大模型调用差在哪 | [`hits/21-what-is-an-agent.csv`](./hits/21-what-is-an-agent.csv) | 46 | [查看详解](../questions/21-what-is-an-agent.md) |
| 22 | 结构化输出：JSON 怎么稳住 | [`hits/22-structured-output.csv`](./hits/22-structured-output.csv) | 13 | [查看详解](../questions/22-structured-output.md) |
| 23 | Workflow 和 Agent 怎么选：哪些步骤写死，哪些交给模型 | [`hits/23-workflow-vs-agent.csv`](./hits/23-workflow-vs-agent.csv) | 37 | [查看详解](../questions/23-workflow-vs-agent.md) |
| 24 | 工具很多怎么选对：二十个和两百个是两种问题 | [`hits/24-tool-selection-at-scale.csv`](./hits/24-tool-selection-at-scale.csv) | 21 | [查看详解](../questions/24-tool-selection-at-scale.md) |
| 26 | System Prompt 怎么设计、怎么调 | [`hits/26-system-prompt-design.csv`](./hits/26-system-prompt-design.csv) | 32 | [查看详解](../questions/26-system-prompt-design.md) |
| 27 | Function Calling 的原理：模型怎么决定调哪个工具 | [`hits/27-function-calling.csv`](./hits/27-function-calling.csv) | 26 | [查看详解](../questions/27-function-calling.md) |
| 28 | 死循环怎么防：没到步数上限，怎么发现它在转圈 | [`hits/28-loop-prevention.csv`](./hits/28-loop-prevention.csv) | 28 | [查看详解](../questions/28-loop-prevention.md) |
| 29 | 从零设计一个 Agent：场景题按什么顺序答 | [`hits/29-design-an-agent.csv`](./hits/29-design-an-agent.csv) | 33 | [查看详解](../questions/29-design-an-agent.md) |
| 30 | 主流 Harness 底层差异：同样的循环，各家到底改了哪几层（新增题） | [`hits/30-harness-internals.csv`](./hits/30-harness-internals.csv) | 41 | [查看详解](../questions/30-harness-internals.md) |
| 31 | SDD 规格驱动开发：先立可验收契约，再让 AI 写代码（新增题） | [`hits/31-spec-driven-development.csv`](./hits/31-spec-driven-development.csv) | 15 | [查看详解](../questions/31-spec-driven-development.md) |
| 32 | 长程任务与断点续跑：挂了或等人审批，怎么安全续上（新增题） | [`hits/32-long-running-tasks-and-resume.csv`](./hits/32-long-running-tasks-and-resume.csv) | 23 | [查看详解](../questions/32-long-running-tasks-and-resume.md) |
| 33 | Java 和 Go 做 Agent：Spring AI、Eino 与 Agent SDK 怎么选（新增题） | [`hits/33-java-go-agent-frameworks.csv`](./hits/33-java-go-agent-frameworks.csv) | 18 | [查看详解](../questions/33-java-go-agent-frameworks.md) |
