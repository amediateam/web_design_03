"""V12 public runtime observations. Numeric metadata only, no source/shaders/textures."""
import json,math,sys,time
from pathlib import Path
from playwright.sync_api import sync_playwright
from interactive_v11 import INIT
OUT=Path("recovery-output")
# Capture after render: matrixWorld has been updated. Bounded sample, no persistent object references.
CAPTURE="""(s,c)=>{const v=o=>o?.toArray?.()??null;const rows=[],groups=[];s.traverse(o=>{const transform={position:v(o.position),quaternion:v(o.quaternion),scale:v(o.scale),matrix:v(o.matrix),world:v(o.matrixWorld)};if(o.isGroup)groups.push(transform);if(o.isMesh){const g=o.geometry,p=g.parameters??{};const q=o.getWorldPosition(new window.THREE.Vector3());q.project(c);rows.push({...transform,width:p.width,height:p.height,segments:[p.widthSegments,p.heightSegments],visible:o.visible,projected:[q.x,q.y,q.z]})}});return {meshes:rows,groups,camera:{fov:c.fov,near:c.near,far:c.far,aspect:c.aspect,position:v(c.position),quaternion:v(c.quaternion),world:v(c.matrixWorld),view:v(c.matrixWorldInverse),projection:v(c.projectionMatrix)}}}"""
INSTRUMENT=INIT.replace("state.latest=summarize(s,c);return orig.call(this,s,c,...a)","{const result=orig.call(this,s,c,...a);state.latest=("+CAPTURE+")(s,c);return result}return orig.call(this,s,c,...a)")
INSTRUMENT=INSTRUMENT.replace("state.ray.lastCount=result?.length??null;","state.ray.lastCount=result?.length??null;state.ray.lastHits=(result??[]).slice(0,5).map(h=>({distance:h.distance,point:h.point?.toArray?.(),position:h.object?.position?.toArray?.()}));")
READ="""()=>{const s=window.__v11,root=document.querySelector('#sphere-embed-root'),canvas=root?.querySelector('canvas');const rect=canvas?.getBoundingClientRect();return {time:performance.now(),scene:s?.latest??null,ray:s?.ray??null,renders:s?.renders??0,canvas:rect?[rect.x,rect.y,rect.width,rect.height]:null,bodyOverflow:getComputedStyle(document.body).overflow,scrollY,overlays:[...document.querySelectorAll('[class*=preload],[id*=preload]')].map(e=>({display:getComputedStyle(e).display,opacity:getComputedStyle(e).opacity,visibility:getComputedStyle(e).visibility})).slice(0,15)}}"""
def main():
    profile=sys.argv[1];w,h,n,r=(1440,900,39,300) if profile=="desktop" else (390,844,26,160);rows=[]
    with sync_playwright() as p:
        b=p.chromium.launch(headless=True,args=["--enable-webgl","--use-angle=swiftshader","--enable-unsafe-swiftshader"])
        for trial in range(1,6):
            ctx=b.new_context(viewport={"width":w,"height":h},reduced_motion="reduce")
            # No navigation away from the observed page or popup.
            ctx.route("**/*",lambda route:route.abort() if route.request.is_navigation_request() and route.request.frame.parent_frame is None and route.request.url!="https://www.relate.studio/" else route.continue_())
            page=ctx.new_page();page.add_init_script(INSTRUMENT);errors=[];page.on("pageerror",lambda e:errors.append(e.name))
            response=page.goto("https://www.relate.studio/",wait_until="domcontentloaded",timeout=60000)
            startup=[];deadline=time.monotonic()+45;settled=None
            while time.monotonic()<deadline:
                d=page.evaluate(READ);scene=d["scene"];m=scene["meshes"] if scene else []
                startup.append({"time":d["time"],"renders":d["renders"],"meshCount":len(m),"radii":[math.hypot(*x["position"]) for x in m[:3]],"scales":[x["scale"] for x in m[:3]],"bodyOverflow":d["bodyOverflow"],"overlays":d["overlays"]})
                if len(m)==n and all(abs(math.hypot(*x["position"])-r)<.02 for x in m):
                    settled=d;break
                page.wait_for_timeout(500)
            clicks=[];chosen=None
            if settled and settled["canvas"]:
                x,y,cw,ch=settled["canvas"];m=settled["scene"]["meshes"]
                # Nearest projected visible centers first; only click actual canvas hit target.
                for i,t in sorted(enumerate(m),key=lambda x:x[1]["projected"][2]):
                    px=x+(t["projected"][0]+1)*cw/2;py=y+(1-t["projected"][1])*ch/2
                    if not (0<px<w and 0<py<h):continue
                    hit=page.evaluate("([x,y])=>{let e=document.elementFromPoint(x,y);return e?.tagName==='CANVAS'&&!!e.closest('#sphere-embed-root')}",[px,py])
                    if hit:
                        page.mouse.move(px,py);page.wait_for_timeout(200)
                        before=page.evaluate(READ);page.mouse.click(px,py);chosen={"index":i,"pixel":[px,py],"before":before}
                        for delay in [0,150,350,700,1200,1500]:
                            if delay:page.wait_for_timeout(delay)
                            if page.url!="https://www.relate.studio/":break
                            clicks.append({"delay":delay,"data":page.evaluate(READ)})
                        break
            row={"profile":profile,"trial":trial,"viewport":[w,h],"http":response.status,"settled":settled,"startup":startup,"chosen":chosen,"afterClick":clicks,"errors":errors,"finalPath":page.url.split("relate.studio")[-1]}
            rows.append(row);print("TRANSFORM_V12 "+json.dumps(row,separators=(",",":")),flush=True);ctx.close()
        b.close()
    OUT.mkdir(exist_ok=True);(OUT/("transforms-"+profile+"-v12.json")).write_text(json.dumps(rows))
    if any(r["http"]!=200 or r["settled"] is None or r["errors"] for r in rows):raise SystemExit("Transform acquisition incomplete")
if __name__=="__main__":main()
