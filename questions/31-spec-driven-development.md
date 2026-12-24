# Agent 高频题 31. SDD 规格驱动开发：先立可验收契约，再让 AI 写代码

> [🏠 返回总目录](../README.md) ｜ [📋 完整题单](../00-question-bank.md) ｜ 模块：**八、综合实战与系统设计** ｜ 新增题（2026-10-19 至 12-20 样本）：**13 位作者 / 15 场**

银泰百货 AI 工程师一面连着追问：SDD 除了文档规范以外还能带来什么价值？现在 Agent 已经很智能，不用这些插件或 Skill 也能从对话里提取任务，把聊天过程沉淀成文档供下次复用，那 SDD 还有存在的必要吗？蛮啾网络 Java 一面换了个角度问：普通 AI 编码和企业级 AI Coding 的核心差异是什么，OpenSpec、Superpowers 起什么作用？

设想一个存量订单系统，现在要加一个「优惠券叠加核销」接口：满减券可以和运费券叠加，同品类券互斥，支付失败按原状态退券，部分退款按实付比例分摊。如果走 Vibe Coding，开发者在对话框里敲一句需求、让 Agent 顺便补齐单测，Agent 很快就能交出一份全绿的改动。但拆开 diff 看，问题常藏在细节里：它在 `OrderService` 里新建了一张核销流水表，绕过了老系统现成的 `CouponLockService` 分布式锁和幂等键；金额算成了浮点数，没按项目约定用分单位整数；测试也是它照着自己刚写的代码补的，当然全绿。上线遇到并发核销或部分退款，问题才爆出来。

分叉点在动手写第一行业务代码之前。SDD（Spec-Driven Development，规格驱动开发）要求先把接口契约、叠加互斥规则、不能碰的老模块和验收用例写清并审过，再拆任务交给 AI 写。[第 2 题](./02-ai-coding.md)讲过平时怎么用 AI Coding 工具、规则文件入门和人工把关，这一篇接着往下走，只讲 SDD 和企业级 AI Coding 规范。

本题统计自 2026-10-19 至 12-20 牛客 444 场一手面经（225 位作者，其中核心 Agent 与 AI 岗 284 场、149 位作者），命中 13 位作者、15 场面试。下表按独立作者数排序，一场面试可能同时问到多个方向。

| 追问方向 | 作者 | 场次 | 面经里的典型问法（转述） |
|---|---:|---:|---|
| SDD 概念与相对 Vibe Coding 的价值 | 8 | 9 | SDD 和 Vibe Coding 相比补足什么问题？Agent 能自动沉淀对话文档了，SDD 还有必要吗？ |
| `CLAUDE.md`、`AGENTS.md` 与 Hook 规范 | 5 | 5 | Claude Code 里 Hook 和 `CLAUDE.md` 有什么区别？AI Coding 怎么理解历史代码里的隐性约束？ |
| OpenSpec 与 Superpowers 等工具 | 4 | 4 | 普通 AI 编码和企业级 AI Coding 差在哪？OpenSpec、Superpowers 各起什么作用？ |

## 一、SDD 到底在约束什么，和 Vibe Coding 差在哪

阿里淘天一面问：SDD 和 Vibe Coding 相比补足什么问题？卓望通信全栈面问：和 AI 交流发生实现偏差怎么防？两道题指向同一件事：决策发生在什么时候，留在哪里。

Vibe Coding 把需求澄清、方案设计、写代码、写测试四件事揉在一次对话流里。没说清的业务边界，模型按常见写法替你猜。追着改几轮，上下文一压缩，前面口头定下的约定丢了一半，模型又改回去了。普通 AI 辅助编码会先让 AI 出思路再分步改，但决策仍散在个人聊天窗口里，换人或新开会话就得重讲一遍。企业级 SDD 把「对齐意图」和「生成代码」拆成两段，开工前的共识直接写成进版本库的规格文件。

