const b=document.querySelector('.menu'),n=document.getElementById('menu');
const set=o=>{n.classList.toggle('on',o);b.setAttribute('aria-expanded',o);b.textContent=o?'Zavřít':'Menu'};
b.onclick=()=>set(!n.classList.contains('on'));n.onclick=e=>{if(e.target.closest('a'))set(false)};
addEventListener('keydown',e=>{if(e.key==='Escape'&&n.classList.contains('on')){set(false);b.focus()}});

// EP se přehrává místo obalu, YouTube se načte až po kliknutí na skladbu
let hraje=null;
const obal=document.getElementById('obal'),skladby=[...document.querySelectorAll('[data-od]')];
document.addEventListener('click',e=>{
const t=e.target.closest('[data-od]');if(!t||e.metaKey||e.ctrlKey||e.shiftKey)return;
e.preventDefault();
const f=document.createElement('iframe');
f.src='https://www.youtube-nocookie.com/embed/10xML7z1EeA?autoplay=1&rel=0&playsinline=1&enablejsapi=1&start='+t.dataset.od;
f.title='EP Na Prahu New Orleans';f.allow='autoplay; encrypted-media; picture-in-picture; fullscreen';f.allowFullscreen=true;f.referrerPolicy='strict-origin-when-cross-origin';
poslouchej(f);obal.replaceChildren(f);skladby.forEach(a=>a===t?a.setAttribute('aria-current','true'):a.removeAttribute('aria-current'));ztis(f);
if(innerWidth<821)obal.scrollIntoView({block:'center'})
});
// když se pustí jedno video, ostatní se zastaví
const ztis=krome=>document.querySelectorAll('iframe').forEach(f=>{if(f!==krome)f.contentWindow.postMessage('{"event":"command","func":"pauseVideo","args":""}','https://www.youtube-nocookie.com')});
const YT='https://www.youtube-nocookie.com',poslouchej=f=>f.addEventListener('load',()=>f.contentWindow.postMessage('{"event":"listening","id":1}',YT));
document.querySelectorAll('[data-video]').forEach(poslouchej);
addEventListener('message',e=>{if(e.origin!==YT)return;let d;try{d=JSON.parse(e.data)}catch{return}
if(d.info&&d.info.playerState===1){const f=[...document.querySelectorAll('iframe')].find(f=>f.contentWindow===e.source);if(f&&hraje!==f){hraje=f;ztis(f)}}
else if(d.info&&d.info.playerState===2&&hraje&&hraje.contentWindow===e.source)hraje=null});
// menu zůstává nahoře, logo se při posunu zmenší
const hlava=document.querySelector('header'),posun=()=>hlava.classList.toggle('mala',scrollY>90);
addEventListener('scroll',posun,{passive:true});posun();
// po datu koncertu se termín sám přesune z přehledu do archivu, rozhoduje datum v Česku
const dnes=new Intl.DateTimeFormat('sv-SE',{timeZone:'Europe/Prague',year:'numeric',month:'2-digit',day:'2-digit'}).format(new Date());
document.querySelectorAll('.koncerty li[data-den],.terminy li[data-den]').forEach(l=>{if(l.dataset.den<dnes)l.hidden=true});
const budouci=document.getElementById('budouci');
if(budouci)[...budouci.content.children].forEach(l=>{if(l.dataset.den>=dnes)return;const r=l.dataset.den.slice(0,4);let s=document.querySelector(`.rok[data-rok="${r}"]`);if(!s){s=document.createElement('section');s.className='rok';s.dataset.rok=r;s.innerHTML=`<h3>${r}</h3><ol></ol>`;document.querySelector('.archiv-uvod').after(s)}s.querySelector('ol').prepend(l)});
document.querySelectorAll('.akce').forEach(a=>{if(a.dataset.den<dnes)a.querySelectorAll('.jenbud').forEach(x=>x.hidden=true)});
document.querySelectorAll('.dalsi').forEach(s=>{if(!s.querySelector('li:not([hidden])'))s.hidden=true});
const zadny=document.querySelector('.zadny');if(zadny&&!document.querySelector('.terminy li:not([hidden])'))zadny.hidden=false;
// prohlížení fotek
const fotky=[...document.querySelectorAll('.fotky a')];
if(fotky.length){let i=0;const d=document.createElement('dialog');d.className='foto';d.setAttribute('aria-label','Fotka');d.innerHTML='<img alt=""><div><button type="button">Předchozí</button><span></span><button type="button">Další</button><button type="button">Zavřít</button></div>';document.body.append(d);
const im=d.querySelector('img'),[pred,dal,zav]=d.querySelectorAll('button'),ukaz=n=>{i=(n+fotky.length)%fotky.length;im.src=fotky[i].href;im.alt=fotky[i].firstElementChild.alt;d.querySelector('span').textContent=(i+1)+' / '+fotky.length;new Image().src=fotky[(i+1)%fotky.length].href};
document.addEventListener('click',e=>{const a=e.target.closest('.fotky a');if(!a||e.metaKey||e.ctrlKey||e.shiftKey)return;e.preventDefault();ukaz(fotky.indexOf(a));d.showModal()});
pred.onclick=()=>ukaz(i-1);dal.onclick=()=>ukaz(i+1);zav.onclick=()=>d.close();im.onclick=()=>ukaz(i+1);
d.addEventListener('keydown',e=>{if(e.key==='ArrowLeft')ukaz(i-1);if(e.key==='ArrowRight')ukaz(i+1)});
let x0=null;d.addEventListener('touchstart',e=>x0=e.touches.length>1?null:e.touches[0].clientX,{passive:true});d.addEventListener('touchend',e=>{if(x0===null)return;const r=e.changedTouches[0].clientX-x0;if(Math.abs(r)>60)ukaz(i+(r<0?1:-1))})}
