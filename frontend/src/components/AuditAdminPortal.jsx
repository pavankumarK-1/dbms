import React, { useState, useEffect } from 'react';
import { api } from '../services/api';

export default function AuditAdminPortal({ stats, notify }) {
  const [logs, setLogs] = useState([]);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    loadAuditLogs();
  }, []);

  const loadAuditLogs = async () => {
    setLoading(true);
    try {
      const data = await api.getAuditLogs(30);
      setLogs(data);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-6">
      {stats && (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          <div className="bg-slate-900 border border-slate-800 rounded-2xl p-4 shadow-lg">
            <span className="text-xs text-slate-400">Total Bank Deposits</span>
            <div className="text-xl font-bold text-emerald-400 mt-1">
              ₹{parseFloat(stats.total_deposits || 0).toLocaleString('en-IN', { minimumFractionDigits: 2 })}
            </div>
          </div>
          <div className="bg-slate-900 border border-slate-800 rounded-2xl p-4 shadow-lg">
            <span className="text-xs text-slate-400">Active Accounts</span>
            <div className="text-xl font-bold text-sky-400 mt-1">
              {stats.active_accounts_count || 0}
            </div>
          </div>
          <div className="bg-slate-900 border border-slate-800 rounded-2xl p-4 shadow-lg">
            <span className="text-xs text-slate-400">Total Loan Portfolio</span>
            <div className="text-xl font-bold text-amber-400 mt-1">
              ₹{parseFloat(stats.total_loans_disbursed || 0).toLocaleString('en-IN', { minimumFractionDigits: 2 })}
            </div>
          </div>
          <div className="bg-slate-900 border border-slate-800 rounded-2xl p-4 shadow-lg">
            <span className="text-xs text-slate-400">Ledger Transactions</span>
            <div className="text-xl font-bold text-indigo-400 mt-1">
              {stats.total_transactions_count || 0}
            </div>
          </div>
        </div>
      )}

      <div className="bg-slate-900 border border-slate-800 rounded-2xl p-5 shadow-lg">
        <div className="flex justify-between items-center mb-4">
          <div>
            <h3 className="font-bold text-slate-200 text-sm flex items-center gap-2">
              <i className="fa-solid fa-shield-halved text-rose-400"></i>
              Immutable System Audit Trail (SOX & ISO 27001 Compliant)
            </h3>
            <p className="text-xs text-slate-500">
              Records all privileged operations, balance modifications & security events
            </p>
          </div>
          <button
            onClick={loadAuditLogs}
            className="px-3 py-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-300 text-xs transition flex items-center gap-1.5"
          >
            <i className={`fa-solid fa-arrows-rotate ${loading ? 'fa-spin' : ''}`}></i>
            Refresh
          </button>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b border-slate-800 text-slate-400 uppercase tracking-wider font-semibold">
                <th className="py-3 px-3">Timestamp</th>
                <th className="py-3 px-3">Staff / Performer</th>
                <th className="py-3 px-3">Action</th>
                <th className="py-3 px-3">Target Entity</th>
                <th className="py-3 px-3">Entity ID</th>
                <th className="py-3 px-3">Client IP</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/60 font-medium">
              {logs.length === 0 ? (
                <tr>
                  <td colSpan="6" className="text-center py-8 text-slate-500">
                    {loading ? 'Fetching audit logs...' : 'No audit trail records found.'}
                  </td>
                </tr>
              ) : (
                logs.map((log) => (
                  <tr key={log.audit_id} className="hover:bg-slate-800/40 transition">
                    <td className="py-3 px-3 text-slate-400 mono">
                      {new Date(log.performed_at).toLocaleString()}
                    </td>
                    <td className="py-3 px-3 text-slate-300 font-semibold">
                      {log.performed_by_name || log.performed_by || 'System'}
                    </td>
                    <td className="py-3 px-3">
                      <span className="px-2 py-0.5 rounded text-[10px] font-bold tracking-wider uppercase bg-indigo-500/10 text-indigo-300 border border-indigo-500/20">
                        {log.action}
                      </span>
                    </td>
                    <td className="py-3 px-3 text-slate-300">{log.entity_name}</td>
                    <td className="py-3 px-3 text-slate-400 mono">
                      {log.entity_id ? log.entity_id.substring(0, 13) + '...' : '—'}
                    </td>
                    <td className="py-3 px-3 text-slate-400 mono">{log.ip_address || '127.0.0.1'}</td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
