const $=id=>document.getElementById(id), c=$('view'),ctx=c.getContext('2d');let token=localStorage.aetherToken||'',account=localStorage.aetherAccount||token,state=null,a=0,busy=false,keys={},pending=[],mouseHeld=false,mouseGuard=false,errorUntil=0;const W=c.width,H=c.height,FOV=1.05;
async function api(action,extra={}){let res=await fetch('/api',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({action,token,room:$('room').value,...extra})});let j=await res.json();if(j.error)throw Error(j.error);return j}
let savedCharacters=[];
const creationFields={creationProfession:['Smithing','Enchanting','Alchemy','Runecrafting','Tailoring'],creationTalent:['None','Vitality','Attunement','Resolve'],creationArmor:['Plate','Cloth','Royal Plate'],creationPalette:['Ash','Crimson','Azure','Verdant','Ivory','Silver Ward','Golden Court','Black Iron','Forest Watch'],creationHeraldry:['None','Sun','Raven','Cross','Star','Diamond','Crescent','Wolf','Tower','Flame'],creationTrim:['Bronze','Silver','Gold'],creationFinish:['Matte','Polished'],creationGuard:['Cross','Ring','Wing','None'],creationBlade:['Original','Broad','Tapered','Flamberge','Curved'],creationPommel:['Original','Wheel','Faceted','Stopper','None'],creationGrip:['Leather','Cloth'],creationHead:['Default','Helm','Sallet','Hood','Great Helm','Barbute'],creationShoulders:['Default','Pauldrons','Mantle','Rounded','Fluted','Winged'],creationBreastplate:['Default','Fluted','Brigandine','Ribbed'],creationFaceplate:['Default','Visor','Slit','Grille'],creationCape:['Default','Cape']};
for(const [id,values] of Object.entries(creationFields))for(const value of values)$(id).add(new Option(value,value));
function generateRoom(){const bytes=crypto.getRandomValues(new Uint8Array(5));$('room').value=Array.from(bytes,n=>'ABCDEFGHJKLMNPQRSTUVWXYZ23456789'[n%32]).join('');$('roomInfo').textContent='Share this code with your party.'}
$('generateRoom').onclick=generateRoom;
$('roomMode').onchange=()=>{if(['host','solo'].includes($('roomMode').value))generateRoom();else if(localStorage.aetherRoom)$('room').value=localStorage.aetherRoom;inspectRoom()};
async function inspectRoom(){
 const mode=$('roomMode').value,code=$('room').value;
 if(!['join','resume'].includes(mode))return;
 try{const r=await api('room_info');if($('room').value===code)$('roomInfo').textContent=r.exists?'Floor '+r.floor+' · '+r.members+'/'+r.limit+' adventurers · '+(r.safe?'Sanctuary':'Expedition active'):'Room not found';}catch(e){$('roomInfo').textContent=e.message}
}
$('room').onchange=inspectRoom;
function selectCharacter(){
 const profile=savedCharacters.find(p=>p.token===$('characterSlot').value);
 for(const id of ['name','cls','ancestry',...Object.keys(creationFields)])$(id).disabled=!!profile;
 if(profile){
   $('name').value=profile.name;$('cls').value=profile.cls;$('ancestry').value=profile.ancestry.split(' / ')[0];
   $('creationProfession').value=profile.profession;$('creationTalent').value=profile.talent||'None';$('creationArmor').value=profile.armor.style||'Plate';$('creationPalette').value=profile.armor.palette||'Ash';$('creationHeraldry').value=profile.armor.heraldry||'None';$('creationTrim').value=profile.armor.trim||'Bronze';$('creationFinish').value=profile.weapon.finish||'Matte';$('creationGuard').value=profile.weapon.guard||'Cross';$('creationBlade').value=profile.weapon.blade_style||'Original';$('creationPommel').value=profile.weapon.pommel_style||'Original';$('creationBreastplate').value=profile.armor.visual_parts?.breastplate||'Default';$('creationFaceplate').value=profile.armor.visual_parts?.faceplate||'Default';$('creationGrip').value=profile.weapon.grip||'Leather';$('creationHead').value=profile.armor.visual_parts?.head||'Default';$('creationShoulders').value=profile.armor.visual_parts?.shoulders||'Default';$('creationCape').value=profile.armor.visual_parts?.cape||'Default';
 }
 paintClass();paintCreation();
}
async function refreshCharacters(){
 if(!account)return;
 try{const data=await api('characters',{account});savedCharacters=data.characters||[];if(!savedCharacters.length){account='';token='';localStorage.removeItem('aetherAccount');localStorage.removeItem('aetherToken')}$('characterSlot').replaceChildren();
   for(const profile of savedCharacters)$('characterSlot').add(new Option(profile.name+' · Lv '+profile.level+' '+profile.cls,profile.token));
   if(savedCharacters.length<4)$('characterSlot').add(new Option('Create new character',''));
   $('characterSlot').value=savedCharacters.some(p=>p.token===token)?token:savedCharacters[0]?.token||'';
   selectCharacter();
 }catch(e){$('error').textContent=e.message}
}
$('characterSlot').onchange=selectCharacter;
$('enter').onclick=async()=>{
 if(busy)return;busy=true;AetherAudio.start();$('enter').disabled=true;
 try{
   const slot=$('characterSlot').value,mode=$('roomMode').value;
   const extra={name:$('name').value,cls:$('cls').value,ancestry:$('ancestry').value,account,token:slot,create_new:!slot,mode,profession:$('creationProfession').value,talent:$('creationTalent').value,armor_style:$('creationArmor').value,palette:$('creationPalette').value,heraldry:$('creationHeraldry').value,trim:$('creationTrim').value,finish:$('creationFinish').value,guard_style:$('creationGuard').value,grip_style:$('creationGrip').value,blade_style:$('creationBlade').value,pommel_style:$('creationPommel').value,breastplate:$('creationBreastplate').value,faceplate:$('creationFaceplate').value,head:$('creationHead').value,shoulders:$('creationShoulders').value,cape:$('creationCape').value};
   const j=await api('join',extra);token=j.token;account=j.account;localStorage.aetherToken=token;localStorage.aetherAccount=account;localStorage.aetherRoom=$('room').value;
   state=await api('state');$('join').style.display='none';$('game').style.display='block';a=state.me.a;lastEvent=state.me.event;loadEditor();updateUI();minimap();
 }catch(e){$('error').textContent=e.message}finally{busy=false;$('enter').disabled=false}
};
async function leaveParty(){
 if(!state)return;if(busy){setTimeout(leaveParty,100);return}
 busy=true;
 try{
   await api('leave');state=null;pending=[];clearInput();closeQuick();closePanels();
   if(document.fullscreenElement)await document.exitFullscreen();
   $('game').style.display='none';$('join').style.display='grid';$('roomMode').value='resume';await refreshCharacters();inspectRoom();
 }catch(e){$('quickError').textContent=e.message}finally{busy=false}
}

let controller=new AetherController(),padState=null,lastInputFrame=0;
let inputMode='keyboard',panelFocus=0,panelMode='personal',workspacePage='backpack',recipeKey='';
const inputSettings={deadzone:[.10,.20,.30],controllerLook:[1.8,2.8,4.2],mouseLook:[.0018,.003,.0045]};
let inputPreferences={deadzone:.20,controllerLook:2.8,mouseLook:.003};
try{
 const saved=JSON.parse(localStorage.getItem('aetherInput')||'{}');
 for(const [key,values] of Object.entries(inputSettings))if(values.includes(saved[key]))inputPreferences[key]=saved[key];
}catch{}
controller.deadzone=inputPreferences.deadzone;
function cycleInputSetting(key){
 const values=inputSettings[key],index=values.indexOf(inputPreferences[key]);
 inputPreferences[key]=values[(index+1)%values.length];controller.deadzone=inputPreferences.deadzone;
 try{localStorage.setItem('aetherInput',JSON.stringify(inputPreferences))}catch{}
 quickKey='';renderQuick();
}
const gameplayBlocked=()=>!$('quickMenu').hidden||$('game').classList.contains('show-panels');
function clearInput(){keys={};mouseHeld=false;mouseGuard=false;padState=null;controller.yStarted=null;controller.yLong=false}
window.addEventListener('keydown',e=>{
 if(!state)return;
 if(e.code==='Escape'&&$('game').classList.contains('show-panels')){e.preventDefault();closePanels();return}
 inputMode='keyboard';
 if(!$('quickMenu').hidden){
   if(e.target.matches('input,textarea')&&e.code!=='Escape')return;
   if(e.code==='Tab'){
     const buttons=[...$('quickCard').querySelectorAll('button:not(:disabled)')];
     const index=buttons.indexOf(document.activeElement);
     if(buttons.length&&(index<0||(e.shiftKey&&index===0)||(!e.shiftKey&&index===buttons.length-1))){
       e.preventDefault();buttons[e.shiftKey?buttons.length-1:0].focus();
     }
     return;
   }
   if(e.code==='Enter'&&e.target.matches('button'))return;
   if(['ArrowUp','ArrowDown','ArrowLeft','ArrowRight','Enter','Escape','KeyZ','KeyI','KeyK','KeyF','KeyB'].includes(e.code))e.preventDefault();
   if(!e.repeat){
     if(['Escape','KeyZ','KeyI','KeyK'].includes(e.code))closeQuick();
     else if(e.code==='ArrowUp'||e.code==='ArrowDown')navigateQuick(e.code==='ArrowUp'?-1:1);
     else if(e.code==='ArrowLeft'||e.code==='ArrowRight')cycleQuickTab(e.code==='ArrowLeft'?-1:1);
     else if(e.code==='Enter')activateQuick();
     else if(e.code==='KeyF')toggleQuickFavorite();
     else if(e.code==='KeyB')assignQuickBackup();
   }
   return;
 }
 if($('game').classList.contains('show-panels'))return;
 if(e.target.matches('input,select,textarea')&&document.pointerLockElement!==c)return;
 if(!e.repeat){
   const tabs={KeyZ:'favorites',KeyI:'inventory',KeyK:'controls',Escape:'expedition'};
   if(tabs[e.code]&&(e.code!=='Escape'||document.pointerLockElement!==c)){
     e.preventDefault();openQuick(tabs[e.code]);return;
   }
   if(e.code==='KeyV'){e.preventDefault();toggleFullscreen();return}
 }
 if(gameplayBlocked())return;
 if(e.target.matches('button')&&e.code==='Space')return;
 keys[e.code]=true;
 if(['Space','ArrowLeft','ArrowRight','KeyC','ShiftRight','ShiftLeft'].includes(e.code))e.preventDefault();
 const actions={Space:'attack',KeyF:'spell',KeyQ:'power',KeyE:'secondary_power',KeyR:'dodge',KeyH:'potion',KeyJ:'greater_potion',KeyT:'switch_stance',KeyG:'interact',KeyX:'throw_pebble',KeyB:'swap_weapon'};
 if(!e.repeat&&actions[e.code])queue(actions[e.code]);
 if(!e.repeat&&['Digit1','Digit2','Digit3'].includes(e.code))queue('select_spell',{slot:e.code.slice(-1)});
});
window.addEventListener('keyup',e=>keys[e.code]=false);
window.addEventListener('blur',clearInput);
// Opera's native right-button mouse gestures may close the tab, outside
// JavaScript's control. Fullscreen/gameplay uses keyboard or LT for guarding.
const rightMouseGuardAllowed=()=>AetherController.canMouseGuard(Boolean(document.fullscreenElement),navigator.userAgent,document.pointerLockElement===c);
$('game').addEventListener('contextmenu',e=>{if(!gameplayBlocked())e.preventDefault()});
c.addEventListener('auxclick',e=>{if(e.button===2)e.preventDefault()});

