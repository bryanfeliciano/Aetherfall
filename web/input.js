/* Standard Xbox-style gamepad mapping. Browser Gamepad API; no native driver or dependency. */
(() => {
 const pressed=(pad,index)=>Boolean(pad?.buttons[index]?.pressed||pad?.buttons[index]?.value>.55);
 const axis=(pad,index,deadzone)=>{
   const value=pad?.axes[index]||0;
   return Math.abs(value)<=deadzone?0:Math.sign(value)*(Math.abs(value)-deadzone)/(1-deadzone);
 };
 class Controller {
   static canMouseGuard(fullscreen,userAgent,pointerLocked){
     return !fullscreen&&!/OPR\/|Opera\//i.test(userAgent||'')&&pointerLocked;
   }
   constructor(){this.previous=[];this.index=null;this.repeatAt=0;this.direction=0;this.deadzone=.20;this.yStarted=null;this.yLong=false}
   sample(now){
     let pads;
     try{pads=Array.from(navigator.getGamepads?.()||[])}catch{return null}
     const pad=pads.find(p=>p?.connected&&p.mapping==='standard'&&p.index===this.index)||pads.find(p=>p?.connected&&p.mapping==='standard');
     if(!pad){this.index=null;this.previous=[];this.direction=0;this.yStarted=null;this.yLong=false;return null}
     if(this.index!==pad.index){this.index=pad.index;this.previous=[];this.direction=0;this.yStarted=null;this.yLong=false}
     const current=Array.from({length:17},(_,i)=>pressed(pad,i));
     const readAxis=index=>axis(pad,index,this.deadzone);
     const forward=readAxis(1);
     const vertical=current[12]?-1:current[13]?1:Math.abs(forward)>.55?Math.sign(forward):0;
     let navigate=0;
     if(vertical&&(vertical!==this.direction||now>=this.repeatAt)){
       navigate=vertical;this.repeatAt=now+(vertical!==this.direction?300:110);
     }
     this.direction=vertical;
     const input={forward:-forward||0,strafe:readAxis(0),look:readAxis(2),lookY:readAxis(3),
       attack:current[7],guard:current[6],sprint:current[0],navigate,id:pad.id};
     // Keep the edge closure independent of the saved state after this sample.
     const old=this.previous;input.edge=i=>current[i]&&!old[i];
     input.favorites=input.edge(2);
     input.inventoryStep=Number(input.edge(5))-Number(input.edge(4));
     const actions={1:'dodge',10:'throw_pebble',11:'switch_stance',12:'interact',13:'potion',14:'spell',15:'power'};
     input.gameplayActions=Object.entries(actions).filter(([button])=>input.edge(Number(button))).map(([,action])=>action);
     input.swapWeapon=false;input.secondaryPower=false;
     if(input.edge(3)){this.yStarted=now;this.yLong=false}
     if(current[3]&&this.yStarted!==null&&!this.yLong&&now-this.yStarted>=400){
       this.yLong=true;input.secondaryPower=true;
     }
     if(!current[3]&&this.yStarted!==null){
       if(!this.yLong){if(now-this.yStarted>=400)input.secondaryPower=true;else input.swapWeapon=true}
       this.yStarted=null;this.yLong=false;
     }
     this.previous=current;
     return input;
   }
 }
 window.AetherController=Controller;
})();
