import { useEffect, useRef, useState } from 'react'
import { Link, useLocation, useNavigate, useParams } from 'react-router-dom'
import { useChat } from '@ai-sdk/react'
import type { UIMessage } from 'ai'

import { ChatError } from '@/components/chat/ChatError'
import { ChatInput } from '@/components/chat/ChatInput'
import { MessageList } from '@/components/chat/MessageList'
import { SourcePassageSheet } from '@/components/chat/SourcePassageSheet'
import { Loader } from '@/components/ui/loader'
import { useChatTransport } from '@/hooks/useChatTransport'
import { useChatSessions } from '@/hooks/useChatSessions'
import { useThreads } from '@/hooks/useThreads'
import { classifyChatError } from '@/lib/chat-errors'
import { getThreadMessages } from '@/lib/chat'
import { type CitationPayload, type PipelineStatus as PipelineStatusState } from '@/lib/citations'
import { ApiError } from '@/lib/http'

type ChatThreadViewProps = {
  threadId: string
  initialMessages: UIMessage[]
  initialPrompt?: string
}

function ChatThreadView({ threadId, initialMessages, initialPrompt }: ChatThreadViewProps) {
  const { refreshThreads } = useThreads()
  const [pipelineStatus, setPipelineStatus] = useState<PipelineStatusState | null>(null)
  const [selectedCitation, setSelectedCitation] = useState<CitationPayload | null>(null)
  const transport = useChatTransport(threadId, setPipelineStatus)

  const { messages, sendMessage, status, error, stop, regenerate } = useChat({
    id: threadId,
    messages: initialMessages,
    transport,
    onFinish: () => {
      setPipelineStatus(null)
      void refreshThreads()
    },
  })

  function send(text: string) {
    setPipelineStatus(null)
    setSelectedCitation(null)
    void sendMessage({ text })
  }

  // Auto-send a starter prompt forwarded from the empty page, once.
  const sentInitial = useRef(false)
  useEffect(() => {
    if (!initialPrompt || sentInitial.current) return
    sentInitial.current = true
    send(initialPrompt)
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [initialPrompt])

  return (
    <div className="flex min-h-0 flex-1 flex-col">
      <MessageList
        messages={messages}
        status={status}
        pipelineStatus={pipelineStatus}
        selectedCitationIndex={selectedCitation?.citationIndex ?? null}
        onSelectCitation={setSelectedCitation}
        onSendSuggestion={send}
      />

      {error ? (
        <div className="mx-auto w-full max-w-3xl px-4 pb-2">
          <ChatError
            error={error}
            onRetry={() => void regenerate()}
            isRetrying={status === 'submitted' || status === 'streaming'}
          />
        </div>
      ) : null}

      <ChatInput status={status} onSend={send} onStop={stop} />

      <SourcePassageSheet
        citation={selectedCitation}
        onOpenChange={(open) => {
          if (!open) setSelectedCitation(null)
        }}
      />
    </div>
  )
}

function ChatThreadLoader({
  threadId,
  active,
  initialPrompt,
}: {
  threadId: string
  active: boolean
  initialPrompt?: string
}) {
  const navigate = useNavigate()
  const [initialMessages, setInitialMessages] = useState<UIMessage[] | null>(null)
  const [loadError, setLoadError] = useState<Error | null>(null)
  const [reloadKey, setReloadKey] = useState(0)

  useEffect(() => {
    let mounted = true

    async function load() {
      setLoadError(null)

      try {
        const messages = await getThreadMessages(threadId)
        if (mounted) {
          setInitialMessages(messages)
        }
      } catch (err) {
        if (!mounted) {
          return
        }

        const error = err instanceof Error ? err : new Error('Could not load this conversation.')

        if (err instanceof ApiError && err.status === 404) {
          navigate('/chats', { replace: true })
          return
        }

        if (err instanceof ApiError && err.status === 401) {
          navigate('/login', { replace: true })
          return
        }

        setLoadError(error)
      }
    }

    void load()

    return () => {
      mounted = false
    }
  }, [threadId, navigate, reloadKey])

  if (loadError) {
    const classified = classifyChatError(loadError)

    return (
      <div className={active ? 'flex min-h-0 flex-1 items-center justify-center p-6' : 'hidden'}>
        <div className="max-w-md space-y-3 text-center">
          <p className="text-sm font-medium text-destructive" role="alert">
            {classified.title}
          </p>
          <p className="text-sm text-muted-foreground">{classified.message}</p>
          {classified.showLoginLink ? (
            <Link to="/login" className="text-sm font-medium underline underline-offset-4">
              Sign in again
            </Link>
          ) : classified.kind === 'auth' ? (
            <Link to="/chats" className="text-sm font-medium underline underline-offset-4">
              Back to conversations
            </Link>
          ) : (
            <button
              type="button"
              className="text-sm font-medium underline underline-offset-4"
              onClick={() => setReloadKey((value) => value + 1)}
            >
              Try again
            </button>
          )}
        </div>
      </div>
    )
  }

  if (initialMessages === null) {
    return (
      <div className={active ? 'flex min-h-0 flex-1 items-center justify-center p-6' : 'hidden'}>
        <Loader variant="text-shimmer" text="Loading conversation…" />
      </div>
    )
  }

  return (
    <div className={active ? 'flex min-h-0 flex-1 flex-col' : 'hidden'}>
      <ChatThreadView
        threadId={threadId}
        initialMessages={initialMessages}
        initialPrompt={initialPrompt}
      />
    </div>
  )
}

export function ChatThreadPage() {
  const { threadId } = useParams()
  const location = useLocation()
  const navigate = useNavigate()
  const { sessions, registerSession } = useChatSessions()
  const initialPrompt = (location.state as { initialPrompt?: string } | null)?.initialPrompt

  useEffect(() => {
    if (!threadId) return
    registerSession(threadId, initialPrompt)
    if (initialPrompt) navigate(location.pathname, { replace: true, state: null })
  }, [threadId, initialPrompt, registerSession, navigate, location.pathname])

  if (!threadId) return null
  if (!sessions.some((session) => session.threadId === threadId)) {
    return <div className="flex min-h-0 flex-1 items-center justify-center p-6"><Loader variant="text-shimmer" text="Opening conversation…" /></div>
  }

  return null
}

export function ChatSessionsHost() {
  const { threadId: activeThreadId } = useParams()
  const { sessions } = useChatSessions()

  return (
    <>
      {sessions.map((session) => (
        <ChatThreadLoader
          key={session.threadId}
          threadId={session.threadId}
          initialPrompt={session.initialPrompt}
          active={session.threadId === activeThreadId}
        />
      ))}
    </>
  )
}
