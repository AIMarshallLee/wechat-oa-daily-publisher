# -*- coding: utf-8 -*-
"""可恢复的每日选题生成器。

默认同一天只生成一次；重复运行会安全退出，避免重复内容进入草稿箱。
"""
from __future__ import annotations

import argparse
import datetime
import random
import re
from pathlib import Path

from runtime import RunContext, RunLock, read_json, sha256_text, write_json

HERE = Path(__file__).resolve().parent
PACKAGE_ROOT = HERE.parent
DEFAULT_DATA_DIR = PACKAGE_ROOT / "customer-data"
DEFAULT_RUNTIME_DIR = PACKAGE_ROOT / ".runtime"
WINDOW = 14
FIXED = ["融资", "专精特新", "高新", "实缴", "加计扣除", "知产", "社保"]
TITLE_TPL = {module: "{kw}｜企业服务申报与合规要点" for module in FIXED + ["政策补贴", "税务"]}
COVER = {module: f"{module}|服务要点|企业服务" for module in TITLE_TPL}
TAX_SEED = ["税务合规", "税务自查", "企业所得税汇算", "增值税申报", "发票合规"]
JUNK = ["吧", "呢", "吗", "官网", "招聘", "电话", "地址", "图片", "视频", "下载", "登录", "价格", "报价", "代理"]
PUNCT = "？?！!。，、；：\"'（）()【】《》\\/ "


def is_clean(keyword: str) -> bool:
    return bool(keyword and 3 <= len(keyword) <= 24 and not any(p in keyword for p in PUNCT) and not any(j in keyword for j in JUNK))


def pick(module, library, used, today, fallback=None):
    words = library.get("modules", {}).get(module) or fallback or []
    fresh = [word for word in words if is_clean(word) and (word not in used or (today - datetime.date.fromisoformat(used[word])).days >= WINDOW)]
    pool = fresh or [word for word in words if is_clean(word)]
    return random.choice(pool) if pool else None


def inject(template: str, module: str, keyword: str) -> str:
    lines, replaced_cover = [], False
    for line in template.splitlines():
        if line.startswith("# ") and not lines:
            lines.append("# " + TITLE_TPL.get(module, "{kw}｜{module}内容要点").format(kw=keyword, module=module))
        elif line.startswith("![封面:") and not replaced_cover:
            lines.append(f"![封面:{COVER.get(module, f'{module}|内容要点|客户服务')}](cover)")
            replaced_cover = True
        else:
            lines.append(line.replace("{{keyword}}", keyword))
    text = "\n".join(lines) + "\n"
    tags = re.search(r'(#[^#\n]+#(?: #[^#\n]+#)*)', text)
    return text.replace(tags.group(1), tags.group(1) + f" #{keyword}#", 1) if tags and keyword not in tags.group(1) else text


def safe_name(keyword: str) -> str:
    return re.sub(r'[\\/:*?"<>|]', "_", keyword)[:20]


def validate_manifest(manifest_path: Path, output_dir: Path) -> bool:
    """仅当 8 篇文件仍与 manifest 一致时，才认定当天已安全生成。"""
    manifest = read_json(manifest_path, {})
    articles = manifest.get("articles", [])
    if len(articles) != 8:
        return False
    return all(
        (output_dir / item.get("file", "")).is_file()
        and sha256_text((output_dir / item["file"]).read_text(encoding="utf-8")) == item.get("sha256")
        for item in articles
    )


def generate(today: datetime.date, data_dir: Path, template_dir: Path, output_root: Path, force: bool = False):
    output_dir = output_root / today.isoformat()
    manifest_path = output_dir / ".manifest.json"
    if manifest_path.exists() and not force:
        if validate_manifest(manifest_path, output_dir):
            return {"status": "already_generated", "manifest": str(manifest_path)}
        raise RuntimeError("当天 manifest 与文章文件不一致；请人工核对后使用 --force 重新生成")
    library = read_json(data_dir / "keyword_library.json", None)
    if not library:
        raise ValueError(f"缺少或无效词库：{data_dir / 'keyword_library.json'}")
    used = read_json(data_dir / "used_keywords.json", {})
    modules = library.get("meta", {}).get("sequence") or list(FIXED) + ["政策补贴"]
    if not isinstance(modules, list) or len(modules) != 8 or len(set(modules)) != 8:
        raise ValueError("词库 meta.sequence 必须包含 8 个不重复的内容模块")
    template8 = template_dir / "08.md"
    output_dir.mkdir(parents=True, exist_ok=True)
    if force and manifest_path.exists():
        old_manifest = read_json(manifest_path, {})
        for item in old_manifest.get("articles", []):
            old_file = output_dir / item.get("file", "")
            if old_file.is_file():
                old_file.unlink()
    articles = []
    for index, module in enumerate(modules, start=1):
        keyword = pick(module, library, used, today, TAX_SEED if module == "税务" else None)
        if not keyword:
            raise ValueError(f"模块“{module}”没有可用关键词")
        template_path = template8 if index == 8 else template_dir / f"{index:02d}.md"
        text = inject(template_path.read_text(encoding="utf-8"), module, keyword)
        filename = f"{index:02d}_{safe_name(keyword)}.md"
        (output_dir / filename).write_text(text, encoding="utf-8")
        used[keyword] = today.isoformat()
        articles.append({"number": f"{index:02d}", "module": module, "keyword": keyword, "file": filename, "sha256": sha256_text(text)})
    write_json(data_dir / "used_keywords.json", used)
    manifest = {"date": today.isoformat(), "status": "generated", "generated_at": datetime.datetime.now().isoformat(timespec="seconds"), "articles": articles}
    write_json(manifest_path, manifest)
    return {"status": "generated", "manifest": str(manifest_path), "articles": articles}


def main():
    parser = argparse.ArgumentParser(description="每日公众号草稿生成器（带重复运行保护）")
    parser.add_argument("date", nargs="?", default=datetime.date.today().isoformat())
    parser.add_argument("--data-dir", type=Path, default=DEFAULT_DATA_DIR)
    parser.add_argument("--templates", type=Path, help="默认使用 --data-dir/templates；仅演示时显式传 demo-templates")
    parser.add_argument("--output-root", type=Path, default=PACKAGE_ROOT / "daily")
    parser.add_argument("--runtime-dir", type=Path, default=DEFAULT_RUNTIME_DIR)
    parser.add_argument("--force", action="store_true", help="明确要求覆盖当天生成结果")
    args = parser.parse_args()
    today = datetime.date.fromisoformat(args.date)
    run = RunContext(args.runtime_dir, "daily_gen")
    try:
        with RunLock(args.runtime_dir, "daily_gen"):
            templates = args.templates or args.data_dir / "templates"
            result = generate(today, args.data_dir, templates, args.output_root, args.force)
            run.event("INFO", result["status"], date=today.isoformat(), manifest=result["manifest"], article_count=len(result.get("articles", [])))
            print(result)
    except Exception as exc:
        report = run.failure(exc, date=today.isoformat())
        raise SystemExit(f"生成失败。请查看失败报告：{report}") from exc


if __name__ == "__main__":
    main()
