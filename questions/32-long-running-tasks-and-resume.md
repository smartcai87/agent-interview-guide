# Agent 高频题 32. 长程任务与断点续跑：挂了或等人审批，怎么安全续上

> [🏠 返回总目录](../README.md) ｜ [📋 完整题单](../00-question-bank.md) ｜ 模块：**五、上线以后的工程与安全** ｜ 新增题（2026-10-19 至 12-20 样本）：**19 位作者 / 23 场**

大疆 AI 全栈一面问：长任务状态持久化、支持断点恢复，进程重启时正在跑的任务怎么续上，恢复的粒度是整个会话还是单个 Agent 节点？阿里一面连着追了三句：你的恢复是图的恢复还是会话的恢复，中断恢复怎么保持记忆连续，如果流程要等用户、用户一小时甚至一天都不操作，怎么设计？

设想一个运维配置迁移 Agent：核对并更新 200 条微服务配置，全程约 30 分钟。前 120 条是常规超时参数，自动修改并跑健康检查；第 121 条涉及生产库连接池切换，属于高危变更，必须停下来等值班工程师审批；批完继续跑，走到第 145 条写配置中心时，执行容器被 OOM 重启。

只把聊天记录存进数据库，解决不了上面任何一个问题：进程重启后怎么知道第 145 条到底改没改，等第 121 条审批半天不能占着进程死等，审批回来参数变了怎么办，续跑时怎么既不重做前 120 条也不漏掉这一条。

这是 Agent 高频题系列第 32 题。本轮统计了 2026-10-19 至 2026-12-20 期间牛客 444 场一手面经（225 位作者，其中核心 Agent 与 AI 岗 284 场、149 位作者），逐场复核去重后命中 19 位作者、23 场面试。下表按独立作者数排序，一场面试可命中多个方向。

| 追问方向 | 作者 | 场次 | 面经里的典型问法（转述） |
|---|---:|---:|---|
| 断点续跑与重启状态恢复 | 13 | 14 | 进程重启、客户端超时重启或 Worker 假死时，保存哪些状态、按什么粒度安全续跑？ |
| 人工介入（HITL）与审核挂起 | 9 | 10 | 高风险操作怎么挂起等审批？等一小时或一天才确认、期间参数变了怎么办？ |
| Checkpoint 与状态持久化存储 | 7 | 7 | Checkpoint 里存哪些内容？运行态和持久化存储何时同步、表结构怎么设计？ |
| 长程任务理解与架构取舍 | 3 | 3 | 怎么理解长程任务？ReAct 是否还合适，什么时候要切规划与执行分离？ |

新版本发布时正在跑的循环怎么切、Anthropic 跨窗口长任务 Harness 见[第 9 题](./09-harness-and-agent-loop.md)第三、四节；LangGraph Checkpointer 与 `interrupt()` 恢复重跑坑见[第 10 题](./10-langgraph-and-langchain.md)第三节；工具超时、幂等键与副作用分级见[第 11 题](./11-tool-call-failures.md)第三、五节；ReAct 与 Plan-and-Execute 原理见[第 14 题](./14-react-and-plan-execute.md)。这篇讲跨框架的系统设计：长程任务拆哪几类状态、断了怎么安全续、等人审批怎么挂起与恢复。

## 一、长程任务「长」在哪，为什么和多 Agent 正交

小红书 PE 实习生一面第一题问「对长程任务的理解」。候选人答成了多 Agent，面试官直接纠正：业界对长程任务的普遍理解，是执行周期长、推理和工具调用轮次多、对断点恢复有强需求的任务；它和多 Agent 是正交概念，单 Agent 同样可以跑长程。

长程任务真正难的不是角色数量，而是跨过了三个边界：

- 跨连接与进程寿命：跑 30 分钟远超单次 HTTP 或 SSE 连接超时，中途随时遇到发版、缩容或 OOM。
- 跨上下文窗口：200 条配置的查询日志和报错很快塞满窗口，压缩稍不注意就会丢掉早期约束。
- 跨外部状态变更：前 120 条已写进线上配置中心，出错不能清空重来，必须知道外部世界停在哪一步。

