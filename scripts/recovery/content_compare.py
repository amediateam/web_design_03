"""Original/public versus local metadata only. Assert implemented structural subset, not overall parity."""
import hashlib
import json
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT=Path("docs/recovery")
REG=json.loads((ROOT/"content-recovery-map-v4.json").read_text())
ROUTES=["/","/projects/elmento","/projects/gotbit","/projects/reso"]
SIZES=[(1440,900),(390,844)]
SCRIPT="""()=>({sections:[...document.querySelectorAll('section')].map(e=>e.className).filter(x=>typeof x==='string'),cms:[...document.querySelectorAll('.w-dyn-items')].map(e=>({classes:[...e.classList],count:[...e.children].filter(x=>x.classList.contains('w-dyn-item')).length})),media:[...document.querySelectorAll('img,video,source')].map(e=>({tag:e.tagName.toLowerCase(),source:e.currentSrc||e.src||'',width:e.naturalWidth||e.videoWidth||0,loading:e.loading||null})),canvas:document.querySelectorAll('canvas').length})"""
def main():
    output=[];fail=[]
    with sync_playwright() as p:
        browser=p.chromium.launch(headless=True)
        for route in ROUTES:
            for w,h in SIZES:
                ctx=browser.new_context(viewport={"width":w,"height":h},device_scale_factor=1,reduced_motion="reduce")
                orig=ctx.new_page();local=ctx.new_page();errs=[];external=[]
                local.on("pageerror",lambda e:errs.append(type(e).__name__))
                local.on("request",lambda r:external.append(r.resource_type) if not r.url.startswith(("http://127.0.0.1:3000/","data:","blob:")) else None)
                response=orig.goto("https://www.relate.studio"+route,wait_until="domcontentloaded",timeout=60000)
                orig.wait_for_timeout(1800)
                o=orig.evaluate(SCRIPT)
                from collections import Counter
                media_counts=dict(Counter(x["tag"] for x in o["media"]))
                media=[{"tag":x["tag"],"source_sha256":hashlib.sha256(x["source"].encode()).hexdigest() if x["source"] else None,"width":x["width"],"loading":x["loading"]} for x in o["media"]]
                lr=local.goto("http://127.0.0.1:3000"+route,wait_until="networkidle")
                checks=[]
                def check(name,expected,actual):checks.append({"name":name,"expected":expected,"actual":actual,"pass":expected==actual})
                if route=="/":
                    check("home section order",REG["home"]["sections"],local.locator("[data-recovery-section]").evaluate_all("(es)=>es.map(e=>e.dataset.recoverySection)"))
                    for k,v in REG["home"]["collections"].items():check(k,v,local.locator('[data-recovery-item="'+k+'"]').count())
                    check("known project route links",3,local.locator('#work a[href^="/projects/"]').count())
                else:
                    slug=route.rsplit("/",1)[1];expected=[x["kind"] for x in REG["cases"][slug]]
                    check("ordered case blocks",expected,local.locator("[data-recovery-case-block]").evaluate_all("(es)=>es.map(e=>e.dataset.recoveryCaseBlock)"))
                    check("case media placeholder count",sum(k in ("cover","image","video") for k in expected),local.locator("[data-recovery-media]").count())
                    check("case clocks absent",0,local.locator("#time-barcelona").count())
                check("local HTTP",200,lr.status if lr else None);check("original HTTP",200,response.status if response else None)
                check("local main landmarks",1,local.locator("main").count())
                check("local page errors",0,len(errs));check("external local asset requests",0,len(external))
                check("horizontal overflow",False,local.evaluate("document.documentElement.scrollWidth>innerWidth+1"))
                output.append({"route":route,"viewport":[w,h],"checks":checks,"original":{"section_count":len(o["sections"]),"cms":o["cms"],"media_counts":media_counts,"canvas":o["canvas"],"media":media}})
                fail.extend((route,w,c["name"]) for c in checks if not c["pass"])
                ctx.close()
        browser.close()
    report={"profiles":len(output),"checks":sum(len(x["checks"]) for x in output),"failed":fail,"observations":output}
    Path("recovery-output").mkdir(exist_ok=True)
    Path("recovery-output/content-compare-v4.json").write_text(json.dumps(report,indent=2))
    print("CONTENT_COMPARE "+json.dumps({"profiles":report["profiles"],"checks":report["checks"],"failed":fail,"observations":[{**x,"original":{k:v for k,v in x["original"].items() if k!="media"}} for x in output]}))
    if fail:raise SystemExit("Structural subset failed")
if __name__=="__main__":main()
