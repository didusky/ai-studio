import os
from crewai import Agent, Task, Crew, Process, LLM

llm = LLM(
    model="ollama/" + os.getenv("MODEL", "gemma3:4b"),
    base_url=os.getenv("OLLAMA_URL", "http://localhost:11434"),
    temperature=0.6,
    timeout=900,
)

CALLBACK = {'fn': None}


def _cb(output):
    if CALLBACK['fn']:
        CALLBACK['fn'](output)


ATURAN = (
    "Jawab dalam Bahasa Indonesia santai. Jangan mengarang fakta, angka, kutipan, "
    "atau sumber. Jangan menulis pengalaman pribadi seolah-olah nyata. "
    "Jangan menjanjikan viral, kaya, atau hasil instan."
)


def agen(role, goal, backstory):
    return Agent(
        role=role, goal=goal, backstory=backstory + " " + ATURAN,
        llm=llm, allow_delegation=False, verbose=True,
    )


def jalankan_crew_topik(niche, data_tren):
    peneliti = agen(
        "Peneliti Tren",
        "Merangkum tren dan ide yang muncul dari data pencarian.",
        "Kamu peneliti yang hanya memakai data yang diberikan.",
    )
    manajer = agen(
        "Manajer Studio",
        "Memilih 5 topik video terbaik untuk kreator pemula berbudget minim.",
        "Kamu manajer studio konten edukasi AI yang realistis.",
    )
    t1 = Task(
        description=(
            f"Niche channel: {niche}\n\nDATA TREN:\n{data_tren}\n\n"
            "Rangkum 8 poin tren atau ide yang muncul dari data di atas. "
            "Hanya pakai informasi dari data. Tandai poin yang belum jelas."
        ),
        expected_output="Daftar 8 poin tren singkat.",
        agent=peneliti,
    )
    t2 = Task(
        description=(
            "Dari ringkasan tren, buat TEPAT 5 rekomendasi topik video vertikal 30-60 detik. "
            "Format wajib, satu topik per blok:\n"
            "1. Judul topik\n   - Pesan utama: ...\n   - Kenapa menarik: ...\n   - Risiko/yang perlu diverifikasi: ...\n"
            "Nomori 1 sampai 5."
        ),
        expected_output="5 topik bernomor dengan pesan utama, alasan, dan risiko.",
        agent=manajer,
    )
    crew = Crew(agents=[peneliti, manajer], tasks=[t1, t2],
                process=Process.sequential, verbose=True, task_callback=_cb)
    return str(crew.kickoff())


def jalankan_crew_naskah(niche, topik, data_fakta):
    peneliti = agen(
        "Peneliti Fakta",
        "Mengumpulkan fakta dan sumber untuk satu topik dari data yang diberikan.",
        "Kamu peneliti teliti yang mencatat sumber dan menandai klaim yang belum pasti.",
    )
    penulis = agen(
        "Penulis Naskah",
        "Menulis naskah video pendek yang enak dibacakan narator laki-laki.",
        "Kamu penulis storytelling edukatif: hangat, penasaran, membumi, tidak menggurui.",
    )
    editor = agen(
        "Editor Kualitas",
        "Memeriksa akurasi, alur, dan klaim berlebihan, lalu memberi versi final.",
        "Kamu editor ketat yang mencoret apa pun yang tidak didukung catatan riset.",
    )
    t1 = Task(
        description=(
            f"Topik: {topik}\nNiche: {niche}\n\nDATA PENCARIAN:\n{data_fakta}\n\n"
            "Tulis catatan riset: 5-7 fakta kunci + sumber (judul/URL dari data). "
            "Bagian terpisah: 'Perlu diverifikasi' untuk klaim yang belum pasti."
        ),
        expected_output="Catatan riset berisi fakta, sumber, dan daftar perlu diverifikasi.",
        agent=peneliti,
    )
    t2 = Task(
        description=(
            "Tulis naskah video vertikal 30-60 detik (sekitar 90-140 kata narasi) dengan format:\n"
            "- Judul kerja\n- Tujuan dan audiens\n- Durasi sasaran\n- Hook\n"
            "- Naskah narasi (kalimat pendek, enak diucapkan)\n- Arahan visual per bagian\n"
            "- Teks layar\n- Caption\n- Ajakan bertindak\n- Sumber atau hal yang perlu diverifikasi\n"
            "Alur: hook, rasa penasaran, satu gagasan/langkah praktis, penutup. "
            "Pakai gaya penjelasan/eksplorasi. DILARANG menulis 'aku sudah coba' atau pengalaman pribadi. "
            "Hanya pakai fakta dari catatan riset."
        ),
        expected_output="Naskah lengkap sesuai format.",
        agent=penulis,
    )
    t3 = Task(
        description=(
            "Periksa naskah terhadap catatan riset. Coret klaim tanpa dukungan, klaim berlebihan, "
            "dan pengalaman pribadi palsu. Keluarkan: (1) NASKAH FINAL dengan format yang sama, "
            "(2) CHECKLIST CEK SEBELUM UPLOAD berisi kotak centang: fakta cocok dengan sumber, "
            "tidak ada klaim berlebihan, lisensi suara/aset aman untuk komersial, "
            "nama brand/akun sudah dicek."
        ),
        expected_output="Naskah final dan checklist cek sebelum upload.",
        agent=editor,
    )
    crew = Crew(agents=[peneliti, penulis, editor], tasks=[t1, t2, t3],
                process=Process.sequential, verbose=True, task_callback=_cb)
    return str(crew.kickoff())