单 Agent 配上外置进度表和持久化运行时，就能跑完这 200 条配置。拆多 Agent 看的是有没有需要上下文隔离的独立子目标（[第 3 题](./03-multi-agent.md)），不是看耗时。

OPPO Agent 一面接着问：对长程任务，ReAct 是否仍然合适，怎么判断什么时候要切规划与执行分离？纯 ReAct 每一步都要对着全部历史重定下一步，步数拉长后容易被局部报错带偏，也没法在开工前把第 121 条这种高危项先挑出来审。判断是否切换看三条信号：

1. 任务能拆成明确的子项清单或依赖图，比如 200 条配置的状态表，或字节一面问的 Task DAG（B、C、D 依赖 A 并行跑，E 依赖 B、C、D）。
2. 中途存在明确的验收门禁或审批节点，需要先出变更计划再分批执行。
3. 预计会跨多个上下文窗口，或者单步出错的修复成本高。

深度赋智二面问「长任务和大项目怎么做」，解法相同：把进度从对话记忆里拿出来，外置成结构化清单（如[第 9 题](./09-harness-and-agent-loop.md)讲过的 Anthropic 长任务 JSON 功能清单）并配阶段验收，单 Agent 先跑稳，再按需拆角色。

## 二、断点续跑要存哪四类状态，按什么粒度恢复

绿盟 AI 研发二面连问：断线恢复怎么做，Checkpoint 里分了哪些内容，运行时的 state 和 Redis 里的怎么同步，Redis 挂了怎么办？联影医疗二面问快照存关系库时表结构怎么定义；大疆一面和阿里一面分别问恢复粒度和记忆连续性。合起来要答清两件事：存什么、从哪一级续。

### 1. 要落盘的四类状态

| 状态类别 | 存什么 | 迁移 200 条配置的例子 | 常见存储方式 |
|---|---|---|---|
| 会话与推理记录 | 用户指令、模型消息、工具调用与返回 | 第 1 到 144 轮对话轨迹 | 追加日志（JSONL）或事件表 |
| 任务与步骤状态 | 任务总状态、游标、重试计数、输出引用 | 哪 120 条已改、第 121 条审批单号、第 145 条运行中 | 关系库（Postgres / SQLite）状态表 |
| 工作区与外部状态 | 文件快照、外部资源版本号、改前旧值 | 前 144 条在配置中心的新旧版本号 | 文件快照、Git 提交或外部对账 |
| 记忆连续性 | 压缩后的任务摘要、已确认约束、踩过的坑 | 「先灰度再生产」「第 88 条无权限跳过」 | 作为结构化字段写入 Checkpoint |

开源实现的分工很清楚。深度赋智二面面试官专门追问过 Codex 的 session 恢复：Codex CLI 把会话流追加写成 `~/.codex/sessions/` 下的 JSONL 文件，再在本地 SQLite 索引工作目录、标题和日志路径，恢复时逐行回放重建上下文。Claude Agent SDK 也默认落盘会话、凭 `session_id` 加 `resume` 续跑，但官方文档明确提醒：Session 只持久化对话历史，不持久化文件系统，要回滚文件改动必须另开 File Checkpointing。

关系库表结构可以按三张核心表回答（对应联影二面与上海游戏小厂的 SQLite 追问）：`runs` 主表记 `run_id`、状态、当前游标、租约字段（`lease_owner`、`lease_epoch`、`lease_expire_at`）和摘要引用；`step_executions` 步骤表记 `run_id`、`step_seq`、`tool_call_id`、`idempotency_key`、状态、输入哈希和输出引用（大结果放对象存储）；`approvals` 审批单表独立存冻结参数快照、状态、审批人和过期时间。

阿里一面问的「中断恢复如何保持记忆连续」，关键在第四类：上下文压缩后的摘要、用户约束和失败教训（[第 5 题](./05-long-context.md)）必须作为 Checkpoint 的独立字段一起落盘，不能留在进程内存里。

