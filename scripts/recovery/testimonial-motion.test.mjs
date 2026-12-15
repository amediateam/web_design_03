import test from "node:test";
import assert from "node:assert/strict";
import { selectSlot, keyboardSlot, testimonialMotion } from "../../src/features/motion/testimonial-motion.ts";
test("observed nonloop config",()=>{assert.equal(testimonialMotion.observedSpeedMs,600);assert.equal(testimonialMotion.loop,false);assert.equal(testimonialMotion.implementedEffect,"none")});
test("selection is bounded",()=>{assert.equal(selectSlot(-1,4),0);assert.equal(selectSlot(4,4),3);assert.equal(selectSlot(1,4),1);assert.equal(selectSlot(NaN,4),0)});
test("keyboard accessibility independent",()=>{assert.equal(keyboardSlot("ArrowRight",0,4),1);assert.equal(keyboardSlot("ArrowLeft",0,4),0);assert.equal(keyboardSlot("End",1,4),3);assert.equal(keyboardSlot("Home",3,4),0);assert.equal(keyboardSlot("Tab",0,4),null)});
