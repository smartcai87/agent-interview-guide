# Agent 高频题 12. Token 成本怎么控，缓存命中率为什么不同

> [🏠 返回总目录](../README.md) ｜ [📋 完整题单](../00-question-bank.md) ｜ 模块：**二、上下文、记忆与成本** ｜ 题单考频：**#12**（30 位作者 / 33 场；复核重读 49 人 / 59 场）

腾讯一场社招一面，从省 Token 一路问到了实验：Token 消耗有哪些优化手段？提高 KV Cache 命中还有什么办法？Skill 折叠了、正文移走了，KV Cache 会被破坏吗？做过实验吗，量过移走和不移走各花多少 Token？

网易互娱的日常实习面试问了一个少见的：有没有想过，不同 Coding Agent 的缓存命中率为什么不一样？

亚信安全一面问的是另一头：调一次模型，要等流式结束才知道花了多少。十个并发同时进来，只剩一块钱额度，单看每个都没超，全放行就超了，怎么设计？输出到一半预算归零，让它说完还是掐断？

这三场分别问到了这道题的三块：账怎么算，缓存什么时候灵、什么时候不灵，预算怎么让系统停下来。

这是 Agent 高频面试题单第 12 题的详解。题单里这题是 30 位作者、33 场面试。这次我把库里记过的牛客链接全部重读了一遍，共 516 篇，比题单的样本宽，因为[第 9](./09-harness-and-agent-loop.md)、[10 题](./10-langgraph-and-langchain.md)重扫时不限岗位。按 Token、成本、缓存、计费、预算、小模型这些词找出 261 篇，逐条读过；问 Redis 缓存穿透、双 Token 鉴权这类后端八股的，和不是面经的帖子，都去掉了。剩下问到这道题的有 59 场、49 位作者，其中 4 场只问推理侧 KV Cache 的原理。追问分十一个方向（按作者数，一场可以算进几类）：

| 追问方向 | 作者 | 典型问法 |
|---|---|---|
| 模型分层和路由 | 15 | 模型路由的依据是什么？意图识别用规则、小模型还是主模型？为什么不直接用最强的模型？ |
| 怎么控 Token 成本 | 10 | Token 成本从哪些维度优化？在 Token 消耗上做过哪些具体控制？平时关注成本吗？ |
| 用量和计费 | 8 | Token 怎么计费？一次任务大概用多少 Token？一个月用多少、花多少钱？ |
| Prompt Cache、KV Cache | 7 | 了解 Prompt Cache 吗？命中率能有多高，怎么优化？不同 Coding Agent 命中率为什么不同？ |
| 省下来的数字怎么算 | 6 | 实际节省了多少 Token？和什么比？输入 Token 降了，能说明 Agent 变好了吗？ |
| 应用层缓存、语义缓存 | 6 | 用户重复提问会命中缓存吗？不可能每个字都相同，怎么让缓存命中？语义缓存的过期策略怎么设计？ |
| 预算和限流 | 4 | 怎么用 Redis 管预算？并发下只剩一块钱怎么办？预算卡死时怎么保住准确率？ |
| KV Cache 原理 | 4 | 为什么缓存 K、V 不缓存 Q？prefill 和 decoding 阶段读写有什么差别？PagedAttention 怎么管理？ |
| 压缩、卸载会不会破坏缓存 | 3 | 上下文压缩后怎么保证命中？摘要会影响 Prefix Cache 吗？Skill 正文移走呢？ |
| 少送哪些 Token | 3 | 几十个 Skill 都放进上下文怎么办？日志预处理减少 Token，会不会丢关键信息？ |
| 评测和分析本身的成本 | 2 | 怎么降低 Skill 的评测成本？每天几万条任务，总不能都再跑一遍大模型分析？ |

问得最多的是「该用哪个模型」和泛泛的「怎么省」。后者最容易答成「压缩上下文、开缓存、换便宜模型」三句话，面试官接着就会问命中率多少、省了多少、和什么比，所以手里要有这几个数。

下面先算账，再讲缓存怎么工作、什么会打断它，然后是少送、少想、换模型，应用层缓存，预算，最后是省下来的数字怎么证明。压缩策略[第 5 题](./05-long-context.md)讲过，重试和限流错误码[第 11 题](./11-tool-call-failures.md)讲过，工具多了怎么选[第 24 题](./24-tool-selection-at-scale.md)、意图识别[第 17 题](./17-intent-and-routing.md)单讲，这里只讲它们和钱有关的部分。文中的价格都是 11 月 4 日从各家文档读的，价格变得快，面试时讲比例和公式比背单价稳。

## 一、先把账算清楚

### 1. 一次请求按四种价钱算

输入分三种价，输出一种。三家的例子（美元，每百万 Token）：

| 项目 | Claude Opus 5.5 | GPT-6.1 Sol | DeepSeek Flash（空闲 / 高峰） |
|---|---|---|---|
| 未缓存输入 | 4 | 2 | 0.15 / 0.3 |
| 缓存写入 | 5 | 2.5 | 不单列 |
| 缓存读取 | 0.20 | 0.10 | 0.003 / 0.006 |
| 输出 | 20 | 10 | 0.6 / 1.2 |

读缓存的价格只有未缓存输入的二十分之一到五十分之一，所以输入这一项花多少钱，主要看命中率。输出单价是输入的 4 到 5 倍，思考也按输出算，Claude Code 文档和 Gemini 的价格表都写明了。DeepSeek 还多一个维度：高峰价是空闲价的两倍，能错峰的任务可以错峰。

三七互娱问的「Token 的计费规则是什么」，答到这四项就够了。中兴那场追问：effort 的 high、low 控制什么，会改变 max token 吗？不会。`max_tokens` 是单次回复的硬上限，模型看不到它。effort 影响这次回复里的所有 Token：思考、文字和工具调用，档位低，工具调用也更少、更简短。

### 2. Agent 的账和聊天不一样

模型不记事。每一轮，Harness 都要把系统提示词、工具定义和全部历史重新发一遍，再加上这一轮新增的内容。Anthropic 的成本指南举的例子是：一个 40 轮的任务，第一轮的内容要发 40 遍，所以任务成本大致随轮数的平方增长。OpenAI 讲 Codex 循环的文章也这么算：不命中时是二次的，命中缓存后模型采样的开销降成线性。

所以 Agent 的账单集中在输入上，Manus 说他们的平均输入输出比约 100 比 1。总量也比聊天大：Anthropic 2025 年的数据是，Agent 用的 Token 约为聊天的 4 倍，多 Agent 约 15 倍。Claude Code 文档写的是，Agent Teams 在 plan mode 下约为普通会话的 7 倍。

算个例子。按 Opus 5.5 的价格，系统提示词加工具定义 2 万 Token，每轮新增 3000（其中模型输出 500），跑 50 轮，累计输入 467.5 万 Token：

| 情况 | 输入费用 | 输出费用 | 合计（美元） |
|---|---|---|---|
| 不开缓存 | 18.70 | 0.50 | 19.20 |
| 缓存正常，命中率约 96% | 1.74 | 0.50 | 2.24 |
| 开了缓存，但系统提示词开头有时间戳，每轮全量重写 | 23.38 | 0.50 | 23.88 |

不开缓存的费用是缓存正常时的 8.6 倍。第三行比不开缓存还贵：每轮都付写入价，一次也读不到。

![每一轮都在重发](../assets/images/12-token-cost-and-cache-fig1.jpg)

这是假设的算例，看量级就好。Anthropic 用自己的运行记录重新定价过：DeepResearch Bench II 上 Fable 5.1 每个任务从 40.58 美元降到 5.64 美元，SWE-bench Pro 上 Opus 5.5 不开缓存的费用是开缓存的 3.3 倍，会话短的任务集上 Haiku 5.5 是 1.7 倍。轮数越多差距越大。

我八月写 Hy4 preview 时打过一个比方：Agent 干活像通勤，每一轮把同一段路重新走一遍，缓存价就是这段路的月票。

### 3. 命中率差几个点，钱差一倍

命中率是缓存读取的 Token 除以全部输入 Token，OpenAI 的文档就是这么定义的。

假设没命中的部分都按写入价算，写入 1.25 倍、读取 0.05 倍（Opus 5.5、Sonnet 5.5 的比例），输入的平均单价相当于未缓存价的：

| 命中率 | 平均单价 |
|---|---|
| 0%（每轮重写） | 1.25 倍 |
| 50% | 0.65 倍 |
| 80% | 0.29 倍 |
| 90% | 0.17 倍 |
| 95% | 0.11 倍 |
| 98% | 0.074 倍 |
| 99% | 0.062 倍 |

