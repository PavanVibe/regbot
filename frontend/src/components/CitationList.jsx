import { useId } from 'react'
import Icon from './Icon.jsx'
import RegulatorTag from './RegulatorTag.jsx'

const CONFIDENCE_LABELS = {
  high: 'High confidence',
  medium: 'Medium confidence',
  low: 'Low confidence',
}

function formatPages({ page, page_end: pageEnd }) {
  return page === pageEnd ? `p. ${page}` : `pp. ${page}–${pageEnd}`
}

export default function CitationList({ citations, openSources, onToggle, confidence }) {
  const baseId = useId()

  return (
    <section className="sources" aria-label="Sources">
      <p className="sources-heading">
        <span>{citations.length === 1 ? '1 source' : `${citations.length} sources`}</span>
        <span className={`confidence confidence-${confidence}`}>
          {CONFIDENCE_LABELS[confidence]}
        </span>
      </p>
      <ol>
        {citations.map((citation) => {
          const isOpen = openSources.includes(citation.number)
          const panelId = `${baseId}-${citation.number}`
          return (
            <li
              key={citation.number}
              data-number={citation.number}
              className={isOpen ? 'source open' : 'source'}
            >
              <button
                type="button"
                aria-expanded={isOpen}
                aria-controls={panelId}
                onClick={() => onToggle(citation.number)}
              >
                <span className="source-number">{citation.number}</span>
                <span className="source-title">
                  {citation.doc_title} <span className="source-year">{citation.year}</span>
                </span>
                <RegulatorTag regulator={citation.regulator} />
                <span className="source-page">{formatPages(citation)}</span>
                <Icon name="chevron" />
              </button>
              <div id={panelId} className="source-detail" hidden={!isOpen}>
                {citation.section && <p className="source-section">{citation.section}</p>}
                <blockquote>{citation.snippet}</blockquote>
              </div>
            </li>
          )
        })}
      </ol>
    </section>
  )
}
