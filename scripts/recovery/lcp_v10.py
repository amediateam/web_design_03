"""V10 LCP trace evidence. Five runs/route, pinned Lighthouse; local URLs only."""
import json,os,sys,subprocess,tempfile,statistics
from pathlib import Path
from urllib.parse import urlsplit
OUT=Path("recovery-output")
def main():
    slug=sys.argv[1];route="/" if slug=="home" else "/projects/"+slug;rows=[]
    with tempfile.TemporaryDirectory() as tmp:
        for i in range(5):
            out=Path(tmp)/"report.json"
            cmd=["node",os.environ["LIGHTHOUSE_CLI"],"http://127.0.0.1:3000"+route,"--quiet","--output=json","--output-path="+str(out),"--chrome-flags=--headless --no-sandbox --disable-dev-shm-usage --enable-unsafe-swiftshader --use-angle=swiftshader","--only-categories=performance,accessibility","--throttling-method=simulate"]
            subprocess.run(cmd,check=True,timeout=180)
            r=json.loads(out.read_text());a=r["audits"]
            audit_keys=[k for k in a if any(x in k for x in ("lcp","largest-contentful-paint-element","critical-request","network-dependency","render-blocking","unused-javascript","mainthread-work","bootup-time","font-display"))]
            # Local preview only, no original code or content. Keep exact diagnostic details and network paths.
            diagnostic={k:{"score":a[k].get("score"),"numericValue":a[k].get("numericValue"),"details":a[k].get("details")} for k in audit_keys}
            net=[{k:v.get(k) for k in ("url","resourceType","transferSize","resourceSize","startTime","endTime","networkRequestTime","networkEndTime","priority","statusCode","protocol")} for v in a.get("network-requests",{}).get("details",{}).get("items",[])]
            row={"route":route,"run":i+1,"version":r["lighthouseVersion"],"scores":{k:v["score"] for k,v in r["categories"].items()},"metrics":{k:a[k].get("numericValue") for k in ("largest-contentful-paint","cumulative-layout-shift","total-blocking-time","first-contentful-paint","total-byte-weight","speed-index")},"diagnostics":diagnostic,"network":net,"accessibilityFailures":[k for k,v in a.items() if k in {x["id"] for x in r["categories"]["accessibility"]["auditRefs"]} and v.get("score")==0]}
            rows.append(row)
            # Full diagnostics in artifact; compact records in logs with key chain/element diagnostics.
            compact={**row,"diagnostics":{k:v for k,v in diagnostic.items() if any(x in k for x in ("lcp","largest-contentful-paint-element","critical-request","network-dependency","render-blocking"))}}
            print("LCP_V10 "+json.dumps(compact),flush=True)
    OUT.mkdir(exist_ok=True);(OUT/("lcp-"+slug+"-v10.json")).write_text(json.dumps(rows,indent=2))
if __name__=="__main__":main()
