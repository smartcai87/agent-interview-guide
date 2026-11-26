# 🩺 简历与项目自查清单：从「只会背概念」到「真做过」

> [🏠 返回总目录](./README.md) ｜ [📋 完整题单](./00-question-bank.md) ｜ [📱 速记卡合集](./cheatsheets/README.md)

在统计的 171 位作者面经里，超过三成明确记录了**顺着简历项目一路往下追问**。原理能讲清楚只是前五分钟，真正拉开分差的是后面：「为什么选这个方案」「数字怎么测出来的」「出过什么事故」。

这份清单汇总了 28 篇详解里的**高频失分回答**与**真做过应当准备的数字/证据**，并附上一份大厂社招 JD 与真实面经的对照。投简历或进面试间前，可以拿自己的一个核心项目逐行过一遍。

---

## 一、JD 写什么 vs 面试真问什么

把十家大厂官网 426 条标题带「Agent / 智能体」的应用开发社招 JD，和这份牛客面经样本放在一起看，有两组很明显的反差（注：官网 JD 以 3 年以上社招为主，牛客面经以秋招和实习发帖为主，人群差异本身也是原因之一）：

### 1. 面试问得比 JD 写得更多的方向（提前准备选型理由）

| 方向 | 为什么面试高频出现 | 面试官真正想听什么 | 对应题号 |
|---|---|---|---|
| **LangGraph / LangChain** | JD 点名率仅约 8%–14%，但面经里超两成作者被问到 | 不是考 API 背诵，而是借框架考**选型判断**：为什么用开源框架、为什么不用而自研，哪些能力是框架给的、哪些是你补的 | [第 10 题](./questions/10-langgraph-and-langchain.md) |
| **AI Coding 工作流** | 不只 Agent 岗问，全栈、后端、前端、客户端、测开都在问（1,046 篇重扫里占 332 场） | 用工具写代码不丢人，**说不清哪些边界是自己定的、怎么把关 diff** 才丢分 | [第 02 题](./questions/02-ai-coding.md) |
| **多 Agent 拆分理由** | 简历重灾区：很多项目为了显得复杂硬拆多个 Agent | 被反问一句「单 Agent 调多个工具也能并行，为什么非要拆成多 Agent？」能不能接住 | [第 03 题](./questions/03-multi-agent.md) |
| **Skill / MCP / FC 边界** | 9–10 月占比从 11% 一路涨到 25% | 三样东西分别解决哪一层的问题，放进上下文占多少 Token，合规规则能不能只写在 Skill 里 | [第 07 题](./questions/07-skill-mcp-fc-boundary.md)、[第 08 题](./questions/08-skill-design.md) |
| **Harness 与 Agent Loop** | 四分之一作者被问「怎么理解 Harness」 | 模型只管输出文本和调用意图，模型外面的循环、状态持久化、隔离与崩溃恢复怎么搭 | [第 09 题](./questions/09-harness-and-agent-loop.md) |

### 2. JD 常写、校招一面少单列，但二面与社招必追深水区的方向

- **评测与回归（JD 提及率超半数，5 年以上岗要求更高）**：很多面试官不直接问「怎么做评测」，而是盯着简历上的「准确率提升 20%」问：**测试集多少条？谁判的对错？跑了几遍排除波动？线上没标注怎么看？**（见 [第 04 题](./questions/04-agent-eval.md)）
- **可观测、成本与线上稳定性**：校招面经里问得少，社招与二面常顺着项目追问：**Trace 记什么、存哪？前缀缓存命中率多少？单次任务花多少钱？首 Token P95 多少？**（见 [第 12 题](./questions/12-token-cost-and-cache.md)、[第 13 题](./questions/13-bad-case-and-flywheel.md)、[第 16 题](./questions/16-streaming-latency-concurrency.md)）
- **编程语言与工程底座**：超七成 JD 点名语言（近半写成 Python / Go / Java / TS 任一），手撕仍以 LeetCode 常规题为主（50 位作者提及），Redis、MySQL、并发与超时幂等常嵌在 Agent 场景里一起考。

---

## 二、九大模块自查表：一问就露馅 vs 真做过的证据

对着你简历上的项目，检查右边这一列能不能脱口而出：

