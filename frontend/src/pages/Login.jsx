import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { useTheme } from '../context/ThemeContext';
import Logo from '../components/Logo';
import { GraduationCap, Shield, Award, Briefcase, KeyRound, AlertCircle } from 'lucide-react';

const Login = () => {
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');
  const [isSubmitting, setIsSubmitting] = useState(false);
  const { login } = useAuth();
  const { branding } = useTheme();
  const navigate = useNavigate();

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    setIsSubmitting(true);
    try {
      const userData = await login(username, password);
      if (userData.must_change_password || userData.mustChangePassword) {
        navigate('/change-password');
        return;
      }
      const roleUpper = String(userData.role || 'HR').toUpperCase();
      if (roleUpper === 'ADMIN') navigate('/admin/dashboard');
      else if (roleUpper === 'HR') navigate('/hr/dashboard');
      else if (roleUpper === 'MENTOR') navigate('/mentor/dashboard');
      else if (roleUpper === 'INTERN') navigate('/intern/dashboard');
      else navigate('/hr/dashboard');
    } catch (err) {
      setError(err.response?.data?.detail || 'Invalid username or password. Please try again.');
    } finally {
      setIsSubmitting(false);
    }
  };

  const setDemoCredentials = (u, p) => {
    setUsername(u);
    setPassword(p);
    setError('');
  };

  return (
    <main
      id="main-content"
      className="min-h-screen bg-gradient-to-br from-[#F6F5FC] via-white to-[#ECEAF7] flex items-center justify-center p-4"
    >
      <div className="w-full max-w-md bg-white rounded-3xl shadow-xl shadow-[#4C3D9F]/10 border border-[#D7D3E9] overflow-hidden">
        {/* Header */}
        <div className="bg-gradient-to-r from-[#4C3D9F] via-[#3B2E82] to-[#2D2266] px-8 py-8 text-white text-center">
          <div className="inline-flex items-center justify-center bg-white rounded-2xl px-6 py-2.5 mb-3 shadow-md ring-2 ring-white/30">
            <Logo variant="primary" size="lg" />
          </div>
          <h1 className="text-2xl font-bold tracking-tight">
            {branding?.site_name || 'Beat Internship Portal'}
          </h1>
          <p className="text-[#E8E6F3] text-xs mt-1">Role-Based Internship Management System</p>
        </div>

        {/* Form */}
        <div className="p-8">
          {error && (
            <div
              role="alert"
              className="mb-5 p-3 rounded-xl bg-red-50 border border-red-300 flex items-start space-x-2 text-xs text-red-800 font-semibold"
            >
              <AlertCircle className="w-4 h-4 shrink-0 mt-0.5" aria-hidden="true" />
              <span>{error}</span>
            </div>
          )}

          <form onSubmit={handleSubmit} className="space-y-4">
            <div>
              <label
                htmlFor="login-username"
                className="block text-xs font-bold text-slate-800 uppercase tracking-wider mb-1.5"
              >
                Username or Email
              </label>
              <input
                id="login-username"
                type="text"
                autoComplete="username"
                value={username}
                onChange={(e) => setUsername(e.target.value)}
                required
                placeholder="Enter your username or email"
                className="w-full px-4 py-2.5 rounded-xl border border-slate-300 text-sm text-slate-900 focus:outline-none focus:ring-2 focus:ring-blue-600/30 focus:border-blue-700 transition-all bg-white"
              />
            </div>

            <div>
              <label
                htmlFor="login-password"
                className="block text-xs font-bold text-slate-800 uppercase tracking-wider mb-1.5"
              >
                Password
              </label>
              <input
                id="login-password"
                type="password"
                autoComplete="current-password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                required
                placeholder="Enter your password"
                className="w-full px-4 py-2.5 rounded-xl border border-[#D7D3E9] text-sm text-[#1A1536] focus:outline-none focus:ring-2 focus:ring-[#4C3D9F]/30 focus:border-[#4C3D9F] transition-all bg-white"
              />
            </div>

            <button
              type="submit"
              disabled={isSubmitting}
              className="w-full mt-2 py-3 px-4 rounded-xl font-semibold text-sm text-white bg-[#4C3D9F] hover:bg-[#3B2E82] active:scale-[0.99] transition-all shadow-md shadow-[#4C3D9F]/25 flex items-center justify-center space-x-2 disabled:opacity-50"
            >
              <KeyRound className="w-4 h-4" aria-hidden="true" />
              <span>{isSubmitting ? 'Signing in...' : 'Sign In to Portal'}</span>
            </button>
          </form>

          {/* Quick Demo Logins */}
          <div className="mt-8 pt-6 border-t border-[#D7D3E9]">
            <span className="block text-xs font-bold uppercase tracking-wider text-[#4A436B] text-center mb-3">
              One-Click Demo Accounts
            </span>
            <div className="grid grid-cols-2 gap-2 text-xs">
              <button
                type="button"
                onClick={() => setDemoCredentials('hr_manager', 'hr123')}
                className="p-2.5 rounded-xl border border-[#D7D3E9] bg-[#F9F8FD] hover:bg-[#ECEAF7] hover:border-[#4C3D9F] text-left transition-all group"
              >
                <div className="flex items-center space-x-1.5 text-[#4C3D9F] font-bold mb-0.5">
                  <Award className="w-3.5 h-3.5" aria-hidden="true" />
                  <span>HR Manager</span>
                </div>
                <div className="text-xs text-[#4A436B] font-mono">hr_manager / hr123</div>
              </button>

              <button
                type="button"
                onClick={() => setDemoCredentials('lead_mentor', 'mentor123')}
                className="p-2.5 rounded-xl border border-[#D7D3E9] bg-[#F9F8FD] hover:bg-[#ECEAF7] hover:border-[#4C3D9F] text-left transition-all group"
              >
                <div className="flex items-center space-x-1.5 text-[#3B2E82] font-bold mb-0.5">
                  <Briefcase className="w-3.5 h-3.5" aria-hidden="true" />
                  <span>Mentor (Lead)</span>
                </div>
                <div className="text-xs text-[#4A436B] font-mono">lead_mentor / mentor123</div>
              </button>

              <button
                type="button"
                onClick={() => setDemoCredentials('intern_emma', 'intern123')}
                className="p-2.5 rounded-xl border border-[#D7D3E9] bg-[#F9F8FD] hover:bg-[#ECEAF7] hover:border-[#4C3D9F] text-left transition-all group"
              >
                <div className="flex items-center space-x-1.5 text-[#2D2266] font-bold mb-0.5">
                  <GraduationCap className="w-3.5 h-3.5" aria-hidden="true" />
                  <span>Intern (Emma)</span>
                </div>
                <div className="text-xs text-[#4A436B] font-mono">intern_emma / intern123</div>
              </button>

              <button
                type="button"
                onClick={() => setDemoCredentials('admin', 'admin123')}
                className="p-2.5 rounded-xl border border-[#D7D3E9] bg-[#F9F8FD] hover:bg-[#ECEAF7] hover:border-[#4C3D9F] text-left transition-all group"
              >
                <div className="flex items-center space-x-1.5 text-[#21184F] font-bold mb-0.5">
                  <Shield className="w-3.5 h-3.5" aria-hidden="true" />
                  <span>Administrator</span>
                </div>
                <div className="text-xs text-[#4A436B] font-mono">admin / admin123</div>
              </button>
            </div>
          </div>
        </div>
      </div>
    </main>
  );
};

export default Login;
