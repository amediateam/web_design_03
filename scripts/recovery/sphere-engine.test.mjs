import test from "node:test";import assert from "node:assert/strict";
import {tilesFor,meshData,pickTile,projectPoint,dot} from "../../src/features/scene/sphere-engine-math.ts";
for(const mobile of [false,true]){
 test("geometry "+mobile,()=>{const tiles=tilesFor(mobile),n=mobile?26:39;assert.equal(tiles.length,n);assert.ok(tiles.every(t=>Math.abs(Math.hypot(...t.center)-(mobile?160:300))<1e-8));for(const t of tiles){assert.ok(Math.abs(dot(t.right,t.normal))<1e-10);assert.ok(Math.abs(dot(t.up,t.right))<1e-10)}const data=meshData(tiles,null,null);assert.equal(data.vertices.length,n*63*6);assert.equal(data.indices.length,n*288);assert.ok(Math.max(...data.indices)<n*63);});
 test("ray and projection "+mobile,()=>{const tiles=tilesFor(mobile),near=tiles.slice().sort((a,b)=>b.center[2]-a.center[2])[0],aspect=mobile?390/844:1.6;const p=projectPoint(near.center,aspect);assert.equal(pickTile(tiles,...p,aspect),near.id);assert.equal(pickTile(tiles,10,10,aspect),null)});
 test("expansion preserves count "+mobile,()=>{const t=tilesFor(mobile,1.2);assert.ok(t.every(x=>Math.abs(Math.hypot(...x.center)-(mobile?192:360))<1e-8))});
}

import {readFileSync} from "node:fs";
test("all original camera-facing transforms and ordered dimensions",()=>{
 for(const profile of ["desktop","mobile"]){
  const records=JSON.parse(readFileSync("docs/recovery/transforms-"+profile+"-v12.json","utf8")).records;
  assert.equal(records.length,5);
  for(const r of records){
   const s=r.settled.scene,tiles=tilesFor(profile==="mobile",1,s.groups[0].quaternion);
   assert.equal(tiles.length,s.meshes.length);
   for(const [i,t] of tiles.entries()){
    const m=s.meshes[i];
    assert.deepEqual([t.width,t.height],[m.width,m.height]);
    for(const [a,b] of [[t.center,m.world.slice(12,15)],[t.right,m.world.slice(0,3)],[t.up,m.world.slice(4,7)],[t.normal,m.world.slice(8,11)]])assert.ok(Math.hypot(...a.map((x,k)=>x-b[k]))<.021);
    const p=projectPoint(t.center,s.camera.aspect);assert.ok(Math.hypot(...p.map((x,k)=>x-m.projected[k]))<.0002);
   }
  }
 }
});
