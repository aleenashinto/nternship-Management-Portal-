import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import api from '../../api/client';
import { Bell, CheckCheck, MailOpen, Mail, Search, ExternalLink, Clock } from 'lucide-react';

const NotificationCenter = () => {
  const [notifications, setNotifications] = useState([]);
  const [loading, setLoading] = useState(true);
  const [readFilter, setReadFilter] = useState('ALL'); // ALL | UNREAD | READ
  const [typeFilter, setTypeFilter] = useState('ALL');
  const [search, setSearch] = useState('');
  const navigate = useNavigate();

  const fetchNotifications = async () => {
    try {
      setLoading(true);
      const params = {};
      if (readFilter === 'UNREAD') params.is_read = 'false';
      if (readFilter === 'READ') params.is_read = 'true';
      if (typeFilter !== 'ALL') params.type = typeFilter;
      if (search.trim()) params.q = search.trim();
      const res = await api.get('/notifications/', { params });
      const raw = res.data?.results ?? res.data;
      setNotifications(Array.isArray(raw) ? raw : []);
    } catch (err) {
      console.error('Failed to load notifications', err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchNotifications();
  }, [readFilter, typeFilter]);

  const handleSearchSubmit = (e) => {
    e.preventDefault();
    fetchNotifications();
  };

  const handleToggleRead = async (notif) => {
    const endpoint = notif.is_read
      ? `/notifications/${notif.id}/mark-unread/`
      : `/notifications/${notif.id}/mark-read/`;
    await api.post(endpoint);
    setNotifications((prev) =>
      prev.map((n) => (n.id === notif.id ? { ...n, is_read: !notif.is_read } : n))
    );
  };

  const handleMarkAllRead = async () => {
    await api.post('/notifications/mark-all-read/');
    setNotifications((prev) => prev.map((n) => ({ ...n, is_read: true })));
  };

  const unreadCount = notifications.filter((n) => !n.is_read).length;

  return (
    <div className="space-y-6">
      <div className="bg-white p-6 rounded-2xl border border-gray-100 shadow-xs flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-xl font-bold text-gray-900 flex items-center gap-2">
            <Bell className="w-5 h-5 text-blue-600" />
            <span>Notification Centre</span>
          </h1>
          <p className="text-sm text-gray-600 mt-1">
            Your complete in-portal notification history synced with email alerts.
          </p>
        </div>

        <button
          type="button"
          onClick={handleMarkAllRead}
          disabled={unreadCount === 0}
          className="inline-flex items-center space-x-1.5 px-4 py-2 rounded-xl bg-blue-600 hover:bg-blue-700 disabled:opacity-50 text-white text-xs font-semibold transition-colors"
        >
          <CheckCheck className="w-4 h-4" />
          <span>Mark All Read ({unreadCount})</span>
        </button>
      </div>

      {/* Filters */}
      <div className="bg-white p-4 rounded-2xl border border-gray-100 shadow-xs flex flex-col md:flex-row gap-3 items-stretch md:items-center justify-between">
        <div className="flex bg-slate-100 p-1 rounded-xl text-xs font-semibold">
          {['ALL', 'UNREAD', 'READ'].map((tab) => (
            <button
              key={tab}
              type="button"
              onClick={() => setReadFilter(tab)}
              className={`px-3.5 py-1.5 rounded-lg transition-all ${
                readFilter === tab ? 'bg-white text-gray-900 shadow-xs' : 'text-gray-600 hover:text-gray-900'
              }`}
            >
              {tab}
            </button>
          ))}
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <select
            value={typeFilter}
            onChange={(e) => setTypeFilter(e.target.value)}
            className="px-3 py-2 border border-gray-200 rounded-xl text-xs font-medium text-gray-700 bg-white"
          >
            <option value="ALL">All Categories</option>
            <option value="REGISTRATION">Account Registration</option>
            <option value="MENTOR_ASSIGNED">Mentor Assignment</option>
            <option value="PROJECT_ASSIGNED">Project Assigned</option>
            <option value="SUBMISSION">Submissions</option>
            <option value="EVALUATION">Evaluations</option>
            <option value="EXTENSION_REQUEST">Extension Requests</option>
            <option value="EXTENSION_RESPONSE">Extension Decisions</option>
            <option value="PRESENTATION">Presentations</option>
            <option value="MENTOR_NOTE">Mentor Notes</option>
            <option value="DEADLINE_REMINDER">Deadline Reminders</option>
            <option value="DEADLINE_OVERDUE">Overdue Alerts</option>
            <option value="CERTIFICATE_STATUS">Certificates</option>
          </select>

          <form onSubmit={handleSearchSubmit} className="relative">
            <Search className="w-4 h-4 text-gray-400 absolute left-3 top-2.5" />
            <input
              type="text"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Search notifications..."
              className="pl-9 pr-3 py-2 border border-gray-200 rounded-xl text-xs w-56 focus:outline-none focus:ring-2 focus:ring-blue-500/20"
            />
          </form>
        </div>
      </div>

      {/* History List */}
      <div className="bg-white rounded-2xl border border-gray-100 shadow-xs divide-y divide-gray-100">
        {loading ? (
          <div className="p-12 text-center text-gray-500">Loading notifications...</div>
        ) : notifications.length === 0 ? (
          <div className="p-12 text-center text-gray-400">No notifications matching your filters.</div>
        ) : (
          notifications.map((notif) => (
            <div
              key={notif.id}
              className={`p-5 flex flex-col sm:flex-row sm:items-start justify-between gap-4 transition-colors ${
                !notif.is_read ? 'bg-blue-50/40 border-l-4 border-blue-600' : 'hover:bg-slate-50/70'
              }`}
            >
              <div className="space-y-1.5 flex-1">
                <div className="flex flex-wrap items-center gap-2">
                  <span className="px-2 py-0.5 rounded-md bg-slate-100 text-slate-700 text-[11px] font-semibold">
                    {notif.notification_type}
                  </span>
                  {!notif.is_read && (
                    <span className="px-2 py-0.5 rounded-full bg-blue-100 text-blue-800 text-[11px] font-bold">
                      Unread
                    </span>
                  )}
                  <span className="text-xs text-gray-500 inline-flex items-center gap-1">
                    <Clock className="w-3.5 h-3.5" />
                    {new Date(notif.created_at).toLocaleString()}
                  </span>
                </div>
                <h3 className={`text-sm ${!notif.is_read ? 'font-bold text-gray-900' : 'font-semibold text-gray-800'}`}>
                  {notif.title}
                </h3>
                <p className="text-sm text-gray-600 leading-relaxed">{notif.message}</p>
              </div>

              <div className="flex items-center gap-2 shrink-0">
                <button
                  type="button"
                  onClick={() => handleToggleRead(notif)}
                  className="inline-flex items-center space-x-1 px-3 py-1.5 rounded-lg border border-gray-200 text-xs font-medium text-gray-700 hover:bg-gray-100"
                >
                  {notif.is_read ? <Mail className="w-3.5 h-3.5" /> : <MailOpen className="w-3.5 h-3.5" />}
                  <span>{notif.is_read ? 'Mark Unread' : 'Mark Read'}</span>
                </button>
                {notif.link && (
                  <button
                    type="button"
                    onClick={() => navigate(notif.link)}
                    className="inline-flex items-center space-x-1 px-3 py-1.5 rounded-lg bg-blue-50 text-blue-700 hover:bg-blue-100 text-xs font-semibold"
                  >
                    <span>Open</span>
                    <ExternalLink className="w-3.5 h-3.5" />
                  </button>
                )}
              </div>
            </div>
          ))
        )}
      </div>
    </div>
  );
};

export default NotificationCenter;
