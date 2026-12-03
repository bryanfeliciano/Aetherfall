/* Exercise the standard Gamepad mapping in Node without a physical controller. */
const assert=require('node:assert/strict');
global.window=global;
const pad={index:0,connected:true,mapping:'standard',id:'Test Xbox pad',axes:[0,0,0,0],
 buttons:Array.from({length:17},()=>({pressed:false,value:0}))};
Object.defineProperty(global,'navigator',{value:{getGamepads:()=>[pad]},configurable:true});
require('../web/input.js');
const controller=new AetherController();
function button(index,value){pad.buttons[index]={pressed:!!value,value}}
assert.equal(controller.sample(0).forward,0);
pad.axes=[.1,-.6,.6,0];
let input=controller.sample(20);
assert.equal(input.strafe,0);
assert.ok(Math.abs(input.forward-.5)<1e-9);
assert.ok(Math.abs(input.look-.5)<1e-9);
button(7,1);button(6,1);button(0,1);
input=controller.sample(40);
assert.equal(input.attack,true);assert.equal(input.guard,true);assert.equal(input.edge(0),true);
assert.equal(controller.sample(60).edge(0),false);
button(0,0);controller.sample(80);button(0,1);
assert.equal(controller.sample(100).edge(0),true);
pad.axes=[0,0,0,0];button(12,1);
assert.equal(controller.sample(120).navigate,-1);
assert.equal(controller.sample(200).navigate,0);
assert.equal(controller.sample(420).navigate,-1);
assert.equal(controller.sample(530).navigate,-1);
button(12,0);button(13,1);
assert.equal(controller.sample(550).navigate,1);
pad.connected=false;assert.equal(controller.sample(570),null);
pad.connected=true;assert.equal(controller.sample(590).edge(13),true);
pad.mapping='';assert.equal(controller.sample(610),null);
Object.defineProperty(global,'navigator',{value:{getGamepads(){throw new Error('Unavailable')}},configurable:true});
assert.equal(controller.sample(630),null);
console.log('Controller mapping tests passed (axes, dead zones, hold, edges, repeat, disconnect and unavailable API).');