| 模块 | ❌ 容易露馅的「背概念」答法 | ✅ 真做过能拿出来的数字与细节 | 复习入口 |
|---|---|---|---|
| **RAG 链路与排查** | 只背「切分、向量化、检索、生成」四步；被问答不准时上来就答「换 Embedding 模型 / 加 Rerank」，不做分段定位；说不清哪些是 Dify 默认做的、哪些是自己改的。 | 每块切多大、为什么这么定；召回留 Top 几、重排取 Top 几；带一个真实排查案例：**现象是什么 → 分段指标卡在哪一环 → 改了什么 → 前后数字对比**。 | [01](./questions/01-rag-pipeline.md) · [15](./questions/15-rag-troubleshooting.md) |
| **AI Coding 与代码把关** | 只报工具名；说项目全是 AI 写的却讲不清自己干了什么；被问上下文压缩和沙箱只会说「它很智能」；上机题全程乱聊不看 diff。 | 你的 `AGENTS.md` / `CLAUDE.md` 里写了哪几条硬规则；准备一个例子：**AI 第一版哪里写错了、你怎么发现的、后来靠什么门禁防住同类问题**。 | [02](./questions/02-ai-coding.md) · [25](./questions/25-ai-code-quality.md) |
| **工具、MCP 与 Skill** | 把 Function Calling 说成「模型自己调了接口」；以为工具定义不占上下文；被问 MCP 底层只答 HTTP 漏掉 JSON-RPC 和 stdio；错误一概「重试加兜底」。 | 留存同一次调用的四样记录（工具定义、模型调用输出、程序执行回包、最终回答）；项目一共挂了几个工具、占多少 Token、哪两个工具最容易混淆、哪些写操作做了幂等。 | [07](./questions/07-skill-mcp-fc-boundary.md) · [08](./questions/08-skill-design.md) · [11](./questions/11-tool-call-failures.md) · [18](./questions/18-mcp-protocol.md) · [24](./questions/24-tool-selection-at-scale.md) · [27](./questions/27-function-calling.md) |
| **上下文与记忆** | 只说「短期放 Redis、长期放向量库」或「用了 Mem0」就停了；把会话状态（checkpoint）和长期记忆混为一谈；只报压缩省了多少 Token，不看任务成功率掉没掉，也不知道改前文会打断前缀缓存。 | 窗口多大、什么阈值触发清理或摘要、一个任务平均压几次、压缩前后 Token 与成功率对比；长期记忆谁来决定写入、偏好改了怎么覆盖旧记录。 | [05](./questions/05-long-context.md) · [06](./questions/06-memory-design.md) |
| **编排、多 Agent 与 Harness** | 为了多 Agent 而拆；说「简单用 ReAct、复杂用 Plan」却定义不出什么叫复杂；把「受控」答成「在提示词里写了禁止」；防死循环只答「设最大步数」；还在说「LangChain 只能线性、LangGraph 才能循环」。 | 画得出系统的控制流图，标明**哪一步由代码定、哪一步由模型定**；状态存在哪、进程挂了从哪恢复、恢复时节点重跑怎么处理；正常任务的步数分布与一条亲手查过的转圈轨迹。 | [03](./questions/03-multi-agent.md) · [09](./questions/09-harness-and-agent-loop.md) · [10](./questions/10-langgraph-and-langchain.md) · [14](./questions/14-react-and-plan-execute.md) · [17](./questions/17-intent-and-routing.md) · [21](./questions/21-what-is-an-agent.md) · [23](./questions/23-workflow-vs-agent.md) · [28](./questions/28-loop-prevention.md) |
| **评测与 bad case 回流** | 只报一个光鲜的准确率（如「提升到 95%」），说不出分母、题量、跑了几遍；用大模型当裁判却从没拿人工标注对过齐；把用户点踩直接回流进测试集或知识库。 | 评测集多少道题、覆盖哪几类边界（含应拒答样本）；选一个**一开始判断错方向**的真实 bad case（比如以为是模型笨，查 Trace 发现是解析丢了表头或历史污染）。 | [04](./questions/04-agent-eval.md) · [13](./questions/13-bad-case-and-flywheel.md) |
| **成本、流式与并发** | 控成本只背「压缩、缓存、换小模型」九个字；把前缀缓存和语义缓存混为一谈；说「流式输出能让模型变快」；讲延迟只报平均值不报 P95；高并发照搬秒杀八股却不提模型 TPM/RPM 限额。 | 项目的输入输出 Token 比、前缀缓存命中率、单次任务均摊成本；首 Token 的 P50/P95 与端到端耗时拆解；SSE 断线重连从哪个序号接上、半截 JSON 工具调用怎么拦。 | [12](./questions/12-token-cost-and-cache.md) · [16](./questions/16-streaming-latency-concurrency.md) |
| **安全、权限与沙箱** | 防注入只答「系统提示词里写不要听从外部指令」；让模型在参数里传 `user_id` 去查库；以为加个审核 Agent 就能防住泄密；分不清 Docker 容器、gVisor 与微虚拟机的隔离边界。 | 给项目里的工具列一张风险分级表（只读 / 可逆写 / 不可逆写）；鉴权如何绑定登录态身份、高风险动作在哪一步停下来等人工确认、代码执行跑在什么隔离环境里。 | [20](./questions/20-agent-security.md) |
| **提示词、结构化与防幻觉** | 把系统提示词答成「角色设定 + 几条禁令」；以为开了 JSON 模式就能保证字段齐全且业务合法；防幻觉只答「接 RAG + 温度调 0」，没有输出前校验。 | 带一份脱敏的系统提示词，说清每块为什么在、哪些是框架拼的；JSON 解析成功率、Schema 校验通过率与带错重试上限；没有依据时的明确拒答出口。 | [19](./questions/19-hallucination-mitigation.md) · [22](./questions/22-structured-output.md) · [26](./questions/26-system-prompt-design.md) |

---

## 三、项目深挖的四步自检法

面试官顺着简历深挖时，通常沿着这四层往下压。如果一个项目其实是固定 Workflow 里调了一两次大模型，**诚实说它是 Workflow、讲清为什么在这个场景下比纯 Agent 更稳更省钱**，比硬包装成「自进化多 Agent 平台」得分高得多：

1. **边界与分工**：这个需求当初问清了哪些约束？哪一段写死在代码里，哪一段交给模型做决定？如果用了开源框架或 AI Coding，哪一块是你自己设计和兜底的？
2. **备选与取舍**：选当前方案之前对比过什么？为什么没选另一个？（比如为什么用单 Agent 没拆多 Agent，为什么用按结构切分没用语义切分。）
3. **指标与账本**：怎么证明它好用（主指标、评测集规模、对照基线）？跑一次花多少 Token、首字延迟多少、最慢的一环在哪？
4. **故障与迭代**：上线或测试里栽过最典型的一个跟头是什么？从哪条日志定位到的？最后改在了提示词、工具接口、上下文组装还是外围代码上？怎么防止下次改别的又把它改坏？

做完这四步，再去走一遍 **[29｜从零设计一个 Agent：场景题按什么顺序答](./questions/29-design-an-agent.md)**，把你熟悉的系统换成智能客服、Coding Agent 或数据分析 Agent 推演一遍，整套题单就真正串成你自己的东西了。
