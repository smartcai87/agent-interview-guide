# Agent 高频题 28. 死循环怎么防：没到步数上限，怎么发现它在转圈

> [🏠 返回总目录](../README.md) ｜ [📋 完整题单](../00-question-bank.md) ｜ 模块：**五、上线以后的工程与安全** ｜ 题单考频：**#28**（11 位作者 / 12 场；复核重读 23 人 / 28 场）

字节剪映一场前端一面连着问了两句：超步数熔断是固定步数吗？如果 Agent 陷入循环，没到最大步数，但前 10 步一直在重复同一个操作，怎么解决？字节国际化广告一场后端实习面的二面问：你怎么感知循环调用，怎么区分合理的循环调用和死循环，什么时候应该喊停？

设想一个 Coding Agent 在修一条失败的测试，步数上限是 50。第 3 步它改了 `refund.py` 第 42 行，第 4 步跑测试，失败。第 7 步换了一种改法，第 8 步还是失败。第 11 步它把第 42 行改回了最初的样子，第 12 步再跑，报错和前两次一字不差。离上限还有 38 步。步数上限像保险丝，等它烧断，任务已经失败，这 38 步的钱也花出去了。这道题要答的是保险丝前面的几层：怎么在第 12 步就看出它在转圈，看出来以后怎么处置，它又为什么会转。

这是 Agent 高频面试题单第 28 题。原题单记了 11 位作者、12 场面试。这次重读了库里留有链接、还能看到正文的 515 篇面经，其中 23 位作者在 28 场面试里遇到了这道题。下表按作者数排序，一场面试可以问到几个方向。

| 追问方向 | 作者 | 场次 | 面经里的典型问法（转述） |
|---|---:|---:|---|
| 怎么防死循环 | 10 | 10 | Agent 重复调用工具、无法结束或者任务循环，保护机制怎么设计？ |
| 终止条件和上限 | 9 | 10 | Agent Loop 在哪些条件下终止？超步数熔断是固定步数吗？ |
| 没到上限就在重复或空转 | 8 | 8 | 没到最大步数，但前 10 步一直在重复同一操作，怎么解决？ |
| 子 Agent 和多 Agent 之间的循环 | 6 | 6 | 几个子 Agent 形成死循环、谁都停不下来，怎么让它们及时停止？ |
| 失败后反复重试 | 4 | 4 | 怎么避免工具调用失败后陷入无限重复调用？ |

千问一场 AI 研发一面在一问里点了四样：最大循环次数、目标完成校验、重复调用检测、人工介入，下面几节都会讲到。循环本身怎么写、正常情况下怎么停，[第 9 题](./09-harness-and-agent-loop.md)第二节讲过。

## 一、转圈有哪几种

Agent 本来就靠循环干活：调工具，看结果，再决定下一步。测试跑十遍也可以是正常调试，只要每两次之间代码有新改动、报错在变。这里说的死循环，是步数在涨，任务状态没有往前走。

| 样子 | 在修测试的例子里 | 从哪里看出来 |
|---|---|---|
| 原地重复 | 同一条测试命令连跑几遍，中间什么都没改 | 工具调用记录里，同一个调用连续出现 |
| 几步一个来回 | 改、测、再改、再测，第三次改回了原样 | 同一段调用序列或同一个工作区状态反复出现 |
| 失败后死磕 | 参数不合法，工具报错，模型原样再调 | 同一个调用配同一条报错 |
| 只想不做 | 一轮接一轮地分析「可能是精度问题」，不改代码也不跑测试 | 连续几轮没有工具调用，状态也没变 |
| 互相委派 | 负责修复的 Agent 交给评审，评审打回，来回不停 | 跨 Agent 的委派记录 |

欢乐互娱一场前端实习一面问的是第一种：一个 Agent 一直调用同一个工具，进入死循环怎么办？后三种的问法放在后面几节。

