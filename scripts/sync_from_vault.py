#!/usr/bin/env python3
"""
单向同步与导出脚本：从 Obsidian Vault (x-articles) 生成 GitHub 开源仓库内容。
功能：
1. 剥离 Obsidian YAML frontmatter 与内部备注（如「库内备注（不随正文发）」）。
2. 将 Obsidian ![[40_Assets/...]] 与相对路径图片统一转换为标准 Markdown 相对链接。
3. 移除单篇顶部重复的 5:2 大封面图（仅保留合集总封面用于首页）；将文末「面试答法」竖版长图折叠并同步归档至 cheatsheets/。
4. 将全部 227+ 处指向本系列 X 推文/长文的链接转换为仓库内 .md 相对路径，并将正文中提及的「第 N 题」自动转为内链。
5. 拷贝并轻量化配图（对大图采用 4:4:4 无色度降采样 JPEG 优化，确保深色背景橙色细字边缘锐利），同步各题的脱敏样本命中表 CSV。
6. 第 30 题起是题单之后的新增题（另一段样本），不进题单排名：页头标「新增题」，并在题单页末尾追加一节说明。
"""

from __future__ import annotations

import argparse
import csv
import glob
import os
import re
import shutil
from dataclasses import dataclass
from pathlib import Path
from PIL import Image


@dataclass(frozen=True)
class QuestionMeta:
    num: int
    slug: str
    short_title: str
    module_id: str
    authors: int
    sessions: int
    top_companies: str
    rescan_note: str = ""
    supplement: bool = False  # 题单（8.18–10.18）之后的新增题，不进题单排名


MODULES = [
    ("fundamentals", "一、先搞清 Agent 是什么", [21, 9, 27, 7, 8, 18]),
    ("context-cost", "二、上下文、记忆与成本", [5, 6, 12, 26]),
    ("architecture", "三、架构与编排怎么选", [23, 14, 3, 17, 10, 33]),
    ("reliability", "四、让输出靠得住", [22, 24, 19]),
    ("production", "五、上线以后的工程与安全", [11, 28, 32, 16, 20]),
    ("rag", "六、RAG 与知识库", [1, 15]),
    ("eval", "七、评测与 bad case 迭代", [4, 13]),
    ("synthesis", "八、综合实战与系统设计", [2, 25, 30, 31, 29]),
]

