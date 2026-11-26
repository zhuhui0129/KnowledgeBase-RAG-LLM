import { useState, useEffect } from 'react'
import { FileText, RefreshCw, Download, Search } from 'lucide-react'
import { getDocuments, getDocStats, triggerCrawl, triggerReindex } from '@/api/client'

export default function DocumentsPage() {
  const [documents, setDocuments] = useState<any[]>([])
  const [stats, setStats] = useState<any>(null)
  const [loading, setLoading] = useState(true)
  const [category, setCategory] = useState('')
  const [search, setSearch] = useState('')
  const [page, setPage] = useState(1)

  const fetchData = async () => {
    setLoading(true)
    try {
      const [docsData, statsData] = await Promise.all([
        getDocuments(category || undefined, page),
        getDocStats(),
      ])
      setDocuments(docsData.documents || [])
      setStats(statsData)
    } catch (err) {
      console.error('Failed to fetch data:', err)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => { fetchData() }, [category, page])

  const filteredDocs = documents.filter(d =>
    !search || d.title.toLowerCase().includes(search.toLowerCase())
  )

  return (
    <div className="space-y-6">
      {/* 统计卡片 */}
      <div className="grid grid-cols-4 gap-4">
        <StatCard
          label="文档总数"
          value={stats?.total_documents || 0}
          icon={<FileText className="w-5 h-5 text-blue-500" />}
        />
        <StatCard
          label="Chunks 数"
          value={stats?.total_chunks || 0}
          icon={<div className="w-5 h-5 bg-green-500 rounded" />}
        />
        <StatCard
          label="分类数"
          value={Object.keys(stats?.categories || {}).length}
          icon={<div className="w-5 h-5 bg-purple-500 rounded" />}
        />
        <StatCard
          label="最后爬取"
          value={stats?.last_crawl_time ? new Date(stats.last_crawl_time).toLocaleDateString('zh-CN') : '未爬取'}
          icon={<Download className="w-5 h-5 text-orange-500" />}
        />
      </div>

      {/* 操作栏 */}
      <div className="flex items-center gap-4">
        <div className="flex-1 relative">
          <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-muted-foreground" />
          <input
            value={search}
            onChange={e => setSearch(e.target.value)}
            placeholder="搜索文档..."
            className="w-full pl-10 pr-4 py-2 rounded-lg border bg-background focus:outline-none focus:ring-2 focus:ring-primary/50 text-sm"
          />
        </div>

        <select
          value={category}
          onChange={e => setCategory(e.target.value)}
          className="px-4 py-2 rounded-lg border bg-background text-sm"
        >
          <option value="">全部分类</option>
          {Object.entries(stats?.categories || {}).map(([cat, count]: [string, any]) => (
            <option key={cat} value={cat}>{cat} ({count})</option>
          ))}
        </select>

        <button
          onClick={() => triggerCrawl()}
          className="flex items-center gap-2 px-4 py-2 rounded-lg border text-sm hover:bg-secondary transition-colors"
        >
          <Download className="w-4 h-4" />
          爬取文档
        </button>

        <button
          onClick={() => triggerReindex()}
          className="flex items-center gap-2 px-4 py-2 rounded-lg border text-sm hover:bg-secondary transition-colors"
        >
          <RefreshCw className="w-4 h-4" />
          重建索引
        </button>
      </div>

      {/* 分类分布 */}
      {stats?.categories && (
        <div className="rounded-lg border p-4">
          <h3 className="text-sm font-medium mb-3">分类分布</h3>
          <div className="flex flex-wrap gap-2">
            {Object.entries(stats.categories)
              .sort(([, a]: [string, any], [, b]: [string, any]) => (b as number) - (a as number))
              .map(([cat, count]: [string, any]) => (
                <button
                  key={cat}
                  onClick={() => setCategory(cat === category ? '' : cat)}
                  className={`px-3 py-1 rounded-full text-xs transition-colors ${
                    category === cat
                      ? 'bg-primary text-primary-foreground'
                      : 'bg-secondary text-secondary-foreground hover:bg-primary/10'
                  }`}
                >
                  {cat.replace(/-/g, ' ')} ({count})
                </button>
              ))}
          </div>
        </div>
      )}

      {/* 文档列表 */}
      <div className="rounded-lg border">
        <div className="grid grid-cols-12 gap-4 px-4 py-3 border-b bg-muted/50 text-xs font-medium text-muted-foreground">
          <div className="col-span-4">标题</div>
          <div className="col-span-3">分类</div>
          <div className="col-span-2">长度</div>
          <div className="col-span-3">URL</div>
        </div>

        {loading ? (
          <div className="flex items-center justify-center py-12 text-muted-foreground">
            <RefreshCw className="w-5 h-5 animate-spin mr-2" />
            加载中...
          </div>
        ) : filteredDocs.length === 0 ? (
          <div className="flex flex-col items-center justify-center py-12 text-muted-foreground">
            <FileText className="w-8 h-8 mb-2 opacity-50" />
            <p>暂无文档</p>
            <p className="text-xs mt-1">点击"爬取文档"开始获取 YashanDB 文档</p>
          </div>
        ) : (
          <div className="divide-y">
            {filteredDocs.map((doc, i) => (
              <div key={i} className="grid grid-cols-12 gap-4 px-4 py-3 hover:bg-muted/30 transition-colors text-sm">
                <div className="col-span-4 font-medium truncate">{doc.title}</div>
                <div className="col-span-3">
                  <span className="px-2 py-0.5 rounded-full bg-secondary text-xs">
                    {doc.category}
                  </span>
                </div>
                <div className="col-span-2 text-muted-foreground">
                  {(doc.text_length / 1000).toFixed(1)}k 字
                </div>
                <div className="col-span-3">
                  <a
                    href={doc.source_url}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="text-primary hover:underline truncate block text-xs"
                  >
                    {doc.source_url}
                  </a>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  )
}

function StatCard({ label, value, icon }: { label: string; value: string | number; icon: React.ReactNode }) {
  return (
    <div className="rounded-lg border p-4">
      <div className="flex items-center gap-3">
        {icon}
        <div>
          <p className="text-2xl font-bold">{value}</p>
          <p className="text-xs text-muted-foreground">{label}</p>
        </div>
      </div>
    </div>
  )
}