另有一种叫漂移：每一步都不重复，合起来离目标越来越远。代码检测不出来，要靠目标和验收管，[第 14 题](./14-react-and-plan-execute.md)第二节、第七节讲过。

## 二、有哪些终止条件，上限设多少

美团一场 AI 后端二面问，Agent Loop 在哪些条件下终止？可以分五类答：

1. 模型认为做完了，回复里不再带工具调用。
2. 外部验收通过，比如测试全过、校验脚本返回成功。模型说做完了和真的做完了是两件事，能用代码验的就用代码验。
3. 碰到硬上限：步数、运行时长、Token 或金额、单个工具的调用次数。
4. 检测到没有进展：重复调用、来回打转、连续几轮状态不变。
5. 外部中断：用户取消，或者走到了要人确认的一步。

修测试的例子里，第 2 类是测试通过，第 3 类是 50 步。前 12 步哪一类都没碰上。

硬上限各家框架都有，默认值差得很远。下面是写这篇时文档和源码里的数。

| 框架或 SDK | 数的是什么 | 默认值 | 到线以后 |
|---|---|---|---|
| LangGraph | 超步（super-step），顺序执行的节点各占一个 | 1.1.4 版起 10,007；1.0.6 到 1.1.3 版 10,000 | 抛 `GraphRecursionError` |
| LangChain `ModelCallLimitMiddleware` | 模型调用次数，分整个线程和单次运行 | 两项都不限 | 默认平稳结束，可以改成抛异常 |
| OpenAI Agents SDK | 轮，一次模型调用连同它引出的工具调用算一轮 | 10 | 抛 `MaxTurnsExceeded`，也可以注册处理函数，返回一段兜底输出 |
| Claude Agent SDK | 轮数、估算花费 | 两项都不限 | 以 `error_max_turns` 或 `error_max_budget_usd` 结束 |
| Claude API 的服务端工具 | 服务端循环的迭代次数 | 每个请求 10 次 | `stop_reason` 是 `pause_turn`，把回复原样发回去可以接着跑 |

![离上限还有38步](../assets/images/28-loop-prevention-fig1.jpg)

默认值从 10 到一万出头，再到完全不限。LangGraph 更早版本的默认值这一页没有写，背过旧数字的以当前文档为准。LangGraph 的报错页说，撞上限常常是因为图里有无限循环，例子是 a 到 b、b 到 a 两条边接成了环；同一页也说，复杂的图可能正常跑到默认上限。默认值是一万个超步的话，例子里那种转圈要转很久才碰得到线。上限要按任务自己设。

阿里云一场一面先问怎么避免 Agent 陷入循环，隔了两题又问：这个 Agent 工具调用大概多少次、循环多少轮，为什么是这个量级？上限就从这个数来。先统计正常完成的任务用了多少步，取高分位数，再留一些余量。假设修一条测试正常要 8 到 15 步，上限 50 已经很宽。快手电商一场后端实习一面问 Sub-agent 是否设置最大循环次数、怎么避免无限循环和成本失控。候选人在帖子里写，自己答的是兜底最大轮数（比如 300 轮）加上模型不可能无限推理下去，面试官很不满意。

剪映那场问的「是固定步数吗」，可以答不必固定。步数只是一个维度：一步很贵的任务要看金额，一步很慢的要看时间，某个工具被反复调，要看这一个工具的次数。LangChain 的工具调用上限中间件可以只限某一个工具。不同类型的任务可以配不同的上限，固定的总步数留作最后一道。预算怎么定、钱怎么算，见[第 12 题](./12-token-cost-and-cache.md)第七节。

## 三、没到上限就在重复，怎么检测

字节业务中台一场 AI 全栈日常实习面问，除了步数耗尽以外，还有什么方法防止 Agent Loop 死循环？可以在循环里加检测：每次工具调用算一个指纹，再看指纹和工作区状态有没有重复。

