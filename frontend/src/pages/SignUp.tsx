import { useState, type FormEvent } from 'react'
import { Link, useNavigate } from 'react-router-dom'

import { AuthLayout } from '@/components/AuthLayout'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { authenticate } from '@/lib/auth'

export function SignUp() {
  const navigate = useNavigate()
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [confirmPassword, setConfirmPassword] = useState('')
  const [error, setError] = useState<string | null>(null)
  const [isSubmitting, setIsSubmitting] = useState(false)

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setError(null)

    if (password !== confirmPassword) {
      setError('Passwords do not match.')
      return
    }

    if (password.length < 12) {
      setError('Password must be at least 12 characters.')
      return
    }

    setIsSubmitting(true)

    try {
      await authenticate('register', email.trim(), password)
      navigate('/chats', { replace: true })
    } catch (error) {
      setError(error instanceof Error ? error.message : 'Registration failed')
    } finally {
      setIsSubmitting(false)
    }
  }

  return (
    <AuthLayout
      title="Create account"
      description="Create an account to save your private filing research conversations."
    >
      <form className="space-y-4" onSubmit={handleSubmit}>
        <div className="space-y-2.5">
          <Label htmlFor="email" className="text-xs font-medium text-slate-700">Email</Label>
          <Input
            id="email"
            type="email"
            autoComplete="email"
            required
            value={email}
            onChange={(event) => setEmail(event.target.value)}
            placeholder="you@example.com"
            className="h-11 rounded-lg bg-background px-3.5 placeholder:text-muted-foreground"
          />
        </div>

        <div className="space-y-2.5">
          <Label htmlFor="password" className="text-xs font-medium text-slate-700">Password</Label>
          <Input
            id="password"
            type="password"
            autoComplete="new-password"
            required
            minLength={12}
            value={password}
            onChange={(event) => setPassword(event.target.value)}
            className="h-11 rounded-lg bg-background px-3.5"
          />
          <p className="text-xs text-muted-foreground">Use at least 12 characters.</p>
        </div>

        <div className="space-y-2.5">
          <Label htmlFor="confirm-password" className="text-xs font-medium text-slate-700">Confirm password</Label>
          <Input
            id="confirm-password"
            type="password"
            autoComplete="new-password"
            required
            value={confirmPassword}
            onChange={(event) => setConfirmPassword(event.target.value)}
            className="h-11 rounded-lg bg-background px-3.5"
          />
        </div>

        {error ? (
          <p className="rounded-xl border border-red-200/80 bg-red-50/70 px-3 py-2.5 text-sm text-red-800" role="alert">
            {error}
          </p>
        ) : null}

        <Button type="submit" className="h-11 w-full rounded-lg text-sm font-medium" disabled={isSubmitting}>
          {isSubmitting ? 'Creating account…' : 'Create account'}
        </Button>
      </form>

      <p className="mt-5 text-center text-xs text-slate-500">
        Already have an account?{' '}
        <Link to="/login" className="font-semibold text-slate-800 underline-offset-4 hover:underline">
          Sign in
        </Link>
      </p>
    </AuthLayout>
  )
}
