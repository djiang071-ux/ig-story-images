#!/usr/bin/env node
// 每日自動流程用：檢查內容 → 產生 → 和舊片比對，太像就換配色與配樂重做（最多 3 次）。
// 用法：node daily.js 內容.json 輸出.mp4 舊片資料夾
//   只檢查內容：node daily.js 內容.json --validate
// 結束代碼 0＝可以發布；1＝內容或產生失敗；2＝和舊片太像。不是 0 時不會留下輸出檔，也不會寫入 history.json
const fs=require('fs'),path=require('path'),os=require('os'),{spawnSync}=require('child_process');
const TOPICS=['市場脈動','一週回顧','下週要注意','保險知識','理財知識','理財觀念','防詐提醒'];
// 字數以中文字計，半形算半個字
const len=s=>[...s].reduce((n,c)=>n+(c.charCodeAt(0)<256?.5:1),0);
const S=max=>(v,p,e)=>{if(typeof v!=='string'||!v.trim())e.push(`${p} 要有文字`);else if(len(v)>max)e.push(`${p} 太長（${len(v)} 字，上限 ${max}）：${v}`)};
const N=(v,p,e)=>{if(typeof v!=='number'||!isFinite(v))e.push(`${p} 要是數字`)};
const ONE=(...o)=>(v,p,e)=>{if(!o.includes(v))e.push(`${p} 只能是 ${o.join('、')}`)};
const L=(lo,hi,f)=>(v,p,e)=>{if(!Array.isArray(v)||v.length<lo||v.length>hi)e.push(`${p} 要有 ${lo===hi?lo:lo+'～'+hi} 項`);else v.forEach((x,i)=>f(x,`${p}[${i}]`,e))};
const O=(o,opt={})=>(v,p,e)=>{if(!v||typeof v!=='object'||Array.isArray(v))return e.push(`${p} 格式不對`);for(const k in o)o[k](v[k],p?`${p}.${k}`:k,e);for(const k in opt)if(v[k]!==undefined)opt[k](v[k],p?`${p}.${k}`:k,e);for(const k in v)if(!(k in o)&&!(k in opt))e.push(`不認得的欄位 ${p?p+'.':''}${k}`)};
const two=L(2,2,S(11)),base={template:S(20),topic:ONE(...TOPICS),hook:two,closing:two,disclaimer:S(40)};
const SCHEMA={
  coaster:O({...base,name:S(8),series:L(3,6,O({label:S(9),v:N})),riders:L(3,3,S(4)),net:S(12),lesson:two}),
  journey:O({...base,scenes:L(3,3,O({tag:S(7),age:N,place:ONE('city','home','hospital'),text:S(24)})),bars:L(2,2,O({name:S(4),from:N,to:N},{done:S(4)}))}),
  jars:O({...base,scene:S(24),temptations:L(3,3,S(5)),problem:S(12),jars:L(3,3,O({name:S(4),note:S(12)})),gift:S(5),stop:S(5),result:S(12)}),
  phone:O({...base,sender:S(8),notes:L(3,3,S(16)),mid:two,caller:S(8),chat:L(3,3,S(10)),draft:S(9),stamp:S(4),stop:two,ruleTitle:S(11),rules:L(3,3,L(2,2,S(10)))},{badge:S(12),clock:S(5)}),
  receipt:O({...base,billTitle:S(8),billSub:S(8),bill:L(3,5,L(2,2,S(7))),wait:S(5),steps:L(3,3,O({text:S(24)},{fx:ONE('scale','calendar'),pair:L(2,2,S(3))})),stamp:S(5),stampLine:S(12)})};
function validate(sp){const e=[],f=SCHEMA[sp&&sp.template];if(!f)return[`template 只能是 ${Object.keys(SCHEMA).join('、')}`];f(sp,'',e);
  if(sp.template==='phone'&&sp.topic!=='防詐提醒'&&!sp.badge)e.push('不是防詐主題時，phone 要自訂 badge，否則片尾會顯示 165 專線');
  if(sp.template==='receipt'&&Array.isArray(sp.steps))sp.steps.forEach((s,i)=>{if(s&&s.fx==='scale'&&!s.pair)e.push(`steps[${i}] 用 scale 時要有 pair`)});return e}
module.exports={validate};
if(require.main===module){
  const [file,out,dir]=process.argv.slice(2);let sp;try{sp=JSON.parse(fs.readFileSync(file,'utf8'))}catch(x){console.error('內容檔讀不到或不是 JSON：'+x.message);process.exit(1)}
  const e=validate(sp);if(e.length){console.error('內容不通過：\n- '+e.join('\n- '));process.exit(1)}
  if(out==='--validate'){console.log('內容通過');process.exit(0)}
  if(!out||!dir||!fs.existsSync(dir)){console.error('用法：node daily.js 內容.json 輸出.mp4 舊片資料夾');process.exit(1)}
  const H=process.env.REEL_HISTORY||path.join(__dirname,'history.json'),tmp=fs.mkdtempSync(path.join(os.tmpdir(),'reel-daily-')),mp4=path.join(tmp,path.basename(out)),th=path.join(tmp,'h.json');
  const run=(js,a,env={})=>spawnSync(process.execPath,[path.join(__dirname,js),...a],{encoding:'utf8',env:{...process.env,...env},timeout:15*60e3});
  const end=c=>{fs.rmSync(tmp,{recursive:true,force:true});process.exit(c)};
  const hist=fs.existsSync(H)?fs.readFileSync(H,'utf8'):'[]';fs.writeFileSync(th,hist);
  const plan=run('make.js',[file,'--plan'],{REEL_HISTORY:th});if(plan.status){console.error(plan.stderr);end(1)}
  const p0=JSON.parse(plan.stdout).palette;let code=2;
  for(let i=0;i<3&&code===2;i++){fs.writeFileSync(th,hist);const m=run('make.js',[file,'--out',mp4,'--palette',String((p0+i)%4),...(i?['--seed',String(Date.now()%4294967296)]:[])],{REEL_HISTORY:th});
    process.stdout.write(m.stdout||'');if(m.status!==0){console.error(m.stderr||'產生逾時');code=1;break}
    const k=run('check.js',[mp4,dir]);process.stdout.write(k.stdout||'');code=k.status===0?0:k.status===2?2:1;if(code===1)console.error(k.stderr||'比對失敗')}
  if(code===0){fs.mkdirSync(path.dirname(path.resolve(out)),{recursive:true});fs.copyFileSync(mp4,out);fs.copyFileSync(th,H);console.log('可以發布：'+out)}
  end(code)}
