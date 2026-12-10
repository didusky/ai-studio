const W=1000,H=800;
const cv=document.getElementById('cv'),ctx=cv.getContext('2d');
cv.width=W*2;cv.height=H*2;
const $=id=>document.getElementById(id);
const rnd=(a,b)=>a+Math.random()*(b-a);
const pick=a=>a[Math.floor(Math.random()*a.length)];

const AG=[
{id:'peneliti_tren',nama:'Rika',role:'Peneliti Tren',shirt:'#4da3ff',shirt2:'#3a82cc',hair:'#3b2a20',skin:'#f2c9a0',work:'Menyisir tren'},
{id:'manajer',nama:'Bimo',role:'Manajer Studio',shirt:'#ffb84d',shirt2:'#cc923a',hair:'#222222',skin:'#e0ac82',work:'Memilih topik'},
{id:'peneliti_fakta',nama:'Sari',role:'Peneliti Fakta',shirt:'#3ddc97',shirt2:'#2fb077',hair:'#5a2d1b',skin:'#f2c9a0',work:'Mengecek fakta'},
{id:'penulis',nama:'Dito',role:'Penulis Naskah',shirt:'#c58bff',shirt2:'#9a6ccc',hair:'#1c1c1c',skin:'#d99b73',work:'Menulis naskah'},
{id:'editor',nama:'Maya',role:'Editor Kualitas',shirt:'#ff6b8b',shirt2:'#cc5570',hair:'#2b1b3a',skin:'#f2c9a0',work:'Menyunting'},
/* ruang Studio Video (lantai bawah) */
{id:'voice',nama:'Doni',role:'Voice Over',shirt:'#ffd166',shirt2:'#cca652',hair:'#2a1d12',skin:'#d99b73',work:'Merekam suara',
  studio:1,kind:'mic',keys:['doni','suara'],dx:150,cheer:{x:320,y:772,dir:1}},
{id:'video',nama:'Vina',role:'Video Editor',shirt:'#2ee6b0',shirt2:'#23b88d',hair:'#1a1a2e',skin:'#f2c9a0',work:'Merakit video',
  studio:1,kind:'edit',keys:['vina'],dx:560,cheer:{x:470,y:772,dir:-1}}];
AG.forEach((a,i)=>{
  if(a.studio){a.oy=330;a.sx=a.dx-30;}
  else{a.oy=0;a.dx=100+i*150;a.sx=a.dx-30;}
  Object.assign(a,{x:a.studio?rnd(300,600):rnd(780,960),y:a.studio?rnd(750,780):rnd(440,500),dir:-1,pose:'stand',ph:rnd(0,6),steps:[],cur:null,w:0,
    base:'',prev:'idle',st:'idle',talking:false,ct:1,line:'',carry:false,arrived:false});
});
const MEET=[{x:370,y:500,dir:1},{x:450,y:488,dir:1},{x:540,y:500,dir:-1},{x:395,y:572,dir:1},{x:510,y:572,dir:-1}];
const SPOTS=[{x:120,y:470},{x:250,y:520},{x:690,y:480},{x:730,y:550},{x:870,y:455},{x:935,y:480},{x:880,y:412},{x:70,y:540},{x:610,y:455}];
const SSPOTS=[{x:330,y:765},{x:430,y:775},{x:620,y:772},{x:880,y:770},{x:250,y:775},{x:520,y:765}];
const DOOR=740;               // x pintu antara kantor dan studio
const CH_IDLE=['Ngopi dulu yuk','Ada ide apa hari ini?','Semangat belajarnya!','Siap kerja!','Hari ini topik apa ya?'];
const CH_STUDIO=['Mic sudah dicek.','Suaranya sudah pas?','Tinggal render.','Siap ambil suara!','Visualnya keren nih.'];
const CH_MEET=['Topik ini seru!','Cocok buat pemula.','Sumbernya perlu dicek.','Hook-nya harus kuat.','Pakai analogi aja?','Setuju!','Jangan janji hasil instan ya.'];
const CHEER=['Naskahnya jadi!','Mantap!','Yuk dicek bos!'];
const nextIdx=i=>i===0?1:i===2?3:i===3?4:i===4?5:i===5?6:-1;
let S=null,prevStage='',T=0,last=performance.now(),confetti_=[];

function rr(x,y,w,h,r){ctx.beginPath();ctx.moveTo(x+r,y);ctx.arcTo(x+w,y,x+w,y+h,r);ctx.arcTo(x+w,y+h,x,y+h,r);ctx.arcTo(x,y+h,x,y,r);ctx.arcTo(x,y,x+w,y,r);ctx.closePath()}
function limb(x1,y1,x2,y2,w,col){ctx.strokeStyle=col;ctx.lineWidth=w;ctx.lineCap='round';ctx.beginPath();ctx.moveTo(x1,y1);ctx.lineTo(x2,y2);ctx.stroke()}
function ell(x,y,rx,ry,col){ctx.fillStyle=col;ctx.beginPath();ctx.ellipse(x,y,rx,ry,0,0,6.2832);ctx.fill()}
function fit(t,mw){if(ctx.measureText(t).width<=mw)return t;while(t.length>1&&ctx.measureText(t+'…').width>mw)t=t.slice(0,-1);return t+'…'}

/* ===== perilaku agent ===== */
const walkY=a=>432+a.oy;
// rute lewat pintu bila pindah ruangan (kantor <-> studio)
function route(fromY,toStudio,carry){
  const inS=fromY>=620;let r=[];
  if(toStudio&&!inS)r=[{x:DOOR,y:585},{x:DOOR,y:750}];
  else if(!toStudio&&inS)r=[{x:DOOR,y:750},{x:DOOR,y:585}];
  if(carry)r.forEach(s=>s.carry=true);
  return r;
}
function setBase(a,base,pre){
  a.base=base;a.steps=[];a.cur=null;a.carry=false;a.talking=false;a.line='';
  const i=AG.indexOf(a);
  if(pre)a.steps.push(...pre);
  else if(a.y<415+a.oy&&a.y>=(a.studio?620:0))a.steps.push({x:a.x,y:walkY(a)});
  const ly=a.steps.length?a.steps[a.steps.length-1].y:a.y;
  a.steps.push(...route(ly,!!a.studio));
  if(base==='desk'){a.steps.push({x:a.sx,y:walkY(a)},{x:a.sx,y:392+a.oy,pose:'type',dir:1,wait:1e9});}
  else if(base==='meet'&&!a.studio){const m=MEET[i];a.steps.push({x:m.x,y:m.y,dir:m.dir,pose:'chat',wait:1e9});}
  else if(base==='cheer'){const m=a.studio?a.cheer:MEET[i];a.steps.push({x:m.x,y:m.y,dir:m.dir,pose:'cheer',wait:1e9,bubble:pick(CHEER)});}
}
function wanderStep(a){
  const sp=pick(a.studio?SSPOTS:SPOTS);
  a.steps.push({x:sp.x+rnd(-14,14),y:sp.y+rnd(-10,10),dir:Math.random()<.5?1:-1,pose:Math.random()<.65?'chat':'stand',wait:rnd(4,9)});
}
function stepAgent(a,dt){
  a.ph+=dt;
  if(!a.cur){
    if(a.steps.length){a.cur=a.steps.shift();a.w=a.cur.wait||0;a.arrived=false;a.carry=!!a.cur.carry;}
    else{if(a.base==='wander')wanderStep(a);else if(a.pose==='walk')a.pose='stand';return}
  }
  const s=a.cur,dx=s.x-a.x,dy=s.y-a.y,d=Math.hypot(dx,dy);
  if(d>2){
    const k=Math.min(1,(s.speed||88)*dt/d);a.x+=dx*k;a.y+=dy*k;
    if(Math.abs(dx)>1)a.dir=dx>0?1:-1;
    a.pose='walk';
  }else{
    a.x=s.x;a.y=s.y;
    if(!a.arrived){a.arrived=true;a.line=s.bubble||'';if(s.dir)a.dir=s.dir;a.talking=false;a.ct=rnd(.4,2);}
    a.pose=s.pose||'stand';
    if(s.pose==='chat'){
      a.ct-=dt;
      if(a.ct<=0){a.talking=!a.talking;a.ct=a.talking?rnd(2.5,4):rnd(1.5,3.5);a.line=a.talking?pick(a.studio?CH_STUDIO:a.base==='meet'?CH_MEET:CH_IDLE):'';}
      a.pose=a.talking?'talk':'stand';
    }
    a.w-=dt;
    if(a.w<=0){a.cur=null;if(s.carry===false||(!a.steps.length))a.carry=false;}
  }
}
// status karyawan dari server; Doni/Vina dicari lewat beberapa kemungkinan nama kunci
function stOf(a,s){
  const m=s.status||{};
  if(m[a.id]!==undefined)return m[a.id]||'idle';
  if(a.keys)for(const k of Object.keys(m)){const kk=k.toLowerCase();if(a.keys.some(w=>kk.includes(w)))return m[k]||'idle'}
  return 'idle';
}
function applyState(s){
  S=s;
  AG.forEach((a,i)=>{
    const st=stOf(a,s);
    let base;
    if(st==='working')base='desk';
    else if(a.studio)base=s.stage==='selesai'?'cheer':'wander';
    else if(s.stage==='selesai')base='cheer';
    else if(s.stage==='pilih'||st==='done')base='meet';
    else base='wander';
    let pre=null;
    if(a.prev==='working'&&st==='done'){
      const n=nextIdx(i);
      if(n>=0){const b=AG[n];
        pre=[{x:a.x,y:walkY(a),carry:true},
             ...route(walkY(a),!!b.studio,true),
             {x:b.dx+10,y:walkY(b),dir:-1,pose:'stand',carry:true,wait:2.4,bubble:'Nih hasilku, '+b.nama+'!'},
             {x:b.dx+10,y:walkY(b),pose:'stand',carry:false,wait:.3}];}
    }
    if(base!==a.base||pre)setBase(a,base,pre);
    a.prev=st;a.st=st;
  });
  if(s.stage==='selesai'&&prevStage!=='selesai')spawnConfetti();
  prevStage=s.stage;
}
function spawnConfetti(){
  const cols=['#7c8cff','#3ddc97','#ffb84d','#ff6b8b','#c58bff','#4da3ff'];
  for(let i=0;i<140;i++)confetti_.push({x:rnd(0,W),y:-rnd(0,220),vx:rnd(-30,30),vy:rnd(60,140),c:pick(cols),r:rnd(0,6)});
}

