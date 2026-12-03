const $=id=>document.getElementById(id), c=$('view'),ctx=c.getContext('2d');let token=localStorage.aetherToken||'',state=null,a=0,busy=false,keys={},pending=null;const W=c.width,H=c.height,FOV=1.05;
async function api(action,extra={}){let res=await fetch('/api',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({action,token,room:$('room').value,...extra})});let j=await res.json();if(j.error)throw Error(j.error);return j}
$('enter').onclick=async()=>{try{let j=await api('join',{name:$('name').value,cls:$('cls').value});token=j.token;localStorage.aetherToken=token;$('join').style.display='none';$('game').style.display='block';state=await api('state');a=state.me.a;updateUI();minimap();draw();}catch(e){$('error').textContent=e.message}};
window.onkeydown=e=>{if(e.target.matches('input,select'))return;keys[e.code]=true;if(state&&['Space','ArrowLeft','ArrowRight'].includes(e.code))e.preventDefault();if(!e.repeat&&e.code==='Space')queue('attack');if(!e.repeat&&e.code==='KeyF')queue('spell')};window.onkeyup=e=>keys[e.code]=false;window.onblur=()=>keys={};c.onclick=()=>{if(document.pointerLockElement===c)queue('attack');else c.requestPointerLock?.()};document.addEventListener('mousemove',e=>{if(document.pointerLockElement===c)a+=e.movementX*.003});document.querySelectorAll('[data-act]').forEach(b=>b.onclick=()=>queue(b.dataset.act,{item:selected}));
setInterval(async()=>{if(!state||busy)return;busy=true;try{a+=((keys.ArrowRight?1:0)-(keys.ArrowLeft?1:0))*.11;let f=(keys.KeyW?1:0)-(keys.KeyS?1:0),s=(keys.KeyD?1:0)-(keys.KeyA?1:0);let act=pending;pending=null;state=await api('move',{a,dx:Math.cos(a)*f-Math.sin(a)*s,dy:Math.sin(a)*f+Math.cos(a)*s,guard:!!keys.ShiftLeft});if(act)state=await api(act.action,act.extra);updateUI();minimap();$('error').textContent='';}catch(e){$('error').textContent=e.message}finally{busy=false}},65);
const classes=['Warrior','Berserker','Paladin','Rogue','Ranger','Wizard','Sorcerer','Warlock','Cleric','Necromancer','Summoner','Druid','Monk','Spellsword'];
let selected=null,flash=0,uiKey='';
function queue(action,extra={}){pending={action,extra};if(action==='attack'||action==='spell')flash=performance.now()}
function options(id,values){for(const value of values)$(id).add(new Option(value||'—',value))}
options('cls',classes);options('multiclass',classes);
for(let i=1;i<=3;i++)options('rune'+i,[...(i===1?[]:['']),'Flame','Frost','Storm','Light']);
const cosmetics={trim:['Bronze','Silver','Gold'],palette:['Ash','Crimson','Azure'],heraldry:['None','Sun','Raven'],guard:['Cross','Ring','Wing'],grip:['Leather','Cloth'],finish:['Matte','Polished']};
for(const [key,values] of Object.entries(cosmetics)){let el=document.createElement('select');el.id=key;el.title=key;$('cosmetics').append(el);options(key,values)}
$('professionSave').onclick=()=>queue('profession',{value:$('profession').value});
$('craft').onclick=()=>queue('craft',{value:$('recipe').value});
$('spellSave').onclick=()=>queue('spellbook',{runes:[1,2,3].map(i=>$('rune'+i).value).filter(Boolean)});
$('stanceSave').onclick=()=>queue('stance',{value:$('stance').value,technique:$('technique').value});
$('multiSave').onclick=()=>queue('multiclass',{value:$('multiclass').value});
$('appearance').onclick=()=>queue('appearance',{slot:$('slot').value,...Object.fromEntries(Object.keys(cosmetics).map(k=>[k,$(k).value]))});
$('listing').onclick=()=>queue('list',{item:selected,price:Number($('price').value)});
function itemName(i){return i.material+' '+i.kind+' · EP '+i.ep}
function row(parent,label,fn,button){let div=document.createElement('div');div.className='item';let span=document.createElement('span');span.textContent=label;div.append(span);if(button){let b=document.createElement('button');b.textContent=button;b.onclick=fn;div.append(b)}else div.onclick=fn;parent.append(div);return div}
function updateUI(){
 let p=state.me; $('status').textContent='Wave '+state.wave+' | '+state.status+' | '+state.enemies.length+' remaining | '+(state.others.length+1)+' adventurers';
 $('meters').innerHTML=[['HP',p.hp,p.maxhp,''],['Mana',p.mana,p.maxmana,'mana'],['Stamina',p.stamina,100,'stamina']].map(([n,v,m,cls])=>n+' '+Math.floor(v)+' / '+m+'<div class="meter '+cls+'"><i style="width:'+Math.max(0,Math.min(100,v/m*100))+'%"></i></div>').join('');
 $('notice').textContent=p.notice;
 $('safe').style.display=state.safe?'block':'none';
 $('character').textContent=p.name+' · '+p.ancestry+' · Gen '+p.generation+' · '+p.cls+(p.secondary?' / '+p.secondary:'')+' Lv '+p.level+' · XP '+p.xp+' | Gold '+p.gold+' | Bank '+state.bank+' | Materials '+p.materials+' | '+p.profession+' '+p.skill+' | '+itemName(p.weapon)+' | Armor '+p.armor.material+' | Durability '+p.weapon.durability+' | '+p.runes.join(' + ')+' | '+p.stance+' '+p.technique+(p.relic?' | Relic '+(p.relic.awakened?'awakened':'dormant'):'')+(p.ready?' | Ready':'');
 let key=JSON.stringify([p.items,state.market,state.archive,selected,state.capacity]);if(key===uiKey)return;uiKey=key;
 $('inventory').replaceChildren();if(!p.items.length)$('inventory').textContent='Empty';
 for(const i of p.items){let el=row($('inventory'),itemName(i),()=>{selected=i.id;updateUI()});if(i.id===selected)el.classList.add('selected')}
 $('market').replaceChildren();for(const m of state.market)row($('market'),itemName(m.item)+' · '+m.price+' gold',()=>queue('buy',{item:m.id}),'Buy');
 $('archive').replaceChildren();for(const rec of state.archive){let d=rec.data;row($('archive'),rec.kind+' · '+d.name+' · '+(d.item?itemName(d.item):d.runes?d.runes.join(' + '):'wave '+d.wave),()=>queue('recover',{id:rec.id}),rec.kind==='Echo'&&!d.recovered?'Recover':null)}
}
const cache=new Map();
function sprite(kind,dir=0,frame=0,armor={}){
 let key=JSON.stringify([kind,dir,frame,armor.palette,armor.trim,armor.heraldry]);if(cache.has(key))return cache.get(key);
 let b=document.createElement('canvas');b.width=32;b.height=48;let g=b.getContext('2d');
 function r(x,y,w,h,col){g.fillStyle=col;g.fillRect(x,y,w,h)}
 let enemy=kind!=='ally',bone=kind==='Warden'?'#c2a575':kind==='Stalker'?'#9da987':'#c9c0a5',metal=armor.palette==='Crimson'?'#873e43':armor.palette==='Azure'?'#426b87':'#78838d',trim=armor.trim==='Gold'?'#d5aa58':armor.trim==='Silver'?'#d0d4d8':'#a88150';
 let step=frame?2:0,side=dir===2||dir===6,back=dir>=3&&dir<=5;
 r(10,3,12,12,'#252328');r(11,4,10,10,enemy?bone:metal);r(13,7,6,2,'#ebe2cf');
 if(!back){r(side?15:12,9,2,2,'#30222a');if(!side)r(18,9,2,2,'#30222a')}
 r(9,15,14,2,trim);r(11,17,10,17,enemy?'#51463c':metal);
 for(let y=18;y<30;y+=4){r(11,y,10,2,enemy?bone:trim)}
 r(5,17,5,16,enemy?bone:metal);r(22,17,5,15,enemy?bone:metal);
 r(9,33,6,10-step,enemy?bone:metal);r(17,33,6,10+step,enemy?bone:metal);
 r(8,41-step,8,5,'#433b38');r(17,41+step,8,5,'#433b38');r(9,31,14,3,trim);
 if(armor.heraldry==='Sun')r(14,21,4,4,'#e2bc56');if(armor.heraldry==='Raven')r(14,21,5,2,'#1b171d');
 if(kind==='Warden'){r(7,2,3,8,trim);r(22,2,3,8,trim);r(4,15,24,3,trim)}
 if(cache.size>240)cache.clear();cache.set(key,b);return b;
}
function minimap(){let m=$('minimap'),g=m.getContext('2d'),s=6;g.fillStyle='#17141a';g.fillRect(0,0,m.width,m.height);state.map.forEach((row,y)=>[...row].forEach((v,x)=>{g.fillStyle=v==='#'?'#51483e':'#29252b';g.fillRect(x*s,y*s,s,s)}));for(const e of state.enemies){g.fillStyle='#b94442';g.fillRect(e.x*s-1,e.y*s-1,3,3)}g.fillStyle='#dec183';g.fillRect(state.me.x*s-2,state.me.y*s-2,4,4)}
let rendered=0;function draw(now=performance.now()){requestAnimationFrame(draw);if(!state||now-rendered<33)return;rendered=now;let p=state.me;ctx.fillStyle='#25212a';ctx.fillRect(0,0,W,H/2);ctx.fillStyle='#39302b';ctx.fillRect(0,H/2,W,H/2);for(let y=H/2+8;y<H;y+=Math.max(4,(y-H/2)*.18)){ctx.fillStyle='#211e1b';ctx.fillRect(0,y,W,1)}let z=[];for(let x=0;x<W;x+=2){let ang=a+(x/W-.5)*FOV,dx=Math.cos(ang),dy=Math.sin(ang),mx=Math.floor(p.x),my=Math.floor(p.y),sx=dx<0?-1:1,sy=dy<0?-1:1,tx=Math.abs(1/(dx||1e-9)),ty=Math.abs(1/(dy||1e-9)),nx=(dx<0?p.x-mx:mx+1-p.x)*tx,ny=(dy<0?p.y-my:my+1-p.y)*ty,d=0;for(let k=0;k<64;k++){if(nx<ny){d=nx;nx+=tx;mx+=sx}else{d=ny;ny+=ty;my+=sy}if(state.map[my]?.[mx]!=='.')break}let xx=p.x+dx*d,yy=p.y+dy*d;let depth=d*Math.cos(ang-a);z[x]=z[x+1]=depth;let h=Math.min(H*3,H/depth),u=Math.floor((Math.abs(xx%1)<.06?yy:xx)*8)%8,shade=Math.max(.18,1-depth*.075);for(let j=0;j<h;j+=Math.max(2,h/12)){let mortar=(Math.floor(j/(h/12))%3===0||u===0),v=Math.floor((mortar?53:112)*shade);ctx.fillStyle=`rgb(${v},${Math.floor(v*.85)},${Math.floor(v*.69)})`;ctx.fillRect(x,H/2-h/2+j,2,Math.max(2,h/12))}}
let objects=[...state.enemies.map(e=>({...e,img:sprite(e.kind,Math.round((((e.a-a+Math.PI*4)%(Math.PI*2))/(Math.PI*2))*8)%8,Math.floor(performance.now()/240)%2)})),...state.others.filter(e=>e.hp>0).map(e=>({...e,img:sprite('ally',Math.round((((e.a-a+Math.PI*4)%(Math.PI*2))/(Math.PI*2))*8)%8,Math.floor(performance.now()/240)%2,e.armor)}))].map(e=>({...e,d:Math.hypot(e.x-p.x,e.y-p.y),ang:(Math.atan2(e.y-p.y,e.x-p.x)-a+Math.PI*101)%(Math.PI*2)-Math.PI})).sort((a,b)=>b.d-a.d);for(let e of objects){let depth=e.d*Math.cos(e.ang);if(depth<=.1||Math.abs(e.ang)>1)continue;let h=Math.min(400,H/depth*.8),w=h*2/3,x=W*(.5+e.ang/FOV)-w/2,y=H/2-h/2;for(let i=0;i<w;i+=2){let sx=Math.floor(x+i);if(sx>=0&&sx<W&&depth<z[sx])ctx.drawImage(e.img,i/w*32,0,Math.max(.1,64/w),48,sx,y,2,h)}}ctx.fillStyle='#d6c3a0';ctx.fillRect(W/2-4,H/2,8,1);ctx.fillRect(W/2,H/2-4,1,8);let elapsed=performance.now()-flash, swing=elapsed<350?Math.sin(elapsed/350*Math.PI)*-90:0;
ctx.save();ctx.translate(W*.78+swing,H+16);ctx.rotate(-.22+swing*.012);let gear=p.weapon;ctx.fillStyle=gear.material==='Obsidian'?'#3e3549':gear.material==='Silver'?'#c8d6df':'#879199';ctx.beginPath();ctx.moveTo(-10,-45);ctx.lineTo(-10,-180);ctx.lineTo(0,-203);ctx.lineTo(10,-180);ctx.lineTo(10,-45);ctx.fill();ctx.fillStyle='#c8c4b1';ctx.fillRect(3,-178,3,125);ctx.fillStyle=gear.trim==='Gold'?'#d6b759':gear.trim==='Silver'?'#d4d5dc':'#987445';ctx.fillRect(-24,-51,48,8);if(gear.guard==='Ring'){ctx.strokeStyle=ctx.fillStyle;ctx.lineWidth=5;ctx.beginPath();ctx.arc(0,-34,19,0,Math.PI);ctx.stroke()}ctx.fillStyle=gear.grip==='Cloth'?'#9e8879':'#4d3528';ctx.fillRect(-7,-43,14,43);ctx.fillStyle='#977b63';ctx.fillRect(-14,-29,28,27);if(gear.enchant!=='None'){ctx.fillStyle='#e38135';ctx.fillRect(0,-150,2,80)}ctx.restore()}
