"""Handle-free local heap controls; export only aggregated metadata, never raw snapshots."""
import json,time,sys,collections,re
from pathlib import Path
import networkx as nx
from playwright.sync_api import sync_playwright,expect
OUT=Path("recovery-output")
def snapshot(cdp):
    chunks=[]
    def receive(event):chunks.append(event["chunk"])
    cdp.on("HeapProfiler.addHeapSnapshotChunk",receive)
    try:
        cdp.send("HeapProfiler.collectGarbage");cdp.send("HeapProfiler.takeHeapSnapshot",{"reportProgress":False})
        return json.loads("".join(chunks))
    finally:cdp.remove_listener("HeapProfiler.addHeapSnapshotChunk",receive)
def analyze(s):
    meta=s["snapshot"]["meta"];nf=meta["node_fields"];ef=meta["edge_fields"];nt=meta["node_types"][0];et=meta["edge_types"][0];strings=s["strings"];nodes=s["nodes"];edges=s["edges"];n=len(nodes)//len(nf)
    ni={k:nf.index(k) for k in ("type","name","self_size","edge_count")};ei={k:ef.index(k) for k in ("type","name_or_index","to_node")};g=nx.DiGraph();g.add_nodes_from(range(n));names=[];sizes=[];groups=collections.Counter();counts=collections.Counter();offset=0
    def safe(v):return v if re.fullmatch(r"[\w $().<>:/-]{1,80}",v) and not re.search(r"password|secret|token",v,re.I) else "(withheld)"
    for i in range(n):
        at=i*len(nf);t=nt[nodes[at+ni["type"]]];name=strings[nodes[at+ni["name"]]];label=t+":"+safe(name) if t in ("object","closure","native","synthetic","array") else t
        names.append(label);size=nodes[at+ni["self_size"]];sizes.append(size);groups[label]+=size;counts[label]+=1
        for _ in range(nodes[at+ni["edge_count"]]):
            typ=et[edges[offset+ei["type"]]];target=edges[offset+ei["to_node"]]//len(nf)
            if typ!="weak" and target!=i:
                edge=edges[offset+ei["name_or_index"]];g.add_edge(i,target,label=typ+":"+(str(edge) if typ in ("element","hidden") else safe(strings[edge])))
            offset+=len(ef)
    dom=nx.immediate_dominators(g,0);children=collections.defaultdict(list)
    for a,b in dom.items():
        if a!=b:children[b].append(a)
    retained={};stack=[(0,False)]
    while stack:
        a,done=stack.pop()
        if done:retained[a]=sizes[a]+sum(retained[c] for c in children[a])
        else:
            stack.append((a,True));stack.extend((c,False) for c in children[a])
    ranked=sorted((i for i in retained if not names[i].startswith("synthetic") and i!=0),key=lambda i:retained[i],reverse=True)[:20];top=[]
    for i in ranked:
        path=nx.shortest_path(g,0,i);top.append({"type":names[i],"selfBytes":sizes[i],"retainedBytes":retained[i],"shortestStrongPath":[{"node":names[a],"edge":g[a][b]["label"]} for a,b in zip(path,path[1:])][:24],"pathLength":len(path)-1,"dominator":names[dom[i]]})
    return {"nodes":n,"strongReachable":len(dom),"selfBytes":sum(sizes),"groups":{k:{"bytes":v,"count":counts[k]} for k,v in groups.items()},"topDominators":top}
def main():
    rows=[]
    with sync_playwright() as p:
        browser=p.chromium.launch(headless=True,args=["--enable-webgl","--use-angle=swiftshader","--enable-unsafe-swiftshader"])
        for w,h in [(1440,900),(390,844)]:
            for mode in ["repeat","idle"]:
                ctx=browser.new_context(viewport={"width":w,"height":h},reduced_motion="reduce")
                page=ctx.new_page();cdp=ctx.new_cdp_session(page);cdp.send("HeapProfiler.enable")
                page.goto("http://127.0.0.1:3000/",wait_until="networkidle");root=page.locator("#sphere-embed-root");expect(root).to_have_attribute("data-scene-status","ready")
                def cycle():
                    page.locator('#work a[href="/projects/elmento"]').click();page.wait_for_url("**/projects/elmento");expect(root).to_have_count(0)
                    page.get_by_role("link",name="Back to projects").click();page.wait_for_url("**/#work");expect(root).to_have_attribute("data-scene-status","ready")
                cycle();page.wait_for_timeout(500)
                before=analyze(snapshot(cdp));samples=[];durations=[]
                for i in range(8):
                    start=time.monotonic()
                    if mode=="repeat":cycle()
                    else:page.wait_for_timeout(1200)
                    page.wait_for_timeout(350);durations.append(round(time.monotonic()-start,3));cdp.send("HeapProfiler.collectGarbage")
                    samples.append({"heap":cdp.send("Runtime.getHeapUsage")["usedSize"],"dom":cdp.send("Memory.getDOMCounters")})
                after=analyze(snapshot(cdp));growth=[]
                for k,v in after["groups"].items():
                    old=before["groups"].get(k,{"bytes":0,"count":0});growth.append({"type":k,"deltaBytes":v["bytes"]-old["bytes"],"deltaCount":v["count"]-old["count"]})
                for a in [before,after]:del a["groups"]
                row={"viewport":[w,h],"mode":mode,"before":before,"after":after,"growth":sorted(growth,key=lambda v:v["deltaBytes"],reverse=True)[:30],"samples":samples,"cycleSeconds":durations,"note":"Shortest strong paths, not necessarily unique or causal; weak edges excluded. Idle duration approximate."}
                rows.append(row);print("HEAP_V9 "+json.dumps(row),flush=True);ctx.close()
        browser.close()
    OUT.mkdir(exist_ok=True);(OUT/"heap-analysis-v9.json").write_text(json.dumps(rows,indent=2))
if __name__=="__main__":main()
