"""Matched local warm-route control, and targeted original runtime observations."""
import json,sys
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
from runtime_local import INIT as LOCAL_INIT,metrics
from runtime_original import INIT as ORIGINAL_INIT,READ
OUT=Path("recovery-output")
def memory(browser):
    rows=[]
    for w,h in [(1440,900),(390,844)]:
        for mode in ["repeat","idle"]:
            ctx=browser.new_context(viewport={"width":w,"height":h},reduced_motion="reduce")
            page=ctx.new_page();page.add_init_script(LOCAL_INIT);cdp=ctx.new_cdp_session(page);cdp.send("HeapProfiler.enable")
            page.goto("http://127.0.0.1:3000/",wait_until="networkidle")
            root=page.locator("#sphere-embed-root");expect(root).to_have_attribute("data-scene-status","ready")
            def cycle():
                page.locator('#work a[href="/projects/elmento"]').click();page.wait_for_url("**/projects/elmento");expect(root).to_have_count(0)
                page.get_by_role("link",name="Back to projects").click();page.wait_for_url("**/#work");expect(root).to_have_attribute("data-scene-status","ready")
            cycle();samples=[metrics(page,cdp,"warm")]
            for i in range(1,7):
                if mode=="repeat":cycle()
                else:page.wait_for_timeout(500)
                page.wait_for_timeout(300)
                samples.append(metrics(page,cdp,str(i)))
            rows.append({"viewport":[w,h],"mode":mode,"samples":samples})
            ctx.close()
    return rows
def original(browser):
    rows=[]
    for w,h in [(1440,900),(390,844)]:
        ctx=browser.new_context(viewport={"width":w,"height":h},reduced_motion="reduce")
        page=ctx.new_page();page.add_init_script(ORIGINAL_INIT);page.goto("https://www.relate.studio/",wait_until="domcontentloaded")
        page.wait_for_timeout(3500);cdp=ctx.new_cdp_session(page)
        listeners=[]
        for target,expression in [("window","window"),("document","document"),("sphere","document.querySelector('#sphere-embed-root')"),("canvas","document.querySelector('#sphere-embed-root canvas')")]:
            ob=cdp.send("Runtime.evaluate",{"expression":expression,"objectGroup":"v8-listener-audit"})["result"]
            if ob.get("objectId") and ob.get("subtype")!="null":
                data=cdp.send("DOMDebugger.getEventListeners",{"objectId":ob["objectId"]})["listeners"]
                listeners.append({"target":target,"events":[{"type":e["type"],"useCapture":e["useCapture"],"passive":e["passive"],"once":e["once"]} for e in data]})
        cdp.send("Runtime.releaseObjectGroup",{"objectGroup":"v8-listener-audit"})
        r={"viewport":[w,h],"listeners":listeners,"initial":page.evaluate(READ)}
        second=ctx.new_page();second.goto("about:blank");second.bring_to_front();page.wait_for_timeout(400)
        r["background"]=page.evaluate(READ);page.bring_to_front();r["foreground"]=page.evaluate(READ);second.close()
        if w<480:
            button=page.locator(".icon-button.is-mob").first
            try:
                button.click(timeout=5000);page.wait_for_timeout(750)
                menu=page.locator(".small-menu")
                r["menuOpened"]=page.evaluate(READ)["menu"]
                r["menuControls"]=menu.evaluate("""e=>[...e.querySelectorAll('button,[role=button],a,[class*=close]')].map(n=>({tag:n.tagName,classes:[...n.classList].filter(x=>/^[\\w-]{1,80}$/.test(x)),visible:!!(n.getBoundingClientRect().width&&n.getBoundingClientRect().height)}))""")
                close=menu.locator("button[class*=close], [role=button][class*=close], [class*=close]:not(a)").filter(visible=True)
                if close.count()==1:
                    close.click(timeout=2500);page.wait_for_timeout(750);r["menuAfterClose"]=page.evaluate(READ)["menu"]
            except Exception as e:r["menuProbeError"]=type(e).__name__
        # Safe same-origin public route navigation, only direct known URL and back; no form/tile actions.
        page.goto("https://www.relate.studio/projects/elmento",wait_until="domcontentloaded");page.wait_for_timeout(500)
        r["case"]=page.evaluate(READ);page.go_back(wait_until="domcontentloaded");page.wait_for_timeout(800);r["back"]=page.evaluate(READ)
        rows.append(r);ctx.close()
    return rows
def main():
    mode=sys.argv[1]
    with sync_playwright() as p:
        b=p.chromium.launch(headless=True,args=["--enable-webgl","--use-angle=swiftshader","--enable-unsafe-swiftshader"])
        rows=memory(b) if mode=="memory" else original(b)
        b.close()
    OUT.mkdir(exist_ok=True);(OUT/("runtime-extra-"+mode+"-v8.json")).write_text(json.dumps(rows,indent=2))
    for r in rows:print("RUNTIME_EXTRA "+json.dumps(r),flush=True)
if __name__=="__main__":main()
