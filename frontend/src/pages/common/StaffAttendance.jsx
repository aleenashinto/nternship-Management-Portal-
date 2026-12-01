import React, { useState, useEffect, useMemo } from 'react';
import api from '../../api/client';
import { useAuth } from '../../context/AuthContext';
import Modal from '../../components/Modal';
import { exportAttendanceRecords } from '../../utils/internSpreadsheet';
import {
  Clock, LogIn, LogOut, CheckCircle2, AlertCircle, Download, FileSpreadsheet,
  Search, RotateCcw, UserX, Timer, Edit3, ShieldAlert
} from 'lucide-react';

function formatElapsed(startIso, nowDate) {
  if (!startIso) return '00:00:00';
  const startMs = new Date(startIso).getTime();
  if (Number.isNaN(startMs)) return '00:00:00';
  const diffSec = Math.max(0, Math.floor((nowDate.getTime() - startMs) / 1000));
  const hrs = String(Math.floor(diffSec / 3600)).padStart(2, '0');
  const mins = String(Math.floor((diffSec % 3600) / 60)).padStart(2, '0');
  const secs = String(diffSec % 60).padStart(2, '0');
  return `${hrs}:${mins}:${secs}`;
}

function toDatetimeLocalValue(iso) {
  if (!iso) return '';
  const dt = new Date(iso);
  if (Number.isNaN(dt.getTime())) return '';
  const pad = (n) => String(n).padStart(2, '0');
  return `${dt.getFullYear()}-${pad(dt.getMonth() + 1)}-${pad(dt.getDate())}T${pad(dt.getHours())}:${pad(dt.getMinutes())}`;
}