从 90% 到 98%，输入成本少一半多；读取 0.1 倍的模型上也少四成。

![命中率和单价](../assets/images/12-token-cost-and-cache-fig2.jpg)

Claude Code 团队给命中率设了告警，掉下去按事故（SEV）处理，他们的建议是像监控可用性一样监控命中率。Manus 也说，如果只能选一个指标，他们选 KV Cache 命中率。

多少算好？Anthropic 给的参照是：一整天的真实流量里，Agent 循环读缓存的比例中位数 84%，前 10% 在 94% 以上，低于 80% 就该查查是什么打断了缓存。这是他们内部的数据，当量级参考。腾讯二面问的「命中率能有多高」可以这样答：先说自己系统的数，再和这组比。

命中率还影响吞吐。Claude API 上读缓存的 Token 在大多数模型上不计入每分钟输入限额，文档的例子是 200 万 ITPM、命中率 80%，实际能处理 1000 万输入。

### 4. 字段怎么读

算账要先有数据，各家的字段含义不一样：

- Claude：`input_tokens` 只是最后一个断点之后的未缓存部分，总输入要加上 `cache_creation_input_tokens` 和 `cache_read_input_tokens`。
- OpenAI：`input_tokens` 是总数，`input_tokens_details` 里的 `cached_tokens` 和 `cache_write_tokens` 包含在内。
- DeepSeek：`prompt_cache_hit_tokens` 加 `prompt_cache_miss_tokens`。

我九月那篇 192 倍复盘就撞过这个：Codex 的 `input_tokens` 已经包含缓存输入，另一边的 input 只记未缓存输入。直接按字段名比，结论是错的。要统一拆成未缓存输入、缓存输入、输出三份；推理 Token 已经算在输出里，也不能重复加。

这些字段要挂在 trace 上，能按任务、用户、工具、模型汇总。阿里边缘 BU 问的「怎么查看完整执行链路和 Token 消耗」，途游问的「RAG 线上怎么统计耗时和 Token」，答的都是这一层。Claude Code 的 `/usage` 可以当设计参照：它显示命中比例、未命中次数和可能的原因（比如工具定义变了），还按 Skill、子 Agent、MCP 服务器归因用量。

汇总时按完成的任务算，不按请求或 Token。便宜模型失败一次，账单上有它的 Token、有重试，还有失败的后果。[第 4 题](./04-agent-eval.md)讲评测时说过，按成功的任务摊成本才公平。

至于「你一个月用多少 Token、花多少钱」，小红书和一场 Java 后端实习都问过，说真实数字就好，再说大头花在哪。参照可以用 Claude Code 文档给的企业均值：每位开发者每个活跃日约 13 美元，每月 150 到 250 美元，九成用户每个活跃日不到 30 美元。我五月翻过自己的后台，司内额度那个月烧了 200 到 300 美元，主力是 Opus 4.6 和 4.7。

面试常问：Token 的计费规则是什么？effort 的 high、low 控制什么，会改变 max token 吗？平时用 AI 关注花费吗？一个月大概用多少 Token、多少钱？平时的 Token 用量有预估吗？完成一次问题定位大约消耗多少 Token？模型调用或部署的成本大约是多少？怎么查看完整执行链路、异常和 Token 消耗？RAG 线上怎么统计和优化耗时和 Token？怎么监测 Token 用量并触发压缩？

## 二、前缀缓存是怎么工作的

### 1. 存的是 K 和 V

模型处理每个 Token，都要算出它的 Key 和 Value。后面的 Token 做注意力时，用自己的 Query 去和前面所有 Token 的 Key 比，再按权重取 Value。OpenAI 的文档写的是：提示词缓存存的是 KV 张量，不是 Token 本身。

能复用靠的是因果掩码：一个 Token 的 K、V 只取决于它和它前面的内容，后面发生什么影响不到它。前缀不变，这些 K、V 就不变。

淘天 Agent 算法那场问过：为什么缓存 K、V，不缓存 Q？一个 Token 的 Q 只在处理它自己时用一次，查完就没用了；它的 K、V 后面每个 Token 都要查。

淘天另一场问 prefill 和 decoding 的读写差异。prefill 把输入一次算完，写入每个 Token 的 K、V。decoding 每生成一个 Token，读取前面全部的 K、V，再写入这个 Token 的一组。前缀缓存省掉的是 prefill 里算过的那段，生成的计算一点没少，输出也不受影响。所以命中以后首 Token 变快，生成速度不变，三七互娱问的「首 Token 时间和 KV Cache 的关系」就是这个。我九月写本地部署时引过一组测试：双 DGX Spark 跑 DeepSeek V4 Flash，没有可复用缓存时，128K 输入要等约 79 秒才出第一个 Token，之后的生成速度约 65 Token/s。

### 2. 为什么只能从头匹配

vLLM 的前缀缓存是这样实现的：KV Cache 按块存，每块的哈希由父块的哈希、这一块的 Token 和其他必要信息（多模态、LoRA、多租户隔离用的 salt）算出来。父块哈希一路连到开头，所以中间差一个 Token，后面所有块的哈希都变了。它只缓存满块。

所以只能从头匹配。Claude Code 文档的说法是：匹配是精确的，前缀里任何一处变了，后面全部重算，没有按文件或按段的缓存。

PagedAttention 是 vLLM 管理 KV Cache 的办法，字节和百度的算法岗都问过。它借操作系统分页的思路，把 KV Cache 切成固定大小的块，不要求连续存放：碎片少了，相同前缀的请求还能共享同一批块，同样的显存能跑更大的 batch。论文报告的吞吐提升是 2 到 4 倍。百度那场问它能不能降低显存占用，答案是能，靠的就是这两点。

百度还问了 MHA、MQA、GQA 的 KV Cache 显存比例。一层的 KV Cache 大小约等于 2 × 序列长度 × KV 头数 × 每头维度 × 每个数的字节数，区别只在 KV 头数：MHA 有几个头就有几组，GQA 按组数，MQA 只有 1 组，其他条件相同时比例是 h : g : 1（h 是注意力头数，g 是 KV 组数）。

KV Cache 有多占地方？vLLM 团队给过一个基准：DeepSeek-V3.2 的架构跑满 100 万 Token，单条序列的 KV Cache 是 83.9 GiB。本地这头，mlx-dspark 测的 Qwen3.8-27B，128K 上下文的缓存要多占约 11GB。我的理解是，各家收写入费、给缓存定寿命，是因为这些东西占着显存或磁盘。这是我的推论，文档没这么写。

### 3. 几家的规则差在哪

| | 怎么开 | 最短前缀 | 寿命 | 写入价 | 命中价 |
|---|---|---|---|---|---|
| Claude Opus 5.5 | `cache_control`，顶层自动或最多 4 个显式断点 | 512 | 5 分钟或 1 小时，命中续期 | 1.25 倍或 2 倍 | 0.05 倍 |
| GPT-6.1 Sol | 默认开，可选显式断点 | 1024 | 至少 30 分钟或 12 小时 | 1.25 倍或 2.5 倍 | 0.05 倍 |
| Gemini 4 Argon | 只有隐式 | 4096 | 文档没写 | 不单列 | 0.05 倍 |
| DeepSeek Flash | 默认开，存磁盘 | 文档没写 | 几小时到几天，尽力而为 | 不单列 | 0.02 倍 |
| Kimi K3 | 默认开 5 分钟档，可选 1 小时 | 文档没写 | 5 分钟或 1 小时，命中续期 | 1 倍或 2 倍 | 0.1 倍 |
| 千问 | 隐式（关不掉），或显式 `cache_control` | 1024 | 隐式不确定；显式 5 分钟，命中重置 | 隐式 1 倍；显式通常 1.25 倍 | 隐式通常 0.2 倍；显式通常 0.1 倍 |

倍数都相对于未缓存输入价。这张表选的是各家较新的型号，命中价不是通例：Fable 5.1 是 0.025 倍，Claude 多数旧型号是 0.1 倍，GPT-5.6 和 6 也是 0.1 倍。Gemini 4 还有一条：新增内容不到 2050 Token 时，上一个请求的最后 2050 Token 要按原价重算。

落到实现上还有几条细节：

