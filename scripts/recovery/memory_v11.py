"""V11 repeat vs idle with V8 JIT enabled/disabled; diagnostic, not a proposed production flag."""
import json,sys,time,statistics
from pathlib import Path
from playwright.sync_api import sync_playwright
from heap_v9 import snapshot,analyze
OUT=Path("recovery-output")
def main():
    engine,mode=sys.argv[1:3];rows=[]
    with sync_playwright() as p:
        args=["--enable-webgl","--use-angle=swiftshader","--enable-unsafe-swiftshader"]
        if engine=="jitless":args.append("--js-flags=--jitless")
        b=p.chromium.launch(headless=True,args=args)
        for trial in range(1,6):
            c=b.new_context(viewport={"width":390,"height":844},reduced_motion="reduce")
            page=c.new_page();cdp=c.new_cdp_session(page);cdp.send("HeapProfiler.enable")
            def ev(expr):
                r=cdp.send("Runtime.evaluate",{"expression":expr,"returnByValue":True,"silent":True})
                if r.get("exceptionDetails"):raise RuntimeError("CDP evaluation failed")
                return r["result"].get("value")
            def wait(expr):
                deadline=time.monotonic()+15
                while time.monotonic()<deadline:
                    if ev(expr):return
                    time.sleep(.05)
                raise RuntimeError("Readiness timeout")
            page.goto("http://127.0.0.1:3000/",wait_until="networkidle")
            ready="document.querySelector('#sphere-embed-root')?.dataset.sceneStatus"
            wait(ready+"==='ready'||"+ready+"==='fallback'")
            initialStatus=ev(ready)
            def cycle():
                ev("document.querySelector('#work a[href=\"/projects/elmento\"]').click();true")
                wait("location.pathname==='/projects/elmento'&&!document.querySelector('#sphere-embed-root')")
                ev("document.querySelector('a[href=\"/#work\"]').click();true")
                wait("location.pathname==='/'&&("+ready+"==='ready'||"+ready+"==='fallback')")
            cycle();time.sleep(1)
            def sample():
                cdp.send("HeapProfiler.collectGarbage")
                return {"heap":cdp.send("Runtime.getHeapUsage"),"dom":cdp.send("Memory.getDOMCounters"),"historyLength":ev("history.length"),"sceneStatus":ev(ready)}
            before=sample();graph0=analyze(snapshot(cdp)) if trial==1 else None
            samples=[];durations=[]
            for i in range(12):
                t=time.monotonic()
                if mode=="repeat":cycle()
                d=time.monotonic()-t
                if d>2:raise RuntimeError("Matched cycle deadline exceeded")
                time.sleep(max(0,2-d));samples.append(sample());durations.append(time.monotonic()-t)
            graph1=analyze(snapshot(cdp)) if trial==1 else None
            graph=None
            if graph0 and graph1:
                code0=graph0["groups"].get("code",{}).get("bytes",0);code1=graph1["groups"].get("code",{}).get("bytes",0)
                graph={"deltaBytes":graph1["selfBytes"]-graph0["selfBytes"],"codeDeltaBytes":code1-code0,"topDominators":graph1["topDominators"][:10]}
            row={"engine":engine,"mode":mode,"trial":trial,"viewport":[390,844],"before":before,"samples":samples,"durations":durations,"graph":graph,"initialSceneStatus":initialStatus,"finalSceneStatus":ev(ready)}
            rows.append(row);print("MEMORY_V11 "+json.dumps(row,separators=(",",":")),flush=True);c.close()
        b.close()
    OUT.mkdir(exist_ok=True);(OUT/("memory-"+engine+"-"+mode+"-v11.json")).write_text(json.dumps(rows,indent=2))
if __name__=="__main__":main()
