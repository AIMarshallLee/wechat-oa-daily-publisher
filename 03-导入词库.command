#!/bin/zsh
ROOT="$(cd "$(dirname "$0")" && pwd)"
echo "请把词表文件拖入这个窗口后按回车（支持 CSV/XLSX/TXT/MD）："
read KEYWORD_FILE
python3 "$ROOT/scripts/import_keywords.py" --input "$KEYWORD_FILE" --customer-data "$ROOT/customer-data" --preview
echo "\n确认预览无误后，再运行同一命令并删除 --preview；详见 references/KEYWORD_IMPORT.md。"
read "?按回车键关闭"
