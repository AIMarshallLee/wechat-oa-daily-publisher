#!/usr/bin/env python3
"""初始化客户私有数据目录；不接收、不上传公众号密钥。"""
from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path

from runtime import write_json

ROOT = Path(__file__).resolve().parent.parent


def copy_if_missing(source: Path, target: Path) -> bool:
    if target.exists():
        return False
    shutil.copy2(source, target)
    return True


def initialize(data_dir: Path, brand: str = "", author: str = "", with_templates: bool = True) -> list[Path]:
    data_dir.mkdir(parents=True, exist_ok=True)
    created = []
    mappings = {
        ROOT / "customer-data" / "keyword_library.example.json": data_dir / "keyword_library.json",
        ROOT / "customer-data" / "keyword_rules.example.json": data_dir / "keyword_rules.json",
        ROOT / "customer-data" / "used_keywords.example.json": data_dir / "used_keywords.json",
        ROOT / "references" / "config_template.json": data_dir / "wechat_config.json",
    }
    for source, target in mappings.items():
        if copy_if_missing(source, target):
            created.append(target)
    config_path = data_dir / "wechat_config.json"
    config = json.loads(config_path.read_text(encoding="utf-8"))
    if brand:
        config["brand"] = brand
    if author:
        config["author"] = author
    write_json(config_path, config)
    if with_templates:
        target_templates = data_dir / "templates"
        if not target_templates.exists():
            shutil.copytree(ROOT / "demo-templates", target_templates)
            created.append(target_templates)
    return created


def main(argv=None):
    parser = argparse.ArgumentParser(description="初始化客户私有目录（密钥必须由客户自行填写）")
    parser.add_argument("--data-dir", type=Path, default=ROOT / "customer-data")
    parser.add_argument("--brand", default="")
    parser.add_argument("--author", default="")
    parser.add_argument("--without-templates", action="store_true")
    args = parser.parse_args(argv)
    created = initialize(args.data_dir, args.brand, args.author, not args.without_templates)
    print("已初始化：" + str(args.data_dir))
    for path in created:
        print("  + " + str(path))
    print("下一步：客户本人编辑 wechat_config.json 填写 appid / secret，再运行 scripts/doctor.py --data-dir " + str(args.data_dir))


if __name__ == "__main__":
    main()
