import React from 'react';
import { describe, it, expect, beforeEach } from 'vitest';
import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import DashboardAttendanceCard from '../components/DashboardAttendanceCard';
import { resetMockAttendance } from './mswHandlers';

describe('DashboardAttendanceCard (C-14, C-15, HR-05, MEN-03, INT-21)', () => {
  beforeEach(() => {
    resetMockAttendance(false);
  });

  it('loads today status via MSW and punches in and out smoothly', async () => {
    const user = userEvent.setup();
    render(
      <MemoryRouter>
        <DashboardAttendanceCard historyPath="/hr/attendance" title="HR Punch Widget" />
      </MemoryRouter>
    );

    expect(await screen.findByText('HR Punch Widget')).toBeInTheDocument();
    expect(screen.getByText(/not punched in yet/i)).toBeInTheDocument();

    const punchInBtn = screen.getByRole('button', { name: /punch in/i });
    await user.click(punchInBtn);

    await waitFor(() => {
      expect(screen.getByText(/punched in \(active shift\)/i)).toBeInTheDocument();
    });

    const punchOutBtn = screen.getByRole('button', { name: /punch out/i });
    await user.click(punchOutBtn);

    await waitFor(() => {
      expect(screen.getByRole('button', { name: /punch in/i })).toBeInTheDocument();
    });
  });
});
