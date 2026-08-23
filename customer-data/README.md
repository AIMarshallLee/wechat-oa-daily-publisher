# 客户交付数据目录（不随通用 Demo 分发）

每个客户单独创建一个 `customer-data/` 目录，并只在客户机器或获授权的私有存储中保留：

```text
customer-data/
├── wechat_config.json      # 公众号 appid / secret / author / brand，绝不提交或发群
├── keyword_library.json    # 该客户自己的行业词库
├── keyword_rules.json      # 该客户的 8 个内容模块及自动分类规则
└── used_keywords.json      # 该客户自己的去重状态，初始为 {}
```

启动前复制 `../references/config_template.json` 为 `wechat_config.json`，再填写真实值。不要把客户品牌、手机号、账号凭证、远控信息或私有素材放进通用 Skill 包。

导入词库时，先复制 `keyword_rules.example.json` 为 `keyword_rules.json`，按客户行业改模块名和 `include` 词根。使用方式见 `../references/KEYWORD_IMPORT.md`。
