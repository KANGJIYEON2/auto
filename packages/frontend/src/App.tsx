import { Routes, Route, Navigate } from "react-router-dom";
import { useAuthStore } from "./stores/auth";
import Layout from "./layouts/Layout";
import LoginPage from "./pages/LoginPage";
import Dashboard from "./pages/interior/Dashboard";
import ProjectCreate from "./pages/interior/ProjectCreate";
import ProjectDetail from "./pages/interior/ProjectDetail";
import PortfolioPublic from "./pages/interior/PortfolioPublic";

function PrivateRoute({ children }: { children: React.ReactNode }) {
  const token = useAuthStore((s) => s.token);
  if (!token) return <Navigate to="/login" replace />;
  return <>{children}</>;
}

export default function App() {
  return (
    <Routes>
      <Route path="/login" element={<LoginPage />} />
      <Route path="/portfolio/:slug" element={<PortfolioPublic />} />
      <Route
        path="/"
        element={
          <PrivateRoute>
            <Layout />
          </PrivateRoute>
        }
      >
        <Route index element={<Dashboard />} />
        <Route path="projects/new" element={<ProjectCreate />} />
        <Route path="projects/:id" element={<ProjectDetail />} />
      </Route>
    </Routes>
  );
}
