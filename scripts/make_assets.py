# -*- coding: utf-8 -*-
"""抖音兴趣卡交付物料生成器：作品图标 200x200 + 作品主图（封面）1080x1920。

用法:
    python make_assets.py --spec spec.json --out .

输出:
    out/icon-200.png
    out/cover-1080x1920.png

spec.json 字段（除 title 外均可省略，省略走默认值）:
    title        大标题，最多 8 个汉字最好（封面主视觉）
    kicker       标题上方引题一句话
    topTag       顶部胶囊标签文字
    panelTitle   中间卡片顶部色条文字
    panelQuote   中间卡片引语（加粗）
    panelLabel   引语下方小标签
    panelBig     中间卡片大字（比分 / 结果 / 数字，建议不超过 8 个字符）
    sourceTag    卡片左侧小黑色标签（可选）
    badgeBig     右下圆形徽章大字（数字或 1-2 个字）
    badgeLabel   徽章下方小字
    chips        三枚功能胶囊文字数组
    chipActive   高亮胶囊下标，默认最后一个
    cta          主按钮文字
    footer       底部说明小字
    iconGlyph    图标气泡上的字，1-3 个字，默认取 title 前 2 字
    colors       配色覆盖，见下面 COLORS 默认值（支持 #rrggbb 或 [r,g,b]）
"""
import argparse
import json
import math
import os
import sys

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

BOLD_CANDIDATES = [
    "C:/Windows/Fonts/msyhbd.ttc",
    "C:/Windows/Fonts/simhei.ttf",
    "C:/Windows/Fonts/Deng.ttf",
    "C:/Windows/Fonts/msyh.ttc",
]
REG_CANDIDATES = [
    "C:/Windows/Fonts/msyh.ttc",
    "C:/Windows/Fonts/simhei.ttf",
    "C:/Windows/Fonts/Deng.ttf",
]


def pick_font(cands):
    for p in cands:
        if os.path.exists(p):
            return p
    raise SystemExit("找不到可用中文字体，请安装微软雅黑（msyh）或黑体")


BOLD = pick_font(BOLD_CANDIDATES)
REG = pick_font(REG_CANDIDATES)

# 深色主题默认配色（与「AI 嘴硬王挑战」一致）；浅色主题在 spec.colors 里覆盖即可
COLORS = {
    "bgTop": "#180a0f",
    "bgBottom": "#16090e",
    "glowA": "#5c161e",
    "glowB": "#3c1e12",
    "primary": "#ff3b47",
    "accent": "#ffd23f",
    "surface": "#fff3e2",
    "ink": "#1e0d12",
    "onBg": "#fff3e2",
    "muted": "#b09298",
    "onPrimary": "#fff3e2",
    "chipBg": "#3a161e",
    "chipBorder": "#7a343e",
    "ctaBg": "#ffd23f",
    "ctaText": "#1e0d12",
    "iconInk": "#1e0d12",
}


def parse_color(v):
    if isinstance(v, str):
        s = v.strip().lstrip("#")
        if len(s) == 6:
            return (int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16))
        raise SystemExit("颜色格式不对: %s" % v)
    if isinstance(v, (list, tuple)) and len(v) == 3:
        return tuple(int(x) for x in v)
    raise SystemExit("颜色格式不对: %r" % (v,))


def load_colors(spec):
    c = dict(COLORS)
    c.update(spec.get("colors") or {})
    return {k: parse_color(v) for k, v in c.items()}


