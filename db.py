"""Penyimpanan permanen StudioOS (SQLite, tanpa library tambahan).

Semua proyek, riwayat aktivitas, dan referensi berkas disimpan di data/studioos.db
(atau lokasi lain lewat variabel lingkungan STUDIOOS_DB). File video/naskah tetap di
folder output/, dan lokasinya dicatat di tabel `assets`.
"""
import os
import re
import json
import uuid
import sqlite3
import datetime
import threading
from contextlib import contextmanager

_lock = threading.RLock()

JSON_FIELDS = ("research_data", "storyboard", "characters")
TEKS_FIELDS = (
    "name", "niche", "audience", "platform", "status", "approval_status",
    "selected_idea", "script", "narasi", "caption", "hashtags", "schedule",
    "final_video", "folder", "error",
)
# kolom yang boleh diubah lewat fungsi ubah()
SEMUA = set(JSON_FIELDS) | set(TEKS_FIELDS) | {"archived"}
STATUS_BERJALAN = ("riset", "menulis", "produksi")


def db_path():
    return os.getenv("STUDIOOS_DB", os.path.join("data", "studioos.db"))


def sekarang():
    return datetime.datetime.now().isoformat(timespec="seconds")


@contextmanager
def _db():
    p = db_path()
    os.makedirs(os.path.dirname(p) or ".", exist_ok=True)
    with _lock:
        c = sqlite3.connect(p, timeout=30)
        c.row_factory = sqlite3.Row
        try:
            c.execute("PRAGMA foreign_keys=ON")
            c.execute("PRAGMA journal_mode=WAL")
            yield c
            c.commit()
        except Exception:
            c.rollback()
            raise
        finally:
            c.close()


# ------------------------------------------------------------------ migrasi
def init():
    """Membuat/ memperbarui skema. Aman dipanggil berulang; tidak pernah menghapus data."""
    with _db() as c:
        v = c.execute("PRAGMA user_version").fetchone()[0]
        if v < 1:
            c.executescript(
                """
                CREATE TABLE IF NOT EXISTS projects(
                    id TEXT PRIMARY KEY,
                    name TEXT NOT NULL DEFAULT '',
                    niche TEXT NOT NULL DEFAULT '',
                    audience TEXT NOT NULL DEFAULT '',
                    platform TEXT NOT NULL DEFAULT '',
                    research_data TEXT NOT NULL DEFAULT 'null',
                    selected_idea TEXT NOT NULL DEFAULT '',
                    script TEXT NOT NULL DEFAULT '',
                    narasi TEXT NOT NULL DEFAULT '',
                    storyboard TEXT NOT NULL DEFAULT '[]',
                    characters TEXT NOT NULL DEFAULT '[]',
                    final_video TEXT NOT NULL DEFAULT '',
                    caption TEXT NOT NULL DEFAULT '',
                    hashtags TEXT NOT NULL DEFAULT '',
                    approval_status TEXT NOT NULL DEFAULT 'belum',
                    schedule TEXT NOT NULL DEFAULT '',
                    status TEXT NOT NULL DEFAULT 'draft',
                    error TEXT NOT NULL DEFAULT '',
                    folder TEXT NOT NULL DEFAULT '',
                    archived INTEGER NOT NULL DEFAULT 0,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS ix_projects_updated ON projects(updated_at);
                CREATE INDEX IF NOT EXISTS ix_projects_folder ON projects(folder);
                CREATE TABLE IF NOT EXISTS activity(
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    project_id TEXT NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
                    ts TEXT NOT NULL,
                    agent TEXT NOT NULL DEFAULT '',
                    message TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS ix_activity_project ON activity(project_id, id);
                CREATE TABLE IF NOT EXISTS assets(
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    project_id TEXT NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
                    kind TEXT NOT NULL,
                    path TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    UNIQUE(project_id, kind, path)
                );
                PRAGMA user_version = 1;
                """
            )


def baru_id():
    return uuid.uuid4().hex[:12]


# ------------------------------------------------------------------ util
def _muat_json(s, default):
    try:
        return json.loads(s)
    except Exception:
        return default


def _ke_dict(row):
    d = dict(row)
    d["research_data"] = _muat_json(d.get("research_data"), None)
    d["storyboard"] = _muat_json(d.get("storyboard"), [])
    d["characters"] = _muat_json(d.get("characters"), [])
    d["archived"] = bool(d.get("archived"))
    return d


