# Agent 高频题 30. 主流 Harness 底层差异：同样的循环，各家到底改了哪几层

> [🏠 返回总目录](../README.md) ｜ [📋 完整题单](../00-question-bank.md) ｜ 模块：**八、综合实战与系统设计** ｜ 新增题（2026-10-19 至 12-20 样本）：**28 位作者 / 41 场**

蚂蚁一场 Agent 日常一面点名四家：Claude Code、Codex、DeepSeek Harness（dsh）和 Pi 在元工具设计上有什么不同，具体讲 `read`、`edit`、`bash` 怎么实现？接着连追三句：读 10 MB 文件上下文爆了怎么办，用户和 Agent 同时改一份文件怎么防覆写，`bash` 怎么适配不同操作系统。深度赋智二面问 Codex 的 `apply_patch` 和普通 `edit` 差在哪、会话怎么用 JSONL 配 SQLite 恢复；腾讯 WXG 一面横向比较 Claude Code 和 Codex 的分层记忆；CVTE 一面追问 Hermes 自动归纳 Skill 和记忆的机制，为什么适合个人通用助手，却不能直接照搬进垂直业务。

设想一个具体任务：给一个中大型服务的订单模块修并发 bug，先查一份 10 MB 的运行日志，读三个源码文件，改两处逻辑，再跑测试验证。把这同一个任务放进不同 Harness，最外层的循环差不多，底下的元工具、压缩落盘、沙箱协议却分叉得很厉害。如果再把场景从「一次性改仓库」换成「接进飞书或 Telegram、24 小时在线的个人助手」，OpenClaw 和 Hermes 又会多出一整层网关和调度。

AI Coding 怎么用[第 2 题](./02-ai-coding.md)讲过，Harness、Agent Loop 和 Runtime 的定义[第 9 题](./09-harness-and-agent-loop.md)讲过，这篇直接拆各家底座的源码和文档差异。这是 Agent 高频题系列新增的第 30 题。在 2026-10-19 至 12-20 的 444 场一手牛客面经（225 位作者，其中核心 Agent 与 AI 岗 284 场、149 位作者）里，有 28 位作者在 41 场面试中直接深挖主流 Harness 的底层实现或横向选型。下表按作者数排序，一场面试可命中多个方向。

| 追问方向 | 作者 | 场次 | 面经里的典型问法（转述） |
|---|---:|---:|---|
| Claude Code 与 Codex 底层机制 | 13 | 19 | `apply_patch` 和普通 `edit` 有什么区别？Hook 和 `CLAUDE.md` 有什么不同？记忆怎么分层落盘？ |
| OpenClaw 与 Pi 等新 Harness 设计 | 12 | 20 | 为什么选 Pi 而不是重框架？OpenClaw 早期为什么不直接支持 MCP？多渠道下 `queue` 和 `steer` 怎么实现？ |
| DeepSeek Harness 源码与对比 | 8 | 10 | DeepSeek Harness 的「一切皆插件」底层怎么实现？和 Pi、Claude Code 的差异在哪？ |
| 主流 Harness 横向选型与迁移 | 6 | 8 | Pi、Hermes、Codex、OpenClaw 怎么横向比？从 LangGraph 迁移或改造成垂直业务要动哪几层？ |

## 一、先画总地图：六家各自押了什么

埃迪希二面问 Pi、Hermes、Codex、OpenClaw 怎么横向比；字节一面二面和蚂蚁一面都问过 DeepSeek Harness 和 Pi 的设计差异。先按定位分三组，再摆四个硬维度，比背功能清单清楚。

