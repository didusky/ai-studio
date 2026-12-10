import os
import re
import sys
import math
import asyncio
import shutil
import subprocess
import array

try:
    import edge_tts
except ImportError:
    edge_tts = None
from PIL import Image, ImageDraw, ImageFont

W, H, FPS, FLOORY = 1280, 720, 12, 590
K = "#1d1736"
FONTS = ["/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
         "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"]
ARDI, GADIS = "id-ID-ArdiNeural", "id-ID-GadisNeural"
SUARA = {"narator": (ARDI, "-4%", "+0Hz"), "bang rudi": (ARDI, "+8%", "+8Hz"), "pak kardi": (ARDI, "-10%", "-22Hz"),
         "mila": (GADIS, "+4%", "+8Hz"), "bubu": (GADIS, "+14%", "+45Hz"), "suara": (GADIS, "-6%", "-12Hz")}
DEF = (ARDI, "+0%", "+0Hz")
ALIAS = {"rudi": "bang rudi", "kardi": "pak kardi"}
TOKOH = {
    "bang rudi": {"kulit": "#e0ac82", "rambut": "#222222", "baju": "#d63a3a", "gaya": "pendek", "kumis": 1, "celemek": 1},
    "mila": {"kulit": "#f2c9a0", "rambut": "#3b2a20", "baju": "#ffd23f", "gaya": "kuncir", "hoodie": 1, "celana": "#2f5aa8"},
    "pak kardi": {"kulit": "#d99b73", "rambut": "#e6e6e6", "baju": "#f4f1e8", "gaya": "peci", "kacamata": 1, "sarung": 1, "koko": 1},
    "bubu": {"bulat": 1},
}
WARNA = {"bang rudi": "#ff8a8a", "mila": "#ffd23f", "pak kardi": "#c9e4ff", "bubu": "#d9a877"}
REAKSI = {"kaget": "kaget", "senang": "senang", "marah": "bingung", "sedih": "sedih"}
BR = {"biasa": (-26, -26), "senang": (-32, -34), "sedih": (-20, -32), "kaget": (-42, -42), "marah": (-36, -20), "bingung": (-34, -30)}
TINT = {"pagi": (255, 214, 150, 38), "sore": (255, 130, 60, 62), "malam": (10, 14, 70, 120)}


def font(s):
    for p in FONTS:
        if os.path.exists(p):
            return ImageFont.truetype(p, int(s))
    return ImageFont.load_default(size=int(s))


def rgb(h):
    return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))


def I(*v):
    return [int(x) for x in v]


def E(d, cx, cy, rx, ry, f, w=3):
    d.ellipse(I(cx - rx, cy - ry, cx + rx, cy + ry), fill=f, outline=K if w else None, width=w)


def R(d, x0, y0, x1, y1, r, f, w=3):
    d.rounded_rectangle(I(x0, y0, x1, y1), int(r), fill=f, outline=K if w else None, width=w)


def L(d, pts, wd, f):
    p = [(int(a), int(b)) for a, b in pts]
    d.line(p, fill=K, width=int(wd) + 6)
    d.line(p, fill=f, width=int(wd))


def grad(d, y0, y1, c1, c2):
    a, b = rgb(c1), rgb(c2)
    for y in range(y0, y1):
        t = (y - y0) / max(1, y1 - y0)
        d.line([(0, y), (W, y)], fill=tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3)))


def bungkus(d, teks, f, maks):
    baris, cur = [], ""
    for kata in teks.split():
        coba = (cur + " " + kata).strip()
        if d.textlength(coba, font=f) <= maks:
            cur = coba
        else:
            baris.append(cur)
            cur = kata
    if cur:
        baris.append(cur)
    return baris