c.addEventListener('mousedown',e=>{
 if(![0,2].includes(e.button))return;
 e.preventDefault();
 if(gameplayBlocked())return;
 if(e.button===2){
   if(rightMouseGuardAllowed()){mouseGuard=true;inputMode='keyboard'}
   return;
 }
 document.activeElement?.blur();inputMode='keyboard';
 mouseHeld=true;queue('attack');
 if(document.pointerLockElement!==c){const request=c.requestPointerLock?.();request?.catch?.(()=>{})}
});
window.addEventListener('mouseup',e=>{if(e.button===0)mouseHeld=false;if(e.button===2)mouseGuard=false});
document.addEventListener('pointerlockchange',()=>{if(document.pointerLockElement!==c)clearInput()});
document.addEventListener('mousemove',e=>{if(document.pointerLockElement===c&&!gameplayBlocked())a+=e.movementX*inputPreferences.mouseLook});
document.querySelectorAll('[data-act]').forEach(b=>b.onclick=()=>queue(b.dataset.act,{item:selected}));
$('soundEnabled').checked=AetherAudio.enabled;$('soundVolume').value=AetherAudio.volume;
function changeSound(){AetherAudio.start();AetherAudio.settings($('soundEnabled').checked,Number($('soundVolume').value))}
$('soundEnabled').onchange=changeSound;$('soundVolume').oninput=changeSound;
$('attackButton').onclick=()=>queue('attack');$('castButton').onclick=()=>queue('spell');
for(const button of document.querySelectorAll('[data-spell-slot]'))button.onclick=()=>queue('select_spell',{slot:button.dataset.spellSlot});
$('usePotion').onclick=()=>queue('potion');$('useGreaterPotion').onclick=()=>queue('greater_potion');
setInterval(async()=>{
 if(!state||busy)return;busy=true;
 try{
 const blocked=gameplayBlocked();
 if(!blocked)a+=((keys.ArrowRight?1:0)-(keys.ArrowLeft?1:0))*.11;
 let f=blocked?0:Math.max(-1,Math.min(1,(keys.KeyW?1:0)-(keys.KeyS?1:0)+(padState?.forward||0)));
 let s=blocked?0:Math.max(-1,Math.min(1,(keys.KeyD?1:0)-(keys.KeyA?1:0)+(padState?.strafe||0)));
 const previousSeed=state.seed,previousHub=state.hub;state=await api('move',{a,dx:Math.cos(a)*f-Math.sin(a)*s,dy:Math.sin(a)*f+Math.cos(a)*s,guard:!blocked&&!!(keys.KeyC||keys.ShiftRight||(mouseGuard&&rightMouseGuardAllowed())||padState?.guard),sprint:!blocked&&!!(keys.ShiftLeft||padState?.sprint)});
 if(!blocked&&(keys.Space||mouseHeld||padState?.attack)&&!state.me.strike&&state.me.last<=state.me.seen){
   const focus=['Staff','Scepter'].includes(state.me.weapon.kind);
   const action=padState?.attack&&!keys.Space&&!mouseHeld&&focus&&!state.safe?'spell':'attack';
   if(!pending.some(x=>x.action===action))queue(action);
 }
 let act=pending.shift();if(act)state=await api(act.action,act.extra);if(act?.action==='enter_station')openPanels('station');if(state.seed!==previousSeed||state.hub!==previousHub||act?.action==='return_sanctuary')a=state.me.a;if(['select_spell','select_style'].includes(act?.action))loadEditor();if(['spellbook','train_style'].includes(act?.action)){$('spellName').value=state.me.spell_name||'';$('styleName').value=state.me.style_name||''}if(['swap_weapon','equip','assign_backup','activate_favorite','temper','inscribe_words','forge_mythic','appearance'].includes(act?.action))loadAppearance();if(act?.action==='appearance')$('appearanceStatus').textContent='Saved · combat statistics unchanged';
 updateUI();minimap();try{AetherAudio.tick(state,a,AetherRenderer.makeProps(state))}catch{};if(performance.now()>errorUntil){$('error').textContent='';$('gameError').textContent='';$('quickError').textContent='';$('panelError').textContent=''}
 }catch(e){$('error').textContent=e.message;$('gameError').textContent=e.message;$('quickError').textContent=e.message;$('panelError').textContent=e.message;errorUntil=performance.now()+4500}
 finally{busy=false}
},65);
const classes=['Warrior','Berserker','Paladin','Rogue','Ranger','Wizard','Sorcerer','Warlock','Cleric','Necromancer','Summoner','Druid','Monk','Spellsword'];
let selected=null,flash=0,uiKey='',lastEvent=0,flashType='attack',portraitKey='';
function queue(action,extra={}){
 if(action==='interact'&&state){
   const p=state.me,near=e=>Math.hypot(e.x-p.x,e.y-p.y)<2.2&&Math.abs(Math.atan2(Math.sin(Math.atan2(e.y-p.y,e.x-p.x)-a),Math.cos(Math.atan2(e.y-p.y,e.x-p.x)-a)))<.9;
   const candidates=[...(state.gateways||[]).filter(e=>e.available).map(e=>({...e,interaction:'gate'})),...(state.stations||[]).map(e=>({...e,interaction:'station'}))];
   const target=candidates.filter(near).sort((u,v)=>Math.hypot(u.x-p.x,u.y-p.y)-Math.hypot(v.x-p.x,v.y-p.y))[0];
   if(target){if(target.interaction==='gate')queue('enter_gate',{floor:target.floor});else queue('enter_station',{station:target.id});return}
   if(!state.hub&&state.safe&&near({x:2.5,y:2.5})){queue('return_sanctuary');return}
   const trap=(state.traps||[]).find(t=>t.state==='armed'&&Math.hypot(t.x-p.x,t.y-p.y)<1.7&&Math.abs(Math.atan2(Math.sin(Math.atan2(t.y-p.y,t.x-p.x)-a),Math.cos(Math.atan2(t.y-p.y,t.x-p.x)-a)))<.85);
   if(trap)action='disarm_trap';
 }
  if(action==='interact'&&state?.safe){
   const hero=state.me;
   const chest=(state.chests||[]).find(c=>c.state==='closed'&&Math.hypot(c.x-hero.x,c.y-hero.y)<2&&Math.abs(Math.atan2(Math.sin(Math.atan2(c.y-hero.y,c.x-hero.x)-a),Math.cos(Math.atan2(c.y-hero.y,c.x-hero.x)-a)))<.85);
   if(chest){if(pending.length<8)pending.push({action,extra});return}
   if(state.hub){$('gameError').textContent='Approach and face a sanctuary station';errorUntil=performance.now()+3000}
   return;
 }
 if(action==='attack'&&pending.some(x=>x.action==='attack'))return;if(pending.length<8)pending.push({action,extra})}
