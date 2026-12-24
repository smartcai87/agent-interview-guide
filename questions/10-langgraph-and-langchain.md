# Agent 高频题 10. LangGraph、LangChain：为什么用，为什么不用

> [🏠 返回总目录](../README.md) ｜ [📋 完整题单](../00-question-bank.md) ｜ 模块：**三、架构与编排怎么选** ｜ 题单考频：**#10**（40 位作者 / 55 场；不限岗重扫 68 人 / 97 场）

有位候选人面汇川，被问到 LangChain 和 LangGraph。候选人说 LangChain 1.0 以后内置了 Agent，面试官不知道这件事，反驳说 LangChain 不是做线性编排的吗，哪来的 Agent。

这道题难就难在这两个框架过去两年改了好几轮，面经里的不少答法还停在旧版本。比如常见的一种说法：「LangChain 是链，适合线性流程；LangGraph 是图，能做循环」，放在今天已经不准了。

另一头是反着问的。美团一面问候选人：为什么不用 LangChain 这些流行框架，要自己写？阿里千问二面则要候选人讲出 LangGraph 的全套核心组件和各自作用。

这是 Agent 高频面试题单第 10 题的详解。题单里这题是 40 位作者、55 场面试。和[第 9 题](./09-harness-and-agent-loop.md)一样，我用 10 月 20 日重扫抓下来的全文重新数：8 月 18 日到 10 月 18 日、和 Agent 或 AI 应用有关的单场面经 827 篇，按 LangChain、LangGraph、框架等关键词找出 147 篇，逐条读过，去掉简历建议、学习路线和 RLHF 训练框架这类不相干的，内容相同的转帖只算一篇。剩下问到这道题的有 97 场、68 位作者。追问分七个方向（按作者数，一场可以算进几类）：

| 追问方向 | 作者 | 典型问法 |
|---|---|---|
| 了解哪些 Agent 框架、怎么选型 | 25 | 了解哪些 Agent 开发框架？和 AutoGen、CrewAI 比有什么差异？Dify、扣子这类方案调研过吗？选一个开源框架，会从哪些维度选？ |
| LangChain 和 LangGraph 的区别、怎么选 | 20 | 两者有什么区别和关联？什么情况下用 LangChain，什么情况下用 LangGraph？为什么项目选 LangGraph 不选 LangChain？ |
| 为什么用框架、为什么不用、自研还是开源 | 18 | 为什么不用 LangChain 要自己写？不用开源框架，要自己实现哪些逻辑？LangGraph 落地有哪些短板？改框架内核和用插件扩展各有什么优劣？ |
| LangGraph 的原理和核心组件 | 15 | LangGraph 原理是什么？State、节点、条件边怎么设计？编排是动态的还是线性的？为什么适合做循环？ |
| 项目里用了什么框架、怎么用 | 14 | 项目是基于 LangChain 还是 LangGraph？LangChain 编排都是你做的吗？压缩是自己写的还是 LangGraph 自带的？ |
| LangChain 本身：组件、LCEL、版本、LangSmith | 12 | LangChain 有哪些核心组件？LCEL 相比传统 Chain 改进了什么？用的哪个版本？有没有接 LangSmith？ |
| LangGraph 的持久化、中断和人工介入 | 5 | checkpointer 机制和原理？断点续跑、快照持久化、人工介入怎么实现，中断后怎么恢复？ |

问得最多的是「还了解哪些框架」，其次才是「LangChain 和 LangGraph 的区别」。这两问最容易答成背清单。面试官想听的是：每个框架站在哪一层，替你做了什么，代价是什么，你的项目为什么选它或者不选它。

## 一、LangChain 和 LangGraph 现在是什么关系

### 1. 一条时间线

LangChain 官方文档的 Philosophy 页有一条版本时间线，照着它讲，「区别」就清楚了：

