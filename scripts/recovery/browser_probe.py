import json
import re
from pathlib import Path
from playwright.sync_api import sync_playwright
OUT=Path("recovery-output")
SELECTORS=[".small-menu",".new-header-wrapper",".icon-button.is-mob",".section-testimonials",".testimonials-tab",".team-item",".team-wrapper",".mwg_effect020","#sphere-embed-root","canvas","video.footer-video","#time-barcelona","#time-belgrade"]
def read(page):
    return page.evaluate("""selectors => Object.fromEntries(selectors.map(s=>{const nodes=[...document.querySelectorAll(s)];return [s,{count:nodes.length,visible:nodes.filter(n=>{const r=n.getBoundingClientRect(),c=getComputedStyle(n);return r.width>0&&r.height>0&&c.visibility!=='hidden'&&c.display!=='none'&&Number(c.opacity)>0}).length,first:nodes[0]?{display:getComputedStyle(nodes[0]).display,visibility:getComputedStyle(nodes[0]).visibility,opacity:getComputedStyle(nodes[0]).opacity,transform:getComputedStyle(nodes[0]).transform,ariaExpanded:nodes[0].getAttribute('aria-expanded')}:null}]}))""",SELECTORS)
def main():
    OUT.mkdir(exist_ok=True)
    report=[]
    with sync_playwright() as p:
        browser=p.chromium.launch(headless=True)
        for size in [{"width":1440,"height":900},{"width":390,"height":844}]:
            context=browser.new_context(viewport=size,timezone_id="UTC",locale="en-US",reduced_motion="reduce")
            page=context.new_page()
            # Observe public client runtime only; no form submissions or external navigation.
            errors=[];page.on("pageerror",lambda e:errors.append(type(e).__name__))
            try:
                response=page.goto("https://www.relate.studio/",wait_until="domcontentloaded",timeout=60000)
                page.wait_for_timeout(6500)
                before=read(page)
                clocks={}
                for selector in ["#time-barcelona","#time-belgrade"]:
                    el=page.locator(selector).first
                    if el.count():
                        value=el.inner_text(timeout=3000).strip()
                        clocks[selector]=value if re.fullmatch(r"[0-9: .APMapm]+",value) else "present-format-unclassified"
                page.evaluate("window.scrollTo(0,Math.min(1200,document.documentElement.scrollHeight-window.innerHeight))")
                page.wait_for_timeout(1600)
                after=read(page)
                report.append({"viewport":size,"status":response.status if response else None,"before":before,"after_scroll":after,"scrollY":page.evaluate("window.scrollY"),"clocks":clocks,"clock_reference":page.evaluate("new Date().toISOString()"),"page_error_count":len(errors)})
            except Exception as e:report.append({"viewport":size,"error":type(e).__name__})
            finally:context.close()
        browser.close()
    (OUT/"browser-v2.json").write_text(json.dumps(report,indent=2))
    print("BROWSER_V2 "+json.dumps(report))
    if not all(r.get("status")==200 for r in report):raise SystemExit("Browser acquisition incomplete")
if __name__=="__main__":main()
