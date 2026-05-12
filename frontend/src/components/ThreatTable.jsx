// components/ThreatTable.jsx — Paginated sortable threat table
import { useState, useEffect, useCallback } from "react";
import { Search, RefreshCw, Trash2, ChevronLeft, ChevronRight, Zap } from "lucide-react";
import { threatsAPI } from "../services/api";
import { useAuth } from "../context/AuthContext";
import toast from "react-hot-toast";

const SEVERITY_BADGE = {
  critical: "bg-red-500/20 text-red-400 border-red-500/30",
  high:     "bg-orange-500/20 text-orange-400 border-orange-500/30",
  medium:   "bg-yellow-500/20 text-yellow-400 border-yellow-500/30",
  low:      "bg-blue-500/20 text-blue-400 border-blue-500/30",
  info:     "bg-slate-500/20 text-slate-400 border-slate-500/30",
};

export default function ThreatTable() {
  const { hasRole } = useAuth();
  const [threats,   setThreats]   = useState([]);
  const [total,     setTotal]     = useState(0);
  const [page,      setPage]      = useState(1);
  const [limit]                   = useState(15);
  const [pages,     setPages]     = useState(1);
  const [loading,   setLoading]   = useState(true);
  const [search,    setSearch]    = useState("");
  const [scanning,  setScanning]  = useState(false);
  const [scanInput, setScanInput] = useState("");
  const [severity,  setSeverity]  = useState("");

  const fetchThreats = useCallback(() => {
    setLoading(true);
    threatsAPI.list({ page, limit, search: search || undefined, severity: severity || undefined })
      .then((res) => {
        const d = res.data.data;
        setThreats(d.items);
        setTotal(d.total);
        setPages(d.pages);
      })
      .finally(() => setLoading(false));
  }, [page, limit, search, severity]);

  useEffect(() => { fetchThreats(); }, [fetchThreats]);

  const handleScan = async () => {
    if (!scanInput.trim()) return;
    setScanning(true);
    try {
      await threatsAPI.scan({ target: scanInput.trim() });
      toast.success(`Scan complete for ${scanInput}`);
      setScanInput("");
      fetchThreats();
    } catch (e) {
      toast.error(e?.response?.data?.detail || "Scan failed");
    } finally {
      setScanning(false);
    }
  };

  const handleDelete = async (id) => {
    if (!window.confirm("Delete this threat?")) return;
    await threatsAPI.delete(id);
    toast.success("Deleted");
    fetchThreats();
  };

  return (
    <div className="bg-slate-800 border border-slate-700 rounded-2xl p-5">
      <div className="flex flex-wrap gap-3 mb-4">
        <h3 className="text-white font-semibold flex-1">Threat Intelligence Feed</h3>

        {/* Search */}
        <div className="relative">
          <Search size={14} className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-400" />
          <input value={search} onChange={(e) => { setSearch(e.target.value); setPage(1); }}
            placeholder="Search IP, URL…"
            className="bg-slate-700 border border-slate-600 text-white text-sm rounded-lg pl-8 pr-3 py-1.5 w-48 focus:outline-none focus:ring-1 focus:ring-indigo-500" />
        </div>

        {/* Severity filter */}
        <select value={severity} onChange={(e) => { setSeverity(e.target.value); setPage(1); }}
          className="bg-slate-700 border border-slate-600 text-white text-sm rounded-lg px-3 py-1.5 focus:outline-none">
          <option value="">All severity</option>
          {["critical","high","medium","low","info"].map((s) => (
            <option key={s} value={s}>{s.charAt(0).toUpperCase() + s.slice(1)}</option>
          ))}
        </select>

        <button onClick={fetchThreats} className="p-1.5 text-slate-400 hover:text-white transition-colors">
          <RefreshCw size={16} />
        </button>
      </div>

      {/* On-demand scan */}
      <div className="flex gap-2 mb-4">
        <input value={scanInput} onChange={(e) => setScanInput(e.target.value)}
          placeholder="Enter IP or URL to scan…"
          className="flex-1 bg-slate-700 border border-slate-600 text-white text-sm rounded-lg px-3 py-2 focus:outline-none focus:ring-1 focus:ring-indigo-500"
          onKeyDown={(e) => e.key === "Enter" && handleScan()}
        />
        <button onClick={handleScan} disabled={scanning}
          className="flex items-center gap-2 bg-indigo-600 hover:bg-indigo-500 disabled:opacity-60 text-white text-sm rounded-lg px-4 py-2 transition-all">
          <Zap size={14} /> {scanning ? "Scanning…" : "Scan"}
        </button>
      </div>

      {/* Table */}
      <div className="overflow-x-auto">
        <table className="w-full text-sm">
          <thead>
            <tr className="border-b border-slate-700">
              {["Target", "Type", "Category", "Risk", "Severity", "Country", "Anomaly", "Source", hasRole("admin") ? "" : null]
                .filter(Boolean)
                .map((h) => (
                  <th key={h} className="text-left text-xs font-medium text-slate-400 pb-2 pr-4">{h}</th>
                ))}
            </tr>
          </thead>
          <tbody>
            {loading ? (
              Array.from({ length: 5 }).map((_, i) => (
                <tr key={i}><td colSpan={9} className="py-3"><div className="h-6 bg-slate-700 rounded animate-pulse" /></td></tr>
              ))
            ) : threats.length === 0 ? (
              <tr><td colSpan={9} className="text-slate-500 text-center py-8">No threats found</td></tr>
            ) : threats.map((t) => (
              <tr key={t.id} className="border-b border-slate-700/50 hover:bg-slate-700/30 transition-colors">
                <td className="py-2.5 pr-4 font-mono text-indigo-300 text-xs max-w-[160px] truncate">{t.target}</td>
                <td className="pr-4 text-slate-400">{t.target_type}</td>
                <td className="pr-4 text-slate-300">{t.category}</td>
                <td className="pr-4">
                  <span className={`font-bold ${t.risk_score >= 60 ? "text-red-400" : t.risk_score >= 40 ? "text-amber-400" : "text-emerald-400"}`}>
                    {t.risk_score}
                  </span>
                </td>
                <td className="pr-4">
                  <span className={`text-xs border rounded px-1.5 py-0.5 ${SEVERITY_BADGE[t.severity] || ""}`}>
                    {t.severity}
                  </span>
                </td>
                <td className="pr-4 text-slate-400">{t.country || "—"}</td>
                <td className="pr-4">
                  {t.is_anomaly ? <span className="text-amber-400 font-bold">⚠ Yes</span> : <span className="text-slate-500">No</span>}
                </td>
                <td className="pr-4 text-slate-500 text-xs">{t.source}</td>
                {hasRole("admin") && (
                  <td>
                    <button onClick={() => handleDelete(t.id)}
                      className="p-1 text-slate-500 hover:text-red-400 transition-colors">
                      <Trash2 size={14} />
                    </button>
                  </td>
                )}
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {/* Pagination */}
      <div className="flex items-center justify-between mt-4 text-sm text-slate-400">
        <span>{total} total threats</span>
        <div className="flex items-center gap-2">
          <button onClick={() => setPage(p => Math.max(1, p - 1))} disabled={page <= 1}
            className="p-1 disabled:opacity-40 hover:text-white"><ChevronLeft size={16} /></button>
          <span className="text-white">Page {page} / {pages}</span>
          <button onClick={() => setPage(p => Math.min(pages, p + 1))} disabled={page >= pages}
            className="p-1 disabled:opacity-40 hover:text-white"><ChevronRight size={16} /></button>
        </div>
      </div>
    </div>
  );
}
