export function MessageBubble({ message }) {
  const { role, text } = message

  const styles = {
    user:      { alignSelf: 'flex-end',   background: '#2563eb', color: '#fff' },
    assistant: { alignSelf: 'flex-start', background: '#f1f5f9', color: '#1e293b' },
    error:     { alignSelf: 'flex-start', background: '#fee2e2', color: '#991b1b' },
  }

  return (
    <div style={{
      ...styles[role],
      padding: '10px 14px',
      borderRadius: 12,
      maxWidth: '70%',
      whiteSpace: 'pre-wrap',
      lineHeight: 1.5,
      fontSize: 14,
    }}>
      {text}
    </div>
  )
}
