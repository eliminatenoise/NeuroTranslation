const digits=['index','middle','ring','little'];
const ends=['mcp','pip','dip'];
const clamp=(v,a,b)=>Math.max(a,Math.min(b,v));
export const jointNames=['Thumb base','Thumb knuckle','Thumb tip',...digits.flatMap(f=>['base','middle','tip'].map(j=>f[0].toUpperCase()+f.slice(1)+' '+j))];
function vector(a,b){return [b.x-a.x,b.y-a.y,b.z-a.z];}
function bend(a,b,c){
  const u=vector(a,b),v=vector(b,c),nu=Math.hypot(...u),nv=Math.hypot(...v);
  if(!(nu>1e-6&&nv>1e-6))return NaN;
  const dot=u.reduce((s,x,i)=>s+x*v[i],0);
  const cross=[u[1]*v[2]-u[2]*v[1],u[2]*v[0]-u[0]*v[2],u[0]*v[1]-u[1]*v[0]];
  return Math.atan2(Math.hypot(...cross),dot)*180/Math.PI;
}
export function fingerBends(points){
  if(!Array.isArray(points)||points.length!==21||points.some(p=>!p||![p.x,p.y,p.z].every(Number.isFinite)))return null;
  const base=[0,1,5,9,13,17],centre={};
  for(const k of ['x','y','z'])centre[k]=base.reduce((sum,i)=>sum+points[i][k],0)/base.length;
  const v=[bend(points[0],points[1],points[2]),bend(points[1],points[2],points[3]),bend(points[2],points[3],points[4])];
  for(const i of [5,9,13,17])v.push(bend(centre,points[i],points[i+1]),bend(points[i],points[i+1],points[i+2]),bend(points[i+1],points[i+2],points[i+3]));
  return v.every(Number.isFinite)?v:null;
}
export function handPose(angles,reference,side,observed=null,measured=null){
  const delta=Boolean(observed&&measured);
  const read=(id,k,lo,hi,base=false)=>clamp(delta?observed[id]+angles[k]-measured[k]:angles[k]-(base?reference[k]:0),lo,hi);
  const hand={thumb_mcp_flex:read('thumb_mcp_flex',1,-10,55),thumb_ip_flex:read('thumb_ip_flex',2,-20,70)};
  const joints={r_grasp:0,r_open:0,r_thumb_flex:clamp((.56*hand.thumb_mcp_flex+.9*hand.thumb_ip_flex)/(.56**2+.9**2),-20,90)};
  for(const [i,f] of digits.entries()){
    const values=ends.map((e,j)=>{const id=f+'_'+e+'_flex';return hand[id]=read(id,3+3*i+j,j===0?-10:0,[90,105,75][j],j===0);});
    joints['r_'+f+'_flex']=clamp((values[0]+1.16*values[1]+.95*values[2])/(1+1.16**2+.95**2),-30,90);
  }
  return side==='left'?{leftHand:hand}:{joints,rightHand:hand};
}
const identity=()=>Float32Array.of(1,0,0,0,0,1,0,0,0,0,1,0,0,0,0,1);
function multiply(a,b){
  const m=new Float32Array(16);
  for(let j=0;j<4;j++)for(let i=0;i<4;i++)for(let k=0;k<4;k++)m[i+4*j]+=a[i+4*k]*b[k+4*j];
  return m;
}
function rotation(axis,at,degrees){
  const [x,y,z]=axis,a=degrees*Math.PI/180,c=Math.cos(a),s=Math.sin(a),m=1-c;
  const r=Float32Array.of(c+x*x*m,y*x*m+z*s,z*x*m-y*s,0,x*y*m-z*s,c+y*y*m,z*y*m+x*s,0,
    x*z*m+y*s,y*z*m-x*s,c+z*z*m,0,0,0,0,1);
  for(let i=0;i<3;i++)r[12+i]=at[i]-(r[i]*at[0]+r[4+i]*at[1]+r[8+i]*at[2]);
  return r;
}
export function poseMatrices(meta,parts,hand,result){
  const all={r_hand:identity()};
  for(const [id,seg] of Object.entries(meta.segments)){
    const [_,f,part]=id.split('_');
    const end=f==='thumb'?({mc:'cmc',pp:'mcp',dp:'ip'}[part]):({pp:'mcp',mp:'pip',dp:'dip'}[part]);
    const value=hand[f+'_'+end+'_flex']??0;
    const angle=f==='thumb'&&end==='mcp'?clamp(value,-10,50):value;
    all[id]=multiply(all[seg.parent],rotation(seg.axis,seg.point,angle));
  }
  parts.forEach((p,i)=>result.set(all[p.segment],i*16));
}