QUESTIONS: dict[int, QuestionMeta] = {
    1: QuestionMeta(1, "01-rag-pipeline", "讲讲你的 RAG 链路", "rag", 67, 82, "字节、百度、阿里、美团"),
    2: QuestionMeta(2, "02-ai-coding", "平时用哪些 AI Coding 工具，怎么用", "synthesis", 65, 83, "字节、百度、阿里、美团", "不限岗重扫 208 人 / 332 场；含第 25 题"),
    3: QuestionMeta(3, "03-multi-agent", "为什么要多 Agent：怎么拆、怎么通信、结果谁汇总", "architecture", 50, 63, "字节、百度、阿里、美团"),
    4: QuestionMeta(4, "04-agent-eval", "Agent 效果怎么评测", "eval", 49, 64, "字节、阿里、腾讯、百度", "复核重读 59 人 / 88 场"),
    5: QuestionMeta(5, "05-long-context", "上下文太长怎么办：压缩策略、上下文管理", "context-cost", 49, 64, "字节、阿里、百度、美团", "复核重读 58 人 / 78 场"),
    6: QuestionMeta(6, "06-memory-design", "记忆怎么设计：分几层、记什么、怎么取、怎么忘", "context-cost", 48, 56, "字节、百度、阿里、蚂蚁"),
    7: QuestionMeta(7, "07-skill-mcp-fc-boundary", "Skill、MCP、Function Calling 的边界", "fundamentals", 47, 59, "字节、阿里、百度、美团", "复核重读 53 人 / 77 场"),
    8: QuestionMeta(8, "08-skill-design", "Skill 怎么设计：由什么组成、怎么按需加载", "fundamentals", 45, 52, "字节、阿里、快手、百度"),
    9: QuestionMeta(9, "09-harness-and-agent-loop", "Harness、Agent Loop、Runtime 是什么，怎么搭", "fundamentals", 43, 55, "字节、阿里、百度、蚂蚁", "不限岗重扫 73 人 / 98 场"),
    10: QuestionMeta(10, "10-langgraph-and-langchain", "LangGraph、LangChain：为什么用，为什么不用", "architecture", 40, 55, "字节、阿里、百度、讯飞", "不限岗重扫 68 人 / 97 场"),
    11: QuestionMeta(11, "11-tool-call-failures", "工具调用失败、超时、参数出错怎么处理", "production", 32, 33, "字节、百度、美团"),
    12: QuestionMeta(12, "12-token-cost-and-cache", "Token 成本怎么控，缓存命中率为什么不同", "context-cost", 30, 33, "字节、阿里、腾讯、快手", "复核重读 49 人 / 59 场"),
    13: QuestionMeta(13, "13-bad-case-and-flywheel", "bad case 怎么定位、怎么回流", "eval", 29, 38, "阿里、腾讯、美团、网易", "复核重读 54 人 / 76 场"),
    14: QuestionMeta(14, "14-react-and-plan-execute", "ReAct 和 Plan-and-Execute：原理、缺点、怎么选", "architecture", 29, 32, "阿里、字节、美团、百度", "复核重读 50 人 / 62 场"),
    15: QuestionMeta(15, "15-rag-troubleshooting", "RAG 效果差、召回不准，从哪排查", "rag", 29, 30, "字节、阿里、小红书"),
    16: QuestionMeta(16, "16-streaming-latency-concurrency", "流式输出、延迟、并发：怎么流、慢在哪、并发怎么控", "production", 26, 31, "字节、百度", "复核重读 56 人 / 72 场"),
    17: QuestionMeta(17, "17-intent-and-routing", "意图识别和路由：怎么分、交给谁、分错了怎么办", "architecture", 26, 29, "B站、阿里、字节、美团等", "复核重读 46 人 / 57 场"),
    18: QuestionMeta(18, "18-mcp-protocol", "MCP 原理和传输协议：一次工具调用是怎么走的", "fundamentals", 25, 26, "字节、阿里、拼多多", "复核重读 34 人 / 38 场"),
    19: QuestionMeta(19, "19-hallucination-mitigation", "幻觉怎么减少：给依据、定流程、核结果", "reliability", 24, 28, "字节、美团、阿里", "复核重读 36 人 / 39 场"),
    20: QuestionMeta(20, "20-agent-security", "Agent 安全：注入、越权和沙箱，防线放在哪一层", "production", 23, 28, "美团、蚂蚁、百度", "复核重读 42 人 / 58 场"),
    21: QuestionMeta(21, "21-what-is-an-agent", "怎么理解 Agent：它和一次大模型调用差在哪", "fundamentals", 20, 23, "字节、阿里", "复核重读 44 人 / 46 场"),
    22: QuestionMeta(22, "22-structured-output", "结构化输出：JSON 怎么稳住", "reliability", 18, 18, "字节、百度、阿里"),
    23: QuestionMeta(23, "23-workflow-vs-agent", "Workflow 和 Agent 怎么选：哪些步骤写死，哪些交给模型", "architecture", 17, 23, "阿里、字节、百度", "复核重读 26 人 / 37 场"),
    24: QuestionMeta(24, "24-tool-selection-at-scale", "工具很多怎么选对：二十个和两百个是两种问题", "reliability", 16, 18, "字节等"),
    25: QuestionMeta(25, "25-ai-code-quality", "怎么保证 AI 生成代码的质量（并入第 02 题）", "synthesis", 16, 18, "字节、网易", "重扫「怎么把关」58 人 / 67 场"),
    26: QuestionMeta(26, "26-system-prompt-design", "System Prompt 怎么设计、怎么调", "context-cost", 14, 15, "百度、字节", "复核重读 28 人 / 32 场"),
    27: QuestionMeta(27, "27-function-calling", "Function Calling 的原理：模型怎么决定调哪个工具", "fundamentals", 14, 14, "字节、阿里、腾讯、百度", "复核重读 24 人 / 26 场"),
    28: QuestionMeta(28, "28-loop-prevention", "死循环怎么防：没到步数上限，怎么发现它在转圈", "production", 11, 12, "字节、阿里", "复核重读 23 人 / 28 场"),
    29: QuestionMeta(29, "29-design-an-agent", "从零设计一个 Agent：场景题按什么顺序答", "synthesis", 11, 11, "网易、百度", "复核重读 29 人 / 33 场"),
    # 新增题：作者数 / 场次取自 2026-10-19 至 12-20 的样本，和题单的 332 场不是同一批
    30: QuestionMeta(30, "30-harness-internals", "主流 Harness 底层差异：同样的循环，各家到底改了哪几层", "synthesis", 28, 41, "字节等", supplement=True),
    31: QuestionMeta(31, "31-spec-driven-development", "SDD 规格驱动开发：先立可验收契约，再让 AI 写代码", "synthesis", 13, 15, "分布较散", supplement=True),
    32: QuestionMeta(32, "32-long-running-tasks-and-resume", "长程任务与断点续跑：挂了或等人审批，怎么安全续上", "production", 19, 23, "小红书、科大讯飞", supplement=True),
    33: QuestionMeta(33, "33-java-go-agent-frameworks", "Java 和 Go 做 Agent：Spring AI、Eino 与 Agent SDK 怎么选", "architecture", 16, 18, "字节、小红书、阿里", supplement=True),
}

SUPPLEMENT_SAMPLE = "2026-10-19 至 12-20 样本"
SUPPLEMENT_SAMPLE_DETAIL = "444 场、225 位作者，其中核心 Agent 与 AI 岗 284 场、149 位作者"
# 有独立详解的题目（第 25 题并入第 02 篇，没有单独的源文件）
ARTICLE_NUMS = [n for n in sorted(QUESTIONS) if n != 25]

