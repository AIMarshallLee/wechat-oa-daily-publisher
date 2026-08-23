#!/usr/bin/env python3
"""本地交付自检：不联网、不读取或打印 secret。"""
from __future__ import annotations

import argparse
import importlib.util
import json
import sys
from pathlib import Path

from daily_gen import is_clean
from runtime import read_json

ROOT = Path(__file__).resolve().parent.parent
DEPENDENCIES = ("PIL", "requests", "matplotlib", "openpyxl")


def check(data_dir: Path, templates: Path) -> dict:
    problems, warnings = [], []
    for dependency in DEPENDENCIES:
        if importlib.util.find_spec(dependency) is None:
            problems.append(f"缺少依赖：{dependency}（运行 pip install -r requirements.txt）")
    if sys.version_info < (3, 10):
        problems.append("Python 版本低于 3.10")
    config = read_json(data_dir / "wechat_config.json", {})
    for field in ("appid", "secret", "author"):
        value = str(config.get(field, ""))
        if not value or "YOUR_" in value.upper():
            problems.append(f"未完成公众号配置：{field}（请客户在本机填写，不要发送给交付方）")
    library = read_json(data_dir / "keyword_library.json", {})
    modules = library.get("modules", {})
    sequence = library.get("meta", {}).get("sequence") or list(modules)
    if len(sequence) != 8 or len(set(sequence)) != 8 or any(module not in modules for module in sequence):
        problems.append("词库 sequence 必须对应 8 个不重复模块")
    else:
        for module in sequence:
            usable = [word for word in modules.get(module, []) if is_clean(word)]
            if not usable:
                problems.append(f"模块“{module}”没有可生成的关键词")
            elif len(usable) < 15:
                warnings.append(f"模块“{module}”仅 {len(usable)} 个可用词，建议补到 15 个以上")
    required_templates = [f"{index:02d}.md" for index in range(1, 9)]
    missing_templates = [name for name in required_templates if not (templates / name).is_file()]
    if not templates.is_dir() or missing_templates:
        problems.append("客户模板目录缺少固定文件：" + "、".join(missing_templates or required_templates))
    else:
        without_keyword = [name for name in required_templates if "{{keyword}}" not in (templates / name).read_text(encoding="utf-8")]
        if without_keyword:
            problems.append("以下模板缺少 {{keyword}}：" + "、".join(without_keyword))
    return {"status": "pass" if not problems else "fail", "problems": problems, "warnings": warnings, "data_dir": str(data_dir), "templates": str(templates)}


def main(argv=None):
    parser = argparse.ArgumentParser(description="检查 2999 部署版是否可进入验收")
    parser.add_argument("--data-dir", type=Path, default=ROOT / "customer-data")
    parser.add_argument("--templates", type=Path)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    templates = args.templates or args.data_dir / "templates"
    result = check(args.data_dir, templates)
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print("自检：" + ("通过" if result["status"] == "pass" else "未通过"))
        for item in result["problems"]:
            print("[问题] " + item)
        for item in result["warnings"]:
            print("[提醒] " + item)
    if result["status"] != "pass":
        raise SystemExit(1)


if __name__ == "__main__":
    main()