```python
calls = deque(maxlen=30)                     # 最近 30 次工具调用的指纹
seen_states = {hash_workspace(workspace)}    # 出现过的工作区状态，先记下开工时的

def fingerprint(call, result):
    args = normalize(call.args)   # 键排序，去掉时间戳、请求 ID 这类每次都变的字段
    return sha256(f"{call.name}|{args}|{digest(result)}")

def check(call, result, workspace):
    fp = fingerprint(call, result)
    calls.append(fp)
    if calls.count(fp) >= 3:      # 同样的调用拿到同样的结果，窗口里第 3 次
        return "同一调用、同一结果，第 3 次"
    if call.writes:               # 写操作之后，看状态有没有绕回去
        state = hash_workspace(workspace)
        if state in seen_states:
            return "工作区回到了出现过的状态"
        seen_states.add(state)
    return None
```

指纹里放什么，决定它会误伤谁。只放工具名，连读 20 个不同的文件也会报警。放工具名加参数，能抓住原地重复，但改完代码重跑同一条测试命令也会被算进去。再加上结果的摘要，「命令相同、结果变了」就能放过去，轮询任务状态、改完重跑测试都属于这一类。

套到例子上。三次改动的内容各不相同，只看调用抓不到。三次跑测试的命令相同、失败信息相同，第 12 步是第 3 次，第一条规则报警。第二条规则还早一步：第 11 步把文件改回了原样，工作区的哈希和开工时相同。回到出现过的状态不一定是错，Agent 可能是主动回退再换一条路，所以这条规则只适合触发提醒，下一节讲。阈值 3 和窗口 30 是示意，要按工具和任务调。

![指纹和工作区状态](../assets/images/28-loop-prevention-fig2.jpg)

开源实现可以看 Gemini CLI 的 `loopDetectionService.ts`，它叠了三层。第一层查工具调用：工具名加参数算 SHA-256，留最近 25 个，末尾如果是某个长度 1 到 5 的片段连着重复了 5 遍，就算循环。也就是同一个调用连发 5 次，或者两步一个来回走满 5 遍。第二层查模型输出的文字：把流式文本按 50 个字符切块算哈希，同一块在很近的距离内出现 10 次算循环，代码块里的内容跳过。第三层交给模型判断：同一次请求跑满 30 轮以后，每隔 5 到 15 轮（默认 10）把最近 20 轮对话交给一个模型，问它是不是卡在没有进展的状态，置信度到 0.9 再换一个模型复核。

字节国际化广告那场二面问的「怎么区分合理的循环调用和死循环」，标准是有没有净进展。Gemini CLI 给判定模型的提示词列了几种不算循环的情况：同一个工具处理不同的文件，同一个文件改不同的位置，依次读一批文件，失败以后换了参数或换了办法再试。它还写明，改了代码以后重跑构建或测试是正常流程。算循环要同时满足两条：连续至少 5 个模型动作在重复，而且没有带来任何净变化。

B 站一场测开一面问的是另一种：没有调用工具，只是在不断分析用户意图，怎么终止循环？按[第 9 题](./09-harness-and-agent-loop.md)的最小循环，回复里没有工具调用就退出了，转不起来。能转起来，是因为外面还有一层在催它继续，比如完成检查没过、Critic 打回。这一种没有工具调用可以算指纹，要数的是连续几轮没有工具调用、工作区和任务清单也没有变化。Claude Code 的 `/goal` 有这一条：模型连续几轮只是在回应判定、没有用工具，Claude Code 就停掉循环，给出警告，把控制权交还给用户。

阿里 Token Foundry 一场三面问，本地 Agent 为什么会出现空转，你是怎么解决的？Claude API 的文档记过一种来源：模型已经判断这一轮结束，循环把它的回复原样再发一遍，什么都没加，它只会再结束一次。文档的建议是在新的用户消息里加一句让它继续的话。

## 四、检测到以后怎么办，到上限怎么收尾

检测会误报，处置就分级，先轻后重。

