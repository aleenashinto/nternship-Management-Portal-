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
      className="h-[68px] bg-white border-b border-[#D7D3E9] border-t-[3px] border-t-[#4C3D9F] sticky top-0 z-30 flex items-center justify-between gap-3 px-4 sm:px-6 shadow-xs transition-colors"
      style={{
        backgroundColor: 'var(--color-header, #ffffff)',
        borderBottomColor: 'var(--color-border, #D7D3E9)',
      }}
    >
      {/* Brand logo & mobile toggle */}
      <div className="flex items-center gap-3 min-w-0">
        <button
          type="button"
          onClick={onToggleSidebar}
          aria-label="Toggle Navigation Sidebar"
          className="lg:hidden p-2 text-[#261F47] hover:text-[#4C3D9F] hover:bg-[#ECEAF7] rounded-xl transition-colors"
          title="Toggle Navigation"
        >
          <svg className="w-6 h-6" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 6h16M4 12h16M4 18h16" />
          </svg>
        </button>

        <div className="flex items-center gap-2.5 min-w-0">
          <div className="hidden sm:block shrink-0">
            <Logo variant="auto" size="md" />
          </div>
          <div className="sm:hidden shrink-0">
            <Logo variant="mobile" size="sm" />
          </div>
          <div className="hidden md:flex items-center gap-2 min-w-0">
            <span className="font-bold text-[#1A1536] tracking-tight text-[15px] border-l border-[#D7D3E9] pl-3 truncate">
              {branding?.site_name || 'Beat Internship Portal'}
            </span>
            <span className="text-xs font-bold text-[#3B2E82] bg-[#ECEAF7] px-2.5 py-0.5 rounded-full shrink-0">
              v1.0
            </span>
          </div>
        </div>
      </div>

      {/* Right controls — generous balanced spacing with zero overlap */}
      <div className="flex items-center gap-3 sm:gap-4 shrink-0">
        {user && (
          <>
            <AttendanceHeaderWidget />
            <NotificationDropdown />

            <div className="h-7 w-px bg-[#D7D3E9] hidden sm:block" />

            <div className="flex items-center gap-3">
              <div className="hidden xl:flex flex-col text-right">
                <span className="text-[14.5px] font-bold text-[#1A1536] leading-tight">
                  {user.full_name || user.username}
                </span>
                <span className="text-[13px] text-[#4A436B] leading-tight mt-0.5">
                  {user.email || user.username}
                </span>
              </div>

              <div className="hidden sm:block">{getRoleBadge(user.role)}</div>

              <button
                type="button"
                onClick={logout}
                aria-label="Log Out"
                className="p-2.5 text-[#261F47] hover:text-rose-700 hover:bg-rose-50 rounded-xl border border-transparent hover:border-rose-200 transition-all"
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
