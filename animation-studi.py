"""Additive, local series pipeline. Uses the existing StudioOS SQLite connection and rig."""
import json, os, re, uuid, shutil, subprocess, threading, math, hashlib, wave, array, time, sys, importlib.util
from pathlib import Path
from contextlib import contextmanager
from PIL import Image, ImageDraw, ImageFilter
import db, animasi as rig

ROOT = Path(os.getenv('ANIMATION_OUTPUT', 'output/_animation')).resolve()
FPS = 12
SIZE = (1280, 720) if os.getenv("ANIMATION_RESOLUTION") == "720p" else (640, 360)
ACTIONS = ('standing','walking','running','sitting','pointing','holding','waving','laughing','crying')
EMOTIONS = tuple(rig.BR)
SHOTS = ('wide','medium','close-up')
LOCK = threading.RLock()
ACTIVE = set()

def init():
    db.init()
    with db._db() as c:
        c.executescript('''CREATE TABLE IF NOT EXISTS animation_series(id TEXT PRIMARY KEY, payload TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS animation_characters(id TEXT PRIMARY KEY, payload TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS animation_scenes(series_id TEXT, id TEXT, status TEXT, error TEXT, signature TEXT, PRIMARY KEY(series_id,id));''')
    ROOT.mkdir(parents=True,exist_ok=True)

def uid(): return uuid.uuid4().hex

def dump(x): return json.dumps(x,ensure_ascii=False,sort_keys=True)

def store(table, obj):
    with db._db() as c: c.execute(f'INSERT OR REPLACE INTO {table}(id,payload) VALUES (?,?)',(obj['id'],dump(obj)))
    return obj

def get(table, key):
    with db._db() as c: r=c.execute(f'SELECT payload FROM {table} WHERE id=?',(key,)).fetchone()
    if not r: raise ValueError('ID tidak ditemukan')
    return json.loads(r[0])

def listing(table):
    with db._db() as c: return [json.loads(x[0]) for x in c.execute(f'SELECT payload FROM {table} ORDER BY rowid DESC')]

def series(sid): return get('animation_series',sid)
def character(cid): return get('animation_characters',cid)
def save(s): return store('animation_series',s)
def folder(sid): return ROOT/sid

def event(s, agent, message, status='done'):
    s['events'].append(dict(agent=agent,message=message,status=status,time=db.sekarang()))
    save(s)

def create(idea, mode='hybrid'):
    if not idea.strip() or mode not in ('auto','hybrid','custom'): raise ValueError('Ide atau mode tidak valid')
    s=dict(id=uid(),idea=idea[:4000],mode=mode,title='',bible={},characters=[],approved=False,episodes=[],storyboard_approved=False,events=[],status='draft',outputs=[],source='ollama')
    folder(s['id']).mkdir(parents=True,exist_ok=True)
    save(s); event(s,'Animation Producer','Brief disimpan'); return s

def color(x, fallback): return x if isinstance(x,str) and re.fullmatch(r'#[0-9a-fA-F]{6}',x) else fallback

