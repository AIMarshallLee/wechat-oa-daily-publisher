# -*- coding: utf-8 -*-
"""
微信公众号草稿箱发布脚本（可复用模板）
- 内置经过校验的 Markdown -> 微信兼容 HTML 转换器
- 自动生成品牌封面图并上传
- 发布到草稿箱；系统不会删除旧草稿
- 凭证读取 --data-dir/wechat_config.json

用法：
  python wechat_publish.py <目录或md文件> [更多文件...]
  例：python wechat_publish.py daily/2026-01-01/

自定义项（在 wechat_config.json 里配）：
  appid / secret  —— 公众号凭证
  author          —— 文章作者显示名
  brand           —— 封面底部品牌文字（如 客户品牌 · 行业服务）

需改代码的项：
  ART_NO_CAT      —— 文章编号 -> 模块分类（封面兜底标签，按你的模块改）
  gen_cover()     颜色元组 —— 品牌配色
"""
import argparse, hashlib, os, re, sys, json, time
from pathlib import Path
import requests

from runtime import RunContext, RunLock, read_json, write_json

HERE = os.path.dirname(os.path.abspath(__file__))
FONT_PATH = "C:/Windows/Fonts/msyh.ttc"
# 默认不使用人物素材。只有客户提供并确认授权的素材才可在配置中启用。
WOMAN_IMG = ""
AUTHOR = ""
BRAND = "品牌名 · 全国企业服务"

# ---------- 依赖检查 ----------
try:
    from PIL import Image, ImageDraw, ImageFont
except ImportError as exc:
    raise RuntimeError("缺少 Pillow。请在隔离环境执行：python3 -m pip install -r requirements.txt") from exc

# ---------- 凭证 ----------
BASE = "https://api.weixin.qq.com/cgi-bin"
# 以下全局变量在「真正发布」时由 _init_api() 赋值；导入本模块做预览时保持默认值，不联网。
CFG, APPID, SECRET, TOKEN = {}, "", "", ""
DRY_RUN = False

def load_config(cfg_path):
    if not os.path.exists(cfg_path):
        raise RuntimeError("缺少公众号配置文件（需含 appid/secret/author，可选 brand）")
    with open(cfg_path, "r", encoding="utf-8") as f:
        return json.load(f)

def current_public_ip():
    """尽力获取当前出口公网IP，用于IP白名单排查（失败返回None）。"""
    try:
        r = requests.get("https://icanhazip.com", timeout=10)
        return r.text.strip() or None
    except Exception:
        return None

def get_token():
    r = requests.get(f"{BASE}/token", params={"grant_type":"client_credential","appid":APPID,"secret":SECRET}, timeout=30)
    j = r.json()
    if "access_token" not in j:
        errcode = j.get("errcode")
        errmsg = j.get("errmsg", "")
        if errcode == 40164:
            m = re.search(r"invalid ip ([\d.]+)", errmsg)
            bad_ip = m.group(1) if m else "未知"
            hint = (
                "\n\n【IP白名单缺失】自动化发布失败：当前出口IP %s 不在公众号IP白名单中。\n"
                "请登录 mp.weixin.qq.com → 设置与开发 → 基本配置 → IP白名单 → 修改，\n"
                "把 %s 加进去（每行一个IP，回车换行，不要逗号/顿号），保存后重新运行即可。\n"
                "提示：若运行环境出口IP会浮动，建议把已知IP都加上；长期方案是用固定IP的云服务器跑本脚本。" % (bad_ip, bad_ip)
            )
            raise RuntimeError(hint)
        raise RuntimeError("获取 access_token 失败: " + str(j))
    return j["access_token"]

