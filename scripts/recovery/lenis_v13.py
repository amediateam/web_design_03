"""V13 case-page Lenis public constructor options and actual wheel input; numerical metadata only."""
import json,sys
from pathlib import Path
from playwright.sync_api import sync_playwright
OUT=Path("recovery-output")
INIT="""(()=>{const s={constructors:[],calls:{},last:null};window.__lenis13=s;let ns;const scalar=v=>typeof v==='boolean'||typeof v==='number'||typeof v==='string'?v:null;const allowed=new Set(['duration','smoothWheel','smoothTouch','lerp','orientation','gestureOrientation','wheelMultiplier','touchMultiplier','syncTouch','syncTouchLerp','infinite','autoResize','autoRaf','normalizeWheel','touchInertiaMultiplier']);const sample=o=>{s.last={scroll:scalar(o.scroll),animatedScroll:scalar(o.animatedScroll),targetScroll:scalar(o.targetScroll),velocity:scalar(o.velocity),isScrolling:scalar(o.isScrolling)}};try{Object.defineProperty(window,'Lenis',{configurable:true,get(){return ns},set(v){if(typeof v!=='function'){ns=v;return}ns=new Proxy(v,{construct(target,args,newTarget){const o=Reflect.construct(target,args,newTarget),cfg=args[0]??{};s.constructors.push({options:Object.fromEntries(Object.entries(cfg).filter(([k,v])=>allowed.has(k)&&scalar(v)!==null)),keys:Object.keys(cfg).filter(k=>allowed.has(k)||['easing','wrapper','content','eventsTarget','prevent'].includes(k))});sample(o);for(const name of ['raf','scrollTo','start','stop','destroy','on']){const f=o[name];if(typeof f==='function')o[name]=function(...a){s.calls[name]=(s.calls[name]||0)+1;const r=f.apply(this,a);sample(this);return r}}return o}})}})}catch{}})()"""
READ="""()=>({t:performance.now(),scrollY,bodyOverflow:getComputedStyle(document.body).overflow,lenis:window.__lenis13,gsap:window.gsap?.version??null,triggers:window.ScrollTrigger?.getAll?.().length??null})"""
def main():
    slug=sys.argv[1];url="https://www.relate.studio/projects/"+slug;rows=[]
    with sync_playwright() as p:
        b=p.chromium.launch(headless=True)
        for trial in range(1,6):
            c=b.new_context(viewport={"width":1440,"height":900});page=c.new_page();page.add_init_script(INIT);errors=[];page.on("pageerror",lambda e:errors.append(e.name));response=page.goto(url,wait_until="domcontentloaded",timeout=60000)
            page.wait_for_timeout(2000);before=page.evaluate(READ);page.mouse.move(720,600);page.mouse.wheel(0,600);samples=[]
            for delay in [50,100,200,400,800]:
                page.wait_for_timeout(delay);samples.append(page.evaluate(READ))
            row={"slug":slug,"trial":trial,"http":response.status,"before":before,"wheelSamples":samples,"errors":errors};rows.append(row);print("LENIS_V13 "+json.dumps(row),flush=True);c.close()
        b.close()
    OUT.mkdir(exist_ok=True);(OUT/("lenis-"+slug+"-v13.json")).write_text(json.dumps(rows))
    if any(r["http"]!=200 for r in rows):raise SystemExit("Acquisition incomplete")
if __name__=="__main__":main()
