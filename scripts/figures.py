# -*- coding: utf-8 -*-
"""
公众号正文配图生成模块（matplotlib，品牌绿+深蓝配色）
按文章编号 + 图序分派：gen_figure('01','a', out_dir) -> 返回 PNG 路径
所有中文使用 msyh.ttc，零乱码。

===== 这是「企业服务」领域的示例图库 =====
复用方式：下方 _cards / _barh / _flow / _txt / _new / _save / _title 是**通用渲染引擎**，
与领域无关，直接复用即可。要换成你自己的内容，只需：
  1) 仿照 f01_a ... f08_d 写 fNN_y(path) 函数（NN=文章号 01-08，y=a/b/c/d）；
  2) 在底部 DISPATCH 里登记 "NN_y": fNN_y；
  3) 文章 Markdown 里写 ![图说](fig:a) ... ![图说](fig:d) 占位，发布脚本会自动替换。

===== 两个必须保留的渲染铁律（否则会重蹈「文字看不清」的坑）=====
  - _cards：左侧色条上的标签文字一律用 白色加粗 + 深色描边（path_effects.withStroke），
    绝不能用和色条同色的字；左色条宽度 >= 0.10，标签居中。
  - _barh：底部注释一律挪到 figure 底部图注区（subplots_adjust(bottom=...) + fig.text），
    绝不要写在 axes 内部压坐标轴/条形；超 70 字自动换行。
"""
import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Rectangle
import matplotlib.font_manager as _fm
import matplotlib.patheffects as pe
import textwrap

# 优先使用客户机器已有的中文字体；可用 OA_CJK_FONT 显式指定。
FONT_CANDIDATES = [
    os.environ.get("OA_CJK_FONT", ""),
    "C:/Windows/Fonts/msyh.ttc",
    "/System/Library/Fonts/STHeiti Medium.ttc",
    "/System/Library/Fonts/Supplemental/Songti.ttc",
    os.path.expanduser("~/Library/Fonts/SourceHanSansSC-Normal.ttf"),
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
    "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc",
]
FONT = next((path for path in FONT_CANDIDATES if path and os.path.exists(path)), "")
if FONT:
    _fm.fontManager.addfont(FONT)
    FONT_PROP = _fm.FontProperties(fname=FONT)
    plt.rcParams["font.sans-serif"] = [FONT_PROP.get_name()]
else:
    FONT_PROP = None
    print("[WARN] 未找到中文字体；请设置 OA_CJK_FONT，配图中的中文可能无法正常显示")
plt.rcParams["axes.unicode_minus"] = False

GREEN = "#12A150"; DARK = "#103A6B"; BLUE = "#2563EB"; NAVY = "#0B2E5C"
GREY = "#475569"; LIGHT = "#F2F7F4"; ORANGE = "#EA8A12"; PURPLE = "#7C5CF0"; RED = "#DC4A3E"
INK  = "#1F2A24"

def _txt(ax, x, y, s, size=12, color=INK, weight="normal", ha="left", va="center", fp=FONT_PROP, **kw):
    ax.text(x, y, s, fontsize=size, color=color, fontweight=weight, ha=ha, va=va, fontproperties=fp, **kw)

def _new(w=7.5, h=4.4):
    return plt.subplots(figsize=(w, h), dpi=150)

def _save(fig, path):
    fig.savefig(path, dpi=150, bbox_inches="tight", facecolor="white")
    plt.close(fig)

def _title(fig, text, size=15, color=GREEN, y=0.95):
    fig.suptitle(text, fontsize=size, color=color, fontweight="bold", fontproperties=FONT_PROP, y=y)

