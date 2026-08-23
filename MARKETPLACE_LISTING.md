# 技能市场上架清单 · wechat-oa-daily-publisher

> 本文件供提交到 WorkBuddy 技能市场（BuiltinMarket）使用。所有字段按市场现有 skill 的格式填写。
> 注意：当前 `workbuddy_marketplace_skill` 工具仅暴露 `search` / `install`，**没有 submit 接口**。
> 因此上架需走市场提交页 / 仓库 PR；把下面内容整段复制到提交表单即可。

---

## 上架元数据（按市场字段）

- **name（技术名）**：`wechat-oa-daily-publisher`
- **displayName（展示名）**：公众号每日自动发文流水线
- **version**：`1.0.0`
- **categories（分类）**：`opc-solo-business`, `content-creation`
- **tags（标签）**：微信公众号, 搜一搜SEO, 内容自动化, 草稿箱, 流量增长, 长尾关键词, GEO
- **requirements（依赖）**：
  - WorkBuddy 运行环境
  - Python 虚拟环境，依赖 `requirements.txt`（含 `pillow` / `requests` / `matplotlib` / `openpyxl`）
  - 一个微信公众号（订阅号）的 `appid` + `secret`
  - 公众号 IP 白名单已加入运行环境出口 IP
  - 自备行业长尾关键词库（`keyword_library.json`）

---

## 市场展示用 description（中文，直接贴）

公众号每日自动发文流水线：把关键词库 + 每天定时，变成每天 8 篇带品牌封面和正文数据图的公众号文章，自动推送进草稿箱，你只需点「群发」。内置微信搜一搜 SEO + GEO（AI 引擎引用）内容打法、狠标题模板、FAQ 块、关键词去重轮转；配图引擎已固化「白字加粗 + 描边」规则，绝不与背景色块糊在一起；附微信 API 避坑手册（封面 1:1 方形、48001 无权限、IP 白名单、删草稿 45009 限流、草稿无法标原创）。适合企业服务 / 财税 / 知产 / 政策补贴类 To B 号主靠日更拿自然搜索流量。

---

## 英文 description（备用，给 agent / 国际用户）

A complete daily WeChat Official Account publishing pipeline: turn a keyword library + a daily cron into 8 branded articles (cover + in-body data figures) pushed to the draft box every morning, ready for one-click mass-send. Bundles a proven 搜一搜 SEO + GEO playbook (punchy titles, FAQ blocks, topic tags, dedup rotator), a figure engine hardened against text/colorbar overlap, and a WeChat API gotchas manual (1:1 secondary covers, 48001 permission limits, IP whitelist, 45009 draft rate-limit, no auto-original flag). Built for To-B business accounts that grow organic search traffic through consistent daily publishing.

---

## 建议截图（上架时配图）

1. `预览：01 头条封面（2.35:1 横图）` + `02–08 次条封面（1:1 方图）`
2. `正文配图画廊`（卡片图 / 条形图 / 流程图，展示白字高对比）
3. `草稿箱效果`（8 篇合并为 1 条多图文）
4. `自动化任务配置页`（每日定时触发）

> 截图文件可用本 skill 仓库内的 `_coverpreview/`、`_figcheck_all/index.html` 生成。

---

## 上架步骤（人工）

1. 打开 WorkBuddy 技能市场提交入口（或对应仓库 PR 模板）。
2. 技术名填 `wechat-oa-daily-publisher`，版本 `1.0.0`，分类选 `opc-solo-business` + `content-creation`。
3. 展示名 / description / tags / requirements 复制本文件对应字段。
4. 上传 4 张建议截图。
5. 提交后等待市场审核（通常需平台 / 维护者人工过审，非即时上架）。

---

## 定价（市场展示）

- 自助版（源码 skill 包）：**¥899，一次性**
- 标准部署版（单账号 / 单环境首次验收）：**¥2999，一次性**
- 持续运维、人工审校和多账号定制：另行报价

详见 skill 内 `PRICING.md`。
