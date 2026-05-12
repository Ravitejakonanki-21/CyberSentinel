// components/RiskHeatmap.jsx — Risk by category (BarChart)
import { useEffect, useState } from "react";
import {
  BarChart, Bar, XAxis, YAxis, CartesianGrid,
  Tooltip, Cell, ResponsiveContainer,
} from "recharts";
import { analyticsAPI } from "../services/api";

const COLOR_MAP = {
  malware: "#ef4444", phishing: "#f97316", ransomware: "#dc2626",
  botnet:  "#f59e0b", ddos:     "#8b5cf6", spam:       "#3b82f6",
  cryptojacking: "#10b981", unknown: "#64748b",
};

export default function RiskHeatmap() {
  const [data,    setData]    = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    analyticsAPI.riskMap()
      .then((res) => setData(res.data.data))
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <div className="bg-slate-800 rounded-2xl h-72 animate-pulse" />;

  return (
    <div className="bg-slate-800 border border-slate-700 rounded-2xl p-5">
      <h3 className="text-white font-semibold mb-4">Risk by Category</h3>
      <ResponsiveContainer width="100%" height={260}>
        <BarChart data={data} margin={{ top: 5, right: 20, left: 0, bottom: 40 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="#334155" />
          <XAxis dataKey="category" tick={{ fill: "#94a3b8", fontSize: 11 }}
            angle={-30} textAnchor="end" interval={0} />
          <YAxis tick={{ fill: "#94a3b8", fontSize: 11 }} domain={[0, 100]} />
          <Tooltip
            contentStyle={{ background: "#1e293b", border: "1px solid #334155", borderRadius: 8 }}
            labelStyle={{ color: "#f1f5f9" }}
            formatter={(v, n) => [`${v}`, n]}
          />
          <Bar dataKey="avg_risk" name="Avg Risk" radius={[4, 4, 0, 0]}>
            {data.map((entry) => (
              <Cell key={entry.category} fill={COLOR_MAP[entry.category] || "#6366f1"} />
            ))}
          </Bar>
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}
