import React from 'react';
import { Link } from 'react-router-dom';
import Logo from '../components/Logo';
import { Home, ArrowLeft } from 'lucide-react';

const NotFound = () => (
  <main className="min-h-screen bg-[#F6F5FC] flex items-center justify-center p-6">
    <div className="max-w-md w-full bg-white rounded-3xl border border-[#D7D3E9] shadow-lg p-8 text-center space-y-5">
      <div className="flex justify-center">
        <Logo variant="auto" size="md" />
      </div>
      <div className="inline-flex items-center px-3 py-1 rounded-full bg-[#ECEAF7] text-[#4C3D9F] text-xs font-bold">
        Error 404
      </div>
      <h1 className="text-2xl font-bold text-[#1A1536]">Page Not Found</h1>
      <p className="text-sm text-[#4A436B]">
        The page you requested does not exist or has moved. Use the buttons below to return safely to your portal workspace.
      </p>
      <div className="flex items-center justify-center gap-3 pt-2">
        <button
          type="button"
          onClick={() => window.history.back()}
          className="inline-flex items-center space-x-1.5 px-4 py-2.5 rounded-xl border border-[#BAB4DA] bg-[#F6F5FC] hover:bg-[#ECEAF7] text-[#4C3D9F] text-xs font-semibold transition-colors"
        >
          <ArrowLeft className="w-4 h-4" />
          <span>Go Back</span>
        </button>
        <Link
          to="/"
          className="inline-flex items-center space-x-1.5 px-4 py-2.5 rounded-xl bg-[#4C3D9F] hover:bg-[#3B2E82] text-white text-xs font-semibold shadow-sm transition-colors"
        >
          <Home className="w-4 h-4" />
          <span>Back to Dashboard</span>
        </Link>
      </div>
    </div>
  </main>
);

export default NotFound;
