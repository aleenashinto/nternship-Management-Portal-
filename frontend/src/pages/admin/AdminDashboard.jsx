import React, { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import api from '../../api/client';
import { useTheme } from '../../context/ThemeContext';
import { DonutChart, HorizontalBarChart, AttendanceTodayStrip } from '../../components/DashboardCharts';
import { Image as ImageIcon, Palette, Type, Sliders } from 'lucide-react';

const AdminDashboard = () => {
  const [data, setData] = useState(null);
  const { branding, publishedTheme } = useTheme();

  useEffect(() => {
    api.get('/admin/dashboard/').then(res => setData(res.data)).catch(console.error);
  }, []);

  if (!data) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="w-8 h-8 border-4 border-blue-600 border-t-transparent rounded-full animate-spin" />
      </div>
    );
  }

  const kpis = data.kpis || {};
  const cards = [
    { label: 'Total HR Managers', value: kpis.total_hr },
    { label: 'Total Mentors', value: kpis.total_mentors },
    { label: 'Total Interns', value: kpis.total_interns },
    { label: 'Active Internships', value: kpis.active_internships },
    { label: 'Completed Internships', value: kpis.completed_internships },
    { label: 'Reusable Projects', value: kpis.total_projects },
    { label: 'Completed Assignments', value: `${kpis.completed_assignments} / ${kpis.total_assignments}` },
    { label: 'Pending Cert Approvals', value: kpis.pending_certificates },
    { label: 'Average Evaluation Score', value: `${kpis.avg_score} / 100` },
  ];

  const breakdown = Array.isArray(data.status_breakdown) ? data.status_breakdown : [];
  const total = breakdown.reduce((s, b) => s + (b.value || 0), 0) || 1;

  return (
    <div className="space-y-6">
      <div className="bg-white p-6 rounded-2xl border border-gray-100 shadow-xs flex flex-col lg:flex-row lg:items-center lg:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Admin Executive Dashboard</h1>
          <p className="text-sm text-gray-500 mt-1">
            Platform-wide internship lifecycle metrics, completion statistics, branding, and theme governance.
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2.5">
          <Link
            to="/admin/branding"
            className="px-4 py-2.5 rounded-xl border border-[#BAB4DA] bg-[#F6F5FC] hover:bg-[#ECEAF7] text-[#4C3D9F] text-xs font-semibold inline-flex items-center space-x-2 transition-all"
          >
            <ImageIcon className="w-4 h-4" />
            <span>Update Website Logo</span>
          </Link>
          <Link
            to="/admin/theme"
            className="px-4 py-2.5 rounded-xl bg-[#4C3D9F] hover:bg-[#3B2E82] text-white text-xs font-semibold shadow-sm shadow-[#4C3D9F]/25 inline-flex items-center space-x-2 transition-all"
          >
            <Palette className="w-4 h-4" />
            <span>Theme Customization ({publishedTheme?.theme_name || 'Beat Brand Indigo'})</span>
          </Link>
        </div>
      </div>

      {/* Website Settings Quick Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <Link
          to="/admin/branding"
          className="bg-white p-4 rounded-2xl border border-[#D7D3E9] shadow-xs hover:border-[#4C3D9F] transition-all flex items-center space-x-3.5"
        >
          <div className="w-10 h-10 rounded-xl bg-[#ECEAF7] text-[#4C3D9F] flex items-center justify-center shrink-0">
            <ImageIcon className="w-5 h-5" />
          </div>
          <div className="min-w-0">
            <p className="text-xs font-bold text-[#1A1536]">Branding & Logo</p>
            <p className="text-[11px] text-[#4A436B] truncate">{branding?.site_name || 'Beat Internship Portal'}</p>
          </div>
        </Link>

        <Link
          to="/admin/theme"
          className="bg-white p-4 rounded-2xl border border-[#D7D3E9] shadow-xs hover:border-[#4C3D9F] transition-all flex items-center space-x-3.5"
        >
          <div className="w-10 h-10 rounded-xl bg-[#ECEAF7] text-[#3B2E82] flex items-center justify-center shrink-0">
            <Palette className="w-5 h-5" />
          </div>
          <div className="min-w-0">
            <p className="text-xs font-bold text-[#1A1536]">Theme Customization</p>
            <p className="text-[11px] text-[#4A436B] truncate">Active: {publishedTheme?.theme_name}</p>
          </div>
        </Link>

        <Link
          to="/admin/typography"
          className="bg-white p-4 rounded-2xl border border-[#D7D3E9] shadow-xs hover:border-[#4C3D9F] transition-all flex items-center space-x-3.5"
        >
          <div className="w-10 h-10 rounded-xl bg-[#ECEAF7] text-[#6558AC] flex items-center justify-center shrink-0">
            <Type className="w-5 h-5" />
          </div>
          <div className="min-w-0">
            <p className="text-xs font-bold text-[#1A1536]">Typography</p>
            <p className="text-[11px] text-[#4A436B] truncate">Font: {publishedTheme?.font_family} ({publishedTheme?.base_font_size})</p>
          </div>
        </Link>

        <Link
          to="/admin/appearance"
          className="bg-white p-4 rounded-2xl border border-[#D7D3E9] shadow-xs hover:border-[#4C3D9F] transition-all flex items-center space-x-3.5"
        >
          <div className="w-10 h-10 rounded-xl bg-[#ECEAF7] text-[#2D2266] flex items-center justify-center shrink-0">
            <Sliders className="w-5 h-5" />
          </div>
          <div className="min-w-0">
            <p className="text-xs font-bold text-[#1A1536]">Appearance Settings</p>
            <p className="text-[11px] text-[#4A436B] truncate capitalize">Mode: {publishedTheme?.color_mode || 'Light'}</p>
          </div>
        </Link>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
        {cards.map((c) => (
          <div key={c.label} className="bg-white p-5 rounded-2xl border border-[#D7D3E9] shadow-xs">
            <p className="text-xs font-semibold uppercase tracking-wide text-[#4A436B]">{c.label}</p>
            <p className="mt-2 text-2xl font-bold text-[#4C3D9F]">{c.value}</p>
          </div>
        ))}
      </div>

      <AttendanceTodayStrip attendance={data.attendance_today} title="Today's Organisation Attendance Summary" />

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <DonutChart
          title="Project Assignment Status Distribution"
          subtitle={`Completion Rate: ${data.completion_stats?.assignments_completion_rate ?? 0}%`}
          data={breakdown}
          centerLabel="Assignments"
        />
        <HorizontalBarChart
          title="Mentor-Wise Intern Distribution"
          subtitle="Assigned interns per Mentor across the organisation"
          items={(data.mentor_distribution || []).map((m) => ({
            label: m.mentor_name,
            value: m.intern_count,
            meta: `${m.completed_projects} completed`,
          }))}
          valueSuffix=" interns"
        />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <HorizontalBarChart
          title="Department Breakdown"
          subtitle="Intern distribution across all 6 departments"
          items={(data.department_breakdown || []).map((d) => ({
            label: d.department,
            value: d.intern_count,
            meta: `${d.active_count} active`,
          }))}
          valueSuffix=" interns"
        />
        <DonutChart
          title="Source Breakdown"
          subtitle="Direct DatGUC vs BEAT cohort intake"
          data={(data.source_breakdown || []).map((s) => ({
            name: s.source,
            value: s.intern_count,
          }))}
          centerLabel="Interns"
        />
      </div>
    </div>
  );
};

export default AdminDashboard;