# ---------- 通用卡片列表 ----------
def _cards(ax, cards, title, subtitle=None, tag_w=0.34):
    ax.axis("off")
    ax.set_xlim(0, 1); ax.set_ylim(0, 1)
    if title:
        _txt(ax, 0.0, 0.96, title, 16, GREEN, "bold")
    if subtitle:
        _txt(ax, 0.0, 0.895, subtitle, 10.5, GREY)
    n = len(cards)
    top = 0.85 if subtitle else 0.90
    bottom = 0.03
    gap = 0.035 if n <= 5 else 0.025
    h = (top - bottom - gap * (n - 1)) / n
    for i, c in enumerate(cards):
        y0 = top - i * (h + gap)
        color = c.get("color", GREEN)
        bar_w = 0.10
        ax.add_patch(Rectangle((0.0, y0 - h), 1.0, h, facecolor=LIGHT, transform=ax.transAxes, zorder=1))
        ax.add_patch(Rectangle((0.0, y0 - h), bar_w, h, facecolor=color, transform=ax.transAxes, zorder=2))
        _txt(ax, bar_w / 2, y0 - h / 2, c.get("tag", ""), 13, "white", "bold",
             ha="center", va="center", zorder=3,
             path_effects=[pe.withStroke(linewidth=2.5, foreground=(0, 0, 0, 0.35))])
        head_y = y0 - h / 2 + h * 0.19
        sub_y = y0 - h / 2 - h * 0.19
        _txt(ax, tag_w, head_y, c.get("head", ""), 13, INK, "bold", va="center", zorder=3)
        if c.get("sub"):
            _txt(ax, tag_w, sub_y, c.get("sub", ""), 10, GREY, va="center", zorder=3)

# ---------- 通用水平条形 ----------
def _barh(ax, labels, vals, colors, xlabel=None, note=None, fmt="{:.0f}"):
    y = list(range(len(labels)))
    ax.barh(y, vals, color=colors, height=0.58, zorder=3)
    ax.set_yticks(y); ax.set_yticklabels(labels, fontproperties=FONT_PROP, fontsize=11)
    for i, v in enumerate(vals):
        ax.text(v, i, " " + fmt.format(v), va="center", fontsize=10, color=INK, fontproperties=FONT_PROP)
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(axis="x", color="#e8eef0", zorder=0)
    if xlabel:
        ax.set_xlabel(xlabel, fontproperties=FONT_PROP, fontsize=10, color=GREY)
    if note:
        fig = ax.figure
        fig.subplots_adjust(bottom=0.22)
        note_text = note if len(note) <= 70 else "\n".join(textwrap.wrap(note, width=70))
        fig.text(0.5, 0.08, note_text, ha="center", va="bottom", fontsize=9, color=GREY, fontproperties=FONT_PROP)

# ================= 01 企业贷款 =================
def f01_a(path):
    fig, ax = _new(7.5, 5.6)
    _cards(ax, [
        {"tag": "①", "color": GREEN, "head": "经营年限", "sub": "注册满 1-2 年（科技/专精特新可放宽至 6 个月）"},
        {"tag": "②", "color": BLUE, "head": "流水与纳税", "sub": "月均对公流水 30 万+，近 1 年纳税 5 万+（A/B 级）"},
        {"tag": "③", "color": ORANGE, "head": "信用记录", "sub": "企业征信无不良，法人近 2 年累计逾期 ≤ 6 次"},
        {"tag": "④", "color": PURPLE, "head": "资质加分项", "sub": "高新 / 专精特新 / 专利 → 额度上浮 30%-100%"},
        {"tag": "⑤", "color": DARK, "head": "经营真实性", "sub": "固定场所 + 真实上下游合同 + 正常对公进出账"},
    ], "企业贷款 5 大核心门槛（逐条自查）", "5 项全过线，才能谈批多少、利率多少")
    _save(fig, path)

def f01_b(path):
    fig, ax = _new(7.5, 5.0)
    _barh(ax,
        ["信用贷", "税贷", "科创贷", "知识产权质押", "应收账款保理"],
        [500, 300, 2000, 500, 800],
        [BLUE, GREEN, GREEN, DARK, ORANGE],
        xlabel="额度上限（万元）",
        note="注：信用贷/税贷/科创贷为常见额度上限；知产质押按评估值 30-50%、保理按账款 70-90% 折算示意")
    _title(fig, "不同贷款类型额度上限对比")
    _save(fig, path)

