import {sphereCenters,type Vec3} from "./sphere-layout.ts";
// V12: measured count/radius/camera/dimension order and camera-facing world basis.
// Group motion law remains independent; default group identity is a neutral design choice.
export type Tile={id:number;center:Vec3;right:Vec3;up:Vec3;normal:Vec3;width:number;height:number};
export const cameraZ=520;
export const add=(a:Vec3,b:Vec3):Vec3=>[a[0]+b[0],a[1]+b[1],a[2]+b[2]];
export const mul=(a:Vec3,k:number):Vec3=>[a[0]*k,a[1]*k,a[2]*k];
export const dot=(a:Vec3,b:Vec3)=>a[0]*b[0]+a[1]*b[1]+a[2]*b[2];
const cross=(a:Vec3,b:Vec3):Vec3=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
const unit=(a:Vec3):Vec3=>mul(a,1/Math.hypot(...a));
export type Quaternion=readonly [number,number,number,number];
export const identityGroup:Quaternion=[0,0,0,1];
export const observedDimensions={desktop:[[80,107],[107,80],[80,107],[80,107],[107,80],[80,107],[92,92],[92,92],[80,107],[92,92],[92,92],[92,92],[92,92],[92,92],[92,92],[92,92],[92,92],[92,92],[92,92],[92,92],[107,80],[107,80],[107,80],[107,80],[107,80],[107,80],[107,80],[107,80],[107,80],[80,107],[92,92],[107,80],[107,80],[80,107],[107,80],[107,80],[107,80],[80,107],[107,80]],mobile:[[59,78],[78,59],[59,78],[59,78],[59,78],[68,68],[68,68],[68,68],[68,68],[68,68],[68,68],[68,68],[68,68],[78,59],[78,59],[78,59],[78,59],[78,59],[59,78],[68,68],[78,59],[59,78],[78,59],[78,59],[59,78],[78,59]]} as const;
export function rotateVector(v:Vec3,q:Quaternion):Vec3{
  const u:Vec3=[q[0],q[1],q[2]],t=mul(cross(u,v),2);return add(add(v,mul(t,q[3])),cross(u,t));
}
// Neutral bounded pointer rotation, NOT claimed to reproduce the original controller.
export function pointerGroup(x:number,y:number):Quaternion{
  const yaw=Math.max(-1,Math.min(1,x))*.12,pitch=Math.max(-1,Math.min(1,y))*.10;
  const a=Math.sin(pitch/2),b=Math.sin(yaw/2),c=Math.cos(pitch/2),d=Math.cos(yaw/2);
  return [a*d,c*b,-a*b,c*d];
}
export function tilesFor(mobile:boolean,spread=1,group:Quaternion=identityGroup):Tile[]{
  const count=mobile?26:39,radius=mobile?160:300;
  const dimensions=observedDimensions[mobile?"mobile":"desktop"];
  return sphereCenters(count,radius).map((p,id)=>{
    const center=rotateVector(mul(p,spread),group),normal=unit(add([0,0,cameraZ],mul(center,-1))),right=unit(cross([0,1,0],normal)),up=cross(normal,right);
    const [width,height]=dimensions[id];
    return {id,center,right,up,normal,width,height};
  });
}
export function projectPoint(p:Vec3,aspect:number):[number,number]{
  const f=1/Math.tan(Math.PI/6),z=cameraZ-p[2];
  return [p[0]*f/(aspect*z),p[1]*f/z];
}
export function pickTile(tiles:Tile[],x:number,y:number,aspect:number):number|null{
  const f=Math.tan(Math.PI/6),dir:Vec3=[x*aspect*f,y*f,-1],origin:Vec3=[0,0,cameraZ];
  let nearest=Infinity,id:number|null=null;
  for(const t of tiles){
    const denom=dot(dir,t.normal);if(Math.abs(denom)<1e-9)continue;
    const distance=dot(add(t.center,mul(origin,-1)),t.normal)/denom;
    if(distance<1||distance>=nearest)continue;
    const hit=add(add(origin,mul(dir,distance)),mul(t.center,-1));
    if(Math.abs(dot(hit,t.right))<=t.width/2&&Math.abs(dot(hit,t.up))<=t.height/2){nearest=distance;id=t.id;}
  }
  return id;
}
export function meshData(tiles:Tile[],selected:number|null,hovered:number|null){
  const vertices:number[]=[],indices:number[]=[];
  for(const t of tiles){
    const base=vertices.length/6,shade=t.id===selected ? .98 : t.id===hovered ? .82 : .48+(t.id%4)*.09;
    for(let j=0;j<=6;j++)for(let i=0;i<=8;i++){
      const p=add(add(t.center,mul(t.right,(i/8-.5)*t.width)),mul(t.up,(j/6-.5)*t.height));
      vertices.push(p[0],p[1],p[2],i/8,j/6,shade);
    }
    for(let j=0;j<6;j++)for(let i=0;i<8;i++){const a=base+j*9+i,b=a+1,c=a+9,d=c+1;indices.push(a,b,c,b,d,c);}
  }
  return {vertices:new Float32Array(vertices),indices:new Uint16Array(indices)};
}
