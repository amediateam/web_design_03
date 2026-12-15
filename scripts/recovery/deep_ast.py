"""Fetch only V1 public resources, parse without execution; retain metadata only."""
import hashlib
import json
import subprocess
import tempfile
from pathlib import Path
from html.parser import HTMLParser
from inventory import fetch
BASE=Path("docs/recovery/evidence-inventory-v1.json")
OUT=Path("recovery-output")
class Scripts(HTMLParser):
    def __init__(self):
        super().__init__(); self.active=False; self.buf=[]; self.units=[]
    def handle_starttag(self,tag,attrs):
        if tag=="script":
            a=dict(attrs);self.active=not a.get("src") and a.get("type","").lower() in ("","text/javascript","application/javascript","module");self.buf=[]
    def handle_data(self,data):
        if self.active:self.buf.append(data)
    def handle_endtag(self,tag):
        if tag=="script" and self.active:
            self.units.append("".join(self.buf));self.active=False
def main():
    baseline=json.loads(BASE.read_text())
    assets=[a for a in baseline["assets"] if a["status"]==200 and ("webflow.schunk." in a["url"] or "/js/webflow." in a["url"] or "animations-footer.txt" in a["url"] or a["bytes"]==583068)]
    assert len(assets)==5
    report={"schema":"ast-v2","assets":[],"inline":[]}
    OUT.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        inp=Path(tmp)/"input.js"; out=Path(tmp)/"result.json"
        def parse(code,label):
            inp.write_text(code,encoding="utf-8")
            subprocess.run(["node","scripts/recovery/analyze-ast.mjs",str(inp),str(out),label],check=True,timeout=90)
            return json.loads(out.read_text())
        for a in assets:
            meta,body=fetch(a["url"])
            result={"url":a["url"],"status":meta["status"],"bytes":meta.get("bytes"),"sha256":meta.get("sha256"),"v1_sha256":a["sha256"],"digest_match":meta.get("sha256")==a["sha256"],"units":[]}
            if meta["status"]==200 and "html" not in meta.get("type",""):
                txt=body.decode("utf-8","replace")
                p=Scripts();p.feed(txt) if txt.lstrip().startswith("<") else None
                units=p.units or [txt]
                result["units"]=[parse(t,f"unit-{i}") for i,t in enumerate(units) if t.strip()]
            report["assets"].append(result)
        for page in baseline["pages"]:
            if page["status"]!=200 or "html" not in page.get("type",""):continue
            meta,body=fetch(page["url"])
            result={"url":page["url"],"status":meta["status"],"sha256":meta.get("sha256"),"digest_match":meta.get("sha256")==page["sha256"],"units":[]}
            if meta["status"]==200 and result["digest_match"]:
                p=Scripts();p.feed(body.decode("utf-8","replace"))
                result["units"]=[parse(t,f"inline-{i}") for i,t in enumerate(p.units) if t.strip()]
            report["inline"].append(result)
    all_units=[u for a in report["assets"]+report["inline"] for u in a["units"]]
    ids={m["id"] for a in report["assets"] for u in a["units"] for m in u.get("modules",[])}
    for a in report["assets"]:
        for u in a["units"]:
            for e in u.get("edges",[]):e["target_in_inventory"]=e["to"] in ids
    report["totals"]={"asset_digest_matches":sum(a["digest_match"] for a in report["assets"]),"asset_drift":sum(not a["digest_match"] for a in report["assets"]),"inline_page_digest_matches":sum(a["digest_match"] for a in report["inline"]),"parse_pass":sum(u["parse"]=="PASS" for u in all_units),"parse_fail":sum(u["parse"]!="PASS" for u in all_units),"unique_module_ids":len(ids),"module_records":sum(len(u.get("modules",[])) for u in all_units),"require_candidates":sum(len(u.get("edges",[])) for u in all_units),"resolved_require_candidates":sum(e.get("target_in_inventory",False) for u in all_units for e in u.get("edges",[]))}
    (OUT/"ast-v2.json").write_text(json.dumps(report,indent=2),encoding="utf-8")
    print("AST_TOTALS "+json.dumps(report["totals"]))
    for a in report["assets"]+report["inline"]:
        print("AST_ASSET "+json.dumps({k:v for k,v in a.items() if k!="units"}|{"units":[{k:v for k,v in u.items() if k in ("label","parse","error","summary","chunks","timeZones")} for u in a["units"]]}))
        if a in report["assets"]:
            for u in a["units"]:
                print("AST_MODULES "+json.dumps({"url":a["url"],"unit":u["label"],"modules":u.get("modules",[]),"bootstrapCandidates":u.get("bootstrapCandidates",[])}))
                if "animations-footer" in a["url"]:
                    print("AST_CUSTOM "+json.dumps({"url":a["url"],"unit":u["label"],"functions":u.get("functions",[]),"timelines":u.get("timelines",[]),"selectors":sorted(set(c["selector"] for c in u.get("calls",[]) if c.get("selector"))),"events":sorted(set(c["event"] for c in u.get("calls",[]) if c.get("event"))),"libraries":sorted(set(c["callee"] for c in u.get("calls",[]) if c.get("kind")=="library" and c.get("callee"))),"timeZones":u.get("timeZones",[]),"optionRecords":u.get("optionRecords",[]),"functionEdges":u.get("functionEdges",[])}))
    if any(not a["units"] or any(u["parse"]!="PASS" for u in a["units"]) for a in report["assets"]):
        raise SystemExit("Target analysis incomplete; inspect report")
    if report["totals"]["asset_drift"]: print("EVIDENCE HOLD: changed asset analyzed as separate current snapshot; V1 identity not established.")
if __name__=="__main__":main()
