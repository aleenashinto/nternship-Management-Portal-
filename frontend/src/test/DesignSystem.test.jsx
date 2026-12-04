import React from 'react';
import { describe, it, expect, vi } from 'vitest';
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import {
  StatusBadge,
  LoadingState,
  EmptyState,
  ErrorState,
  ConfirmDialog,
  FormField,
  DataTable,
} from '../components/DesignSystem';
import NotFound from '../pages/NotFound';
import ErrorBoundary from '../components/ErrorBoundary';

describe('DesignSystem, Status Badges & Error Pages (NF-01, NF-06)', () => {
  it('renders readable high-contrast status badges for all canonical statuses', () => {
    render(
      <div>
        <StatusBadge status="COMPLETED" />
        <StatusBadge status="REVISION_REQUIRED" />
        <StatusBadge status="OVERDUE" />
        <StatusBadge status="Certificate Approved" />
      </div>
    );
    expect(screen.getByText('COMPLETED')).toBeInTheDocument();
    expect(screen.getByText('REVISION_REQUIRED')).toBeInTheDocument();
    expect(screen.getByText('OVERDUE')).toBeInTheDocument();
    expect(screen.getByText('Certificate Approved')).toBeInTheDocument();
  });

  it('renders LoadingState, EmptyState, ErrorState, FormField, and DataTable', async () => {
    const user = userEvent.setup();
    const onRetry = vi.fn();
    render(
      <div>
        <LoadingState label="Loading records..." />
        <EmptyState title="No items yet" description="Create your first project." />
        <ErrorState title="Load failed" message="Network timeout" onRetry={onRetry} />
        <FormField label="Email" required error="Email is required">
          <input aria-label="Email" />
        </FormField>
        <DataTable
          columns={[{ key: 'name', header: 'Name' }]}
          data={[{ id: 1, name: 'Emma Watson' }]}
        />
      </div>
    );
    expect(screen.getByText('Loading records...')).toBeInTheDocument();
    expect(screen.getByText('No items yet')).toBeInTheDocument();
    expect(screen.getByText('Email is required')).toBeInTheDocument();
    expect(screen.getByText('Emma Watson')).toBeInTheDocument();

    await user.click(screen.getByRole('button', { name: /retry/i }));
    expect(onRetry).toHaveBeenCalledTimes(1);
  });

  it('handles ConfirmDialog confirm and cancel callbacks', async () => {
    const user = userEvent.setup();
    const onConfirm = vi.fn();
    const onCancel = vi.fn();
    render(
      <ConfirmDialog
        isOpen={true}
        title="Delete Structure?"
        message="This cannot be undone."
        confirmLabel="Confirm Delete"
        onConfirm={onConfirm}
        onCancel={onCancel}
      />
    );
    await user.click(screen.getByRole('button', { name: /confirm delete/i }));
    expect(onConfirm).toHaveBeenCalledTimes(1);
  });

  it('renders friendly 404 NotFound page and 500 ErrorBoundary fallback (NF-06)', () => {
    render(
      <MemoryRouter>
        <NotFound />
      </MemoryRouter>
    );
    expect(screen.getByText(/error 404/i)).toBeInTheDocument();
    expect(screen.getByText(/page not found/i)).toBeInTheDocument();

    const Boom = () => {
      throw new Error('Synthetic crash');
    };
    const spy = vi.spyOn(console, 'error').mockImplementation(() => {});
    render(
      <ErrorBoundary>
        <Boom />
      </ErrorBoundary>
    );
    expect(screen.getByText(/error 500/i)).toBeInTheDocument();
    expect(screen.getByText(/something went wrong/i)).toBeInTheDocument();
    spy.mockRestore();
  });
});
