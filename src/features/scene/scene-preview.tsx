"use client";
import {useEffect,useRef,useState} from "react";
import {useReducedMotion} from "@/hooks/use-reduced-motion";
import {makeNeutralRenderer} from "./neutral-renderer";
import {scenePolicy} from "./scene-math";
export function ScenePreview(){
  const ref=useRef<HTMLCanvasElement>(null);
  const [status,setStatus]=useState<"loading"|"ready"|"fallback"|"lost">("loading");
  const reduced=useReducedMotion();
  useEffect(()=>{
    const canvas=ref.current;if(!canvas)return;
    let renderer:ReturnType<typeof makeNeutralRenderer>=null,frame=0,active=true,lost=false,failed=false;
    // V7: the original context retained its initial DPR and attributes through portrait/landscape resize.
    let initialPolicy:ReturnType<typeof scenePolicy>|null=null;
    let lastDrawKey:string|null=null;
    const draw=()=>{frame=0;if(!active||lost||failed)return;
      const rect=canvas.getBoundingClientRect();if(rect.width<1||rect.height<1)return;
      const policy=initialPolicy??=scenePolicy(rect.width,window.devicePixelRatio);
      const key=`${rect.width}:${rect.height}:${policy.ratio}`;
      if(renderer && lastDrawKey===key)return;
      try{renderer??=makeNeutralRenderer(canvas,policy.attributes);if(!renderer){failed=true;setStatus("fallback");return;}renderer.draw(rect.width,rect.height,policy.ratio);lastDrawKey=key;setStatus("ready");}
      catch{renderer?.dispose();renderer=null;failed=true;setStatus("fallback");}
    };
    const schedule=()=>{if(active&&!frame)frame=requestAnimationFrame(draw)};
    const onLost=(event:Event)=>{event.preventDefault();lost=true;if(frame)cancelAnimationFrame(frame);frame=0;renderer?.dispose();renderer=null;lastDrawKey=null;if(active)setStatus("lost")};
    const onRestored=()=>{lost=false;failed=false;schedule()};
    const observer=new ResizeObserver(schedule);observer.observe(canvas);
    window.addEventListener("resize",schedule);canvas.addEventListener("webglcontextlost",onLost);canvas.addEventListener("webglcontextrestored",onRestored);schedule();
    return()=>{active=false;if(frame)cancelAnimationFrame(frame);observer.disconnect();window.removeEventListener("resize",schedule);canvas.removeEventListener("webglcontextlost",onLost);canvas.removeEventListener("webglcontextrestored",onRestored);renderer?.dispose()};
  },[]);
  return <figure className="scene-preview" id="sphere-embed-root" data-scene-status={status} data-motion-preference={reduced?"reduce":"no-preference"} aria-label="Neutral scene reconstruction preview">
    <canvas ref={ref} aria-hidden="true"/>
    <figcaption className="scene-caption" aria-live="polite">{status==="ready"?"Neutral geometry preview — original sphere and interactions pending.":status==="loading"?"Preparing neutral geometry preview.":"Static fallback — WebGL unavailable or context lost."}</figcaption>
  </figure>
}