function options(id,values){for(const value of values)$(id).add(new Option(value||'—',value))}
options('cls',classes);options('multiclass',classes);options('ancestry',['Random','Human','Elf','Dwarf','Orc','Gnome','Revenant','Dragonborn','Paloma']);
for(let i=1;i<=4;i++)options('rune'+i,[...(i===1?[]:['']),'Flame','Frost','Storm','Light']);
const runeLinkFactors={Direct:[1,1,0,1],Amplify:[1.16,1.20,0,1.08],Recycle:[.92,.80,0,.96],Fork:[.85,1.12,1,1.06],Resonance:[1.12,.91,0,1]};
for(let i=1;i<=3;i++)options('link'+i,Object.keys(runeLinkFactors));
const martialMoves={'Quick Strike':'Fast, lower damage and stamina','Power Strike':'Strong, slower and costly','Guard Break':'Brief stun','Sweep':'Up to three targets','Focus Strike':'Precise, extended reach','Counter':'Strong follow-up','Flow Strike':'Low stamina cost','Arcane Palm':'Brief frost effect'};
for(let i=1;i<=4;i++){options('move'+i,[...(i===1?[]:['']),...Object.keys(martialMoves)]);options('condition'+i,['Always','After parry','After evade','Low stamina','Target staggered'])}
$('trainStyle').onclick=()=>{
 const slots=[1,2,3,4].filter(i=>!$('move'+i).disabled&&$('move'+i).value);
 queue('train_style',{moves:slots.map(i=>$('move'+i).value),conditions:slots.map(i=>$('condition'+i).value),augmentation:$('augmentation').value,name:$('styleName').value,slot:$('styleSlot').value});
};
$('styleSlot').onchange=()=>{$('loadStyle').disabled=!state?.me.styles?.[$('styleSlot').value]};
$('loadStyle').onclick=()=>queue('select_style',{slot:$('styleSlot').value});
for(const id of ['move1','move2','move3','move4','condition1','condition2','condition3','condition4','augmentation'])$(id).onchange=previewStyle;
const cosmetics={trim:['Bronze','Silver','Gold'],palette:['Ash','Crimson','Azure','Verdant','Ivory','Silver Ward','Golden Court','Black Iron','Forest Watch'],heraldry:['None','Sun','Raven','Cross','Star','Diamond','Crescent','Wolf','Tower','Flame'],guard:['Cross','Ring','Wing','None'],grip:['Leather','Cloth'],finish:['Matte','Polished'],style:['Plate','Cloth','Royal Plate']};
const cosmeticLabels={trim:'Decorative trim',palette:'Color palette',heraldry:'Heraldry',guard:'Crossguard',grip:'Grip material',finish:'Metal finish',style:'Armor silhouette'};
for(const [key,values] of Object.entries(cosmetics)){
 const label=document.createElement('label'),el=document.createElement('select');label.id='cosmetic-label-'+key;label.textContent=cosmeticLabels[key];el.id=key;el.title=cosmeticLabels[key];label.append(el);$('cosmetics').append(label);options(key,values);
}
$('reforgeRelic').onclick=()=>queue('reforge',{form:$('relicForm').value});
$('professionSave').onclick=()=>queue('profession',{value:$('profession').value});
$('forgeMythic').onclick=()=>queue('forge_mythic',{material:$('mythicRecipe').value,slot:$('craftSlot').value});
const brewReagents=['herb','essence','crystal','fiber'];
options('brewA',brewReagents);options('brewB',brewReagents);$('brewB').value='essence';
const brewPairs={'essence,herb':['potion','Calm'],'crystal,essence':['mana_tonic','Pulse'],'fiber,herb':['stamina_tonic','Bright'],'crystal,herb':['cleansing_tonic','Calm']};
function previewBrew(){
 const key=[$('brewA').value,$('brewB').value].sort().join(','),pair=brewPairs[key],method=$('brewMethod').value;
 $('brew').disabled=!pair;
 if(!pair){$('brewPreview').textContent='Unstable combination — choose another reagent.';return}
 let result='potion',count=1;
 if(pair){result=pair[0];if(method===pair[1]){if(result==='potion')result='greater_potion';else count=2}}
 $('brewPreview').textContent='Predicted infusion: '+count+' '+result.replaceAll('_',' ')+' · uses one of each selected reagent';
}
for(const id of ['brewA','brewB','brewMethod'])$(id).onchange=previewBrew;previewBrew();
$('brew').onclick=()=>queue('brew',{ingredients:[$('brewA').value,$('brewB').value],method:$('brewMethod').value});
const temperDescriptions={Balanced:'Original balance',Keen:'112% damage · 97% maximum durability · 95% attack timing',Enduring:'94% damage · 118% maximum durability',Swift:'93% damage · 94% durability · 88% attack timing'};
const wordDescriptions={Ember:'Extra damage','Frost Ward':'Slow enemies',Storm:'Brief stagger',Focus:'Lower spell mana cost',Ward:'Reduce incoming damage',Resolve:'Reduce damage while guarding',Flow:'Increase stamina regeneration'};
const wordModifiers={Balanced:'Standard strength',Potent:'130% effect strength · 3 essence',Efficient:'85% effect strength · lower attack or guard cost',Stable:'Faster recovery or lower incoming damage'};
let wordSlot='';
function previewExperiments(){
 const slot=$('craftSlot').value,mode=slot==='armor'?'armor':'weapon';
 if(wordSlot!==mode){
   wordSlot=mode;$('enchantWord').replaceChildren();options('enchantWord',mode==='armor'?['Ward','Resolve','Flow']:['Ember','Frost Ward','Storm','Focus']);
 }
 $('temperPreview').textContent=temperDescriptions[$('temperProfile').value];$('temper').disabled=mode==='armor';
 $('wordPreview').textContent=wordDescriptions[$('enchantWord').value]+' · '+wordModifiers[$('wordModifier').value]+' · requires essence and one crystal';
}
for(const id of ['craftSlot','temperProfile','enchantWord','wordModifier'])$(id).onchange=()=>{previewExperiments();previewRecipe()};previewExperiments();
$('temper').onclick=()=>queue('temper',{slot:$('craftSlot').value,profile:$('temperProfile').value});
$('inscribeWords').onclick=()=>queue('inscribe_words',{slot:$('craftSlot').value,word:$('enchantWord').value,modifier:$('wordModifier').value});
$('craft').onclick=()=>queue('craft',{value:$('recipe').value,slot:$('craftSlot').value});
$('workOrder').onclick=()=>queue('order',{value:$('recipe').value,slot:$('craftSlot').value});$('recipe').onchange=previewRecipe;
function selectedRunes(){return [1,2,3,4].filter(i=>i<=(state?.me.circle_rank||1)).map(i=>$('rune'+i).value).filter(Boolean)}
function selectedLinks(runes){return [1,2,3].slice(0,Math.max(0,runes.length-1)).map(i=>$('link'+i).value)}
$('loadSpell').onclick=()=>queue('select_spell',{slot:$('spellSlot').value});
$('spellSave').onclick=()=>{const runes=selectedRunes();queue('spellbook',{runes,links:selectedLinks(runes),form:$('spellForm').value,modifier:$('spellModifier').value,slot:$('spellSlot').value,name:$('spellName').value})};
$('stanceSave').onclick=()=>queue('stance',{value:$('stance').value,technique:$('technique').value});
$('multiSave').onclick=()=>queue('multiclass',{value:$('multiclass').value});
const armorPartInputs={head:'headPart',cape:'capePart',shoulders:'shoulderPart',breastplate:'breastplatePart',faceplate:'faceplatePart'};
function appearanceParts(){return Object.fromEntries(Object.entries(armorPartInputs).map(([key,id])=>[key,$(id).value]))}
function swordFamily(gear){return ['Sword','Short Sword','Dagger','Greatsword'].includes(gear.kind)}
function cosmeticPayload(slot){
 const values=Object.fromEntries(Object.keys(cosmetics).filter(key=>slot==='armor'?['trim','palette','heraldry','style'].includes(key):!['heraldry','style'].includes(key)).map(key=>[key,$(key).value]));
 if(slot==='armor')Object.assign(values,appearanceParts());
 else if(swordFamily(state?.me?.[slot]||{kind:'Sword'}))Object.assign(values,{blade_style:$('bladeStyle').value,pommel_style:$('pommelStyle').value});
 return values;
}
function paintArmor(){
 const slot=$('slot').value,canvas=$('armorPreview'),g=canvas.getContext('2d'),base=state?.me?.[slot]||{kind:'Sword',material:'Iron'};
 const armor=slot==='armor',sword=!armor&&swordFamily(base);
 $('armorParts').hidden=$('previewDirectionLabel').hidden=!armor;$('weaponParts').hidden=!sword;
 for(const key of Object.keys(cosmetics))$('cosmetic-label-'+key).hidden=armor?['guard','grip','finish'].includes(key):['heraldry','style'].includes(key)||key==='guard'&&!sword;
 const gear={...base,...cosmeticPayload(slot)};
 for(const [channel,id] of [['cloth_color','clothColor'],['trim_color','trimColor'],['metal_color','metalColor']]){
   if($('customColors').checked)gear[channel]=$(id).value;else delete gear[channel];
 }
 if(armor)gear.visual_parts=appearanceParts();
 g.clearRect(0,0,canvas.width,canvas.height);g.imageSmoothingEnabled=false;
 AetherRenderer.previewEquipment(g,gear,slot,state?.me?.ancestry||'Human',Number($('previewDirection').value));
}
for(const key of [...Object.keys(cosmetics),...Object.values(armorPartInputs),'bladeStyle','pommelStyle','previewDirection','customColors','clothColor','trimColor','metalColor'])$(key).onchange=()=>{paintArmor();$('appearanceStatus').textContent='Preview only — save to apply'};
AetherRenderer.loaded.then(paintArmor);
$('appearance').onclick=()=>{$('appearanceStatus').textContent='Saving appearance…';queue('appearance',{slot:$('slot').value,...cosmeticPayload($('slot').value),...($('customColors').checked?{cloth_color:$('clothColor').value,trim_color:$('trimColor').value,metal_color:$('metalColor').value}:{reset_colors:true})})};
const componentChoices={
 weapon:{profile:{Balanced:[1,1,1],Light:[.9,.85,.85],Heavy:[1.15,1.2,1.15]},balance:{Neutral:[1,1,1],Quick:[.95,1,.92],Guarded:[1,.95,1.05]},pommel:{Plain:[1,1,1],Weighted:[1.06,1.06,1.04],Decorated:[1,1,1]}},
 armor:{chest:{Balanced:[1,1],Light:[1.1,1.06],Reinforced:[.88,.94]},pauldrons:{Balanced:[1,1],Light:[1.04,1.02],Reinforced:[.95,.98]},greaves:{Balanced:[1,1],Light:[1.04,1.04],Reinforced:[.95,.97]}}
};
function componentCategory(slot){return slot==='armor'?'armor':'weapon'}
let componentKey='';
function refreshComponents(){
 if(!state)return;const slot=$('slot').value,gear=state.me[slot],current=gear.components||{};
 const key=slot+':'+gear.id+':'+JSON.stringify(current);if(componentKey===key)return;componentKey=key;
 $('componentChoices').replaceChildren();
 for(const [name,choices] of Object.entries(componentChoices[componentCategory(slot)])){
   const label=document.createElement('label'),select=document.createElement('select');label.textContent=({profile:'Attack profile',balance:'Handling',pommel:'Counterweight',chest:'Chest reinforcement',pauldrons:'Shoulder reinforcement',greaves:'Leg reinforcement'}[name]||name)+' ';select.id='component-'+name;label.append(select);$('componentChoices').append(label);
   options(select.id,Object.keys(choices));select.value=current[name]||Object.keys(choices)[0];select.onchange=previewComponents;
 }
 previewComponents();
}
function selectedComponents(){return Object.fromEntries(Object.keys(componentChoices[componentCategory($('slot').value)]).map(key=>[key,$('component-'+key).value]))}
function previewComponents(){
 const slot=$('slot').value,chosen=selectedComponents(),current=state.me[slot].components||{},factors=slot!=='armor'?[1,1,1]:[1,1];let cost=0;
 for(const [name,value] of Object.entries(chosen)){
   const options=componentChoices[componentCategory(slot)][name];if((current[name]||Object.keys(options)[0])!==value)cost++;
   options[value].forEach((v,i)=>factors[i]*=v);
 }
 const labels=slot!=='armor'?['Damage','Stamina cost','Attack timing']:['Incoming damage','Movement speed'];
 $('componentStats').textContent=labels.map((n,i)=>n+' '+Math.round(factors[i]*100)+'%').join(' · ')+' · '+cost+' materials';
}
function loadAppearance(){
 if(!state)return;
 $('appearanceStatus').textContent='';
 const gear=state.me[$('slot').value];
 for(const [key,values] of Object.entries(cosmetics))$(key).value=values.includes(gear[key])?gear[key]:values[0];
 for(const [key,id] of Object.entries(armorPartInputs))$(id).value=gear.visual_parts?.[key]||'Default';
 $('bladeStyle').value=gear.blade_style||'Original';$('pommelStyle').value=gear.pommel_style||'Original';
 $('customColors').checked=Boolean(gear.cloth_color||gear.trim_color||gear.metal_color);
 for(const [key,id,fallback] of [['cloth_color','clothColor','#98282d'],['trim_color','trimColor','#d1a74e'],['metal_color','metalColor','#a7adb4']])$(id).value=gear[key]||fallback;
 paintArmor();refreshComponents();
}
$('slot').onchange=loadAppearance;
$('assembleEquipment').onclick=()=>queue('assemble_equipment',{slot:$('slot').value,components:selectedComponents()});
$('interactButton').onclick=()=>queue('interact');
async function toggleFullscreen(){
 try{
   if(document.fullscreenElement)await document.exitFullscreen();
   else if($('game').requestFullscreen)await $('game').requestFullscreen();
 }catch(e){$('gameError').textContent='Fullscreen unavailable: '+e.message;errorUntil=performance.now()+4500}
}
$('fullscreen').onclick=toggleFullscreen;$('playFullscreen').onclick=toggleFullscreen;
document.addEventListener('fullscreenchange',()=>{
 const full=!!document.fullscreenElement;
 $('fullscreen').textContent=full?'Exit fullscreen':'Fullscreen';
 $('playFullscreen').textContent=full?'⛶ Exit':'⛶';
 if(!full&&$('game').classList.contains('show-panels'))closePanels();
 clearInput();
});
function renderStation(){
 const station=panelMode==='station'&&state?.hub?(state.stations||[]).find(s=>s.id===state.me.station):null;
 $('safe').hidden=!station;
 for(const section of document.querySelectorAll('[data-service]'))section.hidden=!station||!section.dataset.service.split(' ').includes(station.id);
 for(const button of document.querySelectorAll('[data-station-action]'))button.hidden=!station||button.dataset.stationAction!==station.id;
 if(!station){
   if(panelMode==='station'){panelMode='personal';$('game').classList.remove('show-panels','station-panel');clearInput()}
   return;
 }
 $('stationTitle').textContent=station.title;
 paintWorkshopIcon('stationIcon',station.kind);
 $('stationHelp').textContent='Services available at this station. Use the Backpack tab to select equipment.';
 const names=Object.keys(state.recipes||{}),key=names.join('|');
 if(key!==recipeKey){
   recipeKey=key;const previous=$('recipe').value;
   $('recipe').replaceChildren();options('recipe',names);
   if(names.includes(previous))$('recipe').value=previous;
   previewRecipe();
 }
}
function renderWorkspace(){
 const atStation=panelMode==='station'&&state?.hub&&state.me.station;
 const coop=state?.hub;
 if(workspacePage==='station'&&!atStation||workspacePage==='cooperative'&&!coop)workspacePage='backpack';
 for(const button of document.querySelectorAll('[data-workspace-tab]')){
   const page=button.dataset.workspaceTab;
   button.hidden=page==='station'&&!atStation||page==='cooperative'&&!coop;
   button.setAttribute('aria-current',String(page===workspacePage));
 }
 for(const panel of document.querySelectorAll('[data-workspace-page]'))panel.hidden=panel.dataset.workspacePage!==workspacePage;
 $('workspaceContext').textContent=atStation?'Cathedral · '+$('stationTitle').textContent:'Adventurer · '+(state?.me.name||'');
 $('workspaceTitle').textContent={station:$('stationTitle').textContent,backpack:'Equipment and backpack',cooperative:'Cooperative workshop'}[workspacePage];
}
function chooseWorkspace(page){
 workspacePage=page;renderWorkspace();document.querySelector('.workspace-scroll').scrollTop=0;
}
for(const button of document.querySelectorAll('[data-workspace-tab]'))button.onclick=()=>chooseWorkspace(button.dataset.workspaceTab);
function openPanels(mode='personal'){
 closeQuick();clearInput();document.exitPointerLock?.();
 panelMode=mode;workspacePage=mode==='station'?'station':'backpack';$('game').classList.add('show-panels');$('game').classList.toggle('station-panel',mode==='station');panelFocus=0;
 renderStation();renderEquipmentRequests();renderWorkspace();
 document.querySelector('.workspace-scroll').scrollTop=0;
 if(inputMode==='controller')focusPanel(0);
}
function closePanels(){
 if(panelMode==='station'&&state?.me.station)queue('exit_station');
 panelMode='personal';$('game').classList.remove('show-panels','station-panel');clearInput();renderStation();
}
$('panelClose').onclick=closePanels;$('playCharacter').onclick=()=>openPanels();
$('playSwap').onclick=()=>queue('swap_weapon');
$('assignBackup').onclick=()=>{if(selected)queue('assign_backup',{item:selected})};
$('favoriteSelected').onclick=()=>{if(selected)queue('toggle_favorite',{item:selected})};
function paintClass(){
 const paloma=$('ancestry').value==='Paloma';
 const descriptions={Warrior:'A durable frontline fighter with a sword and short sword.',Berserker:'Heavy axe strikes and high health, with a short sword in reserve.',Paladin:'A mace-wielding protector with radiant magic.',Rogue:'Quick dagger attacks and evasive shadow techniques.',Ranger:'Ranged bow attacks and a dagger for close quarters.',Wizard:'Deep mana reserves and a staff for rune spellcraft.',Sorcerer:'Elemental power and a staff, with a dagger as backup.',Warlock:'A scepter and life-draining magic.',Cleric:'Restorative magic and a mace for close combat.',Necromancer:'Grave magic and a scepter.',Summoner:'Conjures allies while wielding a staff.',Druid:'Nature magic and a staff.',Monk:'Gauntlet strikes and customizable martial sequences.',Spellsword:'A sword fighter with balanced magic and melee ability.'};
 $('classDescription').textContent=descriptions[$('cls').value]||'';
 $('ancestryFlavor').hidden=!paloma;
 $('ancestryFlavor').textContent=paloma?'⚠ MEME ANCESTRY — Paloma is deliberately terrible and is not intended for serious play. Health, mana, damage, movement speed and resource regeneration are reduced by 35%. No advantages. Aura: 0. Choose at your own risk.':'';
 let canvas=$('classPreview'),g=canvas.getContext('2d');g.clearRect(0,0,canvas.width,canvas.height);g.imageSmoothingEnabled=false;AetherRenderer.drawAsset(g,$('ancestry').value==='Random'?$('cls').value:$('ancestry').value==='Paloma'?'PalomaPlate:0':$('ancestry').value+':0',0,0,canvas.width,canvas.height)}
