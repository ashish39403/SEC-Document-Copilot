import { createContext } from 'react'

export type ChatSessionEntry = {
  threadId: string
  initialPrompt?: string
}

export type ChatSessionsContextValue = {
  sessions: ChatSessionEntry[]
  registerSession: (threadId: string, initialPrompt?: string) => void
  removeSession: (threadId: string) => void
}

export const ChatSessionsContext = createContext<ChatSessionsContextValue | null>(null)