MODULE_NAME_MAP = {m_id: m_title for m_id, m_title, _ in MODULES}
MODULE_NEIGHBORS: dict[int, tuple[int | None, int | None]] = {}
for _, _, q_list in MODULES:
    # exclude 25 from standalone module chain unless needed, keep real articles
    real_qs = [q for q in q_list if q != 25]
    for idx, q in enumerate(real_qs):
        prev_q = real_qs[idx - 1] if idx > 0 else None
        next_q = real_qs[idx + 1] if idx + 1 < len(real_qs) else None
        MODULE_NEIGHBORS[q] = (prev_q, next_q)


def parse_frontmatter(raw: str) -> tuple[dict[str, str], str]:
    if not raw.startswith("---"):
        return {}, raw
    parts = raw.split("---", 2)
    if len(parts) < 3:
        return {}, raw
    fm_raw, body = parts[1], parts[2]
    meta: dict[str, str] = {}
    for line in fm_raw.splitlines():
        m = re.match(r"^([a-zA-Z0-9_]+):\s*(.*)$", line)
        if m:
            key, val = m.group(1), m.group(2).strip().strip('"').strip("'")
            meta[key] = val
    return meta, body.lstrip("\n")


def optimize_and_copy_image(src_jpg: Path, dst_jpg: Path, max_kb: int = 320) -> None:
    """拷贝 JPG；若体积较大且存在无损源 PNG，从源 PNG 以 4:4:4 (subsampling=0) 导出高锐度轻量 JPG。"""
    dst_jpg.parent.mkdir(parents=True, exist_ok=True)
    src_png = src_jpg.with_suffix(".png")
    size_kb = src_jpg.stat().st_size / 1024

    if size_kb <= max_kb:
        shutil.copy2(src_jpg, dst_jpg)
        return

    source_for_encode = src_png if src_png.exists() else src_jpg
    with Image.open(source_for_encode) as im:
        if im.mode in ("RGBA", "P"):
            im = im.convert("RGB")
        im.save(dst_jpg, format="JPEG", quality=82, optimize=True, progressive=True, subsampling=0)

    # 若重编码后反而更大，保留原 JPG
    if dst_jpg.stat().st_size > src_jpg.stat().st_size:
        shutil.copy2(src_jpg, dst_jpg)


def extract_caption_from_filename(fname: str, q_num: int) -> str:
    stem = Path(fname).stem
    # e.g. 20261109-Agent高频题18-MCP原理与传输协议-配图1-一次路线查询的往返
    m = re.search(r"配图\d+-(.+)$", stem)
    if m:
        return m.group(1)
    return f"Agent 高频题 {q_num:02d} 配图"


def link_plain_question_refs(text: str, cur_num: int | None, prefix: str) -> str:
    """将普通文本中的「第 X 题」和「第 X、Y 题」自动转为内部 Markdown 链接，跳过代码块、标题与已有链接。"""
    protected_pattern = re.compile(r"(\[[^\]]*\]\([^)]*\)|`[^`]*`|<[^>]+>|https?://\S+)")

    def replace_in_plain(seg: str) -> str:
        # 先处理并列引用：第 7、27 题
        def repl_pair(m: re.Match[str]) -> str:
            n1, sep, n2 = int(m.group(1)), m.group(2), int(m.group(3))
            if n1 in QUESTIONS and n2 in QUESTIONS and n1 != cur_num and n2 != cur_num:
                p1 = f"{prefix}{QUESTIONS[n1].slug}.md"
                p2 = f"{prefix}{QUESTIONS[n2].slug}.md"
                return f"[第 {m.group(1)}]({p1}){sep}[{m.group(3)} 题]({p2})"
            return m.group(0)

        seg = re.sub(r"第\s*(\d+)\s*([、，和与])\s*(\d+)\s*题", repl_pair, seg)

        # 再处理单个引用：第 N 题 / 第 N 篇（排除「题单第 N 题」「系列第 N 题」及已在链接内的文本）
        def repl_single(m: re.Match[str]) -> str:
            num_str = m.group(1)
            unit = m.group(2)
            n = int(num_str)
            if n not in QUESTIONS or n == cur_num:
                return m.group(0)
            target = f"{prefix}{QUESTIONS[n].slug}.md"
            return f"[第 {num_str} {unit}]({target})"

        seg = re.sub(r"(?<![单列\[\d])第\s*(\d+)\s*(题|篇)", repl_single, seg)
        return seg

    out_lines: list[str] = []
    in_fence = False
    for line in text.splitlines():
        stripped = line.lstrip()
        if stripped.startswith("```"):
            in_fence = not in_fence
            out_lines.append(line)
            continue
        if in_fence or stripped.startswith("#") or stripped.startswith("> [🏠") or stripped.startswith("<summary"):
            out_lines.append(line)
            continue

        parts = protected_pattern.split(line)
        for i in range(0, len(parts), 2):
            parts[i] = replace_in_plain(parts[i])
        out_lines.append("".join(parts))

    return "\n".join(out_lines)


