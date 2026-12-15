#!/usr/bin/env python3
"""Read-only, bounded public frontend inventory. No original source is published."""
import base64
import hashlib
import json
import re
import time
import urllib.request
import urllib.parse
import urllib.error
from collections import deque
from html.parser import HTMLParser
from pathlib import Path

ROOT = "https://www.relate.studio/"
SITE = {"www.relate.studio", "relate.studio"}
MAX_BYTES = 12 * 1024 * 1024
MAX_PAGES = 40
MAX_ASSETS = 100
MAX_MAPS = 100
OUT = Path("recovery-output")
def allowed(url):
    p = urllib.parse.urlsplit(url)
    h = p.hostname or ""
    return p.scheme == "https" and not p.username and not p.password and p.port in (None,443) and (h in SITE or any(h == suffix or h.endswith("." + suffix) for suffix in ("website-files.com","webflow.com","webflow.io","cloudfront.net","jsdelivr.net","unpkg.com","cdnjs.cloudflare.com","jquery.com")))
class Redirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if not allowed(newurl):
            raise ValueError("Redirect outside allowed public origins")
        return super().redirect_request(req, fp, code, msg, headers, newurl)
opener = urllib.request.build_opener(Redirect())
def normalized(base, url):
    return urllib.parse.urldefrag(urllib.parse.urljoin(base,url))[0]
def fetch(url):
    if not allowed(url):
        return {"url":url,"status":"outside_scope"}, b""
    time.sleep(0.15)
    try:
        req = urllib.request.Request(url,headers={"User-Agent":"Frontend-Recovery-Audit/1.0","Accept-Encoding":"identity"})
        with opener.open(req, timeout=15) as response:
            body = response.read(MAX_BYTES+1)
            meta = {"url":url,"final_url":response.geturl(),"status":response.status,"type":response.headers.get("Content-Type",""),"source_map":response.headers.get("SourceMap") or response.headers.get("X-SourceMap"),"bytes":len(body)}
            if len(body)>MAX_BYTES:
                meta["status"]="size_limit"
                return meta,b""
            meta["sha256"]=hashlib.sha256(body).hexdigest()
            return meta,body
    except urllib.error.HTTPError as e:
        return {"url":url,"status":e.code,"type":e.headers.get("Content-Type","")},b""
    except (OSError,ValueError) as e:
        return {"url":url,"status":"error","error":str(e)[:300]},b""
class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links=[]; self.assets=[]; self.markers={}; self.inline=[]; self.in_script=False; self.buffer=[]
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if tag=="html":
            self.markers={k:v for k,v in a.items() if k.startswith("data-wf-")}
        if tag=="a" and a.get("href"): self.links.append(a["href"])
        if tag=="script":
            if a.get("src"): self.assets.append(a["src"])
            self.in_script=True; self.buffer=[]
        if tag=="link" and a.get("href") and (a.get("rel") in ("stylesheet","modulepreload") or a.get("as") in ("script","style")): self.assets.append(a["href"])
    def handle_data(self,data):
        if self.in_script: self.buffer.append(data)
    def handle_endtag(self,tag):
        if tag=="script":
            self.inline.append("".join(self.buffer));self.in_script=False
MAP = re.compile(r"sourceMappingURL\s*=\s*([^\s*]+)")
IMPORT = re.compile(r"""(?:\bfrom\s*|\bimport\s*\(\s*|\bimport\s*)["']([^"']+)["']""")
CHUNK = re.compile(r"""["']((?:\./|\.\./|/)[^"'\s]+?\.(?:m?js|css)(?:\?[^"'\s]*)?)["']""")
SIGNATURES={"webflow":r"Webflow|data-wf-|webflow\.js","webpack":r"webpackChunk|__webpack_require__","vite":r"__vite__mapDeps|vite/modulepreload","react":r"react\.production|react\.element|react\.transitional\.element","gsap":r"ScrollTrigger|gsap","jquery":r"jQuery","lenis":r"Lenis","barba":r"barba"}
def map_summary(body):
    try:
        obj=json.loads(body)
        if obj.get("version")!=3: return {"valid":False}
        sources=obj.get("sources",[])
        contents=obj.get("sourcesContent") or []
        if not isinstance(sources,list) or not isinstance(contents,list): return {"valid":False}
        return {"valid":True,"source_count":len(sources),"embedded_content_count":sum(isinstance(c,str) for c in contents),"indexed_sections":len(obj.get("sections",[]))}
    except (ValueError,TypeError,AttributeError):
        return {"valid":False}
def refs(base,txt):
    return sorted({normalized(base,x) for x in IMPORT.findall(txt)+CHUNK.findall(txt) if x.startswith(("./","../","/","https://")) and re.search(r"\.(?:m?js|css)(?:\?|$)",x)})
