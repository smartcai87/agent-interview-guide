# Agent 高频题 33. Java 和 Go 做 Agent：Spring AI、Eino 与 Agent SDK 怎么选

> [🏠 返回总目录](../README.md) ｜ [📋 完整题单](../00-question-bank.md) ｜ 模块：**三、架构与编排怎么选** ｜ 新增题（2026-10-19 至 12-20 样本）：**16 位作者 / 18 场**

阿里国际（天猫淘宝海外技术部）一场 AI 应用研发一面直接问：为什么用 Java 和 Spring AI，而不是 Python 生态？阿里淘天集团一面顺着 Spring AI 往下挖，追问 Flux 如何支持流式输出、Reactor 底层机制是什么。字节火山引擎后端一面连追四问：Eino 的核心组件有哪些，Chain 和 Graph 范式怎么区别，钩子函数了解哪些？卓尔摄影一场 AI 全栈社招则考到官方 SDK：为什么用 Claude Agent SDK，它和 LangChain、LangGraph 有什么区别，SDK 内置很多提示词你知道吗？

设想一家已有几十个 Java 或 Go 微服务的电商公司，要上线一个客服与运营 Agent，负责查订单、调风控核验、按规则发起退款或转人工审批。订单、风控、退款本来就在既有的 RPC 服务里，鉴权、限流、链路追踪和发布流水线全按 Java 或 Go 建好了。这时候选型面对的不是「哪种语言最好」，而是把 Agent 塞进现有工程体系里，哪条路的综合成本最低、出问题最可控。

Python 生态的 LangGraph 与 LangChain，以及「要不要用框架」的通用取舍，[第 10 题](./10-langgraph-and-langchain.md)讲过了。这篇补齐 Java、Go 与官方 Agent SDK 这一侧的工程选型与底层差异。

统计 2026-10-19 至 2026-12-20 期间牛客 444 场一手面经（225 位作者，其中核心 Agent 与 AI 岗 284 场、149 位作者），这道题命中 **16 位作者、18 场面试**。下表按问法方向归类，逐场记录见样本表。

| 追问方向 | 作者 | 场次 | 面经里的典型问法（转述） |
|---|---:|---:|---|
| Spring AI 与 Java 生态选型 | 10 | 12 | 为什么用 Java 和 Spring AI 而非 Python？Spring AI 核心组件有哪些？Flux 与 Reactor 底层机制是什么？为什么选 LangGraph4j？ |
| Eino 与 Go 生态框架 | 3 | 3 | 为什么选字节开源的 Eino？Eino 核心组件有哪些？Chain 和 Graph 的区别和钩子函数怎么用？ |
| Agent SDK 与多引擎适配 | 3 | 3 | 为什么用 Claude Agent SDK？SDK 内置提示词怎么控？Claude Agent SDK 和 Codex App Server 接口怎么统一？AgentScope 怎么建智能体？ |

## 一、问「为什么用 Java 或 Go 不用 Python」，本质在问哪四件事

阿里国际一面、阿里 QTeam（通义灵码）一面和一场前端转 Agent 的面试里，都在问 Java 相比 Python 做大模型应用有什么区别；上海一家游戏公司则反过来问，为什么 Java 基础扎实却选了 Python 做 Agent 平台。正反都在考同一件事：有没有按工程约束做取舍，而不是只会什么就硬上什么。

放回电商客服与运营 Agent 的例子里，选语言实际在权衡四件事：