- 2022 年 10 月：LangChain 发布第一个版本，只有两样东西，模型的抽象，和「链」，也就是预先定好的一串计算步骤，比如先检索、再生成。名字就是 Language 加 Chains。
- 2022 年 12 月：加了第一批通用 Agent，按 ReAct 论文的思路，让模型输出表示工具调用的 JSON，再解析出来执行。
- 2024 年 2 月：LangGraph 作为开源库发布。官方的说法是，原来的 LangChain 缺一层底层编排，开发者没法精确控制 Agent 的流程；做 LangGraph 时又补上了流式输出、持久执行、短期记忆、人工介入这些能力。
- 2024 年 10 月：LangGraph 成为构建「不止一次模型调用」的应用的首选方式，LangChain 里大部分链和 Agent 被标为废弃，并给了迁移到 LangGraph 的指南。
- 2025 年 10 月 20 日：LangChain 1.0 发布。所有链和 Agent 都换成一个高层抽象，一个建在 LangGraph 上的 Agent，就是 `create_agent`；老的链和 Agent 挪进了单独的 `langchain-classic` 包。LangGraph 1.0 同期发布，原来的 `create_react_agent` 被废弃，改用 LangChain 的 `create_agent`。

所以「LangChain 线性、LangGraph 能循环」这个说法，放在 1.0 以后已经站不住了。就算在早期，LangChain 的 Agent 也是循环调用工具的，线性的只是链。现在的 LangChain，核心就是一个跑在 LangGraph 上的 Agent 循环：调模型，让模型选工具，执行，直到模型不再调工具。和[第 9 题](./09-harness-and-agent-loop.md)讲的 Agent Loop 是一回事。

### 2. 现在各管一层

LangChain 的文档专门有一页讲这件事，把自家几样东西分成三层：

| | Runtime | Framework | Harness |
|---|---|---|---|
| 提供什么 | 持久执行、流式输出、人工介入、持久化 | 抽象和集成 | 预置的工具、提示词、子 Agent |
| 什么时候用 | 要底层控制，长时间运行、有状态的流程和 Agent | 想快速起步，统一团队的写法 | 更自主的 Agent，复杂、不确定的任务 |
| 例子 | LangGraph、Temporal、Inngest | LangChain、Vercel AI SDK、CrewAI、OpenAI Agents SDK、Google ADK、LlamaIndex | Deep Agents SDK、Claude Agent SDK、Manus |

LangChain 是 Framework，给的是模型、工具、Agent 循环的统一抽象，和一套中间件；它建在 LangGraph 上，但用它不需要懂 LangGraph。LangGraph 是 Runtime，文档的原话是「很底层，完全专注于 Agent 的编排」；用 LangGraph 也不一定要用 LangChain。Deep Agents 是 Harness，在 LangChain 的 Agent 之上加了计划工具、虚拟文件系统和子 Agent。

这张表和[第 9 题](./09-harness-and-agent-loop.md)的分法能对上：Runtime 管跑得久、跑得稳、挂了能接着跑，Harness 管模型以外让它能干活的那些东西。

![LangChain家的三层](../assets/images/10-langgraph-and-langchain-fig1.jpg)

### 3. 什么时候用哪个

按文档的建议，再加上我自己的理解：

- 标准的「模型调工具」循环就够用，只是要在中间插一些逻辑，比如压缩对话、过滤敏感信息、敏感工具先审批，用 LangChain 的 `create_agent` 加中间件。中间件能挂在模型调用前后、工具调用前后、整个 Agent 开始和结束时。
- 流程里有一部分必须确定、可审计，另一部分交给模型判断；或者要分支、并行、子图、中途停下来等人确认、挂了从断点接着跑，用 LangGraph 自己画图。文档说 LangGraph 的一个核心长处，就是能在同一张图里混合写死的步骤和模型驱动的步骤。
- 要一个开箱就能做研究、写代码的长任务 Agent，不想自己搭计划和文件系统，看 Deep Agents。

面试被问「为什么选 LangGraph 不选 LangChain」时，按这个答：说清你的流程需要 LangChain 默认循环之外的哪一种控制。LangChain 本身就能循环，「能做循环」算不上选 LangGraph 的理由。

面试常问：LangChain 和 LangGraph 有什么区别和关联？什么情况下用 LangChain，什么情况下用 LangGraph？为什么现在项目优先 LangGraph？为什么项目选 LangGraph 不选 LangChain，或者反过来？LangChain 框架、LangGraph 框架和原生手写 Agent，三者区别和优劣？LangChain4j 和 LangGraph4j 是什么关系？

## 二、LangGraph 的原理

### 1. 三样东西：State、Node、Edge

文档的说法很简洁：节点干活，边决定下一步去哪。

- State：整张图共享的数据，代表应用当前的快照。它由两部分组成，一份结构定义，和每个字段各自的 reducer，也就是「节点返回的更新怎么合并进来」的规则。
- Node：就是函数。读当前状态，做计算或者产生副作用，返回要更新的那部分状态。
- Edge：也是函数，根据当前状态决定下一个跑哪个节点。可以是固定的跳转，也可以是条件分支。