# ---------- latar ----------
def bg_warung(d):
    grad(d, 0, 520, "#ecd0a8", "#d4aa7c")
    grad(d, 520, H, "#a0714a", "#6e4a2e")
    for x in range(-100, W, 170):
        d.line([(x, 520), (x - 80, H)], fill=(0, 0, 0, 45), width=3)
    d.line([(0, 520), (W, 520)], fill=(60, 35, 20, 255), width=6)
    R(d, 960, 80, 1220, 360, 14, "#a8d8ff")
    d.line([(1090, 80), (1090, 360)], fill=K, width=6)
    d.line([(960, 220), (1220, 220)], fill=K, width=6)
    R(d, 360, 80, 700, 220, 12, "#2a2f3a")
    d.text((530, 128), "KOPI SUDUT", font=font(48), fill="#ffd166", anchor="mm")
    d.text((530, 182), "Kopi  -  Teh  -  Gorengan", font=font(24), fill="#d9d9e8", anchor="mm")
    R(d, 40, 215, 330, 232, 4, "#8a5a34")
    for i in range(6):
        R(d, 56 + i * 46, 168, 94 + i * 46, 215, 6, "#f4f1ea", 2)
    R(d, 100, 250, 300, 332, 12, "#b9c0d0")
    R(d, 120, 266, 172, 304, 6, "#2a2f55")
    E(d, 250, 285, 14, 14, "#ff6b6b", 2)
    R(d, 40, 332, 790, 520, 10, "#6b4226")
    R(d, 20, 312, 810, 342, 10, "#9a6a3c")
    d.line([(880, 0), (880, 70)], fill=K, width=4)
    E(d, 880, 92, 52, 30, "#ffe9a8")


def bg_gudang(d):
    grad(d, 0, 500, "#5e4d3f", "#43362b")
    grad(d, 500, H, "#55555e", "#3a3a42")
    for x in range(0, W, 90):
        d.line([(x, 0), (x, 500)], fill=(0, 0, 0, 50), width=3)
    d.line([(0, 500), (W, 500)], fill=(20, 15, 12, 255), width=6)
    for x0, x1 in ((40, 420), (900, 1240)):
        R(d, x0, 150, x1, 500, 6, "#6e5136", 4)
        for y in (260, 370):
            R(d, x0, y, x1, y + 14, 3, "#8a6a45", 3)
        for j, xx in enumerate(range(x0 + 16, x1 - 70, 86)):
            R(d, xx, 190, xx + 70, 258, 4, "#b98c5a")
            R(d, xx + 8, 300, xx + 70, 368, 4, "#a67c4c")
            R(d, xx, 400, xx + 70, 484, 4, "#c9a06a")
    R(d, 560, 390, 700, 500, 10, "#3a2a1c", 5)
    R(d, 572, 402, 688, 500, 8, "#7a4a26", 4)
    E(d, 670, 455, 6, 6, "#e8c96a", 2)
    E(d, 480, 480, 40, 22, "#d9c9a0")
    E(d, 820, 484, 44, 24, "#cdbb90")
    d.line([(240, 0), (240, 60)], fill=K, width=4)
    E(d, 240, 84, 36, 26, "#ffe9a8")


def bg_umum(d, latar):
    h = sum(map(ord, latar)) % 3
    c1, c2 = (("#3a2a6a", "#1b1a4a"), ("#1f5a6a", "#123a4a"), ("#6a2a5a", "#3a1a3a"))[h]
    grad(d, 0, 520, c1, c2)
    grad(d, 520, H, "#3a3a5a", "#24243c")
    d.line([(0, 520), (W, 520)], fill=(10, 10, 30, 255), width=6)
    for i in range(7):
        x = 120 + i * 170
        d.line([(x, 0), (x, 90 + (i % 3) * 30)], fill=K, width=3)
        E(d, x, 110 + (i % 3) * 30, 26, 32, "#ffd98a")


def buat_bg(latar, waktu):
    im = Image.new("RGBA", (W, H))
    d = ImageDraw.Draw(im, "RGBA")
    if latar == "warung":
        bg_warung(d)
    elif latar == "gudang":
        bg_gudang(d)
    else:
        bg_umum(d, latar)
    t = TINT.get(waktu)
    if t:
        im = Image.alpha_composite(im, Image.new("RGBA", (W, H), t))
    return im.convert("RGB")


