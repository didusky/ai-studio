import os
import re
import math
import asyncio
import shutil
import subprocess

try:
    import edge_tts
except ImportError:
    edge_tts = None
from PIL import Image, ImageDraw, ImageFont, ImageFilter

VOICE = os.getenv("TTS_VOICE", "id-ID-ArdiNeural")
W, H, FPS = 720, 1280, 10
PALET = [("#3a1b7a", "#a02fa0"), ("#5a1b7a", "#c0307a"), ("#7a2a2a", "#c0603a"),
         ("#4a4a12", "#8a9a2a"), ("#0f3b3a", "#1fa37a"), ("#1b1f4a", "#5b3fd6")]
BAJU = ["#ffd166", "#4da3ff", "#3ddc97", "#c58bff", "#ff6b8b"]
FONTS = ["/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
         "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"]
LW, LH, OX0, OY0 = 560, 780, 80, 180
_BG = {}


def font(size):
    for p in FONTS:
        if os.path.exists(p):
            return ImageFont.truetype(p, max(1, int(size)))
    return ImageFont.load_default(size=max(1, int(size)))


def rgb(h):
    return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))


def latar(idx):
    if idx not in _BG:
        a, b = PALET[idx]
        ca, cb = rgb(a), rgb(b)
        img = Image.new("RGB", (W, H), a)
        d = ImageDraw.Draw(img)
        for y in range(H):
            t = y / H
            d.line([(0, y), (W, y)], fill=tuple(int(ca[k] + (cb[k] - ca[k]) * t) for k in range(3)))
        _BG[idx] = img
    return _BG[idx].copy()


def pecah(teks):
    teks = re.sub(r"\s+", " ", teks).strip()
    return [k.strip() for k in re.split(r"(?<=[.!?])\s+", teks) if len(k.strip()) > 1]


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


def _f(d, *kunci):
    if isinstance(d, dict):
        for k in kunci:
            for kk in d:
                if k in str(kk).lower() and d[kk] not in (None, ""):
                    return str(d[kk])
    return ""


def siapkan(narasi, adegan):
    out = []
    if isinstance(adegan, (list, tuple)):
        for a in adegan:
            if isinstance(a, str):
                t, c, v = a, "Kreator", ""
            else:
                t = _f(a, "teks", "text", "kalimat", "narasi")
                c = _f(a, "karakter", "char", "tokoh") or "Kreator"
                v = _f(a, "visual", "arahan", "gambar")
            t = re.sub(r"[“”\"]", "", t).strip()
            if t:
                out.append({"t": t, "c": c, "v": v})
    if not out:
        out = [{"t": k, "c": "Kreator", "v": ""} for k in pecah(narasi)]
    return out


def oval(d, cx, cy, rx, ry, fill):
    d.ellipse([int(cx - rx), int(cy - ry), int(cx + rx), int(cy + ry)], fill=fill)


def kotak(d, x0, y0, x1, y1, r, fill):
    d.rounded_rectangle([int(x0), int(y0), int(x1), int(y1)], int(r), fill=fill)


def bintang(d, cx, cy, r):
    p = [(cx, cy - r), (cx + r * .2, cy - r * .2), (cx + r, cy), (cx + r * .2, cy + r * .2),
         (cx, cy + r), (cx - r * .2, cy + r * .2), (cx - r, cy), (cx - r * .2, cy - r * .2)]
    d.polygon(p, fill="#ffffff")


def jenis_ikon(teks, i, n):
    t = teks.lower()
    if n > 1 and i == n - 1:
        return "hati"
    for j, ks in (("gambar", ("gambar", "foto", "image", "ilustrasi")),
                  ("video", ("video", "animasi", "film")),
                  ("teks", ("teks", "tulis", "naskah", "artikel")),
                  ("gratis", ("gratis", "free")),
                  ("ai", ("ai", "kecerdasan", "model", "prompt"))):
        if any(re.search(r"\b" + k + r"\b", t) for k in ks):
            return j
    return "bintang"


