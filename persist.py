import os
import re
import json
import shutil
import sqlite3
import threading
import time
import datetime

from fastapi import APIRouter
from fastapi.responses import FileResponse, JSONResponse, Response

DB = os.path.join(os.path.dirname(os.path.abspath(__file__)), "studioos.db")
OUT = "output"
ID = re.compile(r"^\d{8}-\d{4,6}$")
DIHAPUS = set()


def q(sql, a=(), one=False, write=False):
    cx = sqlite3.connect(DB, timeout=10)
    cx.row_factory = sqlite3.Row
    try:
        cur = cx.execute(sql, a)
        rows = [] if write else cur.fetchall()
        cx.commit()
        return (rows[0] if rows else None) if one else rows
    finally:
        cx.close()


def init():
    q("""CREATE TABLE IF NOT EXISTS projects(id TEXT PRIMARY KEY, nama TEXT, niche TEXT, status TEXT,
         arsip INTEGER DEFAULT 0, topik TEXT, rekomendasi TEXT, naskah TEXT, video TEXT,
         snapshot TEXT, dibuat TEXT, diubah TEXT)""", write=True)
    q("""CREATE TABLE IF NOT EXISTS aktivitas(pid TEXT, urut INTEGER, waktu TEXT, pesan TEXT,
         PRIMARY KEY(pid, urut))""", write=True)


def now():
    return datetime.datetime.now().isoformat(timespec="seconds")


def _dibuat(pid):
    try:
        return datetime.datetime.strptime(pid[:13], "%Y%m%d-%H%M").isoformat(timespec="seconds")
    except ValueError:
        return now()


def _status(S):
    p = (S.get("prod") or {}).get("status")
    g = S.get("stage")
    if p == "done":
        return "video siap"
    if p in ("voice", "video"):
        return "membuat video"
    if g == "error":
        return "gagal"
    if g == "selesai":
        return "menunggu persetujuan"
    if g in ("tren", "naskah"):
        return "berjalan"
    if g == "pilih":
        return "memilih topik"
    return "draf"


def simpan(pid, S, snap):
    prod = S.get("prod") or {}
    video = os.path.abspath(prod["path"]) if prod.get("path") else ""
    nama = (S.get("topik") or ("Proyek " + pid))[:120]
    q("""INSERT INTO projects(id,nama,niche,status,topik,rekomendasi,naskah,video,snapshot,dibuat,diubah)
         VALUES(?,?,?,?,?,?,?,?,?,?,?)
         ON CONFLICT(id) DO UPDATE SET nama=excluded.nama, status=excluded.status, topik=excluded.topik,
         rekomendasi=excluded.rekomendasi, naskah=excluded.naskah, video=excluded.video,
         snapshot=excluded.snapshot, diubah=excluded.diubah""",
      (pid, nama, os.getenv("NICHE", ""), _status(S), S.get("topik", ""), S.get("rekomendasi", ""),
       S.get("naskah", ""), video, snap, _dibuat(pid), now()), write=True)
    for i, e in enumerate(S.get("log") or []):
        if isinstance(e, dict):
            q("INSERT OR IGNORE INTO aktivitas VALUES(?,?,?,?)", (pid, i, e.get("t", ""), e.get("m", "")), write=True)


def _pantau(S):
    terakhir = None
    while True:
        try:
            pid = S.get("tgl")
            if pid and ID.match(pid) and pid not in DIHAPUS:
                snap = json.dumps(S, default=str, ensure_ascii=False)
                if snap != terakhir:
                    terakhir = snap
                    simpan(pid, S, snap)
        except Exception as e:
            print("persist:", e)
        time.sleep(2)


def impor_lama():
    if not os.path.isdir(OUT):
        return
    for d in sorted(os.listdir(OUT)):
        p = os.path.join(OUT, d)
        if not (ID.match(d) and os.path.isdir(p)) or q("SELECT id FROM projects WHERE id=?", (d,), one=True):
            continue
        fs = os.listdir(p)
        nas = next((f for f in fs if f.startswith("2-naskah")), None)
        teks = open(os.path.join(p, nas), encoding="utf-8").read() if nas else ""
        rek = ""
        if "1-rekomendasi-topik.md" in fs:
            rek = open(os.path.join(p, "1-rekomendasi-topik.md"), encoding="utf-8").read()
        vid = os.path.join(p, "3-video.mp4")
        vid = vid if os.path.exists(vid) else ""
        S = {"tgl": d, "stage": "selesai" if nas else "pilih", "rekomendasi": rek, "topics": {}, "log": [],
             "topik": teks.splitlines()[0].lstrip("# ").strip() if teks else "",
             "naskah": teks.split("\n", 2)[2] if teks.count("\n") >= 2 else teks,
             "path": os.path.join(p, nas) if nas else "",
             "prod": {"status": "done" if vid else "idle", "msg": "", "path": vid}}
        simpan(d, S, json.dumps(S, ensure_ascii=False))


