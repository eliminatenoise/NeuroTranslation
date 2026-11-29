// The initial weights were fitted on twelve people. Each live correction uses
// three forecasts saved before the corresponding finger position was observed.
let loading;
export function validateBlendSettings(spec){
  const positive=x=>Number.isFinite(x)&&x>0;
  if(!spec || spec.forecast_ms!==300 || !positive(spec.memory_seconds) || !positive(spec.temperature_deg) ||
     typeof spec.shared_hand!=='boolean' || !Array.isArray(spec.experts) || spec.experts.length!==3 ||
     !spec.experts.every((x,i)=>x===['carry','ridge','calibrated'][i]) ||
     !Array.isArray(spec.prior) || spec.prior.length!==15 || !spec.prior.every(row=>Array.isArray(row)&&row.length===3&&
        row.every(positive)&&Math.abs(row.reduce((a,b)=>a+b,0)-1)<1e-6))
    throw Error('Invalid settings for the 300 ms finger forecast blend.');
  return spec;
}
export function loadBlendSettings(){
  loading ??= fetch(new URL('./motion-blend.json',import.meta.url))
    .then(r=>{if(!r.ok)throw Error('Finger forecast weights are unavailable.');return r.json();})
    .then(validateBlendSettings).catch(e=>{loading=null;throw e;});
  return loading;
}

export class RecentBlend{
  constructor(spec){this.spec=spec;this.reset();}
  reset(){this.cost=Array.from({length:15},()=>[0,0,0]);}
  observe(experts,target){
    const retain=Math.exp(-.20/this.spec.memory_seconds);
    for(let j=0;j<15;j++){
      const holdError=Math.abs(experts[0][j]-target[j]);
      for(let k=0;k<3;k++){
        const gap=Math.abs(experts[k][j]-target[j])-holdError;
        this.cost[j][k]=retain*this.cost[j][k]+(1-retain)*gap;
      }
    }
  }
  predict(experts){
    const common=this.spec.shared_hand ? [0,1,2].map(k=>this.cost.reduce((sum,row)=>sum+row[k],0)/15) : null;
    return this.spec.prior.map((prior,j)=>{
      const cost=common??this.cost[j];
      const logits=prior.map((p,k)=>Math.log(p)-cost[k]/this.spec.temperature_deg);
      const largest=Math.max(...logits),weights=logits.map(v=>Math.exp(v-largest));
      return weights.reduce((sum,w,k)=>sum+w*experts[k][j],0)/weights.reduce((sum,w)=>sum+w,0);
    });
  }
}
