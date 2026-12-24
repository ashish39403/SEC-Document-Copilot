import { Outlet, useParams } from 'react-router-dom'
import { ShieldCheck } from 'lucide-react'

import { ThreadSidebar } from '@/components/chat/ThreadSidebar'
import { ChatSessionsProvider } from '@/components/chat/ChatSessionsProvider'
import { ThreadsProvider } from '@/components/chat/ThreadsProvider'
import { ChatSessionsHost } from '@/pages/chat/ChatThreadPage'
import {
  SidebarInset,
  SidebarProvider,
  SidebarTrigger,
} from '@/components/ui/sidebar'
import { useThreads } from '@/hooks/useThreads'

function ChatHeader() {
  const { threadId } = useParams()
  const { threads } = useThreads()
  const activeThread = threads.find((thread) => thread.id === threadId)

  return (
    <header className="flex h-16 shrink-0 items-center justify-between gap-3 border-b bg-background px-4 sm:px-6">
      <div className="flex min-w-0 items-center gap-3">
        <SidebarTrigger className="size-9 rounded-lg border bg-background text-muted-foreground shadow-none hover:bg-muted hover:text-foreground" />
        <div className="min-w-0">
          <p className="truncate text-sm font-semibold tracking-[-0.02em] text-foreground">
            {activeThread?.title ?? 'Research workspace'}
          </p>
          <p className="mt-0.5 hidden text-[11px] font-medium tracking-[0.1em] text-muted-foreground uppercase sm:block">
            SEC filing research
          </p>
        </div>
      </div>
      <div className="hidden shrink-0 items-center gap-2 rounded-md border bg-card px-3 py-1.5 text-muted-foreground sm:flex">
        <ShieldCheck className="size-3.5 text-slate-600" />
        <span className="text-[11px] font-medium text-slate-700">Citation-backed research</span>
      </div>
    </header>
  )
}

export function ChatLayout() {
  return (
    <ThreadsProvider>
      <ChatSessionsProvider>
        <SidebarProvider>
          <ThreadSidebar />
          <SidebarInset className="app-main flex h-svh min-h-0 flex-col overflow-hidden rounded-none md:m-3 md:ml-0 md:h-[calc(100svh-1.5rem)] md:rounded-[28px]">
            <ChatHeader />
            <div className="flex min-h-0 flex-1 flex-col">
              <Outlet />
              <ChatSessionsHost />
            </div>
          </SidebarInset>
        </SidebarProvider>
      </ChatSessionsProvider>
    </ThreadsProvider>
  )
}