def _init_api(config_path):
    """仅在 `python wechat_publish.py` 真正发布时调用；导入本模块做封面预览时不触发联网。"""
    global CFG, APPID, SECRET, AUTHOR, BRAND, TOKEN, WOMAN_IMG
    CFG = load_config(config_path)
    APPID = CFG["appid"]
    SECRET = CFG["secret"]
    AUTHOR = CFG.get("author", AUTHOR)
    BRAND = CFG.get("brand", BRAND)
    candidate_cover = CFG.get("cover_image", "")
    if candidate_cover:
        candidate_path = os.path.abspath(os.path.expanduser(candidate_cover))
        if not os.path.isfile(candidate_path):
            raise RuntimeError("cover_image 不存在；请移除该配置或提供客户已授权的本地图片")
        WOMAN_IMG = candidate_path
    ip = current_public_ip()
    print(f"[出口IP] 当前运行环境公网IP: {ip or '获取失败'}")
    TOKEN = get_token()

# 正文配图模块（matplotlib 生成，按 fig: 占位替换）
sys.path.insert(0, HERE)
import figures

# ---------- Markdown -> HTML（已校验） ----------
def escape(t):
    return t.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")

def inline(text):
    text = escape(text)
    text = re.sub(r'!\[([^\]]*)\]\(([^)\s]+)\)', r'<img src="\2" alt="\1" style="max-width:100%;border-radius:6px;margin:8px 0;">', text)
    text = re.sub(r'\[([^\]]+)\]\(([^)\s]+)\)', r'<a href="\2">\1</a>', text)
    text = re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', text)
    text = re.sub(r'(?<!\*)\*(?!\*)([^*]+?)\*(?!\*)', r'<em>\1</em>', text)
    text = re.sub(r'`([^`]+)`', r'<code>\1</code>', text)
    return text

def parse_table(rows):
    def cells(r):
        return [c.strip() for c in r.strip().strip("|").split("|")]
    header = cells(rows[0])
    body = [cells(r) for r in rows[2:] if r.strip().startswith("|")]
    html = ['<table style="border-collapse:collapse;width:100%;margin:10px 0;font-size:14px;line-height:1.6;">']
    html.append("<tr>")
    for h in header:
        html.append(f'<th style="border:1px solid #d9e2ec;padding:6px 5px;background:#f0f7f3;font-weight:bold;color:#1a1a1a;">{inline(h)}</th>')
    html.append("</tr>")
    for row in body:
        html.append("<tr>")
        for c in row:
            html.append(f'<td style="border:1px solid #d9e2ec;padding:6px 5px;color:#333;">{inline(c)}</td>')
        html.append("</tr>")
    html.append("</table>")
    return "".join(html)

H_STYLE = {
    1: "font-size:20px;font-weight:bold;margin:16px 0 8px;color:#1a1a1a;line-height:1.4;",
    2: "font-size:18px;font-weight:bold;margin:14px 0 6px;color:#1a1a1a;border-left:4px solid #09B83E;padding-left:8px;line-height:1.4;",
    3: "font-size:16px;font-weight:bold;margin:12px 0 6px;color:#333;line-height:1.4;",
    4: "font-size:15px;font-weight:bold;margin:10px 0 6px;color:#333;",
}