至于绿盟二面问的「运行时与持久化同步、Redis 挂了怎么办」，核心是别把纯内存缓存当唯一事实源：Redis 只做 SSE 缓冲或热读缓存，主状态落事务型关系库（Postgres 或开启 WAL 模式的 SQLite）。写入时机按容错权衡：LangGraph 的 Checkpointer 提供三档 `durability` 模式，`"exit"` 只在结束或中断时落盘（最快但不抗中途崩进程），`"async"` 下一步执行时异步刷盘（崩溃有丢最近一步的窗口），`"sync"` 进入下一步前同步落盘（最稳但每步多一次写库延迟）。有线上副作用的长程任务默认选同步落盘。

### 2. 三种恢复粒度

回答大疆一面「恢复粒度是整个会话还是单个 Agent 节点」与阿里一面「图的恢复还是会话的恢复」，按由粗到细分三层：

- **会话级（Session-level）**：重放完整对话日志，发一条继续指令由模型自己判断做到哪步（如 Codex CLI 与 Claude Agent SDK 的 `resume`）。实现轻、不绑框架，但崩在工具中途时模型容易误判上一步是否完成。
- **节点 / 超步级（Node / Super-step-level）**：每个编排节点或超步边界写检查点，重启直接跳过已提交节点（如 LangGraph 的 `thread_id` + Checkpointer）。对于字节一面问的 Task DAG（B、C、D 并行跑，D 崩了怎么恢复），LangGraph 会在同超步里把已成功的 B、C 输出先记入 `checkpoint_writes`（pending writes），恢复时只重跑 D，不重跑 B 和 C；代价是单节点内部有多个操作时，恢复仍会从节点开头重跑（[第 10 题](./10-langgraph-and-langchain.md)第三节）。
- **动作 / 工具级（Activity / Tool-level）**：每次外部调用或批量循环进度单独记账。Temporal 把模型调用和工具执行封装成 Activity，已完成的结果写进 Event History，重放 Workflow 时直接复用不再重调；长耗时 Activity 还能在心跳里携带进度详情（Heartbeat Details），比如记下「已改完第 144 条」，重试直接从第 145 条起步。

![四类状态与恢复粒度](../assets/images/32-long-running-tasks-and-resume-fig1.jpg)

## 三、挂了以后怎么安全续跑：不重做、不漏做、不双跑

状态存下来只是前半截，线上故障常见有三种情况。

### 1. 客户端超时重启或 SSE 断连，服务端还在跑

科大讯飞 Agent 一面问：任务已提交、服务端正在跑，客户端超时重启了，存哪些状态、怎么恢复？大疆一面和科大讯飞二面问：SSE 推一半断连，后台任务怎么继续、半截结果刷新还能不能看到？

解法是把任务生命周期和前端连接彻底拆开：

1. 客户端提交时带确定的 `idempotency_key`。商汤二面问「创建请求超时、服务端可能已建好但响应没收到怎么确认」，靠的就是用同一个键查询或重发，服务端凭唯一索引返回已有 `run_id`，不建重复任务。
2. 服务端落库并异步启动任务，立刻返回 `run_id`；SSE 只是可随时重连的订阅通道，绝不在 HTTP 协程里同步跑 Agent Loop。
3. 增量文本和步骤事件先按递增 `event_seq` 写进事件表或消息流，再推给在线 SSE。前端刷新重连时带上 `run_id` 和 `last_event_seq`，服务端先补发漏掉的历史片段，再接实时流。

### 2. 第 145 条执行到一半进程崩了

写检查点和改配置中心跨着两个系统，不可能包在同一个事务里。第 145 条刚写入配置中心、还没来得及把步骤表改成 `DONE` 就 OOM，重启后会看到它仍停在 `RUNNING`。

所以任何持久化执行引擎默认都只能保证「至少一次（at-least-once）」。OpenAI Agents SDK 文档也明确提示：就算审批通过了，进程在外部副作用完成后、状态落盘前崩溃，按旧快照恢复仍会再调一次。要做到效果上只改一次（effectively-once），执行协议走四步：