- 断点放错，只写不读。Claude 文档举的常见错误是，断点打在带时间戳的用户消息上，每次都写一条新条目，一次也读不到。回看只找之前写过的条目，不会替你找稳定内容。断点要打在最后一个不变的块上。
- 回看窗口 20 个块。一轮追加超过 20 个位置（连续的 tool_use 算一个，连续的 tool_result 也算一个），上一轮的条目就找不到了，要加中间断点。千问的显式缓存也是这条规则。
- 低于最短长度不报错，只是没缓存，两个缓存字段都是 0。OpenAI 文档把这叫最短长度的成本陷阱：前缀差一点够不到门槛时，补到门槛反而更便宜，比如跑十次请求，221 Token 以上的前缀补足到 1024 就划算。
- 寿命从请求开始算。Claude 文档的例子：响应流了 4 分钟，下一次请求要在约 1 分钟内发出。
- 什么时候回本。读取 0.1 倍时，5 分钟档写一次读一次是 1.35 倍，不用缓存是 2 倍，第二次就回本；1 小时档要到第三次（2.2 对 3）。Agent 循环的轮次间隔是秒级，用 5 分钟档；人隔一会儿才回的对话才考虑 1 小时档。Anthropic 测算的门槛约是每 20 个间隔里有 1 个落在 5 分钟到 1 小时之间。
- 并发。缓存条目要等第一个响应开始才可读，同时发 N 个相同前缀的请求，N 个都按全价。Claude Code 的做法是先放一个，其余最多等 5 秒。
- 隔离。不同组织不共享，Claude API 上不同 workspace 也不共享。OpenAI 的缓存在单台机器上，每分钟超过约 15 个请求可能被分流到别的机器；GPT-5.6 以前要靠 `prompt_cache_key` 帮助路由。自部署 vLLM 也一样，Manus 提醒要用会话 ID 把请求路由到同一批 worker。

### 4. 和语义缓存是两回事

前缀缓存命中后，模型还要生成回答，只是不用重算前缀。语义缓存是不调模型，直接返回旧答案，第六节讲。新旦智能问的「了解 LLM cache 吗」，可以从这个区分答起。

面试常问：你了解模型的 Prompt Cache 吗？了解 LLM cache 吗？有没有关注过首 Token 时间和 KV Cache 的关系？为什么 KV Cache 重要，为什么缓存 K、V 不缓存 Q？KV Cache 在 prefill 和 decoding 阶段读写有什么差别？讲讲多头注意力和 KV Cache。vLLM 的 PagedAttention 怎么管理 KV Cache，能不能降低显存占用？MHA、MQA、GQA 的 KV Cache 显存比例和资源消耗有什么特点？KV Cache 命中率能有多高，做了哪些优化？

## 三、什么会打断缓存

### 1. 不变的在前，变的在后

Claude Code 团队四月那篇写的布局是：静态系统提示词和工具定义、CLAUDE.md、会话上下文、对话消息，越往后变得越频繁。Codex 是同一个思路，OpenAI 那篇强调旧提示词要是新提示词的精确前缀，配置变化时往后追加一条消息，不改前面。

有一篇论文专门测过这件事（《Don't Break the Cache》）：在三家 API 上跑 500 多个 Agent 会话，提示词缓存省 41% 到 80% 的费用，首 Token 快 13% 到 31%；把动态内容放到系统提示词末尾、不动态改工具、把动态的工具结果排除在缓存外，比缓存全部上下文更稳，后者有时反而增加延迟。

### 2. 常见的打断点

| 改了什么 | 为什么断 | 怎么办 |
|---|---|---|
| 系统提示词开头放时间戳、请求 ID | 最前面就变了，后面全部重写 | 挪到最新一条消息的末尾 |
| 中途改系统提示词 | 它排在整段历史前面 | 追加一条消息说明 |
| 增删工具、改描述、顺序变 | 工具定义在最前面 | 定义全程不变，用工具搜索延迟加载，或者限制可调用范围 |
| JSON 键顺序不固定 | 字节变了 | 序列化要确定；Claude 文档点名 Swift、Go 会打乱键顺序 |
| 换模型 | 缓存按模型隔离 | 主循环不换，便宜的活交给子 Agent |
| 改 effort、思考配置 | 它们会渲染进提示词 | 按路由固定；部分新模型支持按消息改 |
| 改历史：压缩、裁剪、滑动窗口 | 从改动位置往后失效 | 只追加；要压就一次压一大块 |
| 切沙箱、审批模式、工作目录 | Codex 里这些写在提示词里 | 追加一条新说明 |
| 隔得太久 | 条目过期 | 长间隔用长寿命档，或者接受重建 |
| 网关动了请求 | 删了 `cache_control` 或改写系统提示词 | 上线前核对缓存字段 |

![时间戳放哪](../assets/images/12-token-cost-and-cache-fig3.jpg)

Anthropic 测过，约 10 万 Token 的会话，改系统提示词的费用是把同样内容放进对话中途系统消息的 25 到 50 倍；一个 25 Token 的状态行放在系统提示词开头，每次请求都重写整段对话。Claude Code 自己踩过的包括：把详细时间戳放进静态系统提示词，工具定义顺序不确定，更新工具参数（比如 Agent 工具能调哪些子 Agent）。Codex 也踩过：早期 MCP 支持没有固定工具的枚举顺序。MCP 服务器还能发 `tools/list_changed` 通知，长对话中途响应它，就是一次大的未命中。

工具这一条，直觉是进入计划模式时把工具换成只读的，这样做缓存就断了。Claude Code 把所有工具一直留着，把 EnterPlanMode、ExitPlanMode 本身做成工具，进入时追加一条消息说明规则。Manus 的办法是解码时屏蔽暂时不该选的工具。OpenAI 的文档给的是 `tool_choice`、`allowed_tools` 和工具搜索。

网关这一条的麻烦是不报错。我七月写 Claude Code 接 Sol、Grok 混合配置时，列的坑里有一条：文本能返回，就以为 thinking、缓存和复杂 tool call 也完全兼容。Claude Code 文档写明了，网关如果删了 `cache_control` 还返回成功，整段历史每轮都按未缓存输入计费。

换模型要算一笔账。Claude Code 团队四月那篇举的例子是：Opus 跑到 10 万 Token，换 Haiku 问个简单问题反而更贵，因为要给 Haiku 重建缓存。按今天的价目表重算，10 万 Token：留在 Opus 5.5 读一遍 0.02 美元；换 Sonnet 5.5 写一遍 0.25 美元，是它的 12.5 倍；换 Haiku 5.5 写一遍只要 0.0125 美元，反而便宜。但 Haiku 5.5 超过 10 万 Token 单价变 5 倍，15 万 Token 写一遍约 0.094 美元，又是 Opus 读一遍（0.03 美元）的 3 倍。结论跟着价目表走，记公式就好：换的代价是整段上下文乘新模型的写入价，不换的代价是整段上下文乘旧模型的读取价，再加上两边输出价的差别。

### 3. 压缩时怎么少断一点

拼多多和讯飞都问过压缩以后怎么保证命中。[第 5 题](./05-long-context.md)讲过要点：压缩改写消息层，这一层的缓存作废；系统提示词末尾单独打断点，工具和系统提示词照样命中；压得频繁、每次一点最伤。这里补两条和钱有关的。

摘要请求本身也要命中缓存。最省事的写法是另发一个请求，系统提示词写「请总结」，不带工具。这样第一个 Token 就和主对话不同，整段历史按全价读一遍。Claude Code 的做法是让这个请求用和主对话完全相同的系统提示词、工具和历史，只在末尾追加一条总结指令，只有这条指令是新 Token。代价是要预留一点窗口放指令和摘要。

压缩不一定省钱。Anthropic 在一个分诊 Agent 上测过（早一代模型）：短任务上 context editing 多花 73%，长任务上没变化；compaction 在长任务上省 32%，短任务上几乎不省。只有会话长到需要的时候才值得。Claude 5.1 及以后的模型还多一层代价：自己改写前面的工具结果，后面的思考块会失效，文档建议改用服务端的 compaction 或 context editing。

### 4. Skill 用完要不要卸载

腾讯两场都问了：Skill 用完，下一轮不带正文，会影响 Prefix Cache 吗？

会。Skill 正文加载后是历史中间的一条消息，下一轮拿掉，这个位置往后的内容全部对不上，要重写一次。

账这样算。Skill 正文 S，它后面已经累积了 L 的对话，读取和写入相对未缓存价的倍数是 r 和 w。卸载要多付一次 L × (w − r)，之后每轮省 S × r，回本轮数是 L(w − r) / (S × r)。

S 是 5000，L 是 6 万，按 Opus 5.5 的比例要 288 轮才回本，读取 0.1 倍的模型也要 138 轮。刚用完就卸、后面只有 3000 Token 时，也要 14 轮和 7 轮。

