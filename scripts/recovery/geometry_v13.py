"""Measure loaded single-media slots and section geometry; no screenshots/source exported."""
import hashlib,json,sys
from pathlib import Path
from playwright.sync_api import sync_playwright
from geometry_v11 import REG,MAP,READ
OUT=Path("recovery-output")
def main():
    slug=sys.argv[1];route="/" if slug=="home" else "/projects/"+slug;url="https://www.relate.studio"+route;source=next(r for r in REG if r["url"]==url)
    if slug=="home":
        kinds=MAP["home"]["sections"];nodes=[next(x for x in source["section_candidates"] if "section-"+kind in x["classes"]) for kind in kinds];selectors=["."+".".join(x["classes"]) for x in nodes];ids=[x["node"] for x in nodes]
    else:
        nodes=MAP["cases"][slug];ids=[x["node"] for x in nodes];kinds=[x["kind"] for x in nodes];selectors=["section"]
    rows=[]
    with sync_playwright() as p:
        b=p.chromium.launch(headless=True,args=["--enable-webgl","--use-angle=swiftshader","--enable-unsafe-swiftshader"])
        for w,h in [(375,812),(390,844),(768,1024),(1280,900),(1440,900)]:
            ctx=b.new_context(viewport={"width":w,"height":h},reduced_motion="reduce");page=ctx.new_page();errors=[];page.on("pageerror",lambda e:errors.append(e.name));response=page.goto(url,wait_until="domcontentloaded",timeout=60000);digest=hashlib.sha256(response.body()).hexdigest()==source["sha256"]
            # Scroll each section into view to trigger normal lazy loading, without overriding src/loading.
            page.wait_for_timeout(2000);page.evaluate("document.fonts.ready")
            if slug=="home":page.wait_for_function("getComputedStyle(document.body).overflow!=='hidden'",timeout=45000)
            loc=page.locator(",".join(selectors))
            for i in range(loc.count()):
                try:loc.nth(i).scroll_into_view_if_needed(timeout=2500);page.wait_for_timeout(200)
                except Exception:pass
            page.evaluate("scrollTo(0,0)");page.wait_for_timeout(1200)
            first=page.evaluate(READ,selectors);page.wait_for_timeout(800);second=page.evaluate(READ,selectors)
            def flatten(x):return [a for m in x["matches"] for a in m["rows"]]
            a,bounds=flatten(first),flatten(second);valid=digest and len(a)==len(bounds)==len(ids)
            entries=[]
            if valid:
                for i,(x,y) in enumerate(zip(a,bounds)):
                    stable=max(abs(v-u) for u,v in zip(x["rect"],y["rect"]))<=1
                    entries.append({"node":ids[i],"kind":kinds[i],"stable":stable,"rect":y["rect"],"padding":y["padding"],"margin":y["margin"],"gap":y["gap"],"media":y["media"],"headings":y["headings"]})
            # Record public motion instance metadata on case pages; no arbitrary globals invoked.
            motion=page.evaluate("""()=>({gsap:window.gsap?.version??null,triggerCount:window.ScrollTrigger?.getAll?.().length??null,lenisConstructor:typeof window.Lenis,lenisGlobal:!!window.lenis,swipers:[...document.querySelectorAll('.swiper')].map(e=>e.swiper).filter(Boolean).map(s=>({effect:s.params.effect,speed:s.params.speed,loop:s.params.loop,slides:s.slides.length}))})""")
            row={"slug":slug,"viewport":[w,h],"http":response.status,"digestMatch":digest,"mapping":valid,"entries":entries,"page":second["page"],"errors":errors,"motion":motion};rows.append(row);print("GEOMETRY_V13 "+json.dumps(row,separators=(",",":")),flush=True);ctx.close()
        b.close()
    OUT.mkdir(exist_ok=True);(OUT/("geometry-"+slug+"-v13.json")).write_text(json.dumps(rows))
    if any(r["http"]!=200 or not r["mapping"] for r in rows):raise SystemExit("Acquisition incomplete")
if __name__=="__main__":main()
