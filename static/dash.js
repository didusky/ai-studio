const NAV=[['ringkasan','Ringkasan'],['kantor','Kantor virtual'],['studio','Studio Video'],['karyawan','Karyawan AI'],['proyek','Proyek konten'],['persetujuan','Pusat persetujuan'],['kalender','Kalender publikasi'],['jadwal','Jadwal kerja'],['integrasi','Integrasi'],['pengaturan','Pengaturan']];
const SOON=['kalender','jadwal','integrasi','pengaturan'];
const JOB={peneliti_tren:'Mencari tren dan ide dari web dan RSS.',manajer:'Memilih 5 topik terbaik untuk kamu putuskan.',peneliti_fakta:'Mengumpulkan fakta dan sumber untuk topik terpilih.',penulis:'Menulis naskah storytelling siap dibacakan.',editor:'Memeriksa akurasi dan klaim berlebihan, lalu membuat checklist.',voice:'Mengubah narasi jadi suara narator laki-laki (TTS gratis).',video:'Merakit suara dan teks jadi video vertikal .mp4.'};
const EXTRA=[{id:'voice',nama:'Doni',role:'Voice Over Artist',shirt:'#ffd166',work:'Merekam suara'},{id:'video',nama:'Vina',role:'Video Editor',shirt:'#06d6a0',work:'Merakit video'}];
// Doni dan Vina juga ada di AG (kantor virtual), jadi daftar karyawan digabung tanpa duplikat
const ALL=()=>[...AG.filter(a=>!EXTRA.some(e=>e.nama===a.nama)),...EXTRA];
const LBL={idle:'siap',working:'bekerja',done:'selesai'};
const STG={idle:'Menunggu',tren:'Riset tren',pilih:'Menunggu pilihanmu',naskah:'Menulis naskah',selesai:'Naskah siap'};
const CK=['Fakta cocok dengan sumber','Tidak ada klaim berlebihan ("pasti", "dijamin")','Tidak ada pengalaman pribadi yang dikarang','Lisensi suara dan aset aman untuk komersial','Nama brand dan akun sudah dicek'];
let SS=null,nProyek=0,prodSig='';

/* ===== persetujuan topik sebelum tim mulai membuat ===== */
const _post=post;
function brief(judul){
  const p=$('action');p.innerHTML='';
  p.appendChild(txt('Setujui sebelum tim mulai membuat','ah'));
  p.appendChild(txt('Ubah judul atau tambah arahan kalau perlu. Tim baru mulai setelah kamu setujui.','mut'));
  const j=document.createElement('input');j.value=judul;p.appendChild(j);
  const n=document.createElement('input');n.placeholder='Arahan tambahan (opsional), misalnya: fokus ke pemula';p.appendChild(n);
  const row=document.createElement('div');row.className='row';
  row.appendChild(btn('Setujui & mulai buat',()=>{
    const t=j.value.trim();if(!t)return;
    const a=n.value.trim();
    _post('/api/pilih',{pilihan:a?t+'. Arahan: '+a:t});
  }));
  row.appendChild(btn('Kembali',()=>{lastSig='';renderAction(SS)},'sec'));
  p.appendChild(row);
}
post=function(u,b){
  if(u==='/api/pilih'&&SS&&SS.stage==='pilih'){
    let t=String((b&&b.pilihan)||'').trim();
    if(/^\d+$/.test(t)){const f=SS.topics.find(x=>String(x.n)===t);if(f)t=f.teks}
    if(t)brief(t);
    return Promise.resolve();
  }
  return _post(u,b);
};