| Harness | 定位与形态 | 核心工具风格 | 扩展与架构哲学 | 会话与记忆落盘 |
|---|---|---|---|---|
| Claude Code | 产品级 Coding CLI | `Read`、`Edit`、`Bash` 加原生 MCP | 开箱即用，生命周期 Hooks 做强制扩展 | `CLAUDE.md`、`MEMORY.md`、本地会话记录 |
| Codex CLI | 产品级 Coding CLI 与后台服务 | 多文件 `apply_patch` 加沙箱命令执行 | `app-server` 跑双向 JSON-RPC 统一服务多端 | `AGENTS.md`、JSONL 事件流配 SQLite 索引 |
| DeepSeek Harness | 开源模块化 Harness | 工具与文件系统全挂抽象契约 | 基于 Cordis「一切皆插件」，接口与实现分离 | 事件溯源会话（JSONL / SQLite） |
| Pi-Agent（pi-mono） | 极简终端 Harness 与 SDK | 默认只给 `read`、`write`、`edit`、`bash` | 反框架极简核，不内置 MCP 与沙箱，靠 TS 扩展 | JSONL 树状会话，支持任意节点分叉 |
| OpenClaw | 常驻个人通用平台 | 优先 CLI 加 Skill，后补 MCP 桥接与支持 | 单进程 Gateway 接多渠道，底层嵌 Pi SDK | 工作区 Markdown 配 SQLite / 向量检索 |
| Hermes Agent | 自我进化常驻通用 Agent | 终端、文件、浏览、MCP 等多类工具 | 多渠道 Gateway 加定时任务，自动归纳并更新 Skill | `MEMORY.md`、`USER.md` 配 SQLite 历史检索 |

第一组 Claude Code 和 Codex 是产品级底座，模型在后训练里就把自家工具格式吃进去了，默认能力全，但也绑定自家模型生态。

第二组 DeepSeek Harness 和 Pi 都在把功能往核心外拆，但拆法不同。Pi 押「极简核加扩展」：拆成 `pi-ai`（多模型协议归一）、`pi-agent-core`（状态循环）和四个基础工具，其余全靠 TypeScript 扩展。DeepSeek Harness 押「一切皆插件」（恒生二面直问过底层原理）：基于 Cordis 插件框架，把文件系统 `ctx.fs`、命令执行 `ctx.bash`、沙箱 `ctx.sandbox`、压缩、审批都抽成抽象接口，官方再配齐可替换的实现插件。前者轻、好改；后者边界严密，适合企业替换其中某一层而不动主干。

第三组 OpenClaw 和 Hermes 把形态从单次终端任务拉成常驻后台服务。OpenClaw 直接调 `createAgentSession()` 嵌入 Pi SDK 跑循环，自己专注多渠道网关、并发队列和记忆检索。

![三类底座分层](../assets/images/30-harness-internals-fig1.jpg)

## 二、元工具差异：`read`、`edit`、`apply_patch` 与 `bash`

回到修订单模块并发 bug 的例子，蚂蚁一面和深度赋智二面的追问全落在读、改、跑三个元工具的边界处理上。

**1. `read`：10 MB 日志怎么不撑爆上下文**

整份塞进上下文会立刻打满窗口，还可能撞到模型 API 的单条字符串硬上限。主流做法是在工具层写死截断加分页：Pi 的 `read` 默认按行数和字节数设双上限（如 2000 行或 50 KB），截断后附带提示（已展示第 X 到 Y 行、总行数 Z），引导模型带 `offset`/`limit` 分段读或改用搜索命令筛行。DeepSeek Harness 对超大工具结果则转为预览加本地落盘文件路径，模型需要细节时再定向回读。实际工程里还要补两条：先探测二进制文件直接拒读，再限制单行字符数，防止压缩成一行的文件绕过行数上限。

**2. `edit` vs `apply_patch`：两种改代码契约**

深度赋智二面问 `apply_patch` 和普通 `edit` 的区别，以及普通 `edit` 在同一文件里匹配到多个相同字符串怎么办。

- **精确字符串替换**（Claude Code `Edit`、Pi `edit`）：传 `file_path`、`old_string`、`new_string`。Claude Code 要求 `old_string` 逐字匹配且文件内唯一；命中多处就直接报错，逼模型多带几行上下文定位，除非显式传 `replace_all: true` 做批量替换。优点是任何模型都能写对，diff 干净。
- **结构化补丁**（Codex `apply_patch`）：模型按自定义补丁格式输出（`*** Begin Patch` / `*** Update File:` / `Add File:` / `Delete File:`，配 `@@` 上下文锚点与 `+`/`-` 行）。它不逼模型算绝对行号，还能一次调用同时改多个文件；代价是专用语法需要模型后训练吃过样本，换没专门训过的模型容易解析失败。

**3. 并发覆写：读前写后加版本校验**