const StaffAttendance = () => {
  const { user } = useAuth();
  const isAdminOrHR = user?.role === 'ADMIN' || user?.role === 'HR';

  const [todayState, setTodayState] = useState(null);
  const [records, setRecords] = useState([]);
  const [reportData, setReportData] = useState(null);
  const [activeView, setActiveView] = useState('SESSIONS'); // SESSIONS | DAILY | MONTHLY
  const [loading, setLoading] = useState(true);
  const [punching, setPunching] = useState(false);
  const [shiftNote, setShiftNote] = useState('');
  const [toast, setToast] = useState(null);
  const [nowTime, setNowTime] = useState(() => new Date());

  // Filters
  const [dateFrom, setDateFrom] = useState('');
  const [dateTo, setDateTo] = useState('');
  const [employeeSearch, setEmployeeSearch] = useState('');
  const [roleFilter, setRoleFilter] = useState('ALL');
  const [statusFilter, setStatusFilter] = useState('ALL');

  // Manual correction modal (HR/Admin)
  const [correctModalRecord, setCorrectModalRecord] = useState(null);
  const [correctionForm, setCorrectionForm] = useState({
    punch_in_time: '',
    punch_out_time: '',
    status: 'Present',
    notes: '',
    reason: '',
  });
  const [savingCorrection, setSavingCorrection] = useState(false);

  useEffect(() => {
    const t = setInterval(() => setNowTime(new Date()), 1000);
    return () => clearInterval(t);
  }, []);

  const showToast = (type, text) => {
    setToast({ type, text });
    setTimeout(() => setToast(null), 5000);
  };

  const buildFilterParams = () => {
    const params = {};
    if (dateFrom) params.date_from = dateFrom;
    if (dateTo) params.date_to = dateTo;
    if (employeeSearch.trim()) params.user = employeeSearch.trim();
    if (roleFilter !== 'ALL') params.role = roleFilter;
    if (statusFilter !== 'ALL') params.status = statusFilter;
    return params;
  };

  const fetchAttendanceData = async () => {
    try {
      setLoading(true);
      const params = buildFilterParams();
      const requests = [
        api.get('/attendance/today/'),
        api.get('/attendance/', { params }),
      ];
      if (isAdminOrHR) {
        requests.push(api.get('/attendance/report/', { params }));
      }
      const [todayRes, listRes, reportRes] = await Promise.all(requests);
      setTodayState(todayRes.data);
      const list = Array.isArray(listRes.data?.results ?? listRes.data?.records ?? listRes.data)
        ? listRes.data?.results ?? listRes.data?.records ?? listRes.data
        : [];
      setRecords(list);
      if (reportRes) {
        setReportData(reportRes.data);
      }
    } catch (e) {
      console.error(e);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchAttendanceData();
  }, [dateFrom, dateTo, roleFilter, statusFilter]);

  const handlePunchIn = async () => {
    setPunching(true);
    try {
      await api.post('/attendance/punch-in/', { notes: shiftNote });
      setShiftNote('');
      showToast('success', 'Server-timestamped Punch-In recorded! Live timer is now active.');
      await fetchAttendanceData();
    } catch (err) {
      showToast('error', err.response?.data?.detail || 'Could not record Punch-In.');
    } finally {
      setPunching(false);
    }
  };

  const handlePunchOut = async () => {
    setPunching(true);
    try {
      const res = await api.post('/attendance/punch-out/', { notes: shiftNote });
      setShiftNote('');
      showToast(
        'success',
        `Punch-Out recorded! Session duration: ${res.data?.working_hours_display || `${res.data?.total_working_hours} hrs`}.`
      );
      await fetchAttendanceData();
    } catch (err) {
      showToast('error', err.response?.data?.detail || 'Could not record Punch-Out.');
    } finally {
      setPunching(false);
    }
  };

  const handleCheckForgotten = async () => {
    try {
      const res = await api.post('/attendance/check-forgotten/', {});
      showToast(
        'success',
        `Forgotten punch-out sweep complete: ${res.data.flagged_count} flagged, ${res.data.auto_closed_count} auto-closed.`
      );
      await fetchAttendanceData();
    } catch (err) {
      showToast('error', err.response?.data?.detail || 'Could not run forgotten punch-out sweep.');
    }
  };

  const handleServerCsvExport = async () => {
    try {
      const res = await api.get('/attendance/export/', {
        params: { ...buildFilterParams(), format: 'csv' },
        responseType: 'blob',
      });
      const blob = new Blob([res.data], { type: 'text/csv;charset=utf-8;' });
      const url = window.URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = 'staff_attendance_report.csv';
      document.body.appendChild(a);
      a.click();
      document.body.removeChild(a);
      setTimeout(() => window.URL.revokeObjectURL(url), 1000);
    } catch {
      exportAttendanceRecords(filteredRecords, 'csv');
    }
  };

  const openCorrectionModal = (rec) => {
    setCorrectModalRecord(rec);
    setCorrectionForm({
      punch_in_time: toDatetimeLocalValue(rec.punch_in_time),
      punch_out_time: toDatetimeLocalValue(rec.punch_out_time),
      status: rec.status || 'Present',
      notes: rec.notes || '',
      reason: '',
    });
  };

  const handleSubmitCorrection = async (e) => {
    e.preventDefault();
    if (!correctModalRecord) return;
    if (!correctionForm.reason.trim()) {
      showToast('error', 'A mandatory correction reason is required.');
      return;
    }
    setSavingCorrection(true);
    try {
      await api.post(`/attendance/${correctModalRecord.id}/correct/`, {
        punch_in_time: correctionForm.punch_in_time
          ? new Date(correctionForm.punch_in_time).toISOString()
          : undefined,
        punch_out_time: correctionForm.punch_out_time
          ? new Date(correctionForm.punch_out_time).toISOString()
          : undefined,
        status: correctionForm.status,
        notes: correctionForm.notes,
        reason: correctionForm.reason.trim(),
      });
      setCorrectModalRecord(null);
      showToast('success', 'Attendance record manually corrected and audit-logged.');
      await fetchAttendanceData();
    } catch (err) {
      showToast('error', err.response?.data?.detail || 'Manual correction failed.');
    } finally {
      setSavingCorrection(false);
    }
  };

  const filteredRecords = useMemo(() => {
    const q = employeeSearch.trim().toLowerCase();
    return records.filter((r) => {
      if (!q) return true;
      return (
        (r.employee_name || '').toLowerCase().includes(q) ||
        (r.employee_code || '').toLowerCase().includes(q) ||
        (r.role || '').toLowerCase().includes(q)
      );
    });
  }, [records, employeeSearch]);

  const activeSession = todayState?.active_session;
  const todayRecord = todayState?.today_record;
  const isPunchedIn = Boolean(todayState?.is_punched_in);
  const hasCompletedToday = Boolean(todayState?.has_completed_today);
  const allowMultiple = Boolean(todayState?.allow_multiple_sessions_per_day);
  const roleEnabled = todayState?.attendance_enabled_for_role !== false;
  const adminSummary = todayState?.admin_summary;

  return (
    <div className="space-y-6">
      {/* Top Header */}
      <div className="bg-white p-6 rounded-2xl border border-slate-200 shadow-xs flex flex-col lg:flex-row lg:items-center lg:justify-between gap-4">
        <div>
          <div className="flex flex-wrap items-center gap-2">
            <span className="px-2.5 py-0.5 text-xs font-bold uppercase tracking-wider rounded-full bg-blue-50 text-blue-700 border border-blue-200">
              Attendance & Time Tracking
            </span>
            <span
              className={`px-2.5 py-0.5 text-xs font-bold rounded-full border ${
                isPunchedIn
                  ? 'bg-emerald-50 text-emerald-700 border-emerald-200'
                  : hasCompletedToday
                  ? 'bg-blue-50 text-blue-700 border-blue-200'
                  : 'bg-amber-50 text-amber-800 border-amber-200'
              }`}
            >
              {isPunchedIn
                ? `● Active Session (${formatElapsed(activeSession?.punch_in_time, nowTime)})`
                : hasCompletedToday
                ? '✓ Shift Logged Today'
                : '○ Not Punched In Today'}
            </span>
          </div>
          <h1 className="text-xl font-bold text-slate-900 mt-1">
            {isAdminOrHR ? 'Attendance Reports, Oversight & Punch Clock' : 'My Attendance & Working Hours'}
          </h1>
          <p className="text-sm text-slate-600 mt-0.5">
            Server-timestamped punch-in/out tracking with overnight session support, daily/monthly totals, and audit-logged corrections.
          </p>
        </div>

        {isAdminOrHR && (
          <div className="flex flex-wrap items-center gap-2.5">
            <button
              type="button"
              onClick={handleCheckForgotten}
              className="px-3.5 py-2 rounded-xl border border-amber-300 bg-amber-50 hover:bg-amber-100 text-amber-900 text-xs font-semibold inline-flex items-center space-x-1.5"
            >
              <ShieldAlert className="w-3.5 h-3.5 text-amber-700" />
              <span>Flag Forgotten Punch-Outs</span>
            </button>
            <button
              type="button"
              onClick={handleServerCsvExport}
              className="px-3.5 py-2 rounded-xl border border-slate-300 bg-white hover:bg-slate-50 text-slate-800 text-xs font-semibold inline-flex items-center space-x-1.5"
            >
              <Download className="w-3.5 h-3.5 text-slate-600" />
              <span>Export CSV</span>
            </button>
            <button
              type="button"
              onClick={() => exportAttendanceRecords(filteredRecords, 'xlsx')}
              className="px-3.5 py-2 rounded-xl border border-emerald-300 bg-emerald-50 hover:bg-emerald-100 text-emerald-800 text-xs font-semibold inline-flex items-center space-x-1.5"
            >
              <FileSpreadsheet className="w-3.5 h-3.5 text-emerald-700" />
              <span>Export Excel</span>
            </button>
          </div>
        )}
      </div>

      {/* Toast Notification */}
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
          <button onClick={() => setToast(null)} className="underline text-xs ml-4">
            Dismiss
          </button>
        </div>
      )}

      {/* Punch Clock Console */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        <div className="lg:col-span-7 bg-white p-6 rounded-2xl border border-slate-200 shadow-xs space-y-5">
          <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3 pb-4 border-b border-slate-100">
            <div>
              <span className="text-xs font-bold uppercase tracking-wider text-slate-500">
                {isPunchedIn ? 'Live Active Session Timer' : `Current Time (${nowTime.toLocaleDateString()})`}
              </span>
              <div className={`text-2xl font-bold font-mono mt-0.5 ${isPunchedIn ? 'text-emerald-700' : 'text-slate-900'}`}>
                {isPunchedIn ? formatElapsed(activeSession?.punch_in_time, nowTime) : nowTime.toLocaleTimeString()}
              </div>
            </div>
            <div className="text-left sm:text-right">
              <span className="text-xs font-semibold text-slate-500 block">Logged in as</span>
              <span className="text-sm font-bold text-slate-900">
                {user?.full_name || user?.username} ({user?.role})
              </span>
            </div>
          </div>

          {!roleEnabled ? (
            <div className="p-4 rounded-xl bg-amber-50 border border-amber-200 text-sm text-amber-900">
              Attendance Punch-In/Out is currently disabled for role <strong>{user?.role}</strong> by organisation configuration.
            </div>
          ) : (
            <>
              <div className="space-y-2">
                <label className="block text-xs font-bold text-slate-700">
                  Shift / Work Log Note (Optional)
                </label>
                <input
                  type="text"
                  value={shiftNote}
                  onChange={(e) => setShiftNote(e.target.value)}
                  placeholder="e.g. Working on Data Analytics Period 1 Deliverables / HR Onboarding"
                  className="w-full px-3.5 py-2.5 rounded-xl border border-slate-300 text-sm text-slate-800 focus:outline-none focus:border-blue-600"
                />
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3.5 pt-1">
                <button
                  type="button"
                  onClick={handlePunchIn}
                  disabled={punching || isPunchedIn || (!allowMultiple && hasCompletedToday)}
                  className="py-3.5 px-5 rounded-xl font-bold text-sm text-white bg-emerald-600 hover:bg-emerald-700 disabled:bg-slate-200 disabled:text-slate-500 shadow-sm flex items-center justify-center space-x-2 transition-all"
                >
                  <LogIn className="w-4 h-4" />
                  <span>
                    {isPunchedIn
                      ? 'Session Currently Active'
                      : hasCompletedToday && allowMultiple
                      ? 'Start Another Session'
                      : hasCompletedToday
                      ? 'Today Shift Completed'
                      : 'Punch In Now'}
                  </span>
                </button>

                <button
                  type="button"
                  onClick={handlePunchOut}
                  disabled={punching || !isPunchedIn}
                  className="py-3.5 px-5 rounded-xl font-bold text-sm text-white bg-rose-600 hover:bg-rose-700 disabled:bg-slate-200 disabled:text-slate-500 shadow-sm flex items-center justify-center space-x-2 transition-all"
                >
                  <LogOut className="w-4 h-4" />
                  <span>Punch Out Now</span>
                </button>
              </div>
            </>
          )}
        </div>

        {/* Today's Summary */}
        <div className="lg:col-span-5 bg-white p-6 rounded-2xl border border-slate-200 shadow-xs flex flex-col justify-between space-y-4">
          <div>
            <h2 className="text-base font-bold text-slate-900">Today's Attendance Status</h2>
            <p className="text-xs text-slate-500 mt-0.5">
              Server-verified timestamps & cumulative hours ({todayState?.today_sessions?.length || 0} sessions today).
            </p>
          </div>

          <div className="grid grid-cols-2 gap-3 text-xs">
            <div className="p-3.5 rounded-xl bg-slate-50 border border-slate-200">
              <span className="text-slate-500 font-semibold block">Latest Punch-In</span>
              <span className="text-sm font-bold text-slate-900 mt-1 block">
                {activeSession?.punch_in_time
                  ? new Date(activeSession.punch_in_time).toLocaleTimeString()
                  : todayRecord?.punch_in_time
                  ? new Date(todayRecord.punch_in_time).toLocaleTimeString()
                  : '—'}
              </span>
            </div>

            <div className="p-3.5 rounded-xl bg-slate-50 border border-slate-200">
              <span className="text-slate-500 font-semibold block">Latest Punch-Out</span>
              <span className="text-sm font-bold text-slate-900 mt-1 block">
                {isPunchedIn
                  ? 'Active Session'
                  : todayRecord?.punch_out_time
                  ? new Date(todayRecord.punch_out_time).toLocaleTimeString()
                  : '—'}
              </span>
            </div>

            <div className="p-3.5 rounded-xl bg-blue-50/60 border border-blue-200">
              <span className="text-blue-700 font-semibold block">Today's Total Hours</span>
              <span className="text-base font-bold text-blue-900 mt-1 block">
                {todayState?.today_total_hours ?? 0} hrs
              </span>
            </div>

            <div className="p-3.5 rounded-xl bg-emerald-50/60 border border-emerald-200">
              <span className="text-emerald-700 font-semibold block">Cumulative ({todayState?.my_days_present || 0} Days)</span>
              <span className="text-base font-bold text-emerald-900 mt-1 block">
                {todayState?.my_total_hours || 0} hrs
              </span>
            </div>
          </div>
        </div>
      </div>

      {/* Admin & HR Oversight Summary */}
      {isAdminOrHR && adminSummary && (
        <div className="bg-white p-6 rounded-2xl border border-slate-200 shadow-xs space-y-5">
          <div className="grid grid-cols-2 sm:grid-cols-5 gap-3.5">
            <div className="p-4 rounded-xl bg-emerald-50 border border-emerald-200">
              <span className="text-xs font-bold text-emerald-800 uppercase">Present Today</span>
              <p className="text-2xl font-bold text-emerald-900 mt-1">{adminSummary.total_present_today}</p>
            </div>
            <div className="p-4 rounded-xl bg-blue-50 border border-blue-200">
              <span className="text-xs font-bold text-blue-800 uppercase">Active Sessions</span>
              <p className="text-2xl font-bold text-blue-900 mt-1">{adminSummary.currently_punched_in}</p>
            </div>
            <div className="p-4 rounded-xl bg-indigo-50 border border-indigo-200">
              <span className="text-xs font-bold text-indigo-800 uppercase">Completed Today</span>
              <p className="text-2xl font-bold text-indigo-900 mt-1">{adminSummary.completed_shift_today}</p>
            </div>
            <div className="p-4 rounded-xl bg-amber-50 border border-amber-200">
              <span className="text-xs font-bold text-amber-800 uppercase">Not Punched In</span>
              <p className="text-2xl font-bold text-amber-900 mt-1">{adminSummary.not_punched_in_count}</p>
            </div>
            <div className="p-4 rounded-xl bg-rose-50 border border-rose-200">
              <span className="text-xs font-bold text-rose-800 uppercase">Flagged Missing Out</span>
              <p className="text-2xl font-bold text-rose-900 mt-1">{adminSummary.flagged_missing_punch_out_count ?? 0}</p>
            </div>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-xs">
            <div className="p-4 rounded-xl border border-slate-200 bg-slate-50/70 space-y-2">
              <div className="font-bold text-slate-800 flex items-center space-x-1.5">
                <UserX className="w-4 h-4 text-amber-600" />
                <span>Not Punched In Today ({adminSummary.not_punched_in_staff?.length || 0})</span>
              </div>
              {adminSummary.not_punched_in_staff?.length > 0 ? (
                <div className="flex flex-wrap gap-1.5 pt-1 max-h-24 overflow-y-auto">
                  {adminSummary.not_punched_in_staff.map((st) => (
                    <span key={st.id} className="px-2.5 py-1 rounded-lg bg-white border border-slate-200 text-slate-800 font-medium">
                      {st.name} <strong className="text-slate-500">({st.role})</strong>
                    </span>
                  ))}
                </div>
              ) : (
                <p className="text-emerald-700 font-medium">All active staff have punched in today.</p>
              )}
            </div>

            <div className="p-4 rounded-xl border border-slate-200 bg-slate-50/70 space-y-2">
              <div className="font-bold text-slate-800 flex items-center space-x-1.5">
                <Timer className="w-4 h-4 text-blue-600" />
                <span>Open Sessions ({adminSummary.not_punched_out_staff?.length || 0})</span>
              </div>
              {adminSummary.not_punched_out_staff?.length > 0 ? (
                <div className="flex flex-wrap gap-1.5 pt-1 max-h-24 overflow-y-auto">
                  {adminSummary.not_punched_out_staff.map((st) => (
                    <span
                      key={`${st.id}-${st.record_id}`}
                      className={`px-2.5 py-1 rounded-lg border font-medium ${
                        st.is_flagged
                          ? 'bg-rose-50 border-rose-300 text-rose-900'
                          : 'bg-blue-50 border-blue-200 text-blue-900'
                      }`}
                    >
                      {st.name} ({st.role}) • Since {new Date(st.punch_in_time).toLocaleTimeString()}
                    </span>
                  ))}
                </div>
              ) : (
                <p className="text-slate-500">No open sessions awaiting punch-out.</p>
              )}
            </div>
          </div>
        </div>
      )}

      {/* Attendance Report Tabs & Filters */}
      <div className="bg-white rounded-2xl border border-slate-200 shadow-xs overflow-hidden">
        <div className="p-5 border-b border-slate-200 space-y-4">
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
            <div>
              <h2 className="text-base font-bold text-slate-900">
                {activeView === 'DAILY'
                  ? 'Daily Attendance Summary'
                  : activeView === 'MONTHLY'
                  ? 'Monthly Attendance Summary'
                  : 'Attendance Session History'}
              </h2>
              <p className="text-xs text-slate-600">
                Showing {filteredRecords.length} session {filteredRecords.length === 1 ? 'record' : 'records'}
              </p>
            </div>

            {isAdminOrHR && (
              <div className="flex bg-slate-100 p-1 rounded-xl text-xs font-semibold">
                {[
                  { id: 'SESSIONS', label: 'Sessions Log' },
                  { id: 'DAILY', label: 'Daily Summary' },
                  { id: 'MONTHLY', label: 'Monthly Summary' },
                ].map((tab) => (
                  <button
                    key={tab.id}
                    type="button"
                    onClick={() => setActiveView(tab.id)}
                    className={`px-3 py-1.5 rounded-lg transition-all ${
                      activeView === tab.id ? 'bg-white text-slate-900 shadow-xs' : 'text-slate-600 hover:text-slate-900'
                    }`}
                  >
                    {tab.label}
                  </button>
                ))}
              </div>
            )}
          </div>

          <div className="flex flex-wrap items-center gap-2.5">
            {isAdminOrHR && (
              <div className="flex items-center space-x-2 px-3 py-2 rounded-xl border border-slate-300 bg-slate-50">
                <Search className="w-3.5 h-3.5 text-slate-500" />
                <input
                  type="text"
                  value={employeeSearch}
                  onChange={(e) => setEmployeeSearch(e.target.value)}
                  onKeyDown={(e) => e.key === 'Enter' && fetchAttendanceData()}
                  placeholder="Filter by User / ID..."
                  className="text-xs outline-none bg-transparent text-slate-900 w-40"
                />
              </div>
            )}

            <input
              type="date"
              value={dateFrom}
              onChange={(e) => setDateFrom(e.target.value)}
              title="Date From"
              className="px-3 py-2 rounded-xl border border-slate-300 text-xs font-medium text-slate-800 bg-white"
            />
            <span className="text-xs text-slate-400">to</span>
            <input
              type="date"
              value={dateTo}
              onChange={(e) => setDateTo(e.target.value)}
              title="Date To"
              className="px-3 py-2 rounded-xl border border-slate-300 text-xs font-medium text-slate-800 bg-white"
            />

            {isAdminOrHR && (
              <select
                value={roleFilter}
                onChange={(e) => setRoleFilter(e.target.value)}
                className="px-3 py-2 rounded-xl border border-slate-300 text-xs font-semibold text-slate-800 bg-white"
              >
                <option value="ALL">All Roles</option>
                <option value="HR">HR</option>
                <option value="MENTOR">Mentor</option>
                <option value="INTERN">Intern</option>
                <option value="ADMIN">Admin</option>
              </select>
            )}

            <select
              value={statusFilter}
              onChange={(e) => setStatusFilter(e.target.value)}
              className="px-3 py-2 rounded-xl border border-slate-300 text-xs font-semibold text-slate-800 bg-white"
            >
              <option value="ALL">All Statuses</option>
              <option value="Present">Present</option>
              <option value="Late">Late</option>
              <option value="Half Day">Half Day</option>
              <option value="Missed Punch Out">Missed Punch Out</option>
              <option value="Absent">Absent</option>
            </select>

            {(dateFrom || dateTo || employeeSearch || roleFilter !== 'ALL' || statusFilter !== 'ALL') && (
              <button
                type="button"
                onClick={() => {
                  setDateFrom('');
                  setDateTo('');
                  setEmployeeSearch('');
                  setRoleFilter('ALL');
                  setStatusFilter('ALL');
                }}
                className="p-2 rounded-xl border border-slate-300 text-slate-600 hover:bg-slate-100"
                title="Reset Filters"
              >
                <RotateCcw className="w-3.5 h-3.5" />
              </button>
            )}
          </div>
        </div>

        {loading ? (
          <div className="p-12 text-center text-slate-600 text-sm">Loading attendance data...</div>
        ) : activeView === 'DAILY' && isAdminOrHR ? (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="bg-slate-100 text-slate-700 font-bold uppercase border-b border-slate-200">
                <tr>
                  <th className="px-5 py-3.5">Date</th>
                  <th className="px-5 py-3.5">Employee</th>
                  <th className="px-5 py-3.5">Role</th>
                  <th className="px-5 py-3.5">Sessions</th>
                  <th className="px-5 py-3.5">Daily Total Hours</th>
                  <th className="px-5 py-3.5">Flags / Corrections</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-200">
                {(reportData?.daily_summary || []).map((row) => (
                  <tr key={`${row.date}-${row.user_id}`} className="hover:bg-slate-50">
                    <td className="px-5 py-3.5 font-semibold text-slate-900">{row.date}</td>
                    <td className="px-5 py-3.5 font-bold text-slate-900">
                      {row.employee_name} <span className="font-mono text-blue-700 ml-1">{row.employee_code}</span>
                    </td>
                    <td className="px-5 py-3.5">{row.role}</td>
                    <td className="px-5 py-3.5 font-semibold">{row.sessions_count}</td>
                    <td className="px-5 py-3.5 font-bold text-emerald-800">{row.total_hours} hrs</td>
                    <td className="px-5 py-3.5 text-slate-600">
                      {row.flagged_count > 0 && <span className="text-rose-700 font-bold mr-2">{row.flagged_count} flagged</span>}
                      {row.corrected_count > 0 && <span className="text-indigo-700 font-bold">{row.corrected_count} corrected</span>}
                      {row.flagged_count === 0 && row.corrected_count === 0 && '—'}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : activeView === 'MONTHLY' && isAdminOrHR ? (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="bg-slate-100 text-slate-700 font-bold uppercase border-b border-slate-200">
                <tr>
                  <th className="px-5 py-3.5">Month</th>
                  <th className="px-5 py-3.5">Employee</th>
                  <th className="px-5 py-3.5">Role</th>
                  <th className="px-5 py-3.5">Days Present</th>
                  <th className="px-5 py-3.5">Total Sessions</th>
                  <th className="px-5 py-3.5">Monthly Total Hours</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-200">
                {(reportData?.monthly_summary || []).map((row) => (
                  <tr key={`${row.month}-${row.user_id}`} className="hover:bg-slate-50">
                    <td className="px-5 py-3.5 font-semibold text-slate-900">{row.month}</td>
                    <td className="px-5 py-3.5 font-bold text-slate-900">
                      {row.employee_name} <span className="font-mono text-blue-700 ml-1">{row.employee_code}</span>
                    </td>
                    <td className="px-5 py-3.5">{row.role}</td>
                    <td className="px-5 py-3.5 font-semibold">{row.days_present}</td>
                    <td className="px-5 py-3.5">{row.sessions_count}</td>
                    <td className="px-5 py-3.5 font-bold text-emerald-800">{row.total_hours} hrs</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : filteredRecords.length === 0 ? (
          <div className="p-12 text-center text-slate-500 text-sm">
            No attendance records match your selected filters.
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="bg-slate-100 text-slate-700 text-xs font-bold uppercase tracking-wider border-b border-slate-200">
                <tr>
                  <th className="px-5 py-3.5">Employee</th>
                  <th className="px-5 py-3.5">Role</th>
                  <th className="px-5 py-3.5">Date</th>
                  <th className="px-5 py-3.5">Punch-In</th>
                  <th className="px-5 py-3.5">Punch-Out</th>
                  <th className="px-5 py-3.5">Working Hours</th>
                  <th className="px-5 py-3.5">Status</th>
                  {isAdminOrHR && <th className="px-5 py-3.5 text-right">Correction</th>}
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-200">
                {filteredRecords.map((rec) => (
                  <tr key={rec.id} className="hover:bg-slate-50 transition-colors">
                    <td className="px-5 py-4 font-bold text-slate-900">
                      <div>
                        {rec.employee_name}{' '}
                        <span className="font-mono text-[11px] text-blue-700">{rec.employee_code}</span>
                      </div>
                      {rec.notes && (
                        <div className="text-[11px] font-normal text-slate-600 mt-0.5">Note: {rec.notes}</div>
                      )}
                      {rec.is_manually_corrected && (
                        <div className="text-[11px] font-semibold text-indigo-700 mt-0.5">
                          Corrected by {rec.corrected_by_name}: "{rec.correction_reason}"
                        </div>
                      )}
                    </td>
                    <td className="px-5 py-4">
                      <span className="px-2.5 py-0.5 rounded-md font-bold text-[11px] bg-slate-100 text-slate-800 border border-slate-300">
                        {rec.role}
                      </span>
                    </td>
                    <td className="px-5 py-4 font-semibold text-slate-800 whitespace-nowrap">{rec.date}</td>
                    <td className="px-5 py-4 text-slate-800 font-medium whitespace-nowrap">
                      {rec.punch_in_time ? new Date(rec.punch_in_time).toLocaleString() : '—'}
                    </td>
                    <td className="px-5 py-4 text-slate-800 font-medium whitespace-nowrap">
                      {rec.punch_out_time ? (
                        <span>
                          {new Date(rec.punch_out_time).toLocaleString()}
                          {rec.is_overnight && (
                            <span className="ml-1.5 px-1.5 py-0.5 rounded bg-indigo-100 text-indigo-800 text-[10px] font-bold">
                              Overnight
                            </span>
                          )}
                        </span>
                      ) : (
                        <span className="px-2 py-0.5 rounded-full text-[11px] font-bold bg-amber-100 text-amber-900">
                          Active Session
                        </span>
                      )}
                    </td>
                    <td className="px-5 py-4 font-bold text-slate-900 whitespace-nowrap">
                      {rec.working_hours_display || `${rec.total_working_hours || 0} hrs`}
                    </td>
                    <td className="px-5 py-4 whitespace-nowrap">
                      <span
                        className={`px-2.5 py-1 rounded-full text-xs font-bold border ${
                          rec.is_flagged_missing_punch_out || rec.status === 'Missed Punch Out'
                            ? 'bg-rose-100 text-rose-800 border-rose-300'
                            : 'bg-emerald-100 text-emerald-800 border-emerald-300'
                        }`}
                      >
                        {rec.status || 'Present'}
                      </span>
                    </td>
                    {isAdminOrHR && (
                      <td className="px-5 py-4 text-right">
                        <button
                          type="button"
                          onClick={() => openCorrectionModal(rec)}
                          className="inline-flex items-center space-x-1 px-2.5 py-1.5 rounded-lg bg-indigo-50 hover:bg-indigo-100 text-indigo-700 font-semibold text-[11px]"
                        >
                          <Edit3 className="w-3.5 h-3.5" />
                          <span>Correct</span>
                        </button>
                      </td>
                    )}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* HR/Admin Manual Correction Modal */}
      <Modal
        isOpen={!!correctModalRecord}
        onClose={() => setCorrectModalRecord(null)}
        title={`Manual Attendance Correction: ${correctModalRecord?.employee_name}`}
      >
        <form onSubmit={handleSubmitCorrection} className="space-y-4">
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <label className="block text-xs font-bold text-slate-700">
              Punch-In Timestamp
              <input
                type="datetime-local"
                value={correctionForm.punch_in_time}
                onChange={(e) => setCorrectionForm({ ...correctionForm, punch_in_time: e.target.value })}
                className="mt-1 w-full px-3 py-2 rounded-xl border border-slate-300 text-xs"
              />
            </label>
            <label className="block text-xs font-bold text-slate-700">
              Punch-Out Timestamp
              <input
                type="datetime-local"
                value={correctionForm.punch_out_time}
                onChange={(e) => setCorrectionForm({ ...correctionForm, punch_out_time: e.target.value })}
                className="mt-1 w-full px-3 py-2 rounded-xl border border-slate-300 text-xs"
              />
            </label>
          </div>
          <label className="block text-xs font-bold text-slate-700">
            Status
            <select
              value={correctionForm.status}
              onChange={(e) => setCorrectionForm({ ...correctionForm, status: e.target.value })}
              className="mt-1 w-full px-3 py-2 rounded-xl border border-slate-300 text-xs bg-white"
            >
              <option value="Present">Present</option>
              <option value="Late">Late</option>
              <option value="Half Day">Half Day</option>
              <option value="Missed Punch Out">Missed Punch Out</option>
              <option value="Absent">Absent</option>
            </select>
          </label>
          <label className="block text-xs font-bold text-slate-700">
            Mandatory Correction Reason *
            <textarea
              required
              rows={3}
              value={correctionForm.reason}
              onChange={(e) => setCorrectionForm({ ...correctionForm, reason: e.target.value })}
              placeholder="Explain why this attendance timestamp is being manually adjusted (recorded in ActivityLog)."
              className="mt-1 w-full px-3 py-2 rounded-xl border border-slate-300 text-xs"
            />
          </label>
          <div className="flex justify-end space-x-2 pt-2">
            <button
              type="button"
              onClick={() => setCorrectModalRecord(null)}
              className="px-4 py-2 rounded-xl border border-slate-300 text-xs font-semibold text-slate-700"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={savingCorrection}
              className="px-4 py-2 rounded-xl bg-blue-600 hover:bg-blue-700 text-white text-xs font-semibold disabled:opacity-50"
            >
              {savingCorrection ? 'Saving Correction...' : 'Save Audit-Logged Correction'}
            </button>
          </div>
        </form>
      </Modal>
    </div>
  );
};

export default StaffAttendance;
