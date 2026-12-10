(function(){
const v=document.getElementById('v-proyek');if(!v)return;
const css=document.createElement('style');
css.textContent='.pc{background:var(--line);padding:10px;border-radius:10px;margin-bottom:8px;cursor:pointer}.pc.on{outline:2px solid var(--acc)}.pc b{display:block;font-size:13px}.pc small{display:block;letter-spacing:0;font-size:11px;color:var(--mut)}.tabs{display:flex;gap:6px;margin:10px 0;flex-wrap:wrap}select{width:100%;background:var(--bg);color:var(--tx);border:1px solid var(--line);border-radius:8px;padding:9px;margin:6px 0}';
document.head.appendChild(css);
v.innerHTML='<div class="wrap"><div class="panel"><div class="ah">Proyek konten</div><input id="pq" placeholder="Cari proyek..."><select id="ps"></select><label class="ck"><input type="checkbox" id="pa">Tampilkan arsip</label><div id="pl"></div></div><div class="panel" id="pd"><div class="mut">Pilih proyek di kiri.</div></div></div>';
const ST=['','berjalan','memilih topik','menunggu persetujuan','membuat video','video siap','gagal','draf'];
ST.forEach(s=>{const o=document.createElement('option');o.value=s;o.textContent=s||'Semua status';document.getElementById('ps').appendChild(o)});
const jx=(u,m)=>fetch(u,{method:m||'GET'}).then(r=>r.json());
const tg=s=>String(s||'').replace('T',' ');
let cur='',tab='Ringkasan';

async function muat(){
  try{
    const u='/api/p/list?cari='+encodeURIComponent($('pq').value)+'&status='+encodeURIComponent($('ps').value)+'&arsip='+($('pa').checked?1:0);
    const d=await jx(u),box=$('pl');box.innerHTML='';
    if(!d.length)box.appendChild(txt('Belum ada proyek.','mut'));
    d.forEach(p=>{
      const e=document.createElement('div');e.className='pc'+(p.id===cur?' on':'');
      const b=document.createElement('b');b.textContent=p.nama;
      const s=document.createElement('small');s.textContent=p.status+(p.video?' · ada video':'')+' · '+tg(p.dibuat);
      e.appendChild(b);e.appendChild(s);e.onclick=()=>{cur=p.id;tab='Ringkasan';detail();muat()};box.appendChild(e);
    });
  }catch(e){}
}
async function detail(){
  if(!cur)return;
  const d=await jx('/api/p/'+cur),p=$('pd');p.innerHTML='';
  if(d.error){p.appendChild(txt('Proyek tidak ditemukan.','mut'));return}
  p.appendChild(txt(d.nama,'ah'));
  p.appendChild(txt(d.status+' · dibuat '+tg(d.dibuat)+' · diubah '+tg(d.diubah),'mut'));
  const r=document.createElement('div');r.className='row';
  r.appendChild(btn('Buka di Pusat persetujuan',async()=>{const x=await jx('/api/p/'+cur+'/buka','POST');if(x.ok){go('persetujuan')}else alert(x.pesan||'Gagal membuka.')}));
  r.appendChild(btn('Duplikasi',async()=>{const x=await jx('/api/p/'+cur+'/duplikat','POST');if(x.ok){cur=x.id;await muat();detail()}},'sec'));
  r.appendChild(btn(d.arsip?'Aktifkan lagi':'Arsipkan',async()=>{await jx('/api/p/'+cur+'/arsip','POST');cur='';p.innerHTML='';muat()},'sec'));
  r.appendChild(btn('Hapus',async()=>{if(!confirm('Hapus proyek ini beserta file videonya? Tidak bisa dibatalkan.'))return;const x=await jx('/api/p/'+cur+'/hapus','POST');if(!x.ok)alert(x.pesan||'Gagal menghapus.');cur='';p.innerHTML='';muat()},'sec'));
  p.appendChild(r);
  const t=document.createElement('div');t.className='tabs';
  ['Ringkasan','Riset','Naskah','Video','Aktivitas'].forEach(n=>t.appendChild(btn(n,()=>{tab=n;detail()},n===tab?'':'sec')));
  p.appendChild(t);
  if(tab==='Video'){
    if(d.video){
      const vd=document.createElement('video');vd.controls=true;vd.src='/api/p/'+cur+'/video?t='+Date.now();
      vd.style.cssText='width:100%;max-width:340px;border-radius:12px;background:#000;display:block';p.appendChild(vd);
      const a=document.createElement('a');a.className='btn';a.href='/api/p/'+cur+'/video?unduh=1';a.textContent='Unduh .mp4';a.style.marginTop='10px';p.appendChild(a);
    }else p.appendChild(txt('Belum ada video untuk proyek ini.','mut'));
    return;
  }
  const pre=document.createElement('pre');
  if(tab==='Ringkasan')pre.textContent='Topik: '+(d.topik||'-')+'\nNiche: '+(d.niche||'-')+'\nStatus: '+d.status;
  else if(tab==='Riset')pre.textContent=d.rekomendasi||'Belum ada data riset.';
  else if(tab==='Naskah')pre.textContent=d.naskah||'Belum ada naskah.';
  else pre.textContent=(d.aktivitas||[]).map(a=>a.waktu+'  '+a.pesan).join('\n')||'Belum ada aktivitas.';
  p.appendChild(pre);
  if(tab==='Naskah'&&d.naskah){const a=document.createElement('a');a.className='btn';a.href='/api/p/'+cur+'/naskah';a.textContent='Unduh naskah .md';a.style.marginTop='10px';p.appendChild(a)}
}
$('pq').oninput=muat;$('ps').onchange=muat;$('pa').onchange=muat;
const nb=document.getElementById('n_proyek');if(nb)nb.addEventListener('click',muat);
muat();setInterval(()=>{if(v.classList.contains('on'))muat()},4000);
})();