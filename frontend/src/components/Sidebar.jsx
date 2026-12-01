import React from 'react';
import { NavLink } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import Logo from './Logo';
import {
  LayoutDashboard, Users, UserCheck, Award, FolderKanban,
  FileCheck2, Clock, Calendar, GraduationCap, FileText,
  Image as ImageIcon, Palette, Type, Sliders,
  UserPlus, Upload, Building2, BookOpen, History,
  Fingerprint, Layers, Bell, Mail
} from 'lucide-react';

const Sidebar = ({ isOpen, onClose }) => {
  const { user } = useAuth();
  if (!user) return null;

  const role = user.role || (window.location.pathname.startsWith('/admin') ? 'ADMIN' : window.location.pathname.startsWith('/mentor') ? 'MENTOR' : window.location.pathname.startsWith('/intern') ? 'INTERN' : 'HR');

  const hrCoreLinks = [
    { to: '/hr/dashboard', label: 'HR Dashboard', icon: LayoutDashboard },
    { to: '/hr/attendance', label: 'Staff Attendance', icon: Fingerprint },
    { to: '/hr/structures', label: 'Internship Structure', icon: Layers },
    { to: '/hr/periods', label: 'Internship Periods (4×1M)', icon: Calendar },
    { to: '/hr/projects', label: 'Projects & Duration', icon: FolderKanban },
    { to: '/hr/mentors', label: 'Mentor Accounts', icon: UserCheck },
    { to: '/hr/certificates', label: 'Certificate Approvals', icon: Award },
    { to: '/hr/email-logs', label: 'Email Delivery Logs', icon: Mail },
    { to: '/notifications', label: 'Notification Centre', icon: Bell },
  ];

  const hrManagementLinks = [
    { to: '/hr/interns', label: 'Intern List', icon: Users, end: true },
    { to: '/hr/interns/add', label: 'Add New Intern', icon: UserPlus },
    { to: '/hr/interns/import', label: 'Import Interns (CSV / Excel)', icon: Upload },
    { to: '/hr/departments', label: 'Intern Departments', icon: Building2 },
    { to: '/hr/programs', label: 'Internship Programs', icon: BookOpen },
    { to: '/hr/import-history', label: 'Import History', icon: History },
  ];

  const hrLinks = [
    ...hrCoreLinks,
    { header: 'HR Management' },
    ...hrManagementLinks,
  ];

  const mentorLinks = [
    { to: '/mentor/dashboard', label: 'Mentor Dashboard', icon: LayoutDashboard },
    { to: '/mentor/attendance', label: 'My Attendance', icon: Fingerprint },
    { to: '/mentor/projects', label: 'Create Projects', icon: FolderKanban },
    { to: '/mentor/interns', label: 'My Interns', icon: Users },
    { to: '/mentor/periods', label: 'Internship Periods', icon: Layers },
    { to: '/mentor/assignments', label: 'Project Assignments & Eval', icon: FileCheck2 },
    { to: '/mentor/extensions', label: 'Extension Requests', icon: Clock },
    { to: '/mentor/presentations', label: 'Presentation Schedules', icon: Calendar },
    { to: '/notifications', label: 'Notification Centre', icon: Bell },
  ];

  const internLinks = [
    { to: '/intern/dashboard', label: 'My Profile & Stats', icon: GraduationCap },
    { to: '/intern/attendance', label: 'My Attendance', icon: Fingerprint },
    { to: '/intern/periods', label: 'Internship Periods', icon: Layers },
    { to: '/intern/projects', label: 'Assigned Projects', icon: FolderKanban },
    { to: '/intern/presentations', label: 'My Presentations', icon: Calendar },
    { to: '/intern/certificate', label: 'My Certificate', icon: Award },
    { to: '/notifications', label: 'Notification Centre', icon: Bell },
  ];

  const adminLinks = [
    { to: '/admin/dashboard', label: 'Admin Dashboard', icon: LayoutDashboard },
    { to: '/admin/staff', label: 'HR & Mentor Accounts', icon: UserCheck },
    { to: '/admin/grants', label: 'Cross-Mentor Grants', icon: Users },
    { to: '/admin/catalogs', label: 'Departments & Sources', icon: Building2 },
    { to: '/admin/structures', label: 'Internship Structure', icon: Layers },
    { to: '/admin/periods', label: 'Internship Periods', icon: Calendar },
    { to: '/admin/attendance', label: 'Staff Attendance', icon: Fingerprint },
    { to: '/admin/template', label: 'Certificate Template', icon: FileText },
    { to: '/admin/certificates', label: 'Certificate Records', icon: Award },
    { to: '/admin/email-logs', label: 'Email Delivery Logs', icon: Mail },
    { to: '/notifications', label: 'Notification Centre', icon: Bell },
    { to: '/admin/logs', label: 'Activity Audit Logs', icon: Clock },
  ];

  const websiteSettingsLinks = [
    { to: '/admin/branding', label: 'Branding & Logo', icon: ImageIcon },
    { to: '/admin/theme', label: 'Theme Customization', icon: Palette },
    { to: '/admin/typography', label: 'Typography', icon: Type },
    { to: '/admin/appearance', label: 'Appearance Settings', icon: Sliders },
  ];

  const getLinks = () => {
    if (role === 'HR') return hrLinks;
    if (role === 'MENTOR') return mentorLinks;
    if (role === 'INTERN') return internLinks;
    if (role === 'ADMIN') {
      return [
        { header: 'Admin Module' },
        ...adminLinks,
        { header: 'Website Settings' },
        ...websiteSettingsLinks,
        { header: 'HR Module' },
        ...hrLinks,
        { header: 'Mentor Module' },
        ...mentorLinks,
        { header: 'Intern Module' },
        ...internLinks,
      ];
    }
    return [];
  };

  const navClass = ({ isActive }) =>
    `flex items-center space-x-3 px-3.5 py-2.5 rounded-xl font-semibold text-sm transition-all ${
      isActive
        ? 'bg-[#4C3D9F] text-white shadow-sm shadow-[#4C3D9F]/30'
        : 'text-[#261F47] hover:bg-[#ECEAF7] hover:text-[#4C3D9F]'
    }`;

  return (
    <>
      {/* Mobile Backdrop */}
      {isOpen && (
        <div
          onClick={onClose}
          className="fixed inset-0 z-30 bg-black/40 lg:hidden backdrop-blur-2xs"
        />
      )}

      <aside
        className={`fixed lg:static top-16 bottom-0 left-0 w-64 bg-white border-r border-[#D7D3E9] z-40 transition-transform duration-200 ease-in-out overflow-y-auto ${
          isOpen ? 'translate-x-0' : '-translate-x-full lg:translate-x-0'
        }`}
        style={{
          backgroundColor: 'var(--color-sidebar, #ffffff)',
          borderColor: 'var(--color-border, #D7D3E9)',
          width: 'var(--sidebar-width, 256px)',
        }}
      >
        <div className="p-4 space-y-5">
          {/* Brand Logo Header in Sidebar */}
          <div className="px-3 py-2.5 rounded-2xl bg-[#F6F5FC] border border-[#D7D3E9]">
            <Logo
              variant="auto"
              size="sm"
              showTitle={true}
              subtitle={`${role} Workspace`}
            />
          </div>

          <div className="space-y-1">
            {getLinks().map((item, idx) => {
              if (item.header) {
                return (
                  <div key={idx} className="pt-4 pb-1 px-3 text-[11px] font-bold tracking-wider text-[#4A436B] uppercase">
                    {item.header}
                  </div>
                );
              }
              const Icon = item.icon;
              return (
                <NavLink
                  key={item.to}
                  to={item.to}
                  end={item.end}
                  onClick={() => onClose && onClose()}
                  className={navClass}
                >
                  <Icon className="w-4 h-4 flex-shrink-0" />
                  <span>{item.label}</span>
                </NavLink>
              );
            })}
          </div>

          <div className="pt-4 border-t border-[#ECEAF7] px-3">
            <div className="bg-[#F6F5FC] rounded-xl p-3 border border-[#D7D3E9]">
              <span className="text-[11px] font-bold text-[#4C3D9F] uppercase tracking-wide block mb-1">
                Active Session
              </span>
              <p className="text-xs font-bold text-[#1A1536] truncate">
                {user.full_name || user.username}
              </p>
              <p className="text-[11px] font-semibold text-[#4A436B] capitalize">
                Role: {role.toLowerCase()}
              </p>
            </div>
          </div>
        </div>
      </aside>
    </>
  );
};

export default Sidebar;