/* ===== gambar karakter ===== */
function drawChar(a){
  const c=ctx,P=a.pose,ph=a.ph,PANT='#2b3050';
  c.save();c.translate(a.x,a.y);c.scale(a.dir,1);
  ell(0,2,17,5,'rgba(0,0,0,.28)');
  const hand=(x,y)=>ell(x,y,3.6,3.6,a.skin);
  const head=(hx,hy,mo)=>{
    ell(hx,hy,11,11,a.skin);
    c.fillStyle=a.hair;c.beginPath();c.arc(hx,hy-1,11.6,Math.PI,2*Math.PI);c.closePath();c.fill();
    rr(hx-11.6,hy-2,5,11,2);c.fill();
    ell(hx+5,hy+2,1.7,1.7,'#222');
    if(mo){ell(hx+6,hy+7,2,2.2,'#7a2b2b')}
    else{c.strokeStyle='#7a2b2b';c.lineWidth=1.2;c.beginPath();c.moveTo(hx+4,hy+7);c.lineTo(hx+8,hy+7);c.stroke()}
    if(a.kind){ // headphone
      c.strokeStyle='#1d1f2e';c.lineWidth=2.6;c.beginPath();c.arc(hx,hy-2,12.6,Math.PI,2*Math.PI);c.stroke();
      ell(hx-1,hy+1,3.4,5,a.kind==='mic'?'#ff5c7a':'#1d1f2e');
    }
  };
  if(P==='type'){
    const ty=Math.sin(ph*16)*2,tx=Math.sin(ph*11)*2;
    limb(0,-24,16,-24,8,PANT);limb(16,-24,16,-2,7,PANT);
    limb(2,-44,24+tx,-38+ty,5,a.shirt2);hand(24+tx,-38+ty);
    c.fillStyle=a.shirt;rr(-9,-52,18,30,6);c.fill();
    head(3,-64+Math.sin(ph*3)*.6,a.kind==='mic'?(Math.sin(ph*13)>0?1:0):0);
    limb(2,-44,29-tx,-38-ty,5,a.shirt);hand(29-tx,-38-ty);
  }else{
    let lA=-3,lB=5,bk=[-3,-27],fr=[5,-27],bob=0,mo=0;
    if(P==='walk'){const s=Math.sin(ph*10);lA=s*10;lB=-s*10;bob=-Math.abs(Math.cos(ph*10))*2;bk=[-s*9,-28];fr=[s*9,-28];}
    else if(P==='cheer'){bob=-Math.abs(Math.sin(ph*6))*9;bk=[-12,-74+Math.sin(ph*10)*4];fr=[12,-74-Math.sin(ph*10)*4];mo=1;}
    else if(P==='talk'){fr=[18+Math.sin(ph*6)*3,-48+Math.sin(ph*8)*5];mo=Math.sin(ph*14)>0?1:0;}
    else bob=Math.sin(ph*2)*.6;
    if(a.carry)fr=[15,-36];
    limb(0,-26+bob,lA,0,7,PANT);limb(0,-26+bob,lB,0,7,PANT);
    limb(0,-46+bob,bk[0],bk[1]+bob,5,a.shirt2);hand(bk[0],bk[1]+bob);
    c.fillStyle=a.shirt;rr(-9,-52+bob,18,30,6);c.fill();
    head(2,-64+bob,mo);
    limb(0,-46+bob,fr[0],fr[1]+bob,5,a.shirt);hand(fr[0],fr[1]+bob);
    if(a.carry){c.fillStyle='#fff';rr(fr[0]-3,fr[1]+bob-14,13,17,2);c.fill();
      c.fillStyle='#9aa0c8';c.fillRect(fr[0]-1,fr[1]+bob-10,9,1.5);c.fillRect(fr[0]-1,fr[1]+bob-6,9,1.5);}
  }
  c.restore();
}
function bubble(x,y,text){
  const c=ctx;c.font='600 11px system-ui,sans-serif';
  const w=Math.min(190,c.measureText(text).width+18),t=fit(text,w-12);
  c.fillStyle='#fff';rr(x-w/2,y-22,w,22,9);c.fill();
  c.beginPath();c.moveTo(x-5,y-1);c.lineTo(x+5,y-1);c.lineTo(x,y+6);c.closePath();c.fill();
  c.fillStyle='#222';c.textAlign='center';c.fillText(t,x,y-7);c.textAlign='start';
}
function tagAndBubble(a){
  const c=ctx;
  c.font='700 10px system-ui,sans-serif';
  const w=c.measureText(a.nama).width+26;
  c.fillStyle=a.shirt;rr(a.x-w/2,a.y-92,w,15,7);c.fill();
  ell(a.x-w/2+8,a.y-84.5,3,3,a.st==='working'?'#ff9d00':a.st==='done'?'#0a7a4a':'#555a7a');
  c.fillStyle='#0f1220';c.textAlign='center';c.fillText(a.nama,a.x+4,a.y-81.5);c.textAlign='start';
  let txt='';
  if(a.pose==='type')txt=a.work+'.'.repeat(1+Math.floor(a.ph*2)%3);
  else if(a.line)txt=a.line;
  if(txt)bubble(a.x,a.y-97,txt);
}

/* ===== ruangan ===== */
function boardLines(){
  const s=S;if(!s)return ['Menyambungkan...'];
  if(s.stage==='idle')return ['Siap kerja!','Klik "Mulai riset tren"','di panel kanan.'];
  if(s.stage==='tren')return ['Mencari tren dan ide...','Sumber: web + RSS'];
  if(s.stage==='pilih'){if(s.topics.length)return s.topics.slice(0,5).map(t=>t.n+'. '+t.teks);return ['Rekomendasi siap.','Pilih topik di panel kanan.'];}
  if(s.stage==='naskah')return ['Topik terpilih:',s.topik,'Riset > Naskah > Review'];
  if(s.stage==='selesai')return ['Naskah selesai!',s.topik,'Cek checklist, lalu upload.'];
  return ['Ada error. Cek panel kanan.'];
}
function drawRoom(t){
  const c=ctx;
  let g=c.createLinearGradient(0,0,0,230);g.addColorStop(0,'#1b2040');g.addColorStop(1,'#252c52');
  c.fillStyle=g;c.fillRect(0,0,W,230);
  c.fillStyle='#151830';c.fillRect(0,226,W,7);
  for(let y=233,i=0;y<600;y+=36,i++){c.fillStyle=i%2?'#262b47':'#2a3050';c.fillRect(0,y,W,36)}
  // jendela
  [[40,40],[790,40]].forEach(([wx,wy],k)=>{
    c.save();c.beginPath();c.rect(wx,wy,170,130);c.clip();
    const sg=c.createLinearGradient(0,wy,0,wy+130);sg.addColorStop(0,'#1c2b66');sg.addColorStop(1,'#ff9e7a');
    c.fillStyle=sg;c.fillRect(wx,wy,170,130);
    for(let j=0;j<3;j++){const cx=((t*7+j*80+k*40)%250)-40+wx;
      ell(cx,wy+40+j*25,28,9,'rgba(255,255,255,.55)');ell(cx+18,wy+34+j*25,18,8,'rgba(255,255,255,.55)');}
    c.restore();
    c.strokeStyle='#3a4066';c.lineWidth=6;c.strokeRect(wx,wy,170,130);
    c.lineWidth=3;c.beginPath();c.moveTo(wx+85,wy);c.lineTo(wx+85,wy+130);c.moveTo(wx,wy+65);c.lineTo(wx+170,wy+65);c.stroke();
  });
  // papan tulis
  c.fillStyle='#f4f6ff';rr(330,32,340,176,6);c.fill();
  c.strokeStyle='#8a90b2';c.lineWidth=6;rr(330,32,340,176,6);c.stroke();
  c.fillStyle='#8a90b2';c.fillRect(380,208,240,7);
  c.fillStyle='#4a56d6';c.font='700 13px system-ui,sans-serif';c.fillText('PAPAN IDE',346,56);
  c.fillStyle='#222';c.font='600 12px system-ui,sans-serif';
  boardLines().forEach((l,i)=>c.fillText(fit(String(l),308),346,86+i*25));
  if(S&&S.stage==='tren'){c.strokeStyle='#4a56d6';c.lineWidth=2;c.beginPath();
    for(let i=0;i<30;i++){const x=346+i*10;c.lineTo(x,150+Math.sin(t*3+i*.7)*6)}c.stroke();}
  // jam
  ell(740,75,27,27,'#f4f6ff');c.strokeStyle='#8a90b2';c.lineWidth=4;c.beginPath();c.arc(740,75,27,0,6.2832);c.stroke();
  const d=new Date(),hh=(d.getHours()%12+d.getMinutes()/60)/12*6.2832,mm=d.getMinutes()/60*6.2832;
  limb(740,75,740+Math.sin(hh)*14,75-Math.cos(hh)*14,3,'#222');limb(740,75,740+Math.sin(mm)*21,75-Math.cos(mm)*21,2,'#222');
  // counter kopi
  c.fillStyle='#c9b8a0';c.fillRect(815,300,170,10);c.fillStyle='#5a4636';c.fillRect(820,310,160,64);
  c.fillStyle='#333';rr(850,264,32,36,4);c.fill();c.fillStyle='#ff5555';c.fillRect(858,272,6,4);
  c.fillStyle='#fff';c.fillRect(930,288,10,12);c.fillRect(950,288,10,12);
  c.fillStyle='#d9c3a8';c.font='600 9px system-ui,sans-serif';c.fillText('KOPI',885,345);
  // tanaman
  c.fillStyle='#8a5a3a';rr(20,372,26,26,4);c.fill();
  ell(33,358,7,18,'#2f9e6a');ell(24,362,6,14,'#37b57a');ell(42,362,6,14,'#37b57a');
  // karpet
  ell(450,538,205,62,'#2f3560');
  drawStudio(t);
}
/* ===== Studio Video (ruang Doni & Vina) ===== */
function drawStudio(t){
  const c=ctx,Y=596;
  // lantai kayu gelap
  for(let y=690,i=0;y<H;y+=36,i++){c.fillStyle=i%2?'#241f38':'#282340';c.fillRect(0,y,W,36)}
  // dinding
  const g=c.createLinearGradient(0,Y,0,690);g.addColorStop(0,'#141830');g.addColorStop(1,'#1c2142');
  c.fillStyle=g;c.fillRect(0,Y,W,94);
  c.fillStyle='#0d1020';c.fillRect(0,Y,W,8);
  c.fillStyle='#2e3560';c.fillRect(0,688,W,5);
  // pintu (lantai kantor menerus ke studio)
  c.fillStyle='#2a3050';c.fillRect(DOOR-40,Y,80,94);
  c.strokeStyle='#4a5288';c.lineWidth=4;c.strokeRect(DOOR-40,Y+8,80,82);
  // lampu ON AIR
  const live=AG.some(a=>a.studio&&a.st==='working');
  if(live){c.shadowColor='#ff3b4e';c.shadowBlur=16}
  c.fillStyle=live?'#ff3b4e':'#3a2230';rr(DOOR-30,Y+10,60,20,5);c.fill();c.shadowBlur=0;
  c.fillStyle=live?'#fff':'#6a4a58';c.font='800 11px system-ui,sans-serif';c.textAlign='center';c.fillText('ON AIR',DOOR,Y+24);c.textAlign='start';
  // panel akustik di belakang booth Doni
  for(let r=0;r<3;r++)for(let k=0;k<9;k++){
    c.fillStyle=(r+k)%2?'#26365a':'#2d4268';rr(104+k*21,616+r*22,18,19,3);c.fill();
  }
  c.fillStyle='#8a90b2';c.font='700 9px system-ui,sans-serif';c.fillText('BOOTH REKAM',106,613);
  // neon nama studio
  c.save();c.shadowColor='#2ee6b0';c.shadowBlur=14;c.fillStyle='#2ee6b0';c.font='800 16px system-ui,sans-serif';
  c.fillText('STUDIO VIDEO',330,650);c.restore();
  c.fillStyle='#5a6196';c.font='600 10px system-ui,sans-serif';c.fillText('Suara  >  Visual  >  Render',332,668);
  // label ruang edit + potongan film
  c.fillStyle='#8a90b2';c.font='700 9px system-ui,sans-serif';c.fillText('RUANG EDIT',540,613);
  c.fillStyle='#10132a';rr(536,620,150,14,2);c.fill();
  for(let k=0;k<14;k++){c.fillStyle='#2e3560';c.fillRect(540+k*10.5,623,6,8)}
  // karpet studio
  ell(460,752,235,30,'#262c52');
  // tripod kamera + ring light
  c.strokeStyle='#4a5288';c.lineWidth=3;
  c.beginPath();c.moveTo(880,716);c.lineTo(862,786);c.moveTo(880,716);c.lineTo(898,786);c.moveTo(880,716);c.lineTo(880,788);c.stroke();
  c.strokeStyle='#fff2c6';c.lineWidth=6;c.beginPath();c.arc(880,690,23,0,6.2832);c.stroke();
  c.fillStyle='#10132a';rr(870,683,20,14,3);c.fill();ell(880,690,4,4,live?'#ff3b4e':'#3a4066');
}
function drawChair(a){
  const c=ctx;c.save();c.translate(0,a.oy);
  c.fillStyle='#3a4066';c.fillRect(a.sx-14,368,24,7);c.fillRect(a.sx-17,334,5,40);c.fillRect(a.sx-4,375,4,18);
  c.restore();
}
function drawDesk(a,t){
  const c=ctx,x=a.dx;
  c.save();c.translate(0,a.oy);
  c.fillStyle='#9a7656';c.fillRect(x-18,355,110,7);
  c.fillStyle='#6b4f3a';c.fillRect(x-14,362,102,30);
  c.fillStyle='#d9c3a8';c.font='600 9px system-ui,sans-serif';c.textAlign='center';c.fillText(a.role,x+37,381);c.textAlign='start';
  c.fillStyle='#2b3050';c.fillRect(x-6,352,26,3);
  c.fillStyle='#3a4066';c.fillRect(x+53,348,8,6);c.fillRect(x+46,353,24,3);
  const wide=a.kind==='edit',mw=wide?84:46,mx=wide?x+8:x+34,my=314;
  if(a.st==='working'){c.shadowColor=a.shirt;c.shadowBlur=16}
  c.fillStyle='#0b0e1a';c.fillRect(mx,my,mw,34);
  c.shadowBlur=0;
  c.strokeStyle=a.st==='working'?a.shirt:(a.st==='done'?'#3ddc97':'#3a4066');c.lineWidth=2.5;c.strokeRect(mx,my,mw,34);
  if(a.st==='working'){
    c.fillStyle=a.shirt;c.globalAlpha=.85;
    if(a.kind==='mic'){ // gelombang suara
      for(let k=0;k<9;k++){const h=3+Math.abs(Math.sin(t*7+k*1.3))*20;c.fillRect(mx+5+k*4.5,my+17-h/2,3,h)}
    }else if(a.kind==='edit'){ // timeline + playhead
      const rows=[[6,30,'#7c8cff'],[34,22,'#ffb84d'],[60,16,'#ff6b8b']];
      for(let j=0;j<3;j++){const y=my+6+j*9;
        c.fillStyle=rows[j][2];c.fillRect(mx+5,y,rows[j][1]+10,6);
        c.fillRect(mx+5+rows[j][1]+14,y,24-j*5,6);}
      c.fillStyle='#fff';c.fillRect(mx+5+((t*22)%(mw-12)),my+3,1.6,28);
    }else{
      for(let j=0;j<6;j++){c.fillRect(mx+5,my+5+j*5,10+((Math.sin(t*3+j*1.7)+1)/2)*24,2.5)}
    }
    c.globalAlpha=1;
  }
  else if(a.st==='done'){c.strokeStyle='#3ddc97';c.lineWidth=3;c.beginPath();c.moveTo(mx+mw/2-8,my+18);c.lineTo(mx+mw/2,my+26);c.lineTo(mx+mw/2+13,my+10);c.stroke();}
  else{c.fillStyle='#232845';for(let j=0;j<3;j++)c.fillRect(mx+5,my+7+j*8,mw-18-j*5,3)}
  if(a.kind==='mic'){ // mikrofon + pop filter di depan Doni
    c.strokeStyle='#8a90b2';c.lineWidth=2.5;c.beginPath();c.moveTo(x+2,355);c.lineTo(x+2,338);c.stroke();
    c.fillStyle='#10132a';c.beginPath();c.arc(x+2,332,7.5,0,6.2832);c.fill();
    c.strokeStyle=a.st==='working'?'#ff5c7a':'#5a6196';c.lineWidth=2;c.stroke();
  }
  c.restore();
}
function drawTable(){
  const c=ctx,x=450,y=528;
  ell(x,y+30,120,20,'rgba(0,0,0,.25)');
  c.fillStyle='#4a3626';c.fillRect(x-62,y+8,10,28);c.fillRect(x+52,y+8,10,28);
  ell(x,y+10,112,30,'#6b4f3a');ell(x,y,112,30,'#9a7656');
  c.fillStyle='#fff';rr(x-40,y-8,22,15,2);c.fill();rr(x+14,y-4,22,15,2);c.fill();
  ell(x+70,y-6,5,3,'#fff');
}
function drawSofa(){
  const c=ctx;
  c.fillStyle='#4b3f7a';rr(822,515,156,42,10);c.fill();
  c.fillStyle='#5a4d92';rr(814,540,172,30,10);c.fill();
  c.fillStyle='#4b3f7a';rr(808,522,22,50,8);c.fill();rr(970,522,22,50,8);c.fill();
}

