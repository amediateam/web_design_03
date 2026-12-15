"""V11 matched components, stable identity by class sequence and archived node IDs.
No screenshots or source bytes exported. Component overlap is not visual parity."""
import json,io,sys,hashlib
from pathlib import Path
from PIL import Image,ImageChops
from playwright.sync_api import sync_playwright
ROOT=Path("docs/recovery");OUT=Path("recovery-output")
REG=json.loads((ROOT/"page-structure-registry-v4.json").read_text())["summary"]
MAP=json.loads((ROOT/"content-recovery-map-v4.json").read_text())
READ="""(selectors)=>{const rect=e=>{const r=e.getBoundingClientRect();return [r.x+scrollX,r.y+scrollY,r.width,r.height].map(x=>Math.round(x*100)/100)};const record=e=>{let c=getComputedStyle(e);return {rect:rect(e),display:c.display,position:c.position,padding:[c.paddingTop,c.paddingRight,c.paddingBottom,c.paddingLeft],margin:[c.marginTop,c.marginRight,c.marginBottom,c.marginLeft],gap:c.gap,aspect:c.aspectRatio,boxSizing:c.boxSizing,media:[...e.querySelectorAll('img,video,canvas,[data-recovery-media]')].map(m=>({tag:m.tagName.toLowerCase(),rect:rect(m),natural:[m.naturalWidth||m.videoWidth||0,m.naturalHeight||m.videoHeight||0],fit:getComputedStyle(m).objectFit})),headings:[...e.querySelectorAll('h1,h2,h3,h4,h5')].map(rect)}};return {viewport:[innerWidth,innerHeight],page:[document.documentElement.scrollWidth,document.documentElement.scrollHeight],matches:selectors.map(s=>{let es=[...document.querySelectorAll(s)];return {selector:s,count:es.length,rows:es.map(record)}})}}"""
def rectdiff(a,b):
    return [round(b[i]-a[i],2) for i in range(4)]
def pixels(a,b,ar,br):
    ax,ay,aw,ah=map(round,ar);bx,by,bw,bh=map(round,br)
    w=min(aw,bw,a.width-ax,b.width-bx);h=min(ah,bh,a.height-ay,b.height-by)
    if min(ax,ay,bx,by)<0 or min(w,h)<1:return None
    d=ImageChops.difference(a.crop((ax,ay,ax+w,ay+h)),b.crop((bx,by,bx+w,by+h)))
    r,g,bl=d.split();delta=ImageChops.lighter(ImageChops.lighter(r,g),bl);changed=sum(delta.histogram()[17:])
    return {"overlapPixels":w*h,"changed":changed,"ratio":changed/(w*h),"width":w,"height":h,"notRescaled":True}
def capture(b,url,w,h,selectors):
    ctx=b.new_context(viewport={"width":w,"height":h},device_scale_factor=1,reduced_motion="reduce")
    page=ctx.new_page();errors=[];page.on("pageerror",lambda e:errors.append(e.name))
    response=page.goto(url,wait_until="domcontentloaded",timeout=60000);raw=response.body()
    page.wait_for_timeout(3000);page.evaluate("document.fonts.ready")
    first=page.evaluate(READ,selectors);page.wait_for_timeout(700);data=page.evaluate(READ,selectors)
    im=None
    if data["page"][1]<=30000 and data["page"][0]<=4096:
        im=Image.open(io.BytesIO(page.screenshot(full_page=True,animations="disabled",timeout=60000))).convert("RGB")
    # Screenshot can trigger lazy loading; re-read to flag changed geometry.
    post=page.evaluate(READ,selectors);ctx.close()
    return {"http":response.status,"sha256":hashlib.sha256(raw).hexdigest(),"errors":errors,"data":data,"first":first,"post":post},im
def main():
    slug=sys.argv[1];route="/" if slug=="home" else "/projects/"+slug;url="https://www.relate.studio"+route
    source=next(r for r in REG if r["url"]==url)
    if slug=="home":
        kinds=MAP["home"]["sections"];rows=[next(x for x in source["section_candidates"] if "section-"+kind in x["classes"]) for kind in kinds]
        osel=["."+ ".".join(x["classes"]) for x in rows];lsel=['[data-recovery-section="'+k+'"]' for k in kinds];ids=[x["node"] for x in rows]
    else:
        rows=MAP["cases"][slug];kinds=[x["kind"] for x in rows];ids=[x["node"] for x in rows]
        # Same tag, exact ordered classes, and archived count must match. No ordinal guessing.
        osel=["section"];lsel=["[data-recovery-case-block]"]
    reports=[]
    with sync_playwright() as p:
        b=p.chromium.launch(headless=True,args=["--enable-webgl","--use-angle=swiftshader","--enable-unsafe-swiftshader"])
        for w,h in [(375,812),(390,844),(768,1024),(1280,900),(1440,900)]:
            o,a=capture(b,url,w,h,osel);l,c=capture(b,"http://127.0.0.1:3000"+route,w,h,lsel)
            # Compare archived source digest before assigning original IDs.
            digest=o["sha256"]==source["sha256"]
            pairs=[];valid=digest
            if slug=="home":
                valid=valid and all(m["count"]==1 for m in o["data"]["matches"]+l["data"]["matches"])
                oo=[m["rows"][0] for m in o["data"]["matches"]] if valid else []
                ll=[m["rows"][0] for m in l["data"]["matches"]] if valid else []
                of=[m["rows"][0] for m in o["first"]["matches"]] if valid and all(m["count"]==1 for m in o["first"]["matches"]) else []
                op=[m["rows"][0] for m in o["post"]["matches"]] if valid and all(m["count"]==1 for m in o["post"]["matches"]) else []
            else:
                oo=o["data"]["matches"][0]["rows"];ll=l["data"]["matches"][0]["rows"]
                of=o["first"]["matches"][0]["rows"];op=o["post"]["matches"][0]["rows"]
                valid=valid and len(oo)==len(ll)==len(ids)==len(source["section_candidates"])
            if valid:
                for i,(x,y) in enumerate(zip(oo,ll)):
                    stable=i<len(of) and i<len(op) and max(abs(t) for t in rectdiff(of[i]["rect"],x["rect"]))<=1 and max(abs(t) for t in rectdiff(op[i]["rect"],x["rect"]))<=1
                    pairs.append({"node":ids[i],"kind":kinds[i],"original":x,"local":y,"deltaRect":rectdiff(x["rect"],y["rect"]),"stable":stable,"pixelOverlap":pixels(a,c,x["rect"],y["rect"]) if a and c and stable else None})
            r={"route":route,"viewport":[w,h],"http":[o["http"],l["http"]],"digestMatch":digest,"mapping":"DIGEST_AND_COUNT" if valid else "HOLD","originalPage":o["data"]["page"],"localPage":l["data"]["page"],"originalErrors":o["errors"],"localErrors":l["errors"],"components":pairs}
            reports.append(r);print("GEOMETRY_V11 "+json.dumps(r,separators=(",",":")),flush=True)
        b.close()
    OUT.mkdir(exist_ok=True);(OUT/("geometry-"+slug+"-v11.json")).write_text(json.dumps(reports,indent=2))
    if any(r["http"]!=[200,200] or r["localErrors"] for r in reports):raise SystemExit("Acquisition incomplete")
if __name__=="__main__":main()
