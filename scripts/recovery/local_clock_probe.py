import json
from pathlib import Path
from playwright.sync_api import sync_playwright
def main():
    reports=[]
    with sync_playwright() as p:
        browser=p.chromium.launch(headless=True)
        for size in [{"width":1440,"height":900},{"width":390,"height":844}]:
            ctx=browser.new_context(viewport=size,timezone_id="UTC",locale="en-US")
            page=ctx.new_page()
            errors=[]
            page.on("pageerror",lambda e:errors.append(str(e)[:200]))
            page.on("console",lambda m:errors.append(m.text[:200]) if m.type=="error" else None)
            page.clock.install(time=__import__("datetime").datetime(2026,1,15,8,23,50,tzinfo=__import__("datetime").timezone.utc))
            response=page.goto("http://127.0.0.1:3000/",wait_until="networkidle")
            assert response and response.status==200
            from playwright.sync_api import expect
            for selector in ["#time-barcelona","#time-belgrade"]:
                expect(page.locator(selector)).to_have_text("09:23")
            page.clock.run_for(15000)
            for selector in ["#time-barcelona","#time-belgrade"]:
                expect(page.locator(selector)).to_have_text("09:24")
            assert not errors,errors
            reports.append({"viewport":size,"initial":"09:23","rollover":"09:24","page_errors":len(errors),"status":"PASS"})
            ctx.close()
        browser.close()
    Path("recovery-output").mkdir(exist_ok=True)
    Path("recovery-output/local-clock-v2.json").write_text(json.dumps(reports,indent=2))
    print("LOCAL_CLOCK_V2 "+json.dumps(reports))
if __name__=="__main__":main()
