"""Read computed style and bounding boxes; no original HTML, CSS, images or text exported."""
import json
import os
from pathlib import Path
from playwright.sync_api import sync_playwright
OUT=Path("recovery-output")
ROUTES=["/","/projects/elmento","/projects/gotbit","/projects/reso"]
SIZES=[(1440,900),(1280,800),(1024,768),(768,1024),(390,844),(320,720)]
TARGETS={"root":"html","body":"body","heading":"h1","heading2":"h2","header":".new-header-wrapper, #header","menu":".small-menu","mobileButton":".icon-button.is-mob","team":".team-wrapper","testimonials":".section-testimonials","footer":".section-footer","clock":"#time-barcelona","canvas":"canvas","caseMedia":".cases_media-wrap","main":"main","paragraph":"p"}
PROPS=["color","backgroundColor","fontFamily","fontSize","fontWeight","lineHeight","letterSpacing","display","position","boxSizing","width","maxWidth","paddingTop","paddingRight","paddingBottom","paddingLeft","marginTop","marginBottom","gap","rowGap","columnGap","gridTemplateColumns","flexDirection","flexWrap","alignItems","justifyContent","borderRadius","overflowX","textTransform"]
JS="""({targets,props})=>{const res={};for(const [name,selector] of Object.entries(targets)){const nodes=[...document.querySelectorAll(selector)];const el=nodes.find(n=>{const r=n.getBoundingClientRect();return r.width>0&&r.height>0&&getComputedStyle(n).display!=='none'})||nodes[0];if(!el){res[name]={count:0};continue;}const c=getComputedStyle(el),r=el.getBoundingClientRect();res[name]={count:nodes.length,tag:el.tagName.toLowerCase(),rect:{x:Math.round(r.x*100)/100,y:Math.round(r.y*100)/100,w:Math.round(r.width*100)/100,h:Math.round(r.height*100)/100},style:Object.fromEntries(props.map(k=>[k,c[k]]))};}return {targets:res,document:{width:document.documentElement.scrollWidth,height:document.documentElement.scrollHeight,viewport:innerWidth,dpr:devicePixelRatio},fonts:[...document.fonts].map(f=>({family:f.family,weight:f.weight,style:f.style,status:f.status})).slice(0,100)}}"""
def main():
    OUT.mkdir(exist_ok=True)
    records=[]
    with sync_playwright() as p:
        browser=p.chromium.launch(headless=True)
        for route in ROUTES:
            for w,h in SIZES if route=="/" else (SIZES[0],SIZES[4]):
                ctx=browser.new_context(viewport={"width":w,"height":h},reduced_motion="reduce",device_scale_factor=1,timezone_id="UTC")
                page=ctx.new_page();errors=[]
                page.on("pageerror",lambda e:errors.append(type(e).__name__))
                try:
                    response=page.goto("https://www.relate.studio"+route,wait_until="domcontentloaded",timeout=60000)
                    page.evaluate("Promise.race([document.fonts.ready,new Promise(r=>setTimeout(r,4000))])")
                    page.wait_for_timeout(2500)
                    data=page.evaluate(JS,{"targets":TARGETS,"props":PROPS})
                    records.append({"route":route,"viewport":[w,h],"status":response.status if response else None,"page_errors":len(errors),**data})
                except Exception as e:records.append({"route":route,"viewport":[w,h],"error":type(e).__name__})
                finally:ctx.close()
        browser.close()
    (OUT/"design-browser-v3.json").write_text(json.dumps(records,indent=2))
    for r in records:
        # Keep concise logs; artifact retains all computed properties.
        compact={k:v for k,v in r.items() if k!="targets"}
        compact["targets"]={k:{"count":v["count"],"rect":v.get("rect"),"style":{p:s for p,s in v.get("style",{}).items() if p in ("color","backgroundColor","fontFamily","fontSize","fontWeight","lineHeight","letterSpacing","display","paddingLeft","paddingRight","gap","gridTemplateColumns","flexDirection","maxWidth")}} for k,v in r.get("targets",{}).items()}
        print("DESIGN_BROWSER "+json.dumps(compact))
    if len(records)!=12 or any(r.get("status")!=200 for r in records):raise SystemExit("Incomplete browser capture")
if __name__=="__main__":main()
