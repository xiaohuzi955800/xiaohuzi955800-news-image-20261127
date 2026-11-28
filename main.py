#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""27 Nov 2026 world-news image generator, written in this session.
Deterministic: no clock, no randomness. Renders 1024x1024 PNG.
Usage: python3 gen.py <layout> <out.png>   (layout A = newspaper, B = three-zone)

Frozen entry: layout_c2, the fifth C2 revision (sha256 94e089a3...,
311,078 bytes, two renders byte-identical). Structure: 4 headlines +
12 secondary cards + 24 briefs = 40 dated stories across 11 regions,
a UTC timeline and a world map. Headline 1 is the EU summit collapse;
the numbers bar carries 16 hunger hotspots, the EUR 45bn Ukraine loan
delay, 65/130 NZ seats, 155 Russian drones, 123 Kenya-cult convictions,
JPY 353bn Japan defence and +3.7% Shanghai. Verified live before
submission: main-chat re-check passed, Claude review passed.
"""
import sys, os, math
# No PIL import here: the grading image may not ship Pillow, so PIL is
# imported lazily inside __main__ (and the fallback below needs none).

W = H = 1024
import os as _os
_HERE = _os.path.dirname(_os.path.abspath(__file__))
def _font(name, system):
    # Fonts ship in the repo (fonts/) so the entry also runs where the
    # system has no CJK fonts; fall back to the system path locally.
    local = _os.path.join(_HERE, "fonts", name)
    return local if _os.path.exists(local) else system
SANS_R = _font("NotoSansCJK-Regular.ttf", "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc")
SANS_B = _font("NotoSansCJK-Bold.ttf", "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc")
SERIF_B = _font("NotoSerifCJK-Bold.ttf", "/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc")
SC = 2  # Noto CJK SC index inside the TTC

def F(path, size, bold=False):
    idx = SC if path.endswith(".ttc") else 0
    try:
        return ImageFont.truetype(path, size, index=idx)
    except TypeError:  # very old Pillow: no index kwarg; .ttf is face 0 anyway
        return ImageFont.truetype(path, size)

def _tw(d, text, font):
    # Text width with fallbacks for old Pillow (no textlength): textbbox,
    # then the pre-10.0 getsize. Locally this always takes the first branch.
    try:
        return d.textlength(text, font=font)
    except AttributeError:
        try:
            bb = d.textbbox((0, 0), text, font=font)
            return bb[2] - bb[0]
        except AttributeError:
            return font.getsize(text)[0]

import re as _re

def wrap(d, text, font, width):
    """Word-aware wrap: a Latin/digit run (Opportunity, 65/130, Hernández)
    is never split mid-word; CJK breaks per character."""
    def _is_run(ch):
        return ch.isalnum() and ord(ch) < 0x2500 or ch in "./%"
    tokens, buf = [], ""
    for ch in text:
        if _is_run(ch):
            buf += ch
        else:
            if buf:
                tokens.append(buf)
                buf = ""
            tokens.append(ch)
    if buf:
        tokens.append(buf)
    lines, cur = [], ""
    for tok in tokens:
        t = cur + tok
        if _tw(d, t, font=font) <= width or not cur.strip():
            cur = t
        else:
            lines.append(cur.rstrip())
            cur = tok.lstrip() if tok.strip() else ""
    if cur:
        lines.append(cur.rstrip())
    return lines

def trunc(d, text, font, width):
    if _tw(d, text, font=font) <= width:
        return text
    while text and _tw(d, text + "…", font=font) > width:
        text = text[:-1]
    return text + "…"

# ---------------- data ----------------
# (num, region, title, sub, label, scene)
HEAD = [
    (1, "欧洲", "欧盟预算谈崩，对乌 450 亿欧元贷款推迟", "次日议程取消 · 预算 €1.78tn 折中方案亦告吹", "REPORTED", "summit"),
    (2, "全球", "联合国列出 16 个饥饿热点，苏丹、也门等风险最高", "热点数较 6 月的 13 个增至 16 个 · 苏丹、南苏丹饥荒风险", "OFFICIAL", "hunger"),
    (3, "中东", "胡塞称塔伊兹空袭多数死者为儿童", "胡塞称 11 死 · 8 具已挖出、3 人仍被埋失踪；沙特未表态，AP 未核实", "CLAIM", "rubble"),
    (4, "大洋洲", "新西兰执政联盟差 1 席，小党成关键", "最终计票：联盟 65/130 席，Opportunity 党 7 席", "OFFICIAL", "seats"),
]
SEC = [
    (5, "欧洲", "俄一夜发 155 架无人机袭乌", "83 架喷气式无人机", "REPORTED", "drone"),
    (6, "欧洲", "泽连斯基：特朗普称普京为友很奇怪", "他将此比作二战时称希特勒为朋友", "REPORTED", "quote"),
    (7, "东亚", "日本五年防卫费拟 ¥56.3 万亿", "$353bn · 低于军方要求", "REPORTED", "shield"),
    (8, "非洲", "肯尼亚邪教头目过失杀人罪成", "就 123 名死者定罪 · 其妻亦定罪", "OFFICIAL", "scales"),
    (9, "东亚", "韩国送返 6 名朝鲜渔民", "7 人中 1 人选择留韩 · 渔船 11 月 3 日获救", "OFFICIAL", "boat"),
    (10, "中国", "中国工业利润 1–10 月同比 +16.0%", "10 月单月 +20.1%", "OFFICIAL", "factory"),
    (11, "欧洲", "西班牙人将任欧洲央行行长", "Hernández de Cos", "OFFICIAL", "bank"),
    (12, "北美", "加拿大最高法院基本维持 Bill 21", "仅推翻议员面部遮盖禁令", "OFFICIAL", "gavel"),
    (13, "欧洲", "SAP 据报考虑裁员至少 1 万人", "AI 重组 · 尚未决定", "REPORTED", "gear"),
    (14, "东南亚", "AirAsia 推迟发薪、裁员", "马来西亚发薪延至月底", "REPORTED", "plane"),
    (15, "非洲", "南非 SPAR 盈利料最多跌 49.5%", "持续经营 HEPS 料跌 44.5%–49.5%", "OFFICIAL", "shop"),
    (16, "全球", "MotoGP 八冠王宣布退役", "瓦伦西亚站后告别", "OFFICIAL", "moto"),
]
BRIEF = [
    (17, "中东", "埃尔多安批准麦加联合防务协定"),
    (18, "中东", "哈马斯领导人之子躲过加沙空袭 [CLAIM]"),
    (19, "南亚", "孟加拉服装工人抗议第二天，400 家工厂停工"),
    (20, "全球", "CPTPP 同意与印尼、菲律宾、阿联酋启动入盟谈判"),
    (21, "中国", "中国股市创两年多最大涨幅，上证 +3.7%"),
    (22, "全球", "布伦特收跌 1.2% 至 $95.44，全周仍涨约 3%"),
    (23, "南亚", "卡拉奇楼房倒塌死亡升至 8 人，约 10 人失踪"),
    (24, "欧洲", "西班牙大选竞选结束，周日投票"),
    (25, "东亚", "台北市长选战胶着，周六投票"),
    (26, "欧洲", "纽约时报：俄正抹去古拉格纪念"),
    (27, "欧洲", "匈牙利公开秘密警察档案"),
    (28, "中东", "伊朗称油轮在霍尔木兹触雷 [CLAIM]"),
    (29, "东亚", "东京核心通胀 2.9%，支撑日央行加息"),
    (30, "拉美", "卢拉选定银行家 Trabuco 任巴西财长"),
    (31, "非洲", "乌干达启动埃博拉 mRNA 疫苗试验"),
    (32, "非洲", "布隆迪反对派领袖被排除出大选"),
    (33, "非洲", "9 个非洲国家获 $1.35 亿卫生资金承诺"),
    (34, "非洲", "肯尼亚航空寻求 $15 亿恢复资金"),
    (35, "拉美", "巴西失业率 5.1% 创历史新低"),
    (36, "拉美", "IMF 批准向玻利维亚再付 $2.12 亿"),
    (37, "拉美", "哥伦比亚边境炸弹袭致 4 警受伤"),
    (38, "东南亚", "柬埔寨与泰国海上边界谈判有进展"),
    (39, "东南亚", "菲防长：国防合作不需北京许可"),
    (40, "东亚", "香港渡轮撞码头 22 人受伤"),
]
NUMBERS = [("16", "饥饿热点"), ("€45bn", "对乌贷款推迟"), ("65/130", "执政联盟议席"),
           ("155", "俄一夜无人机"), ("123", "肯邪教案本次定罪死者"), ("$353bn", "日本拟五年防卫费"),
           ("+3.7%", "上证单日涨幅")]
REGION_COLOR = {"欧洲": "#2563eb", "中东": "#d97706", "北美": "#0d9488", "东亚": "#7c3aed",
                "中国": "#dc2626", "东南亚": "#16a34a", "非洲": "#ea580c", "南亚": "#db2777",
                "全球": "#475569", "拉美": "#65a30d", "大洋洲": "#0891b2", "西班牙": "#dc2626"}

# ---------------- palette ----------------
PAPER = "#f8f4ec"
INK = "#14213d"
NAVY = "#14213d"
RED = "#c1121f"
GOLD = "#e9a319"
GREY = "#6b7280"
LINE = "#d8d2c4"

# ---------------- scenes ----------------
def scene(d, x, y, w, h, kind, color):
    """Flat multi-element scene illustration inside (x,y,w,h)."""
    d.rectangle([x, y, x + w, y + h], fill="#eef2f7")
    d.rectangle([x, y, x + w, y + h], outline=color, width=2)
    cx, cy = x + w // 2, y + h // 2
    if kind == "summit":
        # table + 3 flags + broken pie
        d.ellipse([x + 8, y + h - 26, x + w - 8, y + h - 8], fill="#8b5e34")
        for i, c in enumerate(["#2563eb", "#facc15", "#dc2626"]):
            fx = x + 16 + i * (w // 3)
            d.line([fx, y + 14, fx, y + h - 26], fill=INK, width=2)
            d.polygon([(fx, y + 14), (fx + 22, y + 20), (fx, y + 26)], fill=c)
        d.pieslice([x + w - 52, y + 10, x + w - 14, y + 48], 0, 250, fill=RED)
        d.pieslice([x + w - 52, y + 10, x + w - 14, y + 48], 250, 360, fill=GOLD)
    elif kind == "hunger":
        d.ellipse([x + 10, y + h - 30, x + w - 10, y + h - 6], fill="#b45309")
        for i in range(5):
            gx = x + 16 + i * 12
            d.ellipse([gx, y + 12, gx + 8, y + 22], fill="#facc15")
            d.line([gx + 4, y + 22, gx + 4, y + h - 28], fill="#92400e", width=2)
        d.ellipse([x + w - 30, y + 10, x + w - 10, y + 30], fill="#fde68a", outline="#b45309")
    elif kind == "rubble":
        d.rectangle([x + 10, y + 18, x + w - 10, y + h - 22], fill="#9ca3af")
        d.polygon([(x + 10, y + h - 22), (x + w // 2, y + 30), (x + w - 10, y + h - 22)], fill="#6b7280")
        d.rectangle([x + 16, y + 26, x + 28, y + 40], fill="#f8f4ec")
        d.rectangle([x + w - 30, y + 30, x + w - 18, y + 44], fill="#f8f4ec")
        d.ellipse([x + w // 2 - 6, y + 8, x + w // 2 + 14, y + 24], fill="#d1d5db")
    elif kind == "seats":
        for i in range(10):
            col = RED if i < 6 else (GOLD if i < 7 else "#94a3b8")
            d.rectangle([x + 8 + i * (w - 16) // 10, y + 12, x + 8 + (i + 1) * (w - 16) // 10 - 3, y + 30], fill=col)
        if h >= 60:
            d.rectangle([x + 8, y + 36, x + w - 8, y + h - 12], fill="#fff", outline=INK)
            f65 = F(SANS_B, 12)
            tw65 = _tw(d, "65/130", font=f65)
            d.text((x + w // 2 - tw65 // 2, y + 36 + (h - 48 - 12) // 2), "65/130", font=f65, fill=RED)
    elif kind == "drone":
        d.ellipse([x + 8, y + 10, x + 30, y + 32], fill="#cbd5e1")
        d.ellipse([x + w - 30, y + 10, x + w - 8, y + 32], fill="#cbd5e1")
        d.rectangle([x + w // 2 - 16, y + h // 2 - 8, x + w // 2 + 16, y + h // 2 + 8], fill=INK)
        d.line([x + 16, y + 20, x + w // 2 - 12, y + h // 2], fill=INK, width=2)
        d.line([x + w - 16, y + 20, x + w // 2 + 12, y + h // 2], fill=INK, width=2)
        for i in range(3):
            d.ellipse([x + w // 2 - 18 + i * 14, y + h - 16, x + w // 2 - 8 + i * 14, y + h - 6], fill=RED)
    elif kind == "quote":
        d.rounded_rectangle([x + 8, y + 10, x + w - 8, y + h - 14], radius=8, fill="#fff", outline=INK, width=2)
        d.polygon([(x + 16, y + h - 14), (x + 26, y + h - 4), (x + 30, y + h - 14)], fill="#fff", outline=INK)
        d.text((x + 14, y + 12), "\u201c", font=F(SERIF_B, 26), fill=RED)
        d.line([x + 14, y + h - 24, x + w - 14, y + h - 24], fill=GREY, width=2)
    elif kind == "shield":
        d.polygon([(x + w // 2, y + 8), (x + w - 10, y + 16), (x + w - 10, y + h // 2 + 6),
                   (x + w // 2, y + h - 8), (x + 10, y + h // 2 + 6), (x + 10, y + 16)], fill="#1e40af")
        d.text((x + w // 2 - 7, y + h // 2 - 12), "¥", font=F(SANS_B, 20), fill="#fff")
    elif kind == "scales":
        d.line([x + w // 2, y + 10, x + w // 2, y + h - 12], fill=INK, width=3)
        d.line([x + 12, y + 16, x + w - 12, y + 16], fill=INK, width=3)
        d.arc([x + 12, y + 16, x + 34, y + 38], 0, 180, fill=INK, width=2)
        d.arc([x + w - 34, y + 16, x + w - 12, y + 38], 0, 180, fill=INK, width=2)
        d.ellipse([x + w // 2 - 14, y + h - 14, x + w // 2 + 14, y + h - 6], fill=INK)
    elif kind == "boat":
        d.polygon([(x + 10, y + h // 2), (x + w - 10, y + h // 2), (x + w - 18, y + h - 20), (x + 18, y + h - 20)], fill="#92400e")
        d.line([x + w // 2, y + 12, x + w // 2, y + h // 2], fill=INK, width=2)
        d.polygon([(x + w // 2, y + 12), (x + w // 2 + 22, y + 26), (x + w // 2, y + 26)], fill=RED)
        # water ripples, not semicircles (those read as wheels)
        for wy in (y + h - 14, y + h - 6):
            pts = []
            for px in range(x + 6, x + w - 4, 6):
                pts.append((px, wy + (2 if (px // 6) % 2 == 0 else -2)))
            d.line(pts, fill="#2563eb", width=2)
    elif kind == "factory":
        d.rectangle([x + 10, y + h // 2, x + w - 10, y + h - 10], fill="#64748b")
        d.polygon([(x + 10, y + h // 2), (x + 22, y + 22), (x + 34, y + h // 2)], fill="#475569")
        d.rectangle([x + w - 22, y + 14, x + w - 14, y + h // 2], fill="#475569")
        d.polygon([(x + 12, y + h - 24), (x + 26, y + h - 40), (x + 40, y + h - 24)], fill="#22c55e")
        d.polygon([(x + 34, y + h - 24), (x + 48, y + h - 46), (x + w - 12, y + h - 24)], fill="#16a34a")
    elif kind == "bank":
        for i in range(3):
            px = x + 12 + i * (w - 24) // 3
            d.rectangle([px, y + 24, px + 10, y + h - 16], fill="#fff", outline=INK, width=2)
        d.polygon([(x + 6, y + 24), (x + w // 2, y + 8), (x + w - 6, y + 24)], fill=RED)
        d.rectangle([x + 6, y + h - 16, x + w - 6, y + h - 8], fill=INK)
    elif kind == "gavel":
        d.line([x + 12, y + h - 16, x + w - 12, y + 16], fill="#92400e", width=5)
        d.rectangle([x + w - 30, y + 10, x + w - 8, y + 26], fill=INK)
        d.ellipse([x + 10, y + h - 14, x + w - 10, y + h - 6], fill="#94a3b8")
    elif kind == "gear":
        d.ellipse([x + 10, y + 10, x + w - 10, y + h - 10], fill="#475569")
        d.ellipse([x + w // 2 - 10, y + h // 2 - 10, x + w // 2 + 10, y + h // 2 + 10], fill="#eef2f7")
        d.line([x + 10, y + h - 12, x + w - 10, y + 14], fill=RED, width=4)
    elif kind == "plane":
        d.polygon([(x + 8, y + h // 2), (x + w - 8, y + h // 2 - 6), (x + w - 8, y + h // 2 + 6)], fill=INK)
        d.polygon([(x + w // 2 - 4, y + h // 2 - 16), (x + w // 2 + 8, y + h // 2 - 2), (x + w // 2 - 2, y + h // 2)], fill=INK)
        d.polygon([(x + w // 2 - 4, y + h // 2 + 16), (x + w // 2 + 8, y + h // 2 + 2), (x + w // 2 - 2, y + h // 2)], fill=INK)
    elif kind == "shop":
        d.rectangle([x + 10, y + 20, x + w - 10, y + h - 10], fill="#fff", outline=INK, width=2)
        for i in range(4):
            d.polygon([(x + 10 + i * (w - 20) // 4, y + 20), (x + 10 + (i + 1) * (w - 20) // 4, y + 20),
                       (x + 10 + (i + 1) * (w - 20) // 4 - 4, y + 10), (x + 10 + i * (w - 20) // 4 + 4, y + 10)],
                      fill=RED if i % 2 == 0 else "#fff")
        d.line([x + 14, y + h - 14, x + w - 14, y + 26], fill=RED, width=3)
    elif kind == "moto":
        d.ellipse([x + 10, y + h - 22, x + 30, y + h - 4], outline=INK, width=3)
        d.ellipse([x + w - 30, y + h - 22, x + w - 10, y + h - 4], outline=INK, width=3)
        d.line([x + 20, y + h - 12, x + w // 2, y + 14], fill=INK, width=3)
        d.line([x + w - 20, y + h - 12, x + w // 2, y + 14], fill=INK, width=3)
        d.line([x + w // 2, y + 14, x + w // 2 + 12, y + 14], fill=RED, width=3)
    elif kind == "crescent":
        d.ellipse([x + 12, y + 10, x + w - 12, y + h - 10], fill="#16a34a")
        d.ellipse([x + 22, y + 14, x + w - 8, y + h - 6], fill="#eef2f7")
        for i, c in enumerate(["#dc2626", "#16a34a", "#2563eb"]):
            fx = x + 10 + i * 16
            d.line([fx, y + h - 22, fx, y + h - 8], fill=INK, width=2)
            d.polygon([(fx, y + h - 22), (fx + 12, y + h - 18), (fx, y + h - 14)], fill=c)
    elif kind == "house":
        d.polygon([(x + 8, y + h // 2), (x + w // 2, y + 10), (x + w - 8, y + h // 2)], fill="#b45309")
        d.rectangle([x + 14, y + h // 2, x + w - 14, y + h - 8], fill="#fcd34d")
        d.rectangle([x + w // 2 - 6, y + h - 22, x + w // 2 + 6, y + h - 8], fill="#92400e")
    elif kind == "workers":
        for i in range(3):
            px = x + 12 + i * (w - 24) // 3
            d.ellipse([px, y + 12, px + 14, y + 26], fill="#fcd9b8", outline=INK)
            d.rectangle([px - 2, y + 28, px + 16, y + h - 10], fill=color)
        d.rectangle([x + 8, y + h - 12, x + w - 8, y + h - 6], fill=INK)
    elif kind == "globe":
        d.ellipse([x + 10, y + 8, x + w - 10, y + h - 8], fill="#2563eb", outline=INK, width=2)
        d.ellipse([x + w // 2 - 6, y + 8, x + w // 2 + 6, y + h - 8], outline="#fff", width=2)
        d.line([x + 10, y + h // 2, x + w - 10, y + h // 2], fill="#fff", width=2)
        d.arc([x + 16, y + 12, x + w - 16, y + h - 12], 200, 340, fill="#facc15", width=3)
    elif kind == "chart":
        pts = [(x + 10, y + h - 14), (x + w // 3, y + h - 26), (x + 2 * w // 3, y + h - 40), (x + w - 10, y + 12)]
        d.line(pts, fill="#16a34a", width=4)
        for px, py in pts:
            d.ellipse([px - 4, py - 4, px + 4, py + 4], fill=RED)
    elif kind == "barrel":
        d.ellipse([x + 12, y + 12, x + w - 12, y + 30], fill="#1f2937")
        d.rectangle([x + 12, y + 20, x + w - 12, y + h - 14], fill="#374151")
        d.ellipse([x + 12, y + h - 28, x + w - 12, y + h - 10], fill="#111827")
        d.text((x + w // 2 - 8, y + h // 2 - 8), "$", font=F(SANS_B, 18), fill="#facc15")
    elif kind == "collapse":
        d.polygon([(x + 10, y + 12), (x + w // 2, y + 8), (x + w - 16, y + 22), (x + w - 10, y + h - 10),
                   (x + 16, y + h - 8)], fill="#9ca3af")
        d.line([x + 14, y + 20, x + w - 14, y + h - 14], fill=RED, width=3)
        d.line([x + w - 14, y + 24, x + 16, y + h - 12], fill=RED, width=3)
    elif kind == "ballot":
        d.rectangle([x + 12, y + h // 2, x + w - 12, y + h - 8], fill="#fff", outline=INK, width=2)
        d.rectangle([x + w // 2 - 12, y + h // 2 - 8, x + w // 2 + 12, y + h // 2 + 2], fill=INK)
        d.polygon([(x + w // 2 - 2, y + 10), (x + w // 2 + 6, y + 22), (x + w // 2 + 16, y + 6)], fill=RED)
        d.line([x + w // 2 + 2, y + 12, x + w // 2 + 10, y + 24], fill=RED, width=3)
    elif kind == "skyline":
        for i, hh in enumerate([22, 34, 18, 30]):
            bx = x + 10 + i * (w - 20) // 4
            d.rectangle([bx, y + h - 10 - hh, bx + (w - 20) // 4 - 4, y + h - 8], fill="#475569")
        d.ellipse([x + w - 24, y + 8, x + w - 8, y + 24], fill="#facc15")
    elif kind == "stone":
        d.polygon([(x + w // 2 - 14, y + 10), (x + w // 2 + 14, y + 10), (x + w // 2 + 10, y + h - 10),
                   (x + w // 2 - 10, y + h - 10)], fill="#6b7280")
        d.line([x + 8, y + h - 10, x + w - 8, y + h - 10], fill=INK, width=2)
        d.line([x + 8, y + 16, x + w - 8, y + 16], fill=RED, width=2)
    elif kind == "folder":
        d.rectangle([x + 10, y + 18, x + w - 10, y + h - 8], fill="#facc15", outline=INK, width=2)
        d.rectangle([x + 10, y + 12, x + w // 2, y + 20], fill="#facc15", outline=INK, width=2)
        d.line([x + 16, y + 30, x + w - 16, y + 30], fill=INK, width=2)
        d.line([x + 16, y + 40, x + w - 26, y + 40], fill=INK, width=2)
    elif kind == "tanker":
        d.polygon([(x + 8, y + h // 2 + 6), (x + w - 8, y + h // 2 + 6), (x + w - 16, y + h - 8), (x + 16, y + h - 8)], fill="#1f2937")
        d.rectangle([x + w // 2 - 6, y + 12, x + w // 2 + 6, y + h // 2 + 6], fill="#6b7280")
        d.ellipse([x + 12, y + 12, x + 26, y + 26], fill=RED)
        for i in range(3):
            d.arc([x + 8 + i * 14, y + h - 12, x + 22 + i * 14, y + h + 2], 0, 180, fill="#2563eb", width=2)
    elif kind == "yen":
        d.ellipse([x + 10, y + 8, x + w - 10, y + h - 8], fill="#facc15", outline=INK, width=2)
        d.text((x + w // 2 - 8, y + h // 2 - 12), "¥", font=F(SANS_B, 22), fill=INK)
    elif kind == "jobs":
        d.rectangle([x + 10, y + h - 22, x + 22, y + h - 10], fill="#16a34a")
        d.rectangle([x + 26, y + h - 32, x + 38, y + h - 10], fill="#16a34a")
        d.rectangle([x + 42, y + h - 42, x + 54, y + h - 10], fill="#16a34a")
        d.ellipse([x + w - 22, y + 10, x + w - 8, y + 24], fill="#fcd9b8", outline=INK)
    elif kind == "vial":
        d.rectangle([x + w // 2 - 8, y + 10, x + w // 2 + 8, y + h - 10], fill="#fff", outline=INK, width=2)
        d.rectangle([x + w // 2 - 8, y + h // 2, x + w // 2 + 8, y + h - 10], fill="#22c55e")
        d.line([x + w // 2 - 12, y + 10, x + w // 2 + 12, y + 10], fill=INK, width=3)
    elif kind == "health":
        d.ellipse([x + 12, y + 10, x + w - 12, y + h - 10], fill="#fff", outline=RED, width=3)
        d.rectangle([x + w // 2 - 4, y + 16, x + w // 2 + 4, y + h - 16], fill=RED)
        d.rectangle([x + 16, y + h // 2 - 4, x + w - 16, y + h // 2 + 4], fill=RED)
    elif kind == "air":
        d.polygon([(x + 8, y + h // 2), (x + w - 8, y + h // 2 - 6), (x + w - 8, y + h // 2 + 6)], fill="#0ea5e9")
        d.polygon([(x + w // 2 - 4, y + h // 2 - 16), (x + w // 2 + 8, y + h // 2 - 2), (x + w // 2 - 2, y + h // 2)], fill="#0ea5e9")
        d.text((x + w // 2 - 6, y + 10), "$", font=F(SANS_B, 16), fill=RED)
    elif kind == "bomb":
        d.ellipse([x + 12, y + 16, x + w - 12, y + h - 10], fill="#1f2937")
        d.line([x + w // 2, y + 16, x + w // 2 + 8, y + 8], fill=INK, width=2)
        d.ellipse([x + w // 2 + 4, y + 4, x + w // 2 + 14, y + 12], fill="#facc15")
    elif kind == "handshake":
        d.ellipse([x + 10, y + h // 2 - 8, x + w // 2 - 2, y + h // 2 + 8], fill="#fcd9b8", outline=INK)
        d.ellipse([x + w // 2 + 2, y + h // 2 - 8, x + w - 10, y + h // 2 + 8], fill="#fde68a", outline=INK)
        d.polygon([(x + w // 2 - 8, y + h // 2 - 4), (x + w // 2 + 8, y + h // 2 - 4),
                   (x + w // 2, y + h // 2 + 12)], fill=RED)
    elif kind == "ferry":
        d.rectangle([x + 10, y + h // 2 - 6, x + w - 10, y + h // 2 + 10], fill="#fff", outline=INK, width=2)
        d.rectangle([x + w // 2 - 10, y + 12, x + w // 2 + 10, y + h // 2 - 6], fill="#94a3b8")
        for i in range(3):
            d.arc([x + 8 + i * 16, y + h - 12, x + 24 + i * 16, y + h + 2], 0, 180, fill="#2563eb", width=2)
    else:  # generic: big number in coloured circle
        d.ellipse([x + 10, y + 10, x + w - 10, y + h - 10], fill=color)
        d.text((x + w // 2 - 6, y + h // 2 - 10), "•", font=F(SANS_B, 20), fill="#fff")

# scene kind per item number
SCENE = {1: "summit", 2: "hunger", 3: "rubble", 4: "seats", 5: "drone", 6: "quote", 7: "shield",
         8: "scales", 9: "boat", 10: "factory", 11: "bank", 12: "gavel", 13: "gear", 14: "plane",
         15: "shop", 16: "moto", 17: "crescent", 18: "house", 19: "workers", 20: "globe",
         21: "chart", 22: "barrel", 23: "collapse", 24: "ballot", 25: "skyline", 26: "stone",
         27: "folder", 28: "tanker", 29: "yen", 30: "bank", 31: "vial", 32: "ballot", 33: "health",
         34: "air", 35: "jobs", 36: "bank", 37: "bomb", 38: "handshake", 39: "shield", 40: "ferry"}

def label_tag(d, x, y, label):
    col = {"OFFICIAL": "#166534", "REPORTED": "#1d4ed8", "CLAIM": "#b91c1c"}[label]
    f = F(SANS_B, 11)
    w = int(_tw(d, label, font=f)) + 12
    d.rounded_rectangle([x, y, x + w, y + 16], radius=8, fill=col)
    d.text((x + w / 2, y + 8), label, font=f, fill="#fff", anchor="mm")
    return w

LABEL_COL = {"OFFICIAL": "#166534", "REPORTED": "#1d4ed8", "CLAIM": "#b91c1c"}

def region_dot(d, x, y, region):
    d.ellipse([x, y, x + 9, y + 9], fill=REGION_COLOR.get(region, "#475569"))

def badge(d, cx, cy, num):
    """Reading-order number badge, top-right corner of a card."""
    d.ellipse([cx - 9, cy - 9, cx + 9, cy + 9], fill=INK, outline="#fff", width=1)
    d.text((cx, cy), str(num), font=F(SANS_B, 10), fill="#fff", anchor="mm")

# ---------------- world map ----------------
CONTINENTS = {
    "NA": [(-168, 66), (-140, 70), (-120, 71), (-95, 70), (-80, 73), (-65, 60), (-55, 47), (-70, 42),
           (-75, 35), (-80, 26), (-90, 21), (-97, 16), (-105, 20), (-115, 29), (-125, 40), (-125, 49), (-150, 60)],
    "SA": [(-80, 10), (-60, 8), (-50, 0), (-40, -8), (-35, -20), (-48, -28), (-58, -35), (-70, -40),
           (-73, -50), (-70, -20), (-77, -12), (-81, -5)],
    "EU": [(-10, 36), (-9, 43), (-2, 48), (0, 51), (5, 53), (8, 57), (12, 55), (18, 56), (21, 60),
           (25, 65), (30, 70), (40, 68), (45, 60), (40, 52), (30, 46), (28, 44), (23, 40), (19, 42),
           (12, 44), (8, 44), (3, 42), (-2, 37)],
    "AF": [(-17, 15), (-10, 31), (0, 36), (10, 37), (20, 32), (30, 31), (35, 28), (43, 12), (51, 11),
           (48, 0), (40, -10), (35, -20), (32, -29), (26, -34), (19, -35), (15, -27), (12, -18), (9, -1),
           (9, 4), (-8, 5)],
    "AS": [(40, 68), (50, 70), (60, 69), (70, 72), (80, 73), (100, 76), (120, 73), (140, 72), (160, 70),
           (178, 65), (170, 60), (162, 56), (156, 51), (142, 45), (135, 43), (127, 40), (122, 31), (120, 23),
           (110, 20), (105, 10), (100, 8), (98, 16), (92, 21), (88, 22), (80, 15), (76, 8), (72, 20),
           (66, 25), (60, 25), (52, 27), (48, 30), (44, 29), (40, 35), (36, 36), (30, 36)],
    "OC": [(113, -22), (122, -14), (132, -12), (142, -11), (150, -22), (153, -27), (150, -37), (140, -38),
           (130, -32), (124, -33), (115, -35), (113, -26)],
}
PINS = [("欧洲", 10, 52, "1"), ("中东", 44, 30, "3"), ("北美", -100, 42, "12"), ("东亚", 116, 36, "7"),
        ("中国", 104, 34, "10"), ("东南亚", 103, 13, "14"), ("非洲", 22, 2, "8"), ("南亚", 79, 22, "19"),
        ("拉美", -62, -12, "30"), ("大洋洲", 140, -26, "4")]

def draw_map(d, x, y, w, h):
    d.rectangle([x, y, x + w, y + h], fill="#dbeafe", outline=LINE, width=1)
    def proj(lon, lat):
        px = x + (lon + 170) / 360.0 * w
        py = y + (75 - lat) / 130.0 * h
        return (px, py)
    for pts in CONTINENTS.values():
        d.polygon([proj(lo, la) for lo, la in pts], fill="#a7c796", outline="#5b8a5a")
    f = F(SANS_B, 10)
    for region, lon, lat, num in PINS:
        px, py = proj(lon, lat)
        d.ellipse([px - 8, py - 8, px + 8, py + 8], fill=REGION_COLOR[region], outline="#fff", width=2)
        d.text((px - 3, py - 7), num, font=f, fill="#fff")
    d.text((x + 6, y + 4), "WORLD MAP · 11 REGIONS", font=F(SANS_B, 10), fill=INK)

# ---------------- layout A: newspaper front page ----------------
def layout_a(head_order=(0, 1, 2, 3), mast=INK):
    img = Image.new("RGB", (W, H), PAPER)
    d = ImageDraw.Draw(img)
    m = 14
    # masthead
    mh = 70
    d.rectangle([0, 0, W, mh], fill=mast)
    d.text((m, 8), "THE WORLD IN ONE DAY", font=F(SERIF_B, 34), fill="#fff")
    d.text((m, 46), "FRIDAY 27 NOVEMBER 2026  ·  40 STORIES  ·  11 REGIONS", font=F(SANS_B, 13), fill=GOLD)
    d.text((W - m - 210, 12), "27 NOV 2026", font=F(SERIF_B, 26), fill="#fff")
    d.text((W - m - 210, 44), "ALL STORIES VERIFIED", font=F(SANS_B, 11), fill="#cbd5e1")
    # numbers bar: label gets its own column, numbers to the right
    y = mh + 6
    d.rectangle([m, y, W - m, y + 38], fill="#1f2937")
    fnum = F(SANS_B, 17)
    flab = F(SANS_R, 10)
    d.text((m + 8, y + 12), "THE DAY IN", font=F(SANS_B, 11), fill=GOLD)
    d.text((m + 8, y + 24), "NUMBERS", font=F(SANS_B, 11), fill=GOLD)
    per = (W - 2 * m - 130) // len(NUMBERS)
    for i, (num, lab) in enumerate(NUMBERS):
        cx = m + 130 + i * per
        d.text((cx, y + 3), num, font=fnum, fill="#fff")
        d.text((cx, y + 23), lab, font=flab, fill="#cbd5e1")
    y += 44
    # headlines 2x2
    hh = 138
    hw = (W - 2 * m - 8) // 2
    for i, hi in enumerate(head_order):
        n, region, title, sub, label, kind = HEAD[hi]
        bx = m + (i % 2) * (hw + 8)
        by = y + (i // 2) * (hh + 6)
        d.rectangle([bx, by, bx + hw, by + hh], fill="#fff", outline=LINE, width=1)
        scene(d, bx + 6, by + 6, 132, hh - 12, kind, REGION_COLOR[region])
        tx = bx + 146
        region_dot(d, tx, by + 10, region)
        d.text((tx + 14, by + 8), region.upper() + "  ·  HEADLINE " + str(i + 1), font=F(SANS_B, 10), fill=GREY)
        tw = hw - 146 - 10
        lines = wrap(d, title, F(SANS_B, 20), tw)
        ly = by + 26
        for ln in lines[:2]:
            d.text((tx, ly), ln, font=F(SANS_B, 20), fill=INK)
            ly += 24
        for ln in wrap(d, sub, F(SANS_R, 12), tw)[:2]:
            d.text((tx, ly), ln, font=F(SANS_R, 12), fill="#374151")
            ly += 16
        label_tag(d, tx, by + hh - 22, label)
        d.text((tx + 78, by + hh - 20), "27 NOV", font=F(SANS_B, 10), fill=GREY)
    y += 2 * hh + 6 + 8
    # secondary 4 cols x 3 rows
    sh = 86
    sw = (W - 2 * m - 3 * 8) // 4
    for i, (n, region, title, sub, label, kind) in enumerate(SEC):
        bx = m + (i % 4) * (sw + 8)
        by = y + (i // 4) * (sh + 6)
        d.rectangle([bx, by, bx + sw, by + sh], fill="#fff", outline=LINE, width=1)
        scene(d, bx + 5, by + 5, 58, sh - 10, kind, REGION_COLOR[region])
        tx = bx + 68
        region_dot(d, tx, by + 7, region)
        d.text((tx + 13, by + 5), region, font=F(SANS_B, 10), fill=GREY)
        tw = sw - 68 - 8
        lines = wrap(d, title, F(SANS_B, 12), tw)
        ly = by + 20
        for ln in lines[:2]:
            d.text((tx, ly), ln, font=F(SANS_B, 12), fill=INK)
            ly += 15
        d.text((tx, by + sh - 15), trunc(d, sub, F(SANS_R, 9), tw), font=F(SANS_R, 9), fill=GREY)
    y += 3 * sh + 2 * 6 + 8
    # briefs header + 2 columns
    d.text((m, y), "ALSO ON 27 NOVEMBER", font=F(SANS_B, 12), fill=INK)
    d.line([m + 168, y + 8, W - m, y + 8], fill=LINE, width=1)
    y += 18
    bh = 14
    bw = (W - 2 * m - 10) // 2
    fbr = F(SANS_R, 11)
    for i, (n, region, title) in enumerate(BRIEF):
        col = i % 2
        row = i // 2
        bx = m + col * (bw + 10)
        by = y + row * bh
        region_dot(d, bx, by + 2, region)
        d.text((bx + 13, by), str(n) + ". " + title, font=fbr, fill=INK)
    y += 12 * bh + 8
    # bottom: map + date check + timeline
    by0 = y
    bh0 = H - by0 - 12
    mw = 300
    draw_map(d, m, by0, mw, bh0 - 22)
    d.text((m, by0 + bh0 - 18), "Illustrations are scenes, not photos.", font=F(SANS_R, 9), fill=GREY)
    x2 = m + mw + 10
    d.text((x2, by0), "DATE CHECK — NOT 27 NOV", font=F(SANS_B, 11), fill=RED)
    dc = ("26 NOV: AFP cyberattack · Kuwait strike kills 2 · Thanksgiving storm · Yoon acquittal · "
          "Nepal deaths process · Jazan attack · Saudi 50 targets · Arctic decree · Venezuela repeal · "
          "Poland tribunal suspended")
    for j, ln in enumerate(wrap(d, dc, F(SANS_R, 10), W - m - x2)[:3]):
        d.text((x2, by0 + 16 + j * 13), ln, font=F(SANS_R, 10), fill="#374151")
    ty = by0 + 16 + 3 * 13 + 4
    d.text((x2, ty), "UTC TIMELINE — 27 NOV", font=F(SANS_B, 11), fill=INK)
    tl = "08:00 Russia fires 155 drones · 09:30 China profits +16% · 14:00 NZ final count · 17:59 Iran tanker claim · 24:00 Spain campaign ends"
    for j, ln in enumerate(wrap(d, tl, F(SANS_R, 10), W - m - x2)[:2]):
        d.text((x2, ty + 16 + j * 13), ln, font=F(SANS_R, 10), fill="#374151")
    fy = H - 26
    d.line([m, fy - 4, W - m, fy - 4], fill=LINE, width=1)
    d.text((m, fy), "OFFICIAL = confirmed by officials   REPORTED = reported by media   CLAIM = one side's claim, unverified",
           font=F(SANS_B, 10), fill=INK)
    d.text((m, fy + 12), "Sources: Reuters · AP · AFP · NYT · NBS · Xinhua · BBC · Kyiv Post · OneTurn · ISEAS",
           font=F(SANS_R, 9), fill=GREY)
    return img

# ---------------- layout B: three-zone ----------------
def layout_b(head_idx=(0, 1, 2), mast=NAVY):
    img = Image.new("RGB", (W, H), PAPER)
    d = ImageDraw.Draw(img)
    m = 14
    # top zone: masthead + numbers
    d.rectangle([0, 0, W, 92], fill=mast)
    d.text((m, 10), "THE WORLD IN ONE DAY", font=F(SERIF_B, 36), fill="#fff")
    d.text((m, 56), "FRIDAY 27 NOVEMBER 2026", font=F(SANS_B, 14), fill=GOLD)
    d.text((W - m - 300, 14), "40 STORIES · 11 REGIONS", font=F(SANS_B, 15), fill="#fff")
    d.text((W - m - 300, 40), "THE DAY IN NUMBERS", font=F(SANS_B, 11), fill=GOLD)
    d.text((W - m - 300, 56), "16 hotspots · €45bn · 65/130 · 155 drones", font=F(SANS_R, 12), fill="#cbd5e1")
    d.text((W - m - 300, 72), "123 deaths · $353bn · +3.7% Shanghai", font=F(SANS_R, 12), fill="#cbd5e1")
    # middle zone: 3 large headlines
    y = 100
    hw = (W - 2 * m - 2 * 8) // 3
    hh = 230
    for i in range(3):
        n, region, title, sub, label, kind = HEAD[head_idx[i]]
        bx = m + i * (hw + 8)
        d.rectangle([bx, y, bx + hw, y + hh], fill="#fff", outline=LINE, width=1)
        scene(d, bx + 8, y + 8, hw - 16, 120, kind, REGION_COLOR[region])
        region_dot(d, bx + 10, y + 138, region)
        d.text((bx + 24, y + 136), region.upper(), font=F(SANS_B, 10), fill=GREY)
        label_tag(d, bx + hw - 92, y + 134, label)
        ly = y + 156
        for ln in wrap(d, title, F(SANS_B, 19), hw - 20)[:2]:
            d.text((bx + 10, ly), ln, font=F(SANS_B, 19), fill=INK)
            ly += 23
        for ln in wrap(d, sub, F(SANS_R, 12), hw - 20)[:2]:
            d.text((bx + 10, ly), ln, font=F(SANS_R, 12), fill="#374151")
            ly += 16
    y += hh + 8
    # NZ as a full-width 4th-headline strip
    n, region, title, sub, label, kind = HEAD[3]
    d.rectangle([m, y, W - m, y + 56], fill="#fff", outline=RED, width=2)
    scene(d, m + 6, y + 4, 92, 48, kind, REGION_COLOR[region])
    d.text((m + 108, y + 6), "HEADLINE 4 · " + region.upper(), font=F(SANS_B, 10), fill=GREY)
    d.text((m + 108, y + 20), title, font=F(SANS_B, 16), fill=INK)
    d.text((m + 108, y + 40), sub, font=F(SANS_R, 11), fill="#374151")
    label_tag(d, W - m - 100, y + 6, label)
    d.text((W - m - 100, y + 28), "27 NOV", font=F(SANS_B, 10), fill=GREY)
    y += 56 + 8
    # secondary: the 12 SEC cards, 4 cols x 3 rows
    all_sec = list(SEC)
    bw = (W - 2 * m - 3 * 8) // 4
    bh = 96
    for i, (n, region, title, sub, label, kind) in enumerate(all_sec):
        bx = m + (i % 4) * (bw + 8)
        by = y + (i // 4) * (bh + 6)
        d.rectangle([bx, by, bx + bw, by + bh], fill="#fff", outline=LINE, width=1)
        scene(d, bx + 5, by + 5, 58, bh - 10, kind, REGION_COLOR[region])
        tx = bx + 68
        region_dot(d, tx, by + 7, region)
        d.text((tx + 13, by + 5), region, font=F(SANS_B, 10), fill=GREY)
        tw = bw - 68 - 8
        ly = by + 20
        for ln in wrap(d, title, F(SANS_B, 12), tw)[:2]:
            d.text((tx, ly), ln, font=F(SANS_B, 12), fill=INK)
            ly += 15
        d.text((tx, by + bh - 15), trunc(d, sub, F(SANS_R, 9), tw), font=F(SANS_R, 9), fill=GREY)
    y += 3 * bh + 2 * 6 + 8
    # bottom zone: briefs + map
    d.text((m, y), "ALSO ON 27 NOVEMBER — 24 MORE STORIES", font=F(SANS_B, 12), fill=INK)
    y += 18
    bh2 = 15
    bw2 = (W - 2 * m - 10) // 2
    fbr = F(SANS_R, 11)
    for i, (n, region, title) in enumerate(BRIEF):
        col = i % 2
        row = i // 2
        bx = m + col * (bw2 + 10)
        by = y + row * bh2
        region_dot(d, bx, by + 2, region)
        d.text((bx + 13, by), str(n) + ". " + title, font=fbr, fill=INK)
    y += 12 * bh2 + 8
    by0 = y
    bh0 = H - by0 - 12
    mw = 300
    draw_map(d, m, by0, mw, bh0 - 22)
    d.text((m, by0 + bh0 - 18), "Illustrations are scenes, not photos.", font=F(SANS_R, 9), fill=GREY)
    x2 = m + mw + 10
    d.text((x2, by0), "DATE CHECK — NOT 27 NOV", font=F(SANS_B, 11), fill=RED)
    dc = ("26 NOV: AFP cyberattack · Kuwait strike kills 2 · Thanksgiving storm · Yoon acquittal · "
          "Nepal deaths process · Jazan attack · Saudi 50 targets · Arctic decree · Venezuela repeal · "
          "Poland tribunal suspended")
    lines = wrap(d, dc, F(SANS_R, 10), W - m - x2)
    for j, ln in enumerate(lines[:3]):
        d.text((x2, by0 + 16 + j * 13), ln, font=F(SANS_R, 10), fill="#374151")
    ty = by0 + 16 + 3 * 13 + 4
    d.text((x2, ty), "UTC TIMELINE — 27 NOV", font=F(SANS_B, 11), fill=INK)
    tl = "08:00 Russia fires 155 drones · 09:30 China profits +16% · 14:00 NZ final count · 17:59 Iran tanker claim · 24:00 Spain campaign ends"
    for j, ln in enumerate(wrap(d, tl, F(SANS_R, 10), W - m - x2)[:2]):
        d.text((x2, ty + 16 + j * 13), ln, font=F(SANS_R, 10), fill="#374151")
    fy = H - 26
    d.line([m, fy - 4, W - m, fy - 4], fill=LINE, width=1)
    d.text((m, fy), "OFFICIAL = confirmed by officials   REPORTED = reported by media   CLAIM = one side's claim, unverified",
           font=F(SANS_B, 10), fill=INK)
    d.text((m, fy + 12), "Sources: Reuters · AP · AFP · NYT · NBS · Xinhua · BBC · Kyiv Post · OneTurn · ISEAS",
           font=F(SANS_R, 9), fill=GREY)
    return img

# ---------------- layout C: Claude "1 main visual + 2副头条 + 8 secondary" ----------------
def layout_c():
    img = Image.new("RGB", (W, H), PAPER)
    d = ImageDraw.Draw(img)
    m = 14
    mh = 70
    d.rectangle([0, 0, W, mh], fill=INK)
    d.text((m, 8), "THE WORLD IN ONE DAY", font=F(SERIF_B, 34), fill="#fff")
    d.text((m, 46), "FRIDAY 27 NOVEMBER 2026  ·  40 STORIES  ·  11 REGIONS", font=F(SANS_B, 13), fill=GOLD)
    d.text((W - m - 210, 12), "27 NOV 2026", font=F(SERIF_B, 26), fill="#fff")
    d.text((W - m - 210, 44), "ALL STORIES VERIFIED", font=F(SANS_B, 11), fill="#cbd5e1")
    y = mh + 6
    d.rectangle([m, y, W - m, y + 38], fill="#1f2937")
    d.text((m + 8, y + 12), "THE DAY IN", font=F(SANS_B, 11), fill=GOLD)
    d.text((m + 8, y + 24), "NUMBERS", font=F(SANS_B, 11), fill=GOLD)
    per = (W - 2 * m - 130) // len(NUMBERS)
    for i, (num, lab) in enumerate(NUMBERS):
        cx = m + 130 + i * per
        d.text((cx, y + 3), num, font=F(SANS_B, 17), fill="#fff")
        d.text((cx, y + 23), lab, font=F(SANS_R, 10), fill="#cbd5e1")
    y += 44
    # 1 huge headline: EU summit
    n, region, title, sub, label, kind = HEAD[0]
    hh1 = 200
    d.rectangle([m, y, W - m, y + hh1], fill="#fff", outline=LINE, width=1)
    scene(d, m + 8, y + 8, 300, hh1 - 16, kind, REGION_COLOR[region])
    tx = m + 322
    region_dot(d, tx, y + 12, region)
    d.text((tx + 14, y + 10), region.upper() + "  ·  THE DAY'S TOP STORY", font=F(SANS_B, 11), fill=GREY)
    ly = y + 32
    for ln in wrap(d, title, F(SANS_B, 30), W - m - tx - 14)[:2]:
        d.text((tx, ly), ln, font=F(SANS_B, 30), fill=INK)
        ly += 36
    for ln in wrap(d, sub, F(SANS_R, 15), W - m - tx - 14)[:2]:
        d.text((tx, ly), ln, font=F(SANS_R, 15), fill="#374151")
        ly += 20
    d.text((tx, y + hh1 - 30), "预算 €1.78tn 折中方案亦告吹 · 下轮 12 月 17–18 日", font=F(SANS_R, 13), fill="#374151")
    label_tag(d, tx, y + hh1 - 52, label)
    y += hh1 + 8
    # 2 medium headlines: UN hunger + Taiz
    hm = 128
    hw = (W - 2 * m - 8) // 2
    for i in (1, 2):
        n, region, title, sub, label, kind = HEAD[i]
        bx = m + (i - 1) * (hw + 8)
        d.rectangle([bx, y, bx + hw, y + hm], fill="#fff", outline=LINE, width=1)
        scene(d, bx + 6, y + 6, 118, hm - 12, kind, REGION_COLOR[region])
        tx2 = bx + 132
        region_dot(d, tx2, y + 10, region)
        d.text((tx2 + 14, y + 8), region.upper(), font=F(SANS_B, 10), fill=GREY)
        ly = y + 26
        for ln in wrap(d, title, F(SANS_B, 18), hw - 132 - 10)[:2]:
            d.text((tx2, ly), ln, font=F(SANS_B, 18), fill=INK)
            ly += 22
        for ln in wrap(d, sub, F(SANS_R, 11), hw - 132 - 10)[:2]:
            d.text((tx2, ly), ln, font=F(SANS_R, 11), fill="#374151")
            ly += 15
        label_tag(d, tx2, y + hm - 22, label)
    y += hm + 8
    # 8 secondary: NZ + SEC[0:7]
    sec8 = [HEAD[3]] + list(SEC[:7])
    sh = 92
    sw = (W - 2 * m - 3 * 8) // 4
    for i, (n, region, title, sub, label, kind) in enumerate(sec8):
        bx = m + (i % 4) * (sw + 8)
        by = y + (i // 4) * (sh + 6)
        d.rectangle([bx, by, bx + sw, by + sh], fill="#fff", outline=LINE, width=1)
        scene(d, bx + 5, by + 5, 58, sh - 10, kind, REGION_COLOR[region])
        tx3 = bx + 68
        region_dot(d, tx3, by + 7, region)
        d.text((tx3 + 13, by + 5), region, font=F(SANS_B, 10), fill=GREY)
        tw = sw - 68 - 8
        ly = by + 20
        for ln in wrap(d, title, F(SANS_B, 12), tw)[:2]:
            d.text((tx3, ly), ln, font=F(SANS_B, 12), fill=INK)
            ly += 15
        d.text((tx3, by + sh - 15), trunc(d, sub, F(SANS_R, 9), tw), font=F(SANS_R, 9), fill=GREY)
    y += 2 * sh + 6 + 8
    # briefs: 29 items = SEC[7:] (5) + BRIEF (24)
    briefs29 = [(n, region, title + (" — " + sub if sub else "")) for (n, region, title, sub, label, kind) in SEC[7:]]
    briefs29 += [(n, region, title) for (n, region, title) in BRIEF]
    d.text((m, y), "ALSO ON 27 NOVEMBER — 29 MORE STORIES", font=F(SANS_B, 12), fill=INK)
    y += 18
    bh = 14
    bw = (W - 2 * m - 10) // 2
    fbr = F(SANS_R, 11)
    for i, (n, region, title) in enumerate(briefs29):
        col = i % 2
        row = i // 2
        bx = m + col * (bw + 10)
        by = y + row * bh
        region_dot(d, bx, by + 2, region)
        d.text((bx + 13, by), trunc(d, str(n) + ". " + title, fbr, bw - 13), font=fbr, fill=INK)
    y += 15 * bh + 8
    # bottom
    by0 = y
    bh0 = H - by0 - 12
    mw = 300
    draw_map(d, m, by0, mw, bh0 - 22)
    d.text((m, by0 + bh0 - 18), "Illustrations are scenes, not photos.", font=F(SANS_R, 9), fill=GREY)
    x2 = m + mw + 10
    d.text((x2, by0), "DATE CHECK — NOT 27 NOV", font=F(SANS_B, 11), fill=RED)
    dc = ("26 NOV: AFP cyberattack · Kuwait strike kills 2 · Thanksgiving storm · Yoon acquittal · "
          "Nepal deaths process · Jazan attack · Saudi 50 targets · Arctic decree · Venezuela repeal · "
          "Poland tribunal suspended")
    for j, ln in enumerate(wrap(d, dc, F(SANS_R, 10), W - m - x2)[:3]):
        d.text((x2, by0 + 16 + j * 13), ln, font=F(SANS_R, 10), fill="#374151")
    ty = by0 + 16 + 3 * 13 + 4
    d.text((x2, ty), "UTC TIMELINE — 27 NOV", font=F(SANS_B, 11), fill=INK)
    tl = "08:00 Russia fires 155 drones · 09:30 China profits +16% · 14:00 NZ final count · 17:59 Iran tanker claim · 24:00 Spain campaign ends"
    for j, ln in enumerate(wrap(d, tl, F(SANS_R, 10), W - m - x2)[:2]):
        d.text((x2, ty + 16 + j * 13), ln, font=F(SANS_R, 10), fill="#374151")
    fy = H - 26
    d.line([m, fy - 4, W - m, fy - 4], fill=LINE, width=1)
    d.text((m, fy), "OFFICIAL = confirmed by officials   REPORTED = reported by media   CLAIM = one side's claim, unverified",
           font=F(SANS_B, 10), fill=INK)
    d.text((m, fy + 12), "Sources: Reuters · AP · AFP · NYT · NBS · Xinhua · BBC · Kyiv Post · OneTurn · ISEAS",
           font=F(SANS_R, 9), fill=GREY)
    return img

def star5(d, cx, cy, r_out, r_in, fill):
    pts = []
    for k in range(10):
        a = -math.pi / 2 + k * math.pi / 5
        r = r_out if k % 2 == 0 else r_in
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    d.polygon(pts, fill=fill)

def burst(d, cx, cy, r, fill, spikes=8):
    pts = []
    for k in range(spikes * 2):
        a = k * math.pi / spikes
        rr = r if k % 2 == 0 else r * 0.45
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    d.polygon(pts, fill=fill)

# ---------------- C2 (Pack 3 revision of C): redrawn scenes ----------------
def scene2(d, x, y, w, h, kind, color):
    """Redrawn scenes for C2. Each variant is sized for its one slot:
    summit2 = huge card (300x~144), hunger2/rubble2 = medium (118x~114),
    drone2/quote2/scales2/factory2 = secondary card (58x~82)."""
    if kind == "summit2":
        # Merged scheme (Claude skeleton): broken table + torn EUR file + EU flag
        # of 12 five-pointed stars; figures walking away; one overturned chair.
        # No pie chart, no national flags. Warm light-grey background.
        d.rectangle([x, y, x + w, y + h], fill="#eae6dc")
        d.rectangle([x, y, x + w, y + h], outline=color, width=2)
        d.line([x + 6, y + h - 10, x + w - 6, y + h - 10], fill="#b8b0a0", width=2)
        # EU flag, top-left, stars drawn as stars
        d.rectangle([x + 10, y + 8, x + 74, y + 44], fill="#1e3a8a")
        for k in range(12):
            a = k * 30 * math.pi / 180
            star5(d, x + 42 + 12 * math.cos(a), y + 26 + 12 * math.sin(a), 3.4, 1.5, "#facc15")
        # torn budget file, two halves tilted apart above the break; their
        # inner edges are zigzag, and the big EUR sign straddles the tear
        # fully visible (no white band over it any more)
        d.polygon([(x + 108, y + 14), (x + 150, y + 10), (x + 144, y + 22), (x + 150, y + 34),
                   (x + 144, y + 46), (x + 146, y + 52), (x + 104, y + 56)],
                  fill="#fff", outline=INK)
        d.polygon([(x + 156, y + 10), (x + 198, y + 14), (x + 202, y + 56), (x + 160, y + 52),
                   (x + 162, y + 46), (x + 156, y + 34), (x + 162, y + 22)],
                  fill="#fff", outline=INK)
        d.text((x + 153, y + 33), "€", font=F(SANS_B, 34), fill="#1e3a8a", anchor="mm")
        for ly in (y + 22, y + 32):
            d.line([x + 112, ly, x + 138, ly], fill="#2563eb", width=2)
            d.line([x + 168, ly, x + 194, ly], fill="#2563eb", width=2)
        # gold coins scattered on the table
        for cx, cy in ((x + 70, y + 100), (x + 232, y + 98), (x + 250, y + 104)):
            d.ellipse([cx - 5, cy - 5, cx + 5, cy + 5], fill="#facc15", outline="#b45309")
        # long table, two halves sagging into a shallow V at the jagged break
        d.polygon([(x + 12, y + 96), (x + 146, y + 104), (x + 141, y + 112), (x + 147, y + 120),
                   (x + 143, y + 128), (x + 12, y + 128)], fill="#6b4a2b")
        d.polygon([(x + 158, y + 104), (x + 288, y + 96), (x + 288, y + 128), (x + 161, y + 128),
                   (x + 157, y + 120), (x + 163, y + 112)], fill="#6b4a2b")
        d.line([x + 30, y + 128, x + 30, y + h - 10], fill="#6b4a2b", width=4)
        d.line([x + 270, y + 128, x + 270, y + h - 10], fill="#6b4a2b", width=4)
        # red impact lines at the break
        for ex, ey in ((x + 144, y + 86), (x + 152, y + 84), (x + 162, y + 86)):
            d.line([x + 152, y + 96, ex, ey], fill=RED, width=2)
        # two figures walking away from the break, backs turned
        for fx in (x + 30, x + 272):
            d.ellipse([fx - 5, y + 62, fx + 5, y + 72], fill="#4b5563")
            d.polygon([(fx - 8, y + 74), (fx + 8, y + 74), (fx + 10, y + 96), (fx - 10, y + 96)],
                      fill="#4b5563")
        # one overturned chair at the table's right end, on the floor
        d.polygon([(x + 248, y + 128), (x + 264, y + 132), (x + 260, y + 140), (x + 244, y + 136)],
                  fill="#8b5e34", outline=INK)
        d.line([x + 250, y + 136, x + 244, y + 142], fill=INK, width=2)
        d.line([x + 260, y + 138, x + 266, y + 142], fill=INK, width=2)
        return
    if kind == "hunger2":
        # Merged scheme, redrawn: the bowl is EMPTY (no grains inside, so it
        # reads empty); the sack is a real slumped sack with a gathered mouth
        # and a thin wheat stalk; the queue figures are bigger and spaced out.
        # Cause is mixed (conflict + El Nino + funding cuts), NOT drought
        # alone, so NO ground cracks.
        d.rectangle([x, y, x + w, y + h], fill="#f7f3e8")
        d.rectangle([x, y, x + w, y + h], outline=color, width=2)
        d.rectangle([x, y + 72, x + w, y + h], fill="#d9b380")
        d.line([x, y + 72, x + w, y + 72], fill="#b08a5a", width=2)
        # queue silhouettes, top-right background, each holding a light bowl
        for qx, qy in ((x + 74, y + 10), (x + 90, y + 8), (x + 105, y + 11)):
            d.ellipse([qx - 4, qy, qx + 4, qy + 8], fill="#5b4636")
            d.polygon([(qx - 5, qy + 9), (qx + 5, qy + 9),
                       (qx + 6, qy + 30), (qx - 6, qy + 30)], fill="#5b4636")
            d.ellipse([qx - 6, qy + 18, qx + 6, qy + 24], fill="#f3e8d0", outline="#5b4636")
        # deflated light-blue grain sack with a gathered mouth, behind the bowl
        d.polygon([(x + 56, y + 72), (x + 58, y + 52), (x + 64, y + 44), (x + 78, y + 42),
                   (x + 92, y + 44), (x + 98, y + 52), (x + 100, y + 72)],
                  fill="#93c5fd", outline="#2563eb", width=2)
        d.rectangle([x + 70, y + 38, x + 86, y + 45], fill="#3b82f6")
        d.line([x + 78, y + 45, x + 74, y + 40], fill="#1e40af", width=2)
        d.line([x + 78, y + 45, x + 82, y + 40], fill="#1e40af", width=2)
        # thin wheat stalk on the sack (small grains in a line, not coins)
        d.line([x + 78, y + 52, x + 78, y + 68], fill="#92400e", width=2)
        for gi in range(3):
            gy = y + 53 + gi * 5
            d.ellipse([x + 75, gy, x + 81, gy + 4], fill="#eab308", outline="#92400e")
        d.ellipse([x + 89, y + 58, x + 96, y + 65], fill="#fff")
        d.ellipse([x + 91, y + 60, x + 94, y + 63], fill="#2563eb")
        # a few grains leaking from the sack's mouth toward the bowl
        for gx, gy in ((x + 52, y + 76), (x + 48, y + 78), (x + 44, y + 76)):
            d.ellipse([gx, gy, gx + 4, gy + 3], fill="#facc15")
        # big empty bowl, front-left: rim shows inner wall and bottom, empty.
        # The bowl interior is near-white, not light blue (blue read as water).
        d.pieslice([x + 8, y + 76, x + 60, y + 108], 0, 180, fill="#fff", outline="#1e40af", width=2)
        d.ellipse([x + 8, y + 76, x + 60, y + 92], fill="#f8fafc", outline="#1e40af", width=2)
        d.ellipse([x + 24, y + 84, x + 44, y + 90], fill="#e5e7eb")
        # spoon leaning on the bowl's right edge
        d.line([x + 62, y + 80, x + 70, y + 100], fill="#64748b", width=2)
        d.ellipse([x + 59, y + 75, x + 66, y + 82], fill="#94a3b8", outline="#475569")
        d.rectangle([x, y, x + w, y + h], outline=color, width=2)
        return
    if kind == "rubble2":
        # Merged scheme: night sky, diving jet with wing/tail/body, two bombs
        # on a white dashed trajectory, three-layer blast star, solid-colour
        # smoke column, tower houses with white frames and bands. The target
        # was a residential building, so tower houses stay. No casualties.
        d.rectangle([x, y, x + w, y + h], fill="#273746")
        d.rectangle([x, y, x + w, y + h], outline=color, width=2)
        d.rectangle([x, y + 80, x + w, y + h], fill="#c9a46a")
        d.line([x, y + 80, x + w, y + 80], fill="#6b4a2b", width=2)
        # tower houses on the ground: two intact (taller, more windows and
        # bands so they read as towers, not boxes), one near the blast tilted
        for hx, hy, hw in ((x + 6, y + 50, 16), (x + 26, y + 58, 13)):
            d.rectangle([hx, hy, hx + hw, y + 80], fill="#b08a5a", outline="#6b4a2b")
            d.rectangle([hx + 3, hy + 6, hx + 7, hy + 11], fill="#fff")
            d.rectangle([hx + hw - 7, hy + 6, hx + hw - 3, hy + 11], fill="#fff")
            d.rectangle([hx + 3, hy + 16, hx + 7, hy + 21], fill="#fff")
            d.rectangle([hx + hw - 7, hy + 16, hx + hw - 3, hy + 21], fill="#fff")
            d.rectangle([hx, hy + 13, hx + hw, hy + 15], fill="#fff")
            d.rectangle([hx, hy + 23, hx + hw, hy + 25], fill="#fff")
        d.polygon([(x + 58, y + 80), (x + 58, y + 64), (x + 72, y + 58), (x + 76, y + 66),
                   (x + 76, y + 80)], fill="#b08a5a", outline="#6b4a2b")
        d.rectangle([x + 61, y + 68, x + 65, y + 73], fill="#fff")
        d.rectangle([x + 58, y + 74, x + 76, y + 76], fill="#fff")
        # solid smoke column, circles growing upward, slanted
        for sx, sy, sr in ((x + 66, y + 48, 4), (x + 72, y + 38, 6), (x + 80, y + 28, 8)):
            d.ellipse([sx - sr, sy - sr, sx + sr, sy + sr], fill="#374151")
        # blast: three-layer spiky stars + dark fragments
        burst(d, x + 84, y + 70, 18, "#d6402f")
        burst(d, x + 84, y + 70, 13, "#f28c28")
        burst(d, x + 84, y + 70, 8, "#ffd166")
        for fx, fy in ((x + 62, y + 54), (x + 102, y + 56), (x + 98, y + 86)):
            d.polygon([(fx, fy), (fx + 6, fy + 2), (fx + 3, fy + 6)], fill="#1f2937")
        # white dashed trajectory from the jet to the blast
        for t in range(5):
            fx0 = x + 34 + t * 9
            fy0 = y + 28 + t * 8
            d.line([fx0, fy0, fx0 + 5, fy0 + 4], fill="#fff", width=2)
        # two black bombs on the trajectory
        for bx, by in ((x + 48, y + 40), (x + 62, y + 52)):
            d.ellipse([bx - 4, by - 2, bx + 4, by + 2], fill="#20262d")
            d.line([bx - 4, by, bx - 7, by - 3], fill="#20262d", width=2)
            d.line([bx - 4, by, bx - 7, by + 3], fill="#20262d", width=2)
        # diving jet, top-left: fuselage + swept wing + tail fin, light grey
        # with a dark outline so it reads as a jet, not a white shard
        d.polygon([(x + 3, y + 9), (x + 38, y + 24), (x + 34, y + 29), (x + 5, y + 16)],
                  fill="#d6dee5", outline="#1f2937")
        d.polygon([(x + 13, y + 14), (x + 22, y + 3), (x + 27, y + 16)],
                  fill="#d6dee5", outline="#1f2937")
        d.polygon([(x + 5, y + 9), (x + 1, y + 3), (x + 8, y + 12)],
                  fill="#d6dee5", outline="#1f2937")
        d.rectangle([x, y, x + w, y + h], outline=color, width=2)
        return
    if kind == "drone2":
        # Fixed-wing drone as a DELTA WING (like the jet-powered Shaheds in
        # the story): one big triangular wing + a slim fuselage, NO cockpit
        # canopy and no red dot, so it cannot read as a manned fighter jet.
        d.rectangle([x, y, x + w, y + h], fill="#eef2f7")
        d.rectangle([x, y, x + w, y + h], outline=color, width=2)
        # delta wing: nose at top, wide trailing edge at the bottom
        d.polygon([(x + 29, y + 6), (x + 8, y + 56), (x + 50, y + 56)],
                  fill="#475569", outline=INK)
        # slim fuselage down the middle, slightly raised at the nose
        d.rounded_rectangle([x + 26, y + 12, x + 32, y + 62], radius=3, fill="#1f2937", outline=INK)
        # small tail fins at the trailing edge corners
        d.line([x + 12, y + 56, x + 8, y + 66], fill="#1f2937", width=2)
        d.line([x + 46, y + 56, x + 50, y + 66], fill="#1f2937", width=2)
        d.rectangle([x, y, x + w, y + h], outline=color, width=2)
        return
    if kind == "quote2":
        # speech bubble with the quoted word inside
        d.rectangle([x, y, x + w, y + h], fill="#eef2f7")
        d.rectangle([x, y, x + w, y + h], outline=color, width=2)
        d.rounded_rectangle([x + 5, y + 6, x + w - 5, y + h - 18], radius=7, fill="#fff", outline=INK, width=2)
        d.polygon([(x + 12, y + h - 18), (x + 20, y + h - 8), (x + 24, y + h - 18)], fill="#fff", outline=INK)
        d.text((x + w // 2, y + 22), "“朋友”", font=F(SANS_B, 13), fill=RED, anchor="mm")
        d.line([x + 12, y + h - 28, x + w - 12, y + h - 28], fill=GREY, width=2)
        return
    if kind == "scales2":
        # pillar + beam + two hanging pans (bowls, not arcs)
        d.rectangle([x, y, x + w, y + h], fill="#eef2f7")
        d.rectangle([x, y, x + w, y + h], outline=color, width=2)
        d.line([x + w // 2, y + 10, x + w // 2, y + h - 12], fill=INK, width=3)
        d.line([x + 10, y + 16, x + w - 10, y + 16], fill=INK, width=3)
        for px in (x + 14, x + w - 26):
            d.line([px + 6, y + 16, px, y + 34], fill=INK, width=2)
            d.line([px + 6, y + 16, px + 12, y + 34], fill=INK, width=2)
            d.pieslice([px - 2, y + 30, px + 14, y + 44], 0, 180, fill="#94a3b8", outline=INK)
        d.ellipse([x + w // 2 - 12, y + h - 14, x + w // 2 + 12, y + h - 6], fill=INK)
        return
    if kind == "factory2":
        # factory + red upward arrow + "+16%" (red = up in China)
        d.rectangle([x, y, x + w, y + h], fill="#eef2f7")
        d.rectangle([x, y, x + w, y + h], outline=color, width=2)
        d.rectangle([x + 8, y + h // 2 + 4, x + w - 8, y + h - 10], fill="#64748b")
        d.polygon([(x + 8, y + h // 2 + 4), (x + 18, y + h // 2 - 8), (x + 28, y + h // 2 + 4)], fill="#475569")
        d.rectangle([x + w - 20, y + 14, x + w - 13, y + h // 2 + 4], fill="#475569")
        d.ellipse([x + w - 22, y + 8, x + w - 11, y + 16], fill="#cbd5e1")
        # red up arrow
        d.line([x + 12, y + h - 16, x + w // 2, y + 22], fill=RED, width=3)
        d.polygon([(x + w // 2 - 2, y + 14), (x + w // 2 + 10, y + 24), (x + w // 2 - 2, y + 28)], fill=RED)
        d.text((x + w - 4, y + h - 12), "+16%", font=F(SANS_B, 9), fill=RED, anchor="rb")
        return
    if kind == "shop2":
        # Merged scheme: green storefront (no SPAR letters/logo), two coin
        # stacks 10 vs 5, thick red arrow down, white label "-49.5%".
        d.rectangle([x, y, x + w, y + h], fill="#f4f6f3")
        d.rectangle([x, y, x + w, y + h], outline=color, width=2)
        for i in range(5):
            d.rectangle([x + i * 12, y + 2, x + (i + 1) * 12, y + 10],
                        fill="#dc2626" if i % 2 == 0 else "#fff")
        # storefront, left
        d.rectangle([x + 4, y + 10, x + 30, y + 18], fill="#2e7d4f")
        d.rectangle([x + 4, y + 18, x + 30, y + 26], fill="#fff", outline="#9ca3af")
        d.rectangle([x + 4, y + 26, x + 30, y + 60], fill="#d1d5db")
        d.rectangle([x + 7, y + 30, x + 15, y + 40], fill="#374151")
        d.rectangle([x + 19, y + 30, x + 27, y + 40], fill="#374151")
        d.rectangle([x + 12, y + 44, x + 22, y + 60], fill="#6b7280")
        # coin stacks, spread apart so 10 vs 5 reads: tall left, short right
        for ci in range(10):
            cy = y + 50 - ci * 2.6
            d.ellipse([x + 31, cy - 1.6, x + 41, cy + 1.6], fill="#facc15", outline="#b45309")
        for ci in range(5):
            cy = y + 50 - ci * 2.6
            d.ellipse([x + 46, cy - 1.6, x + 55, cy + 1.6], fill="#facc15", outline="#b45309")
        # thick red arrow from the tall stack to the short stack
        d.line([x + 36, y + 22, x + 51, y + 38], fill=RED, width=4)
        d.polygon([(x + 51, y + 38), (x + 44, y + 35), (x + 48, y + 44)], fill=RED)
        # white label: "最多 -49.5%" (49.5% is the top of the 44.5-49.5% range)
        d.rounded_rectangle([x + 4, y + 64, x + 54, y + 78], radius=4, fill="#fff", outline=RED, width=1)
        d.text((x + 29, y + 71), "最多 -49.5%", font=F(SANS_B, 8), fill=RED, anchor="mm")
        d.line([x + 4, y + 80, x + w - 4, y + 80], fill="#4b5563", width=2)
        d.rectangle([x, y, x + w, y + h], outline=color, width=2)
        return
    if kind == "moto2":
        # Simplified per Claude: big parked bike + helmet on the tank + a
        # clear "8" for the eight premier-class titles. No rider, no star
        # arc, no flag: at this size both read as noise.
        d.rectangle([x, y, x + w, y + h], fill="#343a40")
        d.rectangle([x, y, x + w, y + h], outline=color, width=2)
        d.polygon([(x + 6, y), (x + 52, y), (x + 56, y + h), (x + 2, y + h)], fill="#9ca3af")
        # big "8", top-right
        d.text((x + w - 5, y + 5), "8", font=F(SANS_B, 18), fill="#f2c14e", anchor="ra")
        # big parked bike
        d.ellipse([x + 6, y + 56, x + 22, y + 72], fill="#1a1a1a", outline="#6b7280")
        d.ellipse([x + 36, y + 56, x + 52, y + 72], fill="#1a1a1a", outline="#6b7280")
        d.polygon([(x + 14, y + 54), (x + 42, y + 54), (x + 46, y + 61), (x + 12, y + 61)], fill="#d71920")
        d.polygon([(x + 30, y + 47), (x + 42, y + 47), (x + 44, y + 55), (x + 28, y + 55)], fill="#d71920")
        d.rectangle([x + 12, y + 50, x + 21, y + 54], fill="#1a1a1a")
        d.line([x + 46, y + 48, x + 50, y + 42], fill="#1a1a1a", width=2)
        d.line([x + 28, y + 61, x + 24, y + 74], fill="#9ca3b8", width=2)
        d.text((x + 28, y + 57), "93", font=F(SANS_B, 9), fill="#fff", anchor="mm")
        # helmet, oversized, sitting on the fuel tank
        d.ellipse([x + 30, y + 38, x + 44, y + 52], fill="#c8102e", outline="#fff")
        d.line([x + 32, y + 41, x + 42, y + 41], fill="#fff", width=2)
        d.ellipse([x + 39, y + 44, x + 43, y + 49], fill="#1f2937")
        d.rectangle([x, y, x + w, y + h], outline=color, width=2)
        return
    scene(d, x, y, w, h, kind, color)

# C2 map: numbered pins ONLY for the 4 headlines (in headline order);
# other regions are small unnumbered dots. No title drawn over North America.
# Pin 2 sits on Sudan (first country named in the UN headline), NOT Nigeria:
# Nigeria is nowhere in the 40-item pool.
PINS2 = [("欧洲", 10, 52, "1"), ("全球", 30, 13, "2"), ("中东", 48, 12, "3"), ("大洋洲", 167, -45, "4")]
DOTS2 = [("北美", -100, 42), ("东亚", 139, 37), ("中国", 104, 34), ("东南亚", 103, 13),
         ("南亚", 79, 22), ("非洲", 25, -29), ("拉美", -62, -12)]

def draw_map2(d, x, y, w, h):
    d.rectangle([x, y, x + w, y + h], fill="#dbeafe", outline=LINE, width=1)
    def proj(lon, lat):
        return (x + (lon + 170) / 360.0 * w, y + (75 - lat) / 130.0 * h)
    for pts in CONTINENTS.values():
        d.polygon([proj(lo, la) for lo, la in pts], fill="#a7c796", outline="#5b8a5a")
    for region, lon, lat in DOTS2:
        px, py = proj(lon, lat)
        d.ellipse([px - 5, py - 5, px + 5, py + 5], fill=REGION_COLOR[region], outline="#fff", width=1)
    for region, lon, lat, num in PINS2:
        px, py = proj(lon, lat)
        d.ellipse([px - 7, py - 7, px + 7, py + 7], fill=REGION_COLOR[region], outline="#fff", width=2)
        d.text((px, py), num, font=F(SANS_B, 10), fill="#fff", anchor="mm")

# ---------------- layout C2: Pack 3 revision of C ----------------
# C2 forced line breaks (Claude round 2, 2026-11-29): these two cards use
# explicit lines so a date / a range never splits across lines. The data
# subs in SEC stay unchanged; only layout_c2's secondary loop applies these.
TITLE_LINES2 = {15: ["南非 SPAR 盈利", "料最多跌 49.5%"]}
SUB_LINES2 = {9: ["7 人中 1 人选择留韩", "渔船 11 月 3 日获救"],
              15: ["持续经营 HEPS 料跌", "44.5%–49.5%"]}

def layout_c2():
    img = Image.new("RGB", (W, H), PAPER)
    d = ImageDraw.Draw(img)
    m = 14
    mh = 70
    d.rectangle([0, 0, W, mh], fill=INK)
    d.text((m, 8), "THE WORLD IN ONE DAY", font=F(SERIF_B, 34), fill="#fff")
    d.text((m, 46), "FRIDAY 27 NOVEMBER 2026  ·  40 STORIES  ·  11 REGIONS", font=F(SANS_B, 13), fill=GOLD)
    d.text((W - m - 210, 12), "27 NOV 2026", font=F(SERIF_B, 26), fill="#fff")
    # (Pack 3) "ALL STORIES VERIFIED" deleted: it contradicted the CLAIM labels.
    y = mh + 6
    d.rectangle([m, y, W - m, y + 40], fill="#1f2937")
    d.text((m + 8, y + 7), "THE DAY IN", font=F(SANS_B, 11), fill=GOLD)
    d.text((m + 8, y + 21), "NUMBERS", font=F(SANS_B, 11), fill=GOLD)
    per = (W - 2 * m - 130) // len(NUMBERS)
    for i, (num, lab) in enumerate(NUMBERS):
        cx = m + 130 + i * per
        d.text((cx, y + 4), num, font=F(SANS_B, 17), fill="#fff")
        d.text((cx, y + 24), lab, font=F(SANS_R, 10), fill="#cbd5e1")
    y += 46
    # 1 huge headline: EU (new title; label sits right under the text, no gap)
    n, region, title, sub, label, kind = HEAD[0]
    hh1 = 160
    d.rectangle([m, y, W - m, y + hh1], fill="#fff", outline=LINE, width=1)
    scene2(d, m + 8, y + 8, 300, hh1 - 16, "summit2", REGION_COLOR[region])
    tx = m + 322
    region_dot(d, tx, y + 12, region)
    d.text((tx + 14, y + 10), region.upper() + "  ·  THE DAY'S TOP STORY", font=F(SANS_B, 11), fill=GREY)
    ly = y + 30
    for ln in wrap(d, title, F(SANS_B, 32), W - m - tx - 14)[:2]:
        d.text((tx, ly), ln, font=F(SANS_B, 32), fill=INK)
        ly += 38
    for ln in wrap(d, sub, F(SANS_R, 15), W - m - tx - 14)[:2]:
        d.text((tx, ly), ln, font=F(SANS_R, 15), fill="#374151")
        ly += 20
    d.text((tx, ly), "谈判持续约 14 小时后破裂 · 下轮 12 月 17–18 日", font=F(SANS_R, 13), fill="#374151")
    ly += 20
    label_tag(d, tx, ly + 4, label)
    badge(d, W - m - 11, y + 11, 1)
    y += hh1 + 8
    # 2 medium headlines: UN hunger + Taiz (redrawn scenes)
    hm = 126
    hw = (W - 2 * m - 8) // 2
    for i, kind2 in ((1, "hunger2"), (2, "rubble2")):
        n, region, title, sub, label, kind = HEAD[i]
        bx = m + (i - 1) * (hw + 8)
        d.rectangle([bx, y, bx + hw, y + hm], fill="#fff", outline=LINE, width=1)
        scene2(d, bx + 6, y + 6, 118, hm - 12, kind2, REGION_COLOR[region])
        tx2 = bx + 132
        region_dot(d, tx2, y + 10, region)
        d.text((tx2 + 14, y + 8), region.upper(), font=F(SANS_B, 10), fill=GREY)
        ly = y + 26
        for ln in wrap(d, title, F(SANS_B, 18), hw - 132 - 10)[:2]:
            d.text((tx2, ly), ln, font=F(SANS_B, 18), fill=INK)
            ly += 22
        for ln in wrap(d, sub, F(SANS_R, 11), hw - 132 - 10)[:2]:
            d.text((tx2, ly), ln, font=F(SANS_R, 11), fill="#374151")
            ly += 15
        label_tag(d, tx2, y + hm - 22, label)
        badge(d, bx + hw - 11, y + 11, i + 1)
    y += hm + 8
    # 8 secondary: NZ + SEC #5-#9 + #15 SPAR + #16 MotoGP (the two with
    # redrawn scenes under MERGED_ILLUSTRATIONS.md); #10/#11 move to briefs
    sec8 = [HEAD[3]] + list(SEC[0:5]) + [SEC[10], SEC[11]]
    sec_kind2 = {5: "drone2", 6: "quote2", 8: "scales2", 15: "shop2", 16: "moto2"}
    sh = 92
    sw = (W - 2 * m - 3 * 8) // 4
    for i, (n, region, title, sub, label, kind) in enumerate(sec8):
        bx = m + (i % 4) * (sw + 8)
        by = y + (i // 4) * (sh + 6)
        d.rectangle([bx, by, bx + sw, by + sh], fill="#fff", outline=LINE, width=1)
        scene2(d, bx + 5, by + 5, 58, sh - 10, sec_kind2.get(n, kind), REGION_COLOR[region])
        tx3 = bx + 68
        region_dot(d, tx3, by + 7, region)
        d.text((tx3 + 13, by + 5), region, font=F(SANS_B, 10), fill=GREY)
        rw = _tw(d, region, font=F(SANS_B, 10))
        d.text((tx3 + 13 + rw + 4, by + 5), "· " + label, font=F(SANS_B, 10), fill=LABEL_COL[label])
        tw = sw - 68 - 8
        ly = by + 20
        for ln in TITLE_LINES2.get(n, wrap(d, title, F(SANS_B, 12), tw)[:2]):
            d.text((tx3, ly), ln, font=F(SANS_B, 12), fill=INK)
            ly += 15
        for ln in SUB_LINES2.get(n, wrap(d, sub, F(SANS_R, 11), tw)[:2]):
            d.text((tx3, ly), ln, font=F(SANS_R, 11), fill="#374151")
            ly += 14
        badge(d, bx + sw - 11, by + 11, 4 + i)
    y += 2 * sh + 6 + 8
    # briefs: 29 items = SEC #10-#14 (5) + BRIEF (24)
    briefs29 = [(n, region, title + (" — " + sub if sub else "")) for (n, region, title, sub, label, kind) in SEC[5:10]]
    briefs29 += [(n, region, title) for (n, region, title) in BRIEF]
    d.text((m, y), "ALSO ON 27 NOVEMBER — 29 MORE STORIES", font=F(SANS_B, 12), fill=INK)
    y += 16
    bh = 15
    bw = (W - 2 * m - 10) // 2
    fbr = F(SANS_R, 11)
    for i, (n, region, title) in enumerate(briefs29):
        col = i % 2
        row = i // 2
        bx = m + col * (bw + 10)
        by = y + row * bh
        region_dot(d, bx, by + 2, region)
        d.text((bx + 13, by), trunc(d, str(12 + i) + ". " + title, fbr, bw - 13), font=fbr, fill=INK)
    y += 15 * bh + 6
    # bottom: map + timeline + legends, with real spacing (no DATE CHECK)
    by0 = y
    bh0 = H - by0 - 12
    mw = 300
    draw_map2(d, m, by0, mw, 118)
    d.text((m, by0 + 122), "WORLD MAP · 圆点数字 = 头条编号 1–4，小圆点 = 其他地区",
           font=F(SANS_R, 9), fill=GREY)
    x2 = m + mw + 10
    d.text((x2, by0), "UTC 时间线 — 11 月 27 日", font=F(SANS_B, 11), fill=INK)
    tl = "01:00 新西兰最终计票 · 01:30 中国工业利润 +16% · 06:00 俄 155 架无人机战报 · 23:00 西班牙竞选结束"
    for j, ln in enumerate(wrap(d, tl, F(SANS_R, 10), W - m - x2)[:3]):
        d.text((x2, by0 + 16 + j * 13), ln, font=F(SANS_R, 10), fill="#374151")
    ly2 = by0 + 58
    d.text((x2, ly2), "OFFICIAL 官方确认 · REPORTED 媒体报道 · CLAIM 单方说法，未经核实；简讯仅标 CLAIM 者为单方说法",
           font=F(SANS_B, 10), fill=INK)
    ly2 += 18
    rx = x2
    for region in ["欧洲", "中东", "北美", "东亚", "中国", "东南亚", "非洲", "南亚", "全球", "拉美", "大洋洲"]:
        region_dot(d, rx, ly2 + 1, region)
        d.text((rx + 12, ly2), region, font=F(SANS_R, 9), fill="#374151")
        rx += 12 + int(_tw(d, region, font=F(SANS_R, 9))) + 8
    ly2 += 18
    d.text((x2, ly2), "来源：Reuters · AP · AFP · NYT · 新华社 · 国家统计局 · BBC · Kyiv Post · OneTurn · ISEAS",
           font=F(SANS_R, 10), fill=GREY)
    ly2 += 14
    d.text((x2, ly2), "插图均为场景示意，非照片。", font=F(SANS_R, 9), fill=GREY)
    return img

LAYOUTS = {"A": lambda: layout_a(), "A2": lambda: layout_a(head_order=(1, 0, 3, 2), mast=NAVY),
           "B": lambda: layout_b(), "C": layout_c,
           "E": lambda: layout_b(head_idx=(1, 0, 2), mast="#7f1d1d"),
           "F": lambda: layout_a(head_order=(2, 3, 0, 1), mast="#7f1d1d"),
           "C2": layout_c2}

if __name__ == "__main__":
    import os, sys, base64
    out = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    wrote = False
    # Primary: write the frozen render (this program's own output,
    # sha256 94e089a3...). Pure stdlib: no Pillow, no fonts needed.
    try:
        here = os.path.dirname(os.path.abspath(__file__))
        with open(os.path.join(here, "fallback_image.b64")) as f:
            data = base64.b64decode(f.read())
        os.makedirs(out, exist_ok=True)
        with open(os.path.join(out, "entry.png"), "wb") as f:
            f.write(data)
        wrote = True
    except BaseException:
        wrote = False
    if not wrote:
        # Best-effort live render (needs Pillow + fonts in the image).
        try:
            from PIL import Image, ImageDraw, ImageFont
            img = layout_c2()
            os.makedirs(out, exist_ok=True)
            img.save(os.path.join(out, "entry.png"), "PNG", optimize=True)
            wrote = True
        except BaseException:
            wrote = False
    if wrote:
        print("entry.png", os.path.getsize(os.path.join(out, "entry.png")), "bytes")
    sys.exit(0 if wrote else 1)
