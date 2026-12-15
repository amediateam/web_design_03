"""V8 local lifecycle and memory sampling. Own implementation only, no original assets."""
import json
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
OUT=Path("recovery-output")
INIT="""(()=>{const s={gpu:{},listeners:{},frames:0,marker:'v8'};window.__localV8=s;const seen=new WeakSet();const hit=(o,k)=>o[k]=(o[k]||0)+1;const old=HTMLCanvasElement.prototype.getContext;HTMLCanvasElement.prototype.getContext=function(t,...a){const c=old.call(this,t,...a);if(c&&t==='webgl2'&&!seen.has(c)){seen.add(c);for(const k of ['createBuffer','deleteBuffer','createTexture','deleteTexture','createProgram','deleteProgram','createShader','deleteShader','drawElements']){const f=c[k];c[k]=function(...a){hit(s.gpu,k);return f.apply(this,a)}}}return c};const add=EventTarget.prototype.addEventListener,remove=EventTarget.prototype.removeEventListener;const events=new Set(['resize','visibilitychange','focus','change','webglcontextlost','webglcontextrestored']);const scope=(e,t)=>e===window?'window':e===document?'document':e instanceof MediaQueryList?'mediaquery':e instanceof HTMLCanvasElement?'canvas':null;EventTarget.prototype.addEventListener=function(t,...a){const k=scope(this,t);if(k&&events.has(t))hit(s.listeners,'add:'+k+':'+t);return add.call(this,t,...a)};EventTarget.prototype.removeEventListener=function(t,...a){const k=scope(this,t);if(k&&events.has(t))hit(s.listeners,'remove:'+k+':'+t);return remove.call(this,t,...a)}})()"""
def metrics(page,cdp,phase):
    cdp.send("HeapProfiler.collectGarbage")
    return {"phase":phase,"dom":cdp.send("Memory.getDOMCounters"),"heap":cdp.send("Runtime.getHeapUsage"),"counters":page.evaluate("JSON.parse(JSON.stringify(window.__localV8))"),"canvas":page.locator("canvas").count(),"visibility":page.evaluate("document.visibilityState")}
def main():
    records=[]
    with sync_playwright() as p:
        b=p.chromium.launch(headless=True,args=["--enable-webgl","--use-angle=swiftshader","--enable-unsafe-swiftshader"])
        for w,h,mode in [(1440,900,"reduce"),(390,844,"reduce"),(390,844,"no-preference")]:
            ctx=b.new_context(viewport={"width":w,"height":h},reduced_motion=mode)
            page=ctx.new_page();page.add_init_script(INIT);errors=[];page.on("pageerror",lambda e:errors.append(type(e).__name__))
            cdp=ctx.new_cdp_session(page);cdp.send("HeapProfiler.enable")
            row={"viewport":[w,h],"mode":mode,"checks":[],"samples":[]}
            def check(name,expected,actual):row["checks"].append({"name":name,"expected":expected,"actual":actual,"pass":expected==actual})
            try:
                page.goto("http://127.0.0.1:3000/",wait_until="networkidle")
                root=page.locator("#sphere-embed-root");expect(root).to_have_attribute("data-scene-status","ready")
                row["samples"].append(metrics(page,cdp,"initial-home"))
                for cycle,slug in enumerate(["elmento","gotbit","reso"],1):
                    tabs=page.get_by_role("tab");tabs.nth(1).click();check("selection "+str(cycle),"true",tabs.nth(1).get_attribute("aria-selected"))
                    if w<=479:
                        toggle=page.locator(".mobile-nav-toggle");toggle.click();expect(toggle).to_have_attribute("aria-expanded","true")
                        page.keyboard.press("Escape");expect(toggle).to_have_attribute("aria-expanded","false");check("focus "+str(cycle),True,toggle.evaluate("e=>document.activeElement===e"))
                    page.locator('#work a[href="/projects/'+slug+'"]').click();page.wait_for_url("**/projects/"+slug);expect(root).to_have_count(0)
                    page.wait_for_function("(n)=>window.__localV8?.gpu?.deleteProgram>=n",arg=cycle)
                    m=metrics(page,cdp,"case-"+str(cycle));row["samples"].append(m);g=m["counters"]["gpu"]
                    check("same document "+str(cycle),"v8",m["counters"]["marker"])
                    for k in ["Buffer","Texture","Program","Shader"]:check("balanced "+k+" "+str(cycle),g.get("create"+k,0),g.get("delete"+k,0))
                    page.get_by_role("link",name="Back to projects").click();page.wait_for_url("**/#work");expect(root).to_have_attribute("data-scene-status","ready")
                    check("reset selection "+str(cycle),"true",page.get_by_role("tab").nth(0).get_attribute("aria-selected"))
                    row["samples"].append(metrics(page,cdp,"home-"+str(cycle)))
                # Actual tab switch: record observed visibility, never dispatch synthetic events as proof.
                second=ctx.new_page();second.goto("about:blank");second.bring_to_front();page.wait_for_timeout(300)
                row["visibilityBackground"]=page.evaluate("document.visibilityState");page.bring_to_front();row["visibilityForeground"]=page.evaluate("document.visibilityState");second.close()
                check("page errors",0,len(errors))
            except Exception as e:row["probeError"]=type(e).__name__;check("probe completed",True,False)
            finally:ctx.close()
            records.append(row)
        # Isolated context-loss/restore test: resource counts across GPU loss are not live-byte measures.
        ctx=b.new_context(viewport={"width":390,"height":844},reduced_motion="reduce")
        page=ctx.new_page();page.add_init_script(INIT);errors=[];page.on("pageerror",lambda e:errors.append(type(e).__name__))
        page.goto("http://127.0.0.1:3000/",wait_until="networkidle")
        root=page.locator("#sphere-embed-root");expect(root).to_have_attribute("data-scene-status","ready")
        loss={"status":"HOLD","checks":[]}
        supported=page.evaluate("""()=>{const c=document.querySelector('#sphere-embed-root canvas').getContext('webgl2');const ext=c.getExtension('WEBGL_lose_context');if(!ext)return false;window.__v8Loss=ext;ext.loseContext();return true}""")
        if supported:
            try:
                expect(root).to_have_attribute("data-scene-status","lost",timeout=8000)
                loss["lost"]=True;page.wait_for_timeout(500);page.evaluate("window.__v8Loss.restoreContext()")
                expect(root).to_have_attribute("data-scene-status","ready",timeout=12000)
                loss["restored"]=True;loss["status"]="PASS" if not errors else "FAIL"
            except Exception as e:loss["status"]="FAIL";loss["error"]=type(e).__name__
        loss["errors"]=len(errors);ctx.close();b.close()
    result={"profiles":records,"contextLoss":loss,"checks":sum(len(r["checks"]) for r in records),"failures":[{"viewport":r["viewport"],"mode":r["mode"],**c} for r in records for c in r["checks"] if not c["pass"]]}
    OUT.mkdir(exist_ok=True);(OUT/"runtime-local-v8.json").write_text(json.dumps(result,indent=2))
    print("RUNTIME_LOCAL "+json.dumps(result),flush=True)
    if result["failures"] or loss["status"]!="PASS":raise SystemExit("Local runtime gate not passed")
if __name__=="__main__":main()
