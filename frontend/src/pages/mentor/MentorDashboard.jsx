import React, { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import api from '../../api/client';
import DashboardAttendanceCard from '../../components/DashboardAttendanceCard';
import { DonutChart, HorizontalBarChart, AttendanceTodayStrip } from '../../components/DashboardCharts';
import {
  Users, FolderKanban, CheckCircle2, Clock, AlertTriangle,
  FileCheck2, Calendar, ArrowRight, PlusCircle, CheckSquare
} from 'lucide-react';

const MentorDashboard = () => {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);

  const fetchDashboard = async () => {
    try {
      setLoading(true);
      const res = await api.get('/mentor/dashboard/');
      setData(res.data);
    } catch (e) {
      console.error(e);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchDashboard();
  }, []);

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="w-8 h-8 border-4 border-[#4C3D9F] border-t-transparent rounded-full animate-spin"></div>
      </div>
    );
  }

  const kpis = data?.kpis || {};

  return (
    <div className="space-y-8">
      {/* Welcome banner */}
      <div className="bg-white p-6 rounded-2xl border border-[#D7D3E9] shadow-xs flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-[#1A1536] tracking-tight">Mentor & Team Lead Dashboard</h1>
          <p className="text-sm text-[#4A436B] mt-1">
            Scoped to your assigned interns, project assignments, submissions evaluation, and scheduled reviews.
          </p>
        </div>
        <div className="flex items-center space-x-3">
          <Link
            to="/mentor/projects"
            className="inline-flex items-center space-x-2 px-4 py-2.5 rounded-xl text-sm font-semibold text-[#4C3D9F] bg-[#ECEAF7] hover:bg-[#D7D3E9] border border-[#BAB4DA] transition-colors"
          >
            <FolderKanban className="w-4 h-4" />
            <span>Create Project</span>
          </Link>
          <Link
            to="/mentor/assignments"
            className="inline-flex items-center space-x-2 px-4 py-2.5 rounded-xl text-sm font-semibold text-white bg-[#4C3D9F] hover:bg-[#3B2E82] transition-colors shadow-sm shadow-[#4C3D9F]/25"
          >
            <PlusCircle className="w-4 h-4" />
            <span>Assign Project</span>
          </Link>
        </div>
      </div>

      {/* KPIs Grid (Section 3.2 requirements) */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-4">
        {/* Total Assigned Interns */}
        <div className="bg-white p-5 rounded-2xl border border-gray-100 shadow-xs">
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold text-gray-500 uppercase">Assigned Interns</span>
            <div className="p-2.5 bg-emerald-50 text-emerald-600 rounded-xl">
              <Users className="w-5 h-5" />
            </div>
          </div>
          <div className="mt-3 flex items-baseline justify-between">
            <span className="text-2xl font-bold text-gray-900">{kpis.total_assigned_interns}</span>
            <Link to="/mentor/interns" className="text-xs text-emerald-600 hover:text-emerald-700 font-medium flex items-center">
              View roster <ArrowRight className="w-3 h-3 ml-0.5" />
            </Link>
          </div>
        </div>

        {/* Active Interns */}
        <div className="bg-white p-5 rounded-2xl border border-gray-100 shadow-xs">
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold text-gray-500 uppercase">Active Interns</span>
            <div className="p-2.5 bg-blue-50 text-blue-600 rounded-xl">
              <CheckSquare className="w-5 h-5" />
            </div>
          </div>
          <div className="mt-3 flex items-baseline justify-between">
            <span className="text-2xl font-bold text-gray-900">{kpis.active_interns}</span>
            <span className="text-xs text-emerald-600 bg-emerald-50 px-2 py-0.5 rounded-full font-medium">
              100% active
            </span>
          </div>
        </div>

        {/* Total Projects Assigned */}
        <div className="bg-white p-5 rounded-2xl border border-gray-100 shadow-xs">
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold text-gray-500 uppercase">Total Assignments</span>
            <div className="p-2.5 bg-slate-100 text-slate-700 rounded-xl">
              <FolderKanban className="w-5 h-5" />
            </div>
          </div>
          <div className="mt-3 flex items-baseline justify-between">
            <span className="text-2xl font-bold text-gray-900">{kpis.total_projects_assigned}</span>
            <span className="text-xs text-gray-500">To your interns</span>
          </div>
        </div>

        {/* Completed Projects */}
        <div className="bg-white p-5 rounded-2xl border border-gray-100 shadow-xs">
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold text-gray-500 uppercase">Completed Projects</span>
            <div className="p-2.5 bg-emerald-50 text-emerald-600 rounded-xl">
              <CheckCircle2 className="w-5 h-5" />
            </div>
          </div>
          <div className="mt-3 flex items-baseline justify-between">
            <span className="text-2xl font-bold text-emerald-600">{kpis.completed_projects}</span>
            <span className="text-xs text-emerald-700 font-medium bg-emerald-50 px-2 py-0.5 rounded-full">
              Evaluated
            </span>
          </div>
        </div>

        {/* Pending Projects */}
        <div className="bg-white p-5 rounded-2xl border border-gray-100 shadow-xs">
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold text-gray-500 uppercase">Pending Projects</span>
            <div className="p-2.5 bg-amber-50 text-amber-600 rounded-xl">
              <Clock className="w-5 h-5" />
            </div>
          </div>
          <div className="mt-3 flex items-baseline justify-between">
            <span className="text-2xl font-bold text-gray-900">{kpis.pending_projects}</span>
            <span className="text-xs text-gray-500">In work</span>
          </div>
        </div>

        {/* Overdue Projects */}
        <div className="bg-white p-5 rounded-2xl border border-gray-100 shadow-xs">
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold text-gray-500 uppercase">Overdue Projects</span>
            <div className={`p-2.5 rounded-xl ${kpis.overdue_projects > 0 ? 'bg-rose-50 text-rose-600' : 'bg-gray-50 text-gray-400'}`}>
              <AlertTriangle className="w-5 h-5" />
            </div>
          </div>
          <div className="mt-3 flex items-baseline justify-between">
            <span className={`text-2xl font-bold ${kpis.overdue_projects > 0 ? 'text-rose-600' : 'text-gray-900'}`}>
              {kpis.overdue_projects}
            </span>
            <Link to="/mentor/assignments" className="text-xs text-rose-600 hover:text-rose-700 font-medium">
              Review
            </Link>
          </div>
        </div>

        {/* Projects Awaiting Evaluation */}
        <div className="bg-white p-5 rounded-2xl border border-gray-100 shadow-xs">
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold text-gray-500 uppercase">Awaiting Evaluation</span>
            <div className="p-2.5 bg-indigo-50 text-indigo-600 rounded-xl">
              <FileCheck2 className="w-5 h-5" />
            </div>
          </div>
          <div className="mt-3 flex items-baseline justify-between">
            <span className="text-2xl font-bold text-indigo-600">{kpis.projects_awaiting_evaluation}</span>
            <Link to="/mentor/assignments" className="text-xs text-indigo-600 hover:text-indigo-700 font-medium flex items-center">
              Grade now <ArrowRight className="w-3 h-3 ml-0.5" />
            </Link>
          </div>
        </div>

        {/* Upcoming Presentations */}
        <div className="bg-white p-5 rounded-2xl border border-gray-100 shadow-xs">
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold text-gray-500 uppercase">Upcoming Presentations</span>
            <div className="p-2.5 bg-purple-50 text-purple-600 rounded-xl">
              <Calendar className="w-5 h-5" />
            </div>
          </div>
          <div className="mt-3 flex items-baseline justify-between">
            <span className="text-2xl font-bold text-gray-900">{kpis.upcoming_presentations}</span>
            <Link to="/mentor/presentations" className="text-xs text-purple-600 hover:text-purple-700 font-medium flex items-center">
              Calendar <ArrowRight className="w-3 h-3 ml-0.5" />
            </Link>
          </div>
        </div>

        {/* Completed Internships (MEN-02) */}
        <div className="bg-white p-5 rounded-2xl border border-[#D7D3E9] shadow-xs">
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold text-[#4A436B] uppercase">Completed Internships</span>
            <div className="p-2.5 bg-[#ECEAF7] text-[#4C3D9F] rounded-xl">
              <CheckCircle2 className="w-5 h-5" />
            </div>
          </div>
          <div className="mt-3 flex items-baseline justify-between">
            <span className="text-2xl font-bold text-[#4C3D9F]">{kpis.completed_internships ?? 0}</span>
            <Link to="/mentor/interns" className="text-xs text-[#4C3D9F] hover:text-[#3B2E82] font-semibold flex items-center">
              Sign-offs <ArrowRight className="w-3 h-3 ml-0.5" />
            </Link>
          </div>
        </div>

        {/* Pending Corrections (MEN-02) */}
        <div className="bg-white p-5 rounded-2xl border border-[#D7D3E9] shadow-xs">
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold text-[#4A436B] uppercase">Pending Corrections</span>
            <div className="p-2.5 bg-amber-50 text-amber-700 rounded-xl">
              <AlertTriangle className="w-5 h-5" />
            </div>
          </div>
          <div className="mt-3 flex items-baseline justify-between">
            <span className="text-2xl font-bold text-amber-700">{kpis.pending_corrections ?? 0}</span>
            <span className="text-xs text-[#4A436B]">Revision requested</span>
          </div>
        </div>

        {/* Resubmission Reviews (MEN-02) */}
        <div className="bg-white p-5 rounded-2xl border border-[#D7D3E9] shadow-xs">
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold text-[#4A436B] uppercase">Resubmission Reviews</span>
            <div className="p-2.5 bg-[#ECEAF7] text-[#3B2E82] rounded-xl">
              <FileCheck2 className="w-5 h-5" />
            </div>
          </div>
          <div className="mt-3 flex items-baseline justify-between">
            <span className="text-2xl font-bold text-[#3B2E82]">{kpis.resubmission_reviews ?? 0}</span>
            <Link to="/mentor/assignments" className="text-xs text-[#4C3D9F] hover:text-[#3B2E82] font-semibold flex items-center">
              Re-evaluate <ArrowRight className="w-3 h-3 ml-0.5" />
            </Link>
          </div>
        </div>
      </div>

      {/* MEN-03: Mentor Dashboard Punch In / Out Widget */}
      <DashboardAttendanceCard
        historyPath="/mentor/attendance"
        title="Mentor Punch In / Out & Live Shift"
      />

      {/* MEN-02: Intern-Wise Progress Table (Strictly Scoped to Own Interns) */}
      <div className="bg-white rounded-2xl border border-[#D7D3E9] shadow-xs overflow-hidden">
        <div className="p-5 border-b border-[#ECEAF7] flex items-center justify-between">
          <div>
            <h2 className="text-base font-bold text-[#1A1536]">Intern-Wise Progress Overview</h2>
            <p className="text-xs text-[#4A436B] mt-0.5">
              Project completion, pending corrections, average scores, and internship status for your assigned interns.
            </p>
          </div>
          <Link
            to="/mentor/interns"
            className="inline-flex items-center space-x-1 text-xs font-semibold text-[#4C3D9F] hover:text-[#3B2E82]"
          >
            <span>Open Full Roster</span>
            <ArrowRight className="w-3.5 h-3.5" />
          </Link>
        </div>
        <div className="overflow-x-auto" tabIndex={0}>
          {!data?.intern_progress || data.intern_progress.length === 0 ? (
            <div className="py-8 text-center text-xs text-[#4A436B]">No assigned interns yet.</div>
          ) : (
            <table className="w-full text-left text-xs">
              <thead>
                <tr>
                  <th className="px-5 py-3">Intern</th>
                  <th className="px-5 py-3">Dept / Source</th>
                  <th className="px-5 py-3">Projects</th>
                  <th className="px-5 py-3">Corrections / Resub</th>
                  <th className="px-5 py-3">Avg Score</th>
                  <th className="px-5 py-3">Internship Status</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#ECEAF7]">
                {data.intern_progress.map((row) => (
                  <tr key={row.intern_id}>
                    <td className="px-5 py-3.5">
                      <div className="font-bold text-[#1A1536]">{row.intern_name}</div>
                      <div className="text-[11px] text-[#4A436B]">{row.email}</div>
                    </td>
                    <td className="px-5 py-3.5 text-[#261F47]">
                      <span className="font-semibold">{row.department}</span> • {row.source}
                    </td>
                    <td className="px-5 py-3.5">
                      <div className="font-bold text-[#1A1536]">
                        {row.completed_projects}/{row.total_assigned} ({row.completion_rate}%)
                      </div>
                      <div className="w-24 h-1.5 bg-[#ECEAF7] rounded-full mt-1 overflow-hidden">
                        <div
                          className="h-full bg-[#4C3D9F] rounded-full"
                          style={{ width: `${Math.min(100, row.completion_rate || 0)}%` }}
                        />
                      </div>
                    </td>
                    <td className="px-5 py-3.5 text-[#261F47]">
                      {row.pending_corrections} rev / {row.resubmission_reviews} resub
                    </td>
                    <td className="px-5 py-3.5 font-bold text-[#4C3D9F]">
                      {row.average_score !== null ? `${row.average_score}/100` : '—'}
                    </td>
                    <td className="px-5 py-3.5">
                      <span className="px-2.5 py-0.5 rounded-full text-[11px] font-bold bg-[#ECEAF7] text-[#3B2E82]">
                        {row.internship_status}
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>
      </div>

      {/* Phase 8: Mentor-Scoped Attendance Summary & Completion Charts */}
      <AttendanceTodayStrip
        attendance={data?.attendance_today}
        title="My Interns — Today's Attendance Summary"
      />

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <DonutChart
          title="My Interns — Project Completion Breakdown"
          subtitle={`Completion Rate: ${data?.completion_stats?.assignments_completion_rate ?? 0}%`}
          data={data?.status_breakdown || []}
          centerLabel="My Tasks"
        />
        <HorizontalBarChart
          title="My Interns by Department & Source"
          subtitle="Strictly scoped to interns assigned to you"
          items={[
            ...(data?.department_breakdown || []).map((d) => ({
              label: `Dept: ${d.department}`,
              value: d.intern_count,
            })),
            ...(data?.source_breakdown || []).map((s) => ({
              label: `Source: ${s.source}`,
              value: s.intern_count,
            })),
          ]}
          valueSuffix=" interns"
        />
      </div>

      {/* Quick Access Actions Cards */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
        <Link
          to="/mentor/projects"
          className="bg-white p-6 rounded-2xl border border-[#D7D3E9] shadow-xs hover:border-[#4C3D9F] hover:shadow-md transition-all group"
        >
          <div className="w-12 h-12 rounded-xl bg-[#ECEAF7] text-[#4C3D9F] flex items-center justify-center mb-4 group-hover:scale-105 transition-transform">
            <FolderKanban className="w-6 h-6" />
          </div>
          <h3 className="text-base font-bold text-[#1A1536] group-hover:text-[#4C3D9F] transition-colors">
            Project Repository
          </h3>
          <p className="text-xs text-[#4A436B] mt-1">
            Author and manage reusable project guidelines, PDF instructions, and database/API data sources.
          </p>
        </Link>

        <Link
          to="/mentor/assignments"
          className="bg-white p-6 rounded-2xl border border-[#D7D3E9] shadow-xs hover:border-[#4C3D9F] hover:shadow-md transition-all group"
        >
          <div className="w-12 h-12 rounded-xl bg-[#ECEAF7] text-[#3B2E82] flex items-center justify-center mb-4 group-hover:scale-105 transition-transform">
            <FileCheck2 className="w-6 h-6" />
          </div>
          <h3 className="text-base font-bold text-[#1A1536] group-hover:text-[#4C3D9F] transition-colors">
            Assignments & Grading
          </h3>
          <p className="text-xs text-[#4A436B] mt-1">
            Assign projects to interns with deadlines, review uploaded submissions, and assign 0-100 scores.
          </p>
        </Link>

        <Link
          to="/mentor/presentations"
          className="bg-white p-6 rounded-2xl border border-[#D7D3E9] shadow-xs hover:border-[#4C3D9F] hover:shadow-md transition-all group"
        >
          <div className="w-12 h-12 rounded-xl bg-[#ECEAF7] text-[#6558AC] flex items-center justify-center mb-4 group-hover:scale-105 transition-transform">
            <Calendar className="w-6 h-6" />
          </div>
          <h3 className="text-base font-bold text-[#1A1536] group-hover:text-[#4C3D9F] transition-colors">
            Presentation Schedules
          </h3>
          <p className="text-xs text-[#4A436B] mt-1">
            Schedule live Google Meet demo sessions, reschedule timings, or track completion status.
          </p>
        </Link>
      </div>
    </div>
  );
};

export default MentorDashboard;
