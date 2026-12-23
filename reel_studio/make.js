#!/usr/bin/env node
// 用法：
//   node make.js --next 保險知識              問系統下一支該用哪個版型（避開最近用過的）
//   node make.js content/xxx.json --out x.mp4  產生影片（自動輪替配色與配樂，並寫入 history.json）
//   加 --plan 只顯示這次會選的配色配樂；--dry 不寫入紀錄；--sheet x.png 只輸出分鏡總覽；--seed 數字 可重現同一支
const fs=require('fs'),path=require('path'),{spawn,execFileSync}=require('child_process');
const D=__dirname,A=process.argv.slice(2),opt=n=>{const i=A.indexOf('--'+n);return i<0?null:A[i+1]};
const HF=process.env.REEL_HISTORY||path.join(D,'history.json'),hist=fs.existsSync(HF)?JSON.parse(fs.readFileSync(HF,'utf8')):[];
const TOPICS={市場脈動:['coaster','phone','journey'],一週回顧:['coaster','receipt','jars'],下週要注意:['phone','receipt','journey'],保險知識:['journey','phone','receipt','jars'],理財知識:['receipt','jars','journey','phone'],理財觀念:['jars','journey','receipt','phone'],防詐提醒:['phone','journey','receipt']};
const MUSIC={coaster:['drive','jazz','bouncy'],journey:['piano','lofi','jazz'],jars:['bouncy','jazz','lofi'],phone:['suspense','drive'],receipt:['lofi','jazz','bouncy','piano']};
// 挑「最久沒用過」的選項；最近 k 支用過的先排除
function fresh(list,key,filter=()=>true){const h=hist.filter(filter).map(x=>x[key]);const last=v=>h.lastIndexOf(v);return[...list].sort((a,b)=>last(a)-last(b)||list.indexOf(a)-list.indexOf(b))[0]}
if(A[0]==='--next'){const L=TOPICS[A[1]];if(!L){console.error('主題要是：'+Object.keys(TOPICS).join('、'));process.exit(1)}
  const recent=hist.slice(-2).map(h=>h.template),c=L.filter(x=>!recent.includes(x)),t=fresh(c.length?c:L,'template');console.log(JSON.stringify({template:t,example:`content/${t}.json`,recent}));process.exit(0)}
