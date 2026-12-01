import {block,dense,layernorm,weightsFromFile} from './shared.mjs';

export const modes=['camera','band','camera-band','band-inertial','all','inertial'];
const flags=[[1,0,0],[0,1,0],[1,1,0],[0,1,1],[1,1,1],[0,0,1]];
const clamp=(v,a,b)=>Math.max(a,Math.min(b,v));
async function get(name,type){
  const r=await fetch(new URL(name,import.meta.url));
  if(!r.ok)throw Error('The local finger model could not open '+name+'.');
  return r[type]();
}
let resources;
export function loadModel(){
  return resources??=Promise.all([get('model.json','json'),get('attention.safetensors','arrayBuffer'),get('ridge.bin','arrayBuffer')])
    .then(([spec,w,r])=>{
      const ridge=new Float32Array(r);
      if(ridge.length!==6*245*16)throw Error('Incomplete linear model.');
      return {spec,weights:weightsFromFile(w),ridge};
    }).catch(e=>{resources=null;throw e;});
}
export function cameraRow(angles){
  if(angles?.length!==15||!Array.from(angles).every(v=>Number.isFinite(v)&&v>=0&&v<=180))return null;
  const frame=new Float32Array(46);frame.set(angles);frame[43]=1;return frame;
}
function inputs(history,mode,ordered){
  const used=flags[modes.indexOf(mode)];
  return history.map((row,i)=>{
    const z=new Float32Array(61),[c,b,m]=used.map((v,j)=>v*row[43+j]);
    for(let k=0;k<15;k++){
      z[k]=((row[k]-90)/90)*c;
      z[15+k]=i?clamp((row[k]-history[i-1][k])/25,-4,4)*c*history[i-1][43]:0;
    }
    for(let k=0;k<8;k++){z[30+k]=clamp(row[15+k],0,7)*b;z[38+k]=ordered?clamp(row[23+k],0,7)*b:0;}
    for(let k=0;k<12;k++)z[46+k]=clamp(row[31+k]/3,-5,5)*m;
    z.set([c,b,m],58);return z;
  });
}
export function forecasts(model,history,mode){
  if(history.length!==8||history.some(r=>r?.length!==46)||!modes.includes(mode))throw Error('Use eight complete sensor frames and a listed input.');
  const {spec,weights:w,ridge:coeff}=model,code=modes.indexOf(mode),last=history[7],older=history[5];
  const useCamera=Boolean(flags[code][0]&&last[43]),useBand=Boolean(flags[code][1]&&last[44]);
  const carry=Float64Array.from(w.prior,(v,i)=>i<15?(useCamera?last[i]:v):(useBand?last[17]:v));
  const z=inputs(history,mode,spec.indexed),r=spec.indexed?z:inputs(history,mode,true);
  let token=z.map((v,t)=>{
    const p=dense(v,w['ingress.weight'],w['ingress.bias'],48);
    for(let j=0;j<48;j++)p[j]+=w.times[t*48+j];return p;
  });
  for(let loop=0;loop<spec.loops;loop++){token=block(token,w,0);token=block(token,w,1);}
  const residual=dense(layernorm(token[7],w['norm.weight'],w['norm.bias']),w['head.weight'],w['head.bias'],16);
  const attention=Float64Array.from(carry,(v,j)=>clamp(v+residual[j]*w.scale[j],0,j<15?180:Infinity));
  const linear=[1,...r[7],...r[7].map((v,k)=>v-r[5][k]),...r[7].map((v,k)=>v-r[0][k]),
    ...r[0].map((_,k)=>r.reduce((sum,row)=>sum+row[k],0)/8)];
  const ridge=Float64Array.from(carry,(v,j)=>{
    let sum=v;
    for(let k=0;k<linear.length;k++)sum+=linear[k]*coeff[(code*245+k)*16+j];
    return clamp(sum,0,j<15?180:Infinity);
  });
  const velocity=Float64Array.from(carry,(v,j)=>{
    const limit=j<15?40:1.5,col=j<15?j:17;const active=j<15?useCamera:useBand;
    return clamp(v+(active?spec.velocity_gain*3*clamp(last[col]-older[col],-limit,limit):0),0,j<15?180:Infinity);
  });
  return {carry,velocity,ridge,attention};
}

export function predictors(history,attention){
  return Array.from({length:15},(_,i)=>[
    history[7][i]-history[6][i],history[6][i]-history[5][i],(history[5][i]-history[3][i])*.5,
    (history[3][i]-history[0][i])/3,attention[i]-history[7][i]
  ].map(x=>clamp(x/25,-3,3)));
}
function solve(a,y){
  const v=a.map((row,i)=>[...row,y[i]]);
  for(let k=0;k<5;k++){
    let pivot=k;for(let i=k+1;i<5;i++)if(Math.abs(v[i][k])>Math.abs(v[pivot][k]))pivot=i;
    [v[k],v[pivot]]=[v[pivot],v[k]];
    if(Math.abs(v[k][k])<1e-9)throw Error('Unstable camera correction');
    const scale=v[k][k];for(let j=k;j<6;j++)v[k][j]/=scale;
    for(let i=0;i<5;i++)if(i!==k){
      const f=v[i][k];for(let j=k;j<6;j++)v[i][j]-=f*v[k][j];
    }
  }
  return v.map(row=>row[5]);
}
export class MotionCorrection{
  constructor(spec){this.spec=spec;this.reset();}
  reset(){
    const s=this.spec;this.coef=s.initial_coefficients.map(r=>[...r]);
    this.a=this.coef.map(()=>Array.from({length:5},(_,i)=>Array.from({length:5},(_,j)=>i===j?s.initial_count:0)));
    this.b=this.coef.map(r=>r.map(v=>v*s.initial_count));this.updates=0;
  }
  apply(carry,v,bandForecast,personal=true){
    const weights=personal?this.coef:this.spec.initial_coefficients;
    return Float64Array.from(carry,(current,i)=>i===15?bandForecast:clamp(current+25*v[i].reduce((s,x,j)=>s+x*weights[i][j],0),0,180));
  }
  learn(carry,v,observed,interval=.2){
    const s=this.spec,decay=Math.exp(-interval/s.tau_seconds);
    for(let i=0;i<15;i++){
      const y=clamp((observed[i]-carry[i])/25,-4,4);
      for(let k=0;k<5;k++){
        const prior=s.initial_count*s.initial_coefficients[i][k];
        this.b[i][k]=decay*(this.b[i][k]-prior)+prior+v[i][k]*y;
        for(let l=0;l<5;l++){
          const p=k===l?s.initial_count:0;
          this.a[i][k][l]=decay*(this.a[i][k][l]-p)+p+v[i][k]*v[i][l];
        }
      }
      this.coef[i]=solve(this.a[i],this.b[i]);
    }
    this.updates++;
  }
}
