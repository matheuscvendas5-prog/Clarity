import { useQuery } from "@tanstack/react-query";
import { Navigate, Route, Routes } from "react-router-dom";
import Login from "@/pages/Login";
import Home from "@/pages/Home";
import { fetchSession } from "@/lib/auth";

function ProtectedHome() {
  const userQuery = useQuery({ queryKey: ["auth", "session"], queryFn: fetchSession, retry: false });
  if (userQuery.isPending) {
    return <div className="flex min-h-screen items-center justify-center bg-[#f8fafc] text-sm text-slate-500" data-testid="auth-loading">Validando seu acesso...</div>;
  }
  if (userQuery.isError || !userQuery.data?.authenticated || !userQuery.data.user) return <Navigate to="/login" replace />;
  return <Home user={userQuery.data.user} />;
}

// One <Route> per page in src/pages; BrowserRouter already wraps this in main.tsx.
export default function App() {
  return (
    <Routes>
      <Route path="/login" element={<Login />} />
      <Route path="/" element={<ProtectedHome />} />
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}
