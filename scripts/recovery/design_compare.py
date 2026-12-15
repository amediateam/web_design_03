"""Compare independently implemented subset against archived original observations."""
import json
import re
from pathlib import Path
from playwright.sync_api import sync_playwright
EVIDENCE=Path("docs/recovery/design-browser-v3.json")
OUT=Path("recovery-output")
def px(v):
    m=re.fullmatch(r"(-?[0-9.]+)px",v or "")
    return float(m.group(1)) if m else None
def same(a,b):
    x,y=px(a),px(b)
    return abs(x-y)<=0.06 if x is not None and y is not None else a==b
def main():
    records=json.loads(EVIDENCE.read_text())["observations"]
    output=[]
    with sync_playwright() as p:
        browser=p.chromium.launch(headless=True)
        for r in records:
            w,h=r["viewport"]
            ctx=browser.new_context(viewport={"width":w,"height":h},reduced_motion="reduce",device_scale_factor=1)
            page=ctx.new_page()
            errors=[]
            page.on("pageerror",lambda e:errors.append(type(e).__name__))
            response=page.goto("http://127.0.0.1:3000"+r["route"],wait_until="networkidle")
            pairs=[("root","html",["fontSize"]),("body","body",["backgroundColor","fontSize","lineHeight","letterSpacing","fontWeight","display","flexDirection"])]
            if r["route"]!="/":
                pairs.append(("heading",".case-page h1",["fontSize","lineHeight","letterSpacing","fontWeight","color"]))
            else:
                pairs.append(("clock","#time-barcelona",["fontSize","lineHeight","letterSpacing"]))
            checks=[]
            for key,selector,props in pairs:
                values=page.locator(selector).evaluate("(el,props)=>Object.fromEntries(props.map(k=>[k,getComputedStyle(el)[k]]))",props)
                for prop in props:
                    expected=r["targets"][key]["style"][prop]
                    actual=values[prop]
                    checks.append({"target":key,"property":prop,"expected":expected,"actual":actual,"match":same(actual,expected)})
            # Explicitly compare a small geometry contract; do not assert pixel-perfect layout.
            if r["route"]!="/":
                original=r["targets"]["heading"]["rect"]["w"]
                measured=page.locator(".case-page h1").evaluate("(el)=>el.getBoundingClientRect().width")
                checks.append({"target":"heading","property":"width","expected":original,"actual":measured,"match":abs(original-measured)<1})
            geometry=page.evaluate("({width:document.documentElement.scrollWidth,viewport:innerWidth})")
            assert response and response.status==200
            assert not errors,(r["route"],w,errors)
            assert geometry["width"]<=geometry["viewport"]+1,(r["route"],w,geometry)
            output.append({"route":r["route"],"viewport":r["viewport"],"checks":checks,"overflow":geometry["width"]>geometry["viewport"]+1,"page_errors":len(errors)})
            ctx.close()
        browser.close()
    OUT.mkdir(exist_ok=True)
    total=sum(len(x["checks"]) for x in output)
    matches=sum(c["match"] for x in output for c in x["checks"])
    report={"profiles":len(output),"checks":total,"matches":matches,"mismatches":total-matches,"observations":output}
    (OUT/"design-comparison-v3.json").write_text(json.dumps(report,indent=2))
    print("DESIGN_COMPARE "+json.dumps(report))
    if len(output)!=12 or total!=matches:raise SystemExit("Subset comparison gate failed; inspect measurements")
if __name__=="__main__":main()
