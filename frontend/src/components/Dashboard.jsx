// components/Dashboard.jsx — KPI summary cards
import { useEffect, useState } from "react";
import { Shield, AlertTriangle, Zap, Activity, TrendingUp } from "lucide-react";
import { analyticsAPI } from "../services/api";

const CARDS = [
  { key: "total_threats",   label: "Total Threats",    icon: Shield,        color: "from-indigo-500 to-indigo-700" },
  { key: "high_risk_count", label: "High / Critical",  icon: AlertTriangle, color: "from-red-500 to-red-700" },
  { key: "anomaly_count",   label: "Anomalies",        icon: Zap,           color: "from-amber-500 to-orange-600" },
  { key: "threats_24h",     label: "Last 24 Hours",    icon: Activity,      color: "from-emerald-500 to-teal-600" },
  { key: "avg_risk_score",  label: "Avg Risk Score",   icon: TrendingUp,    color: "from-violet-500 to-purple-700" },
];

export default function Dashboard() {
  const [stats,   setStats]   = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    analyticsAPI.summary()
      .then((res) => setStats(res.data.data))
      .finally(() => setLoading(false));
  }, []);

  if (loading) return (
    <div className="grid grid-cols-2 lg:grid-cols-5 gap-4">
      {CARDS.map((_, i) => (
        <div key={i} className="bg-slate-800 rounded-2xl p-6 animate-pulse h-28" />
      ))}
    </div>
  );

  return (
    <div className="grid grid-cols-2 lg:grid-cols-5 gap-4">
      {CARDS.map(({ key, label, icon: Icon, color }) => (
        <div key={key}
          className="bg-slate-800 border border-slate-700 rounded-2xl p-5 flex flex-col gap-3 hover:border-slate-500 transition-all">
          <div className={`w-10 h-10 rounded-xl bg-gradient-to-br ${color} flex items-center justify-center shadow-lg`}>
            <Icon size={18} className="text-white" />
          </div>
          <div>
            <p className="text-2xl font-bold text-white">{stats?.[key] ?? "—"}</p>
            <p className="text-xs text-slate-400 mt-0.5">{label}</p>
          </div>
        </div>
      ))}
    </div>
  );
}
