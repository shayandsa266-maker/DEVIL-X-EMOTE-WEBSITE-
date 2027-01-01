// DEVIL X energy effects: ব্যানারে বিদ্যুৎ, পেছনে শক্তির কণা
(()=>{
if(matchMedia('(prefers-reduced-motion:reduce)').matches)return;
const DPR=Math.min(devicePixelRatio||1,1.5),R=Math.random,TAU=Math.PI*2;
const canvas=(css)=>{const c=document.createElement('canvas');c.setAttribute('aria-hidden','true');c.style.cssText='pointer-events:none;'+css;return c};
const fit=(c,w,h)=>{c.width=w*DPR;c.height=h*DPR;const g=c.getContext('2d');g.setTransform(DPR,0,0,DPR,0,0);return g};
// আগে থেকে আঁকা আলোর বিন্দু (ফোনে দ্রুত চলে)
const glow=document.createElement('canvas');glow.width=glow.height=64;
{const g=glow.getContext('2d'),r=g.createRadialGradient(32,32,0,32,32,32);r.addColorStop(0,'#fff');r.addColorStop(.18,'#8fe3ff');r.addColorStop(.45,'#1d6bff66');r.addColorStop(1,'#1d6bff00');g.fillStyle=r;g.fillRect(0,0,64,64)}
const dot=(g,x,y,s,a)=>{g.globalAlpha=a;g.drawImage(glow,x-s/2,y-s/2,s,s);g.globalAlpha=1};

const back=canvas('position:fixed;inset:0;width:100%;height:100%;z-index:-1');
document.body.prepend(back);
let W,H,bg;const size=()=>{W=innerWidth;H=innerHeight;bg=fit(back,W,H)};size();addEventListener('resize',size);
const motes=Array.from({length:46},()=>({x:R(),y:R(),z:.3+R()*.7,p:R()*TAU}));

// ব্যানারের চারপাশে বিদ্যুৎ
const hero=document.querySelector('.hero'),PAD=34;let hc,hg,hw=0,hh=0,seen=true,arcs=[],nextArcs=0;
if(hero){hc=canvas(`position:absolute;left:-${PAD}px;top:-${PAD}px;z-index:2`);hero.append(hc);
 new ResizeObserver(()=>{if(!hero.offsetWidth)return;hw=hero.offsetWidth+PAD*2;hh=hero.offsetHeight+PAD*2;hc.style.width=hw+'px';hc.style.height=hh+'px';hg=fit(hc,hw,hh)}).observe(hero);
 new IntersectionObserver(e=>seen=e[0].isIntersecting).observe(hero)}
const edge=t=>{const w=hw-PAD*2,h=hh-PAD*2,P=2*(w+h);let d=((t%1)+1)%1*P;
 if(d<w)return[PAD+d,PAD,0,-1];d-=w;if(d<h)return[PAD+w,PAD+d,1,0];d-=h;if(d<w)return[PAD+w-d,PAD+h,0,1];return[PAD,PAD+h-(d-w),-1,0]};
const bolt=(g,pts,w)=>{const path=()=>{g.beginPath();pts.forEach((p,i)=>i?g.lineTo(p[0],p[1]):g.moveTo(p[0],p[1]))};
 g.lineJoin='round';path();g.strokeStyle='#1d6bff55';g.lineWidth=w*6;g.stroke();g.strokeStyle='#4cc9ffcc';g.lineWidth=w*2.2;g.stroke();g.strokeStyle='#fff';g.lineWidth=w*.8;g.stroke()};
const makeArcs=()=>{arcs=Array.from({length:4},()=>{const s=R(),len=.08+R()*.14,out=R()<.5?1:-.4;
 return Array.from({length:13},(_,i)=>{const[x,y,nx,ny]=edge(s+len*i/12),j=(i&&i<12?(R()*16-4)*out:0);return[x+nx*j+R()*4-2,y+ny*j+R()*4-2]})});
 if(R()<.35){const[x,y,nx,ny]=edge(R()),b=[[x,y]];for(let i=1;i<6;i++)b.push([x+nx*i*6+R()*14-7,y+ny*i*6+R()*14-7]);arcs.push(b)}};

let last=0;
function frame(now){requestAnimationFrame(frame);const k=Math.min((now-last)/16.7,3);last=now;const t=now/1000;
 bg.clearRect(0,0,W,H);bg.globalCompositeOperation='lighter';
 for(const m of motes){m.y-=.0007*m.z*k;if(m.y<-.05){m.y=1.05;m.x=R()}const x=m.x*W+Math.sin(t*.7+m.p)*18*m.z,y=m.y*H;dot(bg,x,y,6+m.z*m.z*26,.25+.45*Math.abs(Math.sin(t*1.3+m.p)))}
 if(hg&&seen&&hero.offsetWidth){hg.clearRect(0,0,hw,hh);hg.globalCompositeOperation='lighter';
  if(now>nextArcs){makeArcs();nextArcs=now+70+R()*60}
  arcs.forEach(a=>bolt(hg,a,1.1));
  // দুটো ধূমকেতু বর্ডার ধরে ঘোরে
  for(const s of[0,.5])for(let i=0;i<26;i++){const[x,y]=edge(t*.22+s-i*.006);dot(hg,x,y,34*(1-i/28),(1-i/26)*.8)}}
}
requestAnimationFrame(frame);
})();
