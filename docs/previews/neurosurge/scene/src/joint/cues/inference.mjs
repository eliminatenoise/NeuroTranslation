import {block,dense,layernorm} from './shared.mjs';
const E=22,B=5,TRI=253,clip=(x,a,b)=>Math.max(a,Math.min(b,x));
const sigmoid=x=>1/(1+Math.exp(-x));

export async function checkBytes(data,digest){
  const hash=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',data)),x=>x.toString(16).padStart(2,'0')).join('');
  if(hash!==digest)throw Error('The file differs from the published study.');
}
export function weights(data){
  const size=Number(new DataView(data).getBigUint64(0,true));
  if(size<2||size>data.byteLength-8)throw Error('Invalid weight file header.');
  const head=JSON.parse(new TextDecoder().decode(new Uint8Array(data,8,size))),all={};
  for(const [key,row] of Object.entries(head)){
    if(key==='__metadata__')continue;
    const cls=row.dtype==='F64'?Float64Array:row.dtype==='F32'?Float32Array:null;
    if(!cls)throw Error('The cue model needs 32-bit and 64-bit floating-point weights.');
    const [a,b]=row.data_offsets;
    if(a<0||b<a||8+size+b>data.byteLength||(b-a)/cls.BYTES_PER_ELEMENT!==row.shape.reduce((x,y)=>x*y,1))throw Error('Incomplete weight tensor.');
    all[key]=new cls(data,8+size+a,(b-a)/cls.BYTES_PER_ELEMENT);
  }
  const section=n=>Object.fromEntries(Object.entries(all).filter(([k])=>k.startsWith(n+'.')).map(([k,v])=>[k.slice(n.length+1),v]));
  return Object.fromEntries(['pooled','fists','bilateral','tangent'].map(n=>[n,section(n)]));
}
function attention(w,power,kind,h){
  const D=E*B,n=4+2*h,base=new Float32Array(D);
  for(let k=0;k<D;k++)for(let t=0;t<4;t++)base[k]+=power[t*D+k]/4;
  let z=[];
  for(let t=0;t<n;t++){
    const feature=new Float32Array(2*D);
    for(let k=0;k<2*D;k++){
      const j=k%D,raw=power[t*D+j]-(k>=D?base[j]:0);
      feature[k]=clip((raw-w['scale.mean'][k])/w['scale.sd'][k],-6,6);
    }
    const lift=dense(feature,w['input.weight'],w['input.bias'],48);
    z.push(lift.map((v,j)=>v+w.position[48*t+j]+w['task.weight'][48*kind+j]));
  }
  for(let pass=0;pass<2;pass++)for(let i=0;i<2;i++)z=block(z,w,i);
  const mean=new Float32Array(48);
  for(let j=0;j<48;j++)for(let t=4;t<n;t++)mean[j]+=z[t][j]/(n-4);
  const logits=dense(layernorm(mean,w['norm.weight'],w['norm.bias']),w['output.weight'],w['output.bias'],4);
  return sigmoid(logits[kind]);
}
function matmul(a,b){
  const z=new Float64Array(E*E);
  for(let i=0;i<E;i++)for(let k=0;k<E;k++){const s=a[i*E+k];for(let j=0;j<E;j++)z[i*E+j]+=s*b[k*E+j];}
  return z;
}
function whiten(upper,w){
  const a=new Float64Array(E*E);let k=0;
  for(let i=0;i<E;i++)for(let j=i;j<E;j++){
    const x=.9*upper[k++]+(i===j?.1/E:0);a[i*E+j]=a[j*E+i]=x;
  }
  return matmul(matmul(w,a),w);
}
function logSymmetric(a){
  // Cyclic Jacobi rotations for the 22-by-22 symmetric positive definite matrix.
  const v=new Float64Array(E*E);
  for(let i=0;i<E;i++)v[i*E+i]=1;
  for(let sweep=0;sweep<30;sweep++){
    let largest=0;
    for(let p=0;p<E-1;p++)for(let q=p+1;q<E;q++){
      const pq=a[p*E+q];largest=Math.max(largest,Math.abs(pq));
      if(Math.abs(pq)<1e-13)continue;
      const delta=(a[q*E+q]-a[p*E+p])/(2*pq);
      const t=(delta<0?-1:1)/(Math.abs(delta)+Math.hypot(1,delta));
      const c=1/Math.sqrt(1+t*t),s=t*c;
      a[p*E+p]-=t*pq;a[q*E+q]+=t*pq;a[p*E+q]=a[q*E+p]=0;
      for(let k=0;k<E;k++){
        if(k!==p&&k!==q){
          const u=a[k*E+p],z=a[k*E+q];
          a[k*E+p]=a[p*E+k]=c*u-s*z;a[k*E+q]=a[q*E+k]=s*u+c*z;
        }
        const x=v[k*E+p],y=v[k*E+q];v[k*E+p]=c*x-s*y;v[k*E+q]=s*x+c*y;
      }
    }
    if(largest<1e-10)break;
  }
  const diag=Array.from({length:E},(_,k)=>Math.log(Math.max(1e-9,a[k*E+k])));
  const upper=new Float64Array(TRI);let idx=0;
  for(let i=0;i<E;i++)for(let j=i;j<E;j++){
    let sum=0;for(let k=0;k<E;k++)sum+=v[i*E+k]*diag[k]*v[j*E+k];
    upper[idx++]=sum*(i===j?1:Math.SQRT2);
  }
  return upper;
}
function tangent(w,cov,kind,h){
  const pre='h'+h+'k'+kind+'_',proj=w[pre+'projection'],mu=w[pre+'mean'],sd=w[pre+'sd'],coef=w[pre+'coef'];
  let score=coef.at(-1);
  for(let band=0;band<3;band++){
    const p=proj.subarray(band*E*E,(band+1)*E*E),offset=band*TRI;
    const ref=logSymmetric(whiten(cov.subarray(offset,offset+TRI),p));
    const at=(h*3+band)*TRI,post=logSymmetric(whiten(cov.subarray(at,at+TRI),p));
    for(let j=0;j<TRI;j++){
      const k=offset+j,l=k+3*TRI;
      score+=coef[k]*clip((post[j]-mu[k])/sd[k],-8,8)+coef[l]*clip((post[j]-ref[j]-mu[l])/sd[l],-8,8);
    }
  }
  return sigmoid(score);
}
export function decode(w,power,cov,kind,h){
  if(![0,1,2,3].includes(kind)||![1,2,3].includes(h)||power.length!==10*E*B||cov.length!==4*3*TRI)throw Error('Wrong EEG feature layout.');
  const shape=tangent(w.tangent,cov,kind,h),pooled=attention(w.pooled,power,kind,h),specialist=attention(kind<2?w.fists:w.bilateral,power,kind,h);
  return {tangent:shape,pooled,specialists:specialist,mixture:.5*shape+.25*pooled+.25*specialist};
}
