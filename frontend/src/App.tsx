import React from "react";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { AuthProvider, useAuth } from "./context/AuthContext";
import { WorkspaceProvider } from "./context/WorkspaceContext";
import { AppShell } from "./components/layout/AppShell";
import { LoadingState } from "./components/ui/Primitives";
import { LandingPage } from "./pages/LandingPage";
import { AuthPage } from "./pages/AuthPage";
import { DashboardPage } from "./pages/DashboardPage";
import { CreateProjectPage } from "./pages/CreateProjectPage";
import { ProjectWorkspacePage } from "./pages/ProjectWorkspacePage";
import { VerificationCenterPage } from "./pages/VerificationCenterPage";
import { CodeQualityPage } from "./pages/CodeQualityPage";
import { SecurityPage } from "./pages/SecurityPage";
import { EfficiencyPage } from "./pages/EfficiencyPage";
import { TestingPage } from "./pages/TestingPage";
import { AccessibilityPage } from "./pages/AccessibilityPage";
import { AlignmentPage } from "./pages/AlignmentPage";
import { ProofEnginePage } from "./pages/ProofEnginePage";
import { HistoryPage } from "./pages/HistoryPage";
import { ReportsPage } from "./pages/ReportsPage";
import { AssistantPage } from "./pages/AssistantPage";
import { SettingsPage } from "./pages/SettingsPage";

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      staleTime: 10_000,
      retry: 1,
    },
  },
});

function ProtectedRoute({ children }: { children: React.ReactNode }) {
  const { user, loading } = useAuth();
  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-slate-50 p-6">
        <LoadingState label="Verifying session..." />
      </div>
    );
  }
  if (!user) {
    return <Navigate to="/auth" replace />;
  }
  return <>{children}</>;
}

export function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <AuthProvider>
        <WorkspaceProvider>
          <BrowserRouter>
            <Routes>
              <Route path="/" element={<LandingPage />} />
              <Route path="/auth" element={<AuthPage />} />
              <Route
                element={
                  <ProtectedRoute>
                    <AppShell />
                  </ProtectedRoute>
                }
              >
                <Route path="/dashboard" element={<DashboardPage />} />
                <Route path="/projects/new" element={<CreateProjectPage />} />
                <Route path="/workspace" element={<ProjectWorkspacePage />} />
                <Route path="/verify" element={<VerificationCenterPage />} />
                <Route path="/engines/code-quality" element={<CodeQualityPage />} />
                <Route path="/engines/security" element={<SecurityPage />} />
                <Route path="/engines/efficiency" element={<EfficiencyPage />} />
                <Route path="/engines/testing" element={<TestingPage />} />
                <Route path="/engines/accessibility" element={<AccessibilityPage />} />
                <Route path="/engines/alignment" element={<AlignmentPage />} />
                <Route path="/proof-engine" element={<ProofEnginePage />} />
                <Route path="/history" element={<HistoryPage />} />
                <Route path="/reports" element={<ReportsPage />} />
                <Route path="/assistant" element={<AssistantPage />} />
                <Route path="/settings" element={<SettingsPage />} />
              </Route>
              <Route path="*" element={<Navigate to="/" replace />} />
            </Routes>
          </BrowserRouter>
        </WorkspaceProvider>
      </AuthProvider>
    </QueryClientProvider>
  );
}

export default App;
