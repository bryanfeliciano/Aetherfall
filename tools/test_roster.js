/* Native Canvas regression for the lazily loaded, upscaled directional roster. */
const fs=require('fs'),path=require('path'),vm=require('vm'),assert=require('node:assert/strict');
const {createCanvas,Image}=require('@napi-rs/canvas');
const base=path.join(__dirname,'..','web');
class LocalImage extends Image {set src(value){super.src=fs.readFileSync(path.join(base,value))}}
global.window=global;global.Image=LocalImage;global.document={createElement:()=>createCanvas(1,1)};
for(const file of ['assets/manifest.js','renderer.js'])vm.runInThisContext(fs.readFileSync(path.join(base,file),'utf8'));
(async()=>{
 await AetherRenderer.loaded;
 const canvas=createCanvas(224,224),g=canvas.getContext('2d');
 const armor={style:'Plate',palette:'Crimson',trim:'Gold',visual_parts:{},heraldry:'None'};
 AetherRenderer.previewEquipment(g,armor,'armor','Human',0);
 await new Promise(resolve=>setTimeout(resolve,150));
 const first=AetherRenderer.heroSprite('Human',armor,0);
 assert.equal(first.w,112);
 const second=AetherRenderer.heroSprite('Human',{...armor,palette:'Azure'},0);
 assert.notDeepEqual(first.img.toBuffer('image/png'),second.img.toBuffer('image/png'));
 for(const dir of [0,1,2,3,4,5,6,7])assert.equal(AetherRenderer.heroSprite('Human',armor,dir,4).w,112);
 assert(AetherRenderer.drawAsset(g,'BlacksmithNPC',0,0,224,224));
 await new Promise(resolve=>setTimeout(resolve,150));
 assert(AetherRenderer.drawAsset(g,'BlacksmithNPC',0,0,224,224));
 console.log('Directional hero and blacksmith rendering and immediate palette differences passed.');
})().catch(e=>{console.error(e);process.exitCode=1});
