import os
import re
import time
import shutil
import threading
import datetime
from typing import List, Optional

os.environ["OTEL_SDK_DISABLED"] = "true"
os.environ["CREWAI_TRACING_ENABLED"] = "false"

from dotenv import load_dotenv
load_dotenv()

from fastapi import FastAPI
from fastapi.responses import HTMLResponse, FileResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
import uvicorn

from tools import kumpulkan_tren, kumpulkan_fakta
import crew as C
from main import parse_topik, simpan
from produksi import buat_video
import db

NICHE = os.getenv("NICHE", "belajar AI untuk pemula Indonesia")
ROLE2ID = {
    "Peneliti Tren": "peneliti_tren", "Manajer Studio": "manajer",
    "Peneliti Fakta": "peneliti_fakta", "Penulis Naskah": "penulis",
    "Editor Kualitas": "editor",
}
SEQ_TOPIK = ["Peneliti Tren", "Manajer Studio"]
SEQ_NASKAH = ["Peneliti Fakta", "Penulis Naskah", "Editor Kualitas"]

STATE = {}
app = FastAPI()
app.mount("/static", StaticFiles(directory="static"), name="static")


def reset():
    st = {v: "idle" for v in ROLE2ID.values()}
    st.update(voice="idle", video="idle")
    STATE.clear()
    STATE.update(
        stage="idle", status=st, log=[], topics={}, rekomendasi="", topik="",
        naskah="", path="", error="", mulai=0, sedang=False, seq=[], tgl="",
        prod={"status": "idle", "msg": "", "path": ""},
        pid="", proyek="", adegan=[], narasi="",
    )


def sibuk():
    return bool(STATE["sedang"] or STATE["prod"]["status"] in ("voice", "video"))


def add_log(m, agen=""):
    STATE["log"].append({"t": datetime.datetime.now().strftime("%H:%M:%S"), "m": m})
    db.catat(STATE.get("pid"), agen, m)


def tulis(path, teks):
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(teks)


def on_task(output):
    role = str(getattr(output, "agent", "") or "").strip()
    aid = ROLE2ID.get(role)
    if not aid:
        return
    STATE["status"][aid] = "done"
    ringkas = (getattr(output, "raw", "") or "").replace("\n", " ")[:140]
    add_log(f"{role} selesai: {ringkas}...", role)
    seq = STATE["seq"]
    if role in seq:
        i = seq.index(role)
        if i < len(seq) - 1:
            STATE["status"][ROLE2ID[seq[i + 1]]] = "working"


def run_topik(pid):
    try:
        STATE.update(stage="tren", sedang=True, mulai=time.time())
        add_log("Mengumpulkan data tren dari web dan RSS...", "Sistem")
        tren = kumpulkan_tren(NICHE)
        db.ubah(pid, research_data={"tren": tren})  # data mentah tersimpan walau tahap berikutnya gagal
        STATE["seq"] = SEQ_TOPIK
        STATE["status"][ROLE2ID[SEQ_TOPIK[0]]] = "working"
        add_log("Tim riset mulai bekerja.", "Sistem")
        C.CALLBACK["fn"] = on_task
        hasil = C.jalankan_crew_topik(NICHE, tren)
        simpan(f"output/{STATE['tgl']}/1-rekomendasi-topik.md", hasil)
        topics = parse_topik(hasil)
        STATE.update(rekomendasi=hasil, topics=topics, stage="pilih", sedang=False)
        db.ubah(pid, research_data={"tren": tren, "rekomendasi": hasil, "topics": topics},
                status="menunggu_ide", approval_status="ide_menunggu")
        db.tambah_aset(pid, "rekomendasi", f"output/{STATE['tgl']}/1-rekomendasi-topik.md")
        add_log("Rekomendasi topik siap. Silakan pilih satu.", "Sistem")
    except Exception as e:
        STATE.update(stage="error", error=str(e), sedang=False)
        db.ubah(pid, status="error", error=str(e))
        add_log(f"ERROR: {e}", "Sistem")


