# -*- coding: utf-8 -*-
"""
配图 HTML 预览生成器（评审用）
==============================
把 figures.py 里的 32 张图（f01_a..f08_d）渲染成 SVG，内联进一个 HTML 画廊，
按 8 篇文章分组，便于在浏览器里缩放、逐张审核配色/文字清晰度/排版。

用法：
    python build_figure_preview.py            # 生成 配图预览.html（同目录）
    python build_figure_preview.py out.html   # 指定输出路径

注意：本文件只用于「人工评审」，不影响发布。正式发布仍由 wechat_publish.py 走 PNG。
"""
import os
import sys
import io
import importlib.util

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

# 载入 figures 模块
spec = importlib.util.spec_from_file_location("figures", os.path.join(HERE, "figures.py"))
figures = importlib.util.module_from_spec(spec)
spec.loader.exec_module(figures)

DISPATCH = figures.DISPATCH

# 文章 → 模块中文名（与 daily_gen / templates 对齐）
ARTICLE = {
    "01": ("融资 · 企业贷款怎么申请", "#12A150"),
    "02": ("专精特新怎么申报", "#7C5CF0"),
    "03": ("高新技术企业认定", "#2563EB"),
    "04": ("注册资本实缴怎么操作", "#103A6B"),
    "05": ("研发费用加计扣除怎么算", "#EA8A12"),
    "06": ("企业专利怎么申请", "#0B2E5C"),
    "07": ("社保入税严查", "#DC4A3E"),
    "08": ("初创企业能领哪些补贴", "#475569"),
}
# 每张图一句话说明（帮助评审时定位）
FIGNOTE = {
    "01_a": "5 大核心门槛自查", "01_b": "贷款类型额度对比", "01_c": "申请 6 步流程", "01_d": "避坑 4 条",
    "02_a": "专精特新三级阶梯", "02_b": "各地奖励对比(武汉领衔)", "02_c": "申报 5 步走", "02_d": "申报时间节点",
    "03_a": "高新评分四项指标", "03_b": "示例企业自评得分", "03_c": "研发费用占比分档", "03_d": "申报周期约7个月",
    "04_a": "5 种实缴现金支出", "04_b": "各方式综合成本(对数)", "04_c": "知产出资 4 步", "04_d": "实缴避坑 4 条",
    "05_a": "研发费用归集构成", "05_b": "加计扣除省税对比", "05_c": "计算 4 步", "05_d": "易错 3 点",
    "06_a": "三种专利授权周期", "06_b": "官方费用减缴对比", "06_c": "发明专利 6 步", "06_d": "怎么选专利类型",
    "07_a": "社保入税 5 大问题", "07_b": "入税前 vs 入税后", "07_c": "社保合规 5 红线", "07_d": "应对 4 方案",
    "08_a": "初创 6 大类补贴", "08_b": "贴息额度对比(武汉领衔)", "08_c": "补贴申请 6 步", "08_d": "最易错过的 3 类",
}

PALETTE = [
    ("品牌绿 GREEN", "#12A150"), ("深蓝 DARK", "#103A6B"), ("蓝 BLUE", "#2563EB"),
    ("藏青 NAVY", "#0B2E5C"), ("灰 GREY", "#475569"), ("浅底 LIGHT", "#F2F7F4"),
    ("橙 ORANGE", "#EA8A12"), ("紫 PURPLE", "#7C5CF0"), ("红 RED", "#DC4A3E"),
    ("墨 INK(正文)", "#1F2A24"),
]


def render_svg(code):
    fn = DISPATCH[code]
    # 截获生成器内部的 _save，把 PNG 落盘换成 SVG 捕获，从而不污染工作区
    captured = {}

    def _save_capture(fig_obj, _path):
        buf = io.StringIO()
        fig_obj.savefig(buf, format="svg", dpi=110, bbox_inches="tight", facecolor="white")
        captured["svg"] = buf.getvalue()
        import matplotlib.pyplot as plt
        plt.close(fig_obj)

    import matplotlib.pyplot as plt
    old_save = figures._save
    figures._save = _save_capture
    try:
        fn(os.path.join(HERE, "_tmp_preview.png"))  # 路径无用，save 被截获
    finally:
        figures._save = old_save
    svg = captured.get("svg", "")
    # 去掉 xml 声明，便于内联；加 class 便于响应式
    svg = svg.replace('<?xml version="1.0" encoding="utf-8" standalone="no"?>\n', "")
    svg = svg.replace('<?xml version="1.0" encoding="utf-8" standalone="no"?>', "")
    return svg


