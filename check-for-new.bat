@echo off
rem Looks for new cars at every source, shows what is new, and asks before putting it on the website.
cd /d "%~dp0"
title Diecast Wiki - check for new cars
chcp 65001 >nul
set PYTHONIOENCODING=utf-8
where node >nul 2>nul || (echo Node.js was not found. Install it from https://nodejs.org/ and run this again. & goto :end)
set PY=
where python >nul 2>nul && set PY=python
if not defined PY where py >nul 2>nul && set PY=py
if not defined PY (echo Python was not found. Install it from https://www.python.org/downloads/ and run this again. & goto :end)
%PY% -m pip install -q --disable-pip-version-check -r requirements.txt
echo This can take a while. You can keep using your computer; leave this window open.
%PY% tools\update.py --ask
:end
pause
