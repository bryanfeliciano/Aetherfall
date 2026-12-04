/* Development-only native Canvas test for actual modular equipment rendering. */
const fs=require('fs'),path=require('path'),vm=require('vm'),assert=require('node:assert/strict');
const {createCanvas,Image}=require('@napi-rs/canvas');
const base=path.join(__dirname,'..','web');
class LocalImage extends Image {set src(value){super.src=fs.readFileSync(path.join(base,value))}}
global.window=global;global.Image=LocalImage;global.document={createElement:()=>createCanvas(1,1)};
for(const file of ['assets/manifest.js','renderer.js'])vm.runInThisContext(fs.readFileSync(path.join(base,file),'utf8'));
(async()=>{
 await AetherRenderer.loaded;
 await new Promise(resolve=>setImmediate(resolve));
 const variants=[
  {label:'Crimson · Wolf',palette:'Crimson',heraldry:'Wolf',style:'Royal Plate',trim:'Gold',guard:'Ring',grip:'Cloth',finish:'Polished',blade_style:'Broad',pommel_style:'Wheel',visual_parts:{head:'Great Helm',faceplate:'Grille',breastplate:'Fluted',shoulders:'Winged'}},
  {label:'Azure · Crescent',palette:'Azure',heraldry:'Crescent',style:'Cloth',trim:'Silver',guard:'Wing',grip:'Cloth',finish:'Polished',blade_style:'Curved',pommel_style:'Faceted',visual_parts:{head:'Barbute',faceplate:'Slit',breastplate:'Brigandine',shoulders:'Rounded'}},
  {label:'Verdant · Tower',palette:'Verdant',heraldry:'Tower',style:'Plate',trim:'Bronze',guard:'None',grip:'Leather',finish:'Matte',blade_style:'Tapered',pommel_style:'Stopper',visual_parts:{head:'Sallet',faceplate:'Visor',breastplate:'Ribbed',shoulders:'Fluted'}},
  {label:'Ivory · Flame',palette:'Ivory',heraldry:'Flame',style:'Royal Plate',trim:'Gold',guard:'Cross',grip:'Cloth',finish:'Polished',blade_style:'Flamberge',pommel_style:'None',visual_parts:{head:'Default',shoulders:'Default'}}
 ];
 const montage=createCanvas(1000,574),g=montage.getContext('2d');
 g.fillStyle='#171319';g.fillRect(0,0,1000,574);g.fillStyle='#e8ca94';g.font='bold 25px Georgia';g.fillText('AETHERFALL · MODULAR EQUIPMENT',30,40);
 g.fillStyle='#bba98b';g.font='15px Georgia';g.fillText('Actual game sprite previews · Interchangeable blades, pommels, guards and armor plates · visual-only',30,65);
 const signatures=new Set(),weaponSignatures=new Set();
 for(const [index,v] of variants.entries()){
  const x=25+index*245,y=95;g.fillStyle='#221c24';g.fillRect(x,y,225,450);g.strokeStyle='#765c3d';g.strokeRect(x,y,225,450);
  g.fillStyle='#e8ca94';g.font='bold 17px Georgia';g.fillText(v.label,x+12,y+26);
  const armor=createCanvas(112,160),sword=createCanvas(80,160),ac=armor.getContext('2d'),sc=sword.getContext('2d');
  AetherRenderer.previewEquipment(ac,{...v,kind:'Armor',material:'Iron'},'armor','Human',0);
  AetherRenderer.previewEquipment(sc,{...v,kind:'Sword',material:'Iron'},'weapon','Human',0);
  signatures.add(armor.toBuffer('image/png').toString('base64'));weaponSignatures.add(sword.toBuffer('image/png').toString('base64'));
  assert(ac.getImageData(0,0,112,160).data.some((n,i)=>i%4===3&&n>0));
  assert(sc.getImageData(0,0,80,160).data.some((n,i)=>i%4===3&&n>0));
  g.imageSmoothingEnabled=false;g.drawImage(armor,x+55,y+50,112,160);g.drawImage(sword,x+72,y+225,80,160);
  g.font='13px Georgia';g.fillStyle='#d7c3a3';g.fillText(v.blade_style+' · '+v.guard+' guard',x+12,y+414);g.fillText(v.pommel_style+' pommel · '+v.trim+' trim',x+12,y+435);
 }
 assert.equal(signatures.size,variants.length);assert.equal(weaponSignatures.size,variants.length);
 if(process.argv[2])fs.writeFileSync(process.argv[2],montage.toBuffer('image/png'));
 console.log('Four distinct armor and weapon sprite variants rendered.');
})().catch(e=>{console.error(e);process.exitCode=1});