文档还特意强调了一句：节点和边都只是函数，里面可以调模型，也可以只是普通代码。

定义好以后要编译。编译会做一些结构检查，比如有没有孤立的节点，检查点存储也是在这一步传进去的。

把[第 9 题](./09-harness-and-agent-loop.md)那个最小的 Agent Loop 画成图，就是两个节点加一条条件边：

```python
from langgraph.graph import StateGraph, MessagesState, START, END

def route(state: MessagesState):
    last = state["messages"][-1]
    return "tools" if last.tool_calls else END   # 有工具调用就去执行，否则结束

builder = StateGraph(MessagesState)
builder.add_node("model", call_model)            # 节点：调模型
builder.add_node("tools", run_tools)             # 节点：执行工具
builder.add_edge(START, "model")
builder.add_conditional_edges("model", route)    # 条件边
builder.add_edge("tools", "model")               # 工具跑完回到模型
graph = builder.compile(checkpointer=saver)
```

![最小AgentLoop画成图](../assets/images/10-langgraph-and-langchain-fig2.jpg)

循环就是一条从 tools 指回 model 的边。所以「LangGraph 为什么适合做循环」的答案很朴素：图允许有环，状态在节点之间传递，每走一步都能存下来。

### 2. 它是怎么跑的：超步

LangGraph 底层借鉴了 Google 的 Pregel，用消息传递的方式执行：一个节点跑完，沿着边把消息发给下游节点，下游收到消息就变成活跃状态，跑完再往下发。

执行按「超步」推进。一个超步可以理解成对图的一次迭代，同一个超步里的节点并行执行，前后依次执行的节点属于不同的超步。没有收到新消息的节点标记为不活跃，所有节点都不活跃、也没有在途的消息时，整张图结束。

顺丰一面问 LangGraph 的编排是动态的还是线性的，用这个模型就能答：是动态的，下一步跑哪些节点由边在运行时根据状态决定，可以分支、并行、回环。同一个超步里的并行节点要是写同一个字段，就要靠 reducer 来合并。

### 3. reducer：状态怎么合并

每个字段有自己的 reducer。不指定的话，默认就是覆盖：节点返回什么，这个字段就变成什么。消息列表这类字段一般用追加。

文档里专门提了一个容易踩的坑：字段用的是合并型的 reducer 时，返回一个空值并不会清空它。比如错误列表用列表相加来合并，节点 A 写进一条「SQL 有误」，节点 B 返回空列表想清掉，结果那条错误还在，因为空列表是被合并进去的。要清空得显式用文档提供的 `Overwrite`。重试计数、错误缓冲这类要在每轮重置的字段，尤其要注意。

被问「State 是怎么设计的」时，可以从这里讲：哪些字段是覆盖，哪些是追加，哪些要在每轮清空；只放节点之间确实要共享的东西，大文件和长文本放外面、状态里只放引用。

### 4. 动态分发和跳转：Send 和 Command

默认情况下，节点和边是事先定好的，大家共用一份状态。有两种情况事先定不了：

- 上一个节点生成了一批对象，要对每个对象各跑一次下游节点，数量事先不知道，每次的输入也不同。这就是 map-reduce，用 `Send` 从条件边里按需分发，每份带自己的状态。
- 想在一个函数里既更新状态、又决定下一步去哪，用 `Command`，它可以同时带状态更新和跳转目标，还能从子图跳回父图。

多 Agent 的「主 Agent 拆任务、分给几个子 Agent、再汇总」，用的就是这类机制，[第 3 题](./03-multi-agent.md)讲过多 Agent 本身。

面试常问：讲一下 LangGraph 原理是什么？LangGraph 的全套核心组件和各自作用？State、Node、Edge 分别是什么？条件边怎么写？LangGraph 中编排的流程是动态的还是线性的？LangGraph 为什么适合做循环、图流转？节点之间的跳转条件和边界判断怎么设计？LangGraph 子图之间怎么传递？你在 LangGraph 中是怎么划分 Agent Loop 各个节点的？LangGraph 状态图有 7 个节点、3 组条件边，描述完整状态流转？

## 三、持久化、中断和人工介入

### 1. 检查点：thread_id 是游标

