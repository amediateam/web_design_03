"""Local release checks. No live target security scanning."""
import json,subprocess,hashlib
from pathlib import Path
from urllib.request import Request,build_opener,HTTPRedirectHandler
from urllib.error import HTTPError
from playwright.sync_api import sync_playwright
OUT=Path("recovery-output")
class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):return None
def main():
    checks=[];observations=[]
    def check(name,ok,detail=None):checks.append({"name":name,"pass":bool(ok),"detail":detail})
    base="http://127.0.0.1:3000";opener=build_opener(NoRedirect)
    routes=["/","/projects/elmento","/projects/gotbit","/projects/reso"]
    def request(path):
        try:r=opener.open(Request(base+path),timeout=15)
        except HTTPError as e:r=e
        return r.code,dict((k.lower(),v) for k,v in r.headers.items()),r.read()
    with sync_playwright() as p:
        b=p.chromium.launch(headless=True,args=["--enable-webgl","--use-angle=swiftshader","--enable-unsafe-swiftshader"])
        for route in routes:
            status,headers,body=request(route)
            check(route+" HTTP 200",status==200,status)
            observations.append({"route":route,"headers":{k:headers.get(k) for k in ("content-type","cache-control","x-powered-by","x-content-type-options","referrer-policy","x-frame-options","content-security-policy","permissions-policy","strict-transport-security","x-robots-tag")}})
            c=b.new_context(viewport={"width":390,"height":844},reduced_motion="reduce");page=c.new_page();errors=[];page.on("pageerror",lambda e:errors.append(e.name))
            page.goto(base+route,wait_until="networkidle")
            data=page.evaluate("""()=>({title:document.title,description:document.querySelector('meta[name=description]')?.content,robots:document.querySelector('meta[name=robots]')?.content,lang:document.documentElement.lang,main:document.querySelectorAll('main').length,h1:document.querySelectorAll('h1').length,externalScripts:[...document.scripts].filter(s=>s.src&&new URL(s.src).origin!==location.origin).length,brokenImages:[...document.images].filter(e=>e.complete&&!e.naturalWidth).length,skip:!!document.querySelector('a.skip[href="#content"]')&&!!document.querySelector('#content'),overflow:document.documentElement.scrollWidth-innerWidth})""")
            observations[-1]["seo"]=data
            for name,ok in [("title",data["title"]),("description",data["description"]),("preview noindex",data["robots"] and "noindex" in data["robots"]),("language",data["lang"]=="en"),("one main",data["main"]==1),("one h1",data["h1"]==1),("no external scripts",data["externalScripts"]==0),("no broken images",data["brokenImages"]==0),("skip target",data["skip"]),("no overflow",data["overflow"]<=1),("no pageerror",not errors)]:check(route+" "+name,ok)
            c.close()
        b.close()
    for path,wanted in [("/projects/unknown-recovery-route",404),("/old-home",404),("/highlights",307),("/web3",307),("/.env",404),("/.git/config",404),("/package.json",404)]:
        status,headers,body=request(path);check(path+" status",status==wanted,status)
        if wanted==307:check(path+" fixed HTTPS redirect",headers.get("location","").startswith("https://uploads-ssl.webflow.com/"),headers.get("location"))
    expected={"x-content-type-options":"nosniff","x-frame-options":"DENY","referrer-policy":"strict-origin-when-cross-origin","permissions-policy":"camera=(), microphone=(), geolocation=()","x-robots-tag":"noindex, nofollow"}
    for route in routes:
        for i in range(5):
            status,headers,body=request(route)
            check(route+" header sample "+str(i+1),status==200 and all(headers.get(k)==v for k,v in expected.items()) and "x-powered-by" not in headers,{k:headers.get(k) for k in list(expected)+["x-powered-by"]})
    for path in ["/robots.txt","/sitemap.xml"]:
        status,headers,body=request(path);observations.append({"route":path,"status":status,"contentType":headers.get("content-type")})
    proc=subprocess.run(["npm","audit","--omit=dev","--json"],capture_output=True,text=True,timeout=120)
    try:audit=json.loads(proc.stdout);v=audit.get("metadata",{}).get("vulnerabilities")
    except ValueError:v=None
    check("npm audit production dependencies",v is not None and v.get("high",1)==0 and v.get("critical",1)==0,{"exit":proc.returncode,"counts":v})
    report={"checks":checks,"observations":observations,"auditCounts":v,"status":"PASS_SUBSET" if all(x["pass"] for x in checks) else "FAIL","limitations":["No public deployment; TLS/HSTS and hosting perimeter untested","Security header inventory is observational, not penetration test","Preview noindex intentional; public SEO remains HOLD","npm audit limited to registry advisories"]}
    OUT.mkdir(exist_ok=True);(OUT/"release-check-v10.json").write_text(json.dumps(report,indent=2));print("RELEASE_V10 "+json.dumps(report),flush=True)
    if report["status"]!="PASS_SUBSET":raise SystemExit("Release subset gate failed")
if __name__=="__main__":main()