def ikon(d, jenis, cx, cy, r, t):
    r = r + math.sin(t * 4) * 5
    gelap = "#2b1b4a"
    if jenis == "gambar":
        kotak(d, cx - r, cy - r * .8, cx + r, cy + r * .8, r * .2, "#ffffff")
        oval(d, cx - r * .4, cy - r * .3, r * .16, r * .16, "#ffb84d")
        d.polygon([(cx - r * .8, cy + r * .6), (cx - r * .1, cy - r * .1), (cx + r * .3, cy + r * .35),
                   (cx + r * .55, cy + r * .1), (cx + r * .85, cy + r * .6)], fill="#3ddc97")
    elif jenis == "video":
        kotak(d, cx - r, cy - r * .7, cx + r, cy + r * .7, r * .2, "#ffffff")
        d.polygon([(cx - r * .25, cy - r * .4), (cx - r * .25, cy + r * .4), (cx + r * .45, cy)], fill=gelap)
    elif jenis == "teks":
        kotak(d, cx - r * .65, cy - r, cx + r * .65, cy + r, r * .15, "#ffffff")
        for k in range(4):
            kotak(d, cx - r * .4, cy - r * .6 + k * r * .4, cx + r * .4, cy - r * .5 + k * r * .4, r * .04, gelap)
    elif jenis == "gratis":
        kotak(d, cx - r * 1.1, cy - r * .5, cx + r * 1.1, cy + r * .5, r * .5, "#ffd166")
        d.text((cx, cy), "GRATIS", font=font(r * .5), fill=gelap, anchor="mm")
    elif jenis == "ai":
        for k in (-.5, 0, .5):
            d.line([(cx + k * r, cy - r), (cx + k * r, cy - r * 1.3)], fill="#ffffff", width=6)
            d.line([(cx + k * r, cy + r), (cx + k * r, cy + r * 1.3)], fill="#ffffff", width=6)
        kotak(d, cx - r, cy - r, cx + r, cy + r, r * .2, "#ffffff")
        d.text((cx, cy), "AI", font=font(r * .8), fill=gelap, anchor="mm")
    elif jenis == "hati":
        oval(d, cx - r * .4, cy - r * .2, r * .45, r * .45, "#ff6b8b")
        oval(d, cx + r * .4, cy - r * .2, r * .45, r * .45, "#ff6b8b")
        d.polygon([(cx - r * .82, cy), (cx + r * .82, cy), (cx, cy + r * .95)], fill="#ff6b8b")
    else:
        bintang(d, cx, cy, r)


def tokoh(d, cx, y, s, nama, t, bicara):
    kedip = int(t * 10) % 32 == 0
    if "robot" in nama.lower():
        d.line([(cx, y - 90 * s), (cx, y - 120 * s)], fill="#cfd3ff", width=int(8 * s))
        oval(d, cx, y - 128 * s, 12 * s, 12 * s, "#ff6b8b")
        kotak(d, cx - 75 * s, y + 95 * s, cx + 75 * s, y + 330 * s, 24 * s, "#8ea0ff")
        oval(d, cx, y + 200 * s, 22 * s, 22 * s, "#ff6b8b")
        kotak(d, cx - 90 * s, y - 80 * s, cx + 90 * s, y + 80 * s, 28 * s, "#5b6bdc")
        for ex in (-38, 38):
            oval(d, cx + ex * s, y - 10 * s, 20 * s, (4 if kedip else 20) * s, "#ffffff")
            oval(d, cx + ex * s, y - 10 * s, 9 * s, (3 if kedip else 9) * s, "#111111")
        if bicara:
            kotak(d, cx - 26 * s, y + 30 * s, cx + 26 * s, y + 52 * s, 8 * s, "#111111")
        else:
            kotak(d, cx - 26 * s, y + 38 * s, cx + 26 * s, y + 44 * s, 3 * s, "#111111")
    else:
        baju = BAJU[0] if nama.lower() == "kreator" else BAJU[sum(map(ord, nama)) % len(BAJU)]
        kotak(d, cx - 70 * s, y + 85 * s, cx + 70 * s, y + 330 * s, 30 * s, baju)
        angkat = math.sin(t * 6) * 18 * s if bicara else 0
        d.line([(cx - 62 * s, y + 130 * s), (cx - 105 * s, y + 230 * s)], fill="#f2c9a0", width=int(22 * s))
        d.line([(cx + 62 * s, y + 130 * s), (cx + 105 * s, y + 215 * s - angkat)], fill="#f2c9a0", width=int(22 * s))
        oval(d, cx, y, 80 * s, 80 * s, "#f2c9a0")
        d.pieslice([int(cx - 84 * s), int(y - 86 * s), int(cx + 84 * s), int(y + 60 * s)], 180, 360, fill="#2b1b1b")
        for ex in (-28, 28):
            oval(d, cx + ex * s, y - 2 * s, 8 * s, (2 if kedip else 8) * s, "#222222")
        if bicara:
            oval(d, cx, y + 38 * s, 16 * s, 11 * s, "#7a2b2b")
        else:
            d.line([(cx - 14 * s, y + 38 * s), (cx + 14 * s, y + 38 * s)], fill="#7a2b2b", width=int(5 * s))


def stiker(img, nama, cx, y, s, t, bicara):
    lay = Image.new("RGBA", (LW, LH), (0, 0, 0, 0))
    tokoh(ImageDraw.Draw(lay), cx - OX0, y - OY0, s, nama, t, bicara)
    a = lay.getchannel("A").filter(ImageFilter.MaxFilter(9))
    ol = Image.new("RGBA", (LW, LH), (13, 13, 18, 255))
    ol.putalpha(a)
    img.paste(ol, (OX0, OY0), ol)
    img.paste(lay, (OX0, OY0), lay)


def statis(i, n):
    img = latar(i % len(PALET))
    d = ImageDraw.Draw(img)
    kotak(d, 60, 1236, W - 60, 1244, 4, "#4b4f86")
    kotak(d, 60, 1236, 60 + (W - 120) * (i + 1) / n, 1244, 4, "#ffffff")
    return img