LangGraph 的持久化分两种。检查点存储保存一个线程的图状态快照，用于对话延续、人工介入、回到某个历史状态、故障恢复；Store 保存跨线程的长期数据，比如用户偏好，这部分[第 6 题](./06-memory-design.md)讲过。

检查点在每个超步的边界保存，靠 `thread_id` 区分线程。文档的说法是，`thread_id` 实际上就是你的持久游标：用同一个 ID 就从那个检查点接着跑，换一个新 ID 就是一个空状态的新线程。文档要求生产环境用持久化的检查点存储，比如数据库支撑的。

### 2. 中断：停在任意位置，等人回话

人工介入靠 `interrupt()`。在节点里任何地方调用它，图就在那一点暂停，状态写进检查点，把你传给它的内容交给调用方，然后无限期等待。人处理完，用一个带恢复值的 `Command` 再次调用图，这个值会变成节点里那次 `interrupt()` 的返回值，节点接着往下跑。

用它需要三样东西：检查点存储、`thread_id`、以及在你想停的地方调用 `interrupt()`。和事先在某个节点前后设的静态断点不同，`interrupt()` 是动态的，可以写在任何位置，也可以按条件触发。

如果只是想让某些敏感工具调用前先审批，用 LangChain 的 `create_agent` 就够了，它有现成的人工介入中间件。

### 3. 最容易踩的坑：恢复时节点会重跑

这一条值得在面试里讲。检查点存在超步的边界，不在节点函数的中间。所以从中断或重试恢复时，那个节点会从函数开头重新执行一遍，暂停之前的代码和副作用都会再跑一次。

文档的建议是让节点逻辑可以安全重跑：插数据库就用幂等键、upsert，或者先读再写；放在 `interrupt()` 之前的副作用必须幂等。比如节点里先发了一条通知、再调用 `interrupt()` 等人审批，恢复后通知会再发一次。

这和[第 9 题](./09-harness-and-agent-loop.md)讲的「结果未知的工具调用不能盲目重试」是同一个问题，换了个框架而已。另外，文档说图的结构可以改，加减节点和边不影响已有线程的恢复；但如果节点里用了 task 或 `interrupt()`，在恢复点之前改动它们的顺序，可能和存下来的结果对不上。

![恢复时节点从头重跑](../assets/images/10-langgraph-and-langchain-fig3.jpg)

面试常问：讲讲 checkpointer 机制和原理？代码里怎么注册 checkpoint？checkpointer 的存储怎么设计？LangGraph 的持久化逻辑具体怎么实现？断点续跑、快照持久化、人工介入怎么实现，中断之后如何恢复？

## 四、为什么用框架，为什么不用

### 1. 框架替你做了什么

用 LangChain 这一类框架，换来的主要是三样：

- 模型的统一抽象。各家的接口、参数、消息格式都不一样，LangChain 文档说它的一个核心目标就是把这些标准化，方便换最新的模型、不被某一家绑死。
- 现成的循环和中间件。Agent 循环、工具定义、对话压缩、敏感信息过滤、人工审批，不用从零写。
- 运行时的能力。用 LangGraph 就拿到了持久执行、流式输出、人工介入和持久化；再接 LangSmith 做链路追踪和评测。

### 2. 代价是什么

Anthropic 那篇《Building effective agents》说得很直接：框架让起步更容易，但常常多出几层抽象，把底层的提示词和模型回复藏起来，更难调试；也容易让人在简单方案就够的地方加复杂度。他们的建议是先直接调模型的 API，很多模式几行代码就能写出来；如果用框架，要搞清楚它底下在做什么，对底层的错误假设是常见的出错来源。

第二个代价是变动。前面那条时间线里，链和 Agent 先被废弃、再被整体替换、老代码挪进单独的包。开头那位面试官的印象就停在旧版本上。用一个框架，就要跟着它的版本走，升级时要有回归测试。有一场测开面试正好问到：LangChain 组件版本升级时，怎么设计回归测试保证 RAG 不退化。

我在五月那篇文章里写过一个判断：很多人在问要不要学 LangGraph、要不要上多 Agent，其实先要问的是手上这个活属于哪一层。一次性的问答和生成，用不上这些；只有任务有清楚的反馈、能闭环验证、值得跑很多轮，才值得往上搭。框架选型是在这个判断之后的事。

### 3. 不用框架，要自己补什么

百度二面问过：不依赖开源 Agent 框架时，需要自己实现哪些逻辑？可以按[第 9 题](./09-harness-and-agent-loop.md)的清单答：