1. 先提醒一次。把检测到的事实写成一条消息回给模型：哪个调用重复了几次，每次的结果是什么，已经试过哪几种改法。Gemini CLI 第一次检测到循环就是这样处理的：把检测详情注入对话，让模型退一步确认有没有进展，没有就重新想办法，别再重复没有新结果的调用，然后开新的一轮。
2. 再犯就收走这条路。提醒之后再检测到，Gemini CLI 发出循环事件，结束这一轮。也可以只封住那一个工具：LangChain 工具调用上限中间件的默认行为是把超限的调用挡回去、回一条错误消息，别的工具照常可用，由模型看着错误消息决定什么时候结束。
3. 换一个干净的上下文。Claude Code 的文档说，同一件事纠正两次还不对，第三次纠正多半只是往一段已经有两次失败尝试的对话里再加内容，让模型接着反复读；清掉上下文，把学到的东西写进一条新提示，几乎每次都更管用。自动跑的 Agent 可以照这个思路做：把「试过什么、为什么不行」压成几行，带着它重开。
4. 交给人。前面都不管用，就停下来，把现场交出去。

![分级处置](../assets/images/28-loop-prevention-fig3.jpg)

字节国际化广告那场接着问，什么时候应该喊停？可以看两样：重复一次的代价，和剩下的预算。只读的查询多试一次损失小，可以先提醒。发消息、下单、写库这类有副作用的操作，同样的调用出现第二次就该拦住，幂等见[第 11 题](./11-tool-call-failures.md)第五节。预算剩得不多，就跳过提醒，直接收尾。

到了硬上限，有两种收法。一种是事后收：框架抛异常或者返回错误状态，循环已经停了，调用方接住以后自己整理。LangGraph 的 `GraphRecursionError`、OpenAI Agents SDK 的 `MaxTurnsExceeded` 都是这样，后者还可以注册一个处理函数，到线时返回一段兜底输出。Claude Agent SDK 的文档提醒，算最大轮数时要给最后那条纯文字回复留一轮，否则运行以 `error_max_turns` 结束，没有最终回复。另一种是事前收：让 Agent 知道还剩几步，快到线时改走收尾路径。LangGraph 可以在状态里读 `RemainingSteps`，文档的例子是剩余不超过 2 步就路由到兜底节点，返回一个尽力而为的答案。

收尾交出去的东西要够别人接手：做到了哪一步，试过哪几种办法、各自为什么不行，工作区现在是什么状态，还差什么。例子里如果在第 12 步停下，该交的是：第 42 行改过三次，三次的失败信息相同，文件已恢复原样，怀疑问题不在这个文件。只回一句「超出步数，未完成」，用户只能从头再来。到线之前按用量分档降级，见[第 12 题](./12-token-cost-and-cache.md)第七节。

## 五、怎么从根上少转圈

前面几层都是转起来以后止损，还要回头看它为什么转。百度广告投放一场大模型研发二面问，怎么避免工具调用失败后陷入无限重复调用？滴滴一场企业级算法实习一面问，Agent 一直重试怎么办？重试几次、怎么退避、何时熔断在[第 11 题](./11-tool-call-failures.md)第三、四节。那一篇写过一句：它一直在重试，说明它拿到的信息不足以让它换一条路。可以从四处补。

报错要写清楚。假设例子里的测试工具只回了「1 failed」一行，期望值和实际值都被截掉了。模型不知道差在哪，只能换着法子猜。把断言的期望值、实际值和出错位置带回去，它下一次才有依据改。快手支付一场测开一面问的是同一类：动态注入的工具收到非法参数，模型一直循环调用同一个工具，怎么处理？校验失败时写明哪个字段不合法、合法的取值是什么。代码层的重试用完以后，把已经重试几次、仍然失败作为结论回给模型，明说别再重试，否则模型会接着替你重试。Claude Code 有个现成的例子：同一个会话里同时运行的子 Agent 默认最多 20 个，再派就失败，文档说这条报错会告诉模型不要重试。