蚂蚁一面追问：用户和 Agent 同时改订单文件，怎么防覆写？只拍快照比 diff 不够，因为整文件写入可能根本没有 diff。底层解法是乐观并发控制：**先读后写，写前验版本**。读文件时 Harness 记下路径基线（`mtime`、大小或内容哈希），写入前重新核对磁盘状态，变了就拒绝覆写、让模型重读合并。

落地例子里，Claude Code 的 `Edit` 要求当前会话先读过文件；DeepSeek Harness 专门做了 `@deepseek-ai/dsh-fs-observation-policy` 插件挂在 `ctx.fs` 事件流上，没读过就写报 `FS_NOT_OBSERVED`，外部改过就报 `FS_STALE_VERSION`，同时把重读指令回给模型。

**4. `bash`：跨平台、进程树与超时**

蚂蚁一面问 `bash` 怎么适配 macOS、Linux、Windows，虾皮一面问单次命令执行上限。具体要处理四件事：把当前 OS 和默认 Shell（POSIX sh/zsh vs PowerShell/CMD）显式写进提示词并归一化路径；超时强杀要清掉整棵子进程树（Unix 用进程组，Windows 用 Job Object），防孤儿进程占端口；长耗时任务做前后台分离（DeepSeek Harness 的 `@deepseek-ai/dsh-tool-bash` 支持 `run_in_background` 返回任务 ID）；超时上限还要看有没有持续输出，区分「真卡死」和「一直在吐日志的编译」。

![元工具防爆与防覆写](../assets/images/30-harness-internals-fig2.jpg)

## 三、上下文压缩、记忆分层与会话恢复

长任务跑满二三十轮后，阳光保险二面、腾讯 WXG 一面、StepFun 二面和字节一面重点考三块：规则和钩子、压缩策略、落盘结构。

**1. `CLAUDE.md`、Hooks 与 Auto Memory**

阳光保险二面问 `Hook` 和 `CLAUDE.md` 的区别，本质是**建议 vs 强制**。

- `CLAUDE.md`（对应 Codex 的 `AGENTS.md`）是**建议型上下文**，启动时拼进提示词，靠模型自己遵守，上下文变长仍可能漏看。Codex 从全局目录逐层合并到当前目录，默认总上限 32 KiB（`project_doc_max_bytes`），超了静默截断，放末尾的规则可能根本没生效。
- `Hooks` 是**确定性拦截**，挂在 Harness 固定生命周期节点（如 `SessionStart`、`PreToolUse`、`PostToolUse`、`PreCompact`、`PostCompact`），由程序强制执行脚本、HTTP 回调或工具，可直接拦截危险操作，或在压缩后把关键约束重新注回上下文。DeepSeek Harness 还带桥接插件，直接兼容 Claude Code 和 Codex 的 hooks 配置。
- `Auto Memory` 是**模型自动攒的跨会话笔记**。Claude Code 存在本地 `MEMORY.md`，启动自动加载前 200 行或 25 KB，压缩后保留。人维护的硬规矩写 `CLAUDE.md`，模型协作中学到的偏好留给 Auto Memory。

**2. 上下文压缩的四家做法**

StepFun 二面甚至现场让读开源压缩源码。四家压法不同：

- **Claude Code**：快满时先清较早的冗长工具输出，再总结旧对话；压缩后从磁盘重载根目录 `CLAUDE.md`、Auto Memory 和 Skill 描述。
- **Codex CLI**：除客户端摘要外，OpenAI 在 Responses API 提供 `POST /responses/compact` 端点，把长历史压成服务端返回的紧凑状态块（对外不透明）再续接，减少纯文本摘要失真，但绑定自家 API。
- **DeepSeek Harness**：`@deepseek-ai/dsh-compaction-basic` 在步骤边界用 `ctx.tokenMeter` 测上下文用量，先不调模型直接裁掉超大工具输出（model-free pruning），再做一次摘要，同时保住 tool call 与 result 的配对及上游 KV Cache。
- **Pi-Agent**：按 `reserveTokens` 和 `keepRecentTokens` 沿树状历史截取最近片段、摘要旧分支，并暴露 `session_before_compact` 钩子交给扩展接管。

**3. 落盘形态：Markdown + JSONL + SQLite**

字节后端一面问记忆落盘选文本文件还是数据库，深度赋智二面追问 Codex 恢复会话为何同时用 JSONL 和 SQLite。主流 Harness 普遍按读写特性混合落盘：