def run_naskah(pid, topik):
    try:
        STATE.update(stage="naskah", sedang=True, mulai=time.time(), topik=topik, proyek=topik[:120])
        db.ubah(pid, selected_idea=topik, name=topik[:120], status="menulis",
                approval_status="ide_disetujui", error="")
        add_log(f"Topik dipilih: {topik}", "Pemilik")
        add_log("Mengumpulkan fakta dari web...", "Sistem")
        fakta = kumpulkan_fakta(topik)
        STATE["seq"] = SEQ_NASKAH
        STATE["status"][ROLE2ID[SEQ_NASKAH[0]]] = "working"
        C.CALLBACK["fn"] = on_task
        naskah = C.jalankan_crew_naskah(NICHE, topik, fakta)
        slug = re.sub(r"[^a-z0-9]+", "-", topik.lower()).strip("-")[:40] or "naskah"
        path = f"output/{STATE['tgl']}/2-naskah-{slug}.md"
        simpan(path, f"# {topik}\n\n{naskah}\n")
        STATE.update(naskah=naskah, path=path, stage="selesai", sedang=False)
        db.ubah(pid, script=naskah, status="naskah_siap", approval_status="naskah_menunggu")
        db.tambah_aset(pid, "naskah", path)
        add_log("Naskah final siap. Cek narasinya di Pusat persetujuan.", "Sistem")
    except Exception as e:
        STATE.update(stage="error", error=str(e), sedang=False)
        db.ubah(pid, status="error", error=str(e))
        add_log(f"ERROR: {e}", "Sistem")


def run_produksi(pid, narasi, adegan=None):
    P = STATE["prod"]
    try:
        P.update(status="voice", msg="Menyiapkan suara...", path="")
        STATE["status"].update(voice="working", video="idle")
        STATE.update(narasi=narasi, adegan=adegan or [])
        db.ubah(pid, narasi=narasi, storyboard=adegan or [], status="produksi",
                approval_status="naskah_disetujui")
        add_log("Voice Over Artist mulai membuat suara.", "Doni")

        def lapor(tahap, msg):
            if tahap == "video":
                STATE["status"].update(voice="done", video="working")
                add_log("Suara selesai. Video Editor mulai merakit.", "Vina")
            P.update(status=tahap, msg=msg)

        folder = os.path.dirname(STATE["path"]) or f"output/{STATE['tgl']}"
        out = buat_video(narasi, folder, lapor, adegan)
        STATE["status"]["video"] = "done"
        P.update(status="done", msg="", path=out)
        db.ubah(pid, final_video=str(out).replace("\\", "/"), status="video_siap", approval_status="video_menunggu")
        db.tambah_aset(pid, "video", out)
        add_log("Video selesai. Silakan tonton dan unduh.", "Vina")
    except Exception as e:
        STATE["status"].update(voice="idle", video="idle")
        P.update(status="error", msg=str(e))
        db.ubah(pid, status="naskah_siap", error=str(e))
        add_log(f"ERROR produksi: {e}", "Sistem")


# ------------------------------------------------------------------ pemulihan dari database
def muat(p):
    """Memuat proyek dari database ke STATE supaya bisa dilanjutkan (Pusat persetujuan, Studio Video)."""
    reset()
    rd = p.get("research_data")
    rd = rd if isinstance(rd, dict) else {}
    rek = rd.get("rekomendasi", "") or ""
    topics = {}
    for k, v in (rd.get("topics") or {}).items():
        try:
            topics[int(k)] = v
        except (TypeError, ValueError):
            pass
    if not topics and rek:
        try:
            topics = parse_topik(rek)
        except Exception:
            topics = {}
    script = p.get("script") or ""
    folder = p.get("folder") or f"output/{p['id']}"
    path = ""
    if script:
        for a in db.daftar_aset(p["id"]):
            if a["kind"] == "naskah" and os.path.exists(a["path"]):
                path = a["path"]
                break
        if not path:
            path = f"{folder}/2-naskah.md"
            if not os.path.exists(path):
                tulis(path, f"# {p['name']}\n\n{script}\n")
    stage = "selesai" if script else ("pilih" if topics else "idle")
    if stage == "idle" and p["status"] in ("error", "terhenti"):
        stage = "error"
        STATE["error"] = p.get("error") or "Proses terhenti sebelum selesai. Klik 'Coba lagi' untuk membuat proyek baru."
    vid = p.get("final_video") or ""
    if vid and os.path.exists(vid):
        STATE["prod"] = {"status": "done", "msg": "", "path": vid}
    st = STATE["status"]
    if topics:
        st.update(peneliti_tren="done", manajer="done")
    if script:
        st.update(peneliti_fakta="done", penulis="done", editor="done")
    if STATE["prod"]["status"] == "done":
        st.update(voice="done", video="done")
    log = [{"t": a["ts"][11:19], "m": a["message"]} for a in db.riwayat(p["id"], 40)]
    STATE.update(
        stage=stage, topics=topics, rekomendasi=rek, topik=p.get("selected_idea") or "",
        naskah=script, path=path, tgl=os.path.basename(folder), pid=p["id"], proyek=p.get("name") or "",
        adegan=p.get("storyboard") or [], narasi=p.get("narasi") or "", log=log,
    )


