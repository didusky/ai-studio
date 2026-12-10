import time
from concurrent.futures import ThreadPoolExecutor


RSS_TREN = [
    "https://news.google.com/rss/search?q=kecerdasan+buatan&hl=id&gl=ID&ceid=ID:id",
    "https://news.google.com/rss/search?q=alat+AI+gratis&hl=id&gl=ID&ceid=ID:id",
]
_CACHE = {}


def cari_web(query, max_hasil=4):
    try:
        from ddgs import DDGS
        with DDGS() as d:
            hasil = list(d.text(query, region="id-id", max_results=max_hasil))
    except Exception as e:
        return f"[gagal mencari '{query}': {e}]"
    baris = []
    for h in hasil:
        judul = h.get("title", "")
        isi = h.get("body", "")[:160]
        link = h.get("href", "")
        baris.append(f"- {judul} | {isi} | {link}")
    return "\n".join(baris) if baris else f"[tidak ada hasil untuk '{query}']"


def ambil_rss(url, max_item=5):
    try:
        import feedparser
        feed = feedparser.parse(url)
        item = [f"- {e.get('title', '')} | {e.get('link', '')}" for e in feed.entries[:max_item]]
        return "\n".join(item) if item else f"[RSS kosong: {url}]"
    except Exception as e:
        return f"[gagal baca RSS {url}: {e}]"


def _paralel(tugas):
    with ThreadPoolExecutor(max_workers=6) as ex:
        return list(ex.map(lambda t: t(), tugas))


def kumpulkan_tren(niche):
    kunci = ("tren", niche)
    if kunci in _CACHE and time.time() - _CACHE[kunci][0] < 1800:
        return _CACHE[kunci][1]
    queries = [niche, "alat AI gratis terbaru", "tren konten edukasi video pendek"]
    tugas = [(lambda q=q: f"## Pencarian web: {q}\n{cari_web(q)}") for q in queries]
    tugas += [(lambda u=u: f"## RSS: {u}\n{ambil_rss(u)}") for u in RSS_TREN]
    hasil = "\n\n".join(_paralel(tugas))[:2500]
    _CACHE[kunci] = (time.time(), hasil)
    return hasil


def kumpulkan_fakta(topik):
    queries = [topik, f"{topik} sumber resmi dokumentasi", f"{topik} kelebihan kekurangan"]
    tugas = [(lambda q=q: f"## Pencarian web: {q}\n{cari_web(q)}") for q in queries]
    return "\n\n".join(_paralel(tugas))[:2200]