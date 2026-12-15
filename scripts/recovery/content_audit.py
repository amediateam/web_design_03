"""V4: public structural metadata only. No original content or asset bytes persisted."""
import collections
import hashlib
import json
import re
from pathlib import Path
from urllib.parse import urljoin,urlsplit,urldefrag
import html5lib
import tinycss2
from inventory import fetch
OUT=Path("recovery-output")
BASE=Path("docs/recovery/evidence-inventory-v1.json")
SAFE=re.compile(r"^[A-Za-z_][\w-]{0,100}$")
MEDIA_TAGS={"img","video","source","picture","audio","track","iframe","object","embed","image","use"}
SVG="{http://www.w3.org/2000/svg}"
def digest(v):return hashlib.sha256(v.encode()).hexdigest()
def tag(el):return el.tag.rsplit("}",1)[-1]
def classes(el):return [x for x in el.get("class","").split() if SAFE.fullmatch(x)]
def classify(t,cl):
    c=set(cl)
    if "w-dyn-list" in c:return "cms-list"
    if "w-dyn-items" in c:return "cms-items"
    if "w-dyn-item" in c:return "cms-item"
    if "w-dyn-empty" in c:return "cms-empty"
    if t=="section" or any(x.startswith("section-") or x.startswith("section_") for x in c):return "section"
    if t in ("header","nav","main","footer"):return t
    if any(x in c for x in ("team-item","testimonials-tab","swiper-partner-card","cases_media-wrap","new-header-wrapper","small-menu","team-wrapper","mwg_effect020")):return "interaction-anchor"
    if t in MEDIA_TAGS:return "media"
    return None
def srcset_values(v):
    # Standard Webflow HTTP URL + descriptor form; data URLs withheld.
    if "data:" in v:return []
    return [(p.split()[0]," ".join(p.split()[1:])) for p in v.split(",") if p.strip()]
def css_urls(tokens):
    for t in tokens:
        if t.type=="url":yield t.value
        elif t.type=="function" and t.lower_name=="url":
            vals=[x for x in t.arguments if x.type not in ("whitespace","comment")]
            if len(vals)==1 and vals[0].type=="string":yield vals[0].value
        elif getattr(t,"content",None):yield from css_urls(t.content)
        elif getattr(t,"arguments",None):yield from css_urls(t.arguments)
def make_graph():
    assets={};edges=[]
    def add(owner,node,kind,raw,base,descriptor=None):
        if not raw or not isinstance(raw,str) or raw.startswith("#"):return
        raw=raw.strip()
        if raw.startswith("data:"):
            uri=raw;scheme="data";host=None;ext=None
        else:
            uri=urldefrag(urljoin(base,raw))[0];p=urlsplit(uri)
            scheme=p.scheme
            if scheme not in ("https","http","blob"):return
            host=p.hostname;ext=Path(p.path).suffix.lower()[:16] or None
        aid="A-"+digest(uri)
        if aid not in assets:assets[aid]={"id":aid,"scheme":scheme,"host":host,"extension":ext,"url_sha256":digest(uri),"rights":"HOLD","availability":"REFERENCE_ONLY"}
        e={"owner":owner,"node":node,"asset":aid,"kind":kind}
        if descriptor and re.fullmatch(r"\d+(?:\.\d+)?[wx]",descriptor):e["descriptor"]=descriptor
        edges.append(e)
    return assets,edges,add
