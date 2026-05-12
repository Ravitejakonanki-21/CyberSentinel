// pages/Admin.jsx — Admin user management panel
import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { ArrowLeft, Users, Shield, UserCheck, UserX } from "lucide-react";
import api from "../services/api";
import toast from "react-hot-toast";

const ROLE_BADGE = {
  admin: "bg-red-500/20 text-red-400 border border-red-500/30",
  user:  "bg-indigo-500/20 text-indigo-400 border border-indigo-500/30",
  guest: "bg-slate-500/20 text-slate-400 border border-slate-500/30",
};

export default function Admin() {
  const [users,   setUsers]   = useState([]);
  const [loading, setLoading] = useState(true);

  const fetchUsers = () => {
    api.get("/api/v1/admin/users")
      .then((res) => setUsers(res.data.data || []))
      .catch(() => toast.error("Could not load users"))
      .finally(() => setLoading(false));
  };

  useEffect(() => { fetchUsers(); }, []);

  const changeRole = async (username, role) => {
    try {
      await api.patch(`/api/v1/admin/users/${username}`, { role });
      toast.success(`Role updated to ${role}`);
      fetchUsers();
    } catch {
      toast.error("Failed to update role");
    }
  };

  const toggleActive = async (username, currentStatus) => {
    try {
      await api.patch(`/api/v1/admin/users/${username}`, { is_active: !currentStatus });
      toast.success(`User ${!currentStatus ? "activated" : "deactivated"}`);
      fetchUsers();
    } catch {
      toast.error("Failed to update user");
    }
  };

  return (
    <div className="min-h-screen bg-slate-900 text-white p-6">
      <div className="flex items-center gap-3 mb-6">
        <Link to="/" className="p-2 text-slate-400 hover:text-white transition-colors">
          <ArrowLeft size={18} />
        </Link>
        <div>
          <h1 className="text-2xl font-bold flex items-center gap-2"><Users size={22} /> Admin Panel</h1>
          <p className="text-slate-400 text-sm">User management and access control</p>
        </div>
      </div>

      <div className="bg-slate-800 border border-slate-700 rounded-2xl p-5">
        <h3 className="text-white font-semibold mb-4">All Users ({users.length})</h3>
        {loading ? (
          <div className="space-y-2">{Array(5).fill(0).map((_, i) => <div key={i} className="h-14 bg-slate-700 rounded-xl animate-pulse" />)}</div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b border-slate-700">
                  {["Username", "Email", "Role", "Status", "Created", "Actions"].map((h) => (
                    <th key={h} className="text-left text-xs font-medium text-slate-400 pb-2 pr-4">{h}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {users.map((u) => (
                  <tr key={u.id} className="border-b border-slate-700/40 hover:bg-slate-700/20 transition-colors">
                    <td className="py-3 pr-4 font-medium">{u.username}</td>
                    <td className="pr-4 text-slate-400">{u.email}</td>
                    <td className="pr-4">
                      <span className={`text-xs px-2 py-0.5 rounded ${ROLE_BADGE[u.role]}`}>{u.role}</span>
                    </td>
                    <td className="pr-4">
                      {u.is_active
                        ? <span className="text-emerald-400 text-xs">● Active</span>
                        : <span className="text-red-400 text-xs">○ Disabled</span>}
                    </td>
                    <td className="pr-4 text-slate-500 text-xs">{u.created_at?.slice(0, 10)}</td>
                    <td className="flex items-center gap-2 py-3">
                      <select value={u.role}
                        onChange={(e) => changeRole(u.username, e.target.value)}
                        className="bg-slate-700 border border-slate-600 text-white text-xs rounded px-2 py-1 focus:outline-none">
                        <option value="guest">Guest</option>
                        <option value="user">User</option>
                        <option value="admin">Admin</option>
                      </select>
                      <button onClick={() => toggleActive(u.username, u.is_active)}
                        className={`p-1.5 rounded transition-colors ${u.is_active ? "text-red-400 hover:text-red-300" : "text-emerald-400 hover:text-emerald-300"}`}>
                        {u.is_active ? <UserX size={14} /> : <UserCheck size={14} />}
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}