1. **先记意图再动手**：调第 145 条前，先在 `step_executions` 写入 `RUNNING` 记录和确定幂等键（如 `f"{run_id}:{step_seq}:cfg-145"`）。
2. **带幂等键调外部接口**：对方支持幂等键就透传；不支持就先查后写（先读第 145 条当前版本号和值，已达目标态直接判成功）。
3. **写回终态**：拿到外部新版本号后改状态为 `DONE` 并推进游标。
4. **重启对账**：恢复进程扫到卡在 `RUNNING` 的记录，先按幂等键或外部资源版本对账，已生效就补录 `DONE`，未生效再重试。

### 3. Worker 假死但租约还在续约，怎么防双跑

虾皮后端一面连问了三个经典分布式坑：Worker 认领任务后怎么保持联系，租约还在续约但 Worker 实际宕机或卡死怎么处理，怎么区分 Worker 是卡死了还是在跑一个慢工具？

最常见的坑是起一个独立后台线程每 10 秒给 Redis 锁续期：真正干活的业务协程死锁了，后台线程照样把租约续得常绿，主调度器永远发现不了。拆三步解决：

- **心跳绑定业务进展**：不搞空心跳线程，改由执行循环每改完 1 条配置或收到工具进度通知时主动上报心跳。Temporal 的 Activity Heartbeat 就是这套思路：一旦超过 Heartbeat Timeout 没收到新心跳，服务端不等 Start-To-Close Timeout 到期就直接判这次尝试失败并重试，新 Worker 读上次心跳进度接着干。
- **双超时加进度信号区分「慢」和「死」**：把单步硬超时（`run_timeout` / `Start-To-Close`）和无进展超时（`idle_timeout` / `Heartbeat Timeout`）分开配（[第 11 题](./11-tool-call-failures.md)第三节）。只要工具持续吐出进度就刷新无进展计时器；没进度或撞硬上限就触发回收。
- **用栅栏令牌（Fencing Token）防双跑**：调度器回收重派时，先在数据库里用 CAS 原子递增 `lease_epoch` 并换绑新 Worker，同时发信号停旧容器、撤销临时凭证；下游写操作和状态回写统一校验 `lease_epoch` 必须等于当前值。就算旧 Worker 从 GC 停顿或网络分区里醒过来，带着旧版本号的写入也会被直接拒掉。

![安全续跑与防双跑](../assets/images/32-long-running-tasks-and-resume-fig2.jpg)

### 4. 三种方案怎么选

| 方案 | 持久化与恢复机制 | 优势 | 代价与限制 | 适用场景 |
|---|---|---|---|---|
| 自研状态机（SQLite / Postgres） | 业务表记录 `runs`、`step_executions` 与事件流 | 表结构透明，好查 200 条配置这类业务明细，无框架绑定 | 租约回收、并行容错、定时唤醒都要自己写 | 垂直业务流水线、单机 CLI、强可控需求团队 |
| LangGraph Checkpointer | 超步边界写快照，并行写 `checkpoint_writes`，三档 `durability` + `interrupt()` | 贴合图编排和对话线程，自带并行部分失败恢复和中断原语 | 恢复时中断节点从开头重跑，节点内副作用要自己幂等 | 已有图式编排、混合固定流程与自主循环的中长任务 |
| Temporal（Workflow + Activity） | Event History 确定性重放，已完成 Activity 直接复用历史结果 | 工业级跨天持久执行，原生带 Heartbeat、持久定时器和 Signal 唤醒 | 维护独立集群，Workflow 代码须严格确定性，接入重 | 金融、运维变更等跨系统强一致长流程 |

选型按规模来：中小规模或单机先把关系库状态机写清；已在用 LangGraph 的直接把 `PostgresSaver` 配 `durability="sync"` 用透，避开节点重跑坑；真正跨天、跨多微服务、失败即资损的编排，再把主流程放进 Temporal，把模型和工具调用封成 Activity。

## 四、人工介入（HITL）：第 121 条等审批时，怎么挂起和恢复

### 1. 挂起必须释放进程，不能在内存里死等

第 121 条连接池切换，值班工程师可能两小时甚至一天后才批（阿里一面原问）。绝不能让进程或协程在内存里 `await` 干等：并发上来会打满连接和内存，中途发版重启还会丢现场。主流方案都是「序列化落库、释放进程、等外部事件唤醒」：