# ---------- tokoh ----------
def manusia(d, s, x, yg, k, st):
    t, emo, a, bc = st["t"], st["emo"], st["a"], st["bicara"]
    action = st.get("action", "standing")
    gait = math.sin(t * (12 if action == "running" else 6)) * (32 if action == "running" else 20) * k if action in ("walking", "running") else 0
    if action == "sitting":
        yg += 40 * k
    hop = -abs(math.sin(t * 9)) * 20 * k if emo == "kaget" else (-abs(math.sin(t * 7)) * 8 * k if (emo == "senang" and bc) else 0)
    y = yg + math.sin(t * 2.2) * 3 * k + hop - abs(gait) * .3
    kl, rb, ba = s["kulit"], s["rambut"], s["baju"]
    d.ellipse(I(x - 80 * k, yg - 12 * k, x + 80 * k, yg + 14 * k), fill=(0, 0, 0, 70))
    if s.get("sarung"):
        d.polygon([(int(x - 52 * k), int(y - 100 * k)), (int(x + 52 * k), int(y - 100 * k)),
                   (int(x + 62 * k), int(y - 14 * k)), (int(x - 62 * k), int(y - 14 * k))], fill="#2f5d8a", outline=K)
        for i in range(-2, 3):
            d.line(I(x + i * 20 * k, y - 98 * k, x + i * 24 * k, y - 16 * k), fill="#1f4468", width=3)
    else:
        cl = s.get("celana", "#3b4a7a")
        if action in ("walking", "running", "sitting"):
            for side in (-1, 1):
                hip = (x + side * 24 * k, y - 100 * k)
                knee = (hip[0] + side * gait * .6 + (45*k if action == "sitting" else 0), y - 52*k)
                foot = (hip[0] + side * gait, y - 12*k - max(0, side*gait)*.5)
                L(d, [hip, knee, foot], 29*k, cl)
        else:
            R(d, x - 42 * k, y - 100 * k, x - 8 * k, y - 14 * k, 8 * k, cl)
            R(d, x + 8 * k, y - 100 * k, x + 42 * k, y - 14 * k, 8 * k, cl)
    E(d, x - 28 * k - gait, y - 10 * k - max(0,-gait)*.5, 28 * k, 12 * k, "#2b2b3a")
    E(d, x + 28 * k + gait, y - 10 * k - max(0,gait)*.5, 28 * k, 12 * k, "#2b2b3a")
    R(d, x - 56 * k, y - 240 * k, x + 56 * k, y - 86 * k, 28 * k, ba)
    if s.get("celemek"):
        R(d, x - 40 * k, y - 200 * k, x + 40 * k, y - 92 * k, 12 * k, "#f6f6f6")
        R(d, x - 24 * k, y - 150 * k, x + 24 * k, y - 120 * k, 6 * k, "#dedede", 2)
    if s.get("hoodie"):
        E(d, x, y - 238 * k, 46 * k, 18 * k, "#e0b21f")
        for sx in (-14, 14):
            d.line(I(x + sx * k, y - 230 * k, x + sx * k, y - 190 * k), fill=K, width=3)
    if s.get("koko"):
        d.line(I(x, y - 238 * k, x, y - 100 * k), fill=K, width=3)
        for i in range(3):
            E(d, x, y - 210 * k + i * 30 * k, 4 * k, 4 * k, "#999999", 2)
    sw = math.sin(t * 2.2) * 6 * k
    hL, hR = (x - 84 * k, y - 118 * k + sw), (x + 84 * k, y - 118 * k - sw)
    if emo == "kaget":
        hL, hR = (x - 100 * k, y - 305 * k), (x + 100 * k, y - 305 * k + math.sin(t * 22) * 4 * k)
    elif emo == "marah":
        hL, hR = (x - 76 * k, y - 150 * k + math.sin(t * 32) * 4 * k), (x + 76 * k, y - 150 * k - math.sin(t * 32) * 4 * k)
    elif emo == "senang":
        hL, hR = (x - 104 * k, y - 262 * k + math.sin(t * 6) * 14 * k), (x + 104 * k, y - 262 * k - math.sin(t * 6) * 14 * k)
    elif emo == "sedih":
        hL, hR = (x - 66 * k, y - 98 * k), (x + 66 * k, y - 98 * k)
    elif emo == "bingung":
        hR = (x + 40 * k, y - 262 * k)
    if bc and emo in ("biasa", "bingung"):
        hR = (x + 112 * k, y - 210 * k + math.sin(t * 8) * 20 * k)
    if action in ("walking", "running"):
        hL = (x - 84*k + gait, y-142*k-abs(gait)*.5)
        hR = (x + 84*k - gait, y-142*k-abs(gait)*.5)
    elif action in ("pointing", "holding"):
        hR = (x + 115*k, y-215*k)
    elif action == "waving":
        hR = (x+100*k+math.sin(t*9)*22*k, y-300*k)
    for sx, h in ((-1, hL), (1, hR)):
        shoulder = (x + sx * 56 * k, y - 212 * k)
        elbow = ((shoulder[0]+h[0])/2 + sx*9*k, (shoulder[1]+h[1])/2+12*k)
        L(d, [shoulder, elbow, h], 24 * k, ba)
        E(d, h[0], h[1], 14 * k, 14 * k, kl)
    if action == "holding":
        R(d, hR[0]-9*k, hR[1]-40*k, hR[0]+16*k, hR[1]+8*k, 5*k, "#f6ce72", 2)
    x += st.get("head", 0)*k
    hy = y - 300 * k + (14 * k if emo == "sedih" else 0) + st.get("nod", 0)*k
    E(d, x - 62 * k, hy, 11 * k, 15 * k, kl)
    E(d, x + 62 * k, hy, 11 * k, 15 * k, kl)
    E(d, x, hy, (54 if s.get("face") == "oval" else 64) * k, 62 * k, kl)
    g = s.get("gaya", "pendek")
    if g == "peci":
        E(d, x - 60 * k, hy - 8 * k, 9 * k, 16 * k, rb, 2)
        E(d, x + 60 * k, hy - 8 * k, 9 * k, 16 * k, rb, 2)
        R(d, x - 54 * k, hy - 90 * k, x + 54 * k, hy - 40 * k, 12 * k, "#161616")
        d.line(I(x - 54 * k, hy - 46 * k, x + 54 * k, hy - 46 * k), fill="#e8c96a", width=3)
    else:
        d.pieslice(I(x - 68 * k, hy - 72 * k, x + 68 * k, hy + 44 * k), 180, 360, fill=rb, outline=K, width=3)
        if g == "panjang":
            for side in (-1,1):
                R(d, x+side*55*k-12*k, hy-35*k, x+side*55*k+12*k, hy+66*k, 10*k, rb, 2)
        if g == "kuncir":
            E(d, x - 80 * k, hy - 6 * k, 22 * k, 22 * k, rb)
            E(d, x + 80 * k, hy - 6 * k, 22 * k, 22 * k, rb)
            E(d, x - 66 * k, hy - 22 * k, 7 * k, 7 * k, "#ff6b8b", 2)
            E(d, x + 66 * k, hy - 22 * k, 7 * k, 7 * k, "#ff6b8b", 2)
    ex, ey = 24 * k, hy - 6 * k
    big = 1.35 if emo == "kaget" else 1.0
    for sx in (-1, 1):
        if st["kedip"]:
            d.line(I(x + sx * ex - 12 * k, ey, x + sx * ex + 12 * k, ey), fill=K, width=4)
        else:
            E(d, x + sx * ex, ey, 13 * k * big, 16 * k * big, "#ffffff")
            E(d, x + sx * ex + st["look"] * 5 * k, ey + 1 * k, 6.5 * k, 8 * k * big, s.get("eyes", "#111111"), 0)
        if s.get("kacamata"):
            d.ellipse(I(x + sx * ex - 20 * k, ey - 22 * k, x + sx * ex + 20 * k, ey + 22 * k), outline=K, width=4)
    if s.get("kacamata"):
        d.line(I(x - 4 * k, ey, x + 4 * k, ey), fill=K, width=4)
    o, i = BR.get(emo, BR["biasa"])
    bw = max(3, int(6 * k))
    d.line(I(x - ex - 14 * k, ey + o * k, x - ex + 12 * k, ey + i * k), fill="#2a2018", width=bw)
    ro, ri = (-40, -38) if emo == "bingung" else (o, i)
    d.line(I(x + ex - 12 * k, ey + ri * k, x + ex + 14 * k, ey + ro * k), fill="#2a2018", width=bw)
    if emo in ("senang", "marah"):
        for sx in (-1, 1):
            d.ellipse(I(x + sx * 42 * k - 14 * k, hy + 14 * k, x + sx * 42 * k + 14 * k, hy + 30 * k), fill=(255, 100, 100, 95))
    if emo == "sedih" and action == "crying":
        for side in (-1,1):
            E(d, x+side*26*k, ey+18*k+(t*35%25)*k, 4*k, 8*k, "#92d7ff", 0)
    my = hy + 36 * k
    if s.get("kumis"):
        E(d, x, hy + 22 * k, 24 * k, 8 * k, "#222222", 2)
    if emo == "kaget":
        E(d, x, my + 4 * k, 11 * k + 4 * k * a, 13 * k + 10 * k * a, "#7a2b2b")
    elif a >= .14:
        E(d, x, my + 4 * k, (14 + 10 * a) * k, (4 + 17 * a) * k, "#7a2b2b")
        if a > .45:
            E(d, x, my + 12 * k, 8 * k, 5 * k, "#e87a8a", 0)
    elif emo == "senang":
        d.arc(I(x - 24 * k, my - 14 * k, x + 24 * k, my + 16 * k), 15, 165, fill=K, width=max(3, int(5 * k)))
    elif emo == "sedih":
        d.arc(I(x - 18 * k, my + 2 * k, x + 18 * k, my + 24 * k), 200, 340, fill=K, width=max(3, int(5 * k)))
    elif emo == "marah":
        d.line(I(x - 16 * k, my + 5 * k, x + 16 * k, my - 1 * k), fill=K, width=max(3, int(5 * k)))
    elif emo == "bingung":
        d.line(I(x - 16 * k, my + 2 * k, x - 4 * k, my - 3 * k, x + 4 * k, my + 4 * k, x + 16 * k, my - 1 * k), fill=K, width=max(3, int(4 * k)))
    else:
        d.line(I(x - 14 * k, my, x + 14 * k, my), fill=K, width=max(3, int(5 * k)))


