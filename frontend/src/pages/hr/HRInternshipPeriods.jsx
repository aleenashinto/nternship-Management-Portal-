import React, { useState, useEffect, useMemo } from 'react';
import api from '../../api/client';
import Modal from '../../components/Modal';
import { useAuth } from '../../context/AuthContext';
import {
  CANONICAL_DEPARTMENTS,
  CANONICAL_SOURCES,
  PERIOD_STATUS_OPTIONS,
  isSpecialBeatDataAnalytics,
} from '../../utils/internSpreadsheet';
import {
  Calendar, Layers, UserCheck, FolderKanban, CheckCircle2,
  AlertCircle, ShieldAlert, Sparkles, Search, RotateCcw,
  Pencil, RefreshCw
} from 'lucide-react';

const periodStatusBadge = (status) => {
  switch ((status || 'Not Started').toLowerCase()) {
    case 'completed':
      return 'bg-emerald-100 text-emerald-900 border-emerald-300';
    case 'ongoing':
      return 'bg-blue-100 text-blue-900 border-blue-300';
    case 'under review':
      return 'bg-purple-100 text-purple-900 border-purple-300';
    case 'on hold':
      return 'bg-amber-100 text-amber-900 border-amber-300';
    default:
      return 'bg-slate-100 text-slate-800 border-slate-300';
  }
};

