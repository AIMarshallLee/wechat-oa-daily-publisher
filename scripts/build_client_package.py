#!/usr/bin/env python3
"""构建仅交付给指定客户的专属包，客户凭证和运行记录永不打入 ZIP。"""
from __future__ import annotations

import argparse
import json
import re
import zipfile
from pathlib import Path

import build_demo_package
import doctor

ROOT = Path(__file__).resolve().parent.parent
PACKAGE_NAME = "wechat-oa-daily-publisher-client"
ALLOWED_DATA_FILES = {"keyword_library.json", "keyword_rules.json", "used_keywords.json"}
ALLOWED_TEMPLATE_SUFFIXES = {".md"}
ALLOWED_BRAND_ASSET_SUFFIXES = {".png", ".jpg", ".jpeg", ".webp"}
SKIPPED_FILE_NAMES = {
    "README.md",
    "wechat_config.json",
    ".env",
    "keyword_library.example.json",
    "keyword_rules.example.json",
    "used_keywords.example.json",
}
SKIPPED_DIR_NAMES = {".runtime", "daily", "import-reports", "__pycache__"}
REQUIRED_TEMPLATE_NAMES = {f"{index:02d}.md" for index in range(1, 9)}
CREDENTIAL_TEXT_RE = re.compile(
    r"(?i)[\"']?(?:appid|secret|password|passwd|access[_-]?token)[\"']?\s*[:=]\s*[\"']?(?!your[_-]?|wxyour_)\S+"
)


def generic_files() -> list[Path]:
    """复用 Demo 白名单，但不带通用示例 customer-data。"""
    return [
        path
        for path in build_demo_package.allowed_files()
        if not path.is_relative_to(ROOT / "customer-data")
    ]


def customer_files(data_dir: Path) -> list[Path]:
    if not data_dir.is_dir():
        raise ValueError(f"客户数据目录不存在：{data_dir}")
    data_root = data_dir.resolve()
    files = []
    for path in data_dir.rglob("*"):
        relative_parts = path.relative_to(data_dir).parts
        if path.is_symlink():
            raise ValueError(f"客户数据目录不允许符号链接：{path}")
        if not path.is_file():
            continue
        if path.name in SKIPPED_FILE_NAMES or path.name.startswith(".env."):
            continue
        if any(part in SKIPPED_DIR_NAMES for part in relative_parts) or path.name.endswith(".backup.json"):
            continue
        if not path.resolve().is_relative_to(data_root):
            raise ValueError(f"客户数据文件越出目录：{path}")
        if len(relative_parts) == 1 and path.name in ALLOWED_DATA_FILES:
            files.append(path)
            continue
        if relative_parts[0] == "templates" and path.suffix.lower() in ALLOWED_TEMPLATE_SUFFIXES:
            files.append(path)
            continue
        if relative_parts[0] == "brand-assets" and path.suffix.lower() in ALLOWED_BRAND_ASSET_SUFFIXES:
            files.append(path)
            continue
        raise ValueError(
            "客户数据目录只允许词库 JSON、templates/*.md 和 brand-assets 图片；"
            f"请移出或改用允许目录：{path.relative_to(data_dir)}"
        )
    return sorted(files)


def validate_delivery_ready(data_dir: Path, private_files: list[Path]) -> None:
    present = {path.relative_to(data_dir).as_posix() for path in private_files}
    missing_data = sorted(name for name in ALLOWED_DATA_FILES if name not in present)
    missing_templates = sorted(name for name in REQUIRED_TEMPLATE_NAMES if f"templates/{name}" not in present)
    if missing_data or missing_templates:
        missing = missing_data + [f"templates/{name}" for name in missing_templates]
        raise ValueError("客户交付包尚未就绪，缺少：" + "、".join(missing))
    for path in private_files:
        if path.suffix.lower() not in {".json", ".md"}:
            continue
        text = path.read_text(encoding="utf-8")
        if CREDENTIAL_TEXT_RE.search(text):
            raise ValueError(f"客户交付包检测到疑似凭证，请移出客户数据目录：{path.relative_to(data_dir)}")
        if path.suffix.lower() == ".json":
            try:
                json.loads(text)
            except json.JSONDecodeError as exc:
                raise ValueError(f"客户交付包 JSON 无效：{path.relative_to(data_dir)}") from exc
    for name in REQUIRED_TEMPLATE_NAMES:
        template = data_dir / "templates" / name
        if "{{keyword}}" not in template.read_text(encoding="utf-8"):
            raise ValueError(f"客户交付包模板缺少 {{{{keyword}}}}：templates/{name}")
    result = doctor.check(data_dir, data_dir / "templates")
    if result["status"] != "pass":
        raise ValueError("客户交付包构建被阻止：运行自检未通过；" + "；".join(result["problems"]))


def build(data_dir: Path, output: Path) -> Path:
    data_root = data_dir.resolve()
    output_path = output.resolve()
    if output_path.is_relative_to(data_root):
        raise ValueError(f"客户交付包输出路径不能位于客户数据目录内：{output}")
    generic = generic_files()
    errors = [message for path in generic for message in build_demo_package.inspect(path)]
    if errors:
        raise RuntimeError("通用文件敏感信息检查未通过：\n- " + "\n- ".join(errors))
    private = customer_files(data_dir)
    validate_delivery_ready(data_dir, private)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(output_path, "w", zipfile.ZIP_DEFLATED) as archive:
        for path in generic:
            archive.write(path, f"{PACKAGE_NAME}/{path.relative_to(ROOT).as_posix()}")
        for path in private:
            archive.write(path, f"{PACKAGE_NAME}/customer-data/{path.relative_to(data_dir).as_posix()}")
    with zipfile.ZipFile(output_path) as archive:
        unsafe = [
            name
            for name in archive.namelist()
            if name.endswith("wechat_config.json")
            or "/.runtime/" in name
            or "/daily/" in name
            or "/import-reports/" in name
            or name.endswith(".env")
        ]
    if unsafe:
        raise RuntimeError("客户交付包包含禁止路径：" + ", ".join(unsafe))
    return output_path


def main(argv=None):
    parser = argparse.ArgumentParser(description="构建客户专属交付包（自动排除公众号凭证）")
    parser.add_argument("--customer-data", type=Path, default=ROOT / "customer-data", help="客户私有数据目录")
    parser.add_argument("--output", type=Path, default=ROOT / "dist" / f"{PACKAGE_NAME}.zip")
    args = parser.parse_args(argv)
    archive = build(args.customer_data, args.output)
    print(f"已生成客户交付包：{archive}")
    print("只允许：词库 JSON、templates/*.md 与 brand-assets 品牌图片；凭证、日志和其他文件一律拒绝。")
    print("交付前请按 references/DELIVERY_OPERATOR_PLAYBOOK.md 逐项验收。")


if __name__ == "__main__":
    main()