1. **团队栈与微服务接入成本**。查单、风控、退款已经跑在 Spring Cloud、Dubbo 或 Go RPC 集群里，服务发现、鉴权、限流、分布式事务和告警都是现成的。用 Java 或 Go 写编排层，工具就是直调内部客户端，省掉跨语言协议桥接，也不用为 Agent 单独养一套 Python 运维体系。若团队本来以 Python 算法或全栈为主、要做独立实验平台，这条优势就不成立。
2. **高并发与长连接治理**。客服会话每条请求都是持续几秒到几十秒的 SSE 长连接，中间还夹着并发查单和风控调用。Java 的 WebFlux（Reactor Netty）或虚拟线程、Go 的 goroutine，在单机维持大量 I/O 密集型长连接、控超时和背压时内存开销低，线上排障工具也成熟。Python 配异步 I/O 也能扛并发，但遇到 CPU 密集解析、GIL 竞争或多 worker 进程内存膨胀时，治理成本更高。流式与并发的通用机制见[第 16 题](./16-streaming-latency-concurrency.md)。
3. **生态演进速度**。新模型接口、新协议、论文编排思路和评测框架，几乎都先出 Python 版，TypeScript 次之，Java 和 Go 往往慢半拍。前端转 Agent 那场面试就追问了自研 `AlibabaOpenAiChatModel` 遇到的困难。选非 Python 栈，经常要自己补厂商的新参数或多模态字段。
4. **线上业务与离线算法的边界**。文档解析、切分、本地 Embedding/Rerank 推理、批量评测和微调离 Python 更近；把查单、风控、退款串进线上流量则离业务主语言更近。先切清这两条线的边界，再决定单语言还是混布。

## 二、Java 生态：Spring AI、Flux 原理与 LangChain4j 取舍

假设电商主站跑在 Spring Boot 上，Java 侧高频追问集中在三块：Spring AI 核心抽象、`Flux` 流式机制，以及和 LangChain4j、图编排库的配合。

### 1. Spring AI 的四块核心组件

得物 Java 一面问 Spring AI 有哪些关键组件，西安初创小厂和科大讯飞二面也围绕 Spring AI 调用、RAG 和源码排障追问。按一次客服请求经过的链路看，核心是四块：

- **`ChatClient` 与 `ChatModel`**：`ChatModel` 屏蔽厂商协议差异，`ChatClient` 是面向业务的 Fluent API。底层通过 Spring HTTP 客户端通信的模型（如 Ollama、Mistral AI 等）通常以 `RestClient` 发同步 `.call()`、以 `WebClient` 发非阻塞 `.stream()`；使用厂商自有 SDK 的模型则走各自客户端。
- **`Advisor` 拦截器链**：分同步的 `CallAdvisor` 和流式的 `StreamAdvisor`，类似 Spring MVC 拦截器或 AOP 环绕通知，按 `Ordered` 顺序包在模型调用前后。日志（`SimpleLoggerAdvisor`）、记忆（`MessageChatMemoryAdvisor`）和 RAG（`QuestionAnswerAdvisor`）都挂在这一层。
- **`ToolCallback`、`@Tool` 与 `ToolCallingManager`**：把订单查询、风控校验等 Spring Bean 方法标上 `@Tool` 或注册成 `ToolCallback`。模型要求调工具时，默认注册的 `ToolCallingAdvisor` 驱动调用循环，由 `ToolCallingManager` 解析并执行方法、把结果写回上下文再请求模型。
- **`ChatMemory` 与 `ChatMemoryRepository`**：`MessageWindowChatMemory` 按轮次边界驱逐旧消息，避免把工具调用和返回结果截断成半截对话。生产环境把默认内存仓储换成 JDBC 或 MongoDB，按 `CONVERSATION_ID` 隔离会话。

### 2. Flux 流式输出与 Reactor 底层机制

阿里淘天集团一面直接问：Spring AI 的 `Flux` 如何支持流式输出，Reactor 的底层机制是什么？

客服场景里模型边吐字边经 SSE 推给前端。传统 Servlet 阻塞模型下，一条长连接占住一条线程等上游吐字，高峰期线程池很快打满。Spring AI 的 `.stream().content()` 返回 Project Reactor 的 `Flux<String>`（或 `Flux<ChatResponse>`），交给 Spring WebFlux 以 `text/event-stream` 输出，底层跑在 **Reactor Netty** 的非阻塞事件循环上：上游每来一个数据块，事件循环线程就编码写入响应，等待网络 I/O 期间线程立刻切去服务别的连接。

Project Reactor 底层实现 **Reactive Streams** 规范，核心是发布者（Publisher）、订阅者（Subscriber）、订阅关系（Subscription）和**背压（Backpressure）**。数据不是上游硬往下灌，而是下游通过 `Subscription.request(n)` 声明还能吃多少块；客户端网络变慢或断开时，需求归零或取消信号沿操作符链向上传递，暂停读取与缓冲，防止服务端内存撑爆。

