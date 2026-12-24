import { request } from '@/lib/http'

export type Session = {
  access_token: string
  token_type: 'bearer'
  user: { id: string; email: string }
}

const storageKey = 'document-copilot-session'
const listeners = new Set<() => void>()

function readSession(): Session | null {
  try {
    const raw = sessionStorage.getItem(storageKey)
    if (!raw) return null
    const value = JSON.parse(raw) as Partial<Session>
    return typeof value.access_token === 'string' && typeof value.user?.email === 'string'
      ? value as Session
      : null
  } catch {
    return null
  }
}

let session = readSession()

export function getSession() {
  return session
}

export function subscribeSession(listener: () => void) {
  listeners.add(listener)
  return () => { listeners.delete(listener) }
}

function setSession(value: Session | null) {
  session = value
  if (value) sessionStorage.setItem(storageKey, JSON.stringify(value))
  else sessionStorage.removeItem(storageKey)
  listeners.forEach((listener) => listener())
}

export function signOut() {
  setSession(null)
}

export async function authenticate(
  action: 'login' | 'register',
  email: string,
  password: string,
) {
  const result = await request<Session>(`/auth/${action}`, {
    method: 'POST',
    body: { email, password },
  })
  setSession(result)
}
