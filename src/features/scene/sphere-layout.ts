// Independent Fibonacci-sphere hypothesis from observed numeric center positions in V11.
export type Vec3 = readonly [number,number,number];
export const goldenAngle=Math.PI*(3-Math.sqrt(5));
export const observedSphereProfiles={desktop:{count:39,radius:300,cameraZ:520},mobile:{count:26,radius:160,cameraZ:520}} as const;
export function sphereCenters(count:number,radius:number):Vec3[]{
  if(!Number.isInteger(count)||count<2||!Number.isFinite(radius)||radius<=0)throw new RangeError("Invalid sphere parameters");
  return Array.from({length:count},(_,i)=>{
    const y=1-2*i/(count-1),r=Math.sqrt(Math.max(0,1-y*y)),a=i*goldenAngle;
    return [radius*r*Math.cos(a),radius*y,radius*r*Math.sin(a)] as const;
  });
}
