const $=id=>document.getElementById(id), c=$('view'),ctx=c.getContext('2d');let token=localStorage.aetherToken||'',state=null,a=0,busy=false,keys={},pending=[],mouseHeld=false,errorUntil=0;const W=c.width,H=c.height,FOV=1.05;
async function api(action,extra={}){let res=await fetch('/api',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({action,token,room:$('room').value,...extra})});let j=await res.json();if(j.error)throw Error(j.error);return j}
$('enter').onclick=async()=>{try{let j=await api('join',{name:$('name').value,cls:$('cls').value});token=j.token;localStorage.aetherToken=token;$('join').style.display='none';$('game').style.display='block';state=await api('state');a=state.me.a;lastEvent=state.me.event;loadEditor();updateUI();minimap();draw();}catch(e){$('error').textContent=e.message}};
window.addEventListener('keydown',e=>{
 if(e.target.matches('input,select,textarea')&&document.pointerLockElement!==c)return;
 keys[e.code]=true;
 if(!state)return;
 if(['Space','ArrowLeft','ArrowRight'].includes(e.code))e.preventDefault();
 const actions={Space:'attack',KeyF:'spell',KeyQ:'power',KeyE:'secondary_power',KeyR:'dodge',KeyH:'potion',KeyJ:'greater_potion',KeyT:'switch_stance'};
 if(!e.repeat&&actions[e.code])queue(actions[e.code]);
 if(!e.repeat&&['Digit1','Digit2','Digit3'].includes(e.code))queue('select_spell',{slot:e.code.slice(-1)});
});
window.addEventListener('keyup',e=>keys[e.code]=false);
window.addEventListener('blur',()=>{keys={};mouseHeld=false});
c.addEventListener('mousedown',e=>{
 if(e.button!==0)return;
 e.preventDefault();document.activeElement?.blur();
 mouseHeld=true;queue('attack');
 if(document.pointerLockElement!==c)c.requestPointerLock?.();
});
window.addEventListener('mouseup',()=>mouseHeld=false);
document.addEventListener('pointerlockchange',()=>{if(document.pointerLockElement!==c)mouseHeld=false});
document.addEventListener('mousemove',e=>{if(document.pointerLockElement===c)a+=e.movementX*.003});
document.querySelectorAll('[data-act]').forEach(b=>b.onclick=()=>queue(b.dataset.act,{item:selected}));
$('attackButton').onclick=()=>queue('attack');$('castButton').onclick=()=>queue('spell');
setInterval(async()=>{
 if(!state||busy)return;busy=true;
 try{
 a+=((keys.ArrowRight?1:0)-(keys.ArrowLeft?1:0))*.11;
 let f=(keys.KeyW?1:0)-(keys.KeyS?1:0),s=(keys.KeyD?1:0)-(keys.KeyA?1:0);
 const previousSeed=state.seed;state=await api('move',{a,dx:Math.cos(a)*f-Math.sin(a)*s,dy:Math.sin(a)*f+Math.cos(a)*s,guard:!!(keys.ShiftLeft||keys.ShiftRight)});
 if((keys.Space||mouseHeld)&&!state.me.strike&&state.me.last<=state.me.seen&&!pending.some(x=>x.action==='attack'))queue('attack');
 let act=pending.shift();if(act)state=await api(act.action,act.extra);if(state.seed!==previousSeed)a=state.me.a;
 updateUI();minimap();if(performance.now()>errorUntil)$('error').textContent='';
 }catch(e){$('error').textContent=e.message;errorUntil=performance.now()+4500}
 finally{busy=false}
},65);
const classes=['Warrior','Berserker','Paladin','Rogue','Ranger','Wizard','Sorcerer','Warlock','Cleric','Necromancer','Summoner','Druid','Monk','Spellsword'];
let selected=null,flash=0,uiKey='',lastEvent=0,flashType='attack';
function queue(action,extra={}){if(action==='attack'&&pending.some(x=>x.action==='attack'))return;if(pending.length<8)pending.push({action,extra})}
function options(id,values){for(const value of values)$(id).add(new Option(value||'—',value))}
options('cls',classes);options('multiclass',classes);
for(let i=1;i<=3;i++)options('rune'+i,[...(i===1?[]:['']),'Flame','Frost','Storm','Light']);
const cosmetics={trim:['Bronze','Silver','Gold'],palette:['Ash','Crimson','Azure'],heraldry:['None','Sun','Raven'],guard:['Cross','Ring','Wing'],grip:['Leather','Cloth'],finish:['Matte','Polished']};
for(const [key,values] of Object.entries(cosmetics)){let el=document.createElement('select');el.id=key;el.title=key;$('cosmetics').append(el);options(key,values)}
$('reforgeRelic').onclick=()=>queue('reforge',{form:$('relicForm').value});
$('professionSave').onclick=()=>queue('profession',{value:$('profession').value});
$('craft').onclick=()=>queue('craft',{value:$('recipe').value,slot:$('craftSlot').value});
$('workOrder').onclick=()=>queue('order',{value:$('recipe').value,slot:$('craftSlot').value});$('recipe').onchange=previewRecipe;
$('spellSave').onclick=()=>queue('spellbook',{runes:[1,2,3].map(i=>$('rune'+i).value).filter(Boolean),form:$('spellForm').value,modifier:$('spellModifier').value,slot:$('spellSlot').value});
$('stanceSave').onclick=()=>queue('stance',{value:$('stance').value,technique:$('technique').value});
$('multiSave').onclick=()=>queue('multiclass',{value:$('multiclass').value});
$('appearance').onclick=()=>queue('appearance',{slot:$('slot').value,...Object.fromEntries(Object.keys(cosmetics).map(k=>[k,$(k).value]))});
$('listing').onclick=()=>queue('list',{item:selected,price:Number($('price').value)});
const powers={Warrior:'Shield Bash',Berserker:'Blood Fury',Paladin:'Radiant Oath',Rogue:'Shadowstep',Ranger:'Piercing Arrow',Wizard:'Glacial Sigil',Sorcerer:'Wildfire',Warlock:'Life Siphon',Cleric:'Restoration',Necromancer:'Grave Touch',Summoner:'Astral Familiar',Druid:'Thornbind',Monk:'Iron Palm',Spellsword:'Arcane Edge'};
function loadEditor(){let p=state.me;syncRunes();for(let i=1;i<=3;i++)$('rune'+i).value=p.runes[i-1]||'';$('spellForm').value=p.spell_form;$('spellModifier').value=p.spell_modifier;$('stance').value=p.stance;$('technique').value=p.technique;$('profession').value=p.profession;previewSpell()}
function previewSpell(){const runes={Flame:[24,15],Frost:[19,12],Storm:[28,20],Light:[16,10],Void:[31,24],Radiance:[23,16]},forms={Bolt:[1,1,7,1],Cone:[.65,1.25,3.5,3],Nova:[.55,1.5,2.6,5]},mods={None:[1,1],Focus:[1.3,1.3],Lingering:[.85,1.25]};let selected=[1,2,3].map(i=>runes[$('rune'+i).value]).filter(Boolean),[scale,energy,reach,targets]=forms[$('spellForm').value],[strength,extra]=mods[$('spellModifier').value];$('spellPreview').textContent= Math.round(selected.reduce((n,r)=>n+r[0],0)*scale*strength)+' base damage · '+Math.ceil(selected.reduce((n,r)=>n+r[1],0)*energy*extra)+' mana · '+reach+' reach · '+targets+' target(s)'}
for(const id of ['rune1','rune2','rune3','spellForm','spellModifier'])$(id).onchange=previewSpell;
let runeKey='';
function syncRunes(){
 let known=state.me.known_runes, key=known.join(',');
 if(key===runeKey)return;runeKey=key;
 for(let i=1;i<=3;i++){let el=$('rune'+i),old=el.value;el.replaceChildren();options(el.id,[...(i===1?[]:['']),...known]);if(old&&known.includes(old))el.value=old}
 $('knownRunes').textContent='Discovered: '+known.join(', ');previewSpell();
}
function previewRecipe(){
 const p=state?.me,recipe=state?.recipes?.[$('recipe').value];if(!p||!recipe)return;
 let [specialty,ingredients,fallback]=recipe,cost={...ingredients};
 if(p.profession===specialty){let first=Object.keys(cost)[0];cost[first]=Math.max(1,cost[first]-1-Math.floor((p.profession_levels[specialty]||0)/15));fallback=Math.max(1,fallback-1)}
 $('ingredients').textContent=specialty+' · '+Object.entries(cost).map(([k,v])=>v+' '+k).join(', ')+' or '+fallback+' generic materials';
 $('resourceStock').textContent='Stock: '+Object.entries(p.resources).map(([k,v])=>k+' '+v).join(' · ');
}
function itemName(i){return i.material+' '+i.kind+' · EP '+i.ep}
function row(parent,label,fn,button){let div=document.createElement('div');div.className='item';let span=document.createElement('span');span.textContent=label;div.append(span);if(button){let b=document.createElement('button');b.textContent=button;b.onclick=fn;div.append(b)}else div.onclick=fn;parent.append(div);return div}
function updateUI(){
 let p=state.me;
 if(p.event!==lastEvent){lastEvent=p.event;flashType=p.animation;flash=performance.now()}
 syncRunes();previewRecipe();$('grimoire').textContent=Object.entries(p.grimoire).map(([slot,spell])=>slot+' · '+spell.runes.join('+')+' '+spell.form).join(' | ')||'No saved spell slots';$('attackFeedback').textContent=p.attack_feedback||'';
 const cooldown=(at)=>Math.max(0,Math.ceil(at-p.seen));
 $('powerStatus').textContent='Q '+powers[p.cls]+(cooldown(p.power_at)?' ('+cooldown(p.power_at)+'s)':' · Ready')+(p.secondary?' | E '+powers[p.secondary]+(cooldown(p.secondary_at)?' ('+cooldown(p.secondary_at)+'s)':' · Ready'):'')+' | H Potions '+p.potions+' | J Greater '+p.greater_potions;
 $('status').textContent='Floor '+state.floor+' · '+state.theme+' | Wave '+state.wave+' | '+state.status+' | '+state.enemies.length+' remaining | '+(state.others.length+1)+' adventurers';
 $('meters').innerHTML=[['HP',p.hp,p.maxhp,''],['Mana',p.mana,p.maxmana,'mana'],['Stamina',p.stamina,100,'stamina']].map(([n,v,m,cls])=>n+' '+Math.floor(v)+' / '+m+'<div class="meter '+cls+'"><i style="width:'+Math.max(0,Math.min(100,v/m*100))+'%"></i></div>').join('');
 $('notice').textContent=p.notice;
 $('safe').style.display=state.safe?'block':'none';
 $('character').textContent=p.name+' · '+p.ancestry+' · Gen '+p.generation+' · '+p.talent+' · '+p.cls+(p.secondary?' / '+p.secondary:'')+' Lv '+p.level+' · XP '+p.xp+' | Gold '+p.gold+' | Bank '+state.bank+' | Materials '+p.materials+' | '+p.profession+' '+p.skill+' | '+itemName(p.weapon)+' | Armor '+p.armor.material+' | Durability '+p.weapon.durability+' | '+p.runes.join(' + ')+' '+p.spell_form+' / '+p.spell_modifier+' | '+p.stance+' '+p.technique+(p.relic?' | Relic '+(p.relic.awakened?'awakened':'dormant'):'')+(p.ready?' | Ready':'');
 $('relicStatus').textContent=p.relic?itemName(p.relic.item)+' · '+(p.relic.equipped?'Equipped':p.relic.awakened?'Awakened':'Dormant')+' · Worthiness '+p.worthiness+'/5 (level 3 required)':'No ancestral relic yet';
 let key=JSON.stringify([p.lineage,p.items,state.market,state.archive,state.orders,selected,state.capacity,p.profession]);if(key===uiKey)return;uiKey=key;
 $('lineage').replaceChildren();for(const ancestor of [...p.lineage].reverse())row($('lineage'),'Gen '+ancestor.generation+' · '+ancestor.name+' · '+ancestor.ancestry+' · Lv '+ancestor.level+' · Wave '+ancestor.wave,()=>{});
 $('inventory').replaceChildren();if(!p.items.length)$('inventory').textContent='Empty';
 for(const i of p.items){let el=row($('inventory'),itemName(i),()=>{selected=i.id;updateUI()});if(i.id===selected)el.classList.add('selected')}
 $('orders').replaceChildren();for(const order of state.orders){let mine=order.requester===p.public_id;row($('orders'),order.name+' · '+order.recipe+' ('+order.slot+')',()=>queue(mine?'cancel_order':'fulfill_order',{id:order.id}),mine?'Cancel':'Fulfill')}
 $('market').replaceChildren();for(const m of state.market)row($('market'),itemName(m.item)+' · '+m.price+' gold',()=>queue('buy',{item:m.id}),'Buy');
 $('archive').replaceChildren();for(const rec of state.archive){let d=rec.data;row($('archive'),rec.kind+' · '+d.name+' · '+(d.item?itemName(d.item):d.runes?d.runes.join(' + '):'wave '+d.wave),()=>queue('recover',{id:rec.id}),rec.kind==='Echo'&&!d.recovered?'Recover':null)}
}
const cache=new Map();
function sprite(kind,dir=0,frame=0,armor={}){
 let key=JSON.stringify([kind,dir,frame,armor.palette,armor.trim,armor.heraldry]);if(cache.has(key))return cache.get(key);
 let b=document.createElement('canvas');b.width=32;b.height=48;let g=b.getContext('2d');
 function r(x,y,w,h,col){g.fillStyle=col;g.fillRect(x,y,w,h)}
 let enemy=kind!=='ally',bone=kind==='Warden'?'#c2a575':kind==='Stalker'?'#9da987':kind==='Archer'?'#96866d':kind==='Sentinel'?'#6d788e':kind==='Echo'?'#8aa4bb':'#c9c0a5',metal=armor.palette==='Crimson'?'#873e43':armor.palette==='Azure'?'#426b87':'#78838d',trim=armor.trim==='Gold'?'#d5aa58':armor.trim==='Silver'?'#d0d4d8':'#a88150';
 let step=frame?2:0,side=dir===2||dir===6,back=dir>=3&&dir<=5;
 r(10,3,12,12,'#252328');r(11,4,10,10,enemy?bone:metal);r(13,7,6,2,'#ebe2cf');
 if(!back){r(side?15:12,9,2,2,'#30222a');if(!side)r(18,9,2,2,'#30222a')}
 r(9,15,14,2,trim);r(11,17,10,17,enemy?'#51463c':metal);
 for(let y=18;y<30;y+=4){r(11,y,10,2,enemy?bone:trim)}
 r(5,17,5,16,enemy?bone:metal);r(22,17,5,15,enemy?bone:metal);
 r(9,33,6,10-step,enemy?bone:metal);r(17,33,6,10+step,enemy?bone:metal);
 r(8,41-step,8,5,'#433b38');r(17,41+step,8,5,'#433b38');r(9,31,14,3,trim);
 if(armor.heraldry==='Sun')r(14,21,4,4,'#e2bc56');if(armor.heraldry==='Raven')r(14,21,5,2,'#1b171d');
 if(kind==='Archer'){r(25,8,3,30,'#96734c');r(21,10,5,2,'#d1af78');r(21,35,5,2,'#d1af78')}
 if(kind==='Sentinel'){r(2,18,12,21,'#423d4d');r(4,20,8,17,'#8c8a86');r(7,22,2,13,'#c0ae83')}
 if(kind==='Warden'){r(7,2,3,8,trim);r(22,2,3,8,trim);r(4,15,24,3,trim)}
 if(cache.size>240)cache.clear();cache.set(key,b);return b;
}
function minimap(){let m=$('minimap'),g=m.getContext('2d'),s=6;g.fillStyle='#17141a';g.fillRect(0,0,m.width,m.height);state.map.forEach((row,y)=>[...row].forEach((v,x)=>{g.fillStyle=v==='#'?'#51483e':'#29252b';g.fillRect(x*s,y*s,s,s)}));for(const e of state.enemies){g.fillStyle='#b94442';g.fillRect(e.x*s-1,e.y*s-1,3,3)}for(const ally of state.others){g.fillStyle='#72b9b4';g.fillRect(ally.x*s-2,ally.y*s-2,4,4)}g.fillStyle='#dec183';g.fillRect(state.me.x*s-2,state.me.y*s-2,4,4)}
const themeColors=[['#25212a','#39302b',[1,.85,.69]],['#172532','#273747',[.72,.9,1]],['#24262b','#343638',[.95,.95,.93]],['#241c2c','#2c2034',[.8,.69,.94]]];
let rendered=0;function draw(now=performance.now()){requestAnimationFrame(draw);if(!state||now-rendered<33)return;rendered=now;let p=state.me,theme=themeColors[(state.floor-1)%themeColors.length];ctx.fillStyle=theme[0];ctx.fillRect(0,0,W,H/2);ctx.fillStyle=theme[1];ctx.fillRect(0,H/2,W,H/2);for(let y=H/2+8;y<H;y+=Math.max(4,(y-H/2)*.18)){ctx.fillStyle='#211e1b';ctx.fillRect(0,y,W,1)}let z=[];for(let x=0;x<W;x+=2){let ang=a+(x/W-.5)*FOV,dx=Math.cos(ang),dy=Math.sin(ang),mx=Math.floor(p.x),my=Math.floor(p.y),sx=dx<0?-1:1,sy=dy<0?-1:1,tx=Math.abs(1/(dx||1e-9)),ty=Math.abs(1/(dy||1e-9)),nx=(dx<0?p.x-mx:mx+1-p.x)*tx,ny=(dy<0?p.y-my:my+1-p.y)*ty,d=0;for(let k=0;k<64;k++){if(nx<ny){d=nx;nx+=tx;mx+=sx}else{d=ny;ny+=ty;my+=sy}if(state.map[my]?.[mx]!=='.')break}let xx=p.x+dx*d,yy=p.y+dy*d;let depth=d*Math.cos(ang-a);z[x]=z[x+1]=depth;let h=Math.min(H*3,H/depth),u=Math.floor((Math.abs(xx%1)<.06?yy:xx)*8)%8,shade=Math.max(.18,1-depth*.075);for(let j=0;j<h;j+=Math.max(2,h/12)){let mortar=(Math.floor(j/(h/12))%3===0||u===0),v=Math.floor((mortar?53:112)*shade);ctx.fillStyle=`rgb(${Math.floor(v*theme[2][0])},${Math.floor(v*theme[2][1])},${Math.floor(v*theme[2][2])})`;ctx.fillRect(x,H/2-h/2+j,2,Math.max(2,h/12))}}
let objects=[...state.enemies.map(e=>({...e,img:sprite(e.kind,Math.round((((e.a-a+Math.PI*4)%(Math.PI*2))/(Math.PI*2))*8)%8,e.windup?1:Math.floor(performance.now()/240)%2)})),...state.others.filter(e=>e.hp>0).map(e=>({...e,img:sprite('ally',Math.round((((e.a-a+Math.PI*4)%(Math.PI*2))/(Math.PI*2))*8)%8,Math.floor(performance.now()/240)%2,e.armor)}))].map(e=>({...e,d:Math.hypot(e.x-p.x,e.y-p.y),ang:(Math.atan2(e.y-p.y,e.x-p.x)-a+Math.PI*101)%(Math.PI*2)-Math.PI})).sort((a,b)=>b.d-a.d);for(let e of objects){let depth=e.d*Math.cos(e.ang);if(depth<=.1||Math.abs(e.ang)>1)continue;let h=Math.min(400,H/depth*.8),w=h*2/3,x=W*(.5+e.ang/FOV)-w/2,y=H/2-h/2;for(let i=0;i<w;i+=2){let sx=Math.floor(x+i);if(sx>=0&&sx<W&&depth<z[sx])ctx.drawImage(e.img,i/w*32,0,Math.max(.1,64/w),48,sx,y,2,h)}let center=Math.round(x+w/2);if(e.maxhp&&center>=0&&center<W&&depth<z[center]){ctx.fillStyle='#271c1d';ctx.fillRect(center-18,y-8,36,4);ctx.fillStyle=e.windup?'#e9b651':'#ab4548';ctx.fillRect(center-18,y-8,36*e.hp/e.maxhp,4);if(e.windup){ctx.fillStyle='#edce78';ctx.fillText('!',center-2,y-11)}}}ctx.fillStyle='#d6c3a0';ctx.fillRect(W/2-4,H/2,8,1);ctx.fillRect(W/2,H/2-4,1,8);let elapsed=performance.now()-flash, swing=elapsed<350?Math.sin(elapsed/350*Math.PI)*-90:0;
ctx.save();ctx.translate(W*.78+swing,H+16);ctx.rotate(-.22+swing*.012);let gear=p.weapon,metal=gear.material==='Obsidian'?'#3e3549':gear.material==='Silver'?'#c8d6df':'#879199',trim=gear.trim==='Gold'?'#d6b759':gear.trim==='Silver'?'#d4d5dc':'#987445',grip=gear.grip==='Cloth'?'#9e8879':'#4d3528';
function block(x,y,w,h,color){ctx.fillStyle=color;ctx.fillRect(x,y,w,h)}
block(-7,-90,14,90,grip);block(-14,-29,28,27,'#977b63');
switch(gear.kind){
case 'Axe':block(-6,-178,12,100,grip);block(-29,-185,48,38,metal);block(-29,-185,9,38,'#c7c8bc');break;
case 'Mace':block(-6,-165,12,90,grip);block(-21,-188,42,44,metal);block(-26,-174,52,15,trim);break;
case 'Staff':case 'Scepter':block(-7,-200,14,155,grip);block(-14,-208,28,28,trim);block(-8,-202,16,16,'#a5cce5');break;
case 'Gauntlets':block(-29,-88,52,57,metal);for(let i=0;i<4;i++)block(-28+i*13,-102,10,24,trim);break;
case 'Bow':ctx.strokeStyle=grip;ctx.lineWidth=9;ctx.beginPath();ctx.arc(-40,-110,83,-1.1,1.1);ctx.stroke();ctx.strokeStyle='#c9b89e';ctx.lineWidth=2;ctx.beginPath();ctx.moveTo(-2,-185);ctx.lineTo(-2,-35);ctx.stroke();break;
default:let length=gear.kind==='Dagger'?91:154;block(-9,-45-length,18,length,metal);block(3,-45-length,3,length,'#bfc2bc');block(-5,-51-length,10,6,metal);block(-24,-51,48,8,trim);if(gear.guard==='Ring'){ctx.strokeStyle=trim;ctx.lineWidth=5;ctx.beginPath();ctx.arc(0,-34,19,0,Math.PI);ctx.stroke()}
}
if(gear.enchant!=='None')block(0,-150,3,80,'#e38135');ctx.restore();
if(elapsed<400&&flashType!=='attack'){ctx.fillStyle='rgba(153,189,255,'+(.55*(1-elapsed/400))+')';ctx.fillRect(W/2-35,H/2-2,70,4);ctx.fillRect(W/2-2,H/2-35,4,70)}
}
