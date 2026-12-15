"""Correlate observed stack coordinates with digest-matched inline AST and DOM selector counts."""
import json,hashlib,subprocess,tempfile,sys
from pathlib import Path
from html.parser import HTMLParser
from playwright.sync_api import sync_playwright
from inventory import fetch
class Scripts(HTMLParser):
    def __init__(self):super().__init__(convert_charrefs=False);self.active=False;self.units=[]
    def handle_starttag(self,tag,attrs):
        if tag=="script":self.active=not dict(attrs).get("src") and dict(attrs).get("type","").lower() in ("","text/javascript","application/javascript","module")
    def handle_data(self,data):
        if self.active:self.units.append((self.getpos(),data))
    def handle_endtag(self,tag):
        if tag=="script":self.active=False
def main():
    old=json.loads(Path("docs/recovery/evidence-inventory-v1.json").read_text())
    evidence=json.loads(Path("docs/recovery/runtime-errors-v8.json").read_text())
    results=[]
    with sync_playwright() as p:
        b=p.chromium.launch(headless=True)
        for row in evidence["routes"]:
            route=row["route"];frame=row["error"]["frames"][0];url="https://www.relate.studio"+route
            baseline=next(x for x in old["pages"] if x["url"]==url)
            meta,raw=fetch(url);r={"route":route,"sha256":meta.get("sha256"),"digestMatch":meta.get("sha256")==baseline["sha256"],"stack":frame}
            if r["digestMatch"]:
                parser=Scripts();parser.feed(raw.decode("utf8","replace"))
                for (line,col),script in parser.units:
                    if line<=frame["line"]<=line+script.count("\n"):
                        with tempfile.NamedTemporaryFile(mode="w",suffix=".json") as f:
                            json.dump({"script":script,"line":frame["line"]-line+1,"column":frame["column"]-1-(col if frame["line"]==line else 0)},f);f.flush()
                            q=subprocess.run(["node","scripts/recovery/error_ast.mjs",f.name],capture_output=True,text=True)
                        if q.returncode==0:
                            r["ast"]=json.loads(q.stdout)
                            if r["ast"]["status"]=="MATCH_CALL":break
                d=r.get("ast",{}).get("declarations",[])
                if len(d)==1 and d[0].get("selector") and d[0]["method"] in ("querySelectorAll","getElementsByClassName","getElementsByTagName") and d[0].get("collectionReceiver")=="document":
                    selector=d[0]["selector"];method=d[0]["method"]
                    page=b.new_page(viewport={"width":390,"height":844});page.goto(url,wait_until="domcontentloaded")
                    r["domCount"]=page.evaluate("([m,s])=>document[m](s).length",[method,selector]);page.close()
                    idx=d[0].get("index") if d[0].get("index") is not None else r["ast"].get("index")
                    r["indexOutOfBoundsObserved"]=idx is not None and idx>=r["domCount"]
            results.append(r)
        b.close()
    out=Path("recovery-output");out.mkdir(exist_ok=True);(out/"root-cause-v8.json").write_text(json.dumps(results,indent=2))
    print("ROOT_CAUSE_V8 "+json.dumps(results))
    if any(r.get("ast",{}).get("status")!="MATCH_CALL" for r in results):raise SystemExit("Stack-to-AST incomplete")
if __name__=="__main__":main()
