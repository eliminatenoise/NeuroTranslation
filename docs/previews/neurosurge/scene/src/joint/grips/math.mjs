/** Attention and feed-forward operations shared with the verified birdsong viewer. */
const N=48,H=4,D=12;
const arr=n=>new Float32Array(n);
function dense(x,weight,bias,width){
  const y=arr(width);
  for(let j=0;j<width;j++){let sum=bias?bias[j]:0;const offset=j*x.length;for(let i=0;i<x.length;i++)sum+=weight[offset+i]*x[i];y[j]=sum;}
  return y;
}
function layernorm(x,weight,bias) {
  let mean=0;for(const v of x)mean+=v;mean/=x.length;
  let variance=0;for(const v of x)variance+=(v-mean)**2;
  const inv=1/Math.sqrt(variance/x.length+1e-5);
  return Float32Array.from(x,(v,i)=>(v-mean)*inv*weight[i]+bias[i]);
}
function gelu(v){
  const a=Math.abs(v)/Math.SQRT2,t=1/(1+.3275911*a);
  const erf=1-(((((1.061405429*t-1.453152027)*t)+1.421413741)*t-.284496736)*t+.254829592)*t*Math.exp(-a*a);
  return .5*v*(1+Math.sign(v)*erf);
}
function block(values,w,layer){
  const T=values.length;
  const get=name=>w['blocks.'+layer+'.'+name];
  const qkv=values.map(x=>dense(layernorm(x,get('norm1.weight'),get('norm1.bias')),get('qkv.weight'),get('qkv.bias'),3*N));
  return values.map((x,t)=>{
    const mixed=arr(N);
    for(let head=0;head<H;head++){
      const scores=new Float64Array(T);let top=-Infinity;
      for(let j=0;j<T;j++){
        let dot=0;for(let k=0;k<D;k++)dot+=qkv[t][head*D+k]*qkv[j][N+head*D+k];
        scores[j]=dot/Math.sqrt(D);top=Math.max(top,scores[j]);
      }
      let total=0;for(let j=0;j<T;j++){scores[j]=Math.exp(scores[j]-top);total+=scores[j];}
      for(let k=0;k<D;k++){let sum=0;for(let j=0;j<T;j++)sum+=scores[j]*qkv[j][2*N+head*D+k]/total;mixed[head*D+k]=sum;}
    }
    const projected=dense(mixed,get('proj.weight'),get('proj.bias'),N);
    const residual=Float32Array.from(x,(v,i)=>v+projected[i]);
    const hidden=dense(layernorm(residual,get('norm2.weight'),get('norm2.bias')),get('ff.0.weight'),get('ff.0.bias'),96).map(gelu);
    const correction=dense(hidden,get('ff.2.weight'),get('ff.2.bias'),N);
    return residual.map((v,i)=>v+correction[i]);
  });
}

export {dense,layernorm,gelu,block};