def md_to_html(md):
    lines = md.split("\n")
    out = []
    i, n = 0, len(lines)
    in_ul = False
    in_ol = False
    def close_lists():
        nonlocal in_ul, in_ol
        if in_ul:
            out.append("</ul>"); in_ul = False
        if in_ol:
            out.append("</ol>"); in_ol = False
    while i < n:
        line = lines[i].rstrip()
        if line.strip().startswith("```"):
            close_lists(); i += 1
            code = []
            while i < n and not lines[i].strip().startswith("```"):
                code.append(lines[i]); i += 1
            i += 1
            out.append('<pre style="background:#f5f5f5;padding:10px;overflow:auto;border-radius:4px;font-size:13px;margin:8px 0;"><code>' + "\n".join(code) + "</code></pre>")
            continue
        if line.strip().startswith("|") and i + 1 < n and lines[i+1].strip().startswith("|"):
            tbl = []
            while i < n and lines[i].strip().startswith("|"):
                tbl.append(lines[i]); i += 1
            close_lists(); out.append(parse_table(tbl)); continue
        m = re.match(r'^(#{1,6})\s+(.*)$', line)
        if m:
            close_lists()
            lvl = len(m.group(1))
            out.append(f'<h{lvl} style="{H_STYLE.get(lvl, H_STYLE[3])}">{inline(m.group(2).strip())}</h{lvl}>')
            i += 1; continue
        if re.match(r'^(\s*\-{3,}|\s*\*{3,})\s*$', line):
            close_lists(); out.append('<hr style="border:none;border-top:1px solid #e0e0e0;margin:20px 0;">'); i += 1; continue
        if line.lstrip().startswith(">"):
            close_lists(); q = []
            while i < n and lines[i].lstrip().startswith(">"):
                q.append(re.sub(r'^\s*>\s?', '', lines[i])); i += 1
            out.append(f'<blockquote style="border-left:4px solid #09B83E;padding:8px 12px;color:#555;background:#f5faf6;margin:8px 0;line-height:1.7;">{inline(" ".join(q).strip())}</blockquote>')
            continue
        m = re.match(r'^[-*]\s+(.*)$', line)
        if m:
            close_lists()
            out.append(f'<p style="margin:6px 0;line-height:1.8;color:#333;padding-left:6px;">&#8226; {inline(m.group(1))}</p>'); i += 1; continue
        m = re.match(r'^(\d+)\.\s+(.*)$', line)
        if m:
            close_lists()
            out.append(f'<p style="margin:6px 0;line-height:1.8;color:#333;padding-left:6px;">{m.group(1)}. {inline(m.group(2))}</p>'); i += 1; continue
        if not line.strip():
            close_lists(); i += 1; continue
        close_lists()
        out.append(f'<p style="margin:8px 0;line-height:1.8;color:#333;">{inline(line)}</p>')
        i += 1
    close_lists()
    return "\n".join(out)

def verify(html):
    if "**" in html:
        raise ValueError("HTML 中残留 **")
    for ln in html.split("\n"):
        s = ln.strip()
        if s.startswith("#") and not s.startswith("<"):
            raise ValueError("HTML 中残留行首 # -> " + s)

# ---------- 辅助 ----------
def get_title(md):
    for line in md.split("\n"):
        s = line.strip()
        if s.startswith("# "):
            return s[2:].strip()
    return BRAND.split(" · ")[0]

def get_digest(md):
    for line in md.split("\n"):
        s = line.strip()
        if s.startswith(">"):
            t = re.sub(r'^>\s?', '', s); t = re.sub(r'\*\*', '', t)
            return t[:110]
    for line in md.split("\n"):
        if line.strip() and not line.strip().startswith("#"):
            return re.sub(r'\*\*', '', line.strip())[:110]
    return "企业服务一站式咨询"

# 文章编号 -> 模块分类（封面兜底标签；按你的业务模块改）
ART_NO_CAT = {
    '01': '融资', '02': '专精特新', '03': '高新', '04': '实缴',
    '05': '加计扣除', '06': '知产', '07': '社保', '08': '政策补贴',
}

def _gradient_bg(W, H, top, bottom):
    """垂直渐变背景（用于次条女性化封面）。"""
    img = Image.new("RGB", (W, H), top)
    dr, dg, db = bottom[0] - top[0], bottom[1] - top[1], bottom[2] - top[2]
    for y in range(H):
        t = y / H
        img.paste((int(top[0] + dr * t), int(top[1] + dg * t), int(top[2] + db * t)), (0, y, W, y + 1))
    return img

