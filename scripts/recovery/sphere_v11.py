"""Validate all center coordinates against an independent mathematical hypothesis, five fresh trials per viewport."""
import json,math,sys,time
from pathlib import Path
from playwright.sync_api import sync_playwright
from interactive_v11 import INIT,READ
OUT=Path("recovery-output")
def main():
    profile=sys.argv[1];w,h,n,radius=(1440,900,39,300) if profile=="desktop" else (390,844,26,160);rows=[]
    init=INIT.replace("positions.length<12","positions.length<100")
    with sync_playwright() as p:
        b=p.chromium.launch(headless=True,args=["--enable-webgl","--use-angle=swiftshader","--enable-unsafe-swiftshader"])
        for trial in range(1,6):
            c=b.new_context(viewport={"width":w,"height":h},reduced_motion="reduce");page=c.new_page();page.add_init_script(init);errors=[];page.on("pageerror",lambda e:errors.append(e.name))
            response=page.goto("https://www.relate.studio/",wait_until="domcontentloaded",timeout=60000)
            deadline=time.monotonic()+40;data=None;settled=False
            while time.monotonic()<deadline:
                data=page.evaluate(READ);scene=data.get("scene")
                if scene and len(scene["positions"])==n and all(abs(math.hypot(*v["position"])-radius)<.02 for v in scene["positions"]):
                    settled=True;break
                page.wait_for_timeout(500)
            pos=[v["position"] for v in (data.get("scene") or {}).get("positions",[])]
            diffs=[]
            if settled:
                for i,v in enumerate(pos):
                    y=1-2*i/(n-1);r=math.sqrt(max(0,1-y*y));a=i*math.pi*(3-math.sqrt(5))
                    expected=[radius*r*math.cos(a),radius*y,radius*r*math.sin(a)]
                    diffs.append(math.dist(v,expected))
            row={"profile":profile,"viewport":[w,h],"trial":trial,"http":response.status,"settled":settled,"meshCount":len(pos),"radius":radius,"maxCenterError":max(diffs) if diffs else None,"positions":pos,"camera":(data.get("scene") or {}).get("camera"),"geometries":(data.get("scene") or {}).get("geometries"),"errors":errors,"time":data.get("time")}
            rows.append(row);print("SPHERE_V11 "+json.dumps(row,separators=(",",":")),flush=True);c.close()
        b.close()
    OUT.mkdir(exist_ok=True);(OUT/("sphere-"+profile+"-v11.json")).write_text(json.dumps(rows,indent=2))
    if any(r["http"]!=200 or r["errors"] for r in rows):raise SystemExit("Acquisition error")
if __name__=="__main__":main()
