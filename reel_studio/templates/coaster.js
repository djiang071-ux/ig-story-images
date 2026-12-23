// 雲霄飛車：指數就是軌道，錢坐在車上。適合市場脈動、一週回顧
REG.coaster={pals:[
  {sky:['#ffd9a0','#ff8f70'],hill:['#e8705a','#b94a55'],track:'#5b2340',ink:'#4a1838',cart:'#2b1a5e',card:'#fff6e6',accent:'#d6402b'},
  {sky:['#bfe9ff','#f4fbff'],hill:['#8fd3a5','#4fa87a'],track:'#1c4a6e',ink:'#12344f',cart:'#ef5b3f',card:'#ffffff',accent:'#e0492e'},
  {sky:['#2a1b5f','#d95f8c'],hill:['#3d2170','#241046'],track:'#ffd166',ink:'#fff3d6',cart:'#22c1b3',card:'#2a1550',accent:'#ffd166'}],
build(sp,p,r){
  const S=sp.series,n=S.length,vs=S.map(s=>s.v),lo=Math.min(...vs),hi=Math.max(...vs),gap=n<=3?820:620;
  const X=i=>i*gap,Y=v=>1000-(v-lo)/(hi-lo||1)*1000;
  const val=x=>{if(x<=0)return vs[0];if(x>=X(n-1))return vs[n-1];const i=Math.floor(x/gap),k=x/gap-i;return lerp(vs[i],vs[i+1],k*k*(3-2*k))};
  const yy=x=>Y(val(x)),ev=[];
  let t=3.0;const keys=[{t:0,x:-230},{t:t-.55,x:-230},{t:t,x:-300,e:E.io}],labels=[{t:.2,i:0}];
  ev.push({t:.3,s:'pop'},{t:t-.5,s:'chain'});
  for(let i=1;i<n;i++){const up=vs[i]>=vs[i-1],d=up?2.7:1.5;keys.push({t:t+d,x:X(i)+(i===n-1?70:0),e:up?(k=>k*k*(3-2*k)*.35+k*.65):(k=>k**2.6)});
    if(up)for(let q=t;q<t+d;q+=.13)ev.push({t:q,s:'chain'});else ev.push({t,s:'plunge',d:d+.2});
    t+=d;labels.push({t:t-.15,i});ev.push({t:t-.1,s:up?'ding':'hit'});t+=i===n-1?1.5:1.15;keys.push({t,x:X(i)+(i===n-1?70:0)})}
  const tz=t,zl=1.0;t+=zl;const tn=t+.2;ev.push({t:tz,s:'whoosh'},{t:tn+.9,s:'hit'});t+=3.6;const th=t;t+=.7;ev.push({t:th+.35,s:'whoosh',d:.4},{t:th+1.05,s:'pop'});
  const tE=th+1.2+readTime(sp.lesson.join(''));
  const px=q=>{for(let i=1;i<keys.length;i++)if(q<=keys[i].t){const a=keys[i-1],b=keys[i];return lerp(a.x,b.x,(b.e||(k=>k))(seg(q,a.t,b.t)))}return keys.at(-1).x};
  const stars=Array.from({length:26},()=>[r()*W,r()*900,r()]),clouds=Array.from({length:6},()=>[r()*1600,120+r()*800,.6+r()*.7]);
  const dark=p.card==='#2a1550',RED='#e5383b',GRN='#1f9d61',hR=dark?'#ff7b7b':RED,hG=dark?'#4be096':GRN,net=vs[n-1]-vs[0],fmt=(v,d=0)=>Math.abs(v).toLocaleString('en-US',{minimumFractionDigits:d,maximumFractionDigits:d});
  return{dur:tE+END,ev,cue:tz,draw(c,t){
    const x=px(t),v=(px(t+.02)-px(t-.02))/.04,y=yy(x),slope=Math.atan2(yy(x+12)-yy(x-12),24),fast=clamp(v/900)*(slope>0?1:0);
    const zo=E.io(seg(t,tz,tz+zl)),zb=E.io(seg(t,th-.1,th+.7)),z=zo*(1-zb),wide=X(n-1)+500,sc=lerp(.92,Math.min(.62,960/wide),z);
    const shake=fast*8;const cx=lerp(x+90,X(n-1)/2+10,z)+Math.sin(t*71)*shake,cy=lerp(y-90,470,z)+Math.sin(t*83)*shake;
    sky(c,...p.sky);
    if(p.sky[0]==='#2a1b5f')stars.forEach(s=>circ(c,s[0],s[1],2+2*s[2],alpha('#ffffff',.4+.5*Math.sin(t*2+s[2]*9))));else circ(c,820-cx*.03,430-cy*.05,130,alpha('#fff6d0',.85));
    clouds.forEach(q=>{const a=((q[0]-cx*.15*q[2]-t*12)%1700+1700)%1700-250,b=q[1]-cy*.12+100;c.globalAlpha=dark?.14:.55;[[0,0,60],[60,-24,70],[130,0,56]].forEach(m=>circ(c,a+m[0]*q[2],b+m[1]*q[2],m[2]*q[2],'#ffffff'));c.globalAlpha=1});
    p.hill.forEach((h,j)=>{c.fillStyle=h;c.beginPath();c.moveTo(0,H);for(let i=0;i<=W;i+=30){const w=i+cx*(.2+.25*j);c.lineTo(i,1290+j*130-cy*(.08+.08*j)+Math.sin(w/210+j)*60+Math.sin(w/90)*16)}c.lineTo(W,H);c.fill()});
    c.save();c.translate(W/2,lerp(1010,930,z));c.scale(sc,sc);c.translate(-cx,-cy);
    const x0=-900,x1=X(n-1)+900;
    for(let q=x0;q<x1;q+=95){const a=yy(q);line(c,[[q,a+18],[q,4600]],alpha(p.track,.55),9);line(c,[[q,a+90],[q+95,Math.max(yy(q+95),a)+230]],alpha(p.track,.3),6)}
    const P=[];for(let q=x0;q<=x1;q+=16)P.push([q,yy(q)]);line(c,P,p.track,20);line(c,P.map(q=>[q[0],q[1]+34]),p.track,10);
    for(let q=x0;q<x1;q+=40)line(c,[[q,yy(q)],[q,yy(q)+34]],p.track,7);
    if(z>.01){const yA=yy(0),yB=yy(X(n-1)),k=E.out(seg(t,tz+.5,tz+1.2));line(c,[[0,yA],[lerp(0,X(n-1)+190,k),yA]],alpha(p.accent,z),9,[26,22])}
    labels.forEach(l=>{const s=pop(t,l.t,.5)*(1-seg(t,th-.1,th+.2));if(s<=0)return;const i=l.i,d=i?vs[i]-vs[i-1]:0,col=i?(d>=0?RED:GRN):p.ink,peak=i&&d>=0;
      at(c,X(i),yy(X(i))+(peak?-330:150),[s*lerp(1,1.35,z),s*lerp(1,1.35,z)],Math.sin(t*2+i)*.015,()=>{rr(c,-165,-78,330,156,26,p.card,col,6);text(c,S[i].label,0,-38,{size:34,weight:700,color:p.card==='#2a1550'?'#fff3d6':'#4a3a44'});text(c,i?`${d>=0?'▲':'▼'} ${fmt(d)}`:fmt(vs[0]),0,22,{size:58,weight:900,color:i?(p.card==='#2a1550'&&d<0?'#4be096':p.card==='#2a1550'?'#ff7b7b':col):(p.card==='#2a1550'?'#fff3d6':'#4a3a44')})})});
    // 車與乘客：重力讓乘客延後跟上（跟隨動作）
    const lag=clamp(v/1500)*(slope>0?1:.2),hop=seg(t,th+.35,th+1.05);
    at(c,x,y-14,[1+fast*.08,1-fast*.06],slope,()=>{
      sp.riders.forEach((q,i)=>{if(i===0&&hop>0)return;const bx=-88+i*88;coin(c,bx-lag*14,-128-lag*34+Math.sin(t*9+i)*3*(1-fast),44,{face:1,mood:fast>.25?-1:t>tz?0:1,blink:Math.sin(t*1.7+i*2)>.985,color:['#f6c445','#ffe08a','#f2a65a'][i%3]});
        if(fast>.25)[-1,1].forEach(s=>line(c,[[bx+s*36-lag*14,-150-lag*34],[bx+s*58-lag*20,-215-lag*40+Math.sin(t*40+s)*8]],'#4a2c07',9))});
      c.fillStyle=p.cart;c.beginPath();c.moveTo(-150,-108);c.lineTo(150,-108);c.quadraticCurveTo(182,-60,140,-18);c.lineTo(-140,-18);c.closePath();c.fill();rr(c,-150,-116,300,18,9,'#f6c445');text(c,'你的錢',0,-62,{size:40,weight:900,color:'#ffffff'});[-90,90].forEach(w=>{circ(c,w,-10,24,'#2a2230');circ(c,w,-10,10,'#cfc6d6')})});
    if(hop>0){const a=[x-88,y-142],b=[x-330,y-52],k=E.io(hop),h=[lerp(a[0],b[0],k),lerp(a[1],b[1],k)-Math.sin(Math.PI*k)*220],land=seg(t,th+1.05,th+1.4),q=Math.sin(land*Math.PI)*.25;coin(c,h[0],h[1],54,{face:1,mood:1,rot:-k*6.283,sx:1+q,sy:1-q});if(land>0){at(c,h[0],h[1]-125,pop(t,th+1.15),0,()=>{rr(c,-86,-32,172,64,32,'#ffffff',p.accent,5);text(c,sp.riders[0],0,1,{size:36,weight:900,color:'#4a2c07'})})}}
    c.restore();
    // 上方字幕區
    const ink=p.ink,ho=1-seg(t,3.0,3.4);
    if(ho>0){c.globalAlpha=ho;sp.hook.forEach((l,i)=>kinetic(c,l,W/2,330+i*118,t,.1+i*.55,{size:i?104:80,weight:900,color:i?p.accent:ink,stroke:alpha(p.card,.75),sw:18,max:940}));c.globalAlpha=1}
    const hu=E.out(seg(t,3.4,3.8))*(1-seg(t,tz,tz+.4));if(hu>0){const cv=val(x),d=val(x+4)-val(x-4),col=Math.abs(d)<.3?ink:d>0?hR:hG;c.globalAlpha=hu;rr(c,W/2-330,235,660,190,40,alpha(p.card,.92));text(c,sp.name,W/2,280,{size:36,weight:700,color:p.card==='#2a1550'?'#fff3d6':'#4a3a44'});text(c,fmt(cv),W/2,355,{size:108,weight:900,color:col===ink?(p.card==='#2a1550'?'#fff3d6':ink):col});c.globalAlpha=1}
    const nt=seg(t,tn,tn+.3)*(1-seg(t,th,th+.35));if(nt>0){c.globalAlpha=nt;kinetic(c,sp.net,W/2,280,t,tn,{size:66,weight:900,color:ink,stroke:alpha(p.card,.75),max:940});const k=E.out(seg(t,tn+.2,tn+1)),s=1+.25*Math.sin(seg(t,tn+.9,tn+1.3)*Math.PI);at(c,W/2,410,s,0,()=>text(c,`${net>=0?'+':'−'}${fmt(net*k)} 點`,0,0,{size:140,weight:900,color:net>=0?RED:GRN,stroke:'#ffffff',sw:20}));c.globalAlpha=1}
    if(t>th)sp.lesson.forEach((l,i)=>kinetic(c,l,W/2,310+i*118,t,th+.9+i*.4,{size:92,weight:900,color:i?p.accent:ink,stroke:alpha(p.card,.75),sw:18,max:940}));
    chip(c,60,150,sp.topic,ink);disclaimer(c,sp.disclaimer,'#ffffff','rgba(40,16,40,.55)');
    endCard(c,t,tE,{trans:'iris',iy:1000,bg:[p.cart,mix(p.cart,'#000000',.45)],ink:'#fff8e8',accent:'#ffd166',lines:sp.closing,disclaimer:sp.disclaimer,deco(c,q,t){sp.riders.forEach((n,i)=>{const h=Math.abs(Math.sin(t*4.2+i*.9)),s=1+.12*(1-h)**4;coin(c,300+i*240,1440-h*110,62,{face:1,mood:1,sx:s,sy:2-s,color:['#f6c445','#ffe08a','#f2a65a'][i%3]})})}})}}}};
