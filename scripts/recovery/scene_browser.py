"""Public observation, passive counters in isolated instrumented browser; no asset bodies or screenshots persisted."""
import json
from pathlib import Path
from playwright.sync_api import sync_playwright
INIT="""()=>{const s={contexts:[],calls:{},raf:0};Object.defineProperty(window,'__recoveryScene',{value:s});const old=HTMLCanvasElement.prototype.getContext;HTMLCanvasElement.prototype.getContext=function(type,...args){const c=old.call(this,type,...args);if(c&&['webgl','webgl2','experimental-webgl'].includes(type)&&!s.contexts.some(x=>x.ctx===c)){s.contexts.push({ctx:c,canvas:this,type});for(const k of ['drawArrays','drawElements','createTexture','deleteTexture','createBuffer','deleteBuffer','createProgram','deleteProgram','createShader','deleteShader','createFramebuffer','deleteFramebuffer','createRenderbuffer','deleteRenderbuffer']){const f=c[k];if(typeof f==='function'){try{c[k]=function(...a){s.calls[k]=(s.calls[k]||0)+1;return f.apply(this,a)}}catch{}}}}return c};const raf=window.requestAnimationFrame;window.requestAnimationFrame=function(cb){return raf.call(this,t=>{s.raf++;cb(t)})}}"""
READ="""()=>{const s=window.__recoveryScene;const root=document.getElementById('sphere-embed-root');return {viewport:[innerWidth,innerHeight],dpr:devicePixelRatio,scrollY,three:window.THREE?.REVISION??null,root:root?{rect:((r)=>[r.x,r.y,r.width,r.height])(root.getBoundingClientRect()),children:root.children.length}:null,canvases:[...document.querySelectorAll('canvas')].map(c=>{const r=c.getBoundingClientRect(),st=getComputedStyle(c);return {width:c.width,height:c.height,rect:[r.x,r.y,r.width,r.height],visibility:st.visibility,pointerEvents:st.pointerEvents,cursor:st.cursor,root:!!root?.contains(c)}}),contexts:s.contexts.map(x=>({type:x.type,lost:x.ctx.isContextLost(),drawingBuffer:[x.ctx.drawingBufferWidth,x.ctx.drawingBufferHeight],attributes:x.ctx.getContextAttributes(),maxTextureSize:x.ctx.getParameter(x.ctx.MAX_TEXTURE_SIZE)})),calls:{...s.calls},raf:s.raf,reduced:matchMedia('(prefers-reduced-motion: reduce)').matches,bodyOverflow:getComputedStyle(document.body).overflow}}"""
def main():
    records=[]
    with sync_playwright() as p:
        browser=p.chromium.launch(headless=True,args=["--enable-webgl","--use-angle=swiftshader","--enable-unsafe-swiftshader"])
        for w,h,dpr,mode in [(1440,900,1,"no-preference"),(1440,900,2,"reduce"),(390,844,2,"no-preference"),(390,844,1,"reduce")]:
            ctx=browser.new_context(viewport={"width":w,"height":h},device_scale_factor=dpr,reduced_motion=mode)
            page=ctx.new_page();page.add_init_script("("+INIT+")()");errors=[];page.on("pageerror",lambda e:errors.append(type(e).__name__))
            r=page.goto("https://www.relate.studio/",wait_until="domcontentloaded",timeout=60000)
            obs=[]
            def snap(phase):obs.append({"phase":phase,"data":page.evaluate(READ)})
            snap("startup");page.wait_for_timeout(4500);snap("settled")
            canvas=page.locator("#sphere-embed-root canvas").first
            if canvas.count():
                box=canvas.bounding_box()
                if box and box["width"]>0 and box["height"]>0:
                    x=max(1,min(w-2,box["x"]+box["width"]*.5));y=max(1,min(h-2,box["y"]+box["height"]*.5))
                    page.mouse.move(x,y);page.wait_for_timeout(300);snap("pointer-center")
                    page.mouse.move(max(1,min(w-2,x+60)),max(1,min(h-2,y+40)),steps=5);page.wait_for_timeout(300);snap("pointer-move")
                    # No click: tiles may navigate or open external content.
                    page.mouse.move(1,1);snap("pointer-away")
            page.set_viewport_size({"width":w-20,"height":h-20});page.wait_for_timeout(1200);snap("resize")
            page.evaluate("window.scrollTo(0,1200)");page.wait_for_timeout(1200);snap("scroll")
            records.append({"viewport":[w,h],"dpr":dpr,"mode":mode,"http":r.status if r else None,"errors":len(errors),"observations":obs});ctx.close()
        browser.close()
    out=Path("recovery-output");out.mkdir(exist_ok=True);(out/"scene-browser-v6.json").write_text(json.dumps(records,indent=2))
    for r in records:print("SCENE_BROWSER "+json.dumps(r))
    if len(records)!=4 or any(r["http"]!=200 for r in records):raise SystemExit("Acquisition incomplete")
if __name__=="__main__":main()