/* ===== loop gambar ===== */
function draw(t){
  const c=ctx;c.setTransform(2,0,0,2,0,0);c.clearRect(0,0,W,H);
  drawRoom(t);
  AG.forEach(drawChair);
  const seated=a=>a.pose==='type'&&Math.abs(a.y-(392+a.oy))<3;
  AG.filter(seated).forEach(drawChar);
  AG.forEach(a=>drawDesk(a,t));
  const items=AG.filter(a=>!seated(a)).map(a=>({y:a.y,f:()=>drawChar(a)}));
  items.push({y:528,f:drawTable},{y:570,f:drawSofa});
  items.sort((p,q)=>p.y-q.y).forEach(i=>i.f());
  confetti_.forEach(p=>{c.save();c.translate(p.x,p.y);c.rotate(p.r+T*4);c.fillStyle=p.c;c.fillRect(-3,-2,6,4);c.restore()});
  AG.forEach(tagAndBubble);
}
function frame(now){
  const dt=Math.min(.05,(now-last)/1000);last=now;T+=dt;
  AG.forEach(a=>stepAgent(a,dt));
  confetti_.forEach(p=>{p.x+=p.vx*dt;p.y+=p.vy*dt;p.vy+=60*dt});
  confetti_=confetti_.filter(p=>p.y<H+10);
  draw(T);requestAnimationFrame(frame);
}

/* ===== panel kanan ===== */
const STEPS=['Riset Tren','Pilih Topik','Riset Fakta','Naskah','Review','Selesai'];
let lastSig='',mulai=0,sedang=false;
function btn(t,fn,cls){const b=document.createElement('button');b.textContent=t;if(cls)b.className=cls;b.onclick=fn;return b}
function txt(t,cls){const e=document.createElement('div');e.className=cls||'';e.textContent=t;return e}
async function post(u,b){await fetch(u,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(b||{})});poll()}
function renderPipe(s){
  let cur=-1;
  if(s.stage==='tren')cur=0;else if(s.stage==='pilih')cur=1;
  else if(s.stage==='naskah'){cur=2;if(s.status.penulis==='working')cur=3;if(s.status.editor==='working')cur=4}
  else if(s.stage==='selesai')cur=6;
  $('pipe').innerHTML='';
  STEPS.forEach((n,i)=>$('pipe').appendChild(txt(n,'step'+(i<cur?' done':i===cur?' on':''))));
}
function renderAction(s){
  const sig=s.stage+'|'+s.topics.length+'|'+s.naskah.length+'|'+s.error;
  if(sig===lastSig)return;lastSig=sig;
  const p=$('action');p.innerHTML='';
  if(s.stage==='idle'){
    p.appendChild(txt('Siap bekerja','ah'));
    p.appendChild(txt('Tim akan riset tren, memberi 5 rekomendasi topik, lalu kamu yang pilih.','mut'));
    p.appendChild(btn('Mulai riset tren',()=>post('/api/mulai')));
  }else if(s.stage==='tren'||s.stage==='naskah'){
    p.appendChild(txt('Tim sedang bekerja','ah'));
    p.appendChild(txt('Model berjalan di CPU, jadi bisa makan belasan menit. Tenang, jangan ditutup.','mut'));
  }else if(s.stage==='pilih'){
    p.appendChild(txt('Pilih topik untuk video berikutnya','ah'));
    s.topics.forEach(t=>p.appendChild(btn(t.n+'. '+t.teks,()=>post('/api/pilih',{pilihan:String(t.n)}),'topic')));
    if(!s.topics.length){const pre=document.createElement('pre');pre.textContent=s.rekomendasi;p.appendChild(pre)}
    const inp=document.createElement('input');inp.placeholder='Atau ketik topikmu sendiri...';p.appendChild(inp);
    p.appendChild(btn('Pakai topikku',()=>{if(inp.value.trim())post('/api/pilih',{pilihan:inp.value})},'sec'));
  }else if(s.stage==='selesai'){
    p.appendChild(txt('Naskah siap dicek','ah'));
    p.appendChild(txt('Baca naskah di bawah dan centang checklist-nya sebelum kamu upload sendiri.','mut'));
    p.appendChild(btn('Buat topik lain',()=>post('/api/mulai'),'sec'));
  }else if(s.stage==='error'){
    p.appendChild(txt('Ada error','ah'));p.appendChild(txt(s.error,'mut'));
    p.appendChild(btn('Coba lagi',()=>post('/api/mulai')));
  }
  const box=$('scriptbox');
  if(s.naskah){
    box.style.display='block';$('script').textContent=s.naskah;
    const r=$('scriptbtns');r.innerHTML='';
    r.appendChild(btn('Salin naskah',e=>{navigator.clipboard.writeText(s.naskah);e.target.textContent='Tersalin'},'sec'));
    const a=document.createElement('a');a.className='btn';a.href='/api/unduh';a.textContent='Unduh .md';r.appendChild(a);
  }else box.style.display='none';
}
function renderUI(s){
  mulai=s.mulai;sedang=s.sedang;
  renderPipe(s);renderAction(s);
  const l=$('log');l.innerHTML='';
  s.log.forEach(x=>{const e=document.createElement('div');const b=document.createElement('b');b.textContent=x.t;e.appendChild(b);e.appendChild(document.createTextNode(x.m));l.appendChild(e)});
  l.scrollTop=l.scrollHeight;
}
async function poll(){try{const s=await (await fetch('/api/state')).json();applyState(s);renderUI(s)}catch(e){}}
setInterval(()=>{if(sedang&&mulai){const t=Math.floor(Date.now()/1000-mulai);$('timer').textContent='Berjalan '+Math.floor(t/60)+'m '+(t%60)+'s'}else $('timer').textContent=''},1000);
poll();setInterval(poll,1500);requestAnimationFrame(frame);


