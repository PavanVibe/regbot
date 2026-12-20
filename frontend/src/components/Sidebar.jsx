import { Link, NavLink } from 'react-router'
import Icon from './Icon.jsx'

export default function Sidebar({ messages, documentCount }) {
  const recent = messages.slice(-30).reverse()

  return (
    <header className="sidebar">
      <Link to="/" className="wordmark">
        <img src="/favicon.svg" alt="" width="28" height="28" />
        RegBot
      </Link>
      <nav className="main-nav" aria-label="Main">
        <NavLink to="/" end>
          <Icon name="ask" />
          Ask
        </NavLink>
        <NavLink to="/documents">
          <Icon name="documents" />
          Documents
          {documentCount > 0 && <span className="nav-count">{documentCount}</span>}
        </NavLink>
      </nav>
      {recent.length > 0 && (
        <nav className="recent" aria-label="Recent questions">
          <h2>Recent questions</h2>
          <ul>
            {recent.map((message) => (
              <li key={message.key}>
                <Link to={`/#message-${message.key}`} title={message.question}>
                  {message.question}
                </Link>
              </li>
            ))}
          </ul>
        </nav>
      )}
    </header>
  )
}
