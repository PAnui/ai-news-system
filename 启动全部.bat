@echo off
title AI News System
cd /d D:\program\ai-news-system

netstat -ano | findstr ":6379" | findstr LISTENING >nul 2>&1
if errorlevel 1 (
    echo [1/4] start Redis...
    start "Redis" /D D:\program\redis cmd /k redis-server.exe
) else (
    echo [1/4] Redis already running, skip
)

netstat -ano | findstr ":3306" | findstr LISTENING >nul 2>&1
if errorlevel 1 (
    echo [2/4] start MySQL...
    start "MySQL" cmd /k "D:\program\mysql\bin\mysqld.exe --defaults-file=D:\program\mysql\my.ini"
    timeout /t 12 >nul
) else (
    echo [2/4] MySQL already running, skip
)

echo [3/4] start Backend...
start "Backend" cmd /k "cd /d D:\program\ai-news-system && .venv\Scripts\python.exe -m uvicorn main:app --reload --port 8000"

echo [4/4] start Frontend...
start "Frontend" cmd /k "set PATH=D:\node;%PATH% && cd /d D:\program\ai-news-system\xwzx-news && npm run dev"

echo.
echo Frontend: http://localhost:5173
echo Backend : http://127.0.0.1:8000/docs
echo.
pause
