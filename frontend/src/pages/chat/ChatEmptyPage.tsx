import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { ArrowUpRight, FileSearch2, LoaderCircle, Sparkles } from 'lucide-react'
import { toast } from 'sonner'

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
    <main className="flex min-h-0 flex-1 items-center justify-center overflow-y-auto px-5 py-10 sm:px-8">
      <div className="w-full max-w-[760px] animate-[float-in_.45s_ease-out_both]">
        <div className="mb-8 flex flex-col items-center text-center sm:mb-10">
          <div className="mb-6 flex size-14 items-center justify-center rounded-2xl border bg-card text-foreground shadow-sm">
            <div className="relative flex size-10 items-center justify-center rounded-xl bg-primary text-primary-foreground">
              <FileSearch2 className="size-6 stroke-[1.7]" />
              <Sparkles className="absolute -right-1.5 -top-1.5 size-4 text-slate-500" />
            </div>
          </div>
          <div className="mb-4 inline-flex items-center gap-2 rounded-md border bg-card px-3 py-1.5">
            <span className="size-1.5 rounded-full bg-primary" />
            <span className="text-xs font-medium text-muted-foreground">
              SEC filing research
            </span>
          </div>
          <h1 className="max-w-2xl text-balance text-3xl font-semibold tracking-[-0.045em] text-slate-900 sm:text-[42px] sm:leading-[1.12]">
            Research the filing.
            <span className="block text-slate-500">See the evidence.</span>
          </h1>
          <p className="mt-4 max-w-lg text-pretty text-sm leading-6 text-slate-600 sm:text-[15px]">
            Ask a question about a company or reporting period. Each answer links back to
            the passages and tables behind it.
          </p>
        </div>

        <section className="rounded-2xl border bg-card p-3 shadow-sm sm:p-4" aria-label="Suggested research questions">
          <div className="flex items-center justify-between px-2 pb-3 pt-1">
            <div>
              <p className="text-xs font-semibold text-slate-800">Start with a question</p>
              <p className="mt-0.5 text-[11px] text-slate-500">A few ideas to explore</p>
            </div>
            <ArrowUpRight className="size-4 text-slate-400" />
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
                <ArrowUpRight className="size-4 shrink-0 text-slate-400 transition-transform group-hover:-translate-y-0.5 group-hover:translate-x-0.5 group-hover:text-slate-700" />
              </PromptSuggestion>
            ))}
          </div>
        </section>
        <p className="mt-5 text-center text-[11px] text-slate-500">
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
