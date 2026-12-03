import { lazy, Suspense } from 'react'
import { Navigate, Route, Routes, useLocation } from 'react-router-dom'
import { Loading } from './components/ui'
import { useAuth } from './hooks/useAuth'
import AppLayout from './layouts/AppLayout'

const LoginPage = lazy(() => import('./pages/LoginPage'))
const GoogleAuthCallbackPage = lazy(() => import('./pages/GoogleAuthCallbackPage'))
const DashboardPage = lazy(() => import('./pages/DashboardPage'))
const AnalyzePage = lazy(() => import('./pages/AnalyzePage'))
const ComposePage = lazy(() => import('./pages/ComposePage'))
const HistoryPage = lazy(() => import('./pages/HistoryPage'))
const StatisticsPage = lazy(() => import('./pages/StatisticsPage'))
const ModelPage = lazy(() => import('./pages/ModelPage'))
const SettingsPage = lazy(() => import('./pages/SettingsPage'))
const NotFoundPage = lazy(() => import('./pages/NotFoundPage'))

const page = (Component) => (
  <Suspense fallback={<Loading />}>
    <Component />
  </Suspense>
)

function RequireAuth({ children }) {
  const { isAuthenticated } = useAuth()
  const location = useLocation()
  if (!isAuthenticated) return <Navigate to="/login" replace state={{ from: location }} />
  return children
}

export default function App() {
  return (
    <Routes>
      <Route path="/login" element={page(LoginPage)} />
      <Route path="/auth/google" element={page(GoogleAuthCallbackPage)} />
      <Route
        element={
          <RequireAuth>
            <AppLayout />
          </RequireAuth>
        }
      >
        <Route index element={page(DashboardPage)} />
        <Route path="analizar" element={page(AnalyzePage)} />
        <Route path="redactar" element={page(ComposePage)} />
        <Route path="historial" element={page(HistoryPage)} />
        <Route path="estadisticas" element={page(StatisticsPage)} />
        <Route path="modelo" element={page(ModelPage)} />
        <Route path="configuracion" element={page(SettingsPage)} />
        <Route path="*" element={page(NotFoundPage)} />
      </Route>
    </Routes>
  )
}
