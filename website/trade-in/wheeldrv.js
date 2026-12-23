// Swaps the old "$250 trade-in" picture for wheel-banner.html in N2 wheel descriptions.
// Run in a signed-in N2 tab. WTB.run1(code,'dry') previews; WTB.restore(code) puts the old description back.
(function(){
const DB='hdwtb',U='/Fenix/apps/N2PS/FullWebSpec.aspx?kz=',D='ctl00$c9$vwebdescription$r2',F='ctl00$c9$vwebfooter$r2',KEEP=[F,'ctl00$c9$vwebspec$r2','ctl00$c9$vmetadescription','ctl00$c9$vpagetitle','ctl00$c9$vkeywords','ctl00$c9$vproddesc'];
const idb=()=>new Promise((s,j)=>{const r=indexedDB.open(DB,1);r.onupgradeneeded=()=>['bak','img','log'].forEach(x=>r.result.createObjectStore(x));r.onsuccess=()=>s(r.result);r.onerror=()=>j(r.error)});
let H;const db=async()=>H||(H=await idb());
const put=async(st,k,v)=>{const d=await db();return new Promise((s,j)=>{const t=d.transaction(st,'readwrite');t.objectStore(st).put(v,k);t.oncomplete=()=>s();t.onerror=()=>j(t.error)})};
const get=async(st,k)=>{const d=await db();return new Promise((s,j)=>{const q=d.transaction(st).objectStore(st).get(k);q.onsuccess=()=>s(q.result);q.onerror=()=>j(q.error)})};
const all=async st=>{const d=await db();return new Promise((s,j)=>{const o={};const c=d.transaction(st).objectStore(st).openCursor();c.onsuccess=()=>{const x=c.result;if(x){o[x.key]=x.value;x.continue()}else s(o)};c.onerror=()=>j(c.error)})};
const sha=async s=>[...new Uint8Array(await crypto.subtle.digest('SHA-256',new TextEncoder().encode(s)))].map(x=>x.toString(16).padStart(2,'0')).join('');
// Backups keep each embedded picture once, in the img store, and a [[img:hash]] token in the text.
const pack=async h=>{const m=[...new Set(h.match(/data:image\/[a-z+]+;base64,[A-Za-z0-9+\/=\s]+/g)||[])];for(const x of m){const k=await sha(x);if(!(await get('img',k)))await put('img',k,x);h=h.split(x).join('[[img:'+k+']]')}return h};
const unpack=async h=>{for(const t of new Set(h.match(/\[\[img:[0-9a-f]{64}\]\]/g)||[]))h=h.split(t).join(await get('img',t.slice(6,-2)));return h};
async function load(code){const h=await(await fetch(U+encodeURIComponent(code)+'&wt=popup',{cache:'no-store'})).text();const d=new DOMParser().parseFromString(h,'text/html');const f={};d.querySelectorAll('input,textarea').forEach(e=>{if(e.name&&!['button','submit','image'].includes(e.type))f[e.name]=e.value});return{f,sid:(h.match(/sessionID="([a-z0-9]+)"/)||[])[1],ok:f['ctl00$c9$vprodcode']===code}}
const E=s=>encodeURIComponent(String(s).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;'));
const ORDER=['__VIEWSTATE','__VIEWSTATEGENERATOR','ctl00$c9$vprodcode','ctl00$c9$vproddesc','ctl00$c9$vopenai',D,F,'ctl00$c9$vwebspec$r2','ctl00$c9$vpopuptype','ctl00$c9$vaipagetitle','ctl00$c9$vaimeta','ctl00$c9$vpagetitle','ctl00$c9$vkeywords','ctl00$c9$vmetadescription','ctl00$c9$__MAXTABS','ctl00$c9$TDMask$_rx'];
async function save(code,f,sid){const p=ORDER.map(k=>k+'='+(/\$r2$/.test(k)?E(f[k]||''):encodeURIComponent(f[k]||'')));p.push('__SRC=1','__SRV=save','__SID='+sid,'__EVENTTARGET='+encodeURIComponent('ctl00$c9$__MIXED'),'');const t=await(await fetch(U+encodeURIComponent(code)+'&wt=popup&i='+sid+'&src=postedit',{method:'POST',headers:{'Content-Type':'application/x-www-form-urlencoded; charset=UTF-8'},body:p.join('&')})).text();return{ok:/ClosePopup\(\);uf\(/.test(t),resp:t.slice(0,200)}}
const OLD=/<p[^>]*>\s*<a [^>]*trade-in-wheels-tyres[^>]*>\s*<img [^>]*>\s*<\/a>\s*<\/p>/gi;
function swap(h){if(h.includes('hd-tradein'))return{how:'done'};const n=(h.match(OLD)||[]).length;let i=0,out,how;
 if(n){out=h.replace(OLD,()=>i++?'':WTB.block);how='swap'+n}
 else if(!h.trim()){out=WTB.block;how='only'}
 else{const m=h.match(/<h3[^>]*>\s*Will it fit my car\?/i);if(m){out=h.slice(0,m.index)+WTB.block+'\n'+h.slice(m.index);how='add'}else if(WTB.top){out=WTB.block+'\n'+h;how='top'}else return{how:'nospot'}}
 return{how,out,left:(out.match(/trade-in-wheels-tyres/g)||[]).length}}
const norm=s=>(s||'').replace(/\r\n/g,'\n').trim();
async function run1(code,dry){const L=await load(code);if(!L.ok)return{code,err:'load'};const f=L.f,o=f[D]||'',s=swap(o);
 if(!s.out||s.left!==1||dry)return{code,how:s.how,left:s.left,from:o.length,to:(s.out||'').length};
 if(!(await get('bak',code)))await put('bak',code,{desc:await pack(o),name:f['ctl00$c9$vproddesc'],at:Date.now()});
 if((await unpack((await get('bak',code)).desc))!==o)return{code,err:'backup'};
 const keep=KEEP.map(k=>norm(f[k]));f[D]=s.out;const R=await save(code,f,L.sid);if(!R.ok)return{code,err:'save',resp:R.resp};
 const v=(await load(code)).f,r={code,how:s.how,desc:norm(v[D])===norm(s.out),rest:KEEP.every((k,i)=>norm(v[k])===keep[i]),from:o.length,to:s.out.length};r.ok=r.desc&&r.rest;await put('log',code,r);return r}
async function restore(code){const b=await get('bak',code);if(!b)return'no backup';const L=await load(code);L.f[D]=await unpack(b.desc);return save(code,L.f,L.sid)}
async function loop(codes,n){WTB.st={done:0,ok:0,bad:[],total:codes.length};const q=codes.slice();await Promise.all(Array.from({length:n||3},async()=>{while(q.length&&!WTB.stop){const c=q.shift();let r;try{r=await run1(c)}catch(e){r={code:c,err:String(e)}}WTB.st.done++;if(r.ok||r.how==='done')WTB.st.ok++;else{WTB.st.bad.push(r);if(WTB.st.bad.filter(x=>x.err||x.desc===false||x.rest===false).length>=5)WTB.stop='too many errors'}}}));WTB.st.end=1}
window.WTB={get,all,load,swap,run1,restore,loop,sha};
})();
