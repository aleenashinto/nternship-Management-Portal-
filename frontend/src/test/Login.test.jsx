import React from 'react';
import { describe, it, expect, vi } from 'vitest';
import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import Login from '../pages/Login';
import { AuthProvider } from '../context/AuthContext';
import { ThemeProvider } from '../context/ThemeContext';

const mockNavigate = vi.fn();
vi.mock('react-router-dom', async () => {
  const actual = await vi.importActual('react-router-dom');
  return { ...actual, useNavigate: () => mockNavigate };
});

function renderLogin() {
  return render(
    <ThemeProvider>
      <AuthProvider>
        <MemoryRouter>
          <Login />
        </MemoryRouter>
      </AuthProvider>
    </ThemeProvider>
  );
}

describe('Login Page (C-01, C-02, C-21)', () => {
  it('renders Beat branding, form fields, and one-click demo buttons', () => {
    renderLogin();
    expect(screen.getByLabelText(/username or email/i)).toBeInTheDocument();
    expect(screen.getByLabelText(/password/i)).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /sign in to portal/i })).toBeInTheDocument();
    expect(screen.getByText(/hr manager/i)).toBeInTheDocument();
    expect(screen.getByText(/mentor \(lead\)/i)).toBeInTheDocument();
    expect(screen.getByText(/administrator/i)).toBeInTheDocument();
  });

  it('fills demo credentials on click and logs in HR Manager via MSW', async () => {
    const user = userEvent.setup();
    renderLogin();

    await user.click(screen.getByRole('button', { name: /hr manager/i }));
    expect(screen.getByLabelText(/username or email/i)).toHaveValue('hr_manager');
    expect(screen.getByLabelText(/password/i)).toHaveValue('hr123');

    await user.click(screen.getByRole('button', { name: /sign in to portal/i }));
    await waitFor(() => {
      expect(mockNavigate).toHaveBeenCalledWith('/hr/dashboard');
    });
  });

  it('displays clear error message on invalid credentials (C-02)', async () => {
    const user = userEvent.setup();
    renderLogin();

    await user.type(screen.getByLabelText(/username or email/i), 'wrong_user');
    await user.type(screen.getByLabelText(/password/i), 'badpass');
    await user.click(screen.getByRole('button', { name: /sign in to portal/i }));

    expect(await screen.findByText(/invalid username or password/i)).toBeInTheDocument();
  });
});
