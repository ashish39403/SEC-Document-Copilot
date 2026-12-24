import { useState } from 'react'
import type { UIMessage } from 'ai'
import { Check, Copy } from 'lucide-react'
import { toast } from 'sonner'

import { AssistantMarkdown } from '@/components/chat/AssistantMarkdown'
import { CitationChip } from '@/components/chat/CitationChip'
import { Button } from '@/components/ui/button'
import {
  citationsFromMessage,
  textFromMessage,
  type CitationPayload,
} from '@/lib/citations'

type AssistantMessageProps = {
  message: UIMessage
  selectedCitationIndex: number | null
  onSelectCitation: (citation: CitationPayload) => void
  isStreaming?: boolean
}

function CopyButton({ text }: { text: string }) {
  const [copied, setCopied] = useState(false)

  async function handleCopy() {
    try {
      await navigator.clipboard.writeText(text)
      setCopied(true)
      window.setTimeout(() => setCopied(false), 1500)
    } catch {
      toast.error('Could not copy the answer.')
    }
  }

  return (
    <Button
      type="button"
      variant="ghost"
      size="icon-sm"
      className="text-muted-foreground"
      onClick={() => void handleCopy()}
      aria-label={copied ? 'Answer copied' : 'Copy answer'}
      title={copied ? 'Copied' : 'Copy answer'}
    >
      {copied ? <Check className="size-3.5" /> : <Copy className="size-3.5" />}
    </Button>
  )
}

export function AssistantMessage({
  message,
  selectedCitationIndex,
  onSelectCitation,
  isStreaming = false,
}: AssistantMessageProps) {
  const text = textFromMessage(message)
  const citations = citationsFromMessage(message)
  const hasNoEvidence = !isStreaming && text.length > 0 && citations.length === 0

  return (
    <div className="min-w-0 rounded-xl border bg-card p-3.5 sm:p-4">
      {text && !hasNoEvidence ? (
        <AssistantMarkdown
          text={text}
          citations={citations}
          selectedCitationIndex={selectedCitationIndex}
          onSelectCitation={onSelectCitation}
        />
      ) : null}

      {isStreaming && text ? (
        <span className="ml-1 inline-block h-4 w-1.5 translate-y-0.5 animate-pulse rounded-sm bg-primary" aria-label="Answer is streaming" />
      ) : null}

      {isStreaming && !text ? (
        <p className="text-sm text-muted-foreground" role="status">Preparing a source-backed answer…</p>
      ) : null}

      {hasNoEvidence ? (
        <div className="flex flex-col gap-1 rounded-lg border bg-muted/40 px-3 py-3">
          <p className="text-sm font-medium text-foreground">Not enough filing evidence</p>
          <p className="text-xs leading-5 text-muted-foreground">
            Try narrowing the company, filing, or reporting period.
          </p>
        </div>
      ) : null}

      {citations.length > 0 ? (
        <div className="mt-4 border-t pt-3">
          <div className="mb-2 flex items-center justify-between gap-3">
            <p className="text-xs font-medium text-foreground">Sources</p>
            <p className="text-[10px] text-muted-foreground">Open a filing passage</p>
          </div>
          <div className="flex flex-wrap gap-1.5">
            {citations.map((citation) => (
              <CitationChip
                key={`${citation.chunkId}-${citation.citationIndex}`}
                citation={citation}
                selected={selectedCitationIndex === citation.citationIndex}
                onSelect={onSelectCitation}
              />
            ))}
          </div>
        </div>
      ) : null}

      {!isStreaming && text && !hasNoEvidence ? (
        <div className="mt-2 flex items-center justify-end border-t pt-1">
          <CopyButton text={text} />
        </div>
      ) : null}
    </div>
  )
}
