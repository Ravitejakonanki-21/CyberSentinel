// components/TrendChart.jsx — Threats over time (Recharts LineChart)
import { useEffect, useState } from "react";
import {
  LineChart, Line, XAxis, YAxis, CartesianGrid,
  Tooltip, Legend, ResponsiveContainer, Area, AreaChart,
} from "recharts";
import { analyticsAPI } from "../services/api";

export default function TrendChart({ days = 30 }) {
  const [data,    setData]    = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    analyticsAPI.trends(days)
      .then((res) => setData(res.data.data))
      .finally(() => setLoading(false));
  }, [days]);

  if (loading) return <div className="bg-slate-800 rounded-2xl h-72 animate-pulse" />;

  return (
    <div className="bg-slate-800 border border-slate-700 rounded-2xl p-5">
      <h3 className="text-white font-semibold mb-4">Threat Trend — Last {days} Days</h3>
      <ResponsiveContainer width="100%" height={260}>
        <AreaChart data={data} margin={{ top: 5, right: 20, left: 0, bottom: 5 }}>
          <defs>
            <linearGradient id="gradCount" x1="0" y1="0" x2="0" y2="1">
              <stop offset="5%"  stopColor="#6366f1" stopOpacity={0.4} />
              <stop offset="95%" stopColor="#6366f1" stopOpacity={0}   />
            </linearGradient>
            <linearGradient id="gradAnomaly" x1="0" y1="0" x2="0" y2="1">
              <stop offset="5%"  stopColor="#f59e0b" stopOpacity={0.4} />
              <stop offset="95%" stopColor="#f59e0b" stopOpacity={0}   />
            </linearGradient>
          </defs>
          <CartesianGrid strokeDasharray="3 3" stroke="#334155" />
          <XAxis dataKey="date" tick={{ fill: "#94a3b8", fontSize: 11 }}
            tickFormatter={(d) => d.slice(5)} />
          <YAxis tick={{ fill: "#94a3b8", fontSize: 11 }} />
          <Tooltip
            contentStyle={{ background: "#1e293b", border: "1px solid #334155", borderRadius: 8 }}
            labelStyle={{ color: "#f1f5f9" }}
            itemStyle={{ color: "#94a3b8" }}
          />
          <Legend wrapperStyle={{ color: "#94a3b8", fontSize: 12 }} />
          <Area type="monotone" dataKey="count"     name="Threats"
            stroke="#6366f1" fill="url(#gradCount)"   strokeWidth={2} />
          <Area type="monotone" dataKey="anomalies" name="Anomalies"
            stroke="#f59e0b" fill="url(#gradAnomaly)" strokeWidth={2} />
          <Line type="monotone" dataKey="avg_risk"  name="Avg Risk"
            stroke="#ef4444" strokeWidth={2} dot={false} />
        </AreaChart>
      </ResponsiveContainer>
    </div>
  );
}
