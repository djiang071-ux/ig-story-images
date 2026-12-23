// 原創配樂合成：全部用程式即時演奏，沒有使用任何現成音檔或取樣，不涉及曲庫授權
const SR=44100,mtof=m=>440*2**((m-69)/12);
const rng=s=>()=>{s|=0;s=s+0x6D2B79F5|0;let t=Math.imul(s^s>>>15,1|s);t=t+Math.imul(t^t>>>7,61|t)^t;return((t^t>>>14)>>>0)/4294967296};
function mixer(dur){const n=Math.ceil(dur*SR),L=new Float32Array(n),R=new Float32Array(n),V=new Float32Array(n);
  return{n,L,R,V,add(t,len,g,pan,rev,f){const a=Math.floor(t*SR),m=Math.min(n-a,Math.floor(len*SR));const l=g*Math.cos((pan+1)*.785),r=g*Math.sin((pan+1)*.785);for(let i=Math.max(0,-a);i<m;i++){const s=f(i/SR,i);L[a+i]+=s*l;R[a+i]+=s*r;V[a+i]+=s*g*rev}}}}
const TAU=2*Math.PI,sin=Math.sin,exp=Math.exp;
const rel=(t,len,r=.08)=>t>len-r?Math.max(0,(len-t)/r):1;
function kit(M,rand){const noise=()=>rand()*2-1;const lp=(k)=>{let y=0;return x=>y+=k*(x-y)};
  return{
  piano(t,m,d,g,p=0){const f=mtof(m),len=d+1.2,b=lp(.18);M.add(t,len,g,p,.35,x=>{let s=0;for(let h=1;h<=6;h++)s+=sin(TAU*f*h*(1+.0004*h*h)*x)*exp(-x*(1.1+h*.9))/h**1.5;return (s+b(noise())*.25*exp(-x*60))*Math.min(1,x*250)*rel(x,len,.5)})},
  epiano(t,m,d,g,p=0){const f=mtof(m),len=d+.5;M.add(t,len,g,p,.3,x=>sin(TAU*f*x+1.4*exp(-x*3)*sin(TAU*f*x)+.35*exp(-x*14)*sin(TAU*f*7*x))*exp(-x*1.4)*(1+.18*sin(TAU*4.6*x))*Math.min(1,x*150)*rel(x,len,.4))},
  marimba(t,m,g,p=0){const f=mtof(m);M.add(t,.7,g,p,.25,x=>(sin(TAU*f*x)*exp(-x*7)+.35*sin(TAU*f*3.93*x)*exp(-x*22))*Math.min(1,x*600))},
  bell(t,m,g,p=0){const f=mtof(m);M.add(t,2.2,g,p,.6,x=>(sin(TAU*f*x+1.8*exp(-x*4)*sin(TAU*f*3.01*x)))*exp(-x*2.4)*Math.min(1,x*500)*rel(x,2.2,.4))},
  string(t,m,d,g,p=0,br=.5){const N=Math.round(SR/mtof(m)),b=Float32Array.from({length:N},noise);let j=0,prev=0;M.add(t,d+.6,g,p,.25,x=>{const v=b[j],w=b[(j+1)%N];b[j]=(v*br+w*(1-br))*.996;j=(j+1)%N;prev+=.6*(v-prev);return prev*rel(x,d+.6,.15)})},
  saw(t,m,d,g,p=0,cut=.2){const f=mtof(m);let y=0,z=0;M.add(t,d,g,p,.15,x=>{const q=2*((f*x)%1)-1+2*((f*1.006*x)%1)-1,k=cut*(.25+.75*exp(-x*9));y+=k*(q-y);z+=k*(y-z);return z*Math.min(1,x*300)*rel(x,d,.04)})},
  pad(t,m,d,g,p=0){const f=mtof(m);let y=0;M.add(t,d+.8,g,p,.7,x=>{const q=[.997,1,1.004].reduce((a,q)=>a+2*((f*q*x)%1)-1,0);y+=.05*(q-y);return y*Math.min(1,x/.6)*rel(x,d+.8,.8)})},
  bass(t,m,d,g){const f=mtof(m);M.add(t,d,g,0,0,x=>(sin(TAU*f*x)+.3*sin(TAU*2*f*x)*exp(-x*8))*Math.min(1,x*200)*exp(-x*1.2)*rel(x,d,.05))},
  flute(t,m,d,g,p=0){const f=mtof(m);M.add(t,d,g,p,.5,x=>(sin(TAU*f*x+.12*Math.min(1,x*3)*sin(TAU*5.2*x)*2)+.15*sin(TAU*2*f*x)+noise()*.03)*Math.min(1,x*18)*rel(x,d,.1))},
  kick(t,g){M.add(t,.35,g,0,0,x=>sin(TAU*(48*x+(1-exp(-x*32))*3.6))*exp(-x*11))},
  clap(t,g){let y=0;M.add(t,.25,g,.1,.35,x=>{const n=noise();y+=.35*(n-y);return(n-y)*(x<.03?(x*100%1<.5?1:.4):1)*exp(-x*20)})},
  snare(t,g){let y=0;M.add(t,.22,g,-.05,.2,x=>{y+=.5*(noise()-y);return(y*1.2*exp(-x*22)+.5*sin(TAU*185*x)*exp(-x*30))})},
  hat(t,g,o){let y=0;M.add(t,o?.25:.06,g,.3,.05,x=>{const n=noise();y+=.7*(n-y);return(n-y)*exp(-x*(o?14:70))})},
  tick(t,g,p=0){M.add(t,.05,g,p,.2,x=>sin(TAU*2600*x)*exp(-x*130))}
  }}
