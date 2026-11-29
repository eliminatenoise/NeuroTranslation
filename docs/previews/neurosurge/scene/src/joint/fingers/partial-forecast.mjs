import {block,dense,layernorm,weightsFromFile} from './shared.mjs';

const clamp=(x,lo,hi)=>Math.max(lo,Math.min(hi,x));
const names=['last','joint_linear','cross_joint_linear','masked_attention'];
export const validAngles=q=>q?.length===15&&Array.from(q).some(Number.isFinite)
  &&Array.from(q).every(v=>v===null||(Number.isFinite(v)&&v>=0&&v<=180));

export const maskConditions=['single-tip','two-tips','last-two-landmarks','whole-digit','loss-last-three','return-last-three'];
const palm=[0,1,5,9,13,17];
const dependencies=[[0,1,2],[1,2,3],[2,3,4]];
for(const start of [5,9,13,17])dependencies.push([...palm,start+1],[start,start+1,start+2],[start+1,start+2,start+3]);

export function maskPartialHistory(earlier,condition,digit){
  if(earlier?.length!==8||!earlier.every(row=>row?.length===15&&row.every(v=>Number.isFinite(v)&&v>=0&&v<=180))||
    !maskConditions.includes(condition)||!Number.isInteger(digit)||digit<0||digit>4)throw Error('Choose a recorded history, a missing-point pattern and a finger.');
  const tip=4+4*digit;
  return earlier.map((row,t)=>{
    const missing=new Set();
    if(condition==='whole-digit'){for(let j=tip-3;j<=tip;j++)missing.add(j);}
    else if(condition==='last-two-landmarks'){missing.add(tip);missing.add(tip-1);}
    else if(condition==='two-tips'){missing.add(tip);missing.add(4+4*((digit+1)%5));}
    else if(condition==='single-tip'||(condition==='loss-last-three'&&t>=5)||(condition==='return-last-three'&&t<5))missing.add(tip);
    return row.map((angle,j)=>dependencies[j].some(k=>missing.has(k))?null:angle);
  });
}

export function openPartialModel(spec,buffer,linear){
  if(spec.version!==1||spec.horizon_ms!==300||spec.spacing_ms!==50||spec.frames!==8||spec.angles!==15||
     !Number.isInteger(spec.loops)||spec.loops<1||spec.methods?.length!==4||!spec.methods.every((v,i)=>v===names[i])||
     spec.weights?.length!==4||!spec.weights.every(v=>Number.isFinite(v)&&v>=0)||Math.abs(spec.weights.reduce((a,b)=>a+b,0)-1)>1e-6)
    throw Error('The partial-hand model settings do not match these recordings.');
  const stored=weightsFromFile(buffer);
  const w=Object.fromEntries(Object.entries(stored).filter(([key])=>key.startsWith('core.')).map(([key,v])=>[key.slice(5),v]));
  const miss=stored['missing_input.weight'];
  const coeff=new Float32Array(linear);
  if(w.prior?.length!==16||miss?.length!==48*15||coeff.length!==15*17+241*15)
    throw Error('The partial-hand model weights are incomplete.');
  return {spec,w,miss,joint:coeff.subarray(0,15*17),cross:coeff.subarray(15*17)};
}

let loading;
export function loadPartialModel(){
  const read=async(name,type)=>{
    const response=await fetch(new URL(name,import.meta.url));
    if(!response.ok)throw Error('The partial-hand model could not open.');
    return response[type]();
  };
  return loading??=Promise.all([read('partial-spec.json','json'),read('partial-weights.safetensors','arrayBuffer'),read('partial-linear.bin','arrayBuffer')])
    .then(args=>openPartialModel(...args)).catch(error=>{loading=null;throw error;});
}

export function partialForecast(model,rows){
  if(rows?.length!==8||!rows.every(validAngles))throw Error('Eight camera observations with at least one visible bend each are required.');
  const {spec,w,miss,joint,cross}=model;
  const visible=rows.map(row=>Array.from(row,Number.isFinite));
  let prior=Float32Array.from(w.prior.subarray(0,15));
  const filled=rows.map((row,t)=>{
    prior=Float32Array.from(prior,(v,j)=>visible[t][j]?row[j]:v);
    return prior;
  });
  const carry=filled[7];
  let tokens=rows.map((row,t)=>{
    const x=new Float32Array(61);x[58]=1;
    for(let j=0;j<15;j++){
      x[j]=(filled[t][j]-90)/90;
      if(t&&visible[t][j]&&visible[t-1][j])x[15+j]=clamp((filled[t][j]-filled[t-1][j])/25,-4,4);
    }
    const a=dense(x,w['ingress.weight'],w['ingress.bias'],48);
    const extra=dense(visible[t].map(v=>v?0:1),miss,null,48);
    for(let j=0;j<48;j++)a[j]=Math.fround(a[j]+w.times[t*48+j])+extra[j];
    return a;
  });
  for(let i=0;i<spec.loops;i++)tokens=block(block(tokens,w,0),w,1);
  const net=dense(layernorm(tokens[7],w['norm.weight'],w['norm.bias']),w['head.weight'],w['head.bias'],16);
  const attention=Array.from(carry,(v,j)=>clamp(v+net[j]*w.scale[j],0,180));
  const features=new Float32Array(240);
  for(let j=0;j<15;j++){
    const k=j*16;features[k]=clamp((carry[j]-w.prior[j])/45,-4,4);
    for(let t=1;t<8;t++)features[k+t]=clamp((filled[t][j]-filled[t-1][j])/25,-4,4);
    for(let t=0;t<8;t++)features[k+8+t]=visible[t][j]?1:0;
  }
  const single=[],combined=[];
  for(let j=0;j<15;j++){
    let a=joint[j*17],b=cross[j];
    for(let k=0;k<16;k++)a+=joint[j*17+k+1]*features[j*16+k];
    for(let k=0;k<240;k++)b+=cross[(k+1)*15+j]*features[k];
    single.push(clamp(carry[j]+25*a,0,180));combined.push(clamp(carry[j]+25*b,0,180));
  }
  const all=[Array.from(carry),single,combined,attention];
  const selected=Array.from(carry,(_,j)=>all.reduce((v,m,i)=>v+spec.weights[i]*m[j],0));
  return {methods:all,selected,visible:visible[7]};
}
