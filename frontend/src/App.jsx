import { useEffect, useState } from 'react'
import { NavLink, Route, Routes } from 'react-router'
import { fetchDocuments } from './api.js'
import ChatPage from './pages/ChatPage.jsx'
import DocumentsPage from './pages/DocumentsPage.jsx'

export default function App() {
  const [documents, setDocuments] = useState(null)
  const [documentsError, setDocumentsError] = useState(null)

  useEffect(() => {
    fetchDocuments()
      .then(setDocuments)
      .catch((error) => setDocumentsError(error.message))
  }, [])

  return (
    <div className="app">
      <header className="site-header">
        <span className="wordmark">RegBot</span>
        <nav aria-label="Main">
          <NavLink to="/" end>
            Ask
          </NavLink>
          <NavLink to="/documents">Documents</NavLink>
        </nav>
      </header>
      <Routes>
        <Route path="/" element={<ChatPage documents={documents ?? []} />} />
        <Route
          path="/documents"
          element={<DocumentsPage documents={documents} error={documentsError} />}
        />
      </Routes>
    </div>
  )
}
