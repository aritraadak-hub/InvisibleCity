import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { Bot, Send, X } from 'lucide-react'
import { api } from '@/services/api'
import { Button, Input } from '@/components/ui'

const QUICK_PROMPTS = [
  'Which utility records have missing depth?',
  'Which assets need verification?',
  'Summarize the latest excavation assessment.',
  'Which data sources contain the most quality issues?',
]

interface Msg {
  role: 'user' | 'assistant'
  text: string
  highlights?: Record<string, unknown>[]
  links?: { label: string; path: string }[]
  safetyNote?: string
}

export function AssistantDrawer({
  open,
  onClose,
}: {
  open: boolean
  onClose: () => void
}) {
  const [question, setQuestion] = useState('')
  const [loading, setLoading] = useState(false)
  const [messages, setMessages] = useState<Msg[]>([
    {
      role: 'assistant',
      text: 'I am InvisibleCity’s rule-based database assistant. Ask me about live utility assets, missing depth records, quality issues, or excavation assessments. I never fabricate data or declare sites safe.',
    },
  ])
  const navigate = useNavigate()

  if (!open) return null

  const ask = async (text: string) => {
    const trimmed = text.trim()
    if (!trimmed) return
    setMessages((prev) => [...prev, { role: 'user', text: trimmed }])
    setQuestion('')
    setLoading(true)
    try {
      const res = await api.queryAssistant(trimmed)
      setMessages((prev) => [
        ...prev,
        {
          role: 'assistant',
          text: res.answer,
          highlights: res.data_highlights,
          links: res.suggested_links,
          safetyNote: res.safety_note,
        },
      ])
    } catch (err) {
      setMessages((prev) => [
        ...prev,
        { role: 'assistant', text: `Query error: ${(err as Error).message}` },
      ])
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="fixed inset-y-0 right-0 z-50 flex w-full max-w-md flex-col border-l border-slate-200 bg-white shadow-2xl dark:border-cyan-500/20 dark:bg-[#0a1222]">
      <div className="flex items-center justify-between border-b border-slate-200 px-4 py-3 dark:border-slate-800">
        <div className="flex items-center gap-2">
          <Bot className="h-5 w-5 text-cyan-500" />
          <div>
            <div className="text-sm font-semibold">InvisibleCity Data Assistant</div>
            <div className="text-[10px] font-mono text-slate-400">Rule-based · Grounded in PostgreSQL</div>
          </div>
        </div>
        <button onClick={onClose} className="p-1 text-slate-400 hover:text-slate-200 cursor-pointer">
          <X className="h-5 w-5" />
        </button>
      </div>

      <div className="flex-1 overflow-y-auto p-4 space-y-3">
        {messages.map((m, idx) => (
          <div
            key={idx}
            className={`rounded-xl p-3 text-xs leading-relaxed ${
              m.role === 'user'
                ? 'ml-8 bg-cyan-600 text-white'
                : 'mr-4 bg-slate-100 text-slate-800 dark:bg-slate-900 dark:text-slate-200 border border-slate-200 dark:border-slate-800'
            }`}
          >
            <p>{m.text}</p>
            {m.highlights && m.highlights.length > 0 && (
              <div className="mt-2 space-y-1 border-t border-slate-200/70 dark:border-slate-700/70 pt-2 font-mono text-[10px]">
                {m.highlights.slice(0, 6).map((h, i) => (
                  <div key={i} className="truncate opacity-90">
                    • {Object.entries(h).map(([k, v]) => `${k}: ${String(v)}`).join(' | ')}
                  </div>
                ))}
              </div>
            )}
            {m.links && m.links.length > 0 && (
              <div className="mt-2 flex flex-wrap gap-1.5">
                {m.links.map((l) => (
                  <button
                    key={l.path}
                    onClick={() => {
                      navigate(l.path)
                      onClose()
                    }}
                    className="rounded-md bg-cyan-500/15 px-2 py-0.5 text-[10px] font-medium text-cyan-700 dark:text-cyan-300 hover:bg-cyan-500/25 cursor-pointer"
                  >
                    {l.label} →
                  </button>
                ))}
              </div>
            )}
          </div>
        ))}
        {loading && (
          <div className="text-xs text-slate-400 animate-pulse">Querying database records...</div>
        )}
      </div>

      <div className="border-t border-slate-200 p-3 dark:border-slate-800 space-y-2">
        <div className="flex flex-wrap gap-1.5">
          {QUICK_PROMPTS.map((q) => (
            <button
              key={q}
              onClick={() => ask(q)}
              className="rounded-full border border-slate-200 dark:border-slate-700 px-2.5 py-1 text-[10px] text-slate-600 dark:text-slate-300 hover:border-cyan-500 hover:text-cyan-500 cursor-pointer"
            >
              {q}
            </button>
          ))}
        </div>
        <form
          onSubmit={(e) => {
            e.preventDefault()
            ask(question)
          }}
          className="flex gap-2"
        >
          <Input
            value={question}
            onChange={(e) => setQuestion(e.target.value)}
            placeholder="Ask about assets, quality, or excavations..."
          />
          <Button type="submit" size="icon" disabled={loading}>
            <Send className="h-4 w-4" />
          </Button>
        </form>
      </div>
    </div>
  )
}
