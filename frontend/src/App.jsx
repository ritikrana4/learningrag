import { useChat } from './hooks/useChat'
import { ChatWindow } from './components/ChatWindow'
import { ChatInput } from './components/ChatInput'

export default function App() {
  const { messages, loading, sendMessage } = useChat()

  return (
    <div style={{
      display: 'flex',
      flexDirection: 'column',
      height: '100dvh',
      maxWidth: 720,
      margin: '0 auto',
      fontFamily: 'system-ui, sans-serif',
      background: '#fff',
    }}>
      <header style={{
        padding: '14px 16px',
        borderBottom: '1px solid #e2e8f0',
        fontWeight: 700,
        fontSize: 16,
        color: '#1e293b',
      }}>
        Mini Wingman
      </header>

      <ChatWindow messages={messages} loading={loading} />
      <ChatInput onSend={sendMessage} loading={loading} />
    </div>
  )
}
