import test from "node:test";import assert from "node:assert/strict";import {readFileSync} from "node:fs";import {sphereCenters,observedSphereProfiles} from "../../src/features/scene/sphere-layout.ts";
const data=JSON.parse(readFileSync("docs/recovery/sphere-center-samples-v11.json","utf8"));
test("finite independent sphere model",()=>{for(const p of Object.values(observedSphereProfiles)){const v=sphereCenters(p.count,p.radius);assert.equal(v.length,p.count);for(const q of v)assert.ok(Math.abs(Math.hypot(...q)-p.radius)<1e-8);assert.deepEqual(v[0],[0,p.radius,0]);}});
test("observed center samples",()=>{assert.ok(data.samples.length>=2);for(const p of data.samples){const points=sphereCenters(p.n,p.radius);p.positions.forEach((v,i)=>assert.ok(Math.hypot(...v.map((a,k)=>a-points[i][k]))<.02));}});
test("reject invalid parameters",()=>{assert.throws(()=>sphereCenters(1,160));assert.throws(()=>sphereCenters(26,0));});