/* ===== KANTOR VIRTUAL v3: tampak depan (tidak miring), rapi, mewah ===== */
(function(){
const old=document.getElementById('cv');if(!old)return;
const W=1200,H=740,TAU=Math.PI*2,FL=385,AI=545,SC=1.22;
const jk=()=>window.JAM_KERJA||[9,17];
old.style.display='none';
const cv=document.createElement('canvas');cv.width=W*2;cv.height=H*2;
cv.style.cssText='width:100%;height:auto;display:block;border-radius:12px;background:#0c1030';
old.parentNode.insertBefore(cv,old);
try{window.frame=function(){}}catch(e){}
const main=cv.getContext('2d');let c=main;
const pick=a=>a[Math.floor(Math.random()*a.length)];
let sd=11;const sr=()=>(sd=(sd*16807)%2147483647)/2147483647;
const hx=h=>[parseInt(h.slice(1,3),16),parseInt(h.slice(3,5),16),parseInt(h.slice(5,7),16)];
const hex=a=>'#'+a.map(v=>Math.max(0,Math.min(255,Math.round(v))).toString(16).padStart(2,'0')).join('');
const mixc=(x,y,t)=>{const X=hx(x),Y=hx(y);return hex(X.map((v,k)=>v+(Y[k]-v)*t))};
const sh=(h,k)=>{const n=hx(h);return hex(n.map(v=>v*k))};
const lerp=(a,b,t)=>a+(b-a)*t;
function poly(p,f,s,lw){c.beginPath();p.forEach((q,i)=>i?c.lineTo(q[0],q[1]):c.moveTo(q[0],q[1]));c.closePath();if(f){c.fillStyle=f;c.fill()}if(s){c.strokeStyle=s;c.lineWidth=lw||1;c.stroke()}}
const ell=(x,y,rx,ry,f,s)=>{c.beginPath();c.ellipse(x,y,rx,ry,0,0,TAU);if(f){c.fillStyle=f;c.fill()}if(s){c.strokeStyle=s;c.lineWidth=1;c.stroke()}};
const rr=(x,y,w,h,r,f,s,lw)=>{c.beginPath();c.roundRect(x,y,w,h,r);if(f){c.fillStyle=f;c.fill()}if(s){c.strokeStyle=s;c.lineWidth=lw||1;c.stroke()}};
const ln=(x1,y1,x2,y2,w,col)=>{c.strokeStyle=col;c.lineWidth=w;c.lineCap='round';c.beginPath();c.moveTo(x1,y1);c.lineTo(x2,y2);c.stroke()};
const tx=(t,x,y,sz,col,al,wt)=>{c.font=(wt||700)+' '+sz+'px system-ui,sans-serif';c.fillStyle=col;c.textAlign=al||'center';c.fillText(t,x,y);c.textAlign='start'};
const fit=(t,mw,sz)=>{c.font='700 '+sz+'px system-ui,sans-serif';t=String(t||'');if(c.measureText(t).width<=mw)return t;while(t.length>2&&c.measureText(t+'…').width>mw)t=t.slice(0,-1);return t+'…'};
const lg=(x0,y0,x1,y1,st)=>{const g=c.createLinearGradient(x0,y0,x1,y1);st.forEach((s,i)=>g.addColorStop(s[0],s[1]));return g};
const GOLD='#c9a24b',GOLD2='#e8c96a';

/* ===== data karyawan ===== */
const T=[
{id:'peneliti_tren',nama:'Rika',work:'Menyisir tren',shirt:'#4da3ff',shirt2:'#3a82cc',hair:'#3b2a20',skin:'#f2c9a0',hr:'bun'},
{id:'manajer',nama:'Bimo',work:'Memilih topik',shirt:'#ffb84d',shirt2:'#cc923a',hair:'#222222',skin:'#e0ac82',hr:'spiky',tie:1},
{id:'peneliti_fakta',nama:'Sari',work:'Mengecek fakta',shirt:'#3ddc97',shirt2:'#2fb077',hair:'#5a2d1b',skin:'#f2c9a0',hr:'long'},
{id:'penulis',nama:'Dito',work:'Menulis naskah',shirt:'#c58bff',shirt2:'#9a6ccc',hair:'#1c1c1c',skin:'#d99b73',hr:''},
{id:'editor',nama:'Maya',work:'Memeriksa naskah',shirt:'#ff6b8b',shirt2:'#cc5570',hair:'#2b1b3a',skin:'#f2c9a0',hr:'long'},
{id:'voice',nama:'Doni',work:'Merekam suara',shirt:'#ffd166',shirt2:'#cca34f',hair:'#1c1c1c',skin:'#e0ac82',hr:'',hs:1},
{id:'video',nama:'Vina',work:'Merakit video',shirt:'#06d6a0',shirt2:'#05a87d',hair:'#4a2a1a',skin:'#f2c9a0',hr:'bun',hs:1}];
const NEXT={peneliti_tren:'manajer',peneliti_fakta:'penulis',penulis:'editor',voice:'video'};
const LINES={peneliti_tren:['Ini tren yang kutemukan.','Datanya dari web dan RSS.'],manajer:['Pilih yang cocok buat pemula.','Fokus satu pesan utama.'],peneliti_fakta:['Sumbernya perlu dicek.','Aku siap cari fakta.'],penulis:['Hook-nya harus kuat.','Narasi kubuat singkat.'],editor:['Awas klaim berlebihan.','Aku cek sebelum tayang.'],voice:['Suaranya kubuat hangat.','Siap rekam kalau naskah beres.'],video:['Visualnya kubikin menarik.','Karakternya siap beraksi.']};
const KT={manajer:'Minggu ini kita riset konten apa?',peneliti_tren:'Aku sisir tren web dan RSS.',peneliti_fakta:'Aku siap verifikasi datanya.',penulis:'Aku tulis begitu topik fix.',editor:'Aku review sebelum tayang.',voice:'Suaraku siap rekam.',video:'Visual siap kurakit.'};
const KN={manajer:'Topik sudah dipilih, ayo mulai!',peneliti_tren:'Datanya sudah kuserahkan.',peneliti_fakta:'Kucek faktanya dulu ya.',penulis:'Lalu kutulis naskahnya.',editor:'Kuperiksa klaimnya.',voice:'Kurekam setelah naskah final.',video:'Kurakit setelah suara jadi.'};
const LOUNGE=['Kopinya enak nih.','Santai dulu ya.','Break time!','Ayo lanjut nanti!','Wangi kopi banget.'];
const BILL=['Bola masuk!','Giliranmu!','Wah, hampir!','Mantap sekali!'];

/* ===== tempat duduk dan posisi (semua rapi, tidak keliling) ===== */
const DESKX=[450,550,650,750,850,985,1105];
const gx=i=>i<5?DESKX[i]+50:DESKX[i]+61;
const A=x=>({x,y:AI});
const seat=T.map((a,i)=>({x:DESKX[i],y:400,face:'front',sit:1,desk:1,lane:[A(gx(i)),{x:gx(i),y:400}]}));
const meetSpot=[
 {x:130,y:448,face:'front',sit:1,hold:1,lane:[A(352),{x:352,y:402},{x:130,y:402}]},
 {x:68,y:468,face:'front',sit:1,hold:1,lane:[A(68)]},
 {x:195,y:448,face:'front',sit:1,hold:1,lane:[A(352),{x:352,y:402},{x:195,y:402}]},
 {x:260,y:448,face:'front',sit:1,hold:1,lane:[A(352),{x:352,y:402},{x:260,y:402}]},
 {x:120,y:514,face:'back',sit:1,hold:1,lane:[A(120)]},
 {x:195,y:514,face:'back',sit:1,hold:1,lane:[A(195)]},
 {x:270,y:514,face:'back',sit:1,hold:1,lane:[A(270)]}];
const relaxSpot=[
 {x:480,y:694,face:'front',hold:1,lane:[A(425),{x:425,y:704}],kind:'kopi'},
 {x:42,y:664,face:'front',hold:1,lane:[A(42)],kind:'cue',dir:1},
 {x:550,y:698,face:'front',hold:1,lane:[A(425),{x:425,y:704}],kind:'kopi'},
 {x:384,y:664,face:'front',hold:1,lane:[A(384)],kind:'cue',dir:-1},
 {x:805,y:654,face:'front',sit:1,legs:1,hold:1,lane:[A(735),{x:735,y:718},{x:805,y:718}],kind:'sofa'},
 {x:915,y:654,face:'front',sit:1,legs:1,hold:1,lane:[A(735),{x:735,y:718},{x:915,y:718}],kind:'sofa'},
 {x:620,y:694,face:'front',hold:1,lane:[A(425),{x:425,y:704}],kind:'kopi'}];
const cheerSpot=T.map((a,i)=>({x:445+i*85,y:512+(i%2)*24,face:'front',hold:1,lane:[A(445+i*85)],kind:'cheer'}));

/* ===== latar statis (langit mengikuti jam asli) ===== */
const KEY=[[0,'#050818','#141b4d',1,.32],[5,'#0b1236','#2a2f6a',1,.3],[6.2,'#4a4a96','#f2a07a',.25,.14],[7.8,'#4f96e6','#bfe0ff',0,.03],[12,'#3f8fe8','#b5dcff',0,0],[16,'#4a8fe0','#cfe3f5',0,.02],[17.8,'#4a4f9a','#ff9a6a',.1,.12],[19,'#1f2264','#d4668a',.5,.22],[20.5,'#0a0e2c','#2a2a70',1,.3],[24,'#050818','#141b4d',1,.32]];
function skyAt(h){let i=0;while(i<KEY.length-2&&h>=KEY[i+1][0])i++;const a=KEY[i],b=KEY[i+1],t=(h-a[0])/(b[0]-a[0]);return{top:mixc(a[1],b[1],t),bot:mixc(a[2],b[2],t),star:lerp(a[3],b[3],t),dark:lerp(a[4],b[4],t)}}
const nowH=()=>{if(window.__JAM!=null)return window.__JAM;const d=new Date();return d.getHours()+d.getMinutes()/60};
const bg=document.createElement('canvas');bg.width=W*2;bg.height=H*2;let bgKey=-1,SKY=skyAt(12),BEACON=[0,0];
function building(x,w,top,col,lit,L){
  c.fillStyle=col;c.fillRect(x,top,w,FL-top);
  c.fillStyle='rgba(255,255,255,.07)';c.fillRect(x,top,Math.max(2,w*.12),FL-top);
  for(let wy=top+8;wy<FL-14;wy+=10)for(let wx=x+5;wx<x+w-5;wx+=8){const r=sr();if(r<lit){c.fillStyle=sr()<.8?'#ffd98a':'#a8d8ff';c.fillRect(wx,wy,4,5)}else if(L===2){c.fillStyle='rgba(150,190,240,.10)';c.fillRect(wx,wy,4,5)}}
}
function tower(x,w,top,col,lit,spire){
  building(x,w,top,col,lit,2);
  c.fillStyle=col;c.beginPath();c.moveTo(x+w*.15,top);c.lineTo(x+w*.5,top-spire*.35);c.lineTo(x+w*.85,top);c.fill();
  ln(x+w*.5,top-spire*.35,x+w*.5,top-spire,2,col);
  return [x+w*.5,top-spire]
}
function buildBg(){
  const h=nowH();SKY=skyAt(h);sd=11;
  c=bg.getContext('2d');c.setTransform(2,0,0,2,0,0);c.clearRect(0,0,W,H);
  const night=Math.min(1,SKY.dark/.3);
  c.fillStyle='#0d1030';c.fillRect(0,0,W,H);
  /* langit */
  c.fillStyle=lg(0,62,0,FL,[[0,SKY.top],[1,SKY.bot]]);c.fillRect(14,62,W-28,FL-62);
  if(SKY.star>.05){for(let i=0;i<130;i++){c.globalAlpha=SKY.star*(.3+sr()*.7);ell(14+sr()*(W-28),64+sr()*190,.5+sr()*.9,.5+sr()*.9,'#fff')}c.globalAlpha=1}
  if(h>=6&&h<18){const t=(h-6)/12,sx=80+t*1040,sy=300-Math.sin(t*Math.PI)*210;ell(sx,sy,40,40,'rgba(255,230,150,.25)');ell(sx,sy,22,22,'#fff3b0')}
  else{const t=((h+6)%24)/12,sx=80+Math.min(1,t)*1040,sy=290-Math.sin(Math.min(1,t)*Math.PI)*190;ell(sx,sy,34,34,'rgba(220,230,255,.14)');ell(sx,sy,17,17,'#eef2ff');ell(sx+6,sy-3,14,14,SKY.top)}
  if(night<.5){c.globalAlpha=.55*(1-night*2);for(let i=0;i<7;i++){const cx=sr()*W,cy=90+sr()*130;ell(cx,cy,60,13,'#fff');ell(cx+30,cy-8,38,12,'#fff');ell(cx-34,cy-5,30,10,'#fff')}c.globalAlpha=1}
  const day=[ '#aac2e2','#8aa8d2','#6a8ac0'],nt=['#171c4d','#1d2358','#262c6a'];
  const lit=[.04+night*.25,.06+night*.4,.08+night*.55];
  /* lapis jauh */
  let x=14;while(x<W-14){const w=26+sr()*34,hh=70+sr()*150;building(x,Math.min(w,W-14-x),FL-hh,mixc(day[0],nt[0],night),lit[0],0);x+=w+1}
  /* lapis tengah */
  x=14;while(x<W-14){const w=34+sr()*40,hh=60+sr()*130;building(x,Math.min(w,W-14-x),FL-hh,mixc(day[1],nt[1],night),lit[1],1);x+=w+2}
  /* menara ikonik */
  tower(130,46,FL-250,mixc(day[2],nt[2],night),lit[2]+.05,60);
  const b=tower(560,56,FL-290,mixc(day[2],nt[2],night),lit[2]+.05,90);BEACON=b;
  tower(790,50,FL-235,mixc(day[2],nt[2],night),lit[2]+.05,50);
  tower(320,44,FL-215,mixc(day[2],nt[2],night),lit[2]+.05,40);
  /* kaca: pantulan dan kusen */
  c.save();c.beginPath();c.rect(14,62,W-28,FL-62);c.clip();
  for(let k=0;k<9;k++){const sx=60+k*140;poly([[sx,62],[sx+46,62],[sx-70,FL],[sx-116,FL]],'rgba(255,255,255,.045)')}
  c.restore();
  const N=12,pw=(W-28)/N;
  for(let k=0;k<=N;k++){const px=14+k*pw;c.fillStyle='#1b2048';c.fillRect(px-3,62,6,FL-62);c.fillStyle=GOLD;c.fillRect(px-.5,62,1,FL-62)}
  /* plafon */
  c.fillStyle=lg(0,0,0,62,[[0,'#0f1233'],[1,'#1d2150']]);c.fillRect(0,0,W,62);
  for(let px=70;px<W-60;px+=130){rr(px,20,70,7,3.5,'#fff6d8');ell(px+35,24,60,12,'rgba(255,240,200,.07)')}
  c.fillStyle=lg(0,56,0,64,[[0,GOLD2],[1,'#8a6c2a']]);c.fillRect(0,56,W,6);
  /* tiang tepi */
  c.fillStyle=lg(0,0,14,0,[[0,'#8a6c2a'],[.5,GOLD2],[1,'#8a6c2a']]);c.fillRect(0,0,14,H);c.fillRect(W-14,0,14,H);
  /* lantai marmer */
  const ys=[FL,402,423,449,481,520,568,626,696,740];
  for(let r=0;r<ys.length-1;r++){const y0=ys[r],y1=ys[r+1],tw=100+r*14;
    for(let xx=14-((r%2)*tw/2);xx<W-14;xx+=tw){const x0=Math.max(14,xx),x1=Math.min(W-14,xx+tw);if(x1<=x0)continue;
      c.fillStyle=((Math.round(xx/tw)+r)%2)?'#e4dccb':'#d8cfba';c.fillRect(x0,y0,x1-x0,y1-y0);
      c.strokeStyle='rgba(120,100,60,.22)';c.lineWidth=1;c.strokeRect(x0+.5,y0+.5,x1-x0-1,y1-y0-1)}}
  c.save();c.beginPath();c.rect(14,FL,W-28,H-FL);c.clip();
  for(let i=0;i<46;i++){const x0=sr()*W,y0=FL+sr()*(H-FL);c.strokeStyle='rgba(150,120,70,.16)';c.lineWidth=1;c.beginPath();c.moveTo(x0,y0);c.bezierCurveTo(x0+30,y0+10,x0+50,y0-10,x0+90,y0+14);c.stroke()}
  c.fillStyle=lg(0,FL,0,H,[[0,'rgba(255,255,255,.22)'],[.3,'rgba(255,255,255,.03)'],[1,'rgba(0,0,0,.12)']]);c.fillRect(14,FL,W-28,H-FL);
  c.restore();
  /* lis dinding bawah */
  c.fillStyle='#efe8d6';c.fillRect(14,FL-9,W-28,9);c.fillStyle=GOLD;c.fillRect(14,FL-10,W-28,2);
  /* karpet ruang rapat */
  rr(44,404,324,128,10,'#1b2760');rr(52,411,308,114,8,null,GOLD,2);rr(60,418,292,100,6,null,'rgba(232,201,106,.35)',1);
  /* lorong karpet area kerja */
  rr(404,462,498,58,6,'#2a2f6a');rr(410,468,486,46,4,null,GOLD,1.5);
  for(let px=430;px<880;px+=36)poly([[px,490],[px+8,484],[px+16,490],[px+8,496]],'rgba(232,201,106,.5)');
  /* lantai studio kayu */
  c.fillStyle='#6b4a33';c.fillRect(920,FL,256,138);
  for(let py=FL;py<FL+138;py+=11){c.fillStyle=((py/11|0)%2)?'#74513a':'#664630';c.fillRect(920,py,256,11);c.fillStyle='rgba(0,0,0,.18)';c.fillRect(920,py,256,1)}
  c.fillStyle=GOLD;c.fillRect(920,FL+136,256,3);
  /* karpet biliar */
  rr(26,572,392,160,12,'#14473a');rr(34,580,376,144,9,null,GOLD,2);
  /* lantai kafe papan catur */
  for(let gy=0;gy<8;gy++)for(let gx2=0;gx2<12;gx2++){c.fillStyle=(gx2+gy)%2?'#f1ece0':'#3a3f5c';c.fillRect(436+gx2*20,582+gy*19,20,19)}
  c.strokeStyle=GOLD;c.lineWidth=2;c.strokeRect(436,582,240,152);
  /* karpet sofa */
  rr(728,590,262,142,12,'#2a2f66');rr(736,598,246,126,9,null,GOLD,1.5);
  /* dinding studio */
  c.fillStyle='#161a3a';c.fillRect(920,84,256,FL-84);
  for(let py=96;py<FL-14;py+=76)for(let px=930,k=0;px<1170;px+=62,k++){rr(px,py,54,66,5,(k+(py/76|0))%2?'#2a2f66':'#232859');rr(px+4,py+4,46,58,3,null,'rgba(255,255,255,.07)');}
  /* papan zona */
  [[24,384,'RUANG RAPAT'],[400,904,'TIM KONTEN'],[920,1176,'STUDIO VIDEO']].forEach(z=>{
    rr(z[0],62,z[1]-z[0],24,0,'#161a40',GOLD,1.5);c.letterSpacing='3px';tx(z[2],(z[0]+z[1])/2+1,79,12,GOLD2);c.letterSpacing='0px'});
  /* rangka kaca ruang rapat */
  c.fillStyle=GOLD;c.fillRect(22,62,5,FL-62+120);c.fillRect(382,62,5,FL-62+120);
  c.fillStyle='rgba(190,215,255,.07)';c.fillRect(27,86,355,FL-86);
  /* tanaman besar tepi */
  c.fillStyle='rgba(0,0,0,.2)';c.fillRect(0,H-12,W,12);
  c.fillStyle=lg(0,H-12,0,H,[[0,GOLD2],[1,'#7a5f22']]);c.fillRect(0,H-8,W,8);
  c=main;
}
/* ===== objek ===== */
function plant(x,y,s){s=s||1;c.save();c.translate(x,y);c.scale(s,s);ell(0,2,18,5,'rgba(0,0,0,.25)');
  rr(-12,-26,24,28,5,lg(0,-26,0,2,[[0,'#2b3068'],[1,'#1b2048']]),GOLD,1);
  [[-14,-44,-.5],[14,-44,.5],[0,-52,0],[-8,-38,-.25],[8,-38,.25]].forEach(l=>{c.save();c.translate(0,-26);c.rotate(l[2]);ell(l[0]*.5,l[1]+26,6,18,'#2f9e6a');ell(l[0]*.5+2,l[1]+30,4,12,'#37b56a');c.restore()});c.restore()}
function chairOffice(x,y){rr(x-17,y-52,34,44,11,lg(x,y-52,x,y-8,[[0,'#2d3470'],[1,'#1b2048']]),'#12163a',1);rr(x-12,y-47,24,6,3,'rgba(255,255,255,.12)')}
function chairMeet(x,y){rr(x-16,y-48,32,40,10,lg(x,y-48,x,y-8,[[0,'#5a4030'],[1,'#3a281c']]),GOLD,1);rr(x-11,y-43,22,28,6,'rgba(255,255,255,.07)')}
function mon(x,y,w,h,col,st){ /* monitor tampak belakang */
  rr(x-3,y+h,6,9,1,'#20243f');rr(x-12,y+h+7,24,4,2,'#2a2f55');
  if(st==='working'){c.shadowColor=col;c.shadowBlur=14}
  rr(x-w/2,y,w,h,4,lg(x,y,x,y+h,[[0,'#2f3560'],[1,'#1c2043']]),st==='working'?col:'#14183a',st==='working'?2:1);c.shadowBlur=0;
  ell(x,y+h/2,3,3,GOLD);ell(x+w/2-6,y+4,2,2,st==='working'?'#ff9d00':st==='done'?'#3ddc97':'#555a7a')}
function desk(i){
  const a=T[i],x=DESKX[i],st=stat(a),wd=i>=5?96:76,hw=wd/2;
  poly([[x-hw+5,387],[x+hw-5,387],[x+hw,404],[x-hw,404]],lg(0,387,0,404,[[0,'#c99a6a'],[1,'#b98a5e']]));
  c.fillStyle='#8a6240';c.fillRect(x-hw,404,wd,6);c.fillStyle=GOLD;c.fillRect(x-hw,404,wd,1.5);
  c.fillStyle=lg(0,410,0,458,[[0,'#4a3427'],[1,'#2a1d14']]);c.fillRect(x-hw+3,410,wd-6,48);
  c.fillStyle='rgba(0,0,0,.25)';c.fillRect(x-hw+3,456,wd-6,3);
  rr(x-22,428,44,13,3,GOLD);tx(a.nama.toUpperCase(),x,438,9,'#2a1d10');
  if(i<5){mon(x-26,366,28,22,a.shirt,st)}
  else if(i===5){ /* Doni: mic boom dan mixer */
    ln(x-40,404,x-40,352,2.5,'#9aa0c8');ln(x-40,352,x-16,358,2.5,'#9aa0c8');ell(x-14,360,9,10,'rgba(255,255,255,.12)','#9aa0c8');ell(x-14,360,3.5,5,'#1c1c2c');
    rr(x+12,393,34,11,2,'#2a2f55',GOLD,1);for(let k=0;k<4;k++)ell(x+19+k*7,398,2,2,k%2?'#3ddc97':GOLD2);
    if(st==='working'){for(let k=0;k<5;k++){const hh=3+Math.abs(Math.sin(tm*8+k*1.3))*10;c.fillStyle='#ff4466';c.fillRect(x+16+k*5,390-hh,3,hh)}}}
  else{mon(x-44,364,30,24,a.shirt,st);mon(x+44,364,30,24,a.shirt,st)}
  /* papan ketik dan mouse */
  rr(x-13,396,26,5,2,'#d5d9ee');ell(x+22,399,3.5,2.6,'#d5d9ee');
  if(i<5)rr(x+20,388,10,10,2,'#f4f6ff');
}
function mtable(){
  ell(205,506,160,13,'rgba(0,0,0,.25)');
  rr(150,492,110,10,5,'#2b2018');rr(193,484,24,12,2,'#3a2a20');
  poly([[82,482],[328,482],[328,493],[82,493]],'#3a2a20');c.fillStyle=GOLD;c.fillRect(82,482,246,1.5);
  poly([[100,440],[310,440],[328,482],[82,482]],lg(0,440,0,482,[[0,'#8a5a38'],[1,'#a8744a']]),GOLD,1.5);
  poly([[112,447],[298,447],[314,476],[96,476]],null,'rgba(232,201,106,.35)',1);
  ell(205,461,20,8,'rgba(0,0,0,.22)');ell(205,460,20,8,null,GOLD);tx('S',205,465,12,GOLD2);
  [[150,454],[260,454]].forEach(q=>{poly([[q[0]-14,q[1]-5],[q[0]+14,q[1]-5],[q[0]+16,q[1]+5],[q[0]-16,q[1]+5]],'#e9ecfa');poly([[q[0]-11,q[1]-3],[q[0]+11,q[1]-3],[q[0]+13,q[1]+3],[q[0]-13,q[1]+3]],'#cfd4ee')});
  [[110,466],[300,466]].forEach(q=>{ell(q[0],q[1],6,3,'#fff');ell(q[0],q[1]-1,4,2,'#6b3a1c')});
}
/* ===== biliar ===== */
const BT={yb:598,yf:652,xbl:105,xbr:315,xfl:70,xfr:350};
const bpt=(u,v)=>{const xl=lerp(BT.xbl,BT.xfl,v),xr=lerp(BT.xbr,BT.xfr,v);return[lerp(xl,xr,u),lerp(BT.yb,BT.yf,v)]};
const PK=[[.01,.02],[.99,.02],[.01,.98],[.99,.98],[.5,.0],[.5,1]];
const BC=['#ffd166','#ff6b6b','#4da3ff','#c58bff','#3ddc97','#ff9d5c','#a0522d'];
const BL={balls:[],cue:{u:.22,v:.5},t:0,sh:0,tgt:null,pk:null,from:null,pot:[],on:false};
function rack(){BL.balls=[];let k=0;for(let col=0;col<3;col++)for(let r=0;r<=col;r++)BL.balls.push({u:.66+col*.045,v:.5+(r-col/2)*.1,c:BC[k++%BC.length]});BL.cue={u:.22,v:.5}}
rack();
function billUpdate(dt){
  const L=T[1],R=T[3],on=L.arr&&R.arr&&L.mode==='relax'&&R.mode==='relax';BL.on=on;if(!on)return;
  BL.t+=dt;const t=BL.t;
  if(t>6.2){BL.t=0;BL.sh=1-BL.sh;BL.tgt=null;if(BL.balls.length<2)rack();return}
  if(t>2.3&&!BL.tgt){const b=BL.balls[Math.floor(Math.random()*BL.balls.length)];BL.tgt=b;BL.from={u:BL.cue.u,v:BL.cue.v};BL.cfrom={u:BL.cue.u,v:BL.cue.v};
    let best=1e9;PK.forEach(p=>{const d=Math.hypot(p[0]-b.u,p[1]-b.v);if(d<best){best=d;BL.pk=p}});BL.bfrom={u:b.u,v:b.v}}
  if(BL.tgt){
    if(t<2.9){const k=(t-2.3)/.6;BL.cue.u=lerp(BL.cfrom.u,BL.bfrom.u-.035,k);BL.cue.v=lerp(BL.cfrom.v,BL.bfrom.v,k)}
    else if(t<4.2){const k=Math.min(1,(t-2.9)/1.3),e=1-(1-k)*(1-k);BL.tgt.u=lerp(BL.bfrom.u,BL.pk[0],e);BL.tgt.v=lerp(BL.bfrom.v,BL.pk[1],e)}
    else if(BL.tgt.gone!==1){BL.tgt.gone=1;BL.balls=BL.balls.filter(b=>b!==BL.tgt);BL.pot.push({u:BL.pk[0],v:BL.pk[1],t:0});const s=BL.sh?R:L;if(Math.random()<.7)s.bub={t:pick(BILL),u:tm+2}}
  }
  BL.pot.forEach(p=>p.t+=dt);BL.pot=BL.pot.filter(p=>p.t<.8);
}
function billiard(){
  ell(210,704,176,12,'rgba(0,0,0,.28)');
  rr(62,660,11,40,2,'#3a2418');rr(347,660,11,40,2,'#3a2418');
  poly([[94,590],[326,590],[364,664],[56,664]],lg(0,590,0,664,[[0,'#6b4228'],[1,'#4a2c1a']]),GOLD,1.5);
  poly([[105,598],[315,598],[350,652],[70,652]],lg(0,598,0,652,[[0,'#1f8a5a'],[1,'#26a56c']]),'#0f5a3a',1.5);
  poly([[105,598],[315,598],[350,652],[70,652]],'rgba(255,255,255,.04)');
  PK.forEach(p=>{const q=bpt(p[0],p[1]);ell(q[0],q[1]+(p[1]>.9?3:0),7,4.4,'#07070d')});
  const ball=(b,r)=>{const q=bpt(b.u,b.v),rr_=r*(0.85+b.v*.35);ell(q[0],q[1]+1,rr_,rr_*.7,'rgba(0,0,0,.3)');ell(q[0],q[1]-rr_*.35,rr_,rr_,b.c);ell(q[0]-rr_*.3,q[1]-rr_*.75,rr_*.3,rr_*.3,'rgba(255,255,255,.7)')};
  BL.balls.forEach(b=>ball(b,4.6));ball({u:BL.cue.u,v:BL.cue.v,c:'#fff'},4.8);
  BL.pot.forEach(p=>{const q=bpt(p.u,p.v);c.globalAlpha=1-p.t/.8;ell(q[0],q[1],8+p.t*18,5+p.t*10,null,GOLD2);c.globalAlpha=1});
  /* tongkat si penembak */
  if(BL.on){const s=T[BL.sh?3:1],dir=BL.sh?-1:1,q=bpt(BL.cue.u,BL.cue.v),t=BL.t;
    let pull=0;if(t<2)pull=6+Math.abs(Math.sin(t*2.4))*14;else if(t<2.3)pull=lerp(14,-2,(t-2)/.3);
    const hx_=s.x+dir*(s.lean||0)+dir*11*SC,hy=s.y-21*SC,tipx=q[0]-dir*(6+pull),tipy=q[1]-5;
    const dx=tipx-hx_,dy=tipy-hy,dl=Math.hypot(dx,dy),ux=dx/dl,uy=dy/dl;
    ln(hx_-ux*34,hy-uy*34,tipx,tipy,3.4,'#1d1736');ln(hx_-ux*34,hy-uy*34,tipx,tipy,2,'#e9c88a');ln(tipx-ux*8,tipy-uy*8,tipx,tipy,2.2,'#7bd0ff')}
}
function lampBilliard(){ /* lampu gantung di atas meja */
  ln(210,520,210,552,2,'#8a6c2a');
}
/* ===== kafe dan sofa ===== */
function counter(){
  ell(556,664,130,10,'rgba(0,0,0,.28)');
  rr(452,604,208,52,5,lg(0,604,0,656,[[0,'#5a3a26'],[1,'#3a2418']]),GOLD,1.5);
  for(let k=0;k<5;k++)rr(460+k*40,612,34,36,3,null,'rgba(232,201,106,.35)');
  rr(446,592,220,14,4,lg(0,592,0,606,[[0,'#f4f1ea'],[1,'#d8d3c6']]),'#b8b3a6',1);
  /* mesin espresso */
  rr(486,556,52,36,5,'#aeb4c8','#7a8098',1);rr(492,562,40,10,3,'#2a2f55');rr(498,578,10,14,2,'#2a2f55');rr(516,578,10,14,2,'#2a2f55');
  ell(503,590,4,2.5,'#f4f6ff');ell(521,590,4,2.5,'#f4f6ff');ell(512,564,3,3,'#ff6b6b');
  if(T.some(a=>a.mode==='relax'&&a.arr&&a.cur&&a.cur.kind==='kopi')){for(let k=0;k<3;k++){const p=(tm*.6+k*.33)%1;c.globalAlpha=(1-p)*.55;ell(503+Math.sin(p*7+k)*3,586-p*30,3+p*3,3+p*3,'#fff')}c.globalAlpha=1}
  /* kue dan cangkir */
  ell(580,586,16,5,'#f4f6ff');ell(580,578,15,10,'rgba(200,230,255,.35)','#9aa0c8');ell(580,582,9,4,'#e8a46a');
  [[606,590],[624,590],[642,590]].forEach(q=>{rr(q[0]-5,q[1]-9,10,10,2,'#fff');ell(q[0]+6,q[1]-4,3,3.5,null,'#fff')});
  /* papan menu */
  rr(466,520,56,32,3,'#1b1f45',GOLD,1.2);tx('KOPI',494,534,10,GOLD2);tx('& TEH',494,546,8.5,'#cfd4ee');
}
function sofaBack(){
  ell(860,664,140,10,'rgba(0,0,0,.28)');
  rr(748,600,224,56,16,lg(0,600,0,656,[[0,'#3f3a78'],[1,'#2a2656']]),GOLD,1.2);
  rr(756,616,100,32,10,'#4b4590');rr(864,616,100,32,10,'#4b4590');
  rr(738,626,22,48,9,'#352f66',GOLD,1);rr(960,626,22,48,9,'#352f66',GOLD,1);
}
function sofaFront(){rr(752,648,216,16,8,lg(0,648,0,664,[[0,'#4b4590'],[1,'#2a2656']]),GOLD,1)}
function coffeeTable(){ell(860,704,34,9,'rgba(0,0,0,.25)');rr(852,690,16,14,2,'#3a2418');ell(860,688,38,11,'#f4f1ea',GOLD);rr(850,678,10,9,2,'#fff');ell(872,686,5,2.5,'#fff')}
/* ===== orang ===== */
function person(a){
  const sk=a.sk,back=a.face==='back',walk=a.pose==='walk',cheer=a.pose==='cheer',K='#1d1736';
  const bob=walk?-Math.abs(Math.sin(a.ph*9))*2.2:cheer?-Math.abs(Math.sin(a.ph*7))*9:Math.sin(a.ph*2)*.6;
  const oy=8*sk,dir=a.cue?(a.cue.dir||1):1;
  c.save();c.translate(a.x+(a.lean||0)*(dir),a.y+bob);c.scale(SC,SC);
  const eo=(x,y,rx,ry,f)=>{c.beginPath();c.ellipse(x,y,rx,ry,0,0,TAU);c.fillStyle=f;c.fill();c.lineWidth=1.4;c.strokeStyle=K;c.stroke()};
  const ro=(x,y,w2,h,r,f)=>{c.beginPath();c.roundRect(x,y,w2,h,r);c.fillStyle=f;c.fill();c.lineWidth=1.4;c.strokeStyle=K;c.stroke()};
  const lo=(x1,y1,x2,y2,wd,f)=>{ln(x1,y1,x2,y2,wd+2.6,K);ln(x1,y1,x2,y2,wd,f)};
  const pants='#262b4d';
  if(sk<.5)ell(0,1-bob/SC,11,4,'rgba(0,0,0,.22)');
  /* kaki */
  if(sk<.5){const s=walk?Math.sin(a.ph*9)*5:cheer?4:0;lo(-3.5,-12,-3.5-(cheer?3:0)+s,-1,6,pants);lo(3.5,-12,3.5+(cheer?3:0)-s,-1,6,pants);ell(-3.5-(cheer?3:0)+s,1,4.2,2.2,'#15142a');ell(3.5+(cheer?3:0)-s,1,4.2,2.2,'#15142a')}
  else{lo(-4,-4,-5,4,6.5,pants);lo(4,-4,5,4,6.5,pants);ell(-5,6,4.6,2.4,'#15142a');ell(5,6,4.6,2.4,'#15142a')}
  if(a.hr==='long')ro(-12.5,-43+oy,25,28,10,a.hair);
  /* badan */
  ro(-9,-27+oy,18,17,7,a.shirt);rr(2,-26+oy,6,15,4,sh(a.shirt,.86));
  if(!back){c.fillStyle='#fff';c.beginPath();c.moveTo(-4,-27+oy);c.lineTo(0,-22+oy);c.lineTo(4,-27+oy);c.closePath();c.fill();
    if(a.tie){c.fillStyle='#b3263a';c.beginPath();c.moveTo(-1.6,-23+oy);c.lineTo(1.6,-23+oy);c.lineTo(2.4,-14+oy);c.lineTo(0,-11+oy);c.lineTo(-2.4,-14+oy);c.closePath();c.fill()}
    rr(-7,-22+oy,5,6,1,'#fff');rr(-6.4,-21.3+oy,3.8,1.4,.5,GOLD)}
  const ty=a.pose==='type'?Math.sin(a.ph*18)*1.8:0,sip=a.mug?Math.max(0,Math.sin(a.ph*.9)):0;
  /* lengan */
  if(cheer){lo(-9,-24+oy,-17,-44+Math.sin(a.ph*9)*3,5,a.shirt);lo(9,-24+oy,17,-44-Math.sin(a.ph*9)*3,5,a.shirt);eo(-17,-46,3,3,a.skin);eo(17,-46,3,3,a.skin)}
  else if(a.pose==='type'){lo(-9,-23+oy,-6,-14+oy+ty,5,a.shirt);lo(9,-23+oy,6,-14+oy-ty,5,a.shirt);eo(-6,-13+oy+ty,3,3,a.skin);eo(6,-13+oy-ty,3,3,a.skin)}
  else if(a.cue){lo(-9,-24+oy,-4+dir*4,-18,5,a.shirt);eo(-4+dir*4,-17,3,3,a.skin);lo(9,-24+oy,dir*11,-21,5,a.shirt);eo(dir*11,-21,3,3,a.skin);
    if(a.cue.hold){ln(dir*13,-8,dir*14,-74,3.6,K);ln(dir*13,-8,dir*14,-74,2,'#e9c88a')}}
  else{
    lo(-9,-24+oy,-12,-14+oy,5,a.shirt2);eo(-12,-13+oy,3,3,a.skin);
    if(a.carry){lo(9,-24+oy,14,-20+oy,5,a.shirt);eo(14,-20+oy,3,3,a.skin);ro(11,-36+oy,15,18,2,'#fff');ln(13.5,-31+oy,23.5,-31+oy,1.4,'#9aa0c8');ln(13.5,-27+oy,23.5,-27+oy,1.4,'#9aa0c8');ln(13.5,-23+oy,20,-23+oy,1.4,'#9aa0c8')}
    else if(a.mug&&!back){const up=sip>.3?sip*5:0;lo(9,-24+oy,11,-24+oy-8-up,5,a.shirt);eo(11,-26+oy-8-up,3,3,a.skin);ro(8,-35+oy-8-up,7,8,1.8,'#f4f6ff');
      if(up>2){c.globalAlpha=.5;ell(11.5+Math.sin(a.ph*3)*1.5,-42+oy-8-up,2,3,'#fff');c.globalAlpha=1}}
    else{lo(9,-24+oy,12,-14+oy,5,a.shirt);eo(12,-13+oy,3,3,a.skin)}
  }
  /* kepala */
  rr(-3,-31+oy,6,5,2,a.skin);
  const hy=-37+oy;
  eo(0,hy,11,11,a.skin);
  if(back){eo(0,hy-1,11.8,11.2,a.hair);ell(-3,hy-7,4,2,sh(a.hair,1.9))}
  else{
    c.beginPath();c.arc(0,hy-1,11.8,Math.PI,TAU);c.closePath();c.fillStyle=a.hair;c.fill();c.lineWidth=1.4;c.strokeStyle=K;c.stroke();
    ell(-4,hy+1,1.9,2.3,'#222');ell(4,hy+1,1.9,2.3,'#222');ell(-3.4,hy+.2,.6,.6,'#fff');ell(4.6,hy+.2,.6,.6,'#fff');
    ell(-7,hy+5,2.4,1.5,'rgba(255,120,120,.4)');ell(7,hy+5,2.4,1.5,'rgba(255,120,120,.4)');
    if(cheer||a.talk)ell(0,hy+7,2.4,2.6,'#7a2b2b');else if(a.mug||a.pose==='stand')c.beginPath(),c.arc(0,hy+5.5,2.6,.15*Math.PI,.85*Math.PI),c.strokeStyle='#7a2b2b',c.lineWidth=1.2,c.stroke();else ln(-2,hy+7,2,hy+7,1.2,'#7a2b2b')}
  if(a.hr==='bun')eo(0,hy-14,5.5,5.5,a.hair);
  if(a.hr==='spiky')for(let k=-1;k<=1;k++){c.beginPath();c.moveTo(k*6-4,hy-9);c.lineTo(k*6,hy-19);c.lineTo(k*6+4,hy-9);c.closePath();c.fillStyle=a.hair;c.fill();c.lineWidth=1.2;c.strokeStyle=K;c.stroke()}
  if(a.hs){c.strokeStyle='#333';c.lineWidth=2.5;c.beginPath();c.arc(0,hy,12.4,Math.PI*1.05,TAU*.95);c.stroke();eo(-12.5,hy+1,3,4,'#444');eo(12.5,hy+1,3,4,'#444')}
  c.restore();
}
function label(a){
  if(!a.init)return;const st=stat(a),top=a.y+(-52+8*a.sk)*SC+(a.pose==='cheer'?-12:0),ty=top-24;
  c.font='700 10.5px system-ui,sans-serif';const w=c.measureText(a.nama).width+26;
  rr(a.x-w/2,ty,w,16,8,a.shirt);ell(a.x-w/2+8,ty+8,3,3,st==='working'?'#ff9d00':st==='done'?'#0a7a4a':'#555a7a');tx(a.nama,a.x+4,ty+12,10.5,'#0f1220');
  let t='';if(a.bub&&a.bub.u>tm)t=a.bub.t;else if(st==='working'&&a.pose==='type')t=a.work+'.'.repeat(1+Math.floor(tm*2)%3);
  if(t){t=fit(t,200,11);const bw=c.measureText(t).width+18;const bx=Math.max(bw/2+8,Math.min(W-bw/2-8,a.x));rr(bx-bw/2,ty-25,bw,21,10,'#fff');
    c.beginPath();c.moveTo(a.x-4,ty-5);c.lineTo(a.x+4,ty-5);c.lineTo(a.x,ty);c.fillStyle='#fff';c.fill();tx(t,bx,ty-10.5,11,'#222')}
}
/* ===== status ===== */
let S=null,tm=0,last=performance.now(),nextChat=0,chatN=0,pg=null,kickU=0,kickT='tren',cheerU=0,retT=0;const prev={};let conf=[];
const stat=a=>(S&&S.status&&S.status[a.id])||'idle';
T.forEach((a,i)=>Object.assign(a,{i,x:DESKX[i],y:400,face:'front',pose:'stand',ph:Math.random()*6,path:[],cur:null,arr:false,w:0,sk:0,mode:'',init:false,bub:null,talk:false,mug:false,carry:false,at:null,cue:null,lean:0}));
const isBusy=()=>!!S&&(T.some(a=>stat(a)==='working')||S.stage==='tren'||S.stage==='naskah');
function modeOf(a){
  if(tm<cheerU)return'cheer';
  if(!S)return'relax';
  if(S.stage==='pilih'||tm<kickU)return'meet';
  if(stat(a)==='working')return'desk';
  return isBusy()?'sit':'relax';
}
function spotOf(a,m){return m==='desk'||m==='sit'?seat[a.i]:m==='meet'?meetSpot[a.i]:m==='cheer'?cheerSpot[a.i]:relaxSpot[a.i]}
function route(f,t){const p=[];if(f&&f.lane)f.lane.slice().reverse().forEach(q=>p.push({x:q.x,y:q.y}));(t.lane||[]).forEach(q=>p.push({x:q.x,y:q.y}));p.push(t);return p}
function goto(a,m){const t=spotOf(a,m);a.mode=m;if(a.at===t)return;a.path=route(a.at,t);a.cur=null;a.arr=false;a.at=t}
function kick(sec,k){kickU=tm+sec;kickT=k;nextChat=0}
function cheerNow(sec){cheerU=tm+sec;for(let i=0;i<110;i++)conf.push({x:60+Math.random()*(W-120),y:-10-Math.random()*220,vx:(Math.random()-.5)*40,vy:50+Math.random()*80,r:Math.random()*6,c:pick(['#ffd166','#ff6b8b','#4da3ff','#3ddc97','#c58bff','#fff'])})}
function handoff(a){
  const nx=T.find(x=>x.id===NEXT[a.id]);if(!nx||(a.mode!=='desk'&&a.mode!=='sit'))return;
  a.mode=modeOf(a);if(a.mode!=='desk'&&a.mode!=='sit')return;
  const hs={x:nx.x,y:484,face:'back',carry:1,lane:[A(nx.x)]};
  const go=route(a.at,hs).map(n=>Object.assign({},n,{carry:1}));
  Object.assign(go[go.length-1],{wait:2.6,hold:0,face:'back',bubble:'Nih hasilku, '+nx.nama+'!',on:()=>{nx.bub={t:'Terima kasih, '+a.nama+'!',u:tm+2.4}}});
  a.path=[...go,...route(hs,seat[a.i])];a.cur=null;a.arr=false;a.at=seat[a.i];
}
function sync(){
  if(!S)return;const g=S.stage;
  if(pg===null){pg=g;T.forEach(a=>prev[a.id]=stat(a));T.forEach(a=>{const m=modeOf(a),d=spotOf(a,m);Object.assign(a,{mode:m,x:d.x,y:d.y,face:d.face,sk:d.sit?1:0,cur:d,arr:true,init:true,path:[],at:d,pose:d.sit?'sit':'stand'})});return}
  if(g!==pg){if(g==='tren')kick(11,'tren');else if(g==='naskah'&&pg==='pilih')kick(9,'naskah');else if(g==='selesai'&&pg==='naskah')cheerNow(5);pg=g}
  T.forEach(a=>{const st=stat(a);if(prev[a.id]==='working'&&st==='done'){if(a.id==='video')cheerNow(7);else handoff(a)}prev[a.id]=st});
}
function retarget(){T.forEach(a=>{if(!a.init)return;const m=modeOf(a);if(m!==a.mode)goto(a,m)})}
function step(a,dt){
  if(!a.init)return;a.ph+=dt;
  const wantSit=a.arr&&a.cur&&a.cur.sit?1:0;a.sk+=(wantSit-a.sk)*Math.min(1,dt*9);
  if(!a.cur){if(!a.path.length){a.arr=true;a.cur=a.at;return}a.cur=a.path.shift();a.w=a.cur.wait||0;a.arr=false}
  const s=a.cur,dx=s.x-a.x,dy=s.y-a.y,d=Math.hypot(dx,dy);
  if(d>.5){const k=Math.min(1,135*dt/d);a.x+=dx*k;a.y+=dy*k;a.pose='walk';a.face=dy<-.5&&Math.abs(dy)>Math.abs(dx)?'back':'front';a.carry=!!s.carry;a.mug=false;a.cue=null;a.lean=0}
  else{
    a.x=s.x;a.y=s.y;
    if(!a.arr){a.arr=true;if(s.face)a.face=s.face;if(s.bubble)a.bub={t:s.bubble,u:tm+2.6};if(s.on)s.on()}
    a.carry=!!s.carry;
    const cheer=a.mode==='cheer'&&s.kind==='cheer';
    a.pose=cheer?'cheer':s.sit?(s.desk&&stat(a)==='working'?'type':'sit'):'stand';
    a.cue=a.mode==='relax'&&s.kind==='cue'?{dir:s.dir,hold:!(BL.on&&((s.dir>0)===(BL.sh===0))&&BL.t<4.4)}:null;
    a.lean=a.cue&&!a.cue.hold?s.dir*5:0;
    a.mug=!a.carry&&!cheer&&!a.cue&&(a.mode==='sit'||a.mode==='relax'||(a.mode==='desk'&&stat(a)!=='working'));
    a.w-=dt;if(a.w<=0&&!s.hold)a.cur=null;
  }
  a.talk=!!(a.bub&&a.bub.u>tm);
}
function update(dt){
  tm+=dt;retT+=dt;if(retT>.2){retT=0;retarget()}
  T.forEach(a=>step(a,dt));billUpdate(dt);
  conf.forEach(p=>{p.x+=p.vx*dt;p.y+=p.vy*dt;p.vy+=70*dt});conf=conf.filter(p=>p.y<H+10);
  if(tm>nextChat){
    nextChat=tm+3.1;
    const m=T.filter(a=>a.mode==='meet'&&a.arr&&a.cur&&a.cur.hold),l=T.filter(a=>a.mode==='relax'&&a.arr&&a.cur&&a.cur.hold&&a.cur.kind!=='cue');
    if(m.length){const a=m[(chatN++)%m.length],kk=tm<kickU;a.bub={t:kk?(kickT==='tren'?KT[a.id]:KN[a.id]):pick(LINES[a.id]),u:tm+3}}
    else if(l.length&&Math.random()<.55){const a=pick(l);a.bub={t:pick(LOUNGE),u:tm+2.6}}
  }
}
/* ===== layar rapat, ON AIR, panel atas ===== */
function meetScreen(){
  const x=70,y=104,w=270,h=118;
  rr(x-6,y-6,w+12,h+12,7,'#0b0d22',GOLD,1.5);
  c.fillStyle=lg(x,y,x+w,y+h,[[0,'#10204a'],[1,'#0b1233']]);c.fillRect(x,y,w,h);
  c.fillStyle='rgba(255,255,255,.05)';c.fillRect(x,y,w,26);
  let hd='RUANG RAPAT',ls=['Belum ada rapat.','Mulai riset tren dari panel kanan.'];
  if(S){const tp=Array.isArray(S.topics)?S.topics:[];
    if(tm<kickU&&kickT==='tren'){hd='KICK-OFF RAPAT';ls=['1. Konten apa yang kita riset?','2. Sumber: web + RSS','3. Rika mulai menyisir tren']}
    else if(tm<kickU){hd='KICK-OFF PRODUKSI';ls=['Topik: '+(S.topik||'-'),'Sari cek fakta > Dito tulis','Maya review > Doni dan Vina']}
    else if(S.stage==='pilih'){hd='DAFTAR TOPIK USULAN';ls=tp.slice(0,4).map(t=>t.n+'. '+t.teks);if(!ls.length)ls=['Rekomendasi siap.','Pilih topik di panel kanan.']}
    else if(S.stage==='tren'){hd='RISET TREN';ls=['Mengumpulkan data web + RSS...']}
    else if(S.stage==='naskah'){hd='TOPIK TERPILIH';ls=[S.topik||'-','Riset fakta > Naskah > Review']}
    else if(S.stage==='selesai'){hd='SELESAI';ls=[S.topik||'-','Naskah siap, lanjut produksi video.']}}
  c.letterSpacing='1.5px';tx(hd,x+12,y+18,11.5,GOLD2,'left');c.letterSpacing='0px';
  ls.slice(0,4).forEach((l,i)=>tx(fit(l,w-24,12),x+12,y+46+i*21,12,'#dfe6ff','left',600));
  ell(x+w-14,y+13,3.5,3.5,Math.sin(tm*3)>0?'#3ddc97':'#1d6a4a');
}
function onair(){
  const live=stat(T[5])==='working'||stat(T[6])==='working';
  rr(1040,100,110,34,6,'#12081a',live?'#ff4466':'#5a2a3a',2);
  if(live){c.shadowColor='#ff4466';c.shadowBlur=14}
  c.letterSpacing='3px';tx('ON AIR',1096,124,15,live?(Math.sin(tm*4)>-.3?'#ff4466':'#a03048'):'#6a3040');c.letterSpacing='0px';c.shadowBlur=0;
}
function topbar(){
  const d=new Date(),p=n=>String(n).padStart(2,'0'),hh=d.getHours()+d.getMinutes()/60,J=jk(),buka=hh>=J[0]&&hh<J[1];
  /* papan logo */
  rr(470,10,260,38,10,lg(0,10,0,48,[[0,'#1b1f45'],[1,'#0f1230']]),GOLD,1.8);
  c.letterSpacing='4px';tx('STUDIOOS',601,32,19,GOLD2);c.letterSpacing='2px';tx('AI CONTENT AGENCY',601,44,7.5,'#cfd4ee',null,600);c.letterSpacing='0px';
  /* jam kerja */
  rr(40,12,340,34,17,'rgba(0,0,0,.4)',buka?'rgba(61,220,151,.5)':'rgba(255,107,107,.5)',1.2);
  ell(62,29,5,5,buka?'#3ddc97':'#ff6b6b');
  tx(buka?'BUKA':'TUTUP',76,33.5,12,buka?'#3ddc97':'#ff8a8a','left');
  tx('JAM KERJA '+p(J[0])+'.00 - '+p(J[1])+'.00',134,33.5,11,GOLD2,'left');
  tx(p(d.getHours())+':'+p(d.getMinutes())+':'+p(d.getSeconds()),372,34,15,'#fff','right');
  /* status tahap */
  const nm={idle:'SIAGA',tren:'RISET TREN',pilih:'PILIH TOPIK',naskah:'MENULIS NASKAH',selesai:'NASKAH SIAP',error:'ADA KENDALA'};
  const g=S?S.stage:'idle',bz=T.some(a=>stat(a)==='working');
  rr(850,12,310,34,17,'rgba(0,0,0,.4)','rgba(232,201,106,.4)',1.2);
  ell(872,29,5,5,bz?'#ff9d00':'#3ddc97');
  tx(bz?'KERJA: '+(nm[g]||g.toUpperCase()):'STATUS: '+(nm[g]||g.toUpperCase()),888,33.5,11.5,'#e8e8ff','left');
}
function glows(){
  const k=Math.min(1,SKY.dark/.3);
  c.globalCompositeOperation='lighter';
  if(k>.15)for(let px=70;px<W-60;px+=130){const g=c.createRadialGradient(px+35,26,2,px+35,70,150);g.addColorStop(0,'rgba(255,230,170,'+(.2*k)+')');g.addColorStop(1,'rgba(255,230,170,0)');c.fillStyle=g;c.fillRect(px-120,0,310,230)}
  T.forEach((a,i)=>{if(stat(a)==='working'&&a.mode==='desk'){const x=i<5?DESKX[i]-26:DESKX[i];const g=c.createRadialGradient(x,380,2,x,380,70);g.addColorStop(0,a.shirt+'55');g.addColorStop(1,a.shirt+'00');c.fillStyle=g;c.fillRect(x-80,300,160,160)}});
  c.globalCompositeOperation='source-over';
}
function draw(){
  const hnow=nowH(),key=Math.floor(hnow*6);if(key!==bgKey){bgKey=key;buildBg()}
  c=main;c.setTransform(2,0,0,2,0,0);c.drawImage(bg,0,0,W,H);
  /* lampu merah menara */
  ell(BEACON[0],BEACON[1],2.6,2.6,Math.sin(tm*3)>0?'#ff3344':'#661020');
  meetScreen();onair();
  const L=[];
  T.forEach((a,i)=>{
    L.push({k:398,f:()=>chairOffice(DESKX[i],396)},{k:a.y+.1+(a.sk>.5?.2:0),f:()=>person(a)},{k:420+i*.001,f:()=>desk(i)});
  });
  [[130,448],[195,448],[260,448],[68,468]].forEach(m=>L.push({k:m[1]-.6,f:()=>chairMeet(m[0],m[1])}));
  L.push({k:484,f:mtable});
  [[120,514],[195,514],[270,514]].forEach(m=>L.push({k:m[1]+.6,f:()=>chairMeet(m[0],m[1]+4)}));
  L.push({k:656,f:billiard},{k:657,f:counter},{k:640,f:sofaBack},{k:655,f:sofaFront},{k:700,f:coffeeTable},{k:720,f:()=>plant(1160,722,1.1)},{k:521,f:()=>plant(414,540,.9)},{k:541,f:()=>plant(40,545,.9)},{k:722,f:()=>plant(1040,724,1)},{k:510,f:()=>plant(918,510,.8)});
  L.sort((p,q)=>p.k-q.k).forEach(i=>i.f());
  /* malam: redupkan interior */
  const dk=SKY.dark;if(dk>.01){c.fillStyle='rgba(8,10,46,'+(dk*.9).toFixed(3)+')';c.fillRect(14,FL,W-28,H-FL)}
  glows();
  conf.forEach(p=>{c.save();c.translate(p.x,p.y);c.rotate(p.r+tm*4);c.fillStyle=p.c;c.fillRect(-3,-2,6,4);c.restore()});
  topbar();
  T.slice().sort((p,q)=>p.y-q.y).forEach(label);
}
function loop(now){const dt=Math.min(.05,(now-last)/1000);last=now;update(dt);draw();requestAnimationFrame(loop)}
async function poll(){try{S=await (await fetch('/api/state')).json();sync()}catch(e){}}
buildBg();poll();setInterval(poll,1500);requestAnimationFrame(loop);
window.__kantor={T,adv:s=>{for(let i=0;i<s*20;i++)update(.05);draw()},get S(){return S},set S(v){S=v;sync()},cheer:cheerNow,kick};
})();