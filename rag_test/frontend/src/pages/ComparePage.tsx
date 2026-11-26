import { useState } from 'react'
import { Send, Loader2, Zap, Timer } from 'lucide-react'
import { compareQuery, runBenchmark, type EngineResponse } from '@/api/client'

interface CompareResult {
  query: string
  llama_index: EngineResponse
  langchain: EngineResponse
}

export default function ComparePage() {
  const [query, setQuery] = useState('')
  const [result, setResult] = useState<CompareResult | null>(null)
  const [benchmarkResults, setBenchmarkResults] = useState<any>(null)
  const [loading, setLoading] = useState(false)
  const [benchmarkLoading, setBenchmarkLoading] = useState(false)

  const handleCompare = async () => {
    if (!query.trim() || loading) return
    setLoading(true)
    try {
      const data = await compareQuery(query.trim())
      setResult(data)
    } catch (err) {
      console.error(err)
    } finally {
      setLoading(false)
    }
  }

  const handleBenchmark = async () => {
    setBenchmarkLoading(true)
    try {
      const data = await runBenchmark()
      setBenchmarkResults(data)
    } catch (err) {
      console.error(err)
    } finally {
      setBenchmarkLoading(false)
    }
  }

  return (
    <div className="space-y-6">
      {/* 单条对比 */}
      <div className="rounded-lg border p-6">
        <h2 className="text-lg font-medium mb-4 flex items-center gap-2">
          <Zap className="w-5 h-5 text-purple-500" />
          双引擎对比查询
        </h2>

        <div className="flex gap-2 mb-6">
          <input
            value={query}
            onChange={e => setQuery(e.target.value)}
            onKeyDown={e => e.key === 'Enter' && handleCompare()}
            placeholder="输入问题，同时用两个引擎回答..."
            className="flex-1 px-4 py-2 rounded-lg border bg-background focus:outline-none focus:ring-2 focus:ring-primary/50 text-sm"
            disabled={loading}
          />
          <button
            onClick={handleCompare}
            disabled={loading || !query.trim()}
            className="flex items-center gap-2 px-6 py-2 rounded-lg bg-primary text-primary-foreground hover:bg-primary/90 disabled:opacity-50 text-sm"
          >
            {loading ? <Loader2 className="w-4 h-4 animate-spin" /> : <Send className="w-4 h-4" />}
            对比
          </button>
        </div>

        {result && (
          <div className="grid grid-cols-2 gap-4">
            {/* LlamaIndex */}
            <div className="rounded-lg border border-blue-200 dark:border-blue-900 p-4">
              <div className="flex items-center justify-between mb-3">
                <h3 className="font-medium text-blue-600 dark:text-blue-400">🔵 LlamaIndex</h3>
                <span className="flex items-center gap-1 text-xs text-muted-foreground">
                  <Timer className="w-3 h-3" />
                  {result.llama_index.latency_ms?.toFixed(0)}ms
                </span>
              </div>
              <p className="text-sm whitespace-pre-wrap mb-3">{result.llama_index.answer}</p>
              <div className="space-y-1.5">
                {result.llama_index.sources?.slice(0, 3).map((src, i) => (
                  <div key={i} className="bg-blue-50 dark:bg-blue-950/30 rounded p-2 text-xs">
                    <div className="flex justify-between">
                      <span className="font-medium truncate">{src.title}</span>
                      <span className="text-blue-500 ml-2">{(src.score * 100).toFixed(0)}%</span>
                    </div>
                    <p className="text-muted-foreground line-clamp-1 mt-0.5">{src.content}</p>
                  </div>
                ))}
              </div>
            </div>

            {/* LangChain */}
            <div className="rounded-lg border border-green-200 dark:border-green-900 p-4">
              <div className="flex items-center justify-between mb-3">
                <h3 className="font-medium text-green-600 dark:text-green-400">🟢 LangChain</h3>
                <span className="flex items-center gap-1 text-xs text-muted-foreground">
                  <Timer className="w-3 h-3" />
                  {result.langchain.latency_ms?.toFixed(0)}ms
                </span>
              </div>
              <p className="text-sm whitespace-pre-wrap mb-3">{result.langchain.answer}</p>
              <div className="space-y-1.5">
                {result.langchain.sources?.slice(0, 3).map((src, i) => (
                  <div key={i} className="bg-green-50 dark:bg-green-950/30 rounded p-2 text-xs">
                    <div className="flex justify-between">
                      <span className="font-medium truncate">{src.title}</span>
                      <span className="text-green-500 ml-2">{(src.score * 100).toFixed(0)}%</span>
                    </div>
                    <p className="text-muted-foreground line-clamp-1 mt-0.5">{src.content}</p>
                  </div>
                ))}
              </div>
            </div>
          </div>
        )}
      </div>

      {/* 批量评测 */}
      <div className="rounded-lg border p-6">
        <div className="flex items-center justify-between mb-4">
          <h2 className="text-lg font-medium flex items-center gap-2">
            📊 批量评测
          </h2>
          <button
            onClick={handleBenchmark}
            disabled={benchmarkLoading}
            className="flex items-center gap-2 px-4 py-2 rounded-lg bg-purple-600 text-white hover:bg-purple-700 disabled:opacity-50 text-sm"
          >
            {benchmarkLoading ? <Loader2 className="w-4 h-4 animate-spin" /> : <Zap className="w-4 h-4" />}
            运行评测
          </button>
        </div>

        {benchmarkResults && (
          <div className="space-y-4">
            {/* 汇总 */}
            <div className="grid grid-cols-3 gap-4">
              <div className="rounded-lg bg-muted p-4 text-center">
                <p className="text-2xl font-bold">{benchmarkResults.total_questions}</p>
                <p className="text-xs text-muted-foreground">测试问题数</p>
              </div>
              <div className="rounded-lg bg-blue-50 dark:bg-blue-950/30 p-4 text-center">
                <p className="text-2xl font-bold text-blue-600">{benchmarkResults.llama_index_avg_latency?.toFixed(0)}ms</p>
                <p className="text-xs text-muted-foreground">LlamaIndex 平均延迟</p>
              </div>
              <div className="rounded-lg bg-green-50 dark:bg-green-950/30 p-4 text-center">
                <p className="text-2xl font-bold text-green-600">{benchmarkResults.langchain_avg_latency?.toFixed(0)}ms</p>
                <p className="text-xs text-muted-foreground">LangChain 平均延迟</p>
              </div>
            </div>

            {/* 详细结果 */}
            <div className="rounded-lg border">
              <div className="grid grid-cols-12 gap-2 px-4 py-2 border-b bg-muted/50 text-xs font-medium text-muted-foreground">
                <div className="col-span-4">问题</div>
                <div className="col-span-4">LlamaIndex 回答</div>
                <div className="col-span-2">LL 延迟</div>
                <div className="col-span-2">LC 延迟</div>
              </div>
              {benchmarkResults.results?.map((r: any, i: number) => (
                <div key={i} className="grid grid-cols-12 gap-2 px-4 py-3 border-b text-xs hover:bg-muted/30">
                  <div className="col-span-4 font-medium">{r.question}</div>
                  <div className="col-span-4 text-muted-foreground line-clamp-2">{r.llama_index_answer}</div>
                  <div className="col-span-2 text-blue-600">{r.llama_index_latency_ms?.toFixed(0)}ms</div>
                  <div className="col-span-2 text-green-600">{r.langchain_latency_ms?.toFixed(0)}ms</div>
                </div>
              ))}
            </div>
          </div>
        )}
      </div>
    </div>
  )
}