| 维度 | Vibe Coding | 普通 AI 辅助编码 | 企业级 SDD |
|---|---|---|---|
| 核心工件 | 瞬时对话记录 | 零散 Prompt 和局部 Plan | 入库的规格、方案与任务清单 |
| 边界谁来拍板 | 没写明的由模型自己猜 | 边写边发现、边聊天边补 | 写代码前经评审定死 |
| 改动范围 | 容易改到无关文件或重造轮子 | 靠人盯 diff 事后回退 | 方案先列清复用模块和禁改区 |
| 验收依据 | 模型照着自己的代码补测试 | 人补关键单测或手动点一遍 | 按规格先定验收点，再对照核查 |
| 多人协作与追溯 | 换人或新开会话即失忆 | 依赖个人习惯，难跨人复用 | 规格随 PR 评审归档，可交接可审计 |

套回优惠券叠加核销的例子。Vibe Coding 下，模型不知道老系统有 `CouponLockService`，也不知道部分退款的尾差归哪件商品，它会默默选一种写法并写进单测。SDD 要求开工前把这些灰区摊在纸面上，人审一页规格比审几百行跨文件 diff 便宜得多。

Thoughtworks 的 Birgitta Böckeler 在 Martin Fowler 站点把 SDD 实践分成三档：**Spec-first**（先写规格引导本次实现，做完不一定长期维护）、**Spec-anchored**（规格留库作为真相源，后续迭代先改规格再改代码）、**Spec-as-source**（人只改结构化规格，代码全由 Agent 生成）。绝大多数企业团队落在第一档到第二档之间，复杂存量系统离第三档还很远。面试时点出这三档，就不会把理想态当成落地现状。

![Vibe与SDD分叉点](../assets/images/31-spec-driven-development-fig1.jpg)

## 二、一条完整 SDD 流程，以及几类工具的分工

一条能落地的 SDD 流程分四步，每步产出明确工件，对应一道人工或机器关卡：

1. **需求规格（Spec）**：写清「做什么、不做什么、怎么算对」。例子里要写明叠加互斥矩阵、并发幂等、退券与退款分摊规则，明写非目标（不改积分抵扣与发票链路），并列出可测验收场景。
2. **技术方案（Design / Plan）**：把需求映射到当前仓库。写明复用 `CouponLockService`、不新建流水表、金额用 `long` 型分单位、涉及哪些表和文件。这是人最该花力气审的一关。
3. **任务拆分（Tasks）**：把方案按顺序拆成小的检查项，每项只改一小组文件，做完能单独跑测试。
4. **实施与验收（Implement & Verify）**：Agent 按清单逐项改代码并跑测试。验收尽量把「写代码」和「出用例」拆开：网易互娱游戏测开一面里，面试官在反问环节提到团队做法，需求文档定稿后启另一个 Agent 按规格设计测试点，写完代码再生成用例并由人补边界，避免同一个上下文自己考自己。

一个典型的仓库规格目录大致长这样：

```text
openspec/
  specs/coupon/spec.md              # 存量域规格：当前线上行为的真相源
  changes/add-coupon-stacking/      # 本次变更的独立工作目录
    proposal.md                     # 变更动机、范围与非目标（不改积分链路）
    specs/coupon/spec.md            # 增量规格：ADDED / MODIFIED / REMOVED
    design.md                       # 复用 CouponLockService、分单位整数、表变更
    tasks.md                        # - [ ] 1. 互斥规则  - [ ] 2. 核销入口  - [ ] 3. 分摊
```

广联达 C++ 一面、蛮啾 Java 一面、腾讯测开二面、快手无线一面都问到了 OpenSpec 和 Superpowers。把常见工具放到流程里对照，它们并不在同一层竞争。

| 工具或框架 | 核心定位 | 主要工件或目录 | 典型流程 | 适用场景 |
|---|---|---|---|---|
| OpenSpec（`Fission-AI/OpenSpec`） | 管「做什么」的轻量规格框架 | `specs/`（真相源）与 `changes/<name>/` 下的 `proposal.md`、`specs/`、`design.md`、`tasks.md` | `explore` → `propose` → `apply` → `verify` → `sync` 与 `archive` | 存量老仓库（brownfield）、多人并行提增量变更 |
| GitHub Spec Kit（`github/spec-kit`） | 管「做什么」的标准化门禁工具包 | `.specify/` 下的项目宪章、功能规格、技术计划与任务清单 | `constitution` → `specify`（可配 `clarify`）→ `plan` → `tasks` → `implement` | 新项目或需要统一模板与阶段审批的团队 |
| AWS Kiro | 内置 SDD 工作流的 Agent IDE | `.kiro/specs/<feature>/` 下的 `requirements.md`（或 `bugfix.md`）、`design.md`、`tasks.md` | 需求确认 → 设计确认 → 任务拆解 → 逐项执行，配合 Agent Hooks | 希望 IDE 原生管理规格门禁与变更同步 |
| Superpowers（`obra/superpowers`） | 管「怎么做」的工程方法 Skill 集 | 注入 Agent 会话的技能规则，不绑定单一规格目录 | `brainstorming` → `writing-plans` → 子 Agent 逐项执行 + 严格 TDD + 两阶段评审 | 给 Claude Code 等通用 Agent 补齐工程纪律 |

