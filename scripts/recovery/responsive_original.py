"""V7 read-only responsive observations; no original media, text or source persisted."""
import json,sys,hashlib
from pathlib import Path
from playwright.sync_api import sync_playwright
WIDTHS=[320,375,390,414,479,480,767,768,991,992,1024,1280,1440,1920,2560]
ROUTES={"/": "home","/projects/elmento":"elmento","/projects/gotbit":"gotbit","/projects/reso":"reso"}
OUT=Path("recovery-output")
INIT="""(()=>{const contexts=[];window.__v7Contexts=contexts;const old=HTMLCanvasElement.prototype.getContext;HTMLCanvasElement.prototype.getContext=function(t,...a){const c=old.call(this,t,...a);if(c&&['webgl','webgl2'].includes(t)&&!contexts.some(x=>x.c===c))contexts.push({c,canvas:this,type:t});return c}})()"""
READ="""()=>{const style=(e)=>{if(!e)return null;const c=getComputedStyle(e),r=e.getBoundingClientRect();return {fontSize:c.fontSize,lineHeight:c.lineHeight,letterSpacing:c.letterSpacing,display:c.display,visibility:c.visibility,opacity:c.opacity,transform:c.transform,rect:[r.x,r.y,r.width,r.height].map(x=>Math.round(x*100)/100)}};const sel=s=>document.querySelector(s);const mobile=sel('.icon-button.is-mob');const r=mobile?.getBoundingClientRect();const nav=sel('.small-menu');const canvas=sel('#sphere-embed-root canvas');return {width:innerWidth,height:innerHeight,dpr:devicePixelRatio,scrollWidth:document.documentElement.scrollWidth,scrollHeight:document.documentElement.scrollHeight,root:style(document.documentElement),body:style(document.body),heading:style(sel('h1')),heading2:style(sel('h2')),clock:style(sel('#time-barcelona')),mobileButton:style(mobile),mobileVisible:!!(r&&r.width&&r.height&&getComputedStyle(mobile).display!=='none'&&getComputedStyle(mobile).visibility!=='hidden'),menu:style(nav),menuExpanded:mobile?.getAttribute('aria-expanded')??null,team:document.querySelectorAll('.team-item').length,canvas:canvas?{style:style(canvas),buffer:[canvas.width,canvas.height]}:null,contexts:(window.__v7Contexts||[]).map(x=>({type:x.type,buffer:[x.c.drawingBufferWidth,x.c.drawingBufferHeight],attrs:x.c.getContextAttributes(),lost:x.c.isContextLost()})),images:[...document.images].reduce((a,e)=>{a.count++;if(e.hasAttribute('srcset'))a.srcset++;if(e.currentSrc)a.selected++;if(e.loading==='lazy')a.lazy++;return a},{count:0,srcset:0,selected:0,lazy:0}),video:document.querySelectorAll('video').length,reduced:matchMedia('(prefers-reduced-motion: reduce)').matches,coarse:matchMedia('(pointer: coarse)').matches,breakpoints:Object.fromEntries([479,480,767,768,991,992,1920].map(n=>[n,matchMedia('(max-width:'+n+'px)').matches]))}}"""
def height(w):return 844 if w<=480 else 900 if w>=992 else 1024
def capture(browser,route,w,h,dpr=1,mode="reduce",touch=False,interaction=False,orientation=False):
    ctx=browser.new_context(viewport={"width":w,"height":h},device_scale_factor=dpr,reduced_motion=mode,has_touch=touch,is_mobile=touch)
    page=ctx.new_page();page.add_init_script(INIT);errors=[];page.on("pageerror",lambda e:errors.append(type(e).__name__))
    rec={"route":route,"viewport":[w,h],"dpr":dpr,"mode":mode,"touch":touch}
    try:
        r=page.goto("https://www.relate.studio"+route,wait_until="domcontentloaded",timeout=45000)
        page.wait_for_timeout(1400 if route!="/" else 3500)
        rec["http"]=r.status if r else None;rec["initial"]=page.evaluate(READ)
        if interaction:
            button=page.locator(".icon-button.is-mob").first
            rec["menuInteraction"]={"status":"HOLD"}
            if button.count() and button.is_visible():
                try:
                    before=page.evaluate(READ)
                    button.tap(timeout=3500) if touch else button.click(timeout=3500)
                    page.wait_for_timeout(750)
                    after=page.evaluate(READ)
                    rec["menuInteraction"]={"status":"OBSERVED","before":before,"after":after}
                    if button.is_visible():
                        button.tap(timeout=3500) if touch else button.click(timeout=3500)
                        page.wait_for_timeout(750);rec["menuInteraction"]["second"]=page.evaluate(READ)
                except Exception as e:rec["menuInteraction"]["error"]=type(e).__name__
            # A bounded touch swipe in the testimonial region, no links or forms.
            tabs=page.locator(".testimonials-tab")
            if touch and tabs.count():
                try:
                    tabs.first.scroll_into_view_if_needed(timeout=5000)
                    page.wait_for_timeout(400)
                    box=tabs.first.bounding_box()
                    if box:
                        x=max(20,min(w-20,box["x"]+box["width"]/2));y=max(20,min(h-20,box["y"]+box["height"]/2))
                        cdp=ctx.new_cdp_session(page)
                        cdp.send("Input.dispatchTouchEvent",{"type":"touchStart","touchPoints":[{"x":x,"y":y}]})
                        for dx in [15,35,60,90]:cdp.send("Input.dispatchTouchEvent",{"type":"touchMove","touchPoints":[{"x":max(1,x-dx),"y":y}]})
                        cdp.send("Input.dispatchTouchEvent",{"type":"touchEnd","touchPoints":[]})
                        page.wait_for_timeout(500);rec["touchGesture"]={"status":"DISPATCHED","after":page.evaluate(READ)}
                except Exception as e:rec["touchGesture"]={"status":"HOLD","error":type(e).__name__}
        if orientation:
            page.set_viewport_size({"width":h,"height":w});page.wait_for_timeout(1200);rec["landscape"]=page.evaluate(READ)
            page.set_viewport_size({"width":w,"height":h});page.wait_for_timeout(1200);rec["portraitRestored"]=page.evaluate(READ)
        rec["pageErrors"]=len(errors)
    except Exception as e:rec["error"]=type(e).__name__
    finally:ctx.close()
    return rec
def main():
    mode=sys.argv[1];records=[]
    with sync_playwright() as p:
        b=p.chromium.launch(headless=True,args=["--enable-webgl","--use-angle=swiftshader","--enable-unsafe-swiftshader"])
        if mode in ROUTES.values():
            route=next(k for k,v in ROUTES.items() if v==mode)
            for w in WIDTHS:records.append(capture(b,route,w,height(w)))
        elif mode=="dpr":
            for w in [390,479,480,767,768,991,992,1440]:
                for ratio in ([1,1.5,2,3] if w in (390,1440) else [3]):
                    records.append(capture(b,"/",w,height(w),ratio,"reduce"))
        elif mode=="touch":
            for w,h in [(390,844),(414,896)]:
                for pref in ["reduce","no-preference"]:records.append(capture(b,"/",w,h,2,pref,True,True,True))
        else:raise ValueError(mode)
        b.close()
    OUT.mkdir(exist_ok=True);(OUT/("responsive-"+mode+"-v7.json")).write_text(json.dumps(records,indent=2))
    for r in records:print("RESPONSIVE_V7 "+json.dumps(r),flush=True)
    if any(r.get("http")!=200 for r in records):raise SystemExit("Acquisition incomplete")
if __name__=="__main__":main()