const PROG={maj:[[0,4,5,3],[0,5,3,4],[3,4,2,5],[0,2,3,4],[0,3,5,4]],min:[[0,5,2,6],[0,3,5,4],[0,6,5,6],[0,2,5,6]]};
const SC={maj:[0,2,4,5,7,9,11],min:[0,2,3,5,7,8,10]};
const STYLES={drive:{bpm:[118,128],mode:'min'},piano:{bpm:[72,84],mode:'maj'},bouncy:{bpm:[106,118],mode:'maj'},suspense:{bpm:[90,100],mode:'min'},lofi:{bpm:[76,86],mode:'maj'},jazz:{bpm:[126,140],mode:'maj'}};
function music(M,style,dur,seed,cue){const r=rng(seed),I=kit(M,rng(seed+9)),S=STYLES[style],bpm=Math.round(S.bpm[0]+r()*(S.bpm[1]-S.bpm[0])),b=60/bpm,key=Math.floor(r()*12)-5,mode=S.mode,sc=SC[mode],prog=PROG[mode][Math.floor(r()*PROG[mode].length)],bars=Math.ceil(dur/(4*b));
  const deg=(d,o=0)=>60+key+sc[((d%7)+7)%7]+12*(Math.floor(d/7)+o);
  const riff=Array.from({length:8},()=>[Math.floor(r()*5),r()<.72]);const arp=[0,2,4,7,4,2,7,4].map(x=>r()<.25?x+2:x);
  for(let B=0;B<bars;B++){const t=B*4*b,last=B===bars-1,ch=last?0:prog[B%4],full=B>=1&&!last,tri=[0,2,4];
    if(t>dur-.5)break;
    const mel=(f,sw=0)=>riff.forEach(([d,on],i)=>{if(on&&!last&&(B%4!==3||i<5))f(t+(i*.5+(i%2?sw:0))*b,deg(ch+d+(B%2&&i>4?1:0),1),i)});
    if(style==='drive'){for(let i=0;i<8;i++)if(!last)I.saw(t+i*.5*b,deg(ch,-2),.42*b,i%2?.2:.14,0,.12);
      for(let i=0;i<16;i++)if(!last)I.saw(t+i*.25*b,deg(ch+arp[i%8],i%16>11?1:0),.2*b,.055+.02*(B>3),i%2?.45:-.45,.35);
      tri.forEach((x,i)=>I.pad(t,deg(ch+x),4*b,.05,(i-1)*.5));
      if(full)for(let i=0;i<4;i++){I.kick(t+i*b,.5);I.hat(t+(i+.5)*b,.12,1);if(i%2)I.clap(t+i*b,.2)}if(B>4&&full)mel((q,m)=>I.bell(q,m,.035,.2))}
    if(style==='piano'){[0,4,7,9,7,4,2,4].forEach((x,i)=>{if(!last)I.piano(t+i*.5*b,deg(ch+x,-1),b,.1,-.25)});I.piano(t,deg(ch,-2),4*b,.15);
      tri.forEach((x,i)=>I.pad(t,deg(ch+x,0),4*b,B>1?.055:.025,(i-1)*.6));if(B>0)mel((q,m,i)=>{if(i%2===0||B>3)I.piano(q,m,b,.14,.2)});if(last)tri.forEach(x=>I.piano(t,deg(x),3,.13));}
    if(style==='bouncy'){for(let i=0;i<4&&!last;i++){tri.forEach((x,j)=>I.string(t+(i+.5)*b+j*.012,deg(ch+x),.28,.13,-.35));if(full){I.kick(t+i*b,i%2?.16:.34);if(i%2)I.clap(t+i*b,.18)}I.hat(t+(i+.5)*b,.06)}
      [0,2].forEach(i=>I.bass(t+i*b,deg(ch+(i?4:0),-2),.8*b,.26));mel((q,m)=>I.marimba(q,m,.2,.25));if(B>3)mel((q,m,i)=>{if(i%4===0)I.flute(q,m,.9*b,.05,-.1)});if(last)tri.forEach((x,i)=>I.marimba(t+i*.07,deg(x,1),.2))}
    if(style==='suspense'){const safe=cue&&t>=cue-b;if(!safe){for(let i=0;i<8;i++)I.saw(t+i*.5*b,deg(0,-2)+(B%2&&i>5?1:0),.3*b,.2,0,.08);for(let i=0;i<16;i++)I.tick(t+i*.25*b,i%4?.03:.06,i%2?.5:-.5);I.kick(t,.45);I.kick(t+.35*b,.28);I.pad(t,deg(0,-1),4*b,.05,-.4);I.pad(t,deg(0,-1)+(B%2?1:7),4*b,.035,.4);if(B%2)I.bell(t+2.5*b,deg(4,1)+(r()<.5?1:0),.05,.3)}
      else{const c=[5,2,6,0][B%4];const cc=last?2:c;tri.forEach((x,i)=>{I.pad(t,deg(cc+x),4*b,.07,(i-1)*.5);I.epiano(t+i*.5*b,deg(cc+x,1),b,.08,.2)});I.bass(t,deg(cc,-2),3.5*b,.24);if(!last){I.kick(t,.35);I.snare(t+b*2,.16);for(let i=0;i<8;i++)I.hat(t+i*.5*b,.05)}}}
    if(style==='lofi'){[0,2,4,6].forEach((x,i)=>{I.epiano(t+i*.015,deg(ch+x,0),2.2*b,.075,(i-1.5)*.3);if(!last)I.epiano(t+2.5*b+i*.015,deg(ch+x,0),1.2*b,.05,(i-1.5)*.3)});I.bass(t,deg(ch,-2),1.6*b,.26);if(!last)I.bass(t+2.5*b,deg(ch+4,-2),b,.2);
      if(full){I.kick(t,.42);I.kick(t+2.5*b,.3);I.snare(t+b,.2);I.snare(t+3*b,.2);for(let i=0;i<8;i++)I.hat(t+(i*.5+(i%2?.1:0))*b,i%2?.045:.07)}if(B>1)mel((q,m,i)=>{if(i%3!==1)I.bell(q,m,.035,.3)},.1)}
    if(style==='jazz'){[0,2,4,r()<.5?5:6].forEach((d,i)=>{if(!last)I.bass(t+i*b,deg(ch+d,-2),.85*b,.27)});[[0,1],[1.66,.6]].forEach(([q,g])=>[2,4,6].forEach(x=>{if(!last)I.epiano(t+q*b,deg(ch+x),.35*b,.07*g,-.3)}));
      if(!last)[0,1,1.66,2,3,3.66].forEach(q=>I.hat(t+q*b,.08,q%1===0&&q%2===1));if(B>0)mel((q,m,i)=>{if(i%2===0||r()<.6)I.marimba(q,m,.13,.3)},.16);if(last)[0,2,4,6].forEach(x=>I.epiano(t,deg(x),2,.08))}
  }return{bpm,key,mode,prog}}
