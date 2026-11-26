import { useState, useRef, useEffect } from 'react'
import { Send, Loader2, Trash2, BookOpen } from 'lucide-react'
import ReactMarkdown from 'react-markdown'
import remarkGfm from 'remark-gfm'
import { sendChat, clearSession, type ChatResponse, type SourceDocument } from '@/api/client'
import { cn } from '@/lib/utils'

// 答案正文是 markdown（标题/列表/代码块/SQL 表格），直接当纯文本会露出 ### 和 ```。
// 用 tailwind 类名手工排版，不引入 typography 插件。
const MD_COMPONENTS = {
  h1: (p: any) => <h3 className="text-base font-semibold mt-3 mb-1" {...p} />,
  h2: (p: any) => <h4 className="text-sm font-semibold mt-3 mb-1" {...p} />,
  h3: (p: any) => <h5 className="text-sm font-semibold mt-2 mb-1" {...p} />,
  h4: (p: any) => <h6 className="text-sm font-semibold mt-2 mb-1" {...p} />,
  p: (p: any) => <p className="text-sm my-1.5 leading-relaxed" {...p} />,
  ul: (p: any) => <ul className="list-disc pl-5 my-1.5 space-y-0.5 text-sm" {...p} />,
  ol: (p: any) => <ol className="list-decimal pl-5 my-1.5 space-y-0.5 text-sm" {...p} />,
  li: (p: any) => <li className="leading-relaxed" {...p} />,
  a: (p: any) => <a className="text-primary underline" target="_blank" rel="noreferrer" {...p} />,
  strong: (p: any) => <strong className="font-semibold" {...p} />,
  blockquote: (p: any) => (
    <blockquote className="border-l-2 border-border pl-3 my-2 text-muted-foreground text-sm" {...p} />
  ),
  code: (p: any) =>
    p.className ? (
      <code className="font-mono text-xs" {...p} />
    ) : (
      <code className="px-1 py-0.5 rounded bg-background/70 font-mono text-[0.85em]" {...p} />
    ),
  pre: (p: any) => (
    <pre className="bg-background/70 rounded-md p-3 my-2 overflow-x-auto text-xs" {...p} />
  ),
  table: (p: any) => (
    <div className="overflow-x-auto my-2">
      <table className="text-xs border-collapse" {...p} />
    </div>
  ),
  th: (p: any) => <th className="border border-border px-2 py-1 bg-background/60 font-medium" {...p} />,
  td: (p: any) => <td className="border border-border px-2 py-1" {...p} />,
  hr: () => <hr className="my-2 border-border/50" />,
} as const

interface Message {
  role: 'user' | 'assistant'
  content: string
  sources?: SourceDocument[]
  latency_ms?: number
  engine?: string
  note?: string
  llama_index_response?: any
  langchain_response?: any
}

const CATEGORIES = [
  'Product-Overview',
  'Product-Concepts',
  'SQL-Statements',
  'Database-Administration',
  'Installation-and-Upgrade',
  'Performance-Tuning',
  'Product-Security',
  'Development-Guide',
]

const ENGINE_OPTIONS = [
  { value: 'gateway', label: '⚡ 网关 + 本地检索', color: 'text-amber-500' },
  { value: 'llama_index', label: '🔵 LlamaIndex', color: 'text-blue-500' },
  { value: 'langchain', label: '🟢 LangChain', color: 'text-green-500' },
  { value: 'both', label: '📊 对比', color: 'text-purple-500' },
]