# ================= 02 专精特新 =================
def f02_a(path):
    fig, ax = _new(7.5, 5.2)
    ax.axis("off"); ax.set_xlim(0, 1); ax.set_ylim(0, 1)
    _title(fig, "专精特新三级阶梯（必须逐级申报）", y=0.96)
    tiers = [
        ("专精特新『小巨人』", "国家级 · 最高 100 万+ · 融资绿色通道", PURPLE, 0.5, 0.58, 0.18),
        ("专精特新中小企业", "市级/省级 · 10-100 万奖励", BLUE, 0.5, 0.34, 0.22),
        ("创新型中小企业", "基础层 · 入库即可", GREEN, 0.5, 0.10, 0.26),
    ]
    for name, desc, col, cx, yb, h in tiers:
        w = 0.64
        ax.add_patch(FancyBboxPatch((cx - w / 2, yb), w, h, boxstyle="round,pad=0.005,rounding_size=0.03",
                                    facecolor=col, transform=ax.transAxes, zorder=2))
        _txt(ax, cx, yb + h - 0.07, name, 13, "white", "bold", ha="center", va="center", zorder=3)
        _txt(ax, cx, yb + 0.05, desc, 9.5, "white", ha="center", va="center", zorder=3)
    ax.annotate("", xy=(0.5, 0.62), xytext=(0.5, 0.58), arrowprops=dict(arrowstyle="-|>", color=GREY, lw=2))
    ax.annotate("", xy=(0.5, 0.36), xytext=(0.5, 0.34), arrowprops=dict(arrowstyle="-|>", color=GREY, lw=2))
    _save(fig, path)

def f02_b(path):
    fig, ax = _new(7.5, 4.4)
    cities = ["武汉", "湖北(其他地市)", "上海浦东", "深圳", "苏州"]
    zx = [20, 15, 25, 20, 20]
    jr = [80, 60, 100, 50, 50]
    y = range(len(cities))
    ax.barh([i + 0.2 for i in y], zx, height=0.38, color=BLUE, label="专精特新奖励", zorder=3)
    ax.barh([i - 0.2 for i in y], jr, height=0.38, color=GREEN, label="小巨人奖励", zorder=3)
    ax.set_yticks(list(y)); ax.set_yticklabels(cities, fontproperties=FONT_PROP, fontsize=11)
    for i in y:
        ax.text(zx[i], i + 0.2, " " + str(zx[i]), va="center", fontsize=9, fontproperties=FONT_PROP, color=INK)
        ax.text(jr[i], i - 0.2, " " + str(jr[i]), va="center", fontsize=9, fontproperties=FONT_PROP, color=INK)
    ax.legend(prop=FONT_PROP, fontsize=9, loc="upper right", frameon=False)
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(axis="x", color="#e8eef0", zorder=0)
    ax.set_xlabel("奖励金额（万元，示意）", fontproperties=FONT_PROP, fontsize=10, color=GREY)
    _title(fig, "专精特新 / 小巨人奖励对比（武汉领衔）")
    _save(fig, path)

# ================= 03 高新 =================
def f03_a(path):
    fig, ax = _new(6.6, 4.6)
    sizes = [30, 30, 20, 20]
    labels = ["知识产权\n30 分", "成果转化\n30 分", "研发管理\n20 分", "成长性\n20 分"]
    colors = [GREEN, BLUE, ORANGE, PURPLE]
    wedges, texts, autotexts = ax.pie(sizes, labels=labels, colors=colors, autopct=lambda p: f"{int(p)}分",
           startangle=90, wedgeprops=dict(width=0.42, edgecolor="white"),
           textprops=dict(fontproperties=FONT_PROP, fontsize=11, color=INK),
           pctdistance=0.78)
    for _t in autotexts:
        _t.set_color("white")
    _title(fig, "高新评分四项指标（满分 100，通过线 70）", 12)
    _save(fig, path)

def f03_b(path):
    fig, ax = _new(7.5, 3.6)
    cats = ["知识产权", "成果转化", "研发管理", "成长性"]
    vals = [28, 22, 16, 14]
    colors = [GREEN, BLUE, ORANGE, PURPLE]
    left = 0
    for i, v in enumerate(vals):
        ax.barh(0, v, left=left, color=colors[i], height=0.5, zorder=3)
        ax.text(left + v / 2, 0, f"{cats[i]}\n{v}分", ha="center", va="center", fontsize=9.5,
                color="white", fontweight="bold", fontproperties=FONT_PROP)
        left += v
    ax.axvline(70, color=RED, ls="--", lw=2, zorder=4)
    ax.text(70, 0.42, " 通过线 70 分", color=RED, fontsize=10, fontproperties=FONT_PROP, va="bottom")
    ax.set_xlim(0, 90); ax.set_ylim(-0.5, 0.6)
    ax.set_yticks([]); ax.spines[["top", "right", "left"]].set_visible(False)
    ax.set_xticks([])
    _title(fig, "示例企业自评得分：合计 80 分 → 过线（达标）", 14)
    _save(fig, path)