function sfx(M,ev,seed){const r=rng(seed+77),I=kit(M,r),nz=()=>r()*2-1;
  const sweep=(t,d,g,a,b,pan=0)=>{let y=0,z=0;M.add(t,d,g,pan,.2,x=>{const k=x/d,c=a+(b-a)*k;y+=c*(nz()-y);z+=c*.5*(y-z);return(y-z)*sin(Math.PI*k)**1.2*2.4})};
  for(const e of ev){const t=e.t;switch(e.s){
    case'pop':M.add(t,.12,.2,0,.15,x=>sin(TAU*(420*x+1800*x*x))*exp(-x*30));break;
    case'coin':{const f=1500+r()*500;M.add(t,.35,e.g||.07,r()-.5,.3,x=>(sin(TAU*f*x)+.6*sin(TAU*f*1.51*x))*exp(-x*16));break}
    case'whoosh':sweep(t,e.d||.5,.5,.05,.5);break;case'plunge':sweep(t,e.d||1.4,.8,.03,.6);break;
    case'hit':M.add(t,.6,.6,0,.4,x=>sin(TAU*(55*x+(1-exp(-x*40))*2.5))*exp(-x*7)+nz()*.4*exp(-x*40));break;
    case'buzz':M.add(t,.28,.13,0,0,x=>Math.tanh(4*sin(TAU*152*x))*(.6+.4*sin(TAU*31*x))*rel(x,.28,.04));break;
    case'ding':[0,.09].forEach((d,i)=>I.bell(t+d,84+i*5,.07,.1));break;case'chain':I.tick(t,.1,-.1);break;
    case'type':M.add(t,.03,.1,r()-.5,.05,x=>nz()*exp(-x*220));break;
    case'print':for(let i=0;i<8;i++)M.add(t+i*.045,.03,.12,.1,.05,x=>(nz()*.5+sin(TAU*900*x))*exp(-x*140));break;
    case'step':M.add(t,.08,.09,0,.05,x=>{return sin(TAU*110*x)*exp(-x*45)+nz()*.12*exp(-x*90)});break;
    case'rain':{let y=0,z=0;const d=e.d;M.add(t,d,.22,0,.1,x=>{const n=nz();y+=.25*(n-y);z+=.02*(y-z);return(y-z)*Math.min(1,x)*rel(x,d,1)});break}
    case'crumple':for(let i=0;i<22;i++){const q=t+r()*.6;M.add(q,.04,.2*r(),r()-.5,.1,x=>nz()*exp(-x*120))}break;
    case'tada':[72,76,79,84].forEach((m,i)=>I.bell(t+i*.07,m,.07,(i-1.5)*.3));break}}}
