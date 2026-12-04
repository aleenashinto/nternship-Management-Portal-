import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import api from '../api/client';
import { LogIn, LogOut, Clock } from 'lucide-react';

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

const AttendanceHeaderWidget = () => {
  const [state, setState] = useState(null);
  const [busy, setBusy] = useState(false);
  const [nowMs, setNowMs] = useState(() => Date.now());
  const navigate = useNavigate();

  const fetchToday = async () => {
    try {
      const res = await api.get('/attendance/today/');
      setState(res.data);
    } catch {
      // silent in header if offline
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
    try {
      if (isPunchedIn) {
        await api.post('/attendance/punch-out/', {});
      } else {
        await api.post('/attendance/punch-in/', {});
      }
      await fetchToday();
    } catch (err) {
      alert(err.response?.data?.detail || 'Attendance action failed.');
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="hidden md:flex items-center gap-2.5 px-3 py-1.5 rounded-xl bg-[#F6F5FC] border border-[#D7D3E9]">
      <button
        type="button"
        onClick={() => navigate('/attendance')}
        className="flex items-center gap-2 text-[13.5px] font-semibold text-[#1A1536] hover:text-[#4C3D9F] whitespace-nowrap"
        title="Open Attendance History"
      >
        <Clock className={`w-4 h-4 ${isPunchedIn ? 'text-[#4C3D9F] animate-pulse' : 'text-[#6558AC]'}`} />
        {isPunchedIn ? (
          <span className="font-mono font-bold text-[#4C3D9F]">
            {formatElapsed(state.active_session?.punch_in_time, nowMs)}
          </span>
        ) : (
          <span>{state.today_total_hours ? `${state.today_total_hours}h today` : 'Off Shift'}</span>
        )}
      </button>

      {isPunchedIn ? (
        <button
          type="button"
          onClick={handleToggle}
          disabled={busy}
          className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-[#2D2266] hover:bg-[#21184F] text-white text-xs font-bold transition-colors disabled:opacity-50 whitespace-nowrap"
        >
          <LogOut className="w-3.5 h-3.5" />
          <span>{busy ? '...' : 'Punch Out'}</span>
        </button>
      ) : canStartNew ? (
        <button
          type="button"
          onClick={handleToggle}
          disabled={busy}
          className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-[#4C3D9F] hover:bg-[#3B2E82] text-white text-xs font-bold transition-colors disabled:opacity-50 whitespace-nowrap"
        >
          <LogIn className="w-3.5 h-3.5" />
          <span>{busy ? '...' : 'Punch In'}</span>
        </button>
      ) : (
        <span className="text-xs font-bold text-[#3B2E82] bg-[#ECEAF7] px-2 py-0.5 rounded-md">Done</span>
      )}
    </div>
  );
};

export default AttendanceHeaderWidget;
