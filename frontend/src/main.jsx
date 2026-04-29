import React, { useMemo, useState } from 'react'
import { createRoot } from 'react-dom/client'
import { Bot, Clock, FileText, Send, Sparkles, Upload } from 'lucide-react'
import './styles.css'

const API_BASE = import.meta.env.VITE_API_BASE || ''

function parseSseChunk(buffer, onEvent) {
  const events = buffer.split('\n\n')
  const rest = events.pop() || ''
  for (const raw of events) {
    const lines = raw.split('\n')
    const event = lines.find((line) => line.startsWith('event:'))?.replace('event:', '').trim()
    const data = lines.find((line) => line.startsWith('data:'))?.replace('data:', '').trim()
    if (event && data) onEvent(event, JSON.parse(data))
  }
  return rest
}

function App() {
  const [query, setQuery] = useState('')
  const [userId, setUserId] = useState('demo-user')
  const [messages, setMessages] = useState([])
  const [steps, setSteps] = useState([])
  const [sources, setSources] = useState([])
  const [metrics, setMetrics] = useState(null)
  const [loading, setLoading] = useState(false)
  const [uploading, setUploading] = useState(false)
  const [uploadStatus, setUploadStatus] = useState('')

  const latestAnswer = useMemo(() => messages.filter((m) => m.role === 'assistant').at(-1), [messages])

  async function submit(e) {
    e.preventDefault()
    if (!query.trim() || loading) return
    const asked = query.trim()
    setQuery('')
    setLoading(true)
    setSteps([])
    setSources([])
    setMetrics(null)
    setMessages((prev) => [...prev, { role: 'user', content: asked }, { role: 'assistant', content: '' }])

    const response = await fetch(`${API_BASE}/query/stream`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ query: asked, user_id: userId })
    })

    if (!response.body) {
      setLoading(false)
      return
    }

    const reader = response.body.getReader()
    const decoder = new TextDecoder()
    let buffer = ''
    let finalAnswer = ''

    while (true) {
      const { done, value } = await reader.read()
      if (done) break
      buffer += decoder.decode(value, { stream: true })
      buffer = parseSseChunk(buffer, (event, data) => {
        if (event === 'step') setSteps((prev) => [...prev, data])
        if (event === 'final') {
          finalAnswer = data.answer
          setSources(data.sources || [])
          setMetrics(data.metrics)
          setMessages((prev) => {
            const next = [...prev]
            next[next.length - 1] = { role: 'assistant', content: data.answer }
            return next
          })
        }
      })
    }
    if (!finalAnswer) {
      setMessages((prev) => {
        const next = [...prev]
        next[next.length - 1] = { role: 'assistant', content: 'No response returned.' }
        return next
      })
    }
    setLoading(false)
  }

  async function uploadDocument(e) {
    const file = e.target.files?.[0]
    if (!file) return
    setUploading(true)
    setUploadStatus(`Indexing ${file.name}...`)
    const form = new FormData()
    form.append('file', file)
    try {
      const response = await fetch(`${API_BASE}/documents/load`, { method: 'POST', body: form })
      const data = await response.json()
      if (!response.ok) throw new Error(data.detail || 'Upload failed')
      const message = `Indexed ${file.name}: ${data.chunks} chunks added to the research memory.`
      setUploadStatus(message)
      setMessages((prev) => [...prev, { role: 'assistant', content: message }])
    } catch (error) {
      const message = `Could not index ${file.name}: ${error.message}`
      setUploadStatus(message)
      setMessages((prev) => [...prev, { role: 'assistant', content: message }])
    } finally {
      setUploading(false)
      e.target.value = ''
    }
  }

  return (
    <main className="min-h-screen bg-mist text-ink">
      <div className="mx-auto grid min-h-screen max-w-7xl grid-cols-1 gap-0 lg:grid-cols-[1fr_380px]">
        <section className="flex min-h-screen flex-col border-r border-slate-200 bg-white">
          <header className="flex items-center justify-between border-b border-slate-200 px-5 py-4">
            <div className="flex items-center gap-3">
              <div className="grid h-10 w-10 place-items-center rounded bg-teal text-white">
                <Sparkles size={21} />
              </div>
              <div>
                <h1 className="text-lg font-semibold">Deep Research Agents</h1>
                <p className="text-sm text-slate-500">Planner, retrieval, web research, memory, synthesis</p>
              </div>
            </div>
            <input
              className="w-36 rounded border border-slate-300 px-3 py-2 text-sm"
              value={userId}
              onChange={(e) => setUserId(e.target.value)}
              aria-label="User ID"
            />
          </header>

          <div className="flex-1 space-y-5 overflow-y-auto px-5 py-6">
            {messages.length === 0 && (
              <div className="mx-auto mt-20 max-w-2xl text-center">
                <Bot className="mx-auto mb-4 text-teal" size={38} />
                <h2 className="text-2xl font-semibold">Ask a research question</h2>
                <p className="mt-2 text-slate-600">The system will plan subtasks, search, retrieve memory, and return a cited answer.</p>
              </div>
            )}
            {messages.map((message, index) => (
              <div key={index} className={`flex ${message.role === 'user' ? 'justify-end' : 'justify-start'}`}>
                <div className={`max-w-3xl whitespace-pre-wrap rounded px-4 py-3 leading-7 ${message.role === 'user' ? 'bg-teal text-white' : 'bg-slate-100 text-ink'}`}>
                  {message.content || (loading ? 'Researching...' : '')}
                </div>
              </div>
            ))}
          </div>

          <form onSubmit={submit} className="border-t border-slate-200 bg-white p-4">
            <div className="flex items-end gap-3">
              <textarea
                className="min-h-20 flex-1 resize-none rounded border border-slate-300 px-4 py-3 outline-none focus:border-teal"
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                placeholder="Ask a complex question..."
              />
              <button className="grid h-12 w-12 place-items-center rounded bg-coral text-white disabled:opacity-50" disabled={loading} title="Send">
                <Send size={20} />
              </button>
            </div>
          </form>
        </section>

        <aside className="flex min-h-screen flex-col bg-[#f8fafc]">
          <div className="border-b border-slate-200 p-5">
            <label className="flex cursor-pointer items-center justify-center gap-2 rounded border border-dashed border-slate-300 bg-white px-4 py-3 text-sm font-medium">
              <Upload size={18} />
              {uploading ? 'Indexing...' : 'Upload PDF or text'}
              <input type="file" className="hidden" accept=".pdf,.txt,.md,.csv" onChange={uploadDocument} />
            </label>
            {uploadStatus && <p className="mt-3 text-sm text-slate-600">{uploadStatus}</p>}
          </div>

          <Panel title="Agent Steps" icon={<Clock size={18} />}>
            <div className="space-y-3">
              {steps.map((step, idx) => (
                <div key={idx} className="rounded border border-slate-200 bg-white p-3">
                  <div className="flex items-center justify-between text-sm font-semibold">
                    <span>{step.agent}</span>
                    <span className="text-slate-500">{Math.round(step.latency_ms)} ms</span>
                  </div>
                  <pre className="mt-2 max-h-28 overflow-auto whitespace-pre-wrap text-xs text-slate-600">{JSON.stringify(step.output, null, 2)}</pre>
                </div>
              ))}
              {steps.length === 0 && <p className="text-sm text-slate-500">Intermediate traces appear during research.</p>}
            </div>
          </Panel>

          <Panel title="Sources" icon={<FileText size={18} />}>
            <div className="space-y-3">
              {sources.map((source, idx) => (
                <a key={idx} href={source.url || '#'} target="_blank" rel="noreferrer" className="block rounded border border-slate-200 bg-white p-3">
                  <div className="text-sm font-semibold">{source.title}</div>
                  <p className="mt-1 line-clamp-3 text-xs text-slate-600">{source.snippet}</p>
                </a>
              ))}
              {sources.length === 0 && <p className="text-sm text-slate-500">Cited sources will show here.</p>}
            </div>
          </Panel>

          <Panel title="Evaluation" icon={<Sparkles size={18} />}>
            {metrics ? (
              <div className="grid grid-cols-2 gap-3 text-sm">
                <Metric label="Latency" value={`${Math.round(metrics.latency_ms)} ms`} />
                <Metric label="Relevance" value={metrics.answer_relevance.toFixed(2)} />
                <Metric label="Precision" value={metrics.context_precision.toFixed(2)} />
                <Metric label="Risk" value={metrics.hallucination_risk} />
              </div>
            ) : (
              <p className="text-sm text-slate-500">Quality metrics arrive with the final answer.</p>
            )}
          </Panel>
        </aside>
      </div>
    </main>
  )
}

function Panel({ title, icon, children }) {
  return (
    <section className="border-b border-slate-200 p-5">
      <h2 className="mb-3 flex items-center gap-2 text-sm font-semibold uppercase tracking-wide text-slate-600">
        {icon}
        {title}
      </h2>
      {children}
    </section>
  )
}

function Metric({ label, value }) {
  return (
    <div className="rounded border border-slate-200 bg-white p-3">
      <div className="text-xs text-slate-500">{label}</div>
      <div className="mt-1 font-semibold">{value}</div>
    </div>
  )
}

createRoot(document.getElementById('root')).render(<App />)
