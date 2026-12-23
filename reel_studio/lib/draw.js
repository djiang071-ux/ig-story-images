// 共用繪圖工具：所有動畫都是時間 t 的純函式，逐格輸出不會掉格
const W=1080,H=1920,REG={};
const clamp=(x,a=0,b=1)=>Math.max(a,Math.min(b,x)),lerp=(a,b,k)=>a+(b-a)*k;
const seg=(t,a,b)=>clamp((t-a)/(b-a));
const E={
  in:k=>k*k*k,out:k=>1-(1-k)**3,io:k=>k<.5?4*k*k*k:1-(-2*k+2)**3/2,
  back:k=>1+2.7*(k-1)**3+1.7*(k-1)**2,
  elastic:k=>k<=0?0:k>=1?1:2**(-9*k)*Math.sin((k*9-.75)*2.0944)+1,
  bounce:k=>{const n=7.5625,d=2.75;return k<1/d?n*k*k:k<2/d?n*(k-=1.5/d)*k+.75:k<2.5/d?n*(k-=2.25/d)*k+.9375:n*(k-=2.625/d)*k+.984375}
};
const pop=(t,t0,d=.45)=>E.back(seg(t,t0,t0+d));
const rng=s=>()=>{s|=0;s=s+0x6D2B79F5|0;let t=Math.imul(s^s>>>15,1|s);t=t+Math.imul(t^t>>>7,61|t)^t;return((t^t>>>14)>>>0)/4294967296};
const hex=h=>[1,3,5].map(i=>parseInt(h.slice(i,i+2),16));
const mix=(a,b,k)=>{const x=hex(a),y=hex(b);return'#'+x.map((v,i)=>Math.round(lerp(v,y[i],k)).toString(16).padStart(2,'0')).join('')};
const alpha=(h,a)=>{const x=hex(h);return`rgba(${x},${a})`};
const readTime=s=>Math.max(1.8,1.0+[...s].length*.17); // 觀眾看完這句話需要的秒數
// 品牌黑金質感：深黑底、右上金色光暈，搭配不同光效輪替。v：bokeh 光斑 / beams 光束 / grid 透視網格 / dust 金粉
const LX=(()=>{const r=rng(168);return Array.from({length:46},()=>[r(),r(),r(),r()])})();
// 同一種質感、四種底色：黑金 / 午夜藍 / 墨綠 / 酒紅
const TONE={bokeh:{b:'#060503',g:'122,88,28',m:'#2b2213',d:'#120d05'},beams:{b:'#040716',g:'46,78,168',m:'#1b2850',d:'#0a1028'},grid:{b:'#030f0c',g:'22,112,86',m:'#143c31',d:'#071c16'},dust:{b:'#12040a',g:'146,36,60',m:'#4a1826',d:'#210810'}};
function luxe(c,t,v){const T=TONE[v];c.fillStyle=T.b;c.fillRect(0,0,W,H);const gl=(x,y,R,a,k=T.g)=>{const g=c.createRadialGradient(x,y,0,x,y,R);g.addColorStop(0,`rgba(${k||'122,88,28'},${a})`);g.addColorStop(.5,`rgba(${k||'122,88,28'},${a*.38})`);g.addColorStop(1,'rgba(0,0,0,0)');c.fillStyle=g;c.fillRect(0,0,W,H)};
  gl(760+Math.sin(t*.35)*90,230+Math.cos(t*.3)*50,1150,.62);gl(180+Math.cos(t*.27)*70,1560,900,.26);gl(930,120,620,.16,'214,166,70');
  if(v==='bokeh')LX.slice(0,34).forEach(q=>{const x=q[0]*W+Math.sin(t*.4+q[2]*9)*34,y=((q[1]*H*1.1-t*(9+q[3]*16))%(H*1.1)+H*1.1)%(H*1.1)-60,R=14+q[2]*46,a=(.07+.12*q[3])*(.65+.35*Math.sin(t*1.1+q[0]*20));const g=c.createRadialGradient(x,y,0,x,y,R);g.addColorStop(0,`rgba(226,178,74,${a})`);g.addColorStop(.75,`rgba(226,178,74,${a*.8})`);g.addColorStop(1,'rgba(226,178,74,0)');c.fillStyle=g;c.fillRect(x-R,y-R,2*R,2*R)});
  if(v==='beams')for(let i=0;i<7;i++){const a=(i-3)*.17+Math.sin(t*.22+i*1.7)*.07,w=.022+.012*(i%3);c.save();c.translate(W*.62,-260);c.rotate(a);const g=c.createLinearGradient(0,0,0,2100);const o=.10+.07*Math.sin(t*.6+i*2);g.addColorStop(0,`rgba(255,214,120,${o})`);g.addColorStop(1,'rgba(255,214,120,0)');c.fillStyle=g;c.beginPath();c.moveTo(-10,0);c.lineTo(10,0);c.lineTo(2200*w+20,2200);c.lineTo(-2200*w-20,2200);c.fill();c.restore()}
  if(v==='grid'){c.save();const hy=1180;const m=c.createLinearGradient(0,hy,0,H);m.addColorStop(0,'rgba(206,160,62,.05)');m.addColorStop(1,'rgba(206,160,62,.34)');c.strokeStyle=m;c.lineWidth=2;c.beginPath();for(let i=-14;i<=14;i++){c.moveTo(W/2+i*36,hy);c.lineTo(W/2+i*260,H)}for(let i=0;i<13;i++){const k=((i+t*.55)%13)/13,y=hy+(H-hy)*k*k;c.moveTo(0,y);c.lineTo(W,y)}c.stroke();c.restore()}
  if(v==='dust'||v==='grid')LX.forEach(q=>{const y=((q[1]*H-t*(14+30*q[2]))%H+H)%H;circ(c,q[0]*W+Math.sin(t*.8+q[3]*8)*18,y,1.5+q[2]*2.8,`rgba(255,220,140,${(.25+.5*q[3])*(.55+.45*Math.sin(t*2+q[0]*30))})`)})}
