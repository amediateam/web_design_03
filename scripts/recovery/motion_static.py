import json,subprocess,tempfile
from pathlib import Path
from collections import Counter
from inventory import fetch
from deep_ast import Scripts
BASE=Path("docs/recovery/evidence-inventory-v1.json")
OUT=Path("recovery-output")
def main():
    baseline=json.loads(BASE.read_text())
    target=next(a for a in baseline["assets"] if "animations-footer.txt" in a["url"])
    sources=[target]+[p for p in baseline["pages"] if p["status"]==200 and "html" in p.get("type","")]
    records=[]
    with tempfile.TemporaryDirectory() as tmp:
        f=Path(tmp)/"source.js";o=Path(tmp)/"result.json"
        for i,s in enumerate(sources):
            meta,body=fetch(s["url"]);match=meta.get("sha256")==s["sha256"]
            record={"url":s["url"],"sha256":meta.get("sha256"),"digest_match":match,"units":[]}
            if meta["status"]==200 and match:
                txt=body.decode("utf8","replace");p=Scripts()
                if i or txt.lstrip().startswith("<"):p.feed(txt)
                for j,t in enumerate(p.units or ([txt] if not i else [])):
                    if not t.strip():continue
                    f.write_text(t);subprocess.run(["node","scripts/recovery/motion_ast.mjs",str(f),str(o),f"s{i}u{j}"],check=True,timeout=60)
                    record["units"].append(json.loads(o.read_text()))
            records.append(record)
    units=[u for r in records for u in r["units"]];calls=[c for u in units for c in u["calls"]]
    report={"sources":records,"summary":{"sources_matched":sum(r["digest_match"] for r in records),"units":len(units),"parse_fail":sum(u["status"]!="PASS" for u in units),"calls":len(calls),"families":dict(Counter(c["family"] for c in calls))}}
    OUT.mkdir(exist_ok=True);(OUT/"motion-static-v5.json").write_text(json.dumps(report,indent=2))
    print("MOTION_SUMMARY "+json.dumps(report["summary"]))
    for r in records:print("MOTION_SOURCE "+json.dumps(r))
    if report["summary"]["sources_matched"]!=5 or report["summary"]["parse_fail"]:raise SystemExit("Static evidence incomplete")
if __name__=="__main__":main()
