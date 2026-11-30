import React from 'react';
import { Navigate, Outlet, useLocation } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';

const ProtectedRoute = ({ allowedRoles }) => {
  const { user, loading } = useAuth();
  const location = useLocation();

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-slate-50">
        <div className="flex flex-col items-center space-y-3">
          <div className="w-10 h-10 border-4 border-blue-600 border-t-transparent rounded-full animate-spin"></div>
          <span className="text-sm font-medium text-gray-600">Loading session...</span>
        </div>
      </div>
    );
  }

  if (!user) {
    return <Navigate to="/login" replace />;
  }

  // Enforce mandatory first-login password change before accessing any dashboard
  const mustChange = Boolean(user.must_change_password || user.mustChangePassword);
  if (mustChange && location.pathname !== '/change-password') {
    return <Navigate to="/change-password" replace />;
  }

  const path = location.pathname;
  const userRole = String(user.role || '').toUpperCase();
  if (userRole === 'INTERN' && (path.startsWith('/hr') || path.startsWith('/mentor') || path.startsWith('/admin'))) {
    return <Navigate to="/intern/dashboard" replace />;
  }
  if (userRole === 'MENTOR' && (path.startsWith('/hr') || path.startsWith('/intern') || path.startsWith('/admin'))) {
    return <Navigate to="/mentor/dashboard" replace />;
  }
  if (userRole === 'HR' && (path.startsWith('/mentor') || path.startsWith('/intern') || path.startsWith('/admin'))) {
    return <Navigate to="/hr/dashboard" replace />;
  }

  if (allowedRoles && !allowedRoles.includes(userRole) && userRole !== 'ADMIN') {
    if (userRole === 'HR') return <Navigate to="/hr/dashboard" replace />;
    if (userRole === 'MENTOR') return <Navigate to="/mentor/dashboard" replace />;
    if (userRole === 'INTERN') return <Navigate to="/intern/dashboard" replace />;
    return <Navigate to="/login" replace />;
  }

  return <Outlet />;
};

export default ProtectedRoute;