def build(out_path):
    parts = []
    parts.append("""<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>公众号配图预览 · 评审</title>
<style>
  * { box-sizing: border-box; }
  body { margin:0; background:#f4f6f8; color:#1F2A24;
         font-family: "Microsoft YaHei","PingFang SC",sans-serif; }
  header { background:#103A6B; color:#fff; padding:22px 28px; }
  header h1 { margin:0 0 6px; font-size:22px; }
  header p { margin:0; opacity:.85; font-size:13px; }
  .legend { display:flex; flex-wrap:wrap; gap:10px; padding:16px 28px; background:#fff;
            border-bottom:1px solid #e3e8ec; }
  .legend .sw { display:flex; align-items:center; gap:6px; font-size:12px; color:#475569; }
  .legend .box { width:16px; height:16px; border-radius:4px; border:1px solid rgba(0,0,0,.1); }
  .wrap { max-width:1180px; margin:0 auto; padding:20px 18px 60px; }
  .article { background:#fff; border-radius:14px; padding:18px 20px; margin:18px 0;
             box-shadow:0 1px 4px rgba(16,58,107,.08); }
  .article h2 { margin:0 0 4px; font-size:18px; display:flex; align-items:center; gap:10px; }
  .article .tag { font-size:12px; color:#fff; padding:2px 10px; border-radius:20px; }
  .grid { display:grid; grid-template-columns:repeat(2,1fr); gap:16px; margin-top:14px; }
  @media(max-width:780px){ .grid{grid-template-columns:1fr;} }
  .figcard { border:1px solid #e3e8ec; border-radius:10px; padding:12px; background:#fff; }
  .figcard .cap { font-size:13px; font-weight:bold; margin-bottom:8px; color:#103A6B; }
  .figcard .sub { font-size:11px; color:#475569; margin-bottom:8px; }
  .figcard svg { width:100%; height:auto; display:block; background:#fff; }
  .foot { text-align:center; color:#8a97a0; font-size:12px; padding:24px; }
</style></head><body>
<header><h1>公众号正文配图预览（评审稿）</h1>
<p>共 32 张 · 按 8 篇文章分组 · 可缩放逐张审核配色 / 文字清晰度 / 排版。SVG 由 figures.py 实时渲染，与发布器同源。</p></header>
<div class="legend">""")
    for name, hexv in PALETTE:
        parts.append(f'<div class="sw"><span class="box" style="background:{hexv}"></span>{name} {hexv}</div>')
    parts.append('</div><div class="wrap">')

    for art_no in sorted(ARTICLE.keys()):
        title, color = ARTICLE[art_no]
        parts.append(f'<section class="article"><h2><span class="tag" style="background:{color}">文章 {art_no}</span>{title}</h2>')
        parts.append('<div class="grid">')
        for fid in ["a", "b", "c", "d"]:
            code = f"{art_no}_{fid}"
            svg = render_svg(code)
            note = FIGNOTE.get(code, "")
            parts.append(
                f'<div class="figcard"><div class="cap">{code}</div>'
                f'<div class="sub">{note}</div>{svg}</div>')
        parts.append('</div></section>')

    parts.append('<div class="foot">评审稿 · 与 wechat_publish.py 同源生成 · 确认无误后由发布脚本输出 PNG</div>')
    parts.append('</div></body></html>')

    with open(out_path, "w", encoding="utf-8") as f:
        f.write("".join(parts))
    return out_path


if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "配图预览.html")
    p = build(out)
    print("生成预览:", p, "大小:", os.path.getsize(p), "字节")
