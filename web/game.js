const $=id=>document.getElementById(id), c=$('view'),ctx=c.getContext('2d');let token=localStorage.aetherToken||'',state=null,a=0,busy=false,keys={},pending=[],mouseHeld=false,errorUntil=0;const W=c.width,H=c.height,FOV=1.05;
async function api(action,extra={}){let res=await fetch('/api',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({action,token,room:$('room').value,...extra})});let j=await res.json();if(j.error)throw Error(j.error);return j}
$('enter').onclick=async()=>{AetherAudio.start();try{let j=await api('join',{name:$('name').value,cls:$('cls').value,ancestry:$('ancestry').value});token=j.token;localStorage.aetherToken=token;$('join').style.display='none';$('game').style.display='block';state=await api('state');a=state.me.a;lastEvent=state.me.event;loadEditor();updateUI();minimap();draw();}catch(e){$('error').textContent=e.message}};
window.addEventListener('keydown',e=>{
 if(e.target.matches('input,select,textarea')&&document.pointerLockElement!==c)return;
 keys[e.code]=true;
 if(!state)return;
 if(['Space','ArrowLeft','ArrowRight'].includes(e.code))e.preventDefault();
 const actions={Space:'attack',KeyF:'spell',KeyQ:'power',KeyE:'secondary_power',KeyR:'dodge',KeyH:'potion',KeyJ:'greater_potion',KeyT:'switch_stance',KeyG:'interact',KeyX:'throw_pebble'};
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
$('soundEnabled').checked=AetherAudio.enabled;$('soundVolume').value=AetherAudio.volume;
function changeSound(){AetherAudio.start();AetherAudio.settings($('soundEnabled').checked,Number($('soundVolume').value))}
$('soundEnabled').onchange=changeSound;$('soundVolume').oninput=changeSound;
$('attackButton').onclick=()=>queue('attack');$('castButton').onclick=()=>queue('spell');
setInterval(async()=>{
 if(!state||busy)return;busy=true;
 try{
 a+=((keys.ArrowRight?1:0)-(keys.ArrowLeft?1:0))*.11;
 let f=(keys.KeyW?1:0)-(keys.KeyS?1:0),s=(keys.KeyD?1:0)-(keys.KeyA?1:0);
 const previousSeed=state.seed;state=await api('move',{a,dx:Math.cos(a)*f-Math.sin(a)*s,dy:Math.sin(a)*f+Math.cos(a)*s,guard:!!(keys.ShiftLeft||keys.ShiftRight)});
 if((keys.Space||mouseHeld)&&!state.me.strike&&state.me.last<=state.me.seen&&!pending.some(x=>x.action==='attack'))queue('attack');
 let act=pending.shift();if(act)state=await api(act.action,act.extra);if(state.seed!==previousSeed||act?.action==='return_sanctuary')a=state.me.a;if(act?.action==='select_spell')loadEditor();
 updateUI();minimap();try{AetherAudio.tick(state,a,AetherRenderer.makeProps(state))}catch{};if(performance.now()>errorUntil)$('error').textContent='';
 }catch(e){$('error').textContent=e.message;errorUntil=performance.now()+4500}
 finally{busy=false}
},65);
const classes=['Warrior','Berserker','Paladin','Rogue','Ranger','Wizard','Sorcerer','Warlock','Cleric','Necromancer','Summoner','Druid','Monk','Spellsword'];
let selected=null,flash=0,uiKey='',lastEvent=0,flashType='attack',portraitKey='';
function queue(action,extra={}){
 if(action==='interact'&&state){
   const p=state.me,trap=(state.traps||[]).find(t=>t.state==='armed'&&Math.hypot(t.x-p.x,t.y-p.y)<1.7&&Math.abs(Math.atan2(Math.sin(Math.atan2(t.y-p.y,t.x-p.x)-a),Math.cos(Math.atan2(t.y-p.y,t.x-p.x)-a)))<.85);
   if(trap)action='disarm_trap';
 }
  if(action==='interact'&&state?.safe){
   const hero=state.me;
   const chest=(state.chests||[]).find(c=>c.state==='closed'&&Math.hypot(c.x-hero.x,c.y-hero.y)<2&&Math.abs(Math.atan2(Math.sin(Math.atan2(c.y-hero.y,c.x-hero.x)-a),Math.cos(Math.atan2(c.y-hero.y,c.x-hero.x)-a)))<.85);
   if(chest){if(pending.length<8)pending.push({action,extra});return}
   const p=state.me,station=AetherRenderer.makeProps(state).filter(e=>e.station&&Math.hypot(e.x-p.x,e.y-p.y)<2.2).sort((a,b)=>Math.hypot(a.x-p.x,a.y-p.y)-Math.hypot(b.x-p.x,b.y-p.y))[0];
   const detail=[...document.querySelectorAll('#safe details')].find(el=>el.querySelector('summary')?.textContent.includes(station?.station||'Crafting station'));
   if(detail){document.exitPointerLock?.();detail.open=true;detail.scrollIntoView({block:'nearest'});}
   return;
 }
 if(action==='attack'&&pending.some(x=>x.action==='attack'))return;if(pending.length<8)pending.push({action,extra})}
function options(id,values){for(const value of values)$(id).add(new Option(value||'—',value))}
options('cls',classes);options('multiclass',classes);options('ancestry',['Random','Human','Elf','Dwarf','Orc','Gnome','Revenant','Dragonborn','Paloma']);
for(let i=1;i<=4;i++)options('rune'+i,[...(i===1?[]:['']),'Flame','Frost','Storm','Light']);
const martialMoves={'Quick Strike':'Fast, lower damage and stamina','Power Strike':'Strong, slower and costly','Guard Break':'Brief stun','Sweep':'Up to three targets','Focus Strike':'Precise, extended reach'};
for(let i=1;i<=4;i++)options('move'+i,[...(i===1?[]:['']),...Object.keys(martialMoves)]);
$('trainStyle').onclick=()=>queue('train_style',{moves:[1,2,3,4].filter(i=>!$('move'+i).disabled).map(i=>$('move'+i).value).filter(Boolean),augmentation:$('augmentation').value});
for(const id of ['move1','move2','move3','move4','augmentation'])$(id).onchange=previewStyle;
const cosmetics={trim:['Bronze','Silver','Gold'],palette:['Ash','Crimson','Azure','Verdant','Ivory','Silver Ward','Golden Court','Black Iron','Forest Watch'],heraldry:['None','Sun','Raven','Cross','Star','Diamond'],guard:['Cross','Ring','Wing'],grip:['Leather','Cloth'],finish:['Matte','Polished'],style:['Plate','Cloth','Royal Plate']};
for(const [key,values] of Object.entries(cosmetics)){let el=document.createElement('select');el.id=key;el.title=key;$('cosmetics').append(el);options(key,values)}
$('reforgeRelic').onclick=()=>queue('reforge',{form:$('relicForm').value});
$('professionSave').onclick=()=>queue('profession',{value:$('profession').value});
$('craft').onclick=()=>queue('craft',{value:$('recipe').value,slot:$('craftSlot').value});
$('workOrder').onclick=()=>queue('order',{value:$('recipe').value,slot:$('craftSlot').value});$('recipe').onchange=previewRecipe;
$('spellSave').onclick=()=>queue('spellbook',{runes:[1,2,3,4].filter(i=>!$('rune'+i).disabled).map(i=>$('rune'+i).value).filter(Boolean),form:$('spellForm').value,modifier:$('spellModifier').value,slot:$('spellSlot').value});
$('stanceSave').onclick=()=>queue('stance',{value:$('stance').value,technique:$('technique').value});
$('multiSave').onclick=()=>queue('multiclass',{value:$('multiclass').value});
function paintArmor(){const presets={Ash:0,Crimson:0,Verdant:1,Ivory:2,Azure:3,'Silver Ward':4,'Golden Court':5,'Black Iron':6,'Forest Watch':7};let canvas=$('armorPreview'),g=canvas.getContext('2d');g.clearRect(0,0,canvas.width,canvas.height);g.imageSmoothingEnabled=false;AetherRenderer.drawAsset(g,$('style').value==='Royal Plate'?'RoyalPlate:0':'armor:'+(presets[$('palette').value]??0),0,0,canvas.width,canvas.height)}
$('palette').onchange=paintArmor;$('style').onchange=paintArmor;AetherRenderer.loaded.then(paintArmor);
$('appearance').onclick=()=>queue('appearance',{slot:$('slot').value,...Object.fromEntries(Object.keys(cosmetics).map(k=>[k,$(k).value])),...($('customColors').checked?{cloth_color:$('clothColor').value,trim_color:$('trimColor').value,metal_color:$('metalColor').value}:{reset_colors:true})});
const componentChoices={
 weapon:{profile:{Balanced:[1,1,1],Light:[.9,.85,.85],Heavy:[1.15,1.2,1.15]},balance:{Neutral:[1,1,1],Quick:[.95,1,.92],Guarded:[1,.95,1.05]},pommel:{Plain:[1,1,1],Weighted:[1.06,1.06,1.04],Decorated:[1,1,1]}},
 armor:{chest:{Balanced:[1,1],Light:[1.1,1.06],Reinforced:[.88,.94]},pauldrons:{Balanced:[1,1],Light:[1.04,1.02],Reinforced:[.95,.98]},greaves:{Balanced:[1,1],Light:[1.04,1.04],Reinforced:[.95,.97]}}
};
let componentKey='';
function refreshComponents(){
 if(!state)return;const slot=$('slot').value,gear=state.me[slot],current=gear.components||{};
 const key=slot+':'+gear.id+':'+JSON.stringify(current);if(componentKey===key)return;componentKey=key;
 $('componentChoices').replaceChildren();
 for(const [name,choices] of Object.entries(componentChoices[slot])){
   const label=document.createElement('label'),select=document.createElement('select');label.textContent=name+' ';select.id='component-'+name;label.append(select);$('componentChoices').append(label);
   options(select.id,Object.keys(choices));select.value=current[name]||Object.keys(choices)[0];select.onchange=previewComponents;
 }
 previewComponents();
}
function selectedComponents(){return Object.fromEntries(Object.keys(componentChoices[$('slot').value]).map(key=>[key,$('component-'+key).value]))}
function previewComponents(){
 const slot=$('slot').value,chosen=selectedComponents(),current=state.me[slot].components||{},factors=slot==='weapon'?[1,1,1]:[1,1];let cost=0;
 for(const [name,value] of Object.entries(chosen)){
   const options=componentChoices[slot][name];if((current[name]||Object.keys(options)[0])!==value)cost++;
   options[value].forEach((v,i)=>factors[i]*=v);
 }
 const labels=slot==='weapon'?['Damage','Stamina cost','Attack timing']:['Incoming damage','Movement speed'];
 $('componentStats').textContent=labels.map((n,i)=>n+' '+Math.round(factors[i]*100)+'%').join(' · ')+' · '+cost+' materials';
}
$('slot').onchange=refreshComponents;
$('assembleEquipment').onclick=()=>queue('assemble_equipment',{slot:$('slot').value,components:selectedComponents()});
$('interactButton').onclick=()=>queue('interact');
$('fullscreen').onclick=()=>{if(document.fullscreenElement)document.exitFullscreen();else $('viewport').requestFullscreen?.()};
function paintClass(){
 const paloma=$('ancestry').value==='Paloma';
 $('ancestryFlavor').hidden=!paloma;
 $('ancestryFlavor').textContent=paloma?'⚠ MEME ANCESTRY — Paloma is deliberately terrible and is not intended for serious play. Health, mana, damage, movement speed and resource regeneration are reduced by 35%. No advantages. Aura: 0. Choose at your own risk.':'';
 let canvas=$('classPreview'),g=canvas.getContext('2d');g.clearRect(0,0,canvas.width,canvas.height);g.imageSmoothingEnabled=false;AetherRenderer.drawAsset(g,$('ancestry').value==='Paloma'?'PalomaPlate:0':$('cls').value,0,0,canvas.width,canvas.height)}
$('cls').onchange=paintClass;$('ancestry').onchange=paintClass;AetherRenderer.loaded.then(paintClass);

$('listing').onclick=()=>queue('list',{item:selected,price:Number($('price').value)});
const powers={Warrior:'Shield Bash',Berserker:'Blood Fury',Paladin:'Radiant Oath',Rogue:'Shadowstep',Ranger:'Piercing Arrow',Wizard:'Glacial Sigil',Sorcerer:'Wildfire',Warlock:'Life Siphon',Cleric:'Restoration',Necromancer:'Grave Touch',Summoner:'Astral Familiar',Druid:'Thornbind',Monk:'Iron Palm',Spellsword:'Arcane Edge'};
function loadEditor(){let p=state.me;syncRunes();for(let i=1;i<=4;i++)$('rune'+i).value=p.runes[i-1]||'';$('spellForm').value=p.spell_form;$('spellModifier').value=p.spell_modifier;$('stance').value=p.stance;$('technique').value=p.technique;$('profession').value=p.profession;for(let i=1;i<=4;i++)$('move'+i).value=p.style_moves[i-1]||(i===1?'Quick Strike':'');$('augmentation').value=p.augmentation;previewStyle();previewSpell()}
const runeStats={Flame:[24,15],Frost:[19,12],Storm:[28,20],Light:[16,10],Void:[31,24],Radiance:[23,16]};
const runeColors={Flame:'#f48150',Frost:'#85caff',Storm:'#b987f0',Light:'#f7d06c',Void:'#ad60df',Radiance:'#f4edd0'};
function previewSpell(){
 const forms={Bolt:[1,1,7,1],Cone:[.65,1.25,3.5,3],Nova:[.55,1.5,2.6,5]},mods={None:[1,1],Focus:[1.3,1.3],Lingering:[.85,1.25],Efficient:[.85,.72],Quickening:[.90,1.15]};
 const chosen=[1,2,3,4].map(i=>$('rune'+i).value).filter(Boolean),selected=chosen.map(r=>runeStats[r]),form=$('spellForm').value,modifier=$('spellModifier').value;
 const [scale,energy,reach,targets]=forms[form],[strength,extra]=mods[modifier];
 const mastery=state?.me.mastery[[form,modifier,...chosen].join(':')]||0,expertise=Math.min(.2,mastery*.005);
 const cost=Math.ceil(Math.ceil(selected.reduce((n,r)=>n+r[1],0)*energy*extra)*(1-expertise)),cast=(modifier==='Quickening'?.12:.22+.04*(selected.length-1))*(1-expertise);
 $('spellPreview').textContent=Math.round(selected.reduce((n,r)=>n+r[0],0)*scale*strength)+' base damage · '+cost+' base mana · '+Math.round(cast*1000)+' ms cast · '+reach+' reach · '+targets+' target(s)';
 paintCircle();
}
function paintCircle(){
 const canvas=$('spellCircle'),g=canvas.getContext('2d'),c=120,rank=state?.me.circle_rank||1;
 g.clearRect(0,0,240,240);g.fillStyle='#15131d';g.fillRect(0,0,240,240);g.imageSmoothingEnabled=false;
 for(let i=1;i<=4;i++){
   const r=i*24,active=i<=rank,rune=$('rune'+i).value;
   g.strokeStyle=active?(runeColors[rune]||'#b79a62'):'#403541';g.lineWidth=active?1.8:1;
   g.beginPath();g.arc(c,c,r,0,Math.PI*2);g.stroke();
   if(active){for(let j=0;j<4;j++){let a=j*Math.PI/2+Math.PI/4;g.fillStyle=g.strokeStyle;g.fillRect(c+Math.cos(a)*r-2,c+Math.sin(a)*r-2,4,4)}}
   if(rune&&active){const a=-Math.PI/2+(i-1)*Math.PI*.5;AetherRenderer.drawAsset(g,'icon:'+rune,c+Math.cos(a)*r-12,c+Math.sin(a)*r-12,24,24)}
 }
 g.strokeStyle='#d3b77a';g.beginPath();g.moveTo(c,c-7);g.lineTo(c+7,c);g.lineTo(c,c+7);g.lineTo(c-7,c);g.closePath();g.stroke();
}
for(const id of ['rune1','rune2','rune3','rune4','spellForm','spellModifier'])$(id).onchange=previewSpell;
let runeKey='';
function syncRunes(){
 const p=state.me,known=p.known_runes,key=known.join(',')+':'+p.circle_rank+':'+p.circle_open;
 const thresholds=[0,4,12,25],next=thresholds[p.circle_rank];
 $('circleProgress').textContent=p.circle_open?'Ring '+p.circle_rank+' / 4 · '+p.circle_uses+' successful casts'+(next?' · Next ring at '+next:' · Maximum circle'):'Complete your first wave to unlock spell inscription. Starter spells are equipped in slots 1–3.';
 if(key===runeKey)return;runeKey=key;
 for(let i=1;i<=4;i++){
   let el=$('rune'+i),old=el.value;el.replaceChildren();options(el.id,[...(i===1?[]:['']),...known]);
   el.disabled=!p.circle_open||i>p.circle_rank;
   if(old&&known.includes(old)&&i<=p.circle_rank)el.value=old;
 }
 for(const o of $('spellForm').options)o.disabled=({Bolt:1,Cone:2,Nova:3}[o.value])>p.circle_rank;
 for(const o of $('spellModifier').options)o.disabled=o.value!=='None'&&p.circle_rank<2;
 if($('spellForm').selectedOptions[0]?.disabled)$('spellForm').value='Bolt';
 if($('spellModifier').selectedOptions[0]?.disabled)$('spellModifier').value='None';
 $('spellSave').disabled=!p.circle_open;
 $('knownRunes').textContent='Discovered: '+known.join(', ');previewSpell();
}
function previewStyle(){
 const moves=[1,2,3,4].map(i=>$('move'+i).value).filter(Boolean);
 const aug=$('augmentation').value,descriptions={None:'No augmentation',Stonehide:'15% less incoming damage, 10% slower movement',Quickstep:'12% faster movement, 10% slower stamina regeneration',Emberheart:'15% more style damage and burning, +4 stamina per strike'};
 $('stylePreview').textContent=moves.map(move=>move+' ('+martialMoves[move]+')').join(' → ')+' · '+descriptions[aug];
}
function syncStyle(){
 const p=state.me,slots=2+(p.martial_hits>=6?1:0)+(p.martial_hits>=15?1:0);
 $('styleProgress').textContent=p.training_open?'Slots '+slots+' / 4 · '+p.martial_hits+' landed melee attacks · Active: '+(p.style_moves.join(' → ')||'Default stance'):'Complete your first wave to unlock custom style training.';
 for(let i=1;i<=4;i++)$('move'+i).disabled=!p.training_open||i>slots;
 $('augmentation').disabled=!p.training_open||p.level<3;$('trainStyle').disabled=!p.training_open;
 $('augmentation').title='New augmentation requires level 3 and four materials';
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
 const currentPortrait=p.ancestry.split(' / ')[0];if(currentPortrait!==portraitKey){portraitKey=currentPortrait;const paint=()=>{let g=$('portrait').getContext('2d');g.clearRect(0,0,96,108);g.imageSmoothingEnabled=false;AetherRenderer.drawAsset(g,currentPortrait+':0',0,0,96,108)};AetherRenderer.loaded.then(paint)}
 if(p.event!==lastEvent){lastEvent=p.event;flashType=p.animation;flash=performance.now()}
 syncRunes();syncStyle();previewRecipe();refreshComponents();$('grimoire').textContent=Object.entries(p.grimoire).map(([slot,spell])=>slot+' · '+spell.runes.join('+')+' '+spell.form).join(' | ')||'No saved spell slots';$('attackFeedback').textContent=p.attack_feedback||'';
 const cooldown=(at)=>Math.max(0,Math.ceil(at-p.seen));
 $('powerStatus').textContent='Q '+powers[p.cls]+(cooldown(p.power_at)?' ('+cooldown(p.power_at)+'s)':' · Ready')+(p.secondary?' | E '+powers[p.secondary]+(cooldown(p.secondary_at)?' ('+cooldown(p.secondary_at)+'s)':' · Ready'):'')+' | H Potions '+p.potions+' | J Greater '+p.greater_potions+' | X Pebbles '+p.stones;
 $('themeDescription').textContent=state.theme_description||'';
 $('status').textContent='Floor '+state.floor+' · '+state.theme+' | Wave '+state.wave+' | '+state.status+' | '+state.enemies.length+' remaining | '+(state.others.length+1)+' adventurers';
 $('meters').innerHTML=[['HP',p.hp,p.maxhp,''],['Mana',p.mana,p.maxmana,'mana'],['Stamina',p.stamina,100,'stamina']].map(([n,v,m,cls])=>n+' '+Math.floor(v)+' / '+m+'<div class="meter '+cls+'"><i style="width:'+Math.max(0,Math.min(100,v/m*100))+'%"></i></div>').join('');
 $('notice').textContent=p.notice;
 $('safe').style.display=state.safe?'block':'none';
 $('character').textContent=p.name+' · '+p.ancestry+' · Gen '+p.generation+' · '+p.talent+' · '+p.cls+(p.secondary?' / '+p.secondary:'')+' Lv '+p.level+' · XP '+p.xp+' | Gold '+p.gold+' | Bank '+state.bank+' | Materials '+p.materials+' | '+p.profession+' '+p.skill+' | '+itemName(p.weapon)+' | Armor '+p.armor.material+' | Durability '+p.weapon.durability+' | '+p.runes.join(' + ')+' '+p.spell_form+' / '+p.spell_modifier+' | '+p.stance+' '+p.technique+(p.relic?' | Relic '+(p.relic.awakened?'awakened':'dormant'):'')+(p.ready?' | Ready':'');
 $('relicStatus').textContent=p.relic?itemName(p.relic.item)+' · '+(p.relic.equipped?'Equipped':p.relic.awakened?'Awakened':'Dormant')+' · Worthiness '+p.worthiness+'/5 (level 3 required)':'No ancestral relic yet';
 let key=JSON.stringify([p.lineage,p.items,state.market,state.archive,state.orders,selected,state.capacity,p.profession]);if(key===uiKey)return;uiKey=key;
 $('lineage').replaceChildren();for(const ancestor of [...p.lineage].reverse())row($('lineage'),'Gen '+ancestor.generation+' · '+ancestor.name+' · '+ancestor.ancestry+' · Lv '+ancestor.level+' · Wave '+ancestor.wave,()=>{});
 $('inventory').replaceChildren();if(!p.items.length)$('inventory').textContent='Empty';else $('inventory').append(document.createTextNode(p.items.length+' / '+state.capacity+' slots'));
 for(const i of p.items){let el=row($('inventory'),itemName(i),()=>{selected=i.id;updateUI()});let icon=document.createElement('canvas');icon.width=30;icon.height=34;icon.className='itemIcon';el.prepend(icon);let g=icon.getContext('2d');g.imageSmoothingEnabled=false;AetherRenderer.loaded.then(()=>AetherRenderer.drawAsset(g,i.kind==='Armor'?'Helm':i.kind==='Scepter'?'Staff':i.kind,0,0,30,34));if(i.id===selected)el.classList.add('selected')}
 $('orders').replaceChildren();for(const order of state.orders){let mine=order.requester===p.public_id;row($('orders'),order.name+' · '+order.recipe+' ('+order.slot+')',()=>queue(mine?'cancel_order':'fulfill_order',{id:order.id}),mine?'Cancel':'Fulfill')}
 $('market').replaceChildren();for(const m of state.market)row($('market'),itemName(m.item)+' · '+m.price+' gold',()=>queue('buy',{item:m.id}),'Buy');
 $('archive').replaceChildren();for(const rec of state.archive){let d=rec.data;row($('archive'),rec.kind+' · '+d.name+' · '+(d.item?itemName(d.item):d.runes?d.runes.join(' + '):'wave '+d.wave),()=>queue('recover',{id:rec.id}),rec.kind==='Echo'&&!d.recovered?'Recover':null)}
}
let discoveryKey='',discovered=new Set();
function visibleOnMap(map,p,x,y){
 const dx=x-p.x,dy=y-p.y,n=Math.max(1,Math.ceil(Math.hypot(dx,dy)*4));
 for(let i=1;i<n;i++)if(map[Math.floor(p.y+dy*i/n)]?.[Math.floor(p.x+dx*i/n)]!=='.')return false;
 return true;
}
function minimap(){
 const m=$('minimap'),g=m.getContext('2d'),p=state.me,map=state.map;
 const key=$('room').value+':'+state.seed+':'+state.generator_version;
 if(key!==discoveryKey){
   discoveryKey=key;discovered=new Set();
   try{for(const tile of JSON.parse(localStorage.getItem('aetherMap:'+key)||'[]'))discovered.add(tile)}catch{}
 }
 const cols=map[0].length,rows=map.length,s=Math.min(m.width/cols,m.height/rows);
 const ox=(m.width-cols*s)/2,oy=(m.height-rows*s)/2;
 let changed=false;
 for(let y=Math.max(0,Math.floor(p.y)-5);y<Math.min(rows,Math.floor(p.y)+6);y++)for(let x=Math.max(0,Math.floor(p.x)-5);x<Math.min(cols,Math.floor(p.x)+6);x++){
   if(Math.hypot(x+.5-p.x,y+.5-p.y)>5||!visibleOnMap(map,p,x+.5,y+.5))continue;
   const tile=y*cols+x;if(!discovered.has(tile)){discovered.add(tile);changed=true}
 }
 if(changed){try{localStorage.setItem('aetherMap:'+key,JSON.stringify([...discovered]))}catch{}}
 g.fillStyle='#17141a';g.fillRect(0,0,m.width,m.height);
 for(let y=0;y<rows;y++)for(let x=0;x<cols;x++){
   if(!discovered.has(y*cols+x))continue;
   g.fillStyle=map[y][x]==='#'?'#51483e':'#39323a';g.fillRect(ox+x*s,oy+y*s,s+.25,s+.25);
 }
 function marker(x,y,color){g.fillStyle=color;g.fillRect(ox+x*s-1.5,oy+y*s-1.5,3,3)}
 for(const e of state.enemies)if(Math.hypot(e.x-p.x,e.y-p.y)<5&&visibleOnMap(map,p,e.x,e.y))marker(e.x,e.y,'#b94442');
 for(const trap of state.traps||[])if(trap.state==='armed'&&discovered.has(Math.floor(trap.y)*cols+Math.floor(trap.x)))marker(trap.x,trap.y,'#af71eb');
 for(const chest of state.chests||[])if(discovered.has(Math.floor(chest.y)*cols+Math.floor(chest.x)))marker(chest.x,chest.y,chest.state==='closed'?'#bca15b':'#6f6250');
 for(const ally of state.others)marker(ally.x,ally.y,'#72b9b4');
 const x=ox+p.x*s,y=oy+p.y*s;g.fillStyle='#dec183';g.beginPath();g.moveTo(x+Math.cos(a)*4,y+Math.sin(a)*4);g.lineTo(x+Math.cos(a+2.4)*3,y+Math.sin(a+2.4)*3);g.lineTo(x+Math.cos(a-2.4)*3,y+Math.sin(a-2.4)*3);g.closePath();g.fill();
}
let rendered=0;
function draw(now=performance.now()){
 requestAnimationFrame(draw);
 if(!state||now-rendered<33)return;
 rendered=now;
 AetherRenderer.draw(ctx,state,a,now-flash,flashType);
}
