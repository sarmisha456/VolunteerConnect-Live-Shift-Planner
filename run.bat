@echo off
title VolunteerConnect - Live Shift Planner
cd /d "%~dp0"
if not exist .venv (
  py -m venv .venv
)
call .venv\Scripts\activate
py -m pip install --upgrade pip
py -m pip install -r requirements.txt
py manage.py migrate --run-syncdb
start "" http://127.0.0.1:8000
py manage.py runserver
pause