def _ringkas(row):
    return {
        "id": row["id"], "name": row["name"], "niche": row["niche"],
        "audience": row["audience"], "platform": row["platform"],
        "status": row["status"], "approval_status": row["approval_status"],
        "schedule": row["schedule"], "archived": bool(row["archived"]),
        "has_script": bool(row["script"]), "has_video": bool(row["final_video"]),
        "scenes": len(_muat_json(row["storyboard"], []) or []),
        "created_at": row["created_at"], "updated_at": row["updated_at"],
    }


# ------------------------------------------------------------------ proyek
def buat(name="", niche="", audience="", platform="", folder="", status="draft", pid=None, **extra):
    pid = pid or baru_id()
    t = extra.pop("created_at", None) or sekarang()
    kol = {"id": pid, "name": name, "niche": niche, "audience": audience, "platform": platform,
           "folder": folder, "status": status, "created_at": t, "updated_at": extra.pop("updated_at", None) or t}
    for k, v in extra.items():
        if k in SEMUA:
            kol[k] = json.dumps(v, ensure_ascii=False, default=str) if k in JSON_FIELDS else v
    with _db() as c:
        c.execute(
            "INSERT INTO projects(%s) VALUES(%s)" % (",".join(kol), ",".join("?" * len(kol))),
            list(kol.values()),
        )
    return pid


def ambil(pid):
    with _db() as c:
        r = c.execute("SELECT * FROM projects WHERE id=?", (pid,)).fetchone()
    return _ke_dict(r) if r else None


def ubah(pid, **fields):
    """Memperbarui kolom proyek. Mengembalikan False bila proyek tidak ada."""
    sets, vals = [], []
    for k, v in fields.items():
        if k not in SEMUA:
            continue
        if k in JSON_FIELDS:
            v = json.dumps(v, ensure_ascii=False, default=str)
        elif k == "archived":
            v = 1 if v else 0
        else:
            v = "" if v is None else str(v)
        sets.append(f"{k}=?")
        vals.append(v)
    if not sets:
        return ambil(pid) is not None
    sets.append("updated_at=?")
    vals += [sekarang(), pid]
    with _db() as c:
        cur = c.execute(f"UPDATE projects SET {','.join(sets)} WHERE id=?", vals)
        return cur.rowcount > 0


def daftar(q="", status="", arsip="aktif"):
    """arsip: 'aktif' (default), 'arsip', atau 'semua'."""
    where, vals = [], []
    if arsip == "aktif":
        where.append("archived=0")
    elif arsip == "arsip":
        where.append("archived=1")
    if status:
        where.append("status=?")
        vals.append(status)
    q = (q or "").strip()
    if q:
        like = "%" + q.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%"
        cols = ("name", "niche", "audience", "platform", "selected_idea", "script", "caption", "hashtags")
        where.append("(" + " OR ".join(f"{c} LIKE ? ESCAPE '\\'" for c in cols) + ")")
        vals += [like] * len(cols)
    sql = "SELECT * FROM projects" + (" WHERE " + " AND ".join(where) if where else "") + " ORDER BY updated_at DESC, created_at DESC"
    with _db() as c:
        return [_ringkas(r) for r in c.execute(sql, vals).fetchall()]


def terbaru_aktif():
    with _db() as c:
        r = c.execute("SELECT * FROM projects WHERE archived=0 ORDER BY updated_at DESC, created_at DESC LIMIT 1").fetchone()
    return _ke_dict(r) if r else None


def hapus(pid):
    """Menghapus proyek beserta riwayat dan referensi aset (cascade). Mengembalikan folder-nya."""
    with _db() as c:
        r = c.execute("SELECT folder FROM projects WHERE id=?", (pid,)).fetchone()
        if not r:
            return None
        c.execute("DELETE FROM projects WHERE id=?", (pid,))
        return r["folder"] or ""


def folder_dipakai(folder):
    if not folder:
        return 0
    with _db() as c:
        return c.execute("SELECT COUNT(*) FROM projects WHERE folder=?", (folder,)).fetchone()[0]


def duplikat(pid, folder_baru=""):
    p = ambil(pid)
    if not p:
        return None
    ada_naskah = bool(p["script"])
    nid = buat(
        name=(p["name"] or "Proyek") + " (salinan)", niche=p["niche"], audience=p["audience"],
        platform=p["platform"], folder=folder_baru, pid=None,
        status="naskah_siap" if ada_naskah else ("menunggu_ide" if p["research_data"] else "draft"),
        research_data=p["research_data"], selected_idea=p["selected_idea"], script=p["script"],
        narasi=p["narasi"], storyboard=p["storyboard"], characters=p["characters"],
        caption=p["caption"], hashtags=p["hashtags"],
        approval_status="naskah_menunggu" if ada_naskah else "belum",
    )
    catat(nid, "Sistem", f"Dibuat dari duplikasi proyek \"{p['name']}\".")
    return nid


