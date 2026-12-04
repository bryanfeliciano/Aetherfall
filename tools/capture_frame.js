/* Actual Canvas2D game renderer, used by capture_screenshots.py. */
const fs=require('fs'),path=require('path'),vm=require('vm');
const {createCanvas,Image}=require('@napi-rs/canvas');
const base=path.join(__dirname,'..','web');
class LocalImage extends Image{set src(value){super.src=fs.readFileSync(path.join(base,value))}}
global.window=global;global.Image=LocalImage;global.document={createElement:()=>createCanvas(1,1)};
for(const file of ['assets/manifest.js','renderer.js'])vm.runInThisContext(fs.readFileSync(path.join(base,file),'utf8'));
(async()=>{
 await AetherRenderer.loaded;
 const state=JSON.parse(fs.readFileSync(process.argv[2],'utf8'));
 const canvas=createCanvas(960,540),g=canvas.getContext('2d');
 AetherRenderer.draw(g,state,state.me.a,10000,'attack');
 await new Promise(resolve=>setTimeout(resolve,250));
 AetherRenderer.draw(g,state,state.me.a,10000,'attack');
 fs.writeFileSync(process.argv[3],canvas.toBuffer('image/png'));
})().catch(e=>{console.error(e);process.exitCode=1});