- **OpenAI Agents SDK**：工具标 `needs_approval=True`（或动态函数），命中后暂停返回 `interruptions` 与 `RunState`；用 `state.to_json()` 存库释放进程，审批回来再 `RunState.from_json()`，调 `state.approve(...)` 或 `state.reject(...)` 续跑。
- **Claude Agent SDK**：短等待可用 `canUseTool` 回调；但官方文档明确提醒，如果等待时间可能超过进程合理存活期，应注册 `PreToolUse` 钩子返回 `defer` 让进程退出，审批回来再凭 `session_id` 恢复。
- **LangGraph 与 Temporal**：前者用 `interrupt(payload)` 落检查点退出、恢复时传 `Command(resume=...)`；后者用 `wait_condition` 等外部 Signal，等待期间零计算占用，且可挂抗重启的持久定时器。

### 2. 审批挂起与恢复最容易踩的四个坑

**坑一：等审批期间，参数或线上状态变了。** 科大讯飞二面直接问：用户确认了一组变更参数，等待执行期间参数又被更新了，怎么保证真正执行的是已确认版本？解法是**冻结不可变快照加执行期二次校验**。挂起时把工具名、规范化参数和当时查到的线上资源版本号（如 `version=17`）一起算哈希，完整快照留在服务端 `approvals` 表里，只给前端展示详情和不透明的 `approval_id`。OpenAI Agents SDK 文档专门警告：`RunState.from_json()` 不校验提交者身份，绝不能把完整快照交给前端回传，也不能接收前端传回的替换参数；服务端必须自己鉴权、核对权限并取出服务端快照。真正执行前再查一次线上版本号（[第 11 题](./11-tool-call-failures.md)第五节），如果第 121 条已经被人改成 `version=18`，立刻中止并重新发审批，绝不覆盖新配置。

**坑二：连点批准或多人同时批准导致双执行。** 在 `approvals` 表做原子状态流转：条件更新仅当状态为 `PENDING` 且未过期时置为 `CONSUMED`，检查影响行数等于 1 才触发恢复。OpenAI Agents SDK 文档强调的也是同一条：必须靠存储层的原子变更防止并发重放。

**坑三：用户确认后，由代码直接执行还是回给大模型。** 这是美团一面第 10 问的原题。答法分两段：**被确认的高危动作本身，必须由后台代码拿着冻结参数直接执行**，绝不能告诉模型「用户同意了」让它重新生成一遍参数；执行完再把结果（成功、报错或用户拒绝原因）写成 `tool_result` 塞回上下文，让模型决定第 122 到 200 条怎么继续。

**坑四：一直没人批，或者中途点取消。** 每个审批单必须配持久 TTL，到期自动转 `EXPIRED` 通知发起人并释放资源。科大讯飞二面追问「用户点取消时，一个有副作用的工具正在执行怎么办」：立刻把任务标为 `CANCELLING`、停止派发后续步骤，并对在途工具发取消信号；已经发出且撤不回的写操作，等它拿到终态后按对账结果决定是否跑补偿或回滚，不假装没发生。

![审批挂起与恢复](../assets/images/32-long-running-tasks-and-resume-fig3.jpg)

### 3. 什么时候给人审，什么时候自己跑

字节一面提到，不希望出一点错就全丢给用户审批，尽量让 Agent 自发恢复；小红书应用安全二面问怎么划分 AI 和人工的边界。200 条配置条条弹审批，工程师很快会麻木连点同意。边界看**影响面**和**可逆性**：只读查询与瞬时故障自动恢复，低风险可回滚的批量改动（前 120 条）自动执行，不可逆或高危变更（第 121 条）以及自动恢复连续失败时才挂起给人。

快手 Agent 开发二面追问：没有人工审核的自动执行场景，怎么控错误率和影响范围，验证、回滚、限额与监控怎么设计？靠四道护栏：

