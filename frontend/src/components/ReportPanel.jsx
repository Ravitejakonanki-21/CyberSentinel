// components/ReportPanel.jsx — Generate and download PDF reports
import { useState, useEffect } from "react";
import { FileText, Download, Loader, Plus, Trash2 } from "lucide-react";
import { reportsAPI } from "../services/api";
import { useAuth } from "../context/AuthContext";
import toast from "react-hot-toast";

const STATUS_BADGE = {
  ready:      "bg-emerald-500/20 text-emerald-400",
  generating: "bg-amber-500/20 text-amber-400 animate-pulse",
  pending:    "bg-blue-500/20 text-blue-400",
  failed:     "bg-red-500/20 text-red-400",
};

export default function ReportPanel() {
  const { hasRole } = useAuth();
  const [reports,  setReports]  = useState([]);
  const [loading,  setLoading]  = useState(true);
  const [showForm, setShowForm] = useState(false);
  const [form,     setForm]     = useState({
    title:     "SOC Weekly Report",
    date_from: new Date(Date.now() - 7*864e5).toISOString().slice(0,16),
    date_to:   new Date().toISOString().slice(0,16),
  });

  const fetchReports = () => {
    reportsAPI.list()
      .then((res) => setReports(res.data.data))
      .finally(() => setLoading(false));
  };

  useEffect(() => { fetchReports(); }, []);

  const handleGenerate = async (e) => {
    e.preventDefault();
    try {
      await reportsAPI.generate({
        ...form,
        date_from: new Date(form.date_from).toISOString(),
        date_to:   new Date(form.date_to).toISOString(),
      });
      toast.success("Report generation started!");
      setShowForm(false);
      setTimeout(fetchReports, 2000);
    } catch (e) {
      toast.error(e?.response?.data?.detail || "Generation failed");
    }
  };

  const handleDelete = async (id) => {
    await reportsAPI.delete(id);
    toast.success("Report deleted");
    fetchReports();
  };

  return (
    <div className="bg-slate-800 border border-slate-700 rounded-2xl p-5">
      <div className="flex items-center justify-between mb-4">
        <h3 className="text-white font-semibold flex items-center gap-2">
          <FileText size={18} /> PDF Reports
        </h3>
        <button onClick={() => setShowForm(!showForm)}
          className="flex items-center gap-1 bg-indigo-600 hover:bg-indigo-500 text-white text-sm rounded-lg px-3 py-1.5 transition-all">
          <Plus size={14} /> Generate
        </button>
      </div>

      {/* Generate form */}
      {showForm && (
        <form onSubmit={handleGenerate} className="bg-slate-700/50 rounded-xl p-4 mb-4 space-y-3">
          <input value={form.title} onChange={(e) => setForm({ ...form, title: e.target.value })}
            placeholder="Report title"
            className="w-full bg-slate-700 border border-slate-600 text-white text-sm rounded-lg px-3 py-2 focus:outline-none focus:ring-1 focus:ring-indigo-500" />
          <div className="grid grid-cols-2 gap-2">
            <div>
              <label className="text-xs text-slate-400 mb-1 block">From</label>
              <input type="datetime-local" value={form.date_from}
                onChange={(e) => setForm({ ...form, date_from: e.target.value })}
                className="w-full bg-slate-700 border border-slate-600 text-white text-sm rounded-lg px-3 py-2 focus:outline-none" />
            </div>
            <div>
              <label className="text-xs text-slate-400 mb-1 block">To</label>
              <input type="datetime-local" value={form.date_to}
                onChange={(e) => setForm({ ...form, date_to: e.target.value })}
                className="w-full bg-slate-700 border border-slate-600 text-white text-sm rounded-lg px-3 py-2 focus:outline-none" />
            </div>
          </div>
          <button type="submit"
            className="bg-indigo-600 hover:bg-indigo-500 text-white text-sm rounded-lg px-4 py-2 w-full transition-all">
            Generate PDF
          </button>
        </form>
      )}

      {/* Report list */}
      {loading ? <div className="animate-pulse space-y-2">{Array(3).fill(0).map((_, i) => <div key={i} className="h-12 bg-slate-700 rounded-lg" />)}</div> :
        reports.length === 0 ? <p className="text-slate-500 text-sm text-center py-6">No reports yet</p> : (
        <div className="space-y-2">
          {reports.map((r) => (
            <div key={r.id} className="flex items-center gap-3 bg-slate-700/40 rounded-xl px-4 py-3">
              <div className="flex-1 min-w-0">
                <p className="text-white text-sm font-medium truncate">{r.title}</p>
                <p className="text-slate-400 text-xs">{r.created_at?.slice(0, 10)} · {r.file_size ? `${(r.file_size/1024).toFixed(0)} KB` : ""}</p>
              </div>
              <span className={`text-xs px-2 py-0.5 rounded ${STATUS_BADGE[r.status]}`}>{r.status}</span>
              {r.status === "ready" && (
                <a href={reportsAPI.download(r.id)} target="_blank" rel="noreferrer"
                  className="p-1.5 text-emerald-400 hover:text-emerald-300 transition-colors">
                  <Download size={16} />
                </a>
              )}
              {hasRole("admin") && (
                <button onClick={() => handleDelete(r.id)}
                  className="p-1.5 text-slate-500 hover:text-red-400 transition-colors">
                  <Trash2 size={14} />
                </button>
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
