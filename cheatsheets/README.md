# 📱 Agent 高频面试题：一图速记卡合集

> [🏠 返回总目录](../README.md) ｜ [📋 完整题单](../00-question-bank.md) ｜ [🩺 简历自查清单](../self-check.md)

这里汇总了系列中 **29 道题**文末配套的「面试答法」竖版速记长图（每张包含：**两分钟回答主线 + 项目准备要点 + 高频失分点**），方便拷贝到手机相册在面试前快速过一遍。

> 注：第 01 题（RAG 链路）、第 02 题（AI Coding，含第 25 题）与第 15 题（RAG 排查）发布较早，未单独绘制竖版长图，可直接阅读对应文章末节的「面试怎么答」文字版。

## 按主题快速跳转

- **一、先搞清 Agent 是什么**：[21 怎么理解 Agent](#q21) · [09 Harness、Agent Loop、Runtime 是什么，怎么搭](#q09) · [27 Function Calling 的原理](#q27) · [07 Skill、MCP、Function Calling 的边界](#q07) · [08 Skill 怎么设计](#q08) · [18 MCP 原理和传输协议](#q18)
- **二、上下文、记忆与成本**：[05 上下文太长怎么办](#q05) · [06 记忆怎么设计](#q06) · [12 Token 成本怎么控，缓存命中率为什么不同](#q12) · [26 System Prompt 怎么设计、怎么调](#q26)
- **三、架构与编排怎么选**：[23 Workflow 和 Agent 怎么选](#q23) · [14 ReAct 和 Plan-and-Execute](#q14) · [03 为什么要多 Agent](#q03) · [17 意图识别和路由](#q17) · [10 LangGraph、LangChain](#q10) · [33 Java 和 Go 做 Agent](#q33)
- **四、让输出靠得住**：[22 结构化输出](#q22) · [24 工具很多怎么选对](#q24) · [19 幻觉怎么减少](#q19)
- **五、上线以后的工程与安全**：[11 工具调用失败、超时、参数出错怎么处理](#q11) · [28 死循环怎么防](#q28) · [32 长程任务与断点续跑](#q32) · [16 流式输出、延迟、并发](#q16) · [20 Agent 安全](#q20)
- **六、RAG 与知识库**：[01 文字版](../questions/01-rag-pipeline.md) · [15 文字版](../questions/15-rag-troubleshooting.md)
- **七、评测与 bad case 迭代**：[04 Agent 效果怎么评测](#q04) · [13 bad case 怎么定位、怎么回流](#q13)
- **八、综合实战与系统设计**：[02 文字版](../questions/02-ai-coding.md) · [30 主流 Harness 底层差异](#q30) · [31 SDD 规格驱动开发](#q31) · [29 从零设计一个 Agent](#q29)

---

## <a id="q03"></a>03｜为什么要多 Agent：怎么拆、怎么通信、结果谁汇总

📖 完整详解：[`questions/03-multi-agent.md`](../questions/03-multi-agent.md)

![03 为什么要多 Agent：怎么拆、怎么通信、结果谁汇总 面试答法](./03-multi-agent-cheatsheet.jpg)

---

## <a id="q04"></a>04｜Agent 效果怎么评测

📖 完整详解：[`questions/04-agent-eval.md`](../questions/04-agent-eval.md)

![04 Agent 效果怎么评测 面试答法](./04-agent-eval-cheatsheet.jpg)

---

## <a id="q05"></a>05｜上下文太长怎么办：压缩策略、上下文管理

📖 完整详解：[`questions/05-long-context.md`](../questions/05-long-context.md)

![05 上下文太长怎么办：压缩策略、上下文管理 面试答法](./05-long-context-cheatsheet.jpg)

---

## <a id="q06"></a>06｜记忆怎么设计：分几层、记什么、怎么取、怎么忘

📖 完整详解：[`questions/06-memory-design.md`](../questions/06-memory-design.md)

![06 记忆怎么设计：分几层、记什么、怎么取、怎么忘 面试答法](./06-memory-design-cheatsheet.jpg)

---

## <a id="q07"></a>07｜Skill、MCP、Function Calling 的边界

📖 完整详解：[`questions/07-skill-mcp-fc-boundary.md`](../questions/07-skill-mcp-fc-boundary.md)

![07 Skill、MCP、Function Calling 的边界 面试答法](./07-skill-mcp-fc-boundary-cheatsheet.jpg)

---

## <a id="q08"></a>08｜Skill 怎么设计：由什么组成、怎么按需加载

📖 完整详解：[`questions/08-skill-design.md`](../questions/08-skill-design.md)

![08 Skill 怎么设计：由什么组成、怎么按需加载 面试答法](./08-skill-design-cheatsheet.jpg)

---

## <a id="q09"></a>09｜Harness、Agent Loop、Runtime 是什么，怎么搭

📖 完整详解：[`questions/09-harness-and-agent-loop.md`](../questions/09-harness-and-agent-loop.md)

![09 Harness、Agent Loop、Runtime 是什么，怎么搭 面试答法](./09-harness-and-agent-loop-cheatsheet.jpg)

---

## <a id="q10"></a>10｜LangGraph、LangChain：为什么用，为什么不用

📖 完整详解：[`questions/10-langgraph-and-langchain.md`](../questions/10-langgraph-and-langchain.md)

![10 LangGraph、LangChain：为什么用，为什么不用 面试答法](./10-langgraph-and-langchain-cheatsheet.jpg)

---

## <a id="q11"></a>11｜工具调用失败、超时、参数出错怎么处理

📖 完整详解：[`questions/11-tool-call-failures.md`](../questions/11-tool-call-failures.md)

![11 工具调用失败、超时、参数出错怎么处理 面试答法](./11-tool-call-failures-cheatsheet.jpg)

---

## <a id="q12"></a>12｜Token 成本怎么控，缓存命中率为什么不同

📖 完整详解：[`questions/12-token-cost-and-cache.md`](../questions/12-token-cost-and-cache.md)

![12 Token 成本怎么控，缓存命中率为什么不同 面试答法](./12-token-cost-and-cache-cheatsheet.jpg)

---

## <a id="q13"></a>13｜bad case 怎么定位、怎么回流

📖 完整详解：[`questions/13-bad-case-and-flywheel.md`](../questions/13-bad-case-and-flywheel.md)

![13 bad case 怎么定位、怎么回流 面试答法](./13-bad-case-and-flywheel-cheatsheet.jpg)

---

## <a id="q14"></a>14｜ReAct 和 Plan-and-Execute：原理、缺点、怎么选

📖 完整详解：[`questions/14-react-and-plan-execute.md`](../questions/14-react-and-plan-execute.md)

![14 ReAct 和 Plan-and-Execute：原理、缺点、怎么选 面试答法](./14-react-and-plan-execute-cheatsheet.jpg)

---

## <a id="q16"></a>16｜流式输出、延迟、并发：怎么流、慢在哪、并发怎么控

📖 完整详解：[`questions/16-streaming-latency-concurrency.md`](../questions/16-streaming-latency-concurrency.md)

![16 流式输出、延迟、并发：怎么流、慢在哪、并发怎么控 面试答法](./16-streaming-latency-concurrency-cheatsheet.jpg)

---

## <a id="q17"></a>17｜意图识别和路由：怎么分、交给谁、分错了怎么办

📖 完整详解：[`questions/17-intent-and-routing.md`](../questions/17-intent-and-routing.md)

![17 意图识别和路由：怎么分、交给谁、分错了怎么办 面试答法](./17-intent-and-routing-cheatsheet.jpg)

---

## <a id="q18"></a>18｜MCP 原理和传输协议：一次工具调用是怎么走的

📖 完整详解：[`questions/18-mcp-protocol.md`](../questions/18-mcp-protocol.md)

![18 MCP 原理和传输协议：一次工具调用是怎么走的 面试答法](./18-mcp-protocol-cheatsheet.jpg)

---

## <a id="q19"></a>19｜幻觉怎么减少：给依据、定流程、核结果

📖 完整详解：[`questions/19-hallucination-mitigation.md`](../questions/19-hallucination-mitigation.md)

![19 幻觉怎么减少：给依据、定流程、核结果 面试答法](./19-hallucination-mitigation-cheatsheet.jpg)

---

## <a id="q20"></a>20｜Agent 安全：注入、越权和沙箱，防线放在哪一层

📖 完整详解：[`questions/20-agent-security.md`](../questions/20-agent-security.md)

![20 Agent 安全：注入、越权和沙箱，防线放在哪一层 面试答法](./20-agent-security-cheatsheet.jpg)

---

## <a id="q21"></a>21｜怎么理解 Agent：它和一次大模型调用差在哪

📖 完整详解：[`questions/21-what-is-an-agent.md`](../questions/21-what-is-an-agent.md)

![21 怎么理解 Agent：它和一次大模型调用差在哪 面试答法](./21-what-is-an-agent-cheatsheet.jpg)

---

## <a id="q22"></a>22｜结构化输出：JSON 怎么稳住

📖 完整详解：[`questions/22-structured-output.md`](../questions/22-structured-output.md)

![22 结构化输出：JSON 怎么稳住 面试答法](./22-structured-output-cheatsheet.jpg)

---

## <a id="q23"></a>23｜Workflow 和 Agent 怎么选：哪些步骤写死，哪些交给模型

📖 完整详解：[`questions/23-workflow-vs-agent.md`](../questions/23-workflow-vs-agent.md)

![23 Workflow 和 Agent 怎么选：哪些步骤写死，哪些交给模型 面试答法](./23-workflow-vs-agent-cheatsheet.jpg)

---

## <a id="q24"></a>24｜工具很多怎么选对：二十个和两百个是两种问题

📖 完整详解：[`questions/24-tool-selection-at-scale.md`](../questions/24-tool-selection-at-scale.md)

![24 工具很多怎么选对：二十个和两百个是两种问题 面试答法](./24-tool-selection-at-scale-cheatsheet.jpg)

---

## <a id="q26"></a>26｜System Prompt 怎么设计、怎么调

📖 完整详解：[`questions/26-system-prompt-design.md`](../questions/26-system-prompt-design.md)

![26 System Prompt 怎么设计、怎么调 面试答法](./26-system-prompt-design-cheatsheet.jpg)

---

## <a id="q27"></a>27｜Function Calling 的原理：模型怎么决定调哪个工具

📖 完整详解：[`questions/27-function-calling.md`](../questions/27-function-calling.md)

![27 Function Calling 的原理：模型怎么决定调哪个工具 面试答法](./27-function-calling-cheatsheet.jpg)

---

## <a id="q28"></a>28｜死循环怎么防：没到步数上限，怎么发现它在转圈

📖 完整详解：[`questions/28-loop-prevention.md`](../questions/28-loop-prevention.md)

![28 死循环怎么防：没到步数上限，怎么发现它在转圈 面试答法](./28-loop-prevention-cheatsheet.jpg)

---

## <a id="q29"></a>29｜从零设计一个 Agent：场景题按什么顺序答

📖 完整详解：[`questions/29-design-an-agent.md`](../questions/29-design-an-agent.md)

![29 从零设计一个 Agent：场景题按什么顺序答 面试答法](./29-design-an-agent-cheatsheet.jpg)

---

## <a id="q30"></a>30｜主流 Harness 底层差异：同样的循环，各家到底改了哪几层

📖 完整详解：[`questions/30-harness-internals.md`](../questions/30-harness-internals.md)

![30 主流 Harness 底层差异：同样的循环，各家到底改了哪几层 面试答法](./30-harness-internals-cheatsheet.jpg)

---

## <a id="q31"></a>31｜SDD 规格驱动开发：先立可验收契约，再让 AI 写代码

📖 完整详解：[`questions/31-spec-driven-development.md`](../questions/31-spec-driven-development.md)

![31 SDD 规格驱动开发：先立可验收契约，再让 AI 写代码 面试答法](./31-spec-driven-development-cheatsheet.jpg)

---

## <a id="q32"></a>32｜长程任务与断点续跑：挂了或等人审批，怎么安全续上

📖 完整详解：[`questions/32-long-running-tasks-and-resume.md`](../questions/32-long-running-tasks-and-resume.md)

![32 长程任务与断点续跑：挂了或等人审批，怎么安全续上 面试答法](./32-long-running-tasks-and-resume-cheatsheet.jpg)

---

## <a id="q33"></a>33｜Java 和 Go 做 Agent：Spring AI、Eino 与 Agent SDK 怎么选

📖 完整详解：[`questions/33-java-go-agent-frameworks.md`](../questions/33-java-go-agent-frameworks.md)

![33 Java 和 Go 做 Agent：Spring AI、Eino 与 Agent SDK 怎么选 面试答法](./33-java-go-agent-frameworks-cheatsheet.jpg)

---