function paintCreation(){
 const stats={Warrior:[130,70,'Sword'],Berserker:[145,50,'Axe'],Paladin:[125,100,'Mace'],Rogue:[95,75,'Dagger'],Ranger:[100,90,'Bow'],Wizard:[85,150,'Staff'],Sorcerer:[90,140,'Staff'],Warlock:[100,125,'Scepter'],Cleric:[110,120,'Mace'],Necromancer:[90,135,'Scepter'],Summoner:[95,130,'Staff'],Druid:[105,115,'Staff'],Monk:[115,85,'Gauntlets'],Spellsword:[110,115,'Sword']};
 const profile=savedCharacters.find(p=>p.token===$('characterSlot').value),[hp,mana,kind]=stats[$('cls').value]||stats.Warrior;
 for(const id of ['creationBlade','creationPommel','creationGuard'])$(id).parentElement.hidden=!swordFamily({kind:profile?.weapon.kind||kind});
 const appearance={material:'Iron',palette:$('creationPalette').value,heraldry:$('creationHeraldry').value,trim:$('creationTrim').value,style:$('creationArmor').value,finish:$('creationFinish').value,guard:$('creationGuard').value,grip:$('creationGrip').value,blade_style:$('creationBlade').value,pommel_style:$('creationPommel').value,visual_parts:{breastplate:$('creationBreastplate').value,faceplate:$('creationFaceplate').value,head:$('creationHead').value,shoulders:$('creationShoulders').value,cape:$('creationCape').value}};
 for(const [id,slot,gear] of [['creationArmorPreview','armor',profile?.armor||appearance],['creationWeaponPreview','weapon',profile?.weapon||{...appearance,kind}]]){
   const canvas=$(id),ctx=canvas.getContext('2d');ctx.clearRect(0,0,canvas.width,canvas.height);ctx.imageSmoothingEnabled=false;
   AetherRenderer.previewEquipment(ctx,gear,slot,$('ancestry').value==='Random'?'Human':$('ancestry').value,0);
 }
 const factor=$('ancestry').value==='Paloma'?.65:1,talent=$('creationTalent').value;
 $('creationStats').textContent=(profile?'Saved level '+profile.level+' · ':'')+'Base HP '+Math.round((hp+(talent==='Vitality'?10:0))*factor)+' · Mana '+Math.round((mana+(talent==='Attunement'?10:0))*factor)+' · '+kind+(talent==='Resolve'?' · Reduced damage while guarding':'');
}
$('cls').onchange=$('ancestry').onchange=()=>{paintClass();paintCreation()};
for(const id of Object.keys(creationFields))$(id).onchange=paintCreation;
$('enter').disabled=true;AetherRenderer.loaded.then(async()=>{paintClass();paintCreation();await refreshCharacters();if(localStorage.aetherRoom){$('room').value=localStorage.aetherRoom;$('roomMode').value='resume';inspectRoom()}else generateRoom();$('enter').disabled=false});

