"""Five fresh normal-motion candidate sessions per viewport: rotation, transition, reduced-motion switch."""
import json,sys
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
from render_v12 import INIT,READ
OUT=Path("recovery-output")
def main():
    profile=sys.argv[1];w,h=(1440,900) if profile=="desktop" else (390,844);rows=[]
    with sync_playwright() as p:
        b=p.chromium.launch(headless=True,args=["--enable-webgl","--use-angle=swiftshader","--enable-unsafe-swiftshader"])
        for trial in range(1,6):
            ctx=b.new_context(viewport={"width":w,"height":h},reduced_motion="no-preference");page=ctx.new_page();page.add_init_script(INIT);errors=[];page.on("pageerror",lambda e:errors.append(e.name))
            page.goto("http://127.0.0.1:3000/",wait_until="networkidle");root=page.locator("#sphere-embed-root");expect(root).to_have_attribute("data-scene-status","ready")
            page.wait_for_timeout(300);before=page.evaluate(READ);points=[]
            for fx,fy in [(0.3,.6),(.7,.65),(.5,.7),(.2,.8),(.8,.8)]:
                x,y=w*fx,h*fy
                if page.evaluate("([x,y])=>document.elementFromPoint(x,y)?.tagName==='CANVAS'",[x,y]):
                    page.mouse.move(x,y);page.wait_for_timeout(100);points.append({"x":x,"y":y,"draws":len(page.evaluate(READ)["draws"])})
            page.get_by_role("button",name="Expand sphere").click();expect(root).to_have_attribute("data-expanded","true")
            page.wait_for_timeout(450);after=page.evaluate(READ);page.wait_for_timeout(350);idle=page.evaluate(READ)
            page.emulate_media(reduced_motion="reduce");expect(root).to_have_attribute("data-motion-preference","reduce")
            page.get_by_role("button",name="Collapse sphere").click();expect(root).to_have_attribute("data-expanded","false");page.wait_for_timeout(200);reduced=page.evaluate(READ);page.wait_for_timeout(350);end=page.evaluate(READ)
            checks={"pointerDraw":bool(points) and points[-1]["draws"]>len(before["draws"]),"transitionDraw":len(after["draws"])>len(before["draws"]),"idleStable":after["draws"]==idle["draws"],"reducedStable":reduced["draws"]==end["draws"],"noErrors":not errors}
            row={"profile":profile,"trial":trial,"points":points,"before":len(before["draws"]),"expanded":len(after["draws"]),"reduced":len(reduced["draws"]),"checks":checks,"errors":errors};rows.append(row);print("MOTION_V12 "+json.dumps(row),flush=True);ctx.close()
        b.close()
    OUT.mkdir(exist_ok=True);(OUT/("motion-"+profile+"-v12.json")).write_text(json.dumps(rows,indent=2))
    if any(not all(r["checks"].values()) for r in rows):raise SystemExit("Motion gate failed")
if __name__=="__main__":main()
