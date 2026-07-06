import { useState, useCallback } from 'react'

export function useChat() {
  const [messages, setMessages] = useState([])   // { role: 'user'|'assistant'|'error', text: string }
  const [loading, setLoading] = useState(false)

  const sendMessage = useCallback(async (text) => {
    const trimmed = text.trim()
    if (!trimmed || loading) return

    setMessages(prev => [...prev, { role: 'user', text: trimmed }])
    setLoading(true)

    try {
      const res = await fetch('/chat', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ message: trimmed }),
      })

      if (!res.ok) {
        const err = await res.json().catch(() => ({ detail: res.statusText }))
        throw new Error(err.detail ?? `HTTP ${res.status}`)
      }

      const data = await res.json()
      setMessages(prev => [...prev, { role: 'assistant', text: data.response }])
    } catch (e) {
      setMessages(prev => [
        ...prev,
        { role: 'error', text: e.message.includes('fetch') ? 'Backend is offline.' : e.message },
      ])
    } finally {
      setLoading(false)
    }
  }, [loading])

  return { messages, loading, sendMessage }
}
