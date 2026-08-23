#!/bin/zsh
ROOT="$(cd "$(dirname "$0")" && pwd)"
python3 "$ROOT/scripts/build_client_package.py" --customer-data "$ROOT/customer-data"
echo "\n交付前请打开 references/DELIVERY_OPERATOR_PLAYBOOK.md，完成验收后再发送 dist/ 里的客户包。"
read "?按回车键关闭"
