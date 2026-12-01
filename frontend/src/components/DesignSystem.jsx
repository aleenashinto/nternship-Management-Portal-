import React from 'react';

/**
 * Reusable WCAG AA Accessible Design System Primitives (Phase 0 SYS-04)
 * - Minimum 16px body text foundation (--base-font-size: 16px)
 * - High-contrast slate colors meeting >= 4.5:1 contrast ratio
 * - Reusable StatusBadge, FormField, and DataTable components
 */

const BADGE_VARIANTS = {
  ACTIVE: 'bg-emerald-50 text-emerald-800 border-emerald-300',
  PRESENT: 'bg-emerald-50 text-emerald-800 border-emerald-300',
  COMPLETED: 'bg-emerald-50 text-emerald-800 border-emerald-300',
  APPROVED: 'bg-emerald-50 text-emerald-800 border-emerald-300',
  ONGOING: 'bg-blue-50 text-blue-800 border-blue-300',
  IN_PROGRESS: 'bg-blue-50 text-blue-800 border-blue-300',
  ASSIGNED: 'bg-indigo-50 text-indigo-800 border-indigo-300',
  SCHEDULED: 'bg-indigo-50 text-indigo-800 border-indigo-300',
  SUBMITTED: 'bg-amber-50 text-amber-900 border-amber-300',
  UNDER_REVIEW: 'bg-amber-50 text-amber-900 border-amber-300',
  PENDING: 'bg-amber-50 text-amber-900 border-amber-300',
  REVISION_REQUIRED: 'bg-rose-50 text-rose-800 border-rose-300',
  OVERDUE: 'bg-rose-50 text-rose-800 border-rose-300',
  REJECTED: 'bg-rose-50 text-rose-800 border-rose-300',
  TERMINATED: 'bg-rose-50 text-rose-800 border-rose-300',
  INACTIVE: 'bg-slate-100 text-slate-800 border-slate-300',
  NOT_STARTED: 'bg-slate-100 text-slate-800 border-slate-300',
};

