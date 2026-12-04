import React from 'react';
import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import Sidebar from '../components/Sidebar';
import { ThemeProvider } from '../context/ThemeContext';

let mockUser = { username: 'admin', full_name: 'System Admin', role: 'ADMIN' };
vi.mock('../context/AuthContext', () => ({
  useAuth: () => ({ user: mockUser }),
}));

function renderSidebar({ initialPath = '/admin/dashboard', allowMultipleOpen = false, isOpen = false, onClose = vi.fn() } = {}) {
  return render(
    <ThemeProvider>
      <MemoryRouter initialEntries={[initialPath]}>
        <Sidebar isOpen={isOpen} onClose={onClose} allowMultipleOpen={allowMultipleOpen} />
      </MemoryRouter>
    </ThemeProvider>
  );
}

describe('Collapsible Accordion Sidebar & SidebarGroup', () => {
  beforeEach(() => {
    window.localStorage.clear();
    mockUser = { username: 'admin', full_name: 'System Admin', role: 'ADMIN' };
  });

  it('auto-opens the group matching the active route and updates aria-expanded on toggle', async () => {
    const user = userEvent.setup();
    renderSidebar({ initialPath: '/admin/structures' });

    const adminHeader = screen.getByRole('button', { name: /admin module/i });
    const hrHeader = screen.getByRole('button', { name: /hr module/i });

    // Active route (/admin/structures) is inside Admin Module -> expanded automatically
    expect(adminHeader).toHaveAttribute('aria-expanded', 'true');
    expect(hrHeader).toHaveAttribute('aria-expanded', 'false');

    // Clicking HR Module opens it and collapses Admin Module (accordion default)
    await user.click(hrHeader);
    expect(hrHeader).toHaveAttribute('aria-expanded', 'true');
    expect(adminHeader).toHaveAttribute('aria-expanded', 'false');

    // Clicking HR Module again collapses it
    await user.click(hrHeader);
    expect(hrHeader).toHaveAttribute('aria-expanded', 'false');
  });

  it('supports allowMultipleOpen prop when enabled', async () => {
    const user = userEvent.setup();
    renderSidebar({ initialPath: '/admin/dashboard', allowMultipleOpen: true });

    const adminHeader = screen.getByRole('button', { name: /admin module/i });
    const mentorHeader = screen.getByRole('button', { name: /mentor module/i });

    expect(adminHeader).toHaveAttribute('aria-expanded', 'true');
    await user.click(mentorHeader);
    expect(adminHeader).toHaveAttribute('aria-expanded', 'true');
    expect(mentorHeader).toHaveAttribute('aria-expanded', 'true');
  });

  it('persists open/closed group state across remount via localStorage', async () => {
    const user = userEvent.setup();
    const { unmount } = renderSidebar({ initialPath: '/unknown-neutral-route' });

    const internHeader = screen.getByRole('button', { name: /intern module/i });
    await user.click(internHeader);
    expect(internHeader).toHaveAttribute('aria-expanded', 'true');
    unmount();

    // Remount -> Intern Module remains expanded from localStorage
    renderSidebar({ initialPath: '/unknown-neutral-route' });
    expect(screen.getByRole('button', { name: /intern module/i })).toHaveAttribute('aria-expanded', 'true');
  });

  it('renders only role-allowed groups for HR, Mentor, and Intern', () => {
    // HR role
    mockUser = { username: 'hr_manager', role: 'HR' };
    const { unmount: u1 } = renderSidebar({ initialPath: '/hr/dashboard' });
    expect(screen.getByRole('button', { name: /hr module/i })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /hr management/i })).toBeInTheDocument();
    expect(screen.queryByRole('button', { name: /admin module/i })).not.toBeInTheDocument();
    expect(screen.queryByRole('button', { name: /mentor module/i })).not.toBeInTheDocument();
    u1();

    // Mentor role
    mockUser = { username: 'lead_mentor', role: 'MENTOR' };
    const { unmount: u2 } = renderSidebar({ initialPath: '/mentor/dashboard' });
    expect(screen.getByRole('button', { name: /mentor module/i })).toBeInTheDocument();
    expect(screen.queryByRole('button', { name: /hr module/i })).not.toBeInTheDocument();
    expect(screen.queryByRole('button', { name: /intern module/i })).not.toBeInTheDocument();
    u2();

    // Intern role
    mockUser = { username: 'intern_emma', role: 'INTERN' };
    renderSidebar({ initialPath: '/intern/dashboard' });
    expect(screen.getByRole('button', { name: /intern module/i })).toBeInTheDocument();
    expect(screen.queryByRole('button', { name: /admin module/i })).not.toBeInTheDocument();
    expect(screen.queryByRole('button', { name: /mentor module/i })).not.toBeInTheDocument();
  });

  it('supports icon-only collapsed flyout mode with Escape to close & closes mobile drawer on link click', async () => {
    const user = userEvent.setup();
    const onClose = vi.fn();
    renderSidebar({ initialPath: '/admin/dashboard', isOpen: false, onClose });

    // Collapse to icon-only mode
    await user.click(screen.getByRole('button', { name: /collapse sidebar/i }));
    const mentorIconBtn = screen.getByRole('button', { name: /mentor module/i });
    await user.click(mentorIconBtn);
    expect(mentorIconBtn).toHaveAttribute('aria-expanded', 'true');
    expect(screen.getByRole('link', { name: /create projects/i })).toBeInTheDocument();

    // Press Escape to close flyout
    await user.keyboard('{Escape}');
    expect(mentorIconBtn).toHaveAttribute('aria-expanded', 'false');

    // Expand back and tap a link -> triggers onClose (for mobile drawer)
    await user.click(screen.getByRole('button', { name: /expand sidebar/i }));
    await user.click(screen.getByRole('link', { name: /admin dashboard/i }));
    expect(onClose).toHaveBeenCalled();
  });
});
