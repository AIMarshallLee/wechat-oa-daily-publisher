#!/bin/zsh
ROOT="$(cd "$(dirname "$0")" && pwd)"
python3 "$ROOT/scripts/doctor.py" --data-dir "$ROOT/customer-data"
read "?按回车键关闭"