export default function ChatPage() {
  const [messages, setMessages] = useState<Message[]>([])
  const [input, setInput] = useState('')
  const [loading, setLoading] = useState(false)
  const [engine, setEngine] = useState<'gateway' | 'llama_index' | 'langchain' | 'both'>('gateway')
  const [category, setCategory] = useState<string>('')
  const [sessionId] = useState(`session_${Date.now()}`)
  const scrollRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    scrollRef.current?.scrollTo({ top: scrollRef.current.scrollHeight, behavior: 'smooth' })
  }, [messages])

  const handleSend = async () => {
    if (!input.trim() || loading) return

    const query = input.trim()
    setInput('')
    setMessages(prev => [...prev, { role: 'user', content: query }])
    setLoading(true)

    try {
      const response: ChatResponse = await sendChat(
        query, engine, sessionId, 5, category || undefined
      )

      setMessages(prev => [...prev, {
        role: 'assistant',
        content: response.answer,
        sources: response.sources,
        latency_ms: response.latency_ms,
        engine: response.engine,
        note: response.note,
        llama_index_response: response.llama_index_response,
        langchain_response: response.langchain_response,
      }])
    } catch (err: any) {
      setMessages(prev => [...prev, {
        role: 'assistant',
        content: `❌ 请求失败: ${err.message || '未知错误'}`,
      }])
    } finally {
      setLoading(false)
    }
  }

  const handleClear = async () => {
    await clearSession(sessionId)
    setMessages([])
  }

  return (
    <div className="flex gap-6 h-[calc(100vh-8rem)]">
      {/* 左侧栏 */}
      <div className="w-64 flex-shrink-0 space-y-4">
        {/* 引擎选择 */}
        <div className="rounded-lg border p-4">
          <h3 className="text-sm font-medium mb-3">引擎选择</h3>
          <div className="space-y-1">
            {ENGINE_OPTIONS.map(opt => (
              <button
                key={opt.value}
                onClick={() => setEngine(opt.value as any)}
                className={cn(
                  'w-full text-left px-3 py-2 rounded-md text-sm transition-colors',
                  engine === opt.value
                    ? 'bg-primary/10 text-primary font-medium'
                    : 'hover:bg-secondary text-muted-foreground'
                )}
              >
                {opt.label}
              </button>
            ))}
          </div>
        </div>

        {/* 分类过滤 */}
        <div className="rounded-lg border p-4">
          <h3 className="text-sm font-medium mb-3">分类过滤</h3>
          <div className="space-y-1 max-h-80 overflow-y-auto">
            <button
              onClick={() => setCategory('')}
              className={cn(
                'w-full text-left px-3 py-1.5 rounded-md text-xs transition-colors',
                !category ? 'bg-primary/10 text-primary' : 'hover:bg-secondary text-muted-foreground'
              )}
            >
              全部分类
            </button>
            {CATEGORIES.map(cat => (
              <button
                key={cat}
                onClick={() => setCategory(cat)}
                className={cn(
                  'w-full text-left px-3 py-1.5 rounded-md text-xs transition-colors',
                  category === cat ? 'bg-primary/10 text-primary' : 'hover:bg-secondary text-muted-foreground'
                )}
              >
                {cat.replace(/-/g, ' ')}
              </button>
            ))}
          </div>
        </div>

        {/* 清除会话 */}
        <button
          onClick={handleClear}
          className="w-full flex items-center justify-center gap-2 px-4 py-2 rounded-lg border text-sm text-muted-foreground hover:bg-destructive/10 hover:text-destructive transition-colors"
        >
          <Trash2 className="w-4 h-4" />
          清除对话
        </button>
      </div>

      {/* 右侧聊天区域 */}
      <div className="flex-1 flex flex-col rounded-lg border">
        {/* 消息列表 */}
        <div ref={scrollRef} className="flex-1 overflow-y-auto p-6 space-y-6">
          {messages.length === 0 && (
            <div className="flex flex-col items-center justify-center h-full text-center text-muted-foreground">
              <BookOpen className="w-12 h-12 mb-4 opacity-50" />
              <h2 className="text-lg font-medium mb-2">YashanDB 文档助手</h2>
              <p className="text-sm max-w-md">
                基于崖山数据库官方文档的 AI 问答系统。你可以问我关于 YashanDB 的安装、SQL 语法、性能调优、安全管理等问题。
              </p>
              <div className="mt-6 flex flex-wrap gap-2 justify-center">
                {[
                  'YashanDB 是什么？',
                  '如何创建表？',
                  '如何进行数据备份？',
                  '支持哪些部署形态？',
                ].map(q => (
                  <button
                    key={q}
                    onClick={() => setInput(q)}
                    className="px-3 py-1.5 rounded-full border text-xs hover:bg-secondary transition-colors"
                  >
                    {q}
                  </button>
                ))}
              </div>
            </div>
          )}

          {messages.map((msg, i) => (
            <div key={i} className={cn('flex', msg.role === 'user' ? 'justify-end' : 'justify-start')}>
              <div className={cn(
                'max-w-[80%] rounded-lg p-4',
                msg.role === 'user'
                  ? 'bg-primary text-primary-foreground'
                  : 'bg-secondary'
              )}>
                {msg.content ? (
                  msg.role === 'assistant' ? (
                    <ReactMarkdown remarkPlugins={[remarkGfm]} components={MD_COMPONENTS as any}>
                      {msg.content}
                    </ReactMarkdown>
                  ) : (
                    <p className="text-sm whitespace-pre-wrap">{msg.content}</p>
                  )
                ) : (
                  <p className="text-sm text-muted-foreground">未生成答案，仅返回检索到的原文片段</p>
                )}

                {msg.note && (
                  <p className="mt-2 text-xs text-amber-600 bg-amber-500/10 rounded p-2 break-all">
                    ⚠️ {msg.note}
                  </p>
                )}

                {/* 来源文档 */}
                {msg.sources && msg.sources.length > 0 && (
                  <div className="mt-3 pt-3 border-t border-border/50">
                    <p className="text-xs font-medium mb-2 opacity-70">📎 引用来源:</p>
                    <div className="space-y-2">
                      {msg.sources.map((src, j) => (
                        <div key={j} className="bg-background/50 rounded p-2 text-xs">
                          <div className="flex items-center justify-between mb-1">
                            <span className="font-medium truncate">{src.title}</span>
                            <span className="text-primary ml-2 flex-shrink-0">
                              {(src.score * 100).toFixed(0)}%
                            </span>
                          </div>
                          <p className="text-muted-foreground line-clamp-2">
                            {src.content.replace(/^#{1,6}\s+/gm, '').replace(/```\w*/g, '')}
                          </p>
                        </div>
                      ))}
                    </div>
                    {msg.latency_ms && (
                      <p className="text-xs mt-2 opacity-50">
                        ⏱️ {msg.latency_ms.toFixed(0)}ms
                        {msg.engine && ` · ${msg.engine === 'both' ? '双引擎' : msg.engine === 'llama_index' ? 'LlamaIndex' : msg.engine === 'gateway' ? '网关' : 'LangChain'}`}
                      </p>
                    )}
                  </div>
                )}

                {/* 双引擎对比结果 */}
                {msg.llama_index_response && msg.langchain_response && (
                  <div className="mt-3 pt-3 border-t border-border/50">
                    <p className="text-xs font-medium mb-2 opacity-70">📊 双引擎对比:</p>
                    <div className="grid grid-cols-2 gap-2">
                      <div className="bg-blue-500/10 rounded p-2 text-xs">
                        <p className="font-medium text-blue-500 mb-1">🔵 LlamaIndex ({msg.llama_index_response.latency_ms?.toFixed(0)}ms)</p>
                        <p className="line-clamp-3">{msg.llama_index_response.answer}</p>
                      </div>
                      <div className="bg-green-500/10 rounded p-2 text-xs">
                        <p className="font-medium text-green-500 mb-1">🟢 LangChain ({msg.langchain_response.latency_ms?.toFixed(0)}ms)</p>
                        <p className="line-clamp-3">{msg.langchain_response.answer}</p>
                      </div>
                    </div>
                  </div>
                )}
              </div>
            </div>
          ))}

          {loading && (
            <div className="flex justify-start">
              <div className="bg-secondary rounded-lg p-4">
                <Loader2 className="w-4 h-4 animate-spin" />
              </div>
            </div>
          )}
        </div>

        {/* 输入区域 */}
        <div className="border-t p-4">
          <div className="flex gap-2">
            <input
              value={input}
              onChange={e => setInput(e.target.value)}
              onKeyDown={e => e.key === 'Enter' && !e.shiftKey && handleSend()}
              placeholder="输入你的问题... (Enter 发送)"
              className="flex-1 px-4 py-2 rounded-lg border bg-background focus:outline-none focus:ring-2 focus:ring-primary/50 text-sm"
              disabled={loading}
            />
            <button
              onClick={handleSend}
              disabled={loading || !input.trim()}
              className="px-4 py-2 rounded-lg bg-primary text-primary-foreground hover:bg-primary/90 disabled:opacity-50 transition-colors"
            >
              <Send className="w-4 h-4" />
            </button>
          </div>
        </div>
      </div>
    </div>
  )
}