def pulihkan():
    """Dipanggil saat server menyala: impor folder lama, tandai proyek terhenti, muat yang terbaru."""
    try:
        db.init()
        db.impor_output("output")
        db.tandai_terhenti()
        p = db.terbaru_aktif()
        if p:
            muat(p)
    except Exception as e:  # jangan sampai server gagal menyala karena pemulihan
        print("Peringatan: gagal memulihkan proyek:", e)


# ------------------------------------------------------------------ model request
class Pilih(BaseModel):
    pilihan: str


class Adegan(BaseModel):
    teks: str = ""
    karakter: str = "Kreator"
    visual: str = ""


class Prod(BaseModel):
    narasi: str
    adegan: Optional[List[Adegan]] = None


class Ubah(BaseModel):
    name: Optional[str] = None
    niche: Optional[str] = None
    audience: Optional[str] = None
    platform: Optional[str] = None
    selected_idea: Optional[str] = None
    script: Optional[str] = None
    caption: Optional[str] = None
    hashtags: Optional[str] = None
    schedule: Optional[str] = None
    storyboard: Optional[List[Adegan]] = None


class Arsip(BaseModel):
    arsip: bool = True


def dump(m):
    return getattr(m, "model_dump", getattr(m, "dict", None))(exclude_unset=True)


def tidak_ada():
    return JSONResponse({"ok": False, "msg": "Proyek tidak ditemukan."}, status_code=404)


def sedang_dipakai(pid):
    return STATE.get("pid") == pid and sibuk()


# ------------------------------------------------------------------ alur kerja
@app.get("/", response_class=HTMLResponse)
def index():
    return open("static/index.html", encoding="utf-8").read()


@app.get("/api/state")
def state():
    d = dict(STATE)
    d["topics"] = [{"n": k, "teks": v} for k, v in sorted(STATE["topics"].items())]
    return JSONResponse(d)


@app.post("/api/mulai")
def mulai():
    if sibuk():
        return {"ok": False}
    reset()
    pid = db.baru_id()
    tgl = datetime.datetime.now().strftime("%Y%m%d-%H%M") + "-" + pid[:4]
    STATE["tgl"] = tgl
    STATE["pid"] = pid
    db.buat(pid=pid, name=f"Proyek {tgl[:13]}", niche=NICHE, folder=f"output/{tgl}", status="riset")
    STATE["proyek"] = f"Proyek {tgl[:13]}"
    db.catat(pid, "Pemilik", "Proyek baru dibuat. Riset tren dimulai.")
    threading.Thread(target=run_topik, args=(pid,), daemon=True).start()
    return {"ok": True, "id": pid}


@app.post("/api/pilih")
def pilih(p: Pilih):
    if STATE["stage"] != "pilih" or STATE["sedang"]:
        return {"ok": False}
    teks = p.pilihan.strip()
    if teks.isdigit() and int(teks) in STATE["topics"]:
        teks = STATE["topics"][int(teks)]
    if not teks:
        return {"ok": False}
    threading.Thread(target=run_naskah, args=(STATE["pid"], teks), daemon=True).start()
    return {"ok": True}


