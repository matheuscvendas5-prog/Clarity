import { useQuery } from "@tanstack/react-query";
import { Navigate, Route, Routes } from "react-router-dom";
import Login from "@/pages/Login";
import Clarity from "@/pages/Clarity";
import Admin from "@/pages/Admin";
import ChangePassword from "@/pages/ChangePassword";
import Privacy from "@/pages/Privacy";
import { fetchSession } from "@/lib/auth";
import { Toaster } from "@/components/ui/sonner";

// Hiding /admin from regular users is only cosmetic: the real protection is in the backend
// (every /api/admin route returns 403 unless the session belongs to an ADMIN_EMAIL account).
function ProtectedAdmin() {
  const userQuery = useQuery({ queryKey: ["auth", "session"], queryFn: fetchSession, retry: false });
  if (userQuery.isPending) {
    return <div className="flex min-h-screen items-center justify-center bg-[#f8fafc] text-sm text-slate-500" data-testid="auth-loading">Validando seu acesso...</div>;
  }
  if (userQuery.isError || !userQuery.data?.authenticated || !userQuery.data.user) return <Navigate to="/login" replace />;
  if (userQuery.data.user.must_change_password) return <ChangePassword user={userQuery.data.user} />;
  if (userQuery.data.user.role !== "admin") return <Navigate to="/" replace />;
  return <Admin user={userQuery.data.user} />;
}

function ProtectedHome() {
  const userQuery = useQuery({ queryKey: ["auth", "session"], queryFn: fetchSession, retry: false });
  if (userQuery.isPending) {
    return <div className="flex min-h-screen items-center justify-center bg-[#f8fafc] text-sm text-slate-500" data-testid="auth-loading">Validando seu acesso...</div>;
  }
  if (userQuery.isError || !userQuery.data?.authenticated || !userQuery.data.user) return <Navigate to="/login" replace />;
  if (userQuery.data.user.must_change_password) return <ChangePassword user={userQuery.data.user} />;
  return <Clarity user={userQuery.data.user} />;
}

// One <Route> per page in src/pages; BrowserRouter already wraps this in main.tsx.
export default function App() {
  return (
    <>
      <Routes>
        <Route path="/login" element={<Login />} />
        <Route path="/privacidade" element={<Privacy />} />
        <Route path="/admin" element={<ProtectedAdmin />} />
        <Route path="/" element={<ProtectedHome />} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
      <Toaster richColors />
    </>
  );
}