def mix(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def luminance(c):
    return 0.299 * c[0] + 0.587 * c[1] + 0.114 * c[2]


def vertical_gradient(w, h, top, bottom):
    g = Image.new("RGB", (1, h))
    px = g.load()
    for y in range(h):
        px[0, y] = mix(top, bottom, y / max(1, h - 1))
    return g.resize((w, h))


def add_glows(bg, blobs, blur):
    """blobs: [(bbox, color)]，模糊后与底图相加。"""
    glow = Image.new("RGB", bg.size, (0, 0, 0))
    gd = ImageDraw.Draw(glow)
    for bbox, color in blobs:
        gd.ellipse(bbox, fill=color)
    glow = glow.filter(ImageFilter.GaussianBlur(blur))
    return ImageChops.add(bg, glow)


def text_size(text, font):
    tmp = Image.new("RGB", (8, 8))
    b = ImageDraw.Draw(tmp).textbbox((0, 0), text, font=font)
    return b[2] - b[0], b[3] - b[1], b[0], b[1]


def fit_font(text, path, start, max_w, scale, min_size=18):
    size = start
    while size > min_size:
        f = ImageFont.truetype(path, int(size * scale))
        w, _, _, _ = text_size(text, f)
        if w <= max_w * scale:
            return f
        size -= 2
    return ImageFont.truetype(path, int(min_size * scale))


class Canvas(object):
    """以 1080x1920 为逻辑坐标、内部 SS 倍超采样绘制，最后缩回目标尺寸。"""

    def __init__(self, w, h, ss=2):
        self.W, self.H, self.S = w, h, ss

    def px(self, v):
        return int(round(v * self.S))

    def put(self, img, text, font, cx, cy, fill):
        """以 (cx, cy) 为中心绘制文本（逻辑坐标）。"""
        S = self.S
        d = ImageDraw.Draw(img)
        b = d.textbbox((0, 0), text, font=font)
        d.text(
            (cx * S - (b[2] - b[0]) / 2 - b[0], cy * S - (b[3] - b[1]) / 2 - b[1]),
            text,
            font=font,
            fill=fill,
        )

    def stroke(self, draw, pts, width, fill):
        w = width * self.S
        r = w / 2
        for i in range(len(pts) - 1):
            draw.line([pts[i], pts[i + 1]], fill=fill, width=int(w))
            x, y = pts[i]
            draw.ellipse((x - r, y - r, x + r, y + r), fill=fill)
        x, y = pts[-1]
        draw.ellipse((x - r, y - r, x + r, y + r), fill=fill)


def draw_cover(spec, out_path, w=1080, h=1920):
    C = Canvas(w, h)
    S = C.S
    BW, BH = w * S, h * S
    col = load_colors(spec)
    dark = luminance(col["bgTop"]) < 120

    title = str(spec.get("title") or "兴趣卡")
    kicker = str(spec.get("kicker") or "")
    top_tag = str(spec.get("topTag") or "")
    panel_title = str(spec.get("panelTitle") or "")
    panel_quote = str(spec.get("panelQuote") or "")
    panel_label = str(spec.get("panelLabel") or "")
    panel_big = str(spec.get("panelBig") or "")
    source_tag = str(spec.get("sourceTag") or "")
    badge_big = str(spec.get("badgeBig") or "")
    badge_label = str(spec.get("badgeLabel") or "")
    chips = [str(x) for x in (spec.get("chips") or [])][:3]
    chip_active = spec.get("chipActive")
    if chip_active is None:
        chip_active = len(chips) - 1
    cta = str(spec.get("cta") or "")
    footer = str(spec.get("footer") or "")

    # ---------- 背景：竖向渐变 + 两团暖光 + 细斜纹
    bg = vertical_gradient(BW, BH, col["bgTop"], col["bgBottom"])
    bg = add_glows(
        bg,
        [
            ((-BW * 0.20, -BH * 0.08, BW * 0.66, BH * 0.40), col["glowA"]),
            ((BW * 0.46, BH * 0.10, BW * 1.30, BH * 0.62), col["glowB"]),
        ],
        190 * S,
    )
    img = bg.convert("RGBA")

    tex = Image.new("RGBA", (BW, BH), (0, 0, 0, 0))
    td = ImageDraw.Draw(tex)
    if dark:
        line_col = (255, 220, 200, 10)
    else:
        line_col = (60, 40, 30, 8)
    for i in range(-BH, BW + BH, 26 * S):
        td.line([(i, 0), (i + BH, BH)], fill=line_col, width=int(2 * S))
    img = Image.alpha_composite(img, tex)
    draw = ImageDraw.Draw(img)

    # ---------- 顶部胶囊标签（安全区从 y=240 开始）
    if top_tag:
        tf = fit_font(top_tag, BOLD, 32, 760, S)
        tw, _, _, _ = text_size(top_tag, tf)
        pw = tw / S + 88
        ph = 64
        px0 = (w - pw) / 2
        py0 = 250
        layer = Image.new("RGBA", (BW, BH), (0, 0, 0, 0))
        ImageDraw.Draw(layer).rounded_rectangle(
            [px0 * S, py0 * S, (px0 + pw) * S, (py0 + ph) * S],
            radius=(ph / 2) * S,
            fill=col["accent"] + (30,),
            outline=col["accent"] + (170,),
            width=int(2 * S),
        )
        img = Image.alpha_composite(img, layer)
        C.put(img, top_tag, tf, w / 2, py0 + ph / 2, col["accent"])
        draw = ImageDraw.Draw(img)

    # ---------- 引题
    if kicker:
        kf = fit_font(kicker, REG, 40, 940, S)
        C.put(img, kicker, kf, w / 2, 398, col["muted"])
        draw = ImageDraw.Draw(img)

    # ---------- 主标题 + 荧光手绘下划线
    tf = fit_font(title, BOLD, 172, 900, S, min_size=96)
    cy = 512
    tw, th, bx0, by0 = text_size(title, tf)
    tx = BW / 2 - tw / 2 - bx0
    ty = cy * S - th / 2 - by0
    shadow = Image.new("RGBA", (BW, BH), (0, 0, 0, 0))
    ImageDraw.Draw(shadow).text((tx, ty + 14 * S), title, font=tf, fill=(0, 0, 0, 165 if dark else 70))
    shadow = shadow.filter(ImageFilter.GaussianBlur(16 * S))
    img = Image.alpha_composite(img, shadow)
    draw = ImageDraw.Draw(img)
    draw.text((tx, ty), title, font=tf, fill=col["onBg"])

    ul_y = 628 + max(0, (tf.size / S) - 172) * 0.55
    pts = []
    x0, x1 = 150, 930
    for i in range(0, 220):
        t = i / 219.0
        pts.append(((x0 + (x1 - x0) * t) * S, (ul_y + math.sin(t * math.pi * 4.2) * 12) * S))
    ul = Image.new("RGBA", (BW, BH), (0, 0, 0, 0))
    C.stroke(ImageDraw.Draw(ul), pts, 20, col["accent"] + (80,))
    ul = ul.filter(ImageFilter.GaussianBlur(10 * S))
    img = Image.alpha_composite(img, ul)
    ul2 = Image.new("RGBA", (BW, BH), (0, 0, 0, 0))
    C.stroke(ImageDraw.Draw(ul2), pts, 12, col["accent"] + (255,))
    img = Image.alpha_composite(img, ul2)
    draw = ImageDraw.Draw(img)

    # ---------- 中间内容卡（surface 底 + primary 色条）
    box = (88, 706, 992, 1216)
    sh = Image.new("RGBA", (BW, BH), (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle(
        [box[0] * S, (box[1] + 18) * S, box[2] * S, (box[3] + 18) * S],
        radius=46 * S,
        fill=(0, 0, 0, 190 if dark else 70),
    )
    sh = sh.filter(ImageFilter.GaussianBlur(26 * S))
    img = Image.alpha_composite(img, sh)

    card = Image.new("RGBA", (BW, BH), (0, 0, 0, 0))
    cd = ImageDraw.Draw(card)
    cd.rounded_rectangle(
        [v * S for v in box],
        radius=46 * S,
        fill=col["surface"] + (255,),
        outline=mix(col["surface"], col["ink"], 0.15) + (255,),
        width=int(3 * S),
    )
    if panel_title:
        cd.rounded_rectangle([box[0] * S, box[1] * S, box[2] * S, (box[1] + 92) * S], radius=46 * S, fill=col["primary"] + (255,))
        cd.rectangle([box[0] * S, (box[1] + 46) * S, box[2] * S, (box[1] + 92) * S], fill=col["primary"] + (255,))
    img = Image.alpha_composite(img, card)
    draw = ImageDraw.Draw(img)

    if panel_title:
        ptf = fit_font(panel_title, BOLD, 36, 820, S)
        C.put(img, panel_title, ptf, w / 2, box[1] + 46, col["onPrimary"])

    quote_y = 924 if panel_title else box[1] + 96
    if panel_quote:
        qf = fit_font(panel_quote, BOLD, 50, 800, S)
        C.put(img, "“", ImageFont.truetype(BOLD, int(150 * S)), 196, quote_y - 12, mix(col["ink"], col["surface"], 0.78))
        C.put(img, panel_quote, qf, w / 2, quote_y, col["ink"])
    if panel_label:
        lf = fit_font(panel_label, REG, 32, 800, S)
        C.put(img, panel_label, lf, w / 2, quote_y + 88, mix(col["ink"], col["surface"], 0.55))
    if panel_big:
        bf = fit_font(panel_big, BOLD, 148, 700, S)
        big_y = 1106 if (panel_quote or panel_label or panel_title) else (box[1] + box[3]) / 2 - 10
        C.put(img, panel_big, bf, w / 2, big_y, col["primary"])

    # ---------- 右下圆形徽章（压在卡片右下角）
    if badge_big:
        ax, ay, ar = 856, 1168, 104
        gl = Image.new("RGBA", (BW, BH), (0, 0, 0, 0))
        ImageDraw.Draw(gl).ellipse(((ax - ar) * S, (ay - ar) * S, (ax + ar) * S, (ay + ar) * S), fill=col["accent"] + (150,))
        gl = gl.filter(ImageFilter.GaussianBlur(22 * S))
        img = Image.alpha_composite(img, gl)
        draw = ImageDraw.Draw(img)
        draw.ellipse(((ax - ar) * S, (ay - ar) * S, (ax + ar) * S, (ay + ar) * S), fill=col["accent"])
        draw.ellipse(((ax - ar + 12) * S, (ay - ar + 12) * S, (ax + ar - 12) * S, (ay + ar - 12) * S), outline=col["ink"], width=int(4 * S))
        bf2 = fit_font(badge_big, BOLD, 84, 160, S)
        C.put(img, badge_big, bf2, ax, ay - (10 if badge_label else 0), col["ink"])
        if badge_label:
            C.put(img, badge_label, fit_font(badge_label, BOLD, 24, 160, S), ax, ay + 62, col["ink"])

    # ---------- 卡片左侧小黑色标签（可选）
    if source_tag:
        sf = fit_font(source_tag, BOLD, 26, 250, S)
        sw, _, _, _ = text_size(source_tag, sf)
        bw = sw / S + 44
        bx, by = 88 + bw / 2, 1122
        bl = Image.new("RGBA", (BW, BH), (0, 0, 0, 0))
        ImageDraw.Draw(bl).rounded_rectangle([(bx - bw / 2) * S, (by - 30) * S, (bx + bw / 2) * S, (by + 30) * S], radius=30 * S, fill=col["ink"] + (255,))
        img = Image.alpha_composite(img, bl)
        draw = ImageDraw.Draw(img)
        C.put(img, source_tag, sf, bx, by, col["accent"])
        draw = ImageDraw.Draw(img)

    # ---------- 三枚功能胶囊
    if chips:
        n = len(chips)
        gap = 30
        cw = min(280, (860 - gap * (n - 1)) / n)
        chh = 78
        total = cw * n + gap * (n - 1)
        sx0 = (w - total) / 2
        chip_y = 1282
        for i, name in enumerate(chips):
            cx0 = sx0 + i * (cw + gap)
            cf = fit_font(name, BOLD, 36, cw - 36, S)
            if i == chip_active:
                draw.rounded_rectangle([cx0 * S, chip_y * S, (cx0 + cw) * S, (chip_y + chh) * S], radius=(chh / 2) * S, fill=col["primary"])
                C.put(img, name, cf, cx0 + cw / 2, chip_y + chh / 2, col["onPrimary"])
            else:
                draw.rounded_rectangle(
                    [cx0 * S, chip_y * S, (cx0 + cw) * S, (chip_y + chh) * S],
                    radius=(chh / 2) * S,
                    fill=col["chipBg"],
                    outline=col["chipBorder"],
                    width=int(2 * S),
                )
                C.put(img, name, cf, cx0 + cw / 2, chip_y + chh / 2, col["onBg"])

    # ---------- 主按钮
    if cta:
        btn = (144, 1416, 936, 1570)
        bs = Image.new("RGBA", (BW, BH), (0, 0, 0, 0))
        ImageDraw.Draw(bs).rounded_rectangle([v * S for v in btn], radius=77 * S, fill=col["ctaBg"] + (130,))
        bs = bs.filter(ImageFilter.GaussianBlur(24 * S))
        img = Image.alpha_composite(img, bs)
        draw = ImageDraw.Draw(img)
        draw.rounded_rectangle([v * S for v in btn], radius=77 * S, fill=col["ctaBg"])
        cf2 = fit_font(cta, BOLD, 56, 700, S)
        C.put(img, cta, cf2, w / 2, (btn[1] + btn[3]) / 2, col["ctaText"])

    # ---------- 底部说明
    if footer:
        ff = fit_font(footer, REG, 32, 920, S)
        C.put(img, footer, ff, w / 2, 1642, col["muted"])

    final = img.convert("RGB").resize((w, h), Image.LANCZOS)
    final.save(out_path)
    return final.size


def draw_icon(spec, out_path, out_size=200):
    col = load_colors(spec)
    S = 1024
    k = S / 1000.0
    title = str(spec.get("title") or "兴趣卡")
    glyph = str(spec.get("iconGlyph") or title[:2])[:3]

    bg = vertical_gradient(S, S, col["bgTop"], col["bgBottom"])
    glow = Image.new("RGB", (S, S), (0, 0, 0))
    ImageDraw.Draw(glow).ellipse((-S * 0.2, -S * 0.15, S * 0.7, S * 0.7), fill=col["glowA"])
    glow = glow.filter(ImageFilter.GaussianBlur(int(140 * k)))
    bg = ImageChops.add(bg, glow)

    art = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    ad = ImageDraw.Draw(art)

    # 强调色爆炸星芒（右上）
    bx, by = S * 0.78, S * 0.20
    pts = []
    for i in range(16):
        a = i * math.pi / 8 - math.pi / 2
        rr = (150 if i % 2 == 0 else 74) * k
        pts.append((bx + math.cos(a) * rr, by + math.sin(a) * rr))
    ad.polygon(pts, fill=col["accent"] + (255,))

    # 主色手绘圈（左下）
    cx, cy, R = S * 0.19, S * 0.82, 100 * k
    ring = []
    for i in range(0, 121):
        a = i / 120.0 * math.pi * 2
        rr = R * (1 + 0.07 * math.sin(a * 4 + 0.4))
        ring.append((cx + math.cos(a) * rr, cy + math.sin(a) * rr))
    for i in range(len(ring) - 1):
        ad.line([ring[i], ring[i + 1]], fill=col["primary"] + (255,), width=int(26 * k))
        r2 = 13 * k
        ad.ellipse((ring[i][0] - r2, ring[i][1] - r2, ring[i][0] + r2, ring[i][1] + r2), fill=col["primary"] + (255,))

    # 浅色对话气泡（略倾斜）
    bub = Image.new("RGBA", (900, 560), (0, 0, 0, 0))
    bd = ImageDraw.Draw(bub)
    bd.rounded_rectangle((30, 40, 830, 470), radius=86, fill=col["surface"] + (255,))
    bd.polygon([(150, 440), (120, 540), (270, 450)], fill=col["surface"] + (255,))
    bub = bub.rotate(-5, expand=True, resample=Image.BICUBIC, center=(450, 280))
    art.alpha_composite(bub, (30, 235))

    # 气泡上的字（自动按字数取字号）
    size = {1: 300, 2: 230, 3: 168}.get(len(glyph), 230)
    f = ImageFont.truetype(BOLD, int(size * k))
    txt = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    td = ImageDraw.Draw(txt)
    b = td.textbbox((0, 0), glyph, font=f)
    tw, th = b[2] - b[0], b[3] - b[1]
    td.text((S / 2 - tw / 2 - b[0] - 6, S * 0.545 - th / 2 - b[1]), glyph, font=f, fill=col["iconInk"] + (255,))
    txt = txt.rotate(-5, resample=Image.BICUBIC, center=(S / 2, S * 0.545))
    art.alpha_composite(txt)

    # 软发光 + 合成
    out = bg.convert("RGBA")
    soft = art.filter(ImageFilter.GaussianBlur(26))
    alpha = soft.split()[3].point(lambda v: int(v * 0.3))
    soft.putalpha(alpha)
    out = Image.alpha_composite(out, soft)
    out = Image.alpha_composite(out, art)

    final = out.convert("RGB").resize((out_size, out_size), Image.LANCZOS)
    final.save(out_path)
    return final.size


def main():
    ap = argparse.ArgumentParser(description="生成抖音兴趣卡作品图标与封面")
    ap.add_argument("--spec", required=True, help="素材配置 JSON 路径")
    ap.add_argument("--out", default=".", help="输出目录，默认当前目录")
    args = ap.parse_args()

    with open(args.spec, "r", encoding="utf-8") as f:
        spec = json.load(f)

    os.makedirs(args.out, exist_ok=True)
    icon_path = os.path.join(args.out, "icon-200.png")
    cover_path = os.path.join(args.out, "cover-1080x1920.png")
    print("icon", draw_icon(spec, icon_path))
    print("cover", draw_cover(spec, cover_path))


if __name__ == "__main__":
    main()