def gen_cover(title, idx, category='融资', cover_key=None):
    """生成公众号封面图。头条(2.35:1 横向大图)；次条(1:1 方形)。cover_key=主视觉|副标题|标签"""
    is_head = (idx == 0)
    if is_head:
        W, H = 900, 383
    else:
        W = H = 520
    if is_head:
        BG = (10, 18, 30); ACCENT = (232, 91, 122); ACCENT2 = (9, 184, 62)
        FG = (255, 255, 255); SUB = (230, 210, 215); TAGBG = (232, 91, 122); TAGFG = (255, 255, 255)
        CARD_BG = (255, 255, 255, 22)
    else:
        BG_TOP = (255, 245, 247); BG_BOT = (250, 225, 230)
        ACCENT = (224, 82, 124); FG = (42, 42, 42)
        SUB = (120, 90, 100); TAGBG = (255, 255, 255); TAGFG = (224, 82, 124)
        CARD_BG = (255, 255, 255, 225)

    if is_head:
        target_w = int(W * 0.5)  # 女性形象图宽度，后续在 sub/tag 排版中复用
        img = Image.new("RGB", (W, H), BG)
    else:
        img = _gradient_bg(W, H, BG_TOP, BG_BOT)
    d = ImageDraw.Draw(img)

    if is_head:
        # 只保留浅色斜线装饰，去掉左上角玫瑰椭圆，避免压到左侧文字
        line_color = (255, 255, 255, 10)
        for i in range(-5, 12):
            x0 = i * 90
            d.line([(x0, 0), (x0 + 120, H)], fill=line_color, width=1)
        # 头条右侧合成女性形象图
        if os.path.exists(WOMAN_IMG):
            try:
                woman = Image.open(WOMAN_IMG).convert("RGB")
                orig_w, orig_h = woman.size
                target_h = H
                orig_w, orig_h = woman.size
                scale = target_h / orig_h
                new_w = int(orig_w * scale)
                woman = woman.resize((new_w, target_h), Image.LANCZOS)
                left = (new_w - target_w) // 2
                woman = woman.crop((left, 0, left + target_w, target_h))
                mask = Image.new("L", (target_w, target_h), 0)
                fade_start = int(target_w * 0.35)
                for x in range(target_w):
                    alpha = 0 if x < fade_start else int(255 * (x - fade_start) / (target_w - fade_start))
                    alpha = min(255, max(0, alpha))
                    mask.paste(alpha, (x, 0, x + 1, target_h))
                img.paste(woman, (W - target_w, 0), mask)
            except Exception as e:
                print(f"[封面合成女性图失败] {e}")

    try:
        font_brand = ImageFont.truetype(FONT_PATH, 24)
        f_visual = ImageFont.truetype(FONT_PATH, 120 if is_head else 96)
        f_visual_num = ImageFont.truetype(FONT_PATH, 120 if is_head else 96)
        f_sub = ImageFont.truetype(FONT_PATH, 36 if is_head else 30)
        f_tag = ImageFont.truetype(FONT_PATH, 24)
    except Exception:
        font_brand = f_visual = f_visual_num = f_sub = f_tag = ImageFont.load_default()

    if cover_key:
        parts = cover_key.split("|")
        visual = parts[0].strip() if parts else title
        sub = parts[1].strip() if len(parts) > 1 else ""
        tag = parts[2].strip() if len(parts) > 2 else category
    else:
        visual = title; sub = ""; tag = f"{category} · 企业服务"

    highlight_match = re.match(r'^(\d+[%]?|[\d\.]+[%]?|\d+万|\d+亿|3步|5步|N步|NO\.|TOP\d+)', visual)
    if highlight_match and visual != highlight_match.group(0):
        prefix = highlight_match.group(0); suffix = visual[len(prefix):]
    elif visual.startswith(("最高", "最高可", "最低", "少交", "多领")):
        prefix = visual[:2]; suffix = visual[2:]
    else:
        prefix = visual; suffix = ""

    if is_head:
        y_visual = 58; x_visual = 56
        if prefix:
            d.text((x_visual, y_visual), prefix, font=f_visual_num, fill=ACCENT)
            pw = d.textlength(prefix, font=f_visual_num)
        else:
            pw = 0
        if suffix:
            d.text((x_visual + pw + 4, y_visual), suffix, font=f_visual, fill=FG)
        line_y = y_visual + 124 + 14
        d.rectangle([x_visual, line_y, x_visual + 110, line_y + 6], fill=ACCENT)
        if sub:
            sb = f_sub; sw = d.textlength(sub, font=sb) + 48; sw = min(sw, W - target_w - 80 if os.path.exists(WOMAN_IMG) else W - 120, W - 120); sy = line_y + 22
            overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); do = ImageDraw.Draw(overlay)
            do.rounded_rectangle([x_visual - 8, sy, x_visual + sw, sy + 58], radius=12, fill=CARD_BG)
            img = Image.alpha_composite(img.convert("RGBA"), overlay).convert("RGB"); d = ImageDraw.Draw(img)
            d.text((x_visual + 18, sy + 13), sub, font=sb, fill=SUB)
        if tag:
            tw = d.textlength(tag, font=f_tag) + 36; tx, ty = W - tw - 34, 36
            # 若被图片覆盖，把标签移到左侧
            if os.path.exists(WOMAN_IMG) and tx < W - target_w + 20:
                tx = 36
            d.rounded_rectangle([tx, ty, tx + tw, ty + 44], radius=22, fill=TAGBG)
            d.text((tx + 18, ty + 10), tag, font=f_tag, fill=TAGFG)
        # 仅对客户确认授权的人物素材展示品牌徽章。
        if os.path.exists(WOMAN_IMG):
            bw = d.textlength(BRAND, font=font_brand)
            bh = 40; bx = W - bw - 32; by = H - bh - 12
            overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); do = ImageDraw.Draw(overlay)
            do.rounded_rectangle([bx - 14, by, bx + bw + 14, by + bh], radius=20, fill=(255, 255, 255, 245))
            img = Image.alpha_composite(img.convert("RGBA"), overlay).convert("RGB"); d = ImageDraw.Draw(img)
            # 文字按实际字高垂直居中
            bbox = font_brand.getbbox(BRAND)
            text_h = bbox[3] - bbox[1] if bbox else 20
            d.text((bx, by + (bh - text_h) / 2), BRAND, font=font_brand, fill=ACCENT)
        else:
            # 无人物图时保持原左下角品牌
            d.text((x_visual, H - 38), BRAND, font=font_brand, fill=FG)
            d.ellipse([W-30, H-28, W-18, H-16], fill=ACCENT)
            d.ellipse([W-48, H-28, W-36, H-16], fill=ACCENT2)
    else:
        cx = W / 2
        f_visual = ImageFont.truetype(FONT_PATH, 70) if os.path.exists(FONT_PATH) else ImageFont.load_default()
        f_sub = ImageFont.truetype(FONT_PATH, 28) if os.path.exists(FONT_PATH) else ImageFont.load_default()
        f_tag = ImageFont.truetype(FONT_PATH, 24) if os.path.exists(FONT_PATH) else ImageFont.load_default()
        visual_w = d.textlength(visual, font=f_visual)
        sub_w = d.textlength(sub, font=f_sub) if sub else 0
        tag_w = d.textlength(tag, font=f_tag) if tag else 0
        card_w = max(visual_w, sub_w, tag_w) + 80; card_w = min(card_w, W - 24)
        tag_h = 44 if tag else 0; visual_h = 70; line_h = 5; gap = 18; sub_h = 28 if sub else 0
        card_h = tag_h + visual_h + line_h + sub_h + 80
        if sub_h: card_h += gap
        card_h = min(card_h, H - 110)
        card_x = (W - card_w) / 2; card_y = (H - card_h) / 2 - 20
        overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); do = ImageDraw.Draw(overlay)
        do.rounded_rectangle([card_x, card_y, card_x + card_w, card_y + card_h], radius=24, fill=CARD_BG)
        img = Image.alpha_composite(img.convert("RGBA"), overlay).convert("RGB"); d = ImageDraw.Draw(img)
        cur_y = card_y + 28
        if tag:
            tw = d.textlength(tag, font=f_tag) + 36; tx = (W - tw) / 2
            d.rounded_rectangle([tx, cur_y, tx + tw, cur_y + tag_h], radius=22, fill=TAGBG)
            d.text((tx + 18, cur_y + 10), tag, font=f_tag, fill=TAGFG)
            cur_y += tag_h + 20
        x_start = (W - visual_w) / 2
        d.text((x_start, cur_y), visual, font=f_visual, fill=FG); cur_y += visual_h + 10
        lw = 80
        d.rectangle([cx - lw / 2, cur_y, cx + lw / 2, cur_y + line_h], fill=ACCENT); cur_y += line_h + 20
        if sub:
            if sub_w > card_w - 50:
                f_sub = ImageFont.truetype(FONT_PATH, 24) if os.path.exists(FONT_PATH) else ImageFont.load_default()
                sub_w = d.textlength(sub, font=f_sub)
            sx = (W - sub_w) / 2
            d.text((sx, cur_y), sub, font=f_sub, fill=SUB)
        bw = d.textlength(BRAND, font=font_brand)
        d.text(((W - bw) / 2, H - 40), BRAND, font=font_brand, fill=FG)
        d.ellipse([cx + 34, H - 28, cx + 44, H - 18], fill=ACCENT)

    out = img.convert("RGB")
    path = os.path.join(HERE, f"_cover_{idx}.png")
    out.save(path)
    return path

