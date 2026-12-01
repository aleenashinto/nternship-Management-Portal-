import React from 'react';
import { useAuth } from '../context/AuthContext';
import { useTheme } from '../context/ThemeContext';
import NotificationDropdown from './NotificationDropdown';
import AttendanceHeaderWidget from './AttendanceHeaderWidget';
import Logo from './Logo';
import { LogOut, GraduationCap, Shield, Briefcase, Award } from 'lucide-react';

const Navbar = ({ onToggleSidebar }) => {
  const { user, logout } = useAuth();
  const { branding } = useTheme();

  const getRoleBadge = (role) => {
    switch (role) {
      case 'ADMIN':
        return (
          <span className="flex items-center space-x-1 px-2.5 py-0.5 text-xs font-bold rounded-full bg-[#4C3D9F] text-white border border-[#3B2E82]">
            <Shield className="w-3 h-3" />
            <span>Admin</span>
          </span>
        );
      case 'HR':
        return (
          <span className="flex items-center space-x-1 px-2.5 py-0.5 text-xs font-bold rounded-full bg-[#ECEAF7] text-[#3B2E82] border border-[#BAB4DA]">
            <Award className="w-3 h-3" />
            <span>HR Manager</span>
          </span>
        );
      case 'MENTOR':
        return (
          <span className="flex items-center space-x-1 px-2.5 py-0.5 text-xs font-bold rounded-full bg-[#F6F5FC] text-[#4C3D9F] border border-[#BAB4DA]">
            <Briefcase className="w-3 h-3" />
            <span>Mentor (Team Lead)</span>
          </span>
        );
      case 'INTERN':
        return (
          <span className="flex items-center space-x-1 px-2.5 py-0.5 text-xs font-bold rounded-full bg-white text-[#4C3D9F] border border-[#877DBF]">
            <GraduationCap className="w-3 h-3" />
            <span>Intern</span>
          </span>
        );
      default:
        return null;
    }
  };

  return (
    <header
      className="h-16 bg-white border-b border-[#D7D3E9] border-t-[3px] border-t-[#4C3D9F] sticky top-0 z-30 flex items-center justify-between px-4 sm:px-6 shadow-xs transition-colors"
      style={{
        backgroundColor: 'var(--color-header, #ffffff)',
        borderBottomColor: 'var(--color-border, #D7D3E9)',
      }}
    >
      {/* Brand logo & mobile toggle */}
      <div className="flex items-center space-x-3">
        <button
          type="button"
          onClick={onToggleSidebar}
          aria-label="Toggle Navigation Sidebar"
          className="lg:hidden p-2 text-slate-700 hover:text-slate-900 hover:bg-slate-100 rounded-lg"
          title="Toggle Navigation"
        >
          <svg className="w-6 h-6" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 6h16M4 12h16M4 18h16" />
          </svg>
        </button>

        <div className="flex items-center space-x-2">
          <div className="hidden sm:block">
            <Logo variant="auto" size="md" />
          </div>
          <div className="sm:hidden">
            <Logo variant="mobile" size="sm" />
          </div>
          <div>
            <span className="hidden md:inline-block font-bold text-slate-800 tracking-tight text-sm border-l border-slate-200 pl-3">
              {branding?.site_name || 'Internship Portal'}
            </span>
            <span className="hidden sm:inline-block ml-2 text-[11px] font-semibold text-slate-600 bg-slate-100 px-2 py-0.5 rounded">
              v1.0
            </span>
          </div>
        </div>
      </div>

      {/* Right controls */}
      <div className="flex items-center space-x-3 sm:space-x-4">
        {user && (
          <>
            <AttendanceHeaderWidget />
            <NotificationDropdown />

            <div className="h-6 w-px bg-gray-200 hidden sm:block" />

            <div className="flex items-center space-x-3">
              <div className="hidden sm:flex flex-col text-right">
                <span className="text-sm font-semibold text-gray-800 leading-tight">
                  {user.full_name || user.username}
                </span>
                <span className="text-[11px] text-gray-500">
                  {user.email || user.username}
                </span>
              </div>

              {getRoleBadge(user.role)}

              <button
                type="button"
                onClick={logout}
                aria-label="Log Out"
                className="p-2 text-slate-700 hover:text-red-700 hover:bg-red-50 rounded-xl transition-all"
                title="Log Out"
              >
                <LogOut className="w-5 h-5" />
              </button>
            </div>
          </>
        )}
      </div>
    </header>
  );
};

export default Navbar;
