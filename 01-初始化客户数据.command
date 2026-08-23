#!/bin/zsh
ROOT="$(cd "$(dirname "$0")" && pwd)"
python3 "$ROOT/scripts/init_customer.py" --data-dir "$ROOT/customer-data"
echo "\n请由客户本人填写 customer-data/wechat_config.json 中的 appid / secret，然后双击 02-运行自检.command。"
read "?按回车键关闭"
