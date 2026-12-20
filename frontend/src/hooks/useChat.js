import { useEffect, useState } from 'react'
import { askQuestion, fetchHistory } from '../api.js'

export default function useChat() {
  const [messages, setMessages] = useState([])
  const [historyState, setHistoryState] = useState('loading')

  useEffect(() => {
    let ignore = false
    fetchHistory()
      .then((history) => {
        if (ignore) return
        setMessages((current) => [...history.map((item) => ({ ...item, key: item.id })), ...current])
        setHistoryState('ready')
      })
      .catch(() => !ignore && setHistoryState('failed'))
    return () => {
      ignore = true
    }
  }, [])

  async function ask(question, filters, chatId, replaceKey = null) {
    const key = crypto.randomUUID()
    const pending = { key, chat_id: chatId, question, filters, status: 'pending' }
    setMessages((current) => [...current.filter((item) => item.key !== replaceKey), pending])

    const update = (changes) =>
      setMessages((current) =>
        current.map((item) => (item.key === key ? { ...item, ...changes } : item)),
      )
    try {
      const result = await askQuestion(question, filters, chatId)
      update({ ...result, status: 'done' })
    } catch (error) {
      update({ status: 'failed', error: error.message })
    }
  }

  return { messages, chats: listChats(messages), historyState, ask }
}

function listChats(messages) {
  const titles = new Map()
  for (const message of messages) {
    if (!titles.has(message.chat_id)) titles.set(message.chat_id, message.question)
  }
  return [...titles].map(([id, title]) => ({ id, title })).reverse()
}
