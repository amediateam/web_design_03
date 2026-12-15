import test from "node:test";import assert from "node:assert/strict";
import {tilesFor,meshData,pickTile,projectPoint,dot} from "../../src/features/scene/sphere-engine-math.ts";
for(const mobile of [false,true]){
 test("geometry "+mobile,()=>{const tiles=tilesFor(mobile),n=mobile?26:39;assert.equal(tiles.length,n);assert.ok(tiles.every(t=>Math.abs(Math.hypot(...t.center)-(mobile?160:300))<1e-8));for(const t of tiles){assert.ok(Math.abs(dot(t.right,t.normal))<1e-10);assert.ok(Math.abs(dot(t.up,t.right))<1e-10)}const data=meshData(tiles,null,null);assert.equal(data.vertices.length,n*63*6);assert.equal(data.indices.length,n*288);assert.ok(Math.max(...data.indices)<n*63);});
 test("ray and projection "+mobile,()=>{const tiles=tilesFor(mobile),near=tiles.slice().sort((a,b)=>b.center[2]-a.center[2])[0],aspect=mobile?390/844:1.6;const p=projectPoint(near.center,aspect);assert.equal(pickTile(tiles,...p,aspect),near.id);assert.equal(pickTile(tiles,10,10,aspect),null)});
 test("expansion preserves count "+mobile,()=>{const t=tilesFor(mobile,1.2);assert.ok(t.every(x=>Math.abs(Math.hypot(...x.center)-(mobile?192:360))<1e-8))});
}
