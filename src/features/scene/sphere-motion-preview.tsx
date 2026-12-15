"use client";
import {useEffect,useRef,useState} from "react";
import {useReducedMotion} from "@/hooks/use-reduced-motion";
import {scenePolicy} from "./scene-math";
import {makeSphereRenderer} from "./sphere-renderer";
import {tilesFor,pickTile,pointerGroup,identityGroup,type Quaternion} from "./sphere-engine-math";
import {advanceGroup,angularDistance,isTap,motionPolicy} from "./sphere-motion";
type Command="next"|"previous"|"toggle"|"reset";
export function SphereMotionPreview(){
  const ref=useRef<HTMLCanvasElement>(null),command=useRef<(c:Command)=>void>(()=>{});
  const [status,setStatus]=useState<"loading"|"ready"|"fallback"|"lost">("loading");
  const [selected,setSelected]=useState<number|null>(null),[expanded,setExpanded]=useState(false),[count,setCount]=useState(0);
  const reduced=useReducedMotion();
  useEffect(()=>{
    const canvas=ref.current;if(!canvas)return;
    let renderer:ReturnType<typeof makeSphereRenderer>=null,policy:ReturnType<typeof scenePolicy>|null=null;
    let group:Quaternion=identityGroup,desired:Quaternion=identityGroup;
    let lastTime=0,down:{id:number;x:number;y:number;dragged:boolean}|null=null;
    let frame=0,active=true,lost=false,failed=false,lastKey="",selectedId:number|null=null,hoverId:number|null=null,spread=1,target=1,startSpread=1,startTime=0;
    const motion=window.matchMedia("(prefers-reduced-motion: reduce)");
    const schedule=()=>{if(active&&!lost&&!failed&&!frame)frame=requestAnimationFrame(draw)};
    function draw(now:number){
      frame=0;if(!active||lost||failed)return;
      const rect=canvas!.getBoundingClientRect();if(rect.width<1||rect.height<1)return;
      policy??=scenePolicy(rect.width,window.devicePixelRatio);
      if(spread!==target){const p=motion.matches?1:Math.min(1,(now-startTime)/240);spread=startSpread+(target-startSpread)*(1-(1-p)**3);if(p===1)spread=target;}
      const dt=lastTime?now-lastTime:16;lastTime=now;
      group=advanceGroup(group,desired,dt,motion.matches);
      const key=[rect.width,rect.height,policy.ratio,selectedId,hoverId,spread,...group].join(":");
      if(renderer&&key===lastKey)return;
      try{
        renderer??=makeSphereRenderer(canvas!,policy.attributes);
        if(!renderer){failed=true;setStatus("fallback");return;}
        const tiles=tilesFor(policy.mobile,spread,group);
        renderer.draw(rect.width,rect.height,policy.ratio,tiles,selectedId,hoverId);
        lastKey=key;setCount(tiles.length);setStatus("ready");
        if(spread!==target||angularDistance(group,desired)>motionPolicy.epsilonRad)schedule();
      }catch{renderer?.dispose();renderer=null;failed=true;setStatus("fallback")}
    }
    const hit=(event:PointerEvent)=>{const r=canvas.getBoundingClientRect();if(!policy||r.width<1||r.height<1)return null;return pickTile(tilesFor(policy.mobile,spread,group),2*(event.clientX-r.left)/r.width-1,1-2*(event.clientY-r.top)/r.height,r.width/r.height)};
    const select=(id:number|null)=>{selectedId=id;setSelected(id);schedule()};
    const onMove=(event:PointerEvent)=>{if(!policy)return;const r=canvas.getBoundingClientRect();if(!motion.matches&&event.pointerType==="mouse"&&r.width>0&&r.height>0){desired=pointerGroup(2*(event.clientX-r.left)/r.width-1,1-2*(event.clientY-r.top)/r.height);schedule()}if(down&&event.pointerId===down.id&&!isTap(event.clientX-down.x,event.clientY-down.y))down.dragged=true;const id=hit(event);if(id!==hoverId){hoverId=id;schedule()}};
    const onLeave=()=>{desired=identityGroup;hoverId=null;down=null;schedule()};
    const onDown=(event:PointerEvent)=>{if(event.isPrimary&&event.button===0)down={id:event.pointerId,x:event.clientX,y:event.clientY,dragged:false}};
    const onCancel=()=>{down=null};
    const onClick=(event:PointerEvent)=>{const start=down;down=null;if(!start||start.id!==event.pointerId||start.dragged||!isTap(event.clientX-start.x,event.clientY-start.y))return;const id=hit(event);if(id!==null)select(id)};
    const expand=(next:number)=>{target=next;startSpread=spread;startTime=performance.now();if(motion.matches)spread=target;setExpanded(next>1);schedule()};
    command.current=(c)=>{if(!policy||lost||failed)return;const n=policy.mobile?26:39;if(c==="toggle")expand(target===1?1.2:1);else if(c==="reset"){group=identityGroup;desired=identityGroup;select(null);expand(1)}else select(selectedId===null?(c==="next"?0:n-1):(selectedId+(c==="next"?1:n-1))%n)};
    const onLost=(event:Event)=>{event.preventDefault();lost=true;if(frame)cancelAnimationFrame(frame);frame=0;renderer?.dispose();renderer=null;lastKey="";setStatus("lost")};
    const onRestored=()=>{lost=false;failed=false;schedule()};
    const onMotion=()=>{if(motion.matches){group=identityGroup;desired=identityGroup;spread=target;schedule()}};
    const observer=new ResizeObserver(schedule);observer.observe(canvas);
    window.addEventListener("resize",schedule);motion.addEventListener("change",onMotion);
    canvas.addEventListener("pointerdown",onDown);canvas.addEventListener("pointercancel",onCancel);canvas.addEventListener("pointermove",onMove);canvas.addEventListener("pointerleave",onLeave);canvas.addEventListener("pointerup",onClick);canvas.addEventListener("webglcontextlost",onLost);canvas.addEventListener("webglcontextrestored",onRestored);schedule();
    return()=>{active=false;command.current=()=>{};if(frame)cancelAnimationFrame(frame);observer.disconnect();window.removeEventListener("resize",schedule);motion.removeEventListener("change",onMotion);canvas.removeEventListener("pointerdown",onDown);canvas.removeEventListener("pointercancel",onCancel);canvas.removeEventListener("pointermove",onMove);canvas.removeEventListener("pointerleave",onLeave);canvas.removeEventListener("pointerup",onClick);canvas.removeEventListener("webglcontextlost",onLost);canvas.removeEventListener("webglcontextrestored",onRestored);renderer?.dispose()};
  },[]);
  return <figure className="scene-preview" id="sphere-embed-root" data-sphere-engine="v13" data-scene-status={status} data-motion-preference={reduced?"reduce":"no-preference"} data-tile-count={count} data-selected-tile={selected??""} data-expanded={expanded?"true":"false"} aria-label="Neutral interactive sphere preview">
    <canvas ref={ref} aria-hidden="true"/>
    <figcaption className="scene-caption sphere-controls"><span aria-live="polite">{status==="ready"?(selected===null?"Neutral sphere preview.":`Tile ${selected+1} of ${count} selected.`):status==="loading"?"Preparing neutral sphere preview.":"Static fallback — WebGL unavailable or context lost."}</span>
      <div role="group" aria-label="Sphere controls"><button type="button" disabled={status!=="ready"} onClick={()=>command.current("previous")}>Previous tile</button><button type="button" disabled={status!=="ready"} onClick={()=>command.current("next")}>Next tile</button><button type="button" disabled={status!=="ready"} aria-pressed={expanded} onClick={()=>command.current("toggle")}>{expanded?"Collapse":"Expand"} sphere</button><button type="button" disabled={status!=="ready"} onClick={()=>command.current("reset")}>Reset sphere</button></div>
    </figcaption>
  </figure>
}
