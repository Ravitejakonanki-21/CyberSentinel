// pages/Analytics.jsx — Deep analytics page
import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Shield, ArrowLeft, AlertTriangle } from "lucide-react";
import { analyticsAPI } from "../services/api";
import {
  RadarChart, Radar, PolarGrid, PolarAngleAxis, PolarRadiusAxis,
  ResponsiveContainer, Tooltip, ScatterChart, Scatter, XAxis, YAxis, CartesianGrid, ZAxis,
} from "recharts";
import TrendChart from "../components/TrendChart";

export default function Analytics() {
  const [anomalies, setAnomalies] = useState([]);
  const [riskMap,   setRiskMap]   = useState([]);
  const [loading,   setLoading]   = useState(true);

  useEffect(() => {
    Promise.all([analyticsAPI.anomalies(20), analyticsAPI.riskMap()])
      .then(([a, r]) => {
        setAnomalies(a.data.data);
        setRiskMap(r.data.data);
      })
      .finally(() => setLoading(false));
  }, []);

  return (
    <div className="min-h-screen bg-slate-900 text-white p-6">
      <div className="flex items-center gap-3 mb-6">
        <Link to="/" className="p-2 text-slate-400 hover:text-white transition-colors">
          <ArrowLeft size={18} />
        </Link>
        <div>
          <h1 className="text-2xl font-bold">Advanced Analytics</h1>
          <p className="text-slate-400 text-sm">ML-powered anomaly detection & risk analysis</p>
        </div>
      </div>

      <div className="space-y-6">
        {/* Trend over 60 days */}
        <TrendChart days={60} />

        {/* Radar chart + Anomaly list */}
        <div className="grid grid-cols-1 xl:grid-cols-2 gap-6">
          {/* Radar chart: risk by category */}
          <div className="bg-slate-800 border border-slate-700 rounded-2xl p-5">
            <h3 className="text-white font-semibold mb-4">Risk Radar by Category</h3>
            <ResponsiveContainer width="100%" height={280}>
              <RadarChart data={riskMap.slice(0, 8)}>
                <PolarGrid stroke="#334155" />
                <PolarAngleAxis dataKey="category" tick={{ fill: "#94a3b8", fontSize: 11 }} />
                <PolarRadiusAxis domain={[0, 100]} tick={{ fill: "#64748b", fontSize: 9 }} />
                <Tooltip contentStyle={{ background: "#1e293b", border: "1px solid #334155" }} />
                <Radar name="Avg Risk" dataKey="avg_risk" stroke="#6366f1" fill="#6366f1" fillOpacity={0.25} />
                <Radar name="Max Risk" dataKey="max_risk" stroke="#ef4444" fill="#ef4444" fillOpacity={0.15} />
              </RadarChart>
            </ResponsiveContainer>
          </div>

          {/* Anomaly list */}
          <div className="bg-slate-800 border border-slate-700 rounded-2xl p-5">
            <h3 className="text-white font-semibold mb-4 flex items-center gap-2">
              <AlertTriangle size={16} className="text-amber-400" /> Detected Anomalies
            </h3>
            {loading ? (
              <div className="space-y-2">{Array(5).fill(0).map((_, i) => <div key={i} className="h-10 bg-slate-700 rounded animate-pulse" />)}</div>
            ) : anomalies.length === 0 ? (
              <p className="text-slate-500 text-sm text-center py-8">No anomalies detected</p>
            ) : (
              <div className="space-y-2 overflow-y-auto max-h-64">
                {anomalies.map((a) => (
                  <div key={a.id} className="flex items-center gap-3 bg-amber-500/10 border border-amber-500/20 rounded-xl px-4 py-3">
                    <div className="flex-1 min-w-0">
                      <p className="text-amber-300 text-sm font-mono truncate">{a.target}</p>
                      <p className="text-slate-400 text-xs">Risk: {a.risk_score} · Score: {a.anomaly_score?.toFixed(3)}</p>
                    </div>
                    <span className="text-xs bg-amber-500/20 text-amber-400 px-2 py-0.5 rounded">{a.category}</span>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>

        {/* Scatter: Risk Score vs Anomaly Score */}
        <div className="bg-slate-800 border border-slate-700 rounded-2xl p-5">
          <h3 className="text-white font-semibold mb-4">Risk vs Anomaly Score Distribution</h3>
          <ResponsiveContainer width="100%" height={260}>
            <ScatterChart>
              <CartesianGrid strokeDasharray="3 3" stroke="#334155" />
              <XAxis dataKey="risk_score"    name="Risk Score"    tick={{ fill: "#94a3b8", fontSize: 11 }} label={{ value: "Risk Score", fill: "#64748b", position: "insideBottom", offset: -5 }} />
              <YAxis dataKey="anomaly_score" name="Anomaly Score" tick={{ fill: "#94a3b8", fontSize: 11 }} />
              <ZAxis range={[40, 40]} />
              <Tooltip cursor={{ strokeDasharray: "3 3" }} contentStyle={{ background: "#1e293b", border: "1px solid #334155" }} />
              <Scatter name="Anomalies" data={anomalies.map(a => ({ risk_score: a.risk_score, anomaly_score: a.anomaly_score }))}
                fill="#f59e0b" fillOpacity={0.7} />
            </ScatterChart>
          </ResponsiveContainer>
        </div>
      </div>
    </div>
  );
}
