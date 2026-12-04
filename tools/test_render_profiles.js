/* Optional native Canvas render benchmark; no browser dependency. */
const fs=require('fs'),path=require('path'),vm=require('vm');
const {createCanvas,Image}=require('@napi-rs/canvas');
const base=path.join(__dirname,'..','web');
class LocalImage extends Image{set src(value){super.src=fs.readFileSync(path.join(base,value))}}
global.window=global;global.Image=LocalImage;global.document={createElement:()=>createCanvas(1,1)};
for(const file of ['assets/manifest.js','renderer.js'])vm.runInThisContext(fs.readFileSync(path.join(base,file),'utf8'));
(async()=>{
 await AetherRenderer.loaded;await new Promise(resolve=>setImmediate(resolve));
 const state=JSON.parse(fs.readFileSync(process.argv[2],'utf8'));
 for(const [w,h] of [[480,270],[640,360],[960,540]]){
  const canvas=createCanvas(w,h),g=canvas.getContext('2d');
  AetherRenderer.draw(g,state,state.me.a,10000,'attack');
  const start=performance.now();for(let i=0;i<12;i++)AetherRenderer.draw(g,state,state.me.a+i*.035,10000,'attack');
  console.log(w+'×'+h+': '+((performance.now()-start)/12).toFixed(2)+' ms/frame (native Canvas fixture)');
 }
})().catch(e=>{console.error(e);process.exitCode=1});
