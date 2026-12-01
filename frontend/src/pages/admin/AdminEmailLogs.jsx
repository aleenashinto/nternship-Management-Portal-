import React, { useState, useEffect } from 'react';
import api from '../../api/client';
import { Mail, RefreshCw, CheckCircle2, AlertCircle, Clock, Play } from 'lucide-react';

const AdminEmailLogs = () => {
  const [logs, setLogs] = useState([]);
  const [loading, setLoading] = useState(true);
  const [statusFilter, setStatusFilter] = useState('ALL');
  const [search, setSearch] = useState('');
  const [retryingId, setRetryingId] = useState(null);
  const [runningReminder, setRunningReminder] = useState(false);
  const [reminderBanner, setReminderBanner] = useState(null);

  const fetchLogs = async () => {
    try {
      setLoading(true);
      const params = {};
      if (statusFilter !== 'ALL') params.status = statusFilter;
      if (search.trim()) params.q = search.trim();
      const res = await api.get('/admin/email-logs/', { params });
      const raw = res.data?.results ?? res.data;
      setLogs(Array.isArray(raw) ? raw : []);
    } catch (err) {
      console.error('Failed to fetch email logs', err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchLogs();
  }, [statusFilter]);

  const handleRetry = async (logId) => {
    setRetryingId(logId);
    try {
      await api.post(`/admin/email-logs/${logId}/retry/`);
      await fetchLogs();
    } catch (err) {
      alert(err.response?.data?.detail || 'Retry failed.');
    } finally {
      setRetryingId(null);
    }
  };

  const handleRunReminderCheck = async () => {
    setRunningReminder(true);
    try {
      const res = await api.post('/reminders/check/', {});
      setReminderBanner(
        `Reminder sweep (${res.data.timezone}): checked ${res.data.checked} due on ${res.data.due_date}, sent ${res.data.sent}, skipped ${res.data.skipped_duplicates} duplicates, marked ${res.data.overdue_marked} overdue.`
      );
      await fetchLogs();
    } catch (err) {
      alert(err.response?.data?.detail || 'Failed to trigger reminder sweep.');
    } finally {
      setRunningReminder(false);
    }
  };

  return (
    <div className="space-y-6">
      <div className="bg-white p-6 rounded-2xl border border-gray-100 shadow-xs flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-xl font-bold text-gray-900 flex items-center gap-2">
            <Mail className="w-5 h-5 text-blue-600" />
            <span>Email Delivery Logs & Retry Console</span>
          </h1>
          <p className="text-sm text-gray-600 mt-1">
            Audit de-duplicated domain-event emails (`EmailLog`) and retry failed deliveries.
          </p>
        </div>

        <button
          type="button"
          onClick={handleRunReminderCheck}
          disabled={runningReminder}
          className="inline-flex items-center space-x-1.5 px-4 py-2 rounded-xl bg-emerald-600 hover:bg-emerald-700 disabled:opacity-50 text-white text-xs font-semibold"
        >
          <Play className="w-3.5 h-3.5" />
          <span>{runningReminder ? 'Running Sweep...' : 'Run 09:00 AM Reminder Sweep'}</span>
        </button>
      </div>

      {reminderBanner && (
        <div className="p-4 rounded-xl bg-emerald-50 border border-emerald-200 text-xs font-semibold text-emerald-800">
          {reminderBanner}
        </div>
      )}

      <div className="bg-white p-4 rounded-2xl border border-gray-100 shadow-xs flex flex-col sm:flex-row items-center justify-between gap-3">
        <div className="flex bg-slate-100 p-1 rounded-xl text-xs font-semibold">
          {['ALL', 'SENT', 'FAILED', 'LOGGED'].map((tab) => (
            <button
              key={tab}
              type="button"
              onClick={() => setStatusFilter(tab)}
              className={`px-3 py-1.5 rounded-lg transition-all ${
                statusFilter === tab ? 'bg-white text-gray-900 shadow-xs' : 'text-gray-600 hover:text-gray-900'
              }`}
            >
              {tab}
            </button>
          ))}
        </div>

        <form
          onSubmit={(e) => {
            e.preventDefault();
            fetchLogs();
          }}
          className="flex gap-2"
        >
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search email, subject, or event_id..."
            className="px-3 py-2 border border-gray-200 rounded-xl text-xs w-64"
          />
          <button
            type="submit"
            className="px-3.5 py-2 rounded-xl bg-blue-600 text-white text-xs font-semibold hover:bg-blue-700"
          >
            Search
          </button>
        </form>
      </div>

      <div className="bg-white rounded-2xl border border-gray-100 shadow-xs overflow-hidden">
        {loading ? (
          <div className="p-12 text-center text-gray-500">Loading email logs...</div>
        ) : logs.length === 0 ? (
          <div className="p-12 text-center text-gray-400">No email logs found.</div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="bg-slate-50 text-gray-500 text-xs font-semibold uppercase tracking-wider border-b border-gray-100">
                <tr>
                  <th className="px-5 py-3.5">Recipient</th>
                  <th className="px-5 py-3.5">Subject & Event ID</th>
                  <th className="px-5 py-3.5">Status</th>
                  <th className="px-5 py-3.5">Retries & Timestamp</th>
                  <th className="px-5 py-3.5 text-right">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-100">
                {logs.map((log) => (
                  <tr key={log.id} className="hover:bg-slate-50/70">
                    <td className="px-5 py-3.5">
                      <div className="font-semibold text-gray-900 text-xs">{log.recipient_name}</div>
                      <div className="text-[11px] text-gray-500 font-mono">{log.recipient_email}</div>
                    </td>
                    <td className="px-5 py-3.5">
                      <div className="font-medium text-gray-900 text-xs">{log.subject}</div>
                      <div className="text-[11px] font-mono text-gray-400 mt-0.5">{log.event_id}</div>
                      {log.error_message && (
                        <div className="text-[11px] text-rose-600 mt-1">{log.error_message}</div>
                      )}
                    </td>
                    <td className="px-5 py-3.5">
                      {log.status === 'SENT' ? (
                        <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-semibold bg-emerald-50 text-emerald-700">
                          <CheckCircle2 className="w-3.5 h-3.5 mr-1" />
                          SENT
                        </span>
                      ) : log.status === 'FAILED' ? (
                        <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-semibold bg-rose-50 text-rose-700">
                          <AlertCircle className="w-3.5 h-3.5 mr-1" />
                          FAILED
                        </span>
                      ) : (
                        <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-semibold bg-slate-100 text-slate-700">
                          <Clock className="w-3.5 h-3.5 mr-1" />
                          {log.status}
                        </span>
                      )}
                    </td>
                    <td className="px-5 py-3.5 text-xs text-gray-600">
                      <div>Retries: {log.retry_count ?? 0}</div>
                      <div className="text-[11px] text-gray-400">
                        {new Date(log.last_attempt_at || log.sent_at).toLocaleString()}
                      </div>
                    </td>
                    <td className="px-5 py-3.5 text-right">
                      <button
                        type="button"
                        onClick={() => handleRetry(log.id)}
                        disabled={retryingId === log.id}
                        className="inline-flex items-center space-x-1 px-3 py-1.5 rounded-lg bg-blue-50 hover:bg-blue-100 text-blue-700 text-xs font-semibold disabled:opacity-50"
                      >
                        <RefreshCw className={`w-3.5 h-3.5 ${retryingId === log.id ? 'animate-spin' : ''}`} />
                        <span>{retryingId === log.id ? 'Retrying...' : 'Retry'}</span>
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
};

export default AdminEmailLogs;