空结果要带说明。搜索回一个空列表，模型可能换个词再搜，再空再换。空结果里写上搜了什么范围、哪个条件可以放宽，以及确实没有时该怎么回答用户。

留一个出口。例子里真正的原因可能在它没有权限改的配置文件里，这条测试在它的权限内修不好。如果指令只写了「修到测试通过为止」，它除了接着改没有别的选择。出口有两种给法：在指令里写明，试过几种办法仍不行就停下来说明原因；或者给一个专门的工具，比如 `report_blocked`，让「做不到」也是一次正常的工具调用。Claude Code 的 `/goal` 在判定这一侧留了同样的口子：每轮结束由一个小模型判定条件，结论有三种，还没满足、已经满足、不可能满足，判了不可能就清掉目标，记一条失败。

试过的路别丢。失败的尝试留在上下文里，压缩时至少保留一行「试过什么、为什么不行」，否则它会把走过的路再走一遍（[第 5 题](./05-long-context.md)第三节）。检测到循环以后重开上下文，带过去的也是这几行。

## 六、几个 Agent 之间转圈

字节国际化广告那场二面在问死循环之前，先连着问了子 Agent 能不能无限创建、能不能再创建自己的子 Agent、允许的话怎么防无限递归，然后是一句：这是你的 Harness 应该处理的逻辑，为什么要交给根 Agent 判断？

按这句话，能不能再派、还能派几层，该由运行时的代码决定。Claude Code 的子 Agent 默认最多嵌到主对话下面第三层，到了深度上限，除了 fork 出来的以外，子 Agent 手里就没有派生工具了，只能自己把活干完，交回一份总结。

样本里问到三种结构。

第一种是来回踢皮球。药明康德一场 AI 数据方向二面问：Select group chat 里选错了执行者、来回踢皮球怎么解决，靠 prompt 还是别的手段？AutoGen 的 `SelectorGroupChat` 是这种结构：每一轮由模型根据对话历史和各个 Agent 的名字、描述，选下一个发言的。选择用的提示词可以改，文档另外给了三样代码上的手段：默认不连续选同一个 Agent；`selector_func` 用代码决定下一个是谁，返回 None 才回到模型去选；`candidate_func` 先把候选范围缩小。确定的转移写成代码，比如执行完必须交给评审，剩下的才让模型选。整个群聊再加终止条件，AutoGen 里消息条数、Token 用量、超时这些条件可以用与、或组合。

第二种是评审环。阿里 Token Foundry 一场二面问，Critic 判定不通过以后怎么做，怎么防止 Planner、Executor 和 Critic 之间反复循环？美团食杂零售的一场 AI 后端二面问，补充证据后仍然不支持结论怎么办，定向补证和重新执行有没有最大次数限制，为什么这样设？返工要有次数上限。每次打回要指出具体缺什么，重做的结果和上一次相同就不再送审。到了上限，把现有结论、没通过的原因和缺的证据一起交给人，标明未通过。「为什么这样设」可以拿数据答：看历史上第几轮返工以后通过率不再上升。LangChain 的 `RubricMiddleware` 是同一个结构：按评分标准自评、迭代，直到达标或者到最大迭代次数，文档例子里填的是 3。

第三种是各自没超，合起来超。三个子 Agent 各限 50 步，互相派活时谁都没超，合起来可以跑很久。[第 9 题](./09-harness-and-agent-loop.md)写过我九月那次多 Agent 实测：预算是 100 万 token 或 2 小时，结果累计用了 1.92 亿 token，预算只写在题面里，主 Agent 和三个子 Agent 各自只看到自己那一份。步数、时间和钱要有一份全树共用的，由运行时统一累计；派活之前带上祖先链，查有没有绕回去（[第 3 题](./03-multi-agent.md)第二节、第五节）。

