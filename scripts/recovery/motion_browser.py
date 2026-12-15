"""Read-only original runtime snapshots; one bounded testimonial tab click, no forms."""
import json
from pathlib import Path
from playwright.sync_api import sync_playwright
OUT=Path("recovery-output")
JS="""()=>{const targets={header:'.new-header-wrapper',smallMenu:'.small-menu',mobile:'.icon-button.is-mob',preloader:'.mwg_effect020',team:'.team-wrapper',testimonials:'.testimonials-slider',footer:'.section-footer'};const out={};for(const [key,s] of Object.entries(targets)){const e=document.querySelector(s);if(!e){out[key]=null;continue}const r=e.getBoundingClientRect(),c=getComputedStyle(e);out[key]={y:Math.round(r.y*100)/100,h:Math.round(r.height*100)/100,opacity:c.opacity,transform:c.transform,display:c.display,visibility:c.visibility}}const tabs=[...document.querySelectorAll('.testimonials-tab')];const slider=document.querySelector('.testimonials-slider');const sw=slider?.swiper||slider?.querySelector('.swiper')?.swiper;const gs=window.gsap,st=window.ScrollTrigger;return {scrollY:scrollY,scrollHeight:document.documentElement.scrollHeight,targets:out,tabs:tabs.map(e=>({active:e.classList.contains('active')||e.classList.contains('is-active')||e.classList.contains('w--current'),selected:e.getAttribute('aria-selected'),classes:[...e.classList].filter(x=>/active|current|selected/.test(x))})),swiper:sw?{activeIndex:sw.activeIndex,realIndex:sw.realIndex,animating:sw.animating}:null,activeSlides:[...document.querySelectorAll('.testimonials-slider .swiper-slide-active')].map(e=>[...e.parentElement.children].indexOf(e)),splitCount:document.querySelectorAll('[text-split]').length,canvas:document.querySelectorAll('canvas').length,teamItems:document.querySelectorAll('.team-item').length,gsap:gs?{version:gs.version,timelines:gs.globalTimeline?.getChildren(true,false,true).length??null}:null,triggers:st?.getAll?.().map(t=>({start:t.start,end:t.end,progress:t.progress,active:t.isActive,scrub:typeof t.vars.scrub==='number'||typeof t.vars.scrub==='boolean'?t.vars.scrub:null,trigger:t.trigger?.tagName??null}))??[],reduced:matchMedia('(prefers-reduced-motion: reduce)').matches}}"""
def main():
    reports=[]
    with sync_playwright() as p:
        browser=p.chromium.launch(headless=True)
        for w,h in [(1440,900),(390,844)]:
            for mode in ["no-preference","reduce"]:
                ctx=browser.new_context(viewport={"width":w,"height":h},reduced_motion=mode,device_scale_factor=1)
                page=ctx.new_page();errors=[];page.on("pageerror",lambda e:errors.append(type(e).__name__))
                r=page.goto("https://www.relate.studio/",wait_until="domcontentloaded",timeout=60000)
                snapshots=[]
                for delay in [0,1000,3000]:
                    if delay:page.wait_for_timeout(delay)
                    snapshots.append({"phase":"startup","elapsed_nominal":delay,"data":page.evaluate(JS)})
                for y in [600,1200,0]:
                    page.evaluate("(y)=>window.scrollTo(0,y)",y);page.wait_for_timeout(900)
                    snapshots.append({"phase":"scroll","requested":y,"data":page.evaluate(JS)})
                tabs=page.locator(".testimonials-tab");interaction={"count":tabs.count(),"status":"HOLD"}
                if tabs.count()>1:
                    try:
                        tabs.nth(1).scroll_into_view_if_needed(timeout=5000);page.wait_for_timeout(400)
                        interaction["before"]=page.evaluate(JS)
                        tabs.nth(1).click(timeout=5000);page.wait_for_timeout(1200)
                        interaction["after"]=page.evaluate(JS);interaction["status"]="OBSERVED"
                    except Exception as e:interaction["error"]=type(e).__name__
                reports.append({"viewport":[w,h],"mode":mode,"http":r.status if r else None,"snapshots":snapshots,"interaction":interaction,"page_errors":len(errors)})
                ctx.close()
        browser.close()
    OUT.mkdir(exist_ok=True);(OUT/"motion-browser-v5.json").write_text(json.dumps(reports,indent=2))
    for r in reports:print("MOTION_BROWSER "+json.dumps(r))
    if len(reports)!=4 or any(r["http"]!=200 for r in reports):raise SystemExit("Original acquisition incomplete")
if __name__=="__main__":main()