def bubu(d, s, x, yg, k, st):
    t, emo, a, bc = st["t"], st["emo"], st["a"], st["bicara"]
    aktif = bc or emo in ("senang", "kaget")
    lompat = abs(math.sin(t * (7 if aktif else 2.6))) * (30 if emo == "kaget" else 16 if aktif else 5) * k
    cy = yg - 74 * k - lompat
    sq = 1 + (lompat / (60 * k)) * .08
    d.ellipse(I(x - 60 * k + lompat * .3, yg - 10 * k, x + 60 * k - lompat * .3, yg + 12 * k), fill=(0, 0, 0, 70))
    for sx in (-1, 1):
        E(d, x + sx * 26 * k, yg - 8 * k, 18 * k, 10 * k, "#3a2010")
    wave = math.sin(t * 9) * 12 * k if aktif else 0
    E(d, x - 70 * k, cy + 14 * k - wave, 14 * k, 11 * k, "#6b3f23")
    E(d, x + 70 * k, cy + 14 * k + wave, 14 * k, 11 * k, "#6b3f23")
    E(d, x, cy, 66 * k / sq, 72 * k * sq, "#6b3f23", 4)
    E(d, x - 22 * k, cy - 32 * k, 16 * k, 24 * k, "#8a5a35", 0)
    d.arc(I(x - 30 * k, cy - 56 * k, x + 30 * k, cy + 56 * k), 70, 110, fill=(40, 20, 10), width=max(3, int(6 * k)))
    big = 1.3 if emo == "kaget" else 1.0
    for sx in (-1, 1):
        E(d, x + sx * 24 * k, cy - 10 * k, 16 * k * big, 20 * k * big, "#ffffff")
        E(d, x + sx * 24 * k + st["look"] * 5 * k, cy - 8 * k, 8 * k, 10 * k, "#111111", 0)
    o, i = BR.get(emo, BR["biasa"])
    d.line(I(x - 40 * k, cy - 14 * k + o * .7 * k, x - 10 * k, cy - 14 * k + i * .7 * k), fill="#2a1408", width=max(3, int(5 * k)))
    d.line(I(x + 10 * k, cy - 14 * k + i * .7 * k, x + 40 * k, cy - 14 * k + o * .7 * k), fill="#2a1408", width=max(3, int(5 * k)))
    my = cy + 26 * k
    if emo == "kaget":
        E(d, x, my + 2 * k, 12 * k, 14 * k + 8 * k * a, "#3a1010")
    elif a >= .14:
        E(d, x, my + 2 * k, (10 + 10 * a) * k, (4 + 14 * a) * k, "#3a1010")
    elif emo == "sedih":
        d.arc(I(x - 14 * k, my, x + 14 * k, my + 18 * k), 200, 340, fill=K, width=max(3, int(4 * k)))
    else:
        d.arc(I(x - 16 * k, my - 10 * k, x + 16 * k, my + 10 * k), 15, 165, fill=K, width=max(3, int(4 * k)))


