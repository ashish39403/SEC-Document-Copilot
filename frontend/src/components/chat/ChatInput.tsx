import { useState } from 'react'
import type { ChatStatus } from 'ai'
import { ArrowUp, CornerDownLeft, Square } from 'lucide-react'

import { Button } from '@/components/ui/button'
import {
  PromptInput,
  PromptInputAction,
  PromptInputActions,
  PromptInputTextarea,
} from '@/components/ui/prompt-input'

type ChatInputProps = {
  status: ChatStatus
  onSend: (text: string) => void
  onStop: () => void
}

export function ChatInput({ status, onSend, onStop }: ChatInputProps) {
  const [input, setInput] = useState('')
  const isBusy = status === 'submitted' || status === 'streaming'

  function submit() {
    const text = input.trim()
    if (!text || isBusy) return
    onSend(text)
    setInput('')
  }

  return (
    <div className="border-t bg-background px-3 pt-3 pb-[calc(0.75rem+env(safe-area-inset-bottom,0px))] sm:px-6 sm:pb-4 sm:pt-4">
      <div className="mx-auto w-full max-w-[800px]">
        <PromptInput
          value={input}
          onValueChange={setInput}
          isLoading={isBusy}
          onSubmit={submit}
          className="rounded-xl border bg-card p-2 shadow-sm transition-shadow focus-within:shadow-md"
        >
          <PromptInputTextarea
            placeholder="Ask about a company, filing, or financial trend…"
            aria-label="Ask a question about SEC filings"
            disabled={isBusy}
            className="min-h-[52px] px-2 pt-2 text-sm leading-6 placeholder:text-muted-foreground sm:min-h-[58px]"
          />
          <PromptInputActions className="justify-between px-1 pb-0.5 pt-1">
            <div className="flex items-center gap-1.5 pl-1 text-[10px] text-muted-foreground">
              <span className="flex size-5 items-center justify-center rounded border bg-muted">
                <CornerDownLeft className="size-3" />
              </span>
              <span>Enter to send</span>
              <span className="mx-0.5 text-slate-300">·</span>
              <span className="hidden sm:inline">Shift + Enter for a new line</span>
            </div>
            {isBusy ? (
              <PromptInputAction tooltip="Stop">
                  <Button type="button" size="icon" variant="secondary" className="size-11 rounded-xl" onClick={onStop} aria-label="Stop generating">
                  <Square className="size-4 fill-current" />
                </Button>
              </PromptInputAction>
            ) : (
              <PromptInputAction tooltip="Send">
                <Button
                  type="button"
                  size="icon"
                  className="size-11 rounded-xl"
                  onClick={submit}
                  disabled={input.trim() === ''}
                  aria-label="Send message"
                >
                  <ArrowUp className="size-4" />
                </Button>
              </PromptInputAction>
            )}
          </PromptInputActions>
        </PromptInput>
        <p className="mt-2.5 text-center text-[10px] leading-4 text-slate-500 sm:text-[11px]">
          Answers are grounded in SEC filings. Verify important figures against the source.
        </p>
      </div>
    </div>
  )
}
