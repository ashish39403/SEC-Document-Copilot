import { Link } from 'react-router-dom'
import { AlertTriangle, RotateCw } from 'lucide-react'

import { Alert, AlertDescription, AlertTitle } from '@/components/ui/alert'
import { Button } from '@/components/ui/button'
import { classifyChatError } from '@/lib/chat-errors'

type ChatErrorProps = {
  error: Error
  onRetry: () => void
}

export function ChatError({ error, onRetry }: ChatErrorProps) {
  const classified = classifyChatError(error)

  return (
    <Alert variant="destructive">
      <AlertTriangle />
      <AlertTitle>{classified.title}</AlertTitle>
      <AlertDescription>
        {classified.message}
        {classified.showLoginLink ? (
          <Link to="/login" className="mt-1 inline-block font-medium text-foreground">
            Sign in again
          </Link>
        ) : classified.kind === 'auth' ? (
          <Link to="/chats" className="mt-1 inline-block font-medium text-foreground">
            Back to conversations
          </Link>
        ) : (
          <Button
            type="button"
            variant="outline"
            size="sm"
            className="mt-2 h-8"
            onClick={onRetry}
          >
            <RotateCw data-icon="inline-start" /> Try again
          </Button>
        )}
      </AlertDescription>
    </Alert>
  )
}