def build_question_25_page() -> str:
    return """# Agent 高频题 25. 怎么保证 AI 生成代码的质量

> [🏠 返回总目录](../README.md) ｜ [📋 完整题单](../00-question-bank.md) ｜ 模块：**八、综合实战与系统设计** ｜ 题单考频：**#25**（16 位作者 / 18 场；重扫「怎么把关」58 人 / 67 场）

在真实面试中，「怎么保证 AI 生成代码的质量」几乎总是顺着「平时怎么用 AI Coding 工具」连着追问的，因此本题的完整详解已并入 **[02｜平时用哪些 AI Coding 工具，怎么用](./02-ai-coding.md)** 的**「三、能把关：AI 写的代码谁负责」**一节。

👉 **[点击直接前往第 02 题阅读完整详解](./02-ai-coding.md)**

## 面试常见问法

- 「怎么保证 AI 生成代码的质量？」
- 「AI 审查完说没问题，这个结论可靠吗？」
- 「怎么避免 AI 生成的代码污染主分支？」
- 「为什么 AI 写的代码能跑，逻辑却很烂？」
- 「AI 生成的代码多到人看不过来，人工审查重点看什么？」

## 两分钟速答要点

1. **生成前先把边界收窄**：先对齐方案、接口和改动范围再让 AI 动手，一次只改一小块；把构建命令、测试命令、禁动目录写进 `AGENTS.md` / `CLAUDE.md`。
2. **确定性门禁交给工具（Hooks / CI）**：格式化、类型检查、Lint、单测、安全扫描自动化拦截，不靠提示词自觉。
3. **AI 自审与交叉审查**：开新会话（无生成上下文偏见）或换不同模型只看 diff 做初筛，但 AI 审查只能抓明显漏项，不能替代最终责任人。
4. **人工 Review 抓高风险区**：重点看数据结构与接口契约、权限鉴权与边界条件、并发/幂等/事务、外部依赖以及测试本身有没有写假（比如为了过单测把断言删了）。

## 代表面经出处

- [网易互娱 AI应用开发 日常实习](https://www.nowcoder.com/feed/main/detail/683ffea1ead24f8d8539f6bab3b7b361)（10-16）· [字节跳动ai-agent一面-10.9](https://www.nowcoder.com/feed/main/detail/508d61746d7542de84312ca845a1f087)（10-15）· [科大讯飞 Agent开发 一面](https://www.nowcoder.com/feed/main/detail/ec89f399f5e24573a019238282a9b912)（09-25）· [高德地图 agent开发 二面](https://www.nowcoder.com/feed/main/detail/0208597586e744c884bdc571dc441fad)（08-24）

---

**系列导航**
- 按题号：⬅️ 上一题：[24｜工具很多怎么选对](./24-tool-selection-at-scale.md) ｜ 🏠 [返回总目录](../README.md) ｜ ➡️ 下一题：[26｜System Prompt 怎么设计、怎么调](./26-system-prompt-design.md)
- 同模块（八、综合实战与系统设计）：⬅️ 上一篇：[02｜平时用哪些 AI Coding 工具，怎么用](./02-ai-coding.md) ｜ ➡️ 下一篇：[30｜主流 Harness 底层差异](./30-harness-internals.md)
"""


