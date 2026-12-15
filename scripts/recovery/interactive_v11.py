"""Bounded, observable Three.js and motion probes. No original code or textures retained."""
import json,sys,time
from pathlib import Path
from playwright.sync_api import sync_playwright
from motion_browser import JS as MOTION
OUT=Path("recovery-output")
INIT="""(()=>{const state={constructors:{},ray:{set:0,hit:0,calls:0,lastCount:null},renders:0,latest:null};window.__v11=state;
let namespace;const cache=new WeakMap();const counts=k=>state.constructors[k]=(state.constructors[k]||0)+1;
const known=new Set(['Scene','Group','Mesh','PlaneGeometry','PerspectiveCamera','ShaderMaterial','CanvasTexture','VideoTexture','TextureLoader','Raycaster','WebGLRenderer','Quaternion','Vector2','Vector3']);
const vec=v=>v?[v.x,v.y,v.z].filter(Number.isFinite):null;
const summarize=(s,c)=>{let meshes=0,groups=0,types={},geometries={},positions=[],materials={};s?.traverse?.(o=>{if(o.isGroup)groups++;if(o.isMesh){meshes++;const g=o.geometry,m=o.material;const k=g?.type||'unknown';types[k]=(types[k]||0)+1;const p=g?.parameters;const key=JSON.stringify([k,p?.width??null,p?.height??null,p?.widthSegments??null,p?.heightSegments??null,g?.attributes?.position?.count??null,g?.index?.count??null]);geometries[key]=(geometries[key]||0)+1;const mt=m?.type||'unknown';materials[mt]=(materials[mt]||0)+1;if(positions.length<12)positions.push({position:vec(o.position),rotation:vec(o.rotation),scale:vec(o.scale),visible:o.visible});}});return {meshes,groups,types,geometries,materials,positions,camera:c?{fov:c.fov,near:c.near,far:c.far,aspect:c.aspect,position:vec(c.position),quaternion:[c.quaternion.x,c.quaternion.y,c.quaternion.z,c.quaternion.w]}:null}};
const proxify=v=>new Proxy(v,{get(t,k,r){const f=Reflect.get(t,k,r);if(!known.has(k)||typeof f!=='function')return f;if(cache.has(f))return cache.get(f);const proxy=new Proxy(f,{construct(target,args,newTarget){const obj=Reflect.construct(target,args,newTarget);counts(k);
if(k==='Raycaster'){for(const method of ['setFromCamera','intersectObjects','intersectObject']){const orig=obj[method];if(typeof orig!=='function')continue;obj[method]=function(...a){const result=orig.apply(this,a);if(method==='setFromCamera')state.ray.set++;else{state.ray.calls++;state.ray.lastCount=result?.length??null;if(result?.length)state.ray.hit++}return result}}}
if(k==='WebGLRenderer'){const orig=obj.render;obj.render=function(s,c,...a){state.renders++;if(state.renders===1||state.renders%15===0)state.latest=summarize(s,c);return orig.call(this,s,c,...a)}}
return obj}});cache.set(f,proxy);return proxy}});
try{Object.defineProperty(window,'THREE',{configurable:true,get(){return namespace},set(v){namespace=v&&typeof v==='object'?proxify(v):v}})}catch{};})()"""
READ="""()=>{const s=window.__v11;const sw=[...document.querySelectorAll('.swiper,.testimonials-slider')].map(e=>e.swiper).filter(Boolean);return {time:performance.now(),scene:s?.latest??null,constructors:s?.constructors??{},rays:s?.ray??null,renders:s?.renders??0,three:window.THREE?.REVISION??null,scrollY,preloader:[...document.querySelectorAll('.mwg_effect020,[class*=preloader]')].map(e=>{const c=getComputedStyle(e),r=e.getBoundingClientRect();return {display:c.display,opacity:c.opacity,visibility:c.visibility,rect:[r.x,r.y,r.width,r.height]}}),swipers:[...new Set(sw)].map(x=>({effect:x.params?.effect,speed:x.params?.speed,loop:x.params?.loop,slidesPerView:x.params?.slidesPerView,activeIndex:x.activeIndex,realIndex:x.realIndex,animating:x.animating,slides:x.slides.length})),lenis:!!window.lenis,bodyOverflow:getComputedStyle(document.body).overflow,triggers:window.ScrollTrigger?.getAll?.().map(t=>({start:t.start,end:t.end,progress:t.progress,scrub:typeof t.vars.scrub==='number'||typeof t.vars.scrub==='boolean'?t.vars.scrub:null,animationDuration:t.animation?.duration?.()??null}))??[]}}"""
def main():
    mode=sys.argv[1];w,h=(1440,900) if mode=="desktop" else (390,844);rows=[]
    with sync_playwright() as p:
        b=p.chromium.launch(headless=True,args=["--enable-webgl","--use-angle=swiftshader","--enable-unsafe-swiftshader"])
        for pref in ["no-preference","reduce"]:
            for instrument in [False,True]:
                ctx=b.new_context(viewport={"width":w,"height":h},device_scale_factor=1,reduced_motion=pref)
                # Prevent top-level navigation to unknown destinations during click, not ordinary resources.
                ctx.route("**/*",lambda route:route.abort() if route.request.is_navigation_request() and route.request.frame.parent_frame is None and not route.request.url.startswith("https://www.relate.studio/") else route.continue_())
                page=ctx.new_page()
                if instrument:page.add_init_script(INIT)
                errors=[];page.on("pageerror",lambda e:errors.append(e.name));response=page.goto("https://www.relate.studio/",wait_until="domcontentloaded",timeout=60000)
                snaps=[]
                def snap(label):snaps.append({"phase":label,"data":page.evaluate(READ)})
                for delay in [0,100,300,700,1500,2000]:
                    if delay:page.wait_for_timeout(delay)
                    snap("startup+"+str(delay))
                # Click only a hit-tested sphere canvas, not links, overlays or UI.
                targets=[]
                for fx,fy in [(0.35,.45),(.5,.55),(.65,.65),(.55,.35)]:
                    x=int(w*fx);y=int(h*fy);page.mouse.move(x,y,steps=4);page.wait_for_timeout(250);snap("pointer")
                    hit=page.evaluate("([x,y])=>{const e=document.elementFromPoint(x,y);return !!(e&&e.tagName==='CANVAS'&&e.closest('#sphere-embed-root'))}",[x,y])
                    targets.append({"x":x,"y":y,"canvasHit":hit})
                hit=next((t for t in targets if t["canvasHit"]),None)
                if hit:
                    page.mouse.click(hit["x"],hit["y"]);page.wait_for_timeout(700);snap("canvas-click")
                if page.url=="https://www.relate.studio/":
                    page.evaluate("scrollTo(0,1200)");page.wait_for_timeout(500);snap("scroll")
                    tabs=page.locator(".testimonials-tab")
                    if tabs.count()>1:
                        try:
                            tabs.nth(1).scroll_into_view_if_needed(timeout=5000);page.wait_for_timeout(250)
                            tabs.nth(1).click(timeout=5000)
                            for delay in [0,100,300,600,1200]:
                                if delay:page.wait_for_timeout(delay)
                                snap("testimonial+"+str(delay))
                        except Exception as e:snaps.append({"phase":"testimonial-error","error":type(e).__name__})
                r={"viewport":[w,h],"mode":pref,"instrumented":instrument,"http":response.status,"errors":errors,"targets":targets,"clickDispatched":bool(hit),"finalPath":__import__("urllib.parse",fromlist=["urlsplit"]).urlsplit(page.url).path,"snapshots":snaps}
                rows.append(r);print("INTERACTIVE_V11 "+json.dumps(r,separators=(",",":")),flush=True);ctx.close()
        b.close()
    OUT.mkdir(exist_ok=True);(OUT/("interactive-"+mode+"-v11.json")).write_text(json.dumps(rows,indent=2))
    if any(r["http"]!=200 for r in rows):raise SystemExit("Acquisition incomplete")
if __name__=="__main__":main()
