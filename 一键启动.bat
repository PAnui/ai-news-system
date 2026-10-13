@echo off
title AI News System

echo [1/3] Starting Redis...
start "Redis" /D "D:\Project\Redis" redis-server.exe

echo [2/3] Starting FastAPI backend...
start "FastAPI" cmd /k "cd /d D:\Project\FASTAPI\AI_newsystem & D:\Users\1\anaconda3\python.exe -m uvicorn main:app --reload"

echo [3/3] Starting Vue frontend...
start "Vue" cmd /k "cd /d D:\Project\FASTAPI\AI_newsystem\xwzx-news & npm run dev"

echo.
echo Waiting 5 seconds...
ping -n 6 127.0.0.1 >nul

echo.
echo ========================================
echo  Frontend: http://localhost:5173
echo  Backend:  http://127.0.0.1:8000/docs
echo ========================================
echo.
pause
