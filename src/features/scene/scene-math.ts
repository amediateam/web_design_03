// Confirmed static camera/segment parameters. Plane dimensions and placement are independent placeholders.
export const cameraParameters = { fov: 60, near: 1, far: 2000 } as const;
export const planeSegments = { x: 8, y: 6 } as const;
// Cap values are inferred from four observed profiles, not the full original DPR formula.
export function scenePolicy(width: number, dpr: number) {
  const mobile = width <= 479;
  return { mobile, ratio: Math.min(Math.max(1, dpr || 1), mobile ? 1.5 : 2), attributes: {
    alpha: true, antialias: !mobile, depth: true, stencil: true,
    premultipliedAlpha: true, preserveDrawingBuffer: !mobile,
    powerPreference: mobile ? "low-power" as const : "default" as const
  }};
}
export function bufferSize(width: number, height: number, ratio: number) {
  return { width: Math.max(1, Math.floor(width * ratio)), height: Math.max(1, Math.floor(height * ratio)) };
}
export function neutralPlane() {
  const {x,y}=planeSegments, vertices:number[]=[],indices:number[]=[];
  for(let j=0;j<=y;j++)for(let i=0;i<=x;i++)vertices.push((i/x-.5)*2,(j/y-.5)*1.5,i/x,j/y);
  for(let j=0;j<y;j++)for(let i=0;i<x;i++){const a=j*(x+1)+i,b=a+1,c=a+x+1,d=c+1;indices.push(a,b,c,b,d,c);}
  return {vertices:new Float32Array(vertices),indices:new Uint16Array(indices)};
}
export function perspective(aspect: number) {
  const {fov,near,far}=cameraParameters,f=1/Math.tan(fov*Math.PI/360),q=1/(near-far);
  return new Float32Array([f/aspect,0,0,0,0,f,0,0,0,0,(far+near)*q,-1,0,0,2*far*near*q,0]);
}