def pasang(app, S):
    init()
    impor_lama()
    threading.Thread(target=_pantau, args=(S,), daemon=True).start()
    r = APIRouter(prefix="/api/p")

    def ambil(pid):
        return q("SELECT * FROM projects WHERE id=?", (pid,), one=True) if ID.match(pid) else None

    def baris(x):
        return {"id": x["id"], "nama": x["nama"], "status": x["status"], "arsip": x["arsip"],
                "dibuat": x["dibuat"], "diubah": x["diubah"],
                "video": bool(x["video"] and os.path.exists(x["video"]))}

    @r.get("/list")
    def daftar(cari: str = "", status: str = "", arsip: int = 0):
        sql, a = "SELECT * FROM projects WHERE arsip=?", [arsip]
        if status:
            sql += " AND status=?"
            a.append(status)
        if cari:
            sql += " AND (nama LIKE ? OR naskah LIKE ?)"
            a += [f"%{cari}%"] * 2
        return [baris(x) for x in q(sql + " ORDER BY id DESC", a)]

    @r.get("/{pid}")
    def detail(pid: str):
        x = ambil(pid)
        if not x:
            return JSONResponse({"error": "tidak ada"}, status_code=404)
        d = baris(x)
        d.update(topik=x["topik"], rekomendasi=x["rekomendasi"], naskah=x["naskah"], niche=x["niche"])
        d["aktivitas"] = [dict(a) for a in q("SELECT waktu, pesan FROM aktivitas WHERE pid=? ORDER BY urut", (pid,))]
        return d

    @r.post("/{pid}/arsip")
    def arsip(pid: str):
        if ambil(pid):
            q("UPDATE projects SET arsip=1-arsip, diubah=? WHERE id=?", (now(), pid), write=True)
        return {"ok": True}

    @r.post("/{pid}/hapus")
    def hapus(pid: str):
        if not ambil(pid):
            return {"ok": False, "pesan": "Proyek tidak ditemukan."}
        if S.get("tgl") == pid and (S.get("sedang") or (S.get("prod") or {}).get("status") in ("voice", "video")):
            return {"ok": False, "pesan": "Tidak bisa dihapus saat tim sedang bekerja."}
        DIHAPUS.add(pid)
        q("DELETE FROM projects WHERE id=?", (pid,), write=True)
        q("DELETE FROM aktivitas WHERE pid=?", (pid,), write=True)
        shutil.rmtree(os.path.join(OUT, pid), ignore_errors=True)
        return {"ok": True}

    @r.post("/{pid}/duplikat")
    def duplikat(pid: str):
        x = ambil(pid)
        if not x:
            return {"ok": False}
        nid = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
        snap = json.loads(x["snapshot"] or "{}")
        snap.update(tgl=nid, log=[], sedang=False, stage="selesai" if x["naskah"] else "pilih",
                    prod={"status": "idle", "msg": "", "path": ""})
        os.makedirs(os.path.join(OUT, nid), exist_ok=True)
        lama = snap.get("path", "")
        if lama and os.path.exists(lama):
            baru = os.path.join(OUT, nid, os.path.basename(lama))
            shutil.copy(lama, baru)
            snap["path"] = baru
        simpan(nid, snap, json.dumps(snap, ensure_ascii=False))
        q("UPDATE projects SET nama=? WHERE id=?", ("(salinan) " + (x["nama"] or ""), nid), write=True)
        return {"ok": True, "id": nid}

    @r.post("/{pid}/buka")
    def buka(pid: str):
        x = ambil(pid)
        if not x or not x["naskah"]:
            return {"ok": False, "pesan": "Proyek ini belum punya naskah."}
        if S.get("sedang") or (S.get("prod") or {}).get("status") in ("voice", "video"):
            return {"ok": False, "pesan": "Tim sedang bekerja. Tunggu selesai dulu."}
        snap = json.loads(x["snapshot"] or "{}")
        topics = {int(k): v for k, v in (snap.get("topics") or {}).items() if str(k).isdigit()}
        ada = bool(x["video"] and os.path.exists(x["video"]))
        S.update(snap)
        S.update(topics=topics, sedang=False, stage="selesai", tgl=pid, mulai=0,
                 prod={"status": "done" if ada else "idle", "msg": "", "path": x["video"] if ada else ""})
        return {"ok": True}

    @r.get("/{pid}/video")
    def video(pid: str, unduh: int = 0):
        x = ambil(pid)
        v = x["video"] if x else ""
        if not v or not os.path.exists(v):
            return JSONResponse({"error": "belum ada video"}, status_code=404)
        if unduh:
            return FileResponse(v, media_type="video/mp4", filename="video-cerita-ai.mp4")
        return FileResponse(v, media_type="video/mp4")

    @r.get("/{pid}/naskah")
    def naskah(pid: str):
        x = ambil(pid)
        if not x or not x["naskah"]:
            return JSONResponse({"error": "belum ada naskah"}, status_code=404)
        return Response(x["naskah"], media_type="text/markdown",
                        headers={"Content-Disposition": f'attachment; filename="naskah-{pid}.md"'})

    app.include_router(r)