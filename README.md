# 公众号内容准备与草稿流水线 · wechat-oa-daily-publisher

> 把「客户专属关键词库」变成可审核的公众号候选内容、封面和草稿；客户人工核验后再决定是否群发。定时调度需在客户运行环境中另行配置与验收。

---

## 一句话卖点

它用于减少“每天从零想选题、写初稿、做配图、上传草稿”的重复劳动。内容效果、搜索排名、阅读量与成交不构成交付承诺；政策、财税、金融等时效内容必须人工核验来源。

---

## 你现在的痛点，它全管

| 痛点 | 这个 skill 怎么解决 |
|------|---------------------|
| 每天写 8 篇太累、招人贵 | 词库轮换生成 8 篇 Markdown 候选内容；是否定时运行由客户环境另行配置 |
| 封面做得丑，打开率 0.1% | 内置封面引擎：头条 2.35:1 横图、次条 1:1 方图，按微信规则做对 |
| 配图文字和色块糊在一起看不清 | 卡片文字统一白字加粗 + 深色描边，绝不与背景融色（这是踩过坑后固化进引擎的） |
| 不懂搜一搜，发了没流量 | 内置 SEO+GEO 内容打法：狠标题 + 真实搜索词 + 数字 + FAQ + 话题标签 + 去重轮转 |
| 踩微信 API 的坑（封面被裁、没权限、IP 白名单、删草稿限流） | 避坑手册把每一个坑都写明白了，代码里已内置防护 |

---

## 它能做什么

1. **每天自动写 8 篇**：第 1 篇是业务转化位（如融资产品），第 2–8 篇是引流长尾（政策 / 财税 / 知产 / 补贴等），覆盖你词库里的真实搜索词。
2. **自动生成封面**：头条横向大图、次条方形缩略图，品牌色统一，文字清晰不被裁切。
3. **可选正文配图渲染**：客户内容中使用 `fig:` 占位时才会生成配图；Demo 模板不包含未经审校的数据图。
4. **推送到草稿箱**：系统绝不删除任何旧草稿；如需删除，请客户在公众号后台逐条人工确认。
5. **内置 SEO + GEO 打法**：狠标题模板、FAQ 块（AI 引擎最爱引用的格式）、话题标签、关键词去重轮转，让文章持续被搜一搜和元宝 / 豆包 / 文心 / ChatGPT 引用。

---

## 包含什么（买到手的东西）

```
wechat-oa-daily-publisher/
├── SKILL.md                        ← 给 AI 看的触发条件与架构说明
├── README.md                       ← 你正在看的这份
├── PRICING.md                      ← 定价说明
├── scripts/
│   ├── wechat_publish.py           ← 发布流水线（封面+配图+草稿）
│   └── figures.py                  ← 配图渲染引擎 + 企业服务示例图
└── references/
    ├── wechat_api_gotchas.md       ← 微信 API 避坑手册（必读）
    ├── content_strategy.md         ← 搜一搜 SEO + GEO 流量打法
    ├── automation_prompt.md        ← 每日定时任务 prompt 模板（抄去建任务）
    └── config_template.json        ← 凭证配置模板
```

---

## 适合谁

- 企业服务 / 财税 / 知识产权 / 政策补贴 / 高新申报类 **To B 公众号**号主
- 想靠**搜一搜长尾**拿自然流量、不想天天烧钱投广的号
- 已经或打算**每天群发**、但内容产能跟不上的个人或小团队
- 手里有行业关键词库、想批量变现的运营者

---

## 5 步部署（自己动手版）

1. 为每位客户创建独立的 `customer-data/`；把 `references/config_template.json` 复制成 `customer-data/wechat_config.json`，再填 `appid` / `secret`、`author`、`brand`。凭证绝不进入通用包或版本库。
2. 把运行环境的出口 IP 加进公众号**IP 白名单**（同一页）。脚本启动会打印 `[出口IP]`，直接复制去加。
3. 装依赖（隔离虚拟环境）：`pip install -r requirements.txt`。
4. 按 [词库导入说明](references/KEYWORD_IMPORT.md) 复制分类规则、预览并导入客户词表；系统会创建 `keyword_library.json`、`used_keywords.json` 和私有导入报告。
5. 先运行 `python3 scripts/daily_gen.py --data-dir customer-data`，再运行 `python3 scripts/wechat_publish.py daily/当天日期 --data-dir customer-data --dry-run` 做不联网演练。完整步骤见 `references/FIRST_RUN_SOP.md`。

不想记命令时，macOS 可双击 `01-初始化客户数据.command`、`02-运行自检.command`、`03-导入词库.command`、`04-制作客户交付包.command`；Windows 使用同名 `.bat`。首次需在终端执行 `chmod +x *.command`。自检通过前不要尝试真实发布。