const gold=(c,y,s)=>{const g=c.createLinearGradient(0,y-s*.5,0,y+s*.5);g.addColorStop(0,'#fff0b8');g.addColorStop(.45,'#f2cd68');g.addColorStop(1,'#c08a2a');return g};
const paint=(c,col,y,s)=>col==='gold'?gold(c,y,s):col;
// 四套黑金光效共用的底色設定
const GOLD=['bokeh','beams','grid','dust'];
const FONT={sans:'"Noto Sans TC"',serif:'"Noto Serif TC"',hand:'"LXGW WenKai TC"'};
function at(c,x,y,s,r,f){c.save();c.translate(x,y);if(r)c.rotate(r);if(Array.isArray(s))c.scale(s[0],s[1]);else c.scale(s,s);f();c.restore()}
function setFont(c,str,o){let s=o.size;const f=()=>c.font=`${o.weight||700} ${s}px ${FONT[o.font||'sans']}`;f();
  if(o.max){const w=c.measureText(str).width;if(w>o.max){s*=o.max/w;f()}}return s}
function text(c,str,x,y,o){c.save();const s=setFont(c,str,o);c.textAlign=o.align||'center';c.textBaseline='middle';
  if(o.alpha!=null)c.globalAlpha*=o.alpha;
  if(o.stroke){c.strokeStyle=o.stroke;c.lineWidth=o.sw||14;c.lineJoin='round';c.strokeText(str,x,y)}
  c.fillStyle=paint(c,o.color,y,s);c.fillText(str,x,y);const w=c.measureText(str).width;c.restore();return{w,s}}
