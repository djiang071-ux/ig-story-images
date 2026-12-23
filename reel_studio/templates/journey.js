// 繪本散步：主角邊走邊長大，傘就是保障。適合保險知識、人生故事
REG.journey={pals:[
  {paper:'#fbf1dc',ink:'#4b3a2f',coat:'#e07a5f',umb:'#3d5a80',accent:'#c8553d',tint:['#fde3b8','#cfe6d4','#c4cfdf']},
  {paper:'#f3f0e6',ink:'#2f4040',coat:'#e9b44c',umb:'#9b2d30',accent:'#9b2d30',tint:['#ffe0c7','#d6e8c9','#bccbd6']},
  {paper:'#fdeeea',ink:'#46324a',coat:'#5b8e7d',umb:'#e4572e',accent:'#c43f1c',tint:['#ffd9d0','#e3dcf2','#c3c8dc']}],
build(sp,p,r){
  const ev=[],Sc=[];let t=.2;const hookEnd=.2+readTime(sp.hook.join(''))+.5;t=hookEnd;
  sp.scenes.forEach((s,i)=>{const d=readTime(s.text)+1.7;Sc.push({...s,a:t,b:t+d});ev.push({t:t+.1,s:'pop'});t+=d});
  const tE=t+.3,first=Sc[0].a,last=Sc.at(-1),speed=170;
  for(let q=.3;q<tE;q+=.46)ev.push({t:q,s:'step'});ev.push({t:hookEnd-.5,s:'whoosh'},{t:last.a+.2,s:'rain',d:last.b-last.a+.6},{t:last.a+.65,s:'whoosh',d:.35},{t:tE,s:'whoosh'});
  const bars=sp.bars||[],age=q=>{const A=Sc.map(s=>s.age);let v=A[0];for(let i=1;i<Sc.length;i++)v=lerp(v,A[i],E.io(seg(q,Sc[i].a-.2,Sc[i].a+(i===Sc.length-1?1.2:3.2))));return v};
  const pay=bars[0];const coins=[];if(pay)for(let q=first+1;q<tE;q+=.62)if(age(q)<pay.to-1&&age(q)>=pay.from)coins.push(q);coins.forEach(q=>ev.push({t:q+.55,s:'coin',g:.05}));
  const drops=Array.from({length:90},()=>[r()*1300,r(),.8+r()*.5]),trees=Array.from({length:14},(_,i)=>[i*430+r()*160,.8+r()*.5,r()]),blobs=Array.from({length:40},()=>[r()*W,r()*H,20+r()*80,r()]);
  function person(c,x,y,q,umb,gray){const ph=q*6.83,bob=Math.abs(Math.sin(ph))*9;at(c,x,y,1.18,0,()=>{
    circ(c,0,4,0);c.fillStyle=alpha(p.ink,.15);c.beginPath();c.ellipse(0,6,95,14,0,0,7);c.fill();
    [0,Math.PI].forEach((o,i)=>{const s=Math.sin(ph+o),k=[s*30*.5,-52-Math.max(0,Math.cos(ph+o))*14],f=[s*46,-Math.max(0,Math.cos(ph+o))*24];line(c,[[0,-112-bob],k,f],i?p.ink:mix(p.ink,p.paper,.25),20);line(c,[f,[f[0]+20,f[1]]],i?p.ink:mix(p.ink,p.paper,.25),20)});
    c.translate(0,-bob);const sw=Math.sin(ph-.5)*10;
    c.fillStyle=p.coat;c.beginPath();c.moveTo(-34,-262);c.quadraticCurveTo(0,-282,34,-262);c.lineTo(66+sw*.6,-98);c.quadraticCurveTo(0,-82,-66+sw,-98);c.closePath();c.fill();
    line(c,[[-22,-240],[-46-Math.sin(ph)*24,-176],[-34-Math.sin(ph)*40,-128]],mix(p.coat,'#000000',.15),20);
    // 傘柄與手臂
    const lean=.07*Math.sin(ph*.5)+.05;c.save();c.translate(64,-190);const ub=clamp(umb),UL=lerp(150,290,ub);c.rotate(lerp(2.75+Math.sin(ph)*.12,lean,umb));line(c,[[0,24],[0,-UL]],'#6b4a33',9);
    c.translate(0,-UL);const w=lerp(17,235,umb),h=lerp(-20,120,umb);c.fillStyle=p.umb;c.beginPath();if(umb<.3){c.moveTo(-6,-60);c.lineTo(6,-60);c.lineTo(20,95);c.lineTo(-20,95)}else{c.moveTo(-w,30);c.quadraticCurveTo(-w*.8,-h,0,-h);c.quadraticCurveTo(w*.8,-h,w,30);for(let i=3;i>=0;i--){const a=-w+(2*w)*(i/4);c.quadraticCurveTo(a+w/4,-6,a,30)}}c.closePath();c.fill();
    if(umb>.4){[-.5,0,.5].forEach(k=>{c.beginPath();c.moveTo(0,-h);c.quadraticCurveTo(k*w*1.5,-h*.7,k*w,30);c.strokeStyle=alpha('#ffffff',.35);c.lineWidth=4;c.stroke()});text(c,'保障',0,-38,{size:46,weight:900,font:'hand',color:'#ffffff'})}
    if(umb>=.3)line(c,[[0,-h],[0,-h-20]],'#6b4a33',9);c.restore();
    line(c,[[22,-240],[52,-196],[64,-186]],p.coat,20);
    circ(c,4,-318,56,'#f7cfae');const hair=mix('#3a2a26','#d9d6d2',gray);c.fillStyle=hair;c.beginPath();c.arc(0,-326,60,2.5,6.05);c.quadraticCurveTo(20,-352,-22,-340);c.quadraticCurveTo(-38,-310,-46,-288);c.fill();circ(c,-52+Math.sin(ph-1)*3,-362,25,hair);
    const bl=Math.sin(q*1.9)>.98?.15:1;[14,42].forEach(e=>{c.save();c.translate(e,-316);c.scale(1,bl);circ(c,0,0,5.5,'#3a2a26');c.restore()});circ(c,8,-296,9,alpha('#e8836b',.5));c.beginPath();c.arc(29,-302,11,.25,2.7);c.strokeStyle='#3a2a26';c.lineWidth=4;c.stroke();
    if(gray>.5){[14,44].forEach(e=>circ(c,e,-316,14,null,'#6b5a55',3.5))}})}
  return{dur:tE+END,ev,cue:last.a,draw(c,t){
    const idx=Math.max(0,Sc.findIndex((s,i)=>t<s.b||i===Sc.length-1)),cur=Sc[idx];let tint=p.tint[0];for(let i=1;i<Sc.length;i++)tint=mix(tint,p.tint[Math.min(2,Math.round(i*2/(Sc.length-1)))],E.io(seg(t,Sc[i].a-.5,Sc[i].a+.8)));
    sky(c,tint,p.paper);blobs.forEach(b=>circ(c,b[0],b[1],b[2],alpha('#ffffff',.06+.06*b[3])));
    const off=t*speed,rain=E.out(seg(t,last.a,last.a+.8)),um=E.back(seg(t,last.a+.6,last.a+1.05)),sunny=1-rain;
    at(c,880,735,1,t*.15,()=>{if(sunny>0){c.globalAlpha=sunny;for(let i=0;i<12;i++){c.rotate(Math.PI/6);line(c,[[0,-92],[0,-118]],'#f2b84b',10)}circ(c,0,0,74,'#f7c95f');c.globalAlpha=1}});
    // 遠景建築：城市 / 房子 / 醫院，像紙片立起來
    Sc.forEach((s,i)=>{const bx=940+(s.a-t)*speed*.55+i*0;if(bx<-700||bx>1500)return;const up=E.back(seg(t,s.a-1.2,s.a-.5));at(c,bx,1262,[1,Math.max(.001,up)],0,()=>{const g=mix(p.ink,tint,.62),l=mix(p.paper,tint,.2);
      if(s.place==='city')[[0,330,130],[140,450,120],[270,280,150]].forEach(b=>{rr(c,b[0],-b[1],b[2],b[1],8,g);for(let y=40;y<b[1]-40;y+=58)for(let x=22;x<b[2]-30;x+=44)rr(c,b[0]+x,-b[1]+y,22,28,4,l)});
      else if(s.place==='hospital'){rr(c,0,-360,420,360,12,g);rr(c,150,-440,120,100,10,g);rr(c,200,-425,20,70,3,'#e5383b');rr(c,175,-400,70,20,3,'#e5383b');for(let y=0;y<3;y++)for(let x=0;x<5;x++)rr(c,34+x*76,-320+y*84,42,50,6,l);rr(c,165,-86,90,86,8,l)}
      else{c.fillStyle=mix(p.coat,tint,.35);c.beginPath();c.moveTo(-30,-230);c.lineTo(170,-370);c.lineTo(370,-230);c.fill();rr(c,0,-232,340,232,6,g);rr(c,46,-180,76,76,8,l);rr(c,210,-140,80,140,8,l)}})});
    c.fillStyle=mix(p.paper,p.ink,.13);c.beginPath();c.moveTo(0,H);for(let x=0;x<=W;x+=30)c.lineTo(x,1262+Math.sin((x+off*.7)/260)*12);c.lineTo(W,H);c.fill();
    trees.forEach(q=>{const x=((q[0]-off)%6000+6000)%6000-200;if(x>1300)return;at(c,x,1300,q[1],Math.sin(t*1.4+q[2]*6)*.025,()=>{line(c,[[0,0],[0,-120]],'#8a6a50',16);circ(c,0,-180,74,mix('#8fb58a',tint,.25));circ(c,-40,-140,46,mix('#7da57b',tint,.25))})});
    line(c,[[0,1362],[W,1362]],alpha(p.ink,.35),6,[34,26]);
    if(rain>0){c.globalAlpha=rain*.75;drops.forEach(d=>{const y=((d[1]*1500+t*1500*d[2])%1500),x=d[0]-y*.12;const under=Math.abs(x-475)<265*um&&y>765;if(!under)line(c,[[x,y-60+0],[x-5,y-14]],'#5f7ea3',5)});c.globalAlpha=1;for(let i=0;i<7;i++){const k=(t*2.1+i*.37)%1;if(um>.8)circ(c,250+i*75+Math.sin(i*9)*12,765-Math.sin(Math.PI*((i+.5)/7))*105-Math.sin(k*Math.PI)*34,6*(1-k),'#5f7ea3')}}
    const g=clamp((age(t)-45)/20);person(c,400,1350,t,Math.max(0,lerp(.0,1,um)),g);
    if(t>hookEnd-.2){const s=pop(t,hookEnd);at(c,205,1010,s,Math.sin(t*2)*.03,()=>{circ(c,0,0,82,p.accent);text(c,String(Math.round(age(t))),0,-10,{size:78,weight:900,font:'hand',color:'#ffffff'});text(c,'歲',0,46,{size:30,weight:700,font:'hand',color:'#ffffff'})})}
    // 時間軸：繳費會停，保障繼續走
    if(bars.length){const en=E.out(seg(t,hookEnd,hookEnd+.6)),lo=Math.min(...bars.map(b=>b.from)),hi=Math.max(...Sc.map(s=>s.age),...bars.map(b=>b.to));c.globalAlpha=en;
      bars.forEach((b,i)=>{const y=1424+i*62,x0=230,w=760,a=age(t),e=clamp((Math.min(a,b.to)-lo)/(hi-lo));text(c,b.name,140,y,{size:38,weight:900,font:'hand',color:p.ink});rr(c,x0,y-16,w,32,16,alpha(p.ink,.13));if(e>0)rr(c,x0,y-16,Math.max(32,w*e),32,16,i?p.umb:'#e0a02e');
        if(a>=b.to-.5&&b.done){const s=pop(t,Sc.find(q=>q.age>=b.to).a+3.0);at(c,x0+w*e+100,y,s,-.03,()=>{rr(c,-82,-26,164,52,26,p.accent);text(c,b.done,0,1,{size:32,weight:900,font:'hand',color:'#fff'})})}});
      coins.forEach(q=>{const k=seg(t,q,q+.55);if(k>0&&k<1){const xe=230+760*clamp((age(q)-lo)/(hi-lo));coin(c,lerp(470,xe,k),lerp(1130,1424,k)-Math.sin(k*Math.PI)*130,22,{rot:k*6})}});c.globalAlpha=1}
    const card=(a,b,f)=>{const k=E.back(seg(t,a,a+.5)),o=seg(t,b-.3,b);if(k<=0||o>=1)return;c.save();c.globalAlpha=1-o;c.translate(0,(1-k)*-90-o*40);f();c.restore()};
    card(0,hookEnd,()=>sp.hook.forEach((l,i)=>kinetic(c,l,W/2,370+i*130,t,.15+i*.5,{size:i?116:92,weight:900,font:'hand',color:i?p.accent:p.ink,max:960})));
    Sc.forEach(s=>card(s.a,s.b,()=>{const L=wrap(s.text,12);rr(c,80,262,920,170+L.length*84,34,alpha('#ffffff',.82));rr(c,130,228,60+[...s.tag].length*50,74,37,p.accent);text(c,s.tag,160,266,{size:46,weight:900,font:'hand',color:'#fff',align:'left'});L.forEach((l,i)=>kinetic(c,l,130,372+i*88,t,s.a+.08+i*.35,{size:68,weight:700,font:'hand',color:p.ink,align:'left',max:830}))}));
    chip(c,60,150,sp.topic,p.ink);disclaimer(c,sp.disclaimer,p.ink,alpha('#ffffff',.6));
    endCard(c,t,tE,{trans:'up',layout:'left',font:'hand',bg:[p.paper,p.tint[1]],ink:p.ink,accent:p.accent,lines:sp.closing,disclaimer:sp.disclaimer,deco(c,q,t){line(c,[[0,1505],[W,1505]],alpha(p.ink,.35),6,[34,26]);at(c,lerp(-200,560,E.out(seg(q,.1,2.2))),1495,.62,0,()=>person(c,0,0,t,1,1))}})}}}};