def potong(teks, dur):
    kata = teks.split()
    out, cur = [], []
    for k in kata:
        cur.append(k)
        if len(" ".join(cur)) >= 12 or k[-1] in ".,!?":
            out.append(" ".join(cur))
            cur = []
    if cur:
        out.append(" ".join(cur))
    tot = sum(len(x) for x in out) or 1
    t, res = 0.0, []
    for x in out:
        d = max(0.2, dur * len(x) / tot)
        res.append((t, t + d, x))
        t += d
    return res


def kapt(teks):
    lay = Image.new("RGBA", (W, 260), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    for size in (96, 84, 72, 62, 54):
        f = font(size)
        baris = bungkus(d, teks, f, W - 100)
        if len(baris) <= 2:
            break
    y0 = 130 - (len(baris) - 1) * size * 0.58
    for j, b in enumerate(baris):
        d.text((W // 2, y0 + j * size * 1.18), b, font=f, fill="#ffffff",
               stroke_width=9, stroke_fill="#0d0d12", anchor="mm")
    return lay


def render(st, kp, nama, vis, jenis, t, tl, bicara, i):
    img = st.copy()
    d = ImageDraw.Draw(img)
    for k in range(8):
        x = (k * 97 + i * 53) % W
        y = 120 + (k * 151 - t * (20 + k % 3 * 12)) % 760
        oval(d, x, y, 3 + k % 3 * 2, 3 + k % 3 * 2, "#ffffff")
    e = min(1.0, tl / 0.3)
    pop = 0.75 + 0.25 * (1 - (1 - e) ** 3)
    ikon(d, jenis, W / 2, 205, 62 * pop, t)
    dekat = "close" in vis.lower() or i == 0
    stiker(img, nama, W / 2, (410 if dekat else 430) + math.sin(t * 5) * 7,
           (1.5 if dekat else 1.35) * pop, t, bicara)
    img.paste(kp, (0, 900), kp)
    return img


async def _tts(teks, path):
    if edge_tts is None:
        raise RuntimeError("Pasang edge-tts untuk produksi konten lama.")
    await edge_tts.Communicate(teks, VOICE).save(path)


async def _semua(kal, tmp):
    sem = asyncio.Semaphore(4)

    async def satu(i, k):
        p = os.path.abspath(os.path.join(tmp, f"a{i}.mp3"))
        async with sem:
            await _tts(k, p)
        return p

    return await asyncio.gather(*[satu(i, k) for i, k in enumerate(kal)])


def durasi(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path],
                       capture_output=True, text=True)
    return float(r.stdout.strip())


def buat_video(narasi, folder, lapor=None, adegan=None, **kw):
    def say(tahap, msg):
        if callable(lapor):
            try:
                lapor(tahap, msg)
            except Exception:
                pass

    sc = siapkan(narasi, adegan)
    if not sc:
        raise ValueError("Narasi kosong")
    os.makedirs(folder, exist_ok=True)
    tmp = os.path.join(folder, "tmp")
    os.makedirs(tmp, exist_ok=True)

    say("voice", f"Membuat suara untuk {len(sc)} adegan...")
    aud = list(asyncio.run(_semua([s["t"] for s in sc], tmp)))
    n = len(sc)
    durs = [durasi(p) + (0.6 if i == n - 1 else 0) for i, p in enumerate(aud)]

    say("video", "Menggambar karakter dan merakit video...")
    frame, cum = 0, 0.0
    for i, s in enumerate(sc):
        ekor = 0.6 if i == n - 1 else 0
        st, jenis = statis(i, n), jenis_ikon(s["t"], i, n)
        cl = [(a, b, kapt(x)) for a, b, x in potong(s["t"], durs[i] - ekor)]
        bicara_sampai = cum + durs[i] - ekor
        for k in range(round(cum * FPS), round((cum + durs[i]) * FPS)):
            t = k / FPS
            tl = t - cum
            kp = next((L for a, b, L in cl if a <= tl < b), cl[-1][2])
            render(st, kp, s["c"], s["v"], jenis, t, tl, (k % 2 == 0) and t < bicara_sampai, i).save(
                os.path.join(tmp, f"f{frame:05d}.jpg"), "JPEG", quality=88)
            frame += 1
        cum += durs[i]

    la = os.path.join(tmp, "aud.txt")
    with open(la, "w") as f:
        for p in aud:
            f.write(f"file '{p}'\n")
    out = os.path.join(folder, "3-video.mp4")
    cmd = ["ffmpeg", "-y", "-framerate", str(FPS), "-i", os.path.join(tmp, "f%05d.jpg"),
           "-f", "concat", "-safe", "0", "-i", la,
           "-vf", "fps=24,format=yuv420p", "-c:v", "libx264", "-preset", "ultrafast", "-crf", "26",
           "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", out]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError("ffmpeg gagal: " + r.stderr[-400:])
    shutil.rmtree(tmp, ignore_errors=True)
    return out