$('listing').onclick=()=>queue('list',{item:selected,price:Number($('price').value)});
const powers={Warrior:'Shield Bash',Berserker:'Blood Fury',Paladin:'Radiant Oath',Rogue:'Shadowstep',Ranger:'Piercing Arrow',Wizard:'Glacial Sigil',Sorcerer:'Wildfire',Warlock:'Life Siphon',Cleric:'Restoration',Necromancer:'Grave Touch',Summoner:'Astral Familiar',Druid:'Thornbind',Monk:'Iron Palm',Spellsword:'Arcane Edge'};
function loadEditor(){let p=state.me;syncRunes();loadAppearance();$('spellName').value=p.spell_name||'';for(let i=1;i<=3;i++)$('link'+i).value=p.spell_links?.[i-1]||'Direct';$('styleName').value=p.style_name||'';for(let i=1;i<=4;i++)$('rune'+i).value=p.runes[i-1]||'';$('spellForm').value=p.spell_form;$('spellModifier').value=p.spell_modifier;$('stance').value=p.stance;$('technique').value=p.technique;$('profession').value=p.profession;for(let i=1;i<=4;i++){$('move'+i).value=p.style_moves[i-1]||(i===1?'Quick Strike':'');$('condition'+i).value=p.style_conditions?.[i-1]||'Always'}$('augmentation').value=p.augmentation;previewStyle();previewSpell()}
const runeStats={Flame:[24,15],Frost:[19,12],Storm:[28,20],Light:[16,10],Void:[31,24],Radiance:[23,16]};
const runeColors={Flame:'#f48150',Frost:'#85caff',Storm:'#b987f0',Light:'#f7d06c',Void:'#ad60df',Radiance:'#f4edd0'};
function previewSpell(){
 const forms={Bolt:[1,1,7,1],Cone:[.65,1.25,3.5,3],Nova:[.55,1.5,2.6,5]},mods={None:[1,1],Focus:[1.3,1.3],Lingering:[.85,1.25],Efficient:[.85,.72],Quickening:[.90,1.15]};
 const chosen=selectedRunes(),selected=chosen.map(r=>runeStats[r]),form=$('spellForm').value,modifier=$('spellModifier').value,rank=state?.me.circle_rank||1;
 for(let i=1;i<=3;i++){
   const el=$('link'+i);el.disabled=i>=chosen.length||!state?.me.circle_open;
   for(const option of el.options)option.disabled=(['Fork','Resonance'].includes(option.value)&&rank<3)||(option.value==='Resonance'&&chosen[i-1]!==chosen[i]);
   if(el.selectedOptions[0]?.disabled)el.value='Direct';
 }
 const links=selectedLinks(chosen),[scale,energy,reach,baseTargets]=forms[form];let [strength,extra]=mods[modifier],timing=1,targets=baseTargets;
 for(const link of links){const [power,cost,more,time]=runeLinkFactors[link];strength*=power;extra*=cost;targets=Math.min(6,targets+more);timing*=time}
 const signature=[form,modifier,...chosen].join(':')+(links.some(l=>l!=='Direct')?':'+links.join(','):'');
 const mastery=state?.me.mastery[signature]||0,expertise=Math.min(.2,mastery*.005);
 let cost=Math.ceil(Math.ceil(selected.reduce((n,r)=>n+r[1],0)*energy*extra)*(1-expertise)),cast=(modifier==='Quickening'?.12:.22+.04*(selected.length-1))*timing*(1-expertise);
 const p=state?.me;
 if(p&&['Wizard','Sorcerer','Warlock','Cleric','Druid','Necromancer','Summoner'].includes(p.cls))cost=Math.max(5,cost-3);
 if(p&&['Staff','Scepter'].includes(p.weapon.kind)&&['Dragon Scale','Lich Shard'].includes(p.weapon.material)){cost=Math.ceil(cost*(p.weapon.material==='Dragon Scale'?.8:.88));cast*=.85}
 if(p?.weapon.enchant==='Focus')cost=Math.ceil(cost*(1-.16*(p.weapon.word_modifier==='Potent'?1.3:p.weapon.word_modifier==='Efficient'?.85:1)));
 if(p?.weapon.word_modifier==='Efficient')cost=Math.ceil(cost*.9);
 $('spellPreview').textContent=Math.round(selected.reduce((n,r)=>n+r[0],0)*scale*strength)+' base damage · '+cost+' mana · '+Math.round(cast*1000)+' ms cast · '+reach+' reach · '+targets+' target(s)';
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
 const selected=selectedRunes(),links=selectedLinks(selected),colors={Direct:'#9f8a64',Amplify:'#ef9e62',Recycle:'#8bc8a4',Fork:'#af89e1',Resonance:'#f5d77f'};
 for(let i=0;i<links.length;i++){
   const a=-Math.PI/2+i*Math.PI*.5,b=a+Math.PI*.5;
   g.strokeStyle=colors[links[i]];g.lineWidth=2;g.beginPath();g.moveTo(c+Math.cos(a)*(i+1)*24,c+Math.sin(a)*(i+1)*24);g.lineTo(c+Math.cos(b)*(i+2)*24,c+Math.sin(b)*(i+2)*24);g.stroke();
 }
 g.strokeStyle='#d3b77a';g.beginPath();g.moveTo(c,c-7);g.lineTo(c+7,c);g.lineTo(c,c+7);g.lineTo(c-7,c);g.closePath();g.stroke();
}
for(const id of ['rune1','rune2','rune3','rune4','link1','link2','link3','spellForm','spellModifier'])$(id).onchange=previewSpell;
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
 const guide=$('glyphGuide'),oldGuide=guide.value;guide.replaceChildren();options('glyphGuide',known);if(known.includes(oldGuide))guide.value=oldGuide;
 for(const option of $('drawRing').options)option.disabled=Number(option.value)>p.circle_rank;
 if(Number($('drawRing').value)>p.circle_rank)$('drawRing').value='1';
 $('knownRunes').textContent='Discovered: '+known.join(', ');previewSpell();paintRunePad();

}
function previewStyle(){
 const choices=[1,2,3,4].filter(i=>$('move'+i).value);
 const aug=$('augmentation').value,descriptions={None:'No augmentation',Stonehide:'15% less incoming damage, 10% slower movement',Quickstep:'12% faster movement, 10% slower stamina regeneration',Emberheart:'15% more style damage and burning, +4 stamina per strike'};
 $('stylePreview').textContent=choices.map(i=>$('move'+i).value+' ['+$('condition'+i).value+'] ('+martialMoves[$('move'+i).value]+')').join(' → ')+' · '+descriptions[aug];
}
function syncStyle(){
 const p=state.me,slots=2+(p.martial_hits>=6?1:0)+(p.martial_hits>=15?1:0);
 $('styleProgress').textContent=p.training_open?'Slots '+slots+' / 4 · '+p.martial_hits+' landed melee attacks · Active: '+(p.style_name||p.style_moves.join(' → ')||'Default stance'):'Complete your first wave to unlock custom style training.';
 for(let i=1;i<=4;i++)$('condition'+i).disabled=$('move'+i).disabled=!p.training_open||i>slots;
 $('augmentation').disabled=!p.training_open||p.level<3;$('trainStyle').disabled=!p.training_open;
 $('augmentation').title='New augmentation requires level 3 and four materials';
 for(const option of $('styleSlot').options)option.textContent='Style '+option.value+(p.styles?.[option.value]?' · '+p.styles[option.value].name:'');
 for(const option of $('spellSlot').options)option.textContent='Slot '+option.value+(p.grimoire?.[option.value]?.name?' · '+p.grimoire[option.value].name:'');
 $('loadStyle').disabled=!p.styles?.[$('styleSlot').value];

}
function previewRecipe(){
 const p=state?.me,recipe=state?.recipes?.[$('recipe').value];if(!p||!recipe)return;
 let [specialty,ingredients,fallback]=recipe,cost={...ingredients};
 if(p.profession===specialty){let first=Object.keys(cost)[0];cost[first]=Math.max(1,cost[first]-1-Math.floor((p.profession_levels[specialty]||0)/15));fallback=Math.max(1,fallback-1)}
 $('ingredients').textContent=specialty+' · '+Object.entries(cost).map(([k,v])=>v+' '+k).join(', ')+' or '+fallback+' generic materials';
 const gear=p[$('craftSlot').value],name=$('recipe').value;
 $('recipeOutcome').textContent=['Steel','Silver','Obsidian','Enchant','Frost Ward','Repair'].includes(name)?name+' · '+gear.kind:name;
 paintWorkshopIcon('recipeIcon',name.includes('Potion')?'icon:'+name.replaceAll(' ',''):name==='Pack'||name==='Bag'?'icon:'+name:name==='Greatsword'||name==='Warhammer'?name:gear.kind==='Armor'?'Helm':weaponIcon(gear.kind));
 const stock=$('resourceStock'),stockKey=JSON.stringify([p.resources,p.tonics,p.materials,cost]);
 if(stock.dataset.key!==stockKey){
   stock.dataset.key=stockKey;stock.replaceChildren();
   for(const [key,qty] of Object.entries({...p.resources,materials:p.materials,...p.tonics})){
     const chip=document.createElement('span');chip.textContent=key.replaceAll('_',' ')+' × '+qty;
     if(cost[key]&&qty<cost[key])chip.className='low';stock.append(chip);
   }
 }
}
function weaponIcon(kind){return kind==='Short Sword'?'ArmingSword':kind==='Scepter'?'Staff':kind}
function itemName(i){return i.material+' '+i.kind+(i.affinity?' ('+i.affinity+')':'')+' · EP '+i.ep}
let mythicKey='';
function refreshMythic(){
 const stock=state.me.mythic_materials||{},key=JSON.stringify(stock);
 if(key===mythicKey)return;mythicKey=key;
 const list=$('mythicStock'),select=$('mythicRecipe'),previous=select.value;
 list.replaceChildren();select.replaceChildren();
 const forgeable=['DragonScale','DragonFang','DragonClaw','HydraScale','HydraFang','HydraClaw','ManticoreFang','ManticoreClaw','ManticoreStinger','PhylacteryShard'];
 for(const [material,count] of Object.entries(stock)){
   const [base,element]=material.split(':');
   const display=base.replace(/([a-z])([A-Z])/g,'$1 $2')+(element?' ('+element+')':'');
   const div=document.createElement('div');div.className='item';
   const icon=document.createElement('canvas');icon.width=32;icon.height=32;icon.className='itemIcon';div.append(icon);
   const label=document.createElement('span');label.textContent=display+' × '+count;div.append(label);list.append(div);
   const assetKey=base==='DragonScale'?(element==='Radiance'?'Radiant':element)+'Scale':base;
   AetherRenderer.loaded.then(()=>AetherRenderer.drawAsset(icon.getContext('2d'),assetKey,0,0,32,32));
   if(forgeable.includes(base))select.add(new Option(display,material));
 }
 if(!Object.keys(stock).length)list.textContent='Defeat mythic bosses to recover rare components.';
 if([...select.options].some(o=>o.value===previous))select.value=previous;
 $('forgeMythic').disabled=!select.options.length;
}
function row(parent,label,fn,button){let div=document.createElement('div');div.className='item';let span=document.createElement('span');span.textContent=label;div.append(span);if(button){let b=document.createElement('button');b.textContent=button;b.onclick=fn;div.append(b)}else div.onclick=fn;parent.append(div);return div}
function updateUI(){
 let p=state.me;
 const currentPortrait=p.ancestry.split(' / ')[0];if(currentPortrait!==portraitKey){portraitKey=currentPortrait;const paint=()=>{let g=$('portrait').getContext('2d');g.clearRect(0,0,96,108);g.imageSmoothingEnabled=false;AetherRenderer.drawAsset(g,currentPortrait+':0',0,0,96,108)};AetherRenderer.loaded.then(paint)}
 if(p.event!==lastEvent){lastEvent=p.event;flashType=p.animation;flash=performance.now()}
 syncRunes();syncStyle();previewRecipe();refreshComponents();refreshMythic();$('grimoire').textContent=Object.entries(p.grimoire).map(([slot,spell])=>slot+' · '+(spell.name?spell.name+' · ':'')+spell.runes.join('+')+' '+spell.form).join(' | ')||'No saved spell slots';$('attackFeedback').textContent=p.attack_feedback||'';
 const cooldown=(at)=>Math.max(0,Math.ceil(at-p.seen));
 $('powerStatus').textContent='Q '+powers[p.cls]+(cooldown(p.power_at)?' ('+cooldown(p.power_at)+'s)':' · Ready')+(p.secondary?' | E '+powers[p.secondary]+(cooldown(p.secondary_at)?' ('+cooldown(p.secondary_at)+'s)':' · Ready'):'')+' · Pebbles '+p.stones;
 $('themeDescription').textContent=state.hub?'Cathedral sanctuary · blue minimap markers are service stations · '+((state.gateways||[]).find(g=>g.available)?.encounter||'golden gate markers indicate the next expedition')+' '+((state.gateways||[]).find(g=>g.available)?.hint||''):(state.layout==='Pit'?'Walk near edges; sprinting into a chasm causes a fall. ':'')+(state.theme_description||'')+(state.encounter?' · Mythic hunt: '+state.encounter:'');
 $('playParty').textContent='Party '+(state.party?.members.length||1)+'/'+(state.party?.limit||4);
 $('status').textContent=state.hub?'Cathedral sanctuary':'Floor '+state.floor+' · '+state.theme+' · '+(state.layout||'Dungeon');
 $('mapLegend').textContent=state.hub?'Blue: stations · Gold: next gate':state.layout==='Pit'?'Dark crimson: chasm · Red: foes':'Explored map · Red: visible foes';
 for(const button of document.querySelectorAll('[data-spell-slot]')){
   const slot=button.dataset.spellSlot,spell=p.grimoire[slot];
   button.disabled=!spell;button.textContent=slot+' · '+(spell?(spell.name||spell.runes.join('+')):'Empty');
   button.setAttribute('aria-pressed',String(!!spell&&spell.runes.join(',')===p.runes.join(',')&&spell.form===p.spell_form&&spell.modifier===p.spell_modifier&&JSON.stringify(spell.links||[])===JSON.stringify(p.spell_links||[])));
 }
 $('usePotion').textContent='H · Heal × '+p.potions;$('usePotion').disabled=!p.potions;
 $('useGreaterPotion').textContent='J · Greater × '+p.greater_potions;$('useGreaterPotion').disabled=!p.greater_potions;
 $('activeWeapon').textContent=p.weapon.material+' '+p.weapon.kind;
 $('backupWeapon').textContent=p.backup_weapon.material+' '+p.backup_weapon.kind;
 paintGearIcon('activeIcon',p.weapon,p.ancestry);paintGearIcon('backupIcon',p.backup_weapon,p.ancestry);
 $('meters').innerHTML=[['HP',p.hp,p.maxhp,''],['Mana',p.mana,p.maxmana,'mana'],['Stamina',p.stamina,100,'stamina']].map(([n,v,m,cls])=>'<div class="resource-meter"><div class="resource-label"><span>'+n+'</span><span>'+Math.floor(v)+' / '+m+'</span></div><div class="meter '+cls+'"><i style="width:'+Math.max(0,Math.min(100,v/m*100))+'%"></i></div></div>').join('');
 $('notice').textContent=p.notice;
 $('playStatus').textContent=state.hub?(p.notice||'Explore the cathedral'):'Wave '+state.wave+' · '+state.enemies.length+' remaining · '+state.status+(p.notice?' · '+p.notice:'');
 $('playFeedback').textContent=(p.sprinting?'Sprinting · ':p.warding?'Ward · ':'')+(p.attack_feedback||'');
 if(!$('quickMenu').hidden)renderQuick();
 renderStation();renderEquipmentRequests();renderWorkspace();$('departShortcut').hidden=!state.safe;$('returnShortcut').hidden=!state.safe||state.hub;
 $('characterName').textContent=p.name+' · Level '+p.level;
 $('character').textContent=p.ancestry+' · '+p.cls+(p.secondary?' / '+p.secondary:'')+' · Generation '+p.generation+' · XP '+p.xp+' · '+p.profession+' '+p.skill+' · Gold '+p.gold+' · Bank '+state.bank+' · Materials '+p.materials;
 $('inventoryCapacity').textContent=p.items.length+' / '+state.capacity+' slots';
 $('relicStatus').textContent=p.relic?itemName(p.relic.item)+' · '+(p.relic.equipped?'Equipped':p.relic.awakened?'Awakened':'Dormant')+' · Worthiness '+p.worthiness+'/5 (level 3 required)':'No ancestral relic yet';
 let key=JSON.stringify([p.lineage,p.items,state.market,state.archive,state.orders,selected,state.capacity,p.profession,p.favorites,state.safe,p.weapon,p.backup_weapon,p.armor,p.equipment_escrow]);if(key===uiKey)return;uiKey=key;
 $('lineage').replaceChildren();for(const ancestor of [...p.lineage].reverse())row($('lineage'),'Gen '+ancestor.generation+' · '+ancestor.name+' · '+ancestor.ancestry+' · Lv '+ancestor.level+' · Wave '+ancestor.wave,()=>{});
 $('inventory').replaceChildren();if(!p.items.length)$('inventory').textContent='Empty';
 for(const i of p.items){let el=row($('inventory'),(p.favorites.includes(i.id)?'★ ':'')+itemName(i)+(p.equipment_escrow?.target===i.id?' · Reserved':''),()=>{selected=i.id;updateUI()});let icon=document.createElement('canvas');icon.width=30;icon.height=34;icon.className='itemIcon';el.prepend(icon);let g=icon.getContext('2d');g.imageSmoothingEnabled=false;AetherRenderer.loaded.then(()=>AetherRenderer.drawAsset(g,i.kind==='Armor'?'Helm':weaponIcon(i.kind),0,0,30,34));if(i.id===selected)el.classList.add('selected')}
 const cards=$('equipmentCards');cards.replaceChildren();
 for(const [gear,label] of [[p.weapon,'Active weapon'],[p.backup_weapon,'Backup weapon'],[p.armor,'Armor']]){
   const card=document.createElement('div');card.className='loadout-card';
   const icon=document.createElement('canvas');icon.width=50;icon.height=58;
   const info=document.createElement('div'),heading=document.createElement('small'),name=document.createElement('strong'),detail=document.createElement('span');
   heading.textContent=label;name.textContent=gear.material+' '+gear.kind;detail.textContent='EP '+gear.ep+' · Durability '+gear.durability+' · '+(gear.enchant||'None');
   info.append(heading,name,detail);card.append(icon,info);cards.append(card);
   AetherRenderer.loaded.then(()=>AetherRenderer.previewEquipment(icon.getContext('2d'),gear,gear.kind==='Armor'?'armor':'weapon',p.ancestry,0));
 }
 const picked=p.items.find(i=>i.id===selected);
 $('selectedName').textContent=picked?picked.material+' '+picked.kind:'Select equipment';
 $('selectedDescription').textContent=picked?'Evolution points: '+picked.ep+'\nDurability: '+picked.durability+'\nEnchantment: '+(picked.enchant||'None')+'\nTemper: '+(picked.temper||'Balanced')+(picked.affinity?'\nAffinity: '+picked.affinity:'')+(p.equipment_escrow?.target===picked.id?'\nReserved for specialist work':''):'Choose a backpack item to inspect its properties.';
 $('equipSelected').disabled=!state.safe||!picked;
 for(const button of document.querySelectorAll('[data-station-action]'))button.disabled=!picked||p.equipment_escrow?.target===picked.id;
 if(picked)paintGearIcon('selectedIcon',picked,p.ancestry);
 else{const icon=$('selectedIcon');delete icon.dataset.asset;icon.getContext('2d').clearRect(0,0,icon.width,icon.height)}
$('assignBackup').disabled=!state.safe||!picked||picked.kind==='Armor';$('favoriteSelected').disabled=!picked||picked.kind==='Armor';$('favoriteSelected').textContent=p.favorites.includes(selected)?'★ Remove favorite':'☆ Favorite selected';
 $('orders').replaceChildren();for(const order of state.orders){let mine=order.requester===p.public_id;row($('orders'),order.name+' · '+order.recipe+' ('+({weapon:'active weapon',backup_weapon:'other weapon',armor:'armor'}[order.slot]||order.slot)+')',()=>queue(mine?'cancel_order':'fulfill_order',{id:order.id}),mine?'Cancel':'Fulfill')}
 $('market').replaceChildren();for(const m of state.market)row($('market'),itemName(m.item)+' · '+m.price+' gold',()=>queue('buy',{item:m.id}),'Buy');
 $('archive').replaceChildren();for(const rec of state.archive){let d=rec.data;row($('archive'),rec.kind+' · '+d.name+' · '+(d.item?itemName(d.item):d.runes?d.runes.join(' + '):'wave '+d.wave),()=>queue('recover',{id:rec.id}),rec.kind==='Echo'&&!d.recovered?'Recover':null)}
}
let discoveryKey='',discovered=new Set();
function visibleOnMap(map,p,x,y){
 const dx=x-p.x,dy=y-p.y,n=Math.max(1,Math.ceil(Math.hypot(dx,dy)*4));
 for(let i=1;i<n;i++)if(!['.','O'].includes(map[Math.floor(p.y+dy*i/n)]?.[Math.floor(p.x+dx*i/n)]))return false;
 return true;
}
function minimap(){
 const m=$('minimap'),g=m.getContext('2d'),p=state.me,map=state.map;
 const key=$('room').value+':'+(state.hub?'cathedral':state.seed+':'+state.generator_version);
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
   g.fillStyle=map[y][x]==='#'?'#51483e':map[y][x]==='O'?'#381725':'#39323a';g.fillRect(ox+x*s,oy+y*s,s+.25,s+.25);
 }
 function marker(x,y,color){g.fillStyle=color;g.fillRect(ox+x*s-1.5,oy+y*s-1.5,3,3)}
 for(const station of state.stations||[])marker(station.x,station.y,'#70b7cf');
 for(const gate of state.gateways||[])marker(gate.x,gate.y,gate.available?'#eac76c':'#72675a');
 for(const e of state.enemies)if(Math.hypot(e.x-p.x,e.y-p.y)<5&&visibleOnMap(map,p,e.x,e.y))marker(e.x,e.y,'#b94442');
 for(const trap of state.traps||[])if(trap.state==='armed'&&discovered.has(Math.floor(trap.y)*cols+Math.floor(trap.x)))marker(trap.x,trap.y,'#af71eb');
 for(const chest of state.chests||[])if(discovered.has(Math.floor(chest.y)*cols+Math.floor(chest.x)))marker(chest.x,chest.y,chest.state==='closed'?'#bca15b':'#6f6250');
 for(const ally of state.others)marker(ally.x,ally.y,'#72b9b4');
 for(const ping of state.party?.pings||[]){const px=ox+ping.x*s,py=oy+ping.y*s;g.strokeStyle='#f5ca72';g.beginPath();g.arc(px,py,5,0,Math.PI*2);g.stroke();marker(ping.x,ping.y,'#f5ca72')}
 const x=ox+p.x*s,y=oy+p.y*s;g.fillStyle='#dec183';g.beginPath();g.moveTo(x+Math.cos(a)*4,y+Math.sin(a)*4);g.lineTo(x+Math.cos(a+2.4)*3,y+Math.sin(a+2.4)*3);g.lineTo(x+Math.cos(a-2.4)*3,y+Math.sin(a-2.4)*3);g.closePath();g.fill();
}
let rendered=0;
function draw(now=performance.now()){
 requestAnimationFrame(draw);
 pollController(now);
 if(!state||now-rendered<33)return;
 rendered=now;
 AetherRenderer.draw(ctx,state,a,now-flash,flashType,inputMode,true);
}

