"""Five actual pointer/touch trials per variant; discriminate tap from drag, no synthetic DOM events."""
import json,sys
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
from render_v12 import INIT,READ
OUT=Path("recovery-output")
def main():
    profile=sys.argv[1];mobile=profile=="mobile";w,h=(390,844) if mobile else (1440,900);rows=[]
    with sync_playwright() as p:
        b=p.chromium.launch(headless=True,args=["--enable-webgl","--use-angle=swiftshader","--enable-unsafe-swiftshader"])
        for trial in range(1,6):
            c=b.new_context(viewport={"width":w,"height":h},has_touch=mobile,is_mobile=mobile,reduced_motion="reduce");page=c.new_page();page.add_init_script(INIT);errors=[];page.on("pageerror",lambda e:errors.append(e.name))
            page.goto("http://127.0.0.1:3000/",wait_until="networkidle");root=page.locator("#sphere-embed-root");expect(root).to_have_attribute("data-scene-status","ready")
            engine=root.get_attribute("data-sphere-engine");target=None
            # Find actual tappable tile with a bounded set of candidate screen coordinates.
            for fx,fy in [(0.5,.55),(.4,.6),(.6,.6),(.5,.7),(.35,.65),(.65,.65),(.5,.45),(.45,.8),(.55,.8)]:
                x,y=round(w*fx),round(h*fy)
                if page.evaluate("([x,y])=>document.elementFromPoint(x,y)?.tagName==='CANVAS'",[x,y]):
                    if mobile:page.touchscreen.tap(x,y)
                    else:page.mouse.click(x,y)
                    page.wait_for_timeout(100)
                    if root.get_attribute("data-selected-tile")!="":target=(x,y);break
            if target is None:raise RuntimeError("No hit-tested tile")
            selected=root.get_attribute("data-selected-tile")
            page.get_by_role("button",name="Reset sphere").click();expect(root).to_have_attribute("data-selected-tile","")
            x,y=target;start=x-24 if x>40 else x+24
            if mobile:
                cdp=c.new_cdp_session(page);cdp.send("Input.dispatchTouchEvent",{"type":"touchStart","touchPoints":[{"x":start,"y":y}]})
                for i in range(1,7):
                    cdp.send("Input.dispatchTouchEvent",{"type":"touchMove","touchPoints":[{"x":start+(x-start)*i/6,"y":y}]});page.wait_for_timeout(20)
                cdp.send("Input.dispatchTouchEvent",{"type":"touchEnd","touchPoints":[]})
            else:
                page.mouse.move(start,y);page.mouse.down();page.mouse.move(x,y,steps=6);page.mouse.up()
            page.wait_for_timeout(200);dragSelection=root.get_attribute("data-selected-tile")
            row={"profile":profile,"trial":trial,"engine":engine,"tapSelected":selected,"dragSelection":dragSelection,"target":[x,y],"errors":errors,"overflow":page.evaluate(READ)["overflow"]};rows.append(row);print("GESTURE_V13 "+json.dumps(row),flush=True);c.close()
        b.close()
    OUT.mkdir(exist_ok=True);(OUT/("gestures-"+profile+"-v13.json")).write_text(json.dumps(rows))
    if any(r["errors"] or r["overflow"]>1 or not r["tapSelected"] or (r["engine"]=="v13" and r["dragSelection"]!="") for r in rows):raise SystemExit("Gesture gate failed")
if __name__=="__main__":main()
