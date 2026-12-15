import json
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
EVIDENCE=json.loads(Path("docs/recovery/scene-browser-v6.json").read_text())["profiles"]
INIT="""()=>{const s={calls:{},contexts:[],marker:'scene-probe'};window.__localScene=s;const orig=HTMLCanvasElement.prototype.getContext;HTMLCanvasElement.prototype.getContext=function(t,...a){const c=orig.call(this,t,...a);if(c&&t==='webgl2'&&!s.contexts.includes(c)){s.contexts.push(c);for(const k of ['createBuffer','deleteBuffer','createTexture','deleteTexture','createProgram','deleteProgram','createShader','deleteShader','drawElements']){const f=c[k];c[k]=function(...a){s.calls[k]=(s.calls[k]||0)+1;return f.apply(this,a)}}}return c}}"""
READ="""()=>{const c=document.querySelector('#sphere-embed-root canvas'),s=window.__localScene,g=s.contexts.at(-1);const r=c?.getBoundingClientRect();return {buffer:c?[c.width,c.height]:null,rect:r?[r.x,r.y,r.width,r.height]:null,attributes:g?.getContextAttributes()??null,calls:{...s.calls},marker:s.marker,canvasCount:document.querySelectorAll('#sphere-embed-root canvas').length}}"""
def main():
    results=[]
    with sync_playwright() as p:
        b=p.chromium.launch(headless=True,args=["--enable-webgl","--use-angle=swiftshader","--enable-unsafe-swiftshader"])
        for r in EVIDENCE:
            w,h=r["viewport"];mode=r["mode"];dpr=r["dpr"];ctx=b.new_context(viewport={"width":w,"height":h},device_scale_factor=dpr,reduced_motion=mode)
            page=ctx.new_page();page.add_init_script("("+INIT+")()");errs=[];page.on("pageerror",lambda e:errs.append(type(e).__name__))
            page.goto("http://127.0.0.1:3000/",wait_until="networkidle")
            root=page.locator("#sphere-embed-root");expect(root).to_have_attribute("data-scene-status","ready")
            checks=[]
            def check(label,expected,actual):checks.append({"label":label,"expected":expected,"actual":actual,"pass":expected==actual})
            original=next(o["data"] for o in r["observations"] if o["phase"]=="settled")
            actual=page.evaluate(READ)
            check("canvas count",1,actual["canvasCount"])
            check("buffer",original["contexts"][0]["drawingBuffer"],actual["buffer"])
            check("viewport rectangle",original["canvases"][0]["rect"],actual["rect"])
            for k in ["alpha","antialias","depth","stencil","premultipliedAlpha","preserveDrawingBuffer","powerPreference"]:check("context "+k,original["contexts"][0]["attributes"][k],actual["attributes"][k])
            check("draw issued",True,actual["calls"].get("drawElements",0)>0)
            check("motion preference",mode,root.get_attribute("data-motion-preference"))
            page.wait_for_timeout(300);check("on-demand stable draw",actual["calls"]["drawElements"],page.evaluate(READ)["calls"]["drawElements"])
            page.set_viewport_size({"width":w-20,"height":h-20})
            resize=next(o["data"] for o in r["observations"] if o["phase"]=="resize")
            page.wait_for_function("(size)=>{const c=document.querySelector('#sphere-embed-root canvas');return c.width===size[0]&&c.height===size[1]}",arg=resize["contexts"][0]["drawingBuffer"])
            after=page.evaluate(READ);check("resize buffer",resize["contexts"][0]["drawingBuffer"],after["buffer"])
            check("resize rect",resize["canvases"][0]["rect"],after["rect"])
            # SPA navigation validates explicit GPU cleanup before unloading the document.
            page.evaluate("window.__localScene.marker='before-navigation'")
            page.locator('#work a[href="/projects/elmento"]').click();page.wait_for_url("**/projects/elmento");expect(root).to_have_count(0)
            page.wait_for_function("window.__localScene?.calls?.deleteProgram>=1")
            end=page.evaluate(READ);check("same document","before-navigation",end["marker"])
            for kind in ["Buffer","Texture","Program","Shader"]:check("balanced "+kind,end["calls"].get("create"+kind,0),end["calls"].get("delete"+kind,0))
            check("no JS errors",0,len(errs));results.append({"viewport":[w,h],"dpr":dpr,"mode":mode,"checks":checks,"resource_counts":end["calls"]});ctx.close()
        ctx=b.new_context();p2=ctx.new_page();p2.add_init_script("const old=HTMLCanvasElement.prototype.getContext;HTMLCanvasElement.prototype.getContext=function(t,...a){return t==='webgl2'?null:old.call(this,t,...a)}")
        p2.goto("http://127.0.0.1:3000/",wait_until="networkidle");expect(p2.locator("#sphere-embed-root")).to_have_attribute("data-scene-status","fallback");fallback=True;ctx.close();b.close()
    report={"profiles":len(results),"checks":sum(len(r["checks"]) for r in results),"failures":[c for r in results for c in r["checks"] if not c["pass"]],"fallback":fallback,"results":results}
    out=Path("recovery-output");out.mkdir(exist_ok=True);(out/"scene-compare-v6.json").write_text(json.dumps(report,indent=2));print("SCENE_COMPARE "+json.dumps(report))
    if report["failures"] or len(results)!=4:raise SystemExit("Scene subset failed")
if __name__=="__main__":main()
