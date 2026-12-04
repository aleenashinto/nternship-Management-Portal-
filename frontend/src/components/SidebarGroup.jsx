import React, { useState, useRef, useEffect } from 'react';
import { NavLink } from 'react-router-dom';
import { ChevronRight } from 'lucide-react';

/**
 * Reusable accessible collapsible dropdown/accordion group for Sidebar navigation.
 * Supports:
 * - Expanded accordion mode with rotating chevron (150-200ms)
 * - Icon-only collapsed sidebar mode with hover/click flyout submenu
 * - Full keyboard navigation (Tab, Enter/Space, ArrowUp/ArrowDown, Escape)
 * - WCAG AA contrast (>= 4.5:1) & 16px readable child labels
 */
const SidebarGroup = ({
  id,
  title,
  icon: GroupIcon,
  items = [],
  isOpen = false,
  onToggle,
  collapsed = false,
  hasActiveRoute = false,
  onItemClick,
}) => {
  const [flyoutHovered, setFlyoutHovered] = useState(false);
  const [flyoutPinned, setFlyoutPinned] = useState(false);
  const flyoutOpen = flyoutHovered || flyoutPinned;
  const triggerRef = useRef(null);
  const groupContainerRef = useRef(null);
  const listRef = useRef(null);
  const submenuId = `sidebar-group-${id}`;

  // Close flyout on Escape or outside click
  useEffect(() => {
    if (!flyoutOpen) return undefined;
    const handleOutside = (e) => {
      if (groupContainerRef.current && !groupContainerRef.current.contains(e.target)) {
        setFlyoutHovered(false);
        setFlyoutPinned(false);
      }
    };
    const handleKey = (e) => {
      if (e.key === 'Escape') {
        setFlyoutHovered(false);
        setFlyoutPinned(false);
        triggerRef.current?.focus();
      }
    };
    document.addEventListener('mousedown', handleOutside);
    document.addEventListener('keydown', handleKey);
    return () => {
      document.removeEventListener('mousedown', handleOutside);
      document.removeEventListener('keydown', handleKey);
    };
  }, [flyoutOpen]);

  const handleMenuKeyDown = (e) => {
    const focusables = listRef.current
      ? Array.from(listRef.current.querySelectorAll('a[href]'))
      : [];
    if (!focusables.length) return;
    const currentIdx = focusables.indexOf(document.activeElement);

    if (e.key === 'ArrowDown') {
      e.preventDefault();
      const next = focusables[(currentIdx + 1) % focusables.length];
      next?.focus();
    } else if (e.key === 'ArrowUp') {
      e.preventDefault();
      const prev = focusables[(currentIdx - 1 + focusables.length) % focusables.length];
      prev?.focus();
    } else if (e.key === 'Escape') {
      e.preventDefault();
      if (collapsed) {
        setFlyoutHovered(false);
        setFlyoutPinned(false);
      } else if (isOpen && onToggle) {
        onToggle(id);
      }
      triggerRef.current?.focus();
    }
  };

  const handleHeaderKeyDown = (e) => {
    if (e.key === 'ArrowDown') {
      if (collapsed && !flyoutOpen) {
        e.preventDefault();
        setFlyoutPinned(true);
      } else if (!collapsed && isOpen) {
        e.preventDefault();
        const firstLink = listRef.current?.querySelector('a[href]');
        firstLink?.focus();
      }
    } else if (e.key === 'Escape' && flyoutOpen) {
      e.preventDefault();
      setFlyoutHovered(false);
      setFlyoutPinned(false);
    }
  };

  const linkClass = ({ isActive }) =>
    `flex items-center gap-3 px-3.5 py-2.5 rounded-xl text-[16px] leading-snug transition-all duration-150 ${
      isActive
        ? 'bg-[#4C3D9F] text-white font-semibold shadow-sm shadow-[#4C3D9F]/25'
        : 'text-[#261F47] font-medium hover:bg-[#ECEAF7] hover:text-[#4C3D9F]'
    }`;

  // Collapsed icon-only sidebar mode with flyout submenu
  if (collapsed) {
    return (
      <div
        ref={groupContainerRef}
        className="relative"
        onMouseEnter={() => setFlyoutHovered(true)}
        onMouseLeave={() => setFlyoutHovered(false)}
      >
        <button
          ref={triggerRef}
          type="button"
          aria-label={title}
          aria-expanded={flyoutOpen}
          aria-controls={submenuId}
          aria-haspopup="true"
          title={title}
          onClick={() => setFlyoutPinned((prev) => !prev)}
          onKeyDown={handleHeaderKeyDown}
          className={`w-full flex items-center justify-center p-3 rounded-xl transition-colors duration-150 ${
            hasActiveRoute || flyoutOpen
              ? 'bg-[#4C3D9F] text-white shadow-sm'
              : 'text-[#38305A] hover:bg-[#ECEAF7] hover:text-[#4C3D9F]'
          }`}
        >
          {GroupIcon && <GroupIcon className="w-5 h-5 shrink-0" aria-hidden="true" />}
        </button>

        {flyoutOpen && (
          <div
            id={submenuId}
            ref={listRef}
            role="group"
            aria-label={title}
            onKeyDown={handleMenuKeyDown}
            className="absolute left-full top-0 ml-2 w-72 bg-white rounded-2xl border border-[#D7D3E9] shadow-xl p-2.5 z-50 space-y-1"
          >
            <div className="px-3 py-2 text-[13px] font-bold uppercase tracking-wider text-[#3B2E82] border-b border-[#ECEAF7] mb-1">
              {title}
            </div>
            {items.map((item) => {
              const Icon = item.icon;
              return (
                <NavLink
                  key={`${id}-${item.to}`}
                  to={item.to}
                  end={item.end}
                  onClick={() => {
                    setFlyoutHovered(false);
                    setFlyoutPinned(false);
                    onItemClick?.();
                  }}
                  className={linkClass}
                >
                  {Icon && <Icon className="w-[18px] h-[18px] shrink-0" aria-hidden="true" />}
                  <span className="break-words">{item.label}</span>
                </NavLink>
              );
            })}
          </div>
        )}
      </div>
    );
  }

  // Standard expanded sidebar accordion group
  return (
    <div ref={groupContainerRef} className="space-y-1">
      <button
        ref={triggerRef}
        type="button"
        aria-expanded={isOpen}
        aria-controls={submenuId}
        onClick={() => onToggle?.(id)}
        onKeyDown={handleHeaderKeyDown}
        className={`w-full flex items-center justify-between gap-2.5 px-3 py-2.5 rounded-xl transition-colors duration-150 text-left ${
          hasActiveRoute && !isOpen
            ? 'bg-[#ECEAF7] text-[#3B2E82]'
            : isOpen
            ? 'bg-[#F6F5FC] text-[#21184F]'
            : 'text-[#3D365C] hover:bg-[#F6F5FC] hover:text-[#21184F]'
        }`}
      >
        <span className="flex items-center gap-2.5 min-w-0">
          {GroupIcon && (
            <GroupIcon
              className={`w-4 h-4 shrink-0 ${
                isOpen || hasActiveRoute ? 'text-[#4C3D9F]' : 'text-[#544B7A]'
              }`}
              aria-hidden="true"
            />
          )}
          <span className="text-[13px] font-bold uppercase tracking-wider truncate">
            {title}
          </span>
        </span>
        <ChevronRight
          aria-hidden="true"
          className={`w-4 h-4 shrink-0 text-[#4A436B] transition-transform duration-200 ${
            isOpen ? 'rotate-90 text-[#4C3D9F]' : 'rotate-0'
          }`}
        />
      </button>

      <div
        id={submenuId}
        ref={listRef}
        role="group"
        aria-label={title}
        hidden={!isOpen}
        onKeyDown={handleMenuKeyDown}
        className={`overflow-hidden transition-all duration-200 ${
          isOpen ? 'max-h-[1200px] opacity-100 pt-1 pb-1.5' : 'max-h-0 opacity-0'
        }`}
      >
        <div className="pl-3 ml-3 border-l-2 border-[#E2DFF0] space-y-1">
          {items.map((item) => {
            const Icon = item.icon;
            return (
              <NavLink
                key={`${id}-${item.to}`}
                to={item.to}
                end={item.end}
                onClick={() => onItemClick?.()}
                className={linkClass}
              >
                {Icon && <Icon className="w-[18px] h-[18px] shrink-0" aria-hidden="true" />}
                <span className="break-words">{item.label}</span>
              </NavLink>
            );
          })}
        </div>
      </div>
    </div>
  );
};

export default SidebarGroup;
