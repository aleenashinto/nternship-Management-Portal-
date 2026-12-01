import React, { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import api from '../../api/client';
import DashboardAttendanceCard from '../../components/DashboardAttendanceCard';
import { downloadCertificatePdf } from '../../utils/certificatePdf';
import {
  GraduationCap, UserCheck, FolderKanban, CheckCircle2,
  Clock, Award, Calendar, ExternalLink, Download, FileText
} from 'lucide-react';

const InternDashboard = () => {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);

  const fetchProfile = async () => {
    try {
      setLoading(true);
      const res = await api.get('/intern/profile/');
      setData(res.data);
    } catch (e) {
      console.error(e);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchProfile();
  }, []);

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="w-8 h-8 border-4 border-[#4C3D9F] border-t-transparent rounded-full animate-spin"></div>
      </div>
    );
  }

  const { user, summary, assignments, presentations, certificate, periods, mentor_notes, internship_overview } = data || {};
  const internPeriods = Array.isArray(periods) && periods.length > 0
    ? periods
    : (Array.isArray(user?.internship_periods) ? user.internship_periods : []);
  const datedNotes = Array.isArray(mentor_notes) ? mentor_notes : [];

  return (
    <div className="space-y-8">
      {/* Top Profile Card */}
      <div className="bg-white p-6 sm:p-8 rounded-3xl border border-[#D7D3E9] shadow-xs flex flex-col md:flex-row md:items-center md:justify-between gap-6">
        <div className="flex items-start sm:items-center space-x-4">
          <div className="w-16 h-16 rounded-2xl bg-gradient-to-tr from-[#4C3D9F] to-[#6558AC] text-white flex items-center justify-center text-2xl font-bold shadow-md shadow-[#4C3D9F]/25">
            {user?.first_name ? user.first_name[0] : user?.username[0].toUpperCase()}
          </div>
          <div>
            <div className="flex items-center space-x-2">
              <h1 className="text-2xl font-bold text-[#1A1536]">{user?.full_name || user?.username}</h1>
              <span className="px-2.5 py-0.5 rounded-full text-xs font-bold bg-[#ECEAF7] text-[#3B2E82] border border-[#BAB4DA]">
                Intern
              </span>
            </div>
            <p className="text-xs text-slate-600 mt-1 flex flex-wrap items-center gap-2">
              <span>{user?.email}</span>
              <span>•</span>
              <span className="font-semibold text-slate-800">
                Department: {user?.department || 'Data Analytics'}
              </span>
              <span>•</span>
              <span className="font-semibold text-blue-700">
                Source: {user?.source || 'BEAT'}
              </span>
              <span>•</span>
              <span className="font-semibold text-emerald-700">
                Duration: {user?.duration || user?.internship_duration || '4 Months'}
              </span>
            </p>
            {user?.address && (
              <p className="text-xs text-gray-400 mt-0.5">{user?.address}</p>
            )}
          </div>
        </div>

        {/* Mentor Card */}
        <div className="bg-slate-50 p-4 rounded-2xl border border-slate-100 min-w-[240px]">
          <span className="text-[11px] font-bold text-gray-400 uppercase tracking-wider block mb-1">
            Assigned Mentor
          </span>
          {user?.assigned_mentor_name ? (
            <div className="flex items-center space-x-2.5">
              <div className="p-2 rounded-xl bg-emerald-100 text-emerald-700">
                <UserCheck className="w-4 h-4" />
              </div>
              <div>
                <div className="text-sm font-bold text-gray-900">{user.assigned_mentor_name}</div>
                <div className="text-[11px] text-emerald-600 font-medium">Lead Mentor</div>
              </div>
            </div>
          ) : (
            <div className="text-xs text-amber-600 font-medium">
              Awaiting mentor assignment by HR
            </div>
          )}
        </div>
      </div>

      {/* Progress & Stats Cards */}
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
        <div className="bg-white p-5 rounded-2xl border border-gray-100 shadow-xs">
          <span className="text-xs font-semibold text-gray-500 uppercase">Assigned Projects</span>
          <div className="mt-2 text-2xl font-bold text-gray-900">{summary?.total_assigned || 0}</div>
        </div>

        <div className="bg-white p-5 rounded-2xl border border-gray-100 shadow-xs">
          <span className="text-xs font-semibold text-gray-500 uppercase">Completed</span>
          <div className="mt-2 text-2xl font-bold text-emerald-600">{summary?.completed || 0}</div>
        </div>

        <div className="bg-white p-5 rounded-2xl border border-gray-100 shadow-xs">
          <span className="text-xs font-semibold text-gray-500 uppercase">Average Score</span>
          <div className="mt-2 text-2xl font-bold text-blue-600">
            {summary?.average_score !== null ? `${summary?.average_score}/100` : 'N/A'}
          </div>
        </div>

        <div className="bg-white p-5 rounded-2xl border border-gray-100 shadow-xs">
          <span className="text-xs font-semibold text-gray-500 uppercase">Milestone Progress</span>
          <div className="mt-2 text-2xl font-bold text-purple-600">
            {summary?.completion_percentage || 0}%
          </div>
        </div>
      </div>

      {/* INT-15: Overall Internship Status (Distinct from Project Completion) */}
      <div className="bg-white p-5 rounded-2xl border border-[#D7D3E9] shadow-xs flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <div className="flex flex-wrap items-center gap-2">
            <span className="text-xs font-bold uppercase tracking-wider text-[#4A436B]">
              Overall Internship Status
            </span>
            <span className="px-2.5 py-0.5 rounded-full text-xs font-bold bg-[#ECEAF7] text-[#3B2E82] border border-[#BAB4DA]">
              {internship_overview?.overall_status || 'Ongoing'}
            </span>
          </div>
          <p className="text-xs text-[#4A436B] mt-1">
            Internship completion is evaluated independently of individual project completion and is signed off by your Mentor.
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-4 text-xs text-[#261F47]">
          <div>
            <span className="text-[#4A436B] block">Start Date</span>
            <strong>{internship_overview?.start_date || user?.start_date || user?.joining_date || '—'}</strong>
          </div>
          <div>
            <span className="text-[#4A436B] block">End Date</span>
            <strong>{internship_overview?.end_date || user?.end_date || '—'}</strong>
          </div>
          {internship_overview?.completion_date && (
            <div>
              <span className="text-[#4A436B] block">Completed On</span>
              <strong className="text-[#4C3D9F]">{internship_overview.completion_date}</strong>
            </div>
          )}
        </div>
      </div>

      {/* INT-21: Intern Dashboard Punch In / Out Widget */}
      <DashboardAttendanceCard
        historyPath="/intern/attendance"
        title="My Attendance — Punch In / Out"
      />

      {/* Certificate Status Banner */}
      <div className="bg-gradient-to-r from-[#4C3D9F] via-[#3B2E82] to-[#21184F] text-white rounded-3xl p-6 sm:p-8 relative overflow-hidden shadow-lg shadow-[#4C3D9F]/25">
        <div className="relative z-10 flex flex-col md:flex-row md:items-center md:justify-between gap-6">
          <div className="max-w-xl">
            <div className="inline-flex items-center space-x-1.5 px-3 py-1 rounded-full text-xs font-semibold bg-white/15 text-[#ECEAF7] backdrop-blur-md mb-3 border border-white/20">
              <Award className="w-3.5 h-3.5" />
              <span>Internship Completion Credential</span>
            </div>
            <h2 className="text-xl sm:text-2xl font-bold text-white">Official Completion Certificate</h2>
            <p className="text-[#ECEAF7] text-xs sm:text-sm mt-1.5 leading-relaxed">
              Upon fulfilling project assignments and mentor evaluations, request your certified completion document generated and approved by HR.
            </p>
          </div>

          <div>
            {certificate?.status === 'APPROVED' ? (
              <button
                type="button"
                onClick={() => downloadCertificatePdf(certificate)}
                className="inline-flex items-center space-x-2 px-5 py-3 rounded-2xl bg-white hover:bg-[#ECEAF7] text-[#4C3D9F] font-bold text-sm shadow-lg transition-all cursor-pointer"
              >
                <Download className="w-4 h-4" />
                <span>Download Official Certificate (PDF)</span>
              </button>
            ) : certificate?.status === 'PENDING' ? (
              <div className="px-5 py-3 rounded-2xl bg-white/15 border border-white/25 text-white text-xs font-semibold">
                Certificate request submitted • Awaiting HR Manager approval
              </div>
            ) : (
              <Link
                to="/intern/certificate"
                className="inline-flex items-center space-x-2 px-5 py-3 rounded-2xl bg-white text-[#4C3D9F] hover:bg-[#ECEAF7] font-bold text-sm shadow-lg transition-all"
              >
                <Award className="w-4 h-4 text-[#4C3D9F]" />
                <span>Request Certificate</span>
              </Link>
            )}
          </div>
        </div>
      </div>

      {/* Active Projects Preview */}
      <div className="bg-white rounded-2xl border border-gray-100 shadow-xs p-6">
        <div className="flex items-center justify-between mb-4">
          <h3 className="font-bold text-gray-900 text-base flex items-center space-x-2">
            <FolderKanban className="w-4 h-4 text-blue-600" />
            <span>Assigned Projects & Current Status</span>
          </h3>
          <Link to="/intern/projects" className="text-xs font-semibold text-blue-600 hover:underline">
            View All Projects
          </Link>
        </div>

        <div className="space-y-3">
          {(!assignments || assignments.length === 0) ? (
            <p className="text-xs text-gray-400 text-center py-6">No projects assigned yet.</p>
          ) : (
            assignments.map((a) => (
              <div
                key={a.id}
                className="p-4 rounded-xl border border-gray-100 flex items-center justify-between hover:bg-slate-50/50 transition-colors"
              >
                <div>
                  <div className="font-semibold text-gray-900 text-sm">{a.project_title}</div>
                  <div className="text-xs text-gray-500 mt-0.5">
                    Assigned: {a.assigned_date} • Due: {a.due_date}
                  </div>
                </div>

                <div className="flex items-center space-x-3">
                  {a.score !== null && (
                    <span className="text-xs font-bold text-emerald-700 bg-emerald-50 px-2.5 py-1 rounded-lg">
                      Score: {a.score}/100
                    </span>
                  )}
                  <span className={`px-2.5 py-0.5 rounded-full text-xs font-semibold ${
                    a.status === 'COMPLETED' ? 'bg-emerald-50 text-emerald-700' :
                    a.status === 'SUBMITTED' ? 'bg-indigo-50 text-indigo-700' :
                    a.status === 'OVERDUE' ? 'bg-rose-50 text-rose-700' :
                    'bg-blue-50 text-blue-700'
                  }`}>
                    {a.status}
                  </span>
                </div>
              </div>
            ))
          )}
        </div>
      </div>

      {/* Allocated Internship Periods (4×1M for BEAT Data Analytics) */}
      {internPeriods.length > 0 && (
        <div className="bg-white rounded-2xl border border-gray-100 shadow-xs p-6">
          <div className="flex items-center justify-between mb-4">
            <h3 className="font-bold text-gray-900 text-base flex items-center space-x-2">
              <Calendar className="w-4 h-4 text-indigo-600" />
              <span>Allocated Internship Periods ({internPeriods.length})</span>
            </h3>
            <Link to="/intern/periods" className="text-xs font-semibold text-blue-600 hover:underline">
              View Period Details
            </Link>
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
            {internPeriods.map((prd) => (
              <div
                key={prd.id || prd.period_number}
                className="p-4 rounded-xl border border-slate-200 bg-slate-50/70 space-y-1.5"
              >
                <div className="flex items-center justify-between">
                  <span className="text-xs font-bold text-slate-900">
                    {prd.period_title || prd.period_name || `Internship ${prd.period_number}`}
                  </span>
                  <span
                    className={`px-2 py-0.5 rounded-full text-[11px] font-bold ${
                      prd.status === 'Completed'
                        ? 'bg-emerald-100 text-emerald-800'
                        : prd.status === 'Ongoing'
                        ? 'bg-blue-100 text-blue-800'
                        : 'bg-slate-200 text-slate-800'
                    }`}
                  >
                    {prd.status}
                  </span>
                </div>
                <div className="text-xs text-slate-700 font-medium">
                  {prd.start_date} → {prd.end_date} ({prd.duration})
                </div>
                {prd.assigned_project_title && (
                  <div className="text-[11px] text-blue-700 font-semibold truncate">
                    Project: {prd.assigned_project_title}
                  </div>
                )}
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Dated Mentor Notes (Rule 6) */}
      <div className="bg-white rounded-2xl border border-gray-100 shadow-xs p-6">
        <h3 className="font-bold text-gray-900 text-base flex items-center space-x-2 mb-4">
          <FileText className="w-4 h-4 text-emerald-600" />
          <span>Dated Mentor Observations & Remarks</span>
        </h3>
        {datedNotes.length === 0 ? (
          <p className="text-xs text-gray-500">No mentor observations recorded yet.</p>
        ) : (
          <div className="space-y-2.5">
            {datedNotes.map((n) => (
              <div key={n.id} className="p-3.5 rounded-xl bg-slate-50 border border-slate-200 text-xs">
                <div className="flex items-center justify-between text-slate-600 font-semibold mb-1">
                  <span className="text-slate-900 font-bold">{n.mentor_name || 'Assigned Mentor'}</span>
                  <span>{n.note_date || new Date(n.created_at).toLocaleDateString()}</span>
                </div>
                <p className="text-slate-800">{n.content}</p>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
};

export default InternDashboard;
