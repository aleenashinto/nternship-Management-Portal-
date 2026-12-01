import React, { useState, useEffect, useMemo } from 'react';
import api from '../../api/client';
import { RotateCcw } from 'lucide-react';

/**
 * ADM-11: Activity Log Viewer with Structured Filters (Search, Role, Action, Entity)
 */
const AdminLogs = () => {
  const [logs, setLogs] = useState([]);
  const [query, setQuery] = useState('');
  const [roleFilter, setRoleFilter] = useState('ALL');
  const [actionFilter, setActionFilter] = useState('ALL');
  const [entityFilter, setEntityFilter] = useState('ALL');

  useEffect(() => {
    api.get('/admin/logs/').then(res => {
      const d = res.data?.results ?? res.data;
      setLogs(Array.isArray(d) ? d : []);
    });
  }, []);

  const actionOptions = useMemo(() => {
    return Array.from(new Set(logs.map(l => l.action).filter(Boolean))).sort();
  }, [logs]);

  const entityOptions = useMemo(() => {
    return Array.from(new Set(logs.map(l => l.entity_type || (l.entity || '').split(' ')[0]).filter(Boolean))).sort();
  }, [logs]);

  const filtered = logs.filter(l => {
    if (roleFilter !== 'ALL' && (l.role || '').toUpperCase() !== roleFilter) return false;
    if (actionFilter !== 'ALL' && l.action !== actionFilter) return false;
    if (entityFilter !== 'ALL' && !(l.entity_type || l.entity || '').toLowerCase().includes(entityFilter.toLowerCase())) return false;
    if (query.trim()) {
      const hay = `${l.actor} ${l.role} ${l.action} ${l.entity} ${l.metadata}`.toLowerCase();
      if (!hay.includes(query.trim().toLowerCase())) return false;
    }
    return true;
  });

  return (
    <div className="space-y-6">
      <div className="bg-white p-6 rounded-2xl border border-slate-200">
        <span className="px-2.5 py-0.5 text-[11px] font-bold uppercase tracking-wider rounded-full bg-blue-50 text-blue-700 border border-blue-200">
          Admin Governance • ADM-11
        </span>
        <h1 className="text-xl font-bold text-slate-900 mt-1">System Activity & Audit Logs</h1>
        <p className="text-xs text-slate-600 mt-1">
          Every account modification, mentor assignment, project update, submission, evaluation, presentation, note, and certificate decision is recorded.
        </p>
      </div>

      {/* Filter Bar */}
      <div className="bg-white p-4 rounded-2xl border border-slate-200 grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-3">
        <input
          value={query}
          onChange={e => setQuery(e.target.value)}
          placeholder="Search actor, action, entity, details..."
          className="lg:col-span-2 rounded-xl border border-slate-200 bg-slate-50/50 px-3.5 py-2 text-xs text-slate-900"
        />

        <select
          value={roleFilter}
          onChange={e => setRoleFilter(e.target.value)}
          className="rounded-xl border border-slate-200 bg-white px-3 py-2 text-xs font-semibold text-slate-800"
        >
          <option value="ALL">All Roles</option>
          <option value="ADMIN">ADMIN</option>
          <option value="HR">HR</option>
          <option value="MENTOR">MENTOR</option>
          <option value="INTERN">INTERN</option>
        </select>

        <select
          value={actionFilter}
          onChange={e => setActionFilter(e.target.value)}
          className="rounded-xl border border-slate-200 bg-white px-3 py-2 text-xs font-semibold text-slate-800"
        >
          <option value="ALL">All Actions</option>
          {actionOptions.map(a => (
            <option key={a} value={a}>{a}</option>
          ))}
        </select>

        <div className="flex items-center space-x-2">
          <select
            value={entityFilter}
            onChange={e => setEntityFilter(e.target.value)}
            className="flex-1 rounded-xl border border-slate-200 bg-white px-3 py-2 text-xs font-semibold text-slate-800"
          >
            <option value="ALL">All Entities</option>
            {entityOptions.map(ent => (
              <option key={ent} value={ent}>{ent}</option>
            ))}
          </select>
          {(query || roleFilter !== 'ALL' || actionFilter !== 'ALL' || entityFilter !== 'ALL') && (
            <button
              type="button"
              onClick={() => {
                setQuery('');
                setRoleFilter('ALL');
                setActionFilter('ALL');
                setEntityFilter('ALL');
              }}
              className="p-2 rounded-xl border border-slate-200 text-slate-600 hover:bg-slate-100"
              title="Reset Filters"
            >
              <RotateCcw className="w-3.5 h-3.5" />
            </button>
          )}
        </div>
      </div>

      <div className="bg-white rounded-2xl border border-slate-200 overflow-x-auto">
        <table className="w-full text-left text-xs">
          <thead className="bg-slate-100 uppercase text-slate-700 font-bold border-b border-slate-200">
            <tr>
              <th className="px-4 py-3">Timestamp</th>
              <th className="px-4 py-3">Actor</th>
              <th className="px-4 py-3">Action</th>
              <th className="px-4 py-3">Entity</th>
              <th className="px-4 py-3">Details</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {filtered.map(l => (
              <tr key={l.id} className="hover:bg-slate-50/80">
                <td className="px-4 py-2.5 text-slate-600 whitespace-nowrap">{new Date(l.created_at).toLocaleString()}</td>
                <td className="px-4 py-2.5 font-bold text-slate-900">{l.actor} <span className="text-slate-600">({l.role})</span></td>
                <td className="px-4 py-2.5">
                  <span className="rounded-full bg-blue-50 px-2.5 py-0.5 font-bold text-blue-700">{l.action}</span>
                </td>
                <td className="px-4 py-2.5 font-medium text-slate-800">{l.entity}</td>
                <td className="px-4 py-2.5 font-mono text-slate-700">{l.metadata}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
};

export default AdminLogs;
