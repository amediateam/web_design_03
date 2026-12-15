import json,subprocess,tempfile
from pathlib import Path
from collections import Counter
from inventory import fetch
from deep_ast import Scripts
def main():
    b=json.loads(Path("docs/recovery/evidence-inventory-v1.json").read_text())
    a=next(x for x in b["assets"] if "animations-footer.txt" in x["url"])
    m,raw=fetch(a["url"])
    assert m["status"]==200 and m["sha256"]==a["sha256"],"Source identity HOLD"
    txt=raw.decode("utf8","replace");p=Scripts()
    if txt.lstrip().startswith("<"):p.feed(txt)
    results=[]
    with tempfile.TemporaryDirectory() as tmp:
        f=Path(tmp)/"input.js";o=Path(tmp)/"out.json"
        for unit in p.units or [txt]:
            if not unit.strip():continue
            f.write_text(unit);subprocess.run(["node","scripts/recovery/scene_ast.mjs",str(f),str(o)],check=True,timeout=60)
            results.append(json.loads(o.read_text()))
    report={"sha256":m["sha256"],"units":results,"summary":{k:sum(len(x[k]) for x in results) for k in ("constructors","calls","functions","assignments","edges")}}
    report["summary"]["apis"]=dict(Counter(c["api"] for x in results for c in x["constructors"]))
    out=Path("recovery-output");out.mkdir(exist_ok=True);(out/"scene-static-v6.json").write_text(json.dumps(report,indent=2))
    print("SCENE_STATIC "+json.dumps(report))
if __name__=="__main__":main()
