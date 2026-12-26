import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { ProtectedRoute } from "./components/ProtectedRoute";
import { RouteScrollReset } from "./components/RouteScrollReset";
import { AuthProvider } from "./context/AuthContext";
import { DashboardPage } from "./pages/DashboardPage";
import { LoginPage } from "./pages/LoginPage";
import { MedicalHistoryPage } from "./pages/MedicalHistoryPage";
import { ProfilePage } from "./pages/ProfilePage";
import { RegisterPage } from "./pages/RegisterPage";
import { SymptomSelectionPage } from "./pages/SymptomSelectionPage";
import { PatientMedicalHistoryViewPage } from "./pages/PatientMedicalHistoryViewPage";
import { ReportsPage } from "./pages/ReportsPage";
import { AnalyticsPage } from "./pages/AnalyticsPage";
import { PatientAccessPage } from "./pages/PatientAccessPage";
export function AppRoutes() {
  return (
    <Routes>
      <Route path="/login" element={<LoginPage />} />
      <Route path="/register" element={<RegisterPage />} />
      <Route
        path="/profile"
        element={
          <ProtectedRoute>
            <ProfilePage />
          </ProtectedRoute>
        }
      />
      <Route
        path="/medical-history"
        element={
          <ProtectedRoute allowedRoles={["patient"]}>
            <MedicalHistoryPage />
          </ProtectedRoute>
        }
      />
      <Route
        path="/patient-history"
        element={
          <ProtectedRoute allowedRoles={["doctor", "clinic", "admin"]}>
            <PatientMedicalHistoryViewPage />
          </ProtectedRoute>
        }
      />
      <Route
        path="/dashboard"
        element={
          <ProtectedRoute>
            <DashboardPage />
          </ProtectedRoute>
        }
      />
      <Route
        path="/symptoms"
        element={
          <ProtectedRoute allowedRoles={["patient"]}>
            <SymptomSelectionPage />
          </ProtectedRoute>
        }
      />
      <Route path="/" element={<Navigate to="/login" replace />} />
      <Route path="/reports" element={<ProtectedRoute><ReportsPage /></ProtectedRoute>} />
      <Route path="/analytics" element={<ProtectedRoute><AnalyticsPage /></ProtectedRoute>} />
      <Route path="/patient-access" element={<ProtectedRoute><PatientAccessPage /></ProtectedRoute>} />
      <Route path="*" element={<Navigate to="/login" replace />} />
    </Routes>
  );
}

export default function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <RouteScrollReset />
        <AppRoutes />
      </BrowserRouter>
    </AuthProvider>
  );
}

