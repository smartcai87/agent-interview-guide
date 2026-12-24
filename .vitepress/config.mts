import { posix } from 'node:path'
import { defineConfig } from 'vitepress'

const base = process.env.VITEPRESS_BASE || '/'

const rewrites = {
  'README.md': 'index.md',
  'cheatsheets/README.md': 'cheatsheets/index.md',
  'data/README.md': 'data/index.md'
}

function rewrittenHref(href: string, page: string): string | undefined {
  if (/^(?:[a-z][a-z\d+.-]*:|\/\/|[?#])/i.test(href)) return
  const [, path, suffix] = /^([^?#]*)(.*)$/.exec(href)!
  const source = path.startsWith('/')
    ? posix.normalize(path).slice(1)
    : posix.join(posix.dirname(page), path)
  if (!Object.hasOwn(rewrites, source)) return
  const index = rewrites[source as keyof typeof rewrites]
  return '/' + index.replace(/index\.md$/, '') + suffix
}

export default defineConfig({
  lang: 'zh-CN',
  title: 'Agent 高频面试题指南',
  description: '基于 332 场一手面经统计与 500+ 篇复核：29 道 Agent / AI 应用开发高频面试题单，加 4 道新增题，共 32 篇工程级详解',
  base,
  cleanUrls: true,
  lastUpdated: true,

  rewrites,

  // Keep the Markdown links working on GitHub; rewrite only the Pages output.
  markdown: {
    config(md) {
      md.core.ruler.after('inline', 'rewritten-readme-links', ({ tokens, env }) => {
        const page = env.relativePath
        if (!page) return
        function visit(items: typeof tokens) {
          for (const token of items) {
            if (token.type === 'link_open') {
              const href = token.attrGet('href')
              const route = href && rewrittenHref(href, page)
              if (route) token.attrSet('href', route) // VitePress adds base.
            } else if (token.type === 'html_inline' || token.type === 'html_block') {
              // The card links inside <summary> are HTML, not Markdown links.
              token.content = token.content.replace(
                /(<a\s+[^>]*?\shref\s*=\s*|<a\s+href\s*=\s*)(["'])([^"']+)\2/gi,
                (match, prefix, quote, href) => {
                  const route = rewrittenHref(href, page)
                  return route ? prefix + quote + base.replace(/\/$/, '') + route + quote : match
                }
              )
            }
            if (token.children) visit(token.children)
          }
        }
        visit(tokens)
      })
    }
  },

  ignoreDeadLinks: [
    /\/LICENSE$/,
    /\.csv$/
  ],

  themeConfig: {
    nav: [
      { text: '路线图与总表', link: '/' },
      { text: '00｜完整题单', link: '/00-question-bank' },
      { text: '逐题详解', link: '/questions/01-rag-pipeline' },
      { text: '简历自查清单', link: '/self-check' },
      { text: '一图速记卡', link: '/cheatsheets/' },
      { text: '开源样本表', link: '/data/' }
    ],

    search: {
      provider: 'local',
      options: {
        translations: {
          button: { buttonText: '搜索题目 / 关键词（如 MCP、缓存、幂等）', buttonAriaLabel: '搜索文档' },
          modal: {
            noResultsText: '无法找到相关结果',
            resetButtonTitle: '清除查询条件',
            footer: { selectText: '选择', navigateText: '切换', closeText: '关闭' }
          }
        }
      }
    },

    outline: {
      level: [2, 3],
      label: '本篇大纲'
    },

    docFooter: {
      prev: '上一篇',
      next: '下一篇'
    },

    darkModeSwitchLabel: '外观主题',
    sidebarMenuLabel: '题单目录',
    returnToTopLabel: '回到顶部',

    sidebar: [
      {
        text: '全局导览',
        items: [
          { text: '🏠 首页：路线图与题目总表', link: '/' },
          { text: '📋 00｜完整面试题单与趋势', link: '/00-question-bank' },
          { text: '🩺 简历与项目自查清单', link: '/self-check' },
          { text: '📱 29 张一图速记卡合集', link: '/cheatsheets/' },
          { text: '📊 面经样本命中表数据集', link: '/data/' }
        ]
      },
      {
        text: '一、先搞清 Agent 是什么',
        collapsed: false,
        items: [
          { text: '21｜怎么理解 Agent', link: '/questions/21-what-is-an-agent' },
          { text: '09｜Harness、Agent Loop 与 Runtime', link: '/questions/09-harness-and-agent-loop' },
          { text: '27｜Function Calling 的原理', link: '/questions/27-function-calling' },
          { text: '07｜Skill、MCP、FC 的边界', link: '/questions/07-skill-mcp-fc-boundary' },
          { text: '08｜Skill 怎么设计、怎么按需加载', link: '/questions/08-skill-design' },
          { text: '18｜MCP 原理与传输协议', link: '/questions/18-mcp-protocol' }
        ]
      },
      {
        text: '二、上下文、记忆与成本',
        collapsed: false,
        items: [
          { text: '05｜上下文太长怎么办', link: '/questions/05-long-context' },
          { text: '06｜记忆怎么设计', link: '/questions/06-memory-design' },
          { text: '12｜Token 成本与缓存命中率', link: '/questions/12-token-cost-and-cache' },
          { text: '26｜System Prompt 怎么设计、怎么调', link: '/questions/26-system-prompt-design' }
        ]
      },
      {
        text: '三、架构与编排怎么选',
        collapsed: false,
        items: [
          { text: '23｜Workflow 和 Agent 怎么选', link: '/questions/23-workflow-vs-agent' },
          { text: '14｜ReAct 和 Plan-and-Execute', link: '/questions/14-react-and-plan-execute' },
          { text: '03｜为什么要多 Agent', link: '/questions/03-multi-agent' },
          { text: '17｜意图识别和路由', link: '/questions/17-intent-and-routing' },
          { text: '10｜LangGraph 与 LangChain', link: '/questions/10-langgraph-and-langchain' },
          { text: '33｜Java 和 Go 做 Agent：框架怎么选', link: '/questions/33-java-go-agent-frameworks' }
        ]
      },
      {
        text: '四、让输出靠得住',
        collapsed: false,
        items: [
          { text: '22｜结构化输出：JSON 怎么稳住', link: '/questions/22-structured-output' },
          { text: '24｜工具很多怎么选对', link: '/questions/24-tool-selection-at-scale' },
          { text: '19｜幻觉怎么减少', link: '/questions/19-hallucination-mitigation' }
        ]
      },
      {
        text: '五、上线以后的工程与安全',
        collapsed: false,
        items: [
          { text: '11｜工具调用失败、超时、参数出错', link: '/questions/11-tool-call-failures' },
          { text: '28｜死循环怎么防', link: '/questions/28-loop-prevention' },
          { text: '32｜长程任务与断点续跑', link: '/questions/32-long-running-tasks-and-resume' },
          { text: '16｜流式输出、延迟、并发', link: '/questions/16-streaming-latency-concurrency' },
          { text: '20｜Agent 安全：注入、越权与沙箱', link: '/questions/20-agent-security' }
        ]
      },
      {
        text: '六、RAG 与知识库',
        collapsed: false,
        items: [
          { text: '01｜讲讲你的 RAG 链路', link: '/questions/01-rag-pipeline' },
          { text: '15｜RAG 效果差、召回不准从哪排查', link: '/questions/15-rag-troubleshooting' }
        ]
      },
      {
        text: '七、评测与 bad case 迭代',
        collapsed: false,
        items: [
          { text: '04｜Agent 效果怎么评测', link: '/questions/04-agent-eval' },
          { text: '13｜bad case 怎么定位、怎么回流', link: '/questions/13-bad-case-and-flywheel' }
        ]
      },
      {
        text: '八、综合实战与系统设计',
        collapsed: false,
        items: [
          { text: '02｜平时用哪些 AI Coding 工具', link: '/questions/02-ai-coding' },
          { text: '25｜怎么保证 AI 生成代码的质量', link: '/questions/25-ai-code-quality' },
          { text: '30｜主流 Harness 底层差异', link: '/questions/30-harness-internals' },
          { text: '31｜SDD 规格驱动开发', link: '/questions/31-spec-driven-development' },
          { text: '29｜从零设计一个 Agent（总复习索引）', link: '/questions/29-design-an-agent' }
        ]
      }
    ],

    socialLinks: [
      { icon: 'github', link: 'https://github.com/smartcai87/agent-interview-guide' },
      { icon: 'x', link: 'https://x.com/cxjwin' }
    ],

    footer: {
      message: '正文与配图采用 CC BY-NC-SA 4.0 许可（禁止未授权商用）',
      copyright: 'Copyright © 2026 @cxjwin'
    }
  }
})
