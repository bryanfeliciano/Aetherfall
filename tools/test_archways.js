/* Optional native Canvas2D regression for arch-free sanctuary traversal.
 * Usage: node tools/test_archways.js /tmp/state.json
 */
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path'),vm=require('node:vm');
const {createCanvas,Image}=require('@napi-rs/canvas');
const base=path.join(__dirname,'..','web');
class LocalImage extends Image{set src(value){super.src=fs.readFileSync(path.join(base,value))}}
global.window=global;global.Image=LocalImage;global.document={createElement:()=>createCanvas(1,1)};
for(const file of ['assets/manifest.js','renderer.js'])vm.runInThisContext(fs.readFileSync(path.join(base,file),'utf8'));
(async()=>{
 await AetherRenderer.loaded;
 await new Promise(resolve=>setImmediate(resolve));
 const state=JSON.parse(fs.readFileSync(process.argv[2],'utf8'));
 assert.equal(state.hub,true);
 assert(!AetherRenderer.makeProps(state).some(prop=>prop.kind==='CathedralArch'));
 const canvas=createCanvas(640,360),g=canvas.getContext('2d');
 state.me.x=2.5;state.me.y=9.5;AetherRenderer.draw(g,state,0,10000,'attack');
 const skyPixel=g.getImageData(320,5,1,1).data;assert(skyPixel[2]>skyPixel[0]);
 const start=performance.now();let count=0;
 for(const y of [8.4,9.5,10.6])for(const x of [6.7,6.94,7,7.06,7.3])for(const a of [0,Math.PI/2,Math.PI]){
   state.me.x=x;state.me.y=y;
   AetherRenderer.draw(g,state,a,10000,'attack');count++;
 }
 console.log('Arch-free sanctuary '+count+' crossing/turning renders passed; '+((performance.now()-start)/count).toFixed(2)+' ms/frame average.');
})().catch(e=>{console.error(e);process.exitCode=1});
