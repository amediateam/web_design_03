import test from "node:test";
import assert from "node:assert/strict";
import {analyze} from "./motion_ast.mjs";
test("literal parameters and callbacks",()=>{const a=analyze('const t=gsap.timeline({paused:true});t.to(el,{duration:0.4,y:-20,ease:"power2.out",onComplete:()=>{}},">");ScrollTrigger.create({start:"top top",scrub:1});',"x");assert.equal(a.calls.length,3);assert.ok(a.calls[1].config[0].options.some(x=>x.key==="y"&&x.value===-20));assert.equal(a.calls[1].position,">");assert.equal(a.calls[2].config[0].options[0].value,"top top")});
test("withholds arbitrary strings",()=>{const a=analyze('gsap.to(el,{duration:getDuration(),ease:"https://secret.example",unknown:"private"});',"x");assert.equal(a.calls[0].config[0].options[0].kind,"expression");assert.equal(a.calls[0].config[0].options[1].kind,"string-withheld");assert.ok(!JSON.stringify(a).includes("private"))});
test("does not execute source",()=>assert.equal(analyze('throw new Error("x");new Lenis({lerp:0.1});',"x").calls.length,1));
