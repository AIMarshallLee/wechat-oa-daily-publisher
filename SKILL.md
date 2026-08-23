---
name: wechat-oa-daily-publisher
description:
  This skill should be used when building or operating a WeChat Official Account (微信公众号)
  daily content pipeline that auto-produces multiple articles and publishes them to the draft
  box. It encodes the proven end-to-end workflow (keyword-driven writing → cover + figure
  generation → WeChat draft API) plus the hard-won platform gotchas (cover size
  rules, API permission limits, IP whitelist, draft rate-limiting, figure rendering overlaps)
  and the SEO/GEO content playbook. Use it to set up a new account's automation, fix publishing
  failures, improve open rates, or package the pipeline for reuse by other accounts.
agent_created: true
---

# WeChat Official Account — Daily Auto-Publisher

A self-contained pipeline that turns a keyword library + a daily automation into **8 articles
per day** written as Markdown, rendered with branded covers and in-body data figures, and pushed
to the WeChat **draft box** (草稿箱) — ready for the operator to hit "群发" (mass send) and tick
"声明原创" (declare original).

This skill bundles a working reference implementation (`scripts/`) and the domain knowledge
(`references/`) needed to run it on any subscription account (订阅号).

## When to use

- Setting up a new OA account's daily publishing automation from scratch.
- Diagnosing a failed publish (40164 IP whitelist, 48001 no permission, 45009 rate limit).
- Fixing low open rates — cover/title/figure quality problems.
- Extending the figure library or article templates to a new niche.
- Packaging this pipeline to hand to / sell to another account owner.

## Core architecture

```
daily trigger (automation)                 ← runs every morning
   │
   ├─ 1. Hot-topic fetch (optional)        ← 前几篇结合当天热点
   ├─ 2. Keyword pick (去重轮转)           ← from keyword_library / used_keywords.json
   ├─ 3. Write 8 Markdown articles         → daily/YYYY-MM-DD/01_xxx.md … 08_xxx.md
   │        each: 狠标题 + 4× fig: 占位 + FAQ + 话题标签 + CTA
   └─ 4. Run scripts/wechat_publish.py daily/YYYY-MM-DD/
            │
            ├─ gen_cover()     头条 900×383 / 次条 520×520    → upload → thumb_media_id
            ├─ figures.gen_figure()  fig:a..d                 → upload → URL (replace 占位)
            ├─ md_to_html()     校验后转换（禁止残留 ** / 行首 #）
            ├─ draft/add        8 篇合并为 1 条多图文
   └─ 草稿保留          删除操作由客户在公众号后台逐条确认
```

The publish step only writes to the **draft box**. Mass-send + "声明原创" must be done manually
in the backend (the draft API cannot set the original flag).

## Setup (first run)

1. Create a private `customer-data/` directory, then copy `references/config_template.json` → `customer-data/wechat_config.json`.
   Fill `appid`, `secret` (from mp.weixin.qq.com → 设置与开发 → 基本配置), `author`,
   `brand` (brand string shown on covers, e.g. "客户品牌 · 行业服务").
2. Add the runtime egress IP to the account's **IP 白名单** (same backend page). The publish
   environment's egress IP is printed at startup (`[出口IP]`); add it. If it can float, add all
   known IPs. See `references/wechat_api_gotchas.md`.
3. Install deps in an isolated venv:
   `python -m venv envs/default && envs/default/bin/pip install -r requirements.txt`
4. Build the private keyword library. Copy `customer-data/keyword_rules.example.json` to
   `customer-data/keyword_rules.json`, set eight modules and their matching terms, then run
   `python scripts/import_keywords.py --input /path/to/export.xlsx --customer-data customer-data --preview`.
   After checking the report, rerun without `--preview` to merge safely (with a backup). See
   `references/KEYWORD_IMPORT.md`.
5. (Daily) Generate the 8 articles from the library:
   `python scripts/daily_gen.py` → writes `daily/YYYY-MM-DD/01_xxx.md … 08_xxx.md`
   (默认使用 `demo-templates/0X.md`；客户交付前必须替换为其已审校的行业模板；周三、周六轮换第 8 篇模块，并更新 `used_keywords.json`）。
6. Publish to draft box: `python scripts/wechat_publish.py daily/YYYY-MM-DD/` to confirm the draft
   appears, then set up the daily automation (template in `references/automation_prompt.md`).

## Customizing for a new niche

- **Figures**: `scripts/figures.py` ships with a worked example (企业服务 niche). The reusable
  part is the rendering engine — `_cards` (left color-bar list), `_barh` (horizontal bars),
  `_flow` (step flow), `_txt`/`_new`/`_save`/`_title`. To add your own charts, write `fNN_y`
  functions and register them in `DISPATCH`. Articles reference them as `![图说](fig:a)` … `fig:d`.
- **Cover category**: `ART_NO_CAT` in `wechat_publish.py` maps article number → category for the
  cover fallback tag. Replace with your own 8 modules.
- **Article templates & keywords**: `demo-templates/0X.md` 仅是通用演示框架；客户专属正文模板应放在其私有目录并通过 `--templates` 明确指定
  (fig placeholders + FAQ + tags) reused by `daily_gen.py`; `keyword_library.json` supplies the
  per-day long-tail title hooks. For a new niche, replace the templates, rebuild the library
  (`import_keywords.py`), and adjust `daily_gen.py`'s `TITLE_TPL` / `COVER` dicts which drive titles and covers.
  客户模板正文必须保留 `{{keyword}}`；详见 `references/TEMPLATE_SPEC.md`。
- **品牌色与素材**：颜色元组在 `gen_cover()` 中配置。默认不使用人物素材；客户如提供已确认授权的本地图片，可在其私有 `wechat_config.json` 中设置 `cover_image`。不得遮挡、移除或规避素材水印。

## Critical rules (read before touching anything)

See `references/wechat_api_gotchas.md` for the full list. The ones that break pipelines:

- Subscription accounts may mass-send **once per day, max 8 articles**.
- **Secondary covers (article 2–8) are force-cropped to 1:1** by WeChat — generate them as
  520×520 native squares or text gets clipped.
- `freepublish` and `menu/create` APIs return **48001 (no permission)** on most accounts → menus,
  keyword auto-replies, and "声明原创" must be done in the backend manually.
- Draft API **cannot set the original flag** — tick it by hand before mass-send.
- v1.1+ 不会批量删除草稿；如需删除，由客户在公众号后台逐条确认。

## Content playbook

`references/content_strategy.md` covers the SEO + GEO (AI-answer-engine) strategy: 狠标题 with
real keywords + numbers, FAQ blocks (highest GEO citation format), topic tags, and the
keyword dedup rotator. Search traffic on WeChat comes from 搜一搜 — it accumulates only with
consistent daily publishing; do not cut article count or stop for low early numbers.

## Scripts

- `scripts/import_keywords.py` — 客户词表导入、预览、分类、合并与备份。
- `scripts/wechat_publish.py` — 完整发布流水线（封面 + 配图 + 草稿）。
- `scripts/figures.py` — matplotlib figure engine + example charts for the 企业服务 niche.
