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
export function visibleFingerBends(points,usable){
  if(!Array.isArray(points)||points.length!==21||usable?.length!==21||!usable[0])return null;
  const at=i=>usable[i]&&points[i]&&[points[i].x,points[i].y,points[i].z].every(Number.isFinite)?points[i]:null;
  const angle=(a,b,c)=>{
    if(!a||!b||!c)return null;
    const value=bend(a,b,c);
    return Number.isFinite(value)?value:null;
  };
  const base=[0,1,5,9,13,17];
  const centre=base.every(i=>at(i))?{}:null;
  if(centre)for(const k of ['x','y','z'])centre[k]=base.reduce((sum,i)=>sum+points[i][k],0)/base.length;
  const values=[angle(at(0),at(1),at(2)),angle(at(1),at(2),at(3)),angle(at(2),at(3),at(4))];
  for(const i of [5,9,13,17])values.push(angle(centre,at(i),at(i+1)),angle(at(i),at(i+1),at(i+2)),angle(at(i+1),at(i+2),at(i+3)));
  return values.some(Number.isFinite)?values:null;
}
export function fingerBends(points){
  const values=visibleFingerBends(points,Array(21).fill(true));
  return values?.every(Number.isFinite)?values:null;
}
export function handPose(angles,reference,side,observed=null,measured=null){
  const delta=Boolean(observed&&measured);
  const hand=delta?{...observed}:{},joints={};
  function set(id,k,lo,hi,base=false){
    if(!Number.isFinite(angles[k])||(delta&&(!Number.isFinite(measured[k])||!Number.isFinite(observed[id]))))return;
    hand[id]=clamp(delta?observed[id]+angles[k]-measured[k]:angles[k]-(base?reference[k]:0),lo,hi);
  }
  set('thumb_mcp_flex',1,-10,55);set('thumb_ip_flex',2,-20,70);
  if([hand.thumb_mcp_flex,hand.thumb_ip_flex].every(Number.isFinite))
    joints.r_thumb_flex=clamp((.56*hand.thumb_mcp_flex+.9*hand.thumb_ip_flex)/(.56**2+.9**2),-20,90);
  for(const [i,f] of digits.entries()){
    ends.forEach((e,j)=>set(f+'_'+e+'_flex',3+3*i+j,j===0?-10:0,[90,105,75][j],j===0));
    const values=ends.map(e=>hand[f+'_'+e+'_flex']);
    if(values.every(Number.isFinite))
      joints['r_'+f+'_flex']=clamp((values[0]+1.16*values[1]+.95*values[2])/(1+1.16**2+.95**2),-30,90);
  }
  if(Object.keys(hand).length===14)Object.assign(joints,{r_grasp:0,r_open:0});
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
