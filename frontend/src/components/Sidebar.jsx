import { Link, NavLink } from 'react-router'
import ChatList from './ChatList.jsx'
import Icon from './Icon.jsx'

export default function Sidebar({ chats, documentCount }) {
  return (
    <header className="sidebar">
      <Link to="/" className="wordmark">
        <img src="/favicon.svg" alt="" width="28" height="28" />
        RegBot
      </Link>
      <nav className="main-nav" aria-label="Main">
        <NavLink to="/" end>
          <Icon name="ask" />
          New chat
        </NavLink>
        <NavLink to="/documents">
          <Icon name="documents" />
          Documents
          {documentCount > 0 && <span className="nav-count">{documentCount}</span>}
        </NavLink>
      </nav>
      <ChatList chats={chats} />
    </header>
  )
}