- **Markdown** 存人机共读的规则与记忆（`CLAUDE.md`、`AGENTS.md`、`MEMORY.md`、`USER.md`），人能直接改、能进 Git 评审。
- **JSONL** 存只追加的会话事件流（Codex rollout、DSH 事件溯源、Pi 树状会话），写入轻量、崩溃不毁前文；Pi 给每条记录加父指针，用 `/tree` 就能在任意历史节点开分支重跑。
- **SQLite** 存元数据索引与检索。Codex 用本地 SQLite 索引线程元数据，恢复时先查索引再按需读 JSONL；OpenClaw 和 Hermes 把 Markdown 记忆与历史会话建进 SQLite（配全文或向量索引）做跨会话召回。

## 四、权限沙箱、多引擎适配与多渠道交互

**1. 规则引擎与 OS 沙箱**

作业帮一面连问五层权限拦截和路径沙箱，确认规则不是写进提示词。权限必须由 Harness 程序硬执行（如 Claude Code 的 `allow / deny / ask` 与自动分类器模式），命中拒绝立即终止。

命令执行上，小米一面问过 Codex 和 Claude Code 的沙箱，几家底层都落到 OS 原生隔离机制：macOS 用 `Seatbelt`（`sandbox-exec`），Linux 组合 `Landlock`、`bubblewrap` 与 `seccomp`，Windows 用受限令牌和 ACL。档位多为 `read-only`、`workspace-write`（仅放开工作区写、限制外网或走代理白名单）、`danger-full-access`。DeepSeek Harness 的 `@deepseek-ai/dsh-bash-sandbox` 有一条很值得在面试里提的底线：**fail-closed**，宿主机拉不起沙箱就直接报 `SANDBOX_UNAVAILABLE`，绝不悄悄退回裸跑。Pi 则把隔离直接交给外层容器。

**2. 多底座统一适配**

上海游戏小厂问：Claude Agent SDK 和 Codex App Server 接口差异很大，怎么统一？JSON-RPC 怎么防粘包拆包？

Codex 用常驻的 `codex app-server` 统一服务多端，底层经 stdio JSONL 或 socket 跑双向 **JSON-RPC 2.0**；Claude Agent SDK 则是直接以 SDK 事件流调用。平台层用**适配器模式**收口：定义统一 `AgentExecutor` 契约（建会话、发输入、流式收事件、审批挂起、取消），底下分别实现 `ClaudeExecutor`、`CodexExecutor`、`PiExecutor`。走 TCP 或管道传 JSON-RPC 时，TCP 是无边界字节流，必须靠 `\n` 切分 JSONL 或 `Content-Length` 头部显式分帧。

**3. 常驻多渠道的三个特有问题**

切到飞书、Telegram 等 24 小时常驻场景，OpenClaw 和 Hermes 多出三块关键设计：

- **Gateway 加会话串行**：单进程 Gateway 接各家 IM 适配器，按会话 ID 建串行队列（OpenClaw 的 Lane Queue），防并发消息把同一上下文写乱。
- **`queue` 排队 vs `steer` 转向**（虾皮一面直问）：Agent 正在跑耗时工具时用户发来「先别发邮件，改查昨天的数据」。`queue`（Pi 的 `followUp`）放队尾等整轮结束再执行；`steer` 不硬杀正在跑的外部工具，而是在当前工具返回后、下一次调模型前立刻插进上下文，跳过本轮剩余工具，让模型当场改道。
- **OpenClaw 早期为何不重度内置 MCP**（阿里淘工厂二面直问）：原生 MCP 会把所有已连 Server 的完整 JSON Schema 塞进上下文，挂几个服务就吃掉数万 Token 还拉低选工具准确率。OpenClaw 沿袭 Pi 思路，优先用 **CLI 加轻量 `SKILL.md`**，靠模型预训练里本来就熟的命令行工具省下巨量 Schema 开销；只有 MCP 接口的 SaaS 先走 `mcporter` 这类 CLI 桥接，后期再补齐原生 MCP 支持（边界见[第 7](./07-skill-mcp-fc-boundary.md)、[24 题](./24-tool-selection-at-scale.md)）。

## 五、个人通用 Harness 为何不能照搬进垂直业务

