import { useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { Loader2, MessageSquareText, Plus, RotateCw, Trash2, X } from 'lucide-react'
import { toast } from 'sonner'

import { Logo } from '@/components/Logo'
import { UserMenu } from '@/components/chat/UserMenu'
import {
  AlertDialog,
  AlertDialogAction,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogMedia,
  AlertDialogTitle,
} from '@/components/ui/alert-dialog'
import { Button } from '@/components/ui/button'
import {
  Sidebar,
  SidebarContent,
  SidebarFooter,
  SidebarGroup,
  SidebarGroupContent,
  SidebarGroupLabel,
  SidebarHeader,
  SidebarMenu,
  SidebarMenuAction,
  SidebarMenuButton,
  SidebarMenuItem,
  SidebarMenuSkeleton,
  useSidebar,
} from '@/components/ui/sidebar'
import { useThreads } from '@/hooks/useThreads'
import { useChatSessions } from '@/hooks/useChatSessions'
import type { ThreadSummary } from '@/lib/chat'
import { groupByRecency } from '@/lib/format'

export function ThreadSidebar() {
  const navigate = useNavigate()
  const { threadId } = useParams()
  const { setOpenMobile, isMobile } = useSidebar()
  const { threads, isLoading, error, refreshThreads, createNewThread, deleteThread } = useThreads()
  const { removeSession } = useChatSessions()
  const [isCreating, setIsCreating] = useState(false)
  const [isRetryingThreads, setIsRetryingThreads] = useState(false)
  const [threadToDelete, setThreadToDelete] = useState<ThreadSummary | null>(null)
  const [isDeleting, setIsDeleting] = useState(false)

  const groups = groupByRecency(threads, (thread) => thread.updatedAt)
  const showThreadLoading = isLoading || isRetryingThreads

  async function handleNewChat() {
    setIsCreating(true)
    try {
      const id = await createNewThread()
      navigate(`/chats/${id}`)
      if (isMobile) setOpenMobile(false)
    } catch (error) {
      toast.error(error instanceof Error ? error.message : 'Could not start a conversation.')
    } finally {
      setIsCreating(false)
    }
  }

  async function handleDeleteThread() {
    if (!threadToDelete) return

    setIsDeleting(true)
    try {
      await deleteThread(threadToDelete.id)
      removeSession(threadToDelete.id)
      toast.success('Conversation deleted')

      if (threadToDelete.id === threadId) {
        navigate('/chats', { replace: true })
      }

      if (isMobile) setOpenMobile(false)
      setThreadToDelete(null)
    } catch (err) {
      const message = err instanceof Error ? err.message : 'Could not delete conversation.'
      toast.error(message)
    } finally {
      setIsDeleting(false)
    }
  }

  async function handleRetryThreads() {
    if (isRetryingThreads) return
    setIsRetryingThreads(true)
    try {
      await refreshThreads()
    } finally {
      setIsRetryingThreads(false)
    }
  }

  return (
    <>
      <Sidebar variant="floating" className="app-sidebar">
        <SidebarHeader className="gap-5 p-4 pb-3">
          <div className="flex items-center justify-between gap-2">
            <Logo className="px-1 py-1" />
            {isMobile ? (
              <Button
                type="button"
                variant="ghost"
                size="icon"
                className="size-10 shrink-0 rounded-lg"
                aria-label="Close conversations sidebar"
                onClick={() => setOpenMobile(false)}
              >
                <X />
              </Button>
            ) : null}
          </div>
          <Button
            className="h-10 w-full justify-start gap-2.5 rounded-lg px-3 text-left"
            onClick={() => void handleNewChat()}
            disabled={isCreating}
          >
            {isCreating ? <Loader2 className="size-4 animate-spin" /> : <Plus className="size-4" />}
            <span className="font-medium">{isCreating ? 'Creating workspace…' : 'New research chat'}</span>
          </Button>
        </SidebarHeader>

        <SidebarContent className="px-2">
          <div className="mx-3 mb-1 mt-2 flex items-center justify-between border-t pt-4">
            <span className="text-xs font-medium text-muted-foreground">
              Conversations
            </span>
            <span className="rounded-md border bg-background px-2 py-0.5 text-xs text-muted-foreground">
              {threads.length}
            </span>
          </div>
          {showThreadLoading ? (
            <SidebarGroup>
              <SidebarGroupContent>
                <SidebarMenu>
                  {Array.from({ length: 5 }).map((_, index) => (
                    <SidebarMenuItem key={index}>
                      <SidebarMenuSkeleton />
                    </SidebarMenuItem>
                  ))}
                </SidebarMenu>
              </SidebarGroupContent>
            </SidebarGroup>
          ) : null}

          {!showThreadLoading && error ? (
            <div className="flex flex-col items-start gap-2 px-3 py-2">
              <p className="text-sm text-destructive" role="alert">{error}</p>
              <Button
                type="button"
                variant="outline"
                size="sm"
                disabled={isRetryingThreads}
                onClick={() => void handleRetryThreads()}
              >
                <RotateCw data-icon="inline-start" className={isRetryingThreads ? 'animate-spin' : undefined} />
                {isRetryingThreads ? 'Trying again…' : 'Retry'}
              </Button>
            </div>
          ) : null}

          {!showThreadLoading && !error && threads.length === 0 ? (
            <p className="px-3 py-2 text-sm text-muted-foreground">No conversations yet.</p>
          ) : null}

          {!showThreadLoading && !error
            ? groups.map((group) => (
                <SidebarGroup key={group.label}>
                  <SidebarGroupLabel>{group.label}</SidebarGroupLabel>
                  <SidebarGroupContent>
                    <SidebarMenu>
                      {group.items.map((thread) => (
                        <SidebarMenuItem key={thread.id}>
                          <SidebarMenuButton
                            asChild
                            isActive={thread.id === threadId}
                            tooltip={thread.title}
                          >
                            <Link
                              to={`/chats/${thread.id}`}
                              onClick={() => {
                                if (isMobile) setOpenMobile(false)
                              }}
                            >
                              <MessageSquareText className="size-4 shrink-0 text-slate-400" />
                              <span className="truncate">{thread.title}</span>
                            </Link>
                          </SidebarMenuButton>
                          <SidebarMenuAction
                            showOnHover
                            aria-label={`Delete conversation: ${thread.title}`}
                            title="Delete conversation"
                            className="text-muted-foreground hover:bg-destructive/10 hover:text-destructive focus-visible:text-destructive"
                            disabled={isDeleting}
                            onClick={(event) => {
                              event.preventDefault()
                              event.stopPropagation()
                              setThreadToDelete(thread)
                            }}
                          >
                            {isDeleting && threadToDelete?.id === thread.id ? (
                              <Loader2 className="animate-spin" />
                            ) : (
                              <Trash2 />
                            )}
                          </SidebarMenuAction>
                        </SidebarMenuItem>
                      ))}
                    </SidebarMenu>
                  </SidebarGroupContent>
                </SidebarGroup>
              ))
            : null}
        </SidebarContent>

        <SidebarFooter>
          <UserMenu />
        </SidebarFooter>
      </Sidebar>

      <AlertDialog
        open={threadToDelete !== null}
        onOpenChange={(open) => {
          if (!open && !isDeleting) setThreadToDelete(null)
        }}
      >
        <AlertDialogContent>
          <AlertDialogHeader>
            <AlertDialogMedia className="bg-destructive/10 text-destructive">
              <Trash2 />
            </AlertDialogMedia>
            <AlertDialogTitle>Delete this conversation?</AlertDialogTitle>
            <AlertDialogDescription>
              This will permanently delete “{threadToDelete?.title}” and its message history.
              This action cannot be undone.
            </AlertDialogDescription>
          </AlertDialogHeader>
          <AlertDialogFooter>
            <AlertDialogCancel disabled={isDeleting}>Cancel</AlertDialogCancel>
            <AlertDialogAction
              variant="destructive"
              disabled={isDeleting}
              onClick={(event) => {
                event.preventDefault()
                void handleDeleteThread()
              }}
            >
              {isDeleting ? 'Deleting…' : 'Delete'}
            </AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>
    </>
  )
}
