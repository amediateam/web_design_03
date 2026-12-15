import test from "node:test";import assert from "node:assert/strict";
import {scenePolicy,bufferSize,neutralPlane,perspective,cameraParameters,planeSegments} from "../../src/features/scene/scene-math.ts";
test("static parameters",()=>{assert.deepEqual(cameraParameters,{fov:60,near:1,far:2000});assert.deepEqual(planeSegments,{x:8,y:6})});
test("observed desktop buffers",()=>{assert.deepEqual(bufferSize(1440,900,scenePolicy(1440,2).ratio),{width:2880,height:1800});assert.equal(scenePolicy(1440,1).attributes.antialias,true)});
test("observed mobile buffers",()=>{assert.deepEqual(bufferSize(390,844,scenePolicy(390,2).ratio),{width:585,height:1266});assert.equal(scenePolicy(390,1).attributes.preserveDrawingBuffer,false)});
test("segmented neutral plane",()=>{const p=neutralPlane();assert.equal(p.vertices.length,63*4);assert.equal(p.indices.length,8*6*6);assert.ok(Math.max(...p.indices)<63)});
test("finite projection",()=>{const p=perspective(1440/900);assert.equal(p.length,16);assert.ok([...p].every(Number.isFinite));assert.equal(p[11],-1)});
