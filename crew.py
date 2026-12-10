import os
import re
import time
import threading
import requests

URL = os.getenv("OLLAMA_URL", "http://localhost:11434")
MODEL = os.getenv("MODEL", "gemma3:4b")
EDITOR_AI = os.getenv("EDITOR_AI", "0") == "1"
CALLBACK = {"fn": None}

ATURAN = ("Bahasa Indonesia santai. Jangan mengarang fakta, angka, atau sumber. "
          "Jangan tulis pengalaman pribadi. Jangan janjikan viral atau hasil instan.")
KATA = ["pasti", "dijamin", "viral", "100%", "instan", "kaya raya", "aku sudah coba",
        "saya sudah coba", "aku coba", "saya coba", "aku mencoba", "saya mencoba"]


class Hasil:
    def __init__(self, agent, raw):
        self.agent = agent
        self.raw = raw


def lapor(agent, raw, t0=None):
    dtk = f"({time.time() - t0:.0f} dtk) " if t0 else ""
    if CALLBACK["fn"]:
        CALLBACK["fn"](Hasil(agent, dtk + raw))


def tanya(sistem, perintah, maks=300, suhu=0.6):
    try:
        r = requests.post(
            URL + "/api/chat",
            json={
                "model": MODEL, "stream": False, "keep_alive": "30m",
                "options": {"temperature": suhu, "num_predict": maks, "num_ctx": 2048},
                "messages": [
                    {"role": "system", "content": sistem + " " + ATURAN},
                    {"role": "user", "content": perintah},
                ],
            },
            timeout=900,
        )
        r.raise_for_status()
    except requests.exceptions.ConnectionError:
        raise RuntimeError("Ollama tidak jalan. Jalankan: ollama serve")
    return r.json()["message"]["content"].strip()


def _panaskan():
    try:
        tanya("Jawab singkat.", "Halo", maks=1)
    except Exception:
        pass


threading.Thread(target=_panaskan, daemon=True).start()


def jalankan_crew_topik(niche, data_tren):
    lapor("Peneliti Tren", "Data tren dari web dan RSS terkumpul.")
    t0 = time.time()
    hasil = tanya(
        "Kamu Manajer Studio konten edukasi AI untuk kreator pemula.",
        f"""Niche: {niche}

DATA TREN:
{data_tren[:1500]}

Buat TEPAT 5 ide topik video 30-60 detik berdasarkan data di atas. Format wajib, tanpa kalimat lain:
1. Judul singkat
   Alasan: satu kalimat pendek
Lanjutkan sampai nomor 5.""",
        maks=230,
    )
    lapor("Manajer Studio", hasil, t0)
    return hasil


def jalankan_crew_naskah(niche, topik, data_fakta):
    lapor("Peneliti Fakta", "Fakta dan sumber dari web terkumpul.")
    t0 = time.time()
    draf = tanya(
        "Kamu Penulis Naskah storytelling edukatif: hangat, penasaran, tidak menggurui.",
        f"""Topik: {topik}

DATA:
{data_fakta[:1400]}

Tulis naskah video 30-60 detik. Pakai HANYA fakta dari DATA. Format persis:
## Judul kerja
(judul)
## Hook
(satu kalimat pembuka)
## Naskah narasi
(6 sampai 7 kalimat, tiap kalimat maksimal 14 kata, satu kalimat per baris)
## Caption
(satu kalimat + 2 hashtag)
## Ajakan bertindak
(satu kalimat)""",
        maks=380,
    )
    lapor("Penulis Naskah", draf, t0)

    t1 = time.time()
    if EDITOR_AI:
        draf = tanya(
            "Kamu Editor Kualitas yang ketat.",
            f"DATA:\n{data_fakta[:1000]}\n\nNASKAH:\n{draf}\n\nHapus klaim yang tidak ada di DATA dan klaim berlebihan. "
            "Pertahankan format ## yang sama. Keluarkan hanya naskah final.",
            maks=380, suhu=0.3,
        )
    low = draf.lower()
    temuan = [k for k in KATA if re.search(r"(?<!\w)" + re.escape(k) + r"(?!\w)", low)]
    lapor("Editor Kualitas", f"Pemeriksaan selesai, {len(temuan)} kata berisiko.", t1)

    urls = []
    for u in re.findall(r"https?://[^\s|)]+", data_fakta):
        if u not in urls:
            urls.append(u)
    sumber = "\n".join("- " + u for u in urls[:4]) or "- (tidak ada sumber web yang terbaca)"
    peringatan = ("- [ ] PERLU DICEK, kata berisiko: " + ", ".join(temuan) + "\n") if temuan else ""
    return (
        draf
        + "\n\n## Arahan visual\nStoryboard disusun otomatis dari narasi di Studio Video."
        + "\n\n## Sumber atau hal yang perlu diverifikasi\n" + sumber
        + "\n\n## CHECKLIST CEK SEBELUM UPLOAD\n" + peringatan
        + "- [ ] Fakta cocok dengan sumber\n- [ ] Tidak ada klaim berlebihan\n"
        + "- [ ] Tidak ada pengalaman pribadi yang dikarang\n"
        + "- [ ] Lisensi suara dan aset aman untuk komersial\n- [ ] Nama brand dan akun sudah dicek"
    )

def animation_json(role, prompt):
    """Animation-agent extension; same local model and transport, independent of legacy CALLBACK.

    Structured output and longer context are used only for animation tasks. Existing
    content agent methods and global state remain unchanged.
    """
    import json
    r = requests.post(URL + '/api/chat', json={
        'model': MODEL, 'stream': False, 'keep_alive': '30m', 'format': 'json',
        'options': {'temperature': .45, 'num_predict': 2500, 'num_ctx': 8192},
        'messages': [{'role': 'system', 'content': f'Kamu {role} serial animasi Indonesia. Keluarkan hanya JSON valid.'},
                     {'role': 'user', 'content': prompt}]}, timeout=(5, 900))
    r.raise_for_status()
    return json.loads(r.json()['message']['content'])
