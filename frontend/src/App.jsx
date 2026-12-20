import { useEffect, useState } from 'react'
import { Route, Routes } from 'react-router'
import { fetchDocuments } from './api.js'
import { NO_FILTERS } from './components/Filters.jsx'
import Sidebar from './components/Sidebar.jsx'
import useChat from './hooks/useChat.js'
import ChatPage from './pages/ChatPage.jsx'
import DocumentsPage from './pages/DocumentsPage.jsx'

export default function App() {
  const chat = useChat()
  const [filters, setFilters] = useState(NO_FILTERS)
  const [documents, setDocuments] = useState(null)
  const [documentsError, setDocumentsError] = useState(null)

  useEffect(() => {
    fetchDocuments()
      .then(setDocuments)
      .catch((error) => setDocumentsError(error.message))
  }, [])

  const chatPage = (
    <ChatPage
      chat={chat}
      documents={documents ?? []}
      filters={filters}
      onFiltersChange={setFilters}
    />
  )

  return (
    <div className="app">
      <Sidebar chats={chat.chats} documentCount={documents?.length ?? 0} />
      <Routes>
        <Route path="/" element={chatPage} />
        <Route path="/chats/:chatId" element={chatPage} />
        <Route
          path="/documents"
          element={<DocumentsPage documents={documents} error={documentsError} />}
        />
      </Routes>
    </div>
  )
}
