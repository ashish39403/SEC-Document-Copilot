import type { ReactNode } from 'react'
import { ArrowUpRight, FileSearch2, ShieldCheck } from 'lucide-react'

import { Logo } from '@/components/Logo'
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from '@/components/ui/card'

type AuthLayoutProps = {
  title: string
  description?: string
  children: ReactNode
}

export function AuthLayout({ title, description, children }: AuthLayoutProps) {
  return (
    <main className="min-h-svh p-3 sm:p-5 lg:p-7">
      <div className="mx-auto grid min-h-[calc(100svh-1.5rem)] max-w-[1440px] overflow-hidden rounded-2xl border bg-card shadow-sm sm:min-h-[calc(100svh-2.5rem)] lg:grid-cols-[1.05fr_.95fr] lg:rounded-3xl">
        <section className="relative hidden border-r bg-muted/40 p-10 lg:flex lg:flex-col lg:justify-between xl:p-14">
          <div className="relative z-10">
            <Logo />
          </div>
          <div className="relative z-10 max-w-xl pb-6">
            <div className="mb-8 flex size-14 items-center justify-center rounded-2xl border bg-card text-foreground shadow-sm">
              <FileSearch2 className="size-6 stroke-[1.6]" />
            </div>
            <p className="mb-4 text-[11px] font-semibold tracking-[0.18em] text-slate-500 uppercase">
              Financial research, with sources
            </p>
            <h1 className="text-balance text-[clamp(2.8rem,5vw,5rem)] leading-[.98] font-medium tracking-[-0.065em] text-slate-900">
              Read beyond
              <span className="block text-slate-500">the headline.</span>
            </h1>
            <p className="mt-6 max-w-md text-pretty text-[15px] leading-7 text-slate-600">
              Explore SEC filings with answers tied to the passages and tables that support them.
            </p>
          </div>
          <div className="relative z-10 flex items-center gap-2 text-xs text-slate-500">
            <ShieldCheck className="size-4" />
            <span>Private conversations · source-linked answers</span>
          </div>
        </section>

        <section className="flex min-h-[calc(100svh-1.5rem)] items-center justify-center px-5 py-10 sm:min-h-[calc(100svh-2.5rem)] sm:px-10 lg:px-12">
          <div className="w-full max-w-[390px] animate-[float-in_.4s_ease-out_both]">
            <div className="mb-9 lg:hidden">
              <Logo />
            </div>
            <Card className="rounded-2xl border shadow-md">
              <CardHeader className="space-y-2 px-6 pb-5 pt-7 sm:px-8 sm:pt-8">
                <div className="mb-2 inline-flex w-fit items-center gap-2 rounded-md border bg-muted px-2.5 py-1 text-[10px] font-semibold tracking-[0.12em] text-muted-foreground uppercase">
                  <span className="size-1.5 rounded-full bg-slate-500" />
                  Research workspace
                </div>
                <CardTitle className="text-[26px] font-semibold tracking-[-0.04em] text-slate-900">
                  {title}
                </CardTitle>
                {description ? (
                  <CardDescription className="text-[13px] leading-5 text-slate-600">
                    {description}
                  </CardDescription>
                ) : null}
              </CardHeader>
              <CardContent className="px-6 pb-7 sm:px-8 sm:pb-8">{children}</CardContent>
            </Card>
            <p className="mt-5 flex items-center justify-center gap-1.5 text-center text-[11px] text-slate-500">
              A focused workspace for filing research <ArrowUpRight className="size-3" />
            </p>
          </div>
        </section>
      </div>
    </main>
  )
}