// 逐字彈出，每個字晚一點點進場（重疊動作）
function kinetic(c,str,x,y,t,t0,o){c.save();const s=setFont(c,str,o);const ch=[...str],ws=ch.map(q=>c.measureText(q).width),tot=ws.reduce((a,b)=>a+b,0);
  let cx=(o.align==='left')?x:x-tot/2;c.textAlign='center';c.textBaseline='middle';
  ch.forEach((q,i)=>{const k=seg(t,t0+i*.045,t0+i*.045+.38);if(k>0){const e=E.back(k);c.save();c.globalAlpha*=clamp(k*3);
    c.translate(cx+ws[i]/2,y+(1-e)*s*.7);c.scale(.5+.5*e,.5+.5*e);
    if(o.stroke){c.strokeStyle=o.stroke;c.lineWidth=o.sw||14;c.lineJoin='round';c.strokeText(q,0,0)}
    c.fillStyle=paint(c,o.color,0,s);c.fillText(q,0,0);c.restore()}cx+=ws[i]});c.restore();return tot}
function rr(c,x,y,w,h,r,fill,stroke,lw){c.beginPath();c.roundRect(x,y,w,h,r);if(fill){c.fillStyle=fill;c.fill()}if(stroke){c.strokeStyle=stroke;c.lineWidth=lw||4;c.stroke()}}
function circ(c,x,y,r,fill,stroke,lw){c.beginPath();c.arc(x,y,Math.max(0,r),0,7);if(fill){c.fillStyle=fill;c.fill()}if(stroke){c.strokeStyle=stroke;c.lineWidth=lw||4;c.stroke()}}
function line(c,p,col,lw,dash){c.beginPath();p.forEach((q,i)=>i?c.lineTo(q[0],q[1]):c.moveTo(q[0],q[1]));c.strokeStyle=col;c.lineWidth=lw;c.lineCap='round';c.lineJoin='round';if(dash)c.setLineDash(dash);c.stroke();c.setLineDash([])}
function sky(c,a,b){const g=c.createLinearGradient(0,0,0,H);g.addColorStop(0,a);g.addColorStop(1,b);c.fillStyle=g;c.fillRect(0,0,W,H)}
function wrap(str,n){const ch=[...str];if(ch.length<=n)return[str];
  const cut=str.split(/(?<=[，。：、？！ ])/);const out=[];let cur='';
  for(const p of cut){if([...(cur+p)].length>n&&cur){out.push(cur);cur=p}else cur+=p}if(cur)out.push(cur);
  return out.flatMap(l=>{const q=[...l.trim()];if(q.length<=n+1)return[q.join('')];const h=Math.ceil(q.length/2);return[q.slice(0,h).join(''),q.slice(h).join('')]}).map(l=>l.replace(/[，。、]$/,''))}
// 會眨眼的硬幣角色；mood: 1 開心 0 普通 -1 驚慌
function coin(c,x,y,r,o={}){at(c,x,y,[o.sx||1,o.sy||1],o.rot||0,()=>{circ(c,0,r*.06,r,'#b8791a');circ(c,0,0,r,o.color||'#f6c445','#d99a22',r*.09);circ(c,0,0,r*.76,null,'rgba(255,255,255,.45)',r*.06);
  if(o.face){const b=o.blink?.12:1,m=o.mood||0,ey=-r*.1;for(const s of[-1,1]){c.save();c.translate(s*r*.3,ey);c.scale(1,b);circ(c,0,0,r*(m<0?.17:.11),m<0?'#fff':'#4a2c07');if(m<0)circ(c,0,0,r*.08,'#4a2c07');c.restore()}
    c.strokeStyle=c.fillStyle='#4a2c07';c.lineWidth=r*.08;c.lineCap='round';c.beginPath();if(m>0)c.arc(0,r*.12,r*.28,.2,2.94);else if(m<0){c.ellipse(0,r*.38,r*.15,r*.2,0,0,7);c.fill()}else{c.moveTo(-r*.18,r*.32);c.lineTo(r*.18,r*.32)}c.stroke()}
  else text(c,'$',0,r*.04,{size:r*1.05,weight:900,color:'#a86a10'})})}