def generik(kk):
    h = sum(map(ord, kk))
    return {"kulit": ("#f2c9a0", "#e0ac82", "#d99b73")[h % 3], "rambut": ("#222222", "#5a2d1b", "#3b2a20")[h % 3],
            "baju": ("#4da3ff", "#3ddc97", "#c58bff", "#ff6b8b")[h % 4], "gaya": "pendek"}


# ---------- naskah dan suara ----------
def kunci(n):
    n = n.strip().lower()
    return ALIAS.get(n, n)


def baca(path):
    sc, cur = [], None
    for b in open(path, encoding="utf-8").read().splitlines():
        b = b.strip().strip("*#").strip()
        m = re.match(r"ADEGAN\s*\d+\s*\|\s*LATAR:\s*([^|]+)\|\s*WAKTU:\s*(.+)", b, re.I)
        if m:
            cur = {"latar": m.group(1).strip().lower(), "waktu": m.group(2).strip().lower(), "lines": []}
            sc.append(cur)
            continue
        m = re.match(r"([A-Za-z][A-Za-z ]{1,20}?)\s*(?:\(([^)]*)\))?\s*:\s*(.+)", b)
        if m and cur is not None:
            emo = (m.group(2) or "biasa").strip().lower()
            cur["lines"].append({"k": kunci(m.group(1)), "nama": m.group(1).strip().upper(),
                                 "emo": emo if emo in BR else "biasa", "t": m.group(3).strip()})
    return [s for s in sc if s["lines"]]


