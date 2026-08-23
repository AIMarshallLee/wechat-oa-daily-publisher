@echo off
set ROOT=%~dp0
py -3 "%ROOT%scripts\doctor.py" --data-dir "%ROOT%customer-data"
pause
