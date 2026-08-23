# 2999 部署版｜交付执行手册

这份文件只给交付方使用。目标不是“把 ZIP 发出去”，而是让客户在自己的电脑上完成一次可验证的内容准备流程。

## 一、售前先判断是否适合

向客户收集 [CUSTOMER_INTAKE_FORM.md](CUSTOMER_INTAKE_FORM.md) 的信息。以下任一项不满足，先不承诺部署：

- 没有可用公众号，或无法由账号主体操作后台；
- 不愿提供行业方向、历史文章、产品资料或首批词表；
- 期待无人审核自动群发、保证流量或保证成交。

## 二、开始部署前：建立客户工作区

1. 复制 Demo 包到一个新文件夹，文件夹命名为 `客户简称-公众号内容准备`。
2. 让客户本人填写 `customer-data/wechat_config.json` 的 `appid`、`secret`、作者名和品牌名；交付方不通过微信收取或保存 secret。
3. 根据客户资料修改 `customer-data/templates/` 下的 8 个模板，保留 `{{keyword}}`。
4. 用 `03-导入词库` 预览并导入客户词表；确认分类和未分类词。
5. 填写 [CLIENT_DELIVERY_RECORD.md](CLIENT_DELIVERY_RECORD.md)，记录客户名、目录、日期和实际验收情况。该记录不要写 secret。

## 三、交付前验收（必须逐项完成）

- [ ] `02-运行自检` 通过，或已记录明确的环境问题与处理方式。
- [ ] 每个模板都保留 `{{keyword}}`，且内容已按客户行业审校。
- [ ] 已生成当天候选内容，未出现跨日重复或未分类词意外写入。
- [ ] 已执行一次 `--dry-run`，报告无阻断错误。
- [ ] 客户在自己的公众号后台确认至少一篇真实草稿存在；未完成则不得写“已验收”。
- [ ] 客户已理解：事实、版权、原创声明、平台合规和最终群发均由账号主体决定。
- [ ] 客户已收到 [CLIENT_VISUAL_GUIDE.md](CLIENT_VISUAL_GUIDE.md) 与 [CLIENT_HANDOFF_MESSAGE.md](CLIENT_HANDOFF_MESSAGE.md)。

## 四、制作并发送客户交付包

1. 双击 `04-制作客户交付包`，生成 `dist/wechat-oa-daily-publisher-client.zip`。
2. 该 ZIP 只会带入客户词库 JSON、`templates/` 下的 Markdown 模板，以及 `brand-assets/` 下的品牌图片。`wechat_config.json`、日志、导入报告、备份和其他文件都会被拒绝。
3. 发送 ZIP 前，打开它确认含有 `customer-data/keyword_library.json` 和 `customer-data/templates/`，且不含 `wechat_config.json`。
4. 按 [RECORDING_SCRIPT.md](RECORDING_SCRIPT.md) 录制首次操作视频，文件命名为“客户简称-首次操作录屏-YYYYMMDD”，发送给客户后在交付记录填写文件名、发送日期与确认人。
5. 将 [CLIENT_HANDOFF_MESSAGE.md](CLIENT_HANDOFF_MESSAGE.md) 的话术复制给客户，并约定 7 天内只处理安装故障。

## 五、7 天支持边界

属于安装支持：依赖安装、目录路径、词表导入格式、模板缺少 `{{keyword}}`、自检和 dry-run 报错。

不属于本次部署：每天代写、改稿、选题代运营、事实与合规审校、替客户群发、流量或成交优化、长期监控与告警。

定时任务配置、真实定时触发验证和失败提醒也不属于一次部署版；只有单独约定运行环境、调度方式、维护人和验收条件后，才能加入交付范围。

## 六、出现问题时

先让客户运行 `02-运行自检`，只发送 `.runtime/reports/` 中的失败报告。不要发送 `appid`、`secret`、登录截图或完整客户资料。