/* ===== panel produksi suara + video ===== */
function ekstrak(n){
  const m=n.match(/naskah narasi[^\n]*\n([\s\S]*?)(?=\n[ \t#*\->\d.]*\**\s*(?:arahan visual|teks layar|caption|ajakan|sumber)|$)/i);
  let t=m?m[1]:'';
  return t.replace(/\[[^\]]*\]|\([^)]*\)/g,' ').replace(/[*#>_`"]/g,'').replace(/^\s*[-•]\s*/gm,'').replace(/\s+/g,' ').trim();
}
function renderProd(){
  const p=$('prod');
  if(!SS||!SS.naskah){p.style.display='none';return}
  p.style.display='block';
  const pr=SS.prod||{status:'idle',msg:'',path:''};
  const sig=pr.status+'|'+SS.naskah.length+'|'+pr.path;
  if(pr.status==='voice'||pr.status==='video'){const m=$('prodmsg');if(m)m.textContent=pr.msg||''}
  if(sig===prodSig)return;
  prodSig=sig;p.innerHTML='';
  if(pr.status==='idle'||pr.status==='error'){
    p.appendChild(txt('Setujui narasi, lalu tim membuat suara dan video','ah'));
    p.appendChild(txt('Ini teks yang akan dibacakan (satu kalimat = satu layar video). Edit dulu kalau ada yang janggal.','mut'));
    if(pr.status==='error')p.appendChild(txt('Gagal: '+pr.msg,'mut'));
    const ta=document.createElement('textarea');ta.rows=8;ta.value=ekstrak(SS.naskah);ta.id='narasi';p.appendChild(ta);
    p.appendChild(btn('Setujui & buat suara + video',()=>{const v=ta.value.trim();if(v)kirimProduksi(v)}));
    p.appendChild(btn('Atur storyboard di Studio Video',()=>go('studio'),'sec'));
  }else if(pr.status==='voice'||pr.status==='video'){
    p.appendChild(txt(pr.status==='voice'?'Doni sedang merekam suara':'Vina sedang merakit video','ah'));
    const m=txt(pr.msg||'','mut');m.id='prodmsg';p.appendChild(m);
  }else if(pr.status==='done'){
    p.appendChild(txt('Video siap dicek','ah'));
    p.appendChild(txt('Tonton dulu. Kalau oke, unduh lalu upload sendiri.','mut'));
    const v=document.createElement('video');v.controls=true;v.src='/api/video?t='+Date.now();
    v.style.cssText='width:100%;max-width:340px;border-radius:12px;background:#000;display:block';p.appendChild(v);
    const r=document.createElement('div');r.className='row';
    const a=document.createElement('a');a.className='btn';a.href='/api/video?unduh=1';a.textContent='Unduh .mp4';r.appendChild(a);
    r.appendChild(btn('Buat ulang suara + video',()=>{prodSig='';SS.prod.status='idle';renderProd()},'sec'));
    p.appendChild(r);
  }
}

/* ===== Studio Video: ruang Doni (suara) dan Vina (visual + edit) ===== */
const KAR=['Kreator','Robot asisten','Tanpa karakter'];
const VIS=[
  [/\b(ai|agent|agentic|otomat\w*|robot|workflow|bot)\b/i,'Robot asisten mengerjakan tugas di layar'],
  [/\b(video|konten|kreator|upload|youtube|tiktok|reels)\b/i,'Kreator di depan kamera dengan ring light'],
  [/\b(waktu|efisien\w*|cepat|jam|hemat)\b/i,'Jam dan grafik waktu yang menyusut'],
  [/\b(data|angka|statistik|tren|naik|tumbuh|hasil)\b/i,'Grafik batang naik dengan angka'],
  [/\b(belajar|pemula|panduan|cara|langkah|tips)\b/i,'Buku terbuka dengan daftar langkah'],
  [/\b(tools?|aplikasi|platform|sistem|dashboard)\b/i,'Layar dashboard dengan kartu aplikasi']
];
function visualFor(t,i,n){
  if(i===0)return 'Hook: close-up karakter dengan teks besar';
  if(i===n-1&&/(ajak|coba|mulai|ikuti|follow|jelajahi|sekarang|simpan)/i.test(t))return 'Ajakan: karakter menunjuk tombol aksi';
  for(const [re,v] of VIS)if(re.test(t))return v;
  return 'Karakter menjelaskan dengan ikon topik';
}
function kindOf(v){
  v=(v||'').toLowerCase();
  if(/robot|agent/.test(v))return 'layar';
  if(/\bjam\b|\bwaktu\b/.test(v))return 'jam';
  if(/grafik|\bangka\b|batang/.test(v))return 'grafik';
  if(/kamera|ring light|kreator/.test(v))return 'kamera';
  if(/buku|langkah/.test(v))return 'buku';
  if(/dashboard|layar|aplikasi/.test(v))return 'layar';
  if(/tombol|ajakan/.test(v))return 'tombol';
  return 'bintang';
}
function autoScenes(narasi){
  const ss=String(narasi||'').split(/(?<=[.!?])\s+/).map(x=>x.trim()).filter(Boolean);
  return ss.map((t,i)=>({teks:t,karakter:/(ai|agent|robot|otomat)/i.test(t)&&i>0&&i%2?'Robot asisten':'Kreator',visual:visualFor(t,i,ss.length)}));
}
let SC=[],scSig='';
function wrapLines(c,text,maxW,maxL){
  const words=text.split(/\s+/),out=[];let cur='';
  for(const w of words){
    const t=cur?cur+' '+w:w;
    if(c.measureText(t).width>maxW&&cur){out.push(cur);cur=w}else cur=t;
  }
  if(cur)out.push(cur);
  if(out.length>maxL){out.length=maxL;out[maxL-1]=out[maxL-1].replace(/\s*\S*$/,'')+'…'}
  return out;
}
function drawIcon(c,k,cx,cy){
  c.save();c.translate(cx,cy);c.fillStyle='rgba(255,255,255,.92)';c.strokeStyle='rgba(255,255,255,.92)';c.lineWidth=3;c.lineCap='round';
  if(k==='grafik'){[10,18,28,38].forEach((h,i)=>c.fillRect(-26+i*14,18-h,10,h))}
  else if(k==='jam'){c.beginPath();c.arc(0,0,24,0,6.2832);c.stroke();c.beginPath();c.moveTo(0,0);c.lineTo(0,-15);c.moveTo(0,0);c.lineTo(11,6);c.stroke()}
  else if(k==='kamera'){c.fillRect(-26,-14,52,32);c.fillStyle='rgba(20,20,40,.85)';c.beginPath();c.arc(0,2,10,0,6.2832);c.fill();c.fillStyle='rgba(255,255,255,.92)';c.fillRect(-18,-20,14,6)}
  else if(k==='buku'){c.fillRect(-28,-16,26,34);c.fillRect(2,-16,26,34);c.fillStyle='rgba(20,20,40,.55)';for(let i=0;i<3;i++){c.fillRect(-24,-8+i*9,18,3);c.fillRect(6,-8+i*9,18,3)}}
  else if(k==='layar'){c.strokeRect(-28,-22,56,38);c.fillRect(-4,16,8,8);c.fillRect(-14,24,28,3);for(let i=0;i<4;i++)c.fillRect(-21,-15+i*8,10+(i*7)%22,3)}
  else if(k==='tombol'){c.beginPath();c.roundRect?c.roundRect(-30,-12,60,24,12):c.rect(-30,-12,60,24);c.fill();c.fillStyle='rgba(20,20,40,.85)';c.font='700 11px system-ui,sans-serif';c.textAlign='center';c.fillText('COBA',0,4)}
  else{for(let i=0;i<4;i++){c.save();c.rotate(i*1.5708);c.beginPath();c.moveTo(0,-4);c.lineTo(3,-12);c.lineTo(0,-30);c.lineTo(-3,-12);c.closePath();c.fill();c.restore()}}
  c.restore();
}
function drawKar(c,k,x,y){
  if(k==='Tanpa karakter')return;
  c.save();c.translate(x,y);
  c.fillStyle='rgba(0,0,0,.25)';c.beginPath();c.ellipse(0,2,20,5,0,0,6.2832);c.fill();
  if(k==='Robot asisten'){
    c.fillStyle='#9fb4ff';c.fillRect(-14,-34,28,30);c.fillStyle='#7c8cff';c.fillRect(-18,-60,36,26);
    c.fillStyle='#fff';c.fillRect(-11,-52,8,8);c.fillRect(3,-52,8,8);c.fillStyle='#111';c.fillRect(-8,-50,3,4);c.fillRect(6,-50,3,4);
    c.fillStyle='#7c8cff';c.fillRect(-1.5,-72,3,12);c.beginPath();c.arc(0,-74,4,0,6.2832);c.fill();
    c.fillStyle='#fff';c.fillRect(-8,-38,16,4);
  }else{
    c.fillStyle='#ffd166';c.beginPath();c.roundRect?c.roundRect(-13,-42,26,40,8):c.rect(-13,-42,26,40);c.fill();
    c.fillStyle='#f2c9a0';c.beginPath();c.arc(0,-54,12,0,6.2832);c.fill();
    c.fillStyle='#2a1d12';c.beginPath();c.arc(0,-56,12.5,Math.PI,6.2832);c.fill();
    c.fillStyle='#222';c.beginPath();c.arc(-4,-53,1.6,0,6.2832);c.arc(4,-53,1.6,0,6.2832);c.fill();
    c.strokeStyle='#7a2b2b';c.lineWidth=1.4;c.beginPath();c.arc(0,-50,3.4,0.2,2.9);c.stroke();
  }
  c.restore();
}
function drawScene(cv,sc,i,n){
  const c=cv.getContext('2d');if(!c)return;
  const w=108,h=192;cv.width=w*2;cv.height=h*2;c.setTransform(2,0,0,2,0,0);
  const hue=(i*47+250)%360;
  const g=c.createLinearGradient(0,0,0,h);g.addColorStop(0,'hsl('+hue+',55%,24%)');g.addColorStop(1,'hsl('+((hue+40)%360)+',60%,44%)');
  c.fillStyle=g;c.fillRect(0,0,w,h);
  c.fillStyle='rgba(255,255,255,.8)';c.font='700 8px system-ui,sans-serif';c.textAlign='center';c.fillText('ADEGAN '+(i+1)+' / '+n,w/2,14);
  drawIcon(c,kindOf(sc.visual),w/2,56);
  drawKar(c,sc.karakter,w/2,138);
  c.fillStyle='rgba(8,10,24,.62)';c.fillRect(0,144,w,48);
  c.fillStyle='#fff';c.font='700 8.5px system-ui,sans-serif';c.textAlign='center';
  wrapLines(c,sc.teks||'',w-12,4).forEach((l,k)=>c.fillText(l,w/2,156+k*10));
}
function bacaAdegan(v){
  // adegan dikirim ke backend bersama narasi; pakai hasil edit di Studio bila narasinya sama
  const same=SC.length&&SC.map(s=>s.teks).join(' ').replace(/\s+/g,' ').trim()===String(v).replace(/\s+/g,' ').trim();
  return (same?SC:autoScenes(v)).map(s=>({teks:s.teks,karakter:s.karakter,visual:s.visual}));
}
function kirimProduksi(v){return _post('/api/produksi',{narasi:v,adegan:bacaAdegan(v)})}
function sceneCard(sc,i){
  const d=document.createElement('div');d.className='scn';
  const cv=document.createElement('canvas');cv.className='scc';d.appendChild(cv);
  const f=document.createElement('div');f.className='scf';
  const ta=document.createElement('textarea');ta.rows=3;ta.value=sc.teks;
  const sel=document.createElement('select');
  KAR.forEach(k=>{const o=document.createElement('option');o.value=k;o.textContent=k;if(k===sc.karakter)o.selected=true;sel.appendChild(o)});
  const vi=document.createElement('input');vi.value=sc.visual;vi.placeholder='Gambaran visual adegan';
  const del=btn('Hapus adegan',()=>{SC.splice(i,1);renderScenes();simpanAdegan()},'sec');
  const redraw=()=>drawScene(cv,sc,i,SC.length);
  ta.oninput=()=>{sc.teks=ta.value;redraw();simpanAdegan()};
  sel.onchange=()=>{sc.karakter=sel.value;redraw();simpanAdegan()};
  vi.oninput=()=>{sc.visual=vi.value;redraw();simpanAdegan()};
  [ta,sel,vi,del].forEach(e=>f.appendChild(e));d.appendChild(f);
  redraw();return d;
}
function renderScenes(){
  const box=$('stg-scenes');if(!box)return;
  box.innerHTML='';
  if(!SC.length){box.appendChild(txt('Belum ada adegan. Buat naskah di Kantor virtual, lalu tekan "Susun dari naskah".','mut'));return}
  SC.forEach((sc,i)=>box.appendChild(sceneCard(sc,i)));
}
const sigStudio=()=>SS?(SS.pid||'')+'|'+(SS.naskah?SS.naskah.length:0):'';
let adTmr=null;
function simpanAdegan(){ // simpan otomatis ke database
  clearTimeout(adTmr);
  adTmr=setTimeout(()=>{
    if(SS&&SS.pid&&SC.length)jsend('/api/projects/'+SS.pid,{storyboard:SC.map(x=>({teks:x.teks,karakter:x.karakter,visual:x.visual}))},'PATCH');
  },800);
}
function susunDariNaskah(paksa){
  // storyboard yang sudah tersimpan di proyek dipakai dulu; "Susun ulang" memaksa dibuat dari naskah
  const tersimpan=paksa!==true&&SS&&Array.isArray(SS.adegan)&&SS.adegan.length;
  if(tersimpan)SC=SS.adegan.map(x=>({teks:x.teks||'',karakter:x.karakter||'Kreator',visual:x.visual||''}));
  else SC=SS&&SS.naskah?autoScenes(ekstrak(SS.naskah)):[];
  scSig=sigStudio();
  renderScenes();
  if(paksa===true)simpanAdegan();
}
function renderStudio(){
  if(!SS)return;
  // otomatis susun saat naskah baru muncul, tanpa menimpa suntingan yang sedang dikerjakan
  if(sigStudio()!==scSig){susunDariNaskah()}
  const box=$('stg-staff');if(!box)return;
  const pr=SS.prod||{status:'idle',msg:''};
  box.innerHTML='';
  [{id:'voice',ruang:'Booth rekam',idle:'Menunggu narasi disetujui.'},{id:'video',ruang:'Ruang edit',idle:'Menunggu suara dari Doni.'}].forEach(r=>{
    const a=EXTRA.find(e=>e.id===r.id),st=(SS.status&&SS.status[a.id])||'idle';
    const d=document.createElement('div');d.className='card';
    d.innerHTML='<div class="ch"><div class="ic"></div><div><div class="cn"></div><div class="cr"></div></div></div><div class="cd"></div><span class="pill"></span>';
    d.querySelector('.ic').style.background=a.shirt;d.querySelector('.ic').textContent=a.nama[0];
    d.querySelector('.cn').textContent=a.nama+' · '+r.ruang;d.querySelector('.cr').textContent=a.role;
    d.querySelector('.cd').textContent=(pr.status===r.id&&pr.msg)?pr.msg:(st==='working'?a.work+'...':st==='done'?'Tugas selesai.':r.idle);
    const p=d.querySelector('.pill');p.textContent=LBL[st];p.classList.add(LBL[st]);box.appendChild(d);
  });
}
function buildStudio(){
  const st=document.createElement('style');
  st.textContent='.scn-grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(300px,1fr));gap:14px;margin:12px 0}'+
   '.scn{display:flex;gap:12px;background:var(--bg);border:1px solid var(--line);border-radius:12px;padding:10px}'+
   '.scc{width:108px;height:192px;border-radius:10px;flex:none}'+
   '.scf{flex:1;display:flex;flex-direction:column;gap:6px;min-width:0}'+
   '.scf textarea,.scf select,.scf input{width:100%;margin:0;background:var(--panel);border:1px solid var(--line);color:var(--tx);border-radius:8px;padding:7px;font:inherit;font-size:12px}'+
   '#v-studio .grid{margin-bottom:16px}';
  document.head.appendChild(st);
  const s=document.createElement('section');s.className='view';s.id='v-studio';
  s.innerHTML='<p class="sub">Ruang kerja Doni (suara) dan Vina (visual + edit video). Atur karakter dan gambaran tiap adegan sebelum video dirakit.</p>'+
   '<div class="grid" id="stg-staff"></div>'+
   '<div class="panel"><div class="ah">Storyboard video</div><div class="mut">Satu kalimat = satu adegan. Ubah teks, karakter, dan gambaran visual; pratinjau di kiri ikut berubah.</div>'+
   '<div class="scn-grid" id="stg-scenes"></div><div class="row" id="stg-btns"></div></div>';
  $('v-soon').parentNode.insertBefore(s,$('v-soon'));
  const b=$('stg-btns');
  b.appendChild(btn('Susun ulang dari naskah',()=>susunDariNaskah(true),'sec'));
  b.appendChild(btn('Tambah adegan',()=>{SC.push({teks:'',karakter:'Kreator',visual:'Karakter menjelaskan dengan ikon topik'});renderScenes();simpanAdegan()},'sec'));
  b.appendChild(btn('Setujui & kirim ke Doni + Vina',()=>{
    const v=SC.map(x=>x.teks.trim()).filter(Boolean).join(' ');
    if(!v)return;
    kirimProduksi(v).then(()=>go('persetujuan'));
  }));
  renderScenes();
}

/* ===== navigasi dan halaman ===== */
function build(){
  const n=$('nav');
  NAV.forEach(([id,t])=>{
    const b=document.createElement('button');b.id='n_'+id;b.textContent=t;b.onclick=()=>go(id);
    if(id==='persetujuan'){const s=document.createElement('span');s.className='bd';s.id='bd';s.textContent='0';b.appendChild(s)}
    n.appendChild(b);
  });
  CK.forEach(t=>{
    const l=document.createElement('label');l.className='ck';
    const c=document.createElement('input');c.type='checkbox';
    l.appendChild(c);l.appendChild(document.createTextNode(t));$('cl').appendChild(l);
  });
  const pz=$('v-persetujuan'),pd=document.createElement('div');
  pd.className='panel';pd.id='prod';pd.style.display='none';pz.insertBefore(pd,$('scriptbox'));
  buildStudio();
  buildProyek();
}
function go(v){
  flushSave();
  document.querySelectorAll('.view').forEach(e=>e.classList.remove('on'));
  document.querySelectorAll('nav button').forEach(e=>e.classList.remove('on'));
  const name=NAV.find(x=>x[0]===v)[1];
  $('v-'+(SOON.includes(v)?'soon':v)).classList.add('on');$('n_'+v).classList.add('on');
  $('title').textContent=name;$('crumb').textContent='AGENSI / '+name.toUpperCase();$('soont').textContent=name+' (segera hadir)';
  if(v==='proyek'){PID='';$('prj').innerHTML='';renderList()}
  if(v==='studio')renderStudio();
  location.hash=v;
}
function cards(el){
  el.innerHTML='';
  ALL().forEach(a=>{
    const st=(SS&&SS.status[a.id])||'idle';
    const lb=(SS&&SS.stage==='error'&&st==='working')?'error':LBL[st];
    const d=document.createElement('div');d.className='card';
    d.innerHTML='<div class="ch"><div class="ic"></div><div><div class="cn"></div><div class="cr"></div></div></div><div class="cd"></div><span class="pill"></span>';
    d.querySelector('.ic').style.background=a.shirt;d.querySelector('.ic').textContent=a.nama[0];
    d.querySelector('.cn').textContent=a.nama+' · '+a.role;d.querySelector('.cr').textContent=a.work;
    d.querySelector('.cd').textContent=JOB[a.id]||'';
    const p=d.querySelector('.pill');p.textContent=lb;p.classList.add(lb);el.appendChild(d);
  });
}
function stats(){
  if(!SS)return;
  const all=ALL();
  const w=all.filter(a=>SS.status[a.id]==='working').length;
  const items=[['Agen aktif',w+' / '+all.length],['Tahap',STG[SS.stage]||SS.stage],['Proyek tersimpan',nProyek],['Model teks','gemma3:4b (lokal)']];
  $('stats').innerHTML='';
  items.forEach(([k,v])=>{
    const d=document.createElement('div');d.className='stat';
    const s=document.createElement('small');s.textContent=k;
    const b=document.createElement('b');b.textContent=v;
    d.appendChild(s);d.appendChild(b);$('stats').appendChild(d);
  });
}
function ui(){
  cards($('ag1'));cards($('ag2'));stats();renderProd();renderStudio();
  const ok=SS&&SS.naskah;
  $('pz').style.display=ok?'block':'none';$('pz-empty').style.display=ok?'none':'block';
  const perlu=SS&&SS.stage==='selesai'&&!(SS.prod&&SS.prod.status==='done');
  $('bd').textContent=perlu?'1':'0';
}
/* ===== Proyek Konten: tersimpan permanen di database, ada detail dan aksi ===== */
const PST={riset:['Riset tren','bekerja'],menunggu_ide:['Menunggu pilihan ide','siap'],menulis:['Menulis naskah','bekerja'],naskah_siap:['Naskah siap','siap'],produksi:['Produksi video','bekerja'],video_siap:['Video siap','selesai'],error:['Error','error'],terhenti:['Terhenti','error'],draft:['Draft','siap']};
const APR={belum:'Belum ada',ide_menunggu:'Ide menunggu persetujuan',ide_disetujui:'Ide disetujui',naskah_menunggu:'Naskah menunggu persetujuan',naskah_disetujui:'Naskah disetujui',video_menunggu:'Video menunggu persetujuan'};
const PLAT=['TikTok','YouTube Shorts','Instagram Reels','Facebook Reels'];
let PID='',PQ={q:'',st:'',ar:'aktif'},pendSave={},saveTmr=null,lastPid='',PREQ=0;
async function api(u,o){try{const r=await fetch(u,o);let d=null;try{d=await r.json()}catch(e){}return{ok:r.ok,status:r.status,d}}catch(e){return{ok:false,status:0,d:null}}}
const jsend=(u,b,m)=>api(u,{method:m||'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(b||{})});
const fmt=t=>t?String(t).replace('T',' ').slice(0,16):'';
function mk(tag,cls,text){const e=document.createElement(tag);if(cls)e.className=cls;if(text!==undefined&&text!==null)e.textContent=text;return e}
function pill(status){const p=PST[status]||[status,'siap'];return mk('span','pill '+p[1],p[0])}
async function hitungProyek(){const r=await api('/api/projects?arsip=aktif');if(r.ok&&Array.isArray(r.d)){nProyek=r.d.length;stats()}}
function loadProyek(){return renderList()}

function buildProyek(){
  const st=document.createElement('style');
  st.textContent=`.ptool{display:flex;gap:10px;flex-wrap:wrap;margin-bottom:14px}
.ptool input,.ptool select{margin:0;width:auto;flex:1;min-width:150px;background:var(--panel);border:1px solid var(--line);color:var(--tx);border-radius:8px;padding:9px;font:inherit}
.ptool input{flex:3;min-width:220px}
.pgrid{display:grid;grid-template-columns:repeat(auto-fill,minmax(300px,1fr));gap:14px}
.pc{background:var(--panel);border:1px solid var(--line);border-radius:14px;padding:14px;cursor:pointer;display:flex;flex-direction:column;gap:7px}
.pc:hover{border-color:var(--acc)}.pc.arsip{opacity:.65}
.pc h3{font-size:15px;margin:0;word-break:break-word}
.pmeta{color:var(--mut);font-size:12px}
.pbadge{display:inline-block;font-size:11px;background:var(--line);color:var(--tx);border-radius:6px;padding:2px 7px;margin:0 6px 4px 0}
.pdet .panel{margin-bottom:14px}
.pdet .g2{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:10px;margin-bottom:10px}
.pdet label{display:block;font-size:12px;color:var(--mut);margin-bottom:3px}
.pdet input,.pdet textarea{width:100%;margin:0;background:var(--bg);border:1px solid var(--line);color:var(--tx);border-radius:8px;padding:9px;font:inherit;font-size:13px}
.pdet textarea{resize:vertical;min-height:90px}
.pdet details{margin-top:8px}.pdet summary{cursor:pointer;color:var(--mut);font-size:13px}
.pdet video{width:100%;max-width:300px;border-radius:12px;background:#000;display:block;margin-bottom:8px}
.tl{max-height:320px;overflow:auto;font-size:12px}
.tl div{padding:5px 0;border-bottom:1px solid var(--line);color:var(--mut)}
.tl b{color:var(--acc);margin-right:6px}.tl i{font-style:normal;color:var(--tx);font-weight:600;margin-right:6px}
.scr{display:flex;gap:10px;padding:7px 0;border-bottom:1px solid var(--line);font-size:13px}
.scr b{color:var(--acc);flex:none;width:22px}.scr small{display:block;color:var(--mut)}
button.dng{background:#d64560}
.psv{font-size:12px;color:var(--mut);align-self:center}.psv.err{color:#ff6b8b}`;
  document.head.appendChild(st);
  $('v-proyek').innerHTML='<div id="prj"></div>';
}

async function renderList(){
  const root=$('prj');PID='';
  if(!$('prq')){
    root.innerHTML='';
    const t=mk('div','ptool');
    const q=mk('input');q.id='prq';q.placeholder='Cari proyek (nama, niche, isi naskah, caption)...';q.value=PQ.q;
    const s=mk('select');s.id='prs';
    [['','Semua status']].concat(Object.entries(PST).map(([k,v])=>[k,v[0]])).forEach(([v,l])=>{const o=mk('option',null,l);o.value=v;s.appendChild(o)});
    s.value=PQ.st;
    const a=mk('select');a.id='pra';
    [['aktif','Proyek aktif'],['arsip','Diarsipkan'],['semua','Semua']].forEach(([v,l])=>{const o=mk('option',null,l);o.value=v;a.appendChild(o)});
    a.value=PQ.ar;
    let tm=null;
    q.oninput=()=>{PQ.q=q.value;clearTimeout(tm);tm=setTimeout(isiList,250)};
    s.onchange=()=>{PQ.st=s.value;isiList()};a.onchange=()=>{PQ.ar=a.value;isiList()};
    t.appendChild(q);t.appendChild(s);t.appendChild(a);t.appendChild(btn('Proyek baru',()=>go('kantor')));
    root.appendChild(t);
    const g=mk('div','pgrid');g.id='prl';root.appendChild(g);
  }
  await isiList();
}
async function isiList(){
  if(!$('prl'))return;
  const my=++PREQ;
  const r=await api('/api/projects?q='+encodeURIComponent(PQ.q)+'&status='+encodeURIComponent(PQ.st)+'&arsip='+PQ.ar);
  const g=$('prl');if(!g||my!==PREQ)return;
  g.innerHTML='';
  if(!r.ok||!Array.isArray(r.d)){g.appendChild(mk('div','mut','Gagal memuat proyek. Pastikan server berjalan.'));return}
  if(!PQ.q&&!PQ.st&&PQ.ar==='aktif'){nProyek=r.d.length;stats()}
  if(!r.d.length){g.appendChild(mk('div','mut',(PQ.q||PQ.st||PQ.ar!=='aktif')?'Tidak ada proyek yang cocok.':'Belum ada proyek. Buka Kantor virtual lalu tekan "Mulai riset tren" untuk membuat proyek pertama.'));return}
  r.d.forEach(p=>g.appendChild(kartuProyek(p)));
}
function kartuProyek(p){
  const c=mk('div','pc'+(p.archived?' arsip':''));
  const h=mk('div');h.style.cssText='display:flex;justify-content:space-between;gap:8px;align-items:flex-start';
  h.appendChild(mk('h3',null,p.name||'(tanpa nama)'));h.appendChild(pill(p.status));c.appendChild(h);
  c.appendChild(mk('div','pmeta',[p.niche,p.platform].filter(Boolean).join(' · ')||'Niche belum diisi'));
  const b=mk('div');
  if(p.has_script)b.appendChild(mk('span','pbadge','Naskah'));
  if(p.scenes)b.appendChild(mk('span','pbadge',p.scenes+' adegan'));
  if(p.has_video)b.appendChild(mk('span','pbadge','Video'));
  if(p.schedule)b.appendChild(mk('span','pbadge','Jadwal '+fmt(p.schedule)));
  if(p.aktif)b.appendChild(mk('span','pbadge','Sedang dibuka'));
  if(p.archived)b.appendChild(mk('span','pbadge','Arsip'));
  c.appendChild(b);c.appendChild(mk('div','pmeta','Diperbarui '+fmt(p.updated_at)));
  c.onclick=()=>renderDetail(p.id);
  return c;
}

/* simpan otomatis perubahan di halaman detail */
function autosave(key,val){
  pendSave[key]=val;
  const sv=$('psv');if(sv){sv.className='psv';sv.textContent='Menyimpan...'}
  clearTimeout(saveTmr);saveTmr=setTimeout(flushSave,700);
}
async function flushSave(){
  clearTimeout(saveTmr);
  const id=PID;if(!id||!Object.keys(pendSave).length)return;
  const body=pendSave;pendSave={};
  const r=await jsend('/api/projects/'+id,body,'PATCH');
  const sv=$('psv');
  if(r.ok){if(sv){sv.className='psv';sv.textContent='Tersimpan '+new Date().toLocaleTimeString('id-ID')}}
  else{pendSave=Object.assign(body,pendSave);if(sv){sv.className='psv err';sv.textContent='Gagal menyimpan. Coba lagi sebentar.'}}
}
function fld(label,key,val,type){
  const w=mk('div');w.appendChild(mk('label',null,label));
  const i=mk(type==='area'?'textarea':'input');
  if(type&&type!=='area')i.type=type;
  i.value=val||'';i.oninput=()=>autosave(key,i.value);
  w.appendChild(i);return{w,i};
}
function panel(judul,ket){const p=mk('div','panel');p.appendChild(mk('div','ah',judul));if(ket)p.appendChild(mk('div','mut',ket));return p}

async function aksiBuka(id,tujuan){
  await flushSave();
  const r=await jsend('/api/projects/'+id+'/buka');
  if(!r.ok){alert((r.d&&r.d.msg)||'Gagal membuka proyek.');return}
  await tick();go(tujuan);
}
async function renderDetail(id){
  const root=$('prj');PID=id;
  const r=await api('/api/projects/'+id);
  if(!r.ok){PID='';alert((r.d&&r.d.msg)||'Proyek tidak ditemukan.');root.innerHTML='';return renderList()}
  const p=r.d;
  root.innerHTML='';
  const wrap=mk('div','pdet');
  const hd=mk('div','row');hd.style.marginBottom='12px';
  hd.appendChild(btn('← Semua proyek',async()=>{await flushSave();root.innerHTML='';renderList()},'sec'));
  hd.appendChild(pill(p.status));if(p.archived)hd.appendChild(mk('span','pbadge','Arsip'));
  const sv=mk('span','psv','Perubahan tersimpan otomatis');sv.id='psv';hd.appendChild(sv);
  wrap.appendChild(hd);

  const pi=panel('Info proyek');
  const g=mk('div','g2');
  const dl=mk('datalist');dl.id='plat';PLAT.forEach(x=>{const o=mk('option');o.value=x;dl.appendChild(o)});
  const fn=fld('Nama proyek','name',p.name),fnc=fld('Niche','niche',p.niche),fa=fld('Target audiens','audience',p.audience),fp=fld('Platform','platform',p.platform),fs=fld('Jadwal publikasi','schedule',p.schedule,'datetime-local');
  fp.i.setAttribute('list','plat');
  [fn,fnc,fa,fp,fs].forEach(f=>g.appendChild(f.w));pi.appendChild(g);pi.appendChild(dl);
  const fc=fld('Caption','caption',p.caption,'area');fc.i.style.minHeight='70px';pi.appendChild(fc.w);
  const fh=fld('Hashtag','hashtags',p.hashtags);fh.w.style.marginTop='10px';pi.appendChild(fh.w);
  const ap=mk('div','pmeta','Status persetujuan: '+(APR[p.approval_status]||p.approval_status)+' · Dibuat '+fmt(p.created_at)+' · Diperbarui '+fmt(p.updated_at));ap.style.marginTop='10px';pi.appendChild(ap);
  if(p.error&&(p.status==='error'||p.status==='terhenti'))pi.appendChild(mk('div','pmeta','Catatan error: '+p.error));
  wrap.appendChild(pi);

  const pr=panel('Ide terpilih dan hasil riset');
  pr.appendChild(fld('Ide terpilih','selected_idea',p.selected_idea).w);
  const rd=p.research_data&&typeof p.research_data==='object'?p.research_data:null;
  if(rd&&rd.rekomendasi){const d=mk('details');d.appendChild(mk('summary',null,'Rekomendasi topik dari tim riset'));const pre=mk('pre',null,rd.rekomendasi);d.appendChild(pre);pr.appendChild(d)}
  if(rd&&rd.tren){const d=mk('details');d.appendChild(mk('summary',null,'Data tren mentah'));const pre=mk('pre',null,(typeof rd.tren==='string'?rd.tren:JSON.stringify(rd.tren,null,1)).slice(0,6000));d.appendChild(pre);pr.appendChild(d)}
  if(!rd)pr.appendChild(mk('div','mut','Belum ada data riset.'));
  wrap.appendChild(pr);

  const pn=panel('Naskah');
  const fsn=fld('','script',p.script,'area');fsn.i.rows=12;pn.appendChild(fsn.w);
  if(p.script){const r2=mk('div','row');const a=mk('a','btn','Unduh naskah .md');a.href='/api/projects/'+id+'/naskah';r2.appendChild(a);pn.appendChild(r2)}
  wrap.appendChild(pn);

  const ps=panel('Storyboard dan karakter',(p.storyboard||[]).length?'Edit adegan di Studio Video.':'Belum ada storyboard. Dibuat otomatis di Studio Video saat naskah siap.');
  (p.storyboard||[]).forEach((s,i)=>{const row=mk('div','scr');row.appendChild(mk('b',null,String(i+1)));const d=mk('div');d.appendChild(mk('span',null,s.teks));d.appendChild(mk('small',null,s.karakter+' · '+s.visual));row.appendChild(d);ps.appendChild(row)});
  if(p.script){const r2=mk('div','row');r2.appendChild(btn('Buka di Studio Video',()=>aksiBuka(id,'studio'),'sec'));ps.appendChild(r2)}
  wrap.appendChild(ps);

  const pv=panel('Hasil video');
  if(p.video_ada){const v=mk('video');v.controls=true;v.src='/api/projects/'+id+'/video?t='+Date.now();pv.appendChild(v);const a=mk('a','btn','Unduh .mp4');a.href='/api/projects/'+id+'/video?unduh=1';pv.appendChild(a)}
  else pv.appendChild(mk('div','mut',p.final_video?'Berkas video tidak ditemukan di penyimpanan.':'Video belum dibuat.'));
  wrap.appendChild(pv);

  const pb=panel('Berkas tersimpan');
  if(!(p.assets||[]).length)pb.appendChild(mk('div','mut','Belum ada berkas.'));
  (p.assets||[]).forEach(a=>{const row=mk('div','scr');row.appendChild(mk('b',null,'•'));const d=mk('div');d.appendChild(mk('span',null,a.path));d.appendChild(mk('small',null,a.kind+' · '+fmt(a.created_at)));row.appendChild(d);pb.appendChild(row)});
  wrap.appendChild(pb);

  const pa=panel('Riwayat aktivitas');const tl=mk('div','tl');
  (p.activity||[]).slice().reverse().forEach(a=>{const d=mk('div');d.appendChild(mk('b',null,fmt(a.ts)));if(a.agent)d.appendChild(mk('i',null,a.agent));d.appendChild(document.createTextNode(a.message));tl.appendChild(d)});
  if(!(p.activity||[]).length)tl.appendChild(mk('div',null,'Belum ada aktivitas.'));
  pa.appendChild(tl);wrap.appendChild(pa);

  const ac=mk('div','row');
  ac.appendChild(btn('Buka di Pusat persetujuan',()=>aksiBuka(id,'persetujuan')));
  ac.appendChild(btn('Duplikasi',async()=>{await flushSave();const x=await jsend('/api/projects/'+id+'/duplikat');if(x.ok&&x.d&&x.d.ok){hitungProyek();renderDetail(x.d.id)}else alert('Gagal menduplikasi proyek.')},'sec'));
  ac.appendChild(btn(p.archived?'Pulihkan dari arsip':'Arsipkan',async()=>{await flushSave();const x=await jsend('/api/projects/'+id+'/arsip',{arsip:!p.archived});if(x.ok){hitungProyek();renderDetail(id)}else alert((x.d&&x.d.msg)||'Gagal mengubah arsip.')},'sec'));
  ac.appendChild(btn('Hapus proyek',async()=>{
    if(!confirm('Hapus proyek "'+(p.name||'tanpa nama')+'"?\n\nRiwayat dan data proyek dihapus dari database. Berkas video dan naskahnya dipindahkan ke folder output/_sampah, tidak dihapus permanen.'))return;
    pendSave={};clearTimeout(saveTmr);
    const x=await api('/api/projects/'+id+'?konfirmasi=1',{method:'DELETE'});
    if(x.ok){PID='';hitungProyek();await tick();root.innerHTML='';renderList()}else alert((x.d&&x.d.msg)||'Gagal menghapus proyek.');
  },'dng'));
  wrap.appendChild(ac);
  root.appendChild(wrap);
}
async function tick(){try{SS=await (await fetch('/api/state')).json();if(SS.pid!==lastPid){lastPid=SS.pid;hitungProyek()}ui()}catch(e){}}

build();
go(NAV.some(x=>x[0]===location.hash.slice(1))?location.hash.slice(1):'ringkasan');
hitungProyek();tick();setInterval(tick,2000);