def main() -> None:
    parser = argparse.ArgumentParser(description="Export Agent Interview Series from Obsidian Vault to GitHub Repo.")
    parser.add_argument("--vault", type=Path, default=Path(__file__).resolve().parents[2] / "x-articles", help="Path to x-articles Vault")
    parser.add_argument("--out", type=Path, default=Path(__file__).resolve().parents[1], help="Path to output GitHub repo")
    args = parser.parse_args()

    vault: Path = args.vault.resolve()
    out_dir: Path = args.out.resolve()
    assets_src = vault / "40_Assets"

    q_out_dir = out_dir / "questions"
    img_out_dir = out_dir / "assets" / "images"
    cheat_out_dir = out_dir / "cheatsheets"
    csv_out_dir = out_dir / "data" / "hits"

    for d in (q_out_dir, img_out_dir, cheat_out_dir, csv_out_dir):
        d.mkdir(parents=True, exist_ok=True)

    # 1. 扫描全部源文件（题单、合集、各题详解）并建立 X status/article ID -> 目标文件映射
    md_files = sorted(glob.glob(str(vault / "30_Published" / "*" / "2026*Agent高频*.md")))
    expected_md = len(ARTICLE_NUMS) + 2  # 各题详解 + 题单 + 合集
    if len(md_files) != expected_md:
        raise RuntimeError(f"Expected {expected_md} markdown files, found {len(md_files)}")

    bank_src: Path | None = None
    collection_src: Path | None = None
    question_srcs: dict[int, Path] = {}
    x_id_to_target: dict[str, str] = {}  # id -> logical target ("README", "BANK", or "Q:NN")
    question_x_info: dict[int, tuple[str, str]] = {}  # q_num -> (status_url, published_at)
    bank_x_info: tuple[str, str] = ("", "")

    for f_str in md_files:
        p = Path(f_str)
        raw = p.read_text(encoding="utf-8")
        fm, _ = parse_frontmatter(raw)
        source_url = fm.get("source", "")
        pub_date = fm.get("published_at") or fm.get("published") or ""
        m_id = re.search(r"/(?:status|article)/(\d+)", source_url)
        x_id = m_id.group(1) if m_id else ""

        if "面试题单" in p.name:
            bank_src = p
            if x_id:
                x_id_to_target[x_id] = "BANK"
            bank_x_info = (source_url, pub_date)
        elif "面试题合集" in p.name:
            collection_src = p
            if x_id:
                x_id_to_target[x_id] = "README"
        else:
            m_q = re.search(r"Agent高频题(\d+)", p.name)
            if not m_q:
                raise RuntimeError(f"Cannot parse question number from {p.name}")
            q_num = int(m_q.group(1))
            question_srcs[q_num] = p
            if x_id:
                x_id_to_target[x_id] = f"Q:{q_num}"
            question_x_info[q_num] = (source_url, pub_date)

    assert bank_src and collection_src, "Missing question bank or collection markdown"
    assert sorted(question_srcs) == ARTICLE_NUMS, f"Question files mismatch: got {sorted(question_srcs)}"

    # 拷贝合集总封面
    collection_cover_src = assets_src / "20261027-Agent高频面试题合集-cover.jpg"
    if collection_cover_src.exists():
        optimize_and_copy_image(collection_cover_src, out_dir / "assets" / "cover-collection.jpg", max_kb=600)

    # 2. 拷贝并重命名各题的样本命中表 CSV
    csv_map: dict[int, tuple[str, int]] = {}  # q_num -> (csv_filename, row_count)
    for csv_path_str in sorted(glob.glob(str(assets_src / "*Agent高频题*命中表.csv"))):
        cp = Path(csv_path_str)
        m_q = re.search(r"Agent高频题(\d+)", cp.name)
        if not m_q:
            continue
        q_num = int(m_q.group(1))
        suffix = "-rescan" if "重扫" in cp.name else ""
        dst_name = f"{QUESTIONS[q_num].slug}{suffix}.csv"
        dst_csv = csv_out_dir / dst_name
        shutil.copy2(cp, dst_csv)
        with open(cp, encoding="utf-8") as fp:
            rows = max(0, sum(1 for _ in fp) - 1)
        csv_map[q_num] = (dst_name, rows)

    def resolve_x_links(body_text: str, from_questions_dir: bool) -> str:
        def repl_url(m: re.Match[str]) -> str:
            xid = m.group(1)
            target = x_id_to_target.get(xid)
            if not target:
                return m.group(0)
            if target == "README":
                return "../README.md" if from_questions_dir else "./README.md"
            if target == "BANK":
                return "../00-question-bank.md" if from_questions_dir else "./00-question-bank.md"
            if target.startswith("Q:"):
                qn = int(target.split(":")[1])
                slug = QUESTIONS[qn].slug
                return f"./{slug}.md" if from_questions_dir else f"./questions/{slug}.md"
            return m.group(0)

        return re.sub(r"https://x\.com/cxjwin/(?:status|article)/(\d+)", repl_url, body_text)

    # 3. 转换逐题详解
    cheatsheet_records: list[tuple[int, str, str]] = []  # (q_num, short_title, filename)
    img_count = 0

    all_real_q_nums = sorted(question_srcs.keys())
    for idx, q_num in enumerate(all_real_q_nums):
        src_path = question_srcs[q_num]
        q_meta = QUESTIONS[q_num]
        _, body = parse_frontmatter(src_path.read_text(encoding="utf-8"))

        # 先统一将 ![[...]] 转为标准 ![alt](path) 便于统一处理
        def obs_img_repl(m: re.Match[str]) -> str:
            inner = m.group(1).split("|")[0].strip()
            return f"![]({inner})"

        body = re.sub(r"!\[\[([^\]]+)\]\]", obs_img_repl, body)

        # 处理所有图片引用
        fig_idx = 0
        new_lines: list[str] = []
        for line in body.splitlines():
            m_img = re.match(r"^\s*!\[([^\]]*)\]\(([^)]+)\)\s*$", line)
            if m_img:
                alt_txt, raw_img_path = m_img.group(1).strip(), m_img.group(2).strip()
                img_basename = os.path.basename(raw_img_path)
                src_img = assets_src / img_basename
                if not src_img.exists() and src_img.with_suffix(".jpg").exists():
                    src_img = src_img.with_suffix(".jpg")
                if not src_img.exists():
                    raise FileNotFoundError(f"Missing image {img_basename} referenced in {src_path.name}")

                # 跳过单篇顶部重复的 5:2 封面图
                if "-cover." in img_basename:
                    continue

                # 文末「面试答法」竖版长图：归入 cheatsheets/ 并在正文折叠
                if "面试答法" in img_basename:
                    cheat_fname = f"{q_meta.slug}-cheatsheet.jpg"
                    optimize_and_copy_image(src_img, cheat_out_dir / cheat_fname, max_kb=650)
                    cheatsheet_records.append((q_num, q_meta.short_title, cheat_fname))
                    new_lines.extend([
                        "<details>",
                        f"<summary>📱 <b>点击展开本题「一图速记卡」</b>（适合存手机考前速览，全部卡片见 <a href=\"../cheatsheets/README.md\">速记卡合集</a>）</summary>",
                        "",
                        f"![Agent 高频题 {q_num:02d} 面试答法速记卡](../cheatsheets/{cheat_fname})",
                        "",
                        "</details>",
                    ])
                    img_count += 1
                    continue

                fig_idx += 1
                fig_fname = f"{q_meta.slug}-fig{fig_idx}.jpg"
                optimize_and_copy_image(src_img, img_out_dir / fig_fname, max_kb=300)
                caption = alt_txt or extract_caption_from_filename(img_basename, q_num)
                new_lines.append(f"![{caption}](../assets/images/{fig_fname})")
                img_count += 1
                continue

            # 剥离原有的旧版「系列导航」单行，统一放到页面最底部
            if line.strip().startswith("**系列导航**"):
                continue

            new_lines.append(line)

        cleaned_body = "\n".join(new_lines)
        # 压缩移除封面后可能留下的连续 3+ 空行
        cleaned_body = re.sub(r"\n{3,}", "\n\n", cleaned_body).strip()

        # 在 H1 标题下方注入顶部面包屑与元数据栏
        mod_title = MODULE_NAME_MAP[q_meta.module_id]
        if q_meta.supplement:
            freq_str = f"新增题（{SUPPLEMENT_SAMPLE}）：**{q_meta.authors} 位作者 / {q_meta.sessions} 场**"
        else:
            freq_str = f"题单考频：**#{q_num:02d}**（{q_meta.authors} 位作者 / {q_meta.sessions} 场"
            if q_meta.rescan_note:
                freq_str += f"；{q_meta.rescan_note}"
            freq_str += "）"
        top_bar = f"> [🏠 返回总目录](../README.md) ｜ [📋 完整题单](../00-question-bank.md) ｜ 模块：**{mod_title}** ｜ {freq_str}"

        lines_after_h1 = cleaned_body.splitlines()
        if lines_after_h1 and lines_after_h1[0].startswith("# "):
            h1_line = lines_after_h1[0]
            rest = "\n".join(lines_after_h1[1:]).lstrip("\n")
            cleaned_body = f"{h1_line}\n\n{top_bar}\n\n{rest}"

        # 替换本系列 X 链接 & 纯文本「第 N 题」内链
        cleaned_body = resolve_x_links(cleaned_body, from_questions_dir=True)
        cleaned_body = link_plain_question_refs(cleaned_body, cur_num=q_num, prefix="./")

        # 如果存在 CSV 样本表，在「## 出处」下方插入数据集直达提示
        if q_num in csv_map:
            csv_fname, csv_rows = csv_map[q_num]
            csv_callout = (
                f"## 出处\n\n"
                f"> 📊 **开源样本表**：本题复核整理的 **{csv_rows} 条**面经命中记录（含发帖日期、标题、牛客原帖链接、脱敏作者哈希与问法分类）已开源，见 [`data/hits/{csv_fname}`](../data/hits/{csv_fname})。"
            )
            cleaned_body = cleaned_body.replace("## 出处", csv_callout, 1)

        # 构建统一的底部双向导航（按题号 + 按同主题模块 + 首发讨论链接）
        prev_num = all_real_q_nums[idx - 1] if idx > 0 else None
        next_num = all_real_q_nums[idx + 1] if idx + 1 < len(all_real_q_nums) else None
        prev_link = (
            f"⬅️ 上一题：[{prev_num:02d}｜{QUESTIONS[prev_num].short_title}](./{QUESTIONS[prev_num].slug}.md)"
            if prev_num
            else "⬅️ 上一题：[00｜Agent 高频面试题单](../00-question-bank.md)"
        )
        next_link = (
            f"➡️ 下一题：[{next_num:02d}｜{QUESTIONS[next_num].short_title}](./{QUESTIONS[next_num].slug}.md)"
            if next_num
            else "➡️ 下一篇：[简历与项目自查清单](../self-check.md)"
        )

        mod_prev, mod_next = MODULE_NEIGHBORS[q_num]
        mod_parts = []
        if mod_prev:
            mod_parts.append(f"⬅️ 同模块上一篇：[{mod_prev:02d}｜{QUESTIONS[mod_prev].short_title}](./{QUESTIONS[mod_prev].slug}.md)")
        if mod_next:
            mod_parts.append(f"➡️ 同模块下一篇：[{mod_next:02d}｜{QUESTIONS[mod_next].short_title}](./{QUESTIONS[mod_next].slug}.md)")
        mod_nav_line = f"- **同模块（{mod_title}）**：" + (" ｜ ".join(mod_parts) if mod_parts else "本篇为该模块唯一单列详解")

        x_url, pub_date = question_x_info.get(q_num, ("", ""))
        x_line = (
            f"- **原文与讨论**：首发于 X（[@cxjwin](https://x.com/cxjwin)，{pub_date}）· [查看原帖与评论区]({x_url})"
            if x_url
            else ""
        )

        footer = "\n\n---\n\n**系列导航**\n"
        footer += f"- **按题号顺序**：{prev_link} ｜ 🏠 [返回总目录](../README.md) ｜ {next_link}\n"
        footer += f"{mod_nav_line}\n"
        if x_line:
            footer += f"{x_line}\n"

        final_md = cleaned_body.rstrip() + footer
        (q_out_dir / f"{q_meta.slug}.md").write_text(final_md, encoding="utf-8")

    # 写入第 25 题引导页
    (q_out_dir / "25-ai-code-quality.md").write_text(build_question_25_page(), encoding="utf-8")

    # 4. 转换 00-question-bank.md（完整题单）
    _, bank_body = parse_frontmatter(bank_src.read_text(encoding="utf-8"))
    # 裁掉内部备注
    bank_body = re.split(r"^##\s+库内备注", bank_body, flags=re.M)[0].rstrip()
    # 移除单篇封面图
    bank_body = re.sub(r"!\[\[[^\]]*cover[^\]]*\]\]\s*", "", bank_body)
    # 替换 X 链接 -> 本地路径
    bank_body = resolve_x_links(bank_body, from_questions_dir=False)
    bank_body = bank_body.replace("[合集](./README.md)", "[合集总目录](./README.md)")

    # 给「一、总览」里的 29 行题目自动加上指向对应详解的链接
    bank_lines: list[str] = []
    for line in bank_body.splitlines():
        m_row = re.match(r"^\|\s*(\d+)\s*\|\s*([^|]+?)\s*\|\s*(\d+)\s*\|\s*(\d+)\s*\|\s*([^|]+?)\s*\|$", line)
        if m_row:
            rn = int(m_row.group(1))
            r_title, r_auth, r_sess, r_comp = m_row.group(2), m_row.group(3), m_row.group(4), m_row.group(5)
            if rn in QUESTIONS:
                target_md = f"./questions/{QUESTIONS[rn].slug}.md"
                line = f"| {rn:02d} | [{r_title}]({target_md}) | {r_auth} | {r_sess} | {r_comp} |"
        bank_lines.append(line)

    bank_body = "\n".join(bank_lines)
    bank_body = re.sub(r"\n{3,}", "\n\n", bank_body).strip()

    # 注入顶部导航栏与底部栏
    b_lines = bank_body.splitlines()
    if b_lines and b_lines[0].startswith("# "):
        bank_top = "> [🏠 返回总目录](./README.md) ｜ [🩺 简历自查清单](./self-check.md) ｜ [📱 速记卡合集](./cheatsheets/README.md) ｜ [📊 开源样本表](./data/README.md)"
        bank_body = f"{b_lines[0]}\n\n{bank_top}\n\n" + "\n".join(b_lines[1:]).lstrip("\n")

    supp = [QUESTIONS[n] for n in ARTICLE_NUMS if QUESTIONS[n].supplement]
    if supp:
        supp_lines = [
            "",
            "",
            f"## 题单之后的新增题（{SUPPLEMENT_SAMPLE}）",
            "",
            f"上面的题单统计到 2026-10-18 为止。之后两个月（2026-10-19 至 12-20）的牛客一手面经又过了一遍，共 {SUPPLEMENT_SAMPLE_DETAIL}。"
            f"从这批面经里另外整理出 {len(supp)} 道题，各写了一篇详解。两段样本的时间和底数不同，下面的作者数、场次不和上面的排名混排。",
            "",
            "| # | 题目 | 作者 | 场次 | 样本表 |",
            "|---:|---|---:|---:|---|",
        ]
        for qm in supp:
            csv_cell = f"[`{csv_map[qm.num][0]}`](./data/hits/{csv_map[qm.num][0]})" if qm.num in csv_map else "—"
            supp_lines.append(f"| {qm.num:02d} | [{qm.short_title}](./questions/{qm.slug}.md) | {qm.authors} | {qm.sessions} | {csv_cell} |")
        bank_body += "\n".join(supp_lines)

    bx_url, bx_date = bank_x_info
    bank_footer = (
        "\n\n---\n\n"
        "**系列导航**\n"
        "- 🏠 [返回总目录](./README.md) ｜ ➡️ 开始第一题：[01｜讲讲你的 RAG 链路](./questions/01-rag-pipeline.md) ｜ ➡️ 按概念入门：[21｜怎么理解 Agent](./questions/21-what-is-an-agent.md)\n"
        f"- **原文与讨论**：首发于 X（[@cxjwin](https://x.com/cxjwin)，{bx_date}）· [查看原帖]({bx_url})\n"
    )
    (out_dir / "00-question-bank.md").write_text(bank_body + bank_footer, encoding="utf-8")

    # 5. 生成 cheatsheets/README.md（一图速记卡合集）
    cheat_md_lines = [
        "# 📱 Agent 高频面试题：一图速记卡合集",
        "",
        "> [🏠 返回总目录](../README.md) ｜ [📋 完整题单](../00-question-bank.md) ｜ [🩺 简历自查清单](../self-check.md)",
        "",
        f"这里汇总了系列中 **{len(cheatsheet_records)} 道题**文末配套的「面试答法」竖版速记长图（每张包含：**两分钟回答主线 + 项目准备要点 + 高频失分点**），方便拷贝到手机相册在面试前快速过一遍。",
        "",
        "> 注：第 01 题（RAG 链路）、第 02 题（AI Coding，含第 25 题）与第 15 题（RAG 排查）发布较早，未单独绘制竖版长图，可直接阅读对应文章末节的「面试怎么答」文字版。",
        "",
        "## 按主题快速跳转",
        "",
    ]
    cheat_lookup = {qn: (st, fn) for qn, st, fn in cheatsheet_records}
    for _, mod_title, q_list in MODULES:
        items = []
        for qn in q_list:
            if qn in cheat_lookup:
                items.append(f"[{qn:02d} {QUESTIONS[qn].short_title.split('：')[0]}](#q{qn:02d})")
            elif qn != 25:
                items.append(f"[{qn:02d} 文字版](../questions/{QUESTIONS[qn].slug}.md)")
        cheat_md_lines.append(f"- **{mod_title}**：" + " · ".join(items))

    cheat_md_lines.extend(["", "---", ""])
    for qn, st, fn in sorted(cheatsheet_records, key=lambda x: x[0]):
        slug = QUESTIONS[qn].slug
        cheat_md_lines.extend([
            f"## <a id=\"q{qn:02d}\"></a>{qn:02d}｜{st}",
            "",
            f"📖 完整详解：[`questions/{slug}.md`](../questions/{slug}.md)",
            "",
            f"![{qn:02d} {st} 面试答法](./{fn})",
            "",
            "---",
            "",
        ])
    (cheat_out_dir / "README.md").write_text("\n".join(cheat_md_lines).rstrip() + "\n", encoding="utf-8")

    # 6. 生成 data/README.md（脱敏样本命中表说明与目录）
    total_rows = sum(r for _, r in csv_map.values())
    data_md_lines = [
        "# 📊 面经样本命中表数据集（脱敏版）",
        "",
        "> [🏠 返回总目录](../README.md) ｜ [📋 完整题单与统计方法](../00-question-bank.md)",
        "",
        f"本目录收录了撰写各篇详解时人工逐篇复核整理的 **{len(csv_map)} 张面经样本命中表**（共 **{total_rows:,} 条**命中记录），用于支撑每篇开头的「追问方向考频表」与文末「出处」。",
        "",
        "## 字段与隐私合规说明",
        "",
        "每张 CSV 包含以下 5 列：",
        "",
        "| 字段 | 说明 |",
        "|---|---|",
        "| `发帖日期` | 牛客原帖发布日期（第 01～29 题：2026-08-18 至 2026-10-18 秋招季；第 30～33 题：2026-10-19 至 2026-12-20） |",
        "| `标题` | 原帖标题（用于识别公司、岗位方向与面试轮次） |",
        "| `链接` | 牛客网原帖 URL（可点击回溯核对上下文） |",
        "| `作者（哈希）` | 发帖人标识经单向哈希截断后的匿名串，仅用于「同一作者发多帖只计一次独立作者数」去重 |",
        "| `问法分类` | 该场面试中的追问归入对应详解的哪一个子方向 |",
        "",
        "- **不搬运原文**：数据集仅记录元数据、分类标签与原帖链接，不存储面经正文内容。",
        "- **两套统计底数说明**：「题单」数字是在筛选后的 332 场 Agent/AI 应用相关面经中按关键词归类并按独立作者去重；撰写各篇详解时，在保留链接的样本池（231 场～516 篇，其中第 02、09、10 题做过不限岗位的全量重扫）中进行了人工重读，补入了不带显式关键词的问法并剔除了后端同名八股噪声，因此两套数字分列展示、不直接相加。",
        f"- **新增题用的是另一段样本**：第 30～33 题取自 2026-10-19 至 12-20 的牛客一手面经（{SUPPLEMENT_SAMPLE_DETAIL}），发帖时间在题单样本之后，数字不和前 29 题的两套底数混排。",
        "- 第 01 题（RAG 链路）与第 15 题（RAG 排查）成稿最早，出处已列于对应文章末尾，未单独导出命中表 CSV。",
        "",
        "## 文件清单",
        "",
        "| 题号 | 题目 | 数据文件 | 命中记录行数 | 对应详解 |",
        "|---|---|---|---:|---|",
    ]
    for qn in sorted(csv_map.keys()):
        fname, r_cnt = csv_map[qn]
        q_meta = QUESTIONS[qn]
        note = "（不限岗重扫）" if qn == 2 else ("（新增题）" if q_meta.supplement else "")
        data_md_lines.append(
            f"| {qn:02d} | {q_meta.short_title}{note} | [`hits/{fname}`](./hits/{fname}) | {r_cnt} | [查看详解](../questions/{q_meta.slug}.md) |"
        )

    (out_dir / "data" / "README.md").write_text("\n".join(data_md_lines) + "\n", encoding="utf-8")

    # 统计体积
    total_img_bytes = sum(p.stat().st_size for p in (out_dir / "assets").rglob("*.jpg")) + sum(
        p.stat().st_size for p in cheat_out_dir.rglob("*.jpg")
    )
    print(f"✅ Synced {len(question_srcs)} question articles + 00-question-bank + Q25 redirect page.")
    print(f"✅ Exported {img_count} article/cheatsheet images + 1 cover ({total_img_bytes / (1024*1024):.1f} MB total).")
    print(f"✅ Exported {len(csv_map)} CSV hit tables ({total_rows} total rows).")


if __name__ == "__main__":
    main()