/* Quick-access menu. The network keeps running while a private overlay is open. */
const quickTabs=['favorites','inventory','spells','styles','expedition','party','controls'];
let quickTab='favorites',quickIndex=0,quickRows=[],quickKey='',partyDraft='';
const controls=[
 ['Move','W A S D','Left stick'],['Look / turn','Mouse / ← →','Right stick'],
 ['Attack (staff casts on controller)','Left mouse / Space','RT'],['Block or magical ward','C / right Shift','LT'],['Sprint (hold)','Left Shift','A'],
 ['Cast selected spell','F','D-pad ←'],['Class power','Q','D-pad →'],['Secondary power','E','Hold Y'],['Swap primary / backup','B','Tap Y'],
 ['Interact / open chest','G','D-pad ↑'],['Evade','R','B'],['Healing potion','H','D-pad ↓'],
 ['Greater potion','J','X → Favorites'],['Spell slots','1 / 2 / 3','Inventory → Spells'],
 ['Cycle stance','T','Right stick click'],['Throw pebble','X','Left stick click'],
 ['Favorites','Z','X'],['Inventory / scroll','I','LB / RB'],
 ['Expedition menu','Esc (after releasing mouse)','Menu / Start'],
 ['Controls','K','View / Back'],['Fullscreen','V / ⛶','⛶ (mouse or keyboard)'],
 ['Menu navigation','↑ ↓ / ← → tabs','LB / RB or D-pad ↑ ↓ · ← → tabs'],
 ['Crafting panels','Tab / mouse','D-pad ↑ ↓ focus · ← → adjust · A activate'],
 ['Activate / favorite / close','Enter / F / Esc','A / X / B']
];
function openQuick(tab){
 if(!state)return;
 if($('game').classList.contains('show-panels'))closePanels();
 clearInput();pending=pending.filter(entry=>!['attack','spell','power','secondary_power','dodge'].includes(entry.action));
 document.exitPointerLock?.();
 $('game').classList.remove('show-panels');
 $('quickMenu').hidden=false;setQuickTab(tab);
}
function closeQuick(){
 $('quickMenu').hidden=true;clearInput();document.activeElement?.blur();
}
function setQuickTab(tab){
 quickTab=tab;quickIndex=0;quickKey='';renderQuick();
 $('quickCard').focus?.();
}
function cycleQuickTab(direction){
 setQuickTab(quickTabs[(quickTabs.indexOf(quickTab)+direction+quickTabs.length)%quickTabs.length]);
}
function navigateQuick(direction){
 if(!quickRows.length){$('quickCard').scrollBy(0,direction*48);return}
 quickIndex=(quickIndex+direction+quickRows.length)%quickRows.length;
 $('quickCard').focus({preventScroll:true});markQuick(true);
}
function markQuick(scroll=false){
 const rows=$('quickRows').querySelectorAll('.quickRow');
 rows.forEach((row,index)=>row.classList.toggle('active',index===quickIndex));
 if(scroll)rows[quickIndex]?.scrollIntoView({block:'nearest'});
}
function activateQuick(){quickRows[quickIndex]?.run?.()}
function toggleQuickFavorite(){quickRows[quickIndex]?.toggle?.()}
function assignQuickBackup(){quickRows[quickIndex]?.backup?.()}
function quickAction(action,extra={}){
 queue(action,extra);closeQuick();
}
function renderQuick(){
 if(!state||$('quickMenu').hidden)return;
 if(quickTab==='party'&&document.activeElement?.id==='partyChatInput')return;
 const p=state.me,favorites=p.favorites||[];
 const key=JSON.stringify([quickTab,p.weapon,p.backup_weapon,p.active_weapon_slot,p.items,p.relic,p.potions,p.greater_potions,p.tonics,favorites,p.styles,p.style_name,p.grimoire,p.runes,p.spell_form,p.spell_modifier,state.safe,p.ready,p.hp<=0,quickTab==='expedition'&&state.hub?[Math.round(p.x),Math.round(p.y)]:null,quickTab==='controls'?[padState?.id,inputPreferences]:null,quickTab==='party'?[state.party?.leader,state.party?.limit,state.party?.chat,state.party?.members.map(m=>[m.id,m.name,m.cls,m.level,Math.ceil(m.hp),m.maxhp,m.online,m.ready])]:null]);
 if(key===quickKey)return;
 quickKey=key;
 const rows=$('quickRows');rows.replaceChildren();quickRows=[];
 $('quickTitle').textContent=quickTab[0].toUpperCase()+quickTab.slice(1);
 $('favoriteCount').textContent=(quickTab==='favorites'||quickTab==='inventory')?favorites.length+' / 8 favorites':'';
 document.querySelectorAll('[data-quick-tab]').forEach(b=>b.setAttribute('aria-current',String(b.dataset.quickTab===quickTab)));
 $('quickHint').textContent='↑ ↓ or LB / RB select · Enter / A activate · F / X favorite · ← → tabs · Esc / B close';
 if(quickTab==='party'){
   const party=state.party||{members:[],chat:[],limit:4};
   $('favoriteCount').textContent=$('room').value.toUpperCase()+' · '+party.members.length+'/'+party.limit;
   for(const member of party.members){
     const label=member.name+' · Lv '+member.level+' '+member.cls+' · '+Math.ceil(member.hp)+'/'+member.maxhp+' HP · '+(member.online?(member.ready?'Ready':'Active'):'Offline')+(member.id===party.leader?' · Leader':'')+(member.self?' · You':'');
     addQuickRow(label);rows.lastElementChild.classList.add('party-member');
   }
   addQuickRow('Copy invite code',()=>{navigator.clipboard?.writeText($('room').value.toUpperCase()).catch(()=>{});$('quickHint').textContent='Room code: '+$('room').value.toUpperCase()});
   if(state.safe)addQuickRow(state.me.ready?'Cancel ready':'Ready for expedition',()=>quickAction('start'));
   for(const ping of ['Ready!','Need healing','Need help','Regroup at entrance'])addQuickRow('Say: '+ping,()=>queue('party_message',{message:ping,ping:true}));
   const chat=document.createElement('div');chat.className='party-chat';
   for(const entry of party.chat){const line=document.createElement('p');line.textContent=entry.name+': '+entry.message;chat.append(line)}
   rows.append(chat);
   const compose=document.createElement('div');compose.className='row';const input=document.createElement('input');input.id='partyChatInput';input.maxLength=140;input.placeholder='Party message';input.value=partyDraft;input.oninput=()=>partyDraft=input.value;
   const send=document.createElement('button');send.textContent='Send';send.onclick=()=>{if(partyDraft.trim()){queue('party_message',{message:partyDraft});partyDraft='';input.value='';input.blur()}};
   input.onkeydown=e=>{if(e.key==='Enter'){e.preventDefault();send.click()}};compose.append(input,send);rows.append(compose);
   if(state.safe)addQuickRow('Leave expedition',leaveParty);
   $('quickHint').textContent='Share the room code with friends. All living connected members ready together. Chat stays within this room.';
   quickIndex=Math.min(quickIndex,quickRows.length-1);markQuick();return;
 }
 if(quickTab==='controls'){
   const sensitivity=value=>['Low','Medium','High'][value];
   addQuickRow('Controller turn sensitivity · '+sensitivity(inputSettings.controllerLook.indexOf(inputPreferences.controllerLook)),()=>cycleInputSetting('controllerLook'));
   addQuickRow('Controller dead zone · '+Math.round(inputPreferences.deadzone*100)+'%',()=>cycleInputSetting('deadzone'));
   addQuickRow('Mouse turn sensitivity · '+sensitivity(inputSettings.mouseLook.indexOf(inputPreferences.mouseLook)),()=>cycleInputSetting('mouseLook'));
   markQuick();
   const table=document.createElement('table');table.className='controlTable';
   for(const [index,values] of [['Action','Keyboard / mouse','Xbox controller'],...controls].entries()){
     const tr=document.createElement('tr');
     for(const value of values){const cell=document.createElement(index?'td':'th');cell.textContent=value;tr.append(cell)}
     table.append(tr);
   }
   rows.append(table);$('quickHint').textContent='Controller: '+(padState?.id||'Connect an Xbox-compatible controller and press a button.')+' · A / Enter changes sensitivity settings. Scroll the control list with the right stick or mouse. Gamepad access may require HTTPS or localhost. Use C or right Shift to guard in fullscreen; right-click guard is available only in windowed pointer-lock play outside Opera.';
   return;
 }
 if(quickTab==='spells'){
   for(const [slot,spell] of Object.entries(p.grimoire)){
     const active=spell.runes.join(',')===p.runes.join(',')&&spell.form===p.spell_form&&spell.modifier===p.spell_modifier&&JSON.stringify(spell.links||[])===JSON.stringify(p.spell_links||[]);
     addQuickRow('Slot '+slot+' · '+(spell.name?spell.name+' · ':'')+spell.runes.join(' + ')+' '+spell.form+(active?' · Active':''),()=>quickAction('select_spell',{slot}),null,false,'icon:'+spell.runes[0]);
   }
   quickIndex=Math.max(0,Math.min(quickIndex,quickRows.length-1));markQuick();
   return;
 }
 if(quickTab==='styles'){
   for(const [slot,style] of Object.entries(p.styles||{}))addQuickRow(slot+' · '+style.name+' · '+style.moves.join(' → '),()=>quickAction('select_style',{slot}),null,false,'Gauntlets');
   if(!quickRows.length)rows.textContent='Train a style at the sanctuary.';
   quickIndex=Math.max(0,Math.min(quickIndex,quickRows.length-1));markQuick();return;
 }
 const potionRows=[
   {id:'potion',label:'Healing potion · '+p.potions,icon:'icon:Potion',available:p.potions>0},
   {id:'greater_potion',label:'Greater potion · '+p.greater_potions,icon:'icon:GreaterPotion',available:p.greater_potions>0},
   ...Object.entries(p.tonics||{}).map(([id,count])=>({id,label:id.replaceAll('_',' ')+' · '+count,icon:'icon:Potion',available:count>0}))
 ];
 const relic=p.relic?.awakened&&!p.relic.equipped&&p.backup_weapon.id!==p.relic.item.id?p.relic.item:null;
 const weapons=[p.weapon,p.backup_weapon,...p.items.filter(i=>i.kind!=='Armor'),...(relic?[relic]:[])].map(i=>({
   id:i.id,label:itemName(i)+(i.id===p.relic?.item?.id?' · Ancestral relic':'')+(i.id===p.weapon.id?' · Active '+p.active_weapon_slot:i.id===p.backup_weapon.id?' · '+(p.active_weapon_slot==='primary'?'Backup':'Primary'):''),icon:weaponIcon(i.kind),available:true
 }));
 const favoritesSet=new Set(favorites);
 if(quickTab==='favorites'||quickTab==='inventory'){
   const all=[...weapons,...potionRows];
   const entries=quickTab==='favorites'?favorites.map(id=>all.find(e=>e.id===id)).filter(Boolean):all;
   for(const entry of entries){
     const favorited=favoritesSet.has(entry.id),isPotion=potionRows.some(r=>r.id===entry.id);
     const equip=()=>quickAction('activate_favorite',{item:entry.id});
     const toggle=()=>queue('toggle_favorite',{item:entry.id});
     let run;
     if(entry.available){
       if(favorited)run=equip;
       else if(isPotion)run=()=>quickAction(entry.id);
       else if(entry.id===p.weapon.id)run=undefined;
       else if(entry.id===p.backup_weapon.id)run=()=>quickAction('swap_weapon');
       else if(state.safe)run=entry.id===relic?.id?()=>quickAction('equip_relic'):()=>quickAction('equip',{item:entry.id});
     }
     const backup=quickTab==='inventory'&&state.safe&&p.items.some(i=>i.id===entry.id&&i.kind!=='Armor')?()=>queue('assign_backup',{item:entry.id}):null;
     addQuickRow(entry.label,run,toggle,favorited,entry.icon,backup);
   }
   if(!entries.length)rows.textContent='No favorites. Open Inventory and mark a weapon or potion with ★.';
   if(quickTab==='inventory'){
     for(const armor of p.items.filter(i=>i.kind==='Armor'))addQuickRow(itemName(armor),state.safe?()=>quickAction('equip',{item:armor.id}):undefined,null,false,'Helm');
     addQuickRow('Character & backpack',()=>openPanels());
     $('quickHint').textContent='Mark up to 8 weapons or potion types with ★. Favorited weapons can be swapped during combat after recovery. Empty potions stay bookmarked. Select a weapon and press B / Y or Set backup at the sanctuary.';
   }
 }else{
   if(state.safe){
     addQuickRow(p.ready?'Cancel ready':'Ready / enter next gate',()=>quickAction('start'));
     addQuickRow('Return to Cathedral',()=>quickAction('return_sanctuary'));
     if(state.hub){
       addQuickRow('Visit a cathedral station for restoration, banking or crafting');
       for(const station of state.stations||[]){
         const distance=Math.hypot(station.x-p.x,station.y-p.y);
         addQuickRow(station.title+' · '+distance.toFixed(1)+' away');
       }
     }
   } else addQuickRow('Wave in progress — clear the enemies to return');
   addQuickRow('Character & backpack',()=>openPanels());
   addQuickRow('Resume gameplay',closeQuick);
 }
 quickIndex=Math.max(0,Math.min(quickIndex,quickRows.length-1));markQuick();
}
function addQuickRow(label,run,toggle,favorited=false,icon,backup=null){
 const index=quickRows.length;quickRows.push({run,toggle,backup});
 const row=document.createElement('div');row.className='quickRow';
 if(icon){
   const canvas=document.createElement('canvas');canvas.width=32;canvas.height=36;
   const ctx=canvas.getContext('2d');ctx.imageSmoothingEnabled=false;
   AetherRenderer.loaded.then(()=>AetherRenderer.drawAsset(ctx,icon,0,0,32,36));row.append(canvas);
 }
 const primary=document.createElement('button');primary.className='primary';primary.textContent=label;primary.disabled=!run;
 primary.onclick=()=>{quickIndex=index;markQuick();run?.()};row.append(primary);
 if(toggle){
   const star=document.createElement('button');star.className='star';star.textContent=favorited?'★':'☆';
   star.setAttribute('aria-pressed',String(favorited));star.setAttribute('aria-label',(favorited?'Remove favorite: ':'Favorite: ')+label);
   star.onclick=()=>{quickIndex=index;markQuick();toggle()};row.append(star);
 }
 if(backup){const button=document.createElement('button');button.textContent='Set backup';button.onclick=()=>{quickIndex=index;backup()};row.append(button)}
 row.onclick=()=>{quickIndex=index;markQuick()};$('quickRows').append(row);
}
$('playParty').onclick=()=>openQuick('party');$('playFavorites').onclick=()=>openQuick('favorites');
$('playInventory').onclick=()=>openQuick('inventory');
$('playControls').onclick=()=>openQuick('controls');
$('quickClose').onclick=closeQuick;
$('quickCard').tabIndex=-1;
document.querySelectorAll('[data-quick-tab]').forEach(button=>button.onclick=()=>setQuickTab(button.dataset.quickTab));