这还没算上一小节说的思考块失效。所以通常不卸，留在历史里，等压缩时一起处理。Claude Code 的 Skill 和 Plan Mode 说明都是追加进消息的，调用 Skill 不动缓存。

「有没有做过实验」这一问要答得出设计：同一批任务分两组，卸载和不卸载，其他不变，每组跑多次，比单任务的四项 Token、费用和成功率。成功率要一起比，因为留着正文可能影响后面的行为。我没跑过这个对照，上面只是算式。

### 5. 不同 Coding Agent 的命中率为什么不同

网易互娱这一问，可以分七个原因答：

1. 服务端规则。上面那张表：自动缓存还是要打断点，最短多长，存多久。Gemini 4 的 2050 Token 规则，旧 GPT 模型断点按固定间隔、上报的缓存 Token 向下取整到 128 的倍数，DeepSeek 要完整匹配一个缓存单元（文档的例子里，共同前缀要到第三次请求才命中），都会让同样的提示词读出不同的数。
2. 提示词布局。动态信息放在哪。Claude Code 的系统提示词里有 auto memory 路径，对话开头还有工作目录、平台和 shell，文档说缓存实际上限定在一台机器的一个目录里：同目录的并行会话能互相命中，顺序会话要看启动时的 git status 快照是否相同。Codex 把工作目录放在一条 user 消息里，变了就追加一条。
3. 运行中改不改前缀。工具是否动态增删，是否响应 MCP 的列表变更，是否中途切模型、改 effort。
4. 压缩和子任务。摘要请求是否复用主对话前缀。子 Agent 有自己的系统提示词和工具，第一次请求读不到父缓存；fork 继承前缀，读得到。
5. 账号和网关。同样是 Claude Code，订阅用户主对话默认 1 小时档，API key 默认 5 分钟档；走网关的可能整段不缓存。
6. 工作形态。短会话第一次写入占比大，命中率天然低。人离开一会儿再回来，5 分钟档可能已经过期。
7. 统计口径。分母算不算写入，算不算子 Agent（Claude Code 的 `/usage` 那行只算主对话），字段是否含缓存。

比较两个 Agent 之前，先对齐第 7 条。

命中率高也不等于省。我那次复盘，主 Agent 的缓存输入占全部输入的 98.48%，全部输入还是累计到约 3855 万 Token，输出只有约 4.6 万。命中率说的是读入的内容有多少能复用，累计用量把每一轮的输入都记了进去。

面试常问：上下文压缩后怎么保证缓存命中？摘要会影响 KV 或 Prefix Cache 命中吗，怎样降低影响？下一轮不再带 Skill 正文，会不会影响 Prefix Cache？Skill 折叠、移除会破坏 KV Cache 吗，做过实验吗？除了这些，还有哪些提高 KV Cache 命中效率的手段？不同 Coding Agent 的缓存命中率为什么不同？

## 四、少送 Token

缓存只是给重复的部分打折，送得多还是要付钱，窗口也照样占。少送可以从三处下手。

### 1. 工具定义

Anthropic 举过一个例子：5 个常见 MCP 服务器共 58 个工具，对话还没开始就占了约 55K Token；他们内部见过 134K 的。工具搜索（`defer_loading`）把完整定义延后到用到时才加载，他们的例子里上下文消耗从约 77K 降到约 8.7K。另一组测试加到 502 个工具：全部加载时，单次运行费用从 0.55 美元涨到 1.02 美元，用工具搜索一直在 0.56 美元左右，准确率差不多。定义超过约 10K Token 才值得这么做，否则搜索本身就是开销。

它不破坏缓存，是因为只含名字的占位定义一直在、顺序不变，发现的工具追加到后面。度小满一面问的「几十个 Skill 每次都放进上下文，Token 消耗大」同理，常驻的只放名字和描述，正文按需加载（[第 7 题](./07-skill-mcp-fc-boundary.md)讲过，[第 8 题](./08-skill-design.md)单讲）。Claude Code 文档还有一条：有 CLI 的优先用 CLI，`gh`、`aws` 这类不占工具列表。

### 2. 工具结果和日志

Claude Code 文档的例子：让模型读 1 万行日志要几万 Token，用 hook 先 grep `ERROR`，只剩几百。Programmatic Tool Calling 让模型写代码调工具，中间结果不进上下文，Anthropic 测到少 37%（[第 11 题](./11-tool-call-failures.md)提过）。子 Agent 也是这个作用：冗长的测试输出和日志留在子 Agent 里，只回摘要。

百度 Harness 一面追问：日志预处理减少了 Token，会不会丢关键信息，怎么解决？规则预处理确实会丢，要留退路。原文落盘，给模型的结果里写明路径、总行数、截掉了多少，不够可以再读，这是[第 5 题](./05-long-context.md)讲过的做法。过滤时保留错误前后几行，不只留匹配行。再拿历史 bad case 回放，看预处理以后还能不能定位到同样的问题。

### 3. 常驻的指令和历史

七月那篇写过：Anthropic 把 Claude Code 的系统提示词删掉了 80% 以上，编码评测没有可测量的损失。我当时的话是：prompt 写错了，代价是一次；context 写错了，代价是每一次。CLAUDE.md 也一样，文档建议控制在 200 行以内，专门的流程挪进 Skill。

历史这头，任务切换时清空，长对话压缩。得物问的「要保留更多历史，又要控 Token」，答法是近几轮原样保留，更早的摘要，长期内容放到窗口外按需检索（[第 5](./05-long-context.md)、[6 题](./06-memory-design.md)）。

### 4. 前缀小了不一定便宜

这几招都要算净效果。前缀里放一份 5000 Token 的文档，按 0.05 倍读取，每轮多付相当于 250 Token 的钱，跑 20 轮是 5000。挪到工具后面，模型要多跑一轮去查，这一轮要把 10 万 Token 的前缀再读一遍，也相当于 5000，还要加上这一轮的输出和查回来的内容。所以每个任务都用得上的内容留在前缀里，偶尔才用的再挪出去。

面试常问：Agent 项目的 Token 成本从哪些维度优化？在 Token 消耗上做过哪些具体的成本控制？有什么 Token 节约设计？上线后做过哪些调优，包括 Token 消耗？几十个 Skill 每次都放进上下文，Token 消耗大、命中率下降，怎么优化？日志预处理减少 Token，会不会丢关键信息？要保留更多历史又要控制 Token，怎么重新设计？

## 五、少想一点、换个模型、晚点再跑

### 1. effort 和思考

Anthropic 在 SWE-bench Pro 子集上测的 Opus 5.5：

| 设置 | 解决率 | 每个任务的费用（美元） |
|---|---|---|
| low | 87.4% | 0.11 |
| medium（默认） | 92.8% | 0.21 |
| high | 95.3% | 0.29 |
| xhigh | 96.7%（单次运行） | 0.74 |
| low，失败的用 high 重跑 | 约 97% | 约 0.17 |

最后一行是有验证手段时最划算的做法：先低档全跑，只把失败的升到高档。前提是结果能自动检查，比如测试或校验器。

曲线因任务而异。同一份文档里，DeepResearch Bench II 上 Fable 5.1 的 low 和 medium 都是 60.5%，high 是 63.0%，费用是 3.47、4.44、5.64 美元。所以要在自己的任务上扫一遍。

`max_tokens` 不是省钱手段。模型看不到它，不会因此少想；被截断的回合作废，照样计费，原样重试大多再次失败。Anthropic 建议 Agent 场景直接设到 6.4 万并用流式。

思考也要算进单价。我八月写 Hy4 preview 时说过，它官方承认复杂任务爱长思考，输出 18 元只是名义价，名义价和到手价中间隔着一个「它想了多久」。面经里有位候选人讲过一个例子：PDF 转写用的多模态模型默认开思考，纯色图片也要输出几百个 Token，关掉以后转写质量没降，性能大幅提升。

### 2. 模型分层和路由

这个方向问得最多。单价差距确实大，Opus 5.5 和 Haiku 5.5 的输入价差 40 倍。

百度 Agent 一面问路由的依据。我会按这几个信号答：任务类型和难度，要不要工具和多步推理，上下文多长，结果能不能验证、错了代价多大，延迟和预算。实现上可以是规则，可以是小模型分类，也可以先用便宜的，置信度不够再升级。论文里，RouteLLM 训练路由器在强弱两个模型间选，某些情况下成本降 2 倍以上、质量不变；FrugalGPT 的级联报告过最多 98% 的成本降幅（2023 年的数据）。

