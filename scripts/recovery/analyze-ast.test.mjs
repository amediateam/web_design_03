import assert from "node:assert/strict";
import test from "node:test";
import { analyze } from "./analyze-ast.mjs";
test("recognizes webpack factories and candidate requires",()=>{
 const r=analyze('(self.webpackChunk_demo=self.webpackChunk_demo||[]).push([[7],{12:(m,e,r)=>{r(13);function f(r){r(999)}},13:function(m){m.exports=1}}]);',"fixture");
 assert.equal(r.parse,"PASS");assert.deepEqual(r.modules.map(m=>m.id),["12","13"]);assert.deepEqual(r.modules[0].requires,["13"]);
});
test("does not count arbitrary numeric object properties",()=>assert.equal(analyze("const x={12:()=>1};","fixture").modules.length,0));
test("classifies static calls without execution",()=>{
 const r=analyze('function init(){document.querySelector(".card");gsap.timeline({paused:true});new Swiper(".slider");new THREE.Scene();document.addEventListener("click",init)}',"fixture");
 assert.equal(r.summary.timelines,1);assert.equal(r.summary.libraryRefs.Swiper,1);assert.equal(r.summary.libraryRefs.THREE,1);assert.equal(r.calls.find(c=>c.selector)?.selector,".card");assert.ok(r.calls.some(c=>c.event==="click"));
});
test("rejects invalid syntax",()=>assert.equal(analyze("function {","fixture").parse,"FAIL"));
