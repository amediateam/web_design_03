import assert from "node:assert/strict";
import test from "node:test";
import { formatStudioTime, studioZones } from "../../src/lib/studio-time.ts";
test("two AST-confirmed time zones and DOM IDs",()=>{
 assert.deepEqual(studioZones.map(x=>[x.id,x.zone]),[["time-barcelona","Europe/Madrid"],["time-belgrade","Europe/Belgrade"]]);
});
test("winter UTC conversion",()=>{for(const {zone} of studioZones)assert.equal(formatStudioTime(new Date("2026-01-15T08:23:00Z"),zone),"09:23")});
test("summer UTC conversion",()=>{for(const {zone} of studioZones)assert.equal(formatStudioTime(new Date("2026-07-15T08:23:00Z"),zone),"10:23")});
test("DST spring transition",()=>{for(const {zone} of studioZones){assert.equal(formatStudioTime(new Date("2026-03-29T00:59:00Z"),zone),"01:59");assert.equal(formatStudioTime(new Date("2026-03-29T01:00:00Z"),zone),"03:00")}});
test("midnight without 24:00",()=>{for(const {zone} of studioZones)assert.equal(formatStudioTime(new Date("2026-01-15T23:00:00Z"),zone),"00:00")});