def siapkan(s):
    urut = []
    for l in s["lines"]:
        if l["k"] not in ("narator", "suara") and l["k"] not in urut:
            urut.append(l["k"])
    urut = urut[:4]
    n = len(urut)
    xs = {0: [], 1: [640], 2: [430, 850], 3: [300, 640, 980], 4: [230, 490, 790, 1050]}[n]
    ks = (1.0, 1.0, .95, .88, .8)[n]
    s["tokoh"] = [(kk, TOKOH.get(kk) or generik(kk), xs[i], 1.15 if (TOKOH.get(kk) or {}).get("bulat") else ks) for i, kk in enumerate(urut)]
    s["fx"] = W / 2


async def suara_semua(baris):
    if edge_tts is None:
        raise RuntimeError("Pasang edge-tts untuk renderer lama, atau gunakan Animation Studio untuk TTS lokal.")
    sem = asyncio.Semaphore(4)

    async def satu(l):
        v = SUARA.get(l["k"], DEF)
        async with sem:
            try:
                await edge_tts.Communicate(l["t"], v[0], rate=v[1], pitch=v[2]).save(l["f"])
            except Exception:
                await edge_tts.Communicate(l["t"], ARDI, rate=v[1], pitch="+30Hz" if v[0] == GADIS else v[2]).save(l["f"])

    await asyncio.gather(*[satu(l) for l in baris])