1. **验证前置加后置**：写前跑 Schema 校验、业务规则检查或 dry-run；写完一条立刻跑健康探针，不信模型口头汇报。
2. **限额与租户隔离**：限制单次最大变更条数、并发度、总时长与预算；多租户下按租户做队列调度和配额隔离（对应科大讯飞二面追问）。
3. **小批灰度加熔断**：先改 5 条观察错误率与延迟，超阈值自动暂停整批任务转人工。
4. **改前快照自动回滚**：每条修改前先存旧值快照，探针失败自动回退，再把现场和报错交出来。

## 五、面试怎么答

**两分钟主线**

1. 先定性：长程任务的核心是执行周期长、轮次多、跨连接与进程寿命且强依赖断点续跑，和多 Agent 正交，单 Agent 也能跑长程。任务有明确清单、依赖图或中途审批验收点时，应从纯 ReAct 切到规划与执行分离。
2. 讲清存什么和恢复粒度：断点续跑要存四类状态，会话记录、任务与步骤状态、工作区与外部状态快照、压缩后的记忆摘要；恢复分会话级、节点或超步级、动作或工具级。主存储用事务型关系库，不把纯内存 Redis 当唯一事实源。
3. 讲清三类故障续跑：前端断连靠任务与 SSE 解耦、创建幂等键和 `last_event_seq` 追赶；进程崩溃靠先记意图、幂等键与重启对账，做到效果上恰好一次；Worker 假死靠心跳绑定业务进展、双超时和 CAS 递增 `lease_epoch` 栅栏令牌防双跑。
4. 按场景选框架：中小规模或单机优先自研关系库状态机；图编排配并行部分失败恢复用 LangGraph Checkpointer，注意节点重跑坑；跨天强一致编排再上 Temporal，用 Event History 重放和 Signal 唤醒。
5. 讲清 HITL 审批挂起：绝不在进程内存里阻塞死等，必须序列化落库、释放进程、等外部事件唤醒。审批单冻结参数哈希和资源版本号，服务端鉴权加原子消费防重放，确认后由后台代码直接执行再把结果回填模型，同时配过期时间与在途取消对账。
6. 讲清无人自动执行边界：按影响面和可逆性分级，别把所有异常抛给人审；无人自动执行配四道护栏，前置后置验证、限额与租户隔离、小批灰度加熔断、改前快照自动回滚。

**准备自己的项目**

挑一个你做过的最长 Agent 任务，理顺四件事：正常跑多久、分几步，状态和检查点落哪几张表；工具调用中途进程崩了，现在会不会重做或漏做；高危步骤等审批时进程怎么处理、参数怎么防篡改；还没做完的环节如实说明，再讲上线跑长任务前最先补哪两项以及理由。

**容易答错的地方**

- 把长程任务等同于多 Agent，或者以为加个最大步数就能跑长程。
- 以为存下聊天记录或丢进 Redis 就是断点续跑，漏掉步骤游标、外部副作用和压缩摘要。
- 用独立后台线程给锁续租约，业务假死时租约常绿，或重派时没校验版本号导致双跑写脏。
- 在进程内存里阻塞等审批、把完整审批快照交给前端回传，或确认后让模型重新生成高危参数。
- 以为审批通过或写了 Checkpoint 就等于恰好执行一次，没做崩溃窗口后的幂等对账。
- 滥用人工介入把所有异常都弹给用户，或无人自动执行时缺少改前快照回滚与批量限额。

<details>
<summary>📱 <b>点击展开本题「一图速记卡」</b>（适合存手机考前速览，全部卡片见 <a href="../cheatsheets/README.md">速记卡合集</a>）</summary>

![Agent 高频题 32 面试答法速记卡](../cheatsheets/32-long-running-tasks-and-resume-cheatsheet.jpg)

</details>

## 出处

> 📊 **开源样本表**：本题复核整理的 **23 条**面经命中记录（含发帖日期、标题、牛客原帖链接、脱敏作者哈希与问法分类）已开源，见 [`data/hits/32-long-running-tasks-and-resume.csv`](../data/hits/32-long-running-tasks-and-resume.csv)。

面经按发帖人记述转述，样本范围为 2026-10-19 至 2026-12-20 牛客 444 场一手面经，逐场复核去重后计入 23 场、19 位作者。

