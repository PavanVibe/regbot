import { NavLink } from 'react-router'

export default function ChatList({ chats }) {
  if (chats.length === 0) return null

  return (
    <nav className="chat-list" aria-label="Recent chats">
      <h2>Recent chats</h2>
      <ul>
        {chats.map(({ id, title }) => (
          <li key={id}>
            <NavLink to={`/chats/${id}`} title={title}>
              {title}
            </NavLink>
          </li>
        ))}
      </ul>
    </nav>
  )
}