# ------------------------------------------------------------------ aktivitas & aset
def catat(pid, agent, pesan):
    if not pid:
        return
    try:
        with _db() as c:
            c.execute("INSERT INTO activity(project_id,ts,agent,message) VALUES(?,?,?,?)",
                      (pid, sekarang(), agent or "", str(pesan)[:2000]))
    except sqlite3.IntegrityError:
        pass  # proyek sudah dihapus


def riwayat(pid, limit=200):
    with _db() as c:
        rows = c.execute(
            "SELECT ts,agent,message FROM activity WHERE project_id=? ORDER BY id DESC LIMIT ?", (pid, limit)
        ).fetchall()
    return [dict(r) for r in reversed(rows)]


def tambah_aset(pid, kind, path):
    if not pid or not path:
        return
    try:
        with _db() as c:
            c.execute("INSERT OR IGNORE INTO assets(project_id,kind,path,created_at) VALUES(?,?,?,?)",
                      (pid, kind, str(path).replace("\\", "/"), sekarang()))
    except sqlite3.IntegrityError:
        pass


def daftar_aset(pid):
    with _db() as c:
        rows = c.execute("SELECT kind,path,created_at FROM assets WHERE project_id=? ORDER BY id", (pid,)).fetchall()
    return [dict(r) for r in rows]


# ------------------------------------------------------------------ pemulihan & migrasi
def tandai_terhenti():
    """Proyek yang masih 'berjalan' saat server mati ditandai terhenti (bukan hilang)."""
    with _db() as c:
        rows = c.execute(
            "SELECT id FROM projects WHERE status IN (%s)" % ",".join("?" * len(STATUS_BERJALAN)), STATUS_BERJALAN
        ).fetchall()
    ids = [r["id"] for r in rows]
    for pid in ids:
        ubah(pid, status="terhenti")
        catat(pid, "Sistem", "Proses terhenti karena server dimulai ulang. Hasil yang sudah ada tetap tersimpan.")
    return ids


def _tanggal_dari_folder(nama, p):
    m = re.match(r"(\d{8})-(\d{4})", nama)
    if m:
        try:
            return datetime.datetime.strptime(m.group(1) + m.group(2), "%Y%m%d%H%M").isoformat(timespec="seconds")
        except ValueError:
            pass
    return datetime.datetime.fromtimestamp(os.path.getmtime(p)).isoformat(timespec="seconds")


def impor_output(root="output"):
    """Mengimpor folder output/ lama menjadi proyek. Tidak mengubah/ menghapus berkas apa pun
    dan tidak membuat duplikat bila dijalankan berulang."""
    if not os.path.isdir(root):
        return 0
    n = 0
    for d in sorted(os.listdir(root)):
        p = os.path.join(root, d)
        if d.startswith("_") or not os.path.isdir(p):
            continue
        folder = f"{root}/{d}"
        if folder_dipakai(folder):
            continue
        files = sorted(os.listdir(p))
        rek = next((f for f in files if f.startswith("1-rekomendasi")), None)
        nas = next((f for f in files if f.startswith("2-naskah")), None)
        vid = next((f for f in files if f.endswith(".mp4")), None)

        def baca(f):
            try:
                return open(os.path.join(p, f), encoding="utf-8").read()
            except Exception:
                return ""

        judul, script = d, ""
        if nas:
            teks = baca(nas)
            m = re.match(r"\s*#\s*(.+?)\s*\n+", teks)
            if m:
                judul, script = m.group(1), teks[m.end():].strip()
            else:
                script = teks.strip()
        rd = {"rekomendasi": baca(rek), "diimpor": True} if rek else None
        if script and vid:
            status, apr = "video_siap", "video_menunggu"
        elif script:
            status, apr = "naskah_siap", "naskah_menunggu"
        elif rd:
            status, apr = "menunggu_ide", "ide_menunggu"
        else:
            status, apr = "terhenti", "belum"
        t = _tanggal_dari_folder(d, p)
        pid = buat(
            name=judul[:200], folder=folder, status=status, approval_status=apr,
            selected_idea=judul if script else "", script=script, research_data=rd,
            final_video=f"{folder}/{vid}" if vid else "", created_at=t, updated_at=t,
        )
        for f in files:
            kind = "rekomendasi" if f == rek else "naskah" if f == nas else "video" if f.endswith(".mp4") else "lainnya"
            tambah_aset(pid, kind, f"{folder}/{f}")
        catat(pid, "Sistem", "Diimpor dari folder output lama. Berkas aslinya tidak diubah.")
        n += 1
    return n    