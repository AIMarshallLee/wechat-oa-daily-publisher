# 词库导入说明

目标：把客户自己导出的关键词表安全导入私有 `customer-data/`，再生成每天的选题。支持 CSV、XLSX、TXT、Markdown；每行或每个表格首列是一条词。

## 第一次配置

1. 复制 `customer-data/keyword_rules.example.json` 为 `customer-data/keyword_rules.json`。
2. 修改其中的 8 个模块、`sequence` 顺序和每个模块的 `include` 词根。`sequence` 必须正好是 8 个模块；第 1 个通常放转化内容，其余放引流主题。
3. 不要把客户词表、账号配置或导入报告放回通用 Demo 包。

## 导入前预览（不会修改文件）

```bash
python3 scripts/import_keywords.py \
  --input /你的路径/关键词表.xlsx \
  --customer-data customer-data \
  --preview
```

先检查每个模块的数量与 `unclassified` 未分类词。未分类不是自动失败：可补充 `keyword_rules.json` 的词根后重新预览，也可明确决定不使用。

## 正式导入

```bash
# 合并到现有词库（默认，自动备份旧文件）
python3 scripts/import_keywords.py --input /你的路径/关键词表.csv --customer-data customer-data

# 同时导入多个来源
python3 scripts/import_keywords.py --input /路径/词表.xlsx --input /路径/补充词.txt --customer-data customer-data

# 用这批词完全替换词库：只在预览无误后使用
python3 scripts/import_keywords.py --input /路径/新词表.csv --customer-data customer-data --mode replace
```

导入结果写入 `customer-data/keyword_library.json`；首次会创建空的 `used_keywords.json`。每次导入还会在 `customer-data/import-reports/` 留一份统计，并在写入前备份旧词库。

如果你在规则中改名或移除了旧模块，默认合并会停止，以免悄悄丢掉旧模块的词。应优先使用 `--mode replace` 完成整库替换；只有已确认备份和移除清单时，才可在 merge 命令末尾添加 `--allow-module-removal`。

## 导入后必做

1. 每个模块至少准备 1 个合格词；建议每个模块至少 15 个，减少 14 天轮转时的重复。
2. 先运行生成器，再逐篇检查标题与正文是否匹配关键词。
3. 客户自定义模板必须保留 `{{keyword}}`，并把关键词融入正文的实际问题、步骤或案例；只换标题和话题不会通过跨日重复保护。
4. 政策、财税、金融、医疗、法律等内容应附来源与日期，由客户人工审校后才能进草稿箱。
