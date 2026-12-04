import React, { useState, useEffect, useMemo } from 'react';
import { useLocation } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import Logo from './Logo';
import SidebarGroup from './SidebarGroup';
import { getGroupsForRole, findGroupIdForPath } from '../config/navigationConfig';
import { PanelLeftClose, PanelLeftOpen, X } from 'lucide-react';

const STORAGE_KEY_GROUPS = 'beat_sidebar_open_groups_v1';
const STORAGE_KEY_COLLAPSED = 'beat_sidebar_collapsed_v1';

function readStoredOpenGroups(fallbackId) {
  try {
    const raw = window.localStorage.getItem(STORAGE_KEY_GROUPS);
    if (!raw) return fallbackId ? [fallbackId] : [];
    const parsed = JSON.parse(raw);
    if (Array.isArray(parsed)) return parsed;
  } catch {
    // ignore storage quota / privacy mode errors
  }
  return fallbackId ? [fallbackId] : [];
}

function writeStoredOpenGroups(ids) {
  try {
    window.localStorage.setItem(STORAGE_KEY_GROUPS, JSON.stringify(ids));
  } catch {
    // ignore storage errors
  }
}

function readStoredCollapsed() {
  try {
    return window.localStorage.getItem(STORAGE_KEY_COLLAPSED) === 'true';
  } catch {
    return false;
  }
}

/**
 * Collapsible Accordion Sidebar Navigation
 * - Groups links by module via NAVIGATION_GROUPS config
 * - Accordion by default (one open group); configurable via `allowMultipleOpen`
 * - Automatically expands the group containing the active route on load & navigation
 * - Persists open/closed state in localStorage (try/catch safe)
 * - Supports icon-only collapsed desktop mode with hover/click flyout submenus
 * - Mobile slide-over drawer closes after tapping any link
 */
