import os
import re
import sys
import json
import time
import requests

URL = os.getenv("OLLAMA_URL", "http://localhost:11434")
MODEL = os.getenv("MODEL", "gemma3:4b")
SISTEM = ("Kamu penulis serial animasi 2D berbahasa Indonesia: cerita hangat, lucu, dengan konflik jelas "
          "dan akhir bagian yang bikin penasaran. Tulis sesuai format yang diminta, tanpa kalimat pembuka atau penutup.")


def tanya(perintah, maks=700, suhu=0.8):
    r = requests.post(URL + "/api/chat", json={
        "model": MODEL, "stream": False, "keep_alive": "30m",
        "options": {"temperature": suhu, "num_predict": maks, "num_ctx": 4096},
        "messages": [{"role": "system", "content": SISTEM}, {"role": "user", "content": perintah}]}, timeout=900)
    r.raise_for_status()
    return r.json()["message"]["content"].strip()


def bible(premis, jenis="series", bagian=3):
    return tanya(f"""Premis: {premis}
Jenis: {jenis} animasi pendek, {bagian} bagian (Part 1 sampai Part {bagian}), tiap bagian sekitar 1-2 menit.
Format wajib:
JUDUL: ...
LOGLINE: satu kalimat
TOKOH:
- NAMA | peran | sifat | penampilan (rambut, baju)
(3 sampai 4 tokoh)
PART:
1. judul bagian | ringkasan satu kalimat | cliffhanger
(lanjut sampai {bagian})""", maks=600)


def naskah(bib, nomor):
    return tanya(f"""Bible cerita:
{bib}

Tulis naskah PART {nomor}. 6 sampai 8 adegan. Tiap adegan 2 sampai 4 dialog pendek (maksimal 14 kata). Format wajib:
ADEGAN 1 | LATAR: kamar/jalan/sekolah/kantor/taman/dapur | WAKTU: pagi/siang/sore/malam
NARATOR: kalimat
NAMA (emosi): dialog
Emosi pilih salah satu: senang, sedih, kaget, marah, bingung, biasa.
Akhiri dengan adegan yang bikin penasaran untuk part berikutnya.""", maks=800)


def urai(teks):
    adegan, cur = [], None
    for b in teks.splitlines():
        b = b.strip().strip("*#").strip()
        m = re.match(r"ADEGAN\s*(\d+)\s*\|\s*LATAR:\s*([^|]+)\|\s*WAKTU:\s*(.+)", b, re.I)
        if m:
            cur = {"no": int(m.group(1)), "latar": m.group(2).strip().lower(),
                   "waktu": m.group(3).strip().lower(), "dialog": []}
            adegan.append(cur)
            continue
        m = re.match(r"([A-Za-z][A-Za-z ]{1,20}?)\s*(?:\(([^)]*)\))?\s*:\s*(.+)", b)
        if m and cur is not None:
            cur["dialog"].append({"tokoh": m.group(1).strip().title(),
                                  "emosi": (m.group(2) or "biasa").strip().lower(), "teks": m.group(3).strip()})
    return adegan


if __name__ == "__main__":
    premis = " ".join(sys.argv[1:]) or "Seorang pemilik warung kopi menemukan pintu rahasia di gudangnya"
    t0 = time.time()
    bib = bible(premis)
    print(bib, f"\n\n[bible: {time.time() - t0:.0f} dtk]\n")
    t1 = time.time()
    nas = naskah(bib, 1)
    print(nas, f"\n\n[naskah part 1: {time.time() - t1:.0f} dtk]")
    ad = urai(nas)
    print(f"\nTerbaca {len(ad)} adegan, {sum(len(a['dialog']) for a in ad)} dialog.")
    d = "output/cerita-tes"
    os.makedirs(d, exist_ok=True)
    open(d + "/bible.txt", "w", encoding="utf-8").write(bib)
    open(d + "/part1.txt", "w", encoding="utf-8").write(nas)
    json.dump(ad, open(d + "/part1.json", "w", encoding="utf-8"), ensure_ascii=False, indent=2)