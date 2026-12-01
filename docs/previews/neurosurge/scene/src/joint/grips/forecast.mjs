import {block,dense,layernorm} from './math.mjs';

const names=['eyes','scalp','muscle','scalp-muscle','movement','muscle-movement','all'];
export const boxModes=names.slice(0,4);

export function weightsFromFile(buffer) {
  const headerSize=Number(new DataView(buffer).getBigUint64(0,true));
  const meta=JSON.parse(new TextDecoder().decode(new Uint8Array(buffer,8,headerSize)));
  const result={};
  for(const [k,rec] of Object.entries(meta)){
    if(k==='__metadata__')continue;
    if(rec.dtype!=='F32' || rec.data_offsets[1]-rec.data_offsets[0]!==4*rec.shape.reduce((a,b)=>a*b,1))throw Error('Unsupported checkpoint tensor.');
    const [start,end]=rec.data_offsets;
    result[k]=new Float32Array(buffer,8+headerSize+start,(end-start)/4);
  }
  return result;
}

export function forecast(w,features,issue,mode,widths,domain=0) {
  const code=names.indexOf(mode);
  const width=widths.reduce((a,b)=>a+b,0);
  if(code<0 || ![0,1].includes(domain) || !Number.isInteger(issue) || issue<0 || issue>24 || features.length!==56*width)throw Error('Unknown recording, signal or time.');
  const mask=w.signal_mask.subarray(code*4,code*4+4);
  const tokens=[];
  for(let t=0;t<8;t++){
    const x=features.slice((2*issue+t)*width,(2*issue+t+1)*width);
    let off=0;
    for(const [j,n] of widths.entries()){if(!mask[j])x.fill(0,off,off+n);off+=n;}
    const v=dense(x,w['ingress.weight'],null,48);
    for(let k=0;k<v.length;k++)v[k]+=w.times[t*48+k]+w['domain.weight'][domain*48+k]+w['mode.weight'][code*48+k]+w['issue.weight'][issue*48+k];
    tokens.push(v);
  }
  const h=block(block(tokens,w,0),w,1)[7];
  const pred=dense(layernorm(h,w['norm.weight'],w['norm.bias']),w['head.weight'],w['head.bias'],33);
  const where=domain*25+issue;
  const events=Array.from({length:4},(_,c)=>Array.from({length:2},(_,j)=>{
    const p=w.prior_hazard[where*8+2*c+j];
    return 1/(1+Math.exp(-pred[2*c+j]-Math.log(p/(1-p))));
  }));
  const logits=[0,1,2].map(j=>pred[8+j]+Math.log(w.prior_task[domain*3+j]));
  const top=Math.max(...logits),ex=logits.map(v=>Math.exp(v-top)),total=ex.reduce((a,b)=>a+b,0);
  const current=(issue*2+7)*width+widths[0]+widths[1];
  const muscle=Array.from({length:15},(_,i)=>pred[11+i]+(mask[2]&&features[current+3*i+2]?features[current+3*i]:w.prior_muscle[where*15+i]));
  const mechanics=current+widths[2];
  const motion=Array.from({length:7},(_,i)=>{
    const anchor=mask[3]&&features[mechanics+3*i+2]?(i===6?2*features[mechanics+3*i]:0):w.prior_motion[where*7+i];
    return (pred[26+i]+anchor)*(i===6?5:50);
  });
  return {events,task:ex.map(v=>v/total),muscle,motion};
}
