import { useEffect, useRef, useState } from 'react'
import { flushSync } from 'react-dom'
import Markdown from 'react-markdown'
import CitationLink, { SourcesContext } from './CitationLink.jsx'
import CitationList from './CitationList.jsx'

const MARKDOWN_COMPONENTS = { a: CitationLink }

function linkCitations(answer) {
  return answer.replace(/\[(\d+)\]/g, '[$1](#source-$1)')
}

function describeFilters(filters) {
  if (!filters) return null
  const { regulator, year_from: from, year_to: to } = filters
  let years = null
  if (from && to) years = from === to ? `${from}` : `${from} to ${to}`
  else if (from) years = `from ${from}`
  else if (to) years = `up to ${to}`
  return [regulator, years].filter(Boolean).join(', ')
}

export default function Message({ message, isLatest, onRetry, canRetry }) {
  const [openSources, setOpenSources] = useState([])
  const articleRef = useRef(null)
  const filterText = describeFilters(message.filters)

  useEffect(() => {
    if (isLatest) articleRef.current.scrollIntoView({ block: 'start' })
  }, [isLatest, message.status])

  const toggleSource = (number) =>
    setOpenSources((open) =>
      open.includes(number) ? open.filter((item) => item !== number) : [...open, number],
    )

  function toggleFromMark(number) {
    flushSync(() => toggleSource(number))
    articleRef.current
      .querySelector(`.source.open[data-number="${number}"]`)
      ?.scrollIntoView({ block: 'nearest' })
  }

  return (
    <article className="message" id={`message-${message.key}`} ref={articleRef}>
      <div className="question-bubble">
        <h2 className="question">{message.question}</h2>
        {filterText && <p className="question-filters">Searched only {filterText}</p>}
      </div>
      {message.searched_question && (
        <p className="searched-question">Understood as: {message.searched_question}</p>
      )}
      {message.status === 'pending' && (
        <div className="pending">
          <p>Searching the regulations…</p>
          <span />
          <span />
          <span />
        </div>
      )}
      {message.status === 'failed' && (
        <div className="failure" role="alert">
          <p>{message.error}</p>
          <button type="button" onClick={onRetry} disabled={!canRetry}>
            Try again
          </button>
        </div>
      )}
      {message.answer && message.citations.length === 0 && (
        <PlainAnswer message={message} isFiltered={Boolean(filterText)} />
      )}
      {message.answer && message.citations.length > 0 && (
        <div className="answer-card">
          <div className="answer">
            <SourcesContext value={{ openSources, onMarkClick: toggleFromMark }}>
              <Markdown components={MARKDOWN_COMPONENTS}>{linkCitations(message.answer)}</Markdown>
            </SourcesContext>
          </div>
          <CitationList
            citations={message.citations}
            openSources={openSources}
            onToggle={toggleSource}
            confidence={message.confidence}
          />
        </div>
      )}
    </article>
  )
}

function PlainAnswer({ message, isFiltered }) {
  return (
    <div className="plain-answer">
      {message.answer_type === 'general' && (
        <p className="general-label">General answer, not from the loaded documents</p>
      )}
      <Markdown>
        {message.answer_type === 'not_found' ? `${message.answer}.` : message.answer}
      </Markdown>
      {message.answer_type === 'general' && (
        <p className="hint">It has no source to check. Confirm it on rbi.org.in.</p>
      )}
      {message.answer_type === 'not_found' && (
        <p className="hint">
          {isFiltered
            ? 'Try removing the filters or using different wording.'
            : 'Try different wording, or check rbi.org.in.'}
        </p>
      )}
    </div>
  )
}
