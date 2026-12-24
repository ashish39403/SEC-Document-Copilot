import { memo } from 'react'
import type { UIMessage } from 'ai'
import { BookOpenText, LoaderCircle, ShieldCheck } from 'lucide-react'

import { AssistantMessage } from '@/components/chat/AssistantMessage'
import { LogoMark } from '@/components/Logo'
import { citationsFromMessage, textFromMessage, type CitationPayload } from '@/lib/citations'
import { Badge } from '@/components/ui/badge'

type MessageBubbleProps = {
  message: UIMessage
  selectedCitationIndex: number | null
  onSelectCitation: (citation: CitationPayload) => void
  isStreaming?: boolean
}

export const MessageBubble = memo(function MessageBubble({
  message,
  selectedCitationIndex,
  onSelectCitation,
  isStreaming,
}: MessageBubbleProps) {
  if (message.role === 'assistant') {
    const citationCount = citationsFromMessage(message).length

    return (
      <article className="flex min-w-0 items-start gap-2.5 sm:gap-3.5">
        <LogoMark className="mt-0.5 size-8 shrink-0 rounded-lg border bg-card p-1.5" />
        <div className="min-w-0 flex-1">
          <div className="mb-2 flex min-h-8 flex-wrap items-center gap-2">
            <span className="text-xs font-semibold text-foreground">Document Copilot</span>
            {citationCount > 0 ? (
              <Badge variant="secondary" className="h-5 gap-1 px-1.5 text-[10px] font-medium">
                <ShieldCheck /> {citationCount} {citationCount === 1 ? 'source' : 'sources'}
              </Badge>
            ) : isStreaming ? (
              <Badge variant="outline" className="h-5 gap-1 px-1.5 text-[10px] font-normal text-muted-foreground">
                <LoaderCircle className="animate-spin" /> Answering
              </Badge>
            ) : (
              <Badge variant="outline" className="h-5 gap-1 px-1.5 text-[10px] font-normal text-muted-foreground">
                <BookOpenText /> Insufficient evidence
              </Badge>
            )}
          </div>
          <AssistantMessage
            message={message}
            selectedCitationIndex={selectedCitationIndex}
            onSelectCitation={onSelectCitation}
            isStreaming={isStreaming}
          />
        </div>
      </article>
    )
  }

  const text = textFromMessage(message)

  return (
    <div className="flex justify-end">
      <div className="max-w-[84%] rounded-2xl rounded-br-md bg-primary px-4 py-3 text-[13px] leading-6 whitespace-pre-wrap text-primary-foreground sm:max-w-[76%] sm:px-5">
        {text}
      </div>
    </div>
  )
})
