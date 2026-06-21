@echo off
title AI Portfolio Backend
echo ========================================
echo  AI Portfolio Backend — Port 8765
echo ========================================
echo.
echo Installing dependencies...
python -m pip install fastapi uvicorn yfinance akshare pandas --proxy="" -q
echo.
echo Starting server at http://127.0.0.1:8765
echo API Docs at http://127.0.0.1:8765/docs
echo.
python main.py
pause
