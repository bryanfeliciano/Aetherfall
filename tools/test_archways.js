/* Optional native Canvas2D regression for crossing fixed cathedral arches.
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
 const arch={x:7,y:9.5,size:2.65},project=AetherRenderer.fixedArchColumn;
 assert.deepEqual(project(arch,{x:5,y:9.5},1,0),{depth:2,offset:.5});
 assert.equal(project(arch,{x:7,y:9.5},1,0),null);
 assert.equal(project(arch,{x:6.95,y:9.5},1,0),null);
 assert.equal(project(arch,{x:8,y:9.5},1,0),null);
 assert.equal(project(arch,{x:8,y:9.5},-1,0).depth,1);
 assert.equal(project(arch,{x:5,y:9.5},0,1),null);
 assert.equal(project(arch,{x:5,y:13},1,0),null);
 const state=JSON.parse(fs.readFileSync(process.argv[2],'utf8'));
 assert.equal(state.hub,true);
 const canvas=createCanvas(640,360),g=canvas.getContext('2d');
 const start=performance.now();let count=0;
 for(const y of [8.4,9.5,10.6])for(const x of [6.7,6.94,7,7.06,7.3])for(const a of [0,Math.PI/2,Math.PI]){
   state.me.x=x;state.me.y=y;
   AetherRenderer.draw(g,state,a,10000,'attack');count++;
 }
 console.log('Fixed arch projection and '+count+' crossing/turning renders passed; '+((performance.now()-start)/count).toFixed(2)+' ms/frame average.');
})().catch(e=>{console.error(e);process.exitCode=1});
