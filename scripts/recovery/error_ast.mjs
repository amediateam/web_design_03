import {createRequire} from "node:module";
import {readFileSync} from "node:fs";
const r=createRequire(import.meta.url),espree=createRequire(r.resolve("eslint"))("espree");
const {script,line,column}=JSON.parse(readFileSync(process.argv[2],"utf8"));
const tree=espree.parse(script,{ecmaVersion:"latest",sourceType:"script",loc:true,range:true});
function walk(n,cb){if(!n||typeof n.type!=="string")return;cb(n);for(const [k,v] of Object.entries(n)){if(k==="loc"||k==="range")continue;if(Array.isArray(v)){for(const x of v)walk(x,cb)}else if(v&&typeof v==="object")walk(v,cb)}}
const key=n=>n?.type==="Identifier"?n.name:n?.type==="Literal"?n.value:null;
const safe=s=>typeof s==="string"&&s.length<140&&/^[\w\s.#:[\]="'(),>+~*^$|/-]+$/.test(s)&&!/secret|token|password|https?/i.test(s)?s:null;
const calls=[];const decls=[];
walk(tree,n=>{if(n.type==="CallExpression"&&n.callee.type==="MemberExpression"&&key(n.callee.property)==="setAttribute")calls.push(n);if(n.type==="VariableDeclarator")decls.push(n)});
const candidates=calls.filter(n=>n.loc.start.line<=line&&n.loc.end.line>=line);
const call=candidates.find(n=>n.loc.start.line===line&&n.loc.start.column<=column&&n.loc.end.column>=column)|| (candidates.length===1?candidates[0]:null);
if(!call){console.log(JSON.stringify({status:"HOLD_LOCATION",candidates:candidates.length}));process.exit(0)}
const receiver=call.callee.object;const base=receiver.type==="MemberExpression"?key(receiver.object):key(receiver);
const index=receiver.type==="MemberExpression"&&receiver.computed&&typeof receiver.property?.value==="number"?receiver.property.value:null;
const declarations=decls.filter(d=>key(d.id)===base).map(d=>{
 const init=d.init, collection=init?.type==="MemberExpression"?init.object:init;
 return {type:init?.type,collectionType:collection?.type,collectionReceiver:collection?.type==="CallExpression"&&collection.callee.type==="MemberExpression"?key(collection.callee.object):null,method:collection?.type==="CallExpression"&&collection.callee.type==="MemberExpression"?key(collection.callee.property):null,selector:collection?.type==="CallExpression"?safe(collection.arguments[0]?.value):null,index:init?.type==="MemberExpression"&&init.computed&&typeof init.property?.value==="number"?init.property.value:null,line:d.loc.start.line}
});
console.log(JSON.stringify({status:"MATCH_CALL",receiverType:receiver.type,base,index,attribute:safe(call.arguments[0]?.value),declarations,loc:call.loc,lexicalResolution:"candidate; not full scope analysis"}));
