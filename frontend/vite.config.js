import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';
import { spawn } from 'node:child_process';
import net from 'node:net';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const backendDir = path.resolve(__dirname, '..', 'backend');
const pythonExe = path.join(backendDir, '.venv', 'Scripts', 'python.exe');

function isPortOpen(port, host = '127.0.0.1') {
  return new Promise((resolve) => {
    const socket = net.createConnection({ port, host });
    socket.setTimeout(600);
    socket.once('connect', () => {
      socket.destroy();
      resolve(true);
    });
    socket.once('timeout', () => {
      socket.destroy();
      resolve(false);
    });
    socket.once('error', () => resolve(false));
  });
}

function autoStartFastApiBackend() {
  let child = null;
  return {
    name: 'auto-start-fastapi-backend',
    async configureServer(server) {
      const alreadyRunning = await isPortOpen(8001);
      if (alreadyRunning) {
        server.config.logger.info('[BrandForge] FastAPI backend already running on 127.0.0.1:8001');
        return;
      }
      server.config.logger.info('[BrandForge] Auto-starting FastAPI backend on 127.0.0.1:8001...');
      child = spawn(pythonExe, ['-m', 'uvicorn', 'app.main:app', '--port', '8001'], {
        cwd: backendDir,
        stdio: 'inherit',
        windowsHide: true,
      });
      child.on('error', (err) => {
        server.config.logger.error(`[BrandForge] Failed to start backend: ${err.message}`);
      });
      const stopChild = () => {
        if (child && !child.killed) {
          child.kill();
          child = null;
        }
      };
      server.httpServer?.once('close', stopChild);
      process.once('exit', stopChild);
    },
  };
}

export default defineConfig({
  plugins: [react(), autoStartFastApiBackend()],
  server: {
    port: 5173,
    proxy: {
      '/api': {
        target: 'http://127.0.0.1:8001',
        changeOrigin: true,
      },
      '/assets': {
        target: 'http://127.0.0.1:8001',
        changeOrigin: true,
      },
    },
  },
});
