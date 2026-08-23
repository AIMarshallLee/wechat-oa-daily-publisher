@echo off
set ROOT=%~dp0
py -3 "%ROOT%scripts\init_customer.py" --data-dir "%ROOT%customer-data"
pause
