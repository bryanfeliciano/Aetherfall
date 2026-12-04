/* Lightweight Canvas2D textured raycaster and sprite renderer. */
(() => {
 const atlas=window.AETHER_ASSETS, images={}, cache=new Map();
 const sheets=[...new Set(Object.values(atlas).map(v=>v[0]).filter(n=>!n.startsWith('fig_'))),'textures'];
 const loaded=Promise.all(sheets.map(name=>new Promise(resolve=>{
   const img=new Image();images[name]=img;img.onload=resolve;img.onerror=resolve;
   img.src='assets/'+name+'.png';
 })));
 const texCanvas=document.createElement('canvas');texCanvas.width=256;texCanvas.height=384;
 let texPixels=null;
 loaded.then(()=>{if(images.textures.naturalWidth){const g=texCanvas.getContext('2d',{willReadFrequently:true});g.drawImage(images.textures,0,0);texPixels=g.getImageData(0,0,256,384).data}});
 const REGIONS={
   'Cathedral':{height:2.8,wall:16,floor:17,ceil:18,glow:'rgba(244,207,128,.25)',decor:[]},
   'Crypt of Embers':{height:1.25,wall:0,floor:4,ceil:7,glow:'rgba(255,142,46,.19)',decor:['Barrels','Torch','Crate','Brazier']},
   'Glacial Catacombs':{height:1.4,wall:20,floor:21,ceil:20,glow:'rgba(103,170,238,.26)',decor:['CrystalArchive','OrbPedestal','SerpentTorch','Altar']},
   'Silver Ossuary':{height:1.35,wall:2,floor:4,ceil:2,glow:'rgba(255,184,95,.16)',decor:['Torch','Barrels','Crate','Brazier']},
   'Obsidian Halls':{height:1.9,wall:3,floor:23,ceil:3,glow:'rgba(166,88,230,.18)',decor:['Torch','Brazier','Altar','Crate']},
   'Scholastic Undercroft':{height:1.7,wall:8,floor:22,ceil:8,glow:'rgba(172,150,91,.19)',decor:['Bookcase','PotionCabinet','Cauldron','StudyDesk','Torch']},
   'Serpent Cistern':{height:2.1,wall:9,floor:13,ceil:9,glow:'rgba(58,216,169,.22)',decor:['SerpentStatue','SerpentTorch','CisternFountain','SerpentUrn']},
   'Veiled Archive':{height:2.2,wall:10,floor:14,ceil:10,glow:'rgba(125,108,238,.22)',decor:['ArcaneDoor','Orrery','OrbPedestal','CrystalArchive','Torch']}
 };
 const regionFor=state=>{
   const region=REGIONS[state.hub?'Cathedral':state.theme]||REGIONS['Crypt of Embers'];
   return !state.hub&&state.encounter?.includes('Dragon')?{...region,height:3.1}:!state.hub&&state.encounter==='Hydra'?{...region,height:2.7}:region;
 };
 const PALETTES={Ash:['#8a857e','#9e8054'],Crimson:['#98282d','#ddbd72'],Azure:['#243d82','#d1a74e'],Verdant:['#365c35','#bc9452'],Ivory:['#eee3c8','#555b66'],'Silver Ward':['#69252a','#c9ced6'],'Golden Court':['#76262c','#d7b05a'],'Black Iron':['#35343b','#777780'],'Forest Watch':['#344c2e','#ab8652']};
 function asset(id){const rect=atlas[id];
   if(rect&&rect[0].startsWith('fig_')&&!images[rect[0]]){
     const img=new Image();images[rect[0]]=img;
     img.onload=()=>{img.figureReady=true;window.dispatchEvent?.(new Event('figureloaded'))};
     img.src='assets/'+rect[0]+'.png';
   }
if(!rect||!images[rect[0]]?.naturalWidth||(rect[0].startsWith('fig_')&&!images[rect[0]].figureReady))return null;return {img:images[rect[0]],x:rect[1],y:rect[2],w:rect[3],h:rect[4]}}
 function drawAsset(g,id,x,y,w,h){const a=(id==='BlacksmithNPC'&&asset('Figure BlacksmithNPC:0:0'))||asset(id);if(a)g.drawImage(a.img,a.x,a.y,a.w,a.h,x,y,w,h);return !!a}
 function color(hex){return [1,3,5].map(i=>parseInt(hex.slice(i,i+2),16))}
 // Apply material and cloth color channels to a cached, directional ally sprite.
 function drawMetalPart(g,id,x,y,w,h,tint){
   const a=asset(id);if(!a)return;
   if(!tint){g.drawImage(a.img,a.x,a.y,a.w,a.h,x,y,w,h);return}
   const canvas=document.createElement('canvas');canvas.width=a.w;canvas.height=a.h;
   const ctx=canvas.getContext('2d',{willReadFrequently:true});ctx.drawImage(a.img,a.x,a.y,a.w,a.h,0,0,a.w,a.h);
   const data=ctx.getImageData(0,0,a.w,a.h),rgb=color(tint);
   for(let i=0;i<data.data.length;i+=4){
     if(!data.data[i+3])continue;
     const channels=data.data.subarray(i,i+3),max=Math.max(...channels),min=Math.min(...channels);
     if(max-min>40||max<40)continue;
     const shade=(channels[0]+channels[1]+channels[2])/450;
     for(let c=0;c<3;c++)data.data[i+c]=Math.min(255,rgb[c]*shade);
   }
   ctx.putImageData(data,0,0);g.drawImage(canvas,x,y,w,h);
 }
 function heroSprite(ancestry,armor,dir,pose=0,weapon=null){
   const race=ancestry?.split(' / ')[0]||'Human',style=armor.style||'Plate';
   const id='Figure '+race+' '+style+':'+pose+':'+dir;
   const body=ally(id,armor)||ally((race==='Paloma'?'PalomaPlate':style==='Royal Plate'?'RoyalPlate':style==='Cloth'?'adventurer':'ally')+':'+dir,armor);
   if(!body||!weapon||!images[atlas[id]?.[0]]?.figureReady)return body;
   const key='outfit:'+id+JSON.stringify([armor,weapon.kind,weapon.material,weapon.enchant,weapon.trim,weapon.guard,weapon.grip,weapon.palette,weapon.finish,weapon.metal_color,weapon.cloth_color,weapon.trim_color,weapon.blade_style,weapon.pommel_style,weapon.affinity]);
   if(cache.has(key))return cache.get(key);
   const b=document.createElement('canvas');b.width=body.w;b.height=body.h;
   const g=b.getContext('2d');g.imageSmoothingEnabled=false;
   const paintBody=()=>g.drawImage(body.img,body.x,body.y,body.w,body.h,0,0,b.width,b.height);
   const kind=weapon.kind==='Short Sword'?'ArmingSword':weapon.kind==='Scepter'?'Staff':weapon.kind;
   const paintWeapon=()=>drawWeapon(g,kind,weapon,b.width*(.32-.17*Math.cos(dir*Math.PI/4)),b.height*(pose===3?.07:.29),b.width*.34,b.height*.42);
   if(dir>=3&&dir<=5){paintWeapon();paintBody();}else{paintBody();paintWeapon();}
   const result={img:b,x:0,y:0,w:b.width,h:b.height};if(cache.size>=96)cache.clear();cache.set(key,result);return result;
 }
 function dragonTint(sprite,element,pose,dir){
   const tone={Flame:'#bf613d',Frost:'#8abbd4',Storm:'#7962bf',Void:'#705194',Venom:'#56864d',Radiance:'#bfa559'}[element];
   if(!tone)return sprite;
   const key='dragon:'+element+':'+pose+':'+dir;if(cache.has(key))return cache.get(key);
   const b=document.createElement('canvas');b.width=sprite.w;b.height=sprite.h;
   const g=b.getContext('2d');g.drawImage(sprite.img,sprite.x,sprite.y,sprite.w,sprite.h,0,0,b.width,b.height);
   g.globalCompositeOperation='source-atop';g.globalAlpha=.42;g.fillStyle=tone;g.fillRect(0,0,b.width,b.height);
   const result={img:b,x:0,y:0,w:b.width,h:b.height};if(cache.size>=96)cache.clear();cache.set(key,result);return result;
 }
 function ally(id,armor){
   const key=id+JSON.stringify(armor);if(cache.has(key))return cache.get(key);
   const a=asset(id);if(!a)return null;
   const b=document.createElement('canvas');b.width=a.w;b.height=a.h;const g=b.getContext('2d',{willReadFrequently:true});
   g.drawImage(a.img,a.x,a.y,a.w,a.h,0,0,a.w,a.h);
   const data=g.getImageData(0,0,a.w,a.h),d=data.data;
   const palette=PALETTES[armor.palette]||PALETTES.Ash;
   const cloth=color(armor.cloth_color||palette[0]),metal=armor.metal_color?color(armor.metal_color):null,trim=color(armor.trim_color||(armor.trim==='Gold'?'#d5ae59':armor.trim==='Silver'?'#c8ced5':palette[1]));
   for(let y=0;y<a.h;y++)for(let x=0;x<a.w;x++){
     let i=(y*a.w+x)*4;if(!d[i+3])continue;
     let lum=(d[i]+d[i+1]+d[i+2])/3,neutral=Math.max(d[i],d[i+1],d[i+2])-Math.min(d[i],d[i+1],d[i+2])<38;
     if(id.startsWith('Figure ')){
       const textile=d[i]>1.38*d[i+1]&&Math.abs(d[i+1]-d[i+2])<12;
       const brass=d[i]>d[i+1]*1.18&&d[i+1]>d[i+2]*1.32;
       const channel=textile?cloth:brass?trim:neutral&&metal?metal:null;
       if(channel){const shade=lum/(textile?68:brass?132:116);for(let k=0;k<3;k++)d[i+k]=Math.min(255,channel[k]*shade);}
       continue;
     }
     if(id.startsWith('RoyalPlate')){
       let channel=null;
       const redCloth=d[i]>d[i+1]*1.45&&d[i]>d[i+2]*1.3;
       const goldTrim=d[i]>d[i+1]&&d[i+1]>d[i+2]*1.25&&!redCloth;
       if(redCloth&&(armor.cloth_color||armor.palette!=='Ash'))channel=cloth;
       else if(goldTrim&&armor.trim_color)channel=trim;
       else if(neutral&&metal)channel=metal;
       if(channel){let shade=lum/100;for(let k=0;k<3;k++)d[i+k]=Math.min(255,channel[k]*shade)}
       continue;
     }
     if(!neutral||(id.startsWith('Paloma')&&y<a.h*.22))continue;
     const center=Math.abs(x-a.w/2)<a.w*.17;
     let channel=(center&&y>a.h*.47&&y<a.h*.77)?cloth:metal;
     if(center&&y>a.h*.46&&y<a.h*.5)channel=trim;
     if(channel){let shade=lum/128;for(let k=0;k<3;k++)d[i+k]=Math.min(255,channel[k]*shade)}
   }
   g.putImageData(data,0,0);
   const parts=armor.visual_parts||{},dir=Number(id.split(':').at(-1));

   {
     const front=[0,1,7].includes(dir),side=[2,6].includes(dir);
     const metalColor=armor.metal_color||null;
     if(['Fluted','Brigandine','Ribbed'].includes(parts.breastplate)&&(front||side))
       drawMetalPart(g,'Breast'+parts.breastplate,a.w*(side?.41:.30),a.h*.29,a.w*(side?.25:.40),a.h*.25,metalColor);
     if(['Rounded','Fluted','Winged'].includes(parts.shoulders))
       drawMetalPart(g,'Shoulder'+parts.shoulders,a.w*(side?.34:.20),a.h*.22,a.w*(side?.36:.60),a.h*.23,metalColor);
     if(['Great Helm','Barbute'].includes(parts.head))
       drawMetalPart(g,'Helmet'+parts.head.replaceAll(' ',''),a.w*.355,a.h*.035,a.w*.29,a.h*.22,metalColor);
     if(parts.cape==='Cape'&&[3,4,5].includes(dir))drawAsset(g,'Cape',a.w*.21,a.h*.29,a.w*.58,a.h*.57);
     if(parts.shoulders==='Mantle')drawAsset(g,'CustomMantle',a.w*.20,a.h*.23,a.w*.60,a.h*.22);
     if(parts.head==='Hood'&&[0,1,7].includes(dir))drawAsset(g,'CustomHood',a.w*.36,a.h*.035,a.w*.28,a.h*.23);
     if(parts.shoulders==='Pauldrons')drawAsset(g,'Pauldrons',a.w*.20,a.h*.23,a.w*.60,a.h*.20);
     if(['Helm','Sallet'].includes(parts.head)&&[0,1,7].includes(dir))drawAsset(g,parts.head,a.w*.36,a.h*.04,a.w*.28,a.h*.21);
     if(['Visor','Slit','Grille'].includes(parts.faceplate)&&front)
       drawMetalPart(g,'Face'+parts.faceplate,a.w*.39,a.h*.095,a.w*.22,a.h*.135,metalColor);
   }
   if(!['Crescent','Wolf','Tower','Flame'].includes(armor.heraldry)&&armor.heraldry&&armor.heraldry!=='None'&&[0,1,7].includes(Number(id.split(':').at(-1)))){
     g.fillStyle=armor.trim_color||palette[1];const x=a.w/2,y=a.h*.32;
     if(armor.heraldry==='Cross'){g.fillRect(x-1,y-4,2,8);g.fillRect(x-4,y-1,8,2)}
     else if(armor.heraldry==='Diamond'){g.beginPath();g.moveTo(x,y-4);g.lineTo(x+4,y);g.lineTo(x,y+4);g.lineTo(x-4,y);g.fill()}
     else if(armor.heraldry==='Raven'){g.fillRect(x-4,y-2,8,2);g.fillRect(x-1,y,2,4)}
     else {g.fillRect(x-2,y-2,4,4);g.fillRect(x-4,y-1,8,2);g.fillRect(x-1,y-4,2,8)}
   }
   if(['Crescent','Wolf','Tower','Flame'].includes(armor.heraldry)&&[0,1,7].includes(dir))
     drawAsset(g,'Custom'+armor.heraldry,a.w*.40,a.h*.34,a.w*.20,a.h*.17);
   const result={img:b,x:0,y:0,w:b.width,h:b.height};if(cache.size>=96)cache.clear();cache.set(key,result);return result;
 }
 function weaponAsset(id,gear){
   const a=asset(id);if(!a)return null;
   const affinity={Flame:'#c47c4d',Frost:'#a9d8e5',Storm:'#a8a0e4',Venom:'#85bb7d',Radiance:'#e4cf8a',Void:'#8e76a9'}[gear.affinity];
   const tint=gear.metal_color||affinity||(gear.material==='Obsidian'?'#54445f':gear.material==='Silver'?'#d0d6dc':gear.material==='Steel'?'#b8bfc9':null);
   const decorated=gear.trim&&gear.trim!=='Bronze'||gear.grip==='Cloth'||['Ring','Wing','None'].includes(gear.guard)||gear.blade_style&&gear.blade_style!=='Original'||gear.pommel_style&&gear.pommel_style!=='Original'||gear.palette&&gear.palette!=='Ash';
   if(!tint&&gear.finish!=='Polished'&&!decorated)return a;
   const key='weapon:'+id+':'+JSON.stringify([tint,gear.finish,gear.trim,gear.grip,gear.guard,gear.palette,gear.cloth_color,gear.trim_color,gear.blade_style,gear.pommel_style]);if(cache.has(key))return cache.get(key);
   const canvas=document.createElement('canvas');canvas.width=a.w;canvas.height=a.h;
   const g=canvas.getContext('2d',{willReadFrequently:true});g.drawImage(a.img,a.x,a.y,a.w,a.h,0,0,a.w,a.h);
   const data=g.getImageData(0,0,a.w,a.h),pixels=data.data,rgb=color(tint||'#b9bfc4');
   for(let i=0;i<pixels.length;i+=4){if(!pixels[i+3])continue;let max=Math.max(pixels[i],pixels[i+1],pixels[i+2]),min=Math.min(pixels[i],pixels[i+1],pixels[i+2]);if(max-min<30&&max>48){let lum=(pixels[i]+pixels[i+1]+pixels[i+2])/3/160*(gear.finish==='Polished'?1.15:1);for(let c=0;c<3;c++)pixels[i+c]=Math.min(255,rgb[c]*lum)}}
   const poseFamily=id.split(':')[0],frame=Number(id.split(':').at(-1));
   const poseData={
     SwordPose:[[133,164,177,38,111,226],[118,108,188,8,79,164],[113,151,15,115,171,170],[135,165,185,48,111,226]],
     DaggerPose:[[105,158,68,86,129,216],[93,102,140,38,60,148],[73,151,6,109,null,null],[105,158,68,86,129,216]],
     GreatswordPose:[[127,181,7,80,null,null],[104,124,150,34,null,null],[145,169,6,63,null,null],[126,166,22,49,null,null]]
   }[poseFamily]?.[frame];
   const swordPose=poseData?[poseData[0],poseData[1],Math.atan2(poseData[2]-poseData[0],poseData[1]-poseData[3])]:null;
   const grip=color(gear.cloth_color||(PALETTES[gear.palette]||PALETTES.Ash)[0]);
   const trim=color(gear.trim_color||(gear.trim==='Gold'?'#d5ae59':gear.trim==='Silver'?'#c8ced5':'#9e8054'));
   for(let y=0;y<a.h;y++)for(let x=0;x<a.w;x++){
     const i=(y*a.w+x)*4;if(!pixels[i+3])continue;
     const brown=pixels[i]>pixels[i+1]*1.17&&pixels[i+1]>pixels[i+2]*1.08;
     if(brown&&gear.grip==='Cloth'){const lum=(pixels[i]+pixels[i+1]+pixels[i+2])/3/100;for(let c=0;c<3;c++)pixels[i+c]=Math.min(255,grip[c]*lum)}
     if(swordPose&&gear.trim&&gear.trim!=='Bronze'){
       const [cx,cy,angle]=swordPose,dx=x-cx,dy=y-cy,u=dx*Math.cos(angle)+dy*Math.sin(angle),v=-dx*Math.sin(angle)+dy*Math.cos(angle);
       if(Math.abs(u)<28&&Math.abs(v)<3.5&&Math.abs(u)>5){const lum=(pixels[i]+pixels[i+1]+pixels[i+2])/3/150;for(let c=0;c<3;c++)pixels[i+c]=Math.min(255,trim[c]*lum)}
     }
     if(['Sword','ArmingSword','Dagger','Greatsword'].includes(id)&&y>=36&&y<=44&&Math.abs(x-a.w/2)>5&&gear.trim!=='Bronze'){
       const lum=(pixels[i]+pixels[i+1]+pixels[i+2])/3/150;for(let c=0;c<3;c++)pixels[i+c]=Math.min(255,trim[c]*lum);
     }
   }
   g.putImageData(data,0,0);
   const swordIcon=['Sword','ArmingSword','Dagger','Greatsword'].includes(id);
   const metalColor=gear.metal_color||affinity||null;
   const trimColor=gear.trim_color||(gear.trim==='Gold'?'#d5ae59':gear.trim==='Silver'?'#c8ced5':null);
   if(swordIcon){
     const cx=a.w/2,guardY=41;
     if(['Broad','Tapered','Flamberge','Curved'].includes(gear.blade_style)){
       g.clearRect(0,45,a.w,a.h-45);
       const bw=id==='Greatsword'?56:34;
       g.save();g.translate(cx,guardY+3);g.rotate(Math.PI);
       drawMetalPart(g,'Blade'+gear.blade_style,-bw/2,-(a.h-guardY-5),bw,a.h-guardY-5,metalColor);g.restore();
     }
     if(['Ring','Wing','None'].includes(gear.guard)){
       g.clearRect(0,37,cx-5,8);g.clearRect(cx+5,37,cx-5,8);
       if(gear.guard!=='None')drawMetalPart(g,'Custom'+gear.guard+'Guard',cx-a.w*.24,30,a.w*.48,20,trimColor);
     }
     if(['Wheel','Faceted','Stopper','None'].includes(gear.pommel_style)){
       g.clearRect(cx-13,0,26,14);
       if(gear.pommel_style!=='None')drawMetalPart(g,'Pommel'+gear.pommel_style,cx-9,0,18,18,trimColor);
     }
   }
   if(swordPose){
     const [cx,cy,angle]=swordPose,tip=poseData.slice(2,4),pommel=poseData.slice(4,6);
     const bladeWidth=poseFamily==='GreatswordPose'?65:poseFamily==='DaggerPose'?24:36;
     const guardWidth=poseFamily==='GreatswordPose'?80:poseFamily==='DaggerPose'?42:54;
     if(['Broad','Tapered','Flamberge','Curved'].includes(gear.blade_style)){
       const dx=tip[0]-cx,dy=tip[1]-cy,length=Math.hypot(dx,dy),rotation=Math.atan2(dx,-dy);
       if(poseFamily==='GreatswordPose'){
         const outline=[
           [[0,65],[35,69],[156,154],[150,177],[97,190],[0,118]],
           [[90,28],[171,28],[145,135],[64,111]],
           [[0,48],[120,88],[142,140],[127,173],[0,146]],
           [[15,40],[45,40],[159,136],[164,157],[97,184],[15,97]]
         ][frame];
         g.save();g.globalCompositeOperation='destination-out';g.beginPath();
         outline.forEach(([x,y],index)=>index?g.lineTo(x,y):g.moveTo(x,y));g.closePath();g.fill();g.restore();
       }
       g.save();g.translate(cx,cy);g.rotate(rotation);g.clearRect(-bladeWidth/2-5,-length-10,bladeWidth+10,length+2);
       drawMetalPart(g,'Blade'+gear.blade_style,-bladeWidth/2,-length,bladeWidth,length-3,metalColor);g.restore();
     }
     if(['Ring','Wing','None'].includes(gear.guard)){
       g.save();g.translate(cx,cy);g.rotate(angle);g.clearRect(-guardWidth/2-5,-7,guardWidth/2,14);g.clearRect(5,-7,guardWidth/2,14);
       if(gear.guard!=='None')drawMetalPart(g,'Custom'+gear.guard+'Guard',-guardWidth/2,-guardWidth*.24,guardWidth,guardWidth*.48,trimColor);g.restore();
     }
     if(pommel[0]!==null&&['Wheel','Faceted','Stopper','None'].includes(gear.pommel_style)){
       g.clearRect(pommel[0]-7,pommel[1]-7,14,14);
       if(gear.pommel_style!=='None')drawMetalPart(g,'Pommel'+gear.pommel_style,pommel[0]-9,pommel[1]-9,18,18,trimColor);
     }
   }
   const result={img:canvas,x:0,y:0,w:a.w,h:a.h};if(cache.size>=96)cache.clear();cache.set(key,result);return result;
 }
 function drawWeapon(g,id,gear,x,y,w,h){const a=weaponAsset(id,gear);if(a)g.drawImage(a.img,a.x,a.y,a.w,a.h,x,y,w,h)}
 const backdrop=document.createElement('canvas');backdrop.width=320;backdrop.height=180;
 const bg=backdrop.getContext('2d'),plane=bg.createImageData(320,180);
 let worldKey='',worldProps=[];
 const wrap=n=>((n%64)+64)%64;
 const angle=(x)=>Math.atan2(Math.sin(x),Math.cos(x));
 function makeProps(state){
   let key=state.seed+':'+state.hub+':'+state.safe+':'+state.floor+':'+state.cleared+':'+state.theme;if(key===worldKey)return worldProps;worldKey=key;worldProps=[];
   if(state.hub){
     for(const station of state.stations||[])worldProps.push({...station,station:station.id});
     if((state.stations||[]).some(s=>s.id==='blacksmith'))worldProps.push({kind:'Forge',x:4.6,y:7.5,size:.85});
     for(const [x,y] of [[8,8],[8,11],[16,8],[16,11]])worldProps.push({kind:'Brazier',x,y,size:.85});
     for(const gate of state.gateways||[])worldProps.push({...gate,kind:gate.available?'ArcaneDoorOpen':'ArcaneDoorClosed',size:2.1,title:gate.theme+' · '+(gate.layout||'Dungeon')+(gate.encounter?' · '+gate.encounter:'')+(gate.available?' · OPEN':' · CLEARED'),gate:true});
     return worldProps;
   }
   if(state.descent)worldProps.push({...state.descent,kind:state.descent.final?(state.descent.available?'ArcaneDoorOpen':'ArcaneDoorClosed'):(state.descent.available?'DescentOpen':'DescentSealed'),size:state.descent.final?1.5:1.05,descent:true,title:state.descent.title+(state.descent.available?' · OPEN':' · SEALED')});
   const boss=state.enemies.find(e=>e.boss);
   if(boss&&['Dragon','Lich'].includes(boss.kind)){
     const decor=boss.kind==='Dragon'?['GoldMound','SmallHoard','RichChest','AbandonedGear','RelicPedestal','Vessels']:['Throne','GuardianStatue','Reliquary','GrimoireStand'];
     for(let i=0;i<decor.length;i++){
       const x=boss.x+Math.cos(i*1.12)*2.4,y=boss.y+Math.sin(i*1.12)*2.4;
       if(state.map[Math.floor(y)]?.[Math.floor(x)]==='.')worldProps.push({kind:decor[i],x,y,size:decor[i]==='Throne'?1.65:.85});
     }
   }
   const entranceProps={
     'Crypt of Embers':['Brazier','Barrels'],
     'Glacial Catacombs':['CrystalArchive','OrbPedestal'],
     'Scholastic Undercroft':['Bookcase','PotionCabinet'],
     'Serpent Cistern':['SerpentStatue','CisternFountain'],
     'Veiled Archive':['Orrery','CrystalArchive'],
     'Silver Ossuary':['Altar','Torch'],
     'Obsidian Halls':['Brazier','OrbPedestal']
   };
   const entrance=entranceProps[state.theme]||entranceProps['Crypt of Embers'];
   for(let i=0;i<2;i++){const x=5.5,y=i?4.8:1.35;if(state.map[Math.floor(y)]?.[Math.floor(x)]==='.')worldProps.push({kind:entrance[i],x,y,size:1.05})}
   // Deterministically decorate some walkable cells adjacent to a wall.
   for(let y=1;y<state.map.length-1;y++)for(let x=1;x<state.map[y].length-1;x++){
     if(state.map[y][x]!=='.'||(x<5&&y<4))continue;
     let hash=(Math.imul(x+state.seed,2654435761)^Math.imul(y,2246822519))>>>0;
     if(hash%6!==0)continue;
     const wall=[[1,0],[-1,0],[0,1],[0,-1]].find(([dx,dy])=>state.map[y+dy]?.[x+dx]==='#');
     if(wall){
       const region=regionFor(state),kind=region.decor[(hash>>>8)%region.decor.length];
       const tall=['Bookcase','PotionCabinet','SerpentStatue','ArcaneDoor','CrystalArchive'].includes(kind);
       worldProps.push({kind,x:x+.5+wall[0]*.38,y:y+.5+wall[1]*.38,size:tall?.85:kind.includes('Torch')?.48:.65,wall:true});
     }
   }
   return worldProps;
 }
 function floorAndCeiling(g,p,a,region,W,H,pitMap=null){
   if(!texPixels){g.fillStyle='#25212a';g.fillRect(0,0,W,H/2);g.fillStyle='#39302b';g.fillRect(0,H/2,W,H/2);return}
   const w=320,h=180,out=plane.data,fx=Math.cos(a),fy=Math.sin(a),rx=-fy,ry=fx,k=Math.tan(.525);
   const floorTile=region.floor,ceilTile=region.ceil;
   for(let y=region.wall===16?h/2:0;y<h;y++){
     const lower=y>=h/2,dist=(w*.5/k)*(lower?.5:(region.height||1)-.5)/Math.max(1,Math.abs(y+.5-h/2));
     let wx=p.x+dist*(fx-rx*k),wy=p.y+dist*(fy-ry*k),dx=dist*rx*k*2/w,dy=dist*ry*k*2/w;
     const tile=lower?floorTile:ceilTile;
     const shade=Math.max(.12,Math.min(lower?.9:.65,1/(1+dist*.17)*(lower?1.05:.75)));
     for(let x=0;x<w;x++){
       const cell=lower&&region.wall===16&&Math.abs(wy-9.5)>1.6?2:tile,ox=cell%4*64,oy=Math.floor(cell/4)*64;
       const sx=wrap(Math.floor(wx*64)),sy=wrap(Math.floor(wy*64)),src=((oy+sy)*256+ox+sx)*4,i=(y*w+x)*4;
       if(lower&&pitMap?.[Math.floor(wy)]?.[Math.floor(wx)]==='O'){
         const gx=Math.floor(wx),gy=Math.floor(wy),fx=wx-gx,fy=wy-gy;
         const rim=(fx<.16&&pitMap[gy]?.[gx-1]==='.')||(fx>.84&&pitMap[gy]?.[gx+1]==='.')||(fy<.16&&pitMap[gy-1]?.[gx]==='.')||(fy>.84&&pitMap[gy+1]?.[gx]==='.');
         out[i]=rim?110*shade+20:7;out[i+1]=rim?76*shade+12:5;out[i+2]=rim?52*shade+8:12;
       }else{out[i]=texPixels[src]*shade;out[i+1]=texPixels[src+1]*shade;out[i+2]=texPixels[src+2]*shade}
       out[i+3]=255;wx+=dx;wy+=dy;
     }
   }
   bg.putImageData(plane,0,0);g.drawImage(backdrop,0,0,W,H);
 }
 function drawNightSky(g,a,W,H){
   const sky=asset('SanctuarySky');
   if(!sky){g.fillStyle='#11162e';g.fillRect(0,0,W,H/2);return}
   const field=sky.w*1.05/(Math.PI*2),start=((a/(Math.PI*2)*sky.w-field/2)%sky.w+sky.w)%sky.w;
   const first=Math.min(field,sky.w-start),screen=W*first/field;
   g.drawImage(sky.img,sky.x+start,sky.y,first,sky.h,0,0,screen,H/2);
   if(first<field)g.drawImage(sky.img,sky.x,sky.y,field-first,sky.h,screen,0,W-screen,H/2);
 }
 function draw(g,state,a,elapsed,flashType,inputMode="keyboard",externalHud=false){
   const W=g.canvas.width,H=g.canvas.height,p=state.me,fx=Math.cos(a),fy=Math.sin(a),rx=-fy,ry=fx,scale=(W/2)/Math.tan(.525),z=new Float32Array(W);
   const region=regionFor(state);g.imageSmoothingEnabled=false;floorAndCeiling(g,p,a,region,W,H,state.layout==='Pit'?state.map:null);
   if(state.hub)drawNightSky(g,a,W,H);
   const tex=images.textures,wallTile=region.wall;
   const props=makeProps(state);
   for(let x=0;x<W;x+=2){
     const camera=(x+.5-W/2)/scale,dx=fx+rx*camera,dy=fy+ry*camera;
     let mx=Math.floor(p.x),my=Math.floor(p.y),sx=dx<0?-1:1,sy=dy<0?-1:1;
     const tx=Math.abs(1/(dx||1e-9)),ty=Math.abs(1/(dy||1e-9));
     let nx=(dx<0?p.x-mx:mx+1-p.x)*tx,ny=(dy<0?p.y-my:my+1-p.y)*ty,d=0,side=0;
     for(let k=0;k<state.map.length+state.map[0].length;k++){if(nx<ny){d=nx;nx+=tx;mx+=sx;side=0}else{d=ny;ny+=ty;my+=sy;side=1}if(!['.','O'].includes(state.map[my]?.[mx]))break}
     d=Math.max(.05,d);z[x]=z[x+1]=d;
     let h=scale*(region.height||1)/d,top=H/2-scale*((region.height||1)-.5)/d,hit=side===0?p.y+dy*d:p.x+dx*d,u=wrap(Math.floor(hit*64));
     const tile=state.hub&&(mx===0||mx===24||my===0||my===18)&&((side===0?my:mx)%3===1)?19:wallTile;
     if(tex?.naturalWidth)g.drawImage(tex,tile%4*64+u,Math.floor(tile/4)*64,1,64,x,top,2,h);
     else {g.fillStyle='#706149';g.fillRect(x,top,2,h)}
     let shade=Math.max(.1,1/(1+d*.15));if(side)shade*=.82;
     g.fillStyle='rgba(8,7,12,'+(1-shade)+')';g.fillRect(x,top,2,h);
   }
   // Cheap screen-space torch bloom, clipped by wall depth, at low opacity.
   for(const torch of props.filter(e=>['Torch','SerpentTorch','Forge','Altar','Cauldron','OrbPedestal','ArcaneDoorOpen','Brazier'].includes(e.kind))){
     const d=(torch.x-p.x)*fx+(torch.y-p.y)*fy,side=(torch.x-p.x)*rx+(torch.y-p.y)*ry;
     if(d<.25||d>8)continue;const x=W/2+side/d*scale;
     if(x<0||x>=W||d>z[Math.floor(x)]+.12)continue;
     const y=H/2-scale*.13/d,rad=Math.min(100,scale*.45/d);
     const glow=g.createRadialGradient(x,y,0,x,y,rad);
     glow.addColorStop(0,torch.kind==='Altar'?'rgba(70,185,220,.17)':region.glow);
     glow.addColorStop(1,'rgba(0,0,0,0)');g.fillStyle=glow;g.fillRect(x-rad,y-rad,2*rad,2*rad);
   }
   const things=[
      ...state.enemies.map(e=>({...e,type:'enemy',size:e.kind==='Dragon'?2.25:e.kind==='Hydra'?2.3:e.kind==='Manticore'?1.9:e.kind==='Lich'?1.6:e.kind==='Hydra Head'?.75:e.kind==='Phylactery'?.72:e.kind==='Warden'?1.05:e.kind==='Mimic'?.62:.84})),
      ...state.others.filter(e=>e.hp>0).map(e=>({...e,kind:'ally',type:'ally',size:.85})),
      ...(state.chests||[]).filter(e=>e.state!=='revealed').map(e=>({...e,kind:e.state==='defeated'?'Mimic:7':e.state==='opened'?'OpenChest':'Mimic:0',type:'prop',size:.42})),
      ...(state.traps||[]).filter(t=>t.state==='armed').map(t=>({...t,kind:'icon:'+t.rune,type:'trap',size:.30})),
      ...(state.hazards||[]).map(e=>({...e,kind:'RuneBurst',type:'trap',size:.8})),
      ...(state.boss_markers||[]).map(e=>({...e,type:'prop'})),
      ...props.map(e=>({...e,type:'prop'}))
   ].map(e=>({...e,depth:(e.x-p.x)*fx+(e.y-p.y)*fy,lateral:(e.x-p.x)*rx+(e.y-p.y)*ry})).sort((a,b)=>b.depth-a.depth);
   for(const e of things){
     if(e.depth<=.09||Math.abs(e.lateral/e.depth)>1.5)continue;
     let sprite,motion=e.animation||'idle',progress=Math.max(0,Math.min(1,(p.seen-(e.animation_at||p.seen))/Math.max(.01,(e.animation_until||p.seen)-(e.animation_at||p.seen))));
     if(e.type==='enemy'&&e.windup)motion='windup';
     if(e.type==='prop'||e.type==='trap')sprite=asset(e.kind);
     else if(e.kind==='Phylactery')sprite=asset(e.hp/e.maxhp>.5?'IntactGem':'CrackedGem');
     else if(e.kind==='Hydra Head'){
       const side=e.head%3===0?'Left':e.head%3===1?'Center':'Right';
       sprite=asset('Hydra'+side+(motion==='strike'?'Breath':'Head'));
     }else if(e.kind==='Hydra')sprite=asset('HydraBody');
     else if(e.boss){
       const toward=Math.atan2(p.y-e.y,p.x-e.x),dir=((Math.round(angle(e.a-toward)/(Math.PI/2))%4)+4)%4;
       let pose=motion==='windup'?5:motion==='strike'?6:dir;
       if(e.kind==='Dragon'){
         if(motion==='windup')pose=6;else if(motion==='strike')pose=7;
         sprite=asset(motion==='idle'||motion==='walk'?'Dragon'+e.element:'Dragon:pose:'+pose)||asset('Dragon:pose:'+dir);
       }else if(e.kind==='Manticore'){
         const attack=e.attack_name||'Ready';
         const name=motion==='windup'?(attack==='Flyby'?'LiftOff':attack==='Stinger'?'StingerWindup':'Ready'):motion==='strike'?(attack==='Stinger'?'StingerStrike':attack):motion==='recovery'&&attack==='Flyby'?'Brake':null;
         sprite=(name&&asset('ManticoreAttack:'+name))||asset('Manticore:pose:'+pose);
       }else sprite=asset(e.kind+':pose:'+pose);
     }
     else if(e.kind==='Mimic')sprite=asset('Mimic:'+(e.reveal_until>p.seen?3:motion==='strike'?6:motion==='windup'?5:4));
     else{
       const toward=Math.atan2(p.y-e.y,p.x-e.x),dir=((Math.round(angle(e.a-toward)/(Math.PI/4))%8)+8)%8;
       sprite=e.kind==='ally'?heroSprite(e.ancestry,e.armor,dir,e.attacking?4:e.moving?1+Math.floor(p.seen*6)%2:0,e.weapon):asset(e.kind+':'+dir)||asset(e.kind+':cardinal:'+(Math.round(dir/2)%4));
       if(e.kind==='Skeleton'){
         let pose='Ready';
         if(motion==='walk')pose='Walk'+(1+Math.floor(Math.max(0,p.seen-e.animation_at)*8)%4);
         if(motion==='windup')pose=progress<.4?'Draw':'Raised';
         if(motion==='strike')pose=progress<.5?'Impact':'Follow';
         if(motion==='recovery')pose=progress<.55?'Recover':'Ready';
         sprite=asset('Ossuary:'+pose+':'+dir)||sprite;
       }
     }
     if((e.type==='enemy'&&e.kind!=='Skeleton'&&e.kind!=='Phylactery')||e.kind==='BlacksmithNPC'){
       const dir=(Math.round(angle((e.a||0)-Math.atan2(p.y-e.y,p.x-e.x))/(Math.PI/4))+8)%8;
       const pose=e.kind==='BlacksmithNPC'?[0,3,4,5][Math.floor(p.seen*2)%4]:motion==='windup'?3:motion==='strike'?4:motion==='recovery'?5:motion==='walk'?1+Math.floor(p.seen*6)%2:0;
       const figure=asset('Figure '+e.kind+':'+pose+':'+dir);
       if(figure)sprite=e.kind==='Dragon'?dragonTint(figure,e.element,pose,dir):figure;
     }
     if(!sprite)continue;
     const swing=e.type==='enemy'?(motion==='strike'?Math.sin(progress*Math.PI)*.20+.12:motion==='windup'?-.10*Math.sin(progress*Math.PI*.5):0):0;
     const bob=e.type==='enemy'&&motion==='walk'?Math.sin(p.seen*15)*.035:0;
     const h=Math.min(H*3,scale*e.size/e.depth)*(1+swing+bob),w=h*sprite.w/sprite.h,center=W/2+e.lateral/e.depth*scale+(motion==='windup'?-h*.07:motion==='strike'?h*.11:0);
     const left=center-w/2,base=H/2+scale*.5/e.depth-(e.kind.includes('Torch')?h*.75:e.kind==='Hydra Head'?scale*.7/e.depth:0),top=base-h;

     for(let x=Math.max(0,Math.ceil(left/2)*2);x<Math.min(W,left+w);x+=2){
       if(e.depth>=z[x])continue;
       const u=Math.max(0,Math.min(sprite.w-1,Math.floor((x-left)/w*sprite.w)));
       if(e.type==='trap'){
         g.save();g.globalAlpha=.86;g.drawImage(sprite.img,sprite.x+u,sprite.y,Math.min(sprite.w-u,Math.max(1,2/w*sprite.w)),sprite.h,x,base-h*.32,2,h*.32);g.restore()
       }else g.drawImage(sprite.img,sprite.x+u,sprite.y,Math.min(sprite.w-u,Math.max(1,2/w*sprite.w)),sprite.h,x,top,2,h);
     }
     const cx=Math.floor(center);if(e.type==='enemy'&&cx>=0&&cx<W&&e.depth<z[cx]){
       const barTop=Math.max(24,top-8);g.fillStyle='#281c20';g.fillRect(cx-17,barTop,34,4);
       g.fillStyle=e.windup?'#e9b651':'#b34b44';g.fillRect(cx-17,barTop,34*Math.max(0,e.hp/e.maxhp),4);
       if(e.windup){g.fillStyle='#f6ce7c';g.fillText('!',cx-3,barTop-3)}
       if(e.boss||e.kind==='Phylactery'||e.kind==='Hydra Head'){
         g.save();g.textAlign='center';g.font='11px Georgia';g.fillStyle='#f0d2a2';
         g.fillText((e.element?e.element+' ':'')+(e.kind==='Hydra Head'?'Head '+(e.head+1):e.kind)+(e.windup&&e.attack_name?' · '+e.attack_name:''),cx,Math.max(12,top-16));g.restore();
       }
       if(motion==='windup'&&e.kind!=='Skeleton'&&e.kind!=='Mimic'){
         g.save();g.strokeStyle='rgba(245,193,100,.55)';g.lineWidth=2;
         g.beginPath();g.arc(cx,top+h*.45,h*.22,Math.PI,Math.PI*(1+Math.max(.12,progress)));g.stroke();g.restore();
       }
       if(motion==='strike'){
         g.save();g.strokeStyle='rgba(233,210,173,.75)';g.lineWidth=2;
         g.beginPath();g.arc(cx,top+h*.53,h*.35,Math.PI*(1.15+progress*.6),Math.PI*(1.75+progress*.6));g.stroke();g.restore();
       }
     }
     if(e.title&&cx>=0&&cx<W&&e.depth<z[cx]&&e.depth<12){
       g.font='11px Georgia';g.textAlign='center';g.fillStyle=e.available?'#f5d388':'#c1b69d';g.fillText(e.title,cx,Math.max(18,top-5));g.textAlign='start';

     }
   }
   const gear=p.weapon, kind=gear.kind==='Scepter'?'Staff':gear.kind;
   const timings={Sword:[190,650],'Short Sword':[140,480],Axe:[340,900],Mace:[270,750],Dagger:[110,380],Bow:[320,900],Staff:[220,650],Gauntlets:[120,420],Greatsword:[480,1200],Warhammer:[500,1350]};
   const [defaultWindup,defaultDuration]=timings[kind]||timings.Sword;
   const windup=(p.animation_windup??defaultWindup/1000)*1000;
   const duration=(p.animation_duration??defaultDuration/1000)*1000;
   const attack=flashType==='attack'&&elapsed<duration,cast=flashType==='spell'&&elapsed<duration;
   const frame=!attack?0:elapsed<windup?1:elapsed<windup+Math.min(140,(duration-windup)/2)?2:3;
   if(p.warding&&!attack&&!cast){
     drawAsset(g,'MagicPose:0',W*.10,H*.15,W*.8,H*.85);
   }else if(p.guard&&!attack&&!cast){
     const height=H*.76;drawAsset(g,'ShieldPose:1',-height*.08,H-height,height*208/240,height);
   }else if(cast){
     const castFrame=elapsed<windup?1:elapsed<windup+110?2:3;
     drawAsset(g,'MagicPose:'+castFrame,W*.13,H*.13,W*.74,H*.87);
   }else if(kind==='Sword'||kind==='Short Sword'){
     const scale=kind==='Short Sword'?.76:1;
     drawWeapon(g,'SwordPose:'+frame,gear,W-W*.52*scale,H-H*.85*scale,W*.52*scale,H*.85*scale);
   }else if(atlas[kind+'Pose:0']){
     const height=H*.94,width=height*208/240;
     drawWeapon(g,kind+'Pose:'+frame,gear,W-width,H-height,width,height);
   }else{
     drawWeapon(g,kind,gear,W*.60,H*.30,W*.40,H*.70);
   }
   if(p.void_until>p.seen){g.fillStyle='rgba(48,15,76,.22)';g.fillRect(0,0,W,H)}
   if(p.venom_until>p.seen){g.strokeStyle='rgba(83,149,67,.55)';g.lineWidth=3;g.strokeRect(4,4,W-8,H-8)}
   if(p.warding){
     g.save();g.strokeStyle='rgba(110,199,245,.65)';g.lineWidth=2;
     g.beginPath();g.arc(W/2,H/2,H*.43,0,Math.PI*2);g.stroke();
     g.strokeStyle='rgba(110,199,245,.24)';g.lineWidth=5;g.strokeRect(3,3,W-6,H-6);g.restore();
   }
   if(!cast&&p.ward_until>p.seen){g.strokeStyle='rgba(216,189,100,.35)';g.lineWidth=3;g.strokeRect(4,4,W-8,H-8)}
   g.fillStyle='#e8d8b0';g.fillRect(W/2-5,H/2,10,1);g.fillRect(W/2,H/2-5,1,11);
   if(!externalHud)hud(g,state,inputMode);
   const boss=state.enemies.find(e=>e.boss);
   if(boss){
     const heads=state.enemies.filter(e=>e.kind==='Hydra Head').length;
     const protectedBy=boss.kind==='Hydra'&&heads?heads+' heads remaining':boss.kind==='Lich'&&state.enemies.some(e=>e.kind==='Phylactery')?'Phylactery intact':'';
     g.save();g.fillStyle='#211a1d';g.fillRect(W*.27,34,W*.46,13);
     g.fillStyle='#a24d42';g.fillRect(W*.27+2,36,(W*.46-4)*Math.max(0,boss.hp/boss.maxhp),9);
     g.strokeStyle='#ba995a';g.strokeRect(W*.27,34,W*.46,13);
     g.font='12px Georgia';g.textAlign='center';g.fillStyle='#f8ddb0';
     g.fillText((boss.element?boss.element+' ':'')+boss.kind+(protectedBy?' · '+protectedBy:''),W/2,31);g.restore();
   }
   const gate=props.filter(e=>(e.gate&&e.available||e.descent&&e.available)&&Math.hypot(e.x-p.x,e.y-p.y)<2.2&&Math.abs(angle(Math.atan2(e.y-p.y,e.x-p.x)-a))<.9).sort((u,v)=>Math.hypot(u.x-p.x,u.y-p.y)-Math.hypot(v.x-p.x,v.y-p.y))[0];
   const station=props.filter(e=>e.station&&Math.hypot(e.x-p.x,e.y-p.y)<2.2&&Math.abs(angle(Math.atan2(e.y-p.y,e.x-p.x)-a))<.95).sort((a,b)=>Math.hypot(a.x-p.x,a.y-p.y)-Math.hypot(b.x-p.x,b.y-p.y))[0];
   if(station&&(!gate||Math.hypot(station.x-p.x,station.y-p.y)<Math.hypot(gate.x-p.x,gate.y-p.y))){g.font='13px Georgia';g.textAlign='center';g.fillStyle='#a9dce5';g.fillText((inputMode==='controller'?'↑':'G')+' · '+station.title,W/2,H*.72);g.textAlign='start'}
   if(gate&&(!station||Math.hypot(gate.x-p.x,gate.y-p.y)<=Math.hypot(station.x-p.x,station.y-p.y))){g.font='13px Georgia';g.textAlign='center';g.fillStyle='#f2d094';g.fillText((inputMode==='controller'?'↑':'G')+' · '+(gate.descent?gate.title:'Enter '+gate.theme+' · '+(gate.layout||'Dungeon')),W/2,H*.72);g.textAlign='start'}
   const target=(state.chests||[]).find(ch=>ch.state==='closed'&&Math.hypot(ch.x-p.x,ch.y-p.y)<2&&Math.abs(angle(Math.atan2(ch.y-p.y,ch.x-p.x)-a))<.65);
   const rune=(state.traps||[]).find(t=>t.state==='armed'&&Math.hypot(t.x-p.x,t.y-p.y)<5&&Math.abs(angle(Math.atan2(t.y-p.y,t.x-p.x)-a))<.65);
   if(rune){g.font='12px Georgia';g.textAlign='center';g.fillStyle='#c3a9f5';g.fillText(inputMode==='controller'?'Rune hazard · ↑ disarm/dispel · LS throw pebble':'Rune hazard · G disarm/dispel · X throw pebble',W/2,H*.67);g.textAlign='start'}
   if(target){g.font='12px Georgia';g.textAlign='center';g.fillStyle='#e9d7aa';g.fillText((inputMode==='controller'?'↑':'G')+' · Open chest',W/2,H*.72);g.textAlign='start'}
 
 }
 function hud(g,state,inputMode){
   const W=g.canvas.width,H=g.canvas.height,p=state.me;
   const meters=[['HP',p.hp/p.maxhp,'#a53936'],['MP',p.mana/p.maxmana,'#315da6'],['ST',p.stamina/100,'#68934c']];
   g.font='10px Georgia';for(let i=0;i<3;i++){const [label,fraction,col]=meters[i],y=H-44+i*13;g.fillStyle='#1c171a';g.fillRect(8,y,126,11);g.strokeStyle='#ac864d';g.strokeRect(8,y,126,11);g.fillStyle=col;g.fillRect(10,y+2,122*Math.max(0,Math.min(1,fraction)),7);g.fillStyle='#f6e4bf';g.fillText(label,14,y+9)}
   if(p.backup_weapon){
     const icon=kind=>kind==='Short Sword'?'ArmingSword':kind==='Scepter'?'Staff':kind;
     const x=W-139,y=H-42;
     g.fillStyle='#211c20';g.fillRect(x,y,131,36);g.strokeStyle='#927447';g.strokeRect(x,y,131,36);
     drawAsset(g,icon(p.weapon.kind),x+3,y+3,26,30);drawAsset(g,icon(p.backup_weapon.kind),x+102,y+4,24,28);
     g.fillStyle='#f4ddb2';g.font='10px Georgia';g.fillText(p.weapon.kind,x+32,y+13,68);
     g.fillStyle='#b6a990';g.fillText((inputMode==='controller'?'Y':'B')+' ⇄ '+p.backup_weapon.kind,x+32,y+26,68);
   }
   const slots=[...['1','2','3'].map(n=>({key:n,icon:p.grimoire[n]?.runes[0],active:p.grimoire[n]?.runes.join(',')===p.runes.join(',')&&p.grimoire[n]?.form===p.spell_form&&p.grimoire[n]?.modifier===p.spell_modifier&&JSON.stringify(p.grimoire[n]?.links||[])===JSON.stringify(p.spell_links||[])})),{key:inputMode==='controller'?'↓':'H',icon:'Potion',count:p.potions},{key:inputMode==='controller'?'X':'J',icon:'GreaterPotion',count:p.greater_potions}];
   const start=W/2-80;slots.forEach((slot,i)=>{let x=start+i*32,y=H-35;g.fillStyle='#211c20';g.fillRect(x,y,31,31);g.strokeStyle=slot.active?'#f3cd76':'#927447';g.strokeRect(x+.5,y+.5,30,30);if(slot.icon)drawAsset(g,'icon:'+slot.icon,x+2,y+2,27,27);g.fillStyle='#f4ddb2';g.fillText(slot.key,x+3,y+11);if(slot.count!==undefined)g.fillText(String(slot.count),x+19,y+28)});
 }
 function previewEquipment(g,gear,slot,ancestry,dir=0){
   const W=g.canvas.width,H=g.canvas.height;
   if(slot==='armor'){
     const paloma=ancestry?.split(' / ')[0]==='Paloma';
     const id=(paloma?(gear.style==='Cloth'?'PalomaCloth':'PalomaPlate'):gear.style==='Royal Plate'?'RoyalPlate':gear.style==='Cloth'?'adventurer':'ally')+':'+dir;
     const a=heroSprite(ancestry,gear,dir);if(a)g.drawImage(a.img,a.x,a.y,a.w,a.h,0,0,W,H);
   }else{
     const id=gear.kind==='Short Sword'?'ArmingSword':gear.kind==='Scepter'?'Staff':gear.kind;
     const a=weaponAsset(id,gear);if(a)g.drawImage(a.img,a.x,a.y,a.w,a.h,0,0,W,H);
   }
 }
 window.AetherRenderer={heroSprite,draw,drawAsset,loaded,makeProps,previewEquipment};
})();
