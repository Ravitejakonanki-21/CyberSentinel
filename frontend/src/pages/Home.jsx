// pages/Home.jsx — Main dashboard page
import { useAuth } from "../context/AuthContext";
import { LogOut, Shield, BarChart2, Settings } from "lucide-react";
import { Link, useLocation } from "react-router-dom";
import Dashboard  from "../components/Dashboard";
import TrendChart from "../components/TrendChart";
import RiskHeatmap from "../components/RiskHeatmap";
import ThreatTable from "../components/ThreatTable";
import ReportPanel from "../components/ReportPanel";

function NavLink({ to, icon: Icon, label, active }) {
  return (
    <Link to={to}
      className={`flex items-center gap-2 px-3 py-2 rounded-lg text-sm transition-all ${
        active ? "bg-indigo-600 text-white" : "text-slate-400 hover:text-white hover:bg-slate-700"
      }`}>
      <Icon size={16} /> {label}
    </Link>
  );
}

export default function Home() {
  const { user, logout, hasRole } = useAuth();
  const loc = useLocation();

  return (
    <div className="min-h-screen bg-slate-900 text-white">
      {/* Sidebar */}
      <aside className="fixed left-0 top-0 h-full w-56 bg-slate-800 border-r border-slate-700 flex flex-col p-4 z-10">
        <div className="flex items-center gap-2 mb-8 px-1">
          <div className="w-8 h-8 bg-indigo-600 rounded-lg flex items-center justify-center">
            <Shield size={16} />
          </div>
          <span className="font-semibold text-sm">ThreatIntel</span>
        </div>

        <nav className="flex-1 space-y-1">
          <NavLink to="/"          icon={Shield}   label="Dashboard"  active={loc.pathname === "/"} />
          <NavLink to="/analytics" icon={BarChart2} label="Analytics"  active={loc.pathname === "/analytics"} />
          {hasRole("admin") && (
            <NavLink to="/admin"   icon={Settings}  label="Admin"      active={loc.pathname === "/admin"} />
          )}
        </nav>

        {/* User */}
        <div className="border-t border-slate-700 pt-4">
          <div className="flex items-center gap-2 mb-2">
            <div className="w-8 h-8 rounded-full bg-indigo-600 flex items-center justify-center text-xs font-bold uppercase">
              {user?.username?.[0]}
            </div>
            <div className="flex-1 min-w-0">
              <p className="text-sm font-medium truncate">{user?.username}</p>
              <p className="text-xs text-slate-400 capitalize">{user?.role}</p>
            </div>
          </div>
          <button onClick={logout}
            className="flex items-center gap-2 text-slate-400 hover:text-red-400 text-sm w-full px-1 py-1 transition-colors">
            <LogOut size={14} /> Sign out
          </button>
        </div>
      </aside>

      {/* Main content */}
      <main className="ml-56 p-6 space-y-6">
        <div>
          <h1 className="text-2xl font-bold">Security Dashboard</h1>
          <p className="text-slate-400 text-sm mt-1">Real-time threat intelligence overview</p>
        </div>

        {/* KPI Cards */}
        <Dashboard />

        {/* Charts row */}
        <div className="grid grid-cols-1 xl:grid-cols-2 gap-6">
          <TrendChart days={30} />
          <RiskHeatmap />
        </div>

        {/* Threat table + Reports */}
        <div className="grid grid-cols-1 xl:grid-cols-3 gap-6">
          <div className="xl:col-span-2">
            <ThreatTable />
          </div>
          <ReportPanel />
        </div>
      </main>
    </div>
  );
}
