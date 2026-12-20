import { createContext, useContext } from 'react'

export const SourcesContext = createContext({ openSources: [], onMarkClick: () => {} })

export default function CitationLink({ href, children }) {
  const { openSources, onMarkClick } = useContext(SourcesContext)
  const number = Number(href?.match(/^#source-(\d+)$/)?.[1])
  if (!number) return <>{children}</>

  return (
    <button
      type="button"
      className="citation-mark"
      aria-label={`Source ${number}`}
      aria-expanded={openSources.includes(number)}
      onClick={() => onMarkClick(number)}
    >
      {number}
    </button>
  )
}