一句话分清最常混的两种：OpenSpec、Spec Kit、Kiro 管的是**规格工件和生命周期**；Superpowers 管的是**编码过程中的工程纪律**（强迫先澄清再写计划、按任务派发干净上下文的子 Agent、红绿重构 TDD、先审规格符合度再审代码质量）。两者可以组合：前者管契约，后者管把契约写干净。

快手无线一面问过「对比 Superpowers 和自用方案设计 Skill」。通用框架步骤往往偏重，实操里很多团队会借 Superpowers 的关键机制，结合自家构建命令和代码规范裁成轻量的团队 Skill，减少冗余步骤和 Token 开销。

![SDD链路与工具分工](../assets/images/31-spec-driven-development-fig2.jpg)

## 三、四层约束怎么分工：静态规范、Hook、Spec 与 Code Wiki

把规则全塞进一个大 `CLAUDE.md` 是常见误区：每次会话都吃掉大量上下文，长对话里模型照样会漏看。企业级 AI Coding 规范通常分四层。

| 层级 | 代表载体 | 管什么 | 约束性质 | 更新频率 |
|---|---|---|---|---|
| 仓库级静态规范 | `AGENTS.md`、`CLAUDE.md`、项目宪章 | 构建测试命令、编码约定、目录禁区、长期避坑经验 | 概率性引导（放进上下文，长对话可能稀释） | 低，随团队约定缓慢沉淀 |
| 确定性拦截 | Claude Code Hooks、Git Hook、CI | 禁删改敏感文件、格式化、类型检查、单测门禁 | 确定性执行（代码硬拦，模型绕不过去） | 低，发现必防红线就加一条 |
| 单需求 Spec | `proposal.md`、`design.md`、`tasks.md` | 本次改动特有的业务规则、接口契约、非目标和验收标准 | 任务级契约（经人审定，作用于本次变更） | 高，每个中大型需求一份 |
| 存量代码知识层 | Google Code Wiki、Qoder Repo Wiki 等 | 老仓库的模块依赖、调用链路、隐性业务约定 | 结构化活文档（跟随代码库增量更新） | 随代码提交自动或增量刷新 |

第一层接[第 2 题](./02-ai-coding.md)，补两个面试新追问。腾讯 WXG 一面问了 Claude Code 的长期记忆体系和 Codex 的设计分歧。按官方文档，Claude Code 把人写的 `CLAUDE.md`（或仓库里的 `AGENTS.md`）在会话启动时全量加载，再配一层 Agent 自己维护的自动记忆 `MEMORY.md`，记录用户纠偏与经验，启动时只加载前 200 行或 25 KB 作索引，具体笔记按需再读；Codex 原生读 `AGENTS.md`，从全局目录到当前子目录逐层叠加，越近优先级越高。现在 `AGENTS.md` 已是 Agentic AI Foundation 维护的开放约定，Codex、Cursor、Claude Code 都能认，多工具团队把公共规则统一放 `AGENTS.md`，各家独有配置放各自文件。

第二层回答阳光保险二面的「Hook 和 `CLAUDE.md` 的区别」和快手一面的「仅写 Prompt 或 Skill 能否保证严格遵循 SOP」。答案是不能。`CLAUDE.md` 和 Skill 都进上下文，属于软提示，轮次多了或上下文压缩后模型仍可能跳过测试或误改配置。Hooks 是跑在 Harness 里的确定性脚本，不看模型脸色。按 Claude Code 的机制，常用三个时机：