实战里有个常见坑：不要在 WebFlux 的事件循环线程上直接执行阻塞式 JDBC 查单或同步 Dubbo 调用，否则会把少量 I/O 线程卡死。阻塞工具必须切到弹性线程池（如 `Schedulers.boundedElastic()`），或者把下游查库和 RPC 调用一起改成异步。

### 3. Spring AI、LangChain4j 与图编排怎么选

小天才一面里，候选人用 LangChain4j 配 LangGraph4j 做网页创作平台，被追问为什么选 LangGraph4j 以及工具调用配流式输出时的回调适配。这几个库并不在同一层：

| 框架或组件 | 所在层次 | 核心特点 | 在电商客服里的位置 |
|---|---|---|---|
| Spring AI | 基础集成层 | Spring 官方生态，自动装配与观测统一，内置单循环工具调用 | Spring Boot 主站做问答、RAG 和简单查单 |
| LangChain4j | 声明式抽象层 | 不绑定 Spring（支持 Quarkus 等），`AiServices` 接口代理强，结构化映射顺手 | 不想绑死 Spring 版本节奏，或重度依赖强类型输出 |
| LangGraph4j | 有环图编排层 | 复刻 LangGraph 的 `StateGraph`、条件边与检查点，可配 LangChain4j 或 Spring AI | 「查单 -> 风控 -> 超额挂起审批 -> 退款」这类带环与人工中断流程 |
| Spring AI Alibaba | 阿里云与图扩展层 | 扩展 Spring AI，补齐 `StateGraph`、`OverAllState` 与 `ReactAgent`，适配通义体系 | 国内 Spring 栈需要图编排与阿里云模型、观测配套 |

简单的「查单再回答」用 `ChatClient` 或 `AiServices` 就够；一旦涉及金额超阈值暂停挂起、等运营审批完再从断点恢复，就该引入 `StateGraph`，别在 `Advisor` 里硬糊状态机。

![Java生态分层与Flux背压](../assets/images/33-java-go-agent-frameworks-fig1.jpg)

## 三、Go 生态：字节 Eino 的设计取舍与适用边界

如果这家电商的网关、订单聚合和风控引擎本来就是 Go（Kitex / gRPC）写的，就会走到字节开源的 **CloudWeGo Eino**。字节火山引擎一面和小红书两场 AI 全栈面经里，追问集中在组件、编排范式、流式和回调。

### 1. 原子组件与三种编排范式

Eino 把原子组件和编排拆得很清。原子组件包括 `ChatModel`、`ChatTemplate`、`Retriever`、`Tool`/`ToolsNode`、`Indexer` 和 `Lambda`（把任意 Go 业务函数包装成节点，直接调现有订单和风控 RPC）。

编排层分三种范式，差别在**成不成环**以及**控制流和数据流是否分离**：

- **`Chain`**：线性串联封装，适合「模板 -> 模型 -> 解析」这类直通链路。
- **`Graph`**：有向图，支持条件分支、并行和**环**。一条边同时决定执行顺序和数据流向，上下游要求强类型对齐；ReAct 循环（`ChatModel -> ToolsNode -> ChatModel`）建在这一层。
- **`Workflow`**：和 `Graph` 同级但**不支持环**，把**控制流和数据流拆开**，支持结构体与 map 之间的**字段级映射**。在电商例子里，查单节点输出订单结构体，风控节点输出风险分，退款节点直接用 `MapFields` 从两个上游各挑所需字段拼成输入，省掉胶水转换节点。

### 2. 流式转换、回调切面与 ADK

Go 写流式编排容易堆满手写 channel。Eino 用 `schema.StreamReader` / `StreamWriter` 抽象了四种模式：`Invoke`（非流进非流出）、`Stream`（非流进流出）、`Collect`（流进非流出）、`Transform`（流进流出）。上游吐流、下游只收完整对象时，框架自动聚合或装箱；一个流扇出给多个节点和回调时，框架负责复制句柄。代价是所有消费端（含回调处理器）必须显式 `defer sr.Close()`，漏关会导致 goroutine 和内存泄漏。

