"""Animation routes mounted into the existing FastAPI server."""
import base64, io, shutil, os
from pathlib import Path
from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import FileResponse
from PIL import Image
import animation_studio as a

router=APIRouter(prefix='/api/animation')
def guard(fn):
    from functools import wraps
    @wraps(fn)
    def wrapped(*args,**kwargs):
        try:return fn(*args,**kwargs)
        except (ValueError,KeyError,TypeError) as e:raise HTTPException(400,str(e)) from e
    return wrapped

def mutable(sid):
    if sid in a.ACTIVE:raise ValueError('Produksi sedang berjalan')
    return a.series(sid)

@router.get('/health')
def health():
    import requests, cerita
    try:
        r=requests.get(cerita.URL+'/api/tags',timeout=2);r.raise_for_status();models=[m['name'] for m in r.json().get('models',[])];ollama=cerita.MODEL in models
    except Exception:ollama=False
    return dict(ollama=ollama,model=cerita.MODEL,ffmpeg=bool(shutil.which('ffmpeg') and shutil.which('ffprobe')),piper=bool(shutil.which('piper') or a.importlib.util.find_spec('piper_tts')),piper_model=bool(os.getenv('PIPER_MODEL') and Path(os.environ['PIPER_MODEL']).is_file()),espeak=bool(shutil.which('espeak-ng') or shutil.which('espeak')),active=list(a.ACTIVE))

@router.get('/series')
def list_series():return a.listing('animation_series')

@router.post('/series')
@guard
def create(data:dict):return a.create(str(data.get('idea','')),data.get('mode','hybrid'))

@router.get('/series/{sid}')
@guard
def detail(sid:str):
    s=a.series(sid);s['checkpoints']=a.checkpoints(sid);s['active']=sid in a.ACTIVE;return s

@router.post('/series/{sid}/generate-characters')
@guard
def generate(sid:str):
    with a.LOCK:
        s=mutable(sid)
        if s['approved']:raise ValueError('Desain telah terkunci')
        if s['mode']!='custom' and s['characters']:raise ValueError('Karakter sudah ada; edit atau buat serial baru')
        a.launch(sid,a.generate_characters)
    return {'queued':True}

@router.get('/characters')
def library():return a.listing('animation_characters')

@router.post('/series/{sid}/characters')
@guard
def character(sid:str,data:dict):
    with a.LOCK:
        s=mutable(sid)
        if s['approved']:raise ValueError('Desain telah terkunci')
        cid=data.get('id');old=a.character(cid) if cid else None
        if old and not any(c['id']==cid for c in s['characters']):raise ValueError('Karakter bukan bagian serial')
        if not old and len(s['characters'])>=4:raise ValueError('Maksimal empat karakter')
        c=a.design(data,cid,old);a.attach(s,c);return c

@router.post('/series/{sid}/reuse/{cid}')
@guard
def reuse(sid:str,cid:str):
    with a.LOCK:return a.attach(mutable(sid),a.character(cid))

@router.post('/series/{sid}/characters/{cid}/reference')
@guard
def reference(sid:str,cid:str,data:dict):
    with a.LOCK:
        s=mutable(sid)
        if s['approved']:raise ValueError('Desain telah terkunci')
        c=next((x for x in s['characters'] if x['id']==cid),None)
        if c is None:raise ValueError('Karakter tidak ditemukan')
        raw=data.get('base64','')
        if len(raw)>8_000_000:raise ValueError('Batas gambar 6 MB')
        try:
            im=Image.open(io.BytesIO(base64.b64decode(raw,validate=True)));im.thumbnail((1200,1200));im=im.convert('RGB')
        except Exception as e:raise ValueError('Gambar tidak valid') from e
        target=a.ROOT/'characters'/cid/c['version']/('reference-'+a.uid()+'.png');im.save(target);c['reference']=str(target.relative_to(a.ROOT));a.attach(s,c);a.store('animation_characters',c);return c

@router.post('/series/{sid}/approve-characters')
@guard
def approve(sid:str):
    with a.LOCK:return a.approve(mutable(sid))

@router.put('/series/{sid}/bible')
@guard
def edit_bible(sid:str,data:dict):
    with a.LOCK:
        s=mutable(sid)
        if s['approved']:raise ValueError('Bible dikunci setelah persetujuan karakter')
        return a.set_bible(s,data['bible'])

@router.post('/series/{sid}/generate-storyboard')
@guard
def generate_board(sid:str):
    with a.LOCK:
        s=mutable(sid)
        if not s['approved']:raise ValueError('Setujui karakter')
        if not s['bible']:raise ValueError('Buat Story Bible dahulu')
        a.launch(sid,a.generate_storyboard)
    return {'queued':True}

@router.put('/series/{sid}/storyboard')
@guard
def update_board(sid:str,data:dict):
    with a.LOCK:return a.set_storyboard(mutable(sid),data['episodes'])

@router.post('/series/{sid}/approve-storyboard')
@guard
def approve_board(sid:str):
    with a.LOCK:return a.approve_board(mutable(sid))

@router.post('/series/{sid}/render')
@guard
def render(sid:str,data:dict):
    with a.LOCK:
        s=mutable(sid)
        if not s['approved'] or not s['storyboard_approved']:raise ValueError('Persetujuan belum lengkap')
        retry=data.get('retry')
        if retry and not any(sc['id']==retry for ep in s['episodes'] for sc in ep['scenes']):raise ValueError('Scene tidak ditemukan')
        a.launch(sid,lambda s:a.render_series(s,retry))
    return {'queued':True}

@router.get('/series/{sid}/preview/{scene_id}')
@guard
def preview(sid:str,scene_id:str):
    s=a.series(sid);sc=next((x for e in s['episodes'] for x in e['scenes'] if x['id']==scene_id),None)
    if sc is None:raise ValueError('Scene tidak ditemukan')
    chars={c['id']:c for c in s['characters']};bg=a.background(sc);frames=[a.scene_frame(sc,chars,[],bg,i/12+.4) for i in range(24)];d=a.folder(sid)/'previews';d.mkdir(exist_ok=True);p=d/(scene_id+'-'+a.signature(sc,chars)[:12]+'.gif');frames[0].save(p,save_all=True,append_images=frames[1:],duration=83,loop=0);return FileResponse(p,media_type='image/gif')

@router.get('/asset/{path:path}')
def asset(path:str, download:int=0):
    p=(a.ROOT/path).resolve()
    if not p.is_relative_to(a.ROOT) or not p.is_file() or p.suffix.lower() not in ('.mp4','.png','.gif','.srt','.wav'):raise HTTPException(404,'Aset tidak ditemukan')
    return FileResponse(p,filename=p.name if download else None)

def install(app):
    a.init();app.include_router(router)
    @app.get('/animation')
    def ui():return FileResponse('static/animation.html')
