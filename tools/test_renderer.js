/* Optional development smoke test using a native Canvas2D implementation.
 * Run from project root: node tools/test_renderer.js /tmp/state.json /tmp/preview.png
 * Requires @napi-rs/canvas as a development-only dependency.
 */
const fs=require('fs'),path=require('path'),vm=require('vm');
const {createCanvas,Image}=require('@napi-rs/canvas');
const base=path.join(__dirname,'..','web');
class LocalImage extends Image{
 set src(value){super.src=fs.readFileSync(path.join(base,value));}
}
global.window=global;global.Image=LocalImage;
global.document={createElement:()=>createCanvas(1,1)};
for(const file of ['assets/manifest.js','renderer.js'])vm.runInThisContext(fs.readFileSync(path.join(base,file),'utf8'));
(async()=>{
 await AetherRenderer.loaded;
 await new Promise(resolve=>setImmediate(resolve));
 const state=JSON.parse(fs.readFileSync(process.argv[2],'utf8'));
 const canvas=createCanvas(640,360),ctx=canvas.getContext('2d');
 const start=performance.now();
 for(let i=0;i<5;i++)AetherRenderer.draw(ctx,state,state.me.a,10000,'attack');
 console.log('Average rendered frame ms:',((performance.now()-start)/5).toFixed(2));
 fs.writeFileSync(process.argv[3],canvas.toBuffer('image/png'));
})().catch(e=>{console.error(e);process.exitCode=1});
