import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { Toaster } from 'sonner'
import { AuthProvider, useAuth } from '@/hooks/useAuth'
import { ThemeProvider } from '@/hooks/useTheme'
import { Layout } from '@/components/Layout'
import { LoginPage } from '@/pages/LoginPage'
import { DashboardPage } from '@/pages/DashboardPage'
import { MapPage } from '@/pages/MapPage'
import { UndergroundExplorerPage } from '@/pages/UndergroundExplorerPage'
import { AssetsPage } from '@/pages/AssetsPage'
import { DataQualityPage } from '@/pages/DataQualityPage'
import { UncertaintyPage } from '@/pages/UncertaintyPage'
import { ExcavationPlannerPage } from '@/pages/ExcavationPlannerPage'
import { InspectionPrioritiesPage } from '@/pages/InspectionPrioritiesPage'
import { ReportsPage } from '@/pages/ReportsPage'
import { DataSourcesPage } from '@/pages/DataSourcesPage'
import { NotificationsPage } from '@/pages/NotificationsPage'
import { UserManagementPage } from '@/pages/UserManagementPage'
import { AuditLogsPage } from '@/pages/AuditLogsPage'
import { SettingsPage } from '@/pages/SettingsPage'

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      staleTime: 30_000,
      retry: 1,
    },
  },
})

function ProtectedShell() {
  const { user, isLoading } = useAuth()
  if (isLoading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-[#070d19] text-cyan-400 font-mono text-sm">
        Initializing InvisibleCity...
      </div>
    )
  }
  if (!user) return <Navigate to="/login" replace />
  return <Layout />
}

export default function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <ThemeProvider>
        <AuthProvider>
          <Toaster richColors position="top-right" closeButton />
          <BrowserRouter>
            <Routes>
              <Route path="/login" element={<LoginPage />} />
              <Route element={<ProtectedShell />}>
                <Route path="/" element={<DashboardPage />} />
                <Route path="/map" element={<MapPage />} />
                <Route path="/underground" element={<UndergroundExplorerPage />} />
                <Route path="/assets" element={<AssetsPage />} />
                <Route path="/data-quality" element={<DataQualityPage />} />
                <Route path="/uncertainty" element={<UncertaintyPage />} />
                <Route path="/excavation-planner" element={<ExcavationPlannerPage />} />
                <Route path="/inspection-priorities" element={<InspectionPrioritiesPage />} />
                <Route path="/reports" element={<ReportsPage />} />
                <Route path="/data-sources" element={<DataSourcesPage />} />
                <Route path="/notifications" element={<NotificationsPage />} />
                <Route path="/user-management" element={<UserManagementPage />} />
                <Route path="/administration" element={<Navigate to="/user-management" replace />} />
                <Route path="/audit-logs" element={<AuditLogsPage />} />
                <Route path="/settings" element={<SettingsPage />} />
              </Route>
              <Route path="*" element={<Navigate to="/" replace />} />
            </Routes>
          </BrowserRouter>
        </AuthProvider>
      </ThemeProvider>
    </QueryClientProvider>
  )
}
