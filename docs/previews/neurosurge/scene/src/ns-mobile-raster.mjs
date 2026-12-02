// Scan-convert the projected edges at the actual drawing-buffer resolution. Rows
// outside the triangle are never visited. Flat opaque colours use one uint32
// store; the depth and motor-opening tests match the software scene.
export function fillMobileTriangle(buffer, depth, motor, width, clip, p, a, b, c,
  red, green, blue, alpha, depthTest, depthWrite, cortical, isMotor) {
  const x0=p[a], x1=p[b], x2=p[c], y0=p[a+1], y1=p[b+1], y2=p[c+1];
  const dz1=p[b+2]-p[a+2], dz2=p[c+2]-p[a+2];
  const determinant=(x1-x0)*(y2-y0)-(y1-y0)*(x2-x0);
  const dzdx=((y2-y0)*dz1-(y1-y0)*dz2)/determinant;
  const dzdy=((x1-x0)*dz2-(x2-x0)*dz1)/determinant;
  const r=Math.min(255,Math.round(red)), g=Math.min(255,Math.round(green)), bl=Math.min(255,Math.round(blue));
  const colour=(0xff000000 | (bl<<16) | (g<<8) | r)>>>0;
  const opaque=alpha>=.998;
  const yMin=Math.max(clip[1], Math.ceil(Math.min(y0,y1,y2)-.5));
  const yMax=Math.min(clip[3], Math.ceil(Math.max(y0,y1,y2)-.5));
  const safeDepth = Math.min(p[a+2],p[b+2],p[c+2]) >= -1 && Math.max(p[a+2],p[b+2],p[c+2]) <= 1;
  const solid = safeDepth && opaque && depthTest && depthWrite && !cortical && !isMotor;
  const shell = safeDepth && opaque && depthTest && cortical && !isMotor;
  let written=0;
  for(let y=yMin;y<yMax;y++){
    const cy=y+.5;
    let left=Infinity,right=-Infinity;
    if ((y0>cy)!==(y1>cy)) left=right=x0+(cy-y0)*(x1-x0)/(y1-y0);
    if ((y1>cy)!==(y2>cy)) {const x=x1+(cy-y1)*(x2-x1)/(y2-y1);left=Math.min(left,x);right=Math.max(right,x);}
    if ((y2>cy)!==(y0>cy)) {const x=x2+(cy-y2)*(x0-x2)/(y0-y2);left=Math.min(left,x);right=Math.max(right,x);}
    const lo=Math.max(clip[0],Math.ceil(left-.5)), hi=Math.min(clip[2],Math.ceil(right-.5));
    let z=p[a+2]+(lo+.5-x0)*dzdx+(cy-y0)*dzdy;
    const begin=y*width+lo, end=y*width+hi;
    if (solid) {
      for(let i=begin; i<end; i++,z+=dzdx) if(z<=depth[i]+1e-6){
        depth[i]=z; buffer[i]=colour; written++;
      }
      continue;
    }
    if (shell) {
      for(let i=begin; i<end; i++,z+=dzdx) if(!motor[i] && z<=depth[i]+1e-6){
        depth[i]=z; buffer[i]=colour; written++;
      }
      continue;
    }
    for(let i=begin; i<end; i++,z+=dzdx){
      if(z< -1.00001 || z>1.00001 || (depthTest && z>depth[i]+1e-6) || (cortical && motor[i])) continue;
      if(isMotor)motor[i]=1;
      if(depthWrite || cortical)depth[i]=z;
      if(opaque) buffer[i]=colour;
      else {
        const dst=buffer[i], inv=1-alpha;
        buffer[i]=0xff000000 | (Math.round(bl*alpha+((dst>>>16)&255)*inv)<<16)
          | (Math.round(g*alpha+((dst>>>8)&255)*inv)<<8) | Math.round(r*alpha+(dst&255)*inv);
      }
      written++;
    }
  }
  return written;
}
