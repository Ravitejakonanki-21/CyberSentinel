// context/AuthContext.jsx — JWT auth state + RBAC context
import { createContext, useContext, useEffect, useState } from "react";
import { authAPI } from "../services/api";
import toast from "react-hot-toast";

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user,    setUser]    = useState(null);
  const [loading, setLoading] = useState(true);

  // Bootstrap: check for existing token
  useEffect(() => {
    const token = localStorage.getItem("access_token");
    if (token) {
      authAPI.me()
        .then((res) => setUser(res.data.data))
        .catch(() => localStorage.clear())
        .finally(() => setLoading(false));
    } else {
      setLoading(false);
    }
  }, []);

  const login = async (email, password) => {
    const res = await authAPI.login({ email, password });
    const { access_token, refresh_token } = res.data.data;
    localStorage.setItem("access_token",  access_token);
    localStorage.setItem("refresh_token", refresh_token);
    const meRes = await authAPI.me();
    setUser(meRes.data.data);
    toast.success("Welcome back!");
    return meRes.data.data;
  };

  const logout = async () => {
    const rt = localStorage.getItem("refresh_token");
    try { await authAPI.logout(rt); } catch {}
    localStorage.clear();
    setUser(null);
    toast.success("Logged out");
  };

  const hasRole = (minRole) => {
    const levels = { guest: 0, user: 1, admin: 2 };
    return (levels[user?.role] ?? -1) >= (levels[minRole] ?? 0);
  };

  return (
    <AuthContext.Provider value={{ user, loading, login, logout, hasRole }}>
      {children}
    </AuthContext.Provider>
  );
}

export const useAuth = () => {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used inside AuthProvider");
  return ctx;
};
