import React from 'react';

const PALETTE = ['#4C3D9F', '#6558AC', '#877DBF', '#3B2E82', '#9D93CC', '#2D2266', '#BAB4DA'];

export const DonutChart = ({ title, subtitle, data = [], centerLabel = 'Total' }) => {
  const safeData = data.filter((d) => (d.value || 0) > 0);
  const total = data.reduce((sum, d) => sum + (Number(d.value) || 0), 0);
  const radius = 54;
  const circumference = 2 * Math.PI * radius;
  let cumulative = 0;

  return (
    <div className="bg-white p-6 rounded-2xl border border-slate-200 shadow-xs space-y-4">
      <div>
        <h3 className="text-base font-bold text-slate-900">{title}</h3>
        {subtitle && <p className="text-xs text-slate-600 mt-0.5">{subtitle}</p>}
      </div>

      <div className="flex flex-col sm:flex-row items-center gap-6">
        <div className="relative w-36 h-36 shrink-0">
          <svg viewBox="0 0 140 140" className="w-full h-full -rotate-90" role="img" aria-label={title}>
            <circle cx="70" cy="70" r={radius} fill="none" stroke="#E2E8F0" strokeWidth="18" />
            {total > 0 &&
              safeData.map((slice, idx) => {
                const frac = (Number(slice.value) || 0) / total;
                const dash = frac * circumference;
                const offset = -cumulative * circumference;
                cumulative += frac;
                return (
                  <circle
                    key={slice.name}
                    cx="70"
                    cy="70"
                    r={radius}
                    fill="none"
                    stroke={slice.color || PALETTE[idx % PALETTE.length]}
                    strokeWidth="18"
                    strokeDasharray={`${dash} ${circumference}`}
                    strokeDashoffset={offset}
                  />
                );
              })}
          </svg>
          <div className="absolute inset-0 flex flex-col items-center justify-center text-center">
            <span className="text-xl font-bold text-slate-900">{total}</span>
            <span className="text-[11px] font-semibold text-slate-500">{centerLabel}</span>
          </div>
        </div>

        <div className="flex-1 w-full space-y-2">
          {data.length === 0 ? (
            <p className="text-xs text-slate-500">No data recorded yet.</p>
          ) : (
            data.map((item, idx) => {
              const pct = total > 0 ? Math.round(((Number(item.value) || 0) / total) * 100) : 0;
              return (
                <div key={item.name} className="flex items-center justify-between text-xs">
                  <div className="flex items-center space-x-2 min-w-0">
                    <span
                      className="w-2.5 h-2.5 rounded-full shrink-0"
                      style={{ backgroundColor: item.color || PALETTE[idx % PALETTE.length] }}
                    />
                    <span className="font-semibold text-slate-800 truncate">{item.name}</span>
                  </div>
                  <span className="font-bold text-slate-900 ml-2 whitespace-nowrap">
                    {item.value} <span className="text-slate-500 font-normal">({pct}%)</span>
                  </span>
                </div>
              );
            })
          )}
        </div>
      </div>
    </div>
  );
};

