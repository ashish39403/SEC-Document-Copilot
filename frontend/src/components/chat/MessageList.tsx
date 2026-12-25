import type { ChatStatus, UIMessage } from 'ai'
import { FileSearch2 } from 'lucide-react'

import { MessageBubble } from '@/components/chat/MessageBubble'
import { PipelineStatus } from '@/components/chat/PipelineStatus'
import {
  ChatContainerContent,
  ChatContainerRoot,
} from '@/components/ui/chat-container'
import { PromptSuggestion } from '@/components/ui/prompt-suggestion'
import { ScrollButton } from '@/components/ui/scroll-button'
import {
  textFromMessage,
  type CitationPayload,
  type PipelineStatus as PipelineStatusState,
} from '@/lib/citations'
import { EXAMPLE_QUESTIONS } from '@/lib/suggestions'

type MessageListProps = {
  messages: UIMessage[]
  status: ChatStatus
  pipelineStatus: PipelineStatusState | null
  selectedCitationIndex: number | null
  onSelectCitation: (citation: CitationPayload) => void
  onSendSuggestion: (text: string) => void
}

export function MessageList({
  messages,
  status,
  pipelineStatus,
  selectedCitationIndex,
  onSelectCitation,
  onSendSuggestion,
}: MessageListProps) {
  const isBusy = status === 'submitted' || status === 'streaming'
  const lastMessage = messages[messages.length - 1]
  const lastIsStreamingAssistant =
    status === 'streaming' &&
    lastMessage?.role === 'assistant' &&
    textFromMessage(lastMessage).length > 0

  // Show the pipeline block while the model is working but before answer text arrives.
  const showPipeline = isBusy && !lastIsStreamingAssistant

  return (
    <ChatContainerRoot className="relative flex-1">
      <ChatContainerContent className="mx-auto w-full max-w-[800px] gap-7 px-4 py-6 sm:gap-8 sm:px-7 sm:py-8">
        {messages.length === 0 ? (
          <div className="flex flex-1 flex-col items-center justify-center gap-6 py-12 text-center">
            <div className="flex size-12 items-center justify-center rounded-xl border bg-card text-foreground shadow-sm">
              <FileSearch2 className="size-5" />
            </div>
            <div className="space-y-1">
              <h2 className="text-xl font-semibold tracking-[-0.035em] text-slate-900">
                What are you researching?
              </h2>
              <p className="text-sm text-slate-500">
                Start with a question about a company or its filing.
              </p>
            </div>
            <div className="grid w-full max-w-[620px] gap-2 sm:grid-cols-2">
              {EXAMPLE_QUESTIONS.map((question) => (
                <PromptSuggestion
                  key={question}
                  variant="outline"
                  size="default"
                  className="h-auto min-h-[58px] w-full min-w-0 justify-start whitespace-normal rounded-lg border bg-card px-3.5 py-3 text-left text-xs leading-5 font-medium text-foreground transition-colors hover:bg-muted"
                  disabled={isBusy}
                  onClick={() => onSendSuggestion(question)}
                >
                  <span className="min-w-0 whitespace-normal">{question}</span>
                </PromptSuggestion>
              ))}
            </div>
          </div>
        ) : null}

        {messages.map((message) => (
          <MessageBubble
            key={message.id}
            message={message}
            selectedCitationIndex={selectedCitationIndex}
            onSelectCitation={onSelectCitation}
            isStreaming={message === lastMessage && lastIsStreamingAssistant}
          />
        ))}

        {showPipeline ? (
          <PipelineStatus
            isSubmitted={status === 'submitted'}
            pipelineStatus={pipelineStatus}
          />
        ) : null}
      </ChatContainerContent>

      <div className="pointer-events-none absolute inset-x-0 bottom-4 flex justify-center">
        <div className="pointer-events-auto">
          <ScrollButton />
        </div>
      </div>
    </ChatContainerRoot>
  )
}
