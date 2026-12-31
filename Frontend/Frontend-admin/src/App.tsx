import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { AdminLayout } from "./components/AdminLayout";
import { AuthProvider, useAuth } from "./context/AuthContext";
import { AdminsPage } from "./pages/AdminsPage";
import { CouponsPage } from "./pages/CouponsPage";
import { EbooksPage } from "./pages/EbooksPage";
import { LoginPage } from "./pages/LoginPage";
import { OrdersPage } from "./pages/OrdersPage";
import { ReviewsPage } from "./pages/ReviewsPage";
import { SettingsPage } from "./pages/SettingsPage";
import { StatsPage } from "./pages/StatsPage";

function AdminRoutes() {
  const { user, loading } = useAuth();

  if (loading) {
    return (
      <div className="login-wrapper">
        <p className="muted">Chargement de la session...</p>
      </div>
    );
  }

  if (!user) {
    return <LoginPage />;
  }

  return (
    <AdminLayout>
      <Routes>
        <Route path="/" element={<StatsPage />} />
        <Route path="/ebooks" element={<EbooksPage />} />
        <Route path="/orders" element={<OrdersPage />} />
        <Route path="/coupons" element={<CouponsPage />} />
        <Route path="/reviews" element={<ReviewsPage />} />
        <Route path="/settings" element={<SettingsPage />} />
        <Route path="/admins" element={<AdminsPage />} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </AdminLayout>
  );
}

export function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <AdminRoutes />
      </AuthProvider>
    </BrowserRouter>
  );
}
