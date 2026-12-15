"""Local bundle/interaction baseline, five fresh navigations per route. Hydration readiness proxy, not React internal timing."""
import json,gzip,statistics
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
OUT=Path("recovery-output")
def main():
    chunks=[]
    for f in sorted(Path(".next/static").rglob("*.js")):
        b=f.read_bytes();chunks.append({"path":str(f.relative_to(".next")),"bytes":len(b),"gzipBytes":len(gzip.compress(b,mtime=0))})
    rows=[]
    with sync_playwright() as p:
        b=p.chromium.launch(headless=True,args=["--enable-webgl","--use-angle=swiftshader","--enable-unsafe-swiftshader"])
        for route in ["/","/projects/elmento","/projects/gotbit","/projects/reso"]:
            for i in range(5):
                ctx=b.new_context(viewport={"width":390,"height":844},device_scale_factor=1,reduced_motion="reduce")
                page=ctx.new_page();errors=[];page.on("pageerror",lambda e:errors.append(e.name))
                page.add_init_script("""(()=>{window.__v9gpu={draws:0};const original=HTMLCanvasElement.prototype.getContext;const seen=new WeakSet();HTMLCanvasElement.prototype.getContext=function(t,...a){const gl=original.call(this,t,...a);if(gl&&t==='webgl2'&&!seen.has(gl)){seen.add(gl);const f=gl.drawElements;gl.drawElements=function(...a){window.__v9gpu.draws++;return f.apply(this,a)}}return gl}})()""")
                cdp=ctx.new_cdp_session(page);cdp.send("Performance.enable")
                r=page.goto("http://127.0.0.1:3000"+route,wait_until="domcontentloaded")
                dcl=page.evaluate("performance.now()")
                interaction=None
                if route=="/":
                    root=page.locator("#sphere-embed-root");expect(root).to_have_attribute("data-scene-status","ready")
                    ready=page.evaluate("performance.now()")
                    t=page.get_by_role("tab").nth(1);t.click();expect(t).to_have_attribute("aria-selected","true")
                    interaction=page.evaluate("performance.now()")
                else:
                    expect(page.get_by_role("heading",level=1)).to_be_visible()
                    ready=page.evaluate("performance.now()")
                page.wait_for_timeout(500)
                perf=page.evaluate("""()=>({navigation:performance.getEntriesByType('navigation').map(e=>({domContentLoaded:e.domContentLoadedEventEnd,load:e.loadEventEnd}))[0],scripts:performance.getEntriesByType('resource').filter(e=>e.initiatorType==='script'||new URL(e.name).pathname.endsWith('.js')).map(e=>({path:new URL(e.name).pathname,transfer:e.transferSize,encoded:e.encodedBodySize,decoded:e.decodedBodySize,duration:e.duration})),gpu:window.__v9gpu.draws})""")
                values={x["name"]:x["value"] for x in cdp.send("Performance.getMetrics")["metrics"] if x["name"] in ("ScriptDuration","TaskDuration","LayoutDuration","JSHeapUsedSize","Nodes","JSEventListeners")}
                row={"route":route,"run":i+1,"http":r.status,"errors":errors,"dclObservedMs":dcl,"readyProxyMs":ready,"interactionConfirmedMs":interaction,"performance":perf,"cdp":values}
                rows.append(row);print("BUNDLE_V9 "+json.dumps(row),flush=True);ctx.close()
        b.close()
    report={"chunks":chunks,"runs":rows,"note":"Ready proxy includes WebGL initialization or visible heading; not isolated React hydration time. CDP cumulative durations, not GPU timings."}
    OUT.mkdir(exist_ok=True);(OUT/"bundle-v9.json").write_text(json.dumps(report,indent=2))
    print("BUNDLE_FILES_V9 "+json.dumps(chunks))
    if any(r["http"]!=200 or r["errors"] for r in rows):raise SystemExit("Local baseline errors")
if __name__=="__main__":main()
