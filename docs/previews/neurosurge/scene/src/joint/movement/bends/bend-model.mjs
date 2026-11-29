import {block, dense, layernorm} from './math.mjs';

export const jointNames = ['Left elbow', 'Right elbow', 'Left knee', 'Right knee'];
const chains = [[0,2,4],[1,3,5],[6,8,10],[7,9,11]];
const segments = [[0,6],[1,7],[0,2],[1,3],[2,4],[3,5],[6,8],[7,9],[8,10],[9,11]];
const clamp = (v, low, high) => Math.max(low, Math.min(high, v));
const present = p => p?.length === 2 && p.every(Number.isFinite);
const length = (a,b) => present(a) && present(b) ? Math.hypot(b[0]-a[0], b[1]-a[1]) : NaN;

export function cameraFrame(points) {
  if (!Array.isArray(points) || points.length !== 12) throw new Error('A frame needs twelve camera landmarks.');
  const lengths = segments.map(([a,b]) => length(points[a],points[b])).filter(v => v > 1e-8).sort((a,b) => a-b);
  const count = lengths.length;
  const scale = count >= 2 ? (lengths[(count-1)>>1] + lengths[count>>1])/2 : NaN;
  const joints = chains.map(([a,b,c]) => {
    const top = length(points[a], points[b]), bottom = length(points[b], points[c]);
    let bend = NaN;
    if (top > .12*scale && bottom > .12*scale && top*bottom > 1e-10) {
      const dot = (points[b][0]-points[a][0])*(points[c][0]-points[b][0]) +
                  (points[b][1]-points[a][1])*(points[c][1]-points[b][1]);
      bend = Math.acos(clamp(dot/(top*bottom), -1, 1))*180/Math.PI;
    }
    return {top,bottom,bend};
  });
  return {points,scale,joints};
}

function priorRepetition(angle) {
  const candidates = [];
  for (let lag=10; lag<=120; lag++) {
    const paired = [];
    for (const delta of [0,1,2,4]) {
      const diff = angle(lag+delta)-angle(delta);
      if (Number.isFinite(diff)) paired.push(diff);
    }
    const next = angle(lag-7);
    if (paired.length < 3 || !Number.isFinite(angle(lag)) || !Number.isFinite(next)) continue;
    const distance = Math.sqrt(paired.reduce((sum,d) => sum+d*d,0)/paired.length);
    candidates.push({lag, next, distance});
  }
  candidates.sort((a,b) => a.distance-b.distance || a.lag-b.lag);
  let sum=0, total=0;
  const used=[];
  for (const row of candidates) {
    if (used.some(v => Math.abs(v-row.lag)<5)) continue;
    const weight=1/(2+row.distance);
    used.push(row.lag);
    sum+=weight*row.next;
    total+=weight;
    if (used.length===5) break;
  }
  return [total?sum/total:angle(0), total?1:0];
}

// get(i) returns an observed image i nominal 15 Hz samples before the centre.
export function prepareHistory(get, joint) {
  if (!Number.isInteger(joint) || !chains[joint]) throw new Error('Choose an elbow or knee.');
  const angle = offset => get(offset)?.joints[joint].bend ?? NaN;
  const valid = Array.from({length:8}, (_,i) => Number.isFinite(angle(i)));
  const count = valid.filter(Boolean).length;
  if (!valid[0] || count<3) return null;
  const tokens = new Float32Array(8*64);
  const side = joint%2, sign = side ? -1 : 1, anchor = chains[joint][1];
  for (let t=0; t<8; t++) {
    const age=7-t, row=get(age), previous=get(age+1);
    if (!row) continue;
    const start=t*64, root=row.points[anchor];
    for (let k=0; k<12; k++) {
      const id=k^side, p=row.points[id], q=previous?.points[id];
      if (!present(p) || !present(root) || !Number.isFinite(row.scale)) continue;
      const j=start+k*5;
      tokens[j]=clamp(sign*(p[0]-root[0])/row.scale,-6,6);
      tokens[j+1]=clamp((p[1]-root[1])/row.scale,-6,6);
      if (present(q)) {
        tokens[j+2]=clamp(sign*(p[0]-q[0])/row.scale,-6,6);
        tokens[j+3]=clamp((p[1]-q[1])/row.scale,-6,6);
      }
      tokens[j+4]=1;
    }
    const values=row.joints[joint];
    tokens[start+60]=joint<2?1:-1;
    tokens[start+61]=Number.isFinite(values.bend)?values.bend/180:0;
    for (const [i,v] of [[62,values.top],[63,values.bottom]]) {
      const ratio=v/row.scale;
      tokens[start+i]=Number.isFinite(ratio)?clamp(ratio,0,5):0;
    }
  }
  const last=angle(0), age=valid.findIndex((ok,i) => i>0 && ok);
  const speed=clamp(last+(last-angle(age))*7/age,0,180);
  const [repetition,supported]=priorRepetition(angle);
  return {tokens, controls:Float32Array.of(last,speed,repetition,supported,count/8)};
}