function render({style,dur,seed,events,cue}){const M=mixer(dur),info=music(M,style,dur,seed,cue),X=mixer(dur);sfx(X,events,seed);
  for(let i=0;i<M.n;i++){M.L[i]=M.L[i]*.8+X.L[i];M.R[i]=M.R[i]*.8+X.R[i];M.V[i]=M.V[i]*.8+X.V[i]}
  const wet=[M.L,M.R].map((_,s)=>{const o=new Float32Array(M.n);[1557,1617,1491,1422].forEach(d0=>{const d=d0+s*23,b=new Float32Array(d);let j=0,l=0;for(let i=0;i<M.n;i++){const y=b[j];l+=.6*(y-l);b[j]=M.V[i]+l*.8;j=(j+1)%d;o[i]+=y*.12}});[225,556].forEach(d=>{const b=new Float32Array(d);let j=0;for(let i=0;i<M.n;i++){const y=b[j],x=o[i];b[j]=x+y*.5;o[i]=y-x*.5;j=(j+1)%d}});return o});
  const buf=Buffer.alloc(44+M.n*4);buf.write('RIFF',0);buf.writeUInt32LE(36+M.n*4,4);buf.write('WAVEfmt ',8);buf.writeUInt32LE(16,16);buf.writeUInt16LE(1,20);buf.writeUInt16LE(2,22);buf.writeUInt32LE(SR,24);buf.writeUInt32LE(SR*4,28);buf.writeUInt16LE(4,32);buf.writeUInt16LE(16,34);buf.write('data',36);buf.writeUInt32LE(M.n*4,40);
  const fade=.9*SR;for(let i=0;i<M.n;i++){const g=Math.min(1,(M.n-i)/fade);buf.writeInt16LE(Math.round(Math.tanh((M.L[i]+wet[0][i])*1.1*g)*31000),44+i*4);buf.writeInt16LE(Math.round(Math.tanh((M.R[i]+wet[1][i])*1.1*g)*31000),46+i*4)}
  return{wav:buf,info}}
module.exports={render,STYLES};