# ================= 04 实缴 =================
def f04_a(path):
    fig, ax = _new(7.5, 5.0)
    _barh(ax,
        ["货币出资", "知识产权出资", "实物资产出资", "土地使用权出资", "债权转股权"],
        [500, 0, 0, 0, 0],
        [RED, GREEN, GREEN, GREEN, GREEN],
        xlabel="现金支出（万元，以注册资本 500 万为例）",
        note="货币出资需真金白银 500 万；其余 4 种方式现金支出为 0，靠资产/债权作价")
    _title(fig, "5 种实缴方式现金支出对比")
    _save(fig, path)

def f04_b(path):
    fig, ax = _new(7.5, 5.0)
    _barh(ax,
        ["货币出资", "知识产权出资", "实物资产出资", "债权转股权"],
        [500, 5.5, 3.5, 1.5],
        [RED, GREEN, GREEN, GREEN],
        xlabel="综合成本（万元，对数轴）",
        note="知识产权出资最省：不掏现金，仅评估+手续 3-8 万，还能顺带完成专利布局")
    ax.set_xscale("log")
    _title(fig, "500 万注册资本各方式综合成本")
    _save(fig, path)

# ================= 05 加计扣除 =================
def f05_a(path):
    fig, ax = _new(7.0, 4.4)
    labels = ["研发人员工资社保", "研发材料费", "设备折旧", "软件摊销", "委托外部研发"]
    sizes = [120, 40, 20, 8, 24]
    colors = [GREEN, BLUE, ORANGE, PURPLE, DARK]
    wedges, texts, autotexts = ax.pie(sizes, labels=labels, colors=colors, autopct=lambda p: f"{p*2.12:.0f}万",
           startangle=90, textprops=dict(fontproperties=FONT_PROP, fontsize=10, color=INK))
    for _t in autotexts:
        _t.set_color("white")
    _title(fig, "研发费用归集构成（实例合计 212 万）", 12)
    _save(fig, path)

def f05_b(path):
    fig, ax = _new(7.5, 3.8)
    _barh(ax,
        ["一般企业 25%", "高新技术企业 15%", "小微企业 5%"],
        [53.0, 31.8, 10.6],
        [BLUE, GREEN, PURPLE],
        xlabel="加计扣除省税（万元，以归集 212 万、100% 加计为例）")
    _title(fig, "加计扣除能省多少税？")
    _save(fig, path)

# ================= 06 专利 =================
def f06_a(path):
    fig, ax = _new(7.5, 3.8)
    labels = ["发明专利", "实用新型", "外观设计"]
    low = [18, 6, 3]; high = [36, 12, 6]
    colors = [GREEN, BLUE, ORANGE]
    for i, lb in enumerate(labels):
        ax.hlines(i, low[i], high[i], color=colors[i], lw=6, zorder=3)
        ax.text(low[i], i + 0.18, f"{low[i]}", ha="center", fontsize=9, fontproperties=FONT_PROP, color=colors[i])
        ax.text(high[i], i + 0.18, f"{high[i]}", ha="center", fontsize=9, fontproperties=FONT_PROP, color=colors[i])
    ax.set_yticks(range(3)); ax.set_yticklabels(labels, fontproperties=FONT_PROP, fontsize=11)
    ax.set_xlabel("授权周期（月）", fontproperties=FONT_PROP, fontsize=10, color=GREY)
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(axis="x", color="#e8eef0", zorder=0)
    _title(fig, "三种专利授权周期对比")
    _save(fig, path)

def f06_b(path):
    fig, ax = _new(7.5, 4.0)
    labels = ["发明专利(前6年)", "实用新型(前3年)"]
    org = [11000, 2500]; red = [2000, 550]
    y = range(2)
    ax.barh([i + 0.2 for i in y], org, height=0.38, color=GREY, label="原价", zorder=3)
    ax.barh([i - 0.2 for i in y], red, height=0.38, color=GREEN, label="减缴 85% 后", zorder=3)
    ax.set_yticks(list(y)); ax.set_yticklabels(labels, fontproperties=FONT_PROP, fontsize=11)
    for i in y:
        ax.text(org[i], i + 0.2, " " + str(org[i]), va="center", fontsize=9, fontproperties=FONT_PROP, color=INK)
        ax.text(red[i], i - 0.2, " " + str(red[i]), va="center", fontsize=9, fontproperties=FONT_PROP, color=INK)
    ax.legend(prop=FONT_PROP, fontsize=9, loc="upper right", frameon=False)
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(axis="x", color="#e8eef0", zorder=0)
    ax.set_xlabel("官方费用（元）", fontproperties=FONT_PROP, fontsize=10, color=GREY)
    _title(fig, "专利申请官方费用对比（年收入<100万可减缴）", 14)
    _save(fig, path)