function pollController(now){
 const dt=Math.min(.05,Math.max(0,(now-lastInputFrame)/1000));lastInputFrame=now;
 const sampled=controller.sample(now);
 padState=document.hasFocus()?sampled:null;
 if(!padState)return;
 const {edge,navigate}=padState;
 if(!state){
   const controls=[$('characterSlot'),$('name'),$('roomMode'),$('cls'),$('ancestry'),...Object.keys(creationFields).map($),$('room'),$('generateRoom'),$('enter')].filter(el=>!el.disabled&&el.getClientRects().length);
   const step=padState.inventoryStep||navigate;
   if(step){const index=controls.indexOf(document.activeElement);controls[(index<0?0:(index+step+controls.length)%controls.length)].focus()}
   if(edge(14)||edge(15))adjustPanel(edge(14)?-1:1);
   if(edge(0)&&document.activeElement?.matches('button'))document.activeElement.click();
   return;
 }
 if(Math.abs(padState.forward)+Math.abs(padState.strafe)+Math.abs(padState.look)>.05||padState.attack||padState.guard||padState.swapWeapon||padState.secondaryPower||Array.from({length:17},(_,i)=>edge(i)).some(Boolean))inputMode='controller';
 if(!$('quickMenu').hidden){
   if(edge(1)||edge(9)){closeQuick();return}
   if(edge(14))cycleQuickTab(-1);
   if(edge(15))cycleQuickTab(1);
   if(padState.inventoryStep)navigateQuick(padState.inventoryStep);
   if(navigate)navigateQuick(navigate);
   if(quickTab==='controls'&&Math.abs(padState.lookY)>.1)$('quickCard').scrollBy(0,padState.lookY*300*dt);
   if(edge(0))activateQuick();
   if(edge(2))toggleQuickFavorite();
   if(edge(3)){assignQuickBackup();controller.yStarted=null;controller.yLong=false}
   return;
 }
 if($('game').classList.contains('show-panels')){
   if(edge(1)||edge(9)){$('panelClose').click();return}
   if(padState.inventoryStep)focusPanel(padState.inventoryStep);
   if(navigate)focusPanel(navigate);
   if(edge(14)||edge(15))adjustPanel(edge(14)?-1:1);
   if(edge(0))activatePanel();
   return;
 }
 if(edge(9)){openQuick('expedition');return}
 if(edge(8)){openQuick('controls');return}
 if(padState.favorites){openQuick('favorites');return}
 if(padState.inventoryStep){openQuick('inventory');return}
 a+=padState.look*inputPreferences.controllerLook*dt;
 if(padState.swapWeapon)queue('swap_weapon');
 if(padState.secondaryPower)queue('secondary_power');
 for(const action of padState.gameplayActions)queue(action);

}

