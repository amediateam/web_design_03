"""V8 original runtime probe. Metadata only; no source code, media or arbitrary error strings retained."""
import json,sys,hashlib,re
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright
from responsive_original import WIDTHS,height
OUT=Path("recovery-output")
INIT="""(()=>{const s={counts:{},events:{},resources:{},contexts:[],raf:0};window.__v8=s;const add=EventTarget.prototype.addEventListener,remove=EventTarget.prototype.removeEventListener;const allowed=new Set(['resize','scroll','visibilitychange','pointerdown','pointerup','pointermove','touchstart','touchmove','touchend','mousemove','click','keydown','webglcontextlost','webglcontextrestored']);function hit(k){s.counts[k]=(s.counts[k]||0)+1}EventTarget.prototype.addEventListener=function(t,...a){if(allowed.has(t))hit('add:'+t);return add.call(this,t,...a)};EventTarget.prototype.removeEventListener=function(t,...a){if(allowed.has(t))hit('remove:'+t);return remove.call(this,t,...a)};const raf=window.requestAnimationFrame;window.requestAnimationFrame=function(cb){return raf.call(this,t=>{s.raf++;cb(t)})};const old=HTMLCanvasElement.prototype.getContext;HTMLCanvasElement.prototype.getContext=function(t,...a){const c=old.call(this,t,...a);if(c&&['webgl','webgl2'].includes(t)&&!s.contexts.includes(c)){s.contexts.push(c);for(const k of ['drawElements','drawArrays','createBuffer','deleteBuffer','createTexture','deleteTexture','createProgram','deleteProgram']){const f=c[k];if(typeof f==='function')c[k]=function(...a){hit(k);return f.apply(this,a)}}}return c}})()"""
READ="""()=>{const s=window.__v8;const geom=q=>{const e=document.querySelector(q);if(!e)return null;const r=e.getBoundingClientRect(),c=getComputedStyle(e);return {rect:[r.x,r.y,r.width,r.height].map(x=>Math.round(x*10)/10),opacity:c.opacity,display:c.display,visibility:c.visibility,transform:c.transform,pointerEvents:c.pointerEvents}};const sw=[...document.querySelectorAll('.swiper')].map(e=>e.swiper).filter(Boolean);return {scrollY,visibility:document.visibilityState,overflow:getComputedStyle(document.body).overflow,header:geom('.new-header-wrapper'),menu:geom('.small-menu'),sphere:geom('#sphere-embed-root'),canvas:geom('#sphere-embed-root canvas'),preloaderCandidates:[...document.querySelectorAll('[class*=preloader]')].map(e=>({display:getComputedStyle(e).display,opacity:getComputedStyle(e).opacity,visibility:getComputedStyle(e).visibility})),gsap:window.gsap?.version??null,timelines:window.gsap?.globalTimeline?.getChildren(true,false,true).length??null,triggers:window.ScrollTrigger?.getAll?.().length??null,swipers:sw.map(x=>({realIndex:x.realIndex,activeIndex:x.activeIndex,animating:x.animating,slides:x.slides.length})),lenis:!!window.lenis,three:window.THREE?.REVISION??null,team:document.querySelectorAll('.team-item').length,counts:{...s.counts},raf:s.raf,contexts:s.contexts.map(c=>({lost:c.isContextLost(),buffer:[c.drawingBufferWidth,c.drawingBufferHeight]}))}}"""
def sha(x):return hashlib.sha256(x.encode()).hexdigest()
def error_record(e):
    msg=e.message
    # Only standardized JS errors and restricted identifier names; hash all other text.
    allowed=[r"^(?:Cannot read properties of (?:null|undefined) \(reading '[A-Za-z_$][\w$]*'\))$",r"^[A-Za-z_$][\w$]* is not defined$",r"^[A-Za-z_$][\w$.]* is not a function$",r"^Cannot access '[A-Za-z_$][\w$]*' before initialization$"]
    frames=[]
    for line in (e.stack or "").splitlines():
        m=re.search(r"(https?://[^\s)]+):(\d+):(\d+)",line)
        if m:
            u=urlsplit(m.group(1));frames.append({"host":u.hostname,"path_sha256":sha(u.path),"page_path":u.path if re.fullmatch(r"/projects/[a-z0-9-]+/?",u.path) else None,"line":int(m.group(2)),"column":int(m.group(3))})
    return {"name":e.name,"message":msg if any(re.fullmatch(p,msg) for p in allowed) else None,"message_sha256":sha(msg),"frames":frames[:8]}
def main():
    group=sys.argv[1];rows=[]
    with sync_playwright() as p:
        b=p.chromium.launch(headless=True,args=["--enable-webgl","--use-angle=swiftshader","--enable-unsafe-swiftshader"])
        profiles=[("/projects/"+group,w,height(w),"reduce") for w in WIDTHS] if group!="home" else [("/",1440,900,"no-preference"),("/",390,844,"reduce"),("/",390,844,"no-preference")]
        for route,w,h,mode in profiles:
            ctx=b.new_context(viewport={"width":w,"height":h},reduced_motion=mode)
            page=ctx.new_page();page.add_init_script(INIT);errors=[];failed=[];page.on("pageerror",lambda e:errors.append(error_record(e)));page.on("requestfailed",lambda r:failed.append({"host":urlsplit(r.url).hostname,"type":r.resource_type}))
            row={"route":route,"viewport":[w,h],"mode":mode,"errors":errors,"failedRequests":failed,"snapshots":[]}
            try:
                response=page.goto("https://www.relate.studio"+route,wait_until="domcontentloaded",timeout=45000);row["http"]=response.status if response else None
                def snap(label):row["snapshots"].append({"phase":label,"data":page.evaluate(READ)})
                snap("startup");page.wait_for_timeout(2500);snap("settled")
                if group=="home":
                    page.mouse.move(w//2,h//2);page.wait_for_timeout(350);snap("pointer")
                    page.evaluate("scrollTo(0,1200)");page.wait_for_timeout(750);snap("scroll")
                    page.set_viewport_size({"width":w-20,"height":h-20});page.wait_for_timeout(750);snap("resize")
                    # No simulated visibility event or destructive context loss on the original.
                    # CDP visibility changes are not inferred from tab focus.
                    page.evaluate("scrollTo(0,0)");page.wait_for_timeout(500);snap("return")
                else:
                    page.evaluate("scrollTo(0,Math.min(1000,document.documentElement.scrollHeight-innerHeight))");page.wait_for_timeout(300);snap("scroll")
            except Exception as e:row["probeError"]=type(e).__name__
            finally:ctx.close()
            rows.append(row)
        b.close()
    OUT.mkdir(exist_ok=True);(OUT/("runtime-"+group+"-v8.json")).write_text(json.dumps(rows,indent=2))
    for r in rows:print("RUNTIME_V8 "+json.dumps(r),flush=True)
    if any(r.get("http")!=200 or r.get("probeError") for r in rows):raise SystemExit("Acquisition incomplete")
if __name__=="__main__":main()
