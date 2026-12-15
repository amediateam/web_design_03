"""V13 bounded public runtime probes: numerical transforms and event timing only."""
import json,math,sys,time
from pathlib import Path
from playwright.sync_api import sync_playwright
from interactive_v11 import INIT
OUT=Path("recovery-output")
CAPTURE="""(s,c)=>{const g=s.children.find(o=>o.isGroup);let meshes=[];s.traverse(o=>{if(o.isMesh)meshes.push(o)});const q=g?.quaternion?.toArray()??null;return {t:performance.now(),q,n:meshes.length,radii:meshes.slice(0,3).map(o=>o.position.length()),scale:meshes[0]?.scale.toArray(),overflow:getComputedStyle(document.body).overflow}}"""
HOOK=INIT.replace("state.renders++;if(state.renders===1||state.renders%15===0)state.latest=summarize(s,c);return orig.call(this,s,c,...a)","state.renders++;const result=orig.call(this,s,c,...a);const d=("+CAPTURE+")(s,c);state.latest=d;(state.trace??=[]).push(d);if(state.trace.length>4000)state.trace.shift();return result")
HOOK=HOOK.replace("state.ray.lastCount=result?.length??null;","state.ray.lastCount=result?.length??null;state.ray.lastHits=(result??[]).slice(0,3).map(h=>({distance:h.distance,position:h.object?.position?.toArray?.()}));")
MOTION="""()=>{const gs=window.gsap,st=window.ScrollTrigger,s=window.__v11;const scalar=x=>typeof x==='number'||typeof x==='boolean'||typeof x==='string'?x:null;const sw=[...new Set([...document.querySelectorAll('.swiper,.testimonials-slider')].map(e=>e.swiper).filter(Boolean))];return {t:performance.now(),scrollY,latest:s?.latest??null,ray:s?.ray??null,triggers:st?.getAll?.().map(x=>({start:x.start,end:x.end,progress:x.progress,scrub:scalar(x.vars.scrub),pin:!!x.pin,animationDuration:x.animation?.duration?.()??null}))??[],timelines:gs?.globalTimeline?.getChildren(true,false,true).slice(0,100).map(t=>({duration:t.duration(),totalDuration:t.totalDuration(),progress:t.progress(),paused:t.paused(),repeat:t.repeat(),timeScale:t.timeScale()}))??[],swipers:sw.map(x=>({effect:x.params.effect,speed:x.params.speed,loop:x.params.loop,activeIndex:x.activeIndex,slides:x.slides.length,animating:x.animating,autoplay:!!x.autoplay?.running})),lenisGlobal:!!window.lenis,overflow:getComputedStyle(document.body).overflow}}"""
def main():
    profile=sys.argv[1];mobile=profile=="mobile";w,h,n,r=(390,844,26,160) if mobile else (1440,900,39,300);rows=[]
    with sync_playwright() as p:
        b=p.chromium.launch(headless=True,args=["--enable-webgl","--use-angle=swiftshader","--enable-unsafe-swiftshader"])
        for trial in range(1,6):
            ctx=b.new_context(viewport={"width":w,"height":h},has_touch=mobile,is_mobile=mobile,reduced_motion="no-preference")
            ctx.route("**/*",lambda route:route.abort() if route.request.is_navigation_request() and route.request.frame.parent_frame is None and route.request.url!="https://www.relate.studio/" else route.continue_())
            page=ctx.new_page();page.add_init_script(HOOK);errors=[];page.on("pageerror",lambda e:errors.append(e.name));response=page.goto("https://www.relate.studio/",wait_until="domcontentloaded",timeout=60000)
            deadline=time.monotonic()+45;settled=None;startup=[]
            while time.monotonic()<deadline:
                d=page.evaluate(MOTION);s=d["latest"];startup.append({"t":d["t"],"latest":s,"overflow":d["overflow"]})
                if s and s["n"]==n and len(s["radii"])==3 and all(abs(x-r)<.02 for x in s["radii"]) and s["overflow"]!="hidden":
                    settled=d;break
                page.wait_for_timeout(500)
            phases=[]
            def begin(name):
                return {"name":name,"start":page.evaluate("performance.now()"),"before":page.evaluate(MOTION)}
            def end(phase,delay):
                page.wait_for_timeout(delay);phase["end"]=page.evaluate("performance.now()");phase["after"]=page.evaluate(MOTION)
                phase["frames"]=page.evaluate("(t)=>window.__v11?.trace?.filter(x=>x.t>=t)??[]",phase["start"]);phases.append(phase)
            if settled:
                end(begin("idle"),1800)
                # Actual pointer input; record hit target and coordinates, not just intended input.
                if not mobile:
                    for fx,fy in [(.2,.65),(.8,.65),(.5,.35),(.5,.8),(.5,.55)]:
                        phase=begin("pointer");x,y=round(w*fx),round(h*fy);phase["xy"]=[x,y];phase["hit"]=page.evaluate("([x,y])=>document.elementFromPoint(x,y)?.tagName??null",[x,y]);page.mouse.move(x,y);end(phase,1100)
                    end(begin("pointer-hold"),1800)
                else:
                    cdp=ctx.new_cdp_session(page);phase=begin("touch-swipe");x,y=w*.3,h*.65
                    phase["xy"]=[[x,y],[w*.7,y]]
                    cdp.send("Input.dispatchTouchEvent",{"type":"touchStart","touchPoints":[{"x":x,"y":y}]})
                    for i in range(1,9):
                        cdp.send("Input.dispatchTouchEvent",{"type":"touchMove","touchPoints":[{"x":x+(w*.7-x)*i/8,"y":y}]});page.wait_for_timeout(25)
                    cdp.send("Input.dispatchTouchEvent",{"type":"touchEnd","touchPoints":[]});end(phase,1800)
                # One bounded actual canvas tap/click. No form or external link interaction.
                for fx,fy in [(.5,.55),(.4,.65),(.6,.65),(.5,.7),(.55,.45)]:
                    x,y=round(w*fx),round(h*fy)
                    if page.evaluate("([x,y])=>document.elementFromPoint(x,y)?.tagName==='CANVAS'",[x,y]):
                        phase=begin("canvas-click");phase["xy"]=[x,y]
                        if mobile:page.touchscreen.tap(x,y)
                        else:page.mouse.click(x,y)
                        end(phase,2000);break
                if page.url=="https://www.relate.studio/":
                    phase=begin("scroll");page.evaluate("scrollTo(0,1200)");end(phase,1000)
                    tabs=page.locator(".testimonials-tab")
                    if tabs.count()>1:
                        try:
                            tabs.nth(1).scroll_into_view_if_needed(timeout=5000);phase=begin("testimonial");tabs.nth(1).click(timeout=5000);end(phase,1200)
                        except Exception as e:phases.append({"name":"testimonial","error":type(e).__name__})
            row={"profile":profile,"trial":trial,"viewport":[w,h],"http":response.status,"settled":settled,"startup":startup,"phases":phases,"errors":errors}
            rows.append(row);print("DYNAMICS_V13 "+json.dumps(row,separators=(",",":")),flush=True);ctx.close()
        b.close()
    OUT.mkdir(exist_ok=True);(OUT/("dynamics-"+profile+"-v13.json")).write_text(json.dumps(rows))
    if any(r["http"]!=200 or r["settled"] is None or r["errors"] for r in rows):raise SystemExit("Acquisition incomplete")
if __name__=="__main__":main()
