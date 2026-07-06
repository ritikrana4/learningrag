import { useState, useCallback } from 'react'

export function useChat() {
  const [messages, setMessages] = useState([])
  const [loading, setLoading] = useState(false)

  const sendMessage = useCallback(async (text) => {
    const trimmed = text.trim()
    if (!trimmed || loading) return

    setMessages(prev => [...prev, { role: 'user', text: trimmed }])
    setLoading(true)

    try {
      const res = await fetch('/chat/stream', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ message: trimmed }),
      })

      if (!res.ok) {
        const err = await res.json().catch(() => ({ detail: res.statusText }))
        throw new Error(err.detail ?? `HTTP ${res.status}`)
      }

      // Add empty assistant bubble — chunks will fill it in.
      setMessages(prev => [...prev, { role: 'assistant', text: '' }])
      setLoading(false)

      const reader = res.body.getReader()
      const decoder = new TextDecoder()
      let buffer = ''

      while (true) {
        const { done, value } = await reader.read()
        if (done) break

        // TCP can split lines across reads — buffer until we have complete lines.
        buffer += decoder.decode(value, { stream: true })
        const lines = buffer.split('\n')
        buffer = lines.pop() // last element may be incomplete

        for (const line of lines) {
          if (!line.trim()) continue
          try {
            const parsed = JSON.parse(line)
            if (parsed.chunk) {
              setMessages(prev => {
                const last = prev[prev.length - 1]
                return [...prev.slice(0, -1), { ...last, text: last.text + parsed.chunk }]
              })
            } else if (parsed.error) {
              setMessages(prev => [
                ...prev.slice(0, -1),
                { role: 'error', text: parsed.error },
              ])
            }
          } catch {
            // incomplete or malformed line — skip
          }
        }
      }
    } catch (e) {
      const msg = e.message?.includes('fetch') ? 'Backend is offline.' : e.message
      setMessages(prev => [...prev, { role: 'error', text: msg }])
      setLoading(false)
    }
  }, [loading])

  return { messages, loading, sendMessage }
}