CVTE 一面问 Hermes 自动归纳 Skill 和记忆的机制为何不能照搬进垂直业务；Boss、海尔、虾皮二面和阿里国际一面反复追问 OpenClaw 改造、从 LangGraph 迁移或复刻 RAG。个人助手和企业生产系统在四处前提上正好相反：

1. **单人本机信任 vs 多租户与凭证隔离**：个人 Harness 默认本机单人，记忆和凭证混放。进企业后必须隔离公共记忆和私有记忆，调后台接口透传用户自身鉴权（如 JWT），绝不能把密码放进提示词（阿里淘工厂二面考过）。
2. **模型自主进化 vs 变更审批与回归风控**：Hermes 自动改写 `SKILL.md` 个人用很顺手，但在客服、理算、运维里，模型把一次偶然成功的脏路径固化成共享规则就会污染全员。必须加人工审批门（Hermes 自己也在配置里加了 `pending/skills` 审批）配离线回归评测和灰度。
3. **自由探索 vs 延迟、成本与确定性红线**：个人助手跑十轮花几万 Token 可以接受，企业高频业务对耗时和成本有硬指标。把查库、拉指标、固定校验抽回脚本或固定 Workflow，只在根因归纳、动态路由留小范围 Loop，更稳更省。
4. **人眼兜底 vs 调用链 Trace 与评测**：个人跑偏人补一句就行；业务上线成功率从 85% 跌到 60%，没有 Trace、工具监控和回归集根本定不了位。

所以选型和迁移要**按层拆用**，不要整套替换：缺多渠道和定时触发可以借鉴 Gateway 层；已有 Java 或 Go 业务后端只需嵌入可控循环，Pi SDK 或轻量自研 Loop 更干净；已有高准度 RAG 管线，应封装成固定检索工具喂给 Agent，别让通用 Harness 拿 `bash` 乱翻。

![通用进垂直四道改造](../assets/images/30-harness-internals-fig3.jpg)

## 六、面试怎么答

**两分钟主线**

1. 先按定位分三类：产品级底座（Claude Code、Codex，工具格式与模型深度磨合），开源模块化底座（Pi 极简四工具核加扩展，DeepSeek Harness 基于 Cordis 一切皆插件），常驻个人通用平台（OpenClaw 嵌 Pi SDK 加多渠道网关，Hermes 主打 Skill 自我进化与 SQLite 检索）。
2. 元工具讲四处硬差异：`read` 靠行和字节上限截断加分页，超大结果落盘预览；`edit` 分精确字符串唯一匹配和 Codex 跨文件结构化 `apply_patch`；并发覆写靠读前写后加版本或哈希校验（如 DSH 文件观察策略）；`bash` 管跨 OS Shell、进程树回收与前后台分离。
3. 规则、压缩与落盘：`CLAUDE.md` 和 `AGENTS.md` 是建议型上下文，Hooks 是生命周期强制拦截，Auto Memory 记跨会话动态笔记；压缩多为先裁旧工具输出再摘要并重载核心规范；落盘混合使用，可读记忆用 Markdown，事件流用追加 JSONL，索引与检索用 SQLite。
4. 安全、协议与交互：权限由程序硬拦截，执行落到 OS 沙箱（Seatbelt、Landlock、bubblewrap）且 fail-closed；多底座用统一执行器适配器屏蔽 SDK 和 JSON-RPC 差异；常驻多渠道讲清会话串行、`queue` 与 `steer`，以及用 CLI 加 Skill 省下全量 MCP 上下文开销的取舍。
5. 选型与垂直改造：个人通用 Harness 进企业必须补多租户与凭证隔离、Skill 变更审批与回归评测、确定路径抽回 Workflow 控延迟成本、以及调用链 Trace。
6. 落回自己的项目：挑一个你真读过源码或二开过的底座，说清借了哪一层、改了哪一层、砍了哪一层。

**准备自己的项目**

简历写了某款开源 Harness，至少亲手读完它仓库里的三处代码：文件读写与编辑工具（截断上限、重复匹配报错、读前校验），上下文压缩（触发阈值、保留规则、工具配对保护），以及权限或会话落盘层（格式与崩溃恢复）。带一个你做过的真实取舍，比如为什么不用全量 MCP，或者把通用底座的哪块抽成了固定 Workflow。

