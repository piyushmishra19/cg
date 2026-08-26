import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import { AuthProvider } from '@/contexts/AuthContext';
import { ProtectedRoute } from '@/components/auth/ProtectedRoute';
import { AppShell } from '@/components/layout/AppShell';
import { LandingPage } from '@/pages/LandingPage';
import { LoginPage } from '@/pages/auth/LoginPage';
import { RoleSelectionPage } from '@/pages/auth/RoleSelectionPage';
import { RegisterPage } from '@/pages/auth/RegisterPage';
import { ForgotPasswordPage } from '@/pages/auth/ForgotPasswordPage';
import { DashboardRedirect } from '@/pages/dashboard/DashboardRedirect';
import { PatientDashboard } from '@/pages/dashboard/PatientDashboard';
import { DoctorDashboard } from '@/pages/dashboard/DoctorDashboard';
import { LabDashboard } from '@/pages/dashboard/LabDashboard';
import { InsurerDashboard } from '@/pages/dashboard/InsurerDashboard';
import { AdminDashboard } from '@/pages/dashboard/AdminDashboard';
import { UserRole } from '@caregate/shared';

export default function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <Routes>
          <Route path="/" element={<LandingPage />} />
          <Route path="/login" element={<LoginPage />} />
          <Route path="/select-role" element={<RoleSelectionPage />} />
          <Route path="/register" element={<RegisterPage />} />
          <Route path="/forgot-password" element={<ForgotPasswordPage />} />

          <Route
            element={
              <ProtectedRoute>
                <AppShell />
              </ProtectedRoute>
            }
          >
            <Route path="/dashboard" element={<DashboardRedirect />} />

            <Route
              path="/dashboard/patient"
              element={
                <ProtectedRoute allowedRoles={[UserRole.PATIENT]}>
                  <PatientDashboard />
                </ProtectedRoute>
              }
            />
            <Route
              path="/dashboard/doctor"
              element={
                <ProtectedRoute allowedRoles={[UserRole.DOCTOR]}>
                  <DoctorDashboard />
                </ProtectedRoute>
              }
            />
            <Route
              path="/dashboard/lab"
              element={
                <ProtectedRoute allowedRoles={[UserRole.DIAGNOSTIC_STAFF]}>
                  <LabDashboard />
                </ProtectedRoute>
              }
            />
            <Route
              path="/dashboard/insurer"
              element={
                <ProtectedRoute allowedRoles={[UserRole.PAYER_STAFF]}>
                  <InsurerDashboard />
                </ProtectedRoute>
              }
            />
            <Route
              path="/dashboard/admin"
              element={
                <ProtectedRoute allowedRoles={[UserRole.ADMIN]}>
                  <AdminDashboard />
                </ProtectedRoute>
              }
            />

            {/* Legacy route aliases */}
            <Route path="/dashboard/diagnostic" element={<Navigate to="/dashboard/lab" replace />} />
            <Route path="/dashboard/payer" element={<Navigate to="/dashboard/insurer" replace />} />
          </Route>
        </Routes>
      </AuthProvider>
    </BrowserRouter>
  );
}