def upload_thumb(path):
    if DRY_RUN:
        return "dryrun-" + hashlib.sha256(Path(path).read_bytes()).hexdigest()[:16], ""
    with open(path, "rb") as f:
        r = requests.post(f"{BASE}/material/add_material", params={"access_token":TOKEN,"type":"image"}, files={"media":f}, timeout=60)
    j = r.json()
    if "media_id" not in j:
        raise RuntimeError("上传封面失败: " + str(j))
    return j["media_id"], j.get("url", "")

def upload_article_image(path):
    """上传正文图片。草稿正文必须使用图文消息图片上传接口返回的 URL。"""
    if DRY_RUN:
        # 演练无需联网，但要完成 Markdown -> HTML 的占位替换和格式校验。
        return "https://example.invalid/wechat-oa-dry-run/" + hashlib.sha256(Path(path).read_bytes()).hexdigest()[:16] + ".png"
    with open(path, "rb") as f:
        response = requests.post(f"{BASE}/media/uploadimg", params={"access_token": TOKEN}, files={"media": f}, timeout=60)
    payload = response.json()
    if not payload.get("url"):
        raise RuntimeError("上传正文图片失败: " + str(payload))
    return payload["url"]

def build_article(title, digest, html, thumb_media_id):
    return {"title":title,"author":AUTHOR,"digest":digest,"content":html,"thumb_media_id":thumb_media_id,"need_open_comment":1,"only_fans_can_comment":0,"content_source_url":""}

