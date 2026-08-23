# 客户首次运行 SOP

目标：客户自己完成一次“生成 → 检查 → 草稿箱 → 人工发布”。未完成这一步，不算交付完成。

## 交付方准备

1. 创建专属 `customer-data/`，只放该客户的词库和公众号配置；不要放入通用 Skill 包。
2. 在客户电脑安装 Python 3 与依赖：`pillow`、`requests`、`matplotlib`。
3. 在公众号后台把运行电脑的出口 IP 加入白名单；不在白名单时不要反复重试。
4. 按 [词库导入说明](KEYWORD_IMPORT.md) 导入客户词表；完成预览后再正式写入词库。
5. 运行一次生成器：

```bash
python3 scripts/daily_gen.py --data-dir customer-data
```

6. 先做不联网演练，确认文章、封面和配图可生成：

```bash
python3 scripts/wechat_publish.py daily/当天日期 --data-dir customer-data --dry-run
```

## 客户自己完成的验收

1. 打开 `daily/当天日期/`，确认共有 8 篇不同主题的 Markdown。
2. 运行发布命令，确认草稿箱出现一条多图文草稿：

```bash
python3 scripts/wechat_publish.py daily/当天日期 --data-dir customer-data
```

3. 在公众号后台逐篇检查标题、正文、链接、图片、时效性政策信息与原创声明。
4. 客户确认无误后，手动群发。系统不代替人工群发或勾选原创。

## 出问题时先做什么

- 没生成内容：查看 `.runtime/reports/`，再确认电脑没有休眠、任务是否执行。
- 同一日又运行了一次：系统会提示“already_generated”，这是保护，不是故障；确需覆盖才使用 `--force`。
- 没进入草稿箱：查看失败报告，再检查公众号 IP 白名单与凭证；不要把 secret 发给交付方。
- 想清理旧草稿：v1.1 不提供批量删除。请客户在公众号后台逐条确认后手动删除。
