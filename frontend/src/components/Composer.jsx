import { useState } from 'react'
import Filters from './Filters.jsx'
import Icon from './Icon.jsx'

export default function Composer({
  placeholder,
  documents,
  filters,
  onFiltersChange,
  onSend,
  disabled,
}) {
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
      <div className="composer-box">
        <textarea
          aria-label="Your question"
          placeholder={placeholder}
          rows={2}
          maxLength={1000}
          value={question}
          onChange={(event) => setQuestion(event.target.value)}
          onKeyDown={submitOnEnter}
        />
        <div className="composer-row">
          <Filters documents={documents} value={filters} onChange={onFiltersChange} />
          <button type="submit" className="send" aria-label="Ask" disabled={!canSend}>
            <Icon name="send" />
          </button>
        </div>
      </div>
    </form>
  )
}
