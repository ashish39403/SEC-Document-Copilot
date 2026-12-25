import { useEffect, useState } from 'react'
import { BookOpenText, Check, CircleDot, LoaderCircle, Search, ShieldCheck } from 'lucide-react'

import { cn } from '@/lib/utils'
import { type PipelineStatus as PipelineStatusState } from '@/lib/citations'

type PipelineStatusProps = {
  isSubmitted: boolean
  pipelineStatus: PipelineStatusState | null
}

const steps = [
  { label: 'Understand', icon: CircleDot },
  { label: 'Search', icon: Search },
  { label: 'Verify', icon: ShieldCheck },
  { label: 'Answer', icon: BookOpenText },
]

function activeStep(stage: PipelineStatusState['stage'] | undefined): number {
  if (stage === 'searching' || stage === 'reading') return 1
  if (stage === 'verifying' || stage === 'retrying') return 2
  if (stage === 'streaming') return 3
  return 0
}

export function PipelineStatus({ isSubmitted, pipelineStatus }: PipelineStatusProps) {
  const [elapsedSeconds, setElapsedSeconds] = useState(0)
  const currentStep = activeStep(pipelineStatus?.stage)
  const message = isSubmitted && !pipelineStatus
    ? 'Getting your research started…'
    : (pipelineStatus?.message ?? 'Searching filing sources…')

  useEffect(() => {
    const startedAt = Date.now()
    const intervalId = window.setInterval(() => {
      setElapsedSeconds(Math.floor((Date.now() - startedAt) / 1000))
    }, 1000)

    return () => window.clearInterval(intervalId)
  }, [])

  return (
    <section
      role="status"
      aria-live="polite"
      aria-atomic="true"
      aria-label="Research progress"
      className="w-full max-w-xl rounded-xl border bg-card p-3.5 shadow-sm sm:p-4"
    >
      <div className="flex items-start gap-3">
        <div className="flex size-9 shrink-0 items-center justify-center rounded-lg bg-muted text-foreground">
          <LoaderCircle className="size-4 animate-spin" aria-hidden="true" />
        </div>
        <div className="min-w-0 flex-1">
          <p className="text-sm font-medium text-foreground">Researching your question</p>
          <p className="mt-1 text-xs leading-5 text-muted-foreground">{message}</p>
        </div>
      </div>

      <ol className="mt-4 grid grid-cols-4 gap-1.5 sm:gap-2" aria-label="Research stages">
        {steps.map((step, index) => {
          const StepIcon = step.icon
          const isComplete = index < currentStep
          const isCurrent = index === currentStep

          return (
            <li key={step.label} className="min-w-0">
              <div
                className={cn(
                  'mb-1.5 h-1 rounded-full bg-muted',
                  (isComplete || isCurrent) && 'bg-primary',
                )}
              />
              <div
                className={cn(
                  'flex items-center gap-1 text-[9px] leading-4 sm:gap-1.5 sm:text-[11px]',
                  isCurrent ? 'font-medium text-foreground' : 'text-muted-foreground',
                )}
                aria-current={isCurrent ? 'step' : undefined}
              >
                {isComplete ? (
                  <Check className="size-3 shrink-0" aria-hidden="true" />
                ) : (
                  <StepIcon className="size-3 shrink-0" aria-hidden="true" />
                )}
                <span className="truncate">{step.label}</span>
              </div>
            </li>
          )
        })}
      </ol>
      {elapsedSeconds >= 5 ? (
        <p className="mt-3 text-[11px] text-muted-foreground" aria-hidden="true">
          Working for {elapsedSeconds}s · Checking filing evidence and citations.
        </p>
      ) : null}
    </section>
  )
}