# ================= 07 社保入税 =================
def f07_a(path):
    fig, ax = _new(7.5, 5.2)
    _cards(ax, [
        {"tag": "①", "color": RED, "head": "社保基数 ≠ 实际工资", "sub": "按最低基数缴，税务大数据一比便知，需补差+滞纳金"},
        {"tag": "②", "color": ORANGE, "head": "个税/社保/流水三者不符", "sub": "三套数据交叉比对，差额超 20% 自动预警"},
        {"tag": "③", "color": PURPLE, "head": "挂靠代缴全面违规", "sub": "无真实劳动关系、第三方代缴、异地挂靠均违规"},
        {"tag": "④", "color": BLUE, "head": "临时工/兼职社保不清", "sub": "是否构成劳动关系决定要不要缴，易漏缴"},
        {"tag": "⑤", "color": DARK, "head": "影响融资与资质申报", "sub": "高新/专精特新/贷款/上市尽调都是必查项"},
    ], "社保入税后企业面临的 5 大问题", "2026 税务大数据监管全面深化")
    _save(fig, path)

def f07_b(path):
    fig, ax = _new(7.5, 4.4)
    ax.axis("off"); ax.set_xlim(0, 1); ax.set_ylim(0, 1)
    _title(fig, "社保入税前 vs 入税后")
    ax.add_patch(FancyBboxPatch((0.04, 0.08), 0.42, 0.78, boxstyle="round,pad=0.005,rounding_size=0.03",
                                facecolor="#EAF6EF", transform=ax.transAxes, zorder=1))
    _txt(ax, 0.25, 0.80, "入税前（社保局征收）", 12.5, GREEN, "bold", ha="center")
    for i, t in enumerate(["按最低基数缴：普遍可行", "三套数据各管各，难比对", "挂靠/代缴灰色地带多", "违规成本低、稽查少"]):
        _txt(ax, 0.08, 0.68 - i * 0.15, "• " + t, 10.5, INK, ha="left")
    ax.add_patch(FancyBboxPatch((0.54, 0.08), 0.42, 0.78, boxstyle="round,pad=0.005,rounding_size=0.03",
                                facecolor="#FDECEA", transform=ax.transAxes, zorder=1))
    _txt(ax, 0.75, 0.80, "入税后（税务征收）", 12.5, RED, "bold", ha="center")
    for i, t in enumerate(["按最低基数：基本不可能", "工资/社保/个税/银行流水交叉比对", "挂靠代缴=违规，2-5 倍罚款", "差额>20% 自动预警、信用惩戒"]):
        _txt(ax, 0.58, 0.68 - i * 0.15, "• " + t, 10.5, INK, ha="left")
    _save(fig, path)

# ================= 08 补贴 =================
def f08_a(path):
    fig, ax = _new(7.5, 5.4)
    _cards(ax, [
        {"tag": "①", "color": GREEN, "head": "创业启动补贴", "sub": "一次性 1-10 万，注册满 6 月、正常经营即申"},
        {"tag": "②", "color": BLUE, "head": "场地租金补贴", "sub": "最高 3 万/年，连补 2-3 年"},
        {"tag": "③", "color": ORANGE, "head": "社保补贴", "sub": "按企业承担部分 30%-50% 退还，招人越多省越多"},
        {"tag": "④", "color": PURPLE, "head": "税收优惠", "sub": "小微所得税 5%、高新 15%、研发加计双倍扣"},
        {"tag": "⑤", "color": DARK, "head": "创业贷款贴息", "sub": "额度 200-500 万，部分城市前 3 年全额贴息"},
        {"tag": "⑥", "color": RED, "head": "人才引进补贴", "sub": "本科 1.5 万起，硕博最高 50 万"},
    ], "初创企业能领的 6 大类补贴", "覆盖场地/社保/税收/贷款/人才多个维度")
    _save(fig, path)

