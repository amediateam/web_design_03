import json
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
def main():
    results=[]
    evidence=json.loads(Path("docs/recovery/motion-browser-v5.json").read_text())["profiles"]
    with sync_playwright() as p:
        browser=p.chromium.launch(headless=True)
        for r in evidence:
            w,h=r["viewport"];mode=r["mode"]
            ctx=browser.new_context(viewport={"width":w,"height":h},reduced_motion=mode)
            page=ctx.new_page();errors=[]
            page.on("pageerror",lambda e:errors.append(type(e).__name__))
            page.goto("http://127.0.0.1:3000/",wait_until="networkidle")
            root=page.locator(".testimonial-control");tabs=root.get_by_role("tab");panels=root.locator('[role="tabpanel"]')
            checks=[]
            def check(label,expected,actual):
                checks.append({"label":label,"expected":expected,"actual":actual,"pass":expected==actual})
            def state():
                return {"active":[i for i in range(tabs.count()) if tabs.nth(i).get_attribute("aria-selected")=="true"],"visible":[i for i in range(panels.count()) if panels.nth(i).is_visible()]}
            expect(root).to_have_attribute("data-motion-preference",mode)
            check("original tabs",r["interaction"]["count"],tabs.count())
            check("initial active", [r["interaction"]["before"]["swiper"]["realIndex"]],state()["active"])
            check("initial panel",[0],state()["visible"])
            tabs.nth(1).click()
            check("after click active",[r["interaction"]["after"]["swiper"]["realIndex"]],state()["active"])
            check("after click visible",[1],state()["visible"])
            tabs.nth(1).press("End");check("End key",[3],state()["active"])
            tabs.nth(3).press("ArrowRight");check("non-loop boundary",[3],state()["active"])
            tabs.nth(3).press("Home");check("Home key",[0],state()["active"])
            tabs.nth(0).press("ArrowRight");check("ArrowRight key",[1],state()["active"])
            check("focus",True,tabs.nth(1).evaluate("(e)=>document.activeElement===e"))
            for i in range(4):check("ARIA pairing "+str(i),panels.nth(i).get_attribute("id"),tabs.nth(i).get_attribute("aria-controls"))
            newmode="reduce" if mode=="no-preference" else "no-preference"
            page.emulate_media(reduced_motion=newmode);expect(root).to_have_attribute("data-motion-preference",newmode)
            check("live motion preference",newmode,root.get_attribute("data-motion-preference"))
            # Navigate away and back: React subscription is unmounted; reinitialization is deterministic.
            page.goto("http://127.0.0.1:3000/projects/elmento",wait_until="networkidle")
            check("unmounted",0,page.locator(".testimonial-control").count())
            page.goto("http://127.0.0.1:3000/",wait_until="networkidle");expect(page.locator(".testimonial-control")).to_have_attribute("data-motion-preference",newmode)
            check("reinitialized",[0],state()["active"]);check("page errors",0,len(errors))
            results.append({"viewport":[w,h],"mode":mode,"checks":checks});ctx.close()
        browser.close()
    report={"profiles":len(results),"checks":sum(len(r["checks"]) for r in results),"failures":[{"viewport":r["viewport"],"mode":r["mode"],**c} for r in results for c in r["checks"] if not c["pass"]],"results":results}
    Path("recovery-output").mkdir(exist_ok=True)
    Path("recovery-output/motion-compare-v5.json").write_text(json.dumps(report,indent=2))
    print("MOTION_COMPARE "+json.dumps(report))
    if len(results)!=4 or report["failures"]:raise SystemExit("Motion subset comparison failed")
if __name__=="__main__":main()
