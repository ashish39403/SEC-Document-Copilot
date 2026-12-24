import { ApiError, request, type RequestOptions } from '@/lib/http'
import { getSession, signOut } from '@/lib/auth'

export async function getAccessToken(): Promise<string | null> {
  return getSession()?.access_token ?? null
}

async function withAuth<T>(
  path: string,
  options: Omit<RequestOptions, 'accessToken'> = {},
): Promise<T> {
  try {
    return await request<T>(path, { ...options, accessToken: await getAccessToken() })
  } catch (error) {
    if (error instanceof ApiError && error.status === 401) signOut()
    throw error
  }
}

export const api = {
  get: <T>(path: string, options?: Omit<RequestOptions, 'accessToken' | 'method' | 'body'>) =>
    withAuth<T>(path, { ...options, method: 'GET' }),

  post: <T>(
    path: string,
    body?: unknown,
    options?: Omit<RequestOptions, 'accessToken' | 'method' | 'body'>,
  ) => withAuth<T>(path, { ...options, method: 'POST', body }),

  put: <T>(
    path: string,
    body?: unknown,
    options?: Omit<RequestOptions, 'accessToken' | 'method' | 'body'>,
  ) => withAuth<T>(path, { ...options, method: 'PUT', body }),

  patch: <T>(
    path: string,
    body?: unknown,
    options?: Omit<RequestOptions, 'accessToken' | 'method' | 'body'>,
  ) => withAuth<T>(path, { ...options, method: 'PATCH', body }),

  delete: <T>(path: string, options?: Omit<RequestOptions, 'accessToken' | 'method' | 'body'>) =>
    withAuth<T>(path, { ...options, method: 'DELETE' }),
}