function panelControls(){
 return [...document.querySelectorAll('aside button,aside summary,aside select,aside input,aside .item')]
   .filter(el=>!el.disabled&&el.getClientRects().length&&getComputedStyle(el).visibility!=='hidden');
}
function focusPanel(direction){
 const controls=panelControls();
 if(!controls.length)return;
 const focused=controls.indexOf(document.activeElement);
 panelFocus=(Math.max(0,focused>=0?focused:Math.min(panelFocus,controls.length-1))+direction+controls.length)%controls.length;
 const el=controls[panelFocus];el.tabIndex=0;el.focus({preventScroll:true});el.scrollIntoView({block:'nearest'});
}
function adjustPanel(direction){
 const el=document.activeElement;
 if(el?.matches('select')){
   const options=[...el.options].filter(option=>!option.disabled);
   if(!options.length)return;
   const index=options.indexOf(el.selectedOptions[0]);
   el.value=options[(index+direction+options.length)%options.length].value;
   el.dispatchEvent(new Event('change',{bubbles:true}));
 }else if(el?.matches('input[type=number],input[type=range]')){
   direction>0?el.stepUp():el.stepDown();
   el.dispatchEvent(new Event('input',{bubbles:true}));
   el.dispatchEvent(new Event('change',{bubbles:true}));
 }
}
function activatePanel(){
 const el=document.activeElement;
 if(el?.matches('aside button,aside summary,aside .item,aside input[type=checkbox]'))el.click();
}

/* Optional pointer-drawn glyphs; dropdowns remain available to controller users. */
let runePadPoints=[],runePadDrawing=false;
function paintRunePad(){
 const canvas=$('runePad'),g=canvas.getContext('2d'),w=canvas.width,h=canvas.height;
 g.clearRect(0,0,w,h);g.fillStyle='#15131d';g.fillRect(0,0,w,h);
 const guide=AetherRunes.glyphs[$('glyphGuide').value];
 function path(points,color,width){
   if(!points?.length)return;g.strokeStyle=color;g.lineWidth=width;g.lineJoin='round';g.lineCap='round';
   g.beginPath();points.forEach(([x,y],i)=>i?g.lineTo(x*w,y*h):g.moveTo(x*w,y*h));g.stroke();
 }
 if(guide)path(guide.map(([x,y])=>[.15+x*.70,.10+y*.80]),'#51465c',3);
 path(runePadPoints,'#d5b986',4);
}
$('glyphGuide').onchange=()=>{runePadPoints=[];paintRunePad()};
function runePointer(e){
 const rect=$('runePad').getBoundingClientRect();
 return [Math.max(0,Math.min(1,(e.clientX-rect.left)/rect.width)),Math.max(0,Math.min(1,(e.clientY-rect.top)/rect.height))];
}
$('runePad').onpointerdown=e=>{
 if(!state?.me.circle_open)return;
 runePadDrawing=true;runePadPoints=[runePointer(e)];$('runePad').setPointerCapture(e.pointerId);paintRunePad();
};
$('runePad').onpointermove=e=>{
 if(!runePadDrawing||runePadPoints.length>=256)return;
 runePadPoints.push(runePointer(e));paintRunePad();
};
$('runePad').onpointerup=e=>{
 if(!runePadDrawing)return;runePadDrawing=false;
 runePadPoints.push(runePointer(e));
 const recognized=AetherRunes.recognize(runePadPoints,state.me.known_runes),ring=Number($('drawRing').value);
 if(recognized&&ring<=state.me.circle_rank){
   $('rune'+ring).value=recognized.rune;$('drawFeedback').textContent=recognized.rune+' inscribed on ring '+ring;previewSpell();
 }else $('drawFeedback').textContent='Glyph unclear. Trace the guide or choose a discovered rune from the ring selector.';
 paintRunePad();
};
$('runePad').onpointercancel=()=>{runePadDrawing=false;paintRunePad()};

// Cooperative workshop uses only authoritative equipment identities and recipe quotes.
function paintGearIcon(id,gear,ancestry){
 const canvas=$(id),key=JSON.stringify([gear,ancestry]);
 if(canvas.dataset.asset===key)return;
 canvas.dataset.asset=key;
 AetherRenderer.loaded.then(()=>{
   if(canvas.dataset.asset!==key)return;
   const ctx=canvas.getContext('2d');ctx.clearRect(0,0,canvas.width,canvas.height);ctx.imageSmoothingEnabled=false;
   AetherRenderer.previewEquipment(ctx,gear,gear.kind==='Armor'?'armor':'weapon',ancestry,0);
 });
}
function paintWorkshopIcon(id,key){
 const canvas=$(id);
 if(canvas.dataset.asset===key)return;
 canvas.dataset.asset=key;
 AetherRenderer.loaded.then(()=>{
   if(canvas.dataset.asset!==key)return;
   const ctx=canvas.getContext('2d');ctx.clearRect(0,0,canvas.width,canvas.height);ctx.imageSmoothingEnabled=false;
   AetherRenderer.drawAsset(ctx,key,0,0,canvas.width,canvas.height);
 });
}
function chooseOptions(id,entries){
 const input=$(id),previous=input.value;
 input.replaceChildren(...entries.map(([key,label])=>new Option(label,key)));
 if(entries.some(([key])=>key===previous))input.value=previous;
}
function requestItems(){
 const p=state.me,relic=p.relic?.item?.id;
 return [[p.weapon,'Active'],[p.backup_weapon,'Backup'],[p.armor,'Armor'],...p.items.map(i=>[i,'Backpack'])].filter(([i])=>i.id!==relic);
}
function requestFriends(){
 return state.others.filter(p=>p.hp>0&&((p.profession==='Smithing'&&p.station==='forge')||(p.profession==='Enchanting'&&p.station==='enchant')));
}
function requestOperations(){
 const gear=requestItems().find(([i])=>i.id===$('requestItem').value)?.[0];
 const friend=requestFriends().find(p=>p.public_id===$('requestFriend').value);
 if(!gear||!friend)return [];
 const recipes=Object.entries(state.equipment_recipes||{}).filter(([,r])=>r[0]===friend.profession).map(([name])=>['recipe:'+name,name]);
 if(friend.profession==='Smithing'&&gear.kind!=='Armor')recipes.push(...['Balanced','Keen','Enduring','Swift'].filter(v=>v!==(gear.temper||'Balanced')).map(v=>['temper:'+v,v+' temper']));
 if(friend.profession==='Enchanting')recipes.push(...(gear.kind==='Armor'?['Ward','Resolve','Flow']:['Ember','Frost Ward','Storm','Focus']).map(v=>['word:'+v,v+' inscription']));
 return recipes;
}
function updateRequestQuote(){
 if(!state?.hub)return;
 const gear=requestItems().find(([i])=>i.id===$('requestItem').value)?.[0],friend=requestFriends().find(p=>p.public_id===$('requestFriend').value);
 const [operation,value]=$('requestOperation').value.split(':');
 $('requestModifierLabel').hidden=operation!=='word';
 if(gear)paintWorkshopIcon('requestIcon',gear.kind==='Armor'?'Helm':weaponIcon(gear.kind));
 if(!friend||!gear||!value){
   $('requestCost').textContent='A smith or enchanter must be using their specialist station.';
   $('requestSend').disabled=true;return;
 }
 let cost={};
 if(operation==='recipe'){
   const [profession,ingredients]=state.equipment_recipes[value];cost={...ingredients};
   const first=Object.keys(cost)[0];cost[first]=Math.max(1,cost[first]-1-Math.floor((friend.profession_levels?.[profession]||0)/15));
 }else if(operation==='temper')cost={ore:2,coal:1};
 else cost={essence:$('requestModifier').value==='Potent'?3:2,crystal:1};
 const enough=Object.entries(cost).every(([key,qty])=>state.me.resources[key]>=qty);
 $('requestCost').textContent=Object.entries(cost).map(([key,qty])=>qty+' '+key+' ('+state.me.resources[key]+' owned)').join(' · ')+(enough?' · Supplies reserved on send':' · Insufficient ingredients');
 $('requestSend').disabled=!enough||!!Object.keys(state.me.order_escrow||{}).length;
}
function updateRequestOptions(){chooseOptions('requestOperation',requestOperations());updateRequestQuote()}
for(const id of ['requestItem','requestFriend'])$(id).onchange=updateRequestOptions;
for(const id of ['requestOperation','requestModifier'])$(id).onchange=updateRequestQuote;
$('requestSend').onclick=()=>{
 const [operation,value]=$('requestOperation').value.split(':');
 queue('request_equipment',{item:$('requestItem').value,recipient:$('requestFriend').value,operation,value,modifier:$('requestModifier').value});
};
let equipmentRequestKey='',equipmentFormKey='';
function renderEquipmentRequests(){
 const p=state.me,orders=state.equipment_orders||[];
 $('equipmentRequests').hidden=!state.hub;
 if(!state.hub)return;
 const outgoing=orders.filter(o=>o.requester===p.public_id),incoming=orders.filter(o=>o.recipient===p.public_id);
 $('requestForm').hidden=outgoing.length>0;
 const formKey=JSON.stringify([requestItems().map(([i,label])=>[i,label]),requestFriends().map(f=>[f.public_id,f.name,f.profession,f.profession_levels])]);
 if(formKey!==equipmentFormKey){
   equipmentFormKey=formKey;
   chooseOptions('requestItem',requestItems().map(([i,label])=>[i.id,label+' · '+itemName(i)]));
   chooseOptions('requestFriend',requestFriends().map(f=>[f.public_id,f.name+' · '+f.profession]));
   updateRequestOptions();
 }
 updateRequestQuote();
 const orderKey=JSON.stringify([orders,p.station,p.profession]);
 if(orderKey===equipmentRequestKey)return;
 equipmentRequestKey=orderKey;
 function fill(parent,list,mine){
   parent.replaceChildren();
   if(!list.length){parent.textContent=mine?'No pending equipment requests.':'No equipment waiting for your work.';return}
   for(const o of list){
     const card=document.createElement('div');card.className='order-card';
     const title=document.createElement('strong');title.textContent=(mine?'For '+o.recipient_name:'From '+o.owner_name)+' · '+o.label;card.append(title);
     const detail=document.createElement('small');detail.textContent=itemName(o.gear)+' · '+Object.entries(o.cost).map(([k,v])=>v+' '+k).join(', ')+' · Owner retains equipment';card.append(detail);
     const actions=document.createElement('div');actions.className='row';card.append(actions);
     function button(label,action,disabled=false){const b=document.createElement('button');b.textContent=label;b.disabled=disabled;b.onclick=()=>queue(action,{id:o.id});actions.append(b)}
     if(mine)button('Cancel and refund','cancel_equipment');
     else{
       button('Complete requested work','accept_equipment',p.station!==(o.profession==='Smithing'?'forge':'enchant')||p.profession!==o.profession);
       button('Decline and refund','reject_equipment');
     }
     parent.append(card);
   }
 }
 fill($('outgoingEquipment'),outgoing,true);fill($('incomingEquipment'),incoming,false);
}

requestAnimationFrame(draw);