def publish_batch(articles):
    if DRY_RUN:
        return "dryrun-draft"
    payload = {"articles": articles}
    r = requests.post(f"{BASE}/draft/add", params={"access_token":TOKEN}, data=json.dumps(payload, ensure_ascii=False).encode("utf-8"), timeout=120)
    j = r.json()
    if j.get("errcode", 0) != 0:
        raise RuntimeError("多图文发布失败: " + str(j))
    return j["media_id"]

def list_all_drafts():
    if DRY_RUN:
        return []
    items = []
    offset = 0
    while True:
        r = requests.post(f"{BASE}/draft/batchget", params={"access_token":TOKEN}, data=json.dumps({"offset":offset,"count":20}, ensure_ascii=False).encode("utf-8"), timeout=60)
        j = r.json()
        for it in j.get("item", []):
            c = it.get("content", {})
            ni = c.get("news_item", [c]) if isinstance(c, dict) else c
            t = ni[0].get("title", "") if ni else ""
            items.append({"media_id": it["media_id"], "title": t, "update_time": it.get("update_time", 0)})
        if len(j.get("item", [])) < 20:
            break
        offset += 20
    return items

def delete_draft(media_id, retries=4):
    """删除单条草稿，限流友好：45009 退避重试，其他错误跳过。"""
    for attempt in range(retries):
        try:
            r = requests.post(f"{BASE}/draft/delete", params={"access_token":TOKEN},
                              data=json.dumps({"media_id":media_id}, ensure_ascii=False).encode("utf-8"), timeout=60)
            j = r.json()
        except Exception as e:
            print(f"  [删除异常] {media_id}: {e}")
            time.sleep(3); continue
        ec = j.get("errcode", 0)
        if ec == 0:
            return True
        if ec == 45009:
            time.sleep(8); continue
        print(f"  [跳过] {media_id} errcode={ec}")
        return False
    print(f"  [放弃] {media_id} 重试超限")
    return False

MAX_DELETE_PER_RUN = 500


def batch_fingerprint(files):
    digest = hashlib.sha256()
    for file_path in files:
        digest.update(os.path.basename(file_path).encode("utf-8"))
        digest.update(Path(file_path).read_bytes())
    return digest.hexdigest()


