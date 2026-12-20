import { useEffect, useState } from 'react'
import { Route, Routes } from 'react-router'
import { fetchDocuments } from './api.js'
import Sidebar from './components/Sidebar.jsx'
import useChat from './hooks/useChat.js'
import ChatPage from './pages/ChatPage.jsx'
import DocumentsPage from './pages/DocumentsPage.jsx'

export default function App() {
  const chat = useChat()
  const [documents, setDocuments] = useState(null)
  const [documentsError, setDocumentsError] = useState(null)

  useEffect(() => {
    fetchDocuments()
      .then(setDocuments)
      .catch((error) => setDocumentsError(error.message))
  }, [])

  return (
    <div className="app">
      <Sidebar messages={chat.messages} documentCount={documents?.length ?? 0} />
      <Routes>
        <Route path="/" element={<ChatPage chat={chat} documents={documents ?? []} />} />
        <Route
          path="/documents"
          element={<DocumentsPage documents={documents} error={documentsError} />}
        />
      </Routes>
    </div>
  )
}
