"""V3 static analysis: metadata only; no downloaded source is persisted."""
import collections
import hashlib
import json
import re
from pathlib import Path
import tinycss2 as css
import html5lib
from inventory import fetch

OUT=Path("recovery-output")
BASE=Path("docs/recovery/evidence-inventory-v1.json")
SAFE_NAME=re.compile(r"^[A-Za-z_][\w-]{0,100}$")
def clean(s):
    return str(s)[:180] if s and not re.search(r"https?://|@|password|secret|token",str(s),re.I) else None
def summarize_css(text):
    result={"rules":0,"declarations":0,"parse_errors":0,"at_rules":collections.Counter(),"properties":collections.Counter(),"media":collections.Counter(),"custom_properties":collections.Counter(),"fonts":[],"selector_features":collections.Counter(),"layout":collections.Counter(),"selector_records":[]}
    def decls(content):
        return css.parse_declaration_list(content,skip_whitespace=True,skip_comments=True)
    def traverse(nodes,context=()):
        for n in nodes:
            if n.type=="error":result["parse_errors"]+=1
            elif n.type=="at-rule":
                name=n.lower_at_keyword
                result["at_rules"][name]+=1
                pre=css.serialize(n.prelude).strip()
                if name=="media":
                    v=clean(pre)
                    if v:result["media"][v]+=1
                if name=="font-face" and n.content:
                    d={x.lower_name:css.serialize(x.value).strip() for x in decls(n.content) if x.type=="declaration"}
                    result["fonts"].append({k:clean(d.get(k)) for k in ("font-family","font-style","font-weight","font-display")}|{"src_present":"src" in d})
                elif n.content and name in ("media","supports","layer","container","keyframes","-webkit-keyframes","scope"):
                    traverse(css.parse_rule_list(n.content,skip_whitespace=True,skip_comments=True),context+(name,))
            elif n.type=="qualified-rule":
                result["rules"]+=1
                selector=css.serialize(n.prelude).strip()
                for k,pat in {"class":r"\.","id":r"#","attribute":r"\[","pseudo":r":","combinator":r"[>+~]"}.items():
                    if re.search(pat,selector):result["selector_features"][k]+=1
                props=[]
                for d in decls(n.content):
                    if d.type=="error":result["parse_errors"]+=1
                    if d.type!="declaration":continue
                    prop=d.lower_name
                    result["declarations"]+=1;result["properties"][prop]+=1;props.append(prop)
                    if prop.startswith("--"):result["custom_properties"][prop]+=1
                    if prop=="display":
                        val=css.serialize(d.value).strip()
                        if val in ("grid","inline-grid","flex","inline-flex","block","none"):result["layout"][val]+=1
                result["selector_records"].append({"sha256":hashlib.sha256(selector.encode()).hexdigest(),"line":n.source_line,"column":n.source_column,"contexts":list(context),"property_names":sorted(set(props))})
    traverse(css.parse_stylesheet(text,skip_whitespace=True,skip_comments=True))
    return result
def summarize_dom(body):
    root=html5lib.parse(body,namespaceHTMLElements=False)
    tags=collections.Counter(); classes=collections.Counter(); depthmax=0; rows=[]
    def visit(el,depth,parent):
        nonlocal depthmax
        if not isinstance(el.tag,str):return
        depthmax=max(depthmax,depth);tags[el.tag]+=1
        cls=[c for c in el.get("class","").split() if SAFE_NAME.fullmatch(c)]
        classes.update(cls)
        index=len(rows)
        rows.append({"id":index,"parent":parent,"depth":depth,"tag":el.tag,"class_count":len(cls),"class_digest":hashlib.sha256(" ".join(cls).encode()).hexdigest() if cls else None,"has_id":bool(el.get("id")),"child_count":len(el)})
        for ch in el:visit(ch,depth+1,index)
    visit(root,0,None)
    return {"node_count":len(rows),"max_depth":depthmax,"tags":dict(tags),"class_count":len(classes),"landmarks":{k:tags[k] for k in ("header","nav","main","section","footer","h1","h2","img","video","canvas","a","button")},"rows":rows}
def main():
    OUT.mkdir(exist_ok=True)
    b=json.loads(BASE.read_text())
    a=next(x for x in b["assets"] if x.get("bytes")==107911 and ".css" in x["url"])
    m,raw=fetch(a["url"])
    result={"css":{"url":a["url"],"status":m["status"],"bytes":len(raw),"sha256":m.get("sha256"),"v1_sha256":a["sha256"],"digest_match":m.get("sha256")==a["sha256"]},"pages":[]}
    if m["status"]==200 and "css" in m.get("type",""):
        result["css"]["analysis"]=summarize_css(raw.decode("utf-8","replace"))
    for p in b["pages"]:
        if p["status"]!=200 or "html" not in p.get("type",""):continue
        m,raw=fetch(p["url"])
        record={"url":p["url"],"status":m["status"],"sha256":m.get("sha256"),"digest_match":m.get("sha256")==p["sha256"]}
        if m["status"]==200 and "html" in m.get("type",""):record["analysis"]=summarize_dom(raw)
        result["pages"].append(record)
    (OUT/"design-static-v3.json").write_text(json.dumps(result,indent=2))
    summary={"css":{k:v for k,v in result["css"].items() if k!="analysis"},"pages":[{**{k:v for k,v in p.items() if k!="analysis"},"analysis":{k:v for k,v in p.get("analysis",{}).items() if k!="rows"}} for p in result["pages"]]}
    if "analysis" in result["css"]:
        a=result["css"]["analysis"]
        summary["css"]["analysis"]={k:v for k,v in a.items() if k not in ("selector_records","properties")}
        summary["css"]["analysis"]["property_count"]=len(a["properties"])
        summary["css"]["analysis"]["top_properties"]=a["properties"].most_common(25)
    print("DESIGN_STATIC "+json.dumps(summary))
    if "analysis" not in result["css"] or len(result["pages"])!=4 or any("analysis" not in p for p in result["pages"]):raise SystemExit("Incomplete acquisition")
if __name__=="__main__":main()
