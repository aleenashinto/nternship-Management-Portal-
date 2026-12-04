import React, { useState, useEffect, useMemo } from 'react';
import api from '../../api/client';
import { useAuth } from '../../context/AuthContext';
import Modal from '../../components/Modal';
import {
  CANONICAL_DEPARTMENTS,
  CANONICAL_SOURCES,
  isSpecialBeatDataAnalytics,
} from '../../utils/internSpreadsheet';
import {
  Layers, Plus, Pencil, Trash2, Search, CheckCircle2,
  AlertCircle, RotateCcw, ShieldCheck
} from 'lucide-react';

const emptyStructureForm = {
  department: 'Data Analytics',
  source: 'BEAT',
  total_duration_months: 4,
  number_of_projects: 4,
  description: '',
};

const HRInternshipStructure = () => {
  const { user } = useAuth();
  const isAdmin = user?.role === 'ADMIN';
  const canEdit = user?.role === 'ADMIN' || user?.role === 'HR';
  const [structures, setStructures] = useState([]);
  const [loading, setLoading] = useState(true);
  const [searchTerm, setSearchTerm] = useState('');
  const [deptFilter, setDeptFilter] = useState('ALL');
  const [toast, setToast] = useState(null);

  const [isModalOpen, setIsModalOpen] = useState(false);
  const [editingStructure, setEditingStructure] = useState(null);
  const [form, setForm] = useState(emptyStructureForm);
  const [deletingStructure, setDeletingStructure] = useState(null);
  const [saving, setSaving] = useState(false);

  const showToast = (type, text) => {
    setToast({ type, text });
    setTimeout(() => setToast(null), 4500);
  };

  const fetchStructures = async () => {
    try {
      setLoading(true);
      const res = await api.get('/internship-structures/');
      const list = Array.isArray(res.data?.results ?? res.data)
        ? res.data?.results ?? res.data
        : [];
      setStructures(list);
    } catch (e) {
      console.error(e);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchStructures();
  }, []);

  const handleDeptOrSourceChange = (field, val) => {
    setForm((prev) => {
      const next = { ...prev, [field]: val };
      if (isSpecialBeatDataAnalytics(next.department, next.source)) {
        next.total_duration_months = 4;
        next.number_of_projects = 4;
      }
      return next;
    });
  };

  const openAddModal = () => {
    setEditingStructure(null);
    setForm({
      department: 'HR Analytics',
      source: 'Direct DatGUC',
      total_duration_months: 2,
      number_of_projects: 2,
      description: '',
    });
    setIsModalOpen(true);
  };

  const openEditModal = (s) => {
    setEditingStructure(s);
    setForm({
      department: s.department || 'Data Analytics',
      source: s.source || 'ALL',
      total_duration_months: s.total_duration_months || 1,
      number_of_projects: s.number_of_projects || 1,
      description: s.description || '',
    });
    setIsModalOpen(true);
  };

  const handleSave = async (e) => {
    e.preventDefault();
    setSaving(true);
    try {
      const payload = {
        ...form,
        total_duration_months: Number(form.total_duration_months) || 1,
        number_of_projects: Number(form.number_of_projects) || 1,
      };
      if (editingStructure) {
        await api.patch(`/internship-structures/${editingStructure.id}/`, payload);
        showToast('success', `Updated internship structure for ${form.department}.`);
      } else {
        await api.post('/internship-structures/', payload);
        showToast('success', `Added internship structure for ${form.department}.`);
      }
      setIsModalOpen(false);
      setEditingStructure(null);
      fetchStructures();
    } catch (err) {
      const errData = err.response?.data || {};
      const msg =
        errData.detail ||
        errData.non_field_errors?.[0] ||
        'Could not save internship structure (duplicate or conflicting rule).';
      showToast('error', msg);
    } finally {
      setSaving(false);
    }
  };

  const handleDelete = async () => {
    if (!deletingStructure) return;
    try {
      await api.delete(`/internship-structures/${deletingStructure.id}/`);
      showToast('success', `Deleted internship structure for ${deletingStructure.department}.`);
      setDeletingStructure(null);
      fetchStructures();
    } catch (err) {
      showToast(
        'error',
        err.response?.data?.detail ||
          'Cannot delete this structure while it is referenced by active internships.'
      );
      setDeletingStructure(null);
    }
  };

  const filteredStructures = useMemo(() => {
    return structures.filter((s) => {
      if (deptFilter !== 'ALL' && (s.department || '').toLowerCase() !== deptFilter.toLowerCase()) {
        return false;
      }
      const q = searchTerm.trim().toLowerCase();
      if (q) {
        return (
          (s.department || '').toLowerCase().includes(q) ||
          (s.source || '').toLowerCase().includes(q) ||
          (s.description || '').toLowerCase().includes(q)
        );
      }
      return true;
    });
  }, [structures, deptFilter, searchTerm]);

  const isLockedBeatDA = isSpecialBeatDataAnalytics(form.department, form.source);

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="bg-white p-6 rounded-2xl border border-[#D7D3E9] shadow-xs flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div className="space-y-1.5">
          <span className="inline-flex items-center px-3 py-1 text-xs font-bold uppercase tracking-wider rounded-full bg-[#ECEAF7] text-[#3B2E82] border border-[#BAB4DA]">
            Internship Structure Governance
          </span>
          <h1 className="text-2xl font-bold text-[#1A1536] tracking-tight">
            Internship Structure Management
          </h1>
          <p className="text-[15px] text-[#3D365C] max-w-2xl leading-relaxed">
            Define total internship duration (months) and planned project counts by Department and Source.
          </p>
        </div>

        {isAdmin && (
          <button
            type="button"
            onClick={openAddModal}
            className="px-5 py-3 rounded-xl bg-[#4C3D9F] hover:bg-[#3B2E82] text-white text-sm font-semibold shadow-sm shadow-[#4C3D9F]/25 inline-flex items-center justify-center space-x-2 transition-colors shrink-0"
          >
            <Plus className="w-4 h-4" />
            <span>Add Internship Structure</span>
          </button>
        )}
      </div>

      {/* Toast */}
      {toast && (
        <div
          className={`p-4 rounded-2xl border flex items-center justify-between text-[15px] font-medium ${
            toast.type === 'error'
              ? 'bg-red-50 border-red-200 text-red-800'
              : 'bg-emerald-50 border-emerald-200 text-emerald-900'
          }`}
        >
          <div className="flex items-center space-x-2.5">
            {toast.type === 'error' ? (
              <AlertCircle className="w-5 h-5 text-red-600 shrink-0" />
            ) : (
              <CheckCircle2 className="w-5 h-5 text-emerald-600 shrink-0" />
            )}
            <span>{toast.text}</span>
          </div>
          <button type="button" onClick={() => setToast(null)} className="underline text-sm font-semibold">
            Dismiss
          </button>
        </div>
      )}

      {/* Search & Department Filter */}
      <div className="bg-white p-4 rounded-2xl border border-[#D7D3E9] shadow-xs flex flex-col sm:flex-row items-stretch sm:items-center gap-3">
        <div className="flex-1 w-full flex items-center space-x-2.5 px-4 py-2.5 rounded-xl border border-[#C3BDDC] bg-[#F9F8FD] focus-within:border-[#4C3D9F] focus-within:bg-white transition-colors">
          <Search className="w-4 h-4 text-[#4A436B] shrink-0" />
          <input
            type="text"
            aria-label="Search internship structures"
            value={searchTerm}
            onChange={(e) => setSearchTerm(e.target.value)}
            placeholder="Search by department, source, or description..."
            className="w-full text-[15px] text-[#1A1536] outline-none bg-transparent"
          />
        </div>

        <select
          aria-label="Filter by department"
          value={deptFilter}
          onChange={(e) => setDeptFilter(e.target.value)}
          className="w-full sm:w-64 px-4 py-2.5 rounded-xl border border-[#C3BDDC] text-[15px] font-medium text-[#1A1536] bg-white focus:border-[#4C3D9F]"
        >
          <option value="ALL">All 6 Departments</option>
          {CANONICAL_DEPARTMENTS.map((d) => (
            <option key={d} value={d}>
              {d}
            </option>
          ))}
        </select>

        {(searchTerm || deptFilter !== 'ALL') && (
          <button
            type="button"
            onClick={() => {
              setSearchTerm('');
              setDeptFilter('ALL');
            }}
            title="Reset Filters"
            aria-label="Reset Filters"
            className="px-3.5 py-2.5 rounded-xl border border-[#C3BDDC] text-[#38305A] hover:bg-[#ECEAF7] hover:text-[#4C3D9F] inline-flex items-center justify-center transition-colors"
          >
            <RotateCcw className="w-4 h-4" />
          </button>
        )}
      </div>

      {/* Redesigned 8-Column Enterprise Table */}
      <div className="bg-white rounded-2xl border border-[#D7D3E9] shadow-xs overflow-hidden">
        {loading ? (
          <div className="p-12 text-center text-[#3D365C] text-base font-medium">
            Loading internship structures...
          </div>
        ) : filteredStructures.length === 0 ? (
          <div className="p-12 text-center text-[#4A436B] text-base">
            No internship structures found for the selected filter.
          </div>
        ) : (
          <div className="overflow-x-auto" tabIndex={0}>
            <table className="w-full min-w-[960px] text-left border-collapse">
              <thead>
                <tr>
                  <th className="!px-3.5 !py-3.5">Department</th>
                  <th className="!px-3.5 !py-3.5">Description</th>
                  <th className="!px-3.5 !py-3.5">Source</th>
                  <th className="!px-3.5 !py-3.5">Total Duration</th>
                  <th className="!px-3.5 !py-3.5">Projects</th>
                  <th className="!px-3.5 !py-3.5">Actual Progress</th>
                  <th className="!px-3.5 !py-3.5">Created Date</th>
                  {canEdit && <th className="!px-3.5 !py-3.5 text-right">Actions</th>}
                </tr>
              </thead>
              <tbody className="divide-y divide-[#ECEAF7]">
                {filteredStructures.map((s) => {
                  const isBeatRule = isSpecialBeatDataAnalytics(s.department, s.source);
                  const planned = Number(s.planned_projects_count ?? s.number_of_projects ?? 1);
                  const actual = Number(s.actual_projects_count ?? 0);
                  const ratioPct = Math.min(100, Math.round((actual / Math.max(1, planned)) * 100));
                  const dateValue = s.created_at || s.updated_at;
                  return (
                    <tr key={s.id} className="align-middle transition-colors">
                      {/* 1. Department */}
                      <td className="!px-3.5 !py-3.5 align-middle">
                        <span className="text-[15px] font-bold text-[#1A1536] leading-snug block whitespace-nowrap">
                          {s.department}
                        </span>
                      </td>

                      {/* 2. Description */}
                      <td className="!px-3.5 !py-3.5 align-middle">
                        <p className="text-[14px] text-[#38305A] leading-snug max-w-[200px]">
                          {s.description || `${s.department} standard cohort`}
                        </p>
                      </td>

                      {/* 3. Source */}
                      <td className="!px-3.5 !py-3.5 align-middle whitespace-nowrap">
                        <span
                          className={`inline-flex items-center px-3 py-1 rounded-full text-[13px] font-semibold border whitespace-nowrap ${
                            isBeatRule
                              ? 'bg-[#ECEAF7] text-[#3B2E82] border-[#BAB4DA]'
                              : s.source === 'ALL'
                              ? 'bg-[#F6F5FC] text-[#261F47] border-[#D7D3E9]'
                              : 'bg-indigo-50 text-[#2D2266] border-[#C3BDDC]'
                          }`}
                        >
                          {s.source === 'ALL' ? 'All Sources (Default)' : s.source}
                        </span>
                      </td>

                      {/* 4. Total Duration */}
                      <td className="!px-3.5 !py-3.5 align-middle whitespace-nowrap">
                        <span className="inline-flex items-center px-3 py-1 rounded-lg text-[13px] font-bold text-[#3B2E82] bg-[#ECEAF7] border border-[#C3BDDC] whitespace-nowrap">
                          {s.display_duration || (isBeatRule ? '4 Months (4 × 1-Month)' : s.total_duration || `${s.total_duration_months} Months`)}
                        </span>
                      </td>

                      {/* 5. Number of Projects */}
                      <td className="!px-3.5 !py-3.5 align-middle whitespace-nowrap">
                        <span className="inline-flex items-center px-3 py-1 rounded-lg text-[13px] font-bold text-emerald-900 bg-emerald-50 border border-emerald-200 whitespace-nowrap">
                          {planned} {planned === 1 ? 'Project' : 'Projects'}
                        </span>
                      </td>

                      {/* 6. Actual Progress */}
                      <td className="!px-3.5 !py-3.5 align-middle">
                        <div className="space-y-1 min-w-[115px]">
                          <div className="flex items-center justify-between gap-2 text-[13.5px] font-semibold whitespace-nowrap">
                            <span className={actual >= planned ? 'text-emerald-800' : 'text-[#3B2E82]'}>
                              {actual}/{planned}
                            </span>
                            <span className="text-[#4A436B] font-bold">{ratioPct}%</span>
                          </div>
                          <div className="w-full h-2 bg-[#ECEAF7] rounded-full overflow-hidden">
                            <div
                              className={`h-full rounded-full transition-all ${actual >= planned ? 'bg-emerald-600' : 'bg-[#4C3D9F]'}`}
                              style={{ width: `${ratioPct}%` }}
                            />
                          </div>
                        </div>
                      </td>

                      {/* 7. Created Date */}
                      <td className="!px-3.5 !py-3.5 align-middle whitespace-nowrap text-[14px] font-medium text-[#38305A]">
                        {dateValue
                          ? new Date(dateValue).toLocaleDateString(undefined, {
                              year: 'numeric',
                              month: 'short',
                              day: 'numeric',
                            })
                          : '—'}
                      </td>

                      {/* 8. Actions */}
                      {canEdit && (
                        <td className="!px-3.5 !py-3.5 align-middle text-right whitespace-nowrap">
                          <div className="inline-flex items-center justify-end gap-1.5">
                            <button
                              type="button"
                              onClick={() => openEditModal(s)}
                              className="px-3 py-1.5 rounded-lg text-[13.5px] font-semibold bg-[#ECEAF7] hover:bg-[#D7D3E9] text-[#3B2E82] border border-[#C3BDDC] inline-flex items-center gap-1 transition-colors"
                            >
                              <Pencil className="w-3.5 h-3.5" />
                              <span>Edit</span>
                            </button>
                            {isAdmin && (
                              <button
                                type="button"
                                onClick={() => setDeletingStructure(s)}
                                className="px-3 py-1.5 rounded-lg text-[13.5px] font-semibold bg-rose-50 hover:bg-rose-100 text-rose-800 border border-rose-200 inline-flex items-center gap-1 transition-colors"
                              >
                                <Trash2 className="w-3.5 h-3.5" />
                                <span>Delete</span>
                              </button>
                            )}
                          </div>
                        </td>
                      )}
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* Add / Edit Modal */}
      <Modal
        isOpen={isModalOpen}
        onClose={() => setIsModalOpen(false)}
        title={editingStructure ? 'Edit Internship Structure' : 'Add Internship Structure'}
      >
        <form onSubmit={handleSave} className="space-y-4">
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3.5">
            <div>
              <label className="block text-xs font-bold text-slate-800 mb-1">Department *</label>
              <select
                value={form.department}
                onChange={(e) => handleDeptOrSourceChange('department', e.target.value)}
                className="w-full px-3 py-2.5 border border-slate-300 rounded-xl text-sm font-semibold text-slate-900 bg-white"
              >
                {CANONICAL_DEPARTMENTS.map((d) => (
                  <option key={d} value={d}>
                    {d}
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label className="block text-xs font-bold text-slate-800 mb-1">Applicable Source *</label>
              <select
                value={form.source}
                onChange={(e) => handleDeptOrSourceChange('source', e.target.value)}
                className="w-full px-3 py-2.5 border border-slate-300 rounded-xl text-sm font-semibold text-slate-900 bg-white"
              >
                <option value="ALL">ALL (Default for Department)</option>
                {CANONICAL_SOURCES.map((src) => (
                  <option key={src} value={src}>
                    {src}
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label className="block text-xs font-bold text-slate-800 mb-1">
                Total Internship Duration (Months) *
              </label>
              <input
                type="number"
                min={1}
                max={24}
                required
                disabled={isLockedBeatDA}
                value={form.total_duration_months}
                onChange={(e) =>
                  setForm({ ...form, total_duration_months: Number(e.target.value) })
                }
                className="w-full px-3 py-2.5 border border-slate-300 rounded-xl text-sm font-semibold text-slate-900 disabled:bg-slate-100"
              />
            </div>

            <div>
              <label className="block text-xs font-bold text-slate-800 mb-1">
                Number of Projects *
              </label>
              <input
                type="number"
                min={1}
                max={24}
                required
                disabled={isLockedBeatDA}
                value={form.number_of_projects}
                onChange={(e) =>
                  setForm({ ...form, number_of_projects: Number(e.target.value) })
                }
                className="w-full px-3 py-2.5 border border-slate-300 rounded-xl text-sm font-semibold text-slate-900 disabled:bg-slate-100"
              />
            </div>
          </div>

          {isLockedBeatDA && (
            <div className="p-3 rounded-xl bg-purple-50 border border-purple-200 flex items-center space-x-2 text-xs text-purple-900 font-semibold">
              <ShieldCheck className="w-4 h-4 text-purple-700 shrink-0" />
              <span>
                Business Rule Active: Data Analytics + BEAT requires exactly 4 Months (4 × 1-Month Internship Periods & 4 Projects).
              </span>
            </div>
          )}

          <div>
            <label className="block text-xs font-bold text-slate-800 mb-1">Description</label>
            <textarea
              rows={2}
              value={form.description}
              onChange={(e) => setForm({ ...form, description: e.target.value })}
              placeholder="Describe the cohort structure and project milestones..."
              className="w-full px-3 py-2 border border-slate-300 rounded-xl text-sm text-slate-900"
            />
          </div>

          <div className="flex justify-end space-x-2 pt-2">
            <button
              type="button"
              onClick={() => setIsModalOpen(false)}
              className="px-4 py-2 rounded-xl text-xs font-semibold text-slate-700 hover:bg-slate-100"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={saving}
              className="px-5 py-2 rounded-xl text-xs font-bold text-white bg-blue-600 hover:bg-blue-700"
            >
              {saving ? 'Saving...' : 'Save Structure'}
            </button>
          </div>
        </form>
      </Modal>

      {/* Delete Confirmation Modal */}
      <Modal
        isOpen={!!deletingStructure}
        onClose={() => setDeletingStructure(null)}
        title="Delete Internship Structure"
        maxWidth="max-w-md"
      >
        {deletingStructure && (
          <div className="space-y-4">
            <p className="text-sm text-slate-700">
              Are you sure you want to delete the internship structure for{' '}
              <strong>
                {deletingStructure.department} ({deletingStructure.source})
              </strong>
              ?
            </p>
            <div className="flex justify-end space-x-2">
              <button
                type="button"
                onClick={() => setDeletingStructure(null)}
                className="px-4 py-2 rounded-xl text-xs font-semibold text-slate-600"
              >
                Cancel
              </button>
              <button
                type="button"
                onClick={handleDelete}
                className="px-4 py-2 rounded-xl text-xs font-bold text-white bg-rose-600 hover:bg-rose-700"
              >
                Confirm Delete
              </button>
            </div>
          </div>
        )}
      </Modal>
    </div>
  );
};

export default HRInternshipStructure;