观测与切面走 **Callbacks**，提供五个钩子：`OnStart`、`OnEnd`、`OnError`、`OnStartWithStreamInput`、`OnEndWithStreamOutput`，可按节点名定向绑定，用来打日志、统计 Token 和推前端流式进度。编排之上还有 **Eino ADK**，提供 `ChatModelAgent`、事件驱动 `Runner` 和 `Interrupt/Resume` 检查点。

Go 团队做高并发在线网关、看重编译期类型检查或原本在用 CloudWeGo 生态时，Eino 很顺手；但第三方集成与新范式跟进仍不如 Python，非 Go 团队没必要为此换语言。

![Eino编排与流式转换](../assets/images/33-java-go-agent-frameworks-fig2.jpg)

## 四、第三条路：官方 Agent SDK 与多引擎统一抽象

除了用编排框架自己拼循环，近期的面试越来越常问到直接嵌官方 **Agent SDK**，以及同时接多个引擎怎么抽象。

### 1. 官方 Agent SDK、AgentScope 与编排框架的边界

卓尔摄影社招连问：为什么用 Claude Agent SDK，它和 LangChain、LangGraph 什么区别，SDK 内置很多提示词你知道吗？

按[第 10 题](./10-langgraph-and-langchain.md)的分层，Spring AI、LangChain4j、Eino 和 LangGraph 是**编排框架或运行时**，提示词、循环、工具和压缩要自己搭；**Claude Agent SDK**、**Codex App Server** 交付的是**封装好的 Agent Harness**，把厂商调教好的主循环、上下文压缩、文件/终端工具和会话管理一起打包给你。

面试里点名的三个方案，各自解决的问题不同：

- **Claude Agent SDK**：把 Claude Code 执行引擎封成 Python / TypeScript 库，自带文件读写、Shell、搜索、MCP 和权限钩子。关于「内置提示词」容易答错：交互式 Claude Code CLI 默认加载完整内置系统提示词，但 Agent SDK 不传 `systemPrompt` 时默认只给支撑工具调用的**极简提示词**；需要完整能力要显式指定 `claude_code` 预设（可 `append` 追加业务规则），或传自定义字符串完全替换。它适合代码生成和开放式任务，硬套「金额超 500 走审批再退款」这类确定性业务状态机反而别扭，且绑定厂商循环。
- **Codex App Server**：OpenAI 把 Codex 核心 Harness 做成常驻进程（`codex app-server`），走 **JSON-RPC 2.0** 双向通信（默认 `stdio` 按换行分隔 JSONL，也支持 WebSocket）。核心实体是 **Thread（持久化会话）-> Turn（单轮任务）-> Item（消息、推理、工具调用等原子单元）**，支持恢复、分叉以及服务端反向发请求向宿主索要工具审批。
- **AgentScope**（佰聆数据一面问到）：面向多智能体协作的框架（含 Python 版和基于 Reactor 的 `agentscope-java`）。以 `ReActAgent` 为核心，`Toolkit` 注册工具函数与技能（Java 版支持 `AgentSkillRepository`），多 Agent 群聊和消息广播由 `MsgHub` 统一调度。

### 2. 多引擎接口差异怎么统一

上海一家游戏公司面经问到：Claude Agent SDK 和 Codex App Server 接口差异很大，怎么统一？紧接着又问：接 JSON-RPC 时怎么防拆包、粘包？

前者通常是进程内异步流迭代器，后者是子进程双向 JSON-RPC。工程上用**适配器模式加统一事件协议**：

1. 业务层只依赖统一的 `AgentExecutor` 接口，只暴露四个动作：创建或恢复会话、发起一轮任务并返回标准事件流、回传审批决策、取消执行。
2. 定义内部标准事件（如 `TextDelta`、`ToolCallRequested`、`ApprovalRequired`、`TurnFinished`、`ExecutionError`），由 `ClaudeExecutor` 和 `CodexExecutor` 分别翻译底层协议。
3. `stdio` 和 TCP 都是字节流，没有天然消息边界，一次 `read()` 可能读到半条 JSON（拆包）或粘在一起的两条（粘包）。接 Codex App Server 这类 JSONL 通道时，读端必须维护行缓冲区按 `\n` 切帧后再解析，并给单条消息设大小上限；自定义 TCP 传输则配长度前缀帧头。

