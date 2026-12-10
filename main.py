import os
import re
import datetime

os.environ["OTEL_SDK_DISABLED"] = "true"
os.environ["CREWAI_TRACING_ENABLED"] = "false"

from dotenv import load_dotenv
load_dotenv()

from tools import kumpulkan_tren, kumpulkan_fakta

NICHE = os.getenv("NICHE", "belajar AI untuk pemula Indonesia")


def simpan(path, isi):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(isi)


def parse_topik(teks):
    hasil = {}
    for baris in teks.splitlines():
        m = re.match(r"^\s*\**\s*(\d+)[\.\)]\s*(.+)$", baris)
        if m:
            hasil[int(m.group(1))] = m.group(2).replace("*", "").strip()
    return hasil


def main():
    from crew_lama import jalankan_crew_topik, jalankan_crew_naskah
    tgl = datetime.datetime.now().strftime("%Y%m%d-%H%M")
    print(f"\n=== Niche: {NICHE} ===")
    print("\n[1/2] Mengumpulkan tren...")
    tren = kumpulkan_tren(NICHE)
    rekomendasi = jalankan_crew_topik(NICHE, tren)
    simpan(f"output/{tgl}/1-rekomendasi-topik.md", rekomendasi)

    print("\n" + "=" * 60)
    print("REKOMENDASI TOPIK:\n")
    print(rekomendasi)
    print("=" * 60)

    daftar = parse_topik(rekomendasi)
    pilih = input("\nPilih nomor topik (atau ketik topikmu sendiri): ").strip()
    if pilih.isdigit() and int(pilih) in daftar:
        topik = daftar[int(pilih)]
    else:
        topik = pilih
    print(f"\nTopik dipilih: {topik}")

    print("\n[2/2] Riset fakta, menulis, dan mengedit...")
    fakta = kumpulkan_fakta(topik)
    naskah = jalankan_crew_naskah(NICHE, topik, fakta)

    slug = re.sub(r"[^a-z0-9]+", "-", topik.lower()).strip("-")[:40]
    path = f"output/{tgl}/2-naskah-{slug}.md"
    simpan(path, f"# {topik}\n\n{naskah}\n")
    print("\n" + "=" * 60)
    print(naskah)
    print("=" * 60)
    print(f"\nTersimpan di: {path}")


if __name__ == "__main__":
    main()
