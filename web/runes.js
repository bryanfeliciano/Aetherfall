/* Single-stroke fictional glyph recognition. Input remains a selected known rune. */
(() => {
 const glyphs={
   Flame:[[.12,.9],[.32,.28],[.52,.65],[.73,.08],[.9,.9]],
   Frost:[[.1,.2],[.9,.2],[.1,.8],[.9,.8]],
   Storm:[[.25,.05],[.8,.05],[.4,.48],[.75,.48],[.25,.95]],
   Light:[[.5,.05],[.85,.2],[.98,.5],[.85,.8],[.5,.95],[.15,.8],[.02,.5],[.15,.2],[.5,.05]],
   Void:[[.5,.04],[.94,.5],[.5,.96],[.06,.5],[.5,.04]],
   Radiance:[[.5,.02],[.65,.36],[.98,.36],[.72,.60],[.82,.95],[.5,.74],[.18,.95],[.28,.6],[.02,.36],[.35,.36],[.5,.02]]
 };
 function normalize(points){
   if(!Array.isArray(points)||points.length<2)return null;
   const minX=Math.min(...points.map(p=>p[0])),maxX=Math.max(...points.map(p=>p[0]));
   const minY=Math.min(...points.map(p=>p[1])),maxY=Math.max(...points.map(p=>p[1]));
   const scale=Math.max(maxX-minX,maxY-minY);if(scale<.01)return null;
   const p=points.map(([x,y])=>[(x-(minX+maxX)/2)/scale,(y-(minY+maxY)/2)/scale]);
   const distances=[0];for(let i=1;i<p.length;i++)distances.push(distances[i-1]+Math.hypot(p[i][0]-p[i-1][0],p[i][1]-p[i-1][1]));
   const total=distances.at(-1);if(total<.1)return null;
   const out=[];let index=1;
   for(let i=0;i<32;i++){
     const target=total*i/31;
     while(index<p.length-1&&distances[index]<target)index++;
     const span=distances[index]-distances[index-1],t=span?(target-distances[index-1])/span:0;
     out.push([p[index-1][0]+(p[index][0]-p[index-1][0])*t,p[index-1][1]+(p[index][1]-p[index-1][1])*t]);
   }
   return out;
 }
 const templates=Object.fromEntries(Object.entries(glyphs).map(([k,v])=>[k,normalize(v)]));
 function recognize(points,allowed=Object.keys(glyphs)){
   const path=normalize(points);if(!path)return null;
   let best=null,error=Infinity;
   for(const rune of allowed){
     const template=templates[rune];if(!template)continue;
     for(const reverse of [false,true]){
       const distance=Math.sqrt(path.reduce((n,p,i)=>{const q=template[reverse?31-i:i];return n+(p[0]-q[0])**2+(p[1]-q[1])**2},0)/32);
       if(distance<error){error=distance;best=rune}
     }
   }
   return error<.22?{rune:best,error}:null;
 }
 const api={glyphs,recognize};
 if(typeof module!=='undefined')module.exports=api;else window.AetherRunes=api;
})();
