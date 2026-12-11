@echo off
title BrandForge AI
echo Starting BrandForge AI (Frontend + Auto-managed FastAPI Backend)...
cd /d c:\GenAI\frontend
start "" http://localhost:5173
npm run dev -- --port 5173
pause
