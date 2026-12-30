@echo off
rem Checks the site, then opens it in your browser as it will look on GitHub Pages.
cd /d "%~dp0"
title Diecast Wiki - local test
where python >nul 2>nul && (python tools\serve.py --check & goto :end)
where py >nul 2>nul && (py tools\serve.py --check & goto :end)
echo Python was not found. Install it from https://www.python.org/downloads/ and run this again.
:end
pause