def durasi(p):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", p],
                       capture_output=True, text=True)
    return float(r.stdout.strip())


def envelope(p):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", p, "-f", "s16le", "-ac", "1", "-ar", "8000", "-"],
                         capture_output=True).stdout
    s = array.array("h")
    s.frombytes(raw[:len(raw) // 2 * 2])
    n = 8000 // FPS
    out = []
    for i in range(0, len(s), n):
        w = s[i:i + n]
        out.append(math.sqrt(sum(v * v for v in w) / max(1, len(w))))
    m = max(out) if out else 1
    return [min(1.0, (v / (m or 1)) * 1.4) for v in out]


# ---------- gambar frame ----------
def frame(s, t, bgs):
    base = bgs[(s["latar"], s["waktu"])].copy()
    d = ImageDraw.Draw(base, "RGBA")
    if s["latar"] == "gudang":
        for r, al in ((150, 25), (100, 45), (60, 70)):
            d.ellipse(I(630 - r, 450 - r * .8, 630 + r, 450 + r * .8), fill=(255, 200, 110, int(al * (.7 + .3 * math.sin(t * 3)))))
    ln = next((l for l in s["lines"] if l["t0"] <= t < l["t0"] + l["dur"]), None)
    sp = ln["k"] if ln else None
    emo_sp = ln["emo"] if ln else "biasa"
    a = 0.0
    if ln:
        idx = int((t - ln["t0"]) * FPS)
        a = ln["env"][idx] if idx < len(ln["env"]) else 0.0
    spx = next((x for kk, sp_, x, k in s["tokoh"] if kk == sp), None)
    for i, (kk, spec, x, k) in enumerate(s["tokoh"]):
        bic = kk == sp
        emo = emo_sp if bic else (REAKSI.get(emo_sp, "biasa") if (ln and spx is not None) else "biasa")
        tt = t + i * .7
        st = {"t": tt, "emo": emo, "a": a if bic else 0.0, "bicara": bic, "kedip": (tt % 3.4) < .12,
              "look": 0 if spx is None or bic else (1 if spx > x else -1)}
        (bubu if spec.get("bulat") else manusia)(d, spec, x, FLOORY, k, st)
    tgt = spx if spx is not None else W / 2
    s["fx"] += (tgt - s["fx"]) * .08
    dur = max(.1, s["t1"] - s["t0"])
    z = 1 + .05 * min(1, (t - s["t0"]) / dur)
    cw, ch = W / z, H / z
    cx = max(cw / 2, min(W - cw / 2, s["fx"]))
    cyy = max(ch / 2, min(H - ch / 2, H / 2 + 20))
    img = base.crop(I(cx - cw / 2, cyy - ch / 2, cx + cw / 2, cyy + ch / 2)).resize((W, H), Image.BILINEAR)
    if ln:
        d2 = ImageDraw.Draw(img)
        f = font(40)
        baris = bungkus(d2, ln["t"], f, W - 260)
        y = H - 46 - (len(baris) - 1) * 50
        if ln["k"] != "narator":
            d2.text((W // 2, y - 54), ln["nama"], font=font(28), fill=WARNA.get(ln["k"], "#ffffff"), stroke_width=5, stroke_fill="#0d0d12", anchor="mm")
        for j, b in enumerate(baris):
            d2.text((W // 2, y + j * 50), b, font=f, fill="#ffe9a8" if ln["k"] == "narator" else "#ffffff", stroke_width=6, stroke_fill="#0d0d12", anchor="mm")
    al = min(1.0, (t - s["t0"]) / .3, (s["t1"] - t) / .3)
    if al < 1:
        img = Image.blend(Image.new("RGB", (W, H), "#000000"), img, max(0.0, al))
    return img


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    path = args[0] if args else "output/cerita-tes/part1.txt"
    cepat = "--cepat" in sys.argv
    scenes = baca(path)
    if cepat:
        scenes = scenes[:2]
    folder = os.path.dirname(path) or "."
    tmp = os.path.join(folder, "tmp-animasi")
    os.makedirs(tmp, exist_ok=True)
    baris = [l for s in scenes for l in s["lines"]]
    for i, l in enumerate(baris):
        l["f"] = os.path.abspath(os.path.join(tmp, f"v{i}.mp3"))
    print(f"{len(scenes)} adegan, {len(baris)} dialog. Membuat suara...")
    asyncio.run(suara_semua(baris))
    for l in baris:
        l["dur"] = durasi(l["f"])
        l["env"] = envelope(l["f"])
    t = 0.0
    for s in scenes:
        s["t0"] = t
        t += .5
        for l in s["lines"]:
            l["t0"] = t
            t += l["dur"] + .28
        s["t1"] = t + .4
        t = s["t1"]
        siapkan(s)
    total = t
    print(f"Durasi video: {total:.0f} detik. Menggambar frame...")
    bgs = {(s["latar"], s["waktu"]): None for s in scenes}
    for kk in bgs:
        bgs[kk] = buat_bg(*kk)
    n = int(total * FPS) + 1
    si = 0
    for k in range(n):
        tk = k / FPS
        while si < len(scenes) - 1 and tk >= scenes[si]["t1"]:
            si += 1
        frame(scenes[si], tk, bgs).save(os.path.join(tmp, f"f{k:05d}.jpg"), "JPEG", quality=88)
        if k % 100 == 0:
            print(f"  frame {k}/{n}")
    mix = os.path.join(tmp, "mix.m4a")
    cmd = ["ffmpeg", "-y"]
    for l in baris:
        cmd += ["-i", l["f"]]
    fc = ";".join(f"[{i}:a]adelay={int(l['t0'] * 1000)}:all=1[a{i}]" for i, l in enumerate(baris))
    fc += ";" + "".join(f"[a{i}]" for i in range(len(baris))) + f"amix=inputs={len(baris)}:normalize=0:duration=longest[out]"
    r = subprocess.run(cmd + ["-filter_complex", fc, "-map", "[out]", "-c:a", "aac", "-b:a", "160k", mix], capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError("Gagal menggabung suara: " + r.stderr[-400:])
    out = os.path.splitext(path)[0] + ".mp4"
    r = subprocess.run(["ffmpeg", "-y", "-framerate", str(FPS), "-i", os.path.join(tmp, "f%05d.jpg"), "-i", mix,
                        "-vf", "fps=24,format=yuv420p", "-c:v", "libx264", "-preset", "veryfast", "-crf", "23",
                        "-c:a", "copy", "-movflags", "+faststart", out], capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError("ffmpeg gagal: " + r.stderr[-400:])
    shutil.rmtree(tmp, ignore_errors=True)
    print("Selesai:", out)


if __name__ == "__main__":
    main()