(async()=>{
  const file=A[0],sp=JSON.parse(fs.readFileSync(file,'utf8')),tpl=sp.template,seed=Number(opt('seed')||[...JSON.stringify(sp)].reduce((a,c)=>(a*31+c.codePointAt(0))>>>0,7)+hist.length);
  const lastP=hist.slice(-2).map(h=>h.palette),pal=Number(opt('palette')??fresh([0,1,2,3].filter(x=>!lastP.includes(x)),'palette',h=>h.template===tpl)),lastM=hist.slice(-2).map(h=>h.music),ms=MUSIC[tpl].filter(m=>!lastM.includes(m)),style=opt('music')||fresh(ms.length?ms:MUSIC[tpl],'music');
  if(A.includes('--plan'))return console.log(JSON.stringify({template:tpl,palette:pal,music:style}));
  const FD=process.env.REEL_FONTS||path.join(D,'node_modules/@fontsource'),css=['noto-sans-tc/500','noto-sans-tc/700','noto-sans-tc/900','noto-serif-tc/900','lxgw-wenkai-tc/700'].filter(f=>fs.existsSync(`${FD}/${f}.css`)).map(f=>`<link rel=stylesheet href="file://${FD}/${f}.css">`).join('');
  if(!css)throw Error('找不到字型，請先在 reel_studio 執行 npm install');
  const tmp=fs.mkdtempSync(path.join(require('os').tmpdir(),'reel-')),html=path.join(tmp,'p.html');
  fs.writeFileSync(html,`<meta charset=utf8>${css}<canvas id=c width=1080 height=1920></canvas><script>${fs.readFileSync(D+'/lib/draw.js','utf8')}\n${fs.readFileSync(`${D}/templates/${tpl}.js`,'utf8')}</script>`);
  const {chromium}=require('playwright'),b=await chromium.launch(),pg=await b.newPage();const errs=[];pg.on('pageerror',e=>errs.push(e.message));await pg.goto('file://'+html);
  const meta=await pg.evaluate(async({sp,pal,seed,logo})=>{const s=[...new Set(JSON.stringify(sp)+'0123456789,.+−▲▼點歲$？訊銀月江得墉諾億保經｜追蹤@jiang_worth168 輸入訊息保障你的錢')].join('');
    await Promise.all(['500 40px "Noto Sans TC"','700 40px "Noto Sans TC"','900 40px "Noto Sans TC"','900 40px "Noto Serif TC"','700 40px "LXGW WenKai TC"'].map(f=>document.fonts.load(f,s)));
    LOGO=new Image();LOGO.src=logo;await LOGO.decode();window.R=REG[sp.template].build(sp,REG[sp.template].pals[pal],rng(seed));window.C=document.getElementById('c').getContext('2d');
    window.F=(t,q=.93)=>{C.setTransform(1,0,0,1,0,0);C.globalAlpha=1;C.clearRect(0,0,W,H);R.draw(C,t);return C.canvas.toDataURL('image/jpeg',q).slice(23)};return{dur:R.dur,ev:R.ev,cue:R.cue}},{sp,pal,seed,logo:'data:image/png;base64,'+fs.readFileSync(D+'/assets/logo.png').toString('base64')});
  if(errs.length)throw Error(errs.join('\n'));
  const say=x=>console.log(`${tpl} 配色${pal} 配樂${style} 長度${meta.dur.toFixed(1)}s seed${seed} ${x}`);
  if(opt('sheet')){const n=Number(opt('n')||16);for(let i=0;i<n;i++)fs.writeFileSync(`${tmp}/${String(i).padStart(3,'0')}.jpg`,Buffer.from(await pg.evaluate(t=>F(t),(i+.5)/n*meta.dur),'base64'));execFileSync('ffmpeg',['-v','error','-y','-i',`${tmp}/%03d.jpg`,'-vf',`scale=${opt('w')||300}:-1,tile=8x${Math.ceil(n/8)}`,'-frames:v','1',opt('sheet')]);await b.close();return say('分鏡完成')}
  const out=opt('out')||path.join(D,'out',`${tpl}.mp4`);fs.mkdirSync(path.dirname(path.resolve(out)),{recursive:true});
  const au=require('./lib/audio.js').render({style,dur:meta.dur,seed,events:meta.ev,cue:meta.cue});fs.writeFileSync(tmp+'/a.wav',au.wav);
  const ff=spawn('ffmpeg',['-v','error','-y','-f','image2pipe','-c:v','mjpeg','-r','30','-i','-','-i',tmp+'/a.wav','-vf','scale=out_color_matrix=bt709:out_range=tv,format=yuv420p','-c:v','libx264','-preset','medium','-crf','19','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-af','loudnorm=I=-15:TP=-2:LRA=11,alimiter=limit=0.8:level=false','-ar','44100','-c:a','aac','-b:a','192k','-movflags','+faststart','-shortest',out],{stdio:['pipe','inherit','inherit']});
  const n=Math.round(meta.dur*30);for(let i=0;i<n;i+=6){const fr=await pg.evaluate(([i,m])=>Array.from({length:m},(_,k)=>F((i+k)/30)),[i,Math.min(6,n-i)]);for(const f of fr)if(!ff.stdin.write(Buffer.from(f,'base64')))await new Promise(r=>ff.stdin.once('drain',r))}
  ff.stdin.end();const code=await new Promise(r=>ff.on('close',r));await b.close();fs.rmSync(tmp,{recursive:true});if(code)throw Error('ffmpeg 失敗');
  if(!A.includes('--dry')){hist.push({date:new Date().toISOString().slice(0,10),topic:sp.topic,template:tpl,palette:pal,music:style,bpm:au.info.bpm,seed,file:path.basename(out)});fs.writeFileSync(HF,JSON.stringify(hist,null,1))}
  say('→ '+out)})().catch(e=>{console.error(e);process.exit(1)});
