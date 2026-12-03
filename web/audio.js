/* Procedural, low-bandwidth dungeon ambience and positional footsteps. */
(() => {
 const mass={Warrior:1.15,Berserker:1.35,Paladin:1.4,Rogue:.65,Ranger:.78,Wizard:.7,Sorcerer:.73,Warlock:.8,Cleric:.95,Necromancer:.8,Summoner:.8,Druid:.9,Monk:.72,Spellsword:1.1};
 let ac,master,noise,enabled=true,volume=.48,last=null,steps=new Map(),nextDrip=0,nextCrackle=0,voices=0;
 try{enabled=localStorage.getItem('aetherSound')!=='off';volume=Math.max(0,Math.min(1,Number(localStorage.getItem('aetherVolume')??.48)))}catch{}
 function start(){
   if(ac){ac.resume().catch(()=>{});return}
   const Context=window.AudioContext||window.webkitAudioContext;if(!Context)return;
   try{
     ac=new Context();master=ac.createGain();master.gain.value=enabled?volume:0;master.connect(ac.destination);
     noise=ac.createBuffer(1,ac.sampleRate,ac.sampleRate);const d=noise.getChannelData(0);
     for(let i=0;i<d.length;i++)d[i]=Math.random()*2-1;
     ac.resume().catch(()=>{});
   }catch{}
 }
 function settings(on,v){enabled=on;volume=v;try{localStorage.setItem('aetherSound',on?'on':'off');localStorage.setItem('aetherVolume',String(v))}catch{}if(master)master.gain.setTargetAtTime(on?v:0,ac.currentTime,.04)}
 function output(gain,pan){
   const node=ac.createGain();node.gain.value=gain;
   if(ac.createStereoPanner){const p=ac.createStereoPanner();p.pan.value=Math.max(-1,Math.min(1,pan));node.connect(p);p.connect(master);node.release=()=>{node.disconnect();p.disconnect()}}
   else {node.connect(master);node.release=()=>node.disconnect()}
   return node;
 }
 function tone(freq,end,duration,gain,pan=0,type='sine'){
   if(!ac||!enabled||voices>=16)return;voices++;
   const t=ac.currentTime,osc=ac.createOscillator(),out=output(gain,pan);
   osc.type=type;osc.frequency.setValueAtTime(freq,t);osc.frequency.exponentialRampToValueAtTime(Math.max(18,end),t+duration);
   out.gain.setValueAtTime(.001,t);out.gain.exponentialRampToValueAtTime(Math.max(.001,gain),t+.012);out.gain.exponentialRampToValueAtTime(.001,t+duration);
   osc.connect(out);osc.onended=()=>{voices--;osc.disconnect();out.release()};osc.start();osc.stop(t+duration+.01);
 }
 function hiss(freq,duration,gain,pan=0){
   if(!ac||!enabled||voices>=16)return;voices++;
   const src=ac.createBufferSource(),filter=ac.createBiquadFilter(),out=output(gain,pan),t=ac.currentTime;
   src.buffer=noise;filter.type='bandpass';filter.frequency.value=freq;filter.Q.value=.8;
   out.gain.setValueAtTime(Math.max(.001,gain),t);out.gain.exponentialRampToValueAtTime(.001,t+duration);
   src.connect(filter);filter.connect(out);src.onended=()=>{voices--;src.disconnect();filter.disconnect();out.release()};src.start(t,Math.random()*.4);src.stop(t+duration);
 }
 function footstep(hero,pan=0,gain=1){
   const heavy=(mass[hero.cls]||1)*(hero.armor?.style==='Cloth'?.72:1.12)*(hero.ancestry?.startsWith('Paloma')?1.7:1);
   tone(110/Math.sqrt(heavy),35,.10,.09*gain*Math.min(1.4,heavy),pan,'triangle');
   hiss(400/Math.sqrt(heavy),.065,.045*gain,pan);
   if(hero.armor?.style!=='Cloth'&&heavy>.9)hiss(2300,.04,.012*gain,pan);
 }
 function tick(state,angle,props){
   if(!ac||ac.state!=='running'||!enabled)return;const now=performance.now(),p=state.me;
   const party=[p,...state.others.filter(x=>x.hp>0)];
   for(const hero of party){
     const id=hero===p?'self':hero.public_id||hero.name+':'+hero.cls,prior=steps.get(id);
     if(prior&&hero.hp>0){
       const distance=Math.hypot(hero.x-prior.x,hero.y-prior.y);
       if(distance<1)prior.travel+=distance;else prior.travel=0;
       const stride=hero.ancestry?.startsWith('Paloma')?.43:.75;
       if(prior.travel>=stride){
         prior.travel%=stride;
         const d=Math.hypot(hero.x-p.x,hero.y-p.y);
         if(d<9)footstep(hero,hero===p?0:Math.sin(Math.atan2(hero.y-p.y,hero.x-p.x)-angle),hero===p?1:Math.max(.06,.7/(1+d*.45)));
       }
       prior.x=hero.x;prior.y=hero.y;
     }else steps.set(id,{x:hero.x,y:hero.y,travel:0});
   }
   if(steps.size>12)steps.clear();
   if(now>nextDrip){nextDrip=now+1800+Math.random()*4500;const damp=['Scholastic Undercroft','Serpent Cistern','Glacial Catacombs'].includes(state.theme);if(Math.random()<(damp?.9:.45))tone(820+Math.random()*500,280,.16,.025,Math.random()*1.4-.7)}
   if(now>nextCrackle){nextCrackle=now+180+Math.random()*450;const lights=props.filter(x=>['Torch','SerpentTorch','Brazier','Forge','Cauldron'].includes(x.kind));let near=lights.sort((a,b)=>Math.hypot(a.x-p.x,a.y-p.y)-Math.hypot(b.x-p.x,b.y-p.y))[0];if(near){let d=Math.hypot(near.x-p.x,near.y-p.y);if(d<7)hiss(900+Math.random()*2400,.06,.023/(1+d*.3),Math.sin(Math.atan2(near.y-p.y,near.x-p.x)-angle))}}
   if(last&&last.seed===state.seed){
     if(p.event!==last.event){if(p.animation==='spell')tone(220,750,.22,.055,0,'sine');else hiss(1250,.12,.045)}
     if(p.hp<last.hp){tone(90,45,.12,.07);hiss(250,.09,.025)}
     if(p.attack_feedback?.includes('damage')&&p.attack_feedback!==last.feedback)hiss(850,.08,.055);
   }
   last={seed:state.seed,event:p.event,hp:p.hp,feedback:p.attack_feedback};
 }
 window.AetherAudio={start,tick,settings,get enabled(){return enabled},get volume(){return volume}};
})();
