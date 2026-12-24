# Agent 高频面试题指南：题单与 32 篇逐题详解

![Agent 高频面试题合集](./assets/cover-collection.jpg)

RAG 链路怎么讲？多 Agent 为什么要拆？有了 MCP 为什么还要 Skill？上下文太长了怎么办？

这份指南把牛客网上两个月（2026-08-18 至 10-18）的 Agent / AI 应用开发一手面经整理成了一份高频题单，再把 **29 道高频题**一题一篇展开写成 **28 篇工程详解**（第 25 题并入第 02 篇）。2026 年 12 月又从之后两个月（10-19 至 12-20）的面经里补了 **4 道新增题**（第 30～33 题），现在一共 **33 题、32 篇详解**。

- **样本底数**：题单基于 **171 位独立作者、332 场面试，涉及近 80 家公司**（按独立发帖人去重排序）；撰写各篇详解时，对库内保留链接的 **500+ 篇面经**做了人工逐条复核与扩扫。新增的第 30～33 题取自另一段样本：2026-10-19 至 12-20 的 **444 场面经、225 位作者**，不和题单的排名混排。
- **不背模板**：每篇按工程链路拆解「解决什么问题 → 原理是什么 → 有哪些取舍 → 面试官怎么顺着追问」，文末附**两分钟回答主线**、**项目准备要点**、**高频失分点**与**牛客原帖出处**。
- **数据开源**：复核整理的 **30 张脱敏样本命中表 CSV（1,751 条命中记录）** 随仓库一并开源，每道题怎么问、谁在问均可回溯核对。
- **在线阅读站**：<https://smartcai87.github.io/agent-interview-guide/>（支持主题侧边栏、暗色模式与跨篇全文搜索）

---

## 快速导航

