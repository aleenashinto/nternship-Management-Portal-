import React, { useState, useEffect } from 'react';
import api from '../../api/client';
import Modal from '../../components/Modal';
import { Building2, Tag, Plus, Pencil, Trash2, CheckCircle2, AlertCircle } from 'lucide-react';

/**
 * ADM-08: Admin-Managed Lists (Departments and Source Options)
 */
const AdminCatalogs = () => {
  const [activeTab, setActiveTab] = useState('departments');
  const [departments, setDepartments] = useState([]);
  const [sources, setSources] = useState([]);
  const [loading, setLoading] = useState(true);
  const [toast, setToast] = useState(null);

  const [modalOpen, setModalOpen] = useState(false);
  const [editingItem, setEditingItem] = useState(null);
  const [form, setForm] = useState({ name: '', code: '', description: '', is_active: true });

  const showToast = (type, text) => {
    setToast({ type, text });
    setTimeout(() => setToast(null), 4000);
  };

  const fetchAll = async () => {
    try {
      setLoading(true);
      const [deptRes, srcRes] = await Promise.all([
        api.get('/admin/departments/'),
        api.get('/admin/sources/'),
      ]);
      const dList = deptRes.data?.results ?? deptRes.data;
      const sList = srcRes.data?.results ?? srcRes.data;
      setDepartments(Array.isArray(dList) ? dList : []);
      setSources(Array.isArray(sList) ? sList : []);
    } catch (e) {
      console.error(e);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchAll();
  }, []);

  const openAdd = () => {
    setEditingItem(null);
    setForm({ name: '', code: '', description: '', is_active: true });
    setModalOpen(true);
  };

  const openEdit = (item) => {
    setEditingItem(item);
    setForm({
      name: item.name || '',
      code: item.code || '',
      description: item.description || '',
      is_active: item.is_active ?? true,
    });
    setModalOpen(true);
  };

  const handleSave = async (e) => {
    e.preventDefault();
    const base = activeTab === 'departments' ? '/admin/departments/' : '/admin/sources/';
    try {
      if (editingItem) {
        await api.patch(`${base}${editingItem.id}/`, form);
        showToast('success', `Updated ${form.name}.`);
      } else {
        await api.post(base, form);
        showToast('success', `Created ${form.name}.`);
      }
      setModalOpen(false);
      fetchAll();
    } catch (err) {
      showToast('error', err.response?.data?.detail || 'Could not save record.');
    }
  };

  const handleDelete = async (item) => {
    const base = activeTab === 'departments' ? '/admin/departments/' : '/admin/sources/';
    try {
      await api.delete(`${base}${item.id}/`);
      showToast('success', `Deleted ${item.name}.`);
      fetchAll();
    } catch {
      showToast('error', 'Failed to delete item.');
    }
  };

  const rows = activeTab === 'departments' ? departments : sources;

  return (
    <div className="space-y-6">
      <div className="bg-white p-6 rounded-2xl border border-slate-200 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <span className="px-2.5 py-0.5 text-[11px] font-bold uppercase tracking-wider rounded-full bg-blue-50 text-blue-700 border border-blue-200">
            Admin Governance • ADM-08
          </span>
          <h1 className="text-xl font-bold text-slate-900 mt-1">
            Departments & Source Options
          </h1>
          <p className="text-xs text-slate-600 mt-0.5">
            Manage canonical internship departments and intake source options used across intern registration and allocation.
          </p>
        </div>

        <button
          type="button"
          onClick={openAdd}
          className="px-4 py-2.5 rounded-xl bg-blue-600 hover:bg-blue-700 text-white text-xs font-semibold inline-flex items-center space-x-2"
        >
          <Plus className="w-4 h-4" />
          <span>Add {activeTab === 'departments' ? 'Department' : 'Source Option'}</span>
        </button>
      </div>

      {toast && (
        <div
          className={`p-3.5 rounded-xl border flex items-center space-x-2 text-xs font-semibold ${
            toast.type === 'error'
              ? 'bg-rose-50 border-rose-200 text-rose-800'
              : 'bg-emerald-50 border-emerald-200 text-emerald-800'
          }`}
        >
          {toast.type === 'error' ? <AlertCircle className="w-4 h-4" /> : <CheckCircle2 className="w-4 h-4" />}
          <span>{toast.text}</span>
        </div>
      )}

      {/* Tabs */}
      <div className="inline-flex rounded-xl bg-slate-100 p-1">
        <button
          type="button"
          onClick={() => setActiveTab('departments')}
          className={`px-4 py-2 rounded-lg text-xs font-bold inline-flex items-center space-x-1.5 ${
            activeTab === 'departments' ? 'bg-white text-blue-700 shadow-xs' : 'text-slate-600'
          }`}
        >
          <Building2 className="w-3.5 h-3.5" />
          <span>Departments ({departments.length})</span>
        </button>
        <button
          type="button"
          onClick={() => setActiveTab('sources')}
          className={`px-4 py-2 rounded-lg text-xs font-bold inline-flex items-center space-x-1.5 ${
            activeTab === 'sources' ? 'bg-white text-blue-700 shadow-xs' : 'text-slate-600'
          }`}
        >
          <Tag className="w-3.5 h-3.5" />
          <span>Source Options ({sources.length})</span>
        </button>
      </div>

      {/* Table */}
      <div className="bg-white rounded-2xl border border-slate-200 overflow-x-auto">
        {loading ? (
          <div className="p-10 text-center text-sm text-slate-600">Loading catalog items...</div>
        ) : (
          <table className="w-full text-left text-sm">
            <thead className="bg-slate-100 text-xs font-bold uppercase text-slate-700 border-b border-slate-200">
              <tr>
                <th className="px-5 py-3.5">Name</th>
                <th className="px-5 py-3.5">Code</th>
                <th className="px-5 py-3.5">Description</th>
                <th className="px-5 py-3.5">Status</th>
                <th className="px-5 py-3.5 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {rows.map((item) => (
                <tr key={item.id} className="hover:bg-slate-50/80">
                  <td className="px-5 py-3.5 font-bold text-slate-900">{item.name}</td>
                  <td className="px-5 py-3.5 font-mono text-xs font-bold text-blue-700">{item.code || '—'}</td>
                  <td className="px-5 py-3.5 text-xs text-slate-700">{item.description || '—'}</td>
                  <td className="px-5 py-3.5">
                    <span
                      className={`px-2.5 py-0.5 rounded-full text-xs font-bold border ${
                        item.is_active !== false
                          ? 'bg-emerald-50 text-emerald-800 border-emerald-200'
                          : 'bg-slate-100 text-slate-700 border-slate-300'
                      }`}
                    >
                      {item.is_active !== false ? 'Active' : 'Inactive'}
                    </span>
                  </td>
                  <td className="px-5 py-3.5 text-right space-x-2">
                    <button
                      type="button"
                      onClick={() => openEdit(item)}
                      className="px-2.5 py-1 rounded-lg bg-blue-50 text-blue-700 text-xs font-semibold inline-flex items-center space-x-1"
                    >
                      <Pencil className="w-3 h-3" />
                      <span>Edit</span>
                    </button>
                    <button
                      type="button"
                      onClick={() => handleDelete(item)}
                      className="px-2.5 py-1 rounded-lg bg-rose-50 text-rose-700 text-xs font-semibold inline-flex items-center space-x-1"
                    >
                      <Trash2 className="w-3 h-3" />
                      <span>Delete</span>
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>

      <Modal
        isOpen={modalOpen}
        onClose={() => setModalOpen(false)}
        title={`${editingItem ? 'Edit' : 'Add'} ${activeTab === 'departments' ? 'Department' : 'Source Option'}`}
      >
        <form onSubmit={handleSave} className="space-y-4">
          <div>
            <label className="block text-xs font-bold text-slate-800 mb-1">Name *</label>
            <input
              required
              value={form.name}
              onChange={(e) => setForm({ ...form, name: e.target.value })}
              placeholder={activeTab === 'departments' ? 'e.g. Data Analytics' : 'e.g. BEAT'}
              className="w-full px-3 py-2 rounded-xl border border-slate-200 text-sm"
            />
          </div>
          <div>
            <label className="block text-xs font-bold text-slate-800 mb-1">Code *</label>
            <input
              required
              value={form.code}
              onChange={(e) => setForm({ ...form, code: e.target.value.toUpperCase() })}
              placeholder={activeTab === 'departments' ? 'e.g. DATA' : 'e.g. BEAT'}
              className="w-full px-3 py-2 rounded-xl border border-slate-200 text-sm font-mono uppercase"
            />
          </div>
          <div>
            <label className="block text-xs font-bold text-slate-800 mb-1">Description</label>
            <textarea
              rows={2}
              value={form.description}
              onChange={(e) => setForm({ ...form, description: e.target.value })}
              className="w-full px-3 py-2 rounded-xl border border-slate-200 text-sm"
            />
          </div>
          <label className="inline-flex items-center space-x-2 text-xs font-bold text-slate-800">
            <input
              type="checkbox"
              checked={form.is_active}
              onChange={(e) => setForm({ ...form, is_active: e.target.checked })}
            />
            <span>Active</span>
          </label>
          <div className="flex justify-end gap-2 pt-2">
            <button
              type="button"
              onClick={() => setModalOpen(false)}
              className="px-4 py-2 rounded-xl border border-slate-200 text-xs font-semibold"
            >
              Cancel
            </button>
            <button
              type="submit"
              className="px-4 py-2 rounded-xl bg-blue-600 text-white text-xs font-semibold"
            >
              Save
            </button>
          </div>
        </form>
      </Modal>
    </div>
  );
};

export default AdminCatalogs;