按 OpenAI Agents SDK 文档对循环的描述，模型要求交接（handoff）时更新当前 Agent，再跑下一圈，轮数上限数的是这同一个循环，两个 Agent 来回交接也会被它截住。中兴一场软开一面问多智能体调度系统怎么避免多个 Agent 陷入循环，可以按上面三种结构分别答。

## 七、面试怎么答

**两分钟主线**

1. 先分清正常的循环和死循环。Agent 本来就靠循环干活，死循环是步数在涨、任务状态没有往前走。样子有五种：原地重复、几步一个来回、失败后死磕、只想不做、Agent 之间互相委派。
2. 终止条件分五类：模型不再调工具，外部验收通过，硬上限（步数、时间、金额、单个工具次数），检测到没有进展，人工中断。框架默认值差得很远，OpenAI Agents SDK 默认 10 轮，LangGraph 现在默认一万个超步出头，Claude Agent SDK 默认不限，上限要按正常任务的步数分布自己定。
3. 硬上限是保险丝，烧断时钱已经花了。没到上限就在重复，靠检测：工具名、参数、结果做指纹，窗口内同一指纹出现几次就报警；再看工作区有没有回到出现过的状态；只输出文字不动手的，数连续几轮没有状态变化。合理的重复和死循环的区别是有没有净进展。
4. 检测到以后分级处置：先把重复的事实写成一条消息提醒模型，再犯就封住那个工具或结束这一轮，然后带着「试过什么、为什么不行」换一个干净的上下文，最后交给人。快到上限时提前收尾，交出做到哪、试过什么、当前状态和还差什么。
5. 回头修原因：报错里写清哪里不对、已经失败几次，空结果带说明，给模型一个「做不到」的出口，压缩时别丢掉试过的路。
6. 多个 Agent 时，能派几层由运行时管，评审环设返工上限，步数和预算全树共用一份。

**准备自己的项目**

带一条你亲手查过的转圈轨迹，讲清楚四件事：它从第几步开始重复，重复的是什么；当时的上限是多少，怎么定的；是你看日志发现的，还是检测规则报出来的；最后改了哪里，是加了检测、改了工具的报错，还是补了一个出口。再准备一个数：正常任务的步数分布，被问「为什么是这个量级」时能答上来。没做过检测的，如实讲当时只有步数上限、撞上以后发生了什么，再讲现在会怎么补。

**容易答错的地方**

- 只答「设一个最大步数」，说不出没到上限时怎么发现。
- 把框架的默认上限当成保护，说不出自己项目里设的是多少、为什么。
- 指纹只比工具名，批量处理不同文件也被当成循环；或者不带结果，改完代码重跑测试也被拦。
- 说「模型自己会停」，或者只在提示词里写一句不要重复，没有代码层的手段。
- 撞了上限只回一句未完成，没有交出试过什么和当前状态。
- 多 Agent 时每个 Agent 各设各的上限，没有全树共用的预算。

<details>
<summary>📱 <b>点击展开本题「一图速记卡」</b>（适合存手机考前速览，全部卡片见 <a href="../cheatsheets/README.md">速记卡合集</a>）</summary>

![Agent 高频题 28 面试答法速记卡](../cheatsheets/28-loop-prevention-cheatsheet.jpg)

</details>

## 出处

> 📊 **开源样本表**：本题复核整理的 **28 条**面经命中记录（含发帖日期、标题、牛客原帖链接、脱敏作者哈希与问法分类）已开源，见 [`data/hits/28-loop-prevention.csv`](../data/hits/28-loop-prevention.csv)。

面经按发帖人记述转述。原题单和本次复核的样本范围、收录条件有差别。

