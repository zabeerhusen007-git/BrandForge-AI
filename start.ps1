Write-Host "Starting BrandForge AI (Backend FastAPI + Frontend React)..." -ForegroundColor Cyan

Start-Process powershell -ArgumentList "-NoExit", "-Command", "Set-Location c:\GenAI\backend; .\.venv\Scripts\python.exe -m uvicorn app.main:app --port 8001"
Start-Process powershell -ArgumentList "-NoExit", "-Command", "Set-Location c:\GenAI\frontend; npm run dev"

Write-Host "Backend:  http://127.0.0.1:8001/docs" -ForegroundColor Green
Write-Host "Frontend: http://localhost:5173" -ForegroundColor Green