- 断点续跑与重启状态恢复：[字节 Agent 日常一面](https://www.nowcoder.com/feed/main/detail/0ee160a2d38f4b5daaf1965cf975a8f0) · [联影医疗软件开发一二面](https://www.nowcoder.com/feed/main/detail/1060c625e42643b7bfcd17bde34e1e66) · [阿里一面](https://www.nowcoder.com/feed/main/detail/6b1e1f5809134975a7febbe76b756f5e) · [美团一面](https://www.nowcoder.com/feed/main/detail/6c551a197dcc4a6e95f5f01c62680744) · [科大讯飞 Harness 一面](https://www.nowcoder.com/feed/main/detail/b60a64c3934545c8aa7b7033ea9372a6) · [商汤 AI 开发 SCG 二面](https://www.nowcoder.com/discuss/948271943319384064) · [深度赋智（DeepWisdom）Agent 算法 / 开发二面](https://www.nowcoder.com/discuss/948319558106968064) · [科大讯飞 Agent 一面](https://www.nowcoder.com/feed/main/detail/c325a58591c44b42919f2a4984ed12b8) · [绿盟 AI 研发一二面](https://www.nowcoder.com/feed/main/detail/02005c06ed934bd293e40eda31517b4b) · [科大讯飞二面](https://www.nowcoder.com/feed/main/detail/f42d0f8b3a264cb98bd07e55dc1a9e78) · [大疆 AI 全栈开发一面](https://www.nowcoder.com/feed/main/detail/3f358c64eb5a4daaab07071e14a91bf1) · [上海游戏小厂面试](https://www.nowcoder.com/feed/main/detail/d9b8497a80cb472d99774cac03397f5e) · [虾皮后端研发一面](https://www.nowcoder.com/feed/main/detail/5ed0dc9f541445a28a0ff4d31849d737) · [蛮啾 Java 一面](https://www.nowcoder.com/feed/main/detail/84b94ddc00da482f839c4235b5566d8f)。
- 人工介入（HITL）与审核挂起：[小红书一面](https://www.nowcoder.com/feed/main/detail/bab2ccabb366403492901c712278329e) · [阿里一面](https://www.nowcoder.com/feed/main/detail/6b1e1f5809134975a7febbe76b756f5e) · [美团一面](https://www.nowcoder.com/feed/main/detail/6c551a197dcc4a6e95f5f01c62680744) · [百度一面](https://www.nowcoder.com/feed/main/detail/46a85de026a844789ea1dc6af159588c) · [网易云音乐全栈二面](https://www.nowcoder.com/feed/main/detail/60de6801d0ff4faf9d5a0fb773e16c46) · [快手 Agent 开发二面](https://www.nowcoder.com/discuss/944882264687534080) · [康冠科技 Android 应用开发面经](https://www.nowcoder.com/feed/main/detail/74991dd50bd14a0999470457b84a9cac) · [科大讯飞二面](https://www.nowcoder.com/feed/main/detail/f42d0f8b3a264cb98bd07e55dc1a9e78) · [上海游戏小厂面试](https://www.nowcoder.com/feed/main/detail/d9b8497a80cb472d99774cac03397f5e) · [小红书 IT 应用安全实习生一二面](https://www.nowcoder.com/feed/main/detail/4262490943df4945a70e2e7534baa727)。
- Checkpoint 与状态持久化存储：[字节 Agent 日常一面](https://www.nowcoder.com/feed/main/detail/0ee160a2d38f4b5daaf1965cf975a8f0) · [联影医疗软件开发一二面](https://www.nowcoder.com/feed/main/detail/1060c625e42643b7bfcd17bde34e1e66) · [深度赋智（DeepWisdom）Agent 算法 / 开发二面](https://www.nowcoder.com/discuss/948319558106968064) · [绿盟 AI 研发一二面](https://www.nowcoder.com/feed/main/detail/02005c06ed934bd293e40eda31517b4b) · [大疆 AI 全栈开发一面](https://www.nowcoder.com/feed/main/detail/3f358c64eb5a4daaab07071e14a91bf1) · [上海游戏小厂面试](https://www.nowcoder.com/feed/main/detail/d9b8497a80cb472d99774cac03397f5e) · [苏州博世 AI 工程师学员面试](https://www.nowcoder.com/discuss/961947793298419712)。
- 长程任务理解与架构取舍：[OPPO Agent 一面](https://www.nowcoder.com/feed/main/detail/1bee89abbd3d4e3fbf0fe535f0a8ff91) · [深度赋智（DeepWisdom）Agent 算法 / 开发二面](https://www.nowcoder.com/discuss/948319558106968064) · [小红书 PE 工程师实习生一面](https://www.nowcoder.com/feed/main/detail/e487c15772684c56b2debec8cd2f33c8)。

外部资料按用途分组，以下文档均为 2026-12-20 核对版本。

- LangGraph 持久化、`durability` 三档模式、并行 `checkpoint_writes` 与 `interrupt()` 恢复。[LangGraph Persistence](https://docs.langchain.com/oss/python/langgraph/persistence) · [LangGraph Checkpointers](https://docs.langchain.com/oss/python/langgraph/checkpointers) · [LangGraph Interrupts](https://docs.langchain.com/oss/python/langgraph/interrupts) · [LangGraph Fault tolerance](https://docs.langchain.com/oss/python/langgraph/fault-tolerance)。
- Temporal 持久执行、Activity Heartbeat 故障检测与 Signal 唤醒。[Understanding Temporal](https://docs.temporal.io/evaluate/understanding-temporal) · [Detecting Activity failures](https://docs.temporal.io/encyclopedia/detecting-activity-failures) · [Workflow message passing (Python SDK)](https://docs.temporal.io/develop/python/workflows/message-passing) · [Temporal AI Cookbook](https://docs.temporal.io/ai/cookbook)。
- OpenAI Agents SDK 人工审批、`RunState` 服务端存储安全与崩溃恢复、以及 `SQLiteSession`。[OpenAI Agents SDK：Human-in-the-loop](https://openai.github.io/openai-agents-python/human_in_the_loop/) · [OpenAI Agents SDK：Sessions](https://openai.github.io/openai-agents-python/sessions/)。
- Claude Agent SDK 会话恢复、文件检查点、`canUseTool` 与 `PreToolUse` `defer` 长等待挂起。[Claude Agent SDK：Work with sessions](https://code.claude.com/docs/en/agent-sdk/sessions) · [Claude Agent SDK：File checkpointing](https://code.claude.com/docs/en/agent-sdk/file-checkpointing) · [Claude Agent SDK：Handle approvals and user input](https://code.claude.com/docs/en/agent-sdk/user-input) · [Claude Agent SDK：Permissions](https://code.claude.com/docs/en/agent-sdk/permissions)。
- 长程 Agent 进度外置与 Codex CLI 会话恢复参考。[Effective harnesses for long-running agents（Anthropic）](https://www.anthropic.com/engineering/effective-harnesses-for-long-running-agents) · [Codex CLI Reference](https://developers.openai.com/codex/cli/reference)。

---

**系列导航**
- **按题号顺序**：⬅️ 上一题：[31｜SDD 规格驱动开发：先立可验收契约，再让 AI 写代码](./31-spec-driven-development.md) ｜ 🏠 [返回总目录](../README.md) ｜ ➡️ 下一题：[33｜Java 和 Go 做 Agent：Spring AI、Eino 与 Agent SDK 怎么选](./33-java-go-agent-frameworks.md)
- **同模块（五、上线以后的工程与安全）**：⬅️ 同模块上一篇：[28｜死循环怎么防：没到步数上限，怎么发现它在转圈](./28-loop-prevention.md) ｜ ➡️ 同模块下一篇：[16｜流式输出、延迟、并发：怎么流、慢在哪、并发怎么控](./16-streaming-latency-concurrency.md)
- **原文与讨论**：首发于 X（[@cxjwin](https://x.com/cxjwin)，2026-12-23）· [查看原帖与评论区](https://x.com/cxjwin/status/2135533864517034049)
