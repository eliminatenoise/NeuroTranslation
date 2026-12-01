export const jointNames = ['Left elbow','Right elbow','Left knee','Right knee'];
export const clipIds = ['jumping-jacks','high-knees','squat','walk','lunge'];
export const limbChoices = {
  armsAndKnees:[0,1,2,3], bothArms:[0,1], bothKnees:[2,3],
  leftArm:[0], rightArm:[1], leftLeg:[2], rightLeg:[3]
};
export const methodNames = {measured:'Measured motion',compact:'Compact model',native:'Recurrent model with fitted output',
  updated:'Recurrent model with updated weights',linear:'Linear model',projected:'Image angle',earlier:'Earlier repetition'};
const chains = [[0,2,4],[1,3,5],[6,8,10],[7,9,11]];
export const finite = p => Array.isArray(p) && p.length===3 && p.every(Number.isFinite);
export const sub = (a,b) => a.map((v,i)=>v-b[i]);
export const dot = (a,b) => a.reduce((s,v,i)=>s+v*b[i],0);
export const cross = (a,b) => [a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
export const unit = a => {const n=Math.hypot(...a);return n>1e-6?a.map(v=>v/n):null;};
const clamp=(v,a,b)=>Math.max(a,Math.min(b,v));
const radians=Math.PI/180;
const alongside=(origin,direction,amount)=>origin.map((v,i)=>v+amount*direction[i]);
const midpoint=(a,b)=>a.map((v,i)=>(v+b[i])/2);

export function torso(points) {
  if (![0,1,6,7].every(i=>finite(points[i]))) return null;
  const left=unit(sub(points[0],points[1]));
  const vertical=sub(midpoint(points[0],points[1]),midpoint(points[6],points[7]));
  if(!left)return null;
  const up=unit(alongside(vertical,left,-dot(vertical,left)));
  return up?{left,up,front:cross(left,up)}:null;
}

export function configuredLimb(row,joint,method) {
  const degrees=row.joints[joint]?.[method]?.[1];
  if(!Number.isFinite(degrees))return null;
  const [a,b,c]=chains[joint].map(i=>row.marker[i]);
  if (![a,b,c].every(finite)) return null;
  const axis=unit(sub(b,a)), fore=sub(c,b);
  if(!axis || !unit(fore))return null;
  const residual=alongside(fore,axis,-dot(fore,axis));
  const normal=unit(residual);
  if(method==='measured')return {degrees,tip:c,axis};
  if(!normal)return null;
  const angle=degrees*radians;
  const direction=axis.map((v,i)=>v*Math.cos(angle)+normal[i]*Math.sin(angle));
  return {degrees,tip:alongside(b,direction,Math.hypot(...fore)),axis};
}

export function rigPose(row,method,limb) {
  const pose={}, joints={}, frame=torso(row.marker);
  for(const j of limbChoices[limb]??[]) {
    const value=configuredLimb(row,j,method);
    if(!value)continue;
    if(j>=2) {
      joints[j===2?'knee_ext_L':'knee_ext_R']=-Math.min(135,value.degrees);
      continue;
    }
    if(!frame)continue;
    const {left,up,front}=frame;
    if(j===0){
      const bearing=unit(sub(value.tip,row.marker[0]));
      if(!bearing)continue;
      const toGame=v=>[-dot(v,left),dot(v,up),-dot(v,front)];
      pose.leftArm={bearing:toGame(bearing),upper:toGame(value.axis),elbowDeg:Math.min(145,value.degrees)};
    }else{
      const a=value.axis;
      const sideways=-dot(a,left), rise=dot(a,up), anterior=dot(a,front);
      joints.r_shoulder_abd=clamp(Math.atan2(sideways,-rise)/radians,0,175);
      joints.r_shoulder_flex=clamp(Math.asin(clamp(anterior,-1,1))/radians,-70,175);
      joints.r_elbow_flex=Math.min(145,value.degrees);
    }
  }
  if(Object.keys(joints).length)pose.joints=joints;
  return pose;
}

const requests=new Map();
export async function loadClip(id) {
  if(!clipIds.includes(id))throw new Error('Choose a recording from the list.');
  if(!requests.has(id)){
    requests.set(id,(async()=>{
      const response=await fetch(new URL('./cases/'+id+'.json',import.meta.url));
      if(!response.ok)throw new Error('The recording could not open.');
      const item=await response.json();
      if(item.slug!==id || item.version!==1 || !Array.isArray(item.frames) ||
         item.frames.length!==60 || item.duration_ms!==4000)throw new Error('The recording is incomplete.');
      return item;
    })().catch(error=>{requests.delete(id);throw error;}));
  }
  return requests.get(id);
}

export function replayRequest(text) {
  const match=/^(?:replay|play) (?:(measured|estimated|predicted) )?(?:phone|archive) (jumping jacks|high knees|squat|walk|lunge|lunges)(?: (?:with |using )?(left elbow|right elbow|left knee|right knee|both knees|both elbows))?$/.exec(text);
  if(!match)return null;
  const choices={'left elbow':'leftArm','right elbow':'rightArm','left knee':'leftLeg',
    'right knee':'rightLeg','both knees':'bothKnees','both elbows':'bothArms'};
  return {id:match[2]==='lunges'?'lunge':match[2].replace(' ','-'),
    method:match[1] && match[1]!=='measured'?'compact':'measured',limb:choices[match[3]]??'armsAndKnees'};
}

export async function archiveTake({id,method,limb}={}) {
  if(!clipIds.includes(id) || !Object.hasOwn(methodNames,method) || !Object.hasOwn(limbChoices,limb)){
    throw new Error('Choose a recording, movement source and limb.');
  }
  const clip=await loadClip(id);
  const counts=limbChoices[limb].map(()=>0);
  const frames=clip.frames.map(row=>{
    const pose=rigPose(row,method,limb);
    for(const [i,j] of limbChoices[limb].entries()){
      const active=j===0?!!pose.leftArm:Number.isFinite(pose.joints?.[j===1?'r_elbow_flex':j===2?'knee_ext_L':'knee_ext_R']);
      if(active)counts[i]++;
    }
    return {time:(row.center-clip.start)*1000/clip.source_hz,pose};
  });
  if(Math.max(...counts)<2)throw new Error('This limb has too few observations in the recording.');
  const label=clip.label+' · '+methodNames[method];
  return {label,take:{limb,name:label,source:'archive',duration:clip.duration_ms,counts,
    count:frames.filter(v=>v.pose.leftArm||v.pose.joints).length,frames}};
}