至于卓尔摄影那场最后问的「为什么不直接对接底层模型供应商」：直连底层 API 最透明、无黑盒提示词，适合确定性强的核心业务编排；接 Agent SDK 省掉重造文件、Shell、压缩和循环的成本，适合研发提效与开放式任务。两者按任务形态选，不冲突。

## 五、企业落地怎么组合：单语言直连还是双语混布

回到电商客服与运营 Agent。落地时常见三种组合：

| 架构形态 | 电商例子里的分工 | 优势 | 主要代价 | 适用条件 |
|---|---|---|---|---|
| **Java / Go 单语言直连** | 查单、风控、退款与编排全在 Spring AI 或 Eino 内完成 | 零跨语言联调，直接复用 RPC、鉴权和监控 | 新模型和评测生态慢半拍 | 工具都在内部微服务，流程明确，无 Python 运维底座 |
| **双语混布（Java/Go 网关 + Python Agent）** | Java/Go 管网关、鉴权、SSE、交易写接口和审批状态机；Python 跑图编排、文档解析与评测 | 兼顾线上高并发稳定与 AI 生态迭代速度 | 多一套跨语言契约、追踪和部署成本 | 编排复杂、重度多模态与 RAG 优化，且有专职 AI 团队 |
| **宿主服务 + 官方 Agent SDK** | Java/Go 做租户、权限、配额和审计外壳，经适配器调 Claude Agent SDK 或 Codex App Server | 拿现成 Harness，上线快 | 绑定厂商循环与定价，难插细粒度确定性分支 | 内部 Coding Agent、运维排障、文档处理等开放任务 |

选双语混布时，边界要在一开始划死：

- **Java / Go 侧守业务底线**：认证、租户隔离、限流、SSE 推送、写操作幂等和人工审批状态机留在主语言侧，通过 HTTP、gRPC 或 MCP Server 把只读查询与受控写接口暴露给 Python，不让 Agent 直连核心交易库。小天才一面里的实习项目也是这套思路：Java 后端承接请求再调容器化 Agent 服务，查库走预定义接口和固定脚本，不放开自由 SQL。
- **Python 侧管智能与实验**：负责复杂编排、文档解析、重排模型、离线评测集和策略迭代。
- **跨语言只传契约**：用版本化 Schema 和统一 `trace_id` 通信，流式事件带明确状态码和心跳，避免线上排障跨栈甩锅。

反过来，如果只是「查单 + 调 5 个内部风控与退款接口 + 标准知识库问答」，直接用团队最熟的 Spring AI 或 Eino 单语言跑通，省下的跨语言运维成本往往比多出几个 Python 插件更划算。

![多引擎适配与企业落地边界](../assets/images/33-java-go-agent-frameworks-fig3.jpg)

## 六、面试怎么答

**两分钟主线**

1. **回答「为什么用 Java 或 Go 不用 Python」**：按四件事展开，团队栈与微服务接入成本、高并发长连接治理、AI 生态跟进速度、线上业务与离线算法边界，讲工程总成本而不是吹单一语言。
2. **Java 生态分两层**：基础集成看 Spring AI（`ChatClient`、`Advisor`、`ToolCallback`、`ChatMemory`）和 LangChain4j（`AiServices`）；`Flux` 流式讲清 WebFlux 与 Reactor Netty 的非阻塞事件循环、Reactive Streams 背压，以及阻塞调用切弹性线程池；需要有环流转和人工中断时接 `StateGraph`（LangGraph4j 或 Spring AI Alibaba Graph）。
3. **Go 生态讲清 Eino**：原子组件加 `Chain`/`Graph`/`Workflow`（重点说出 `Graph` 支持环但控数合一、`Workflow` 无环但控数分离且支持字段映射），流式靠四种范式自动转换但必须 `defer sr.Close()` 防泄漏，观测走五个回调钩子，开箱循环看 ADK。
4. **官方 Agent SDK 站在 Harness 层**：自带循环、工具和压缩；Claude Agent SDK 默认极简提示词，需显式开 `claude_code` 预设或自定义替换；Codex App Server 走常驻进程和 JSON-RPC 2.0（Thread/Turn/Item）。
5. **多引擎统一靠适配器加标准事件流**：业务层只依赖 `AgentExecutor` 接口，屏蔽协议差异；接 `stdio`/TCP JSON-RPC 必须按行缓冲（JSONL）或帧头解决拆包、粘包。
6. **落地给组合方案**：工具都在内部微服务、流程明确就单语言直连；重度 RAG、多模态或高频实验就双语混布，Java/Go 守网关和交易底线，Python 管编排与评测；开放式研发或自主任务嵌官方 Agent SDK。