- 循环本身：工具调用和结果配对回送、停止条件、步数和预算上限。
- 可靠性：模型调用失败重试、工具超时、流式输出、用户中途取消。
- 状态：会话怎么存，进程挂了从哪接着跑，结果不明的工具调用怎么处理。
- 人工介入：在哪停、怎么等、怎么接着跑。
- 上下文：对话太长怎么压缩，[第 5 题](./05-long-context.md)讲过。
- 观测：每一步的输入输出、耗时和花费记下来，出了问题能回放。

这些都自己写，最透明，也最费工。所以被问「为什么不用 LangChain」，要讲清楚三件事：你的场景里哪几项框架给的不合适，你自己实现了哪几项，没实现的哪几项是怎么取舍的。只说一句「框架太重」，说服不了面试官。字节剪映一面有位候选人自研了 Agent 框架，给的理由一是开源框架太杂、不利于观测，自研更可控；二是出于学习目的。第二条可以说，但最好配上第一条那样的具体理由。

### 4. 改内核还是用扩展点

蚂蚁一面问：直接修改开源 Agent 框架的内核，和利用已有的插件、扩展来做，各有什么优劣？

我的倾向是优先用扩展点。LangChain 的中间件、LangGraph 自己画图、各家的钩子，都是给你留的口子。改内核相当于维护一个分叉，以后每次升级都要合并上游的改动，前面说过这两个框架改得很勤。确实要改内核时，最好把改动限制在一两处，并且尝试提回上游。

面试常问：为什么不用 LangChain 等流行框架，要自己写？业界已有成熟的开源 Agent 框架，项目选择自研的原因是什么？自研框架的优势和短板？不使用开源框架时需要自己实现哪些逻辑？LangGraph 在落地中有哪些短板和局限？Agent 框架的价值何在？有没有评估过 LangChain 这类框架，它们哪些地方不符合项目需求？为什么选择用开源框架定制？直接改开源框架内核和利用插件扩展，各有什么优劣？

## 五、还有哪些框架，怎么选

### 1. 先分层，再列名字

被问「还了解哪些 Agent 框架」，别一口气报十几个名字。用前面那张表先分层：

- Runtime 一层：LangGraph，以及 Temporal、Inngest 这类通用的持久执行引擎。
- Framework 一层：LangChain、Vercel 的 AI SDK、CrewAI、OpenAI Agents SDK、Google ADK、LlamaIndex。Java 岗常被问到的 Spring AI、LangChain4j 也在这一层。
- Harness 一层：Deep Agents、Claude Agent SDK，以及[第 9 题](./09-harness-and-agent-loop.md)讲的 DeepSeek Harness、Pi 这类。

然后挑一两个你真用过的讲清楚，其余的说清楚在哪一层就够了。

### 2. Dify、扣子这类平台

不少候选人实习时用过 Dify 或扣子，面试官会顺着问。网易一面问：扣子的拖拽式编排，和 Agent 原生的模式有什么区别？

可以用 Anthropic 那篇文章的分法答。拖拽出来的流程，节点和连线是事先画好的，模型在某些节点里做判断，这更接近 Workflow：用预先定好的路径编排模型和工具。Agent 原生的模式，是模型自己决定下一步做什么、用哪个工具。平台的好处是业务同学也能搭、改流程不用发版；代价是复杂的状态、异常处理和测试不好做，出了问题不容易查到是哪一步。很多平台也有让模型自己选工具的 Agent 节点，所以更准确的说法是：平台把一张图的画法交给了你，图里哪些地方让模型做主，是你画的时候决定的。

### 3. 选型看哪些维度

字节剪映一面问：如果选一个开源框架来构建 Agent Runtime，会从哪些维度选型？可以从这几处答：

1. 控制粒度：要的是一个现成的循环，还是要自己画流程。
2. 状态和恢复：能不能持久化，挂了能不能从断点接着跑，中断等人怎么做。
3. 观测和评测：每一步能不能看到，能不能接你们现有的追踪和评测。
4. 语言和生态：团队主力用 Python、TypeScript 还是 Java，已有的模型、向量库、工具能不能接上。
5. 稳定性：版本改得勤不勤，升级成本多大，社区和文档怎么样。
6. 绑定程度：换模型、换部署方式要改多少代码。

