@echo off
set /p KEYWORD_FILE=请输入词表绝对路径（CSV/XLSX/TXT/MD）：
set ROOT=%~dp0
py -3 "%ROOT%scripts\import_keywords.py" --input "%KEYWORD_FILE%" --customer-data "%ROOT%customer-data" --preview
pause
