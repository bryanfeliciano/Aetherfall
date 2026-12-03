const assert=require('node:assert/strict');
const {glyphs,recognize}=require('../web/runes.js');
for(const [rune,points] of Object.entries(glyphs)){
 const traced=points.map(([x,y])=>[.12+x*.70,.10+y*.8]);
 assert.equal(recognize(traced)?.rune,rune);
 assert.equal(recognize(traced.slice().reverse())?.rune,rune);
 assert.equal(recognize(traced,[rune])?.rune,rune);
}
assert.equal(recognize([[0,0],[0,0]]),null);
assert.equal(recognize(glyphs.Storm,[]),null);
console.log('All six glyph guides recognized in both stroke directions.');