def f08_b(path):
    fig, ax = _new(7.5, 5.0)
    _barh(ax,
        ["武汉", "湖北(其他地市)", "上海", "深圳", "苏州"],
        [500, 300, 300, 300, 300],
        [GREEN, BLUE, ORANGE, PURPLE, DARK],
        xlabel="贷款贴息额度上限（万元，示意）",
        note="另：招 10 名员工按社保企业部分 50% 补贴，3 年可省约 36 万")
    _title(fig, "各地创业贷款贴息额度对比（武汉领衔）")
    _save(fig, path)

# ============== 通用：横向步骤流 ==============
def _flow(ax, steps, title, step_colors=None):
    fig = ax.figure
    ax.axis("off"); ax.set_xlim(0, 1); ax.set_ylim(0, 1)
    _title(fig, title)
    n = len(steps)
    x0, x1 = 0.03, 0.97
    gap = 0.052 if n <= 5 else 0.04
    bw = (x1 - x0 - gap * (n - 1)) / n
    for i, (head, sub) in enumerate(steps):
        x = x0 + i * (bw + gap)
        col = step_colors[i] if step_colors else GREEN
        ax.add_patch(FancyBboxPatch((x, 0.22), bw, 0.46, boxstyle="round,pad=0.005,rounding_size=0.02",
                                    facecolor=LIGHT, edgecolor=col, lw=1.3, transform=ax.transAxes, zorder=2))
        ax.add_patch(plt.Circle((x + bw / 2, 0.76), 0.038, color=col, zorder=3))
        _txt(ax, x + bw / 2, 0.76, str(i + 1), 11, "white", "bold", ha="center", va="center", zorder=4)
        _txt(ax, x + bw / 2, 0.47, head, 9.8, INK, "bold", ha="center", va="center", zorder=3)
        _txt(ax, x + bw / 2, 0.31, sub, 7.8, GREY, ha="center", va="center", zorder=3)
        if i < n - 1:
            ax.annotate("", xy=(x + bw + 0.004, 0.45), xytext=(x + bw + gap - 0.004, 0.45),
                        arrowprops=dict(arrowstyle="-|>", color=GREY, lw=1.6))

# ================= 01 新增 =================
def f01_c(path):
    fig, ax = _new(7.8, 3.0)
    _flow(ax, [
        ("准备材料", "执照/报表/税单"),
        ("选产品", "按资质定贷种"),
        ("提交申请", "线上/网点"),
        ("银行审核", "征信+流水"),
        ("签约放款", "1-15 天"),
        ("贷后管理", "按时还款"),
    ], "企业贷款申请 6 步流程")
    _save(fig, path)

def f01_d(path):
    fig, ax = _new(7.5, 5.0)
    _cards(ax, [
        {"tag": "坑1", "color": RED, "head": "流水不足硬申", "sub": "月流水远低于月供 2 倍，必拒且留征信查询记录"},
        {"tag": "坑2", "color": ORANGE, "head": "征信被查花", "sub": "1 月内多家同时申请，查询过多直接判风险"},
        {"tag": "坑3", "color": PURPLE, "head": "材料造假", "sub": "假报表/假合同一旦发现，拉黑+追责"},
        {"tag": "坑4", "color": DARK, "head": "盲目多产品齐申", "sub": "同时点十几个贷，额度互斥还伤征信"},
    ], "贷款避坑 4 条提醒", "申请前先按门槛自查，别盲投")
    _save(fig, path)

# ================= 02 新增 =================
def f02_c(path):
    fig, ax = _new(7.8, 2.8)
    _flow(ax, [
        ("自评够格", "营收/研发达标"),
        ("注册系统", "优质企业库"),
        ("准备材料", "报表/专利/社保"),
        ("提交审核", "区→市→省"),
        ("公示领证", "入库拿奖励"),
    ], "专精特新申报 5 步走")
    _save(fig, path)