let LOGO;
function logo(c,x,y,r){c.save();circ(c,x,y,r+r*.05,'#d4a52f');c.beginPath();c.arc(x,y,r,0,7);c.clip();c.drawImage(LOGO,x-r,y-r,2*r,2*r);c.restore()}
function chip(c,x,y,label,col){logo(c,x+44,y,44);if(label)text(c,label,x+106,y,{size:32,weight:700,color:col,align:'left'})}
function disclaimer(c,str,col,bg){c.save();setFont(c,str,{size:26,weight:500,max:900});const w=c.measureText(str).width+48;if(bg)rr(c,W/2-w/2,1548,w,52,26,bg);c.restore();text(c,str,W/2,1575,{size:26,weight:500,color:col,max:900})}
// 片尾：轉場方式依版型不同（iris 圓形展開 / up 由下推上 / doors 左右關門 / tear 撕紙）
function endCard(c,t,t0,o){const k=seg(t,t0,t0+.7);if(k<=0)return;c.save();c.beginPath();
  if(o.trans==='iris')c.arc(o.ix||W/2,o.iy||H*.55,E.io(k)*2100,0,7);
  else if(o.trans==='up')c.rect(0,H*(1-E.out(k)),W,H);
  else if(o.trans==='doors'){const w=W/2*E.bounce(k);c.rect(0,0,w+1,H);c.rect(W-w-1,0,w+1,H)}
  else{const x=W*1.2*E.io(k);c.moveTo(0,0);for(let i=0;i<=24;i++)c.lineTo(x-(i%2?50:0)-W*.1*(1-k),H*i/24);c.lineTo(0,H);c.closePath()}
  c.clip();if(o.fx)luxe(c,t,o.fx);else sky(c,o.bg[0],o.bg[1]);
  // 片尾構圖：center 標準 / top 標誌在上 / left 左側直排，主角留在畫面裡陪到最後
  const lay=o.layout||'center',LY=lay==='top'?985:lay==='left'?400:380,GY=lay==='top'?480:lay==='left'?860:820;if(o.deco)o.deco(c,t-t0,t);
  const a=t0+.12;o.lines.forEach((l,i)=>kinetic(c,l,lay==='left'?90:W/2,LY+i*(lay==='left'?140:120),t,a+i*.35,{size:96,weight:900,font:o.font,color:i===o.lines.length-1?o.accent:o.ink,max:900,align:lay==='left'?'left':'center'}));
  const b=t0+.3,s=pop(t,b,.6);
  if(s>0){at(c,lay==='left'?250:W/2,GY,s*(1+.012*Math.sin((t-b)*3)),0,()=>{if(o.fx){const R=lay==='left'?160:190,g=c.createRadialGradient(0,0,R*.9,0,0,R*1.7);g.addColorStop(0,'rgba(240,196,90,.55)');g.addColorStop(1,'rgba(240,196,90,0)');c.fillStyle=g;c.fillRect(-R*2,-R*2,R*4,R*4)}logo(c,0,0,lay==='left'?160:190)});
    const q=seg(t,b+.3,b+.7);const nx=lay==='left'?460:W/2,ny=lay==='left'?GY-30:lay==='top'?GY+260:GY+275,al=lay==='left'?'left':'center';text(c,'江得墉',nx,ny+20*(1-q),{align:al,size:78,weight:900,font:o.font,color:o.fx?'gold':o.ink,alpha:q});text(c,'諾億保經｜追蹤 @jiang_worth168',nx,ny+88+20*(1-q),{align:al,max:lay==='left'?540:900,size:40,weight:700,color:o.ink,alpha:q})}
  disclaimer(c,o.disclaimer,o.fx?'#d9b768':alpha(o.ink,.85));c.restore()}
const END=4.6; // 片尾秒數
