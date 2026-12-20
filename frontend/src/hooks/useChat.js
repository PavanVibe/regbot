import { useEffect, useState } from 'react'
import { askQuestion, fetchHistory } from '../api.js'

export default function useChat() {
  const [messages, setMessages] = useState([])
  const [historyState, setHistoryState] = useState('loading')
  const isPending = messages.some((message) => message.status === 'pending')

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

  async function ask(question, filters, replaceKey = null) {
    const key = crypto.randomUUID()
    const pending = { key, question, filters, status: 'pending' }
    setMessages((current) => [...current.filter((item) => item.key !== replaceKey), pending])

    const update = (changes) =>
      setMessages((current) =>
        current.map((item) => (item.key === key ? { ...item, ...changes } : item)),
      )
    try {
      const result = await askQuestion(question, filters)
      update({ ...result, status: 'done' })
    } catch (error) {
      update({ status: 'failed', error: error.message })
    }
  }

  return { messages, historyState, isPending, ask }
}
