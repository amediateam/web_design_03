"""V12 isolated RC2 vs sphere candidate, five clean contexts per viewport, resource accounting."""
import json,sys,time
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
OUT=Path("recovery-output")
INIT="""(()=>{const s={calls:{},draws:[],marker:"v12",contexts:[]};window.__v12local=s;const orig=HTMLCanvasElement.prototype.getContext;HTMLCanvasElement.prototype.getContext=function(t,...a){const c=orig.call(this,t,...a);if(c&&t==='webgl2'&&!s.contexts.includes(c)){s.contexts.push(c);for(const k of ['createBuffer','deleteBuffer','createTexture','deleteTexture','createProgram','deleteProgram','createShader','deleteShader','drawElements']){const f=c[k];c[k]=function(...a){s.calls[k]=(s.calls[k]||0)+1;if(k==='drawElements')s.draws.push(a[1]);return f.apply(this,a)}}}return c}})()"""
READ="""()=>{const s=window.__v12local,c=document.querySelector('#sphere-embed-root canvas'),r=c?.getBoundingClientRect();return {time:performance.now(),calls:{...s.calls},draws:s.draws.slice(),buffer:c?[c.width,c.height]:null,rect:r?[r.x,r.y,r.width,r.height]:null,marker:s.marker,overflow:document.documentElement.scrollWidth-innerWidth}}"""
def main():
    variant,profile=sys.argv[1:3];candidate=variant=="candidate";w,h=(1440,900) if profile=="desktop" else (390,844);n=39 if profile=="desktop" else 26;rows=[]
    with sync_playwright() as p:
        b=p.chromium.launch(headless=True,args=["--enable-webgl","--use-angle=swiftshader","--enable-unsafe-swiftshader"])
        for trial in range(1,6):
            ctx=b.new_context(viewport={"width":w,"height":h},reduced_motion="reduce");page=ctx.new_page();page.add_init_script(INIT);errors=[];page.on("pageerror",lambda e:errors.append(e.name));checks=[]
            def check(name,ok):checks.append({"name":name,"pass":bool(ok)})
            started=time.monotonic();response=page.goto("http://127.0.0.1:3000/",wait_until="domcontentloaded")
            root=page.locator("#sphere-embed-root");expect(root).to_have_attribute("data-scene-status","ready",timeout=15000)
            readiness=(time.monotonic()-started)*1000;page.wait_for_timeout(400);before=page.evaluate(READ);page.wait_for_timeout(400);idle=page.evaluate(READ)
            check("HTTP",response.status==200);check("one draw at startup",before["calls"].get("drawElements")==1);check("idle stable",before["draws"]==idle["draws"]);check("expected index count",before["draws"]==[288*(n if candidate else 1)]);check("no overflow",before["overflow"]<=1)
            if candidate:
                expect(root).to_have_attribute("data-tile-count",str(n))
                page.get_by_role("button",name="Next tile").focus();page.keyboard.press("Enter");expect(root).to_have_attribute("data-selected-tile","0")
                page.get_by_role("button",name="Previous tile").click();expect(root).to_have_attribute("data-selected-tile",str(n-1))
                page.get_by_role("button",name="Expand sphere").click();expect(root).to_have_attribute("data-expanded","true");page.wait_for_timeout(150);expanded=page.evaluate(READ)
                page.wait_for_timeout(300);check("reduced motion stable",expanded["draws"]==page.evaluate(READ)["draws"])
                page.get_by_role("button",name="Collapse sphere").click();expect(root).to_have_attribute("data-expanded","false")
                page.get_by_role("button",name="Reset sphere").click();expect(root).to_have_attribute("data-selected-tile","")
                # Actual pointer events, only canvas targets. No synthetic clicks.
                hits=0
                for fx,fy in [(0.5,.55),(.4,.6),(.6,.6),(.5,.7),(.35,.65),(.65,.65),(.5,.45),(.45,.8),(.55,.8)]:
                    x,y=w*fx,h*fy
                    if page.evaluate("([x,y])=>document.elementFromPoint(x,y)?.tagName==='CANVAS'",[x,y]):
                        page.mouse.click(x,y);page.wait_for_timeout(80)
                        if root.get_attribute("data-selected-tile")!="":hits+=1;break
                check("pointer selection",hits>0)
                page.get_by_role("button",name="Reset sphere").click()
            page.set_viewport_size({"width":w-20,"height":h-20});page.wait_for_timeout(400);resized=page.evaluate(READ);check("resize",resized["buffer"]==[w-20,h-20]);check("resize draw",len(resized["draws"])>len(before["draws"]))
            page.locator('#work a[href="/projects/elmento"]').click();page.wait_for_url("**/projects/elmento");expect(root).to_have_count(0)
            end=page.evaluate(READ)
            for k in ["Buffer","Texture","Program","Shader"]:check("balanced "+k,end["calls"].get("create"+k,0)>0 and end["calls"].get("create"+k)==end["calls"].get("delete"+k))
            check("same document",end["marker"]=="v12");check("no pageerror",not errors)
            row={"variant":variant,"profile":profile,"trial":trial,"viewport":[w,h],"readinessMs":readiness,"initial":before,"idle":idle,"resize":resized,"end":end,"checks":checks,"errors":errors};rows.append(row);print("RENDER_V12 "+json.dumps(row,separators=(",",":")),flush=True);ctx.close()
        b.close()
    OUT.mkdir(exist_ok=True);(OUT/("render-"+variant+"-"+profile+"-v12.json")).write_text(json.dumps(rows,indent=2))
    if any(not c["pass"] for r in rows for c in r["checks"]):raise SystemExit("Renderer acceptance failed")
if __name__=="__main__":main()
