import { Suspense, lazy } from 'react'
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom'

import { ProtectedRoute } from '@/components/ProtectedRoute'
import { PublicRoute } from '@/components/PublicRoute'
import { Loader } from '@/components/ui/loader'

const ChatLayout = lazy(() =>
  import('@/components/chat/ChatLayout').then((module) => ({ default: module.ChatLayout })),
)
const ChatEmptyPage = lazy(() =>
  import('@/pages/chat/ChatEmptyPage').then((module) => ({ default: module.ChatEmptyPage })),
)
const ChatThreadPage = lazy(() =>
  import('@/pages/chat/ChatThreadPage').then((module) => ({ default: module.ChatThreadPage })),
)
const Login = lazy(() => import('@/pages/Login').then((module) => ({ default: module.Login })))
const SignUp = lazy(() =>
  import('@/pages/SignUp').then((module) => ({ default: module.SignUp })),
)

function RouteLoading() {
  return (
    <div className="flex min-h-svh items-center justify-center">
      <Loader variant="text-shimmer" text="Opening your workspace…" />
    </div>
  )
}

function App() {
  return (
    <BrowserRouter>
      <Suspense fallback={<RouteLoading />}>
        <Routes>
          <Route
          path="/login"
          element={
            <PublicRoute>
              <Login />
            </PublicRoute>
          }
          />
          <Route
          path="/signup"
          element={
            <PublicRoute>
              <SignUp />
            </PublicRoute>
          }
          />
          <Route path="/" element={<Navigate to="/chats" replace />} />
          <Route
          path="/chats"
          element={
            <ProtectedRoute>
              <ChatLayout />
            </ProtectedRoute>
          }
          >
            <Route index element={<ChatEmptyPage />} />
            <Route path=":threadId" element={<ChatThreadPage />} />
          </Route>
          <Route path="*" element={<Navigate to="/chats" replace />} />
        </Routes>
      </Suspense>
    </BrowserRouter>
  )
}

export default App
