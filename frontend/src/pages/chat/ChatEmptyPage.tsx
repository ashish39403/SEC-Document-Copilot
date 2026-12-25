import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { ArrowUpRight, FileSearch2, LoaderCircle, Sparkles } from 'lucide-react'
import { toast } from 'sonner'

import { Badge } from '@/components/ui/badge'
import { PromptSuggestion } from '@/components/ui/prompt-suggestion'
import { useThreads } from '@/hooks/useThreads'
import { EXAMPLE_QUESTIONS } from '@/lib/suggestions'

export function ChatEmptyPage() {
  const navigate = useNavigate()
  const { createNewThread } = useThreads()
  const [isStarting, setIsStarting] = useState(false)

  async function startConversation(prompt?: string) {
    if (isStarting) return
    setIsStarting(true)
    try {
      const id = await createNewThread()
      navigate(`/chats/${id}`, prompt ? { state: { initialPrompt: prompt } } : undefined)
    } catch (error) {
      toast.error(error instanceof Error ? error.message : 'Could not start a conversation.')
    } finally {
      setIsStarting(false)
    }
  }

  return (
    <main className="flex min-h-0 flex-1 items-center justify-center overflow-y-auto bg-gradient-to-b from-background via-background to-muted/30 px-5 py-10 sm:px-8">
      <div className="w-full max-w-[800px] animate-[float-in_.45s_ease-out_both]">
        <div className="mb-8 flex flex-col items-center text-center sm:mb-10">
          <div className="mb-6 flex size-16 items-center justify-center rounded-[22px] border bg-card text-foreground shadow-sm">
            <div className="relative flex size-11 items-center justify-center rounded-2xl bg-primary text-primary-foreground shadow-sm">
              <FileSearch2 className="size-6 stroke-[1.7]" />
              <Sparkles className="absolute -right-1.5 -top-1.5 size-4 text-slate-500" />
            </div>
          </div>
          <Badge variant="outline" className="mb-4 h-7 gap-2 rounded-full bg-card px-3 text-xs font-medium text-muted-foreground">
            <span className="size-1.5 rounded-full bg-primary" aria-hidden="true" />
            SEC filing research
          </Badge>
          <h1 className="max-w-2xl text-balance text-3xl font-semibold tracking-[-0.045em] text-foreground sm:text-[44px] sm:leading-[1.08]">
            Research the filing.
            <span className="block text-muted-foreground">See the evidence.</span>
          </h1>
          <p className="mt-4 max-w-lg text-pretty text-sm leading-6 text-muted-foreground sm:text-[15px]">
            Ask a question about a company or reporting period. Each answer links back to
            the passages and tables behind it.
          </p>
          <p className="mt-3 max-w-xl text-pretty text-xs leading-5 text-muted-foreground">
            Indexed corpus: Apple and Microsoft FY2021–FY2025; NVIDIA FY2022–FY2025.
            Fourteen annual filings are ready to search.
          </p>
        </div>

        <section className="rounded-2xl border bg-card/90 p-3 shadow-sm backdrop-blur-sm sm:p-4" aria-label="Suggested research questions">
          <div className="flex items-center justify-between px-2 pb-3 pt-1">
            <div>
              <p className="text-xs font-semibold text-foreground">Start with a question</p>
              <p className="mt-0.5 text-[11px] text-muted-foreground">Examples from the indexed filings</p>
            </div>
            <ArrowUpRight className="size-4 text-muted-foreground" />
          </div>
          <div className="grid gap-2 sm:grid-cols-2">
            {EXAMPLE_QUESTIONS.map((question) => (
              <PromptSuggestion
                key={question}
                variant="outline"
                size="default"
                className="group h-auto min-h-[66px] w-full min-w-0 justify-between gap-3 whitespace-normal rounded-lg border bg-background px-3.5 py-3 text-left text-[13px] leading-5 font-medium text-foreground transition-colors hover:bg-muted focus-visible:ring-2"
                disabled={isStarting}
                onClick={() => void startConversation(question)}
              >
                <span className="min-w-0 flex-1 whitespace-normal">{question}</span>
                <ArrowUpRight className="size-4 shrink-0 text-muted-foreground transition-transform group-hover:-translate-y-0.5 group-hover:translate-x-0.5 group-hover:text-foreground" />
              </PromptSuggestion>
            ))}
          </div>
        </section>
        <p className="mt-5 text-center text-[11px] text-muted-foreground">
          Verify important figures against the linked filing source.
        </p>
        {isStarting ? (
          <p className="mt-3 flex items-center justify-center gap-2 text-xs text-muted-foreground" role="status">
            <LoaderCircle className="size-3.5 animate-spin" aria-hidden="true" />
            Opening your research chat…
          </p>
        ) : null}
      </div>
    </main>
  )
}
