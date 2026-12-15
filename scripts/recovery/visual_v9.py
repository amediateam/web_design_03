"""Paired screenshots in memory only. No original pixels published."""
import io,json,sys
from pathlib import Path
from PIL import Image,ImageChops,ImageDraw
from playwright.sync_api import sync_playwright
OUT=Path("recovery-output")
READ="""()=>{const rect=e=>{const r=e.getBoundingClientRect();return [Math.round(r.x+scrollX),Math.round(r.y+scrollY),Math.round(r.width),Math.round(r.height)]};return {height:document.documentElement.scrollHeight,width:document.documentElement.scrollWidth,heading:document.querySelector('h1')?rect(document.querySelector('h1')):null,media:[...document.querySelectorAll('img,video,canvas,svg,[data-recovery-media]')].map(rect).filter(r=>r[2]>0&&r[3]>0),sections:[...document.querySelectorAll('main,header,footer,section,[data-recovery-section],[data-recovery-case-block]')].map(e=>({tag:e.tagName.toLowerCase(),rect:rect(e)})).slice(0,160)}}"""
def capture(b,url,w,h):
    ctx=b.new_context(viewport={"width":w,"height":h},device_scale_factor=1,reduced_motion="reduce");p=ctx.new_page();errors=[];p.on("pageerror",lambda e:errors.append(e.name));r=p.goto(url,wait_until="domcontentloaded",timeout=45000);p.wait_for_timeout(3500);p.evaluate("document.fonts.ready")
    geometry=p.evaluate(READ);height=geometry["height"];im=None
    # Full-page screenshot may exceed browser maximum; report the gate explicitly.
    if height<=30000 and geometry["width"]<=4096:
        im=Image.open(io.BytesIO(p.screenshot(full_page=True,animations="disabled",timeout=60000))).convert("RGB")
    else:
        im=Image.open(io.BytesIO(p.screenshot(animations="disabled",timeout=60000))).convert("RGB")
    result={"http":r.status,"geometry":geometry,"errors":errors,"screenshotSize":list(im.size),"scope":"full-page" if height<=30000 and geometry["width"]<=4096 else "viewport-only"}
    ctx.close();return im,result
def diff(a,b,ma,mb):
    w=max(a.width,b.width);h=max(a.height,b.height)
    aa=Image.new("RGB",(w,h),(255,255,255));bb=aa.copy();aa.paste(a);bb.paste(b)
    d=ImageChops.difference(aa,bb);bands=d.split();delta=ImageChops.lighter(ImageChops.lighter(bands[0],bands[1]),bands[2])
    changed=delta.point(lambda x:255 if x>16 else 0);raw=changed.histogram()[255];mask=Image.new("L",(w,h),255);draw=ImageDraw.Draw(mask)
    for x,y,rw,rh in ma+mb:draw.rectangle((x,y,x+rw,y+rh),fill=0)
    # Exclude non-overlapping dimensions from masked comparison, but not from raw diff.
    if a.width!=b.width:draw.rectangle((min(a.width,b.width),0,w,h),fill=0)
    if a.height!=b.height:draw.rectangle((0,min(a.height,b.height),w,h),fill=0)
    eligible=mask.histogram()[255];masked=ImageChops.multiply(changed,mask).histogram()[255]
    return {"rawChangedPixels":raw,"rawPixels":w*h,"rawChangedRatio":raw/(w*h),"mediaExcludedEligible":eligible,"mediaExcludedChanged":masked,"mediaExcludedRatio":masked/eligible if eligible else None,"threshold":16,"note":"Union of media rectangles; text, font, and layout differences still confound residual; not a parity gate."}
def main():
    slug=sys.argv[1];route="/" if slug=="home" else "/projects/"+slug;rows=[]
    with sync_playwright() as p:
        b=p.chromium.launch(headless=True,args=["--enable-webgl","--use-angle=swiftshader","--enable-unsafe-swiftshader"])
        for w,h in [(1440,900),(390,844)]:
            a,orig=capture(b,"https://www.relate.studio"+route,w,h);c,local=capture(b,"http://127.0.0.1:3000"+route,w,h);row={"route":route,"viewport":[w,h],"original":orig,"local":local,"diff":diff(a,c,orig["geometry"]["media"],local["geometry"]["media"])}
            rows.append(row);print("VISUAL_V9 "+json.dumps(row),flush=True)
        b.close()
    OUT.mkdir(exist_ok=True);(OUT/("visual-"+slug+"-v9.json")).write_text(json.dumps(rows,indent=2))
    if any(r["original"]["http"]!=200 or r["local"]["http"]!=200 for r in rows):raise SystemExit("Acquisition incomplete")
if __name__=="__main__":main()