通用 Demo 包只能用 `python3 scripts/build_demo_package.py` 构建；该命令采用文件白名单并拦截常见手机号、真实公众号配置。`demo-templates/` 只用于流程演示，客户交付前必须替换为其行业内容并完成审校。

客户模板规范见 [TEMPLATE_SPEC.md](references/TEMPLATE_SPEC.md)。模板正文必须保留 `{{keyword}}`，否则跨日重复保护会拒绝“只换标题”的内容。

首次交付时直接发给客户的图文手册见 [CLIENT_VISUAL_GUIDE.md](references/CLIENT_VISUAL_GUIDE.md)。

## 两种 ZIP，别发错

- `wechat-oa-daily-publisher-demo.zip`：通用 Demo 包。用于展示、收藏和为新客户建立工作区；不含任何客户词库、账号配置或运行记录。
- `wechat-oa-daily-publisher-client.zip`：客户专属交付包。完成客户配置、词库导入、模板审校与验收后，双击 `04-制作客户交付包` 生成。它只带入客户词库 JSON、私有模板和 `brand-assets/` 品牌图片；`wechat_config.json`、日志、导入报告、备份及其他文件一律拒绝。

交付方照 [DELIVERY_OPERATOR_PLAYBOOK.md](references/DELIVERY_OPERATOR_PLAYBOOK.md) 执行；首次向客户要资料时直接复制 [CUSTOMER_INTAKE_FORM.md](references/CUSTOMER_INTAKE_FORM.md)；交付时使用 [CLIENT_HANDOFF_MESSAGE.md](references/CLIENT_HANDOFF_MESSAGE.md)。

> 嫌麻烦？看 PRICING.md 的「部署版」，我直接帮你配好跑通。

---

## 定制到你的行业

- **配图**：`scripts/figures.py` 自带一套「企业服务」示例图。真正可复用的是渲染引擎（`_cards` 卡片、`_barh` 条形、`_flow` 流程）。换领域只需新增 `fNN_y` 函数并在 `DISPATCH` 注册，文章里用 `![图说](fig:a)`～`fig:d` 引用。
- **封面分类**：`wechat_publish.py` 里的 `ART_NO_CAT` 把文章序号映射到分类标签，换成你自己的 8 个模块即可。
- **品牌色**：头条深黑 + 金橙，次条品牌深蓝 + 绿点缀，颜色元组在 `gen_cover()` 里直接改。

---

## 和市场上其他公众号 skill 的区别

| 对比项 | 本 skill | wechat-publisher | wechat-article-pro | khazix-writer |
|--------|---------|------------------|--------------------|---------------|
| 每天产出量 | **8 篇/天** | 手动 1 篇 | 单篇长文 | 单篇长文 |
| 内容来源 | **关键词库自动生成** | 你写好的 MD | AI 写单篇 | AI 写单篇 |
| 封面+配图 | **内置生成引擎** | 仅传图 | AI 封面 | 无 |
| 搜一搜 SEO 打法 | **内置完整打法** | 无 | 弱 | 无 |
| 旧草稿处理 | **始终保留，由客户后台人工删除** | 无 | 无 | 无 |
| 踩坑防护 | **避坑手册+代码内置** | 无 | 部分 | 无 |

一句话：别人帮你「写」或「发」，这个帮你把**整条每天自动产内容的流水线**建起来。

---

## 重要免责（必读）

- 发布只进**草稿箱**；「群发」和「声明原创」需在公众号后台手动点（微信草稿 API 不支持自动标原创）。
- 多数订阅号的 `freepublish`、`menu/create` 接口返回 **48001 无权限**，菜单、关键词自动回复需后台手动配。
- 流量是**日积月累**的：搜一搜只认持续日更，前几周数据低很正常，别断更、别砍篇数。

---

## 常见问题

**Q：需要懂代码吗？**
A：自助版需要会运行几条命令；标准部署版会完成首次安装与验收，但客户仍需使用自检、导词和后台审核流程。

**Q：一定要每天 8 篇吗？**
A：订阅号每天最多群发 1 次、最多 8 篇。想拿搜一搜长尾，建议拉满 8 篇覆盖更多词；你也可以改少，但流量积累会慢。

**Q：封面和配图能换成我的品牌色吗？**
A：能，颜色元组直接改，见上文「定制到你的行业」。

**Q：支持服务号吗？**
A：流水线本身通用，但服务号每月只有 4 次群发，不适合「每天 8 篇」打法；建议用订阅号。

**Q：词库从哪来？**
A：5118、站长工具、微信指数等导出的长尾词；本 skill 不附词库，需自备（企业服务示例词库结构见 config 说明）。

---

详见 `PRICING.md` 定价，按 `MARKETPLACE_LISTING.md` 上架到技能市场。