**准备自己的项目**

选一个真实写过的项目，按四步准备：团队原有技术栈和周边微服务是什么；为什么选当前框架（Spring AI、LangChain4j、Eino、Python 或官方 SDK），排除了哪个备选；踩过哪一个具体坑（流式碰上工具回调、Reactor 线程被阻塞、流未关闭泄漏、多模型参数不兼容或跨语言超时）；如果流量涨十倍或新增第二个引擎，抽象层怎么改。没用过的框架如实说清边界，别硬背不熟的 API。

**容易答错的地方**

- 被问「Java 和 Python 怎么选」，只背「Java 性能高、Python 生态好」，落不到微服务接入、背压和离线链路边界。
- 讲 Spring AI `Flux` 只说「异步非阻塞」，说不出 Reactor 背压机制，也没意识到事件循环里写阻塞 JDBC 会卡死线程。
- 把 Spring AI、LangChain4j 和 LangGraph4j 当平级替代品，分不清基础抽象层和有环图编排层。
- 聊 Eino 只背组件名，说不出 `Graph` 与 `Workflow` 在成环、控数分离和字段映射上的差别，漏提流不关闭会泄漏。
- 以为 Claude Agent SDK 默认自带完整 Claude Code 提示词，或拿官方 Agent SDK 硬套强确定性审批状态机。
- 多引擎适配把底层 SDK 事件透传到业务层，或接 `stdio`/TCP JSON-RPC 忘了按行缓冲处理拆包、粘包。

<details>
<summary>📱 <b>点击展开本题「一图速记卡」</b>（适合存手机考前速览，全部卡片见 <a href="../cheatsheets/README.md">速记卡合集</a>）</summary>

![Agent 高频题 33 面试答法速记卡](../cheatsheets/33-java-go-agent-frameworks-cheatsheet.jpg)

</details>

## 出处

> 📊 **开源样本表**：本题复核整理的 **18 条**面经命中记录（含发帖日期、标题、牛客原帖链接、脱敏作者哈希与问法分类）已开源，见 [`data/hits/33-java-go-agent-frameworks.csv`](../data/hits/33-java-go-agent-frameworks.csv)。

面经按发帖人记述转述，样本范围为 2026-10-19 至 2026-12-20 牛客 444 场一手面经，逐场分类见样本命中表。

