#!/usr/bin/env node
// 發布前檢查：新片和舊片的畫面、配樂、長度是否太像。用法：node check.js 新片.mp4 舊片資料夾
// 太像會以代碼 2 結束，排程可以據此停止發布
const {execFileSync}=require('child_process'),fs=require('fs'),path=require('path');
const run=(...a)=>execFileSync('ffmpeg',['-v','error',...a],{maxBuffer:1<<28});
const [nw,dir='..']=process.argv.slice(2);
const dur=f=>+execFileSync('ffprobe',['-v','error','-show_entries','format=duration','-of','csv=p=0',f]);
// 解碼 1080p 很慢，舊片的特徵存進 .cache，之後每天只需處理新片
function feat(f){const st=fs.statSync(f),cd=path.join(__dirname,'.cache'),k=path.join(cd,path.basename(f)+'.'+st.size);if(fs.existsSync(k)){const b=fs.readFileSync(k),n=b.readUInt32LE(8);return[b.readDoubleLE(0),b.subarray(12,12+n),b.subarray(12+n)]}
  const d=dur(f),v=run('-i',f,'-vf',`fps=${24/d},scale=18:32`,'-frames:v','24','-pix_fmt','rgb24','-f','rawvideo','-'),a=run('-i',f,'-vn','-ac','1','-ar','4000','-f','s16le','-'),h=Buffer.alloc(12);h.writeDoubleLE(d,0);h.writeUInt32LE(v.length,8);fs.mkdirSync(cd,{recursive:true});fs.writeFileSync(k,Buffer.concat([h,v,a]));return[d,v,a]}
function load(f){const[d,v,a]=feat(f);
  const x=new Float64Array(a.length>>1);for(let i=0;i<x.length;i++)x[i]=a.readInt16LE(i*2);const m=x.reduce((p,q)=>p+q,0)/x.length;let e=0;for(let i=0;i<x.length;i++){x[i]-=m;e+=x[i]**2}return{f,d,v,x,n:Math.sqrt(e)||1}}
function fft(re,im,inv){const n=re.length;for(let i=1,j=0;i<n;i++){let b=n>>1;for(;j&b;b>>=1)j^=b;j^=b;if(i<j){[re[i],re[j]]=[re[j],re[i]];[im[i],im[j]]=[im[j],im[i]]}}
  for(let l=2;l<=n;l<<=1){const h=l>>1,cs=new Float64Array(h),sn=new Float64Array(h);for(let k=0;k<h;k++){const a=(inv?2:-2)*Math.PI*k/l;cs[k]=Math.cos(a);sn[k]=Math.sin(a)}for(let i=0;i<n;i+=l)for(let k=0;k<h;k++){const p=i+k,q=p+h,r=re[q]*cs[k]-im[q]*sn[k],s=re[q]*sn[k]+im[q]*cs[k];re[q]=re[p]-r;im[q]=im[p]-s;re[p]+=r;im[p]+=s}}}
// 配樂：任何時間位移下的最大波形相似度（0～1），同一段音樂會接近 1
function audio(A,B){let N=1;while(N<A.x.length+B.x.length)N*=2;const F=x=>{const r=new Float64Array(N),i=new Float64Array(N);r.set(x);fft(r,i);return[r,i]};A.F??=F(A.x);const[ar,ai]=A.F,[br,bi]=F(B.x),r=new Float64Array(N),i=new Float64Array(N);for(let k=0;k<N;k++){r[k]=ar[k]*br[k]+ai[k]*bi[k];i[k]=ai[k]*br[k]-ar[k]*bi[k]}fft(r,i,true);let m=0;for(const v of r)m=Math.max(m,Math.abs(v));return m/N/(A.n*B.n)}
// 畫面：把影片切成 24 個時間點，比對顏色與構圖（0～1）
function video(A,B){const n=Math.min(A.v.length,B.v.length);let s=0;for(let i=0;i<n;i++)s+=Math.abs(A.v[i]-B.v[i]);return 1-s/n/255}
module.exports={load,audio,video};
if(require.main===module){const A=load(nw),old=fs.readdirSync(dir).filter(f=>/^reel_\d{8}\.mp4$/.test(f)&&f!==path.basename(nw)).sort().slice(-20);let bad=0,mv=[0],ma=[0];
  // 同版型不同內容本來就約 90～94%，所以只有最近 4 支用嚴格門檻，避免輪完一圈後誤擋
  for(const f of old){const B=load(path.join(dir,f)),v=video(A,B),a=audio(A,B),lim=old.indexOf(f)>=old.length-4?.93:.97;if(v>mv[0])mv=[v,f];if(a>ma[0])ma=[a,f];if(v>lim||a>.6){bad++;console.log(`太像：${f} 畫面 ${(v*100).toFixed(0)}% 配樂 ${(a*100).toFixed(0)}%`)}}
  console.log(`${path.basename(nw)} 長度 ${A.d.toFixed(1)}s｜畫面最像 ${mv[1]} ${(mv[0]*100).toFixed(0)}%｜配樂最像 ${ma[1]} ${(ma[0]*100).toFixed(0)}%｜${bad?'不通過':'通過'}`);process.exit(bad?2:0)}
