// ImanBuds offline cache. Change VERSION whenever you upload new files.
const VERSION='noor-kids-v8';
const FILES=[
"./",
"index.html",
"manifest.webmanifest",
"icons/icon-192.png",
"icons/icon-512.png",
"audio/clothes.mp3",
"audio/wc.mp3",
"audio/wcout.mp3",
"audio/ate.mp3",
"audio/out.mp3",
"audio/eat.mp3",
"audio/sneeze.mp3",
"audio/good.mp3",
"audio/kursi.mp3",
"audio/s_fatiha.mp3",
"audio/s_ikhlas.mp3",
"audio/s_falaq.mp3",
"audio/s_nas.mp3",
"audio/s_kawthar.mp3",
"audio/s_asr.mp3",
"audio/s_nasr.mp3",
"audio/s_kafirun.mp3",
"audio/s_quraysh.mp3",
"audio/salam.mp3",
"audio/astg.mp3",
"audio/bism.mp3",
"audio/fatimah.mp3",
"audio/h33.mp3",
"audio/s33.mp3",
"audio/a33.mp3",
"audio/hasbi.mp3",
"audio/kalimat.mp3",
"audio/radi.mp3",
"audio/sayyid.mp3",
"audio/sleep.mp3",
"audio/subhan.mp3",
"audio/tahlil.mp3",
"audio/tahlil_s.mp3",
"audio/wake.mp3",
"audio/learn.mp3",
"audio/parents.mp3",
"audio/s_naba.mp3",
"audio/s_naziat.mp3",
"audio/s_abasa.mp3",
"audio/s_takwir.mp3",
"audio/s_infitar.mp3",
"audio/s_inshiqaq.mp3",
"audio/s_tariq.mp3",
"audio/s_ghashiyah.mp3",
"audio/s_fajr.mp3",
"audio/s_balad.mp3",
"audio/s_shams.mp3",
"audio/s_layl.mp3",
"audio/s_duha.mp3",
"audio/s_sharh.mp3",
"audio/s_tin.mp3",
"audio/s_alaq.mp3",
"audio/s_qadr.mp3",
"audio/s_bayyinah.mp3",
"audio/s_zalzalah.mp3",
"audio/s_adiyat.mp3",
"audio/s_qariah.mp3",
"audio/s_takathur.mp3",
"audio/s_humazah.mp3",
"audio/s_fil.mp3",
"audio/s_maun.mp3",
"audio/s_masad.mp3",
"audio/s_mutaffifin.mp3",
"audio/s_buruj.mp3",
"audio/s_ala.mp3"
];
self.addEventListener('install',e=>{e.waitUntil(caches.open(VERSION).then(c=>c.addAll(FILES.map(f=>new Request(f,{cache:'reload'})))).then(()=>self.skipWaiting()))});
self.addEventListener('activate',e=>{e.waitUntil(caches.keys().then(k=>Promise.all(k.filter(x=>x!==VERSION).map(x=>caches.delete(x)))).then(()=>self.clients.claim()))});
self.addEventListener('fetch',e=>{
  const r=e.request;if(r.method!=='GET')return;
  const u=new URL(r.url);
  if(u.origin===location.origin){
    // app files: use the saved copy, update in the background for HTML
    e.respondWith(caches.match(r,{ignoreSearch:true}).then(hit=>{
      const net=fetch(r).then(res=>{if(res.ok&&(r.mode==='navigate'||u.pathname.endsWith('.html'))){const c=res.clone();caches.open(VERSION).then(x=>x.put(r,c))}return res}).catch(()=>hit);
      return hit||net;}));
  }else if(/fonts\.(googleapis|gstatic)\.com$/.test(u.hostname)){
    // fonts: save after first load so Arabic and Malayalam look right offline too
    e.respondWith(caches.open(VERSION).then(c=>c.match(r).then(hit=>hit||fetch(r).then(res=>{c.put(r,res.clone());return res}).catch(()=>hit))));
  }
});