function controlsFor(tokens,b,config) {
  const local = [1, ...tokens.subarray(7*64)];
  for (let k=0;k<64;k++) {
    let sum=0;
    for (let t=0;t<8;t++) sum+=tokens[t*64+k];
    local.push(sum/8);
  }
  for (let k=0;k<64;k++) local.push(tokens[7*64+k]-tokens[k]);
  local.push(b[0]/90,b[1]/90,b[2]/90,b[3],b[4]);
  return [0,1].map(col => {
    const linear = clamp(b[0]+60*local.reduce((s,v,i)=>s+v*config.coefficients[i][col],0),0,180);
    return [config.mean[col],b[0],col?b[1]:b[0],col?b[2]:b[0],linear];
  });
}

export function forecaster(spec, bytes) {
  if (bytes.byteLength !== spec.values*4) throw new Error('The model file is incomplete.');
  const weights={};
  for (const [name,r] of Object.entries(spec.tensors)) weights[name]=new Float32Array(bytes,r.offset*4,r.count);
  return (input,joint) => {
    if (!input) return null;
    const {tokens,controls}=input;
    const physical=controlsFor(tokens,controls,spec.controls[joint<2?'elbow':'knee']);
    let h=Array.from({length:8},(_,t)=>{
      const y=dense(tokens.subarray(t*64,(t+1)*64),weights['input.weight'],weights['input.bias'],48);
      return y.map((v,k)=>v+weights.position[t*48+k]);
    });
    for (let i=0;i<2;i++) h=block(h,weights,i);
    const z=layernorm(h[7],weights['norm.weight'],weights['norm.bias']);
    const logits=dense(z,weights['gate.weight'],weights['gate.bias'],10);
    const correction=dense(z,weights['correction.weight'],weights['correction.bias'],2);
    const estimates=physical.map((options,col)=>{
      const g=logits.slice(col*5,col*5+5), top=Math.max(...g), terms=Array.from(g,v=>Math.exp(v-top));
      const sum=terms.reduce((s,v)=>s+v,0);
      return clamp(options.reduce((s,v,i)=>s+v*terms[i]/sum,45*Math.tanh(correction[col])),0,180);
    });
    return {compact:estimates,linear:physical.map(x=>x[4]),projected:physical.map(x=>x[1]),
            earlier:physical.map(x=>x[3])};
  };
}

let loading;
export function loadModel() {
  loading ??= (async()=>{
    const [a,b]=await Promise.all(['bend-weights.json','bend-weights.bin'].map(name=>fetch(new URL(name,import.meta.url))));
    if(!a.ok || !b.ok) throw new Error('The bend model could not open.');
    const spec=await a.json(), buffer=await b.arrayBuffer();
    const digest=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',buffer)),v=>v.toString(16).padStart(2,'0')).join('');
    if(digest!==spec.sha256)throw new Error('The bend model file has changed.');
    return forecaster(spec,buffer);
  })().catch(error=>{loading=null;throw error;});
  return loading;
}
