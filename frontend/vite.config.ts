/// <reference types="vitest/config" />
import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import path from 'path'

export default defineConfig({
  plugins: [react()],
  resolve: {
    alias: {
      '@': path.resolve(__dirname, './src'),
    },
  },
  server: {
    port: 5173,
    proxy: {
      '/api': {
        target: 'http://127.0.0.1:8000',
        changeOrigin: true,
      },
      // GraphQL lives at the backend root, not under /api/v1, so the
      // dev server proxies it separately (same target as /api).
      '/graphql': {
        target: 'http://127.0.0.1:8000',
        changeOrigin: true,
      },
    },
  },
  build: {
    rollupOptions: {
      output: {
        // Split stable vendors out of the app chunk so they load once and
        // cache across deploys. Firebase is the heaviest dependency by far.
        // Vite 8 (Rolldown) only accepts manualChunks as a function, not
        // the object form Rollup allowed.
        manualChunks(id: string) {
          if (!id.includes('node_modules/')) return undefined
          if (
            id.includes('node_modules/react/') ||
            id.includes('node_modules/react-dom/') ||
            id.includes('node_modules/react-router-dom/') ||
            id.includes('node_modules/zustand/') ||
            id.includes('node_modules/@tanstack/react-query/')
          ) {
            return 'vendor-react'
          }
          if (id.includes('node_modules/firebase/')) return 'vendor-firebase'
          if (
            id.includes('node_modules/framer-motion/') ||
            id.includes('node_modules/lucide-react/') ||
            id.includes('node_modules/clsx/') ||
            id.includes('node_modules/tailwind-merge/') ||
            id.includes('node_modules/axios/')
          ) {
            return 'vendor-ui'
          }
          return undefined
        },
      },
    },
  },
  test: {
    environment: 'jsdom',
    globals: true,
    environmentOptions: {
      jsdom: {
        // Give jsdom a proper origin so localStorage/sessionStorage exist
        url: 'http://localhost:5173',
      },
    },
    setupFiles: ['./src/test/setup.ts'],
    // Inline axios through the Vite pipeline so vi.mock('axios') in each
    // test file gets a truly isolated module (otherwise the CJS dep is
    // shared across test files and only the first vi.mock factory wins).
    server: {
      deps: {
        inline: ['axios'],
      },
    },
    css: false,
    include: ['src/**/*.{test,spec}.{ts,tsx}'],
    env: {
      VITE_API_URL: 'http://localhost:8000/api/v1',
    },
    coverage: {
      provider: 'v8',
      reporter: ['text', 'html'],
      include: ['src/**/*.{ts,tsx}'],
      exclude: ['src/main.tsx', 'src/test/**'],
      // Gate, not just a report: CI fails if coverage drops below these.
      // Set a few points under the Dec 2026 actuals (lines 66, statements
      // 64, functions 54, branches 57) so normal churn passes but a PR
      // that lands untested code does not.
      thresholds: {
        lines: 60,
        statements: 58,
        functions: 50,
        branches: 52,
      },
    },
  },
})