问得多的是前置步骤。快手和 B 站问意图识别用规则、小模型还是主模型（[第 17 题](./17-intent-and-routing.md)）。一场字节前端二面问：关键词匹配有缺陷，LLM 又贵，怎么办？那位候选人的结论是设计置信度指标。字节全栈二面问：用模型给文档打分，RAG 链路成本会不会太高？可以用专门的重排模型，只排召回的前几十条（[第 1 题](./01-rag-pipeline.md)）。网易雷火问怎么按问题复杂度控制模型调用次数：简单问题走短链路，证据不足再进完整流程。BIGO 接着问小模型怎么选、怎么验证效果好：用评测集，和主模型比准确率和错误类型（[第 4 题](./04-agent-eval.md)）。

单价不等于成本。同一份文档（Anthropic 自己的数据，方向可参考）：

| 模型和 effort | 解决率 | 每个解决的任务（美元） |
|---|---|---|
| Sonnet 5.5，high（默认） | 87.6% | 0.11 |
| Opus 5.5，low | 87.4% | 0.12 |
| Opus 5.5，medium（默认） | 92.8% | 0.22 |
| Fable 5.1，high（默认，单次运行） | 92.3% | 1.19 |

Sonnet 5.5 默认和 Opus 5.5 低档几乎一样。Fable 5.1 和 Opus 5.5 默认解决率相当，费用是后者的 5 倍多。虾皮问的「为什么不直接用最强的模型」，这张表可以当答案。Anthropic 的建议是加第二个模型之前先扫 effort。

另一头，Haiku 5.5 在 GPQA Diamond 上准确率 85%，Opus 5.5 和 Sonnet 5.5 是 91%，但每答对一题的成本约为 Opus 5.5 的二十分之一。量大、结果能查的活适合它。注意它的 Prompt 超过 10 万 Token 后，所有 Token 单价变 5 倍，包括输出。GPT-6.1 Sol 也分长短上下文定价，长上下文的输入价翻倍。

分层要和缓存一起想。主循环不换模型，便宜的活交给子 Agent，Claude Code 的 Explore 就用 Haiku。字节剪映前端一面有位候选人答的是：主 Agent 用强模型做调度，拆开的子任务更简单，用便宜模型。这条路要算两笔账：子 Agent 读不到父缓存，要自己写一遍前缀；它的报告回到主 Agent 还要再读。Anthropic 在早一代模型上的测量里，委派只在两种情况下省钱：工作量超过一个窗口，或者例行工作里有少数特别贵的长尾；一条依赖链、能放进一个窗口的任务，主模型调低 effort 更好。要不要拆，[第 3 题](./03-multi-agent.md)讲过。

汇川那题：预算卡死，只能单 Agent、单模型，怎么不让准确率大幅下滑？先把不损失质量的都做了（缓存、少送、批处理），再把钱花在最影响准确率的地方：上下文质量，用确定性校验代替第二个模型，失败的任务升档重跑。

### 3. 能等的走批处理

Claude 的 Batch API 所有 Token 五折，包括缓存读写，24 小时内出结果。OpenAI 的 Batch 也是五折，Kimi 是六折。评测、回填、定时任务都适合。

快手 AI 全栈问怎样降低 Skill 的评测成本，百度后端一面问每天几万条任务，总不能都再跑一遍大模型分析。答法是组合：评测走批处理；不全量，抽样加规则预筛，再用便宜模型过一遍，只把可疑的送给大模型；判分能用代码的不用模型（[第 4 题](./04-agent-eval.md)）。

面试常问：模型路由的依据是什么？为什么需要多个模型，路由怎么实现？多模型切换和路由怎么设计？面对不同任务怎么选模型？模型和工具的档位怎么选？意图识别用规则、小模型还是主模型，为什么？为什么让小模型参与判断，小模型怎么选，怎么验证？为什么不直接用最强的模型？用模型给文档打分，RAG 链路成本会不会太高？怎么按问题复杂度动态控制模型调用次数？从成本和准确率综合看，中文场景哪个模型性价比高？模型选型对成本有什么影响？预算卡死时怎么保住准确率？怎样降低 Skill 的评测成本？每天几万条任务，怎么自动发现问题又不让成本翻倍？

## 六、应用层缓存

前缀缓存在模型服务商那一层。应用层还能再挡一道：相同或相似的问题，直接复用结果。

金山数娱那场先问 QPS 突然升高怎么办，下一问就是：不可能每个字都相同，怎么让缓存命中？

### 1. 分几层

- 精确匹配。问题规范化（去空格、统一大小写）后算哈希。不会错，命中率低。
- 语义匹配。问题转成向量，相似度超过阈值就返回旧答案。GPTCache 是这个思路。
- 检索和工具结果。相同的检索、只读工具的结果存起来，模型还要调，省的是工具的费用和延迟。
- 会话持久化。度小满问的「客户端、服务端持久化能省模型算力吗」，能：刷新页面、切换会话、断线续传，不必重新生成。

### 2. 语义缓存的四个坑

误命中。「怎么退款」和「退款怎么还没到」向量可能很接近，答案不同。GPTCache 的文档也写了命中时会有假阳性。阈值要用标注数据调，指标要同时看命中率、错误命中率和延迟。

隔离。小红书 PE 一面问：不同用户需求不同，缓存怎么设计？key 要带上租户、权限、语言、知识库版本、模型和提示词版本。小红书 PE 的另一场二面问得更具体：文档正文缓存十分钟，管理员在这期间取消了某人的权限，命中缓存时能直接返回吗？不能。缓存和鉴权要分开，命中之后还要查权限。

失效。虾皮问知识库持续更新时缓存怎么失效、语义缓存的过期策略怎么设计。短 TTL 兜底，再按版本号或文档 ID 主动失效。带时效的问题不进缓存。

适用范围。它适合无状态的问答，比如 FAQ 和知识库。多轮 Agent 里同一句话上下文不同，意思就不同；有副作用的工具不能缓存（[第 11 题](./11-tool-call-failures.md)）。网易雷火问命中以后还走不走完整 RAG：检索和生成不用走，权限和内容安全的校验要走。

### 3. 重复请求

元戎启行三面问的：任务失败后用户连续提交两三次，白白浪费 Token，怎么分析？先看埋点：是哪类失败、重试间隔多久。再做三件事：告诉用户失败原因和下一步，前端防重复提交，服务端对相同请求做幂等（[第 11 题](./11-tool-call-failures.md)）。

面试常问：用户重复提问时会命中缓存吗，命中后还走完整 RAG 吗？不可能每个字都相同，怎么让缓存命中？Redis 在 Agent 系统里能做什么，语义缓存的过期策略怎么设计？知识库持续更新时，缓存失效怎么处理？AI 应用高并发时，哪些结果适合缓存，不同用户需求不同怎么设计？客户端、服务端持久化能省模型算力吗？用户重复提交失败的任务，浪费 Token，怎么分析？

## 七、预算：让它能停下来

### 1. 预算要落在系统里

我那次实测，题面写的是累计输入加输出 100 万 Token 或 2 小时，先到者为准。过程主要跟踪了墙钟时间，62 分钟交卷，全部加起来约 1.92 亿 Token。主 Agent 和子 Agent 各看到一部分，靠每个 Agent 自己节省解决不了，要运行系统统一汇总，到线就停。

还有口径。同一次运行，算上缓存输入是预算的约 192 倍；扣掉缓存输入，未缓存输入加输出约 190.68 万，约 1.9 倍。这两个都是 Token 倍数，不是费用倍数。Token 预算不先定口径，数字能差 100 倍。所以预算最好用钱算，或者把四种 Token 分开记。

### 2. 几种控制管的不是一件事

| 控制 | 管多大 | 硬不硬 | 到线会怎样 |
|---|---|---|---|
| `max_tokens` | 一次回复 | 硬，模型看不到 | 回复截断，`stop_reason` 是 `max_tokens` |
| Claude Task Budget（beta） | 一个 Agent 循环 | 软，模型看到倒计时 | 模型自己收尾，可能略超 |
| Claude Managed Agents Session Budget | 一个会话 | 硬，按美元 | 暂停，`budget_reached`，提高预算可恢复 |
| 工作区、项目的月度支出上限 | 一个月 | 硬 | Claude 返回 400，OpenAI 返回 429 |
| 自己 Harness 里的预算 | 整棵会话树 | 自己定 | 不再发下一次调用 |

### 3. 亚信安全那三问