def f02_d(path):
    fig, ax = _new(7.5, 3.8)
    _cards(ax, [
        {"tag": "创新型", "color": GREEN, "head": "常年可报", "sub": "基础层入库，无固定批次，达标即申"},
        {"tag": "专精特新", "color": BLUE, "head": "每年 2 批", "sub": "多在 3-4 月、9-10 月，错过等下批"},
        {"tag": "小巨人", "color": PURPLE, "head": "每年 1 批", "sub": "通常 6-8 月，名额少、竞争大"},
    ], "2026 申报时间节点", "层级越高批次越少，提前备料")
    _save(fig, path)

# ================= 03 新增 =================
def f03_c(path):
    fig, ax = _new(7.5, 4.6)
    _barh(ax,
        ["营收 ≤ 5000 万", "5000 万-2 亿", "≥ 2 亿"],
        [5, 4, 3],
        [GREEN, BLUE, ORANGE],
        xlabel="研发费用占销售收入比例要求（%）",
        note="营收越小占比要求越高；高新认定硬性门槛之一")
    _title(fig, "研发费用占比分档要求")
    _save(fig, path)

def f03_d(path):
    fig, ax = _new(7.8, 3.0)
    _flow(ax, [
        ("准备材料", "约 3 个月"),
        ("系统申报", "1 个月"),
        ("专家评审", "约 2 个月"),
        ("公示备案", "1 个月"),
        ("拿证享受", "15% 税优"),
    ], "高新申报周期：全程约 7 个月")
    _save(fig, path)

# ================= 04 新增 =================
def f04_c(path):
    fig, ax = _new(7.8, 2.6)
    _flow(ax, [
        ("专利评估", "第三方作价"),
        ("验资报告", "事务所出具"),
        ("过户变更", "转公司名下"),
        ("工商备案", "实缴完成"),
    ], "知识产权出资 4 步实操", step_colors=[GREEN, BLUE, ORANGE, PURPLE])
    _save(fig, path)

def f04_d(path):
    fig, ax = _new(7.5, 4.0)
    _cards(ax, [
        {"tag": "坑1", "color": RED, "head": "抽逃出资", "sub": "实缴后转走=违法，罚款+刑事责任"},
        {"tag": "坑2", "color": ORANGE, "head": "虚假评估", "sub": "高估专利骗过审，后续被撤资风险"},
        {"tag": "坑3", "color": PURPLE, "head": "逾期未缴", "sub": "认缴到期不缴，股东承担连带责任"},
        {"tag": "坑4", "color": DARK, "head": "资产不合规", "sub": "非货币资产须可评估可转让，否则无效"},
    ], "实缴避坑 4 条", "方式选对更要程序合规")
    _save(fig, path)

# ================= 05 新增 =================
def f05_c(path):
    fig, ax = _new(7.8, 2.6)
    _flow(ax, [
        ("定归集范围", "人员/材料/折旧"),
        ("算归集总额", "账载研发支出"),
        ("算加计额", "×120% 扣"),
        ("算省税额", "×所得税率"),
    ], "加计扣除计算 4 步", step_colors=[GREEN, BLUE, ORANGE, PURPLE])
    _save(fig, path)

def f05_d(path):
    fig, ax = _new(7.5, 3.8)
    _cards(ax, [
        {"tag": "错1", "color": RED, "head": "人员费边界不清", "sub": "仅直接研发人员，行政/老板工资不可计"},
        {"tag": "错2", "color": ORANGE, "head": "委托研发只扣 80%", "sub": "委外研发按实际 80% 计入，且须备案"},
        {"tag": "错3", "color": PURPLE, "head": "辅助账不全", "sub": "无研发辅助账，归集不被认可=白做"},
    ], "加计扣除易错 3 点", "账目清晰是享受前提")
    _save(fig, path)

# ================= 06 新增 =================
def f06_c(path):
    fig, ax = _new(7.8, 3.0)
    _flow(ax, [
        ("技术交底", "整理创新点"),
        ("撰写文件", "说明书/权项"),
        ("递交申请", "国知局受理"),
        ("初步审查", "形式审查"),
        ("实质审查", "发明专属"),
        ("授权领证", "缴费拿证"),
    ], "发明专利申请 6 步流程")
    _save(fig, path)