| 入口 | 适合场景 | 内容说明 |
|---|---|---|
| 📋 **[00｜完整面试题单与趋势](./00-question-bank.md)** | 先摸底考什么 | 29 题常见问法、轮次与公司分布、8–10 月考频趋势、算法岗补充、低频题与统计方法 |
| 🧭 **[按 8 大主题系统读](#按主题路线读)** | 距离面试还有 1～2 周 | 按知识依赖关系排好的 8 条路线，避免概念打架 |
| ⚡ **[29 题考频总表](#all-questions)** | 距离面试还有 2～3 天 | 从排前面的高频题往下刷，配合每篇末节「面试怎么答」 |
| 🆕 **[新增 4 题（第 30～33 题）](#new-questions)** | 前 29 题已经看过 | 题单之后两个月的面经里另外整理出的四道题：主流 Harness 底层差异、SDD、长程任务与断点续跑、Java / Go 框架选型 |
| 🩺 **[简历与项目自查清单](./self-check.md)** | 改简历 / 准备项目深挖 | 对照「只会背概念的失分回答」与「真做过要准备的数字和证据」，附 JD 与面经反差对比 |
| 📱 **[29 张一图速记卡合集](./cheatsheets/README.md)** | 考前 30 分钟速览 | 汇总文末配套的竖版「面试答法」长图，适合存手机相册 |
| 📊 **[面经样本命中表数据集](./data/README.md)** | 复核数据或二次分析 | 30 张 CSV 命中记录（含日期、标题、原帖链接、匿名作者哈希、问法分类） |

---

## 按主题路线读

题号大致按考频排。如果是第一次系统准备，建议按下面 8 个主题模块走：

### 一、先搞清 Agent 是什么
`21` → `09` → `27` → `07` → `08` → `18`

- **[21｜怎么理解 Agent：它和一次大模型调用差在哪](./questions/21-what-is-an-agent.md)**：拿一次线上 500 排查对比单次调用和 Agent，定义落在工具、循环、下一步由模型定三个要素上；讲清与 Chatbot、RAG 问答及传统前后端开发的区别。
- **[09｜Harness、Agent Loop、Runtime 是什么，怎么搭](./questions/09-harness-and-agent-loop.md)**：分清三个词各管什么，讲模型决策、程序执行与停止条件，Harness 要补哪些能力，以及 Runtime 的状态、隔离与平滑升级。
- **[27｜Function Calling 的原理：模型怎么决定调哪个工具](./questions/27-function-calling.md)**：把一次查物流的前后请求和响应摆出来，看工具定义怎么进输入、模型输出什么、谁来执行、并行调用顺序谁定。
- **[07｜Skill、MCP、Function Calling 的边界：有了 MCP 为什么还要 Skill](./questions/07-skill-mcp-fc-boundary.md)**：三样东西各在哪一层，MCP 与直接调 API / CLI 怎么选，Skill 与系统提示词、脚本有什么区别。
- **[08｜Skill 怎么设计：由什么组成、怎么按需加载](./questions/08-skill-design.md)**：围绕 Skill 的目录结构与渐进式加载，讲怎么把一类任务整理成按需注入上下文的说明与脚本。
- **[18｜MCP 原理和传输协议：一次工具调用是怎么走的](./questions/18-mcp-protocol.md)**：用一次步行路线查询讲清 Host、Client、Server 分工，JSON-RPC 消息怎样经 stdio 或 Streamable HTTP 传输，以及新旧协议在握手、会话和断线上的差别。

### 二、上下文、记忆与成本
`05` → `06` → `12` → `26`

- **[05｜上下文太长怎么办：压缩策略、上下文管理](./questions/05-long-context.md)**：每轮放什么，快满了先清什么、怎么压缩，压完怎么验证没丢约束，以及哪些内容该移到窗口外。
- **[06｜记忆怎么设计：分几层、记什么、怎么取、怎么忘](./questions/06-memory-design.md)**：短期与长期记忆分层，写入时机，用户偏好变了怎么更新与淘汰，以及多 Agent、多用户隔离。
- **[12｜Token 成本怎么控，缓存命中率为什么不同](./questions/12-token-cost-and-cache.md)**：先算一次请求的四种价格和随轮数平方增长的账；再讲前缀缓存怎么被打断、不同 Coding Agent 命中率为何不同、模型分层与预算硬拦截。
- **[26｜System Prompt 怎么设计、怎么调：从一版退款客服提示词改起](./questions/26-system-prompt-design.md)**：拿一版系统提示词逐节改：放哪几块、哪些约束必须交给代码、怎么评测证明改对了，以及与 Context Engineering、Harness 的边界。

### 三、架构与编排怎么选
`23` → `14` → `03` → `17` → `10` → `33`

- **[23｜Workflow 和 Agent 怎么选：哪些步骤写死，哪些交给模型](./questions/23-workflow-vs-agent.md)**：同一张退款申请写成两种架构，按步骤可列举性、出错代价、延迟成本和审计要求做取舍，讲清「受控」落在哪几处。
- **[14｜ReAct 和 Plan-and-Execute：原理、缺点、怎么选](./questions/14-react-and-plan-execute.md)**：两者的差别在下一步什么时候定；讲各自的短板、组合方式、长任务怎么防跑偏，以及 AI Coding 里的 Plan 模式。
- **[03｜为什么要多 Agent：怎么拆、怎么通信、结果谁汇总](./questions/03-multi-agent.md)**：单 Agent 也能并行调工具，为什么还要拆？讲拆分的收益与代价、通信方式、结论冲突仲裁及超时预算控制。
- **[17｜意图识别和路由：怎么分、交给谁、分错了怎么办](./questions/17-intent-and-routing.md)**：类别为什么按处理方式分而不按话题分，规则、小模型、大模型怎么级联，口语歧义、多意图及分错后的回退。
- **[10｜LangGraph、LangChain：为什么用，为什么不用](./questions/10-langgraph-and-langchain.md)**：厘清两者当前关系，拆解状态、节点、检查点与恢复重跑的坑，正面回答「为什么用框架、为什么自研」。
- **[33｜Java 和 Go 做 Agent：Spring AI、Eino 与 Agent SDK 怎么选](./questions/33-java-go-agent-frameworks.md)**（新增）：「为什么用 Java 或 Go 不用 Python」在问哪四件事；Spring AI 的核心抽象和 Flux 流式机制，LangChain4j 与 LangGraph4j 怎么选；Eino 的组件、图编排和回调；Claude Agent SDK、Codex App Server 与 AgentScope 的边界，以及多引擎怎么统一适配。

### 四、让输出靠得住
`22` → `24` → `19`

- **[22｜结构化输出：JSON 怎么稳住](./questions/22-structured-output.md)**：提示词、JSON 模式与约束解码各保证什么，开了严格模式后还要校验什么，流式解析与弱模型兜底。
- **[24｜工具很多怎么选对：二十个和两百个是两种问题](./questions/24-tool-selection-at-scale.md)**：从删改合并、优化描述，到延迟加载与工具搜索、按领域分层，以及怎么用评测集抓出最常混淆的两个工具。
- **[19｜幻觉怎么减少：给依据、定流程、核结果](./questions/19-hallucination-mitigation.md)**：分清五类幻觉与模型不愿说「不知道」的原因，从给依据、确定性步骤交代码、工具层与输出前校验三处下手。

### 五、上线以后的工程与安全
`11` → `28` → `32` → `16` → `20`

- **[11｜工具调用失败、超时、参数出错怎么处理](./questions/11-tool-call-failures.md)**：先按可否重试与副作用分类，讲参数纠错、超时设定、为什么重试只在一层做、幂等防重与子 Agent 容错。
- **[28｜死循环怎么防：没到步数上限，怎么发现它在转圈](./questions/28-loop-prevention.md)**：区分几类转圈，讲终止上限、重复轨迹检测、提醒/封路/收尾三步处置，以及多 Agent 互踢皮球怎么拦。
- **[32｜长程任务与断点续跑：挂了或等人审批，怎么安全续上](./questions/32-long-running-tasks-and-resume.md)**（新增）：拿一个跑 30 分钟、改 200 条配置的运维 Agent，讲断点续跑要存哪四类状态、按什么粒度恢复，进程重启、断连和 Worker 假死时怎么靠 Checkpoint、幂等键和租约做到不重做、不双跑，自研状态机、LangGraph 和 Temporal 怎么选，以及等人审批时怎么挂起和恢复。
- **[16｜流式输出、延迟、并发：怎么流、慢在哪、并发怎么控](./questions/16-streaming-latency-concurrency.md)**：分清三套指标，讲 SSE 与 WebSocket 选型、断线续推、半截 JSON 处理、延迟拆解、异步任务与高并发限流。
- **[20｜Agent 安全：注入、越权和沙箱，防线放在哪一层](./questions/20-agent-security.md)**：分清越狱、提示词注入与越权，讲注入拦不住时怎么靠最小权限兜底、服务端鉴权、子 Agent 隔离及 Docker / gVisor / MicroVM 沙箱强度。

### 六、RAG 与知识库
`01` → `15`

- **[01｜讲讲你的 RAG 链路](./questions/01-rag-pipeline.md)**：题单排第一的高频题。沿离线建库（解析、切分、向量化、HNSW/IVF 索引）与在线问答（改写、BM25+向量多路召回、RRF 融合、Cross-Encoder 重排、引用生成）逐环拆解。
- **[15｜RAG 效果差、召回不准，从哪排查](./questions/15-rag-troubleshooting.md)**：把「答得不好」拆到知识库、召回、重排、生成四段，讲分段指标、知识冲突与拒答，附现象到排查动作的对照表。

### 七、评测与 bad case 迭代
`04` → `13`

- **[04｜Agent 效果怎么评测](./questions/04-agent-eval.md)**：评测集从哪来、代码判分与 LLM-as-a-Judge 怎么校准、多次运行防抖动，以及面试里哪些准确率数字一追就破。
- **[13｜bad case 怎么定位、怎么回流](./questions/13-bad-case-and-flywheel.md)**：Trace 记什么、怎么找第一处走偏、修完回到哪一层（提示词、工具、知识库还是评测集）、哪些脏数据不该回流。

### 八、综合实战与系统设计
`02`（含 `25`） → `30` → `31` → `29`

- **[02｜平时用哪些 AI Coding 工具，怎么用](./questions/02-ai-coding.md)**（含 **[25｜怎么保证 AI 生成代码的质量](./questions/25-ai-code-quality.md)**）：不限岗位都在问。按「会用（工作流与 `AGENTS.md`）→ 懂原理（上下文与沙箱）→ 能把关（审查与门禁）→ 现场上机题」四层展开。
- **[30｜主流 Harness 底层差异：同样的循环，各家到底改了哪几层](./questions/30-harness-internals.md)**（新增）：把同一个改代码加跑测试的任务放进 Claude Code、Codex CLI、DeepSeek Harness、Pi、OpenClaw 和 Hermes，对比元工具、上下文压缩与落盘、沙箱和协议适配，再讲个人通用 Harness 为什么不能照搬进垂直业务。
- **[31｜SDD 规格驱动开发：先立可验收契约，再让 AI 写代码](./questions/31-spec-driven-development.md)**（新增）：从给存量订单系统加优惠券叠加核销接口讲起：SDD 约束什么、和 Vibe Coding 差在哪，OpenSpec、Spec Kit、Kiro、Superpowers 各管哪一段，静态规范、Hook、Spec 与 Code Wiki 四层怎么配合，以及模型变强后 SDD 还要不要。
- **[29｜从零设计一个 Agent：场景题按什么顺序答](./questions/29-design-an-agent.md)**：现场给需求怎么按 10 分钟分配作答。拿企业知识库问答走完完整六步，再横向对比 Coding Agent、智能客服与数据分析 Agent，并把后续追问全部映射回前 28 题，可作全系列总复习索引。

---

## <a id="all-questions"></a>29 道高频题总表（按考频排序）

> 「题单」列为 332 场 Agent / AI 应用面经中的独立作者数与场次；「复核 / 重扫」列为撰写详解时人工重读样本池后的数字（口径说明见 [data/README.md](./data/README.md)）。

| # | 题目与详解链接 | 模块 | 题单（作者/场次） | 复核 / 重扫 | 问得多的公司 | 速记卡 |
|---:|---|---|---|---|---|---|
| 01 | [讲讲你的 RAG 链路](./questions/01-rag-pipeline.md) | RAG | 67 / 82 | 逐条核对 | 字节、百度、阿里、美团 | [文字版](./questions/01-rag-pipeline.md) |
| 02 | [平时用哪些 AI Coding 工具，怎么用](./questions/02-ai-coding.md) | 综合实战 | 65 / 83 | 208 / 332（全岗） | 字节、百度、阿里、美团 | [文字版](./questions/02-ai-coding.md) |
| 03 | [为什么要多 Agent：怎么拆、怎么通信、结果谁汇总](./questions/03-multi-agent.md) | 架构编排 | 50 / 63 | 50 / 59 | 字节、百度、阿里、美团 | [速记图](./cheatsheets/README.md#q03) |
| 04 | [Agent 效果怎么评测](./questions/04-agent-eval.md) | 评测迭代 | 49 / 64 | 59 / 88 | 字节、阿里、腾讯、百度 | [速记图](./cheatsheets/README.md#q04) |
| 05 | [上下文太长怎么办：压缩策略、上下文管理](./questions/05-long-context.md) | 上下文与成本 | 49 / 64 | 58 / 78 | 字节、阿里、百度、美团 | [速记图](./cheatsheets/README.md#q05) |
| 06 | [记忆怎么设计：分几层、记什么、怎么取、怎么忘](./questions/06-memory-design.md) | 上下文与成本 | 48 / 56 | 49 / 62 | 字节、百度、阿里、蚂蚁 | [速记图](./cheatsheets/README.md#q06) |
| 07 | [Skill、MCP、Function Calling 的边界](./questions/07-skill-mcp-fc-boundary.md) | 基础概念 | 47 / 59 | 53 / 77 | 字节、阿里、百度、美团 | [速记图](./cheatsheets/README.md#q07) |
| 08 | [Skill 怎么设计：由什么组成、怎么按需加载](./questions/08-skill-design.md) | 基础概念 | 45 / 52 | 27 帖代表样本 | 字节、阿里、快手、百度 | [速记图](./cheatsheets/README.md#q08) |
| 09 | [Harness、Agent Loop、Runtime 是什么，怎么搭](./questions/09-harness-and-agent-loop.md) | 基础概念 | 43 / 55 | 73 / 98（全岗） | 字节、阿里、百度、蚂蚁 | [速记图](./cheatsheets/README.md#q09) |
| 10 | [LangGraph、LangChain：为什么用，为什么不用](./questions/10-langgraph-and-langchain.md) | 架构编排 | 40 / 55 | 68 / 97（全岗） | 字节、阿里、百度、讯飞 | [速记图](./cheatsheets/README.md#q10) |
| 11 | [工具调用失败、超时、参数出错怎么处理](./questions/11-tool-call-failures.md) | 线上工程 | 32 / 33 | 36 / 39 | 字节、百度、美团 | [速记图](./cheatsheets/README.md#q11) |
| 12 | [Token 成本怎么控，缓存命中率为什么不同](./questions/12-token-cost-and-cache.md) | 上下文与成本 | 30 / 33 | 49 / 59 | 字节、阿里、腾讯、快手 | [速记图](./cheatsheets/README.md#q12) |
| 13 | [bad case 怎么定位、怎么回流](./questions/13-bad-case-and-flywheel.md) | 评测迭代 | 29 / 38 | 54 / 76 | 阿里、腾讯、美团、网易 | [速记图](./cheatsheets/README.md#q13) |
| 14 | [ReAct 和 Plan-and-Execute：原理、缺点、怎么选](./questions/14-react-and-plan-execute.md) | 架构编排 | 29 / 32 | 50 / 62 | 阿里、字节、美团、百度 | [速记图](./cheatsheets/README.md#q14) |
| 15 | [RAG 效果差、召回不准，从哪排查](./questions/15-rag-troubleshooting.md) | RAG | 29 / 30 | 31 / 33 | 字节、阿里、小红书 | [文字版](./questions/15-rag-troubleshooting.md) |
| 16 | [流式输出、延迟、并发：怎么流、慢在哪、并发怎么控](./questions/16-streaming-latency-concurrency.md) | 线上工程 | 26 / 31 | 56 / 72 | 字节、百度 | [速记图](./cheatsheets/README.md#q16) |
| 17 | [意图识别和路由：怎么分、交给谁、分错了怎么办](./questions/17-intent-and-routing.md) | 架构编排 | 26 / 29 | 46 / 57 | 分布较散 | [速记图](./cheatsheets/README.md#q17) |
| 18 | [MCP 原理和传输协议：一次工具调用是怎么走的](./questions/18-mcp-protocol.md) | 基础概念 | 25 / 26 | 34 / 38 | 字节、阿里、拼多多 | [速记图](./cheatsheets/README.md#q18) |
| 19 | [幻觉怎么减少：给依据、定流程、核结果](./questions/19-hallucination-mitigation.md) | 可靠输出 | 24 / 28 | 36 / 39 | 字节、美团、阿里 | [速记图](./cheatsheets/README.md#q19) |
| 20 | [Agent 安全：注入、越权和沙箱，防线放在哪一层](./questions/20-agent-security.md) | 线上工程 | 23 / 28 | 42 / 58 | 美团、蚂蚁、百度 | [速记图](./cheatsheets/README.md#q20) |
| 21 | [怎么理解 Agent：它和一次大模型调用差在哪](./questions/21-what-is-an-agent.md) | 基础概念 | 20 / 23 | 44 / 46 | 字节、阿里 | [速记图](./cheatsheets/README.md#q21) |
| 22 | [结构化输出：JSON 怎么稳住](./questions/22-structured-output.md) | 可靠输出 | 18 / 18 | 13 / 13 | 字节、百度、阿里 | [速记图](./cheatsheets/README.md#q22) |
| 23 | [Workflow 和 Agent 怎么选：哪些步骤写死，哪些交给模型](./questions/23-workflow-vs-agent.md) | 架构编排 | 17 / 23 | 26 / 37 | 阿里、字节、百度 | [速记图](./cheatsheets/README.md#q23) |
| 24 | [工具很多怎么选对：二十个和两百个是两种问题](./questions/24-tool-selection-at-scale.md) | 可靠输出 | 16 / 18 | 18 / 21 | 字节等 | [速记图](./cheatsheets/README.md#q24) |
| 25 | [怎么保证 AI 生成代码的质量（并入第 02 题）](./questions/25-ai-code-quality.md) | 综合实战 | 16 / 18 | 58 / 67（把关类） | 字节、网易 | [见第 02 题](./questions/02-ai-coding.md) |
| 26 | [System Prompt 怎么设计、怎么调](./questions/26-system-prompt-design.md) | 上下文与成本 | 14 / 15 | 28 / 32 | 百度、字节 | [速记图](./cheatsheets/README.md#q26) |
| 27 | [Function Calling 的原理：模型怎么决定调哪个工具](./questions/27-function-calling.md) | 基础概念 | 14 / 14 | 24 / 26 | 字节、阿里、腾讯、百度 | [速记图](./cheatsheets/README.md#q27) |
| 28 | [死循环怎么防：没到步数上限，怎么发现它在转圈](./questions/28-loop-prevention.md) | 线上工程 | 11 / 12 | 23 / 28 | 字节、阿里 | [速记图](./cheatsheets/README.md#q28) |
| 29 | [从零设计一个 Agent：场景题按什么顺序答](./questions/29-design-an-agent.md) | 综合实战 | 11 / 11 | 29 / 33 | 网易、百度 | [速记图](./cheatsheets/README.md#q29) |

## <a id="new-questions"></a>新增 4 题（2026-10-19 至 12-20 样本）

> 题单统计到 2026-10-18 为止。这 4 题取自之后两个月的牛客一手面经：444 场、225 位作者，其中核心 Agent 与 AI 岗 284 场、149 位作者。「样本」列是这段面经里的独立作者数与场次，不和上面的排名混排。

| # | 题目与详解链接 | 模块 | 样本（作者/场次） | 速记卡 |
|---:|---|---|---|---|
| 30 | [主流 Harness 底层差异：同样的循环，各家到底改了哪几层](./questions/30-harness-internals.md) | 综合实战 | 28 / 41 | [速记图](./cheatsheets/README.md#q30) |
| 31 | [SDD 规格驱动开发：先立可验收契约，再让 AI 写代码](./questions/31-spec-driven-development.md) | 综合实战 | 13 / 15 | [速记图](./cheatsheets/README.md#q31) |
| 32 | [长程任务与断点续跑：挂了或等人审批，怎么安全续上](./questions/32-long-running-tasks-and-resume.md) | 线上工程 | 19 / 23 | [速记图](./cheatsheets/README.md#q32) |
| 33 | [Java 和 Go 做 Agent：Spring AI、Eino 与 Agent SDK 怎么选](./questions/33-java-go-agent-frameworks.md) | 架构编排 | 16 / 18 | [速记图](./cheatsheets/README.md#q33) |

---

## 本地启动在线文档站（VitePress）

本仓库内置了 VitePress 配置，支持**左侧主题/考频双视图目录、右侧本篇大纲、暗色模式与跨 32 篇的本地全文搜索**：

```bash
npm install
npm run docs:dev
```

推送至 GitHub 后，`.github/workflows/deploy-docs.yml` 会自动构建并发布到 GitHub Pages（在仓库 `Settings -> Pages -> Build and deployment` 中选择 `GitHub Actions` 即可生效）。

---

## 作者与许可协议

- **作者**：[@cxjwin](https://x.com/cxjwin)（X / Twitter），全系列首发于 X Articles。
- **许可协议**：正文与配图采用 **[CC BY-NC-SA 4.0](./LICENSE)**（个人免费学习，非商业转载请保留 `@cxjwin` 署名与本仓库链接；**严禁任何付费课程、资料包售卖、付费社群搬运或洗稿商用**）；代码示例与脚本采用 MIT 协议。