- 怎么防死循环：[B 站 AI 应用 Agent 开发一面](https://www.nowcoder.com/feed/main/detail/0df78025653d492d86cc7b7273c2a0c2) · [B 站测开一面](https://www.nowcoder.com/feed/main/detail/44d088a151964a17bf46d7b776313253) · [名创优品 Agent 开发实习一面](https://www.nowcoder.com/feed/main/detail/f844a4ac20be44bc9b3f756bd0ebb84c) · [百度后端一面（海外 AI 产品）](https://www.nowcoder.com/feed/main/detail/e85010df058348e7bf91fcc2172e0cd8) · [抖音电商后端一面](https://www.nowcoder.com/discuss/925065999378829312) · [阿里 Token Foundry 三面](https://www.nowcoder.com/feed/main/detail/bfd43b5c66784add8fbf5893c164697a) · [百度后端开发一面（09-23）](https://www.nowcoder.com/discuss/932313667943616512) · [字节国际化广告后端实习一二面](https://www.nowcoder.com/discuss/933056720308305920) · [阿里云一面](https://www.nowcoder.com/feed/main/detail/ceade00d742046d0bef6bee7fe7a7aad) · [网易 Agent 开发一面](https://www.nowcoder.com/feed/main/detail/bad72b1323274ad5b172039f48bfa4b1)。
- 终止条件和上限：[京东后端一面](https://www.nowcoder.com/discuss/921407941951922176) · [快手 AI 全栈一面](https://www.nowcoder.com/feed/main/detail/a30242712e8d456c839ff4223470f491) · [快手电商后端实习一面](https://www.nowcoder.com/feed/main/detail/78fc3b815b4a4b3bb27d642fb53da16b) · [科大讯飞 Agent 研发工程师（Harness 方向）](https://www.nowcoder.com/feed/main/detail/671d2fa1d7c04322837ee1f5788dd69d) · [美团 AI 后端二面](https://www.nowcoder.com/discuss/929087871779110912) · [千问 AI 研发一面](https://www.nowcoder.com/feed/main/detail/ebf0ec03e5ee4fa8a140cc8d247b1e20) · [字节剪映前端一面](https://www.nowcoder.com/feed/main/detail/ffe074f01683402fb85c324430f2877d) · [中兴未来领军计划 AI 算法一面](https://www.nowcoder.com/discuss/932316204088180736) · [美团 AI 后端一二面（食杂零售）](https://www.nowcoder.com/feed/main/detail/0fade3c42efb40e5ae3ca0dcfd3d4dfa) · [网易 Agent 开发一面](https://www.nowcoder.com/feed/main/detail/bad72b1323274ad5b172039f48bfa4b1)。
- 没到上限就在重复或空转：[B 站测开一面](https://www.nowcoder.com/feed/main/detail/44d088a151964a17bf46d7b776313253) · [欢乐互娱前端实习一面](https://www.nowcoder.com/feed/main/detail/359a1961cc6c4510864a727cb0754825) · [阿里 Token Foundry 三面](https://www.nowcoder.com/feed/main/detail/bfd43b5c66784add8fbf5893c164697a) · [千问 AI 研发一面](https://www.nowcoder.com/feed/main/detail/ebf0ec03e5ee4fa8a140cc8d247b1e20) · [字节剪映前端一面](https://www.nowcoder.com/feed/main/detail/ffe074f01683402fb85c324430f2877d) · [字节国际化广告后端实习一二面](https://www.nowcoder.com/discuss/933056720308305920) · [快手支付测开一面](https://www.nowcoder.com/feed/main/detail/718295cf6bc04889b8eef533756d6188) · [字节业务中台 AI 全栈日常实习](https://www.nowcoder.com/feed/main/detail/6ac5ba31705a4b64a407b087f39d5447)。
- 子 Agent 和多 Agent 之间的循环：[中兴软开一面](https://www.nowcoder.com/feed/main/detail/0b39815babfb47108464ffabdf929eba) · [阿里 Token Foundry 二面](https://www.nowcoder.com/feed/main/detail/ed25d2f60ddc4436b0139a7c52e62a61) · [快手电商后端实习一面](https://www.nowcoder.com/feed/main/detail/78fc3b815b4a4b3bb27d642fb53da16b) · [药明康德 AI 数据方向二面](https://www.nowcoder.com/feed/main/detail/365904cd189149ffb52c36286ab23b37) · [字节国际化广告后端实习一二面](https://www.nowcoder.com/discuss/933056720308305920) · [美团 AI 后端一二面（食杂零售）](https://www.nowcoder.com/feed/main/detail/0fade3c42efb40e5ae3ca0dcfd3d4dfa)。
- 失败后反复重试：[百度广告投放大模型研发二面](https://www.nowcoder.com/discuss/920349833402011648) · [快手支付测开一面](https://www.nowcoder.com/feed/main/detail/718295cf6bc04889b8eef533756d6188) · [某大厂测开一二三面](https://www.nowcoder.com/feed/main/detail/7e8a226e2ecb42dc8a5fcd4c7659acbe) · [滴滴企业级算法实习一面](https://www.nowcoder.com/feed/main/detail/ea411234bf9f4e129eb5b8711861d6a3)。

外部资料按用途分组。默认值和源码常量是 2026-11-11 读到的，以后会变，引用前再看一眼。

- 回复为什么结束，服务端循环的上限和空回复。[Claude API：stop_reason](https://platform.claude.com/docs/en/build-with-claude/handling-stop-reasons)。
- 各家的上限和到线以后的行为。[LangGraph Graph API：Recursion limit](https://docs.langchain.com/oss/python/langgraph/graph-api#recursion-limit) · [LangGraph 控制流：循环和递归上限](https://docs.langchain.com/oss/python/langgraph/graph-api-control-flow) · [GRAPH_RECURSION_LIMIT 报错页](https://docs.langchain.com/oss/python/langgraph/errors/GRAPH_RECURSION_LIMIT) · [LangChain 内置中间件](https://docs.langchain.com/oss/python/langchain/middleware/built-in) · [OpenAI Agents SDK：Running agents](https://openai.github.io/openai-agents-python/running_agents/) · [OpenAI Agents SDK 源码 run_config.py](https://github.com/openai/openai-agents-python/blob/main/src/agents/run_config.py) · [Claude Agent SDK：How the agent loop works](https://code.claude.com/docs/en/agent-sdk/agent-loop)。
- 重复检测和检测以后的处置。[Gemini CLI loopDetectionService.ts](https://github.com/google-gemini/gemini-cli/blob/main/packages/core/src/services/loopDetectionService.ts) · [Gemini CLI client.ts](https://github.com/google-gemini/gemini-cli/blob/main/packages/core/src/core/client.ts) · [Claude Code 最佳实践](https://code.claude.com/docs/en/best-practices) · [Claude Code /goal](https://code.claude.com/docs/en/goal)。
- 多个 Agent。[Claude Code 子 Agent](https://code.claude.com/docs/en/sub-agents) · [AutoGen 终止条件](https://microsoft.github.io/autogen/stable/user-guide/agentchat-user-guide/tutorial/termination.html) · [AutoGen SelectorGroupChat](https://microsoft.github.io/autogen/stable/user-guide/agentchat-user-guide/selector-group-chat.html)。

---

**系列导航**
- **按题号顺序**：⬅️ 上一题：[27｜Function Calling 的原理：模型怎么决定调哪个工具](./27-function-calling.md) ｜ 🏠 [返回总目录](../README.md) ｜ ➡️ 下一题：[29｜从零设计一个 Agent：场景题按什么顺序答](./29-design-an-agent.md)
- **同模块（五、上线以后的工程与安全）**：⬅️ 同模块上一篇：[11｜工具调用失败、超时、参数出错怎么处理](./11-tool-call-failures.md) ｜ ➡️ 同模块下一篇：[16｜流式输出、延迟、并发：怎么流、慢在哪、并发怎么控](./16-streaming-latency-concurrency.md)
- **原文与讨论**：首发于 X（[@cxjwin](https://x.com/cxjwin)，2026-11-18）· [查看原帖与评论区](https://x.com/cxjwin/status/2122935605479063873)
