import { Navigate, Route, Routes } from "react-router-dom";
import { Spinner } from "./components/UI";
import { AuthProvider, useAuth } from "./context/AuthContext";
import DashboardLayout from "./layouts/DashboardLayout";
import PublicLayout from "./layouts/PublicLayout";
import AdminContentPage from "./pages/admin/AdminContentPage";
import AdminOverviewPage from "./pages/admin/AdminOverviewPage";
import { AdminUserDetailPage, AdminUsersPage } from "./pages/admin/AdminUsersPage";
import {
  ForgotPasswordPage,
  LoginPage,
  RegisterPage,
  ResetPasswordPage,
  VerifyEmailPage,
} from "./pages/public/AuthPages";
import { AboutPage, ContactPage, FeaturesPage, PricingPage } from "./pages/public/InfoPages";
import LandingPage from "./pages/public/LandingPage";
import { AnalyticsPage, BookmarksPage, ReadingHistoryPage, SubscriptionPage } from "./pages/user/AnalyticsHistoryPage";
import CareerProfilePage from "./pages/user/CareerProfilePage";
import DashboardOverview from "./pages/user/DashboardOverview";
import { MockTestsPage, TestRunnerPage } from "./pages/user/MockTestsPage";
import PreparationSetupPage from "./pages/user/PreparationSetupPage";
import QuestionStudyPage from "./pages/user/QuestionStudyPage";
import ResumePage from "./pages/user/ResumePage";
import TestResultPage from "./pages/user/TestResultPage";

function RequireAuth({ children, adminOnly = false }) {
  const { user, loading, isAdmin } = useAuth();
  if (loading) return <Spinner label="Verifying session..." />;
  if (!user) return <Navigate to={adminOnly ? "/admin/login" : "/login"} replace />;
  if (adminOnly && !isAdmin) return <Navigate to="/dashboard" replace />;
  return children;
}

export default function App() {
  return (
    <AuthProvider>
      <Routes>
        <Route element={<PublicLayout />}>
          <Route path="/" element={<LandingPage />} />
          <Route path="/about" element={<AboutPage />} />
          <Route path="/features" element={<FeaturesPage />} />
          <Route path="/pricing" element={<PricingPage />} />
          <Route path="/contact" element={<ContactPage />} />
          <Route path="/login" element={<LoginPage />} />
          <Route path="/admin/login" element={<LoginPage isAdminLogin />} />
          <Route path="/register" element={<RegisterPage />} />
          <Route path="/verify-email" element={<VerifyEmailPage />} />
          <Route path="/forgot-password" element={<ForgotPasswordPage />} />
          <Route path="/reset-password" element={<ResetPasswordPage />} />
        </Route>

        <Route
          path="/dashboard"
          element={
            <RequireAuth>
              <DashboardLayout mode="user" />
            </RequireAuth>
          }
        >
          <Route index element={<DashboardOverview />} />
          <Route path="profile" element={<CareerProfilePage />} />
          <Route path="career" element={<CareerProfilePage />} />
          <Route path="resume" element={<ResumePage />} />
          <Route path="prepare" element={<PreparationSetupPage />} />
          <Route path="questions" element={<QuestionStudyPage />} />
          <Route path="mock-tests" element={<MockTestsPage />} />
          <Route path="mock-tests/attempt/:attemptId" element={<TestRunnerPage />} />
          <Route path="results/:attemptId" element={<TestResultPage />} />
          <Route path="analytics" element={<AnalyticsPage />} />
          <Route path="bookmarks" element={<BookmarksPage />} />
          <Route path="history" element={<ReadingHistoryPage />} />
          <Route path="subscription" element={<SubscriptionPage />} />
        </Route>

        <Route
          path="/admin"
          element={
            <RequireAuth adminOnly>
              <DashboardLayout mode="admin" />
            </RequireAuth>
          }
        >
          <Route index element={<AdminOverviewPage />} />
          <Route path="users" element={<AdminUsersPage />} />
          <Route path="users/:userId" element={<AdminUserDetailPage />} />
          <Route path="content" element={<AdminContentPage />} />
        </Route>

        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </AuthProvider>
  );
}