**容易答错的地方**

- 把横向对比答成功能清单背诵，说不出元工具、压缩和沙箱的底层分歧。
- 分不清 `CLAUDE.md` 和 Hooks，把必须强制拦截的安全或校验写进提示词。
- 以为 `apply_patch` 只是换名的 `edit`，说不出跨文件补丁和模型后训练绑定的代价。
- 防并发覆写只答「留快照比 diff」，漏掉读前校验和版本或哈希比对。
- 把 OpenClaw 或 Hermes 的全权限和自动改写 Skill 原样搬进企业方案，漏掉多租户隔离与回归风控。
- 简历写着深入研究某开源 Harness，被追问落盘格式、截断阈值或插件机制时一问三不知。

<details>
<summary>📱 <b>点击展开本题「一图速记卡」</b>（适合存手机考前速览，全部卡片见 <a href="../cheatsheets/README.md">速记卡合集</a>）</summary>

![Agent 高频题 30 面试答法速记卡](../cheatsheets/30-harness-internals-cheatsheet.jpg)

</details>

## 出处

> 📊 **开源样本表**：本题复核整理的 **41 条**面经命中记录（含发帖日期、标题、牛客原帖链接、脱敏作者哈希与问法分类）已开源，见 [`data/hits/30-harness-internals.csv`](../data/hits/30-harness-internals.csv)。

面经按发帖人记述转述，全部取自 2026-10-19 至 2026-12-20 样本命中表。

