"""Targeted quaternion call arguments, measured before and after real input; no source bytes."""
import json,sys,time
from pathlib import Path
from playwright.sync_api import sync_playwright
from dynamics_v13 import HOOK,MOTION
OUT=Path("recovery-output")
EXTRA="""const proto=v?.Quaternion?.prototype;if(proto&&!proto.__v13Observed){Object.defineProperty(proto,'__v13Observed',{value:true});const push=(method,args,result)=>{const a=state.math??=[];a.push({t:performance.now(),method,args,result});if(a.length>6000)a.shift()};for(const name of ['setFromAxisAngle','slerp','slerpQuaternions','premultiply','multiply']){const orig=proto[name];if(typeof orig!=='function')continue;proto[name]=function(...a){let args=null;if(name==='setFromAxisAngle'&&a[0]&&Number.isFinite(a[1]))args=[a[0].x,a[0].y,a[0].z,a[1]];else if(name==='slerp'&&a[0]?.isQuaternion&&Number.isFinite(a[1]))args=[...this.toArray(),...a[0].toArray(),a[1]];else if(name==='slerpQuaternions'&&a[0]?.isQuaternion&&a[1]?.isQuaternion&&Number.isFinite(a[2]))args=[...a[0].toArray(),...a[1].toArray(),a[2]];else if(a[0]?.isQuaternion&&Math.abs(a[0].w)>.9998&&Math.hypot(a[0].x,a[0].y,a[0].z)>1e-7)args=[...this.toArray(),...a[0].toArray()];const r=orig.apply(this,a);if(args)push(name,args,this.toArray());return r}}}"""
INSTRUMENT=HOOK.replace("set(v){namespace=", "set(v){"+EXTRA+"namespace=")
def main():
    profile=sys.argv[1];mobile=profile=="mobile";w,h,n,r=(390,844,26,160) if mobile else (1440,900,39,300);rows=[]
    with sync_playwright() as p:
        b=p.chromium.launch(headless=True,args=["--enable-webgl","--use-angle=swiftshader","--enable-unsafe-swiftshader"])
        for trial in range(1,6):
            c=b.new_context(viewport={"width":w,"height":h},is_mobile=mobile,has_touch=mobile,reduced_motion="no-preference")
            c.route("**/*",lambda route:route.abort() if route.request.is_navigation_request() and route.request.frame.parent_frame is None and route.request.url!="https://www.relate.studio/" else route.continue_())
            page=c.new_page();page.add_init_script(INSTRUMENT);errors=[];page.on("pageerror",lambda e:errors.append(e.name));response=page.goto("https://www.relate.studio/",wait_until="domcontentloaded",timeout=60000)
            settled=False;deadline=time.monotonic()+45
            while time.monotonic()<deadline:
                d=page.evaluate(MOTION);s=d["latest"]
                if s and s["n"]==n and len(s["radii"])==3 and all(abs(x-r)<.02 for x in s["radii"]) and d["overflow"]!="hidden":
                    settled=True;break
                page.wait_for_timeout(400)
            phases=[]
            def phase(name,action,delay):
                page.evaluate("window.__v11.math=[];window.__v11.trace=[]")
                start=page.evaluate(MOTION);action();page.wait_for_timeout(delay);end=page.evaluate(MOTION)
                samples=page.evaluate("()=>({math:window.__v11?.math??[],frames:window.__v11?.trace??[]})")
                phases.append({"name":name,"before":start,"after":end,"math":samples["math"],"frames":samples["frames"]})
            if settled:
                phase("idle",lambda:None,900)
                if not mobile:
                    phase("pointer-left",lambda:page.mouse.move(w*.2,h*.65),900)
                    phase("pointer-right",lambda:page.mouse.move(w*.8,h*.65),900)
                for fx,fy in [(.5,.55),(.4,.65),(.6,.65),(.5,.7)]:
                    x,y=round(w*fx),round(h*fy)
                    if page.evaluate("([x,y])=>document.elementFromPoint(x,y)?.tagName==='CANVAS'",[x,y]):
                        phase("tap",lambda:page.touchscreen.tap(x,y) if mobile else page.mouse.click(x,y),1200);break
            row={"profile":profile,"trial":trial,"http":response.status,"settled":settled,"phases":phases,"errors":errors};rows.append(row)
            # Print compact numeric method records; complete metadata as artifact.
            compact={**row,"phases":[{**z,"math":[v for v in z["math"] if v["method"] in ["setFromAxisAngle","slerp","slerpQuaternions"] or v["method"] in ["multiply","premultiply"] and len(v["args"])==8 and abs(v["args"][7])>.99999][:900],"frames":z["frames"][:150]} for z in phases]}
            print("QUAT_V13 "+json.dumps(compact,separators=(",",":")),flush=True);c.close()
        b.close()
    OUT.mkdir(exist_ok=True);(OUT/("quaternion-"+profile+"-v13.json")).write_text(json.dumps(rows))
    if any(r["http"]!=200 or not r["settled"] or r["errors"] for r in rows):raise SystemExit("Acquisition incomplete")
if __name__=="__main__":main()
