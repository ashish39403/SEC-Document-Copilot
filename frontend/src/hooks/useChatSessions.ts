import { useContext } from 'react'

import { ChatSessionsContext } from '@/contexts/chat-sessions-context'

export function useChatSessions() {
  const context = useContext(ChatSessionsContext)
  if (!context) {
    throw new Error('useChatSessions must be used within ChatSessionsProvider')
  }
  return context
}
