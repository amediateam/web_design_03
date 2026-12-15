"""V9 candidate: repeated startup, resize and screenshot comparison metadata."""
import hashlib,json
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
OUT=Path("recovery-output")
def main():
    rows=[]
    with sync_playwright() as p:
        b=p.chromium.launch(headless=True,args=["--enable-webgl","--use-angle=swiftshader","--enable-unsafe-swiftshader"])
        for w,h in [(1440,900),(390,844)]:
            for i in range(5):
                c=b.new_context(viewport={"width":w,"height":h},reduced_motion="reduce")
                page=c.new_page();errors=[];page.on("pageerror",lambda e:errors.append(e.name))
                page.add_init_script("""(()=>{window.__draws=0;const original=HTMLCanvasElement.prototype.getContext;const seen=new WeakSet();HTMLCanvasElement.prototype.getContext=function(t,...a){const g=original.call(this,t,...a);if(g&&t==='webgl2'&&!seen.has(g)){seen.add(g);const f=g.drawElements;g.drawElements=function(...a){window.__draws++;return f.apply(this,a)}}return g}})()""")
                page.goto("http://127.0.0.1:3000/",wait_until="networkidle");root=page.locator("#sphere-embed-root");expect(root).to_have_attribute("data-scene-status","ready");page.wait_for_timeout(500)
                initial=page.evaluate("window.__draws");canvas=page.locator("#sphere-embed-root canvas");digest=hashlib.sha256(canvas.screenshot()).hexdigest()
                page.set_viewport_size({"width":w-20,"height":h-20});page.wait_for_timeout(500);after=page.evaluate("window.__draws")
                dims=canvas.evaluate("e=>[e.width,e.height]")
                page.get_by_role("tab").nth(1).click();expect(page.get_by_role("tab").nth(1)).to_have_attribute("aria-selected","true");expect(page.get_by_role("tabpanel")).to_be_visible()
                row={"viewport":[w,h],"run":i+1,"startupDraws":initial,"resizeDraws":after-initial,"buffer":dims,"canvasSHA256":digest,"errors":errors,"tabpanelTag":page.get_by_role("tabpanel").evaluate("e=>e.tagName")}
                rows.append(row);print("OPT_V9 "+json.dumps(row),flush=True);c.close()
        b.close()
    OUT.mkdir(exist_ok=True);(OUT/"optimization-v9.json").write_text(json.dumps(rows,indent=2))
    if any(r["errors"] or r["resizeDraws"]<1 for r in rows):raise SystemExit("Regression")
if __name__=="__main__":main()
