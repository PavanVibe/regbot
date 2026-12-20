import { useState } from 'react'
import Filters from './Filters.jsx'

export default function Composer({ documents, filters, onFiltersChange, onSend, disabled }) {
  const [question, setQuestion] = useState('')
  const canSend = question.trim().length >= 3 && !disabled

  function submit(event) {
    event.preventDefault()
    if (!canSend) return
    onSend(question.trim())
    setQuestion('')
  }

  function submitOnEnter(event) {
    if (event.key === 'Enter' && !event.shiftKey && !event.nativeEvent.isComposing) submit(event)
  }

  return (
    <form className="composer" onSubmit={submit}>
      <Filters documents={documents} value={filters} onChange={onFiltersChange} />
      <div className="composer-row">
        <textarea
          aria-label="Your question"
          placeholder="Ask about a rule, limit or deadline"
          rows={2}
          maxLength={1000}
          value={question}
          onChange={(event) => setQuestion(event.target.value)}
          onKeyDown={submitOnEnter}
        />
        <button type="submit" disabled={!canSend}>
          Ask
        </button>
      </div>
    </form>
  )
}
