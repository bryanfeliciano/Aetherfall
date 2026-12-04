/* Optional native Canvas smoke for each modular sword-family animation. */
const fs=require('fs'),path=require('path'),vm=require('vm'),assert=require('node:assert/strict');
const {createCanvas,Image}=require('@napi-rs/canvas');
const base=path.join(__dirname,'..','web');
class LocalImage extends Image{set src(value){super.src=fs.readFileSync(path.join(base,value))}}
global.window=global;global.Image=LocalImage;global.document={createElement:()=>createCanvas(1,1)};
for(const file of ['assets/manifest.js','renderer.js'])vm.runInThisContext(fs.readFileSync(path.join(base,file),'utf8'));
(async()=>{
 await AetherRenderer.loaded;await new Promise(resolve=>setImmediate(resolve));
 const state=JSON.parse(fs.readFileSync(process.argv[2],'utf8'));
 const canvas=createCanvas(640,360),g=canvas.getContext('2d');
 const montage=createCanvas(960,570),mg=montage.getContext('2d');
 mg.fillStyle='#171319';mg.fillRect(0,0,960,570);mg.fillStyle='#e8ca94';mg.font='bold 22px Georgia';mg.fillText('AETHERFALL · MODULAR FIRST-PERSON POSES',20,30);
 const kinds=[['Sword',[0,220,370,10000]],['Dagger',[0,130,260,10000]],['Greatsword',[0,500,670,10000]]];
 let count=0;
 for(let row=0;row<kinds.length;row++){
   const [kind,times]=kinds[row];
   const original={...state.me.weapon,kind,blade_style:'Original',guard:'Cross',pommel_style:'Original',palette:'Ash',trim:'Bronze',grip:'Leather'};
   const customized={...original,blade_style:'Flamberge',guard:'Ring',pommel_style:'Wheel',palette:'Crimson',trim:'Gold',grip:'Cloth'};
   state.me.animation_windup=null;state.me.animation_duration=null;
   for(let col=0;col<times.length;col++){
     state.me.weapon=original;AetherRenderer.draw(g,state,state.me.a,times[col],'attack');
     const before=g.getImageData(320,80,320,280).data;
     state.me.weapon=customized;AetherRenderer.draw(g,state,state.me.a,times[col],'attack');
     const after=g.getImageData(320,80,320,280).data;
     let changed=0;for(let i=0;i<after.length;i+=4)if(before[i]!==after[i]||before[i+1]!==after[i+1]||before[i+2]!==after[i+2])changed++;
     assert(changed>100,kind+' pose '+col+' must visibly change');
     mg.imageSmoothingEnabled=false;mg.drawImage(canvas,col*240,45+row*175,240,135);
     mg.fillStyle='#d5c4a6';mg.font='14px Georgia';mg.fillText(kind+' · '+['windup','strike','recovery','idle'][col],col*240+10,196+row*175);count++;
   }
 }
 if(process.argv[3])fs.writeFileSync(process.argv[3],montage.toBuffer('image/png'));
 console.log(count+' customized first-person poses rendered.');
})().catch(e=>{console.error(e);process.exitCode=1});
