import { useEffect, useState } from 'react'
import { askQuestion, fetchHistory } from '../api.js'
import Composer from '../components/Composer.jsx'
import Message from '../components/Message.jsx'

const EXAMPLES = [
  'What is the cap on default loss guarantee cover in digital lending?',
  'How often must KYC be updated for high-risk customers?',
  'What does the 72.5% output floor apply to?',
]

const NO_FILTERS = { regulator: '', year_from: '', year_to: '' }

function activeFilters(filters) {
  const entries = Object.entries(filters).filter(([, value]) => value !== '')
  return entries.length ? Object.fromEntries(entries) : null
}

export default function ChatPage({ documents }) {
  const [messages, setMessages] = useState([])
  const [historyState, setHistoryState] = useState('loading')
  const [filters, setFilters] = useState(NO_FILTERS)
  const isPending = messages.some((message) => message.status === 'pending')

  useEffect(() => {
    let ignore = false
    fetchHistory()
      .then((history) => {
        if (ignore) return
        setMessages((current) => [...history.map((item) => ({ ...item, key: item.id })), ...current])
        setHistoryState('ready')
      })
      .catch(() => !ignore && setHistoryState('failed'))
    return () => {
      ignore = true
    }
  }, [])

  async function send(question, questionFilters = activeFilters(filters), replaceKey = null) {
    const key = crypto.randomUUID()
    const pending = { key, question, filters: questionFilters, status: 'pending' }
    setMessages((current) => [...current.filter((item) => item.key !== replaceKey), pending])

    const update = (changes) =>
      setMessages((current) =>
        current.map((item) => (item.key === key ? { ...item, ...changes } : item)),
      )
    try {
      const result = await askQuestion(question, questionFilters)
      update({ ...result, status: 'done' })
    } catch (error) {
      update({ status: 'failed', error: error.message })
    }
  }

  return (
    <main className="chat">
      <div className="messages" aria-live="polite" aria-busy={isPending}>
        {historyState === 'failed' && (
          <p className="notice">Earlier questions could not be loaded.</p>
        )}
        {historyState !== 'loading' && messages.length === 0 && (
          <section className="welcome">
            <h1>Ask about RBI and Basel regulations</h1>
            <p>Each answer links to the clause it came from, with the document and page.</p>
            <ul>
              {EXAMPLES.map((example) => (
                <li key={example}>
                  <button type="button" onClick={() => send(example)}>
                    {example}
                  </button>
                </li>
              ))}
            </ul>
          </section>
        )}
        {messages.map((message, index) => (
          <Message
            key={message.key}
            message={message}
            isLatest={index === messages.length - 1}
            onRetry={() => send(message.question, message.filters, message.key)}
            canRetry={!isPending}
          />
        ))}
      </div>
      <Composer
        documents={documents}
        filters={filters}
        onFiltersChange={setFilters}
        onSend={send}
        disabled={isPending}
      />
    </main>
  )
}
