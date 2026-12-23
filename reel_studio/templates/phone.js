// 手機劇場：通知狂跳、對話、最後一秒踩煞車。適合防詐、問答、下週要注意
REG.phone={pals:[
  {bg:['#101a3a','#2b0f2f'],glow:'#ff3b5c',ink:'#f2f5ff',screen:'#0c1226',me:'#2f7bff',accent:'#ffd166',safe:['#0f5e5a','#0b2f3f']},
  {bg:['#151515','#3a2a08'],glow:'#ff9f1c',ink:'#fff8ea',screen:'#101010',me:'#e07a1f',accent:'#ffd23f',safe:['#22513a','#0f2a20']},
  {bg:['#26104a','#0b1b3d'],glow:'#c04cff',ink:'#f7f0ff',screen:'#140a28',me:'#7a4cff',accent:'#7dffcf',safe:['#174a7a','#0d2244']}],
build(sp,p,r){
  const ev=[],N=sp.notes,nt=[];let t=1.0,g=.85;for(let i=0;i<Math.max(9,N.length);i++){nt.push(t);ev.push({t,s:'buzz'},{t:t+.02,s:'pop'});t+=g;g=Math.max(.16,g*.72)}
  const tC=Math.max(t+.9,.4+readTime(sp.hook.join(''))+1);ev.push({t:tC,s:'whoosh'});t=tC+.9;
  const ch=sp.chat.map(m=>{const a=t;ev.push({t:a,s:'pop'});t+=readTime(m)*.8;return{m,a}});
  const dr=[...sp.draft],tT=t+.1;dr.forEach((_,i)=>ev.push({t:tT+i*.16,s:'type'}));const tH=tT+dr.length*.16+.55;ev.push({t:tH,s:'hit'});dr.forEach((_,i)=>ev.push({t:tH+.75+i*.05,s:'type'}));
  const tR=tH+.6+readTime(sp.stop.join(''));ev.push({t:tR,s:'whoosh'});t=tR+.7;const R=sp.rules.map(q=>{const a=t;ev.push({t:a,s:'pop'},{t:a+.3,s:'ding'});t+=readTime(q[0]+q[1])*.85;return a});
  const tE=t+.4,pw=660,ph=1090,dots=Array.from({length:40},()=>[r()*W,r()*H,r()]);
  function bubble(c,x,y,str,me,s){const L=wrap(str,10),h=36+L.length*58;c.save();setFont(c,L[0],{size:42});const w=Math.max(...L.map(l=>c.measureText(l).width))+60;at(c,me?x-w:x,y,s,0,()=>{rr(c,0,0,w,h,[30,30,me?6:30,me?30:6],me?p.me:'#e9ecf5');L.forEach((l,i)=>text(c,l,30,48+i*58,{size:42,weight:700,color:me?'#fff':'#1b2136',align:'left'}))});c.restore();return h}
  return{dur:tE+END,ev,cue:tR,draw(c,t){
    const safe=E.io(seg(t,tR,tR+.8));sky(c,mix(p.bg[0],p.safe[0],safe),mix(p.bg[1],p.safe[1],safe));
    const cnt=nt.filter(q=>t>=q).length,li=nt.filter(q=>t>=q).at(-1)||-9,bz=t<tC?Math.max(0,1-(t-li)/.28):0;
    const gl=c.createRadialGradient(540,1000,80,540,1000,900);gl.addColorStop(0,alpha(p.glow,(.18+.35*bz+.12*cnt/9)*(1-safe)));gl.addColorStop(1,alpha(p.glow,0));c.fillStyle=gl;c.fillRect(0,0,W,H);dots.forEach(d=>circ(c,d[0],(d[1]-t*20*d[2]+H)%H,2+d[2]*3,alpha('#ffffff',.18)));
    const hs=t>tH?Math.sin((t-tH)*60)*22*Math.max(0,1-(t-tH)/.45):0,dn=E.in(seg(t,tR,tR+.55));
    const zoom=lerp(.9,.965,E.io(seg(t,tC-.1,tC+.6)));
    if(dn<1)at(c,540+Math.sin(t*95)*12*bz+hs,982+dn*1500,zoom,Math.sin(t*88)*.012*bz+dn*.35,()=>{
      rr(c,-pw/2-18,-ph/2-18,pw+36,ph+36,84,'#05070f','#5a6484',5);c.save();c.beginPath();c.roundRect(-pw/2,-ph/2,pw,ph,68);c.clip();c.fillStyle=p.screen;c.fillRect(-pw/2,-ph/2,pw,ph);
      const s1=E.io(seg(t,tC,tC+.45));
      if(s1<1){c.save();c.translate(-s1*pw,0);text(c,sp.clock||'22:47',0,-410,{size:130,weight:700,color:p.ink});nt.forEach((q,i)=>{const k=E.back(seg(t,q,q+.35));if(k<=0)return;const age=nt.filter((z,j)=>j>i).reduce((a,z)=>a+E.out(seg(t,z,z+.25)),0),y=-290+age*128;if(y>620)return;at(c,0,y+58,[k,k],0,()=>{rr(c,-300,-56,600,114,28,mix(p.screen,'#ffffff',.14));rr(c,-280,-34,68,68,18,i%3===1?'#22b07d':p.glow);text(c,i%3===1?'訊':'銀',-246,1,{size:38,weight:900,color:'#fff'});text(c,sp.sender,-196,-22,{size:27,weight:700,color:alpha(p.ink,.7),align:'left'});text(c,N[i%N.length],-196,20,{size:36,weight:700,color:p.ink,align:'left',max:470})})});c.restore()}
      if(s1>0){c.save();c.translate((1-s1)*pw,0);rr(c,-pw/2,-ph/2,pw,150,0,mix(p.screen,'#ffffff',.1));circ(c,-250,-ph/2+92,38,p.glow);text(c,'？',-250,-ph/2+94,{size:44,weight:900,color:'#fff'});text(c,sp.caller,-195,-ph/2+92,{size:42,weight:900,color:p.ink,align:'left',max:480});
        let y=-ph/2+185;ch.forEach((m,i)=>{const typing=t>m.a-.6&&t<m.a;if(typing){rr(c,-300,y,130,70,34,'#e9ecf5');for(let q=0;q<3;q++)circ(c,-268+q*33,y+35-Math.max(0,Math.sin(t*12-q))*9,9,'#7a829c')}const s=pop(t,m.a,.35);if(s>0)y+=bubble(c,-300,y,m.m,false,s)+24});
        rr(c,-305,ph/2-130,610,92,46,mix(p.screen,'#ffffff',.16));const nn=t<tH+.75?clamp(Math.floor((t-tT)/.16)+1,0,dr.length):clamp(dr.length-Math.floor((t-tH-.75)/.05),0,dr.length);const dtx=dr.slice(0,nn).join('');if(dtx)text(c,dtx,-272,ph/2-83,{size:44,weight:700,color:p.ink,align:'left'});else if(t<tT)text(c,'輸入訊息',-272,ph/2-83,{size:38,weight:500,color:alpha(p.ink,.4),align:'left'});c.font=`700 44px ${FONT.sans}`;if(Math.sin(t*8)>0&&t>tT-.4)rr(c,-268+(dtx?c.measureText(dtx).width:0),ph/2-108,5,50,2,p.accent);circ(c,262,ph/2-84,34,nn?p.me:'#59617c');c.fillStyle='#fff';c.beginPath();c.moveTo(250,ph/2-101);c.lineTo(280,ph/2-84);c.lineTo(250,ph/2-67);c.fill();c.restore()}
      c.restore();rr(c,-90,-ph/2+16,180,34,17,'#05070f')});
    if(t>tH&&dn<1){const k=seg(t,tH-.12,tH+.12);c.globalAlpha=1-dn;at(c,540+hs,1165,lerp(3,1,E.in(k)),-.13,()=>{rr(c,-330,-130,660,260,36,'#e5183b','#ffffff',14);text(c,sp.stamp,0,6,{size:170,weight:900,color:'#ffffff',max:590})});c.globalAlpha=1}
    const cap=(a,b,L,o)=>{const q=1-seg(t,b-.25,b);if(t<a||q<=0)return;c.globalAlpha=q;L.forEach((l,i)=>kinetic(c,l,W/2,270+i*104,t,a+.1+i*.45,{size:i?90:72,weight:900,color:i?p.accent:p.ink,max:960}));c.globalAlpha=1};
    cap(0,tC,sp.hook);cap(tC,tH,sp.mid);cap(tH,tR,sp.stop);
    if(t>tR+.3){kinetic(c,sp.ruleTitle,W/2,330,t,tR+.35,{size:92,weight:900,color:p.accent,max:960});sp.rules.forEach((q,i)=>{const a=R[i],k=E.back(seg(t,a,a+.5));if(k<=0)return;const y=560+i*300,sd=i%2?1:-1;at(c,540+sd*(1-k)*900,y,1,sd*(1-k)*.2+sd*.012,()=>{rr(c,-440,-118,880,236,40,'#ffffff');circ(c,-330,0,70,p.me);
      const tk=E.out(seg(t,a+.3,a+.6));line(c,[[-362,2],[lerp(-362,-338,clamp(tk*2)),lerp(2,28,clamp(tk*2))]],'#fff',15);if(tk>.5)line(c,[[-338,28],[lerp(-338,-296,tk*2-1),lerp(28,-28,tk*2-1)]],'#fff',15);
      text(c,q[0],-225,-46,{size:44,weight:700,color:'#59617c',align:'left'});text(c,q[1],-225,32,{size:78,weight:900,color:'#141b33',align:'left',max:620})})})}
    chip(c,60,140,sp.topic,p.ink);disclaimer(c,sp.disclaimer,alpha(p.ink,.9),'rgba(0,0,0,.45)');
    endCard(c,t,tE,{trans:'iris',iy:1500,bg:[p.me,mix(p.me,'#000000',.55)],ink:'#ffffff',accent:p.accent,lines:sp.closing,disclaimer:sp.disclaimer,deco(c,q,t){for(let i=0;i<4;i++){const k=((t*.35+i/4)%1);circ(c,540,820,190+k*620,null,alpha('#ffffff',.22*(1-k)),10)}const s=pop(q,.7,.5);at(c,540,1405,s*(1+.03*Math.sin(t*6)),0,()=>{rr(c,-300,-58,600,116,58,'#ffffff');text(c,sp.badge||'165 反詐騙專線',0,3,{size:54,weight:900,color:mix(p.me,'#000000',.35),max:520})})}})}}}};
