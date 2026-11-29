const handNames=new Map([
  ['thumb and index','PG'],['thumb and index finger','PG'],['thumb index pinch','PG'],['precision grip','PG'],
  ['thumb and ring','UG'],['thumb and ring finger','UG'],['thumb ring pinch','UG'],['ring finger pinch','UG'],
  ['whole hand','WH'],['whole hand grip','WH'],['whole hand grasp','WH'],['power grip','WH']
]);
export function gripRequest(input) {
  if(typeof input!=='string' || input.length>150)return null;
  const text=input.toLowerCase().trim().replace(/[.!?]+$/,'').replace(/[-–]/g,' ').replace(/\s+/g,' ');
  const match=/^(?:please )?(?:play|replay|show) (?:the |a )?(?:recorded )?(?:(left|right) )?(.+)$/.exec(text);
  const code=match&&handNames.get(match[2]);
  return code?{kind:'recorded-grip',code,side:match[1]??'recorded'}:null;
}
const cache=new Map();
export function fetchJson(name) {
  if(!cache.has(name))cache.set(name,(async()=>{
    const r=await fetch(new URL(name,import.meta.url));
    if(!r.ok)throw Error('This recording could not be opened.');
    return r.json();
  })().catch(e=>{cache.delete(name);throw e;}));
  return cache.get(name);
}
export function closure(ms,contact) {
  const f=Math.min(1,Math.max(0,(ms-contact*.40)/(contact*.60)));
  return f*f*(3-2*f);
}
export function eventName(ms,row) {
  if(ms<0)return 'Before the cue';
  if(ms<row.contact)return 'Go cue';
  if(ms<row.lift)return 'First contact';
  return 'Top of the rail';
}
export function preparedTake(data,anatomy,request) {
  const row=data.trials.find(r=>r.code===request.code);
  if(!row || !['recorded','left','right'].includes(request.side))throw Error('Choose a recorded grip and a hand.');
  const side=request.side==='recorded'?row.hand:request.side;
  const limb=side+'Hand', target=anatomy.joints[row.code];
  const scalpName=row.hand==='left'?'C4':'C3',site=data.scalp_names.indexOf(scalpName);
  if(site<0)throw Error('Expected scalp site is missing.');
  const muscle=data.muscle_names.indexOf('FDI');
  const samples=[...new Set([...data.times,row.contact,row.lift])].sort((a,b)=>a-b);
  const frames=samples.map(ms=>{
    const amount=closure(ms,row.contact);
    const joints=Object.fromEntries(Object.entries(target).map(([name,v])=>[name,v*amount]));
    const lv={thumb_cmc_opp:joints.r_thumb_opp,thumb_mcp_flex:joints.r_thumb_flex*.56,thumb_ip_flex:joints.r_thumb_flex*.9};
    for(const digit of ['index','middle','ring','little']){
      const value=joints['r_'+digit+'_flex'];
      lv[digit+'_mcp_flex']=value;lv[digit+'_pip_flex']=Math.min(105,1.16*value);lv[digit+'_dip_flex']=Math.min(75,.95*value);
    }
    const index=Math.max(0,data.times.findLastIndex(t=>t<=ms));
    const gripReading={code:row.code,hand:side,recordedHand:row.hand,time:ms,phase:eventName(ms,row),
      site:scalpName,voltage:row.scalp[index][site],muscle:row.emg[index][muscle]};
    return {time:ms-samples[0],pose:{...(side==='right'?{joints}:{leftHand:lv}),gripReading}};
  });
  const label=row.name+' · '+side+' hand illustration';
  return {label,take:{source:'archive',kind:'recorded-grip',limb,name:label,frames,count:frames.length,counts:[frames.length],duration:frames.at(-1).time+50}};
}
export async function gripTake(request) {
  const [data,anatomy]=await Promise.all([fetchJson('examples.json'),fetchJson('anatomy.json')]);
  return preparedTake(data,anatomy,request);
}
export function attachReadings(doc,stop) {
  const overlay=doc.createElement('aside');
  overlay.className='ns-recorded-grip';overlay.hidden=true;
  overlay.setAttribute('aria-label','Recorded grip signals');
  const title=doc.createElement('strong'), detail=doc.createElement('span');
  const button=doc.createElement('button');button.type='button';button.textContent='Stop grip replay';
  button.style.cssText='pointer-events:auto;justify-self:start;color:inherit;background:transparent;border:1px solid #78978c;border-radius:3px;padding:.12rem .45rem;cursor:pointer;font:inherit';
  button.addEventListener('click',stop);
  overlay.append(title,detail,button);
  doc.body.append(overlay);
  const style=doc.createElement('style');
  style.textContent='.ns-recorded-grip:not([hidden]){display:grid;gap:.24rem;position:fixed;right:.7rem;bottom:clamp(3.75rem,9vh,6rem);z-index:9;pointer-events:none;border:1px solid #75938a;border-radius:.35rem;background:#0c1d1bef;color:#e4f4ec;padding:.5rem .76rem;font:13px/1.4 system-ui,sans-serif;max-width:min(24rem,85vw)} .ns-recorded-grip strong{color:#a4e8ce}';
  doc.head.append(style);
  return {show(row){
    overlay.hidden=!row;
    if(!row)return;
    title.textContent=row.phase+' · '+(row.time/1000).toFixed(2)+' s';
    detail.textContent='Recorded '+row.site+' '+row.voltage.toFixed(1)+' baseline SD · FDI muscle '+row.muscle.toFixed(1)+' × baseline RMS';
  },dispose(){overlay.remove();style.remove();}};
}
