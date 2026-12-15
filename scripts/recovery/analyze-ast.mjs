import { createRequire } from "node:module";
import { readFileSync, writeFileSync } from "node:fs";
import { pathToFileURL } from "node:url";
const require = createRequire(import.meta.url);
const espree = createRequire(require.resolve("eslint"))("espree");
const fn = n => n && ["FunctionExpression","ArrowFunctionExpression","FunctionDeclaration"].includes(n.type);
const key = n => n?.type === "Identifier" ? n.name : n?.type === "Literal" && ["string","number"].includes(typeof n.value) ? String(n.value) : null;
const numberId = n => n?.type === "Literal" && typeof n.value === "number" && Number.isSafeInteger(n.value) ? String(n.value) : null;
const member = n => n?.type === "MemberExpression" ? (n.computed ? (n.property.type === "Literal" ? key(n.property) : null) : key(n.property)) : null;
const path = n => n?.type === "Identifier" ? n.name : n?.type === "MemberExpression" ? [path(n.object),member(n)].every(Boolean) ? path(n.object)+"."+member(n) : null : null;
const loc = n => [n.start,n.end,n.loc.start.line,n.loc.start.column];
function walk(node,visit,anc=[]) {
  if (!node || typeof node.type !== "string") return;
  visit(node,anc);
  anc.push(node);
  for (const [k,v] of Object.entries(node)) {
    if (["loc","range","parent","tokens","comments"].includes(k)) continue;
    if (Array.isArray(v)) { for (const x of v) walk(x,visit,anc); }
    else if (v && typeof v==="object") walk(v,visit,anc);
  }
  anc.pop();
}
const safeSymbol = s => typeof s==="string" && /^[A-Za-z_$][\w$]{0,100}$/.test(s) ? s : null;
const safeSelector = s => typeof s==="string" && s.length<=160 && /^[\w\s.#:[\]="'(),>+~*^$|/-]+$/.test(s) && !/https?:|@|token|secret|password/i.test(s) ? s : null;
const lib = /^(?:gsap|ScrollTrigger|InertiaPlugin|THREE|Swiper|Lenis|SplitType|Webflow|imagesLoaded|PureCounter|jQuery|\$)(?:\.|$)/;
const method = /^(?:querySelector(?:All)?|closest|matches|getElementById|getElementsByClassName|addEventListener|removeEventListener|observe|disconnect|requestAnimationFrame|cancelAnimationFrame|play|pause|add|remove|toggle|contains)$/;
const safeEvents = new Set(["click","pointerdown","pointerup","pointermove","pointerenter","pointerleave","mouseenter","mouseleave","mousemove","touchstart","touchend","touchmove","resize","scroll","load","DOMContentLoaded","visibilitychange","keydown","keyup","wheel","ended","canplay","loadeddata","loadedmetadata","error","change","focus","blur"]);
function functionName(n,anc) {
  const p=anc.at(-1);
  return safeSymbol(n.id?.name) || (p?.type==="VariableDeclarator" && safeSymbol(p.id?.name)) || (p?.type==="Property" && safeSymbol(key(p.key))) || null;
}
function parse(text) {
  for (const sourceType of ["script","module"]) {
    try { return {tree:espree.parse(text,{ecmaVersion:"latest",sourceType,loc:true,range:true}),sourceType}; } catch (e) { if(sourceType==="module") return {error:{line:e.lineNumber,column:e.column}}; }
  }
}
export function analyze(text, label) {
  const parsed=parse(text);
  if (!parsed.tree) return {label,parse:"FAIL",error:parsed.error};
  const {tree,sourceType}=parsed;
  const modules=[], chunks=[], functions=[], calls=[], edges=[], dynamic=[], timelines=[], refs={}, nodeTypes={}, bootstrapCandidates=[], timeZones=[], optionRecords=[], functionEdges=[];
  const owners=new Map();
  // Only structurally verified webpack chunk registrations, not arbitrary numeric object keys.
  walk(tree,(n,anc)=>{
    nodeTypes[n.type]=(nodeTypes[n.type]||0)+1;
    if(n.type==="CallExpression" && member(n.callee)==="push") {
      const a=n.arguments[0];
      if(a?.type!=="ArrayExpression" || a.elements[0]?.type!=="ArrayExpression" || a.elements[1]?.type!=="ObjectExpression") return;
      const receiver=n.callee.object;
      let webpack = false;
      walk(receiver,x=>{ if((x.type==="Identifier" && /^webpackChunk/.test(x.name)) || (x.type==="Literal" && typeof x.value==="string" && /^webpackChunk/.test(x.value))) webpack=true; });
      if(!webpack) return;
      const ids=a.elements[0].elements.map(x=>numberId(x) ?? (x?.type==="Literal" && typeof x.value==="string" && /^[a-zA-Z0-9_.-]{1,100}$/.test(x.value) ? x.value:null)).filter(x=>x!==null);
      chunks.push({ids,loc:loc(n)});
      for(const p of a.elements[1].properties) {
        const id=p.type==="Property" && !p.computed ? key(p.key) : null;
        if(!id || !/^\d+$/.test(id) || !fn(p.value)) continue;
        const rec={id,chunkIds:ids,loc:loc(p.value),arity:p.value.params.length,requires:[]};
        modules.push(rec);owners.set(p.value,rec);
      }
    }
    if(n.type==="ObjectExpression") {
      const factories=n.properties.filter(p=>p.type==="Property"&&!p.computed&&/^\d+$/.test(key(p.key)||"")&&fn(p.value));
      if(factories.length && !owners.has(factories[0].value)) bootstrapCandidates.push({loc:loc(n),ids:factories.map(p=>key(p.key)),propertyCount:n.properties.length,confidence:"numeric-factory-object-candidate"});
      for(const p of n.properties) if(p.type==="Property"&&key(p.key)==="timeZone"&&typeof p.value?.value==="string"&&/^[A-Za-z_]+\/[A-Za-z_]+(?:\/[A-Za-z_]+)?$/.test(p.value.value)) timeZones.push({value:p.value.value,loc:loc(p)});
    }
    if(fn(n)) {
      const name=functionName(n,anc);
      if(name) functions.push({name,loc:loc(n)});
    }
  });
  // Require parameter must be factory parameter #3; shadowing is conservatively rejected.
  for(const [factory,record] of owners) {
    const req=factory.params[2]?.type==="Identifier" ? factory.params[2].name : null;
    if(!req) continue;
    walk(factory.body,(n,anc)=>{
      if(n.type!=="CallExpression" || n.callee.type!=="Identifier" || n.callee.name!==req) return;
      if(anc.some(x=>fn(x)&&x.params.some(p=>p.type==="Identifier"&&p.name===req))) return;
      const id=numberId(n.arguments[0]);
      if(id!==null) { record.requires.push(id);edges.push({from:record.id,to:id,loc:loc(n),confidence:"factory-parameter-call-candidate"}); }
    });
    record.requires=[...new Set(record.requires)].sort((a,b)=>Number(a)-Number(b));
  }
  walk(tree,(n,anc)=>{
    if(n.type==="ImportExpression") dynamic.push({kind:"import",loc:loc(n)});
    if(n.type!=="CallExpression" && n.type!=="NewExpression") return;
    const callee=path(n.callee), m=member(n.callee);
    const ownerNode=anc.findLast(fn);
    const owner=ownerNode ? functionName(ownerNode,anc.slice(0,anc.indexOf(ownerNode))) : null;
    const rec={callee:callee && callee.length<120 ? callee : m,owner,loc:loc(n)};
    if(n.callee.type==="Identifier" && owner && functions.some(f=>f.name===callee)) functionEdges.push({from:owner,to:callee,loc:loc(n),confidence:"name-reference-candidate"});
    if(callee && lib.test(callee)) {
      const optionKeys=n.arguments.filter(a=>a?.type==="ObjectExpression").map(a=>({keys:a.properties.map(p=>safeSymbol(key(p.key))).filter(Boolean),scrollTriggerKeys:a.properties.filter(p=>key(p.key)==="scrollTrigger"&&p.value?.type==="ObjectExpression").flatMap(p=>p.value.properties.map(q=>safeSymbol(key(q.key))).filter(Boolean))}));
      if(optionKeys.length)optionRecords.push({...rec,optionKeys});
      const group=callee.split(".")[0];refs[group]=(refs[group]||0)+1;
      if(group==="gsap" && ["timeline","to","from","fromTo","set","matchMedia"].includes(m)) {
        const selectors=n.arguments.map(a=>a?.type==="Literal"?safeSelector(a.value):null).filter(Boolean);
        const options=n.arguments.filter(a=>a?.type==="ObjectExpression").flatMap(a=>a.properties.map(p=>safeSymbol(key(p.key))).filter(Boolean));
        timelines.push({...rec,selectors,optionKeys:[...new Set(options)]});
      }
      calls.push({...rec,kind:"library",constructor:n.type==="NewExpression"});
    } else if(m && method.test(m)) {
      const selector=/^(querySelector(?:All)?|closest|matches|getElementById|getElementsByClassName)$/.test(m) ? safeSelector(n.arguments[0]?.value) : null;
      const event=/EventListener$/.test(m) && safeEvents.has(n.arguments[0]?.value) ? n.arguments[0].value : null;
      calls.push({...rec,kind:"dom",selector,event});
    }
    if(m==="e" && numberId(n.arguments[0])!==null) dynamic.push({kind:"possible-webpack-chunk-load",chunk:numberId(n.arguments[0]),loc:loc(n)});
  });
  const summary={nodes:Object.values(nodeTypes).reduce((a,b)=>a+b,0),modules:modules.length,edges:edges.length,functions:functions.length,calls:calls.length,timelines:timelines.length,dynamic:dynamic.length,libraryRefs:refs,selectors:[...new Set(calls.map(c=>c.selector).filter(Boolean))].length};
  return {label,parse:"PASS",sourceType,summary,chunks,modules,edges,functions,calls,timelines,dynamic,nodeTypes,bootstrapCandidates,timeZones,optionRecords,functionEdges};
}
if(process.argv[1] && import.meta.url===pathToFileURL(process.argv[1]).href) {
  const [input,output,label]=process.argv.slice(2);
  writeFileSync(output,JSON.stringify(analyze(readFileSync(input,"utf8"),label)));
}
