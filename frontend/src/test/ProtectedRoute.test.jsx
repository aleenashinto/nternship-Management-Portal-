import React from 'react';
import { describe, it, expect, vi } from 'vitest';
import { render, screen } from '@testing-library/react';
import { MemoryRouter, Routes, Route } from 'react-router-dom';
import ProtectedRoute from '../components/ProtectedRoute';

let mockAuthState = { user: null, loading: false };
vi.mock('../context/AuthContext', () => ({
  useAuth: () => mockAuthState,
}));

function renderWithRoutes(initialPath, allowedRoles) {
  return render(
    <MemoryRouter initialEntries={[initialPath]}>
      <Routes>
        <Route path="/login" element={<div>LOGIN_PAGE</div>} />
        <Route path="/change-password" element={<div>CHANGE_PASSWORD_PAGE</div>} />
        <Route path="/intern/dashboard" element={<div>INTERN_DASHBOARD</div>} />
        <Route path="/hr/dashboard" element={<div>HR_DASHBOARD</div>} />
        <Route element={<ProtectedRoute allowedRoles={allowedRoles} />}>
          <Route path="/admin/dashboard" element={<div>ADMIN_SECRET_CONTENT</div>} />
          <Route path="/hr/interns" element={<div>HR_INTERNS_CONTENT</div>} />
          <Route path="/mentor/dashboard" element={<div>MENTOR_DASHBOARD</div>} />
        </Route>
      </Routes>
    </MemoryRouter>
  );
}

describe('ProtectedRoute (C-04, C-06, C-07)', () => {
  it('redirects unauthenticated users to /login', () => {
    mockAuthState = { user: null, loading: false };
    renderWithRoutes('/admin/dashboard');
    expect(screen.getByText('LOGIN_PAGE')).toBeInTheDocument();
  });

  it('forces first-login password change before dashboard access (C-04)', () => {
    mockAuthState = { user: { role: 'INTERN', must_change_password: true }, loading: false };
    renderWithRoutes('/intern/dashboard');
    // Redirect check when visiting protected route
    mockAuthState = { user: { role: 'HR', must_change_password: true }, loading: false };
    renderWithRoutes('/hr/interns');
    expect(screen.getByText('CHANGE_PASSWORD_PAGE')).toBeInTheDocument();
  });

  it('blocks Intern from accessing /admin or /hr routes (C-07)', () => {
    mockAuthState = { user: { role: 'INTERN', must_change_password: false }, loading: false };
    renderWithRoutes('/admin/dashboard');
    expect(screen.getByText('INTERN_DASHBOARD')).toBeInTheDocument();
    expect(screen.queryByText('ADMIN_SECRET_CONTENT')).not.toBeInTheDocument();
  });

  it('allows Admin unrestricted access to all protected routes (ADM-01)', () => {
    mockAuthState = { user: { role: 'ADMIN', must_change_password: false }, loading: false };
    renderWithRoutes('/admin/dashboard', ['ADMIN']);
    expect(screen.getByText('ADMIN_SECRET_CONTENT')).toBeInTheDocument();
  });

  it('renders loading state while session hydrates', () => {
    mockAuthState = { user: null, loading: true };
    renderWithRoutes('/admin/dashboard');
    expect(screen.getByText(/loading session/i)).toBeInTheDocument();
  });
});