def inspect_html(raw,base,add):
    root=html5lib.parse(raw,namespaceHTMLElements=False)
    nodes=[];groups=[];counts=collections.Counter();class_counts=collections.Counter();links=collections.Counter();responsive=collections.Counter();video_attrs=collections.Counter();image_attrs=collections.Counter()
    def visit(el,parent,depth):
        if not isinstance(el.tag,str):return
        t=tag(el);cl=classes(el);counts[t]+=1;class_counts.update(cl)
        node=len(nodes);role=classify(t,cl)
        row={"id":node,"parent":parent,"tag":t,"depth":depth,"class_hash":digest(" ".join(cl)) if cl else None,"role":role}
        nodes.append(row)
        if role in ("section","cms-list","cms-items","cms-item","cms-empty","interaction-anchor","header","nav","main","footer"):
            groups.append({"node":node,"parent":parent,"role":role,"tag":t,"classes":cl})
        if t=="a":
            p=urlsplit(urljoin(base,el.get("href","")))
            if p.hostname==urlsplit(base).hostname and re.fullmatch(r"/projects/[a-z0-9-]+",p.path):links[p.path]+=1
        if t=="img":
            for a in ("alt","width","height","loading","decoding","sizes","srcset"):
                if a in el.attrib:image_attrs[a]+=1
        if t=="video":
            for a in ("autoplay","muted","loop","playsinline","controls","preload","poster"):
                if a in el.attrib:video_attrs[a]+=1
        attrs=[]
        if t in MEDIA_TAGS:attrs += ["src","poster","data-src","data-lazy-src","data-poster","href","{http://www.w3.org/1999/xlink}href"]
        if t=="script":attrs+=["src"]
        if t=="link" and el.get("rel") in ("stylesheet","preload","modulepreload","icon","apple-touch-icon"):attrs+=["href"]
        for a in attrs:add(base,node,t+":"+a,el.get(a),base)
        for a in ("srcset","data-srcset"):
            if t in ("img","source") and el.get(a):
                responsive[a]+=1
                for url,desc in srcset_values(el.get(a)):add(base,node,t+":"+a,url,base,desc)
        if el.get("style"):
            for u in css_urls(tinycss2.parse_component_value_list(el.get("style"))):add(base,node,"inline-style:url",u,base)
        if t=="style":
            for u in css_urls(tinycss2.parse_component_value_list(el.text or "")):add(base,node,"style-element:url",u,base)
        for child in el:visit(child,node,depth+1)
    visit(root,None,0)
    anchors={k:class_counts[k] for k in ("team-item","testimonials-tab","swiper-partner-card","cases_media-wrap","new-header-wrapper","small-menu","team-wrapper","mwg_effect020","w-dyn-list","w-dyn-items","w-dyn-item","w-dyn-empty","project-card","swiper-slide")}
    return {"node_count":len(nodes),"counts":dict(counts),"groups":groups,"nodes":nodes,"anchors":anchors,"project_links":dict(links),"responsive":dict(responsive),"image_attributes":dict(image_attrs),"video_attributes":dict(video_attrs),"cms_status":"MARKUP_ONLY"}
def main():
    OUT.mkdir(exist_ok=True);b=json.loads(BASE.read_text());assets,edges,add=make_graph()
    pages=[]
    for p in b["pages"]:
        if p["status"]!=200 or "html" not in p.get("type",""):continue
        m,raw=fetch(p["url"]);r={"url":p["url"],"status":m["status"],"sha256":m.get("sha256"),"digest_match":m.get("sha256")==p["sha256"]}
        if m["status"]==200 and "html" in m.get("type",""):r.update(inspect_html(raw,p["url"],add))
        pages.append(r)
    a=next(x for x in b["assets"] if x.get("bytes")==107911 and ".css" in x["url"])
    m,raw=fetch(a["url"]);css_meta={"url":a["url"],"status":m["status"],"sha256":m.get("sha256"),"digest_match":m.get("sha256")==a["sha256"]}
    if m["status"]==200:
        for u in css_urls(tinycss2.parse_component_value_list(raw.decode("utf8","replace"))):add(a["url"],None,"stylesheet:url",u,a["url"])
    summary={"pages":[{k:v for k,v in p.items() if k not in ("nodes","groups")} | {"group_count":len(p.get("groups",[])),"role_counts":dict(collections.Counter(x["role"] for x in p.get("groups",[]))),"section_candidates":[{"node":x["node"],"classes":x["classes"]} for x in p.get("groups",[]) if x["role"]=="section"]} for p in pages],"css":css_meta,"asset_count":len(assets),"edge_count":len(edges),"asset_extensions":dict(collections.Counter(a["extension"] or "(none)" for a in assets.values())),"edge_kinds":dict(collections.Counter(e["kind"] for e in edges)),"asset_hosts":dict(collections.Counter(a["host"] or "(inline)" for a in assets.values()))}
    for name,value in {"page-structure-v4.json":pages,"asset-manifest-v4.json":list(assets.values()),"media-dependency-graph-v4.json":edges,"content-summary-v4.json":summary}.items():(OUT/name).write_text(json.dumps(value,indent=2))
    print("CONTENT_V4 "+json.dumps(summary))
    # small metadata-only graph outputs for persistence (no raw URL or body).
    print("ASSET_V4 "+json.dumps(list(assets.values())))
    for p in pages:print("GROUPS_V4 "+json.dumps({"url":p["url"],"groups":p.get("groups",[])}))
    for owner in sorted(set(e["owner"] for e in edges)):print("EDGES_V4 "+json.dumps({"owner":owner,"edges":[e for e in edges if e["owner"]==owner]}))
    if len(pages)!=4 or any(not p.get("digest_match") for p in pages) or not css_meta["digest_match"]:raise SystemExit("Historical identity gate failed; report retained")
if __name__=="__main__":main()