def completed_body_hashes(state):
    """返回历史已创建草稿的正文指纹，用于阻止换标题后的跨日重复稿。"""
    return {
        body_hash
        for record in state.get("completed", {}).values()
        for body_hash in record.get("body_hashes", [])
    }


def normalized_body_hash(markdown: str) -> str:
    """忽略标题、封面和话题标签，识别“只换标题/关键词”的近重复稿。"""
    without_title = re.sub(r'^# .*$\n?', '', markdown, count=1, flags=re.MULTILINE)
    without_tags = re.sub(r'#[^#\n]+#', '', without_title)
    normalized = re.sub(r'\s+', '', without_tags).lower()
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()


def parse_args(argv=None):
    parser = argparse.ArgumentParser(description="将 Markdown 安全推送至公众号草稿箱")
    parser.add_argument("paths", nargs="+", help="Markdown 文件或目录")
    parser.add_argument("--data-dir", type=Path, default=Path(HERE).parent / "customer-data")
    parser.add_argument("--config", type=Path, help="默认使用 --data-dir/wechat_config.json")
    parser.add_argument("--runtime-dir", type=Path, default=Path(HERE).parent / ".runtime")
    parser.add_argument("--dry-run", action="store_true", help="只准备文章与封面，不连接公众号 API")
    parser.add_argument("--force", action="store_true", help="明确允许发布相同内容批次")
    parser.add_argument("--cleanup-old-drafts", action="store_true", help="已停用：为保护客户草稿，请在公众号后台手动删除")
    parser.add_argument("--allow-external-paths", action="store_true", help="允许发布 daily/ 目录外的 Markdown；仅用于受控测试")
    options = parser.parse_args(argv)
    if options.cleanup_old_drafts:
        parser.error("--cleanup-old-drafts 已永久停用；为避免误删草稿，请在公众号后台逐条人工处理。")
    return options


