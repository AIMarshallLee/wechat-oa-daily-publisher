@echo off
set ROOT=%~dp0
py -3 "%ROOT%scripts\build_client_package.py" --customer-data "%ROOT%customer-data"
echo.
echo 交付前请打开 references\DELIVERY_OPERATOR_PLAYBOOK.md，完成验收后再发送 dist\ 里的客户包。
pause