- Spring AI 与 Java 生态选型：[理想智能应用研发一面](https://www.nowcoder.com/discuss/941713098040221696) · [小天才 AI 应用工程师（穿戴）一面](https://www.nowcoder.com/discuss/943115023751053312) · [蔚来 AI 智能体应用研发一面](https://www.nowcoder.com/feed/main/detail/c625966ca0b94facba8e18d9ad48e196) · [西安初创小厂面经](https://www.nowcoder.com/feed/main/detail/67cde5754892465eb1484d82dd7a0c65) · [得物 Java（推荐系统）一面](https://www.nowcoder.com/discuss/946737367262502912) · [科大讯飞后端三面](https://www.nowcoder.com/discuss/947459858423443456) · [沈阳共兴达 MES 开发秋招 AI 面](https://www.nowcoder.com/feed/main/detail/b502019e1ebf4d58903f5d26f1776cc3) · [字节中国交易与广告 AI 全栈实习一面](https://www.nowcoder.com/feed/main/detail/c1afa60c2b9e4b25a39e27c31fed3d8c) · [阿里淘天集团一面](https://www.nowcoder.com/feed/main/detail/178d63fa61084cd39883d84c404f8157) · [前端转 Agent 面试记录](https://www.nowcoder.com/feed/main/detail/20688cce02ef436ab95bdc8e67afd366) · [阿里 QTeam（通义灵码）一面](https://www.nowcoder.com/feed/main/detail/8343edb0cfe649f7af70cf7e1fa6558a) · [阿里国际（天猫淘宝海外技术部）AI 应用研发一面](https://www.nowcoder.com/feed/main/detail/88f10f7de6ca44b88025d705093eed02)。
- Eino 与 Go 生态框架：[字节火山引擎后端一面](https://www.nowcoder.com/discuss/955961652292132864) · [小红书 AI 全栈（跨境电商）](https://www.nowcoder.com/feed/main/detail/0aa496b4322f4cde8eba5a986f9b97c9) · [小红书 AI 全栈一面](https://www.nowcoder.com/feed/main/detail/9ee0dfa27014438cad17a8ef4e25d9ba)。
- Agent SDK 与多引擎适配：[佰聆数据助理 AI 应用开发工程师一面](https://www.nowcoder.com/feed/main/detail/3e95d47e9d4d40e09b1e5f2e8daf06c9) · [上海游戏小厂与深圳小厂面试](https://www.nowcoder.com/feed/main/detail/d9b8497a80cb472d99774cac03397f5e) · [卓尔摄影 AI 全栈开发社招面经](https://www.nowcoder.com/discuss/957607560478035968)。

外部技术资料按框架分组，均为 2026-12-20 核验到的官方文档与源码仓库，API 细节随版本演进，引用前请以当前文档为准。

- Java 生态与响应式机制：[Spring AI ChatClient API](https://docs.spring.io/spring-ai/reference/api/chatclient.html) · [Spring AI Advisors API](https://docs.spring.io/spring-ai/reference/api/advisors.html) · [Spring AI Tool Calling](https://docs.spring.io/spring-ai/reference/api/tools.html) · [Spring AI Chat Memory](https://docs.spring.io/spring-ai/reference/api/chat-memory.html) · [Spring WebFlux](https://docs.spring.io/spring-framework/reference/web/webflux.html) · [Project Reactor Reference](https://projectreactor.io/docs/core/release/reference/) · [Spring AI Alibaba](https://github.com/alibaba/spring-ai-alibaba) · [LangChain4j AI Services](https://docs.langchain4j.dev/tutorials/ai-services) · [LangGraph4j](https://github.com/langgraph4j/langgraph4j)。
- Go 生态 Eino：[CloudWeGo Eino GitHub](https://github.com/cloudwego/eino) · [CloudWeGo Eino 官方文档](https://www.cloudwego.io/docs/eino/)。
- 官方 Agent SDK 与多智能体框架：[Claude Agent SDK 文档](https://code.claude.com/docs/en/agent-sdk/overview) · [Unlocking the Codex harness: how we built the App Server（OpenAI）](https://openai.com/index/unlocking-the-codex-harness-how-we-built-the-app-server/) · [Codex App Server 文档](https://learn.chatgpt.com/docs/app-server) · [AgentScope Python](https://github.com/agentscope-ai/agentscope) · [AgentScope Java](https://github.com/agentscope-ai/agentscope-java)。

---

**系列导航**
- **按题号顺序**：⬅️ 上一题：[32｜长程任务与断点续跑：挂了或等人审批，怎么安全续上](./32-long-running-tasks-and-resume.md) ｜ 🏠 [返回总目录](../README.md) ｜ ➡️ 下一篇：[简历与项目自查清单](../self-check.md)
- **同模块（三、架构与编排怎么选）**：⬅️ 同模块上一篇：[10｜LangGraph、LangChain：为什么用，为什么不用](./10-langgraph-and-langchain.md)
- **原文与讨论**：首发于 X（[@cxjwin](https://x.com/cxjwin)，2026-12-24）· [查看原帖与评论区](https://x.com/cxjwin/status/2135978901717578059)
