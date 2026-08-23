#!/usr/bin/env python3
"""按白名单生成可分发的通用 Demo 包，并拦截常见敏感配置。"""
from __future__ import annotations

import argparse
import re
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PACKAGE_NAME = "wechat-oa-daily-publisher-demo"
DENY_PARTS = {"customer-data/wechat_config.json", ".runtime", "daily", "dist", "_figtmp"}
PHONE_RE = re.compile(r"(?<!\d)1[3-9]\d{9}(?!\d)")
SECRET_RE = re.compile(r'"(?:secret|appid)"\s*:\s*"(?!your[^\"]*|wxYOUR_[^\"]*|")[^"]+"', re.I)
IDENTIFIER_RE = re.compile("junshi" + "dashuai", re.I)
IPV4_RE = re.compile(r"(?<![\d.])(?:\d{1,3}\.){3}\d{1,3}(?![\d.])")
DOC_IPS = {"192.0.2.1", "198.51.100.2", "203.0.113.10"}


def allowed_files():
    names = {"README.md", "SKILL.md", "MARKETPLACE_LISTING.md", "PRICING.md", "requirements.txt", ".gitignore"}
    result = [ROOT / name for name in names if (ROOT / name).is_file()]
    result.extend(path for path in ROOT.iterdir() if path.is_file() and path.suffix in {".command", ".bat"})
    for directory in ("references", "demo-templates", "assets"):
        base = ROOT / directory
        if base.is_dir():
            result.extend(path for path in base.rglob("*") if path.is_file())
    customer_data = ROOT / "customer-data"
    if customer_data.is_dir():
        result.extend(
            path for path in customer_data.iterdir()
            if path.is_file() and (path.name == "README.md" or path.name.endswith(".example.json"))
        )
    for directory in ("scripts", "tests"):
        base = ROOT / directory
        if base.is_dir():
            result.extend(path for path in base.glob("*.py") if path.is_file())
    return sorted(set(result))


def inspect(path: Path) -> list[str]:
    relative = path.relative_to(ROOT).as_posix()
    if any(relative == item or relative.startswith(item + "/") for item in DENY_PARTS):
        return [f"禁止打包路径：{relative}"]
    try:
        text = path.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        return [f"Demo 包仅允许 UTF-8 文本文件：{relative}"]
    errors = []
    if PHONE_RE.search(text):
        errors.append(f"疑似手机号：{relative}")
    if SECRET_RE.search(text):
        errors.append(f"疑似真实公众号凭证：{relative}")
    if IDENTIFIER_RE.search(text):
        errors.append(f"疑似个人联系方式或标识：{relative}")
    ips = {value for value in IPV4_RE.findall(text) if value not in DOC_IPS}
    if ips:
        errors.append(f"疑似真实公网 IP：{relative}")
    return errors


def build(output: Path) -> Path:
    files = allowed_files()
    errors = [message for path in files for message in inspect(path)]
    if errors:
        raise RuntimeError("敏感信息检查未通过：\n- " + "\n- ".join(errors))
    output.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(output, "w", zipfile.ZIP_DEFLATED) as archive:
        for path in files:
            archive.write(path, f"{PACKAGE_NAME}/{path.relative_to(ROOT).as_posix()}")
    return output


def main():
    parser = argparse.ArgumentParser(description="构建白名单通用 Demo 包")
    parser.add_argument("--output", type=Path, default=ROOT / "dist" / f"{PACKAGE_NAME}.zip")
    args = parser.parse_args()
    print(build(args.output))


if __name__ == "__main__":
    main()
