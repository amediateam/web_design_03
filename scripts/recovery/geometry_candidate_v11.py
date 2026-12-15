"""Five independent local observations per viewport, compare to archived nonzero original media bounds."""
import json,sys
from pathlib import Path
from playwright.sync_api import sync_playwright
OUT=Path("recovery-output");TARGETS=json.loads(Path("docs/recovery/geometry-targets-v11.json").read_text())
def main():
    slug=sys.argv[1];rows=[];targets=TARGETS[slug];widths=sorted({tuple(t["viewport"]) for t in targets})
    with sync_playwright() as p:
        b=p.chromium.launch(headless=True,args=["--enable-webgl","--use-angle=swiftshader","--enable-unsafe-swiftshader"])
        for w,h in widths:
            for trial in range(1,6):
                ctx=b.new_context(viewport={"width":w,"height":h},reduced_motion="reduce")
                page=ctx.new_page();errors=[];page.on("pageerror",lambda e:errors.append(e.name))
                r=page.goto("http://127.0.0.1:3000/projects/"+slug,wait_until="networkidle")
                actual=page.evaluate("""()=>({overflow:document.documentElement.scrollWidth-innerWidth,rows:[...document.querySelectorAll('[data-source-node] [data-recovery-media]')].map(e=>{const r=e.getBoundingClientRect();return {node:Number(e.closest('[data-source-node]').dataset.sourceNode),width:r.width,height:r.height,inside:e.scrollWidth<=e.clientWidth+1&&e.scrollHeight<=e.clientHeight+1}})})""")
                pairs=[]
                for t in targets:
                    if t["viewport"]!=[w,h]:continue
                    a=[x for x in actual["rows"] if x["node"]==t["node"]]
                    if len(a)!=1:raise RuntimeError("Ambiguous local media mapping")
                    a=a[0];pairs.append({"node":t["node"],"target":[t["width"],t["height"]],"actual":[a["width"],a["height"]],"absoluteError":abs(a["width"]-t["width"])+abs(a["height"]-t["height"]),"inside":a["inside"]})
                row={"slug":slug,"viewport":[w,h],"trial":trial,"http":r.status,"overflow":actual["overflow"],"errors":errors,"pairs":pairs}
                rows.append(row);print("GEOM_CANDIDATE_V11 "+json.dumps(row,separators=(",",":")),flush=True);ctx.close()
        b.close()
    OUT.mkdir(exist_ok=True);(OUT/("geometry-candidate-"+slug+"-v11.json")).write_text(json.dumps(rows,indent=2))
    if any(r["http"]!=200 or r["overflow"]>1 or r["errors"] for r in rows):raise SystemExit("Safety regression")
if __name__=="__main__":main()