限流。每个 key 每分钟 N 次、100 万 Token，用 Redis 加 Lua 做令牌桶或滑动窗口。Claude API 自己用的也是令牌桶，输入限额在请求开始时估算、过程中调整，输出限额按实际产生实时算。

十个并发只剩一块钱。预占：

```
请求前：预估费用 = 输入 Token × 输入价 + 输出上限 × 输出价
Lua 原子执行：余额 ≥ 预估 → 余额 -= 预估，记一条带过期时间的预占；否则拒绝、排队或降级
请求结束：按 usage 算实际费用，余额 += 预估 - 实际，删掉预占
进程崩了：预占过期后退回，再由对账任务按实际用量修正
```

和信用卡预授权一个道理。先到的占住额度，占不到的排队、拒绝或者换便宜模型。输入 Token 可以用 Claude 免费的 count_tokens 接口或本地估算。输出上限直接用 `max_tokens` 会占得太多，可以用历史 P95，结算时多退少补；这样有小幅超支的可能，所以要有软、硬两条线。这部分是我的设计，不是哪家文档的规定。

输出到一半预算归零。有了预占，单次请求内不会出现这种情况。没有预占时，我会让这一次说完，不再发下一次。已经生成的部分已经花了钱，掐断以后回答没法用，截断的工具调用也不能执行（[第 11 题](./11-tool-call-failures.md)）。Anthropic 的数据也显示，被 `max_tokens` 截断的回合照样计费，重试还多半再失败。只有公司级的硬上限才掐，掐的时候保存已生成的部分，明确告诉用户。

### 4. 到线之前先降级

不要等到零。按用量分档：到 50% 告警；到 80% 降 effort、子任务换便宜模型、不再派生新的子 Agent；到 100% 停止新调用，交出当前结果和没做完的清单。这几个比例是举例，按业务定。Task Budget 是同一个思路：让模型知道还剩多少，自己收尾。

名创优品问的 Token 爆炸、快手电商问的子 Agent 无限循环和成本失控，靠的是循环上限、整棵树共用预算和重复调用检测（[第 3 题](./03-multi-agent.md)讲过，[第 28 题](./28-loop-prevention.md)单讲）。我那次复盘写的改法是：开工前为实现、审计、测试预留份额，运行时累计主子 Agent 的用量，时间和 Token 两项都查。配额还可以按用户、租户、任务类型分，免费用户和付费用户、后台任务和交互任务不走同一个桶。

面试常问：怎么用 Redis 做到每个 key 每分钟只允许 N 次请求、100 万 Token？调一次模型要等流式结束才知道消耗，十个并发只剩一块钱额度怎么设计？输出到一半预算归零，继续还是截断？预算卡死，只允许单 Agent、不能调两个模型，怎么避免准确率大幅下滑？Token 爆炸（循环爆炸）遇到过吗？子 Agent 怎么避免无限循环、成本失控？有 Token 或资源限制吗？

## 八、省下来的数字怎么证明

腾讯 AI 全栈问：输入 Token 降低这些相对指标，和什么比？网易雷火服务端问：输入 Token 的降幅怎么算出来的，能说明 Agent 效果提升吗？小鹏问实际节省了多少。字节算法问相对 baseline 的效果和 Token 节省。

### 1. 怎么算

- 说清楚是哪种 Token。开缓存不减少总输入，只改变价钱；压缩减少总输入。Claude 的 `input_tokens` 只记最后断点之后的部分，文档的例子里 10 万 Token 读缓存、50 Token 新内容，这个字段就是 50。拿它做前后对比，开个缓存就能报出 99% 的降幅。
- 报钱。四项按各自单价加起来。
- 单位用每个完成的任务。
- 和同一批任务上的上一版比，跑多次，看波动（[第 4 题](./04-agent-eval.md)）。
- 测缓存要等它热起来。第一遍全是写入，按 1.25 倍算反而显得更贵，要从第二次算起。

### 2. 能不能说明效果变好

不能。Token 是成本，效果要另外量，两个放在一起看，比如把解决率和单任务成本画在一张图上。百度后端一面把 Token 消耗和工具调用是否合理、路径有没有跑偏放在一起问，都是过程指标（[第 4 题](./04-agent-eval.md)）。

我那次复盘也写过：验证抓出了 NaN、撞山、机头瞬间转向这些问题，只盯 Token 降幅把检查全删了，交付质量很可能跟着变差。

### 3. 上线以后盯住

缓存失效是静默的：请求都成功，只有账单变高。可以做三件事。CI 里加一条断言，同样的请求发两次，第二次的缓存读取要大于 0。线上盯命中率和写入量，Claude Code 文档的判断标准是：读写比高说明工作正常，写入一直高说明前缀在变。定位时对比相邻两个请求的完整内容，第一处不同就是断点；Claude 的 cache diagnostics 和 OpenAI 的 Prompt Cache Diagnostics 能帮你做这个对比。

### 4. 成本合不合理

快手二面问模型推理成本怎样判断是否合理，虾皮问模型调用或部署的成本是多少。比较的对象有三个：这个任务值多少钱（人工成本或业务价值）；同样的任务换模型、换 effort 要多少钱；自部署要多少钱。

自部署这条我九月算过：每天 1000 次请求，每次输入 2000、计费输出 1000 Token，当时三款 Flash 模型云端每月 168 元到约 1100 元；每次都是 128K 全新输入的话，GLM 那款约 4137 元，到这种持续高用量才值得认真算本地的回本。连每月消耗多少、哪些任务最贵都不知道，就先买硬件谈省钱，顺序有点反了。

恒生电子那场问得更综合：为了降首 Token 时间换了 flash 模型、做了 KV 缓存优化，在速度、准确率、成本之间怎么取舍？要说清哪个是约束、哪个是目标，比如先定准确率下限，在这条线上压成本和首 Token 时间，再给出取舍前后的数。

面试常问：上下文压缩实际节省了多少 Token？输入 Token 降低这些相对指标的 baseline 是什么？输入 Token 的降幅怎么算出来的，能说明 Agent 效果提升吗？相对 baseline 的效果和 Token 节省是多少？Token 消耗这类过程指标怎么评价？量过移走和不移走 Skill 正文的 Token 成本吗？模型推理成本怎样判断是否合理，还有哪些优化空间？使用大模型时会关注成本吗？响应速度、准确率、调用成本之间做了哪些取舍？

## 九、面试怎么答

两分钟左右的主线：

1. 先算账：费用分未缓存输入、缓存写、缓存读、输出四项。Agent 每轮重发，成本随轮数平方涨，所以输入的钱主要看命中率。
2. 缓存原理：缓存的是前缀的 K、V，按字节从头匹配，改一个 Token 后面全作废。命中省 prefill，不影响生成。
3. 保命中：不变的在前，只追加。时间戳往后放，工具不增删，不中途换模型，摘要请求复用主对话前缀，Skill 不卸载。
4. 少送：工具定义延迟加载，工具结果落盘只回摘要，常驻指令删到够用，算净效果。
5. 少想、换模型：先扫 effort，再考虑第二个模型；按完成的任务算成本；能等的走批处理。
6. 预算：整棵会话树统一累计，请求前预占、结束后结算，到线先降级再停，口径先定好。
7. 落到项目：命中率多少，单任务多少钱，省了多少，和什么比，效果有没有掉。

几个常见的失分点：

- 只说「压缩、缓存、换便宜模型」，说不出命中率和单任务成本。
- 把前缀缓存和语义缓存混为一谈。
- 不知道时间戳、工具顺序、JSON 键顺序会打断缓存，或者把断点打在每次都变的块上。
- 以为压缩一定省钱，不知道它会让缓存失效，摘要请求本身也可能按全价算。
- 拿 `input_tokens` 这一个字段报降幅。
- 只比单价，不比完成任务的成本。
- 把 `max_tokens` 当省钱手段。
- 预算只写在提示词里，子 Agent 的用量没算进去。
- 语义缓存的 key 不带租户和权限。

<details>
<summary>📱 <b>点击展开本题「一图速记卡」</b>（适合存手机考前速览，全部卡片见 <a href="../cheatsheets/README.md">速记卡合集</a>）</summary>

![Agent 高频题 12 面试答法速记卡](../cheatsheets/12-token-cost-and-cache-cheatsheet.jpg)

</details>

## 出处

> 📊 **开源样本表**：本题复核整理的 **59 条**面经命中记录（含发帖日期、标题、牛客原帖链接、脱敏作者哈希与问法分类）已开源，见 [`data/hits/12-token-cost-and-cache.csv`](../data/hits/12-token-cost-and-cache.csv)。

