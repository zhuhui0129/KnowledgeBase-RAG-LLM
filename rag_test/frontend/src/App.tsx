import { Routes, Route, Link, useLocation } from 'react-router-dom'
import { MessageSquare, FileText, BarChart3, Moon, Sun } from 'lucide-react'
import { useState, useEffect } from 'react'
import ChatPage from './pages/ChatPage'
import DocumentsPage from './pages/DocumentsPage'
import ComparePage from './pages/ComparePage'

function App() {
  const [dark, setDark] = useState(false)
  const location = useLocation()

  useEffect(() => {
    if (dark) {
      document.documentElement.classList.add('dark')
    } else {
      document.documentElement.classList.remove('dark')
    }
  }, [dark])

  const navItems = [
    { path: '/', label: '问答', icon: MessageSquare },
    { path: '/docs', label: '文档', icon: FileText },
    { path: '/compare', label: '对比', icon: BarChart3 },
  ]

  return (
    <div className="min-h-screen bg-background">
      {/* 顶部导航 */}
      <header className="sticky top-0 z-50 w-full border-b bg-background/95 backdrop-blur">
        <div className="container flex h-14 items-center">
          <Link to="/" className="flex items-center gap-2 mr-8">
            <span className="text-xl font-bold bg-gradient-to-r from-blue-600 to-purple-600 bg-clip-text text-transparent">
              🧠 YashanDB 文档助手
            </span>
          </Link>

          <nav className="flex items-center gap-1">
            {navItems.map(({ path, label, icon: Icon }) => (
              <Link
                key={path}
                to={path}
                className={`flex items-center gap-2 px-3 py-2 rounded-md text-sm font-medium transition-colors
                  ${location.pathname === path
                    ? 'bg-primary/10 text-primary'
                    : 'text-muted-foreground hover:text-foreground hover:bg-secondary'
                  }`}
              >
                <Icon className="w-4 h-4" />
                {label}
              </Link>
            ))}
          </nav>

          <div className="flex-1" />

          {/* 暗色模式切换 */}
          <button
            onClick={() => setDark(!dark)}
            className="p-2 rounded-md hover:bg-secondary transition-colors"
          >
            {dark ? <Sun className="w-4 h-4" /> : <Moon className="w-4 h-4" />}
          </button>
        </div>
      </header>

      {/* 路由 */}
      <main className="container py-6">
        <Routes>
          <Route path="/" element={<ChatPage />} />
          <Route path="/docs" element={<DocumentsPage />} />
          <Route path="/compare" element={<ComparePage />} />
        </Routes>
      </main>
    </div>
  )
}

export default App
