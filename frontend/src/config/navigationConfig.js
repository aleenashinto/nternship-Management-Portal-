import {
  LayoutDashboard, Users, UserCheck, Award, FolderKanban,
  FileCheck2, Clock, Calendar, GraduationCap, FileText,
  Image as ImageIcon, Palette, Type, Sliders,
  UserPlus, Upload, Building2, BookOpen, History,
  Fingerprint, Layers, Bell, Mail, Shield, Briefcase
} from 'lucide-react';

/**
 * Single source of truth for Sidebar navigation groups.
 * Adding a new link here requires zero markup changes in Sidebar or SidebarGroup.
 * Shared items (e.g. Notification Centre, Internship Periods) stay inside their own module group.
 */
export const NAVIGATION_GROUPS = [
  {
    id: 'admin-module',
    title: 'Admin Module',
    icon: Shield,
    allowedRoles: ['ADMIN'],
    items: [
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
    ],
  },
  {
    id: 'website-settings',
    title: 'Website Settings',
    icon: Sliders,
    allowedRoles: ['ADMIN'],
    items: [
      { to: '/admin/branding', label: 'Branding & Logo', icon: ImageIcon },
      { to: '/admin/theme', label: 'Theme Customization', icon: Palette },
      { to: '/admin/typography', label: 'Typography', icon: Type },
      { to: '/admin/appearance', label: 'Appearance Settings', icon: Sliders },
    ],
  },
  {
    id: 'hr-module',
    title: 'HR Module',
    icon: Building2,
    allowedRoles: ['ADMIN', 'HR'],
    items: [
      { to: '/hr/dashboard', label: 'HR Dashboard', icon: LayoutDashboard },
      { to: '/hr/attendance', label: 'Staff Attendance', icon: Fingerprint },
      { to: '/hr/structures', label: 'Internship Structure', icon: Layers },
      { to: '/hr/periods', label: 'Internship Periods (4×1M)', icon: Calendar },
      { to: '/hr/projects', label: 'Projects & Duration', icon: FolderKanban },
      { to: '/hr/mentors', label: 'Mentor Accounts', icon: UserCheck },
      { to: '/hr/certificates', label: 'Certificate Approvals', icon: Award },
      { to: '/hr/email-logs', label: 'Email Delivery Logs', icon: Mail },
      { to: '/notifications', label: 'Notification Centre', icon: Bell },
    ],
  },
  {
    id: 'hr-management',
    title: 'HR Management',
    icon: Users,
    allowedRoles: ['ADMIN', 'HR'],
    items: [
      { to: '/hr/interns', label: 'Intern List', icon: Users, end: true },
      { to: '/hr/interns/add', label: 'Add New Intern', icon: UserPlus },
      { to: '/hr/interns/import', label: 'Import Interns (CSV / Excel)', icon: Upload },
      { to: '/hr/departments', label: 'Intern Departments', icon: Building2 },
      { to: '/hr/programs', label: 'Internship Programs', icon: BookOpen },
      { to: '/hr/import-history', label: 'Import History', icon: History },
    ],
  },
  {
    id: 'mentor-module',
    title: 'Mentor Module',
    icon: Briefcase,
    allowedRoles: ['ADMIN', 'MENTOR'],
    items: [
      { to: '/mentor/dashboard', label: 'Mentor Dashboard', icon: LayoutDashboard },
      { to: '/mentor/attendance', label: 'My Attendance', icon: Fingerprint },
      { to: '/mentor/projects', label: 'Create Projects', icon: FolderKanban },
      { to: '/mentor/interns', label: 'My Interns', icon: Users },
      { to: '/mentor/periods', label: 'Internship Periods', icon: Layers },
      { to: '/mentor/assignments', label: 'Project Assignments & Eval', icon: FileCheck2 },
      { to: '/mentor/extensions', label: 'Extension Requests', icon: Clock },
      { to: '/mentor/presentations', label: 'Presentation Schedules', icon: Calendar },
      { to: '/notifications', label: 'Notification Centre', icon: Bell },
    ],
  },
  {
    id: 'intern-module',
    title: 'Intern Module',
    icon: GraduationCap,
    allowedRoles: ['ADMIN', 'INTERN'],
    items: [
      { to: '/intern/dashboard', label: 'My Profile & Stats', icon: GraduationCap },
      { to: '/intern/attendance', label: 'My Attendance', icon: Fingerprint },
      { to: '/intern/periods', label: 'Internship Periods', icon: Layers },
      { to: '/intern/projects', label: 'Assigned Projects', icon: FolderKanban },
      { to: '/intern/presentations', label: 'My Presentations', icon: Calendar },
      { to: '/intern/certificate', label: 'My Certificate', icon: Award },
      { to: '/notifications', label: 'Notification Centre', icon: Bell },
    ],
  },
];

export function getGroupsForRole(role) {
  const upper = String(role || '').toUpperCase();
  return NAVIGATION_GROUPS.filter((g) => g.allowedRoles.includes(upper));
}

export function findGroupIdForPath(groups, pathname) {
  const clean = String(pathname || '/').replace(/\/+$/, '') || '/';
  // Prefer exact match first, then longest prefix match
  for (const group of groups) {
    if (group.items.some((item) => item.to === clean)) {
      return group.id;
    }
  }
  let bestGroupId = null;
  let bestLen = 0;
  for (const group of groups) {
    for (const item of group.items) {
      if (!item.end && clean.startsWith(`${item.to}/`) && item.to.length > bestLen) {
        bestGroupId = group.id;
        bestLen = item.to.length;
      }
    }
  }
  return bestGroupId;
}