文中的面试问法都出自下面这些面经，括号里是发帖日期，链到牛客原帖。

- 开头的例子：[腾讯社招一面](https://www.nowcoder.com/feed/main/detail/668c7f4007b44fc7b878f55eb01e6e11)（09-23）· [网易互娱 AI 应用开发日常实习](https://www.nowcoder.com/feed/main/detail/683ffea1ead24f8d8539f6bab3b7b361)（10-16）· [亚信安全 Agent 开发一面](https://www.nowcoder.com/feed/main/detail/00254f151d484eb89f8ab6781125d05a)（09-01）
- 怎么控 Token 成本：[途游 Agent 二面](https://www.nowcoder.com/feed/main/detail/eccda50b085b44b0852c580c68a871b9)（08-18）· [字节 AI 应用开发二面](https://www.nowcoder.com/feed/main/detail/7e8a821479a649fd914e449d312eeb95)（08-30）· [去哪儿 AI 面试](https://www.nowcoder.com/feed/main/detail/2ed12b3fa1d4491f8bb029f99cf9de73)（09-03）· [27 届游戏客户端秋招](https://www.nowcoder.com/feed/main/detail/8876c7c7aca94b4fa45766ffd65ef0ef)（09-04）· [快手日常实习一面](https://www.nowcoder.com/feed/main/detail/5089cbce54834a7bb57ae2c69b7b9a89)（09-16）· [腾讯社招一面](https://www.nowcoder.com/feed/main/detail/668c7f4007b44fc7b878f55eb01e6e11)（09-23）· [快手 AI 应用二面](https://www.nowcoder.com/feed/main/detail/5356d768dc7a4c62a989ee425bef7b12)（09-24）· [恒生电子 AI 应用开发 AI 面试](https://www.nowcoder.com/feed/main/detail/724b6bc0f02b42e58ff7397be51df3b5)（09-24）· [腾讯 WXG 一面](https://www.nowcoder.com/feed/main/detail/b7811e3f8b5942a0b1eab4c1a9704d81)（09-28）· [作业帮 AI 应用开发实习](https://www.nowcoder.com/feed/main/detail/73bad9d11163476d8cfce0f26c1c04f5)（10-16）
- Prompt Cache、KV Cache：[美团 Agent 开发日常一面](https://www.nowcoder.com/feed/main/detail/58159306df52463ab75d72daa80d66df)（08-25）· [三七互娱一面](https://www.nowcoder.com/feed/main/detail/cd9443129c2a4b05ad4e6b630bf46ad6)（09-11）· [新旦智能 AI 应用开发一面](https://www.nowcoder.com/feed/main/detail/299d356b23044bf39fb29e7f8569761d)（09-14）· [淘天 Agent 算法一面](https://www.nowcoder.com/discuss/931957859154132992)（09-22）· [腾讯社招一面](https://www.nowcoder.com/feed/main/detail/668c7f4007b44fc7b878f55eb01e6e11)（09-23）· [腾讯社招二面](https://www.nowcoder.com/feed/main/detail/12b18eae310d4b7eadd896aef7f4a712)（09-23）· [恒生电子 AI 应用开发 AI 面试](https://www.nowcoder.com/feed/main/detail/724b6bc0f02b42e58ff7397be51df3b5)（09-24）· [网易互娱 AI 应用开发日常实习](https://www.nowcoder.com/feed/main/detail/683ffea1ead24f8d8539f6bab3b7b361)（10-16）
- 压缩、卸载会不会破坏缓存：[拼多多 Agent 一面](https://www.nowcoder.com/feed/main/detail/4dd4b979b1f74625aaef3e7b975142ba)（09-22）· [腾讯社招一面](https://www.nowcoder.com/feed/main/detail/668c7f4007b44fc7b878f55eb01e6e11)（09-23）· [科大讯飞 AI 应用一面](https://www.nowcoder.com/feed/main/detail/aece93373f9c47ea95c831aef6471886)（09-24）· [腾讯营销后端一面](https://www.nowcoder.com/feed/main/detail/c51f363514734218bcc5bb69fd655cd5)（09-24）
- 用量和计费：[途游 Agent 二面](https://www.nowcoder.com/feed/main/detail/eccda50b085b44b0852c580c68a871b9)（08-18）· [快手效果营销日常二面](https://www.nowcoder.com/discuss/921722245028794368)（08-25）· [虾皮 Agent 开发一面（8.27）](https://www.nowcoder.com/feed/main/detail/a4e300dd2c6c47ebb9804c024e8ce5ba)（09-01）· [阿里边缘 BU 一面](https://www.nowcoder.com/feed/main/detail/bdebbb6088b6405e9eb2bd2c345acb6e)（09-03）· [三七互娱一面](https://www.nowcoder.com/feed/main/detail/cd9443129c2a4b05ad4e6b630bf46ad6)（09-11）· [中兴未来领军 AI 算法一面](https://www.nowcoder.com/discuss/932316204088180736)（09-23）· [小红书日常一面](https://www.nowcoder.com/feed/main/detail/4ab62221668140c8bad86f75a4fb02d2)（10-16）· [28 届 Java 后端实习](https://www.nowcoder.com/discuss/941324379416166400)（10-18）
- 省下来的数字怎么算：[小鹏 Agent 开发实习一面](https://www.nowcoder.com/feed/main/detail/3832f2e0ba074b4782daa6ff7a65a1f9)（08-28）· [百度后端 Go/Agent 一面](https://www.nowcoder.com/discuss/922907945363349504)（08-28）· [腾讯 AI 全栈一面](https://www.nowcoder.com/feed/main/detail/5f08a2b54559471aac95ea8009d38403)（09-10）· [字节算法（Agent）](https://www.nowcoder.com/feed/main/detail/6d80836574e647d39eb9842dc4131ace)（09-16）· [腾讯社招一面](https://www.nowcoder.com/feed/main/detail/668c7f4007b44fc7b878f55eb01e6e11)（09-23）· [网易雷火游戏服务端二面](https://www.nowcoder.com/feed/main/detail/d51407ca38944fcf9530aaad8635e8b4)（09-24）
- 预算和限流：[阿里千问一面](https://www.nowcoder.com/feed/main/detail/86f3fd8f9f604243851be5c14b630038)（08-24）· [名创优品 Agent 开发实习一面](https://www.nowcoder.com/feed/main/detail/f844a4ac20be44bc9b3f756bd0ebb84c)（08-26）· [亚信安全 Agent 开发一面](https://www.nowcoder.com/feed/main/detail/00254f151d484eb89f8ab6781125d05a)（09-01）· [快手电商后端实习一面](https://www.nowcoder.com/feed/main/detail/78fc3b815b4a4b3bb27d642fb53da16b)（09-10）· [汇川技术数字化全栈一面](https://www.nowcoder.com/feed/main/detail/28032c48a90c4f69827704deb3fae34c)（09-22）
- 模型分层和路由：[B 站 AI 应用 Agent 开发一面](https://www.nowcoder.com/feed/main/detail/0df78025653d492d86cc7b7273c2a0c2)（08-18）· [阿里千问一面](https://www.nowcoder.com/feed/main/detail/86f3fd8f9f604243851be5c14b630038)（08-24）· [锐本科技前端二面](https://www.nowcoder.com/feed/main/detail/7cd6e178faab4616900c1d3322a9d290)（08-26）· [泛微智能化开发](https://www.nowcoder.com/discuss/923615478944104448)（08-30）· [虾皮 Agent 开发一面（8.27）](https://www.nowcoder.com/feed/main/detail/a4e300dd2c6c47ebb9804c024e8ce5ba)（09-01）· [27 届游戏客户端秋招](https://www.nowcoder.com/feed/main/detail/8876c7c7aca94b4fa45766ffd65ef0ef)（09-04）· [字节前端二面](https://www.nowcoder.com/discuss/925810899087101952)（09-05）· [百度 Agent 一面](https://www.nowcoder.com/feed/main/detail/72858aade19d443facc870fea8bb134f)（09-06）· [快手 AI 全栈二面](https://www.nowcoder.com/discuss/926528416512315392)（09-07）· [BIGO 音频算法二面](https://www.nowcoder.com/discuss/927223254320676864)（09-09）· [网易雷火全栈一面](https://www.nowcoder.com/feed/main/detail/e8cbb7c2f44243bb9bff15f9de75e4f9)（09-21）· [药明康德 AI 数据方向二面](https://www.nowcoder.com/feed/main/detail/365904cd189149ffb52c36286ab23b37)（09-23）· [字节全栈二面（中国交易与广告）](https://www.nowcoder.com/feed/main/detail/c3d462fb98c246e08510a2555ce5ba90)（09-24）· [度小满 AI 全栈一面](https://www.nowcoder.com/feed/main/detail/f9c29fa841664294b8ab7e9921072afd)（09-30）· [美团和阿里二面](https://www.nowcoder.com/feed/main/detail/a9e773c96cae4a8ebbca23d84f59cb8c)（10-14）
- 应用层缓存、语义缓存：[虾皮 Agent 开发一面](https://www.nowcoder.com/feed/main/detail/79fe3fc8f8cb4c4d9beca478f4279e3a)（08-24）· [元戎启行前端三面](https://www.nowcoder.com/feed/main/detail/d7a30a4061eb4da4acf5fca1d6a9b861)（08-27）· [金山数娱 AI 应用开发一面](https://www.nowcoder.com/feed/main/detail/8f0f005a1f7a48958ac5f07bea3c5d88)（09-13）· [网易雷火全栈一面](https://www.nowcoder.com/feed/main/detail/e8cbb7c2f44243bb9bff15f9de75e4f9)（09-21）· [小红书 Product Engineer 一面](https://www.nowcoder.com/feed/main/detail/70ad5ead2f784676b0b399eab877d3d4)（09-24）· [度小满 AI 全栈一面](https://www.nowcoder.com/feed/main/detail/f9c29fa841664294b8ab7e9921072afd)（09-30）
- 少送哪些 Token：[得物 Golang 实习一面](https://www.nowcoder.com/feed/main/detail/b0cfbf2920c44f6f975d3fb7f498327b)（08-18）· [百度 Agent Harness 一面](https://www.nowcoder.com/discuss/926928449204129792)（09-08）· [度小满一面](https://www.nowcoder.com/feed/main/detail/41baab8c631647568203ebfaf3898574)（09-19）
- KV Cache 原理：[淘天技术一面](https://www.nowcoder.com/discuss/924497771812397056)（09-02）· [淘天 Agent 算法一面](https://www.nowcoder.com/discuss/931957859154132992)（09-22）· [字节大模型算法一面](https://www.nowcoder.com/feed/main/detail/ef1c94ea060f4dfdbb2b8e28ed40c489)（10-02）· [百度大模型算法一二面](https://www.nowcoder.com/feed/main/detail/0024a4c85440443aacbda5f101c601a7)（10-06）· [滴滴企业级算法实习一面](https://www.nowcoder.com/feed/main/detail/ea411234bf9f4e129eb5b8711861d6a3)（10-16）
- 评测和分析本身的成本：[百度后端 Go/Agent 一面](https://www.nowcoder.com/discuss/922907945363349504)（08-28）· [快手 AI 全栈一面](https://www.nowcoder.com/feed/main/detail/a30242712e8d456c839ff4223470f491)（08-31）
- 正文引了但没计数：[小红书 PE 二面](https://www.nowcoder.com/discuss/929891805049421824)（09-17）· [字节剪映前端一面](https://www.nowcoder.com/feed/main/detail/ffe074f01683402fb85c324430f2877d)（09-22）· [要务科技一面](https://www.nowcoder.com/discuss/926539013991796736)（09-07）
- 外部资料：Claude API 文档 [Prompt caching](https://platform.claude.com/docs/en/build-with-claude/prompt-caching)、[Pricing](https://platform.claude.com/docs/en/about-claude/pricing)、[Optimizing for cost and intelligence](https://platform.claude.com/docs/en/about-claude/models/optimizing-for-cost-and-intelligence)、[Effort](https://platform.claude.com/docs/en/build-with-claude/effort)、[Rate limits](https://platform.claude.com/docs/en/api/rate-limits)、[Token counting](https://platform.claude.com/docs/en/build-with-claude/token-counting)、[Task budgets](https://platform.claude.com/docs/en/build-with-claude/task-budgets)、[Cache diagnostics](https://platform.claude.com/docs/en/build-with-claude/cache-diagnostics)（11-04 读取）· Claude Code 文档 [How Claude Code uses prompt caching](https://code.claude.com/docs/en/prompt-caching)、[Manage costs effectively](https://code.claude.com/docs/en/costs)（11-04 读取）· Thariq Shihipar [Lessons from building Claude Code: Prompt caching is everything](https://claude.com/blog/lessons-from-building-claude-code-prompt-caching-is-everything)（2026-04-30）· Anthropic [How we built our multi-agent research system](https://www.anthropic.com/engineering/multi-agent-research-system)（2025-06-13）、[Introducing advanced tool use](https://www.anthropic.com/engineering/advanced-tool-use)（2025-11-24）· OpenAI [Prompt caching](https://developers.openai.com/api/docs/guides/prompt-caching)、[Pricing](https://developers.openai.com/api/docs/pricing)、[Rate limits](https://developers.openai.com/api/docs/guides/rate-limits)、[Batch](https://developers.openai.com/api/docs/guides/batch)（11-04 读取）· Michael Bolin [Unrolling the Codex agent loop](https://openai.com/index/unrolling-the-codex-agent-loop/)（2026-01-23）· Gemini [Context caching](https://ai.google.dev/gemini-api/docs/caching)、[Pricing](https://ai.google.dev/gemini-api/docs/pricing)（11-04 读取）· DeepSeek [Context Caching](https://api-docs.deepseek.com/guides/kv_cache)、[Models & Pricing](https://api-docs.deepseek.com/quick_start/pricing)（11-04 读取）· Kimi [上下文缓存最佳实践](https://platform.moonshot.cn/docs/guide/use-context-caching-feature-of-kimi-api)、[定价](https://platform.moonshot.cn/docs/pricing/chat)（11-04 读取）· 阿里云百炼 [上下文缓存](https://help.aliyun.com/zh/model-studio/context-cache)（11-04 读取）· Manus 季逸超 [Context Engineering for AI Agents: Lessons from Building Manus](https://manus.im/blog/Context-Engineering-for-AI-Agents-Lessons-from-Building-Manus)（2025-07-18）· vLLM [Automatic Prefix Caching](https://docs.vllm.ai/en/latest/design/prefix_caching/)（11-04 读取）· 论文 [Don't Break the Cache](https://arxiv.org/abs/2601.06007)、[PagedAttention](https://arxiv.org/abs/2309.06180)、[GQA](https://arxiv.org/abs/2305.13245)、[RouteLLM](https://arxiv.org/abs/2406.18665)、[FrugalGPT](https://arxiv.org/abs/2305.05176) · [GPTCache](https://github.com/zilliztech/GPTCache)（11-04 读取）
- 我自己的文章：[62 分钟交卷，Token 用了预算的 192 倍](https://x.com/cxjwin/article/2100289856635383880)（09-17）· [Token 烧穿大厂：地主家的余粮也不够了](https://x.com/cxjwin/article/2059831536573387075)（05-28）· [Hy4 preview：一张漂亮的「船票」](https://x.com/cxjwin/article/2093247757037289586)（08-28）· [DeepSeek-V4-Flash 正式版，和它四月就定下的那套注意力](https://x.com/cxjwin/article/2083092296053256424)（07-31）· [Fable 5.1 和 GPT-6 Astra 发布后，本地部署从我的时间线消失了](https://x.com/cxjwin/article/2096337795543683306)（09-06）· [炸裂，Anthropic 给 Opus 5 删掉了 80% 的系统提示词](https://x.com/cxjwin/article/2080750936138625040)（07-25）· [Claude Code + GPT-5.6 Sol + Grok-4.5 = 多快好省](https://x.com/cxjwin/article/2076518426458333316)（07-13）

---

**系列导航**
- **按题号顺序**：⬅️ 上一题：[11｜工具调用失败、超时、参数出错怎么处理](./11-tool-call-failures.md) ｜ 🏠 [返回总目录](../README.md) ｜ ➡️ 下一题：[13｜bad case 怎么定位、怎么回流](./13-bad-case-and-flywheel.md)
- **同模块（二、上下文、记忆与成本）**：⬅️ 同模块上一篇：[06｜记忆怎么设计：分几层、记什么、怎么取、怎么忘](./06-memory-design.md) ｜ ➡️ 同模块下一篇：[26｜System Prompt 怎么设计、怎么调](./26-system-prompt-design.md)
- **原文与讨论**：首发于 X（[@cxjwin](https://x.com/cxjwin)，2026-11-04）· [查看原帖与评论区](https://x.com/cxjwin/status/2117784212170592720)