const Sidebar = ({ isOpen, onClose, allowMultipleOpen = false }) => {
  const { user } = useAuth();
  const location = useLocation();

  const role = user
    ? user.role ||
      (location.pathname.startsWith('/admin')
        ? 'ADMIN'
        : location.pathname.startsWith('/mentor')
        ? 'MENTOR'
        : location.pathname.startsWith('/intern')
        ? 'INTERN'
        : 'HR')
    : null;

  const groups = useMemo(() => (role ? getGroupsForRole(role) : []), [role]);
  const activeGroupId = useMemo(
    () => findGroupIdForPath(groups, location.pathname),
    [groups, location.pathname]
  );

  const [collapsed, setCollapsed] = useState(() => readStoredCollapsed());
  const [openGroups, setOpenGroups] = useState(() => {
    const stored = readStoredOpenGroups(activeGroupId || groups[0]?.id);
    const validIds = new Set(groups.map((g) => g.id));
    const filtered = stored.filter((id) => validIds.has(id));
    if (activeGroupId && !filtered.includes(activeGroupId)) {
      return allowMultipleOpen ? [...filtered, activeGroupId] : [activeGroupId];
    }
    if (filtered.length > 0) {
      return allowMultipleOpen ? filtered : [filtered[0]];
    }
    return groups[0] ? [groups[0].id] : [];
  });

  // Auto-open the group containing the current route whenever navigation changes
  useEffect(() => {
    if (!activeGroupId) return;
    setOpenGroups((prev) => {
      if (prev.includes(activeGroupId)) return prev;
      const next = allowMultipleOpen ? [...prev, activeGroupId] : [activeGroupId];
      writeStoredOpenGroups(next);
      return next;
    });
  }, [activeGroupId, allowMultipleOpen]);

  const handleToggleGroup = (groupId) => {
    setOpenGroups((prev) => {
      const currentlyOpen = prev.includes(groupId);
      let next;
      if (currentlyOpen) {
        next = prev.filter((id) => id !== groupId);
      } else if (allowMultipleOpen) {
        next = [...prev, groupId];
      } else {
        next = [groupId];
      }
      writeStoredOpenGroups(next);
      return next;
    });
  };

  const handleToggleCollapsed = () => {
    setCollapsed((prev) => {
      const next = !prev;
      try {
        window.localStorage.setItem(STORAGE_KEY_COLLAPSED, String(next));
      } catch {
        // ignore storage errors
      }
      return next;
    });
  };

  if (!user) return null;

  const effectiveCollapsed = collapsed && !isOpen;

  return (
    <>
      {/* Mobile Slide-Over Backdrop */}
      {isOpen && (
        <div
          onClick={onClose}
          aria-hidden="true"
          className="fixed inset-0 z-30 bg-black/45 lg:hidden backdrop-blur-2xs"
        />
      )}

      <aside
        aria-label="Primary Sidebar Navigation"
        className={`fixed lg:static top-[68px] bottom-0 left-0 bg-white border-r border-[#D7D3E9] z-40 transition-all duration-200 ease-in-out flex flex-col shrink-0 ${
          isOpen ? 'translate-x-0 w-[290px]' : '-translate-x-full lg:translate-x-0'
        } ${effectiveCollapsed ? 'lg:w-[76px] overflow-visible' : 'lg:w-[280px] overflow-y-auto'}`}
        style={{
          backgroundColor: 'var(--color-sidebar, #ffffff)',
          borderColor: 'var(--color-border, #D7D3E9)',
        }}
      >
        <div className={`flex-1 flex flex-col ${effectiveCollapsed ? 'p-2.5 space-y-3' : 'p-4 space-y-4'}`}>
          {/* Brand Workspace Header & Desktop Collapse / Mobile Close */}
          <div className="flex items-center justify-between gap-2">
            {!effectiveCollapsed && (
              <div className="flex-1 min-w-0 px-3 py-2.5 rounded-2xl bg-[#F6F5FC] border border-[#D7D3E9]">
                <Logo
                  variant="auto"
                  size="sm"
                  showTitle={true}
                  subtitle={`${role} Workspace`}
                />
              </div>
            )}

            {/* Desktop Collapse / Expand Toggle */}
            <button
              type="button"
              onClick={handleToggleCollapsed}
              aria-label={effectiveCollapsed ? 'Expand sidebar' : 'Collapse sidebar'}
              title={effectiveCollapsed ? 'Expand sidebar' : 'Collapse sidebar to icons'}
              className={`hidden lg:inline-flex items-center justify-center p-2.5 rounded-xl border border-[#D7D3E9] bg-[#F6F5FC] hover:bg-[#ECEAF7] text-[#3B2E82] transition-colors shrink-0 ${
                effectiveCollapsed ? 'w-full' : ''
              }`}
            >
              {effectiveCollapsed ? (
                <PanelLeftOpen className="w-5 h-5" aria-hidden="true" />
              ) : (
                <PanelLeftClose className="w-5 h-5" aria-hidden="true" />
              )}
            </button>

            {/* Mobile Close Drawer Button */}
            <button
              type="button"
              onClick={onClose}
              aria-label="Close navigation drawer"
              className="lg:hidden inline-flex items-center justify-center p-2.5 rounded-xl border border-[#D7D3E9] bg-[#F6F5FC] hover:bg-[#ECEAF7] text-[#3B2E82]"
            >
              <X className="w-5 h-5" aria-hidden="true" />
            </button>
          </div>

          {/* Collapsible Module Accordion Groups */}
          <nav aria-label="Module Navigation" className="flex-1 space-y-2">
            {groups.map((group) => (
              <SidebarGroup
                key={group.id}
                id={group.id}
                title={group.title}
                icon={group.icon}
                items={group.items}
                isOpen={openGroups.includes(group.id)}
                onToggle={handleToggleGroup}
                collapsed={effectiveCollapsed}
                hasActiveRoute={activeGroupId === group.id}
                onItemClick={() => onClose && onClose()}
              />
            ))}
          </nav>

          {/* Active Session Summary Card */}
          {!effectiveCollapsed && (
            <div className="pt-3 border-t border-[#ECEAF7]">
              <div className="bg-[#F6F5FC] rounded-xl p-3.5 border border-[#D7D3E9]">
                <span className="text-xs font-bold text-[#4C3D9F] uppercase tracking-wider block mb-1">
                  Active Session
                </span>
                <p className="text-[15px] font-bold text-[#1A1536] truncate">
                  {user.full_name || user.username}
                </p>
                <p className="text-sm font-medium text-[#4A436B] capitalize">
                  Role: {role.toLowerCase()}
                </p>
              </div>
            </div>
          )}
        </div>
      </aside>
    </>
  );
};

export default Sidebar;
