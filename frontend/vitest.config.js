import { defineConfig } from 'vitest/config';
import react from '@vitejs/plugin-react';

export default defineConfig({
  plugins: [react()],
  test: {
    environment: 'jsdom',
    globals: true,
    setupFiles: ['./src/test/setup.js'],
    include: ['src/test/**/*.test.{js,jsx}'],
    coverage: {
      provider: 'v8',
      reporter: ['text', 'lcov', 'json-summary'],
      include: [
        'src/components/DesignSystem.jsx',
        'src/components/ProtectedRoute.jsx',
        'src/components/DashboardAttendanceCard.jsx',
        'src/components/ErrorBoundary.jsx',
        'src/components/Sidebar.jsx',
        'src/components/SidebarGroup.jsx',
        'src/config/navigationConfig.js',
        'src/pages/Login.jsx',
        'src/pages/NotFound.jsx',
      ],
      thresholds: {
        lines: 70,
        functions: 70,
        statements: 70,
      },
    },
  },
});
