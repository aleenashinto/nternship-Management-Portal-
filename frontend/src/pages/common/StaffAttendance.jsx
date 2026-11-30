import React, { useState, useEffect, useMemo } from 'react';
import api from '../../api/client';
import { useAuth } from '../../context/AuthContext';
import { exportAttendanceRecords } from '../../utils/internSpreadsheet';
import {
  Clock, LogIn, LogOut, Calendar, Users, CheckCircle2,
  AlertCircle, Download, FileSpreadsheet, Search, RotateCcw,
  UserCheck, UserX, Timer
} from 'lucide-react';

const StaffAttendance = () => {
  const { user } = useAuth();
  const isAdminOrHR = user?.role === 'ADMIN' || user?.role === 'HR';

  const [todayState, setTodayState] = useState(null);
  const [records, setRecords] = useState([]);
  const [loading, setLoading] = useState(true);
  const [punching, setPunching] = useState(false);
  const [shiftNote, setShiftNote] = useState('');
  const [toast, setToast] = useState(null);
  const [nowTime, setNowTime] = useState(new Date());

  // Filters
  const [dateFilter, setDateFilter] = useState('');
  const [employeeSearch, setEmployeeSearch] = useState('');
  const [roleFilter, setRoleFilter] = useState('ALL');
  const [statusFilter, setStatusFilter] = useState('ALL');

  useEffect(() => {
    const t = setInterval(() => setNowTime(new Date()), 1000);
    return () => clearInterval(t);
  }, []);

  const showToast = (type, text) => {
    setToast({ type, text });
    setTimeout(() => setToast(null), 4500);
  };

  const fetchAttendanceData = async () => {
    try {
      setLoading(true);
      const [todayRes, listRes] = await Promise.all([
        api.get('/attendance/today/'),
        api.get('/attendance/'),
      ]);
      setTodayState(todayRes.data);
      const list = Array.isArray(listRes.data?.results ?? listRes.data)
        ? listRes.data?.results ?? listRes.data
        : [];
      setRecords(list);
    } catch (e) {
      console.error(e);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchAttendanceData();
  }, []);

  const handlePunchIn = async () => {
    setPunching(true);
    try {
      await api.post('/attendance/punch-in/', { notes: shiftNote });
      setShiftNote('');
      showToast('success', 'Punch-In recorded successfully! Your working hours timer is now active.');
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
        `Punch-Out recorded! Total working hours: ${res.data?.working_hours_display || `${res.data?.total_working_hours} hrs`}.`
      );
      await fetchAttendanceData();
    } catch (err) {
      showToast('error', err.response?.data?.detail || 'Could not record Punch-Out.');
    } finally {
      setPunching(false);
    }
  };

  const filteredRecords = useMemo(() => {
    return records.filter((r) => {
      if (dateFilter && r.date !== dateFilter) return false;
      if (roleFilter !== 'ALL' && (r.role || '').toUpperCase() !== roleFilter) return false;
      if (statusFilter !== 'ALL' && (r.status || '').toLowerCase() !== statusFilter.toLowerCase()) return false;
      const q = employeeSearch.trim().toLowerCase();
      if (q) {
        const match =
          (r.employee_name || '').toLowerCase().includes(q) ||
          (r.employee_code || '').toLowerCase().includes(q) ||
          (r.role || '').toLowerCase().includes(q);
        if (!match) return false;
      }
      return true;
    });
  }, [records, dateFilter, roleFilter, statusFilter, employeeSearch]);

  const activeSession = todayState?.active_session;
  const todayRecord = todayState?.today_record;
  const isPunchedIn = Boolean(todayState?.is_punched_in);
  const hasCompletedToday = Boolean(todayState?.has_completed_today);
  const adminSummary = todayState?.admin_summary;

  return (
    <div className="space-y-6">
      {/* Top Header */}
      <div className="bg-white p-6 rounded-2xl border border-slate-200 shadow-xs flex flex-col lg:flex-row lg:items-center lg:justify-between gap-4">
        <div>
          <div className="flex items-center space-x-2">
            <span className="px-2.5 py-0.5 text-xs font-bold uppercase tracking-wider rounded-full bg-blue-50 text-blue-700 border border-blue-200">
              Staff Attendance & Time Tracking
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
                ? '● Active Punch-In Session'
                : hasCompletedToday
                ? '✓ Shift Completed Today'
                : '○ Not Punched In Today'}
            </span>
          </div>
          <h1 className="text-xl font-bold text-slate-900 mt-1">
            {isAdminOrHR ? 'Staff Attendance Management & My Punch Clock' : 'My Attendance & Working Hours'}
          </h1>
          <p className="text-sm text-slate-600 mt-0.5">
            Record daily punch-in and punch-out timestamps, track total working hours, and audit attendance history.
          </p>
        </div>

        {isAdminOrHR && (
          <div className="flex flex-wrap items-center gap-2.5">
            <button
              type="button"
              onClick={() => exportAttendanceRecords(filteredRecords, 'csv')}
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
              <span>Export Excel (.xlsx)</span>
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

      {/* Punch-In / Punch-Out Console & Personal Summary */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        {/* Punch Clock Action Card */}
        <div className="lg:col-span-7 bg-white p-6 rounded-2xl border border-slate-200 shadow-xs space-y-5">
          <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3 pb-4 border-b border-slate-100">
            <div>
              <span className="text-xs font-bold uppercase tracking-wider text-slate-500">
                Live Server Clock ({nowTime.toLocaleDateString()})
              </span>
              <div className="text-2xl font-bold font-mono text-slate-900 mt-0.5">
                {nowTime.toLocaleTimeString()}
              </div>
            </div>
            <div className="text-left sm:text-right">
              <span className="text-xs font-semibold text-slate-500 block">Logged in as</span>
              <span className="text-sm font-bold text-slate-900">
                {user?.full_name || user?.username} ({user?.role})
              </span>
            </div>
          </div>

          <div className="space-y-3">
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
              disabled={punching || isPunchedIn || hasCompletedToday}
              className="py-3.5 px-5 rounded-xl font-bold text-sm text-white bg-emerald-600 hover:bg-emerald-700 disabled:bg-slate-200 disabled:text-slate-500 shadow-sm flex items-center justify-center space-x-2 transition-all"
            >
              <LogIn className="w-4 h-4" />
              <span>
                {isPunchedIn
                  ? 'Currently Punched In'
                  : hasCompletedToday
                  ? 'Today Punch-In Completed'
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
        </div>

        {/* Today's Session & Cumulative Working Hours */}
        <div className="lg:col-span-5 bg-white p-6 rounded-2xl border border-slate-200 shadow-xs flex flex-col justify-between space-y-4">
          <div>
            <h2 className="text-base font-bold text-slate-900">Today's Attendance Status</h2>
            <p className="text-xs text-slate-500 mt-0.5">
              Real-time summary of your punch timestamps and calculated working hours.
            </p>
          </div>

          <div className="grid grid-cols-2 gap-3 text-xs">
            <div className="p-3.5 rounded-xl bg-slate-50 border border-slate-200">
              <span className="text-slate-500 font-semibold block">Punch-In Time</span>
              <span className="text-sm font-bold text-slate-900 mt-1 block">
                {todayRecord?.punch_in_time
                  ? new Date(todayRecord.punch_in_time).toLocaleTimeString()
                  : activeSession?.punch_in_time
                  ? new Date(activeSession.punch_in_time).toLocaleTimeString()
                  : '— Not Punched In —'}
              </span>
            </div>

            <div className="p-3.5 rounded-xl bg-slate-50 border border-slate-200">
              <span className="text-slate-500 font-semibold block">Punch-Out Time</span>
              <span className="text-sm font-bold text-slate-900 mt-1 block">
                {todayRecord?.punch_out_time
                  ? new Date(todayRecord.punch_out_time).toLocaleTimeString()
                  : isPunchedIn
                  ? 'Active Session'
                  : '—'}
              </span>
            </div>

            <div className="p-3.5 rounded-xl bg-blue-50/60 border border-blue-200">
              <span className="text-blue-700 font-semibold block">Today's Working Hours</span>
              <span className="text-base font-bold text-blue-900 mt-1 block">
                {todayRecord?.working_hours_display || (isPunchedIn ? 'In Progress' : '0h 0m')}
              </span>
            </div>

            <div className="p-3.5 rounded-xl bg-emerald-50/60 border border-emerald-200">
              <span className="text-emerald-700 font-semibold block">Cumulative Hours ({todayState?.my_days_present || 0} Days)</span>
              <span className="text-base font-bold text-emerald-900 mt-1 block">
                {todayState?.my_total_hours || 0} hrs
              </span>
            </div>
          </div>
        </div>
      </div>

      {/* Admin & HR Daily Oversight & Missing Punch Identification */}
      {isAdminOrHR && adminSummary && (
        <div className="bg-white p-6 rounded-2xl border border-slate-200 shadow-xs space-y-5">
          <div>
            <h2 className="text-base font-bold text-slate-900">
              Organization Attendance Summary & Missing Punch Monitor
            </h2>
            <p className="text-xs text-slate-600">
              Monitor staff who are currently punched in or have not yet punched in today.
            </p>
          </div>

          <div className="grid grid-cols-2 sm:grid-cols-4 gap-3.5">
            <div className="p-4 rounded-xl bg-emerald-50 border border-emerald-200">
              <span className="text-xs font-bold text-emerald-800 uppercase">Present Today</span>
              <p className="text-2xl font-bold text-emerald-900 mt-1">
                {adminSummary.total_present_today}
              </p>
            </div>
            <div className="p-4 rounded-xl bg-blue-50 border border-blue-200">
              <span className="text-xs font-bold text-blue-800 uppercase">Currently Punched In</span>
              <p className="text-2xl font-bold text-blue-900 mt-1">
                {adminSummary.currently_punched_in}
              </p>
            </div>
            <div className="p-4 rounded-xl bg-indigo-50 border border-indigo-200">
              <span className="text-xs font-bold text-indigo-800 uppercase">Completed Shift</span>
              <p className="text-2xl font-bold text-indigo-900 mt-1">
                {adminSummary.completed_shift_today}
              </p>
            </div>
            <div className="p-4 rounded-xl bg-amber-50 border border-amber-200">
              <span className="text-xs font-bold text-amber-800 uppercase">Not Punched In Today</span>
              <p className="text-2xl font-bold text-amber-900 mt-1">
                {adminSummary.not_punched_in_count}
              </p>
            </div>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-xs">
            {/* Staff Not Punched In Today */}
            <div className="p-4 rounded-xl border border-slate-200 bg-slate-50/70 space-y-2">
              <div className="font-bold text-slate-800 flex items-center space-x-1.5">
                <UserX className="w-4 h-4 text-amber-600" />
                <span>Employees Not Punched In Today ({adminSummary.not_punched_in_staff?.length || 0})</span>
              </div>
              {adminSummary.not_punched_in_staff?.length > 0 ? (
                <div className="flex flex-wrap gap-1.5 pt-1 max-h-28 overflow-y-auto">
                  {adminSummary.not_punched_in_staff.map((st) => (
                    <span
                      key={st.id}
                      className="px-2.5 py-1 rounded-lg bg-white border border-slate-200 text-slate-800 font-medium"
                    >
                      {st.name} <strong className="text-slate-500">({st.role})</strong>
                    </span>
                  ))}
                </div>
              ) : (
                <p className="text-emerald-700 font-medium">All active staff have punched in today.</p>
              )}
            </div>

            {/* Staff Not Punched Out Yet */}
            <div className="p-4 rounded-xl border border-slate-200 bg-slate-50/70 space-y-2">
              <div className="font-bold text-slate-800 flex items-center space-x-1.5">
                <Timer className="w-4 h-4 text-blue-600" />
                <span>Active Sessions Awaiting Punch-Out ({adminSummary.not_punched_out_staff?.length || 0})</span>
              </div>
              {adminSummary.not_punched_out_staff?.length > 0 ? (
                <div className="flex flex-wrap gap-1.5 pt-1 max-h-28 overflow-y-auto">
                  {adminSummary.not_punched_out_staff.map((st) => (
                    <span
                      key={st.id}
                      className="px-2.5 py-1 rounded-lg bg-blue-50 border border-blue-200 text-blue-900 font-medium"
                    >
                      {st.name} ({st.role}) • Since {new Date(st.punch_in_time).toLocaleTimeString()}
                    </span>
                  ))}
                </div>
              ) : (
                <p className="text-slate-500">No open punch-in sessions awaiting punch-out.</p>
              )}
            </div>
          </div>
        </div>
      )}

      {/* Attendance History Filters & Table */}
      <div className="bg-white rounded-2xl border border-slate-200 shadow-xs overflow-hidden">
        <div className="p-5 border-b border-slate-200 flex flex-col lg:flex-row lg:items-center lg:justify-between gap-3">
          <div>
            <h2 className="text-base font-bold text-slate-900">Attendance History Log</h2>
            <p className="text-xs text-slate-600">
              Showing {filteredRecords.length} attendance {filteredRecords.length === 1 ? 'record' : 'records'}
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-2.5">
            {isAdminOrHR && (
              <div className="flex items-center space-x-2 px-3 py-2 rounded-xl border border-slate-300 bg-slate-50">
                <Search className="w-3.5 h-3.5 text-slate-500" />
                <input
                  type="text"
                  value={employeeSearch}
                  onChange={(e) => setEmployeeSearch(e.target.value)}
                  placeholder="Filter by Employee Name or ID..."
                  className="text-xs outline-none bg-transparent text-slate-900 w-44"
                />
              </div>
            )}

            <input
              type="date"
              value={dateFilter}
              onChange={(e) => setDateFilter(e.target.value)}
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
              <option value="Absent">Absent</option>
            </select>

            {(dateFilter || employeeSearch || roleFilter !== 'ALL' || statusFilter !== 'ALL') && (
              <button
                type="button"
                onClick={() => {
                  setDateFilter('');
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
          <div className="p-12 text-center text-slate-600 text-sm">Loading attendance records...</div>
        ) : filteredRecords.length === 0 ? (
          <div className="p-12 text-center text-slate-500 text-sm">
            No attendance records match your selected filters.
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="bg-slate-100 text-slate-700 text-xs font-bold uppercase tracking-wider border-b border-slate-200">
                <tr>
                  <th className="px-5 py-3.5">Employee Name</th>
                  <th className="px-5 py-3.5">Employee ID</th>
                  <th className="px-5 py-3.5">Role</th>
                  <th className="px-5 py-3.5">Date</th>
                  <th className="px-5 py-3.5">Punch-In Time</th>
                  <th className="px-5 py-3.5">Punch-Out Time</th>
                  <th className="px-5 py-3.5">Total Working Hours</th>
                  <th className="px-5 py-3.5">Attendance Status</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-200">
                {filteredRecords.map((rec) => (
                  <tr key={rec.id} className="hover:bg-slate-50 transition-colors">
                    <td className="px-5 py-4 font-bold text-slate-900">
                      <div>{rec.employee_name}</div>
                      {rec.notes && (
                        <div className="text-[11px] font-normal text-slate-600 mt-0.5">
                          Note: {rec.notes}
                        </div>
                      )}
                    </td>
                    <td className="px-5 py-4 font-mono font-bold text-blue-700">
                      {rec.employee_code || `EMP-${rec.user}`}
                    </td>
                    <td className="px-5 py-4">
                      <span className="px-2.5 py-0.5 rounded-md font-bold text-[11px] bg-slate-100 text-slate-800 border border-slate-300">
                        {rec.role}
                      </span>
                    </td>
                    <td className="px-5 py-4 font-semibold text-slate-800 whitespace-nowrap">
                      {rec.date}
                    </td>
                    <td className="px-5 py-4 text-slate-800 font-medium whitespace-nowrap">
                      {rec.punch_in_time ? new Date(rec.punch_in_time).toLocaleTimeString() : '—'}
                    </td>
                    <td className="px-5 py-4 text-slate-800 font-medium whitespace-nowrap">
                      {rec.punch_out_time ? (
                        new Date(rec.punch_out_time).toLocaleTimeString()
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
                      <span className="px-2.5 py-1 rounded-full text-xs font-bold bg-emerald-100 text-emerald-800 border border-emerald-300">
                        {rec.status || 'Present'}
                      </span>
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
};

export default StaffAttendance;