@app.post("/api/produksi")
def produksi(p: Prod):
    if STATE["stage"] != "selesai" or STATE["prod"]["status"] in ("voice", "video"):
        return {"ok": False}
    if not p.narasi.strip():
        return {"ok": False}
    adegan = [dump_full(a) for a in (p.adegan or [])]
    threading.Thread(target=run_produksi, args=(STATE["pid"], p.narasi, adegan), daemon=True).start()
    return {"ok": True}


def dump_full(m):
    return getattr(m, "model_dump", getattr(m, "dict", None))()


@app.get("/api/video")
def video(unduh: int = 0):
    path = STATE["prod"].get("path", "")
    if not path or not os.path.exists(path):
        return JSONResponse({"error": "belum ada video"}, status_code=404)
    if unduh:
        return FileResponse(path, media_type="video/mp4", filename="video-cerita-ai.mp4")
    return FileResponse(path, media_type="video/mp4")


@app.get("/api/unduh")
def unduh():
    if STATE.get("path") and os.path.exists(STATE["path"]):
        return FileResponse(STATE["path"], filename=os.path.basename(STATE["path"]))
    return JSONResponse({"error": "belum ada file"}, status_code=404)


# ------------------------------------------------------------------ API Proyek Konten
@app.get("/api/projects")
def daftar_proyek(q: str = "", status: str = "", arsip: str = "aktif"):
    if arsip not in ("aktif", "arsip", "semua"):
        arsip = "aktif"
    out = db.daftar(q, status, arsip)
    for r in out:
        r["aktif"] = r["id"] == STATE.get("pid")
    return out


@app.get("/api/projects/{pid}")
def detail_proyek(pid: str):
    p = db.ambil(pid)
    if not p:
        return tidak_ada()
    p["assets"] = db.daftar_aset(pid)
    p["activity"] = db.riwayat(pid)
    p["aktif"] = pid == STATE.get("pid")
    p["video_ada"] = bool(p["final_video"] and os.path.exists(p["final_video"]))
    return p


@app.patch("/api/projects/{pid}")
def ubah_proyek(pid: str, u: Ubah):
    if not db.ambil(pid):
        return tidak_ada()
    data = dump(u)
    if "storyboard" in data and u.storyboard is not None:
        data["storyboard"] = [dump_full(a) for a in u.storyboard]
    batas = {"script": 200000, "caption": 5000}
    for k, v in list(data.items()):
        if isinstance(v, str):
            data[k] = v[: batas.get(k, 500)]
    if "name" in data and not data["name"].strip():
        data.pop("name")
    db.ubah(pid, **data)
    if "script" in data:
        db.catat(pid, "Pemilik", "Naskah diedit.")
    if STATE.get("pid") == pid:  # proyek yang sedang aktif ikut diperbarui
        if "name" in data:
            STATE["proyek"] = data["name"]
        if "storyboard" in data:
            STATE["adegan"] = data["storyboard"]
        if "script" in data and not sibuk():
            STATE["naskah"] = data["script"]
            if STATE.get("path"):
                try:
                    tulis(STATE["path"], f"# {STATE.get('topik') or STATE.get('proyek') or ''}\n\n{data['script']}\n")
                except OSError:
                    pass
    return {"ok": True}


@app.post("/api/projects/{pid}/duplikat")
def duplikat_proyek(pid: str):
    p = db.ambil(pid)
    if not p:
        return tidak_ada()
    nid = db.baru_id()
    folder = f"output/{datetime.datetime.now().strftime('%Y%m%d-%H%M')}-{nid[:4]}"
    baru = db.duplikat(pid, folder)
    if p["script"]:
        path = f"{folder}/2-naskah.md"
        tulis(path, f"# {p['name']}\n\n{p['script']}\n")
        db.tambah_aset(baru, "naskah", path)
    return {"ok": True, "id": baru}


@app.post("/api/projects/{pid}/arsip")
def arsip_proyek(pid: str, a: Arsip):
    if not db.ambil(pid):
        return tidak_ada()
    if a.arsip and sedang_dipakai(pid):
        return JSONResponse({"ok": False, "msg": "Proyek sedang dikerjakan tim. Tunggu sampai selesai."}, status_code=409)
    db.ubah(pid, archived=a.arsip)
    db.catat(pid, "Pemilik", "Proyek diarsipkan." if a.arsip else "Proyek dipulihkan dari arsip.")
    return {"ok": True}


