async function request(path, options) {
  let response
  try {
    response = await fetch(`/api${path}`, options)
  } catch {
    throw new Error('Could not reach the server. Check that the backend is running.')
  }
  if (!response.ok) {
    const body = await response.json().catch(() => null)
    const detail = typeof body?.detail === 'string' ? body.detail : null
    throw new Error(detail ?? `The server returned an error (${response.status}).`)
  }
  return response.json()
}

export function askQuestion(question, filters, chatId) {
  return request('/ask', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ question, filters, chat_id: chatId }),
  })
}

export const fetchHistory = () => request('/history')

export const fetchDocuments = () => request('/documents')
