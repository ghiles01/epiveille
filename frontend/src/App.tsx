import { BrowserRouter, Navigate, Route, Routes } from 'react-router'
import { useAuth } from './auth/AuthContext'
import { Layout } from './components/layout/Layout'
import { AdminPage } from './features/admin/AdminPage'
import { AlertsPage } from './features/alerts/AlertsPage'
import { AnomaliesPage } from './features/anomalies/AnomaliesPage'
import { AssistantPage } from './features/assistant/AssistantPage'
import { LoginPage } from './features/auth/LoginPage'
import { ClusteringPage } from './features/clustering/ClusteringPage'
import { DashboardPage } from './features/dashboard/DashboardPage'
import { DatasetsPage } from './features/datasets/DatasetsPage'
import { ExplainPage } from './features/explain/ExplainPage'
import { ExplorationPage } from './features/exploration/ExplorationPage'
import { ForecastsPage } from './features/forecasts/ForecastsPage'
import { ModelsPage } from './features/models/ModelsPage'
import { MonitoringPage } from './features/monitoring/MonitoringPage'
import { PreprocessingPage } from './features/preprocessing/PreprocessingPage'
import { QueryPage } from './features/query/QueryPage'
import { ReportsPage } from './features/reports/ReportsPage'
import { RulesPage } from './features/rules/RulesPage'
import { TrainingPage } from './features/training/TrainingPage'
import { WorkshopPage } from './features/workshop/WorkshopPage'
import './App.css'

export default function App() {
  const { user, loading } = useAuth()

  if (loading) {
    return <p className="loading">Chargement…</p>
  }
  if (!user) {
    return <LoginPage />
  }

  return (
    <BrowserRouter>
      <Routes>
        <Route element={<Layout />}>
          <Route index element={<DashboardPage />} />
          <Route path="forecasts" element={<ForecastsPage />} />
          <Route path="alerts" element={<AlertsPage />} />
          <Route path="workshop" element={<WorkshopPage />} />
          <Route path="datasets" element={<DatasetsPage />} />
          <Route path="exploration" element={<ExplorationPage />} />
          <Route path="preprocessing" element={<PreprocessingPage />} />
          <Route path="training" element={<TrainingPage />} />
          <Route path="clustering" element={<ClusteringPage />} />
          <Route path="rules" element={<RulesPage />} />
          <Route path="anomalies" element={<AnomaliesPage />} />
          <Route path="explain" element={<ExplainPage />} />
          <Route path="query" element={<QueryPage />} />
          <Route path="reports" element={<ReportsPage />} />
          <Route path="models" element={<ModelsPage />} />
          <Route path="monitoring" element={<MonitoringPage />} />
          <Route path="assistant" element={<AssistantPage />} />
          <Route path="admin" element={<AdminPage />} />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Route>
      </Routes>
    </BrowserRouter>
  )
}
