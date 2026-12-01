import React, { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import api from '../api/client';
import { Fingerprint, LogIn, LogOut, Clock, ArrowRight } from 'lucide-react';

function formatElapsed(startIso, nowMs) {
  if (!startIso) return '00:00:00';
  const startMs = new Date(startIso).getTime();
  if (Number.isNaN(startMs)) return '00:00:00';
  const diffSec = Math.max(0, Math.floor((nowMs - startMs) / 1000));
  const hrs = String(Math.floor(diffSec / 3600)).padStart(2, '0');
  const mins = String(Math.floor((diffSec % 3600) / 60)).padStart(2, '0');
  const secs = String(diffSec % 60).padStart(2, '0');
  return `${hrs}:${mins}:${secs}`;
}

const DashboardAttendanceCard = ({ historyPath = '/attendance', title = 'My Attendance & Live Shift' }) => {
  const [state, setState] = useState(null);
  const [busy, setBusy] = useState(false);
  const [nowMs, setNowMs] = useState(() => Date.now());
  const [error, setError] = useState('');

  const fetchToday = async () => {
    try {
      const res = await api.get('/attendance/today/');
      setState(res.data);
      setError('');
    } catch {
      setState(null);
    }
  };

  useEffect(() => {
    fetchToday();
    const poll = setInterval(fetchToday, 30000);
    return () => clearInterval(poll);
  }, []);

  useEffect(() => {
    if (!state?.is_punched_in) return undefined;
    const tick = setInterval(() => setNowMs(Date.now()), 1000);
    return () => clearInterval(tick);
  }, [state?.is_punched_in]);

  if (!state || state.attendance_enabled_for_role === false) {
    return null;
  }

  const isPunchedIn = Boolean(state.is_punched_in);
  const canStartNew = !isPunchedIn && (state.allow_multiple_sessions_per_day || !state.has_completed_today);

  const handleToggle = async () => {
    setBusy(true);
    setError('');
    try {
      if (isPunchedIn) {
        await api.post('/attendance/punch-out/', {});
      } else {
        await api.post('/attendance/punch-in/', {});
      }
      await fetchToday();
    } catch (err) {
      setError(err.response?.data?.detail || 'Attendance action failed.');
    } finally {
      setBusy(false);
    }
  };

  const statusLabel = isPunchedIn
    ? 'Punched In (Active Shift)'
    : state.has_completed_today
    ? 'Shift Completed Today'
    : 'Not Punched In Yet';

  return (
    <div className="bg-white rounded-2xl border border-[#D7D3E9] shadow-xs p-5 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
      <div className="flex items-center space-x-3.5">
        <div className="w-11 h-11 rounded-xl bg-[#ECEAF7] text-[#4C3D9F] flex items-center justify-center shrink-0">
          <Fingerprint className="w-5 h-5" />
        </div>
        <div>
          <div className="flex flex-wrap items-center gap-2">
            <h2 className="text-sm font-bold text-[#1A1536]">{title}</h2>
            <span
              className={`px-2.5 py-0.5 rounded-full text-xs font-bold ${
                isPunchedIn
                  ? 'bg-[#4C3D9F] text-white'
                  : state.has_completed_today
                  ? 'bg-[#ECEAF7] text-[#3B2E82]'
                  : 'bg-[#F6F5FC] text-[#4A436B] border border-[#D7D3E9]'
              }`}
            >
              {statusLabel}
            </span>
          </div>
          <div className="mt-1 flex flex-wrap items-center gap-3 text-xs text-[#4A436B]">
            <span className="inline-flex items-center space-x-1">
              <Clock className="w-3.5 h-3.5 text-[#4C3D9F]" />
              {isPunchedIn ? (
                <span className="font-mono font-bold text-[#4C3D9F]">
                  Live: {formatElapsed(state.active_session?.punch_in_time, nowMs)}
                </span>
              ) : (
                <span>Today&apos;s Total: <strong>{state.today_total_hours || 0}h</strong></span>
              )}
            </span>
            {state.active_session?.punch_in_time && (
              <span>
                In at:{' '}
                <strong>
                  {new Date(state.active_session.punch_in_time).toLocaleTimeString([], {
                    hour: '2-digit',
                    minute: '2-digit',
                  })}
                </strong>
              </span>
            )}
          </div>
          {error && <p className="text-xs font-semibold text-rose-700 mt-1">{error}</p>}
        </div>
      </div>

      <div className="flex flex-wrap items-center gap-2.5">
        {isPunchedIn ? (
          <button
            type="button"
            onClick={handleToggle}
            disabled={busy}
            className="inline-flex items-center space-x-1.5 px-4 py-2.5 rounded-xl bg-[#2D2266] hover:bg-[#21184F] text-white text-xs font-bold shadow-xs transition-colors disabled:opacity-50"
          >
            <LogOut className="w-4 h-4" />
            <span>{busy ? 'Recording...' : 'Punch Out'}</span>
          </button>
        ) : canStartNew ? (
          <button
            type="button"
            onClick={handleToggle}
            disabled={busy}
            className="inline-flex items-center space-x-1.5 px-4 py-2.5 rounded-xl bg-[#4C3D9F] hover:bg-[#3B2E82] text-white text-xs font-bold shadow-sm shadow-[#4C3D9F]/25 transition-colors disabled:opacity-50"
          >
            <LogIn className="w-4 h-4" />
            <span>{busy ? 'Recording...' : 'Punch In'}</span>
          </button>
        ) : (
          <span className="px-3 py-2 rounded-xl bg-[#ECEAF7] text-[#3B2E82] text-xs font-bold">
            Completed for Today
          </span>
        )}

        <Link
          to={historyPath}
          className="inline-flex items-center space-x-1 px-3.5 py-2.5 rounded-xl border border-[#BAB4DA] bg-[#F6F5FC] hover:bg-[#ECEAF7] text-[#4C3D9F] text-xs font-semibold transition-colors"
        >
          <span>View Attendance</span>
          <ArrowRight className="w-3.5 h-3.5" />
        </Link>
      </div>
    </div>
  );
};

export default DashboardAttendanceCard;