面试常问：了解哪些 Agent 开发框架？主流框架各有什么优缺点？你们的框架和 AutoGen、CrewAI 有没有大的差异？Dify、扣子这类开源方案调研过吗？扣子的拖拽式编排和 Agent 原生模式有什么区别？OpenHands 和扣子对比如何？不同 Agent 框架应该适用什么场景？如果选一个开源框架构建 Agent Runtime，会从哪些维度选型？Spring AI 的核心设计和在复杂 RAG、多 Agent 场景下的短板？

## 六、讲你项目里的框架

这一类追问最贴近项目。药明康德二面一路往下问：简历里提到 LangGraph，State 具体怎么设计的？你主要交付的是哪部分？条件边是怎么写的？用到的断点续跑和快照怎么持久化、人工介入怎么做、中断后怎么恢复？阿里云一面问候选人把项目从原来的 Hello Agent 方案改成 LangGraph，改了哪些地方、解决了什么痛点。

准备时，把自己的图画出来，能回答这几件事：

1. 为什么用这个框架：不是「大家都用」，是它解决了你的哪个问题。
2. 图长什么样：几个节点，哪些是写死的步骤、哪些交给模型，条件边按什么判断。
3. State 里有什么：每个字段谁写、怎么合并、什么时候清空。
4. 持久化怎么做：用的哪种检查点存储，线程怎么划分，中断和恢复在哪里。
5. 哪些是框架自带的、哪些是你写的：比如腾讯一场面试问压缩是自己设计的还是 LangGraph 自带的，这一问是在看你到底做了什么。
6. 踩过什么坑：比如恢复时节点重跑导致的重复执行，reducer 没清空导致的状态残留。

面试常问：项目是基于 LangChain 还是 LangGraph？LangChain 编排都是你在做吗？除了 LangChain，还有哪些和 Agent 直接相关的部分是你做的？你在 LangGraph 中主要交付的是哪部分？压缩机制是自己设计的，还是用 LangGraph 自带的？把项目改成 LangGraph，改了哪些、解决了什么痛点？如果做电商客服类 Agent，用 LangGraph 怎么设计工作流和节点？

## 七、面试怎么答

两分钟左右的主线：

1. 先讲关系：LangChain 1.0 以后只剩一个建在 LangGraph 上的 Agent 抽象，加中间件；LangGraph 是底层的编排和运行时；Deep Agents 是在上面再包一层的 Harness。「LangChain 线性、LangGraph 能循环」是旧说法。
2. 再讲怎么选：标准循环够用就用 `create_agent` 加中间件；要混合写死的步骤和模型步骤、要分支并行、要中途等人、要断点续跑，就用 LangGraph 画图。
3. 讲 LangGraph 的原理：State 加 reducer、节点、边，编译；按超步执行，同一超步并行；Send 做动态分发，Command 同时更新和跳转。
4. 讲持久化：检查点按超步存，thread_id 是游标；`interrupt()` 停在任意位置，用 Command 恢复；恢复时节点从头重跑，副作用要幂等。
5. 讲为什么用、为什么不用：框架换来统一抽象、现成循环和运行时能力，代价是抽象层、调试难和版本变动；不用就要自己补循环、可靠性、状态、人工介入、压缩和观测。
6. 用自己的项目落地：为什么选它，图长什么样，State 怎么设计，哪些是自己写的，踩过什么坑。

几个常见的失分点：

- 还在说「LangChain 是链，只能线性；LangGraph 是图，能循环」。
- 只会背「State、Node、Edge」三个词，讲不出 reducer、超步和条件边怎么工作。
- 不知道恢复时节点会重跑，副作用没做幂等。
- 被问「为什么不用框架」只说「太重」，讲不出自己补了哪些、哪些没补。
- 报一串框架名，分不清它们在哪一层。
- 说不清项目里哪些是框架自带的、哪些是自己写的。

<details>
<summary>📱 <b>点击展开本题「一图速记卡」</b>（适合存手机考前速览，全部卡片见 <a href="../cheatsheets/README.md">速记卡合集</a>）</summary>

![Agent 高频题 10 面试答法速记卡](../cheatsheets/10-langgraph-and-langchain-cheatsheet.jpg)

</details>

## 出处

> 📊 **开源样本表**：本题复核整理的 **97 条**面经命中记录（含发帖日期、标题、牛客原帖链接、脱敏作者哈希与问法分类）已开源，见 [`data/hits/10-langgraph-and-langchain.csv`](../data/hits/10-langgraph-and-langchain.csv)。

