import { Navigate, useNavigate, useParams } from 'react-router'
import ChatList from '../components/ChatList.jsx'
import Composer from '../components/Composer.jsx'
import Message from '../components/Message.jsx'
import Welcome from '../components/Welcome.jsx'

function activeFilters(filters) {
  const entries = Object.entries(filters).filter(([, value]) => value !== '')
  return entries.length ? Object.fromEntries(entries) : null
}

export default function ChatPage({ chat, documents, filters, onFiltersChange }) {
  const { chatId } = useParams()
  const navigate = useNavigate()
  const { historyState, chats, ask } = chat
  const messages = chatId ? chat.messages.filter((message) => message.chat_id === chatId) : []
  const isPending = messages.some((message) => message.status === 'pending')

  if (chatId && historyState !== 'loading' && messages.length === 0) {
    return <Navigate to="/" replace />
  }

  function send(question) {
    const id = chatId ?? crypto.randomUUID()
    ask(question, activeFilters(filters), id)
    if (!chatId) navigate(`/chats/${id}`)
  }

  return (
    <main className="chat">
      <div className="messages" aria-live="polite" aria-busy={isPending}>
        {historyState === 'failed' && (
          <p className="notice">Earlier chats could not be loaded.</p>
        )}
        {!chatId && (
          <Welcome onAsk={send}>
            <ChatList chats={chats} />
          </Welcome>
        )}
        {messages.map((message, index) => (
          <Message
            key={message.key}
            message={message}
            isLatest={index === messages.length - 1}
            onRetry={() => ask(message.question, message.filters, chatId, message.key)}
            canRetry={!isPending}
          />
        ))}
      </div>
      <Composer
        placeholder={chatId ? 'Ask a follow-up question' : 'Ask about a rule, limit or deadline'}
        documents={documents}
        filters={filters}
        onFiltersChange={onFiltersChange}
        onSend={send}
        disabled={isPending}
      />
    </main>
  )
}