@app.delete("/api/projects/{pid}")
def hapus_proyek(pid: str, konfirmasi: int = 0):
    p = db.ambil(pid)
    if not p:
        return tidak_ada()
    if not konfirmasi:
        return JSONResponse({"ok": False, "msg": "Penghapusan harus dikonfirmasi."}, status_code=400)
    if sedang_dipakai(pid):
        return JSONResponse({"ok": False, "msg": "Proyek sedang dikerjakan tim. Tunggu sampai selesai."}, status_code=409)
    folder = db.hapus(pid)
    # berkas tidak dihapus permanen: dipindah ke output/_sampah supaya masih bisa diselamatkan
    if folder and folder.startswith("output/") and os.path.isdir(folder) and not db.folder_dipakai(folder):
        tujuan = f"output/_sampah/{os.path.basename(folder)}-{int(time.time())}"
        try:
            os.makedirs("output/_sampah", exist_ok=True)
            shutil.move(folder, tujuan)
        except OSError:
            pass
    if STATE.get("pid") == pid:
        reset()
        pulihkan_terbaru()
    return {"ok": True}


def pulihkan_terbaru():
    p = db.terbaru_aktif()
    if p:
        muat(p)


@app.post("/api/projects/{pid}/buka")
def buka_proyek(pid: str):
    p = db.ambil(pid)
    if not p:
        return tidak_ada()
    if STATE.get("pid") == pid:
        return {"ok": True}
    if sibuk():
        return JSONResponse({"ok": False, "msg": "Tim sedang bekerja. Tunggu sampai selesai sebelum membuka proyek lain."}, status_code=409)
    muat(p)
    db.catat(pid, "Pemilik", "Proyek dibuka kembali.")
    return {"ok": True}


@app.get("/api/projects/{pid}/video")
def video_proyek(pid: str, unduh: int = 0):
    p = db.ambil(pid)
    path = p["final_video"] if p else ""
    if not path or not os.path.exists(path):
        return JSONResponse({"error": "belum ada video"}, status_code=404)
    nama = re.sub(r"[^A-Za-z0-9._-]+", "-", p["name"]).strip("-")[:50] or "video"
    if unduh:
        return FileResponse(path, media_type="video/mp4", filename=f"{nama}.mp4")
    return FileResponse(path, media_type="video/mp4")


@app.get("/api/projects/{pid}/naskah")
def naskah_proyek(pid: str):
    p = db.ambil(pid)
    if not p or not p["script"]:
        return JSONResponse({"error": "belum ada naskah"}, status_code=404)
    nama = re.sub(r"[^A-Za-z0-9._-]+", "-", p["name"]).strip("-")[:50] or "naskah"
    return Response(f"# {p['name']}\n\n{p['script']}\n", media_type="text/markdown; charset=utf-8",
                    headers={"Content-Disposition": f'attachment; filename="{nama}.md"'})


# ------------------------------------------------------------------ API lama (tetap dipertahankan)
@app.get("/api/proyek")
def proyek():
    out = []
    if os.path.isdir("output"):
        for d in sorted(os.listdir("output"), reverse=True):
            p = os.path.join("output", d)
            if os.path.isdir(p) and not d.startswith("_"):
                out.append({"dir": d, "files": sorted(os.listdir(p))})
    return out


@app.get("/api/baca")
def baca(dir: str, file: str):
    p = os.path.normpath(os.path.join("output", dir, file))
    if not p.startswith("output" + os.sep) or not os.path.isfile(p):
        return JSONResponse({"error": "tidak ada"}, status_code=404)
    if not p.endswith((".md", ".txt")):
        return {"teks": "(file bukan teks. Video bisa ditonton dan diunduh di Pusat persetujuan.)"}
    return {"teks": open(p, encoding="utf-8").read()}


reset()
pulihkan()
from persist import pasang
pasang(app, STATE)
from animation_api import install as install_animation
install_animation(app)
if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=8000)