def main():
    OUT.mkdir(exist_ok=True)
    pages=deque([ROOT]+[normalized(ROOT,"/projects/"+x) for x in ("elmento","gotbit","reso")])
    assets=deque(); seen_pages=set(); seen_assets=set(); seen_maps=set()
    report={"pages":[],"assets":[],"maps":[],"discovery":[],"edges":[],"limits":{"pages":MAX_PAGES,"assets":MAX_ASSETS,"maps":MAX_MAPS}}
    for name in ("robots.txt","sitemap.xml"):
        meta,body=fetch(normalized(ROOT,name));report["discovery"].append(meta)
        if name=="sitemap.xml" and meta["status"]==200:
            pages.extend(re.findall(r"<loc>\s*(https://[^<]+)\s*</loc>",body.decode("utf-8","replace")))
    while pages and len(seen_pages)<MAX_PAGES:
        url=pages.popleft()
        if url in seen_pages or urllib.parse.urlsplit(url).hostname not in SITE or urllib.parse.urlsplit(url).query: continue
        seen_pages.add(url);meta,body=fetch(url)
        if meta["status"]==200 and "html" in meta.get("type",""):
            p=Page();p.feed(body.decode("utf-8","replace"))
            meta["markers"]=p.markers;meta["inline_scripts"]=len(p.inline)
            base=meta["final_url"]
            for x in p.links:
                target=normalized(base,x)
                if urllib.parse.urlsplit(target).hostname in SITE and not re.search(r"\.[a-z0-9]{2,6}$",urllib.parse.urlsplit(target).path): pages.append(target)
            for x in p.assets:
                target=normalized(base,x);assets.append(target);report["edges"].append({"from":url,"to":target,"kind":"html_asset"})
            for txt in p.inline:
                assets.extend(refs(base,txt))
            meta["inline_signatures"]=[k for k,v in SIGNATURES.items() if any(re.search(v,t,re.I) for t in p.inline)]
        report["pages"].append(meta)
    def check_map(parent,target,method):
        key = (parent, target) if target.startswith("data:") else normalized(parent,target)
        if key in seen_maps or len(seen_maps)>=MAX_MAPS: return
        seen_maps.add(key)
        if target.startswith("data:"):
            try:
                header,data=target.split(",",1)
                body=base64.b64decode(data,validate=True) if ";base64" in header else urllib.parse.unquote_to_bytes(data)
                meta={"url":"inline-data","status":200,"bytes":len(body)}
            except (ValueError,TypeError):
                meta={"url":"inline-data","status":"invalid"};body=b""
        else:
            meta,body=fetch(normalized(parent,target))
        meta.update({"parent":parent,"method":method,"summary":map_summary(body)})
        report["maps"].append(meta)
    while assets and len(seen_assets)<MAX_ASSETS:
        url=assets.popleft()
        if url in seen_assets: continue
        seen_assets.add(url);meta,body=fetch(url)
        if meta["status"]==200 and "html" not in meta.get("type",""):
            txt=body.decode("utf-8","replace");base=meta["final_url"]
            meta["signatures"]=[k for k,v in SIGNATURES.items() if re.search(v,txt,re.I)]
            if "webpack" in meta["signatures"]:
                meta["webpack_factory_id_candidates"]=sorted(set(re.findall(r"(?:[{,])\s*(\d+)\s*:\s*(?:function\s*\(|\([^)]{0,100}\)\s*=>|[A-Za-z_$][\w$]*\s*=>)",txt)),key=int)
            if "gsap" in meta["signatures"] and ("animations-footer" in base or urllib.parse.urlsplit(base).hostname in SITE):
                meta["named_function_candidates"]=sorted(set(re.findall(r"\bfunction\s+([A-Za-z_$][\w$]*)\s*\(",txt)))[:300]
                meta["gsap_calls"]={name:len(re.findall(r"\bgsap\."+name+r"\s*\(",txt)) for name in ("to","from","fromTo","timeline","set","registerPlugin","matchMedia")}
                meta["dom_selector_candidates"]=sorted(set(re.findall(r"""(?:querySelectorAll|querySelector|closest)\(\s*["']([^"'\r\n]{1,160})["']""",txt)))[:300]
            for x in refs(base,txt):
                assets.append(x);report["edges"].append({"from":url,"to":x,"kind":"candidate_import"})
            for target in MAP.findall(txt): check_map(base,target,"comment")
            if meta.get("source_map"): check_map(base,meta["source_map"],"header")
            parts=urllib.parse.urlsplit(base)
            if re.search(r"\.(?:m?js|css)$",parts.path):
                check_map(base,urllib.parse.urlunsplit((parts.scheme,parts.netloc,parts.path+".map",parts.query,"")),"adjacent")
        report["assets"].append(meta)
    report["remaining"]={"page_candidates":len(pages),"asset_candidates":len(assets)}
    (OUT/"inventory.json").write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding="utf-8")
    print(json.dumps({"pages":report["pages"],"assets":report["assets"],"maps":report["maps"],"discovery":report["discovery"],"remaining":report["remaining"]},ensure_ascii=False))
    if not any(x["status"]==200 and "html" in x.get("type","") for x in report["pages"]): raise SystemExit("No HTML captured")
if __name__=="__main__": main()
