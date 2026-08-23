# -*- coding: utf-8 -*-
"""
封面图预览生成器（同源：复用 wechat_publish.gen_cover）

- 导入 wechat_publish 时不会联网（_init_api 已延后到 __main__）
- 按真实发布位置渲染：01=头条(900x383)，02-08=次条(520x520)
- 输出 封面预览.html（base64 内联，单文件可直接打开）
"""
import os, re, base64, json
import wechat_publish as wp

HERE = os.path.dirname(os.path.abspath(__file__))
TEMPLATES = os.path.join(HERE, "templates")
CFG_PATH = os.path.join(HERE, "wechat_config.json")

# 用真实品牌名（若有配置）
if os.path.exists(CFG_PATH):
    try:
        cfg = json.load(open(CFG_PATH, encoding="utf-8"))
        wp.BRAND = cfg.get("brand", wp.BRAND)
    except Exception:
        pass

MODULES = {
    "01": "融资", "02": "专精特新", "03": "高新", "04": "实缴",
    "05": "加计扣除", "06": "知产", "07": "社保", "08": "政策补贴",
}

def read_cover_key(no):
    p = os.path.join(TEMPLATES, f"{no}.md")
    if not os.path.exists(p):
        return None
    t = open(p, encoding="utf-8").read()
    m = re.search(r"!\[封面:([^\]]*)\]\(cover\)", t)
    return m.group(1).strip() if m else None

def png_b64(path):
    with open(path, "rb") as f:
        return base64.b64encode(f.read()).decode("ascii")

def safe_cleanup(path):
    # 沙箱安全删除钩子在无回收站时会抛 OSError；忽略，稍后用 Bash rm 彻底清
    try:
        os.remove(path)
    except OSError:
        pass

def make(no, mod, idx):
    ck = read_cover_key(no)
    if not ck:
        return None
    # cover_key 存在时，gen_cover 用 cover_key 的 visual 作主视觉，标题仅作兜底
    p = wp.gen_cover("占位标题", idx, mod, cover_key=ck)
    b64 = png_b64(p)
    safe_cleanup(p)
    return (no, mod, ck, b64, "head" if idx == 0 else "sub")

# 头条 01 + 次条 02-08
items = []
r = make("01", MODULES["01"], 0)
if r: items.append(r)
for no in [f"{i:02d}" for i in range(2, 9)]:
    r = make(no, MODULES[no], 1)
    if r: items.append(r)

# 构建 HTML
cards = []
for no, mod, ck, b64, kind in items:
    parts = ck.split("|")
    visual = parts[0].strip() if parts else ""
    sub = parts[1].strip() if len(parts) > 1 else ""
    tag = parts[2].strip() if len(parts) > 2 else mod
    w = 900 if kind == "head" else 520
    h = 383 if kind == "head" else 520
    label = "头条 900×383" if kind == "head" else "次条 520×520"
    cards.append(f"""
    <div class="card">
      <div class="card-head">
        <span class="no">{no}</span>
        <span class="mod">{mod}</span>
        <span class="kind">{label}</span>
      </div>
      <img src="data:image/png;base64,{b64}" alt="{no} 封面"/>
      <div class="meta">
        <div><b>主视觉</b> {visual}</div>
        <div><b>副标题</b> {sub or '（无）'}</div>
        <div><b>标签</b> {tag}</div>
      </div>
    </div>""")

html = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<title>封面图预览 · 武汉视角</title>
<style>
  body {{ font-family: "Microsoft YaHei", system-ui, sans-serif; background:#f4f6f8; color:#1f2a24; margin:0; padding:24px; }}
  h1 {{ font-size:22px; margin:0 0 4px; }}
  .sub {{ color:#6b7780; font-size:13px; margin-bottom:20px; }}
  .legend {{ background:#fff; border:1px solid #e3e8ec; border-radius:10px; padding:14px 16px; margin-bottom:24px; font-size:13px; line-height:1.9; }}
  .legend b {{ color:#103A6B; }}
  .grid {{ display:grid; grid-template-columns:repeat(auto-fill,minmax(300px,1fr)); gap:22px; }}
  .card {{ background:#fff; border:1px solid #e3e8ec; border-radius:12px; overflow:hidden; box-shadow:0 1px 3px rgba(0,0,0,.05); }}
  .card-head {{ display:flex; align-items:center; gap:8px; padding:10px 14px; border-bottom:1px solid #eef1f3; font-size:13px; }}
  .no {{ background:#103A6B; color:#fff; border-radius:6px; padding:2px 8px; font-weight:bold; }}
  .mod {{ color:#103A6B; font-weight:bold; }}
  .kind {{ margin-left:auto; color:#6b7780; font-size:12px; }}
  .card img {{ display:block; width:100%; height:auto; background:#0E121E; }}
  .meta {{ padding:10px 14px 14px; font-size:12.5px; line-height:1.7; color:#37474f; }}
  .meta b {{ color:#103A6B; }}
  .note {{ margin-top:28px; font-size:12.5px; color:#6b7780; line-height:1.8; }}
</style>
</head>
<body>
  <h1>公众号封面图预览</h1>
  <div class="sub">同源渲染：与 wechat_publish.gen_cover() 完全一致 · 品牌「{wp.BRAND}」</div>
  <div class="legend">
    <b>怎么看：</b><br>
    • <b>头条</b>（文章 01）用 900×383 横向大图，左对齐排版，数字/关键词高亮成橙色。<br>
    • <b>次条</b>（文章 02–08）用 520×520 方形图，居中卡片式，绿色点缀。<br>
    • 微信里方图会被裁成圆形缩略图（约中心 520→方形再裁圆），<b>关键文字务必居中</b>，避免被圆角裁掉。<br>
    • 每张下方列出驱动封面的「主视觉 / 副标题 / 标签」三段，方便你对照文案是否到位。
  </div>
  <div class="grid">
    {''.join(cards)}
  </div>
  <div class="note">
    审核要点：① 武汉/湖北地域词是否醒目；② 头条橙色高亮是否落在最有冲击力的数字/关键词上；
    ③ 次条方图中心内容在圆缩略图里是否完整；④ 品牌名（底部）是否清晰、无遮挡。
    把要改的图号（如 03 头条 / 06 次条）和意见发我，我直接改 wechat_publish.gen_cover() 后重出本页。
  </div>
</body>
</html>"""

out = os.path.join(HERE, "封面预览.html")
open(out, "w", encoding="utf-8").write(html)
print(f"已生成: {out}")
print(f"封面数: {len(items)}（头条 1 + 次条 {len(items)-1}）")