def main(argv=None):
    options = parse_args(argv)
    global DRY_RUN
    DRY_RUN = options.dry_run
    config_path = options.config or options.data_dir / "wechat_config.json"
    run = RunContext(options.runtime_dir, "wechat_publish")
    args = options.paths
    files = []
    for a in args:
        if os.path.isdir(a):
            for f in sorted(os.listdir(a)):
                if f.endswith(".md"):
                    files.append(os.path.join(a, f))
        elif a.endswith(".md") and os.path.exists(a):
            files.append(a)
    if not files:
        raise ValueError("未找到任何 .md 文件，用法：python wechat_publish.py <目录或文件>")
    if len(files) > 8:
        raise ValueError(f"一次最多准备 8 篇，当前发现 {len(files)} 篇")
    daily_root = (Path(HERE).parent / "daily").resolve()
    if not options.allow_external_paths:
        for file_path in files:
            if daily_root not in Path(file_path).resolve().parents:
                raise ValueError(f"为避免串用内容，默认只允许发布 daily/ 下的文件：{file_path}")

    fingerprint = batch_fingerprint(files)
    state_path = options.runtime_dir / "published_batches.json"
    state = read_json(state_path, {"completed": {}, "inflight": {}})
    if fingerprint in state.get("inflight", {}):
        raise RuntimeError("检测到该批内容有未完成发布记录；请先在草稿箱人工核对，确认后再决定是否重发")
    if fingerprint in state.get("completed", {}) and not options.force:
        previous = state["completed"][fingerprint]
        raise RuntimeError(f"检测到相同内容已在 {previous.get('published_at')} 发布到草稿箱；如确认需要再次发布，请加 --force")
    known_body_hashes = completed_body_hashes(state)

    try:
        with RunLock(options.runtime_dir, "wechat_publish"):
            run.event("INFO", "publish_started", file_count=len(files), dry_run=DRY_RUN, fingerprint=fingerprint[:12])
            if not DRY_RUN:
                _init_api(str(config_path))

            articles = []
            final_titles = []
            body_hashes = []
            for idx, fpath in enumerate(files):
                try:
                    with open(fpath, "r", encoding="utf-8") as f:
                        md = f.read()
                    article_no = os.path.splitext(os.path.basename(fpath))[0][:2]
                    fig_dir = os.path.join(HERE, "_figtmp", f"{idx:02d}")
                    os.makedirs(fig_dir, exist_ok=True)
                    def repl_fig(m):
                        alt = m.group(1); fid = m.group(2)
                        png = figures.gen_figure(article_no, fid, fig_dir)
                        if not png:
                            raise RuntimeError(f"缺少配图渲染器：{article_no}_{fid}")
                        url = upload_article_image(png)
                        try:
                            os.remove(png)
                        except OSError:
                            pass
                        return f'![{alt}]({url})' if url else m.group(0)
                    md = re.sub(r'!\[([^\]]*)\]\(fig:([a-z])\)', repl_fig, md)
                    title = get_title(md)
                    digest = get_digest(md)
                    m_cover = re.search(r'!\[封面:([^\]]*)\]\(cover\)', md)
                    ck = m_cover.group(1).strip() if m_cover else None
                    md = re.sub(r'!\[封面:[^\]]*\]\(cover\)\s*\n?', '', md, count=1)
                    body_hash = normalized_body_hash(md)
                    if body_hash in body_hashes:
                        raise RuntimeError(f"检测到本批重复正文：{Path(fpath).name}")
                    if body_hash in known_body_hashes and not options.force:
                        raise RuntimeError(
                            f"检测到正文与历史草稿重复：{Path(fpath).name}。"
                            "请先重写正文并经人工审校；不能只换标题或关键词后重复发布。"
                        )
                    body = md_to_html(md)
                    if "fig:" in body or "(cover)" in body:
                        raise RuntimeError(f"文章仍有未解析的图片占位符：{Path(fpath).name}")
                    verify(body)
                    cover = gen_cover(title, idx, ART_NO_CAT.get(article_no, '融资'), cover_key=ck)
                    thumb, cover_url = upload_thumb(cover)
                    if cover_url:
                        body = f'<p style="margin:0 0 14px 0;"><img src="{cover_url}" style="width:100%;border-radius:8px;display:block;"></p>' + body
                    articles.append(build_article(title, digest, body, thumb))
                    final_titles.append(title)
                    body_hashes.append(body_hash)
                    print(f"[{idx+1}/{len(files)}] 已准备: {title}")
                    try:
                        os.remove(cover)
                    except OSError:
                        pass
                except Exception as error:
                    run.event("ERROR", "article_prepare_failed", file=fpath, error=str(error))
                    raise RuntimeError(f"文章准备失败，已中止整批发布：{fpath}") from error

            if not articles:
                raise RuntimeError("没有可发布的文章")

            print(f"\n准备 {len(articles)}/{len(files)} 篇，合并为 1 条多图文草稿发布...")
            if not DRY_RUN:
                state.setdefault("inflight", {})[fingerprint] = {"started_at": time.strftime("%Y-%m-%dT%H:%M:%S"), "titles": final_titles, "body_hashes": body_hashes}
                write_json(state_path, state)
            media_id = publish_batch(articles)
            run.event("INFO", "dry_run_completed" if DRY_RUN else "draft_created", media_id=media_id, article_count=len(articles), dry_run=DRY_RUN)
            if DRY_RUN:
                print("演练完成：未连接公众号 API，未创建草稿。")
                return

            state.get("inflight", {}).pop(fingerprint, None)
            state.setdefault("completed", {})[fingerprint] = {"published_at": time.strftime("%Y-%m-%dT%H:%M:%S"), "media_id": media_id, "titles": final_titles, "body_hashes": body_hashes}
            write_json(state_path, state)
            if options.cleanup_old_drafts:
                raise RuntimeError("v1.1 已停用批量清理草稿功能；请由客户在公众号后台逐条确认后手动删除。")
            print("草稿已创建。系统不会删除任何旧草稿，请在公众号后台人工核对。")
    except Exception as exc:
        report = run.failure(exc, file_count=len(files))
        raise SystemExit(f"发布失败。请查看失败报告：{report}") from exc

if __name__ == "__main__":
    main()
