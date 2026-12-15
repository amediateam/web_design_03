"""Local V7 audit. Independent safety checks plus numeric comparison to archived original evidence when present."""
import json,sys
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
from responsive_original import WIDTHS,ROUTES,height
OUT=Path("recovery-output")
INIT="""(()=>{const old=HTMLCanvasElement.prototype.getContext;const s={contexts:[],counts:{}};window.__localV7=s;HTMLCanvasElement.prototype.getContext=function(t,...a){const c=old.call(this,t,...a);if(c&&t==='webgl2'&&!s.contexts.includes(c)){s.contexts.push(c);for(const k of ['createBuffer','deleteBuffer','createTexture','deleteTexture','createProgram','deleteProgram','createShader','deleteShader']){const f=c[k];c[k]=function(...a){s.counts[k]=(s.counts[k]||0)+1;return f.apply(this,a)}}}return c}})()"""
READ="""()=>{const s=window.__localV7;const style=e=>{if(!e)return null;const c=getComputedStyle(e),r=e.getBoundingClientRect();return {fontSize:c.fontSize,lineHeight:c.lineHeight,letterSpacing:c.letterSpacing,display:c.display,rect:[r.x,r.y,r.width,r.height].map(x=>Math.round(x*100)/100)}};const canvas=document.querySelector('#sphere-embed-root canvas');return {width:innerWidth,height:innerHeight,dpr:devicePixelRatio,scrollWidth:document.documentElement.scrollWidth,root:style(document.documentElement),body:style(document.body),heading:style(document.querySelector('h1')),clock:style(document.querySelector('#time-barcelona')),mobileButton:style(document.querySelector('.mobile-nav-toggle')),canvas:canvas?{style:style(canvas),buffer:[canvas.width,canvas.height]}:null,contexts:s.contexts.map(c=>({attrs:c.getContextAttributes(),lost:c.isContextLost()})),counts:{...s.counts},main:document.querySelectorAll('main').length,sections:document.querySelectorAll('[data-recovery-case-block]').length,links:document.querySelectorAll('a[href]').length,reduced:matchMedia('(prefers-reduced-motion: reduce)').matches}}"""
def main():
    group=sys.argv[1];records=[]
    if group in ROUTES.values():
        route=next(k for k,v in ROUTES.items() if v==group);profiles=[(route,w,height(w),1,"reduce",False) for w in WIDTHS]
    elif group=="dpr":
        profiles=[("/",w,height(w),ratio,"reduce",False) for w in [390,479,480,767,768,991,992,1440] for ratio in ([1,1.5,2,3] if w in (390,1440) else [3])]
    elif group=="touch":profiles=[("/",w,h,2,p,True) for w,h in [(390,844),(414,896)] for p in ["reduce","no-preference"]]
    else:raise ValueError(group)
    with sync_playwright() as p:
        b=p.chromium.launch(headless=True,args=["--enable-webgl","--use-angle=swiftshader","--enable-unsafe-swiftshader"])
        for route,w,h,dpr,mode,touch in profiles:
            ctx=b.new_context(viewport={"width":w,"height":h},device_scale_factor=dpr,reduced_motion=mode,has_touch=touch,is_mobile=touch)
            page=ctx.new_page();page.add_init_script(INIT);errors=[];page.on("pageerror",lambda e:errors.append(type(e).__name__))
            r={"route":route,"viewport":[w,h],"dpr":dpr,"mode":mode,"touch":touch}
            try:
                res=page.goto("http://127.0.0.1:3000"+route,wait_until="domcontentloaded",timeout=30000)
                if route=="/":expect(page.locator("#sphere-embed-root")).to_have_attribute("data-scene-status","ready",timeout=15000)
                r["http"]=res.status if res else None;r["initial"]=page.evaluate(READ)
                if touch:
                    button=page.locator(".mobile-nav-toggle");r["navigation"]={"button_count":button.count(),"status":"HOLD"}
                    if button.count() and button.is_visible():
                        button.tap();expect(button).to_have_attribute("aria-expanded","true");expect(page.locator(".mobile-navigation")).to_be_visible();page.keyboard.press("Escape");expect(button).to_have_attribute("aria-expanded","false");expect(button).to_be_focused()
                        r["navigation"]["status"]="PASS"
                    page.set_viewport_size({"width":h,"height":w});page.wait_for_timeout(400);r["landscape"]=page.evaluate(READ)
                    page.set_viewport_size({"width":w,"height":h});page.wait_for_timeout(400);r["portraitRestored"]=page.evaluate(READ)
                    page.locator('#work a[href="/projects/elmento"]').click();page.wait_for_url("**/projects/elmento");expect(page.locator("#sphere-embed-root")).to_have_count(0)
                    page.wait_for_function("window.__localV7?.counts?.deleteProgram>=1")
                    r["cleanup"]=page.evaluate("window.__localV7.counts")
                r["pageErrors"]=len(errors)
            except Exception as e:r["error"]=type(e).__name__
            finally:ctx.close()
            records.append(r)
        b.close()
    evidence=Path("docs/recovery/responsive-evidence-v7.json")
    original=json.loads(evidence.read_text())["groups"].get(group,[]) if evidence.exists() else []
    bykey={(r["route"],tuple(r["viewport"]),r["dpr"],r["mode"]):r for r in original}
    checks=[];differences=[]
    for r in records:
        i=r.get("initial",{});key=(r["route"],tuple(r["viewport"]),r["dpr"],r["mode"])
        def check(n,ok):checks.append({"profile":str(key),"name":n,"pass":bool(ok)})
        check("http",r.get("http")==200);check("no errors",r.get("pageErrors")==0);check("one main",i.get("main")==1);check("horizontal overflow",i.get("scrollWidth",1e9)<=i.get("width",0)+1)
        if r["route"]=="/":check("canvas buffer present",bool(i.get("canvas") and i["canvas"]["buffer"][0]>0))
        if r["touch"]:
            check("accessible menu open and Escape",r.get("navigation",{}).get("status")=="PASS")
            for phase in ["landscape","portraitRestored"]:
                v=r.get(phase,{});check(phase+" overflow",v.get("scrollWidth",1e9)<=v.get("width",0)+1)
            for k in ["Buffer","Texture","Program","Shader"]:
                c=r.get("cleanup",{});check("cleanup "+k,c.get("create"+k,0)>0 and c.get("create"+k)==c.get("delete"+k))
        o=bykey.get(key,{}).get("initial",{})
        if o and i:
            if r["route"]=="/":
                expected=o.get("mobileVisible");actual=bool(i.get("mobileButton") and i["mobileButton"]["display"]!="none")
                differences.append({"profile":str(key),"target":"navigation","property":"mobileVisible","actual":actual,"expected":expected,"match":actual==expected})
                check("mobile breakpoint",actual==expected)
            else:
                a=i["heading"]["rect"][2];b=o["heading"]["rect"][2]
                differences.append({"profile":str(key),"target":"heading","property":"width","actual":a,"expected":b,"match":abs(a-b)<1})
            if r["touch"]:
                for phase in ["landscape","portraitRestored"]:
                    a=r.get(phase,{}).get("canvas",{}).get("buffer");b=bykey[key].get(phase,{}).get("canvas",{}).get("buffer")
                    differences.append({"profile":str(key),"target":phase,"property":"buffer","actual":a,"expected":b,"match":a==b});check(phase+" buffer",a==b)
            for target in ["root","body","heading","clock"]:
                if i.get(target) and o.get(target):
                    for prop in ["fontSize","lineHeight","letterSpacing"]:
                        a=i[target][prop];b=o[target][prop]
                        try:match=abs(float(a.removesuffix("px"))-float(b.removesuffix("px")))<=0.06
                        except ValueError:match=a==b
                        differences.append({"profile":str(key),"target":target,"property":prop,"actual":a,"expected":b,"match":match})
            if i.get("canvas") and o.get("canvas"):differences.append({"profile":str(key),"target":"canvas","property":"buffer","actual":i["canvas"]["buffer"],"expected":o["canvas"]["buffer"],"match":i["canvas"]["buffer"]==o["canvas"]["buffer"]})
            if i.get("contexts") and o.get("contexts"):
                for k in ["antialias","preserveDrawingBuffer","powerPreference"]:
                    a=i["contexts"][0]["attrs"][k];b=o["contexts"][0]["attrs"][k];differences.append({"profile":str(key),"target":"canvas","property":k,"actual":a,"expected":b,"match":a==b})
    result={"group":group,"profiles":len(records),"checks":checks,"differences":differences,"records":records}
    OUT.mkdir(exist_ok=True);(OUT/("local-responsive-"+group+"-v7.json")).write_text(json.dumps(result,indent=2))
    print("LOCAL_RESPONSIVE_SUMMARY "+json.dumps({"group":group,"profiles":len(records),"checks":len(checks),"failures":[c for c in checks if not c["pass"]],"comparisons":len(differences),"mismatches":[x for x in differences if not x["match"]]}))
    for r in records:print("LOCAL_RESPONSIVE_RECORD "+json.dumps(r))
    if any(not c["pass"] for c in checks):raise SystemExit("Independent local safety gate failed")
if __name__=="__main__":main()
