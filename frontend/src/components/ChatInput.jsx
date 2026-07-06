import { useState } from 'react'

export function ChatInput({ onSend, loading }) {
  const [value, setValue] = useState('')

  function handleSend() {
    if (!value.trim() || loading) return
    onSend(value)
    setValue('')
  }

  function handleKeyDown(e) {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault()
      handleSend()
    }
  }

  return (
    <div style={{
      display: 'flex',
      gap: 8,
      padding: '12px 16px',
      borderTop: '1px solid #e2e8f0',
      background: '#fff',
    }}>
      <textarea
        value={value}
        onChange={e => setValue(e.target.value)}
        onKeyDown={handleKeyDown}
        placeholder="Message Mini Wingman… (Enter to send)"
        disabled={loading}
        rows={1}
        style={{
          flex: 1,
          resize: 'none',
          border: '1px solid #cbd5e1',
          borderRadius: 8,
          padding: '8px 12px',
          fontSize: 14,
          fontFamily: 'inherit',
          outline: 'none',
          lineHeight: 1.5,
        }}
      />
      <button
        onClick={handleSend}
        disabled={loading || !value.trim()}
        style={{
          padding: '8px 18px',
          background: loading ? '#93c5fd' : '#2563eb',
          color: '#fff',
          border: 'none',
          borderRadius: 8,
          cursor: loading ? 'not-allowed' : 'pointer',
          fontWeight: 600,
          fontSize: 14,
          transition: 'background 0.2s',
        }}
      >
        {loading ? '…' : 'Send'}
      </button>
    </div>
  )
}