- **`PreToolUse`**：工具执行前拦截。脚本从 `stdin` 读工具名和参数，发现要改 `.env` 或执行高危命令就返回退出码 `2` 直接阻断，并把 `stderr` 原因喂回模型。
- **`PostToolUse`**：文件改动后自动跑格式化、lint 或类型检查，不靠模型自觉。
- **`Stop`**：模型想结束当前轮次时跑门禁校验，关键测试没过就返回退出码 `2` 打回去继续修。

放到优惠券例子里，「资金计算严禁用浮点数」写进 `AGENTS.md` 只是提醒，挂在 `PostToolUse` 或 CI 静态扫描里才是硬门禁。

第三层单需求 Spec 只管这一次改动的规则。优惠券叠加矩阵和退券状态流转不该永久塞在 `AGENTS.md` 里污染其他会话；审完、做完后把长期有效的行为同步回域级 `specs/`，过程文件归档即可。

第四层 Code Wiki 回答阿里通义灵码一面的「Code Wiki 如何将隐性知识显性化、如何结合 Spec 使用」和小天才一面的「AI Coding 如何理解历史代码中的隐性约束」。小天才那场里，候选人举过一个典型例子：老项目有特殊的接口路径约定，模型不了解就会重复拼接路径。只靠 Agent 临时 `grep`，很容易漏掉上游拦截器或旁路锁服务。Google Code Wiki、Qoder Repo Wiki 这类工具持续扫描仓库，把模块拓扑、核心数据流和关键实现编成带源码直链的活文档。它和 Spec 是上下游关系：写 Spec 前，人和 Agent 先查 Code Wiki 摸清老系统的锁服务、路径约定和影响面，写进 `design.md`；代码合入后，Code Wiki 随提交刷新，把新增约束写回活文档，供下一次需求读取。

![四层约束分工](../assets/images/31-spec-driven-development-fig3.jpg)

## 四、面试官最尖锐的反问：模型够强了，SDD 还有必要吗

回到开头银泰百货一面那个追问：Agent 已经能自己从对话提任务、把聊天记录沉淀成文档供下次复用，SDD 还有必要吗？只答「省上下文、留文档」扛不住深问，站得住的理由有三条。

第一，**事后总结记的是「AI 猜完并做完的结果」，不是「开工前人对齐过的意图」**。对话里没交代清楚的边界，模型为了写完代码会自己补假设；事后让它总结对话，等于把未经确认的猜测洗白成规范文档。SDD 把决定权拉回写代码之前，把灰区逼出来让人拍板。

第二，**SDD 服务的是团队并行和责任边界，不是单个聊天窗口**。需求跨前后端、测试，或者同时开多个 Agent 干活时，不能靠某位开发私聊窗口的纪要对齐。一份先审过的规格，前端能按它写 mock，另一个独立 Agent 能按它出测试点，业务方能按它签字确认。

第三，**没有独立规格，验收就变成自己考自己**。由实现对话反推文档、让写代码的同一个上下文顺手补测试，测出来的只是「代码按它自己的写法跑通了」，而不是「符合真实业务约束」。

反过来，面试官常会追问：**改一行代码也要走 SDD 吗？怎么防官僚主义、防代码和 Spec 漂移？**

三类活不该套完整 SDD：单文件修明确 bug、改文案或配置；产品形态未定的探索性原型（先用 Vibe Coding 跑出样子，确认进主干再补规格）；紧急线上止血（先最小改动恢复，事后补记录和回归测试）。按风险分层最实用：小改直接对话加单测；中改写一页轻量 Plan；跨模块、涉及资金和状态机或多人协作的大改，才走完整 Spec → Design → Tasks → Verify。

防代码与 Spec 漂移靠三条习惯：

1. **只写契约和不变量，不写实现细节**。写接口入参出参、状态流转、互斥规则和失败表现，不抄内部函数名和循环逻辑，文档越像伪代码越没人维护得动。
2. **能写进代码的约束，别留在自然语言里**。接口用 OpenAPI 或 Protobuf 锁死，数据用 Schema 和类型锁死，业务规则写成可执行验收测试，自然语言只留业务动机和边界取舍。
3. **区分归档与活文档，把同步绑进 PR**。单次变更的 `proposal.md`、`tasks.md` 做完即归档，不再修改；长期维护的域级 `specs/` 在 PR Review 清单里检查同步，或借助 OpenSpec 的 `sync`、Kiro 的变更 Hook 在收尾阶段核对。

