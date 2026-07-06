import { useEffect, useRef } from 'react'
import { MessageBubble } from './MessageBubble'

export function ChatWindow({ messages, loading }) {
  const bottomRef = useRef(null)

  // Auto-scroll to latest message
  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages, loading])

  return (
    <div style={{
      flex: 1,
      overflowY: 'auto',
      padding: '16px',
      display: 'flex',
      flexDirection: 'column',
      gap: 10,
    }}>
      {messages.length === 0 && (
        <p style={{ color: '#94a3b8', textAlign: 'center', marginTop: 40 }}>
          Ask me about your emails.
        </p>
      )}

      {messages.map((msg, i) => (
        <MessageBubble key={i} message={msg} />
      ))}

      {loading && (
        <div style={{
          alignSelf: 'flex-start',
          background: '#f1f5f9',
          borderRadius: 12,
          padding: '10px 16px',
          color: '#64748b',
          fontSize: 20,
          letterSpacing: 4,
        }}>
          •••
        </div>
      )}

      <div ref={bottomRef} />
    </div>
  )
}
