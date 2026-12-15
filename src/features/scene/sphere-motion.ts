import type {Quaternion} from "./sphere-engine-math.ts";
// Independent bounded motion policy. Do not infer original damping from one sampled trajectory.
export const motionPolicy={responseMs:100,epsilonRad:.001,dragThresholdPx:8,maxDtMs:50} as const;
export function angularDistance(a:Quaternion,b:Quaternion):number{
 const dot=Math.abs(a.reduce((n,v,i)=>n+v*b[i],0));return 2*Math.acos(Math.min(1,dot));
}
export function interpolate(a:Quaternion,b:Quaternion,t:number):Quaternion{
 const raw=a.reduce((n,v,i)=>n+v*b[i],0),sign=raw<0?-1:1,d=Math.min(1,Math.abs(raw)),theta=Math.acos(d);
 const u=Math.max(0,Math.min(1,t));
 const p=theta<1e-6?1-u:Math.sin((1-u)*theta)/Math.sin(theta),q=theta<1e-6?u:Math.sin(u*theta)/Math.sin(theta);
 const v=a.map((x,i)=>p*x+q*b[i]*sign),len=Math.hypot(...v);return [v[0]/len,v[1]/len,v[2]/len,v[3]/len];
}
export function advanceGroup(a:Quaternion,b:Quaternion,dt:number,reduced=false):Quaternion{
 if(reduced||angularDistance(a,b)<=motionPolicy.epsilonRad)return b;
 return interpolate(a,b,1-Math.exp(-Math.max(0,Math.min(dt,motionPolicy.maxDtMs))/motionPolicy.responseMs));
}
export function isTap(dx:number,dy:number):boolean{return Math.hypot(dx,dy)<=motionPolicy.dragThresholdPx;}
