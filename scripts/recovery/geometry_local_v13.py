"""V13 compare targeted geometry against historical nonzero measurements."""
import json,sys
from pathlib import Path
from playwright.sync_api import sync_playwright
OUT=Path("recovery-output")
def main():
    slug=sys.argv[1];targets=json.loads(Path("docs/recovery/geometry-targets-v13.json").read_text())[slug];rows=[]
    with sync_playwright() as p:
        b=p.chromium.launch(headless=True,args=["--enable-webgl","--use-angle=swiftshader","--enable-unsafe-swiftshader"])
        for w,h in sorted({tuple(t["viewport"]) for t in targets}):
            for trial in range(1,6):
                c=b.new_context(viewport={"width":w,"height":h},reduced_motion="reduce");page=c.new_page();errors=[];page.on("pageerror",lambda e:errors.append(e.name));response=page.goto("http://127.0.0.1:3000/projects/"+slug,wait_until="networkidle")
                data=page.evaluate("""()=>({variant:document.body.dataset.recoveryV13??'0',overflow:document.documentElement.scrollWidth-innerWidth,rows:[...document.querySelectorAll('[data-source-node] [data-recovery-media]')].map(e=>{const r=e.getBoundingClientRect();return {node:Number(e.closest('[data-source-node]').dataset.sourceNode),width:r.width,height:r.height,inside:e.scrollWidth<=e.clientWidth+1&&e.scrollHeight<=e.clientHeight+1}})})""");pairs=[]
                for t in targets:
                    if t["viewport"]!=[w,h]:continue
                    hits=[x for x in data["rows"] if x["node"]==t["node"]]
                    if len(hits)!=1:raise RuntimeError("Ambiguous target")
                    a=hits[0];pairs.append({"node":t["node"],"expected":[t["width"],t["height"]],"actual":[a["width"],a["height"]],"error":abs(a["width"]-t["width"])+abs(a["height"]-t["height"]),"inside":a["inside"]})
                row={"slug":slug,"variant":data["variant"],"viewport":[w,h],"trial":trial,"http":response.status,"overflow":data["overflow"],"errors":errors,"pairs":pairs};rows.append(row);print("GEOM_LOCAL_V13 "+json.dumps(row),flush=True);c.close()
        b.close()
    OUT.mkdir(exist_ok=True);(OUT/("geometry-local-"+slug+"-v13.json")).write_text(json.dumps(rows))
    if any(r["http"]!=200 or r["overflow"]>1 or r["errors"] or any(not t["inside"] for t in r["pairs"]) for r in rows):raise SystemExit("Geometry safety failed")
if __name__=="__main__":main()
