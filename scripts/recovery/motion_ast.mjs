import {createRequire} from "node:module";
import {readFileSync,writeFileSync} from "node:fs";
import {pathToFileURL} from "node:url";
const require=createRequire(import.meta.url);
const espree=createRequire(require.resolve("eslint"))("espree");
const name=n=>n?.type==="Identifier"?n.name:n?.type==="Literal"&&typeof n.value==="string"?n.value:null;
const fn=n=>n&&["FunctionDeclaration","FunctionExpression","ArrowFunctionExpression"].includes(n.type);
const member=n=>n?.type==="MemberExpression"&&(!n.computed||n.property.type==="Literal")?name(n.property):null;
const path=n=>n?.type==="Identifier"?n.name:n?.type==="MemberExpression"&&path(n.object)&&member(n)?path(n.object)+"."+member(n):null;
const loc=n=>[n.start,n.end,n.loc.start.line,n.loc.start.column];
function walk(n,visit,anc=[]){if(!n||typeof n.type!=="string")return;visit(n,anc);anc.push(n);for(const [k,v] of Object.entries(n)){if(["loc","range"].includes(k))continue;if(Array.isArray(v))for(const x of v)walk(x,visit,anc);else if(v&&typeof v==="object")walk(v,visit,anc)}anc.pop()}
const keys=new Set("duration delay stagger ease repeat repeatDelay yoyo paused x y xPercent yPercent opacity autoAlpha scale scaleX scaleY rotation rotationX rotationY transformOrigin overwrite immediateRender scrub start end trigger endTrigger pin pinSpacing invalidateOnRefresh toggleActions once markers speed loop centeredSlides slidesPerView spaceBetween slidesOffsetBefore loopAdditionalSlides watchSlidesProgress observer observeParents roundLengths allowTouchMove freeMode resistanceRatio autoplay effect grabCursor cubeEffect smoothWheel lerp wheelMultiplier touchMultiplier syncTouch autoRaf infinite orientation gestureOrientation enabled threshold rootMargin onEnter onLeave onEnterBack onLeaveBack onComplete onUpdate on init slideChange".split(" "));
const stringKeys=new Set(["ease","start","end","toggleActions","transformOrigin","effect","slidesPerView","orientation","gestureOrientation","rootMargin"]);
function val(n,k,depth=0){if(!n||depth>3)return {kind:"expression"};if(fn(n))return {kind:"callback"};if(n.type==="Literal"){if(typeof n.value==="number"&&Number.isFinite(n.value)||typeof n.value==="boolean"||n.value===null)return {kind:"literal",value:n.value};if(stringKeys.has(k)&&typeof n.value==="string"&&/^[\w .%()+:/=-]{1,100}$/.test(n.value)&&!/https|secret|token|password/i.test(n.value))return {kind:"literal",value:n.value};return {kind:"string-withheld"}}
if(n.type==="UnaryExpression"&&["-","+"].includes(n.operator)&&typeof n.argument?.value==="number")return {kind:"literal",value:n.operator==="-"?-n.argument.value:n.argument.value};
if(n.type==="ObjectExpression")return {kind:"object",options:opts(n,depth+1)};
return {kind:"expression",type:n.type}}
function opts(n,d=0){return n.properties.filter(p=>p.type==="Property"&&keys.has(name(p.key))).map(p=>({key:name(p.key),...val(p.value,name(p.key),d)}))}
function owner(anc){for(let i=anc.length-1;i>=0;i--)if(fn(anc[i])){const n=anc[i],p=anc[i-1];const s=name(n.id)|| (p?.type==="VariableDeclarator"?name(p.id):p?.type==="Property"?name(p.key):null);if(s)return s}return null}
export function analyze(source,label){let tree;try{tree=espree.parse(source,{ecmaVersion:"latest",sourceType:"script",loc:true,range:true})}catch{try{tree=espree.parse(source,{ecmaVersion:"latest",sourceType:"module",loc:true,range:true})}catch{return {label,status:"PARSE_FAIL",calls:[],edges:[],media:[]}}}
const calls=[],edges=[],media=[],timelineNames=new Set();
walk(tree,(n,a)=>{if(n.type==="VariableDeclarator"&&path(n.init?.callee)==="gsap.timeline"&&name(n.id))timelineNames.add(name(n.id))});
walk(tree,(n,a)=>{if(n.type!=="CallExpression"&&n.type!=="NewExpression")return;const p=path(n.callee),m=member(n.callee),o=owner(a);let family=null;
if(p&&/^(gsap|ScrollTrigger|Swiper|Lenis|SplitType)(\.|$)/.test(p))family=p.split(".")[0];
else if(m&&["to","from","fromTo","set","add","play","pause","reverse","restart","kill","progress","timeScale"].includes(m)&&(timelineNames.has(name(n.callee.object))||path(n.callee.object?.callee)==="gsap.timeline"))family="timeline-candidate";
if(p==="window.matchMedia"||p==="matchMedia"||p==="gsap.matchMedia"||m==="add"&&n.arguments[0]?.type==="Literal"&&typeof n.arguments[0].value==="string"&&n.arguments[0].value.includes("width")){
const q=n.arguments[0]?.value;if(typeof q==="string"&&/^[\w\s():.-]+$/.test(q)&&/width|prefers-reduced-motion/.test(q))media.push({query:q,owner:o,loc:loc(n)});}
if(!family)return;
const id=label+":"+n.start;
const config=n.arguments.map((x,index)=>x?.type==="ObjectExpression"?{index,options:opts(x),scrollTrigger:x.properties.filter(p=>name(p.key)==="scrollTrigger").map(p=>val(p.value,"scrollTrigger"))}:null).filter(Boolean);
const position=n.arguments.at(-1);const pos=family==="timeline-candidate"&&position?.type==="Literal"&&(typeof position.value==="number"||typeof position.value==="string"&&/^[<>+=\-\d.]+$/.test(position.value))?position.value:null;
calls.push({id,family,callee:p||m,owner:o,loc:loc(n),config,position:pos});
if(o)edges.push({from:o,to:id,kind:"syntactic-owner"});
});
return {label,status:"PASS",calls,edges,media}}
if(process.argv[1]&&import.meta.url===pathToFileURL(process.argv[1]).href){const [input,out,label]=process.argv.slice(2);writeFileSync(out,JSON.stringify(analyze(readFileSync(input,"utf8"),label)))}
