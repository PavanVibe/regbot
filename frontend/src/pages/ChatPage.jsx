import { useEffect, useState } from 'react'
import { useLocation } from 'react-router'
import Composer from '../components/Composer.jsx'
import { NO_FILTERS } from '../components/Filters.jsx'
import Message from '../components/Message.jsx'
import Welcome from '../components/Welcome.jsx'

function activeFilters(filters) {
  const entries = Object.entries(filters).filter(([, value]) => value !== '')
  return entries.length ? Object.fromEntries(entries) : null
}

export default function ChatPage({ chat, documents }) {
  const { messages, historyState, isPending, ask } = chat
  const [filters, setFilters] = useState(NO_FILTERS)
  const location = useLocation()

  useEffect(() => {
    if (location.hash) {
      document.getElementById(location.hash.slice(1))?.scrollIntoView({ block: 'start' })
    }
  }, [location])

  const send = (question) => ask(question, activeFilters(filters))

  return (
    <main className="chat">
      <div className="messages" aria-live="polite" aria-busy={isPending}>
        {historyState === 'failed' && (
          <p className="notice">Earlier questions could not be loaded.</p>
        )}
        {historyState !== 'loading' && messages.length === 0 && <Welcome onAsk={send} />}
        {messages.map((message, index) => (
          <Message
            key={message.key}
            message={message}
            isLatest={index === messages.length - 1}
            onRetry={() => ask(message.question, message.filters, message.key)}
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
