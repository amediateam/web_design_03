"""V9 matched timing control, CDP-only DOM interaction; no locator/injected selector runtime."""
import json,time
from pathlib import Path
from playwright.sync_api import sync_playwright
from heap_v9 import snapshot,analyze
OUT=Path("recovery-output")
def main():
    rows=[]
    with sync_playwright() as p:
        b=p.chromium.launch(headless=True,args=["--enable-webgl","--use-angle=swiftshader","--enable-unsafe-swiftshader"])
        for w,h in [(1440,900),(390,844)]:
            for mode in ["repeat","idle"]:
                c=b.new_context(viewport={"width":w,"height":h},reduced_motion="reduce")
                page=c.new_page();cdp=c.new_cdp_session(page);cdp.send("HeapProfiler.enable")
                def ev(expr):
                    r=cdp.send("Runtime.evaluate",{"expression":expr,"returnByValue":True,"silent":True})
                    if r.get("exceptionDetails"):raise RuntimeError("CDP evaluation failed")
                    return r["result"].get("value")
                def wait(expr):
                    t=time.monotonic()+15
                    while time.monotonic()<t:
                        if ev(expr):return
                        time.sleep(.05)
                    raise RuntimeError("Readiness timeout")
                page.goto("http://127.0.0.1:3000/",wait_until="networkidle")
                ready="document.querySelector('#sphere-embed-root')?.dataset.sceneStatus==='ready'"
                wait(ready)
                def cycle():
                    ev("document.querySelector('#work a[href=\"/projects/elmento\"]').click();true")
                    wait("location.pathname==='/projects/elmento'&&!document.querySelector('#sphere-embed-root')")
                    ev("document.querySelector('a[href=\"/#work\"]').click();true")
                    wait("location.pathname==='/'&&("+ready+")")
                cycle();time.sleep(1)
                before=analyze(snapshot(cdp));samples=[];times=[]
                for i in range(8):
                    t=time.monotonic()
                    if mode=="repeat":cycle()
                    duration=time.monotonic()-t
                    if duration>2:raise RuntimeError("Matched cycle deadline exceeded")
                    time.sleep(max(0,2-duration));cdp.send("HeapProfiler.collectGarbage")
                    times.append(time.monotonic()-t);samples.append({"heap":cdp.send("Runtime.getHeapUsage")["usedSize"],"dom":cdp.send("Memory.getDOMCounters")})
                after=analyze(snapshot(cdp))
                growth=[]
                for k in set(before["groups"])|set(after["groups"]):
                    a=after["groups"].get(k,{"bytes":0,"count":0});z=before["groups"].get(k,{"bytes":0,"count":0})
                    growth.append({"type":k,"deltaBytes":a["bytes"]-z["bytes"],"deltaCount":a["count"]-z["count"]})
                for x in (before,after):del x["groups"]
                row={"viewport":[w,h],"mode":mode,"before":before,"after":after,"growth":sorted(growth,key=lambda x:x["deltaBytes"],reverse=True)[:30],"samples":samples,"cycleSeconds":times,"note":"CDP evaluate returnByValue only, no persistent handles; identical 2s dwell budget. Chromium profiler overhead remains."}
                rows.append(row);print("MATCHED_V9 "+json.dumps(row),flush=True);c.close()
        b.close()
    OUT.mkdir(exist_ok=True);(OUT/"matched-memory-v9.json").write_text(json.dumps(rows,indent=2))
if __name__=="__main__":main()
