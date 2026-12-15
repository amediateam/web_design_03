"""Five Lighthouse runs per route, local only; no comparison to licensed original content."""
import json,os,sys,subprocess,tempfile,statistics
from pathlib import Path
OUT=Path("recovery-output")
def main():
    slug=sys.argv[1];route="/" if slug=="home" else "/projects/"+slug;rows=[]
    chrome=os.environ["CHROME_PATH"];cli=os.environ["LIGHTHOUSE_CLI"]
    with tempfile.TemporaryDirectory() as tmp:
        for i in range(5):
            out=Path(tmp)/"report.json"
            cmd=["node",cli,"http://127.0.0.1:3000"+route,"--quiet","--output=json","--output-path="+str(out),"--chrome-flags=--headless --no-sandbox --disable-dev-shm-usage --enable-unsafe-swiftshader --use-angle=swiftshader","--only-categories=performance,accessibility","--throttling-method=simulate"]
            subprocess.run(cmd,check=True,timeout=160,env={**os.environ,"CHROME_PATH":chrome})
            r=json.loads(out.read_text());a=r["audits"];row={"run":i+1,"route":route,"version":r["lighthouseVersion"],"scores":{k:v["score"] for k,v in r["categories"].items()},"metrics":{k:a[k].get("numericValue") for k in ("largest-contentful-paint","cumulative-layout-shift","total-blocking-time","first-contentful-paint","speed-index","interactive","total-byte-weight","bootup-time","mainthread-work-breakdown") if k in a},"accessibilityFailures":[k for k,v in a.items() if k in {x["id"] for x in r["categories"]["accessibility"]["auditRefs"]} and v.get("score")==0],"ariaRoleFailures":[{"selector":x.get("node",{}).get("selector"),"explanation":x.get("node",{}).get("explanation")} for x in a.get("aria-allowed-role",{}).get("details",{}).get("items",[])],"network":[{"type":d.get("resourceType"),"bytes":d.get("transferSize"),"urlPath":__import__("urllib.parse",fromlist=["urlsplit"]).urlsplit(d.get("url","")).path} for d in a.get("network-requests",{}).get("details",{}).get("items",[]) if d.get("url","").startswith("http://127.0.0.1:3000/")]}
            rows.append(row);print("PERF_V9 "+json.dumps(row),flush=True)
    summary={k:statistics.median([r["metrics"][k] for r in rows if r["metrics"].get(k) is not None]) for k in rows[0]["metrics"] if any(r["metrics"].get(k) is not None for r in rows)}
    OUT.mkdir(exist_ok=True);(OUT/("perf-"+slug+"-v9.json")).write_text(json.dumps({"rows":rows,"median":summary},indent=2))
if __name__=="__main__":main()