- Claude Code 与 Codex 底层机制：[10.12字节推荐算法实习凉经](https://www.nowcoder.com/feed/main/detail/b1c21204dc174dab82206bb3a2f94902) · [字节一面和二面汇总面经](https://www.nowcoder.com/discuss/941992971027636224) · [作业帮Golang一二面（已oc）](https://www.nowcoder.com/discuss/942819943425245184) · [汽车之家 Java 后端二面面经｜27届校招 10.22](https://www.nowcoder.com/feed/main/detail/5701f5af812146c7812a5236e590bed8) · [小天才 AI 应用工程师（穿戴）一面｜27届校招｜10.23](https://www.nowcoder.com/discuss/943115023751053312) · [水滴秋招AI全栈（北京）凉经](https://www.nowcoder.com/feed/main/detail/c23fe20e7a26451f98cf669d935427c7) · [蚂蚁Agent开发一面问题](https://www.nowcoder.com/discuss/944882575372275712) · [康冠科技｜Android 应用开发岗面经10.28](https://www.nowcoder.com/feed/main/detail/74991dd50bd14a0999470457b84a9cac) · [腾讯WXG-日常一面面经](https://www.nowcoder.com/feed/main/detail/51cd1f865629448fb15baa44974a3536) · [阳光保险AI应用开发（二面）](https://www.nowcoder.com/feed/main/detail/600fa3f292654e02ab227d923206a158) · [小米 鸡架一面 11.2](https://www.nowcoder.com/feed/main/detail/0ab2c08a8f934009b7ff0a958eea0954) · [字节后端日常一面凉经](https://www.nowcoder.com/feed/main/detail/c8b607223c6444dc93ad1a22357ee177) · [深度赋智（DeepWisdom）Agent 算法 / 开发 二面](https://www.nowcoder.com/discuss/948319558106968064) · [StepFun（阶跃星辰） AI 评测算法 二面](https://www.nowcoder.com/discuss/950775887815770112) · [清华系初创 知驿科技 Agent Memory 与协作算法实习](https://www.nowcoder.com/discuss/952322951062331392) · [上海游戏小厂面试 25min + 深圳小小小厂20min](https://www.nowcoder.com/feed/main/detail/d9b8497a80cb472d99774cac03397f5e) · [1203二战虾皮后端研发一面凉经](https://www.nowcoder.com/feed/main/detail/5ed0dc9f541445a28a0ff4d31849d737) · [字节中交广后端二面](https://www.nowcoder.com/feed/main/detail/aea02cfaa4124675bfd2a1289398d421) · [B-up（多模态agent）实习一面](https://www.nowcoder.com/feed/main/detail/92181e7f3e35406a90809e52ea8b3004)。
- OpenClaw 与 Pi 等新 Harness 设计：[水滴AI全栈工程师秋招一面](https://www.nowcoder.com/feed/main/detail/385f08ed4232436aa3e86f53cc2c26de) · [汽车之家 Java 后端二面面经｜27届校招 10.22](https://www.nowcoder.com/feed/main/detail/5701f5af812146c7812a5236e590bed8) · [小天才 AI 应用工程师（穿戴）一面｜27届校招｜10.23](https://www.nowcoder.com/discuss/943115023751053312) · [9.29 阿里一面](https://www.nowcoder.com/feed/main/detail/6b1e1f5809134975a7febbe76b756f5e) · [10.24 CVTE 视源股份应用开发工程师 一面](https://www.nowcoder.com/feed/main/detail/f2233c6940df4b42b818db288d59c232) · [康冠科技｜Android 应用开发岗面经10.28](https://www.nowcoder.com/feed/main/detail/74991dd50bd14a0999470457b84a9cac) · [启云方 ai应用开发 一面面经 10.30](https://www.nowcoder.com/feed/main/detail/17d995811f6f4b509fdcef6389dcf54c) · [海尔-Agent系统工程师-一面（秋招）](https://www.nowcoder.com/feed/main/detail/f05864ee1b43409297abd2610078c790) · [深度赋智（DeepWisdom）Agent 算法 / 开发 二面](https://www.nowcoder.com/discuss/948319558106968064) · [字节中国交易与广告AI全栈实习 一面](https://www.nowcoder.com/feed/main/detail/c1afa60c2b9e4b25a39e27c31fed3d8c) · [清华系初创 知驿科技 Agent Memory 与协作算法实习](https://www.nowcoder.com/discuss/952322951062331392) · [Boss数据开发一面](https://www.nowcoder.com/feed/main/detail/96b5c8bd74e842309e991654c9a9b2de) · [腾讯游戏安全后台开发一面(已挂)](https://www.nowcoder.com/feed/main/detail/0787aa31cac244bf82382a48bc1da92b) · [埃迪希二面](https://www.nowcoder.com/discuss/960851051337314304) · [上海可镭一面](https://www.nowcoder.com/discuss/960852309251059712) · [虾皮-SSC-日常二面 面经](https://www.nowcoder.com/feed/main/detail/1bcca5bfb24a484c969b9a2ef6b92fd7) · [虾皮-SSC-研发实习生-一面面经](https://www.nowcoder.com/feed/main/detail/d36f2085c11d4a188fbff35bc89f48d0) · [字节-红果-开发日常三面 面经](https://www.nowcoder.com/feed/main/detail/0c75692356aa4f73b7767db7f9385502) · [阿里｜淘工厂｜二面面经](https://www.nowcoder.com/feed/main/detail/678a8f14f7ea41fcb85edf0e0c7af6ad) · [阿里国际｜天猫淘宝海外技术部｜AI应用研发一面面经](https://www.nowcoder.com/feed/main/detail/88f10f7de6ca44b88025d705093eed02)。
- DeepSeek Harness 源码与对比：[恒生二面（10.19）](https://www.nowcoder.com/feed/main/detail/93f208b2751a4512963352bcdd954100) · [字节一面和二面汇总面经](https://www.nowcoder.com/discuss/941992971027636224) · [海康威视 9.12 Agent开发 线下一面](https://www.nowcoder.com/feed/main/detail/d9ffae547f2049eca64e49e0085701bf) · [yd某分公司线下面经](https://www.nowcoder.com/feed/main/detail/9bae97dbf99e4ef6a56196b13949bd0d) · [9.29 阿里一面](https://www.nowcoder.com/feed/main/detail/6b1e1f5809134975a7febbe76b756f5e) · [科大讯飞 AI全栈开发 二面](https://www.nowcoder.com/feed/main/detail/fcd18dc7b7b240fda8952ee786b9c6c0) · [蚂蚁Agent开发一面问题](https://www.nowcoder.com/discuss/944882575372275712) · [多益网络 游戏服务端一面](https://www.nowcoder.com/feed/main/detail/bc9f43a79c934dfd9612892ec3a56ff0) · [蚂蚁Agent日常一面凉经](https://www.nowcoder.com/feed/main/detail/3b05460868c7429193e93f8d09f62794) · [【卓望通信】全栈开发面经](https://www.nowcoder.com/feed/main/detail/f744cc13bf3e4db68df267997bdd2962)。
- 主流 Harness 横向选型与迁移：[海尔-Agent系统工程师-一面（秋招）](https://www.nowcoder.com/feed/main/detail/f05864ee1b43409297abd2610078c790) · [深度赋智（DeepWisdom）Agent 算法 / 开发 二面](https://www.nowcoder.com/discuss/948319558106968064) · [清华系初创 知驿科技 Agent Memory 与协作算法实习](https://www.nowcoder.com/discuss/952322951062331392) · [Boss数据开发一面](https://www.nowcoder.com/feed/main/detail/96b5c8bd74e842309e991654c9a9b2de) · [上海游戏小厂面试 25min + 深圳小小小厂20min](https://www.nowcoder.com/feed/main/detail/d9b8497a80cb472d99774cac03397f5e) · [埃迪希二面](https://www.nowcoder.com/discuss/960851051337314304) · [虾皮-SSC-日常二面 面经](https://www.nowcoder.com/feed/main/detail/1bcca5bfb24a484c969b9a2ef6b92fd7) · [字节-红果-开发日常三面 面经](https://www.nowcoder.com/feed/main/detail/0c75692356aa4f73b7767db7f9385502)。

外部资料按项目分组，机制与配置上限为 2026-12-20 核验到的当前版本，后续迭代可能变动。

- Claude Code：[Memory（CLAUDE.md 与 Auto Memory）](https://code.claude.com/docs/en/memory) · [Hooks Reference](https://code.claude.com/docs/en/hooks) · [Configure Permissions](https://code.claude.com/docs/en/permissions) · [Bash Sandboxing](https://code.claude.com/docs/en/sandboxing)。
- OpenAI Codex CLI：[openai/codex 仓库](https://github.com/openai/codex)（`apply_patch`、`app-server` JSON-RPC、OS 沙箱与 JSONL + SQLite 会话存储）· [Codex 文档（AGENTS.md 与 32 KiB 上限）](https://developers.openai.com/codex) · [OpenAI Responses API Compaction](https://developers.openai.com/api/docs/guides/compaction)。
- DeepSeek Harness：[deepseek-ai/deepseek-harness 仓库](https://github.com/deepseek-ai/deepseek-harness)（Cordis 插件架构、`@deepseek-ai/dsh-fs-observation-policy`、`@deepseek-ai/dsh-tool-bash`、`@deepseek-ai/dsh-bash-sandbox` 与 `@deepseek-ai/dsh-compaction-basic`）。
- Pi-Agent：[badlogic/pi-mono 仓库](https://github.com/badlogic/pi-mono)（四基础工具、输出截断、JSONL 树状会话、`steer`/`followUp` 队列与扩展压缩钩子）。
- OpenClaw：[openclaw/openclaw 仓库](https://github.com/openclaw/openclaw) 与 [官方文档](https://docs.openclaw.ai)（Gateway 控制面、嵌入 Pi SDK、Lane Queue / Steering Queue、CLI 加 Skill 与 MCP 接入）。
- Hermes Agent：[NousResearch/hermes-agent 仓库](https://github.com/NousResearch/hermes-agent)（渐进式 `SKILL.md`、自我进化与审批门、`MEMORY.md`/`USER.md` 加 SQLite 历史检索、多渠道 Gateway）。

---

**系列导航**
- **按题号顺序**：⬅️ 上一题：[29｜从零设计一个 Agent：场景题按什么顺序答](./29-design-an-agent.md) ｜ 🏠 [返回总目录](../README.md) ｜ ➡️ 下一题：[31｜SDD 规格驱动开发：先立可验收契约，再让 AI 写代码](./31-spec-driven-development.md)
- **同模块（八、综合实战与系统设计）**：⬅️ 同模块上一篇：[02｜平时用哪些 AI Coding 工具，怎么用](./02-ai-coding.md) ｜ ➡️ 同模块下一篇：[31｜SDD 规格驱动开发：先立可验收契约，再让 AI 写代码](./31-spec-driven-development.md)
- **原文与讨论**：首发于 X（[@cxjwin](https://x.com/cxjwin)，2026-12-21）· [查看原帖与评论区](https://x.com/cxjwin/status/2134806558592880908)
