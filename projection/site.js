const slides=[...document.querySelectorAll('.slide')];let cur=0;
const dots=document.getElementById('dots');dots.innerHTML=slides.map((s,i)=>`<button aria-label="${s.dataset.title}" title="${s.dataset.title}" data-i="${i}"></button>`).join('');
function show(i,push){cur=Math.max(0,Math.min(slides.length-1,i));slides.forEach((s,j)=>s.classList.toggle('active',j==cur));
 document.getElementById('navpos').textContent=(cur+1)+' / '+slides.length;document.getElementById('navtitle').textContent=slides[cur].dataset.title;
 dots.querySelectorAll('button').forEach((d,j)=>d.classList.toggle('on',j==cur));
 document.getElementById('prevBtn').disabled=cur==0;document.getElementById('nextBtn').disabled=cur==slides.length-1;
 const nb=document.getElementById('nextBottom');if(cur<slides.length-1){nb.style.display='';nb.textContent='Next: '+slides[cur+1].dataset.title+' →';}else nb.style.display='none';
 if(push!==false)history.replaceState(null,'','#s'+cur);window.scrollTo(0,0);}
document.getElementById('prevBtn').onclick=()=>show(cur-1);document.getElementById('nextBtn').onclick=()=>show(cur+1);
document.getElementById('nextBottom').onclick=()=>show(cur+1);
dots.onclick=e=>{if(e.target.dataset.i)show(+e.target.dataset.i);};
document.addEventListener('keydown',e=>{if(e.key=='ArrowRight')show(cur+1);if(e.key=='ArrowLeft')show(cur-1);});
show(parseInt((location.hash.match(/#s(\d+)/)||[])[1]||0),false);
window.addEventListener('hashchange',()=>{const m=location.hash.match(/#s(\d+)/);if(m&&+m[1]!==cur)show(+m[1],false);});
// hover tooltips for charts
(function(){const tip=document.createElement('div');tip.className='tip';document.body.appendChild(tip);
function put(e,t){tip.innerHTML=t.dataset.tip;tip.style.display='block';const w=tip.offsetWidth,h=tip.offsetHeight;let x=e.clientX+14,y=e.clientY+14;if(x+w>innerWidth-8)x=e.clientX-w-14;if(y+h>innerHeight-8)y=e.clientY-h-14;tip.style.left=Math.max(4,x)+'px';tip.style.top=Math.max(4,y)+'px';}
document.addEventListener('mousemove',e=>{const t=e.target.closest&&e.target.closest('[data-tip]');if(t)put(e,t);else tip.style.display='none';});
document.addEventListener('click',e=>{const t=e.target.closest&&e.target.closest('[data-tip]');if(t)put(e,t);});
document.addEventListener('mouseleave',()=>tip.style.display='none');})();