export const StatusBadge = ({ status, label, className = '' }) => {
  const key = String(status || 'ACTIVE')
    .trim()
    .toUpperCase()
    .replace(/\s+/g, '_');
  const badgeStyle = BADGE_VARIANTS[key] || 'bg-slate-100 text-slate-800 border-slate-300';

  return (
    <span
      className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-bold border ${badgeStyle} ${className}`}
    >
      {label || status || 'Active'}
    </span>
  );
};

export const FormField = ({
  label,
  id,
  required = false,
  error = '',
  hint = '',
  children,
  className = '',
}) => (
  <div className={`space-y-1.5 ${className}`}>
    {label && (
      <label
        htmlFor={id}
        className="block text-xs font-bold text-slate-800 tracking-wide"
      >
        {label}
        {required && <span className="text-rose-600 ml-0.5">*</span>}
      </label>
    )}
    {children}
    {hint && !error && (
      <p className="text-xs text-slate-600">{hint}</p>
    )}
    {error && (
      <p className="text-xs font-semibold text-rose-700" role="alert">
        {error}
      </p>
    )}
  </div>
);

export const LoadingState = ({ label = 'Loading data...' }) => (
  <div
    role="status"
    aria-live="polite"
    className="flex flex-col items-center justify-center p-12 bg-white rounded-2xl border border-slate-200 space-y-3"
  >
    <div className="w-8 h-8 border-4 border-blue-700 border-t-transparent rounded-full animate-spin" aria-hidden="true" />
    <span className="text-sm font-semibold text-slate-800">{label}</span>
  </div>
);

export const EmptyState = ({ title = 'No records found', description = '', action = null }) => (
  <div className="p-12 text-center bg-white rounded-2xl border border-slate-200 space-y-2">
    <h3 className="text-base font-bold text-slate-900">{title}</h3>
    {description && <p className="text-sm text-slate-700 max-w-md mx-auto">{description}</p>}
    {action && <div className="pt-2">{action}</div>}
  </div>
);

export const ErrorState = ({ message = 'Something went wrong while loading data.', onRetry = null }) => (
  <div
    role="alert"
    className="p-6 bg-rose-50 rounded-2xl border border-rose-300 text-rose-900 flex flex-col sm:flex-row sm:items-center justify-between gap-4"
  >
    <div className="text-sm font-semibold">{message}</div>
    {onRetry && (
      <button
        type="button"
        onClick={onRetry}
        className="px-4 py-2 rounded-xl bg-rose-700 hover:bg-rose-800 text-white text-xs font-bold shrink-0"
      >
        Retry
      </button>
    )}
  </div>
);

export const ConfirmDialog = ({
  isOpen,
  title = 'Confirm Action',
  message = 'Are you sure you want to proceed?',
  confirmLabel = 'Confirm',
  cancelLabel = 'Cancel',
  variant = 'danger',
  onConfirm,
  onCancel,
}) => {
  if (!isOpen) return null;
  return (
    <div
      className="fixed inset-0 z-50 bg-black/55 backdrop-blur-xs flex items-center justify-center p-4"
      role="dialog"
      aria-modal="true"
      aria-label={title}
    >
      <div className="bg-white rounded-2xl border border-slate-200 shadow-2xl max-w-md w-full p-6 space-y-4">
        <h3 className="text-lg font-bold text-slate-900">{title}</h3>
        <p className="text-sm text-slate-700 leading-relaxed">{message}</p>
        <div className="flex justify-end space-x-2.5 pt-2">
          <button
            type="button"
            onClick={onCancel}
            className="px-4 py-2 rounded-xl border border-slate-300 text-slate-800 text-sm font-semibold hover:bg-slate-100"
          >
            {cancelLabel}
          </button>
          <button
            type="button"
            onClick={onConfirm}
            className={`px-4 py-2 rounded-xl text-white text-sm font-semibold ${
              variant === 'danger' ? 'bg-rose-700 hover:bg-rose-800' : 'bg-blue-700 hover:bg-blue-800'
            }`}
          >
            {confirmLabel}
          </button>
        </div>
      </div>
    </div>
  );
};

export const DataTable = ({
  columns = [],
  data = [],
  keyField = 'id',
  emptyMessage = 'No records available.',
  loading = false,
}) => {
  if (loading) {
    return (
      <div className="p-10 text-center text-sm font-medium text-slate-700 bg-white rounded-2xl border border-slate-200">
        Loading records...
      </div>
    );
  }

  return (
    <div className="bg-white rounded-2xl border border-slate-200 shadow-xs overflow-hidden">
      <div className="overflow-x-auto">
        <table className="w-full text-left text-sm">
          <thead className="bg-slate-100 text-slate-800 text-xs font-bold uppercase tracking-wider border-b border-slate-200">
            <tr>
              {columns.map((col) => (
                <th
                  key={col.key || col.header}
                  className={`px-5 py-3.5 ${col.align === 'right' ? 'text-right' : 'text-left'}`}
                >
                  {col.header}
                </th>
              ))}
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-200 text-slate-900">
            {data.length === 0 ? (
              <tr>
                <td
                  colSpan={Math.max(1, columns.length)}
                  className="px-5 py-10 text-center text-sm font-semibold text-slate-700"
                >
                  {emptyMessage}
                </td>
              </tr>
            ) : (
              data.map((row, idx) => (
                <tr
                  key={row[keyField] ?? idx}
                  className="hover:bg-slate-50/90 transition-colors"
                >
                  {columns.map((col) => (
                    <td
                      key={col.key || col.header}
                      className={`px-5 py-3.5 ${col.align === 'right' ? 'text-right' : 'text-left'}`}
                    >
                      {typeof col.render === 'function'
                        ? col.render(row, idx)
                        : row[col.key]}
                    </td>
                  ))}
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
};
