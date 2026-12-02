import { defineConfig, loadEnv } from 'vite';
import react from '@vitejs/plugin-react';

export default defineConfig(({ command, mode }) => {
  const { VERCEL_ENV } = loadEnv(mode, '.', 'VERCEL_');
  return {
    define: {
      __FICTIONAL_INTAKE_ENABLED__: VERCEL_ENV
        ? VERCEL_ENV === 'preview'
        : command === 'serve' || mode === 'preview',
    },
    plugins: [react()],
    server: {
      port: 3000,
      proxy: {
        '/api': 'http://localhost:8000',
        '/ws': {
          target: 'http://localhost:8000',
          ws: true,
        },
      },
    },
  };
});
