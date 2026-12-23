// 存錢罐：錢放一罐會被吸光，分罐才守得住。適合預算、分配、理財觀念
REG.jars={pals:[
  {bg:['#ff8a75','#ffb48a'],ink:'#43121f',shelf:'#c24d47',cols:['#2ec4b6','#4d7cfe','#ffd23f'],accent:'#fff3b0'},
  {bg:['#5ec5b0','#b7ecd2'],ink:'#0d3b3e',shelf:'#2f8f80',cols:['#ff7f6e','#5d5fef','#ffd23f'],accent:'#fff7d1'},
  {bg:['#a48bf0','#e4c3f7'],ink:'#2a1457',shelf:'#6d4fc4',cols:['#35c9a5','#ff8f5a','#ffe066'],accent:'#fff5c2'}],
build(sp,p,r){
  const N=36,ev=[],cr=33;const slot=(i,per,w)=>{const row=Math.floor(i/per),k=i%per;return[(k-(per-1)/2)*(w/per)+(row%2?7:-7),-cr-6-row*cr*1.32]};
  const t0=.7,inT=i=>t0+i*.05;for(let i=0;i<N;i+=2)ev.push({t:inT(i)+.42,s:'coin',g:.05});
  const hookEnd=.2+readTime(sp.hook.join(''))+1.0;let t=hookEnd;const G=sp.temptations,per=Math.floor(N/G.length);
  const gs=G.map((g,i)=>{const a=t+i*1.35;ev.push({t:a,s:'whoosh',d:.35},{t:a+.45,s:'pop'});for(let q=0;q<4;q++)ev.push({t:a+.6+q*.08,s:'coin'});return a});
  t=gs.at(-1)+1.5;const tb=t;ev.push({t:tb,s:'hit'});t+=readTime(sp.problem)+.3;const tR=t;ev.push({t:tR,s:'whoosh'});
  const J=sp.jars.map((j,i)=>({...j,x:210+i*330,a:tR+.35+i*.22}));J.forEach(j=>ev.push({t:j.a+.3,s:'pop'}));
  t=tR+1.5;let id=0;const fill=[];J.forEach((j,k)=>{j.n=k===J.length-1?8:14;j.f=t;for(let q=0;q<j.n&&id<N;q++,id++){fill.push({k,q,t:t+q*.07});if(q%2)ev.push({t:t+q*.07+.5,s:'coin',g:.05})}t+=Math.max(1.25,readTime(j.note)*.8)});
  const tS=t+.35,tl=J.length-1;ev.push({t:tS,s:'whoosh',d:.35},{t:tS+.5,s:'pop'},{t:tS+1.35,s:'hit'},{t:tS+2.0,s:'tada'});for(let q=0;q<4;q++)ev.push({t:tS+.6+q*.1,s:'coin'});
  const tE=tS+1.9+readTime(sp.result),bits=Array.from({length:34},()=>[r()*W,r()*H,r()*6,.5+r()]);
  function jar(c,x,y,w,h,o){at(c,x,y,[o.sx||1,o.sy||1],o.rot||0,()=>{rr(c,-w/2,-h,w,h,[w*.18,w*.18,w*.14,w*.14],alpha('#ffffff',.28));o.coins&&o.coins();rr(c,-w/2,-h,w,h,[w*.18,w*.18,w*.14,w*.14],null,'rgba(255,255,255,.95)',9);rr(c,-w/2+22,-h+44,16,h*.5,8,'rgba(255,255,255,.55)');rr(c,-w*.43,-h-30,w*.86,40,12,o.lid||'#ffffff');
    const m=o.mood;c.save();c.beginPath();c.ellipse(0,-h*.3+w*.06,w*.31,w*.23,0,0,7);c.fillStyle='rgba(255,255,255,.88)';c.fill();c.restore();[-1,1].forEach(s=>{circ(c,s*w*.16,-h*.3,w*.045,p.ink);if(m<0)line(c,[[s*w*.1,-h*.3-w*.1],[s*w*.22,-h*.3-w*.07]],p.ink,7)});c.beginPath();if(m>0)c.arc(0,-h*.3+w*.05,w*.09,.2,2.94);else if(m<0)c.arc(0,-h*.3+w*.2,w*.08,3.5,5.9);else{c.moveTo(-w*.06,-h*.3+w*.1);c.lineTo(w*.06,-h*.3+w*.1)}c.strokeStyle=p.ink;c.lineWidth=8;c.lineCap='round';c.stroke()})}
  function gift(c,x,y,s,rot,label,col){at(c,x,y,s,rot,()=>{rr(c,-88,-70,176,140,16,col);rr(c,-14,-70,28,140,0,'#ffffff');rr(c,-100,-92,200,44,12,mix(col,'#000000',.15));rr(c,-14,-92,28,44,0,'#ffffff');[-1,1].forEach(q=>{c.beginPath();c.ellipse(q*32,-112,34,19,q*-.4,0,7);c.strokeStyle='#ffffff';c.lineWidth=13;c.stroke()});rr(c,-96,92,192,58,29,'#ffffff');text(c,label,0,122,{size:36,weight:900,color:p.ink,max:170})})}
  return{dur:tE+END,ev,cue:tR,draw(c,t){
    sky(c,...p.bg);bits.forEach(b=>{const y=(b[1]+t*26*b[3])%H;at(c,b[0]+Math.sin(t+b[2])*14,y,1,t*b[3]+b[2],()=>rr(c,-9,-9,18,18,b[2]>3?9:4,alpha('#ffffff',.28)))});
    rr(c,0,1420,W,500,0,p.shelf);rr(c,0,1420,W,26,0,mix(p.shelf,'#ffffff',.25));
    const ink=p.ink,out=E.in(seg(t,tR,tR+.4));
    if(out<1){ // 第一幕：全部放一罐
      const left=N-gs.reduce((a,g,i)=>a+clamp(Math.floor((t-g-.55)/.06),0,i===G.length-1?N-per*(G.length-1):per),0);
      const wob=gs.reduce((a,g)=>a+(t>g+.5&&t<g+1.2?Math.sin((t-g)*42)*.03*(1-seg(t,g+.5,g+1.2)):0),0),sag=t>tb?.06*Math.sin(Math.min(1,(t-tb)*2.5)*Math.PI/2):0;
      const lb=inT(N-1)+.5,lk=seg(t,lb,lb+.4),sq=Math.sin(lk*Math.PI)*.06;
      jar(c,540-out*1000,1424,470,600,{rot:wob-out*.3,sx:1+sq+sag,sy:(1-sq-sag)*pop(t,.0,.5),mood:t>gs[0]+.5?(left<8?-1:left<26?-1:0):1,lid:p.accent,coins(){for(let i=0;i<Math.min(left,N);i++){const k=seg(t,inT(i),inT(i)+.55);if(k<=0)continue;const s=slot(i,6,420);coin(c,s[0],lerp(-1250,s[1],E.bounce(k)),cr)}}});
      gs.forEach((g,i)=>{const k=E.back(seg(t,g,g+.5));if(k<=0)return;const side=[-1,1,0][i%3],gx=540+side*lerp(800,378,k),gy=side?[900,860][i%3]:lerp(-250,610,k);const eat=seg(t,g+.6,g+1.3),bump=Math.sin(eat*Math.PI*6)*.06*(1-eat);
        for(let q=0;q<per;q++){const kk=seg(t,g+.55+q*.05,g+.95+q*.05);if(kk>0&&kk<1)coin(c,lerp(540,gx,kk),lerp(960,gy,kk)-Math.sin(kk*Math.PI)*210,cr*(1-kk*.35),{rot:kk*7})}
        gift(c,gx+side*out*700,gy-(side?0:out*900)+Math.sin(t*2.6+i)*9,(1+bump)*(1+.12*eat),side*.09+Math.sin(t*2+i)*.03,G[i],p.cols[i%3])});
      const ha=1-seg(t,hookEnd-.35,hookEnd);if(ha>0){c.globalAlpha=ha;sp.hook.forEach((l,i)=>kinetic(c,l,W/2,340+i*132,t,.1+i*.5,{size:i?118:104,weight:900,color:i?ink:'#ffffff',stroke:i?null:alpha(ink,.9),max:960}));c.globalAlpha=1}
      if(t>hookEnd&&t<tR+.3){c.globalAlpha=1-out;const L=wrap(t<tb?sp.scene:sp.problem,11),a=t<tb?hookEnd:tb;L.forEach((l,i)=>kinetic(c,l,W/2,320+i*104,t,a+i*.35,{size:84,weight:900,color:t<tb?ink:'#ffffff',stroke:t<tb?null:alpha(ink,.92),sw:18,max:960}));c.globalAlpha=1}}
    if(t>tR){J.forEach((j,k)=>{const kk=seg(t,j.a,j.a+.35);if(kk<=0)return;const drop=E.in(kk),la=seg(t,j.a+.35,j.a+.75),sq=Math.sin(la*Math.PI*2)*.13*(1-la),gone=k===tl?clamp(Math.floor((t-tS-.55)/.07),0,j.n):0,have=j.n-gone,hop=t>tS+2.0&&k!==tl?Math.abs(Math.sin((t-tS-2.0)*6))*30*Math.max(0,1-(t-tS-2.0)/1.6):0;
        jar(c,j.x,lerp(200,1424,drop)-hop,284,410,{sx:1+sq,sy:1-sq,mood:k===tl&&gone>=j.n?0:1,lid:p.cols[k],coins(){for(const f of fill)if(f.k===k&&f.q<have){const u=seg(t,f.t,f.t+.55);if(u>0){const s=slot(f.q,4,250);coin(c,s[0],lerp(-1250,s[1],E.bounce(u)),29)}}}});
        rr(c,j.x-140,1462,280,74,37,p.cols[k]);text(c,j.name,j.x,1500,{size:42,weight:900,color:k===2||p.cols[k]==='#ffe066'?'#43121f':'#ffffff',max:250})});
      const act=J.findIndex((j,i)=>t<(J[i+1]?J[i+1].f-.1:tS));
      if(t<tS+.1){const a=act<0?tl:act,at0=a?J[a].f-.1:tR+.45;kinetic(c,`${a+1}`,W/2,300,t,at0,{size:120,weight:900,color:'#ffffff',stroke:alpha(ink,.9),sw:18});wrap(J[a].note,11).forEach((l,i)=>kinetic(c,l,W/2,440+i*104,t,at0+.2+i*.3,{size:88,weight:900,color:ink,max:960}));
        if(t>J[a].f-.1)at(c,J[a].x,905+Math.sin(t*9)*12,1,0,()=>{c.fillStyle='#ffffff';c.beginPath();c.moveTo(-34,-30);c.lineTo(34,-30);c.lineTo(0,24);c.fill()})}
      const g=E.back(seg(t,tS,tS+.5));if(g>0){const gx=lerp(1400,J[tl].x-40,g),shake=t>tS+1.35?Math.sin((t-tS-1.35)*50)*18*(1-seg(t,tS+1.35,tS+1.8)):0;for(let q=0;q<8;q++){const kk=seg(t,tS+.55+q*.07,tS+.95+q*.07);if(kk>0&&kk<1)coin(c,lerp(J[tl].x,gx,kk),lerp(1080,800,kk)-Math.sin(kk*Math.PI)*120,29*(1-kk*.3),{rot:kk*6})}
        gift(c,gx+shake,790,1,.05,sp.gift||G[0],p.cols[0]);if(t>tS+1.35){const b=seg(t,tS+1.35,tS+1.6);at(c,J[tl].x,1125,lerp(2.2,1,E.out(b)),-.12,()=>{c.globalAlpha=clamp(b*3);rr(c,-138,-46,276,92,18,'#e5383b','#ffffff',7);text(c,sp.stop,0,2,{size:50,weight:900,color:'#ffffff',max:240});c.globalAlpha=1})}
        wrap(sp.result,11).forEach((l,i)=>kinetic(c,l,W/2,330+i*112,t,tS+.3+i*.4,{size:92,weight:900,color:i?ink:'#ffffff',stroke:i?null:alpha(ink,.9),sw:18,max:960}))}}
    chip(c,60,150,sp.topic,ink);disclaimer(c,sp.disclaimer,'#ffffff',alpha(ink,.55));
    endCard(c,t,tE,{trans:'doors',layout:'top',bg:[p.ink,mix(p.ink,p.bg[0],.35)],ink:'#ffffff',accent:p.accent,lines:sp.closing,disclaimer:sp.disclaimer,deco(c,q,t){J.forEach((j,k)=>{const s=.6*pop(q,.5+k*.12,.5),h=Math.abs(Math.sin(t*3.6+k*.8))*34;at(c,270+k*270,1510-h,s,Math.sin(t*3+k)*.04,()=>jar(c,0,0,284,410,{mood:1,lid:p.cols[k],coins(){for(let i=0;i<14;i++){const z=slot(i,4,250);coin(c,z[0],z[1],29)}}}))})}})}}}};
