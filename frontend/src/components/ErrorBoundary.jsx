import React from 'react';
import { AlertTriangle, RefreshCw, Home } from 'lucide-react';

class ErrorBoundary extends React.Component {
  constructor(props) {
    super(props);
    this.state = { hasError: false, message: '' };
  }

  static getDerivedStateFromError(error) {
    return { hasError: true, message: error?.message || 'An unexpected application error occurred.' };
  }

  componentDidCatch(error, info) {
    console.error('Portal ErrorBoundary caught:', error, info);
  }

  render() {
    if (this.state.hasError) {
      return (
        <main className="min-h-screen bg-[#F6F5FC] flex items-center justify-center p-6">
          <div className="max-w-md w-full bg-white rounded-3xl border border-[#D7D3E9] shadow-lg p-8 text-center space-y-5">
            <div className="w-14 h-14 mx-auto rounded-2xl bg-[#ECEAF7] text-[#4C3D9F] flex items-center justify-center">
              <AlertTriangle className="w-7 h-7" />
            </div>
            <div className="inline-flex items-center px-3 py-1 rounded-full bg-[#ECEAF7] text-[#4C3D9F] text-xs font-bold">
              Error 500
            </div>
            <h1 className="text-2xl font-bold text-[#1A1536]">Something Went Wrong</h1>
            <p className="text-sm text-[#4A436B]">
              We hit an unexpected issue while rendering this page. Your session and data remain safe.
            </p>
            <div className="flex items-center justify-center gap-3 pt-2">
              <button
                type="button"
                onClick={() => window.location.reload()}
                className="inline-flex items-center space-x-1.5 px-4 py-2.5 rounded-xl bg-[#4C3D9F] hover:bg-[#3B2E82] text-white text-xs font-semibold shadow-sm transition-colors"
              >
                <RefreshCw className="w-4 h-4" />
                <span>Reload Page</span>
              </button>
              <a
                href="/"
                className="inline-flex items-center space-x-1.5 px-4 py-2.5 rounded-xl border border-[#BAB4DA] bg-[#F6F5FC] hover:bg-[#ECEAF7] text-[#4C3D9F] text-xs font-semibold transition-colors"
              >
                <Home className="w-4 h-4" />
                <span>Home</span>
              </a>
            </div>
          </div>
        </main>
      );
    }
    return this.props.children;
  }
}

export default ErrorBoundary;
