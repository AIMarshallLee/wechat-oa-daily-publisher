#!/usr/bin/env python3
"""客户词库导入器：解析 CSV/XLSX/TXT/Markdown，分类、预览并安全合并。"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
import re
import shutil
from pathlib import Path

from runtime import read_json, write_json
from daily_gen import is_clean

HERE = Path(__file__).resolve().parent
PACKAGE_ROOT = HERE.parent
DEFAULT_DATA_DIR = PACKAGE_ROOT / "customer-data"
DEFAULT_MODULES = ["融资", "专精特新", "高新", "实缴", "加计扣除", "知产", "社保", "政策补贴"]
HEADER_WORDS = {"关键词", "搜索词", "关键字", "keyword", "keywords", "query", "queries"}
NOISE = ("http://", "https://", "www.", "@")


def clean_keyword(value: object) -> str | None:
    word = re.sub(r"\s+", " ", str(value or "").strip())
    if any(item in word.lower() for item in NOISE) or not is_clean(word):
        return None
    return word


def load_rules(path: Path) -> dict:
    rules = read_json(path, {}) if path.exists() else {}
    modules = rules.get("modules", {})
    if not isinstance(modules, dict) or not modules:
        return {"modules": {module: [] for module in DEFAULT_MODULES}, "sequence": DEFAULT_MODULES}
    sequence = rules.get("sequence") or list(modules)
    if len(sequence) != 8 or len(set(sequence)) != 8 or any(module not in modules for module in sequence):
        raise ValueError("keyword_rules.json 的 sequence 必须恰好包含 modules 中不重复的 8 个模块")
    return {"modules": modules, "sequence": sequence}


def read_words(path: Path) -> list[str]:
    suffix = path.suffix.lower()
    if suffix in {".txt", ".md"}:
        lines = path.read_text(encoding="utf-8-sig", errors="ignore").splitlines()
        return [line.lstrip("-•*0123456789.、 ").strip() for line in lines]
    if suffix == ".csv":
        with path.open("r", encoding="utf-8-sig", errors="ignore", newline="") as stream:
            return [row[0] for row in csv.reader(stream) if row]
    if suffix == ".xlsx":
        try:
            import openpyxl
        except ImportError as exc:
            raise RuntimeError("导入 XLSX 需要 openpyxl：pip install openpyxl") from exc
        workbook = openpyxl.load_workbook(path, read_only=True, data_only=True)
        try:
            return [row[0] for sheet in workbook.worksheets for row in sheet.iter_rows(values_only=True) if row and row[0] is not None]
        finally:
            workbook.close()
    raise ValueError(f"不支持的词表格式：{path.name}（支持 CSV、XLSX、TXT、MD）")


def patterns_for(rule: object) -> list[str]:
    if isinstance(rule, dict):
        rule = rule.get("include", [])
    return [str(item).strip().lower() for item in rule if str(item).strip()] if isinstance(rule, list) else []


def classify(word: str, rules: dict) -> str | None:
    lower = word.lower()
    for module, rule in rules["modules"].items():
        patterns = patterns_for(rule)
        if patterns and any(pattern in lower for pattern in patterns):
            return module
    return None


def collect(paths: list[Path], rules: dict) -> tuple[dict[str, list[str]], dict]:
    buckets = {module: [] for module in rules["sequence"]}
    report = {"inputs": [], "rejected": [], "unclassified": []}
    seen: set[str] = set()
    for path in paths:
        raw = read_words(path)
        accepted = 0
        for item in raw:
            word = clean_keyword(item)
            if not word or word.lower() in HEADER_WORDS:
                if str(item).strip():
                    report["rejected"].append(str(item).strip())
                continue
            key = word.lower()
            if key in seen:
                continue
            seen.add(key)
            module = classify(word, rules)
            if module:
                buckets[module].append(word)
                accepted += 1
            else:
                report["unclassified"].append(word)
        report["inputs"].append({"file": str(path), "rows": len(raw), "classified": accepted})
    for module in buckets:
        buckets[module] = sorted(set(buckets[module]), key=lambda value: (len(value), value))
    return buckets, report


def merge_library(existing: dict, incoming: dict[str, list[str]], sequence: list[str], mode: str) -> dict:
    previous = existing.get("modules", {}) if mode == "merge" else {}
    modules = {}
    for module in sequence:
        values = list(previous.get(module, [])) + incoming.get(module, [])
        modules[module] = sorted(set(values), key=lambda value: (len(value), value))
    return {"meta": {**existing.get("meta", {}), "updated_at": dt.datetime.now().isoformat(timespec="seconds"), "sequence": sequence}, "modules": modules}


def backup(path: Path) -> Path | None:
    if not path.exists():
        return None
    stamp = dt.datetime.now().strftime("%Y%m%d-%H%M%S")
    target = path.with_name(f"{path.stem}.{stamp}.backup{path.suffix}")
    shutil.copy2(path, target)
    return target


def main(argv=None):
    parser = argparse.ArgumentParser(description="导入客户关键词：先 --preview，再 merge 或 replace")
    parser.add_argument("--input", type=Path, action="append", required=True, help="可重复传入 CSV/XLSX/TXT/MD 词表")
    parser.add_argument("--customer-data", type=Path, default=DEFAULT_DATA_DIR)
    parser.add_argument("--rules", type=Path, help="默认使用 customer-data/keyword_rules.json")
    parser.add_argument("--mode", choices=("merge", "replace"), default="merge")
    parser.add_argument("--allow-module-removal", action="store_true", help="仅 merge 时允许移除旧词库中不在新 sequence 的模块")
    parser.add_argument("--preview", action="store_true", help="只输出统计与未分类词，不写入任何文件")
    args = parser.parse_args(argv)
    if missing := [str(path) for path in args.input if not path.is_file()]:
        raise FileNotFoundError("找不到输入文件：" + "，".join(missing))
    data_dir = args.customer_data
    rules = load_rules(args.rules or data_dir / "keyword_rules.json")
    incoming, report = collect(args.input, rules)
    summary = {"mode": args.mode, "modules": {name: len(words) for name, words in incoming.items()}, "unclassified": report["unclassified"], "rejected_count": len(report["rejected"]), "inputs": report["inputs"]}
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    if args.preview:
        return summary
    data_dir.mkdir(parents=True, exist_ok=True)
    library_path = data_dir / "keyword_library.json"
    existing = read_json(library_path, {})
    removed_modules = sorted(set(existing.get("modules", {})) - set(rules["sequence"]))
    if args.mode == "merge" and removed_modules and not args.allow_module_removal:
        raise RuntimeError(
            "检测到新规则移除了旧模块：" + "、".join(removed_modules)
            + "。为防止词库丢失，请改回原模块名、使用 --mode replace，或明确加 --allow-module-removal。"
        )
    result = merge_library(existing, incoming, rules["sequence"], args.mode)
    result["meta"]["last_import"] = {"at": dt.datetime.now().isoformat(timespec="seconds"), "mode": args.mode, "inputs": [str(path) for path in args.input], "imported_count": sum(len(words) for words in incoming.values()), "unclassified_count": len(report["unclassified"]), "removed_modules": removed_modules}
    saved_backup = backup(library_path)
    write_json(library_path, result)
    used_path = data_dir / "used_keywords.json"
    if not used_path.exists():
        write_json(used_path, {})
    report_dir = data_dir / "import-reports"
    report_dir.mkdir(exist_ok=True)
    report_path = report_dir / f"{dt.datetime.now():%Y%m%d-%H%M%S}.json"
    write_json(report_path, {"summary": summary, "backup": str(saved_backup) if saved_backup else None, "library": str(library_path), "removed_modules": removed_modules})
    print(f"\n已写入：{library_path}\n导入报告：{report_path}" + (f"\n旧词库备份：{saved_backup}" if saved_backup else ""))
    return result


if __name__ == "__main__":
    main()