const HRInternshipPeriods = () => {
  const { user } = useAuth();
  const isAdminOrHR = user?.role === 'ADMIN' || user?.role === 'HR';
  const canEditPeriod = user?.role === 'ADMIN' || user?.role === 'HR' || user?.role === 'MENTOR';

  const [periods, setPeriods] = useState([]);
  const [interns, setInterns] = useState([]);
  const [projects, setProjects] = useState([]);
  const [mentors, setMentors] = useState([]);
  const [loading, setLoading] = useState(true);
  const [toast, setToast] = useState(null);

  // Filters
  const [searchTerm, setSearchTerm] = useState('');
  const [deptFilter, setDeptFilter] = useState('ALL');
  const [sourceFilter, setSourceFilter] = useState('ALL');
  const [statusFilter, setStatusFilter] = useState('ALL');

  // Edit Period Modal
  const [editingPeriod, setEditingPeriod] = useState(null);
  const [periodForm, setPeriodForm] = useState({
    assigned_project: '',
    assigned_mentor: '',
    status: 'Not Started',
    progress_percentage: 0,
    evaluation_score: '',
    evaluation_feedback: '',
    admin_override: false,
    override_reason: '',
  });
  const [saving, setSaving] = useState(false);

  // Allocate / Re-allocate Modal
  const [isAllocModalOpen, setIsAllocModalOpen] = useState(false);
  const [allocForm, setAllocForm] = useState({
    intern_id: '',
    department: 'Data Analytics',
    source: 'BEAT',
    start_date: '2027-01-01',
    regenerate: true,
  });

  const showToast = (type, text) => {
    setToast({ type, text });
    setTimeout(() => setToast(null), 5000);
  };

  const fetchAll = async () => {
    try {
      setLoading(true);
      const requests = [api.get('/internship-periods/')];
      if (canEditPeriod) {
        requests.push(
          api.get('/mentor/projects/').catch(() => ({ data: [] })),
          api.get('/hr/mentors/').catch(() => ({ data: [] })),
          api.get('/hr/interns/').catch(() => ({ data: [] }))
        );
      }
      const [pRes, projRes, mRes, iRes] = await Promise.all(requests);
      setPeriods(Array.isArray(pRes.data?.results ?? pRes.data) ? (pRes.data?.results ?? pRes.data) : []);
      if (projRes) {
        setProjects(Array.isArray(projRes.data?.results ?? projRes.data) ? (projRes.data?.results ?? projRes.data) : []);
      }
      if (mRes) {
        setMentors(Array.isArray(mRes.data?.results ?? mRes.data) ? (mRes.data?.results ?? mRes.data) : []);
      }
      if (iRes) {
        setInterns(Array.isArray(iRes.data?.results ?? iRes.data) ? (iRes.data?.results ?? iRes.data) : []);
      }
    } catch (e) {
      console.error(e);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchAll();
  }, []);

  const openEditPeriodModal = (p) => {
    setEditingPeriod(p);
    setPeriodForm({
      assigned_project: p.assigned_project ? String(p.assigned_project) : '',
      assigned_mentor: p.assigned_mentor ? String(p.assigned_mentor) : '',
      status: p.status || 'Not Started',
      progress_percentage: p.progress_percentage ?? 0,
      evaluation_score: p.evaluation_score !== null && p.evaluation_score !== undefined ? String(p.evaluation_score) : '',
      evaluation_feedback: p.evaluation_feedback || '',
      admin_override: false,
      override_reason: '',
    });
  };

  const handleSavePeriod = async (e) => {
    e.preventDefault();
    if (!editingPeriod) return;
    setSaving(true);
    try {
      const payload = {
        status: periodForm.status,
        progress_percentage: Number(periodForm.progress_percentage) || 0,
        evaluation_feedback: periodForm.evaluation_feedback,
        assigned_project: periodForm.assigned_project ? Number(periodForm.assigned_project) : null,
        assigned_mentor: periodForm.assigned_mentor ? Number(periodForm.assigned_mentor) : null,
        admin_override: periodForm.admin_override,
        override_reason: periodForm.override_reason,
      };
      if (periodForm.evaluation_score !== '') {
        payload.evaluation_score = Number(periodForm.evaluation_score);
      }
      await api.patch(`/internship-periods/${editingPeriod.id}/`, payload);
      showToast('success', `Updated ${editingPeriod.period_title} for ${editingPeriod.intern_name}.`);
      setEditingPeriod(null);
      fetchAll();
    } catch (err) {
      showToast(
        'error',
        err.response?.data?.detail || 'Failed to update internship period.'
      );
    } finally {
      setSaving(false);
    }
  };

  const handleAllocatePeriods = async (e) => {
    e.preventDefault();
    if (!allocForm.intern_id) {
      showToast('error', 'Please select an intern.');
      return;
    }
    setSaving(true);
    try {
      const res = await api.post('/internship-periods/allocate/', allocForm);
      showToast(
        'success',
        `Allocated ${res.data?.periods_count} internship period(s) (${res.data?.total_duration}) for ${res.data?.intern_name}.`
      );
      setIsAllocModalOpen(false);
      fetchAll();
    } catch (err) {
      showToast('error', err.response?.data?.detail || 'Failed to allocate internship periods.');
    } finally {
      setSaving(false);
    }
  };

  const filteredPeriods = useMemo(() => {
    return periods.filter((p) => {
      if (deptFilter !== 'ALL' && (p.department || '').toLowerCase() !== deptFilter.toLowerCase()) return false;
      if (sourceFilter !== 'ALL' && (p.source || '').toLowerCase() !== sourceFilter.toLowerCase()) return false;
      if (statusFilter !== 'ALL' && (p.status || '').toLowerCase() !== statusFilter.toLowerCase()) return false;
      const q = searchTerm.trim().toLowerCase();
      if (q) {
        return (
          (p.intern_name || '').toLowerCase().includes(q) ||
          (p.intern_code || '').toLowerCase().includes(q) ||
          (p.period_title || '').toLowerCase().includes(q) ||
          (p.assigned_project_title || '').toLowerCase().includes(q) ||
          (p.assigned_mentor_name || '').toLowerCase().includes(q)
        );
      }
      return true;
    });
  }, [periods, deptFilter, sourceFilter, statusFilter, searchTerm]);

  // Group filtered periods by intern for clean visual hierarchy
  const groupedByIntern = useMemo(() => {
    const map = new Map();
    filteredPeriods.forEach((p) => {
      const key = p.intern;
      if (!map.has(key)) {
        map.set(key, {
          intern_id: p.intern,
          intern_name: p.intern_name,
          intern_code: p.intern_code,
          intern_email: p.intern_email,
          department: p.department,
          source: p.source,
          periods: [],
        });
      }
      map.get(key).periods.push(p);
    });
    return Array.from(map.values());
  }, [filteredPeriods]);

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="bg-white p-6 rounded-2xl border border-slate-200 shadow-xs flex flex-col lg:flex-row lg:items-center lg:justify-between gap-4">
        <div>
          <div className="flex flex-wrap items-center gap-2">
            <span className="px-2.5 py-0.5 text-xs font-bold uppercase tracking-wider rounded-full bg-purple-50 text-purple-800 border border-purple-200">
              Phase 7 • Automated Period Allocation Engine
            </span>
            <span className="px-2.5 py-0.5 text-xs font-bold rounded-full bg-blue-50 text-blue-800 border border-blue-200">
              Data Analytics + BEAT = 4 × 1-Month Periods
            </span>
          </div>
          <h1 className="text-xl font-bold text-slate-900 mt-1">
            {user?.role === 'INTERN' ? 'My Internship Periods & Milestone Roadmap' : 'Internship Periods & Allocation Management'}
          </h1>
          <p className="text-sm text-slate-600 mt-0.5">
            Track consecutive calendar-month internship periods, assign independent projects and mentors per period, and enforce sequential completion milestones.
          </p>
        </div>

        {isAdminOrHR && (
          <button
            type="button"
            onClick={() => {
              setAllocForm({
                intern_id: interns[0]?.id ? String(interns[0].id) : '',
                department: 'Data Analytics',
                source: 'BEAT',
                start_date: '2027-01-01',
                regenerate: true,
              });
              setIsAllocModalOpen(true);
            }}
            className="px-4 py-2.5 rounded-xl bg-blue-600 hover:bg-blue-700 text-white text-xs font-bold shadow-sm inline-flex items-center space-x-2"
          >
            <Sparkles className="w-4 h-4" />
            <span>Configure / Re-Allocate Intern Periods</span>
          </button>
        )}
      </div>

      {/* Toast */}
      {toast && (
        <div
          className={`p-4 rounded-2xl border flex items-center justify-between text-sm font-medium ${
            toast.type === 'error'
              ? 'bg-red-50 border-red-200 text-red-800'
              : 'bg-emerald-50 border-emerald-200 text-emerald-900'
          }`}
        >
          <div className="flex items-center space-x-2">
            {toast.type === 'error' ? (
              <AlertCircle className="w-4 h-4 text-red-600 shrink-0" />
            ) : (
              <CheckCircle2 className="w-4 h-4 text-emerald-600 shrink-0" />
            )}
            <span>{toast.text}</span>
          </div>
          <button onClick={() => setToast(null)} className="underline text-xs">
            Dismiss
          </button>
        </div>
      )}

      {/* Search & Filters */}
      <div className="bg-white p-4 rounded-2xl border border-slate-200 shadow-xs grid grid-cols-1 md:grid-cols-12 gap-3">
        <div className="md:col-span-4 flex items-center space-x-2 px-3.5 py-2 rounded-xl border border-slate-300 bg-slate-50">
          <Search className="w-4 h-4 text-slate-500" />
          <input
            type="text"
            value={searchTerm}
            onChange={(e) => setSearchTerm(e.target.value)}
            placeholder="Search by intern name, ID, project, or mentor..."
            className="w-full text-xs text-slate-900 outline-none bg-transparent"
          />
        </div>

        <div className="md:col-span-3">
          <select
            value={deptFilter}
            onChange={(e) => setDeptFilter(e.target.value)}
            className="w-full px-3 py-2 rounded-xl border border-slate-300 text-xs font-semibold text-slate-800 bg-white"
          >
            <option value="ALL">All Departments</option>
            {CANONICAL_DEPARTMENTS.map((d) => (
              <option key={d} value={d}>
                {d}
              </option>
            ))}
          </select>
        </div>

        <div className="md:col-span-2">
          <select
            value={sourceFilter}
            onChange={(e) => setSourceFilter(e.target.value)}
            className="w-full px-3 py-2 rounded-xl border border-slate-300 text-xs font-semibold text-slate-800 bg-white"
          >
            <option value="ALL">All Sources</option>
            {CANONICAL_SOURCES.map((s) => (
              <option key={s} value={s}>
                {s}
              </option>
            ))}
          </select>
        </div>

        <div className="md:col-span-3 flex items-center space-x-2">
          <select
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
            className="flex-1 px-3 py-2 rounded-xl border border-slate-300 text-xs font-semibold text-slate-800 bg-white"
          >
            <option value="ALL">All Period Statuses</option>
            {PERIOD_STATUS_OPTIONS.map((st) => (
              <option key={st} value={st}>
                {st}
              </option>
            ))}
          </select>

          {(searchTerm || deptFilter !== 'ALL' || sourceFilter !== 'ALL' || statusFilter !== 'ALL') && (
            <button
              type="button"
              onClick={() => {
                setSearchTerm('');
                setDeptFilter('ALL');
                setSourceFilter('ALL');
                setStatusFilter('ALL');
              }}
              className="p-2 rounded-xl border border-slate-300 text-slate-600 hover:bg-slate-100"
            >
              <RotateCcw className="w-3.5 h-3.5" />
            </button>
          )}
        </div>
      </div>

      {/* Grouped Intern Period Cards */}
      {loading ? (
        <div className="bg-white p-12 rounded-2xl border border-slate-200 text-center text-slate-600 text-sm">
          Loading internship period allocations...
        </div>
      ) : groupedByIntern.length === 0 ? (
        <div className="bg-white p-12 rounded-2xl border border-slate-200 text-center text-slate-500 text-sm">
          No internship period records match your filters.
        </div>
      ) : (
        <div className="space-y-6">
          {groupedByIntern.map((group) => {
            const isBeatDA = isSpecialBeatDataAnalytics(group.department, group.source);
            return (
              <div
                key={group.intern_id}
                className="bg-white rounded-2xl border border-slate-200 shadow-xs overflow-hidden"
              >
                {/* Intern Summary Banner */}
                <div className="px-6 py-4 bg-slate-50 border-b border-slate-200 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
                  <div>
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="font-mono text-xs font-bold text-blue-700 bg-blue-50 px-2.5 py-0.5 rounded-md border border-blue-200">
                        {group.intern_code}
                      </span>
                      <h2 className="text-base font-bold text-slate-900">
                        {group.intern_name}
                      </h2>
                      <span className="px-2.5 py-0.5 rounded-full text-xs font-bold bg-slate-200 text-slate-800">
                        Department: {group.department}
                      </span>
                      <span
                        className={`px-2.5 py-0.5 rounded-full text-xs font-bold ${
                          group.source === 'BEAT'
                            ? 'bg-purple-100 text-purple-900 border border-purple-300'
                            : 'bg-indigo-50 text-indigo-800 border border-indigo-200'
                        }`}
                      >
                        Source: {group.source}
                      </span>
                    </div>
                    <p className="text-xs text-slate-600 mt-1">
                      {isBeatDA
                        ? 'Automated 4-Month BEAT Data Analytics Allocation: 4 Separate 1-Month Calendar Periods'
                        : `${group.periods.length} Configured Internship Period(s)`}
                    </p>
                  </div>

                  <div className="text-xs font-bold text-slate-700">
                    Total Duration:{' '}
                    <span className="text-blue-700">
                      {group.periods.length} {group.periods.length === 1 ? 'Month' : 'Months'}
                    </span>
                  </div>
                </div>

                {/* Periods Table */}
                <div className="overflow-x-auto">
                  <table className="w-full text-left text-xs">
                    <thead className="bg-slate-100 text-slate-700 font-bold uppercase tracking-wider border-b border-slate-200">
                      <tr>
                        <th className="px-5 py-3.5">Period</th>
                        <th className="px-5 py-3.5">Start Date</th>
                        <th className="px-5 py-3.5">End Date</th>
                        <th className="px-5 py-3.5">Duration</th>
                        <th className="px-5 py-3.5">Assigned Project</th>
                        <th className="px-5 py-3.5">Assigned Mentor</th>
                        <th className="px-5 py-3.5">Progress & Score</th>
                        <th className="px-5 py-3.5">Status</th>
                        {canEditPeriod && <th className="px-5 py-3.5 text-right">Manage</th>}
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-200">
                      {group.periods.map((p) => (
                        <tr key={p.id} className="hover:bg-slate-50 transition-colors">
                          <td className="px-5 py-4 font-bold text-slate-900 whitespace-nowrap">
                            <div>{p.period_title || `Internship ${p.period_number}`}</div>
                            <div className="text-[11px] font-mono text-slate-500">
                              Period #{p.period_number}
                            </div>
                          </td>

                          <td className="px-5 py-4 font-semibold text-slate-800 whitespace-nowrap">
                            {p.start_date}
                          </td>

                          <td className="px-5 py-4 font-semibold text-slate-800 whitespace-nowrap">
                            {p.end_date}
                          </td>

                          <td className="px-5 py-4 whitespace-nowrap">
                            <span className="px-2.5 py-1 rounded-md font-bold bg-blue-50 text-blue-800 border border-blue-200">
                              {p.duration || '1 Month'}
                            </span>
                          </td>

                          <td className="px-5 py-4">
                            {p.assigned_project_title ? (
                              <div>
                                <div className="font-bold text-slate-900">
                                  {p.assigned_project_title}
                                </div>
                                <div className="text-[11px] text-emerald-700 font-semibold">
                                  Project Duration: {p.assigned_project_duration || '1 Month'}
                                </div>
                              </div>
                            ) : (
                              <span className="text-slate-500 italic">No project assigned</span>
                            )}
                          </td>

                          <td className="px-5 py-4 font-semibold text-slate-800 whitespace-nowrap">
                            {p.assigned_mentor_name || 'Unassigned'}
                          </td>

                          <td className="px-5 py-4">
                            <div className="flex items-center space-x-2">
                              <div className="w-20 h-2 bg-slate-200 rounded-full overflow-hidden">
                                <div
                                  className="h-full bg-blue-600 rounded-full"
                                  style={{ width: `${p.progress_percentage || 0}%` }}
                                />
                              </div>
                              <span className="font-bold text-slate-800">
                                {p.progress_percentage || 0}%
                              </span>
                            </div>
                            {p.evaluation_score !== null && p.evaluation_score !== undefined && (
                              <div className="text-[11px] font-bold text-emerald-700 mt-0.5">
                                Score: {p.evaluation_score}/100
                              </div>
                            )}
                            {p.evaluation_feedback && (
                              <div className="text-[11px] text-slate-600 truncate max-w-[180px]" title={p.evaluation_feedback}>
                                "{p.evaluation_feedback}"
                              </div>
                            )}
                          </td>

                          <td className="px-5 py-4 whitespace-nowrap">
                            <span
                              className={`px-2.5 py-1 rounded-full text-xs font-bold border ${periodStatusBadge(
                                p.status
                              )}`}
                            >
                              {p.status}
                            </span>
                            {p.completion_date && (
                              <div className="text-[10px] text-slate-500 mt-0.5">
                                Done: {p.completion_date}
                              </div>
                            )}
                            {p.override_reason && (
                              <div className="text-[10px] text-amber-800 font-semibold mt-0.5" title={p.override_reason}>
                                Override: {p.override_by_name || 'HR'}
                              </div>
                            )}
                          </td>

                          {canEditPeriod && (
                            <td className="px-5 py-4 text-right whitespace-nowrap">
                              <button
                                type="button"
                                onClick={() => openEditPeriodModal(p)}
                                className="px-3 py-1.5 rounded-lg text-xs font-bold bg-blue-50 hover:bg-blue-100 text-blue-800 border border-blue-200 inline-flex items-center space-x-1"
                              >
                                <Pencil className="w-3.5 h-3.5" />
                                <span>Manage Period</span>
                              </button>
                            </td>
                          )}
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
            );
          })}
        </div>
      )}

      {/* Modal: Manage Individual Period */}
      <Modal
        isOpen={!!editingPeriod}
        onClose={() => setEditingPeriod(null)}
        title={
          editingPeriod
            ? `Manage ${editingPeriod.period_title} (${editingPeriod.intern_name})`
            : 'Manage Internship Period'
        }
        maxWidth="max-w-xl"
      >
        {editingPeriod && (
          <form onSubmit={handleSavePeriod} className="space-y-4">
            <div className="p-3.5 rounded-xl bg-slate-50 border border-slate-200 text-xs flex items-center justify-between">
              <div>
                <span className="font-bold text-slate-900">
                  {editingPeriod.period_title} ({editingPeriod.duration})
                </span>
                <span className="text-slate-600 block">
                  {editingPeriod.start_date} to {editingPeriod.end_date}
                </span>
              </div>
              <span className="px-2.5 py-1 rounded-md font-bold bg-blue-50 text-blue-800">
                {editingPeriod.department} • {editingPeriod.source}
              </span>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3.5">
              <div>
                <label className="block text-xs font-bold text-slate-800 mb-1">
                  Assigned Project (1-Month Track)
                </label>
                <select
                  value={periodForm.assigned_project}
                  onChange={(e) =>
                    setPeriodForm({ ...periodForm, assigned_project: e.target.value })
                  }
                  className="w-full px-3 py-2.5 border border-slate-300 rounded-xl text-xs font-semibold text-slate-900 bg-white"
                >
                  <option value="">-- Unassigned --</option>
                  {projects.map((pr) => (
                    <option key={pr.id} value={pr.id}>
                      {pr.title} ({pr.project_duration || '1 Month'})
                    </option>
                  ))}
                </select>
              </div>

              <div>
                <label className="block text-xs font-bold text-slate-800 mb-1">
                  Assigned Mentor
                </label>
                <select
                  value={periodForm.assigned_mentor}
                  onChange={(e) =>
                    setPeriodForm({ ...periodForm, assigned_mentor: e.target.value })
                  }
                  className="w-full px-3 py-2.5 border border-slate-300 rounded-xl text-xs font-semibold text-slate-900 bg-white"
                >
                  <option value="">-- Unassigned --</option>
                  {mentors.map((m) => (
                    <option key={m.id} value={m.id}>
                      {m.full_name || m.username}
                    </option>
                  ))}
                </select>
              </div>

              <div>
                <label className="block text-xs font-bold text-slate-800 mb-1">
                  Period Status
                </label>
                <select
                  value={periodForm.status}
                  onChange={(e) => setPeriodForm({ ...periodForm, status: e.target.value })}
                  className="w-full px-3 py-2.5 border border-slate-300 rounded-xl text-xs font-bold text-slate-900 bg-white"
                >
                  {PERIOD_STATUS_OPTIONS.map((st) => (
                    <option key={st} value={st}>
                      {st}
                    </option>
                  ))}
                </select>
              </div>

              <div>
                <label className="block text-xs font-bold text-slate-800 mb-1">
                  Progress Percentage ({periodForm.progress_percentage}%)
                </label>
                <input
                  type="number"
                  min={0}
                  max={100}
                  value={periodForm.progress_percentage}
                  onChange={(e) =>
                    setPeriodForm({ ...periodForm, progress_percentage: e.target.value })
                  }
                  className="w-full px-3 py-2.5 border border-slate-300 rounded-xl text-xs font-semibold text-slate-900"
                />
              </div>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-3 gap-3.5">
              <div>
                <label className="block text-xs font-bold text-slate-800 mb-1">
                  Evaluation Score (0–100)
                </label>
                <input
                  type="number"
                  min={0}
                  max={100}
                  step="0.5"
                  value={periodForm.evaluation_score}
                  onChange={(e) =>
                    setPeriodForm({ ...periodForm, evaluation_score: e.target.value })
                  }
                  placeholder="e.g. 92.5"
                  className="w-full px-3 py-2 border border-slate-300 rounded-xl text-xs font-semibold text-slate-900"
                />
              </div>

              <div className="sm:col-span-2">
                <label className="block text-xs font-bold text-slate-800 mb-1">
                  Mentor / HR Evaluation Feedback
                </label>
                <input
                  type="text"
                  value={periodForm.evaluation_feedback}
                  onChange={(e) =>
                    setPeriodForm({ ...periodForm, evaluation_feedback: e.target.value })
                  }
                  placeholder="Feedback on deliverables for this period..."
                  className="w-full px-3 py-2 border border-slate-300 rounded-xl text-xs text-slate-900"
                />
              </div>
            </div>

            {/* Authorized Override for Period > 1 */}
            {isAdminOrHR && editingPeriod.period_number > 1 && (
              <div className="p-3.5 rounded-xl bg-amber-50 border border-amber-200 space-y-2">
                <label className="flex items-center space-x-2 text-xs font-bold text-amber-900 cursor-pointer">
                  <input
                    type="checkbox"
                    checked={periodForm.admin_override}
                    onChange={(e) =>
                      setPeriodForm({ ...periodForm, admin_override: e.target.checked })
                    }
                  />
                  <span>
                    Authorized HR/Admin Sequential Override (Allow advancing even if Period #{editingPeriod.period_number - 1} is not Completed)
                  </span>
                </label>
                {periodForm.admin_override && (
                  <input
                    type="text"
                    required
                    value={periodForm.override_reason}
                    onChange={(e) =>
                      setPeriodForm({ ...periodForm, override_reason: e.target.value })
                    }
                    placeholder="Enter audit trail reason for override..."
                    className="w-full px-3 py-1.5 rounded-lg border border-amber-300 bg-white text-xs text-slate-900"
                  />
                )}
              </div>
            )}

            <div className="flex justify-end space-x-2 pt-2">
              <button
                type="button"
                onClick={() => setEditingPeriod(null)}
                className="px-4 py-2 rounded-xl text-xs font-semibold text-slate-700 hover:bg-slate-100"
              >
                Cancel
              </button>
              <button
                type="submit"
                disabled={saving}
                className="px-5 py-2 rounded-xl text-xs font-bold text-white bg-blue-600 hover:bg-blue-700"
              >
                {saving ? 'Saving...' : 'Save Period Changes'}
              </button>
            </div>
          </form>
        )}
      </Modal>

      {/* Modal: Allocate / Re-Allocate Intern Periods */}
      <Modal
        isOpen={isAllocModalOpen}
        onClose={() => setIsAllocModalOpen(false)}
        title="Automated Internship Period Allocation"
      >
        <form onSubmit={handleAllocatePeriods} className="space-y-4">
          <div>
            <label className="block text-xs font-bold text-slate-800 mb-1">Select Intern *</label>
            <select
              required
              value={allocForm.intern_id}
              onChange={(e) => setAllocForm({ ...allocForm, intern_id: e.target.value })}
              className="w-full px-3 py-2.5 border border-slate-300 rounded-xl text-xs font-semibold text-slate-900 bg-white"
            >
              <option value="">-- Choose Intern --</option>
              {interns.map((i) => (
                <option key={i.id} value={i.id}>
                  {i.full_name || i.username} ({i.intern_code || i.email})
                </option>
              ))}
            </select>
          </div>

          <div className="grid grid-cols-2 gap-3.5">
            <div>
              <label className="block text-xs font-bold text-slate-800 mb-1">Department *</label>
              <select
                value={allocForm.department}
                onChange={(e) => setAllocForm({ ...allocForm, department: e.target.value })}
                className="w-full px-3 py-2.5 border border-slate-300 rounded-xl text-xs font-semibold text-slate-900 bg-white"
              >
                {CANONICAL_DEPARTMENTS.map((d) => (
                  <option key={d} value={d}>
                    {d}
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label className="block text-xs font-bold text-slate-800 mb-1">Source *</label>
              <select
                value={allocForm.source}
                onChange={(e) => setAllocForm({ ...allocForm, source: e.target.value })}
                className="w-full px-3 py-2.5 border border-slate-300 rounded-xl text-xs font-semibold text-slate-900 bg-white"
              >
                {CANONICAL_SOURCES.map((s) => (
                  <option key={s} value={s}>
                    {s}
                  </option>
                ))}
              </select>
            </div>
          </div>

          <div>
            <label className="block text-xs font-bold text-slate-800 mb-1">
              Internship Start Date (Calendar-Month Boundary Anchor) *
            </label>
            <input
              type="date"
              required
              value={allocForm.start_date}
              onChange={(e) => setAllocForm({ ...allocForm, start_date: e.target.value })}
              className="w-full px-3 py-2.5 border border-slate-300 rounded-xl text-xs font-semibold text-slate-900 bg-white"
            />
          </div>

          {isSpecialBeatDataAnalytics(allocForm.department, allocForm.source) && (
            <div className="p-3.5 rounded-xl bg-purple-50 border border-purple-200 text-xs text-purple-900 font-semibold">
              Special Rule Active (Data Analytics + BEAT): Will automatically generate 4 separate 1-Month calendar periods covering 4 consecutive months.
            </div>
          )}

          <div className="flex justify-end space-x-2 pt-2">
            <button
              type="button"
              onClick={() => setIsAllocModalOpen(false)}
              className="px-4 py-2 rounded-xl text-xs font-semibold text-slate-600"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={saving}
              className="px-5 py-2 rounded-xl text-xs font-bold text-white bg-blue-600 hover:bg-blue-700"
            >
              {saving ? 'Generating Periods...' : 'Generate Internship Periods'}
            </button>
          </div>
        </form>
      </Modal>
    </div>
  );
};

export default HRInternshipPeriods;