def f06_d(path):
    fig, ax = _new(7.5, 4.0)
    _cards(ax, [
        {"tag": "看保护", "color": GREEN, "head": "方法/工艺/配方→发明", "sub": "结构改良→实用新型；外形设计→外观设计"},
        {"tag": "看周期", "color": BLUE, "head": "要快拿证→实用新型", "sub": "6-12 月；发明 1.5-3 年但难被无效"},
        {"tag": "看成本", "color": ORANGE, "head": "预算紧→实用新型", "sub": "官费+代理远低于发明，可减缴后更低"},
    ], "怎么选专利类型", "按保护客体、周期、预算三维度决策")
    _save(fig, path)

# ================= 07 新增 =================
def f07_c(path):
    fig, ax = _new(7.5, 5.2)
    _cards(ax, [
        {"tag": "线1", "color": RED, "head": "全员足额缴纳", "sub": "签合同+存在用工关系就必须缴，不能挑人"},
        {"tag": "线2", "color": ORANGE, "head": "基数=实际工资", "sub": "按上年度月均工资，不能压最低基数"},
        {"tag": "线3", "color": PURPLE, "head": "真实劳动关系", "sub": "无劳动关系不得代缴，挂靠=违规"},
        {"tag": "线4", "color": BLUE, "head": "按时申报缴纳", "sub": "每月按时，逾期滞纳金+信用影响"},
        {"tag": "线5", "color": DARK, "head": "专账规范管理", "sub": "工资表/个税/流水三套一致可溯"},
    ], "社保合规 5 条红线", "2026 税务大数据监管全面深化")
    _save(fig, path)

def f07_d(path):
    fig, ax = _new(7.8, 2.8)
    _flow(ax, [
        ("规范基数", "逐步对齐工资"),
        ("优化用工", "灵活/外包结构"),
        ("政策减免", "用足缓缴优惠"),
        ("合规自查", "定期比对三套"),
    ], "企业社保应对 4 方案", step_colors=[GREEN, BLUE, ORANGE, PURPLE])
    _save(fig, path)

# ================= 08 新增 =================
def f08_c(path):
    fig, ax = _new(7.8, 3.0)
    _flow(ax, [
        ("对号入座", "选适用补贴"),
        ("备齐材料", "执照/流水/社保"),
        ("线上申报", "政务平台提交"),
        ("部门审核", "街道/人社"),
        ("公示名单", "7-15 天"),
        ("资金拨付", "直拨对公"),
    ], "补贴申请通用 6 步流程")
    _save(fig, path)

def f08_d(path):
    fig, ax = _new(7.5, 4.2)
    _cards(ax, [
        {"tag": "最易漏", "color": RED, "head": "场地租金补贴", "sub": "需主动申报且限期内，不申自动放弃，连补 2-3 年"},
        {"tag": "最易忘", "color": ORANGE, "head": "社保补贴", "sub": "招人即享企业部分 30-50% 退还，HR 常不知"},
        {"tag": "最易错", "color": PURPLE, "head": "创业贷款贴息", "sub": "限首贷/特定银行，错过窗口期不再补"},
    ], "最容易错过的 3 类补贴", "补贴不主动申=没有，建议建申报日历")
    _save(fig, path)

# ---------- dispatcher ----------
DISPATCH = {
    "01_a": f01_a, "01_b": f01_b, "01_c": f01_c, "01_d": f01_d,
    "02_a": f02_a, "02_b": f02_b, "02_c": f02_c, "02_d": f02_d,
    "03_a": f03_a, "03_b": f03_b, "03_c": f03_c, "03_d": f03_d,
    "04_a": f04_a, "04_b": f04_b, "04_c": f04_c, "04_d": f04_d,
    "05_a": f05_a, "05_b": f05_b, "05_c": f05_c, "05_d": f05_d,
    "06_a": f06_a, "06_b": f06_b, "06_c": f06_c, "06_d": f06_d,
    "07_a": f07_a, "07_b": f07_b, "07_c": f07_c, "07_d": f07_d,
    "08_a": f08_a, "08_b": f08_b, "08_c": f08_c, "08_d": f08_d,
}

def gen_figure(article_no, fig_id, out_dir):
    fn = DISPATCH.get(f"{article_no}_{fig_id}")
    if not fn:
        return None
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, f"fig_{article_no}_{fig_id}.png")
    fn(path)
    return path

if __name__ == "__main__":
    import sys
    od = sys.argv[1] if len(sys.argv) > 1 else "_figtest"
    for k in DISPATCH:
        a, f = k.split("_")
        p = gen_figure(a, f, od)
        print("OK", k, p)