def design(raw, cid=None, previous=None):
    previous=previous or {}; base=rig.generik(raw.get('name','Tokoh'))
    spec=raw.get('spec',{}); spec=spec if isinstance(spec,dict) else {}
    v=raw.get('voice',{}); v=v if isinstance(v,dict) else {}
    c=dict(id=cid or uid(),name=str(raw.get('name','Tokoh'))[:60],age=str(raw.get('age','dewasa muda'))[:60],personality=str(raw.get('personality','ramah'))[:500],face_description=str(raw.get('face_description','Wajah kartun'))[:500],outfit=str(raw.get('outfit','Pakaian kasual'))[:500],spec={k:color(spec.get(k),base.get(k,'#38445f')) for k in ('kulit','rambut','baju','celana','eyes')},voice=dict(pitch=max(0,min(99,int(v.get('pitch',50)))),speed=max(100,min(200,int(v.get('speed',150)))),piper_model=str(v.get('piper_model',''))[:500]),history=previous.get('history',[]),reference=previous.get('reference',''))
    c['spec']['gaya']=spec.get('gaya') if spec.get('gaya') in ('pendek','panjang','kuncir','peci') else 'pendek'
    c['spec']['face']=spec.get('face') if spec.get('face') in ('oval','round') else 'round'
    for k in ('kacamata','kumis','hoodie','celemek','koko','sarung'): c['spec'][k]=bool(spec.get(k,False))
    c['version']=hashlib.sha256(dump({k:c[k] for k in ('name','spec','voice')}).encode()).hexdigest()[:16]
    target=ROOT/'characters'/c['id']/c['version']; target.mkdir(parents=True,exist_ok=True)
    labels=[('biasa','standing'),('senang','waving'),('sedih','crying'),('kaget','standing'),('marah','pointing'),('bingung','holding'),('biasa','walking'),('biasa','sitting')]
    sheet=Image.new('RGB',(960,660),'#17243a'); d=ImageDraw.Draw(sheet)
    for i,(emo,action) in enumerate(labels):
        tile=Image.new('RGBA',(300,400),(0,0,0,0)); rig.manusia(ImageDraw.Draw(tile,'RGBA'),c['spec'],150,370,.85,dict(t=.7,emo=emo,a=.3 if emo=='kaget' else 0,bicara=False,kedip=False,look=0,action=action)); tile.save(target/f'{i}.png')
        x=12+(i%4)*240;y=40+(i//4)*300; sheet.paste(tile.resize((216,264)),(x,y),tile.resize((216,264)).getchannel('A')); d.text((x+108,y+265),f'{emo} / {action}',font=rig.font(14),fill='white',anchor='mt')
    d.text((18,10),f"{c['name']}  |  {c['version']}",font=rig.font(20),fill='white');sheet.save(target/'sheet.png')
    c['sheet']=str((target/'sheet.png').relative_to(ROOT)); c['poses']=[str((target/f'{i}.png').relative_to(ROOT)) for i in range(8)]
    return store('animation_characters',c)

def attach(s, c):
    if s['approved']: raise ValueError('Karakter serial terkunci; buat serial baru untuk revisi')
    if len(s['characters'])>=4 and not any(x['id']==c['id'] for x in s['characters']): raise ValueError('Maksimal empat karakter')
    if s['id'] not in c['history']: c['history'].append(s['id']); store('animation_characters',c)
    old=[x for x in s['characters'] if x['id']==c['id']]
    s['characters']=[c if x['id']==c['id'] else x for x in s['characters']] if old else s['characters']+[c]
    return save(s)

def approve(s):
    if not s['bible']: raise ValueError('Buat Story Bible terlebih dahulu')
    if len(s['characters']) not in (3,4): raise ValueError('Perlu 3–4 karakter')
    if len({x['name'].casefold() for x in s['characters']})!=len(s['characters']): raise ValueError('Nama karakter harus unik')
    s['approved']=True;s['status']='characters_approved';event(s,'Character Designer','Desain dan suara dikunci pada versi serial');return s

def ask(role, prompt):
    from crew import animation_json
    return animation_json(role, prompt)


def set_bible(s,b):
    if not isinstance(b,dict) or not str(b.get('title','')).strip() or not isinstance(b.get('arc'),list) or len(b['arc'])!=3:
        raise ValueError('Bible memerlukan title dan arc berisi tiga ringkasan')
    s['bible']=b;s['title']=str(b['title'])[:200];(folder(s['id'])/'story-bible.json').write_text(json.dumps(b,ensure_ascii=False,indent=2),encoding='utf8');return save(s)

def generate_characters(s):
    event(s,'Story Writer','Menghubungi Ollama','working')
    b=ask('Story Writer',f"Ide: {s['idea']}. Buat JSON title, logline, arc (array 3 ringkasan part), world, tone, cast (array 3-4 objek name, age, personality, face_description, outfit).")
    if not isinstance(b.get('cast'),list) or len(b['cast']) not in (3,4) or len(b.get('arc',[]))!=3: raise ValueError('Story Bible tidak memenuhi struktur')
    set_bible(s,b);event(s,'Story Writer','Story Bible selesai')
    if s['mode']!='custom':
        event(s,'Character Designer','Mendesain rig karakter','working')
        raw=ask('Character Designer',dump(b)+'\nBuat JSON {"characters":[{name,age,personality,face_description,outfit,spec:{kulit,rambut,baju,celana,eyes,gaya,face,kacamata},voice:{pitch,speed}}]}. Gunakan nama cast persis, warna hex, gaya pendek/panjang/kuncir/peci, face round/oval, pitch 20-80, speed 125-175.'); chars=raw['characters']
        if len(chars)!=len(b['cast']) or {x['name'] for x in chars}!={x['name'] for x in b['cast']}: raise ValueError('Cast tidak cocok dengan Bible')
        designs=[design(x) for x in chars]
        for x in designs: attach(s,x)
        event(s,'Character Designer','Sheet PNG, ekspresi dan pose siap')
    s['status']='review_characters';save(s)
    if s['mode']=='auto': approve(s);generate_storyboard(s)

def validate_episodes(s, episodes):
    if not isinstance(episodes,list) or len(episodes)!=3: raise ValueError('Harus tiga episode')
    ids={x['id'] for x in s['characters']}; total=0; out=[]
    for n,ep in enumerate(episodes,1):
        scenes=ep.get('scenes',[])
        if not 1<=len(scenes)<=10: raise ValueError('Jumlah scene 1–10 per part')
        clean=[]
        for j,sc in enumerate(scenes,1):
            dur=float(sc['duration']); cast=sc['cast']; lines=sc['dialog']; actions=sc.get('actions',{})
            if not 5<=dur<=45 or not cast or len(cast)!=len(set(cast)) or not set(cast)<=ids or not lines: raise ValueError('Durasi/cast/dialog scene tidak valid')
            for line in lines:
                if line['character'] not in cast or line.get('emotion') not in EMOTIONS or not 1<=len(str(line['text']))<=350: raise ValueError('Dialog tidak valid')
            if not set(actions)<=set(cast) or any(v not in ACTIONS for v in actions.values()): raise ValueError('Action tidak valid')
            if sc.get('camera') not in SHOTS or sc.get('movement') not in ('pan','tracking','zoom','static'): raise ValueError('Kamera tidak valid')
            clean.append(dict(id=f'p{n}s{j}',duration=dur,cast=cast,dialog=lines,actions=actions,location=str(sc.get('location','taman'))[:80],lighting=sc.get('lighting','sore') if sc.get('lighting') in ('pagi','siang','sore','malam') else 'sore',camera=sc['camera'],movement=sc['movement'],background=str(sc.get('background',''))[:250],sfx=sc.get('sfx','ambience')));total+=dur
        out.append(dict(part=n,title=str(ep.get('title',f'Part {n}')),scenes=clean))
    if not 180<=total<=300: raise ValueError(f'Target durasi 180–300 detik, saat ini {total}')
    return out

def set_storyboard(s, episodes):
    if not s['approved']: raise ValueError('Setujui karakter terlebih dahulu')
    s['episodes']=validate_episodes(s,episodes);
    chars={x['id']:x for x in s['characters']};valid={sc['id']:signature(sc,chars) for ep in s['episodes'] for sc in ep['scenes']}
    with db._db() as conn:
        for row in conn.execute('SELECT id,signature FROM animation_scenes WHERE series_id=?',(s['id'],)).fetchall():
            if valid.get(row['id'])!=row['signature']:conn.execute('DELETE FROM animation_scenes WHERE series_id=? AND id=?',(s['id'],row['id']))
    s['storyboard_approved']=False;s['outputs']=[];s['status']='review_storyboard';(folder(s['id'])/'storyboard.json').write_text(json.dumps(s['episodes'],ensure_ascii=False,indent=2),encoding='utf8');return save(s)

def generate_storyboard(s):
    if not s['approved']: raise ValueError('Karakter belum disetujui')
    episodes=[]; cast=[dict(id=x['id'],name=x['name'],personality=x['personality']) for x in s['characters']]
    for n in range(1,4):
        event(s,'Script Writer',f'Menulis part {n}','working')
        script=ask('Script Writer',f'Bible {dump(s["bible"])}. Cast {dump(cast)}. Part {n}, lanjut dari {dump([{'title':e['title'],'ending':e['scenes'][-1]['dialog'][-2:]} for e in episodes])}. JSON title, scenes (3 objek, masing-masing dialog 3-4 kalimat 8-14 kata: character ID, emotion salah satu {EMOTIONS}, text).')
        event(s,'Script Writer',f'Naskah part {n} selesai')
        event(s,'Storyboard Director',f'Menyusun shot part {n}','working')
        ep=ask('Storyboard Director',f'Naskah {dump(script)}, cast {dump(cast)}. JSON title, scenes (3 objek masing-masing duration 20, cast array ID, dialog pertahankan, actions map ID ke {ACTIONS}, location, lighting pagi/siang/sore/malam, camera wide/medium/close-up, movement pan/tracking/zoom/static, background, sfx ambience/chime/wind).')
        episodes.append(ep);event(s,'Storyboard Director',f'Storyboard part {n} selesai')
    set_storyboard(s,episodes)
    if s['mode']=='auto': s['storyboard_approved']=True;save(s);render_series(s)

def approve_board(s):
    if not s['approved']:raise ValueError('Karakter belum disetujui')
    validate_episodes(s,s['episodes']);s['storyboard_approved']=True;s['status']='ready';event(s,'Animation Director','Storyboard disetujui');return s

def run(cmd, **kw): return subprocess.run([str(x) for x in cmd],check=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE,**kw)
def probe(p): return json.loads(run(['ffprobe','-v','error','-show_streams','-show_format','-of','json',p]).stdout)
def duration(p): return float(probe(p)['format']['duration'])

def speech(text, c, emotion, target):
    v=c['voice']; piper=shutil.which('piper'); model=v.get('piper_model') or os.getenv('PIPER_MODEL','')
    if model and Path(model).is_file():
        if importlib.util.find_spec('piper_tts'):
            run([sys.executable,'-m','piper_tts','-m',model,'-f',target,'--',text]);return 'piper'
        if piper:
            run([piper,'-m',model,'-f',target],input=(text+'\n').encode());return 'piper'
    exe=shutil.which('espeak-ng') or shutil.which('espeak')
    if not exe: raise RuntimeError('Pasang Piper + model lokal atau espeak-ng (suara robotik).')
    delta={'senang':9,'sedih':-8,'marah':8,'kaget':12}.get(emotion,0)
    run([exe,'-v','id','-p',str(max(0,min(99,v['pitch']+delta))),'-s',str(v['speed']),'-w',target,'--',text]);return 'espeak'

def audio(sc, chars, d):
    lines=[]; rate=22050; total=int(sc['duration']*rate); mix=array.array('h',[0])*total; offset=int(.6*rate); engines=set(); subtitles=[]
    for i,l in enumerate(sc['dialog']):
        c=chars[l['character']];wav=d/f'line{i}.wav';engines.add(speech(l['text'],c,l['emotion'],wav)); raw=run(['ffmpeg','-v','error','-i',wav,'-f','s16le','-ac','1','-ar',str(rate),'-']).stdout; samples=array.array('h');samples.frombytes(raw);end=offset+len(samples)
        if end>total-int(.2*rate): raise ValueError(f"Dialog melebihi durasi {sc['id']}; pendekkan dialog / tambah durasi")
        mix[offset:end]=samples; env=[]; step=rate/FPS
        for f in range(math.ceil(len(samples)/step)):
            q=samples[int(f*step):int((f+1)*step)];env.append(min(1,math.sqrt(sum(x*x for x in q)/max(1,len(q)))/3500))
        lines.append(dict(**l,start=offset/rate,end=end/rate,env=env));subtitles.append((offset/rate,end/rate,c['name']+': '+l['text']));offset=end+int(.45*rate)
    # original procedural music/ambience, low volume under speech
    for i in range(total):
        t=i/rate; chord=(0,3,5,3)[int(t/4)%4];f=130.81*2**(chord/12); fade=min(1,t/.5,(sc['duration']-t)/.5); bg=210*(math.sin(2*math.pi*f*t)+.5*math.sin(2*math.pi*f*1.5*t))*fade
        if sc['sfx']=='chime' and t<1.6: bg+=500*math.sin(2*math.pi*880*t)*math.exp(-3*t)
        if sc['sfx']=='wind': bg+=100*math.sin(2*math.pi*83*t)*math.sin(t*2)
        mix[i]=max(-32768,min(32767,int(mix[i]+bg)))
    with wave.open(str(d/'mix.wav'),'wb') as w:w.setparams((1,2,rate,0,'NONE','not compressed'));w.writeframes(mix.tobytes())
    return lines, engines, subtitles

def background(sc):
    if sc['location'].lower() in ('warung','gudang'): return rig.buat_bg(sc['location'].lower(),sc['lighting'])
    im=Image.new('RGB',(rig.W,rig.H));d=ImageDraw.Draw(im,'RGBA');night=sc['lighting']=='malam'; sky=('#13233f','#52618b') if night else ('#386e91','#efba87') if sc['lighting']=='sore' else ('#477c9e','#c8dfd5');rig.grad(d,0,500,*sky);rig.grad(d,500,rig.H,'#466b61','#182f3b');
    rig.E(d,1040,125,60,60,'#f5dba7',0)
    for i in range(8):
        x=i*190-20; h=100+(i*71)%200;d.polygon([(x-220,500),(x,500-h),(x+220,500)],fill=('#263c57' if i%2 else '#35536a'))
    for i in range(7):
        x=i*205+20;d.rectangle((x-7,375,x+7,540),fill='#293c3e');rig.E(d,x,365,55,90,'#345a50',0)
    d.polygon([(440,720),(610,505),(680,505),(900,720)],fill='#a48f79')
    if 'menara' in sc['location'].lower():
        rig.R(d,535,115,745,520,20,'#667e88');rig.R(d,570,210,710,335,10,'#243849');rig.E(d,640,165,28,28,'#f6ce72');
    elif 'jembatan' in sc['location'].lower():
        rig.R(d,0,455,1280,530,12,'#8b6d51');
        for x in range(15,1280,115):rig.R(d,x,380,x+16,510,4,'#ad8c62')
        d.line((0,388,1280,388),fill='#d1b18a',width=12)
    return im

def scene_frame(sc,chars,lines,bg,t):
    base=bg.copy();d=ImageDraw.Draw(base,'RGBA'); cast=sc['cast'];ln=next((l for l in lines if l['start']<=t<l['end']),None); xs={cid:rig.W*(i+1)/(len(cast)+1) for i,cid in enumerate(cast)}; sp=ln['character'] if ln else None
    for i,cid in enumerate(cast):
        c=chars[cid];a=sc['actions'].get(cid,'standing');tt=t+i*.81;emo=ln['emotion'] if cid==sp else rig.REAKSI.get(ln['emotion'],'biasa') if ln else 'biasa'; amp=0
        if cid==sp:
            idx=int((t-ln['start'])*FPS);amp=ln['env'][min(idx,len(ln['env'])-1)] if ln['env'] else 0
        if cid!=sp and emo=='senang' and a=='standing':emo='biasa'
        if a=='laughing':emo='senang'
        if a=='crying':emo='sedih'
        x=xs[cid]+(math.sin(t*.45)*65 if a in ('walking','running') else 0);look=(1 if xs[sp]>x else -1) if sp and sp!=cid else math.sin(tt*.7)*.6
        rig.manusia(d,c['spec'],x,590,.92 if len(cast)<=2 else .78,dict(t=tt,emo=emo,a=amp,bicara=cid==sp,kedip=tt%3.6<.14,look=look,head=math.sin(tt*1.2)*4,nod=math.sin(tt*4)*3 if cid==sp else 0,action=a))
    for i in range(18):
        x=(i*173+t*(8+i%3))%1280;y=(i*97-t*9)%510;rig.E(d,x,y,2,2,(255,224,155,100),0)
    z={'wide':1,'medium':1.28,'close-up':1.65}[sc['camera']];phase=t/sc['duration'];move=sc['movement'];z+=.12*phase if move=='zoom' else 0;cw,ch=1280/z,720/z;target=xs.get(sp,640) if move=='tracking' or sc['camera']=='close-up' else 640;target+= (phase-.5)*160 if move=='pan' else 0;cx=max(cw/2,min(1280-cw/2,target));cy=max(ch/2,min(720-ch/2,330 if sc['camera']=='close-up' else 370));base=base.crop(rig.I(cx-cw/2,cy-ch/2,cx+cw/2,cy+ch/2)).resize(SIZE,Image.Resampling.BILINEAR)
    scale=SIZE[0]/640
    overlay=Image.new('RGBA',(640,360),(0,0,0,0))
    d=ImageDraw.Draw(overlay,'RGBA');d.rectangle((0,0,640,16),fill='#10151e');d.rectangle((0,344,640,360),fill='#10151e');
    if ln:
        f=rig.font(17); rows=rig.bungkus(d,ln['text'],f,570); y=333-len(rows)*20;d.rounded_rectangle((22,y-18,618,341),radius=8,fill=(8,13,23,200));d.text((320,y-7),chars[sp]['name'].upper(),font=rig.font(12),fill='#f4ce83',anchor='mm')
        for i,b in enumerate(rows):d.text((320,y+12+i*20),b,font=f,fill='white',anchor='mm')
    base=Image.alpha_composite(base.convert('RGBA'),overlay.resize(SIZE,Image.Resampling.BILINEAR)).convert('RGB')
    fade=min(1,t/.25,(sc['duration']-t)/.25);return Image.blend(Image.new('RGB',SIZE,'#10151e'),base,max(0,fade)) if fade<1 else base

def checkpoint(sid, sc, status,error='',sig=''):
    with db._db() as c:c.execute('INSERT OR REPLACE INTO animation_scenes VALUES(?,?,?,?,?)',(sid,sc['id'],status,error,sig))

def checkpoints(sid):
    with db._db() as c:return [dict(x) for x in c.execute('SELECT * FROM animation_scenes WHERE series_id=? ORDER BY id',(sid,))]

def signature(sc,chars): return hashlib.sha256(dump([sc,[chars[x]['version'] for x in sc['cast']],FPS,SIZE,os.getenv('PIPER_MODEL',''),'engine-v2']).encode()).hexdigest()
def qc(p,expected):
    data=probe(p); kinds={s['codec_type'] for s in data['streams']};dur=float(data['format']['duration']);
    if not {'video','audio'}<=kinds or abs(dur-expected)>.3:raise RuntimeError(f'QC gagal: {kinds}, {dur} vs {expected}')
    return dur

def render_scene(s,sc,force=False):
    chars={x['id']:x for x in s['characters']};sig=signature(sc,chars);d=folder(s['id'])/'scenes'/sc['id'];d.mkdir(parents=True,exist_ok=True);out=d/'scene.mp4';old=next((x for x in checkpoints(s['id']) if x['id']==sc['id']),None)
    if not force and old and old['status']=='done' and old['signature']==sig and out.exists():
        try:qc(out,sc['duration']);return out
        except Exception:pass
    checkpoint(s['id'],sc,'rendering',sig=sig)
    try:
        event(s,'Voice Actor',sc['id']+' membuat dialog','working');lines,engines,subs=audio(sc,chars,d);event(s,'Voice Actor',sc['id']+' '+','.join(engines));event(s,'Sound Designer',sc['id']+' audio mix + musik prosedural');
        def stamp(t):
            ms=round(t*1000);return f'{ms//3600000:02}:{ms//60000%60:02}:{ms//1000%60:02},{ms%1000:03}'
        (d/'subtitles.srt').write_text('\n\n'.join(f'{i+1}\n{stamp(a)} --> {stamp(b)}\n{txt}' for i,(a,b,txt) in enumerate(subs))+'\n',encoding='utf8')
        event(s,'Animation Director',sc['id']+' rendering frame','working');bg=background(sc);tmp=d/'pending.mp4';cmd=['ffmpeg','-y','-v','error','-f','rawvideo','-pixel_format','rgb24','-video_size',f'{SIZE[0]}x{SIZE[1]}','-framerate',str(FPS),'-i','-','-i',str(d/'mix.wav'),'-c:v','libx264','-threads','2','-preset','ultrafast','-crf','24','-pix_fmt','yuv420p','-c:a','aac','-movflags','+faststart',str(tmp)]
        with open(d/'ffmpeg.log','wb') as err:
            proc=subprocess.Popen(cmd,stdin=subprocess.PIPE,stderr=err)
            try:
                for f in range(round(sc['duration']*FPS)):proc.stdin.write(scene_frame(sc,chars,lines,bg,f/FPS).tobytes())
                proc.stdin.close()
                if proc.wait()!=0:raise RuntimeError('FFmpeg gagal; lihat ffmpeg.log')
            except BaseException:
                if not proc.stdin.closed:proc.stdin.close()
                proc.kill();proc.wait();raise
        qc(tmp,sc['duration']);tmp.replace(out);checkpoint(s['id'],sc,'done',sig=sig);event(s,'Quality Control',sc['id']+' lulus stream/durasi');return out
    except Exception as e:checkpoint(s['id'],sc,'failed',str(e),sig);raise

def concat(paths,out):
    # paths generated by this module, no user-supplied filename
    f=out.with_suffix('.concat.txt');f.write_text('\n'.join("file '"+str(p.resolve()).replace("'","'\\''")+"'" for p in paths),encoding='utf8');tmp=out.with_name(out.stem+'.pending.mp4');run(['ffmpeg','-y','-v','error','-f','concat','-safe','0','-i',f,'-c','copy','-movflags','+faststart',tmp]);tmp.replace(out)

def render_series(s,retry=None):
    if not s['approved'] or not s['storyboard_approved']:raise ValueError('Persetujuan karakter dan storyboard diperlukan')
    s['status']='rendering';s['outputs']=[];save(s);parts=[]; total=0
    if retry and not any(sc['id']==retry for ep in s['episodes'] for sc in ep['scenes']):raise ValueError('Scene tidak ditemukan')
    for ep in s['episodes']:
        paths=[render_scene(s,sc,sc['id']==retry) for sc in ep['scenes']];out=folder(s['id'])/f"part{ep['part']}.mp4";concat(paths,out);expected=sum(x['duration'] for x in ep['scenes']);qc(out,expected);total+=expected;parts.append(out);event(s,'Video Editor',out.name+' digabung')
    final=folder(s['id'])/'series.mp4';concat(parts,final);qc(final,total);s['outputs']=[str(x.relative_to(ROOT)) for x in parts+[final]];s['status']='done';event(s,'Quality Control',f'Empat MP4 lulus pemeriksaan stream/durasi ({total} detik target)');return s

def launch(sid,fn):
    with LOCK:
        if sid in ACTIVE:raise ValueError('Produksi sedang berjalan')
        ACTIVE.add(sid)
    def work():
        s=series(sid)
        try:fn(s)
        except Exception as e:s=series(sid);s['status']='failed';event(s,'Animation Producer',str(e),'failed')
        finally:
            with LOCK:ACTIVE.discard(sid)
    threading.Thread(target=work,daemon=True).start()