文中的面试问法都出自下面这些面经，括号里是发帖日期，链到牛客原帖。

- 开头的例子：[汇川技术面试](https://www.nowcoder.com/feed/main/detail/d52bb40644dd4aeb95387d3f601d6ca5)（09-24）· [美团一面全栈开发日常实习](https://www.nowcoder.com/feed/main/detail/95e9fc44397d4118ba3946ef0d33b6da)（10-12）· [阿里千问 Agent 开发二面](https://www.nowcoder.com/feed/main/detail/456b3698145c431dacdbe5a1ff7d057c)（10-04）
- LangChain 和 LangGraph 的关系：[字节 AI Agent 研发工程师（AI 算力基础设施）](https://www.nowcoder.com/discuss/930155293864914944)（09-17）· [百度搜索后端二面](https://www.nowcoder.com/feed/main/detail/827bbf23fcac4e8c9efc5dabc129cb68)（09-11）· [去哪儿 AI 面](https://www.nowcoder.com/feed/main/detail/2ed12b3fa1d4491f8bb029f99cf9de73)（09-03）· [字节后端日常实习一面](https://www.nowcoder.com/feed/main/detail/3e522f6018904b85b0a5def4222e7740)（08-25）· [金蝶 Agent 开发一面](https://www.nowcoder.com/feed/main/detail/0cfe501739834deb90c2a1f741b7b7fe)（09-21）· [美团 AI Agent 一面](https://www.nowcoder.com/feed/main/detail/50bcdc47e7754aa7be59b6318fea514b)（09-15）· [携程 Agent 一面](https://www.nowcoder.com/feed/main/detail/9f492f65706f42ed85ecc2d294690638)（10-17）· [网易云音乐全栈开发技术面](https://www.nowcoder.com/discuss/940922425963708416)（10-17）
- LangGraph 的原理：[科大讯飞 Agent 开发一面](https://www.nowcoder.com/feed/main/detail/ec89f399f5e24573a019238282a9b912)（09-25）· [千问 AI 研发一面](https://www.nowcoder.com/feed/main/detail/ebf0ec03e5ee4fa8a140cc8d247b1e20)（09-21）· [顺丰 Java 后端一面](https://www.nowcoder.com/feed/main/detail/f69668dcd05a40628dfcb61e0704247a)（10-10）· [乐元素后端一面](https://www.nowcoder.com/feed/main/detail/f68fc89f8e664c85825c4bec8657e0ad)（09-14）· [高斯信息技术 AI 开发一面](https://www.nowcoder.com/feed/main/detail/80a2ffb74adf42d9adec69ee3b7c73eb)（10-09）· [科大讯飞 Agent 研发工程师（Harness 方向）](https://www.nowcoder.com/feed/main/detail/671d2fa1d7c04322837ee1f5788dd69d)（09-14）· [某大厂测开一二三面](https://www.nowcoder.com/feed/main/detail/7e8a226e2ecb42dc8a5fcd4c7659acbe)（10-12）
- 持久化和中断：[百度 AI 测开一面](https://www.nowcoder.com/feed/main/detail/1992e19e6a3c401e9d07349988f5dbfd)（09-08）· [字节全栈（偏前端）一面](https://www.nowcoder.com/discuss/932335031505211392)（09-23）· [字节全栈二面（中国交易与广告）](https://www.nowcoder.com/feed/main/detail/c3d462fb98c246e08510a2555ce5ba90)（09-24）· [药明康德二面](https://www.nowcoder.com/feed/main/detail/365904cd189149ffb52c36286ab23b37)（09-23）· [九方智投一面](https://www.nowcoder.com/discuss/941422536590434304)（10-18）
- 为什么用、为什么不用：[百度 Agent 二面](https://www.nowcoder.com/feed/main/detail/bca7dc14bd654e91b89792608111b211)（08-30）· [百度后端一面](https://www.nowcoder.com/feed/main/detail/d3fdf94bbee24c1f842e9af2f4d3bafb)（08-27）· [字节剪映前端一面](https://www.nowcoder.com/feed/main/detail/ffe074f01683402fb85c324430f2877d)（09-22）· [蚂蚁一面](https://www.nowcoder.com/feed/main/detail/754ac010a05e4090a05d7ba4d06c757f)（09-15）· [腾讯大模型算法岗一面](https://www.nowcoder.com/feed/main/detail/924b039b90864b1caaf11d8f2e0184cc)（09-06）· [美团和阿里二面](https://www.nowcoder.com/feed/main/detail/a9e773c96cae4a8ebbca23d84f59cb8c)（10-14）· [小红书 Agent 开发二面](https://www.nowcoder.com/feed/main/detail/9f7361c709f4413396988b4f334a0d6f)（08-25）· [虾皮 Agent 开发一面](https://www.nowcoder.com/feed/main/detail/a4e300dd2c6c47ebb9804c024e8ce5ba)（09-01）
- 其他框架和选型：[字节剪映 AI 应用开发一面](https://www.nowcoder.com/feed/main/detail/7211e82c75284d23a89b569cd9dc289d)（09-24）· [网易 Agent 开发一面](https://www.nowcoder.com/feed/main/detail/bad72b1323274ad5b172039f48bfa4b1)（10-17）· [深信服 Agent 开发实习一二面](https://www.nowcoder.com/feed/main/detail/14b2c379ae434062a009aefea9fc5df9)（09-02）· [快手 AI 全栈二面](https://www.nowcoder.com/discuss/926528416512315392)（09-07）· [科大讯飞 AI 应用一面](https://www.nowcoder.com/feed/main/detail/aece93373f9c47ea95c831aef6471886)（09-24）· [新旦智能 AI 应用开发一面](https://www.nowcoder.com/feed/main/detail/299d356b23044bf39fb29e7f8569761d)（09-14）· [恒生电子 AI 面试（AI 应用开发）](https://www.nowcoder.com/feed/main/detail/724b6bc0f02b42e58ff7397be51df3b5)（09-24）
- 项目里的框架：[药明康德二面](https://www.nowcoder.com/feed/main/detail/365904cd189149ffb52c36286ab23b37)（09-23）· [阿里云一面](https://www.nowcoder.com/feed/main/detail/ceade00d742046d0bef6bee7fe7a7aad)（09-28）· [腾讯一面（社招）](https://www.nowcoder.com/feed/main/detail/668c7f4007b44fc7b878f55eb01e6e11)（09-23）· [字节前端一面（泛抖音）](https://www.nowcoder.com/feed/main/detail/27ecaad483364bdaa0c64bc88c4248ca)（09-15）· [猎聘面经](https://www.nowcoder.com/feed/main/detail/9416ce6a43584ad59807737c042f6e1a)（10-15）
- 外部资料：LangChain 文档 [Philosophy](https://docs.langchain.com/oss/python/langchain/philosophy)、[LangChain overview](https://docs.langchain.com/oss/python/langchain/overview)、[Runtimes, frameworks, and harnesses](https://docs.langchain.com/oss/python/concepts/products)、[What's new in LangChain v1](https://docs.langchain.com/oss/python/releases/langchain-v1)、[What's new in LangGraph v1](https://docs.langchain.com/oss/python/releases/langgraph-v1)、[LangGraph overview](https://docs.langchain.com/oss/python/langgraph/overview)、[Graph API overview](https://docs.langchain.com/oss/python/langgraph/graph-api)、[Persistence](https://docs.langchain.com/oss/python/langgraph/persistence)、[Interrupts](https://docs.langchain.com/oss/python/langgraph/interrupts)（11-01 读取）· Anthropic [Building effective agents](https://www.anthropic.com/engineering/building-effective-agents)（2024-12-19）
- 我自己的文章：[AI 进化比人快，只会提示词就太 Out 了](https://x.com/cxjwin/article/2059136802422665226)（05-26）

---

**系列导航**
- **按题号顺序**：⬅️ 上一题：[09｜Harness、Agent Loop、Runtime 是什么，怎么搭](./09-harness-and-agent-loop.md) ｜ 🏠 [返回总目录](../README.md) ｜ ➡️ 下一题：[11｜工具调用失败、超时、参数出错怎么处理](./11-tool-call-failures.md)
- **同模块（三、架构与编排怎么选）**：⬅️ 同模块上一篇：[17｜意图识别和路由：怎么分、交给谁、分错了怎么办](./17-intent-and-routing.md) ｜ ➡️ 同模块下一篇：[33｜Java 和 Go 做 Agent：Spring AI、Eino 与 Agent SDK 怎么选](./33-java-go-agent-frameworks.md)
- **原文与讨论**：首发于 X（[@cxjwin](https://x.com/cxjwin)，2026-11-02）· [查看原帖与评论区](https://x.com/cxjwin/status/2117040468005671384)
