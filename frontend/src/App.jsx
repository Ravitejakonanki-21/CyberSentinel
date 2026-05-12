// App.jsx — Root router
import { BrowserRouter, Routes, Route, Navigate } from "react-router-dom";
import { Toaster } from "react-hot-toast";
import { AuthProvider, useAuth } from "./context/AuthContext";
import Login    from "./pages/Login";
import Home     from "./pages/Home";
import Analytics from "./pages/Analytics";
import Admin    from "./pages/Admin";

function PrivateRoute({ children, minRole = "guest" }) {
  const { user, loading, hasRole } = useAuth();
  if (loading) return <div className="flex h-screen items-center justify-center bg-slate-900 text-white">Loading…</div>;
  if (!user)   return <Navigate to="/login" replace />;
  if (!hasRole(minRole)) return <Navigate to="/" replace />;
  return children;
}

export default function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <Toaster position="top-right" toastOptions={{ style: { background: "#1e293b", color: "#f1f5f9" } }} />
        <Routes>
          <Route path="/login" element={<Login />} />
          <Route path="/"         element={<PrivateRoute><Home /></PrivateRoute>} />
          <Route path="/analytics" element={<PrivateRoute><Analytics /></PrivateRoute>} />
          <Route path="/admin"     element={<PrivateRoute minRole="admin"><Admin /></PrivateRoute>} />
          <Route path="*"          element={<Navigate to="/" replace />} />
        </Routes>
      </BrowserRouter>
    </AuthProvider>
  );
}