export const HorizontalBarChart = ({ title, subtitle, items = [], valueSuffix = '', emptyMessage = 'No records yet.' }) => {
  const maxVal = Math.max(1, ...items.map((i) => Number(i.value) || 0));

  return (
    <div className="bg-white p-6 rounded-2xl border border-slate-200 shadow-xs space-y-4">
      <div>
        <h3 className="text-base font-bold text-slate-900">{title}</h3>
        {subtitle && <p className="text-xs text-slate-600 mt-0.5">{subtitle}</p>}
      </div>

      {items.length === 0 ? (
        <p className="text-xs text-slate-500">{emptyMessage}</p>
      ) : (
        <div className="space-y-3">
          {items.map((item, idx) => {
            const pct = Math.max(4, Math.round(((Number(item.value) || 0) / maxVal) * 100));
            return (
              <div key={item.label} className="space-y-1">
                <div className="flex items-center justify-between text-xs">
                  <span className="font-semibold text-slate-800 truncate">{item.label}</span>
                  <span className="font-bold text-slate-900 ml-2 whitespace-nowrap">
                    {item.value}
                    {valueSuffix}
                    {item.meta ? <span className="text-slate-500 font-normal ml-1">({item.meta})</span> : null}
                  </span>
                </div>
                <div className="w-full h-2.5 bg-slate-100 rounded-full overflow-hidden">
                  <div
                    className="h-full rounded-full transition-all"
                    style={{
                      width: `${item.value > 0 ? pct : 0}%`,
                      backgroundColor: item.color || PALETTE[idx % PALETTE.length],
                    }}
                  />
                </div>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
};

export const AttendanceTodayStrip = ({ attendance, title = "Today's Attendance Summary" }) => {
  if (!attendance) return null;
  const isMentorScoped = typeof attendance.interns_present_today === 'number';

  return (
    <div className="bg-white p-6 rounded-2xl border border-slate-200 shadow-xs space-y-4">
      <div className="flex items-center justify-between">
        <div>
          <h3 className="text-base font-bold text-slate-900">{title}</h3>
          <p className="text-xs text-slate-600 mt-0.5">Date: {attendance.date}</p>
        </div>
      </div>

      {isMentorScoped ? (
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
          <div className="p-3.5 rounded-xl bg-emerald-50 border border-emerald-200">
            <span className="text-[11px] font-bold uppercase text-emerald-800">My Interns Present</span>
            <p className="text-xl font-bold text-emerald-900 mt-1">{attendance.interns_present_today}</p>
          </div>
          <div className="p-3.5 rounded-xl bg-amber-50 border border-amber-200">
            <span className="text-[11px] font-bold uppercase text-amber-800">Not Punched In</span>
            <p className="text-xl font-bold text-amber-900 mt-1">{attendance.interns_not_punched_in}</p>
          </div>
          <div className="p-3.5 rounded-xl bg-slate-50 border border-slate-200">
            <span className="text-[11px] font-bold uppercase text-slate-700">Total Assigned Interns</span>
            <p className="text-xl font-bold text-slate-900 mt-1">{attendance.interns_total}</p>
          </div>
          <div className="p-3.5 rounded-xl bg-blue-50 border border-blue-200">
            <span className="text-[11px] font-bold uppercase text-blue-800">My Own Session</span>
            <p className="text-sm font-bold text-blue-900 mt-2">
              {attendance.mentor_punched_in ? '● Active Shift' : '○ Off Shift'}
            </p>
          </div>
        </div>
      ) : (
        <div className="grid grid-cols-2 sm:grid-cols-5 gap-3">
          <div className="p-3.5 rounded-xl bg-emerald-50 border border-emerald-200">
            <span className="text-[11px] font-bold uppercase text-emerald-800">Present Today</span>
            <p className="text-xl font-bold text-emerald-900 mt-1">{attendance.present_today}</p>
          </div>
          <div className="p-3.5 rounded-xl bg-blue-50 border border-blue-200">
            <span className="text-[11px] font-bold uppercase text-blue-800">Active Sessions</span>
            <p className="text-xl font-bold text-blue-900 mt-1">{attendance.active_sessions}</p>
          </div>
          <div className="p-3.5 rounded-xl bg-indigo-50 border border-indigo-200">
            <span className="text-[11px] font-bold uppercase text-indigo-800">Completed Shift</span>
            <p className="text-xl font-bold text-indigo-900 mt-1">{attendance.completed_today}</p>
          </div>
          <div className="p-3.5 rounded-xl bg-amber-50 border border-amber-200">
            <span className="text-[11px] font-bold uppercase text-amber-800">Not Punched In</span>
            <p className="text-xl font-bold text-amber-900 mt-1">{attendance.not_punched_in_count}</p>
          </div>
          <div className="p-3.5 rounded-xl bg-rose-50 border border-rose-200">
            <span className="text-[11px] font-bold uppercase text-rose-800">Flagged Missing Out</span>
            <p className="text-xl font-bold text-rose-900 mt-1">{attendance.flagged_missing_punch_out}</p>
          </div>
        </div>
      )}
    </div>
  );
};
