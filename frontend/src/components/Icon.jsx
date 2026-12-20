const PATHS = {
  ask: 'M4 5h16v11H9l-5 4V5Z',
  documents: 'M7 3h7l4 4v14H7V3Zm7 0v4h4M10 12h5M10 16h5',
  send: 'M12 19V5M6 11l6-6 6 6',
  chevron: 'm7 10 5 5 5-5',
}

export default function Icon({ name }) {
  return (
    <svg className={`icon icon-${name}`} viewBox="0 0 24 24" aria-hidden="true">
      <path d={PATHS[name]} />
    </svg>
  )
}