## 五、面试怎么答

**两分钟主线**

1. 先定性 SDD 补足什么。Vibe Coding 把澄清、设计、编码、测试混在瞬时对话里，未明边界全靠模型猜；SDD 在写代码之前先对齐意图，把接口契约、非目标和验收标准落成入库工件，让决策可评审、可协作、可追溯。
2. 讲清四步流程和工具分工。标准流程是需求规格、技术方案、任务拆分、实施与独立验收。OpenSpec、GitHub Spec Kit、AWS Kiro 管规格工件与变更生命周期，Superpowers 管编码工程纪律（澄清、子 Agent 隔离上下文、TDD、两阶段评审），两者可配合使用。
3. 说清企业级规范的四层分工。`AGENTS.md`/`CLAUDE.md` 管长期不变的软约束，Hooks 和 CI 管绝不能破的确定性硬拦截，单需求 Spec 管本次变更的业务契约，Code Wiki 把存量隐性约束显性化，作为写 Spec 前的输入。
4. 正面回应「模型变强后 SDD 还有没有必要」。AI 自动总结对话只是事后记账，会把模型自己猜的假设固化成文档；SDD 解决开工前对齐意图、多人与多 Agent 并行交付，以及防止自己给自己出卷子。
5. 讲清适用边界和防漂移。小修小补和探索原型不套重流程，按风险分层；Spec 只写契约和不变量，能用类型、Schema 和测试表达的尽量写进代码，过程文档归档，域级规格绑进 PR 同步。
6. 落到一个自己先写规格、提前拦住 AI 跑偏的具体需求案例。

**准备自己的项目**

准备三件事：一个跨模块功能里，开工前在规格中定死的边界以及它提前拦住了什么跑偏；一条原本写在 `CLAUDE.md`/`AGENTS.md` 里模型老不听、后来挪到 Hook 或 CI 脚本硬拦住的规则；一个刻意跳过 SDD 直接对话解决的小需求及理由。没用过 OpenSpec 或 Superpowers 不必硬背命令，如实讲自己的 Plan、拆任务和验收做法，再对照说明它落在 SDD 哪一步。

**容易答错的地方**

- 把 SDD 理解成「写完代码让 AI 补文档」，或窄化成「写几个 Markdown 提示词模板」。
- 分不清 `CLAUDE.md` 和 Hooks 的区别，以为把 SOP 写进 Prompt 或 Skill 就能保证严格执行。
- 谈 OpenSpec、Spec Kit、Superpowers 只报名字，说不清谁管规格工件、谁管执行纪律。
- 被问「AI 能自动沉淀对话文档，SDD 还有没有必要」时，只重复「防止上下文太长」。
- 把 SDD 当成万能流程，连改一行配置也要走完整文档审批。
- 只讲写 Spec 的好处，不提代码与 Spec 漂移怎么同步、哪些文档该归档。

<details>
<summary>📱 <b>点击展开本题「一图速记卡」</b>（适合存手机考前速览，全部卡片见 <a href="../cheatsheets/README.md">速记卡合集</a>）</summary>

![Agent 高频题 31 面试答法速记卡](../cheatsheets/31-spec-driven-development-cheatsheet.jpg)

</details>

## 出处

> 📊 **开源样本表**：本题复核整理的 **15 条**面经命中记录（含发帖日期、标题、牛客原帖链接、脱敏作者哈希与问法分类）已开源，见 [`data/hits/31-spec-driven-development.csv`](../data/hits/31-spec-driven-development.csv)。

面经按发帖人记述转述，样本统计口径为 2026-10-19 至 12-20 牛客 444 场一手面经中命中的 13 位作者、15 场面试。

