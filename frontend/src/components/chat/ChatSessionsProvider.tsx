import { useCallback, useMemo, useState, type ReactNode } from 'react'

import {
  ChatSessionsContext,
  type ChatSessionEntry,
} from '@/contexts/chat-sessions-context'

export function ChatSessionsProvider({ children }: { children: ReactNode }) {
  const [sessions, setSessions] = useState<ChatSessionEntry[]>([])

  const registerSession = useCallback((threadId: string, initialPrompt?: string) => {
    setSessions((current) => {
      if (current.some((session) => session.threadId === threadId)) return current
      return [...current, { threadId, initialPrompt }]
    })
  }, [])

  const removeSession = useCallback((threadId: string) => {
    setSessions((current) => current.filter((session) => session.threadId !== threadId))
  }, [])

  const value = useMemo(
    () => ({ sessions, registerSession, removeSession }),
    [sessions, registerSession, removeSession],
  )

  return <ChatSessionsContext.Provider value={value}>{children}</ChatSessionsContext.Provider>
}
