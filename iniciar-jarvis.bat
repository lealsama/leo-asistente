@echo off
rem Arranca Jarvis-Leonel a mano (con ventana, para ver lo que oye).
chcp 65001 >nul
set PYTHONIOENCODING=utf-8
cd /d "%~dp0"
".venv\Scripts\python.exe" jarvis.py %*
pause