- SDD 概念与相对 Vibe Coding 的价值：[理想智能应用研发一面](https://www.nowcoder.com/discuss/941713098040221696) · [字节一面和二面汇总面经](https://www.nowcoder.com/discuss/941992971027636224) · [银泰百货银泰星 AI 工程师一面](https://www.nowcoder.com/discuss/942055584050733056) · [网易互娱游戏测开一面](https://www.nowcoder.com/feed/main/detail/01d42f914fe34c10a5066ac0825490a3) · [广联达 C++ 一面](https://www.nowcoder.com/discuss/950420916339539968) · [绿盟 AI 研发工程师一二面](https://www.nowcoder.com/feed/main/detail/02005c06ed934bd293e40eda31517b4b) · [卓望通信全栈开发面经](https://www.nowcoder.com/feed/main/detail/f744cc13bf3e4db68df267997bdd2962) · [阿里淘天集团一面](https://www.nowcoder.com/feed/main/detail/178d63fa61084cd39883d84c404f8157) · [阿里 QTeam（通义灵码）一面](https://www.nowcoder.com/feed/main/detail/8343edb0cfe649f7af70cf7e1fa6558a)。
- `CLAUDE.md`、`AGENTS.md` 与 Hook 规范：[小天才 AI 应用工程师（穿戴）一面](https://www.nowcoder.com/discuss/943115023751053312) · [网易互娱游戏测开一面](https://www.nowcoder.com/feed/main/detail/01d42f914fe34c10a5066ac0825490a3) · [腾讯 WXG 日常一面](https://www.nowcoder.com/feed/main/detail/51cd1f865629448fb15baa44974a3536) · [阳光保险 AI 应用开发二面](https://www.nowcoder.com/feed/main/detail/600fa3f292654e02ab227d923206a158) · [阿里 QTeam（通义灵码）一面](https://www.nowcoder.com/feed/main/detail/8343edb0cfe649f7af70cf7e1fa6558a)。
- OpenSpec 与 Superpowers 等工具：[广联达 C++ 一面](https://www.nowcoder.com/discuss/950420916339539968) · [蛮啾 Java 一面](https://www.nowcoder.com/feed/main/detail/84b94ddc00da482f839c4235b5566d8f) · [腾讯测试开发二面](https://www.nowcoder.com/feed/main/detail/a8344d18c06c4d1b97422569746696a0) · [快手电商事业部无线开发中心一面](https://www.nowcoder.com/feed/main/detail/6adaab832b8642fd8b9cc6ce3d5bbbda)。

外部资料按用途分组，均为 2026-12-20 核验到的公开仓库与官方文档。

- SDD 三档分类与工具对比。[Understanding Spec-Driven-Development: Kiro, spec-kit, and Tessl（Birgitta Böckeler，Martin Fowler 站点）](https://martinfowler.com/articles/exploring-gen-ai/sdd-3-tools.html)。
- SDD 框架与工程方法工具。[Fission-AI/OpenSpec](https://github.com/Fission-AI/OpenSpec) · [github/spec-kit](https://github.com/github/spec-kit) · [AWS Kiro Specs 文档](https://kiro.dev/docs/specs) · [obra/superpowers](https://github.com/obra/superpowers)。
- 静态规范、记忆分层与确定性 Hooks。[AGENTS.md 开放规范](https://agents.md/) · [Claude Code Memory 文档](https://code.claude.com/docs/en/memory) · [Claude Code Hooks 参考](https://code.claude.com/docs/en/hooks) · [Claude Code Hooks 指南](https://code.claude.com/docs/en/hooks-guide)。
- Code Wiki 与存量代码知识显性化。[Google Code Wiki](https://codewiki.google/) · [Qoder Repo Wiki 文档](https://docs.qoder.com/user-guide/repowiki)。

---

**系列导航**
- **按题号顺序**：⬅️ 上一题：[30｜主流 Harness 底层差异：同样的循环，各家到底改了哪几层](./30-harness-internals.md) ｜ 🏠 [返回总目录](../README.md) ｜ ➡️ 下一题：[32｜长程任务与断点续跑：挂了或等人审批，怎么安全续上](./32-long-running-tasks-and-resume.md)
- **同模块（八、综合实战与系统设计）**：⬅️ 同模块上一篇：[30｜主流 Harness 底层差异：同样的循环，各家到底改了哪几层](./30-harness-internals.md) ｜ ➡️ 同模块下一篇：[29｜从零设计一个 Agent：场景题按什么顺序答](./29-design-an-agent.md)
- **原文与讨论**：首发于 X（[@cxjwin](https://x.com/cxjwin)，2026-12-22）· [查看原帖与评论区](https://x.com/cxjwin/status/2135180507721933246)
